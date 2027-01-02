// This module is only mounted by the private #report= link. The game
// supplies one synchronised frame. Nothing reads from the desktop.
const style = `
  :host {
    all:initial; position:fixed; top:max(10px,env(safe-area-inset-top));
    left:50%; transform:translateX(-50%); z-index:32;
    font:600 14px/1.35 system-ui,sans-serif; color:#fff6dd;
    user-select:none; -webkit-user-select:none; pointer-events:none;
  }
  * { box-sizing:border-box }
  .row { display:flex; align-items:center; justify-content:center; gap:6px }
  button,output {
    background:#11232ee3; color:inherit; font:inherit;
    border:1px solid #fff1d8a6; box-shadow:0 1px 5px #04162240;
  }
  button {
    display:flex; align-items:center; justify-content:center; pointer-events:auto;
    border-radius:30px; height:38px; padding:0 12px; gap:8px;
    cursor:pointer; touch-action:manipulation; white-space:nowrap;
    font-variant-numeric:tabular-nums;
  }
  button:focus-visible { outline:3px solid #ffcc74; outline-offset:1px }
  @media(hover:hover) { button:hover { background:#24495b } }
  button:disabled { cursor:default }
  button [hidden], [hidden], output:empty { display:none }
  .live { border-color:#ffdec8; background:#982d24ed }
  .live:hover { background:#b83f2e }
  svg { width:18px; height:20px; flex-shrink:0 }
  .stop { height:11px; width:11px; border-radius:2px; background:#fff4d9 }
  small { font:500 12px system-ui; color:#f3d494; border:1px solid #f3d49488; padding:0 4px; border-radius:4px }
  output {
    display:block; position:absolute; left:50%; transform:translateX(-50%);
    width:max-content; max-width:min(328px,calc(100vw - 24px)); text-align:center;
    margin-top:7px; padding:7px 12px; border-radius:10px;
    font-size:13px; font-weight:500; line-height:1.45;
  }
  @media(pointer:coarse), (max-width:680px) {
    :host { top:max(5px,env(safe-area-inset-top)) }
    button { min-width:45px; height:45px }
    small, .idle span { display:none }
    .idle { padding:0 }
    .idle svg { width:21px; height:23px }
  }
  @media(max-width:540px) {
    :host([rest]) { left:62% }
    :host([rest]) output { margin-left:-12vw }
    :host(:not([rest])) { top:max(55px,calc(env(safe-area-inset-top) + 50px)) }
    :host(:not([rest])) button { height:41px }
  }
`;

function panel(press, cancel) {
  const host = document.createElement("div");
  host.id = "aegean-reports";
  const root = host.attachShadow({mode:"open"});
  root.innerHTML = `<style>${style}</style>
    <div class="row">
      <button type="button" aria-keyshortcuts="F4">
        <svg viewBox="0 0 18 21" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true">
          <rect x="6" y="1.5" width="6" height="11" rx="3" fill="currentColor" stroke="none"/>
          <path d="M2.7 9.2a6.3 6.3 0 0 0 12.6 0M9 15.6v3.6M5.6 19.2h6.8"/>
        </svg>
        <i class="stop" hidden></i><span>Memo</span><small>F4</small>
      </button>
      <button type="button" hidden aria-keyshortcuts="Shift+F4">Cancel</button>
    </div>
    <output role="status"></output>`;
  const [main, discard] = root.querySelectorAll("button");
  const label = root.querySelector("span"), mic = root.querySelector("svg");
  const stop = root.querySelector("i"), note = root.querySelector("output");
  // Keep touch and mouse clicks out of the game, and leave typing focus
  // with Sloppy. A real click still counts as microphone consent.
  for (const event of ["pointerdown", "pointerup", "touchstart", "touchend", "mouseup", "click", "keydown", "keyup"]) {
    host.addEventListener(event, e => e.stopPropagation());
  }
  host.addEventListener("mousedown", e => { e.preventDefault(); e.stopPropagation(); });
  main.addEventListener("click", press);
  discard.addEventListener("click", cancel);
  const key = e => {
    if (e.key !== "F4" || e.altKey || e.metaKey || e.ctrlKey) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (e.type === "keydown" && !e.repeat) (e.shiftKey ? cancel : press)();
  };
  window.addEventListener("keydown", key, true);
  window.addEventListener("keyup", key, true);
  document.body.append(host);

  let message = "", timeout;
  return {
    notice(text, ms = 0) {
      clearTimeout(timeout);
      message = text;
      if (host.hasAttribute("rest")) note.textContent = message;
      if (ms) timeout = setTimeout(() => {
        message = "";
        if (host.hasAttribute("rest")) note.textContent = "";
      }, ms);
    },
    show(mode, title, name, hint = "") {
      const idle = mode === "idle", live = mode === "live";
      host.toggleAttribute("rest", idle);
      main.className = mode;
      main.disabled = mode === "asking" || mode === "saving";
      main.title = name;
      main.setAttribute("aria-label", name);
      label.textContent = title;
      mic.toggleAttribute("hidden", !idle);
      stop.hidden = !live;
      discard.hidden = idle || mode === "saving";
      discard.textContent = mode === "draft" ? "Discard" : "Cancel";
      note.textContent = idle ? message : hint;
    },
    clock(seconds) {
      label.textContent = "Send  " + Math.floor(seconds / 60) + "∶" + String(seconds % 60).padStart(2, "0");
    }
  };
}

// Match tools/playtest_mail/receiver.py. Never sample the user's screen,
// browser address, chat, save file or input history.
function snapshot(canvas) {
  const capture = document.createElement("canvas");
  const scale = Math.min(1, 1440 / Math.max(canvas.width, canvas.height));
  capture.width = Math.round(scale * canvas.width);
  capture.height = Math.round(scale * canvas.height);
  const ctx = capture.getContext("2d", {alpha:false});
  ctx.drawImage(canvas, 0, 0, capture.width, capture.height);
  return new Promise(resolve => capture.toBlob(resolve, "image/jpeg", 0.87));
}

async function encode(take) {
  const voice = new Blob(take.chunks);
  const meta = new TextEncoder().encode(JSON.stringify(take.info));
  if (voice.size <= 32) throw Error("empty");
  const limit = 8 * 1024 * 1024;
  // Even a slow readback gets the whole recording to finish. A broken
  // encoder must never prevent delivery of the voice and readings.
  let timeout;
  let image = await Promise.race([take.image, new Promise(resolve => {
    timeout = setTimeout(() => resolve(null), 6000);
  })]);
  clearTimeout(timeout);
  const recordingLimit = 4 * 1024 * 1024;
  if (!image || image.type !== "image/jpeg" || 16 + meta.length + voice.size + image.size > recordingLimit) {
    image = new Blob();
  }
  if (16 + meta.length + voice.size > recordingLimit) throw Error("large");
  // Keep ASV1 for recordings without a checkpoint (including old queued
  // reports). A slow page or an unusually large world must not lose a memo.
  const point = await take.point;
  const attach = point?.size && 20 + meta.length + voice.size + image.size + point.size <= limit;
  const header = new DataView(new ArrayBuffer(attach ? 20 : 16));
  header.setUint32(0, attach ? 0x41535632 : 0x41535631);
  header.setUint32(4, meta.length, true);
  header.setUint32(8, voice.size, true);
  header.setUint32(12, image.size, true);
  if (attach) header.setUint32(16, point.size, true);
  return new Uint8Array(await new Blob([header, meta, voice, image, attach ? point : ""]).arrayBuffer());
}

async function compact(bytes) {
  if (!bytes) return null;
  try {
    const compressed = new Blob([bytes]).stream().pipeThrough(new CompressionStream("gzip"));
    return await new Response(compressed).blob();
  } catch { return null; }
}

const formats = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus", "audio/webm"];
const consent = "Sends your voice, game view, playable game state and up to 8 seconds of game movement to the playtest inbox.";
const prompt = "Record a voice memo (F4)";
const stopTracks = stream => stream?.getTracks().forEach(t => t.stop());

// Keep frame detail at the press and a little context leading up to it.
// Neither stream touches disk or leaves this page until the player sends.
export function movementHistory(now = () => performance.now()) {
  const fresh = Array(48), earlier = Array(80);
  let frames = 0, samples = 0, last = -Infinity;
  function motion(mode, rider, ...xyz) {
    const t = now(), item = {t, mode, rider, xyz};
    fresh[frames++ % fresh.length] = item;
    if (t - last >= 95) {
      earlier[samples++ % earlier.length] = item;
      last = t;
    }
  }
  function readings(game) {
    if (!frames) return game;
    const end = now(), rows = [];
    let before = Infinity;
    for (const [ring, count] of [[fresh, frames], [earlier, samples]]) {
      for (let i = 1; i <= Math.min(count, ring.length); ++i) {
        const {t, mode, rider, xyz} = ring[(count - i) % ring.length];
        if (end - t > 8000) break;
        if (t >= before) continue;
        before = t;
        rows.push([Math.round(t - end), mode, rider, ...xyz.map(x => Math.round(x * 1000))].join(" ") + "\n");
      }
    }
    if (!rows.length) return game;
    const key = "trail ms mode(0 foot 1 plane 2 bailout 3 rescue boat 4 free) rider subject_mm.xyz eye_mm.xyz forward_x1000.xyz\n";
    // Make room for the current state first, then the most recent frames.
    let room = 15800 - game.length - key.length;
    const keep = [];
    for (const row of rows) {
      if (row.length > room) break;
      keep.push(row);
      room -= row.length;
    }
    return keep.length ? game + key + keep.reverse().join("") : game;
  }
  return {motion, readings};
}

export function mountRecorder(canvas, room, secret, version, outbox) {
  const trail = movementHistory();
  // In this mode include the microphone controls in canvas fullscreen.
  if (canvas.requestFullscreen && document.documentElement.requestFullscreen) {
    canvas.requestFullscreen = options => document.documentElement.requestFullscreen(options);
  }
  let take = null, serial = 0;
  const ui = panel(press, cancel);
  const idle = () => ui.show("idle", "Memo", prompt);
  idle();
  ui.notice("Tap the mic or press F4 to record. Press again to send your voice, game view, playable game state and recent movement.", 8500);
  const enqueue = outbox(room, secret, version, (state, count, code) => {
    if (state === "sending") ui.notice(count > 1 ? "Sending " + count + " memos…" : "Sending…");
    if (state === "sent") ui.notice("Memo delivered", 3000);
    if (state === "saved") ui.notice("Saved on this device. Retrying when connected.", 7200);
    if (state === "volatile") ui.notice("Waiting to send. Keep this tab open.");
    if (code === "auth") ui.notice("Check the private link. Memo is still here.");
  });

  function cancel(error) {
    const current = take;
    if (!current || (current.mode === "saving" && typeof error !== "string")) return;
    take = null;
    current.finishPoint?.(null);
    clearInterval(current.timer);
    clearTimeout(current.limit);
    if (current.rec?.state === "recording") current.rec.stop();
    stopTracks(current.stream);
    ui.notice(typeof error === "string" ? error : "Memo discarded", typeof error === "string" ? 6500 : 2100);
    idle();
  }

  async function save(current) {
    if (current !== take) return;
    current.mode = "saving";
    ui.show("saving", "Saving…", "Saving memo");
    try {
      await enqueue(await encode(current));
    } catch (e) {
      ui.notice(e.message === "large" ? "Too large to send. Try a shorter memo." :
        "No voice recorded. Try again.", 5000);
    } finally {
      take = null;
      idle();
    }
  }

  function stop(send) {
    const current = take;
    if (!current || current.mode !== "live") return;
    clearInterval(current.timer);
    clearTimeout(current.limit);
    current.info.durationMs = Math.max(1, Math.round(performance.now() - current.start));
    current.mode = send ? "saving" : "stopping";
    ui.show("saving", send ? "Saving…" : "Stopping…", "Stopping microphone");
    if (current.rec.state === "recording") current.rec.stop();
    stopTracks(current.stream);
  }

  async function start() {
    if (!window.isSecureContext || !window.crypto?.subtle) {
      ui.notice("Private delivery needs encryption. Open the HTTPS playtest link in a browser tab.", 7000);
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      ui.notice("This tab has no microphone access. Open the private link directly in your browser.", 7000);
      return;
    }
    if (!window.MediaRecorder) {
      ui.notice("Audio recording is disabled in this tab.", 7000);
      return;
    }
    const current = take = {
      mode:"asking", at:performance.now(), chunks:[], needsFrame:true,
      info:{created:new Date().toISOString(), durationMs:0, format:"",
            screen:[canvas.width, canvas.height], lagMs:-1, game:""}
    };
    ui.show("asking", "Allow mic", "Waiting for microphone permission", consent);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        // Call processing can mistake the first few words over the
        // engine for feedback. Quiet the game at the mixer instead.
        audio:{channelCount:1, echoCancellation:false, noiseSuppression:false, autoGainControl:false}, video:false
      });
      if (take !== current) { stopTracks(stream); return; }
      current.stream = stream;
      if (document.hidden) { cancel(); return; }
      const mimeType = formats.find(type => MediaRecorder.isTypeSupported(type));
      if (!mimeType) { cancel("This browser has no supported voice format."); return; }
      const rec = current.rec = new MediaRecorder(stream, {mimeType, audioBitsPerSecond:48000});
      current.info.format = mimeType.split(";")[0];
      rec.ondataavailable = e => { if (take === current && e.data.size) current.chunks.push(e.data); };
      rec.onerror = () => { if (take === current) cancel("Recording interrupted. Try again."); };
      rec.onstop = () => {
        if (take !== current) return;
        if (current.mode === "live") stop(false);
        if (current.mode === "saving") { save(current); return; }
        current.mode = "draft";
        ui.show("draft", "Send memo", "Send recorded memo", "Mic off. Send this recording or discard it.");
      };
      rec.start();
      current.start = performance.now();
      current.mode = "live";
      ui.show("live", "Send", "Stop and send memo (F4)", consent);
      ui.clock(0);
      current.timer = setInterval(() => ui.clock(Math.floor((performance.now() - current.start) / 1000)), 250);
      current.limit = setTimeout(() => stop(false), 60000);
    } catch (e) {
      if (take === current) cancel(e.name === "NotAllowedError" ?
        "Allow microphone access for this page to record." : "Couldn’t open the microphone. Try again.");
    }
  }

  function press() {
    if (!take) start();
    else if (take.mode === "live") stop(true);
    else if (take.mode === "draft") save(take);
  }
  function suspend() {
    if (take?.mode === "asking") cancel();
    else stop(false);
  }
  window.addEventListener("pagehide", suspend);
  document.addEventListener("visibilitychange", () => { if (document.hidden) suspend(); });

  return {
    // Ask once on the snapshot frame. The game freezes its copy then
    // and writes it over subsequent frames, even with the menu open.
    ticket() {
      if (take?.needsFrame && !take.point && typeof CompressionStream === "function") {
        const current = take;
        current.ticket = ++serial;
        current.point = new Promise(resolve => {
          const timer = setTimeout(() => current.finishPoint(null), 12000);
          current.finishPoint = value => {
            clearTimeout(timer);
            current.ticket = 0;
            resolve(value);
          };
        });
      }
      return take?.ticket || 0;
    },
    checkpoint(ticket, bytes) {
      const current = take;
      if (!ticket || ticket !== current?.ticket) return;
      compact(bytes).then(current.finishPoint);
    },
    pending: () => Boolean(take?.needsFrame),
    live: () => take?.mode === "live",
    motion: trail.motion,
    frame(game) {
      if (!take?.needsFrame) return;
      take.needsFrame = false;
      take.info.game = trail.readings(game);
      take.info.lagMs = Math.min(60000, Math.round(performance.now() - take.at));
      take.info.screen = [canvas.width, canvas.height];
      try { take.image = snapshot(canvas).catch(() => null); } catch { /* Voice and readings survive. */ }
    }
  };
}
