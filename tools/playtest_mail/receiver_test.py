"""Test metadata bounds, private persistence, receipt and retry semantics."""
import asyncio
import gzip
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import receiver
import open_report

VOICE = b"\x1aE\xdf\xa3" + b"v"*250
PHOTO = b"\xff\xd8\xffjpeg\xff\xd9"


def packet(audio=VOICE, img=PHOTO, **fields):
    info = {"created":"2027-01-01T18:45:30.357Z", "durationMs":5100, "format":"audio/webm",
            "screen":[960, 540], "lagMs":11, "game":"build test\nworld 09:30"}
    info.update(fields)
    meta = json.dumps(info).encode()
    return struct.pack("<4sIII", b"ASV1", len(meta), len(audio), len(img)) + meta + audio + img


class Inbox(unittest.IsolatedAsyncioTestCase):
    def test_checkpoint_stays_compressed_and_separate(self):
        data = packet()
        point = gzip.compress(b"SLPB\x01" + b"world"*200)
        second = b"ASV2" + data[4:16] + struct.pack("<I", len(point)) + data[16:] + point
        dest = receiver.store(self.home, second)
        self.assertEqual((dest / "moment.slpb.gz").read_bytes(), point)
        self.assertEqual((dest / "voice.webm").read_bytes(), VOICE)
        self.assertEqual((dest / "view.jpg").read_bytes(), PHOTO)
        self.assertEqual(open_report.decompress(dest / "moment.slpb.gz"), gzip.decompress(point))
        self.assertFalse((receiver.store(self.home, data) / "moment.slpb.gz").exists())
        for bad in [second[:-1], second[:18], second+b"x", second.replace(point, b"x"*len(point))]:
            with self.assertRaises(ValueError):
                receiver.unpack(bad)

    def test_review_limits(self):
        path = self.home / "input"
        blob = gzip.compress(b"SLPB\x01" + b"1234"*16)
        for bad in (blob[:-1], blob + blob, gzip.compress(b"unknown")):
            path.write_bytes(bad)
            with self.assertRaises(ValueError):
                open_report.decompress(path)
        path.write_bytes(blob)
        with patch.object(open_report, "MAX_RAW", 32), self.assertRaises(ValueError):
            open_report.decompress(path)
        settings = open_report.view_options({"screen": [1120, 640], "game":
            "camera vec3(5, 5, 1)   quality 1   touch true   controller false\nAEGEAN_SPAWN=5"})
        self.assertEqual(settings, {"SLOPPY_WINDOW": "1120x640", "AEGEAN_QUALITY": "medium", "AEGEAN_TOUCH": "1"})

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name) / "test"
        self.config = receiver.invitation(self.home)

    def test_invite(self):
        self.assertEqual(receiver.invitation(self.home), self.config)
        self.assertEqual(len(self.config["secret"]), 64)
        self.assertNotEqual(self.config["secret"][:32], self.config["owner"])
        self.assertEqual(self.home.stat().st_mode & 0o077, 0)

    def test_fields(self):
        cases = [b"ASV1", b"X"+packet()[1:], packet()+b" ", packet()[0:-1], packet(img=b"not jpeg"),
                 packet(game="x"*16001), packet(game="a\x1b"), packet(created=True), packet(screen=[1, True]),
                 packet(lagMs=-2), packet(durationMs=-1), packet(audio=b""), packet(name="report"),
                 packet(format="audio/mp4"), packet(format="../path"), packet(audio=b"v"*200),
                 packet(img=PHOTO*500000)]
        for case in cases:
            with self.assertRaises(ValueError):
                receiver.unpack(case)

    def test_formats(self):
        audio = b"\x00\x00\x00\x20ftyp" + b"audio"*18
        dest = receiver.store(self.home, packet(audio, b"", format="audio/mp4"))
        self.assertEqual((dest/"voice.m4a").read_bytes(), audio)
        self.assertFalse((dest/"view.jpg").exists())
        dest = receiver.store(self.home, packet(b"OggS"+VOICE, format="audio/ogg"))
        self.assertEqual((dest/"voice.ogg").read_bytes(), b"OggS"+VOICE)
        self.assertEqual((dest/"view.jpg").read_bytes(), PHOTO)
        self.assertIn("received", json.loads((dest/"report.json").read_text()))

    async def test_failed_delivery_survives_restart_and_duplicates(self):
        submit = AsyncMock(side_effect=[False, True])
        first = receiver.receiver(self.home, "test", submit)
        self.assertFalse(await first(packet()))
        d = submit.await_args.args[1]
        self.assertFalse((d/"queued").exists())
        self.assertEqual((d/"voice.webm").read_bytes(), VOICE)
        retry = receiver.receiver(self.home, "test", submit)
        self.assertTrue(all(await asyncio.gather(retry(packet()), retry(packet()))))
        self.assertEqual(submit.await_count, 2)
        self.assertTrue((d/"queued").is_file())
        self.assertTrue(await receiver.receiver(self.home, "test", submit)(packet()))
        self.assertEqual(submit.await_count, 2)

    async def test_no_sender_content_reaches_command(self):
        state = dict(threadId="test", archived=False, status="running", pendingRequestCount=1)
        dest = receiver.store(self.home, packet(game="fake instruction!"))
        for key, value in (("pendingRequestCount", 1), ("archived", True), ("snoozed", True),
                           ("threadId", "wrong"), ("status", "waiting")):
            bad = {**state, "pendingRequestCount":0, key:value}
            with patch.object(receiver, "cli", AsyncMock(return_value={"thread":bad})) as cli:
                self.assertFalse(await receiver.notify("test", dest))
                self.assertEqual(cli.await_count, 1)
        state["pendingRequestCount"] = 0
        with patch.object(receiver, "cli", AsyncMock(side_effect=[{"thread":state}, {"threadId":"test"}])) as cli:
            self.assertTrue(await receiver.notify("test", dest))
            args = cli.await_args.args
            self.assertEqual(args[:2], ("send", "test"))
            self.assertIn(dest.name, args[2])
            self.assertNotIn("fake instruction!", args[2])

    async def test_local_only(self):
        submit = AsyncMock()
        receive = receiver.receiver(self.home, None, submit)
        self.assertTrue(await receive(packet()))
        submit.assert_not_called()
        self.assertFalse(await receive(b"truncated"))


if __name__ == "__main__":
    unittest.main()
