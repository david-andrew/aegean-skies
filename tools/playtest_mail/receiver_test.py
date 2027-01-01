"""Test metadata bounds, private persistence, receipt and retry semantics."""
import asyncio
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import receiver

VOICE = b"\x1aE\xdf\xa3" + b"v"*250
PHOTO = b"\xff\xd8\xffjpeg\xff\xd9"


def packet(audio=VOICE, img=PHOTO, **fields):
    info = {"created":"2027-01-01T18:45:30.357Z", "durationMs":5100, "format":"audio/webm",
            "screen":[960, 540], "lagMs":11, "game":"build test\nworld 09:30"}
    info.update(fields)
    meta = json.dumps(info).encode()
    return struct.pack("<4sIII", b"ASV1", len(meta), len(audio), len(img)) + meta + audio + img


class Inbox(unittest.IsolatedAsyncioTestCase):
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
