"""Receiver end of the private voice-memo link: hosts a private room on the Sloppy matchmaking
server (tools/rendezvous.jo protocol in slop-lang) and takes memos from site/web/memo-room.js over
WebRTC data channels (aiortc), or small encrypted room packets when there is no WebRTC.

    await serve(room, owner, secret, receive)

room    8 capital letters or digits (the code senders join)
owner   32 lower-case hex digits: this receiver's private ownership key for the room on the server
        (only a host holding it can open the room again); independent of the secret
secret  64 lower-case hex digits: the pre-shared key the senders hold; never sent or logged
receive async callback receive(data: bytes) -> bool; True means safely stored (the sender gets an
        authenticated receipt), False or an exception means it failed (the sender gets a refusal)

Runs until cancelled. Reconnects to the signaling server when it drops. Raises ValueError for bad
arguments and RoomTaken when another host owns the room (different owner key) or when another
process opens it with the same key.

Security: see the header of site/web/memo-room.js. Nothing that arrives is executed or used as a
path: it is parsed as fixed-size binary fields, bounded, and decrypted with keys only secret
holders can derive.
"""

from __future__ import annotations

import asyncio
import base64
import collections
import hashlib
import hmac
import logging
import os
import re
import struct
import zlib

from aiortc.exceptions import InvalidStateError
from aiortc import RTCConfiguration, RTCIceServer, RTCPeerConnection, RTCSessionDescription
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import websockets

SERVER = "wss://matchmaking.sloppy-lang.org"
GAME = "aegean-memos"
DEFAULT_STUN = "stun:stun.l.google.com:19302"
MAX_MEMO_BYTES = 4 * 1024 * 1024
CHUNK = 16000
ROOM_CHUNK = 2688
ROOM_WINDOW = 8
MAX_FRAME = CHUNK + 1 + 16
MAX_SIGNAL_CODE = 3900
MAX_SDP = 32768
MAX_PEERS = 4                      # senders connected at once
RECENT = 1024                      # digests of stored memos remembered for safe retries

T_REPLY = 30.0                     # the sender's answer to our offer
T_OPEN = 30.0                      # answer to open data channel
T_HANDSHAKE = 10.0
T_IDLE = 45.0                      # no message from the sender for this long
T_TOTAL = 6 * 60.0
T_RECEIVE = 15.0                   # the receive callback (documented as up to 12 s)
T_PING = 20.0                      # the server lets a silent connection go after 150 s

log = logging.getLogger("playtest_mail.room")


class RoomTaken(RuntimeError):
    pass


class _Fail(Exception):
    pass


def _hkdf(ikm: bytes, salt: bytes, info: bytes, n: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=n, salt=salt, info=info).derive(ikm)


def _b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64u(s: str) -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,%d}" % MAX_SIGNAL_CODE, s):
        raise _Fail("bad signal code")
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _deflate(b: bytes) -> bytes:
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b) + c.flush()


def _inflate(b: bytes) -> bytes:
    d = zlib.decompressobj(-15)
    out = d.decompress(b, MAX_SDP)
    if d.unconsumed_tail or not d.eof:
        raise _Fail("signal too large or truncated")
    return out


def _frame_iv(n: int) -> bytes:
    return b"\0\0\0\0" + struct.pack(">Q", n)


def _ice_config(turns: list[tuple[str, str, str]], stun: tuple[str, ...]) -> RTCConfiguration:
    servers = [RTCIceServer(urls=u) for u in stun]
    for url, user, pw in turns:
        servers.append(RTCIceServer(urls=url, username=user, credential=pw))
    return RTCConfiguration(iceServers=servers)


class _Memos:
    """Stored-memo bookkeeping shared by sessions: recent digests, and one store at a time per digest."""

    def __init__(self, receive):
        self.receive = receive
        self.recent: collections.OrderedDict[bytes, None] = collections.OrderedDict()
        self.locks: dict[bytes, list] = {}          # digest -> [lock, users]

    def have(self, digest: bytes) -> bool:
        return digest in self.recent

    async def store(self, digest: bytes, data: bytes) -> bool:
        entry = self.locks.setdefault(digest, [asyncio.Lock(), 0])
        entry[1] += 1
        try:
            async with entry[0]:
                if digest in self.recent:
                    return True
                try:
                    ok = await asyncio.wait_for(self.receive(data), T_RECEIVE)
                except asyncio.CancelledError:
                    raise
                except Exception as e:  # the caller's failure: a refusal for the sender
                    log.warning("receive failed: %s", type(e).__name__)
                    ok = False
                if ok is True:
                    self.recent[digest] = None
                    while len(self.recent) > RECENT:
                        self.recent.popitem(last=False)
                return ok is True
        finally:
            entry[1] -= 1
            if entry[1] == 0:
                self.locks.pop(digest, None)


class _Session:
    """One sender: offer, their answer, data channel handshake, then the memo."""

    def __init__(self, host: "_Host", gid: str):
        self.host = host
        self.gid = gid
        self.gen = host.gen                          # (server ids are per signaling connection)
        self.table = host.sessions
        self.reply: asyncio.Future = asyncio.get_running_loop().create_future()
        self.pc: RTCPeerConnection | None = None
        # One window, a header and handshake. The hello may follow the
        # answer in the same socket read, before run() sees that answer.
        self.room_packets = asyncio.Queue(maxsize=ROOM_WINDOW + 4)
        self.room_closed = False

    def room_packet(self, code: str | None) -> None:
        if self.room_closed:
            return
        if code and not self.room_packets.full():
            try:
                packet = _unb64u(code)
                if len(packet) <= ROOM_CHUNK + 17:
                    self.room_packets.put_nowait(packet)
                    return
            except (ValueError, _Fail):
                pass
        self.room_closed = True
        while not self.room_packets.empty():
            self.room_packets.get_nowait()
        self.room_packets.put_nowait(None)

    async def run(self) -> None:
        h = self.host
        try:
            self.pc = pc = RTCPeerConnection(_ice_config(h.turns, h.stun + h.turn_stun))
            dc = pc.createDataChannel("memo", ordered=True)
            inbox: asyncio.Queue = asyncio.Queue()
            opened = asyncio.Event()
            closed = asyncio.Event()
            state = {"bytes": 0, "frames": 0}
            max_frames = MAX_MEMO_BYTES // CHUNK + 8

            @dc.on("open")
            def _open():
                opened.set()

            @dc.on("close")
            def _close():
                closed.set()
                inbox.put_nowait(None)

            @dc.on("message")
            def _msg(m):
                if not isinstance(m, bytes) or len(m) > MAX_FRAME:
                    state["frames"] = max_frames + 1
                state["frames"] += 1
                state["bytes"] += len(m) if isinstance(m, (bytes, str)) else 0
                if state["frames"] > max_frames or state["bytes"] > MAX_MEMO_BYTES + max_frames * 64:
                    closed.set()
                    inbox.put_nowait(None)
                    return
                inbox.put_nowait(m)

            @pc.on("connectionstatechange")
            def _state():
                if pc.connectionState in ("failed", "closed"):
                    closed.set()
                    inbox.put_nowait(None)

            await pc.setLocalDescription(await pc.createOffer())  # (aiortc gathers all candidates here)
            iv = os.urandom(12)
            aad = f"am1 offer {h.room}".encode()
            z = _deflate(pc.localDescription.sdp.encode())
            code = _b64u(iv + AESGCM(h.sig_key).encrypt(iv, z, aad))
            if len(code) > MAX_SIGNAL_CODE:
                raise _Fail("offer too large")
            await self.say(f"invite {self.gid} {code}")
            reply = await asyncio.wait_for(self.reply, T_REPLY)
            raw = _unb64u(reply)
            if len(raw) < 28:
                raise _Fail("bad reply")
            try:
                answer = AESGCM(h.sig_key).decrypt(raw[:12], raw[12:], f"am1 answer {h.room} ".encode() + iv)
                if answer != b"am1 room":
                    sdp_text = _inflate(answer).decode("utf-8")
            except _Fail:
                raise
            except Exception:
                raise _Fail("reply not from a secret holder")
            if answer == b"am1 room":
                await pc.close()
                await asyncio.wait_for(self.memo(None, self.room_packets), T_TOTAL)
                return
            await pc.setRemoteDescription(RTCSessionDescription(sdp=sdp_text, type="answer"))
            await asyncio.wait_for(opened.wait(), T_OPEN)
            await self.say(f"done {self.gid}")
            await asyncio.wait_for(self.memo(dc, inbox), T_TOTAL)
        except (asyncio.TimeoutError, _Fail, InvalidStateError) as e:
            log.info("sender %s: %s", self.gid, e or type(e).__name__)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.warning("sender %s: %s: %s", self.gid, type(e).__name__, e)
        finally:
            self.table.pop(self.gid, None)
            await self.say(f"done {self.gid}")
            if self.pc:
                await self.pc.close()

    async def say(self, text: str) -> None:
        if self.host.gen == self.gen:
            await self.host.say(text)

    async def memo(self, dc, inbox: asyncio.Queue) -> None:
        h = self.host
        via_room = dc is None

        async def write(packet: bytes) -> None:
            if via_room:
                await self.say(f"invite {self.gid} ~{_b64u(packet)}")
            else:
                dc.send(packet)

        async def next_msg(t: float) -> bytes:
            m = await asyncio.wait_for(inbox.get(), t)
            if m is None:
                raise _Fail("channel closed")
            return m

        m1 = await next_msg(T_HANDSHAKE)
        if len(m1) != 4 + 32 + 65 or m1[:4] != b"AMH1":
            raise _Fail("bad hello")
        try:
            cpub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), m1[36:])
        except Exception:
            raise _Fail("bad hello key")
        priv = ec.generate_private_key(ec.SECP256R1())
        hpub = priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        shared = priv.exchange(ec.ECDH(), cpub)
        hn = os.urandom(32)
        th = hashlib.sha256(m1 + hn + hpub).digest()
        km = _hkdf(shared, h.psk, b"am1 keys " + th, 128)
        await write(hn + hpub + hmac.new(km[:32], th, hashlib.sha256).digest())
        tag_c = await next_msg(T_HANDSHAKE)
        if not hmac.compare_digest(tag_c, hmac.new(km[32:64], th, hashlib.sha256).digest()):
            raise _Fail("sender not a secret holder")
        up, down = AESGCM(km[64:96]), AESGCM(km[96:128])
        counters = {"in": 0, "out": 0}

        def recv_frame(f: bytes) -> bytes:
            try:
                p = up.decrypt(_frame_iv(counters["in"]), f, b"")
            except Exception:
                raise _Fail("bad frame")
            counters["in"] += 1
            if not p:
                raise _Fail("empty frame")
            return p

        async def send_frame(t: int, body: bytes) -> None:
            await write(down.encrypt(_frame_iv(counters["out"]), bytes([t]) + body, b""))
            counters["out"] += 1

        hdr = recv_frame(await next_msg(T_IDLE))
        if hdr[0] != 0x01 or len(hdr) != 1 + 4 + 32:
            raise _Fail("bad header")
        (length,) = struct.unpack(">I", hdr[1:5])
        digest = hdr[5:37]
        if not 0 < length <= MAX_MEMO_BYTES:
            raise _Fail("bad length")
        if h.memos.have(digest):
            await send_frame(0x10, digest)
            await self.flush(dc)
            return
        await send_frame(0x02, b"")
        buf = bytearray()
        chunk = ROOM_CHUNK if via_room else CHUNK
        while True:
            p = recv_frame(await next_msg(T_IDLE))
            if p[0] == 0x03:
                if len(p) <= 1 or len(p) - 1 > chunk or len(buf) + len(p) - 1 > length:
                    raise _Fail("invalid memo chunk")
                if via_room and len(p) - 1 != min(chunk, length - len(buf)):
                    raise _Fail("short room packet")
                buf += p[1:]
                if via_room and len(buf) % (ROOM_WINDOW * chunk) == 0:
                    await send_frame(0x05, b"")
            elif p[0] == 0x04 and len(p) == 1:
                break
            else:
                raise _Fail("unexpected frame")
        data = bytes(buf)
        if len(data) != length or not hmac.compare_digest(hashlib.sha256(data).digest(), digest):
            raise _Fail("memo does not match its header")
        ok = await h.memos.store(digest, data)
        await send_frame(0x10 if ok else 0x11, digest)
        await self.flush(dc)

    async def flush(self, dc) -> None:
        if dc is None:
            return  # the receipt and done go over the same ordered socket
        # let the receipt leave before the connection closes
        for _ in range(100):
            if dc.bufferedAmount == 0:
                break
            await asyncio.sleep(0.02)
        await asyncio.sleep(0.5)


class _Host:
    def __init__(self, room, owner, secret, receive, server, stun):
        self.room = room
        self.owner = owner
        self.psk = bytes.fromhex(secret)
        self.sig_key = _hkdf(self.psk, b"aegean-memos", b"am1 signal", 32)
        self.memos = _Memos(receive)
        self.server = server
        self.stun = stun
        self.turns: list[tuple[str, str, str]] = []
        self.turn_stun: tuple[str, ...] = ()
        self.gen = 0
        self.sessions: dict[str, _Session] = {}
        self.tasks: set[asyncio.Task] = set()
        self.ws = None

    async def say(self, text: str) -> None:
        ws = self.ws
        if ws is not None:
            try:
                await ws.send(text)
            except Exception:
                pass

    def heard(self, text: str) -> None:
        if len(text) > 4096:
            return
        w = text.split(" ")
        c = w[0]
        if c == "turn" and len(w) == 4:
            self.turns = [(w[1], w[2], w[3])]
            self.turn_stun = ("stun:" + w[1][5:].split("?")[0],) if w[1].startswith("turn:") else ()
        elif c == "hosting":
            log.info("room open")
        elif c == "taken":
            raise RoomTaken("another receiver owns this room (different owner key)")
        elif c == "replaced":
            raise RoomTaken("the room was opened by another process with this owner key")
        elif c == "error":
            raise ValueError("the matchmaking server says: " + " ".join(w[1:]))
        elif c == "guest" and len(w) == 2 and w[1].isdigit() and len(w[1]) < 12:
            gid = w[1]
            if gid in self.sessions:
                return
            if len(self.tasks) >= MAX_PEERS:
                asyncio.ensure_future(self.say(f"done {gid}"))
                return
            s = _Session(self, gid)
            self.sessions[gid] = s
            task = asyncio.ensure_future(s.run())
            self.tasks.add(task)
            task.add_done_callback(self.tasks.discard)
        elif c == "gone" and len(w) == 2:
            s = self.sessions.get(w[1])
            if s and not s.reply.done():
                s.reply.set_exception(_Fail("sender went away"))
            elif s:
                s.room_packet(None)
        elif c == "reply" and len(w) == 3:
            s = self.sessions.get(w[1])
            if s and not s.reply.done():
                s.reply.set_result(w[2])
            elif s and w[2].startswith("~"):
                s.room_packet(w[2][1:])

    async def connect_once(self) -> None:
        async with websockets.connect(self.server, max_size=8192, open_timeout=10, ping_interval=None, close_timeout=2) as ws:
            self.gen += 1
            self.sessions = {}
            self.ws = ws
            await ws.send(f"host {GAME} {self.room} {self.owner}")

            async def pinger():
                while True:
                    await asyncio.sleep(T_PING)
                    await ws.send("ping")

            p = asyncio.ensure_future(pinger())
            try:
                while True:
                    text = await asyncio.wait_for(ws.recv(), 3 * T_PING + 10)
                    if isinstance(text, str):
                        self.heard(text)
            finally:
                p.cancel()
                for s in self.sessions.values():
                    s.room_packet(None)
                self.ws = None

    async def run(self) -> None:
        delay = 1.0
        loop = asyncio.get_running_loop()
        try:
            while True:
                began = loop.time()
                try:
                    await self.connect_once()
                except (RoomTaken, ValueError):
                    raise
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    log.info("signaling dropped (%s): reconnecting in %.0f s", type(e).__name__, delay)
                if loop.time() - began > 60.0:
                    delay = 1.0          # (a connection that lasted a while resets the wait)
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30.0)
        finally:
            for t in list(self.tasks):
                t.cancel()
            if self.tasks:
                await asyncio.gather(*self.tasks, return_exceptions=True)


async def serve(room: str, owner: str, secret: str, receive, *, server: str = SERVER, stun: tuple[str, ...] | None = None) -> None:
    """Host the room and take memos until cancelled. See the module docstring."""
    if not isinstance(room, str) or not re.fullmatch(r"[A-Z0-9]{8}", room):
        raise ValueError("room must be 8 capital letters or digits")
    if not isinstance(owner, str) or not re.fullmatch(r"[0-9a-f]{32}", owner):
        raise ValueError("owner must be 32 lower-case hex digits")
    if not isinstance(secret, str) or not re.fullmatch(r"[0-9a-f]{64}", secret):
        raise ValueError("secret must be 64 lower-case hex digits")
    if not re.fullmatch(r"wss?://[^\s]+", server):
        raise ValueError("bad server address")
    if stun is None:
        stun = (DEFAULT_STUN,) if server == SERVER else ()
    await _Host(room, owner, secret, receive, server, tuple(stun)).run()
