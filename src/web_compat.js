// Sloppy 0.29.2 passes the complete uniform struct through every helper. Some
// WebGL linkers consequently activate even unused fields (192 bone vectors in
// the fragment stage). Specialize READ-ONLY uniform parameters to the global
// uniform, then expose its fields separately. Keep the engine's upload layout;
// translate only the uniform names used to look up locations.
// Keep this compatibility pass until the compiler performs this specialization.
(function (root) {
  function specializeUniforms(source) {
    const uniform = source.match(/\buniform (S_\w+) u;/);
    if (!uniform) return source;
    const type = uniform[1], functions = new Map(), aliases = new Set();
    const definition = /\b(\w+) (f_\w+)\(([^()]*)\)\s*\{/g;
    let result = source.replace(definition, (all, ret, name, params) => {
      const args = params ? params.split(",").map(x => x.trim()) : [];
      const indices = [];
      args.forEach((arg, index) => {
        const match = arg.match(new RegExp("^" + type + " (l_\\w+)$"));
        if (match) { indices.push(index); aliases.add(match[1]); }
      });
      if (!indices.length) return all;
      functions.set(name, indices);
      return `${ret} ${name}(${args.filter((_, i) => !indices.includes(i)).join(", ")}) {`;
    });
    if (!functions.size) return source;
    for (const alias of aliases) {
      // Reject mutation, copies and unexpected compiler output, never silently
      // specialize an independently constructed or modified parameter.
      const occurrences = [...result.matchAll(new RegExp("\\b" + alias + "\\b", "g"))];
      for (const m of occurrences) {
        const rest = result.slice(m.index + alias.length);
        if (!/^\s*[.,)]/.test(rest)) throw Error("Unsupported uniform use: " + alias);
        if (/^\s*\.[\w.\[\]]+\s*(?:=(?!=)|[+*/-]=|\+\+|--)/.test(rest))
          throw Error("Mutable shader uniform parameter: " + alias);
      }
      result = result.replace(new RegExp("\\b" + alias + "\\b", "g"), "u");
    }
    // Walk call arguments with balanced parentheses: nested constructors and
    // helper calls are common. Process from the inside out, excluding definitions.
    const names = [...functions.keys()].join("|");
    const pattern = new RegExp("\\b(" + names + ")\\(", "g");
    const edits = [];
    for (const m of result.matchAll(pattern)) {
      let depth = 1, start = m.index + m[0].length, end = start;
      const args = [], ranges = [];
      for (; end < result.length && depth; end++) {
        const ch = result[end];
        if (ch === "(") depth++;
        if (ch === ")") depth--;
        if ((ch === "," && depth === 1) || depth === 0) {
          args.push(result.slice(start, end).trim()); ranges.push([start, end]); start = end + 1;
        }
      }
      if (/^\s*\{/.test(result.slice(end))) continue; // function definition
      const remove = functions.get(m[1]);
      for (const i of remove) if (args[i] !== "u") throw Error("Non-global uniform argument in " + m[1]);
      // Remove just the uniform argument and its separator; other arguments may
      // themselves contain calls with edits, so do not replace the whole call.
      for (const i of remove) {
        const [a, b] = ranges[i];
        edits.push(i > 0 ? [a - 1, b] : [a, b + (args.length > 1 ? 1 : 0)]);
      }
    }
    const merged = [];
    for (const [a, b] of edits.sort((a, b) => a[0] - b[0])) {
      const last = merged[merged.length - 1];
      if (last && a <= last[1]) last[1] = Math.max(last[1], b);
      else merged.push([a, b]);
    }
    for (const [a, b] of merged.reverse()) result = result.slice(0, a) + result.slice(b);
    const body = result.match(new RegExp("struct " + type + "\\s*\\{([^}]+)\\};"))?.[1];
    if (!body) throw Error("Missing uniform struct " + type);
    const fields = [...body.matchAll(/\b(\w+)(?:\[(\d+)\])?\s+(\w+);/g)];
    const declarations = [];
    for (const [_, fieldType, count, name] of fields) {
      const access = new RegExp("\\bu\\." + name + "\\b", "g");
      if (!access.test(result)) continue;
      result = result.replace(access, "aegean_u_" + name);
      declarations.push(`uniform ${fieldType} aegean_u_${name}${count ? `[${count}]` : ""};`);
    }
    result = result.replace(uniform[0], declarations.join("\n"));
    if (/\bu\b/.test(result)) throw Error("Unsupported whole uniform struct use");
    return result;
  }
  // (phones: the phone full-look tier (full tier-2 content, 850k 3D pixel cap, quarter-res clouds),
  // which a 2020 phone (an LG V60, Adreno 650) keeps at ~30 fps, unless the GPU is an older
  // family's or an earlier visit's frames ran long (remembered: stepDown))
  const OLD_MOBILE_GPU = /Adreno \(TM\) [1-5]\d\d\b|Mali-[T4]|Mali-G(31|51|52|57|71|72)\b|PowerVR|SwiftShader|llvmpipe/i;
  const QUALITY_MODES = ["low", "medium", "high", "phone"];
  const QUALITY_MAX_PIXELS = [230400, 518400, 2600000, 850000];
  function chooseTier(device) {
    const forced = QUALITY_MODES.indexOf(device.override);
    if (forced >= 0) return forced;
    if (device.mobile) return device.stepDown || OLD_MOBILE_GPU.test(device.renderer || "") || device.fragmentLimit <= 224 ? 0 : 3;
    if (device.textureLimit <= 4096 || device.fragmentLimit <= 224) return 0;
    if (/Intel|Iris|UHD|SwiftShader|llvmpipe/i.test(device.renderer)) return 1;
    return 2;
  }
  function cappedSize(width,height,cssWidth,cssHeight,maxPixels) {
    if(width*height <= maxPixels) return [width,height];
    // Use the stable CSS aspect, not rounded adaptive-resolution dimensions:
    // one-pixel cap oscillations otherwise recreate every cloud/depth target.
    const aspect = Math.max(cssWidth,1)/Math.max(cssHeight,1);
    return [Math.max(1,Math.floor(Math.sqrt(maxPixels*aspect))),
      Math.max(1,Math.floor(Math.sqrt(maxPixels/aspect)))];
  }
  // The world keeps the old adaptive pixel budget. Only the final 2D pass uses
  // display pixels (1.3 MP on phones, or 2.6 MP for explicit High). A scalar target
  // can round one axis down by a pixel; it must never enlarge the scene.
  function resolutionPlan(width,height,cssWidth,cssHeight,dpr,maxPixels,mobile) {
    const scene = cappedSize(width,height,cssWidth,cssHeight,maxPixels);
    const display = cappedSize(Math.max(1,Math.round(cssWidth*dpr)),
      Math.max(1,Math.round(cssHeight*dpr)),cssWidth,cssHeight,mobile ? Math.max(1300000,maxPixels) : Infinity);
    const lo = Math.max((scene[0]-.5)/display[0],(scene[1]-.5)/display[1]);
    const hi = Math.min(1,(scene[0]+.499)/display[0],(scene[1]+.499)/display[1]);
    const scale = scene[0]>=display[0] && scene[1]>=display[1] ? 1 :
      lo <= hi ? (lo+hi)*.5 : Math.min(1,scene[0]/display[0],scene[1]/display[1]);
    return {display,scale,scene:display.map(v=>Math.max(1,Math.round(v*scale)))};
  }
  // Sloppy presents saves as base64 to localStorage, whose quota counts UTF-16 units.
  // Only binary living-bank bodies use this reversible 15-bit alphabet (no surrogates).
  // Native bytes and the independent world banks stay unchanged; legacy base64 reads too.
  function livingStoreEncode(base64) {
    if (base64.length < 64) return base64;
    const raw = atob(base64), parts = [], codes = [];
    let bits = 0, width = 0;
    for (let i = 0; i < raw.length; ++i) {
      bits |= raw.charCodeAt(i) << width; width += 8;
      if (width >= 15) {
        codes.push(256 + (bits & 32767)); bits >>>= 15; width -= 15;
        if (codes.length === 8192) { parts.push(String.fromCharCode(...codes)); codes.length = 0; }
      }
    }
    if (width) codes.push(256 + bits);
    if (codes.length) parts.push(String.fromCharCode(...codes));
    return `AS15:${raw.length}:` + parts.join("");
  }
  function livingStoreDecode(value) {
    if (value === null || !value.startsWith("AS15:")) return value;
    const colon = value.indexOf(":", 5), digits = value.slice(5, colon);
    if (colon < 0 || !/^\d{1,8}$/.test(digits)) throw Error("Invalid living save byte length");
    const length = Number(digits), start = colon + 1;
    if (length > 64000000 || value.length - start !== Math.ceil(length * 8 / 15)) throw Error("Truncated living save byte store");
    const parts = [], chunk = new Uint8Array(8192);
    let bits = 0, width = 0, count = 0, used = 0;
    for (let i = start; i < value.length; ++i) {
      const code = value.charCodeAt(i) - 256;
      if (code < 0 || code > 32767) throw Error("Invalid living save alphabet");
      bits |= code << width; width += 15;
      while (width >= 8 && count < length) {
        chunk[used++] = bits & 255; bits >>>= 8; width -= 8; ++count;
        if (used === chunk.length) { parts.push(String.fromCharCode(...chunk)); used = 0; }
      }
    }
    if (count !== length || bits !== 0) throw Error("Invalid living save padding");
    if (used) parts.push(String.fromCharCode(...chunk.subarray(0, used)));
    return btoa(parts.join(""));
  }
  function installLivingStorage(proto) {
    if (!proto || proto.__aegeanWideLivingStore) return;
    const get = proto.getItem, set = proto.setItem;
    const bodyKey = key => /^sloppy:.*-(?:a|b)-data$/.test(String(key));
    proto.setItem = function(key, value) { return set.call(this, key, bodyKey(key) ? livingStoreEncode(String(value)) : value); };
    proto.getItem = function(key) { const value = get.call(this, key); return bodyKey(key) ? livingStoreDecode(value) : value; };
    Object.defineProperty(proto, "__aegeanWideLivingStore", {value:true});
  }
  // touches() only contains fingers still down when the next game update runs.
  // Remember a short, single-finger canvas press that ended entirely between
  // samples. The engine already gives us its release position as mouse_pos().
  function watchQuickTaps(target) {
    let down = null, ready = false;
    const clear = () => { down = null; ready = false; };
    const check = e => {
      const t = e.changedTouches[0];
      if (!down || !t || t.identifier !== down.id ||
          Math.hypot(t.clientX - down.x, t.clientY - down.y) > 9) down = null;
    };
    target.addEventListener("touchstart", e => {
      clear();
      if (e.touches.length !== 1 || e.target.tagName !== "CANVAS") return;
      const t = e.touches[0];
      down = {id:t.identifier, x:t.clientX, y:t.clientY, time:e.timeStamp};
    }, true);
    target.addEventListener("touchmove", check, true);
    target.addEventListener("touchend", e => {
      check(e);
      ready = !!down && !e.touches.length && e.timeStamp - down.time < 300;
      down = null;
    }, true);
    target.addEventListener("touchcancel", clear, true);
    target.addEventListener("blur", clear);
    return () => {
      const tap = ready;
      clear(); // a finger still down now belongs to the ordinary sampled path
      return tap ? 1 : 0;
    };
  }
  // Resilient byte loader for lazily fetched web assets (index.wasm itself is Sloppy's: 0.47.0's
  // boot.js retries and resumes it the same way). Tries fast gzipped full-body requests first (waiting for tab visibility + network online
  // between attempts), then falls back to resumable HTTP Range requests (Chromium sends
  // Accept-Encoding: identity whenever Range is set, so 206 Content-Range offsets are raw bytes
  // even behind gzip CDNs). Partial progress is retained across manual retries.
  function createBytesLoader(src, opts = {}) {
    const fetchImpl = opts.fetch || ((u, i) => fetch(u, i));
    const isVisible = opts.isVisible || (() => typeof document === "undefined" || document.visibilityState !== "hidden");
    const isOnline = opts.isOnline || (() => typeof navigator === "undefined" || navigator.onLine !== false);
    const isFileProtocol = opts.isFileProtocol || (() => typeof location !== "undefined" && location.protocol === "file:");
    const onStatus = typeof opts.onStatus === "function" ? opts.onStatus : () => {};
    const maxStreamAttempts = opts.maxStreamAttempts ?? 2;
    const maxRangeRequests = opts.maxRangeRequests ?? 24;
    const maxStalled = opts.maxStalled ?? 6;
    const baseDelayMs = opts.baseDelayMs ?? 1000;
    const maxDelayMs = opts.maxDelayMs ?? 8000;
    const priority = opts.priority || "";
    const fetchWithOpts = (extra) => {
      const init = extra ? { ...extra } : {};
      if (priority) init.priority = priority;
      return Object.keys(init).length ? fetchImpl(src, init) : fetchImpl(src);
    };
    const waitReady = opts.waitReady || ((delayMs) => new Promise((resolve) => {
      if (!isVisible() || !isOnline()) {
        const wake = () => {
          if (!isVisible() || !isOnline()) return;
          if (typeof document !== "undefined") document.removeEventListener("visibilitychange", wake);
          if (typeof window !== "undefined") window.removeEventListener("online", wake);
          setTimeout(resolve, Math.min(delayMs, baseDelayMs));
        };
        if (typeof document !== "undefined") document.addEventListener("visibilitychange", wake);
        if (typeof window !== "undefined") window.addEventListener("online", wake);
        return;
      }
      setTimeout(resolve, delayMs);
    }));
    const isPermanent = (e) => {
      if (!e) return false;
      if (e.permanent) return true;
      if (typeof WebAssembly !== "undefined" && e instanceof WebAssembly.CompileError) return true;
      if (e.httpStatus && e.httpStatus >= 400 && e.httpStatus < 500 && e.httpStatus !== 408 && e.httpStatus !== 429) return true;
      return false;
    };
    const checkOk = (r) => {
      if (!r.ok && r.status !== 206) {
        const err = new Error("could not load " + src + ": " + r.status + " " + r.statusText);
        err.httpStatus = r.status;
        throw err;
      }
      return r;
    };
    const streamOnce = () => Promise.resolve().then(() => fetchWithOpts()).then(checkOk)
      .then((r) => r.arrayBuffer()).then((b) => new Uint8Array(b));
    const state = { buf: null, total: 0, offset: 0, streamAttempts: 0 };
    const reportWait = (e, attempt) => {
      onStatus({
        phase: !isOnline() ? "offline" : !isVisible() ? "paused" : "retrying",
        attempt, loaded: state.offset, total: state.total, error: e
      });
    };
    const rangeDownload = async () => {
      let stalled = 0, reqs = 0;
      while (reqs < maxRangeRequests && stalled < maxStalled) {
        reqs++;
        const prevOffset = state.offset;
        try {
          onStatus({ phase: state.offset > 0 ? "resuming" : "retrying", loaded: state.offset, total: state.total });
          const r = checkOk(await fetchWithOpts({ headers: { Range: "bytes=" + state.offset + "-" } }));
          if (r.status === 206) {
            const cr = (r.headers && typeof r.headers.get === "function" ? r.headers.get("content-range") : "") || "";
            const m = cr.match(/^bytes\s+(\d+)-(\d+)\/(\d+)$/i);
            if (!m || Number(m[1]) !== state.offset || (state.total && Number(m[3]) !== state.total)) {
              state.buf = null; state.total = 0; state.offset = 0;
              throw new Error("unexpected content-range: " + cr);
            }
            state.total = Number(m[3]);
            if (!state.buf) state.buf = new Uint8Array(state.total);
          } else {
            const cl = Number((r.headers && typeof r.headers.get === "function" ? r.headers.get("content-length") : 0) || 0);
            state.buf = cl > 0 ? new Uint8Array(cl) : null;
            state.total = cl;
            state.offset = 0;
          }
          if (!r.body || typeof r.body.getReader !== "function") {
            const ab = await r.arrayBuffer();
            const u8 = new Uint8Array(ab);
            if (r.status === 206 && state.buf) {
              state.buf.set(u8, state.offset);
              state.offset += u8.byteLength;
            } else {
              state.buf = u8; state.offset = u8.byteLength;
              if (!state.total) state.total = u8.byteLength;
            }
            onStatus({ phase: "downloading", loaded: state.offset, total: state.total });
          } else {
            const reader = r.body.getReader();
            const chunks = state.buf ? null : [];
            while (true) {
              const step = await reader.read();
              if (step.done) break;
              const chunk = step.value instanceof Uint8Array ? step.value : new Uint8Array(step.value);
              if (state.buf) {
                if (state.offset + chunk.byteLength > state.buf.byteLength) {
                  const next = new Uint8Array(state.offset + chunk.byteLength);
                  next.set(state.buf.subarray(0, state.offset));
                  state.buf = next;
                }
                state.buf.set(chunk, state.offset);
              } else {
                chunks.push(chunk);
              }
              state.offset += chunk.byteLength;
              onStatus({ phase: "downloading", loaded: state.offset, total: state.total });
            }
            if (!state.buf) {
              state.buf = new Uint8Array(state.offset);
              let pos = 0;
              for (const c of chunks) { state.buf.set(c, pos); pos += c.byteLength; }
            }
          }
          if (state.total > 0 && state.offset < state.total) {
            throw new Error("truncated response (" + state.offset + "/" + state.total + ")");
          }
          const bytes = state.buf;
          state.buf = null; state.offset = 0; state.total = 0;
          return bytes;
        } catch (e) {
          if (isPermanent(e)) throw e;
          stalled = state.offset > prevOffset ? 0 : stalled + 1;
          if (reqs >= maxRangeRequests || stalled >= maxStalled) throw e;
          reportWait(e, reqs);
          const delay = Math.min(maxDelayMs, baseDelayMs * Math.pow(2, Math.max(0, stalled - 1)));
          await waitReady(delay);
        }
      }
      throw new Error("could not finish downloading " + src);
    };
    const load = async () => {
      if (isFileProtocol()) {
        const err = new Error("this page loads its program from " + src.split("?")[0] + " beside it, which a browser does not let a page opened from disk do: put both on a web server (or, to try it, python3 -m http.server in their folder, then http://localhost:8000/), or build it without --wasm-file to have one page that works from disk");
        err.permanent = true;
        throw err;
      }
      while (state.streamAttempts < maxStreamAttempts && state.offset === 0) {
        state.streamAttempts++;
        try {
          if (state.streamAttempts > 1) onStatus({ phase: "retrying", attempt: state.streamAttempts, loaded: 0, total: 0 });
          return await streamOnce();
        } catch (e) {
          if (isPermanent(e)) throw e;
          reportWait(e, state.streamAttempts);
          await waitReady(Math.min(maxDelayMs, baseDelayMs * state.streamAttempts));
        }
      }
      return await rangeDownload();
    };
    return { load, state, isPermanent };
  }
  function createAssetCache(opts = {}) {
    const version = opts.version || "";
    const loaderOpts = opts.loaderOpts || {};
    const isVisible = opts.isVisible || loaderOpts.isVisible || (() => typeof document === "undefined" || document.visibilityState !== "hidden");
    const isOnline = opts.isOnline || loaderOpts.isOnline || (() => typeof navigator === "undefined" || navigator.onLine !== false);
    const prefetchGapMs = opts.prefetchGapMs ?? 120;
    const entries = new Map();
    const resolveUrl = (path) => version ? path + (path.includes("?") ? "&" : "?") + version : path;
    const isPermanent = createBytesLoader("", loaderOpts).isPermanent;
    let fgInflight = 0;
    const prefetchQueue = [];
    const prefetchQueued = new Set();
    const prefetchRetries = new Map();
    const consumed = new Set();
    let prefetchActive = false;
    let prefetchRunning = false;
    let prefetchScheduled = false;
    let prefetchDone = 0;
    let wakeWaiter = null;
    let listenersAttached = false;
    const wakePrefetch = () => {
      const w = wakeWaiter;
      wakeWaiter = null;
      if (w) w();
    };
    const waitWake = () => new Promise((r) => { wakeWaiter = r; });
    const trackFg = (promise) => {
      fgInflight++;
      const done = () => {
        fgInflight = Math.max(0, fgInflight - 1);
        if (fgInflight === 0) wakePrefetch();
      };
      promise.then(done, done);
      return promise;
    };
    const load = (path, extraOpts) => {
      if (!path) return Promise.reject(Object.assign(new Error("empty asset path"), { permanent: true }));
      let entry = entries.get(path);
      if (entry && entry.status === 2 && entry.bytes) return Promise.resolve(entry.bytes);
      if (entry && entry.status === 1 && entry.promise) return trackFg(entry.promise);
      if (!entry) {
        entry = { status: 0, bytes: null, loader: null, promise: null, error: null };
        entries.set(path, entry);
      }
      if (!entry.loader) {
        entry.loader = createBytesLoader(resolveUrl(path), extraOpts ? { ...loaderOpts, ...extraOpts } : loaderOpts);
      }
      entry.status = 1;
      entry.error = null;
      entry.promise = entry.loader.load().then((bytes) => {
        if (entries.get(path) === entry) {
          entry.bytes = bytes;
          entry.status = 2;
          entry.promise = null;
        }
        return bytes;
      }, (e) => {
        if (entries.get(path) === entry) {
          entry.error = e;
          entry.status = -1;
          entry.promise = null;
        }
        throw e;
      });
      return trackFg(entry.promise);
    };
    const prefetchOne = (path) => {
      if (consumed.has(path)) return Promise.resolve();
      let entry = entries.get(path);
      if (entry && (entry.status === 1 || entry.status === 2 || entry.status === -1)) return Promise.resolve();
      if (!entry) {
        entry = { status: 0, bytes: null, loader: null, promise: null, error: null };
        entries.set(path, entry);
      }
      const bgOpts = {
        ...loaderOpts,
        priority: "low",
        maxStreamAttempts: loaderOpts.maxStreamAttempts ?? 2,
        maxStalled: loaderOpts.maxStalled ?? 3,
      };
      entry.loader = createBytesLoader(resolveUrl(path), bgOpts);
      entry.status = 1;
      entry.error = null;
      entry.promise = entry.loader.load().then((bytes) => {
        if (entries.get(path) === entry) {
          entry.bytes = bytes;
          entry.status = 2;
          entry.promise = null;
          prefetchDone++;
        }
        return bytes;
      }, (e) => {
        if (entries.get(path) === entry) {
          entry.promise = null;
          if (isPermanent(e)) {
            entry.error = e;
            entry.status = -1;
          } else {
            entry.status = 0;
            entry.loader = null;
            const tries = (prefetchRetries.get(path) || 0) + 1;
            prefetchRetries.set(path, tries);
            if (prefetchActive && tries <= 2) prefetchQueue.push(path);
          }
        }
      });
      return entry.promise.catch(() => {});
    };
    const drainPrefetch = async () => {
      if (prefetchRunning || !prefetchActive) return;
      prefetchRunning = true;
      try {
        while (prefetchActive && prefetchQueue.length > 0) {
          while (prefetchActive && (fgInflight > 0 || !isVisible() || !isOnline())) {
            await waitWake();
          }
          if (!prefetchActive) break;
          const path = prefetchQueue.shift();
          if (consumed.has(path)) continue;
          const cur = entries.get(path);
          if (cur && (cur.status === 1 || cur.status === 2 || cur.status === -1)) continue;
          await prefetchOne(path);
          if (!prefetchActive || prefetchQueue.length === 0) break;
          if (prefetchGapMs > 0) await new Promise((r) => setTimeout(r, prefetchGapMs));
        }
      } finally {
        prefetchRunning = false;
      }
    };
    const prefetch = (path) => {
      if (!path || consumed.has(path) || prefetchQueued.has(path)) return;
      prefetchQueued.add(path);
      prefetchQueue.push(path);
      if (prefetchActive && !prefetchRunning) drainPrefetch();
    };
    const startPrefetch = () => {
      prefetchActive = true;
      if (!listenersAttached) {
        listenersAttached = true;
        if (typeof document !== "undefined" && typeof document.addEventListener === "function") {
          document.addEventListener("visibilitychange", () => { if (isVisible()) wakePrefetch(); });
        }
        if (typeof window !== "undefined" && typeof window.addEventListener === "function") {
          window.addEventListener("online", () => { if (isOnline()) wakePrefetch(); });
        }
      }
      wakePrefetch();
      drainPrefetch();
    };
    const stopPrefetch = () => {
      prefetchActive = false;
      wakePrefetch();
    };
    const schedulePrefetch = (settleOpts = {}) => {
      if (prefetchScheduled || prefetchActive) return;
      prefetchScheduled = true;
      const minDelayMs = settleOpts.minDelayMs ?? 1500;
      const maxDelayMs = settleOpts.maxDelayMs ?? 4000;
      const calmTarget = settleOpts.calmFrames ?? 10;
      const began = Date.now();
      if (typeof requestAnimationFrame !== "function") {
        setTimeout(() => { if (prefetchScheduled) startPrefetch(); }, minDelayMs);
        return;
      }
      let calm = 0, last = 0;
      const tick = (now) => {
        if (prefetchActive) return;
        const elapsed = Date.now() - began;
        if (last > 0) {
          const dt = now - last;
          if (isVisible() && dt <= 50) calm++;
          else calm = 0;
        }
        last = now;
        if ((elapsed >= minDelayMs && calm >= calmTarget) || elapsed >= maxDelayMs) {
          startPrefetch();
          return;
        }
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    };
    const stats = () => ({
      active: prefetchActive,
      running: prefetchRunning,
      queued: prefetchQueue.length,
      done: prefetchDone,
      fgInflight,
      cached: [...entries.values()].filter((e) => e.status === 2).length,
    });
    const request = (path) => {
      if (!path) return -1;
      const entry = entries.get(path);
      if (entry && (entry.status === 1 || entry.status === 2 || entry.status === -1)) return entry.status;
      load(path).catch(() => {});
      return entries.get(path)?.status ?? 1;
    };
    const status = (path) => entries.get(path)?.status ?? 0;
    const size = (path) => {
      const e = entries.get(path);
      return e && e.status === 2 && e.bytes ? e.bytes.byteLength : 0;
    };
    const copy = (path, dst) => {
      const e = entries.get(path);
      if (!e || e.status !== 2 || !e.bytes || !dst || dst.length !== e.bytes.byteLength) return 0;
      dst.set(e.bytes);
      return e.bytes.byteLength;
    };
    const release = (path) => {
      if (path) consumed.add(path);
      const e = entries.get(path);
      if (e) { e.bytes = null; entries.delete(path); }
    };
    return { load, request, status, size, copy, release, isPermanent, entries, prefetch, startPrefetch, stopPrefetch, schedulePrefetch, notify: wakePrefetch, stats };
  }
  // The loading card's words on a bad connection. Sloppy 0.47.0's `--wasm-file` loader tries a
  // dropped download again itself and tells the page: a `sloppy:loading` event while it does
  // (detail {state: "waiting" (hidden or offline) or "retrying", tries, loaded, total}: the bytes
  // kept by a resumed download), and once it gives up a cancelable `sloppy:error` whose retry()
  // goes on from the bytes kept (0.47.1). A lazily fetched asset's loader (createBytesLoader) says
  // the same with its phases; a scenario's bake that gave up is reported the same way (waitForBake).
  // While any retry waits for the button, the calm words and the button stay.
  // ui: note(text, showRetry) sets the card's line, drop() takes the card away, shown() whether it
  // is up; isOnline() for tests.
  const LOAD_FAILED = "Could not finish loading the game. Check your connection and try again.";
  function loadingEvents(ui) {
    const isOnline = ui.isOnline || (() => typeof navigator === "undefined" || navigator.onLine !== false);
    let pending = [];
    const pct = (loaded, total) => total > 0 ? " (" + Math.min(99, Math.floor(100 * loaded / total)) + "%)" : "";
    const status = (state, loaded = 0, total = 0) => {
      if (!ui.shown()) return false;
      if (pending.length) return true;
      const p = pct(loaded, total);
      if (state === "waiting") ui.note((isOnline() ? "Resuming download…" : "Waiting for connection…") + p, false);
      else ui.note((loaded > 0 ? "Connection interrupted — resuming…" : "Connection interrupted — retrying…") + p, false);
      return true;
    };
    // (a sloppy:loading event)
    const loading = (ev) => {
      const s = ev.detail || {};
      if (status(s.state, s.loaded, s.total)) ev.preventDefault();
    };
    // (createBytesLoader's onStatus: its waits and retries; its progress while downloading, a
    // small file beside the module, is left out)
    const bytes = (s) => s.phase !== "downloading" && status(s.phase === "offline" || s.phase === "paused" ? "waiting" : "retrying", s.loaded, s.total);
    // (a sloppy:error event: one that can be tried again keeps the card, with its button; any other
    // is a real error, shown by #log, so the card goes)
    const error = (ev) => {
      if (ui.shown() && typeof ev.retry === "function") {
        ev.preventDefault();
        pending.push(ev.retry);
        ui.note(LOAD_FAILED, true);
        return;
      }
      ui.drop();
    };
    // (the card's "Try again")
    const tryAgain = () => {
      if (!pending.length) return;
      const retries = pending;
      pending = [];
      ui.note("Retrying…", false);
      for (const retry of retries) retry();
    };
    return { loading, bytes, error, tryAgain };
  }
  // A scenario link (?AEGEAN_SCENARIO=strait and the other six) starts in that scenario, its opening
  // read from a bake fetched beside index.wasm (lazy/openings/): bake() starts the fetch, called at
  // once so the bake comes beside the module, and sl.beforeRun (Sloppy 0.47.1) holds the program's
  // start until it has. The promise given never fails (beforeRun reports a failed one with no
  // retry): a bake that fails for good (a 404) lets the game make the opening itself; one whose
  // download gave up is reported as Sloppy reports its own module, report(text, retry), and the
  // promise waits on until a retry brings the bake.
  function waitForBake(sl, bake, opts = {}) {
    const isPermanent = opts.isPermanent || (() => false);
    let resolve = null;
    const ready = new Promise((r) => { resolve = r; });
    const wait = (p) => p.then(resolve, (e) => {
      if (isPermanent(e)) { resolve(null); return; }
      sl.report("could not download the scenario: " + sl.errorText(e), () => wait(bake()));
    });
    wait(bake());
    sl.beforeRun(ready);
    return ready;
  }
  root.AegeanWeb = { watchQuickTaps, specializeUniforms, chooseTier, QUALITY_MODES, QUALITY_MAX_PIXELS, cappedSize, resolutionPlan, livingStoreEncode, livingStoreDecode, installLivingStorage, createBytesLoader, createAssetCache, loadingEvents, waitForBake, LOAD_FAILED };
  if (typeof module !== "undefined") module.exports = root.AegeanWeb;
  if (typeof Storage !== "undefined") installLivingStorage(Storage.prototype);
  if (typeof WebGL2RenderingContext === "undefined") return;
  sloppy.env.__aegean_quick_tap = watchQuickTaps(window);
  const mobile = navigator.userAgentData?.mobile || /Android|iPhone|iPad/i.test(navigator.userAgent) ||
    (navigator.maxTouchPoints > 1 && Math.min(screen.width, screen.height) <= 1024);
  const query = new URLSearchParams(location.search);
  const override = [...query].find(([k]) => k.toUpperCase() === "AEGEAN_QUALITY")?.[1];
  // Requesting MSAA is expensive on tiled phone GPUs. This changes the context
  // creation request only; no extra context or render target is allocated.
  const getContext = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (kind, options) {
    if (kind === "webgl2" && (override === "low" || override === "phone" || (mobile && override !== "high")))
      options = {...options, antialias:false};
    return getContext.call(this, kind, options);
  };
  let sceneScale = 1;
  let setQualityImpl = null;
  let manualQuality = false;
  sloppy.env.__aegean_set_quality = (mode) => {
    if (setQualityImpl) setQualityImpl(mode);
  };
  // (the automatic step down for phones on the default phone tier, above)
  const STEP_DOWN_KEY = "aegean-quality-step-down", FRAMES_SETTLE_MS = 3000, FRAMES_WATCHED = 150, FRAMES_LONG_MS = 45;
  // The phone's Back gesture closes the panel on top, as Escape does, instead of leaving the game:
  // while the game has a panel open (it says so every frame) the page keeps a history entry of its
  // own, and Back, which takes it, becomes an Escape and puts it back. With nothing open, Back
  // leaves the page as usual.
  let panelOpen = false, guarded = false;
  sloppy.env.__aegean_panel_open = (on) => {
    panelOpen = !!on;
    if (panelOpen && !guarded) { history.pushState({aegeanPanel: true}, ""); guarded = true; }
  };
  window.addEventListener("popstate", () => {
    guarded = false;
    if (!panelOpen) return;
    window.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", code: "Escape"}));
    requestAnimationFrame(() => requestAnimationFrame(() => window.dispatchEvent(new KeyboardEvent("keyup", {key: "Escape", code: "Escape"}))));
  });
  sloppy.env.__aegean_scene_scale = () => sceneScale;
  sloppy.env.__aegean_quality = () => {
    const canvas = document.querySelector("canvas"), gl = canvas.getContext("webgl2");
    const debug = gl.getExtension("WEBGL_debug_renderer_info");
    let stepDown = false;
    try { stepDown = localStorage.getItem(STEP_DOWN_KEY) === "1"; } catch (e) {}
    const device = {override, mobile, stepDown, textureLimit:gl.getParameter(gl.MAX_TEXTURE_SIZE),
      fragmentLimit:gl.getParameter(gl.MAX_FRAGMENT_UNIFORM_VECTORS),
      renderer:debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)};
    const autoTier = chooseTier(device);
    let activeTier = autoTier;
    let autoMaxPixels = QUALITY_MAX_PIXELS[autoTier];
    let maxPixels = autoMaxPixels;
    const originalFit = sloppy.res.fit;
    const fit = () => {
      originalFit();
      const plan = resolutionPlan(canvas.width,canvas.height,canvas.clientWidth,canvas.clientHeight,
        window.devicePixelRatio || 1,maxPixels,mobile);
      sceneScale = plan.scale;
      const [w,h] = plan.display;
      if (canvas.width !== w) canvas.width = w;
      if (canvas.height !== h) canvas.height = h;
      root.AegeanWeb.resolution = plan;
    };
    const publishQuality = () => {
      root.AegeanWeb.quality = {
        tier: activeTier === 3 ? 2 : activeTier,
        mode: QUALITY_MODES[activeTier],
        quarterClouds: activeTier === 3,
        maxPixels,
        forced: manualQuality ? QUALITY_MODES[activeTier] : null,
        ...device
      };
      console.info("Aegean render quality", JSON.stringify(root.AegeanWeb.quality));
    };
    setQualityImpl = (mode) => {
      manualQuality = mode >= 0 && mode < QUALITY_MAX_PIXELS.length;
      activeTier = manualQuality ? mode : autoTier;
      maxPixels = manualQuality ? QUALITY_MAX_PIXELS[activeTier] : autoMaxPixels;
      fit();
      publishQuality();
    };
    sloppy.res.fit = fit;
    window.addEventListener("resize", fit);
    window.visualViewport?.addEventListener("resize", fit);
    fit();
    publishQuality();
    // A phone given the default phone tier by itself watches its first seconds once the title shows:
    // frames running long (median over FRAMES_LONG_MS) take the scene to low's pixel budget at once,
    // and if they still run long, the next visit starts on low. An explicit AEGEAN_QUALITY is left alone.
    if (mobile && autoTier === 3 && !override) {
      let since = -1, gaps = [], last = 0, stage = 0;
      const median = (a) => { const b = [...a].sort((x, y) => x - y); return b[b.length >> 1]; };
      const watch = (now) => {
        if (manualQuality) return;
        if (last > 0 && since >= 0 && now - since > FRAMES_SETTLE_MS) gaps.push(now - last);
        last = now;
        if (since < 0 && !document.getElementById("aegean-loading")) since = now;
        if (gaps.length >= FRAMES_WATCHED) {
          const m = median(gaps); gaps = []; since = now;
          if (m > FRAMES_LONG_MS && stage === 0) {
            stage = 1; autoMaxPixels = 230400; maxPixels = 230400; fit(); root.AegeanWeb.quality.maxPixels = maxPixels;
            console.info(`Aegean render quality: frames ran long (median ${m.toFixed(0)} ms): scene pixels lowered`);
          } else if (m > FRAMES_LONG_MS && stage === 1) {
            stage = 2;
            try { localStorage.setItem(STEP_DOWN_KEY, "1"); } catch (e) {}
            console.info(`Aegean render quality: frames still long (median ${m.toFixed(0)} ms): low from the next visit`);
          } else stage = 3;
        }
        if (stage < 2) requestAnimationFrame(watch);
      };
      requestAnimationFrame(watch);
    }
    return autoTier;
  };
  // The phone's gyroscope, for fine aiming by tilting it (as Breath of the Wild's bow did): its
  // turning, from the deviceorientation readings (see below), integrated into degrees about the SCREEN's
  // axes (whichever way up the phone is held), handed over and cleared each frame. iOS asks for
  // permission, and only in answer to a tap: asked at the next touch after the option is turned on.
  {
    let started = false, pendingAsk = false, dx = 0, dy = 0, live = false;
    // (from the phone's orientation, which every browser letters the same way: alpha about z,
    // beta about x, gamma about y, applied Z-X'-Y''. The turn between two readings, in the phone's
    // own axes, comes from the two rotations, so no letters for rates are trusted (browsers
    // disagree on those) and holding the phone upright is no trouble.)
    let prev = null;
    const matrix = (a, b, g) => {
      const d = Math.PI / 180, ca = Math.cos(a*d), sa = Math.sin(a*d), cb = Math.cos(b*d), sb = Math.sin(b*d), cg = Math.cos(g*d), sg = Math.sin(g*d);
      return [ca*cg - sa*sb*sg, -cb*sa, ca*sg + cg*sa*sb,
              cg*sa + ca*sb*sg,  ca*cb, sa*sg - ca*cg*sb,
              -cb*sg,            sb,    cb*cg];
    };
    const onMotion = e => {
      if (e.alpha == null || e.beta == null || e.gamma == null) return;
      const R = matrix(e.alpha, e.beta, e.gamma);
      live = true;
      if (!prev) { prev = R; return; }
      // (dR = prev^T R: the turn since the last reading, in the phone's frame)
      const P = prev;
      const m = (i, j) => P[0*3+i]*R[0*3+j] + P[1*3+i]*R[1*3+j] + P[2*3+i]*R[2*3+j];
      const k = 180 / Math.PI;
      const rx = (m(2,1) - m(1,2)) * 0.5 * k, ry = (m(0,2) - m(2,0)) * 0.5 * k;
      prev = R;
      if (Math.abs(rx) > 20 || Math.abs(ry) > 20) return;   // (a jump: the compass correcting itself)
      const ang = (screen.orientation && screen.orientation.angle) || window.orientation || 0;
      // (right-handed: +x tips the back up, +y turns the back to the left. The aim turns with the
      // phone about the SCREEN's axes as it is held; a twist in the screen's own plane does nothing)
      let up, right;
      switch (((ang % 360) + 360) % 360) {
        case 90: up = -ry; right = -rx; break;      // (the top to the left)
        case 180: up = -rx; right = ry; break;
        case 270: up = ry; right = rx; break;       // (the top to the right)
        default: up = rx; right = -ry;
      }
      dx += right; dy += up;
    };
    const go = () => { if (!started) { window.addEventListener("deviceorientation", onMotion); started = true; } };
    // (listen at once: Android's browsers send the readings without asking. Where the browser has
    // a permission to ask for (Safari, and newer Chrome and Firefox), ask now, and if that needs a
    // tap, ask again at the next one, caught before the game's own touch handling can stop it)
    const ask = () => {
      const D = window.DeviceOrientationEvent;
      if (!D || typeof D.requestPermission !== "function") return;
      D.requestPermission().then(r => { if (r !== "granted") pendingAsk = true; }).catch(() => { pendingAsk = true; });
    };
    const onTouch = () => { if (pendingAsk && !live) { pendingAsk = false; ask(); } };
    window.addEventListener("touchend", onTouch, {capture: true});
    window.addEventListener("click", onTouch, {capture: true});
    sloppy.env.__aegean_motion_start = () => { go(); ask(); };
    sloppy.env.__aegean_motion_live = () => live ? 1 : 0;
    sloppy.env.__aegean_motion_x = () => { const v = dx; dx = 0; return v; };
    sloppy.env.__aegean_motion_y = () => { const v = dy; dy = 0; return v; };
  }
  // In full screen a phone hides its navigation bar, and with it the little rotate button Android
  // offers when auto-rotate is off and the phone is turned. So the page offers its own: when the
  // phone has been held the other way for a moment, a rotate button shows in the corner; tapping it
  // turns the screen that way and keeps it there (till the phone is turned and it's tapped again).
  {
    let held = null, since = 0, button = null, hideAt = 0;
    const physical = g => {
      if (Math.abs(g.x) > Math.abs(g.y) + 2.5) return g.x > 0 ? "landscape-primary" : "landscape-secondary";
      if (Math.abs(g.y) > Math.abs(g.x) + 2.5 && g.y > 0) return "portrait-primary";
      return null;
    };
    const current = () => (screen.orientation && screen.orientation.type) || "";
    const make = () => {
      button = document.createElement("button");
      button.textContent = "\u27F3";
      button.setAttribute("aria-label", "Rotate the screen");
      Object.assign(button.style, {position:"fixed", right:"18px", bottom:"18px", width:"52px", height:"52px",
        borderRadius:"26px", border:"2px solid rgba(255,248,230,0.7)", background:"rgba(16,20,30,0.6)",
        color:"#fff8e6", fontSize:"30px", lineHeight:"46px", padding:"0", zIndex:"10", display:"none"});
      button.addEventListener("click", e => {
        e.stopPropagation();
        if (held && screen.orientation && screen.orientation.lock) screen.orientation.lock(held).catch(() => {});
        button.style.display = "none";
      });
      document.body.appendChild(button);
    };
    window.addEventListener("devicemotion", e => {
      const g = e.accelerationIncludingGravity;
      if (!g || g.x == null || !document.fullscreenElement) { if (button) button.style.display = "none"; return; }
      const p = physical(g), now = performance.now();
      if (p !== held) { held = p; since = now; }
      const differs = held && held.split("-")[0] !== current().split("-")[0];
      if (!button) make();
      if (differs && now - since > 600 && button.style.display === "none") { button.style.display = "block"; hideAt = now + 5000; }
      if ((!differs || now > hideAt) && button.style.display !== "none") button.style.display = "none";
    });
  }
  const proto = WebGL2RenderingContext.prototype;
  const shaderSource = proto.shaderSource, uniformLocation = proto.getUniformLocation;
  const attachShader = proto.attachShader, linkProgram = proto.linkProgram;
  const getShaderParameter = proto.getShaderParameter, getProgramParameter = proto.getProgramParameter;
  // Querying COMPILE_STATUS before LINK_STATUS forces ANGLE to compile individual GLSL stages
  // instead of hitting Chrome's linked program binary cache. Defer COMPILE_STATUS until
  // LINK_STATUS runs; real compile errors still fail LINK_STATUS and log full info in progFinish.
  const progShaders = new WeakMap();
  const deferCompile = new WeakSet();
  const linkBatch = new WeakMap();
  const flushLinks = (gl) => {
    const state = linkBatch.get(gl);
    if (!state || state.count === 0) return;
    state.count = 0;
    if (typeof gl.flush === "function") { try { gl.flush(); } catch (e) {} }
  };
  proto.shaderSource = function (shader, source) {
    return shaderSource.call(this, shader, specializeUniforms(source));
  };
  proto.getUniformLocation = function (program, name) {
    return uniformLocation.call(this, program, name.replace(/^u\./, "aegean_u_"));
  };
  proto.attachShader = function (program, shader) {
    let list = progShaders.get(program);
    if (!list) { list = []; progShaders.set(program, list); }
    list.push(shader);
    return attachShader.call(this, program, shader);
  };
  proto.linkProgram = function (program) {
    const list = progShaders.get(program);
    if (list) for (let i = 0; i < list.length; i++) deferCompile.add(list[i]);
    const out = linkProgram.call(this, program);
    // Even without KHR_parallel_shader_compile, ANGLE compiles queued linkProgram calls
    // across GPU worker threads once flushed to the GPU process. Flush in small batches
    // and at the microtask boundary so pre-started shaders compile in parallel while CPU
    // startup work continues.
    let state = linkBatch.get(this);
    if (!state) { state = {count: 0, queued: false}; linkBatch.set(this, state); }
    if (++state.count >= 12) flushLinks(this);
    else if (!state.queued) {
      state.queued = true;
      Promise.resolve().then(() => { state.queued = false; flushLinks(this); });
    }
    return out;
  };
  proto.getShaderParameter = function (shader, pname) {
    if (pname === 0x8B81 && deferCompile.has(shader)) return true;
    return getShaderParameter.call(this, shader, pname);
  };
  proto.getProgramParameter = function (program, pname) {
    if (pname === 0x8B82) {
      const list = progShaders.get(program);
      if (list) {
        for (let i = 0; i < list.length; i++) deferCompile.delete(list[i]);
        progShaders.delete(program);
      }
    }
    return getProgramParameter.call(this, program, pname);
  };
})(globalThis);

// Game slot storage (independent of graphics).
// Three complete slots need more than localStorage's UTF-16 quota. IndexedDB stores raw
// compressed bytes, with each header/body pair committed by one atomic transaction.
(function(root) {
  class GameSlotStore {
    constructor(idb, name="aegean-skies-game-v1") { this.idb=idb; this.name=name; this.db=null; this.headers=new Map(); }
    async open() {
      if (!this.idb) throw Error("This browser cannot keep game slots (IndexedDB unavailable).");
      this.db=await new Promise((resolve,reject)=>{
        const r=this.idb.open(this.name,1);
        r.onupgradeneeded=()=>{r.result.createObjectStore("headers");r.result.createObjectStore("banks");};
        r.onerror=()=>reject(r.error); r.onblocked=()=>reject(Error("Close the other game tab to open saved games."));
        r.onsuccess=()=>resolve(r.result);
      });
      this.db.onversionchange=()=>{this.db.close();this.db=null;};
      const tx=this.db.transaction("headers","readonly"), store=tx.objectStore("headers");
      const [keys,values]=await Promise.all([this.request(store.getAllKeys()),this.request(store.getAll())]);
      this.headers=new Map(keys.map((k,i)=>[k,values[i]]));
    }
    request(r) { return new Promise((resolve,reject)=>{r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);}); }
    key(slot,bank) { if(!Number.isInteger(slot)||slot<0||slot>2||bank<0||bank>1)throw Error("Invalid game slot.");return `${slot}:${bank}`; }
    header(slot,bank) {
      const key=this.key(slot,bank);
      if (!this.headers.has(key)) return "";
      const text=this.headers.get(key)?.text;
      return typeof text==="string" && text.length && text.length<=8000000 ? text : "?";
    }
    async read(slot) {
      const tx=this.db.transaction(["banks","headers"],"readonly");
      return Promise.all([0,1].map(async bank=>{
        const key=this.key(slot,bank);
        const [record,meta]=await Promise.all(["banks","headers"].map(name=>this.request(tx.objectStore(name).get(key))));
        if(record===undefined && meta===undefined) {
          this.headers.delete(key);
          return undefined;
        }
        // The transaction counter belongs to the header index. A damaged bank
        // must not prevent a compare-and-swap write from replacing that bank.
        const generation=Number.isSafeInteger(meta?.generation) && meta.generation>=0 ? meta.generation : 0;
        const text=typeof record?.text==="string" && record.text.length && record.text.length<=8000000 ? record.text : "?";
        const body=record?.body instanceof ArrayBuffer && record.body.byteLength<=16000000 ? record.body : new ArrayBuffer(0);
        this.headers.set(key,{text,generation});
        return {text,body,generation};
      }));
    }
    async write(slot,bank,text,body,generation,expected) {
      const key=this.key(slot,bank);
      if(typeof text!=="string" || text.length>8000000 || !(body instanceof Uint8Array) || !body.length || body.length>16000000)throw Error("Saved game exceeds storage bounds.");
      const value={text,body:body.slice().buffer,generation};
      await new Promise((resolve,reject)=>{
        const tx=this.db.transaction(["headers","banks"],"readwrite"), h=tx.objectStore("headers");
        let count=0, current=0, failure=null;
        for(let b=0;b<2;b++) {
          const r=h.get(this.key(slot,b));
          r.onsuccess=()=>{
            const g=r.result?.generation;
            if(Number.isSafeInteger(g) && g>=0)current=Math.max(current,g);
            if(++count!==2)return;
            if(current!==expected){failure=Error("Another tab changed this slot; reload it before saving.");tx.abort();return;}
            try {tx.objectStore("banks").put(value,key);h.put({text,generation},key);}
            catch(e){failure=e;try{tx.abort();}catch{}}
          };
        }
        tx.oncomplete=()=>resolve(); tx.onabort=()=>reject(failure||tx.error||Error("Game save was not committed."));tx.onerror=()=>{};
      });
      this.headers.set(key,{text,generation});
    }
    async delete(slot) {
      await new Promise((resolve,reject)=>{
        const tx=this.db.transaction(["headers","banks"],"readwrite");
        for(let b=0;b<2;b++)for(const name of ["headers","banks"])tx.objectStore(name).delete(this.key(slot,b));
        tx.oncomplete=()=>resolve();tx.onabort=()=>reject(tx.error||Error("Game slot was not deleted."));tx.onerror=()=>{};
      });
      for(let b=0;b<2;b++)this.headers.delete(this.key(slot,b));
    }
  }
  root.AegeanSlots={GameSlotStore};
  if(typeof module!=="undefined")module.exports.GameSlotStore=GameSlotStore;
  if(typeof sloppy==="undefined")return;
  const store=new GameSlotStore(root.indexedDB), enc=new TextEncoder();
  let state=0, buffers=[], error="";
  function start(work) {
    if(state===1)return;
    state=1;buffers=[];error="";
    Promise.resolve().then(work).then(()=>{state=2;},e=>{error=String(e?.message||e);state=-1;});
  }
  function copy(value,p,n){const dst=sloppy.bytes(p,n);if(dst.length!==value.length)throw Error("Save bridge length mismatch.");dst.set(value);}
  sloppy.env.aegean_slots_open=()=>start(()=>store.open());
  sloppy.env.aegean_slots_status=()=>BigInt(state);
  sloppy.env.aegean_slots_generation=(slot,bank)=>BigInt(store.headers.get(store.key(Number(slot),Number(bank)))?.generation || 0);
  sloppy.env.aegean_slots_header_size=(slot,bank)=>BigInt(enc.encode(store.header(Number(slot),Number(bank))).length);
  sloppy.env.aegean_slots_header_copy=(slot,bank,p,n)=>copy(enc.encode(store.header(Number(slot),Number(bank))),p,n);
  sloppy.env.aegean_slots_read=slot=>start(async()=>{
    const banks=await store.read(Number(slot));
    buffers=banks.flatMap(v=>v?[enc.encode(v.text),new Uint8Array(v.body)]:[new Uint8Array(),new Uint8Array()]);
  });
  sloppy.env.aegean_slots_write=(slot,bank,generation,expected,p,n,b,k)=>{
    const text=sloppy.text(p,n), body=sloppy.bytes(b,k).slice();
    start(()=>store.write(Number(slot),Number(bank),text,body,Number(generation),Number(expected)));
  };
  sloppy.env.aegean_slots_delete=slot=>start(()=>store.delete(Number(slot)));
  sloppy.env.aegean_slots_size=index=>BigInt((Number(index)===4?enc.encode(error):buffers[Number(index)]||[]).length);
  sloppy.env.aegean_slots_copy=(index,p,n)=>copy(Number(index)===4?enc.encode(error):buffers[Number(index)]||new Uint8Array(),p,n);
  sloppy.env.aegean_slots_release=()=>{buffers=[];};
})(typeof globalThis!=="undefined"?globalThis:this);
// The loading propeller (docs/glossary: Loading propeller). An engine running up, holding at full,
// easing back to the edge of the disc, and down to idle again, every eight seconds, drawn in the
// in-game propeller's own regimes (src/prop_disc.jo): solid blades turning, a pale disc coming in
// over them, then the pencil arcs in bands that precess by prop_band_speed: slowly at full power,
// fast near the hand-over from the blades. The same timetable, shapes and arcs as the game's own
// loader (src/title_screen.jo draw_loading_propeller): 160 stops a cycle, linear between them.
// In the page each layer is its own composited element animated only by CSS transform and opacity
// keyframes, so it keeps turning while the main thread is blocked (the module compiling, the world
// being built).
(function (root) {
  const CYCLE = 8.0, STOPS = 160, R = 34.0, HUB = 4.5;
  // (rpm in the game's shaft rad/s, at these times, eased between)
  const RUN = [[0, 8], [0.8, 8], [2.6, 78], [4.2, 78], [5.6, 46], [6.6, 46], [8, 8]];
  // (the rim highlight's own turn: a steady fraction of the shaft's, a sheen sliding round the rim)
  const RIM_RATE = 0.06;
  const BLADES_BELOW = 40, DISC_FROM = 16, DISC_FULL = 50, STREAK_FROM = 26, STREAK_FULL = 64, TOP = 78, HOLD = 2.0;
  const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const rpmAt = (t) => {
    for (let i = 1; i < RUN.length; i++) if (t <= RUN[i][0]) {
      const [t0, r0] = RUN[i - 1], [t1, r1] = RUN[i];
      return r0 + (r1 - r0) * smooth(t0, t1, t);
    }
    return RUN[RUN.length - 1][1];
  };
  // (src/prop_disc.jo prop_band_speed, line for line)
  const bandSpeed = (rpm) => {
    if (rpm <= BLADES_BELOW) return rpm;
    const x = Math.min(1, Math.max(0, (TOP - rpm) / (TOP - BLADES_BELOW)));
    const k = 0.7, TAU = Math.PI * 2;
    const u = 0.03 + (2.0 + Math.acos(-k) / TAU - 0.03) * x;
    const th = u * TAU;
    let shape = Math.atan2(k * Math.sin(th), 1 + k * Math.cos(th)) / Math.asin(k);
    let e = Math.min(1, Math.max(0, x / 0.2)); e = e * e * (3 - 2 * e);
    const g = 1 + HOLD * e;
    shape = Math.tanh(g * shape) / Math.tanh(g);
    let r = Math.min(1, Math.max(0, x / 0.35)); r = r * r * (3 - 2 * r);
    return (5 + (BLADES_BELOW - 5) * r) * shape;
  };
  // The timetable: for each stop, the blades' and the bands' angles (degrees, clockwise; each
  // cycle closing on itself, a two-bladed prop being the same every half turn) and the layers'
  // opacities.
  const table = () => {
    const out = [], n = 2400, dt = CYCLE / n;
    let blade = 0, band = 0, rim = 0;
    const raw = [];
    for (let i = 0; i <= n; i++) {
      const t = i * dt, rpm = rpmAt(t);
      raw.push([blade, band, rpm, rim]);
      blade += rpm * dt; band += bandSpeed(rpm) * dt; rim += RIM_RATE * rpm * dt;
    }
    const close = (total) => { const half = Math.PI; return Math.round(total / half) * half - total; };
    const fixBlade = close(raw[n][0]), fixBand = close(raw[n][1]), fixRim = close(raw[n][3]);
    for (let s = 0; s <= STOPS; s++) {
      const i = Math.round(s * n / STOPS), [b0, d0, rpm, r0] = raw[i], f = i / n;
      out.push({
        blade: (b0 + fixBlade * f) * 180 / Math.PI,
        band: (d0 + fixBand * f) * 180 / Math.PI,
        rim: (r0 + fixRim * f) * 180 / Math.PI,
        blades: 1 - smooth(BLADES_BELOW - 4, BLADES_BELOW + 4, rpm),
        disc: smooth(DISC_FROM, DISC_FULL, rpm),
        arcs: smooth(STREAK_FROM, STREAK_FULL, rpm),
        rpm
      });
    }
    return out;
  };
  // (src/prop_disc.jo _disc_hash)
  const hash = (x) => { const v = Math.sin(x * 12.9898) * 43758.547; return v - Math.floor(v); };
  // One drawing's pencil arcs, as the game draws them: per blade a band of short arcs about the
  // hub, each of random length and offset, a few left out. [radius, from, to] in radians clockwise
  // from straight up.
  const arcs = (variant) => {
    const list = [], dr = 3.0, r0 = HUB + 2.5;
    for (let k = 0; k < 2; k++) {
      const s = variant * 17.3 + 7.13 * k, axis = k * Math.PI;
      for (let j = 0; r0 + (j + 1) * dr < R; j++) {
        const hs = s + j * 1.37;
        if (hash(hs + 3.3) <= 0.12) continue;
        const rr = r0 + (j + 0.5) * dr + 0.3 * dr * (hash(hs) - 0.5);
        const w = (0.12 + 0.10 * rr / R) * R;
        const centre = (hash(hs + 1.1) - 0.5) * w * 0.9;
        const reach = w * (0.25 + 0.9 * hash(hs + 2.2));
        list.push([rr, axis + (centre - reach) / rr, axis + (centre + reach) / rr]);
      }
    }
    return list;
  };
  // (the disc's rim highlight: two bright arcs, opposite, turning at their own rate, RIM_RATE)
  const RIM = [0, Math.PI].map((k) => [k + Math.PI / 4 - 0.6, k + Math.PI / 4 + 0.6]);
  root.AegeanLoadingProp = { table, arcs, rpmAt, bandSpeed, hash, CYCLE, STOPS, R, HUB, RIM };
  if (typeof module !== "undefined") module.exports.AegeanLoadingProp = root.AegeanLoadingProp;
})(typeof globalThis !== "undefined" ? globalThis : this);

// The title screen (src/title_screen.jo, aegean.jo title_wanted). A page whose URL stages a
// capture (any AEGEAN_ option but quality, touch and title) starts straight in the game, as the
// native runs with those environment variables do. While the module loads and the world is built
// (long steps the page cannot draw during), the page shows a small propeller turning on the
// title's dusk colour, no words, turned by the compositor. The game then reports its own
// preparation as a ring filling round it, and takes the card away when the title has drawn its
// first frame; without the title, at the game's first frame.
(function (root) {
  if (typeof sloppy === "undefined" || typeof location === "undefined") return;
  // (Sloppy 0.34.1's own "loading..." words: nothing before the title has words)
  if (typeof document !== "undefined") document.getElementById("sloppy-loading")?.remove();
  const keys = [...new URLSearchParams(location.search)].map(([k, v]) => [k.toUpperCase(), v]);
  const title = keys.find(([k]) => k === "AEGEAN_TITLE")?.[1];
  const staged = keys.some(([k]) => k.startsWith("AEGEAN_") && !["AEGEAN_QUALITY", "AEGEAN_TOUCH", "AEGEAN_TITLE"].includes(k));
  sloppy.env.__aegean_staged = () => staged ? 1 : 0;
  let card = null;
  // Ordinary visits never load the recorder, inspect storage or contact
  // a room. The private link carries its invitation after the #.
  const invitation = /^#report=([A-Z0-9]{8})\.([0-9a-f]{64})$/.exec(location.hash || "");
  let recorder;
  sloppy.env.__aegean_memo_enabled = () => invitation ? 1 : 0;
  sloppy.env.__aegean_memo_ticket = () => recorder?.ticket?.() || 0;
  sloppy.env.__aegean_memo_snapshot = (ticket, p, n) => {
    // Take a copy before the next game frame can reuse the writer's memory.
    let bytes;
    try { if (n > 0 && n <= 80000000) bytes = sloppy.bytes(p, n).slice(); }
    catch { /* A memory-constrained tab can still send the voice. */ }
    recorder?.checkpoint?.(ticket, bytes);
  };
  sloppy.env.__aegean_memo_motion = (...sample) => recorder?.motion?.(...sample);
  sloppy.env.__aegean_memo_pending = () => (recorder?.pending() ? 1 : 0) | (recorder?.live?.() ? 2 : 0);
  sloppy.env.__aegean_memo_view = (p, n) => {
    // Copy the readings before returning the string to the game. The
    // frame is complete in the microtask, before WebGL presents it.
    const state = sloppy.text(p, n);
    queueMicrotask(() => recorder?.frame(state));
  };
  sloppy.env.__aegean_shown = () => {
    if (card) { card.remove(); card = null; }
    if (!invitation) return;
    const version = /(?:^|&)v=([0-9a-z]+)/i.exec(wasmVersion)?.[1] || "1";
    const ui = import("./memo.js?v=" + version);
    const queue = import("./memo-queue.js?v=" + version);
    Promise.all([ui, queue]).then(([{ mountRecorder }, { outbox }]) => {
      recorder = mountRecorder(document.getElementById("sloppy-canvas"), invitation[1], invitation[2], version, outbox);
    }).catch(() => {
      const notice = document.createElement("div");
      notice.textContent = "Voice reports unavailable. Reload to try again.";
      notice.style.cssText = "position:fixed;top:8%;left:50%;transform:translateX(-50%);background:#152530ed;color:#fff4dc;padding:10px 16px;border-radius:8px;z-index:15;pointer-events:none";
      document.body.append(notice);
      setTimeout(() => notice.remove(), 9000);
    });
  };
  // (while the game prepares the world before its title: which step, and how far, 0..1: the ring fills)
  sloppy.env.__aegean_progress = (stage, fraction) => {
    if (!card) return;
    if (noteEl && noteEl.textContent) setNote("", false);   // (the program runs: any "Retrying…" is over)
    const f = Math.max(0, Math.min(1, Number(fraction)));
    card.querySelector(".fill").setAttribute("stroke-dashoffset", String(251.3 * (1 - f)));
  };
  const wanted = title !== undefined ? title !== "0" : !staged;
  let noteEl = null, retryBtn = null;
  if (wanted && typeof document !== "undefined" && document.title === "Aegean Skies" && document.body) {
    // The loading propeller (above), small and centred on the dusk, no words while healthy; a faint
    // ring round it fills as the game reports its preparation. Every layer its own element, so the
    // compositor turns and fades it alone. On a dropped or slow connection a calm status line and
    // retry control appear beneath the propeller instead of dropping to a raw error log.
    const P = root.AegeanLoadingProp, rows = P.table();
    const pct = (s) => (100 * s / P.STOPS).toFixed(3) + "%";
    const frames = (name, f) => "@keyframes " + name + "{" + rows.map((r, s) => pct(s) + "{" + f(r) + "}").join("") + "}";
    const blade = "M0,-3 C5,-6 7,-22 2,-33 C1,-35 -1,-35 -2,-33 C-7,-22 -5,-6 0,-3 Z";
    const at = (r, a) => (r * Math.sin(a)).toFixed(2) + "," + (-r * Math.cos(a)).toFixed(2);
    const arcPaths = (v) => P.arcs(v).map(([r, a0, a1]) => '<path d="M' + at(r, a0) + 'A' + r.toFixed(2) + ',' + r.toFixed(2) + ' 0 0 1 ' + at(r, a1) + '"/>').join("");
    const layer = (cls, inner) => '<div class="' + cls + '"><svg viewBox="-44 -44 88 88">' + inner + '</svg></div>';
    card = document.createElement("div");
    card.id = "aegean-loading";
    card.setAttribute("role", "progressbar");
    card.setAttribute("aria-label", "Loading");
    const ease = " " + P.CYCLE + "s linear infinite";
    card.innerHTML = '<style>#aegean-loading{position:fixed;inset:0;z-index:5;background:#131a26;display:flex;flex-direction:column;align-items:center;' +
      'justify-content:center;gap:18px;font:400 14px/1.4 system-ui,-apple-system,sans-serif;color:rgba(240,232,210,.78);text-align:center;padding:24px}' +
      '#aegean-loading .stage{position:relative;width:88px;height:88px;flex:0 0 auto}' +
      '#aegean-loading .stage>div,#aegean-loading .stage>svg,#aegean-loading .band>div{position:absolute;inset:0;width:88px;height:88px;will-change:transform,opacity}' +
      '#aegean-loading svg{width:88px;height:88px;overflow:visible;display:block}#aegean-loading .fill{transition:stroke-dashoffset .3s linear}' +
      '#aegean-loading .note{min-height:20px;max-width:300px;font-size:13px;letter-spacing:.01em;color:rgba(240,232,210,.72);opacity:0;transition:opacity .25s ease}' +
      '#aegean-loading .note.show{opacity:1}' +
      '#aegean-loading .retry{display:none;margin-top:2px;padding:9px 22px;border-radius:999px;border:1px solid rgba(199,158,82,.65);' +
      'background:rgba(199,158,82,.14);color:#f4ead2;font:500 14px/1.2 system-ui,-apple-system,sans-serif;cursor:pointer;-webkit-tap-highlight-color:transparent}' +
      '#aegean-loading .retry:active{background:rgba(199,158,82,.28)}#aegean-loading .retry.show{display:inline-block}' +
      '#aegean-loading .blades{animation:aegean-blade-turn' + ease + ',aegean-blade-show' + ease + '}' +
      '#aegean-loading .disc{animation:aegean-disc' + ease + '}' +
      '#aegean-loading .rim{animation:aegean-rim' + ease + '}' +
      '#aegean-loading .band{animation:aegean-band-turn' + ease + '}' +
      '#aegean-loading .v{animation:aegean-flip .25s step-end infinite}' +
      '#aegean-loading .v1{animation-delay:-.1667s}#aegean-loading .v2{animation-delay:-.0833s}' +
      '@keyframes aegean-flip{0%{opacity:1}33.333%{opacity:0}100%{opacity:0}}' +
      frames("aegean-blade-turn", r => "transform:rotate(" + r.blade.toFixed(2) + "deg)") +
      frames("aegean-blade-show", r => "opacity:" + r.blades.toFixed(3)) +
      frames("aegean-disc", r => "opacity:" + r.disc.toFixed(3)) +
      frames("aegean-band-turn", r => "transform:rotate(" + r.band.toFixed(2) + "deg);opacity:" + r.arcs.toFixed(3)) +
      frames("aegean-rim", r => "transform:rotate(" + r.rim.toFixed(2) + "deg);opacity:" + r.disc.toFixed(3)) +
      '</style><div class="stage">' +
      '<svg viewBox="-44 -44 88 88"><circle r="40" fill="none" stroke="rgba(217,212,196,.10)" stroke-width="1.5"/>' +
      '<circle class="fill" r="40" fill="none" stroke="rgba(199,158,82,.55)" stroke-width="1.5" stroke-dasharray="251.3" ' +
      'stroke-dashoffset="251.3" transform="rotate(-90)"/></svg>' +
      layer("disc", '<circle r="' + P.R + '" fill="rgba(217,212,196,.16)"/><circle r="' + (P.R - 0.8) + '" fill="none" stroke="rgba(217,212,196,.32)" stroke-width="1.1"/>') +
      layer("rim", '<g fill="none" stroke="rgba(250,244,228,.9)" stroke-width="1.8" stroke-linecap="round">' + P.RIM.map(([a0, a1]) => '<path d="M' + at(P.R - 0.8, a0) + 'A' + (P.R - 0.8) + ',' + (P.R - 0.8) + ' 0 0 1 ' + at(P.R - 0.8, a1) + '"/>').join("") + '</g>') +
      '<div class="band">' + [0, 1, 2].map(v => layer("v v" + v, '<g fill="none" stroke="rgba(240,232,210,.92)" stroke-width="1.4" stroke-linecap="round">' + arcPaths(v) + '</g>')).join("") + '</div>' +
      layer("blades", '<g fill="#c79e52" opacity=".85"><path d="' + blade + '"/><path d="' + blade + '" transform="rotate(180)"/></g>') +
      '<svg viewBox="-44 -44 88 88"><circle r="' + P.HUB + '" fill="#8a6a35"/></svg></div>' +
      '<div class="note" aria-live="polite"></div><button type="button" class="retry">Try again</button>';
    document.body.appendChild(card);
    noteEl = card.querySelector(".note");
    retryBtn = card.querySelector(".retry");
  }
  const setNote = (text, showRetry) => {
    if (!card || !noteEl) return;
    noteEl.textContent = text || "";
    noteEl.classList.toggle("show", Boolean(text));
    if (retryBtn) retryBtn.classList.toggle("show", Boolean(showRetry));
  };
  const drop = () => { if (card) { card.remove(); card = null; noteEl = null; retryBtn = null; } };
  const log = typeof document !== "undefined" ? document.getElementById("log") : null;
  const web = root.AegeanWeb;
  // Lazily fetched assets (src/web_assets.jo), named relative to the page and carrying index.wasm's
  // version (its data-src's query) so a new build never reads an old file from the cache.
  const wasmEl = typeof document !== "undefined" ? document.getElementById("sloppy-wasm") : null;
  const wasmSrc = wasmEl && wasmEl.getAttribute("data-src");
  const wasmVersion = wasmSrc && wasmSrc.includes("?") ? wasmSrc.slice(wasmSrc.indexOf("?") + 1) : "";
  const assetCache = web.createAssetCache({ version: wasmVersion });
  web.assets = assetCache;
  sloppy.env.aegean_asset_request = (p, n) => BigInt(assetCache.request(sloppy.text(p, n)));
  sloppy.env.aegean_asset_status = (p, n) => BigInt(assetCache.status(sloppy.text(p, n)));
  sloppy.env.aegean_asset_size = (p, n) => BigInt(assetCache.size(sloppy.text(p, n)));
  sloppy.env.aegean_asset_copy = (p, n, dst, cap) => BigInt(assetCache.copy(sloppy.text(p, n), sloppy.bytes(dst, cap)));
  sloppy.env.aegean_asset_release = (p, n) => { assetCache.release(sloppy.text(p, n)); };
  sloppy.env.aegean_asset_prefetch = (p, n) => { assetCache.prefetch(sloppy.text(p, n)); };
  sloppy.env.aegean_asset_prefetch_start = () => { assetCache.schedulePrefetch(); };
  // Sloppy (0.47.0) loads index.wasm itself, trying a dropped download again and going on from the
  // byte it stopped at; its sloppy:loading and sloppy:error events drive the card's calm line and
  // "Try again" (loadingEvents, above). A program that fails to start, or panics, says so with a
  // sloppy:error that cannot be tried again, and shows the page's log (#log): the card goes then,
  // which would otherwise cover the error for good, leaving the propeller turning on nothing.
  const events = web.loadingEvents({ note: setNote, drop, shown: () => Boolean(card) });
  window.addEventListener("sloppy:loading", events.loading);
  window.addEventListener("sloppy:error", events.error);
  if (retryBtn) retryBtn.addEventListener("click", events.tryAgain);
  // A scenario link's opening bake (aegean.jo scenario_bake_path), fetched beside the module and
  // awaited before the program starts: aegean.jo loads AEGEAN_SCENARIO as it starts.
  const SCENARIO_BAKES = {
    strait: "lazy/openings/strait-opening-v1.bin",
    canal: "lazy/openings/canal-opening-v1.bin",
    hand: "lazy/openings/hand-opening-v1.bin",
    newsreel: "lazy/openings/newsreel-opening-v1.bin",
    wire: "lazy/openings/far-opening-wire-v1.bin",
    island: "lazy/openings/island-opening-v1.bin",
    airship: "lazy/openings/airship-opening-v1.bin",
  };
  const scenarioBake = wasmSrc ? SCENARIO_BAKES[keys.find(([k]) => k === "AEGEAN_SCENARIO")?.[1] || ""] : null;
  if (scenarioBake && typeof sloppy.beforeRun === "function") {
    web.waitForBake(sloppy, () => assetCache.load(scenarioBake, { onStatus: events.bytes }), { isPermanent: assetCache.isPermanent });
  }
  // (an exit() with a failing code only shows the log, with no event: watched for too)
  if (log && typeof MutationObserver !== "undefined") {
    const watch = new MutationObserver(() => {
      if (!card) { watch.disconnect(); return; }
      if (log.style.display === "block") { drop(); watch.disconnect(); }
    });
    watch.observe(log, {attributes: true, attributeFilter: ["style"]});
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
