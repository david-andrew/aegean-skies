"""Small notation for our Part III transcription. Units are quarter notes.

Pitches sound as written here, including all transpositions. C4 is middle C.
'/' stacks parts, a space moves right and '-' is a rest. '~' continues a tie.
Timings stay rational through tuplets and ties until we make the performance.
"""
from fractions import Fraction as Q
from functools import lru_cache


@lru_cache(maxsize=None)
def pitch(name):
    if isinstance(name, int):
        return name
    degree = 'CDEFGAB'.index(name[0])
    alter = sum({'#': 1, 'b': -1, 'x': 2}[c] for c in name[1:-1])
    return 12 * (int(name[-1]) + 1) + (0, 2, 4, 5, 7, 9, 11)[degree] + alter


def lengths(pattern, n):
    if isinstance(pattern, str) and pattern and pattern[0].isalpha():
        # w whole, m dotted half, h half, d dotted quarter, q quarter,
        # l dotted eighth, e eighth, s sixteenth, t thirty-second, u sixty-fourth.
        lengths = dict(w=4, m=3, h=2, d=Q(3, 2), q=1, l=Q(3, 4),
                       e=Q(1, 2), s=Q(1, 4), t=Q(1, 8), u=Q(1, 16))
        pattern = [lengths[c] for c in pattern]
    if isinstance(pattern, (list, tuple)):
        assert len(pattern) == n, (pattern, n)
        return list(map(Q, pattern))
    return [Q(pattern)] * n


def gradient(dynamic, n):
    if isinstance(dynamic, tuple):
        start, end = dynamic
        return [round(start + (end - start) * j / max(1, n - 1)) for j in range(n)]
    if isinstance(dynamic, list):
        assert len(dynamic) == n, (dynamic, n)
        return dynamic
    return [dynamic] * n


class Score:
    def __init__(self, qpm=50, meter='3/4'):
        self.bars, self.ends = [], {}
        self.meter, self.qpm = meter, qpm
        self.beat = Q(0)

    def bar(self, page, rehearsal=None, *, meter=None, qpm=None, ramp=False,
            direction=None, length=None):
        self.meter, self.qpm = meter or self.meter, qpm or self.qpm
        bar = dict(page=page, meter=self.meter, qpm=self.qpm, notes=[])
        if rehearsal:
            bar['rehearsal'] = rehearsal
        if direction:
            bar['direction'] = direction
        if length:
            bar['length'] = length
        if ramp:
            bar['ramp'] = True
        self.bars.append(bar)
        measure = Bar(self, bar, self.beat, Q(length) if length else Q(self.meter) * 4)
        self.beat += measure.size
        return measure


class Bar:
    def __init__(self, score, data, beat, size):
        self.score, self.data, self.beat, self.size = score, data, beat, size

    def put(self, part, at, duration, midi, velocity, tied=False):
        assert 0 <= at < self.size and duration > 0, (self.data['page'], part, at, duration)
        assert 0 <= midi < 128 and 0 < velocity < 128, (part, midi, velocity)
        key = part, midi
        if tied:
            end, note = self.score.ends[key]
            assert end == self.beat + at, (self.data['page'], key, end, self.beat + at)
            note[2] += duration
        else:
            note = [part, at, duration, midi, velocity]
            self.data['notes'].append(note)
        self.score.ends[key] = self.beat + at + duration, note

    def line(self, part, pitches, rhythm=None, velocity=55, at=0, *, shift=0, gate=1):
        """One desk or several parallel desks in score order. Expand chords and doublings."""
        notes = pitches.split() if isinstance(pitches, str) else pitches
        parts = part.split()
        times = lengths(self.size - Q(at) if rhythm is None else rhythm, len(notes))
        dynamics = gradient(velocity, len(notes))
        pos = Q(at)
        for name, duration, v in zip(notes, times, dynamics):
            if name != '-':
                chord = name.split('/') if isinstance(name, str) else name
                if isinstance(chord, int):
                    chord = [chord]
                assert len(parts) == 1 or len(chord) in (1, len(parts)), (parts, chord)
                for j in range(max(len(chord), len(parts))):
                    token = chord[j % len(chord)]
                    if token == '-':
                        continue
                    tie = isinstance(token, str) and token.startswith('~')
                    p = pitch(token[1:] if tie else token)
                    self.put(parts[j % len(parts)], pos, duration * Q(gate), p + shift, v, tie)
            pos += duration
        return pos

    def hold(self, parts, chord, velocity=55, length=None, at=0):
        self.line(parts, [chord], length, velocity, at)

    def run(self, part, notes, at, span, velocity, **kwargs):
        if isinstance(notes, str):
            notes = notes.split()
        return self.line(part, notes, Q(span) / len(notes), velocity, at, **kwargs)

    def roll(self, part, pair, at, span, count, velocity):
        self.run(part, (pair.split() * count)[:count], at, span, velocity)
