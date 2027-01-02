# Voice reports from a private game link

On the private link only, tap the mic or press **F4**. Allow microphone
access and speak when the button turns red. Tap **Send** or press **F4**
again to deliver the memo. **Cancel** or **Shift+F4** throws it away.
Changing tabs or reaching a minute turns off the mic and leaves the choice
to send or discard. An unsent draft disappears on closing the page.
The game lowers its own sound while the mic is live and brings it back
on stopping or cancelling. The recorder asks the browser for one channel
without call processing so the first words come through over the engine.

Each report includes the original voice recording, one JPEG of the game
canvas if available, and the game's own readings on the first frame after
the press. These include the build, scenario, seed and clock, scene,
locations, weather, aircraft condition, sound settings, camera and nearby
people. A short trail covers up to eight seconds leading into the
screenshot. Each row gives milliseconds from the shot, travel mode,
pleasure passenger ID, subject and camera positions in millimetres,
and the view vector multiplied by 1,000. It keeps up to 48 consecutive
frames and samples the earlier seconds about ten times per second.
While riding a rescue boat the subject is the boat. The trail stays
in memory unless sent with a memo. It contains no keystrokes or mic
audio from before recording. The frame delay is in `lagMs`.
This does not request access to
the desktop, camera, other windows or files. The image includes any text
visible in the game. The regular game URL loads none of the mic modules.

During play the same press also takes a playable copy of the simulation
and scene. This includes the pilot, passengers, settlements, personal
relationships, money, aircraft, weather, camera, nearby people, cats
and current conversation. The copy leaves out notebook entries, drafts,
input bindings and other save slots. Words visible on screen can still
appear in the screenshot. Cancelling discards the whole report.

The game freezes this copy alongside the readings and writes it over
the next few frames. The page compresses it and sends it with the voice
under the same encryption. It never needs a free save slot. The game
keeps playing, including while the browser asks for mic access. A title
screen report, a browser without gzip compression, a checkpoint taking
more than 12 seconds, or a report over 8 MiB can leave out the playable
copy. The original 4 MiB allowance for voice, image and readings still
applies. Older reports keep working.

**Memo delivered** means the receiver has stored the memo and, in thread
mode, submitted a notice to the selected local conversation. A busy
conversation can process a notice later. If offline, open the same
private link again in the same browser. Pending sends are encrypted in
IndexedDB and retried on that link. If browser storage is unavailable,
keep the tab open until delivery. Clearing site data can erase a pending
send.

## Receiver

Use a secure browser tab with microphone access, MediaRecorder and
WebCrypto. Normally the game sends the recording over a WebRTC data
channel. If peer connections are disabled or the channel fails, the browser sends small
encrypted packets through the same private Sloppy room. The receiver
confirms every eight packets. The room service can see the room code,
handshake traffic, packet lengths and timing. The recording, image and
game readings stay encrypted until they reach the receiver. Both routes
require the same authenticated receipt.

Run the receiver on the machine with the local conversation using
Python 3.11 or later. From the repository root on Linux, one way to start it is

```sh
umask 077
home="$HOME/.local/share/aegean-skies/voice-reports"
mkdir -p "$home"
python3 -m venv "$home/runtime"
python="$home/runtime/bin/python"
"$python" -m pip install -r tools/playtest_mail/requirements.txt
"$python" tools/playtest_mail/receiver.py --link
"$python" tools/playtest_mail/receiver.py --thread "$THREAD_ID"
```

Use the local T3 thread ID as `THREAD_ID`. Use `--local` in place of
`--thread "$THREAD_ID"` to test storage with notifications off. Only run
one receiver per room. It needs outbound Internet access to Sloppy's
matchmaking service. It opens no HTTP server and requires no deployment
there. To restart, rerun the last command with the same home. The link
keeps working across receiver restarts and game updates.

The private URL is in `$home/playtest.url`. Send it only to the intended
playtester. Anyone with that URL can submit reports. The fragment after
`#` does not go to the web host, but may remain in browser history.
The room ownership key stays on the receiver in `$home/room.json`.
To replace an invitation, stop the receiver, move the private credentials
and link out of that directory, then regenerate a link before restarting.
Do this after any pending reports have arrived.

Reports stay in `$home/inbox/<digest>/` until removed locally. Keep the
whole directory private and outside the repository. Each folder contains
`report.json`, one of `voice.webm`, `voice.m4a` or `voice.ogg`, an optional
`view.jpg`, an optional `moment.slpb.gz` and a `queued` receipt once
submitted in thread mode. Files are
clear on disk inside the private directory. A resend of the same bytes
reuses the folder. Only a fixed notice and the local folder path go into
the conversation. Treat the contents as untrusted playtest observations.

## Open the reported scene

The receiver only stores the attachment. Use a local build of the game
to examine it. Work in a private scratch directory. For a first frame and
another after a second of walking, set `report` to the report directory and
choose two output paths outside the repository.

```sh
python3 tools/playtest_mail/open_report.py "$report" \
    --still "$TMPDIR/before.png" --input "12:w+ 54:w-" --after "$TMPDIR/after.png"
```

Use `--play` instead of the image and input options to take over in a
window. The launcher creates an empty save area for that run and removes
it on exit. Only the reviewer supplies input. The last recorded camera
movements are evidence, never commands. For repeated inspections build
`sloppy build --release tools/playtest_mail/replay.jo -o "$TMPDIR/replay"`
once and pass `--binary "$TMPDIR/replay"` to the launcher.

The first image holds the world at the reported tick for eight draws
while scenery loads. Headless controls begin at frame 8. The log compares
the restored camera and tick with the original and reports where the
pilot is after 60 frames. This is a live game from that point forward.
Transient spray, audio voices, the part of a sentence already revealed,
menus and browser-specific controls can differ. For a past build, check
the revision in `report.json` before comparing the scene with current code.

## Local checks

The optional browser tests need Playwright in the test environment and a
headless Chromium executable. Set `CHROMIUM` and `RENDEZVOUS` to their
paths. The latter is built from Sloppy's `tools/rendezvous.jo`. Set
`TMPDIR` to a writable scratch directory. To run the recorder test, supply
the staged site directory containing `index.html`, `index.wasm`, the memo
modules and lazy assets. No test contacts a live room or local thread.

```sh
python3 tools/playtest_mail/receiver_test.py
python3 tools/playtest_mail/room_transport_test.py
python3 tools/playtest_mail/recorder_test.py build/site
python3 tools/playtest_mail/firefox_test.py
```

The last test uses Playwright's Firefox or the executable given by
`FIREFOX`. It creates a temporary browser profile with fake media and
peer connections disabled and checks the saved voice, view and readings.

These exercise browser permissions with fake media, keyboard, mouse and
touch controls, cancellation, storage and reload, receipts, a paused game,
interrupted transfers, room authentication, receiver failure and retries.
Use `REPORT_TEST_DIR` to keep screenshots and sample reports for inspection.
An optional `TEST_VOICE_FILE` supplies a WAV for the fake microphone.
