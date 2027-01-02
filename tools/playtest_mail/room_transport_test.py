"""End-to-end test of the memo transport: site/web/memo-room.js (headless Chromium) sending to
tools/playtest_mail/room.py through a locally built Sloppy rendezvous server. Synthetic bytes only;
nothing leaves this machine (no STUN/TURN, localhost signaling).

    RENDEZVOUS=/path/to/rendezvous  python tools/playtest_mail/room_transport_test.py

RENDEZVOUS is a binary built from slop-lang's tools/rendezvous.jo
(sloppy build ~/dev/slop-lang/tools/rendezvous.jo -o rendezvous); without it the test builds one
into $TMPDIR when `sloppy` and ~/dev/slop-lang are present. Needs aiortc, websockets and
playwright in the running Python, and its Chromium (or CHROMIUM=/path/to/chrome-headless-shell). Exits non-zero on any failure.
"""

from __future__ import annotations

import asyncio
import functools
import http.server
import logging
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

import room as memo_room  # noqa: E402

from playwright.async_api import async_playwright  # noqa: E402

ROOM = "TESTR00M"
OWNER = secrets.token_hex(16)
SECRET = secrets.token_hex(32)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def rendezvous_binary(tmp: Path) -> str:
    if os.environ.get("RENDEZVOUS"):
        return os.environ["RENDEZVOUS"]
    src = Path.home() / "dev/slop-lang/tools/rendezvous.jo"
    out = tmp / "rendezvous"
    subprocess.run(["sloppy", "build", str(src), "-o", str(out)], check=True)
    return str(out)


class Rendezvous:
    started: list = []

    def __init__(self, binary: str, port: int, tmp: Path):
        self.binary, self.port, self.tmp = binary, port, tmp
        self.proc = None

    async def start(self):
        env = dict(os.environ, PORT=str(self.port), ROOMS=str(self.tmp / "rooms.txt"))
        env.pop("TURN", None)
        self.proc = subprocess.Popen([self.binary], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Rendezvous.started.append(self.proc)
        for _ in range(100):
            try:
                with socket.create_connection(("127.0.0.1", self.port), 0.2):
                    return
            except OSError:
                await asyncio.sleep(0.05)
        raise RuntimeError("rendezvous did not start")

    def stop(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait(5)
            self.proc = None


class Receiver:
    def __init__(self):
        self.got: list[bytes] = []
        self.mode = "ok"            # ok, refuse, raise, slow
        self.calls = 0
        self.slow = 0.0

    async def __call__(self, data: bytes) -> bool:
        self.calls += 1
        if self.slow:
            await asyncio.sleep(self.slow)
        if self.mode == "refuse":
            return False
        if self.mode == "raise":
            raise OSError("disk full")
        self.got.append(data)
        return True


def serve_static(port: int, directory=ROOT / "site/web"):
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = functools.partial(H, directory=str(directory))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


SEND_JS = """
async ({server, room, secret, size, seed, abortAfter}) => {
  const { sendMemo } = await import('/memo-room.js');
  const bytes = new Uint8Array(size);
  let x = seed >>> 0;
  for (let i = 0; i < size; i++) { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; bytes[i] = x >>> 24; }
  const ac = new AbortController();
  if (abortAfter) setTimeout(() => ac.abort(), abortAfter);
  const t0 = performance.now();
  try {
    await sendMemo({ room, secret, bytes, signal: ac.signal, server });
    return { ok: true, ms: performance.now() - t0 };
  } catch (e) {
    return { ok: false, code: e instanceof DOMException ? e.name : e.code, message: String(e.message), ms: performance.now() - t0 };
  }
}
"""


def synth(size: int, seed: int) -> bytes:
    x = seed & 0xFFFFFFFF
    out = bytearray(size)
    for i in range(size):
        x = (x * 1664525 + 1013904223) & 0xFFFFFFFF
        out[i] = x >> 24
    return bytes(out)


async def main() -> int:
    logging.basicConfig(level=logging.WARNING, format="%(name)s: %(message)s")
    tmp = Path(tempfile.mkdtemp(prefix="memo-room-"))
    rv = Rendezvous(rendezvous_binary(tmp), free_port(), tmp)
    await rv.start()
    server = f"ws://127.0.0.1:{rv.port}"
    web_port = free_port()
    httpd = serve_static(web_port)
    recv = Receiver()
    host = asyncio.ensure_future(memo_room.serve(ROOM, OWNER, SECRET, recv, server=server))
    failures: list[str] = []

    def check(name: str, cond: bool, detail=""):
        print(("PASS " if cond else "FAIL ") + name + (f"  {detail}" if detail else ""), flush=True)
        if not cond:
            failures.append(name)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--mute-audio"], executable_path=os.environ.get("CHROMIUM") or None)
        page = await browser.new_page()
        await page.goto(f"http://127.0.0.1:{web_port}/favicon.svg")
        await asyncio.sleep(1.0)

        async def send(size, seed, secret=SECRET, room=ROOM, abort_after=0):
            return await page.evaluate(SEND_JS, dict(server=server, room=room, secret=secret, size=size, seed=seed, abortAfter=abort_after))

        r = await send(1000, 1)
        check("small memo delivered", r["ok"] and recv.got[-1:] == [synth(1000, 1)], r)

        big = memo_room.MAX_MEMO_BYTES
        r = await send(big, 2)
        check("maximum size memo delivered", r["ok"] and len(recv.got) == 2 and recv.got[-1] == synth(big, 2), {k: v for k, v in r.items()})

        r = await send(big + 1, 3)
        check("over the limit refused locally", not r["ok"] and r["code"] == "too-large", r)

        calls = recv.calls
        r = await send(500, 4, secret=secrets.token_hex(32))
        check("wrong secret fails auth", not r["ok"] and r["code"] == "auth" and recv.calls == calls, r)

        recv.mode = "refuse"
        r = await send(500, 5)
        check("receiver refusal surfaces", not r["ok"] and r["code"] == "refused", r)
        recv.mode = "raise"
        r = await send(500, 6)
        check("receiver exception surfaces as refusal", not r["ok"] and r["code"] == "refused", r)
        recv.mode = "ok"

        # a duplicate (receipt lost, sender retries) is acknowledged without storing twice
        calls = recv.calls
        r = await send(1000, 1)
        check("duplicate acknowledged without second store", r["ok"] and recv.calls == calls, r)

        # abort while the receiver is storing, then retry: one store, retry succeeds
        recv.slow = 3.0
        calls = recv.calls
        r = await send(2000, 7, abort_after=1500)
        check("abort during store rejects", not r["ok"] and r["code"] == "AbortError", r)
        r = await send(2000, 7)
        recv.slow = 0.0
        check("retry after abort stores once", r["ok"] and recv.calls == calls + 1 and recv.got[-1] == synth(2000, 7), dict(r, calls=recv.calls - calls))

        # a forged reply through the signaling path (no secret) is dropped; the room keeps working
        import websockets
        async with websockets.connect(server) as fake:
            await fake.send(f"join aegean-memos {ROOM}")
            for _ in range(20):
                m = await asyncio.wait_for(fake.recv(), 10)
                if m.startswith("invite "):
                    break
            await fake.send("reply " + "A" * 200)
            await asyncio.sleep(0.5)
        r = await send(900, 12)
        check("forged reply ignored, room still works", r["ok"] and not host.done(), r)

        # three senders at once
        pages = [await browser.new_page() for _ in range(3)]
        for pg in pages:
            await pg.goto(f"http://127.0.0.1:{web_port}/favicon.svg")
        rs = await asyncio.gather(*[pg.evaluate(SEND_JS, dict(server=server, room=ROOM, secret=SECRET, size=300000 + i, seed=20 + i, abortAfter=0)) for i, pg in enumerate(pages)])
        check("three concurrent senders delivered", all(x["ok"] for x in rs) and all(synth(300000 + i, 20 + i) in recv.got for i in range(3)), rs)
        for pg in pages:
            await pg.close()

        # A peer channel can open but fail before the handshake arrives.
        await page.evaluate("""() => {
          window.realSend = RTCDataChannel.prototype.send;
          RTCDataChannel.prototype.send = function() { throw Error('channel unavailable') };
        }""")
        calls = recv.calls
        r = await send(8000, 33)
        check("broken peer channel retries over the room once", r["ok"] and recv.calls == calls+1
              and recv.got[-1] == synth(8000, 33), r)
        await page.evaluate("() => { RTCDataChannel.prototype.send = window.realSend; }")

        # A site can have microphone permission without permission to
        # make peer connections. Send over the room's socket instead.
        await page.evaluate("""() => {
          window.savedRTC = window.RTCPeerConnection;
          window.RTCPeerConnection = undefined;
          window.packets = [];
          const send = WebSocket.prototype.send;
          WebSocket.prototype.send = function(s) {
            if (s.startsWith("reply ~")) window.packets.push(s.length);
            return send.call(this, s);
          };
        }""")
        calls = recv.calls
        n = memo_room.ROOM_CHUNK * memo_room.ROOM_WINDOW
        r = await send(n, 34)
        check("room transfer ending on a window boundary", r["ok"] and recv.got[-1] == synth(n, 34), r)
        r = await send(big, 35)
        packets = await page.evaluate("window.packets")
        check("maximum size with no WebRTC", r["ok"] and recv.got[-1] == synth(big, 35)
              and len(packets) > 1000 and max(packets) < 4096, r)
        r = await send(300001, 21)
        check("lost receipt retried on a different path", r["ok"] and recv.calls == calls + 2, r)
        r = await send(512, 36, secret=secrets.token_hex(32))
        check("room transfer checks the invitation", r.get("code") == "auth" and recv.calls == calls + 2, r)
        recv.mode = "refuse"
        r = await send(n + 1, 37)
        check("room transfer waits for storage", r.get("code") == "refused", r)
        recv.mode = "ok"
        await page.evaluate("() => {window.RTCPeerConnection = window.savedRTC}")

        r = await send(500, 8, room="NOBODY00")
        check("room without receiver is offline", not r["ok"] and r["code"] == "offline", r)

        # signaling drop: restart the server; the receiver reconnects and takes memos again
        rv.stop()
        await asyncio.sleep(0.5)
        r = await send(500, 9)
        check("server down fails cleanly", not r["ok"] and r["code"] in ("network", "offline", "timeout"), r)
        await rv.start()
        await asyncio.sleep(4.0)     # (the receiver's reconnect back-off)
        r = await send(3000, 10)
        check("delivered after signaling reconnect", r["ok"] and recv.got[-1] == synth(3000, 10), r)

        # the owner key guards the room: another owner cannot take it over
        other = asyncio.ensure_future(memo_room.serve(ROOM, secrets.token_hex(16), SECRET, recv, server=server))
        try:
            await asyncio.wait_for(other, 10)
            check("other owner refused", False, "returned")
        except memo_room.RoomTaken:
            check("other owner refused", True)
        except Exception as e:
            check("other owner refused", False, repr(e))
        r = await send(700, 11)
        check("room still served after takeover attempt", r["ok"], r)

        await browser.close()

    check("receiver still running", not host.done(), repr(host.exception()) if host.done() else "")
    host.cancel()
    await asyncio.gather(host, return_exceptions=True)
    rv.stop()
    httpd.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)
    print("ALL PASS" if not failures else f"{len(failures)} FAILED: {failures}")
    return 1 if failures else 0


async def run() -> int:
    try:
        return await main()
    finally:
        for proc in Rendezvous.started:
            if proc.poll() is None:
                proc.kill()


if __name__ == "__main__":
    sys.exit(asyncio.run(run()))
