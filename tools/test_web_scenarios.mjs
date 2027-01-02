// Boot check for the web build: each AEGEAN_SCENARIO must start in
// the release WASM page and run its first frames with no trap, panic or page error. The scenario
// loaders have the biggest stack frames in the game: with the 1 MiB shadow stack of Sloppy 0.45.2
// the original four overflowed into the globals at boot (0.46.0 has 8 MiB and a "stack overflow" panic).
// Headless WebGL2 compatibility proxy (software GL), not phone timing. Node22+, Chromium.
// node tools/test_web_scenarios.mjs <chromium> <built/index.html> [frames=30]
import {resolve} from 'node:path';
import {readFileSync} from 'node:fs';
import {launchBrowser} from './web_browser.mjs';
import {openPage} from './web_page.mjs';

const [chrome, pageArg, framesArg = '30'] = process.argv.slice(2);
if (!chrome || !pageArg) { console.error('usage: node tools/test_web_scenarios.mjs <chromium> <built/index.html> [frames]'); process.exit(2); }
const FRAMES = Number(framesArg);
const SCENARIOS = ['hand', 'strait', 'newsreel', 'canal', 'wire', 'island', 'airship'];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const served = await openPage(resolve(pageArg));
const env = {...process.env}; delete env.DISPLAY; delete env.WAYLAND_DISPLAY;
const browser = launchBrowser(chrome, ['--headless=new', '--no-sandbox', '--mute-audio', '--enable-unsafe-swiftshader', '--use-angle=swiftshader',
  '--remote-debugging-port=0', '--window-size=1280,720', 'about:blank'], {env, profilePrefix: 'aegean-scenarios-'});
let stderr = '', ws, seq = 0;
browser.stderr.on('data', (d) => { stderr += d; });
const pending = new Map();
let logs = [], errors = [];
let failed = 0;
try {
  // Chrome also writes its chosen port to the fresh profile. On some runners
  // the banner on stderr is late or missing. Wait for either source, and
  // report an actual launch failure separately from a failing scenario.
  let port;
  const deadline = Date.now() + 45000;
  while (Date.now() < deadline && browser.exitCode === null && browser.signalCode === null) {
    const banner = stderr.match(/DevTools listening on ws:\/\/[^/]+:(\d+)\//);
    if (banner) { port = banner[1]; break; }
    try {
      const [line, socket] = readFileSync(resolve(browser.profile, 'DevToolsActivePort'), 'utf8').split(/\r?\n/);
      if (/^\d+$/.test(line) && socket?.startsWith('/devtools/browser/')) { port = line; break; }
    } catch (error) { if (error.code !== 'ENOENT') throw error; }
    await sleep(100);
  }
  if (!port) throw Error(`Chrome did not start DevTools (${browser.exitCode ?? browser.signalCode ?? '45s timeout'})\n${stderr.slice(-2000)}`);
  const target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page');
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r, {once: true}));
  ws.addEventListener('message', (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.reject(m.error) : p.resolve(m.result); return; }
    if (m.method === 'Runtime.consoleAPICalled') {
      const text = m.params.args.map((a) => a.value ?? a.description ?? a.type).join(' ');
      (m.params.type === 'error' || /panic|stack overflow|unreachable/i.test(text) ? errors : logs).push(text);
    }
    if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => { const id = ++seq; pending.set(id, {resolve, reject}); ws.send(JSON.stringify({id, method, params})); });
  await send('Runtime.enable'); await send('Page.enable');
  // frames the game has drawn (animation frame callbacks that returned)
  await send('Page.addScriptToEvaluateOnNewDocument', {source: `
    window.bootFrames = 0;
    const raf = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = (cb) => raf((t) => { cb(t); window.bootFrames++; });
  `});
  const frames = async () => (await send('Runtime.evaluate', {returnByValue: true, expression: 'window.bootFrames || 0'})).result?.value ?? 0;
  for (const sc of SCENARIOS) {
    logs = []; errors = [];
    await send('Page.navigate', {url: `${served.url}?AEGEAN_TITLE=0&AEGEAN_SEED=5&AEGEAN_NO_WORLD=1&SLOPPY_NO_AUDIO=1&AEGEAN_SCENARIO=${sc}`});
    let n = 0;
    const end = Date.now() + 120000;
    while (Date.now() < end && errors.length === 0) {
      n = await frames();
      if (n >= FRAMES) break;
      await sleep(250);
    }
    const booted = logs.some((l) => l.includes(`SCENARIO ${sc}:`));
    if (booted && n >= FRAMES && errors.length === 0) console.log(`PASS  AEGEAN_SCENARIO=${sc}: booted, ${n} frames, no errors`);
    else {
      failed++;
      console.log(`FAIL  AEGEAN_SCENARIO=${sc}: booted=${booted} frames=${n}/${FRAMES} error=${errors[0] ?? '(none: timed out)'}`);
    }
    await send('Page.navigate', {url: 'about:blank'});
    await sleep(300);
  }
  // the quake at Kalamos in an ordinary game, and its weeks after (debug only: AEGEAN_QUAKE,
  // AEGEAN_REBUILD), booted in the same page: the world's own, not the scenarios' smaller one
  // (opt-in, QUAKE_BOOTS=1: the whole world under software GL is minutes a frame on a busy machine)
  for (const [name, query, marker] of (process.env.QUAKE_BOOTS ? [['quake', 'AEGEAN_QUAKE=now', 'QUAKE set'], ['rebuild', 'AEGEAN_REBUILD=20%201100', 'REBUILD day']] : [])) {
    logs = []; errors = [];
    await send('Page.navigate', {url: `${served.url}?AEGEAN_TITLE=0&AEGEAN_SEED=5&SLOPPY_NO_AUDIO=1&${query}`});
    let n = 0, said = false;
    const end = Date.now() + 240000;
    while (Date.now() < end && errors.length === 0) {
      n = await frames();
      said = logs.some((l) => l.includes(marker));
      if (said && n >= FRAMES * 3) break;
      await sleep(250);
    }
    if (said && n >= FRAMES * 3 && errors.length === 0) console.log(`PASS  ${name} (${query}): ${n} frames, no errors`);
    else { failed++; console.log(`FAIL  ${name} (${query}): marked=${said} frames=${n}/${FRAMES * 3} error=${errors[0] ?? '(none: timed out)'}`); }
    await send('Page.navigate', {url: 'about:blank'});
  }
} finally {
  try { ws?.close(); } catch {}
  await browser.close(0);
  await served.close();
}
process.exit(failed ? 1 : 0);
