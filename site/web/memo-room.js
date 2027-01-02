// Private voice-memo transport: sends one memo (bytes) to the receiver hosting a private room on
// the Sloppy matchmaking server (tools/rendezvous.jo protocol). Prefer a WebRTC data
// channel. A browser without peer connections can exchange short packets in the room.
//
//   import { sendMemo } from "./memo-room.js";
//   await sendMemo({ room: "AB12CD34", secret: "<64 lower hex>", bytes, signal });
//
// Resolves only after the receiver's authenticated receipt says the memo is safely stored; throws
// (an Error with .code) on anything else. The wire protocol is mirrored in
// tools/playtest_mail/room.py; keep the two in step.
//
// The signaling host sees the room code and encrypted connection descriptions. When
// relaying, it also sees public handshake packets, ciphertext sizes and timing.
// On either path both sides prove knowledge of the secret and agree fresh
// session keys (ECDH P-256 + HKDF-SHA256, HMAC key confirmation); every later frame is AES-GCM
// with direction keys and counters. The receipt is bound to the memo's SHA-256, so a retry after
// a lost receipt is safe (the receiver acknowledges a memo it already has without storing it
// twice).

const SERVER = "wss://matchmaking.sloppy-lang.org";
const GAME = "aegean-memos";
export const MAX_MEMO_BYTES = 8 * 1024 * 1024;
const CHUNK = 16000;                       // plaintext bytes per data channel message
const ROOM_CHUNK = 2688;                   // base64, tag and command fit in 4096 bytes
const ROOM_WINDOW = 8;                     // wait for a sealed acknowledgement every 21 KiB
const MAX_SIGNAL_CODE = 3900;              // the server takes messages up to 4096 bytes
const MAX_SDP = 32768;                     // decompressed SDP, at most
const HIGH_WATER = 1 << 20;                // data channel buffered bytes before waiting
const LOW_WATER = 256 * 1024;

// timeouts (ms)
const T_SERVER = 10000;                    // reaching the signaling server
const T_HOST_AWAY = 8000;                  // the room has no receiver right now: give up after this
const T_CONNECT = 30000;                   // from joining to an open data channel
const T_HANDSHAKE = 10000;
const T_IDLE = 30000;                      // no sending progress for this long
const T_RECEIPT = 30000;                   // after the last byte, for the receipt (receiver may take 12 s)
const T_TOTAL = 6 * 60000;
const T_GATHER = 4000;                     // ICE candidate gathering, at most

const enc = new TextEncoder();

class MemoError extends Error {
  constructor(code, message) { super(message); this.name = "MemoError"; this.code = code; }
}

function fail(code, message) { throw new MemoError(code, message); }

// ---------- encoding helpers ----------
function b64u(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function unb64u(s) {
  if (!/^[A-Za-z0-9_-]*$/.test(s)) fail("protocol", "bad signal code");
  const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4));
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
function hexBytes(h) {
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(h.substr(i * 2, 2), 16);
  return out;
}
function cat(...parts) {
  let n = 0;
  for (const p of parts) n += p.length;
  const out = new Uint8Array(n);
  let o = 0;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}
function eq(a, b) {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i];
  return d === 0;
}
async function streamBytes(stream, limit) {
  const reader = stream.getReader();
  const parts = [];
  let n = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    n += value.length;
    if (n > limit) { reader.cancel().catch(() => {}); fail("protocol", "signal too large"); }
    parts.push(value);
  }
  return cat(...parts);
}
async function deflate(bytes) {
  const s = new Blob([bytes]).stream().pipeThrough(new CompressionStream("deflate-raw"));
  return streamBytes(s, MAX_SDP * 2);
}
async function inflate(bytes) {
  const s = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
  return streamBytes(s, MAX_SDP);
}

// ---------- keys ----------
const subtle = () => globalThis.crypto.subtle;

async function hkdf(ikm, salt, info, bits) {
  const k = await subtle().importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await subtle().deriveBits({ name: "HKDF", hash: "SHA-256", salt, info }, k, bits));
}
async function aesKey(raw) { return subtle().importKey("raw", raw, "AES-GCM", false, ["encrypt", "decrypt"]); }
async function hmac(raw, data) {
  const k = await subtle().importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return new Uint8Array(await subtle().sign("HMAC", k, data));
}
async function sha256(data) { return new Uint8Array(await subtle().digest("SHA-256", data)); }

async function seal(key, iv, data, aad) {
  return new Uint8Array(await subtle().encrypt({ name: "AES-GCM", iv, additionalData: aad }, key, data));
}
async function open(key, iv, data, aad) {
  try { return new Uint8Array(await subtle().decrypt({ name: "AES-GCM", iv, additionalData: aad }, key, data)); }
  catch { fail("auth", "the receiver could not be authenticated (wrong secret?)"); }
}

// SDP sealed for the signaling path: base64url(iv12 | AES-GCM(deflate(sdp)))
async function sealSignal(key, bytes, aad) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const code = b64u(cat(iv, await seal(key, iv, bytes, aad)));
  if (code.length > MAX_SIGNAL_CODE) fail("protocol", "connection description too large for the server");
  return code;
}
async function openSignal(key, code, aadOf) {
  if (code.length > MAX_SIGNAL_CODE) fail("protocol", "signal too large");
  const raw = unb64u(code);
  if (raw.length < 12 + 16) fail("auth", "bad signal from the receiver");
  const iv = raw.subarray(0, 12);
  const z = await open(key, iv, raw.subarray(12), aadOf(iv));
  return { z, iv };
}

// frame nonce: 4 zero bytes | u64 counter (big-endian)
function frameIv(n) {
  const iv = new Uint8Array(12);
  new DataView(iv.buffer).setBigUint64(4, BigInt(n));
  return iv;
}

// ---------- the call ----------
/**
 * Send one memo to the room's receiver.
 * @param {{room: string, secret: string, bytes: Uint8Array, signal?: AbortSignal, server?: string}} o
 * @returns {Promise<void>} resolves after the receiver's authenticated receipt
 */
export async function sendMemo({ room, secret, bytes, signal, server = SERVER } = {}) {
  if (typeof room !== "string" || !/^[A-Z0-9]{8}$/.test(room)) fail("input", "room must be 8 capital letters or digits");
  if (typeof secret !== "string" || !/^[0-9a-f]{64}$/.test(secret)) fail("input", "secret must be 64 lower-case hex digits");
  if (!(bytes instanceof Uint8Array)) fail("input", "bytes must be a Uint8Array");
  if (bytes.length === 0 || bytes.length > MAX_MEMO_BYTES) fail("too-large", "a memo is 1 byte to 8 MiB");
  if (typeof server !== "string" || !/^wss?:\/\//.test(server)) fail("input", "bad server address");
  if (signal?.aborted) throw signal.reason ?? new DOMException("Aborted", "AbortError");

  const data = bytes.slice();              // (the caller may change theirs meanwhile)
  const psk = hexBytes(secret);
  const sigKey = await aesKey(await hkdf(psk, enc.encode("aegean-memos"), enc.encode("am1 signal"), 256));
  const digest = await sha256(data);
  const job = {room, signal, server, data, psk, sigKey, digest};
  if (await exchange(job, false)) return;
  // A browser can offer peer connections yet fail to get a working
  // channel. Close the first connection before going back to the room.
  // Both attempts use the same digest, even if the receipt went astray.
  await exchange(job, true);
}

async function exchange({room, signal, server, data, psk, sigKey, digest}, roomOnly) {
  if (signal?.aborted) throw signal.reason ?? new DOMException("Aborted", "AbortError");
  let ws = null, pc = null, dc = null;
  const timers = new Set();
  let finish;
  const done = new Promise((res, rej) => { finish = { res, rej }; });
  let settled = false;
  const end = (err) => {
    if (settled) return;
    settled = true;
    if (err) finish.rej(err); else finish.res();
  };
  const after = (ms, fn) => { const t = setTimeout(() => { timers.delete(t); fn(); }, ms); timers.add(t); return t; };
  const clear = (t) => { if (t) { clearTimeout(t); timers.delete(t); } };
  const onAbort = () => end(signal.reason ?? new DOMException("Aborted", "AbortError"));
  signal?.addEventListener("abort", onAbort, { once: true });

  // the whole exchange
  const run = async () => {
    // (the public STUN server Sloppy games use, with the real server only; local tests use none)
    const iceServers = server === SERVER ? [{ urls: "stun:stun.l.google.com:19302" }] : [];
    let awayTimer = null;
    let invited = false;
    const connectTimer = after(T_CONNECT, () => end(new MemoError("timeout", "could not connect to the receiver")));
    const serverTimer = after(T_SERVER, () => end(new MemoError("network", "the matchmaking server cannot be reached")));
    const channel = new Promise((resolve) => {
      ws = new WebSocket(server);
      ws.onopen = () => { clear(serverTimer); ws.send(`join ${GAME} ${room}`); };
      ws.onerror = () => {};
      ws.onclose = () => { if (!dc) end(new MemoError("network", "the matchmaking server connection closed")); };
      ws.onmessage = (ev) => {
        if (settled || typeof ev.data !== "string" || ev.data.length > 4096) return;
        const w = ev.data.split(" ");
        if (w[0] === "turn" && w.length === 4) {
          iceServers.push({ urls: w[1], username: w[2], credential: w[3] });
          const stun = w[1].replace(/^turns?:/, "stun:").replace(/\?.*$/, "");
          if (/^stun:/.test(stun) && !/^turns:/.test(w[1])) iceServers.push({ urls: stun });
        } else if (w[0] === "wait") {
          if (!awayTimer && !invited) awayTimer = after(T_HOST_AWAY, () => end(new MemoError("offline", "the receiver is not online")));
        } else if (w[0] === "asking") {
          clear(awayTimer); awayTimer = null;
        } else if (w[0] === "error") {
          end(new MemoError("server", "the matchmaking server says: " + w.slice(1).join(" ")));
        } else if (w[0] === "invite" && w.length === 2 && !invited) {
          invited = true;
          clear(awayTimer);
          answer(w[1], iceServers, resolve).catch(end);
        }
      };
    });
    dc = await channel;
    clear(connectTimer);
    if (!dc.viaRoom) { try { ws.close(); } catch {} }
    await transfer(dc);
  };

  const answer = async (code, iceServers, resolve) => {
    const aad = enc.encode(`am1 offer ${room}`);
    const { z, iv } = await openSignal(sigKey, code, () => aad);
    const binding = cat(enc.encode(`am1 answer ${room} `), iv);
    if (settled) return;
    let sdp;
    if (!roomOnly && typeof RTCPeerConnection === "function" && typeof CompressionStream === "function" &&
        typeof DecompressionStream === "function") {
      try {
        sdp = new TextDecoder("utf-8", {fatal:true}).decode(await inflate(z));
        pc = new RTCPeerConnection({ iceServers });
      } catch (e) {
        if (e instanceof MemoError) throw e;
      }
    }
    if (!pc) {
      // No SDP or peer address leaves this tab. Bind this choice to the
      // receiver's fresh offer, then use the very same handshake and receipt.
      const reply = await sealSignal(sigKey, enc.encode("am1 room"), binding);
      if (settled) return;
      const ch = {
        viaRoom:true, bufferedAmount:0,
        send(bytes) {
          if (ws.readyState !== WebSocket.OPEN || bytes.length > ROOM_CHUNK + 17) fail("network", "room unavailable");
          ws.send("reply ~" + b64u(bytes));
        }
      };
      ws.onclose = () => end(new MemoError("network", "the room closed"));
      ws.onmessage = ev => {
        if (settled || typeof ev.data !== "string" || !ev.data.startsWith("invite ~")) return;
        try {
          if (ev.data.length > 4096) fail("protocol", "room packet too large");
          ch.onmessage({data:unb64u(ev.data.slice(8)).buffer});
        } catch { end(new MemoError("protocol", "invalid room packet")); }
      };
      ws.send("reply " + reply);
      resolve(ch);
      return;
    }
    pc.ondatachannel = (ev) => {
      const ch = ev.channel;
      if (ch.label !== "memo" || dc) return;
      ch.binaryType = "arraybuffer";
      if (ch.readyState === "open") resolve(ch);
      else ch.onopen = () => resolve(ch);
    };
    pc.onconnectionstatechange = () => {
      if (pc && (pc.connectionState === "failed" || pc.connectionState === "closed")) end(new MemoError("network", "the connection to the receiver failed"));
    };
    await pc.setRemoteDescription({ type: "offer", sdp });
    await pc.setLocalDescription(await pc.createAnswer());
    await new Promise((res) => {
      if (pc.iceGatheringState === "complete") return res();
      const t = after(T_GATHER, res);
      pc.addEventListener("icegatheringstatechange", () => { if (pc.iceGatheringState === "complete") { clear(t); res(); } });
    });
    const reply = await sealSignal(sigKey, await deflate(enc.encode(pc.localDescription.sdp)), binding);
    if (!settled) ws.send(`reply ${reply}`);
  };

  // handshake, then header, chunks and end; then the receipt
  const transfer = async (ch) => {
    const inbox = [];
    let wake = null;
    ch.onmessage = (ev) => {
      if (!(ev.data instanceof ArrayBuffer) || ev.data.byteLength > 1024 || inbox.length > 8) { end(new MemoError("protocol", "unexpected message from the receiver")); return; }
      inbox.push(new Uint8Array(ev.data));
      if (wake) { const w = wake; wake = null; w(); }
    };
    ch.onclose = () => end(new MemoError("network", "the receiver closed the connection"));
    const next = async (ms, what) => {
      while (!inbox.length) {
        let t;
        await new Promise((res) => { wake = res; t = after(ms, () => end(new MemoError("timeout", `no ${what} from the receiver`))); done.catch(res); });
        clear(t);
        if (settled) fail("closed", "ended");
      }
      return inbox.shift();
    };

    // handshake
    const ecdh = await subtle().generateKey({ name: "ECDH", namedCurve: "P-256" }, false, ["deriveBits"]);
    const cpub = new Uint8Array(await subtle().exportKey("raw", ecdh.publicKey));
    const cn = crypto.getRandomValues(new Uint8Array(32));
    const m1 = cat(enc.encode("AMH1"), cn, cpub);
    ch.send(m1);
    const m2 = await next(T_HANDSHAKE, "handshake");
    if (m2.length !== 32 + 65 + 32) fail("auth", "bad handshake from the receiver");
    const hn = m2.subarray(0, 32), hpub = m2.subarray(32, 97), tagH = m2.subarray(97);
    let shared;
    try {
      const hk = await subtle().importKey("raw", hpub, { name: "ECDH", namedCurve: "P-256" }, false, []);
      shared = new Uint8Array(await subtle().deriveBits({ name: "ECDH", public: hk }, ecdh.privateKey, 256));
    } catch { fail("auth", "bad handshake key from the receiver"); }
    const th = await sha256(cat(m1, hn, hpub));
    const km = await hkdf(shared, psk, cat(enc.encode("am1 keys "), th), 4 * 256);
    if (!eq(await hmac(km.subarray(0, 32), th), tagH)) fail("auth", "the receiver could not be authenticated (wrong secret?)");
    ch.send(await hmac(km.subarray(32, 64), th));
    const up = await aesKey(km.subarray(64, 96)), down = await aesKey(km.subarray(96, 128));
    let sent = 0, got = 0;
    const send = async (type, body) => {
      const f = await seal(up, frameIv(sent++), cat(new Uint8Array([type]), body), new Uint8Array(0));
      if (settled) fail("closed", "ended");
      ch.send(f);
    };
    const recv = async (ms, what) => {
      const f = await next(ms, what);
      const p = await open(down, frameIv(got++), f, new Uint8Array(0));
      if (p.length < 1) fail("protocol", "empty frame");
      return p;
    };
    const receipt = (p) => {
      const d = p.subarray(1);
      if (d.length !== 32 || !eq(d, digest)) fail("protocol", "receipt for another memo");
      if (p[0] === 0x10) return true;
      if (p[0] === 0x11) fail("refused", "the receiver could not store the memo");
      fail("protocol", "unexpected frame");
    };

    // header: length, digest; the receiver answers go, or its receipt if it already has it
    const len = new Uint8Array(4);
    new DataView(len.buffer).setUint32(0, data.length);
    await send(0x01, cat(len, digest));
    const a = await recv(T_HANDSHAKE, "answer");
    if (a[0] !== 0x02) { receipt(a); return; }

    ch.bufferedAmountLowThreshold = LOW_WATER;
    const chunk = ch.viaRoom ? ROOM_CHUNK : CHUNK;
    for (let o = 0; o < data.length; o += chunk) {
      while (ch.bufferedAmount > HIGH_WATER) {
        let t;
        await new Promise((res) => {
          const lo = () => res();
          ch.addEventListener("bufferedamountlow", lo, { once: true });
          t = after(T_IDLE, () => end(new MemoError("timeout", "sending stalled")));
          done.catch(res);
        });
        clear(t);
        if (settled) fail("closed", "ended");
      }
      await send(0x03, data.subarray(o, Math.min(o + chunk, data.length)));
      if (ch.viaRoom && (o + chunk) % (ROOM_WINDOW * chunk) === 0) {
        const ack = await recv(T_IDLE, "room acknowledgement");
        if (ack.length !== 1 || ack[0] !== 0x05) fail("protocol", "missing room acknowledgement");
      }
    }
    await send(0x04, new Uint8Array(0));
    // (the receipt timer starts once everything has left this side)
    while (ch.bufferedAmount > 0) {
      let t;
      await new Promise((res) => {
        ch.bufferedAmountLowThreshold = 0;
        ch.addEventListener("bufferedamountlow", () => res(), { once: true });
        t = after(T_IDLE, () => end(new MemoError("timeout", "sending stalled")));
        done.catch(res);
      });
      clear(t);
      if (settled) fail("closed", "ended");
    }
    receipt(await recv(T_RECEIPT, "receipt"));
  };

  after(T_TOTAL, () => end(new MemoError("timeout", "sending took too long")));
  run().then(() => end(), (e) => end(e instanceof MemoError || e?.name === "AbortError" ? e : new MemoError("network", String(e?.message ?? e))));
  try {
    await done;
    return true;
  } catch (error) {
    if (pc && !signal?.aborted && ["network", "timeout"].includes(error?.code)) return false;
    throw error;
  } finally {
    settled = true;
    signal?.removeEventListener("abort", onAbort);
    for (const t of timers) clearTimeout(t);
    timers.clear();
    for (const c of [dc, pc, ws]) { try { c?.close(); } catch {} }
  }
}
