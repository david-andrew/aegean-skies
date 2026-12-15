// One headless browser for the web tools, that never outlives the tool that started it.
//
// launchBrowser(chrome, args, opts) starts `chrome` with `args` plus --mute-audio (always) and
// --user-data-dir=<a fresh profile>, and gives back its ChildProcess (stderr, exitCode, 'exit' as
// before) with:
//   .profile   the profile directory: under opts.profileParent if given, else $AEGEAN_SCRATCH if
//              set, else ~/dev/tmp/aegean-browser where ~/dev/tmp exists (the shared desktop's
//              scratch), else os.tmpdir() (CI); removed on close. Not /tmp on the desktop: inside
//              the flatpak Chrome /tmp is a small tmpfs under /run/user that every runtime on the
//              machine shares, and on 2026-12-15 leftover profiles there filled it and broke
//              other projects' containers.
//   .close()   stop it (SIGTERM to its whole process group, SIGKILL after opts.graceMs, 5 s) and
//              remove the profile; safe to call twice
//
// Why a process group: ~/.local/bin/google-chrome runs Chrome through flatpak (bwrap), so killing
// the child we spawned leaves the real browser running; on 2026-12-13 about a dozen headless
// Chromes outlived their tests for 12+ hours. The browser is started in a group of its own
// (detached), and the whole group is killed on close(), when the tool exits, and on
// SIGINT/SIGTERM/SIGHUP. A tool killed with SIGKILL runs none of that, so the group also holds a
// small watchdog (sh) that kills it, and removes the profile, once the tool's process is gone.
import {spawn} from 'node:child_process';
import {existsSync, mkdirSync, mkdtempSync, rmSync} from 'node:fs';
import {homedir, tmpdir} from 'node:os';
import {join} from 'node:path';

const live = new Set();
let hooked = false;

const killGroup = (proc, signal) => {
  try { process.kill(-proc.pid, signal); } catch {}
};
const removeProfile = (dir) => {
  try { rmSync(dir, {recursive: true, force: true, maxRetries: 5, retryDelay: 100}); } catch {}
};
const hook = () => {
  if (hooked) return;
  hooked = true;
  // (the tool is ending: synchronously, nothing waits)
  process.on('exit', () => {
    for (const b of live) { killGroup(b, 'SIGKILL'); removeProfile(b.profile); }
    live.clear();
  });
  for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) {
    const on = () => {
      for (const b of live) { killGroup(b, 'SIGKILL'); removeProfile(b.profile); }
      live.clear();
      // then end as the signal would have, had nothing caught it
      process.removeListener(sig, on);
      process.kill(process.pid, sig);
    };
    process.on(sig, on);
  }
};

// (the group's leader: a shell that starts the watchdog, then becomes the browser itself. The
// watchdog is forked twice, so it stays in the group but is not the browser's child: tools that
// sum the browser's process tree, measure_web.mjs, see the browser alone.)
const LEADER = `
watched=$AEGEAN_BROWSER_OWNER profile=$AEGEAN_BROWSER_PROFILE
( ( while kill -0 "$watched" 2>/dev/null; do sleep 1; done
    trap '' TERM; kill -TERM -$$; sleep 1; [ -n "$profile" ] && rm -rf -- "$profile"; kill -KILL -$$
  ) </dev/null >/dev/null 2>&1 & )
exec "$@"`;

export function launchBrowser(chrome, args, opts = {}) {
  const scratch = join(homedir(), 'dev', 'tmp');
  const parent = opts.profileParent || process.env.AEGEAN_SCRATCH || (existsSync(scratch) ? join(scratch, 'aegean-browser') : tmpdir());
  mkdirSync(parent, {recursive: true});
  const profile = mkdtempSync(join(parent, opts.profilePrefix || 'browser-'));
  const flags = [`--user-data-dir=${profile}`, ...args];
  if (!flags.includes('--mute-audio')) flags.unshift('--mute-audio');
  const env = {...(opts.env || process.env), AEGEAN_BROWSER_OWNER: String(process.pid), AEGEAN_BROWSER_PROFILE: profile};
  const proc = spawn('/bin/sh', ['-c', LEADER, 'aegean-browser', chrome, ...flags],
    {env, stdio: opts.stdio || ['ignore', 'ignore', 'pipe'], detached: true});
  proc.profile = profile;
  live.add(proc);
  hook();
  let closing = null;
  proc.close = (graceMs = opts.graceMs ?? 5000) => closing ??= (async () => {
    const exited = proc.exitCode !== null || proc.signalCode !== null ? Promise.resolve() : new Promise((r) => proc.once('exit', r));
    killGroup(proc, 'SIGTERM');
    let timer;
    await Promise.race([exited, new Promise((r) => { timer = setTimeout(r, graceMs); })]);
    clearTimeout(timer);
    killGroup(proc, 'SIGKILL');            // (anything of the group still there, the watchdog with it)
    live.delete(proc);
    removeProfile(profile);
  })();
  return proc;
}
