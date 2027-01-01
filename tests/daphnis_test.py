"""The playable Part III covers the score, including both transcription joins."""
import json
import sys
import unittest
import zlib
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import music_pack
from daphnis import continuation
from daphnis.performance import timetable

MUSIC = ROOT / 'data/music'
ID = 'daphnis-lever-du-jour'


class DaphnisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bars = continuation()
        cls.beats, cls.times, _ = timetable(cls.bars)
        notes, cls.performance, sections = music_pack.build(ID)
        cls.blob, cls.frames, cls.events = music_pack.pack(notes, sections=sections)

    def test_score_follows_the_printed_pages(self):
        # The opening MIDI covers 155–157 and meets 158 on the same page.
        pages = [int(bar['page']) for bar in self.bars]
        self.assertEqual(pages, sorted(pages))
        self.assertEqual(set(pages), set(range(193, 309)))
        figures = [int(b['rehearsal']) for b in self.bars if 'rehearsal' in b]
        self.assertEqual(figures, list(range(158, 222)))
        self.assertEqual(len(self.bars) + 19, 376)
        for i, bar in enumerate(self.bars):
            length = self.beats[i+1] - self.beats[i]
            self.assertGreater(self.times[i+1], self.times[i])
            for desk, at, duration, pitch, *_ in bar['notes']:
                # A tied note may finish in another bar.
                self.assertTrue(0 <= Fraction(at) < length, (bar['page'], desk, at))
                self.assertGreater(Fraction(duration), 0)
                self.assertTrue(0 <= pitch <= 127)
        self.assertEqual(self.performance['bars'], 19+len(self.bars))
        self.assertEqual(self.performance['continuation']['172']['bar'], 88)
        self.assertEqual(pages[238-20:240-20], [257, 258])

    def test_horns_are_tied_into_the_new_phrase(self):
        self.assertAlmostEqual(self.times[0], 73.2)
        bridge = round(self.times[0]*music_pack.RATE)
        sustained = [p for start,d,p,op,*_ in self.events
                     if op & 15 == music_pack.BRASS and start < bridge < start+d]
        self.assertEqual(sorted(sustained), [54, 57, 62, 66])

    def test_mus4_keeps_the_individual_colours(self):
        sections = {event[3]//16 - 1 for event in self.events}
        self.assertTrue({6, 7, 9, 10, 11, 12, 13, 14} <= sections)
        self.assertTrue(any(e[3] & 15 == music_pack.CHOIR for e in self.events))
        self.assertTrue(any(e[4] != e[5] for e in self.events))
        self.assertTrue(any(e[6] != 4096 for e in self.events))
        self.assertTrue(all(e[6] > 0 and e[7] > 0 for e in self.events))
        self.assertEqual(self.frames, max(e[0]+e[1] for e in self.events) + 2*music_pack.RATE)

    def test_rebuild_matches_the_shipped_performance(self):
        current = (MUSIC / (ID+'.z')).read_bytes()
        raw = zlib.decompress(current, -15)
        self.assertEqual(raw[:4], b'MUS4')
        # Deflate encoders can differ from one host to the next.
        self.assertTrue(zlib.decompress(self.blob, -15) == raw)
        row = json.loads((MUSIC / 'catalogue.json').read_text())[113]
        self.assertEqual((row['id'], row['station']), (ID, 'Title'))
        self.assertEqual((row['frames'], row['bytes'], row['notes']),
                         (self.frames, len(current), len(self.events)))
        timing = json.loads((MUSIC / 'performance.json').read_text())[ID]
        for key in ('bars', 'continuation', 'quarter_map'):
            self.assertEqual(timing[key], json.loads(json.dumps(self.performance[key])))


if __name__ == '__main__':
    unittest.main()
