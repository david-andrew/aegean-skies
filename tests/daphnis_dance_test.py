"""Regression checks for the Durand pp. 258–308 transcription.

Coordinates are printed page,
one-based bar on that page, then zero-based quarter offset inside the bar.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from daphnis import dance


# Independent count of the undotted barlines on each printed page.
COUNTS = (
    3, 3, 3, 2, 2, 3, 2, 2, 2, 2,   # 258
    2, 2, 3, 2, 2, 2, 2, 2, 2, 2,   # 268
    2, 2, 3, 4, 4, 4, 3, 3, 3, 3,   # 278
    3, 2, 2, 2, 2, 2, 2, 2, 2, 2,   # 288
    2, 2, 2, 2, 4, 4, 4, 4, 4, 5,   # 298
    8,
)
METERS = {(258, 1): 5, (263, 1): 3, (264, 1): 5, (280, 2): 3,
          (284, 2): 5, (302, 1): 3, (307, 2): 2}
# Figures 199 through 221, given as (one-based bar from 258, elapsed quarters).
CUES = (
    (3, 10), (6, 25), (10, 45), (18, 79), (23, 104), (30, 139), (35, 164),
    (39, 184), (43, 204), (47, 224), (51, 244), (66, 289), (73, 324),
    (78, 349), (83, 374), (86, 389), (90, 409), (96, 439), (101, 464),
    (106, 489), (113, 510), (120, 531), (127, 552),
)
# Actual sounding extrema in this span, merging string playing techniques.
# This includes the printed octave signs at the ends of the harp sweeps.
WINDS = {
    'piccolo': (79, 106), 'piccolo2': (84, 106),
    'flute1': (61, 95), 'flute2': (60, 95), 'alto_flute': (55, 83),
    'oboe1': (62, 90), 'oboe2': (58, 90), 'english_horn': (53, 81),
    'clarinet_eb': (69, 95), 'clarinet1': (52, 90), 'clarinet2': (49, 90),
    'bass_clarinet': (37, 73), 'bassoon1': (35, 73), 'bassoon2': (37, 73),
    'bassoon3': (34, 65), 'contrabassoon': (22, 52),
    'horn1': (52, 71), 'horn2': (43, 63), 'horn3': (50, 70), 'horn4': (41, 65),
    'trumpet1': (62, 82), 'trumpet2': (56, 77), 'trumpet3': (53, 79),
    'trumpet4': (56, 77), 'trombone1': (49, 70), 'trombone2': (48, 65),
    'trombone3': (43, 68), 'tuba': (33, 57),
}
RANGES = {
    **WINDS, 'timpani': (43, 52), 'drums': (36, 81),
    'harp1': (30, 103), 'harp2': (31, 105), 'celesta': (60, 91),
    'glockenspiel': (92, 115), 'soprano': (66, 82), 'alto': (60, 77),
    'tenor': (55, 70), 'bass': (50, 65), 'violin1': (55, 100),
    'violin2': (55, 100), 'viola': (48, 93), 'cello': (36, 81),
    'contrabass': (24, 67),
}
DRUMS = {36, 38, 40, 49, 54, 76, 81}
CHOIR = {'soprano', 'alto', 'tenor', 'bass'}


def check_readings(at):
    """Sounding pitches at selected page joins, doublings and hard readings."""
    def chord(page, bar, offset, part, *expected, duration=None):
        group = at[page, bar, offset, part]
        assert sorted(group) == sorted(expected), (page, bar, offset, part, group)
        if duration is not None:
            assert all(d == duration for d, v in group.values()), (page, bar, part, group)

    chord(258, 1, 0, 'flute1', 71)
    chord(258, 1, 0, 'drums', 54)
    chord(258, 2, 0, 'trumpet1', 65, duration=F(1, 2))
    chord(258, 3, 0, 'alto_flute', 58)
    chord(259, 3, 0, 'violin1', 58, 61, 65)
    chord(261, 1, F(3, 4), 'trumpet1', 73)
    chord(262, 2, 0, 'violin1', 58, 61, 64)
    chord(262, 2, 0, 'violin2', 58, 61, 65)
    chord(263, 3, F(4, 3), 'alto_flute', 71)
    chord(264, 1, 0, 'clarinet2', 63)
    chord(264, 1, 2, 'english_horn', 66, duration=3)
    chord(264, 1, 2, 'bass_clarinet', 69, duration=3)
    chord(264, 2, 0, 'trombone3', 58, duration=F(5, 2))
    chord(267, 1, F(9, 2), 'horn4', 58)
    chord(267, 2, F(9, 2), 'horn4', 59)
    for bar in (1, 2):
        chord(268, bar, 0, 'harp1', 45, 57)
        chord(268, bar, 0, 'harp2', 33, 45)
        chord(268, bar, 1, 'harp1', 82, 94)
        chord(268, bar, 1, 'harp2', 70, 82)
        chord(268, bar, 1, 'contrabass', 57)
    for part in ('trombone3', 'tuba'):
        chord(269, 2, 0, part, 57)
    chord(270, 2, 0, 'trumpet4', 60)
    chord(272, 1, F(19, 4), 'harp1', 103)
    chord(272, 2, 0, 'bassoon1', 66, duration=F(1, 2))
    chord(272, 2, 0, 'bass_clarinet', 42, duration=F(21, 2))
    chord(274, 1, F(19, 4), 'harp2', 105)
    chord(274, 1, 2, 'cello', 59, 71, duration=3)
    chord(274, 1, 2, 'bassoon1', 71, duration=1)
    chord(274, 2, 0, 'contrabassoon', 28)
    chord(275, 2, 1, 'clarinet2', 70)
    chord(276, 1, 0, 'horn2', 56, duration=5)
    chord(276, 1, 0, 'horn3', 58, duration=5)
    chord(276, 2, 0, 'oboe2', 82)
    chord(277, 1, 2, 'trombone2', 61, duration=2)
    chord(277, 1, 4, 'trombone2', 62, duration=F(1, 4))
    chord(277, 1, 4, 'horn4', 55, duration=F(1, 4))
    chord(277, 2, 3, 'trombone3', 68)
    chord(278, 1, 2, 'oboe1', 77, duration=F(1, 2))
    chord(278, 1, 2, 'viola', 77, duration=F(1, 3))
    for page, bar in [(278, 2), (279, 1)]:
        chord(page, bar, 1, 'violin2_pizz', 55, 65, 70)
        for desk, pitch in enumerate((76, 74, 71, 68), 1):
            chord(page, bar, 3, 'trumpet'+str(desk), pitch, duration=2)
    for page, bar in [(279, 2), (280, 1)]:
        chord(page, bar, 1, 'trumpet3', 72, duration=2)
    chord(279, 1, 0, 'clarinet_eb', 90)
    chord(280, 2, 0, 'contrabassoon', 25, duration=21)
    for j, pitch in enumerate((83, 80, 83, 83, 85, 83, 80, 81, 82)):
        chord(281, 2, F(j, 3), 'oboe1', pitch)
    for j in range(9):
        chord(282, 2, F(j, 3), 'piccolo', 106 - j)
    chord(282, 1, 2, 'tuba', 37, duration=21)
    chord(283, 4, 0, 'trombone3', 47, duration=6)
    chord(284, 2, 0, 'harp1', 41, 43)
    chord(286, 3, 0, 'horn4', 48, duration=4)
    chord(288, 2, 0, 'trombone2', 53, duration=10)
    chord(289, 1, 1, 'tenor', 59, 63)
    for beat in (F(2, 3), F(7, 3)):
        chord(290, 1, beat, 'clarinet1', 65)
        chord(290, 1, beat, 'bass_clarinet', 53)
        chord(290, 1, beat, 'viola', 53)
    chord(290, 1, 4, 'contrabass_pizz', 33)
    chord(290, 2, 4, 'contrabass_pizz', 37)
    chord(290, 2, 0, 'bassoon2', 37, duration=15)
    chord(292, 1, 0, 'bassoon3', 40, duration=10)
    assert at[293, 1, 0, 'violin1'][77][1] > at[293, 1, 1, 'violin1'][77][1]
    assert at[293, 1, 1, 'drums'][38][1] > at[293, 1, 1, 'drums'][49][1]
    assert at[293, 2, 0, 'cello'][40][1] < at[293, 2, 4, 'cello'][40][1]
    chord(294, 2, F(13, 3), 'english_horn', 73)
    assert at[295, 1, 0, 'drums'][38][1] < 60
    chord(295, 2, F(4, 3), 'bass_clarinet', 69)
    chord(297, 1, 1, 'harp1', 83, 95)
    chord(297, 1, 1, 'harp2', 59, 71)
    chord(298, 2, 3, 'drums', 38, 40, 49)
    chord(299, 1, 3, 'drums', 40, 49, 76)
    for p, j, h3, h4 in [(298, 2, 61, 52), (299, 1, 60, 53)]:
        chord(p, j, 4, 'violin1', 73, 76)
        chord(p, j, 4, 'viola', 52, h3)
        chord(p, j, 4, 'horn3', h3)
        chord(p, j, 4, 'horn4', h4)
    chord(299, 2, 0, 'contrabassoon', 22)
    chord(302, 1, 0, 'contrabass_pizz', 35, 47)
    chord(303, 4, 0, 'clarinet2', 74)
    for j in (1, 3):
        for k in range(13):
            offset = 1 + F(k, 4)
            bar, t = j + int(offset // 3), offset % 3
            fl = at[304, bar, t, 'flute1']
            assert len(fl) == 1
            for part in ('clarinet1', 'clarinet2'):
                chord(304, bar, t, part, *fl)
    for k in (0, 2):
        chord(304, 3, 1 + F(k, 3), 'bassoon1', 59)
        chord(304, 3, 1 + F(k, 3), 'viola', 56, 59)
    for j, pitches in enumerate(((64, 67), (66, 70), (70, 73))):
        chord(305, 1, 2 + F(j, 3), 'violin1', *pitches)
    chord(305, 3, 0, 'trumpet4', 65)
    chord(307, 2, 0, 'violin1', 85, 93, duration=F(1, 4))
    chord(307, 2, 0, 'violin2', 81, 93, duration=F(1, 4))
    chord(307, 2, 0, 'viola', 73, 76, duration=F(1, 4))
    chord(307, 2, 0, 'cello_pizz', 45, 52, 61, duration=1)
    for bar in range(2, 6):
        for part, pitch in [('horn1', 69), ('horn4', 57)]:
            chord(307, bar, 1, part, pitch)
            chord(307, bar, F(3, 2), part, pitch - 2)
        chord(307, bar, F(3, 2), 'glockenspiel', 111, 113, 115)
    for part, pitches in [('soprano', [81]), ('alto', [73, 76]),
                          ('tenor', [64, 69]), ('bass', [57, 61])]:
        chord(308, 1, 0, part, *pitches, duration=F(29, 2))
    for j in range(3):
        chord(308, 1, F(j, 3), 'viola', 61 + j, 64 + j, 69 + j)
    for j in range(52):
        # From the second beat of 308.1 through the last sixteenth of 308.7.
        bar, t = divmod(1 + F(j, 4), 2)
        chord(308, bar + 1, t, 'piccolo2', (97, 95)[j % 2], duration=F(1, 4))
        chord(308, bar + 1, t, 'viola', *((64, 69, 73), (65, 71, 75))[j % 2],
              duration=F(1, 4))
        chord(308, bar + 1, t, 'contrabass', 45, (52, 53)[j % 2], duration=F(1, 4))
    chord(308, 8, 0, 'drums', *DRUMS, duration=F(1, 2))
    chord(308, 8, 0, 'glockenspiel', 105, 109, 112)
    chord(308, 8, 0, 'contrabass', 33, 52)


def verify():
    if not __debug__:
        raise SystemExit('Run python3 verify.py with assertions enabled.')
    bars = dance.build()
    again = dance.build()
    assert bars == again and len(bars) == sum(COUNTS) == 138
    assert all(x is not y and x['notes'] is not y['notes'] and
               all(a is not b for a, b in zip(x['notes'], y['notes']))
               for x, y in zip(bars, again))
    del again
    coords = [(p, j) for p, count in enumerate(COUNTS, 258) for j in range(1, count + 1)]
    cues = {idx: (str(fig), q) for fig, (idx, q) in enumerate(CUES, 199)}
    at = defaultdict(dict)
    by_part, extrema = defaultdict(list), defaultdict(set)
    meters, onsets, changes = Counter(), Counter(), Counter()
    shortest = 576
    quarters, beats, attacks = 0, 0, 0
    for idx, ((p, j), bar) in enumerate(zip(coords, bars), 1):
        beats = METERS.get((p, j), beats)
        assert bar['page'] == p and bar['meter'] == f'{beats}/4', (p, j)
        assert bar.get('length', beats) == beats
        assert bar['qpm'] == 168 and not bar.get('ramp')
        assert (bar.get('rehearsal'), quarters) == cues.get(idx, (None, quarters))
        assert bar.get('rehearsal_at', 0) == 0 and bar['notes']
        meters[beats] += 1
        previous = -1
        for part, t, d, pitch, v in bar['notes']:
            assert t >= previous
            previous = t
            assert type(pitch) is int and 0 <= pitch <= 127
            assert type(v) is int and 1 <= v <= 127
            assert isinstance(t, (int, F)) and isinstance(d, (int, F))
            assert 0 <= t < beats and d > 0 and quarters + t + d <= 576
            group = at[p, j, t, part]
            assert pitch not in group, ('duplicate', p, j, t, part, pitch)
            group[pitch] = d, v
            by_part[part].append((quarters + t, quarters + t + d, pitch, p, j, t))
            base = part.removesuffix('_pizz').removesuffix('_trem')
            extrema[base].add(pitch)
            attacks += 1
            shortest = min(shortest, d)
            onsets[quarters+t] += 1
            changes[quarters+t] += 1
            changes[quarters+t+d] -= 1
        quarters += beats
    assert meters == {5: 87, 3: 39, 2: 12} and quarters == 576
    assert len(by_part) == 52 and attacks == 29612
    assert shortest == F(1, 24) and max(onsets.values()) == onsets[480] == 68
    # Treat releases before attacks sharing a timestamp. These counts
    # exclude instrument envelopes extending beyond the score's note-offs.
    sounding = peak = 0
    for t, change in sorted(changes.items()):
        sounding += change
        assert sounding >= 0
        if t == 480:
            assert sounding == 73
        peak = max(peak, sounding)
    assert peak == 73 and sounding == 0
    assert {k: (min(q), max(q)) for k, q in extrema.items()} == RANGES
    assert extrema['drums'] == DRUMS
    # Allow independent unisons where moving viola triplets pass through
    # held notes in the other division. Check releases across bars as well.
    overlaps = []
    for part, notes in by_part.items():
        ends = {}
        for t, end, pitch, p, j, offset in sorted(notes):
            voice = 0 if part in WINDS or part == 'timpani' else pitch
            if ends.get(voice, 0) > t:
                overlaps.append((part, p, j, offset, pitch))
            ends[voice] = max(ends.get(voice, 0), end)
    assert overlaps == [('viola', 283, 3, F(5, 3), 56),
                        ('viola', 283, 4, F(1, 3), 51)], overlaps
    # The second flute player doubles on piccolo.
    desk = sorted(by_part['flute2'] + by_part['piccolo2'])
    assert all(a[1] <= b[0] for a, b in zip(desk, desk[1:]))
    assert min(t for k in CHOIR for t, *_ in by_part[k]) == 360
    assert max(end for notes in by_part.values() for _, end, *_ in notes) == F(1149, 2)
    final = bars[-1]['notes']
    assert len(final) == 49
    assert all(t == 0 and d == F(1, 2) and (part == 'drums' or pitch % 12 in (9, 1, 4))
               for part, t, d, pitch, v in final)
    check_readings(at)


class DanceTest(unittest.TestCase):
    def test_closing_dances(self):
        verify()


if __name__ == '__main__':
    unittest.main()
