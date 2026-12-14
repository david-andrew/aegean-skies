const assert = require('node:assert/strict');
const {specializeUniforms,chooseTier,QUALITY_MODES,QUALITY_MAX_PIXELS,cappedSize}=require('../src/web_compat.js');
const {audit}=require('./check_web_shaders.cjs');
const source=`#version 300 es
precision highp float;
precision highp int;
struct S_Params { vec4 tint_; vec4[240] bones_; };
uniform S_Params u;
out vec4 frag_color;
vec4 f_tint_1(vec4 p, S_Params l_u_1) { return p*l_u_1.tint_; }
vec4 f_main_2(S_Params l_u_2) { return f_tint_1(vec4(1.0), l_u_2); }
void main() { frag_color=f_main_2(u); }
`;
const s=specializeUniforms(source);
assert.equal(audit(source,true).errors.length,1);
assert.equal(audit(source).uniforms,1);
assert.equal(audit(source).errors.length,0);
assert.match(s,/f_tint_1\(vec4\(1.0\)\)/);
assert.match(s,/f_main_2\(\)/);
assert.doesNotMatch(s,/uniform.*bones/);
assert.equal(specializeUniforms(s),s);
const two=source.replace('f_main_2(S_Params l_u_2)', 'f_main_2(S_Params l_u_2, S_Params l_u_3)').replace('f_main_2(u);', 'f_main_2(u, u);');
assert.match(specializeUniforms(two),/frag_color=f_main_2\(\)/);
assert.throws(()=>specializeUniforms(source.replace('return p*l_u_1.tint_;','l_u_1.tint_ = p; return p;')),/Mutable/);
assert.throws(()=>specializeUniforms(source.replace('f_main_2(u);','f_main_2(other);')),/Non-global/);
// Modern phones auto-select the phone full-look tier (mode 3: full tier-2 content, 850k px cap,
// quarter-res clouds). Older mobile GPUs and stepped-down phones stay on low (0).
assert.equal(chooseTier({mobile:true,renderer:'ANGLE (Qualcomm, Adreno (TM) 650, OpenGL ES 3.2)',textureLimit:4096,fragmentLimit:256}),3);
assert.equal(QUALITY_MODES[3],'phone');
assert.equal(QUALITY_MAX_PIXELS[3],850000);
assert.equal(chooseTier({mobile:true,renderer:'ANGLE (Qualcomm, Adreno (TM) 506, OpenGL ES 3.2)',textureLimit:4096,fragmentLimit:256}),0);
assert.equal(chooseTier({mobile:true,renderer:'Mali-G52',fragmentLimit:256}),0);
assert.equal(chooseTier({mobile:true,renderer:'ANGLE (Qualcomm, Adreno (TM) 650, OpenGL ES 3.2)',fragmentLimit:256,stepDown:true}),0);
// Explicit overrides work on phones and desktop, reaching every tier/mode.
assert.equal(chooseTier({mobile:true,override:'low'}),0);
assert.equal(chooseTier({mobile:true,override:'medium'}),1);
assert.equal(chooseTier({mobile:true,override:'high'}),2);
assert.equal(chooseTier({mobile:true,override:'phone'}),3);
assert.equal(chooseTier({renderer:'NVIDIA',override:'phone'}),3);
// Desktop and laptop paths stay unchanged (never pick the phone tier).
assert.equal(chooseTier({renderer:'NVIDIA',textureLimit:4096,fragmentLimit:1024}),0);
assert.equal(chooseTier({renderer:'Intel UHD 620'}),1);
assert.equal(chooseTier({renderer:'NVIDIA',fragmentLimit:224}),0);
assert.equal(chooseTier({renderer:'NVIDIA',fragmentLimit:1024,textureLimit:8192}),2);
assert.deepEqual(QUALITY_MAX_PIXELS,[230400,518400,2600000,850000]);
console.log('Web uniform specialization and quality selection passed');

// Changing the engine's rounded internal scale must not jitter a capped target.
const cap=cappedSize(2532,1170,844,390,230400);
assert.deepEqual(cap,[706,326]);
assert.deepEqual(cappedSize(1266,585,844,390,230400),cap);
assert.deepEqual(cappedSize(844,390,844,390,230400),cap);
assert.deepEqual(cappedSize(600,277,844,390,230400),[600,277]);
assert.deepEqual(cappedSize(1170,2532,390,844,230400),[326,706]);

// New compiler output may put the array size on its type rather than its name.
// Both forms must count all rows, including a shader that exceeds mobile limits.
for (const declaration of ['vec4[32] clouds', 'vec4 clouds[32]']) {
  const glsl=`#version 300 es\nprecision highp float;\nprecision highp int;\nuniform ${declaration};\nout vec4 color;\nvoid main(){color=clouds[0];}`;
  assert.equal(audit(glsl).uniforms,32);
  assert.equal(audit(glsl.replace(/32/g,'240')).errors.length,1);
}

// Scene resolution still follows the old cap/adaptive scale, while the HUD
// follows device pixels independently. Cover rotation, small windows and DPR.
const {resolutionPlan}=require('../src/web_compat.js');
for (const [cw,ch,dpr] of [[844,390,3],[390,844,3],[1280,720,1],[1920,1080,2],[320,240,1]]) {
  for (const mobile of [false,true]) for (const budget of [230400,518400,2600000]) {
    let previous;
    for (const adaptive of [1,.85,.72,.61,.52,.44]) {
      const top=Math.min(dpr,Math.sqrt(2600000/(cw*ch)));
      const d=Math.max(Math.min(top,1),top*adaptive);
      const w=Math.round(cw*d),h=Math.round(ch*d);
      const p=resolutionPlan(w,h,cw,ch,dpr,budget,mobile);
      const old=cappedSize(w,h,cw,ch,budget);
      assert(p.scene[0]<=old[0] && p.scene[1]<=old[1]);
      assert(old[0]-p.scene[0]<=1 && old[1]-p.scene[1]<=1);
      if(mobile) assert(p.display[0]*p.display[1]<=Math.max(1300000,budget));
      else assert.deepEqual(p.display,[cw*dpr,ch*dpr]);
      if (previous) assert.deepEqual(p.display,previous);
      previous=p.display;
      assert(p.scale>0 && p.scale<=1);
    }
  }
}
const phone=resolutionPlan(2372,1096,844,390,3,230400,true);
assert.deepEqual(phone.scene,[706,326]);
assert.deepEqual(phone.display,[1677,775]);
console.log('Independent scene/HUD budgets passed');

assert.equal(resolutionPlan(1280,720,1280,720,1,2600000,false).scale,1);

// Explicit High on a phone must retain its previous scene budget too.
const highPhone=resolutionPlan(2372,1096,844,390,3,2600000,true);
assert.deepEqual(highPhone.scene,[2372,1096]);

// A desktop HUD follows real device pixels even above the scene's 2.6 MP cap.
const desktop4k=resolutionPlan(2149,1209,1920,1080,2,518400,false);
assert.deepEqual(desktop4k.display,[3840,2160]);
assert.deepEqual(desktop4k.scene,[960,540]);

// One touch entirely between game updates.
const {watchQuickTaps} = require('../src/web_compat.js');
const on = {};
const sample = watchQuickTaps({addEventListener(name, f) { on[name] = f; }});
function finger(type, timeStamp, x = 15, count = 1) {
  const t = {identifier: 5, clientX: x, clientY: 40};
  on[type]({target:{tagName:'CANVAS'}, touches:Array(count).fill(t), changedTouches:[t], timeStamp});
}
const down = () => finger('touchstart', 0);
const up = (time = 1, x = 15) => finger('touchend', time, x, 0);
down(); up(); assert.equal(sample(), 1); assert.equal(sample(), 0);
down(); assert.equal(sample(), 0); up(); assert.equal(sample(), 0);
down(); finger('touchmove', 1, 55); up(2); assert.equal(sample(), 0);
down(); up(2, 44); assert.equal(sample(), 0);
down(); up(310); assert.equal(sample(), 0);
down(); finger('touchstart', 1, 16, 2); up(2); assert.equal(sample(), 0);
down(); on.touchcancel(); up(); assert.equal(sample(), 0);
down(); up(); on.blur(); assert.equal(sample(), 0);

// Lazy asset loader & cache (retry, visibility/online gating, Range resume, permanent errors), and the
// loading card's wiring to Sloppy 0.47.0's sloppy:loading / sloppy:error events and sloppy.run.
const {createBytesLoader,createAssetCache,loadingEvents,waitForBake,LOAD_FAILED} = require('../src/web_compat.js');
(async () => {
  const payload = new Uint8Array(1000);
  for (let i = 0; i < payload.length; i++) payload[i] = (i * 37 + 11) & 255;
  const makeResp = (status, bytes, headers = {}, abortAt = -1) => ({
    ok: status >= 200 && status < 300,
    status,
    statusText: status === 200 ? 'OK' : status === 206 ? 'Partial Content' : 'Err',
    headers: { get: (k) => headers[k.toLowerCase()] ?? null },
    arrayBuffer: async () => {
      if (abortAt >= 0) throw Object.assign(new Error('The operation was aborted.'), { name: 'AbortError' });
      return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
    },
    body: {
      getReader() {
        let pos = 0;
        return {
          async read() {
            if (abortAt >= 0 && pos >= abortAt) {
              throw Object.assign(new Error('The operation was aborted.'), { name: 'AbortError' });
            }
            if (pos >= bytes.length) return { done: true, value: undefined };
            const step = abortAt >= 0 ? Math.min(bytes.length, abortAt) : Math.min(bytes.length, pos + 150);
            const end = Math.max(pos + 1, Math.min(bytes.length, step));
            const chunk = bytes.subarray(pos, end);
            pos = end;
            return { done: false, value: chunk };
          }
        };
      }
    }
  });

  // 1. Healthy download: 1 fetch, zero retries, no status noise.
  {
    let fetches = 0; const statuses = [];
    const loader = createBytesLoader('lazy/music/a.z?v=1', {
      fetch: async () => { fetches++; return makeResp(200, payload); },
      waitReady: async () => { throw new Error('must not wait'); },
      onStatus: (s) => statuses.push(s),
    });
    assert.deepEqual(await loader.load(), payload);
    assert.equal(fetches, 1);
    assert.equal(statuses.length, 0);
  }

  // 2. Transient AbortError on attempt 1 -> waits for visible/online -> retries the full download -> succeeds.
  {
    let fetches = 0, waited = 0; const statuses = [];
    let online = false;
    const loader = createBytesLoader('lazy/music/b.z?v=2', {
      fetch: async () => { fetches++; return makeResp(200, payload, {}, fetches === 1 ? 0 : -1); },
      isOnline: () => online,
      waitReady: async () => { waited++; online = true; },
      onStatus: (s) => statuses.push(s.phase),
    });
    assert.deepEqual(await loader.load(), payload);
    assert.equal(fetches, 2);
    assert.equal(waited, 1);
    assert.deepEqual(statuses, ['offline', 'retrying']);
  }

  // 3. Repeated aborts fall back to resumable Range requests across multiple mid-stream drops.
  {
    const ranges = [];
    let req = 0;
    const loader = createBytesLoader('lazy/openings/strait-opening-v1.bin?v=3', {
      fetch: async (_url, init) => {
        req++;
        const rng = init?.headers?.Range || null;
        ranges.push(rng);
        if (!rng) return makeResp(200, payload, {}, 0);
        const start = Number(rng.match(/bytes=(\d+)-/)[1]);
        const slice = payload.subarray(start);
        // Drop mid-stream at +250 bytes on req 3, +350 bytes on req 4, finish on req 5!
        const abortAt = req === 3 ? 250 : req === 4 ? 350 : -1;
        return makeResp(206, slice, { 'content-range': `bytes ${start}-${payload.length - 1}/${payload.length}` }, abortAt);
      },
      waitReady: async () => {},
    });
    assert.deepEqual(await loader.load(), payload);
    assert.deepEqual(ranges, [null, null, 'bytes=0-', 'bytes=250-', 'bytes=600-']);
  }

  // 4. Permanent errors (HTTP 404) reject immediately without retrying.
  {
    let fetches = 0;
    const loader404 = createBytesLoader('missing.bin', {
      fetch: async () => { fetches++; return makeResp(404, new Uint8Array(0)); },
      waitReady: async () => { throw new Error('must not retry 404'); },
    });
    await assert.rejects(() => loader404.load(), /404/);
    assert.equal(fetches, 1);
  }

  // 5. Partial Range progress survives exhausted retries and resumes on a manual retry.
  {
    let allowFinish = false;
    const loader = createBytesLoader('lazy/openings/hand-opening-v1.bin?v=5', {
      maxStreamAttempts: 1,
      maxStalled: 2,
      fetch: async (_u, init) => {
        const rng = init?.headers?.Range || null;
        if (!rng) throw new TypeError('Failed to fetch');
        const start = Number(rng.match(/bytes=(\d+)-/)[1]);
        if (!allowFinish) {
          if (start === 0) return makeResp(206, payload, { 'content-range': `bytes 0-${payload.length - 1}/${payload.length}` }, 400);
          throw new TypeError('Failed to fetch');
        }
        return makeResp(206, payload.subarray(start), { 'content-range': `bytes ${start}-${payload.length - 1}/${payload.length}` }, -1);
      },
      waitReady: async () => {},
    });
    await assert.rejects(() => loader.load(), /Failed to fetch/);
    assert.equal(loader.state.offset, 400);
    allowFinish = true;
    assert.deepEqual(await loader.load(), payload);
  }

  // 6. Server ignoring Range (returns 200) cleanly completes without corrupting buffer.
  {
    let req = 0;
    const loader = createBytesLoader('lazy/music/c.z?v=6', {
      maxStreamAttempts: 1,
      fetch: async () => { req++; return makeResp(200, payload, { 'content-length': String(payload.length) }, req === 1 ? 0 : -1); },
      waitReady: async () => {},
    });
    assert.deepEqual(await loader.load(), payload);
  }

  // 7. Shared createBytesLoader + createAssetCache: cache-busting ?v=, deduplication, Range resume, release, 404.
  {
    const urls = [], ranges = [];
    let req = 0;
    const cache = createAssetCache({
      version: 'v=deadbeef',
      loaderOpts: {
        maxStreamAttempts: 1,
        waitReady: async () => {},
        fetch: async (url, init) => {
          req++;
          urls.push(url);
          const rng = init?.headers?.Range || null;
          ranges.push(rng);
          if (url.includes('missing.bin')) return makeResp(404, new Uint8Array(0));
          if (!rng) return makeResp(200, payload, {}, 0); // abort first full-body attempt
          const start = Number(rng.match(/bytes=(\d+)-/)[1]);
          const abortAt = start === 0 ? 300 : -1;
          return makeResp(206, payload.subarray(start), { 'content-range': `bytes ${start}-${payload.length - 1}/${payload.length}` }, abortAt);
        },
      },
    });
    assert.equal(cache.status('lazy/openings/hand-opening-v1.bin'), 0);
    // Deduplicate concurrent requests while in flight.
    const p1 = cache.load('lazy/openings/hand-opening-v1.bin');
    assert.equal(cache.request('lazy/openings/hand-opening-v1.bin'), 1);
    const p2 = cache.load('lazy/openings/hand-opening-v1.bin');
    assert.equal(p1, p2);
    const got = await p1;
    assert.deepEqual(got, payload);
    assert.equal(cache.status('lazy/openings/hand-opening-v1.bin'), 2);
    assert.equal(cache.size('lazy/openings/hand-opening-v1.bin'), payload.length);
    const dst = new Uint8Array(payload.length);
    assert.equal(cache.copy('lazy/openings/hand-opening-v1.bin', dst), payload.length);
    assert.deepEqual(dst, payload);
    assert.deepEqual(urls, [
      'lazy/openings/hand-opening-v1.bin?v=deadbeef',
      'lazy/openings/hand-opening-v1.bin?v=deadbeef',
      'lazy/openings/hand-opening-v1.bin?v=deadbeef',
    ]);
    assert.deepEqual(ranges, [null, 'bytes=0-', 'bytes=300-']);
    cache.release('lazy/openings/hand-opening-v1.bin');
    assert.equal(cache.status('lazy/openings/hand-opening-v1.bin'), 0);
    assert.equal(cache.size('lazy/openings/hand-opening-v1.bin'), 0);

    // Permanent 404 fails once and stays -1 without re-fetching on request().
    const before404 = req;
    await assert.rejects(() => cache.load('lazy/openings/missing.bin'), /404/);
    assert.equal(cache.status('lazy/openings/missing.bin'), -1);
    assert.equal(cache.request('lazy/openings/missing.bin'), -1);
    assert.equal(req, before404 + 1);

    // Direct createBytesLoader smoke check.
    const direct = await createBytesLoader('lazy/music/adagietto.z', {
      fetch: async () => makeResp(200, payload),
      waitReady: async () => {},
    }).load();
    assert.deepEqual(direct, payload);
  }

  // 8. Quiet background prefetch: dormant until startPrefetch(), 1-at-a-time low priority,
  //    pauses while hidden, yields to foreground requests, skips already-cached items.
  {
    let visible = true;
    let inflight = 0, maxBgInflight = 0;
    const seen = [];
    const gates = new Map();
    const waitTick = () => new Promise((r) => setTimeout(r, 15));
    const cache = createAssetCache({
      version: 'v=pref1',
      prefetchGapMs: 0,
      isVisible: () => visible,
      loaderOpts: {
        maxStreamAttempts: 1,
        waitReady: async () => {},
        fetch: (url, init) => new Promise((resolve) => {
          const isLow = init?.priority === 'low';
          if (isLow) {
            inflight++;
            if (inflight > maxBgInflight) maxBgInflight = inflight;
          }
          seen.push({ url, priority: init?.priority || null });
          const finish = () => {
            if (isLow) inflight--;
            resolve(makeResp(200, payload));
          };
          if (gates.has(url)) gates.get(url)(finish);
          else setTimeout(finish, 5);
        }),
      },
    });
    cache.prefetch('lazy/ambience/harbour.ogg');
    cache.prefetch('lazy/ambience/village.ogg');
    cache.prefetch('lazy/announcer/announcer-v4.z');
    cache.prefetch('lazy/music/gymnopedie.z');
    cache.prefetch('lazy/music/clair-de-lune.z');
    await waitTick();
    assert.equal(seen.length, 0, 'prefetch must not start before startPrefetch()');

    // Foreground loads and releases village.ogg before prefetch gets to it: must not be re-fetched.
    await cache.load('lazy/ambience/village.ogg');
    cache.release('lazy/ambience/village.ogg');
    assert.equal(seen.length, 1);
    assert.equal(seen[0].url, 'lazy/ambience/village.ogg?v=pref1');
    assert.equal(seen[0].priority, null);

    // Hold harbour.ogg so we can hide the tab before announcer starts.
    let releaseHarbour = null;
    gates.set('lazy/ambience/harbour.ogg?v=pref1', (fn) => { releaseHarbour = fn; });
    cache.startPrefetch();
    await waitTick();
    assert.equal(seen.length, 2);
    assert.equal(seen[1].url, 'lazy/ambience/harbour.ogg?v=pref1');
    assert.equal(seen[1].priority, 'low');

    // Hide the tab before releasing harbour.ogg: prefetch must pause after harbour finishes.
    visible = false;
    releaseHarbour();
    await waitTick();
    assert.equal(cache.status('lazy/ambience/harbour.ogg'), 2);
    assert.equal(seen.length, 2, 'prefetch must pause while tab is hidden');

    // Show tab, but start a foreground load at the same time: prefetch must yield until fg finishes.
    let releaseFg = null;
    gates.set('lazy/openings/hand-opening-v1.bin?v=pref1', (fn) => { releaseFg = fn; });
    const fgP = cache.load('lazy/openings/hand-opening-v1.bin');
    visible = true;
    cache.notify();
    await waitTick();
    assert.equal(seen.length, 3);
    assert.equal(seen[2].url, 'lazy/openings/hand-opening-v1.bin?v=pref1');
    assert.equal(seen[2].priority, null);
    assert.equal(cache.status('lazy/announcer/announcer-v4.z'), 0, 'prefetch must yield while foreground load is active');

    // Finish foreground load: remaining 3 background items drain 1-at-a-time at low priority (village skipped!).
    releaseFg();
    await fgP;
    for (let i = 0; i < 30 && cache.stats().queued > 0 || cache.stats().running; i++) await waitTick();
    assert.equal(maxBgInflight, 1, 'prefetch must fetch strictly one file at a time');
    assert.equal(cache.status('lazy/announcer/announcer-v4.z'), 2);
    assert.equal(cache.status('lazy/music/gymnopedie.z'), 2);
    assert.equal(cache.status('lazy/music/clair-de-lune.z'), 2);
    assert.equal(seen.filter((s) => s.url.includes('village.ogg')).length, 1, 'released foreground asset must not be re-prefetched');
    assert.equal(seen.filter((s) => s.priority === 'low').length, 4);
  }

  // 9. The loading card follows Sloppy's sloppy:loading / sloppy:error events.
  {
    const notes = [];
    let shown = true, dropped = 0, online = true;
    const ui = { note: (t, r) => notes.push([t, r]), drop: () => { dropped++; shown = false; }, shown: () => shown, isOnline: () => online };
    const ev = (detail, extra = {}) => ({ detail, prevented: false, preventDefault() { this.prevented = true; }, ...extra });
    const e = loadingEvents(ui);
    // retrying before any bytes are kept (tries 1-2), then resumed bytes with a total, then waiting offline
    let x = ev({ state: 'retrying', tries: 1, loaded: 0, total: 0 });
    e.loading(x);
    assert.equal(x.prevented, true);
    assert.deepEqual(notes.pop(), ['Connection interrupted \u2014 retrying\u2026', false]);
    e.loading(ev({ state: 'retrying', tries: 4, loaded: 25, total: 100 }));
    assert.deepEqual(notes.pop(), ['Connection interrupted \u2014 resuming\u2026 (25%)', false]);
    online = false;
    e.loading(ev({ state: 'waiting', tries: 5, loaded: 999, total: 1000 }));
    assert.deepEqual(notes.pop(), ['Waiting for connection\u2026 (99%)', false]);
    online = true;
    e.loading(ev({ state: 'waiting', tries: 5, loaded: 0, total: 0 }));
    assert.deepEqual(notes.pop(), ['Resuming download\u2026', false]);
    // an asset loader's phases map onto the same words
    e.bytes({ phase: 'resuming', loaded: 50, total: 200 });
    assert.deepEqual(notes.pop(), ['Connection interrupted \u2014 resuming\u2026 (25%)', false]);
    // (its progress while downloading is left out)
    e.bytes({ phase: 'downloading', loaded: 100, total: 200 });
    assert.equal(notes.length, 0);
    // a download Sloppy gave up on: the card stays, calm words and Try again; the click calls retry() once
    let retried = 0;
    x = ev('could not download index.wasm: the connection kept failing (TypeError: Failed to fetch)', { retry: () => retried++ });
    e.error(x);
    assert.equal(x.prevented, true);
    assert.equal(dropped, 0);
    assert.deepEqual(notes.pop(), [LOAD_FAILED, true]);
    e.tryAgain();
    assert.deepEqual(notes.pop(), ['Retrying\u2026', false]);
    e.tryAgain();
    assert.equal(retried, 1);
    // two give-ups at once (the module and a scenario's bake): the calm words and the button stay
    // through later sloppy:loading events, and the one click tries both again
    let bakeRetried = 0;
    e.error(ev('could not download index.wasm: x', { retry: () => retried++ }));
    e.error(ev('could not download the scenario: y', { retry: () => bakeRetried++ }));
    assert.deepEqual(notes.pop(), [LOAD_FAILED, true]);
    x = ev({ state: 'retrying', tries: 3, loaded: 10, total: 100 });
    e.loading(x);
    assert.equal(x.prevented, true);
    assert.deepEqual(notes.pop(), [LOAD_FAILED, true]);
    e.tryAgain();
    assert.deepEqual([retried, bakeRetried], [2, 1]);
    notes.length = 0;
    // a real error (404, a panic: no retry) is left to #log, and the card goes
    x = ev('could not load index.wasm: 404 Not Found', { retry: null });
    e.error(x);
    assert.equal(x.prevented, false);
    assert.equal(dropped, 1);
    // without the card (a staged capture link), events are left to Sloppy's own #log and "loading…"
    notes.length = 0;
    x = ev({ state: 'retrying', tries: 1, loaded: 0, total: 0 });
    e.loading(x);
    const x2 = ev('could not download index.wasm: x', { retry: () => {} });
    e.error(x2);
    assert.equal(x.prevented, false);
    assert.equal(x2.prevented, false);
    assert.equal(notes.length, 0);
  }

  // 10. A scenario's opening bake, fetched from the start beside the module, holds the program's
  //     start through sloppy.beforeRun with a promise that never fails.
  const tick = () => new Promise((r) => setTimeout(r, 0));
  const fakeSloppy = () => {
    const sl = { waits: [], reports: [], beforeRun: (p) => sl.waits.push(p), errorText: (e) => String(e), report: (text, retry) => sl.reports.push({ text, retry }) };
    const state = { done: false };
    sl.started = () => Promise.all(sl.waits).then(() => { state.done = true; }, (e) => { state.failed = e; });
    sl.state = state;
    return sl;
  };
  {
    // the bake starts at once; the program waits until it has come
    let fetches = 0, finish = null;
    const sl = fakeSloppy();
    waitForBake(sl, () => { fetches++; return new Promise((r) => { finish = r; }); });
    assert.equal(fetches, 1);
    assert.equal(sl.waits.length, 1);
    const run = sl.started();
    await tick();
    assert.equal(sl.state.done, false);
    finish(new Uint8Array(4));
    await run;
    assert.equal(sl.state.done, true);
  }
  {
    // a bake that fails for good (404) lets the game make the opening itself: no report, no failure
    const sl = fakeSloppy();
    const err404 = Object.assign(new Error('could not load x: 404'), { httpStatus: 404 });
    waitForBake(sl, () => Promise.reject(err404), { isPermanent: (e) => e.httpStatus === 404 });
    await sl.started();
    assert.equal(sl.state.done, true);
    assert.equal(sl.reports.length, 0);
  }
  {
    // a bake download that gave up is reported with a retry and the promise waits on (never rejects);
    // the program starts once the retry brings the bake
    let fetches = 0;
    const sl = fakeSloppy();
    waitForBake(sl, () => (++fetches === 1 ? Promise.reject(new TypeError('Failed to fetch')) : Promise.resolve(new Uint8Array(4))), { isPermanent: () => false });
    const run = sl.started();
    await tick(); await tick();
    assert.equal(sl.reports.length, 1);
    assert.match(sl.reports[0].text, /scenario: TypeError: Failed to fetch/);
    assert.equal(sl.state.done, false);
    assert.equal(sl.state.failed, undefined);
    sl.reports[0].retry();
    await run;
    assert.equal(fetches, 2);
    assert.equal(sl.state.done, true);
  }

  console.log('Lazy asset loader, cache and loading-card wiring tests passed');
})().catch((e) => { console.error(e); process.exit(1); });
