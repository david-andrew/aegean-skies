"""Exercise a staged game, offline queue and real recorder in muted headless Chromium.

Pass a directory containing the built web game. Connects only to loopback
for static files and a temporary Sloppy rendezvous. The browser
receives a fake audio device. Optional REPORT_TEST_DIR saves evidence.
"""
import asyncio
import gzip
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit

from playwright.async_api import async_playwright
from receiver import invitation, receiver
from room import serve
from room_transport_test import Rendezvous, free_port, rendezvous_binary, serve_static

FLAGS = "?AEGEAN_TITLE=0&AEGEAN_QUALITY=low&SLOPPY_NO_AUDIO=1"


def chromium_args():
    args = ["--mute-audio", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
    if os.environ.get("REPORT_VULKAN"):
        args.extend(["--use-angle=vulkan", "--enable-features=Vulkan", "--disable-vulkan-surface",
                     "--use-vulkan=native", "--ignore-gpu-blocklist"])
    else:
        args.extend(["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
    if os.environ.get("TEST_VOICE_FILE"):
        args.append("--use-file-for-fake-audio-capture=" + os.environ["TEST_VOICE_FILE"])
    return args


async def check(game, tmp, out, server, base):
    cfg = invitation(tmp / "room")
    link = base + FLAGS + "#report=" + cfg["room"] + "." + cfg["secret"]
    records = []
    requests = []
    errors = []

    async def submit(thread, dest):
        assert thread == "test"
        records.append(dest)
        return True

    async def fetch(route):
        if not route.request.url.startswith(base):
            errors.append("off-site request")
            await route.abort()
            return
        path = urlsplit(route.request.url).path.strip("/") or "index.html"
        requests.append(path)
        file = (game / path).resolve()
        if not file.is_relative_to(game) or not file.is_file():
            await route.fulfill(status=404)
        elif path == "memo-room.js":
            js = file.read_text()
            assert "server = SERVER" in js
            await route.fulfill(content_type="text/javascript",
                                body=js.replace("server = SERVER", "server = " + json.dumps(server)))
        else:
            await route.continue_()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"), args=chromium_args())
        ctx = await browser.new_context(viewport={"width":1120, "height":640}, has_touch=True)
        await ctx.route("**/*", fetch)
        page = await ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: print(msg.text[:220]) if msg.type == "error" else None)
        await ctx.add_init_script("""
          if (!navigator.mediaDevices) return;
          window.testTracks = [];
          const open = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
          navigator.mediaDevices.getUserMedia = async c => {
            window.testConstraints = c;
            if (window.testDeny) throw new DOMException("denied", "NotAllowedError");
            const tracks = await open(c);
            window.testTracks.push(...tracks.getTracks());
            return tracks;
          };
        """)
        page.set_default_timeout(45000)
        mic = page.get_by_role("button", name="Record a voice memo")
        send = page.get_by_role("button", name="Stop and send memo")

        async def snap(name):
            if out:
                await page.screenshot(path=out / (name+".png"))

        async def quiet():
            assert await page.evaluate("() => window.testTracks.every(t => t.readyState === 'ended')")

        async def play(url):
            await page.goto(url, wait_until="domcontentloaded", timeout=120000)
            await page.wait_for_function("() => document.querySelector('canvas')?.width>100 && !document.getElementById('aegean-loading')",
                                         timeout=120000)

        host = None
        try:
            await play(base + FLAGS + "&AEGEAN_NO_WORLD=1")
            await page.keyboard.press("F4")
            assert not any(k.startswith("memo") for k in requests)
            assert not await page.locator("#aegean-reports").count()
            assert not await page.evaluate("window.testTracks.length")
            print("ordinary link leaves recorder and microphone alone")
            await page.goto("about:blank")
            await play(link)
            await mic.wait_for(timeout=120000)
            assert not await page.evaluate("window.testTracks.length")
            await snap("rest")
            await page.evaluate("testDeny = true")
            await mic.tap()
            await page.get_by_text("Allow microphone access").wait_for()
            await page.evaluate("testDeny = false")
            await mic.click()
            await send.wait_for()
            assert await page.evaluate("testConstraints") == {
                "audio": {"channelCount": 1, "echoCancellation": False,
                          "noiseSuppression": False, "autoGainControl": False}, "video": False}
            await page.keyboard.press("Shift+F4")
            await mic.wait_for()
            await quiet()
            assert not records and "memo-room.js" not in requests
            print("denial and cancel send nothing and release the mic")
            await page.set_viewport_size({"width":375, "height":667})
            await snap("phone")
            await mic.tap()
            await send.wait_for()
            await snap("phone-live")
            await page.get_by_role("button", name="Cancel").tap()
            await quiet()
            await page.set_viewport_size({"width":1120, "height":640})
            await page.keyboard.press("F4")
            await send.wait_for()
            await snap("live")
            await page.wait_for_timeout(2900)
            await page.keyboard.press("F4")
            await page.get_by_text("Saved on this device").wait_for()
            await quiet()
            await snap("waiting")
            assert not records
            print("offline memo queued, reloading")
            store = receiver(tmp / "room", "test", submit)
            host = asyncio.create_task(serve(**cfg, receive=store, server=server))
            await page.reload(wait_until="domcontentloaded", timeout=120000)
            await page.get_by_text("Memo delivered").wait_for(timeout=130000)
            await snap("delivered")
            assert len(records) == 1
            first = records[0]
            meta = json.loads((first/"report.json").read_text())
            assert (first/"view.jpg").stat().st_size > 7000, "missing or blank frame"
            assert meta["game"].startswith("build ") and "gull" in meta["game"].lower(), meta
            rows = meta["game"].split("trail ms ", 1)[1].splitlines()[1:]
            assert 1 <= len(rows) <= 128 and all(len(line.split()) == 12 for line in rows)
            times = [int(line.split()[0]) for line in rows]
            assert times == sorted(times) and -8000 <= times[0] <= times[-1] <= 0
            assert 0 <= meta["lagMs"] < 60000 and 1500 <= meta["durationMs"] < 65000, meta
            assert (first/"queued").exists() and (first/"voice.webm").stat().st_size > 512
            assert not await page.evaluate("window.testTracks.length")
            raw = gzip.decompress((first/"moment.slpb.gz").read_bytes())
            assert raw.startswith(b"SLPB\x01") and len(raw) > 100000
            print("reload delivered one memo with voice, state, frame and checkpoint", len(raw))
            await page.keyboard.press("p")
            await mic.click()
            await send.wait_for()
            await page.wait_for_timeout(1700)
            await send.click()
            await page.get_by_text("Memo delivered").wait_for()
            await quiet()
            assert len(records) == 2 and "view pause " in (records[1]/"report.json").read_text()
            assert gzip.decompress((records[1]/"moment.slpb.gz").read_bytes()) != raw
            print("pause menu captured and delivered")
            if out:
                for ix, dest in enumerate(records):
                    for f in dest.iterdir():
                        (out/(str(ix)+"-"+f.name)).write_bytes(f.read_bytes())
            assert not errors, errors
        except Exception:
            print("errors", errors[:4])
            await snap("failure")
            raise
        finally:
            if host:
                host.cancel()
                await asyncio.gather(host, return_exceptions=True)
            await browser.close()


async def main():
    game = Path(sys.argv[1]).resolve()
    assert (game/"index.wasm").is_file()
    out = os.environ.get("REPORT_TEST_DIR")
    if out:
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.WARNING)
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        port = free_port()
        rv = Rendezvous(rendezvous_binary(tmp), port, tmp)
        httpd = serve_static(0, game)
        try:
            await rv.start()
            await check(game, tmp, out, "ws://127.0.0.1:" + str(port),
                        "http://127.0.0.1:%s/" % httpd.server_port)
        finally:
            rv.stop()
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    asyncio.run(main())
