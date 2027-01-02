"""Record on Firefox with peer connections disabled. No real mic, thread or remote service."""
import asyncio
import gzip
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

from playwright.async_api import async_playwright
from receiver import invitation, receiver
from room import serve
from room_transport_test import ROOT, Rendezvous, free_port, rendezvous_binary


async def record(playwright, tmp, server):
    site = ROOT / "site/web"
    cfg = invitation(tmp / "room")
    saved = []

    async def submit(thread, path):
        assert thread == "test"
        saved.append(path)
        return True

    async def fetch(route):
        url = urlsplit(route.request.url)
        if url.netloc != "127.0.0.1:9012":
            await route.abort()
        elif url.path == "/":
            await route.fulfill(content_type="text/html", body="<canvas width=480 height=300></canvas>")
        elif url.path in ("/memo.js", "/memo-room.js", "/memo-queue.js"):
            script = (site / url.path[1:]).read_text()
            if url.path == "/memo-room.js":
                assert "server = SERVER" in script
                script = script.replace("server = SERVER", "server = " + json.dumps(server))
            await route.fulfill(content_type="text/javascript", body=script)
        else:
            await route.abort()

    browser = await playwright.firefox.launch(
        executable_path=os.environ.get("FIREFOX"), headless=True,
        firefox_user_prefs={"media.peerconnection.enabled": False,
                            "media.navigator.streams.fake": True,
                            "media.navigator.permission.disabled": True,
                            "media.volume_scale": "0.0"})
    host = asyncio.create_task(serve(cfg["room"], cfg["owner"], cfg["secret"],
                                     receiver(tmp / "room", "test", submit), server=server))
    try:
        page = await browser.new_page()
        await page.route("**/*", fetch)
        await page.goto("http://127.0.0.1:9012/")
        assert await page.evaluate("!window.RTCPeerConnection && !!navigator.mediaDevices.getUserMedia")
        await page.evaluate("""async ([room, key]) => {
          const {mountRecorder} = await import('/memo.js');
          const {outbox} = await import('/memo-queue.js');
          const canvas = document.querySelector('canvas');
          canvas.getContext('2d').fillRect(0,0,100,100);
          window.testRecorder = mountRecorder(canvas, room, key, 'test', outbox);
        }""", [cfg["room"], cfg["secret"]])
        await page.keyboard.press("F4")
        await page.evaluate("""() => {
          const t = testRecorder.ticket();
          testRecorder.frame('Gull at the quay');
          testRecorder.checkpoint(t, new TextEncoder().encode('SLPB\\x01test'));
        }""")
        await page.locator("button.live").wait_for(timeout=8000)
        await page.wait_for_timeout(1100)
        await page.locator("button.live").click()
        await page.get_by_text("Memo delivered").wait_for(timeout=20000)
        assert len(saved) == 1
        info = json.loads((saved[0] / "report.json").read_text())
        assert info["game"] == "Gull at the quay" and info["screen"] == [480, 300]
        assert next(saved[0].glob("voice.*")).stat().st_size > 500
        assert (saved[0] / "view.jpg").stat().st_size > 100
        assert gzip.decompress((saved[0] / "moment.slpb.gz").read_bytes()) == b"SLPB\x01test"
        print("Firefox", browser.version, "sent voice, view and readings with WebRTC disabled")
    finally:
        host.cancel()
        await asyncio.gather(host, return_exceptions=True)
        await browser.close()


async def main():
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        rv = Rendezvous(rendezvous_binary(tmp), free_port(), tmp)
        try:
            await rv.start()
            async with async_playwright() as playwright:
                await record(playwright, tmp, f"ws://127.0.0.1:{rv.port}")
        finally:
            rv.stop()


if __name__ == "__main__":
    asyncio.run(main())
