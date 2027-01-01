"""Daphnis et Chloé, Durand D. & F. 9127 (1913), printed pp. 258–308.

The first two bars finish the descent leading to figure 199. The dotted
3+2 divisions inside a 5/4 measure do not start new measures. The pulse
continues at the Animé of 194 (quarter = 168), resumed on p. 253.

Except where a semitone displacement is specified at the call site, notes
are in concert pitch, scientific octave numbers, C4 = MIDI 60. In a line,
a bare note inherits the previous octave (no automatic octave wrapping).
Accidentals are explicit, including those implied by a key or earlier note.
'+' stacks pitches, '-' rests, ':n' lasts n units, '*n' repeats, '!' accents
and a trailing apostrophe halves an attack. Ties are single long notes.
Times are in quarters. tri, six and eight take units of 1/3, 1/4 and 1/2.
Velocities are a single level, a tuple of points on a hairpin, or a list
of individual levels (one per event in the phrase, including rests).
Phrasing, releases and velocity curves are a performance interpretation.
"""
from fractions import Fraction as _F
from functools import lru_cache as _cache
import re as _re

# The digits in each entry are the individual bar lengths, in quarters.
# One entry per printed page, starting with the page in the left comment.
_PAGES = (
    # 258
    '555', '555', '555', '55', '55', '333', '55', '55', '55', '55',
    # 268
    '55', '55', '555', '55', '55', '55', '55', '55', '55', '55',
    # 278
    '55', '55', '533', '3333', '3333', '3333', '355', '555', '555', '555',
    # 288
    '555', '55', '55', '55', '55', '55', '55', '55', '55', '55',
    # 298
    '55', '55', '55', '55', '3333', '3333', '3333', '3333', '3333', '32222',
    # 308
    '22222222',
)
# Page and one-based measure number within the page for 199 through 221.
_FIGURES = (
    (258, 3), (259, 3), (261, 1), (264, 2), (267, 1), (270, 2), (272, 2),
    (274, 2), (276, 2), (278, 2), (280, 2), (284, 2), (286, 3), (288, 2),
    (290, 2), (292, 1), (294, 1), (297, 1), (299, 2), (302, 1), (303, 4),
    (305, 3), (307, 2),
)
_PART = dict(
    pic='piccolo', pic2='piccolo2', fl='flute1', f2='flute2', af='alto_flute',
    ob='oboe1', o2='oboe2', eh='english_horn', eb='clarinet_eb',
    cl='clarinet1', c2='clarinet2', bc='bass_clarinet',
    b1='bassoon1', b2='bassoon2', b3='bassoon3', cf='contrabassoon',
    h1='horn1', h2='horn2', h3='horn3', h4='horn4',
    t1='trumpet1', t2='trumpet2', t3='trumpet3', t4='trumpet4',
    r1='trombone1', r2='trombone2', r3='trombone3', tu='tuba',
    ti='timpani', dr='drums', ha='harp1', hb='harp2',
    ce='celesta', gl='glockenspiel',
    so='soprano', al='alto', te='tenor', ba='bass',
    v1='violin1', v2='violin2', va='viola', vc='cello', cb='contrabass',
)
_T = _F(1, 3)
_S = _F(1, 4)
_E = _F(1, 2)
# GM drum map. Castanets use the high wood block on the basic kit.
_TAMB, _TRI, _CYM, _BD, _SD, _MIL, _CAST = 54, 81, 49, 36, 38, 40, 76


@_cache(None)
def _part(desk):
    stem, _, ext = desk.partition('_')
    return _PART[stem] + ('_' + ext if ext else '')


@_cache(None)
def _pitches(token, octv=4):
    pitches = []
    for p in token.split('+'):
        m = _re.fullmatch(r'([a-g])(bb|b|#|x)?(\d?)', p)
        if not m:
            raise ValueError('bad note ' + token)
        letter, accidental, octave = m.groups()
        octv = int(octave) if octave else octv
        pitches.append(12*(octv+1) + (0, 2, 4, 5, 7, 9, 11)['cdefgab'.index(letter)]
                       + {None: 0, 'b': -1, 'bb': -2, '#': 1, 'x': 2}[accidental])
    return tuple(pitches), octv


def _levels(v, count):
    if isinstance(v, tuple):
        # Piecewise linear hairpins, both ends included.
        for i in range(count):
            x = i * (len(v)-1) / max(1, count-1)
            j = min(len(v)-2, int(x))
            yield round(v[j]+(v[j+1]-v[j])*(x-j))
    elif isinstance(v, list):
        if len(v) != count:
            raise ValueError((v, count))
        yield from v
    else:
        for _ in range(count):
            yield v


class _Score:
    def __init__(self):
        self.first, self.bars, self.m = {}, [], []
        for p, code in enumerate(_PAGES, 258):
            self.first[p] = len(self.bars)
            for ch in code:
                self.m.append(int(ch))
                self.bars.append(dict(page=p, meter=ch+'/4', qpm=168, notes=[]))
        for fig, (page, bar) in enumerate(_FIGURES, 199):
            self.bars[self(page, bar)]['rehearsal'] = str(fig)
        self.bars[self(258, 3)]['direction'] = 'Danse générale'
        self.bars[self(307, 2)]['direction'] = '2/4'

    def __call__(self, page, bar=1):
        if page not in self.first or not 0 < bar <= len(_PAGES[page-258]):
            raise ValueError((page, bar))
        return self.first[page]+bar-1

    def n(self, i, parts, start, dur, pitch, v, shift=0):
        """Emit an attack in one or more desks. A part@N doubles N semitones away."""
        start, dur = _F(start), _F(dur)
        if not (0 <= i < len(self.m) and 0 <= start < self.m[i]
                and dur > 0 and 0 < v < 128):
            raise ValueError((i, parts, start, dur, pitch, v))
        if isinstance(pitch, str):
            pitch = _pitches(pitch)[0]
        if isinstance(pitch, int):
            pitch = (pitch,)
        for desk in parts.split():
            desk, _, octv = desk.partition('@')
            delta = shift + (int(octv) if octv else 0)
            for p in pitch:
                if not 0 <= p+delta <= 127:
                    raise ValueError((i, desk, p, delta))
                self.bars[i]['notes'].append([_part(desk), start, dur, p+delta, v])

    def line(self, i, parts, t, unit, seq, v, shift=0, gate=1):
        """Phrase measured in 'unit' quarters, may continue across pages."""
        events, octv = [], 4
        for token in seq.split():
            tok, _, reps = token.partition('*')
            tok, _, span = tok.partition(':')
            a, st = '!' in tok, "'" in tok
            tok = tok.strip("!'")
            d = unit * _F(span or 1)
            if tok == '-':
                notes = ()
            else:
                notes, octv = _pitches(tok, octv)
            events.extend([(notes, d, a, st)] * int(reps or 1))
        t = _F(t)
        for (notes, d, a, st), level in zip(events, _levels(v, len(events))):
            while t >= self.m[i]:
                t -= self.m[i]
                i += 1
            if notes:
                self.n(i, parts, t, d*(_E if st else _F(gate)), notes, level+9*a, shift)
            t += d

    def tri(self, i, parts, t, seq, v, shift=0, gate=1):
        self.line(i, parts, t, _T, seq, v, shift, gate)

    def six(self, i, parts, t, seq, v, shift=0, gate=1):
        self.line(i, parts, t, _S, seq, v, shift, gate)

    def eight(self, i, parts, t, seq, v, shift=0, gate=1):
        self.line(i, parts, t, _E, seq, v, shift, gate)

    def roll(self, i, t, d, key, v, step=_S):
        """Realise a percussion roll at the specified subdivision."""
        count = _F(d, step)
        if count.denominator != 1 or count <= 0:
            raise ValueError((i, t, d, step))
        self.line(i, 'dr', t, step, 'c4*'+str(count), v, key-60, _E)


def _slide(s, i, part, t, d, p, q, v, tail=_E, steps=None):
    """Discretise a printed glissando between MIDI pitches p and q."""
    xs = range(p, q, 1 if p < q else -1) if steps is None else steps
    dt = _F(d, len(xs))
    for x, level in zip(xs, _levels(v, len(xs))):
        while t >= s.m[i]:
            t -= s.m[i]
            i += 1
        s.n(i, part, t, dt, x, level)
        t += dt
    if tail:
        while t >= s.m[i]:
            t -= s.m[i]
            i += 1
        s.n(i, part, t, tail, q, v[-1])


def _ruff(s, i, t, count, v):
    for j in range(count):
        a = t-(count-j)*_F(1, 16)
        k = i
        if a < 0:
            k -= 1
            a += s.m[k]
        s.n(k, 'dr', a, _F(1, 16), _MIL, v-23+5*j)
    s.n(i, 'dr', t, _E, _MIL, v)


def _before(s, i, t, parts, p, v, d=_F(1, 12)):
    if t < d:
        i -= 1
        t += s.m[i]
    s.n(i, parts, t-d, d, p, v)


def _pulse(p, beats):
    """Full beats in triplets, then an isolated ordinary eighth before a rest."""
    return f'{p}*{3*beats} {p}:3/2'


# Printed 258–264. The approach to 199, then figures 199–201.
def _lead(s):
    # Two bars before 199. The descent on 257 contracts to muted
    # trumpets in thirds, then to the three F horns on the next downbeat.
    n, tri = s.n, s.tri
    i = s(258)
    for parts, p in (('fl ob', 'b4'), ('f2 o2', 'fx4'), ('af bc', 'g3'),
                     ('eh', 'c#4'), ('cl c2', 'd#4')):
        n(i, parts, 0, _E, p, 53)
    n(i, 'dr', 0, _E, _TAMB, 52)
    tri(i, 'h2', 0, _pulse('g3', 3), 53, gate='4/5')
    s.line(i, 'h4', 3, 2*_T, 'g3 ab a', (53, 73))
    n(i+1, 'h4', 0, _E, 'bb3', 77)
    for part, p in [('t3', 'd#4'), ('t4', 'c#4')]:
        tri(i, part, 0, _pulse(p, 3), 54, gate='4/5')
    for part, p, run in [('t1', 'b4', 'b4 a# a g# g f# e#'),
                       ('t2', 'fx4', 'fx4 f# e# e d# d c#')]:
        tri(i, part, 0, p+'*9', 54, gate='4/5')
        tri(i, part, 3, run+':3/2', (54, 78))
    s.line(i, 'va_pizz', 3, 2*_T, 'g3 g# a', (54, 70))
    n(i+1, 'va_pizz', 0, 1, 'a#3', 77)
    n(i+1, 'v1_pizz', 1, 1, 'c#4+e#4', 91)
    n(i+1, 'v2_pizz', 1, 1, 'a#3', 90)
    for part, p in [('h1', 'f4'), ('h2', 'bb3'), ('h3', 'db4')]:
        tri(i+1, part, 0, p+'*15', [78, 84, 90, 89, 86, 83, 80, 77, 74, 71, 68, 65, 62, 59, 56],
            gate='6/7')
        n(i+2, part, 0, _E, p, 52)
    # 199. One bar of low flutes before the violins take up the pulse.
    i += 2
    for part, p in [('fl', 'e#4'), ('f2', 'c#4'), ('af', 'a#3')]:
        tri(i, part, 0, p+'*15', [53, 61, 69, 77, 74, 71, 68, 65, 62, 59, 56, 53, 50, 47, 44],
            gate='6/7')
        n(i+1, part, 0, _E, p, 43)
    n(i, 'cb_pizz', 0, 1, 'a#3', 53)
    n(i, 'va_pizz', 1, 1, 'e#4+c#4', 77)
    n(i, 'vc_pizz', 1, 1, 'a#3', 77)


# Divided seconds, p.259 onwards. Three desks, answered in the winds.
_a = ('e#4 f# e# d d# e', 'c#4 d c# bb3 b c4', 'a#3 b a# g g# a')
# F natural belongs to the inner line. The upper line returns to
# F sharp, with a clarifying sharp in the first statement (259.2).
_b = ('e#4 f# g g# a g# g b f#', 'c#4 d eb e f e d# g# d',
      'a#3 b c4 c# d c# c e b3')
_ch = 'e#4+c#4+a#3'


def _thirds(s, i, parts, t, music, v):
    """Three parallel desks, or one divisi section."""
    desks = parts.split() if ' ' in parts else [parts]*3
    if len(desks) != 3 or len(music) != 3:
        raise ValueError((parts, music))
    for part, line in zip(desks, music):
        s.tri(i, part, t, line, v)


def _dance_bass(s, i, v, short=False):
    for part, pattern in [('ti', 'a2 - e3 a2 e3'), ('vc_pizz', 'a2 - e2 a2 e2'),
                         ('cb_pizz', 'a1 - e1 a1 e2')]:
        s.line(i, part, 0, 1, ' '.join(pattern.split()[:3 if short else 5]), v)


def _call(s, i, parts, v=78, shift=0):
    """Accented sixteenth pickup and a tied, diminishing answer."""
    s.six(i, parts, 3*_S, 'c#6! g#5!:10 d# e e# f# fx g#',
          [v, v-2, v-9, v-11, v-14, v-18, v-21, v-24], shift)


def _first_dance(s):
    n, tri, six = s.n, s.tri, s.six
    for k in range(10):
        # pp.259–262
        i = s(259)+k
        soft = k >= 8
        _dance_bass(s, i, 49 if soft else 54)
        n(i, 'ha', 1, 2, 'bb3+db4+f4', 56)
        n(i, 'va_pizz', 1, 1, _ch, 44 if soft else 55)
        if k >= 6:
            n(i, 'dr', 1, 2, _CYM, 42)  # sponge stick
        if not soft:
            for part, p in [('ob', 'e#4'), ('o2', 'c#4'), ('eh', 'a#3')]:
                n(i, part, 1, 1+_E if k%2 else 2+_E, p, 62)
            tri(i, 'v1', 0, _pulse(_ch, 2 if k%2 else 3),
                [53, 56, 59, 80, 71, 61, 51] if k%2 else [52, 57, 63, 81, 76, 71, 66, 61, 56, 51],
                gate='6/7')
            if k:
                n(i, 'v2', 0, _E, _ch, 52)
            _thirds(s, i, 'v2', 2 if k%2 else 3, _b if k%2 else _a, 54)
        else:
            # The 262.2 sharp is on C in the first violins in both
            # impressions. Keep E natural against E sharp in the seconds.
            tri(i, 'v1', 0, _pulse(_ch if k == 8 else 'e4+c#4+a#3', 1), (52, 43))
            n(i, 'v2', 0, _E, _ch, 43)
            _thirds(s, i, 'v2', 1, _a, 43)
            _thirds(s, i, 'v2', 3, _a, 43)
            _thirds(s, i, 'ob o2 eh', 1, _a, (51, 42))
            for part, p in [('ob', 'e#4'), ('o2', 'c#4'), ('eh', 'a#3')]:
                n(i, part, 3, _E, p, 42)
        if k in (2, 3):
            _call(s, i, 'eb')
        if k in (4, 5):
            # E-flat clarinet, written in six flats.
            six(i, 'eb', 1, 'f#5! g f# e# f# f e f e d# e d# b4 c5 c# d', (77, 54, 74), 3)
        if k in (6, 7):
            _call(s, i, 'cl t1@-12')
    # Staggered, overlapping sixteenths from the E-flat and A clarinets.
    six(s(262), 'eb', 1, 'a#5! b a# a a# a g# g d d# e f e f f# g f# g g# a a#\'', 45, 3)
    six(s(262, 2), 'cl', 1, 'e6 f e d# e d# d c# g#5 a a# b a# b b# c#6 b#5 c#6 d d# e\'', 44, -3)


def _bridge(s):
    """The three 3/4 bars on 263 and return to 5/4 on the next page."""
    n, tri, six = s.n, s.tri, s.six
    i = s(263)
    # Flute and the little clarinet take over the top of the arabesque
    # separately. At beat 2 of the middle bar the A clarinet plays 8va.
    six(i, 'fl eb', 1, "c#6! d# c# b#5 c#6 b#5 b a f# g# a b", (44, 53))
    n(i+1, 'eb', 1, _S, 'd6', 53)
    six(i+1, 'fl', 1, "d6! eb d c# d c# c b5 g a b c6 d# e d# d b5 c6 c# d f#'", (54, 77))
    six(i+1, 'cl', 1, "d6 eb d c# d c# c b5 g a b c6 d#'", (54, 65))
    six(i+2, 'eb', 1, 'd#6! e d# d b5 c6 c# d', (65, 74))
    # The English horn and oboes take the three strands from vln II.
    a1 = ('f#4 g# f# d# e e#', 'd#4 e d# b#3 c#4 cx', 'b3 c#4 b3 g# a a#')
    a2 = ('g4 a g e f f#', 'eb4 f eb c# d d#', 'c4 d c a3 bb b')
    for k, (ch, ans, lines) in enumerate(((_ch, 'b3+d#4+f#4', a1),
                                      ('b3+d#4+f#4', 'c4+eb4+g4', a2),
                                      ('c4+eb4+g4', 'd4+f#4+a4', None))):
        j = i+k
        _dance_bass(s, j, [49, 56, 65][k], True)
        n(j, 'dr', 1, 2, _CYM, 45+5*k)
        n(j, 'ha' if not k else 'hb', 1, 2, ['cb4+eb4+gb4', 'c4+eb4+g4', ans][k], 51+4*k)
        tri(j, 'v1', 0, ch+'*3', (43+5*k, 50+5*k))
        n(j, 'v1', 1, _E, ans, 52+5*k)
        n(j, 'v2', 0, _E, ch, 48+4*k)
        if k:
            for part, p in zip(('ob', 'o2', 'eh'), reversed(ch.split('+'))):
                n(j, part, 0, _E, p, 50+7*k)
        if lines:
            n(j, 'va_pizz', 1, 1, ans, 49+5*k)
            _thirds(s, j, 'ob o2 eh', 1, lines, (51+5*k, 47+10*k))
            _thirds(s, j, 'v2', 1, lines, (44+6*k, 50+8*k))
    for who, seq in (('af v2', 'a4 b a f# g a'), ('bc v2', 'f#4 g f# d e f#'),
                    ('c2 va', 'd4 e d b3 c4 d'), ('b2 va', 'a3 b a f# g a')):
        tri(i+2, who, 1, seq, (57, 67))
    i = s(264)
    _dance_bass(s, i, (68, 90))
    s.line(i, 'b3 cf@-12', 0, 1, "a2' - e2' a2'", (56, 82))
    n(i, 'cf', 4, _E, 'e1', 86)
    n(i, 'b3', 4, _E, 'e3', 86)  # upper note of the split E
    s.roll(i, 1, 2, _CYM, (48, 63))
    n(i, 'dr', 3, 2, _CYM, 66)
    six(i, 'pic pic2 eb', 0, 'e#6 f# e# e b#5 c#6 cx d#', (74, 80))
    six(i, 'pic pic2 eb fl cl@-12 c2@-12', 2,
        'f#6! g# e# f# g#! a fx g# a! bb g# a', (77, 90))
    for who, seq in [('af v2', 'b4 c#5 b4 f# a b'), ('bc v2', 'f#4 a f# d# e f#'),
                    ('eh va', 'd#4 f# d# b3 c#4 d#'), ('b1 va', 'b3 c#4 b3 f# a b')]:
        tri(i, who, 0, seq, (67, 77))
    n(i, 'c2', 0, _E, 'd#4', 68)
    n(i, 'v2', 2, _E, 'a4+c5', 75)
    n(i, 'v2_pizz', 3, 1, 'c#4+f#4+a4+c#5', 84)
    n(i, 'v2_pizz', 4, 1, 'd4+f#4+a4+d5', 88)
    n(i, 'hb', 0, 2, 'eb4+f#4+b4', 65)
    s.line(i, 'hb', 2, 1, 'c4+f#4+a4+c5 c#4+f#4+a4+c#5 d4+f#4+a4+d5', (74, 88))
    for who, seq in [('ob v1', 'c5 b4 c5 c# b#4 c#5 d c# d'),
                    ('o2 v1', 'a4 f# a a f# a c5 a4 c5'),
                    ('b1 va', 'f#4 d# f# f# d# f# a f# a'),
                    ('b2 va', 'c4 b3 c4 c# b#3 c#4 d c# d')]:
        tri(i, who, 2, seq, (77, 89))
    n(i, 'eh', 2, 3, 'f#4', 77)
    n(i, 'bc', 2, 3, 'a4', 77)
    s.line(i, 'af', 2, 1, 'c5 c# d', (78, 88))
    s.line(i, 'h4', 2, 1, 'c4 c# d', (77, 88))


# Printed 264–269. Figures 202 and 203.
def _foundation(s, i, v, tie=False):
    _dance_bass(s, i, v)
    s.line(i, 'b3 cf@-12', 0, 1, "a2:3/2 -:1/2 e2' a2'" if tie else "a2' - e2' a2'", v)
    s.n(i, 'b3', 4, _E, 'e3', v[-1] if isinstance(v, tuple) else v)
    s.n(i, 'cf', 4, _E, 'e1', v[-1] if isinstance(v, tuple) else v)


def _figure202(s):
    n, tri, six = s.n, s.tri, s.six
    i = s(264, 2)
    # Finishing notes of the preceding crescendo.
    n(i, 'o2 v1', 0, _E, 'c#5', 90)
    n(i, 'h4', 0, _E, 'f4', 90)
    n(i, 'ob v1', 0, _E, 'e#5', 90)
    n(i, 'af', 0, _E, 'e#5', 90)
    n(i, 'eh bc va', 0, _E, 'a#4', 90)
    n(i, 'va', 0, _E, 'e#4', 90)
    for a in range(2):
        j = i+a
        _foundation(s, j, 89, True)
        # Tutti call over the three-note ostinato. Piccolo II and both
        # oboes are in unison with their principals, flute enters on beat 2.
        _call(s, j, 'pic@12 pic2@12 ob o2 af@-12 eh@-12 cl c2', 91)
        six(j, 'fl bc@-24', 1, 'g#6!:10 d# e e# f# fx g#', (91, 71))
        six(j, 'eb', 1, 'g#6!:10 d# e e# f# fx g#', (57, 68))
        for part, p in [('h1', 'f4'), ('h2', 'bb3'), ('h3', 'db4'), ('v2', 'e#5+c#5+a#4')]:
            tri(j, part, 0, _pulse(p, 3-a), (92, 85), gate='6/7')
        for part, p in [('t1', 'e#5'), ('t2', 'c#5'), ('t3', 'a#4')]:
            tri(j, part, 1, _pulse(p, 1), [100, 91, 86, 78])
        n(j, 't4', 3*_S, _S, 'c#5', 99)
        n(j, 't4', 1, 2+_E, 'g#4', 93)
        for part, p in [('r1', 'e#4'), ('r2', 'c#4'), ('r3', 'a#3'), ('tu', 'a2')]:
            n(j, part, 0, 2+_E, p, 74)
        for key in (_TRI, _CYM, _MIL, _TAMB):
            n(j, 'dr', 1, 2 if key in (_CYM, _TRI) else 1, key, 89)
        n(j, 'ha', 1, 2, 'bb3+db4+f4+bb4+db5+f5+bb5', 92)
        # Slow-moving initial A sharp high above the other five desks.
        d = 3-a
        n(j, 'v1', 1, d-1+_T, 'a#5+c#5+a#4', 94)
        n(j, 'va', 1, d-1+_T, 'e#4+c#4+a#3', 93)
        n(j, 'b1', 1, d-1+_T, 'e#4', 93)
        n(j, 'b2', 1, d-1+_T, 'c#4', 92)
        if a == 0:
            top = 'f#5 e# d d# e e#'
            mid = 'd5 c# bb4 b c5 c#'
            low = 'b4 a# g g# a a#'
            horn = 'bb3 cb4 bb3 g ab a bb'
        else:
            top = 'f#5 g g# a g# g c#6 f#5 e#'
            mid = 'd5 eb e f e d# g# d c#'
            low = 'b4 b# c#5 d c# c e b4 a#'
            horn = 'bb3 b c4 c# d c# c e b3 bb'
        for who, music in [('v1', top), ('v1 va@-12 b2@-12', mid), ('v1 va@-12', low)]:
            tri(j, who, d+_T, music+':3/2', (88, 80 if a else 88))
        tri(j, 'va b1', d+_T, top.replace('5', '4').replace('6', '5')+':3/2', (87, 82))
        tri(j, 'h4', d, horn+':3/2', (83, 91))
    # 265.2 to 266.2. Players exchange and then double the descending
    # sixteenths. This is also where the third trumpet drops out.
    i = s(265, 2)
    for part, p in [('h1', 'f4'), ('h2', 'bb3'), ('h3', 'db4'), ('v2', 'e#5+c#5+a#4')]:
        tri(i, part, 0, p+'*3' if part == 'v2' else _pulse(p, 1), (84, 54))
    _foundation(s, i, (83, 52, 65))
    _foundation(s, i+1, (65, 78))
    _foundation(s, i+2, (78, 102))
    n(i, 'ha', 1, 2, 'bb3+db4+f4+bb4+db5+f5', 55)
    s.roll(i, 1, 14, _TAMB, (32, 54, 82))
    seq = 'c#6! b#5 c#6 b#5 b a# b a# a g# a g# fx g# a a# a a# b b#'
    six(i, 'pic@12 fl ob eb', 1, seq, (54, 77))
    n(i+1, 'pic@12 ob fl eb', 1, _S, 'c#6', 78)
    six(i+1, 'pic2@12 o2 c2', 1, seq, (77, 87))
    n(i+2, 'pic2@12 o2 c2', 1, _S, 'c#6', 89)
    for j in (1, 3):
        who = 'pic@12 fl ob cl eb' + (' pic2@12 o2 c2' if j == 3 else '')
        six(i+2, who, j, 'c#6! b#5 b a# fx g# a a#', (91 if j == 1 else 98, 103))
        six(i+2, 'af eh', j, 'c#5! b#4 b a# fx g# a a#', (91, 101))
    # The semitone shifts in the inner string parts are intentional.
    top = 'e#5 f# e# d d# e'
    middle = 'c#5 d c# a#4 b b#'
    bottom = 'a#4 b a# g g# a'
    for j, t in ((i, 1), (i, 3), (i+1, 0), (i+1, 2)):
        v = (54 + (j-i)*15 + t*2, 63 + (j-i)*15 + t*2)
        tri(j, 'v1 v2@-12', t, top, v)
        tri(j, 'v1 va@-12', t, middle, v)
        tri(j, 'v2 va@-12', t, bottom, v)
    tri(i+1, 'v1 v2@-12', 4, 'e#5 f# g', (81, 84))
    tri(i+1, 'v1 va@-12', 4, 'c#5 d d#', (81, 84))
    tri(i+1, 'v2 va@-12', 4, 'a#4 b b#', (81, 84))
    for who, seq in [('v1 v2@-12', 'f#5 g g# g g# a g# a a# a a# b a# b b#'),
                    ('v1 va@-12', 'd5 d# e d# e f e f f# f f# g f# g g#'),
                    ('v2 va@-12', 'b4 b# c#5 b#4 c#5 d c# d d# d d# e d# e f')]:
        tri(i+2, who, 0, seq, (84, 102))
    tri(i+2, 'b1', 1, 'eb4 e f e f f# f f# g f# g g#', (90, 102))
    tri(i+2, 'b2', 1, 'c4 c# d c# d d# d d# e d# e e#', (90, 102))
    tri(i+2, 'bc', 3, 'a3 a# b a# b b#', (90, 102))
    tri(i+2, 'h2', 4, 'f#3 g g#', 104)
    tri(i+2, 'h3', 4, 'a#3 b c4', 104)
    n(i+2, 'r1', 4, 1, 'c#3', 91)


# The two-beat figure which punctuates 203. The second beat has two
# ordinary eighths, even in the parts which immediately resume triplets.
def _punch(s, i, t, version, finish=True):
    n, tri = s.n, s.tri
    direct = version == 0  # initial statement on 267
    v = (102, 108) if direct else (77, 96)
    for group, seq in (
        ('pic@12 ob eb v1 bc@-24 t1@-12 v2@-12 va@-24', 'c#6 d d#'),
        ('pic2@12 o2 v1 t2@-12 v2@-12 va@-24', 'a5 a# b'),
        ('fl@12 cl c2 v1 t4@-12 v2@-12 va@-24', 'e5 f f#'),
        ('h3', 'c#4 d d#'), ('h4', 'd3 e f'),
        ('h1@12 b2' if direct else 'b3', 'e3 f f#'),
        ('b1 h2' if direct else 'b2 h2', 'a3 bb b')):
        if version == 2:
            group = ' '.join(z for z in group.split() if z[0] != 't')
        tri(i, group, t, seq, v)
    if not direct:
        tri(i, 'eh b1 h1', t, 'c#4 d d#', v)
        n(i, 'cf', t, 1, 'a1', v[0])
        n(i, 'tu', t, 1, 'a2', v[0])
    for key in (_SD, _TAMB):
        s.roll(i, t, 1, key, v, _T)
    if not finish:
        return
    # Above the orchestral C major chord the doubled G/D-sharp/B rises
    # a third. The end of the figure is changed in the lower desks.
    v = [108, 106] if direct else [98, 108]
    for group, seq in (
        ('pic@12 v1 eb', "e6 g'"), ('pic2@12 v1', "b#5 d#6'"),
        ('ob', "e6 d#'"), ('o2', "b#5 b'"),
        ('fl@12 cl c2 v1', "g5 b'"), ('bc', "e4 g'"),
        ('h3', "e4 f'"),
        # F in the fourth horn, printed sharp only from the repeat.
        ('h4', "g3 bb'" if i == s(267) else "g3 b'"),
        ('h1' if direct else 'b3', "g3 b'" if not direct else "g4 g'"),
        ('h2', "c4 eb'"),
        ('b1' if direct else 'b1 h1', "c4 e'" if direct else "e4 g'"),
        ('b2', "g3 b'" if direct else "b#3 d#4'"),
        ('v2 va@-12', "e5+c5+g4 g5+b4'")):
        s.eight(i, group, t+1, seq, v)
    if direct:
        s.eight(i, 'b3 cf@-12 vc cb@-12', t+1, "e2 e3'", v)
    else:
        s.eight(i, 'eh', t+1, "e4 g'", v)
        s.eight(i, 'cf', t+1, "e2 e3'", v)
        s.eight(i, 'tu', t+1, "e2 e3'", v)
        n(i, 'dr', t+1+_E, _E, _CYM, 109)
    for part, p in [('r1', 'g4' if direct else 'c#4'),
                   ('r2', 'd#4' if direct else 'g#3'), ('r3', 'b3')]:
        n(i, part, t+1+_E, _S, p, 106)
    if direct:
        n(i, 'tu', t+1+_E, _S, 'e2', 108)
    if version != 2:
        # Upper and lower stands in each of the three divisions take
        # different multiple stops at the very end of the slur.
        n(i, 'v2', t+1+_E, _S, 'eb4+a4+f5+g3+f4+eb5', 105)
        n(i, 'va', t+1+_E, _S, 'g3+d#4+a4+f4', 105)
        s.eight(i, 't1', t+1, "e5 g'", v)
        s.eight(i, 't2', t+1, "c5 d#'" if direct else "c5 eb'", v)
        s.eight(i, 't3', t+1, "c5 f'", v)
        s.eight(i, 't4', t+1, "g4 b'", v)
    else:
        n(i, 'v2', t+1+_E, _S, 'f5+d#5', 105)
        n(i, 'va', t+1+_E, _S, 'f4+d#4', 105)
    for key in (_TAMB, _SD):
        n(i, 'dr', t+1, _E, key, 101)
        n(i, 'dr', t+1+_E, _E, key, 107)
    _ruff(s, i, t+1+_E, 2, 107)


def _figure203(s):
    n, tri = s.n, s.tri
    i = s(267)
    n(i, 'af eh', 0, _S, 'c#5', 105)
    for j in [i, i+1]:
        for part, seq in (
            ('pic@12 ob eb bc@-24 h3@-24 t1@-12', 'c#6 d d# e!:4 f e'),
            ('pic2@12 o2 t2@-12', 'a5 a# b b#!:4 c#6 b#5'),
            ('b1 h2', 'a3 bb b c4!:4 db c'),
            ('fl@12 cl c2 t4@-12 h1@-12 b2@-24', 'e5 f f# g!:4 g# g'),
            ('h4', 'd3 e f g!:4 ab g')):
            tri(j, part, 0, seq, (103, 106))
        for seq in ('c#6 d d# e! e*3 f e', 'a5 a# b b#! b#*3 c#6 b#5',
                    'e5 f f# g! g*3 g# g'):
            tri(j, 'v1 v2@-12 va@-24', 0, seq, (103, 106))
        for part, p in [('r1', 'e4'), ('r2', 'a3'), ('r3', 'e3'), ('tu', 'a2')]:
            n(j, part, 0, 4+_E, p, 105)
        s.line(j, 'b3 cf@-12', 0, 1, "a2:3/2 -:1/2 e2' a2'", 107)
        s.line(j, 'vc_pizz cb_pizz@-12', 0, 1, 'a2 - e2 a2', 106)
        s.line(j, 'ti', 0, 1, 'a2 - e3 a2 e3', 107)
        for key in [_TRI, _SD, _TAMB]:
            s.roll(j, 0, 1, key, 104, _T)
            n(j, 'dr', 1, 2 if key == _TRI else 1, key, 111)
        _ruff(s, j, 1, 3, 112)
        n(j, 'dr', 1, 2, _CYM, 110)
        s.roll(j, 2+_T, 2*_T, _SD, 99, _T)
        n(j, 'ha', 1, 1, 'g5+c6+e6+g6+c7+e7', 107)
        n(j, 'hb', 1, 1, 'g3+c4+e4+g4+c5+e5', 107)
        _punch(s, j, 3, 0)
    _sweeps(s)
    _punches(s)


def _sweeps(s):
    """268. Four harp hands and five string sections slide up together."""
    n, tri = s.n, s.tri
    for i in (s(268), s(268, 2)):
        for part, p in [('ha', 57), ('ha', 45), ('hb', 45), ('hb', 33)]:
            # A B-flat C-sharp D-flat E F G-sharp. C-sharp and D-flat
            # belong to separate strings even when sounding in unison.
            steps = [p+a+octv for octv in (0, 12, 24) for a in (0, 1, 4, 4, 7, 8, 11)]
            _slide(s, i, part, 0, 1, p, p+37, (55, 106), 1, steps+[p+36])
        for part, p in [('v1 v2', 76), ('va', 69), ('vc', 57), ('cb', 33)]:
            _slide(s, i, part, 0, 1, p, p+24, (53, 104))
        s.six(i, 'pic@12 pic2@12 fl eb ob@-12 o2@-12 cl@-12 c2@-12 bc@-24 eh@-24 b1@-24 b2@-24',
              1, 'bb6! a g# g g# g f# f', [102, 104, 103, 101, 98, 91, 85, 78])
        s.six(i, 'v1 v2@-12 va@-24', 1, 'bb6! a g# g', [102, 105, 103, 101])
        s.six(i, 'v1 v2@-12 va@-24', 2, 'g#6 g f# f', (96, 77))
        for part, p in [('b1', 'e4'), ('b2', 'c#4')]:
            n(i, part, 0, 1, p, 62)
        s.line(i, 'b3 cf@-12', 0, 1, "a2:3/2 -:1/2 e2'", [65, 79, 90])
        for part, seq in [('h1', 'e4:4 e*3 f e'), ('h2', 'a3:4 a*3 bb a'),
                         ('h3', 'c#4:4 c#*5'), ('h4', 'd3:4 d*3 e d')]:
            tri(i, part, 0, seq, [68, 103, 104, 102, 92, 79])
        for part, seq in [('t1', 'e5*4 f e'), ('t2', 'c#5*6'), ('t4', 'a4*4 bb a')]:
            tri(i, part, 1, seq, (106, 105, 78))
        for part, p in [('r1', 'a3'), ('r2', 'd3'), ('r3', 'e3')]:
            n(i, part, 1, 3+_E, p, 106)
        n(i, 'tu', 0, 3, 'a2', 62)
        s.line(i, 'ti', 0, _F(1, 8), 'a2*8', (54, 103))
        n(i, 'ti', 1, 1, 'a2', 105)
        s.line(i, 'ti', 2, 1, 'e3 a2 e3', [91, 80, 99])
        s.line(i, 'vc_pizz', 0, 1, 'a2 - e2 a2 e2', [56, 76, 102, 81, 98])
        s.line(i, 'cb_pizz', 0, 1, 'a1 - e1 a1 e2', [56, 76, 102, 81, 98])
        s.roll(i, 0, 1, _BD, (52, 99), _F(1, 8))
        n(i, 'dr', 1, _E, _BD, 109)
        for key in [_TRI, _CYM]:
            n(i, 'dr', 1, 2, key, 106)
        n(i, 'dr', 1-_F(1, 16), _F(1, 16), _SD, 79)
        n(i, 'dr', 1, 1, _SD, 107)
        for key in [_MIL, _TAMB]:
            s.roll(i, 1, 2, key, (106, 104, 77), _F(1, 8))
        n(i, 'dr', 3, _E, _MIL, 77)
        _punch(s, i, 3, 1)


def _punches(s):
    """269. Contraction to two beats, two beats, one beat, then silence
    above the trumpets. Piccolo II changes back to the second flute."""
    n, tri = s.n, s.tri
    i = s(269)
    for t in [0, 2, 4]:
        _punch(s, i, t, 2, t < 4)
        for part, p in [('r1', 'a3'), ('r2', 'd3'), ('r3', 'e3')]:
            n(i, part, t, 1 if (t == 4 and part == 'r3') else 1+_E, p, 89)
    # The last pair of slurs leads from E/A into a single A with
    # opposed stems (third trombone and tuba) on the new downbeat.
    n(i+1, 'r3 tu', 0, _S, 'a3', 108)
    s.line(i, 'vc_pizz', 0, 1, 'a2 e2 a2 e2 a2 a3 - e2 a2 e2',
           [81, 98, 82, 99, 90, 108, 106, 104, 104, 103])
    s.line(i, 'cb_pizz', 0, 1, 'a1 e2 a1 e2 a1 a2 - e1 a1 e2',
           [81, 98, 82, 99, 90, 108, 106, 104, 104, 103])
    for t in (0, 2):
        s.line(i, 'ti', t, 1, 'a2 e3', (80, 102))
    s.line(i, 'ti', 4, _F(1, 8), 'a2*8', (78, 105))
    s.line(i+1, 'ti', 0, 1, "a2' - e3 a2 e3", 106)
    for part, seq, p in [('t1', 'c#5 d d#', 'e5'), ('t2', 'a4 bb b', 'c#5'), ('t4', 'e4 f f#', 'a4')]:
        tri(i, part, 4, seq, (90, 101))
        tri(i+1, part, 0, p+'! '+p+'*14', (104, 100), gate='9/10')
    for t in [5-_F(1, 8), 5-_F(1, 16)]:
        n(i, 'dr', t, _F(1, 16), _MIL, 82)
    i += 1
    for part, p in (
        ('pic@12 ob eb v1', 'e6'), ('pic2@12 o2 v1', 'c#6'), ('fl@12 cl c2 v1', 'a5'),
        ('v2', 'a4+c#5+e5'), ('va', 'a3+c#4+e4'), ('bc eh h1 h3 b1', 'e4'),
        ('h2 b2', 'c#4'), ('h4', 'a3'), ('b3 cf@-12', 'a3')):
        n(i, part, 0, _S, p, 108)
    s.line(i, 'b3 cf@-12', 2, 1, "e2' a2'", 105)
    n(i, 'b3', 4, _E, 'e3', 105)
    n(i, 'cf', 4, _E, 'e1', 105)
    for key in (_BD, _CYM, _SD, _TAMB, _MIL):
        n(i, 'dr', 0, _E, key, 110)
    n(i, 'v1_pizz v2_pizz', 1, 1, 'a4+c#5+e5', 107)


# Printed 270–274. Figures 204 and 205.
def _fsharp_bass(s, i, v):
    # Two bass desks an octave apart on the downbeat, thereafter in unison.
    s.line(i, 'cb_pizz', 0, 1, 'f#1+f#2 - f#2 f#3 f#2', v)


def _strokes(s, i, part, t, p, count, v):
    if count not in (3, 4):
        raise ValueError(count)
    s.tri(i, part, t, _pulse(p, 1) if count == 4 else p+'*3', v, gate=_E)


def _figure204(s):
    n, tri = s.n, s.tri
    i = s(270)
    _foundation(s, i, (101, 96, 59))
    tri(i, 't1 t3', 0, 'e5 f f# g! f# f e d# d c# c b4 bb a g# g:3/2', (100, 100, 43))
    tri(i, 't2', 0, 'c#5 d d# e! d# d c# b#4 b a# a g# g f# e# e:3/2', (100, 100, 43))
    tri(i, 't4', 0, 'a4 bb b c5! b4 bb a g# g f# f e d# d c# c:3/2', (100, 100, 43))
    n(i, 'v1_pizz', 1, 1, 'g5', 105)
    n(i, 'v2_pizz', 1, 1, 'c5+e5', 104)
    n(i, 'va_pizz', 1, 1, 'c5', 103)
    # 204. The soft reprise has C-E-G above F sharp in the basses.
    # Note the change back to two ordinary flutes at the top of the page.
    i += 1
    n(i, 'va_pizz', 1, 1, 'e4+g4', 54)
    n(i, 'vc_pizz', 1, 1, 'c4+e4', 54)
    for k in range(3):
        j = i+k
        _fsharp_bass(s, j, 54)
        for part, p in [('h1', 'g4'), ('h2', 'c4'), ('h3', 'e4')]:
            tri(j, part, 0, _pulse(p, 2 if k == 2 else 3), 54, gate='6/7')
        if k < 2:
            _thirds(s, j, 'fl f2 af', 3, ('g4 a g e e# f# g:3/2', 'e4 f# e c c# d e:3/2',
                                      'c4 d c g3 g# a c4:3/2'), 53)
        else:
            _thirds(s, j, 'fl f2 af', 2, ('g4 g# a bb a g# a c#5 g#4 g:3/2',
                                     'e4 e# f# g f# e# f# a e# e:3/2',
                                     'c4 c# d eb d c# d f# c# c:3/2'), (53, 49))
        if k:
            n(j, 'vc_pizz', 1, 1, 'e3+c4', 54)
            for t in (1, 3):
                n(j, 'v2_pizz', t, 1, 'g3+bb3+e4+g4+bb4+c5+e5+g5', 54)
            # Harmonics sound one octave above the indicated harp strings.
            n(j, 'ha', 3, 2, 'e5+g5', 56)
            n(j, 'hb', 3, 2, 'e4+g4', 54)
            n(j, 'ce', 3, 2, 'e5+g5+e6+g6', 53)
    n(i+1, 'b1', 1, 9+_E, 'a#4', 54)
    n(i+1, 'b2', 1, 9+_E, 'a#3', 54)
    s.line(i+1, 'v1 va@-12', 1, 1, 'e6 g5 d#6 g5 - d6 g5 c6 g5',
           [55, 51, 55, 51, 52, 55, 51, 54, 50])
    _answer204(s)


def _answer204(s):
    n, six, tri = s.n, s.six, s.tri
    i = s(271, 2)
    # Ties sustain across the barline.
    n(i, 'b3 cf@-12', 0, 10+_E, 'f#2', 50)
    for part, p in [('h1', 'bb4'), ('h2', 'c4'), ('h3', 'e4'), ('h4', 'bb3')]:
        n(i, part, 0, 10, p, 53)
    s.line(i, 'b1 b2 vc', 1, 1, 'a#3 b# c#4 e', (43, 63))
    s.line(i+1, 'b1 b2', 0, 1, 'a4:2 g:3 f#:1/2', (67, 88, 46))
    s.line(i+1, 'vc', 0, 1, 'a4:2 g', (66, 89))
    s.line(i, 'ob o2 v1 bc@-12', 4, 1, "a#4 b# c#5 e c#6'", [54, 68, 77, 90, 71])
    s.line(i, 'v1', 4, 1, "a#3 b# c#4 e c#5'", [54, 67, 76, 90, 71])
    six(i, 'pic', 1, 'g6 f# f e f e d# a#5 g', (44, 52))
    six(i, 'fl cl', 3, 'g5 f# f e f e d# a#4 g', (54, 77))
    six(i+1, 'af eh c2', 0, 'g4 f# f e f e d# a#3 g a# d#4 e g', (77, 90, 77))
    six(i+1, 'fl cl', 3, 'g4 a# d#5 e g', (77, 54))
    six(i+1, 'pic', 4, 'g5 d#6 e g', (53, 44))
    # The upper and lower desks articulate the three parts of a chord
    # together. Preserve the independent, interlocking offbeat entrances.
    _strokes(s, i, 'v2', 0, 'a#4+c5+g5', 4, 43)
    _strokes(s, i, 'v1', 1, 'a#5+c6+g6', 4, 43)
    _strokes(s, i, 'v2', 2, 'e5+g5+c6', 4, (43, 56))
    _strokes(s, i, 'va', 3, 'a#4+c5+g5', 4, (54, 62))
    _strokes(s, i, 'v2', 4, 'e4+g4+c5', 4, (57, 72))
    _strokes(s, i+1, 'va', 0, 'a#3+e4+g4', 4, (68, 83))
    _strokes(s, i+1, 'va', 2, 'a#3+e4+g4', 4, (90, 61))
    n(i+1, 'v2_pizz', 1, 1, 'a#3+e4+c#5', 78)
    _strokes(s, i+1, 'v2', 1, 'a#3', 4, (79, 90))
    _strokes(s, i+1, 'vc', 1, 'e3', 4, (76, 90))
    _strokes(s, i+1, 'v2', 3, 'a#4+e5+g5', 4, (59, 48))
    _strokes(s, i+1, 'v1', 4, 'a#5+e6+g6', 3, 44)
    s.line(i, 'cb_pizz', 0, 1, 'f#1 - f#1 f#2 f#2 f#3 - f#3 f#2 f#2',
           [42, 44, 45, 50, 56, 65, 79, 92, 59, 42])
    s.line(i, 'vc_pizz', 4, 1, 'f#2 f#3', (55, 66))
    # Harp I shows the seven strings at the head of the glissando.
    # The downward stroke terminates in the L.H., the return in the R.H.
    descent = [z for z in range(91, 30, -1) if z%12 in (0, 3, 4, 6, 7, 10)]
    # B sharp and C natural repeated on adjacent strings.
    descent = [z for p in descent for z in ([p, p] if p%12 == 0 else [p])]
    _slide(s, i, 'ha', 1, 6, 91, 30, (41, 84), _S, descent)
    ascent = [z for z in reversed(descent) if z >= 55]
    ascent += [z+12 for z in ascent if z >= 80]
    _slide(s, i+1, 'ha', 2, 3-_S, 55, 103, (90, 51), _S, ascent[:-1])


def _figure205(s):
    n, tri, six = s.n, s.tri, s.six
    i = s(272, 2)
    # 205. First a pair of flutes and then the bassoons. Horn III now
    # has the two-note slurs previously heard in the first violins.
    n(i, 'h1', 0, _E, 'f#4', 43)
    n(i, 'h2', 0, _E, 'b3', 43)
    n(i, 'h4', 0, _E, 'f#3', 43)
    s.line(i, 'h3', 0, 1, 'c#4:2 f#3 c4 f#3 - b3 f# a# f#', 52)
    s.line(i, 'vc', 1, 1, 'c#4 f#3 c4 f#3 - b f# a# f#',
           [59, 52, 58, 53, 52, 59, 53, 57, 51])
    n(i, 'bc', 0, 10+_E, 'f#2', 54)
    n(i, 'v2', 0, 10, 'f#4', 53)
    n(i, 'va', 0, 10, 'f#3', 52)
    for k in [0, 1]:
        j = i+k
        _fsharp_bass(s, j, 53)
        for part, p in [('fl', 'f#4'), ('f2', 'd4')]:
            tri(j, part, 0, _pulse(p, 2 if k else 3), 53, gate='6/7')
        for t in (1, 3):
            n(j, 'v2_pizz', t, 1, ['c#4', 'c4', 'b3', 'a#3'][k*2+(t-1)//2], 55)
            n(j, 'va_pizz', t, 1, 'f#3+d4+f#4', 53)
        n(j, 'ce', 3, 2, 'f#4+d5+f#5', 52)
        n(j, 'ha', 3, 2, 'd4+f#4', 51)
    tri(i, 'b1', 3, 'f#4 g f# d# e e# f#:3/2', (54, 52))
    tri(i, 'b2', 3, 'd4 eb d b#3 c4 c# d:3/2', (54, 52))
    tri(i+1, 'b1', 2, 'f#4 g g# a g# g g# b g f#:3/2', (54, 49))
    tri(i+1, 'b2', 2, 'd4 eb e f e eb e g eb d:3/2', (54, 49))
    # Staggered strings again, now D major over F sharp, then F natural.
    j = i+2
    n(j, 'b3 cf@-12', 0, 8, 'f#2', 56)
    n(j+1, 'b3 cf@-12', 3, 2, 'f2', 57)
    for part, p in [('h1', 'a4'), ('h2', 'd4'), ('h3', 'f#4'), ('h4', 'a3')]:
        n(j, part, 0, 8 if part == 'h3' else 10, p, 52)
    n(j+1, 'h3', 3, 2, 'f4', 58)
    s.line(j, 'b1 vc b2@-12 vc@-12', 1, 1, 'a3 a# b d4 c#5:2',
           [43, 47, 53, 59, 70])
    # Both cellos tie their B across the dotted division. The bassoons rest.
    n(j+1, 'b1 b2@-12', 2, 1, 'b4', 89)
    n(j+1, 'vc', 2, 3, 'b4+b3', 89)
    s.line(j, 'cl', 4, 1, 'a3 a# b d4', [53, 66, 77, 91])
    s.line(j, 'ob o2 v1 v1@-12 c2@-12', 4, 1, "a4 a# b d5 a'", [53, 66, 77, 91, 76])
    six(j, 'pic', 1, 'a6 g# g f# e# f# d bb5 a', (43, 53))
    six(j, 'fl f2 eb', 3, 'a5 g# g f# e# f# d bb4 a', (53, 77))
    six(j+1, 'af eh bc', 0, 'a4 g# g f# e# f# d bb3 a bb d4 f# a', (77, 90, 77))
    six(j+1, 'fl f2 cl', 3, 'a4 bb d5 f a', (77, 53))
    six(j+1, 'pic', 4, 'a5 bb d6 a', (53, 44))
    _strokes(s, j, 'v2', 0, 'd5+f#5+a5', 4, 43)
    _strokes(s, j, 'v1', 1, 'd6+f#6+a6', 4, 43)
    _strokes(s, j, 'v2', 2, 'f#5+a5+d6', 4, (43, 56))
    _strokes(s, j, 'va', 3, 'd5+f#5+a5', 4, (54, 61))
    _strokes(s, j, 'v2', 4, 'f#4+a4+d5', 4, (60, 72))
    _strokes(s, j+1, 'va', 0, 'a3+d4+f#4+a4', 3, (72, 80))
    n(j+1, 'va', 1, _S, 'f#4+a4', 81)
    _strokes(s, j+1, 'va', 1, 'f#3', 3, (81, 89))
    n(j+1, 'v2_pizz', 1, 1, 'a3+d4+a4', 78)
    _strokes(s, j+1, 'v2', 1, 'a3+d4', 4, (79, 90))
    _strokes(s, j+1, 'va', 2, 'a3+d4+f#4+a4', 3, (90, 67))
    n(j+1, 'va', 3, _S, 'a3+d4+a4', 58)
    _strokes(s, j+1, 'v2', 3, 'a4+d5+a5', 4, (60, 47))
    _strokes(s, j+1, 'v1', 4, 'a5+d6+a6', 3, 44)
    s.line(j, 'cb_pizz', 0, 1, 'f#1 - f#1 f#2 f#2 f#3 - f#2+f#3 f2+f3 f1+f2',
           [42, 44, 45, 51, 56, 67, 78, 92, 59, 42])
    # Second harp takes this glissando. Written A G# F E# D C# Bb.
    descent = [z for z in range(93, 33, -1) if z%12 in (1, 2, 5, 8, 9, 10)]
    descent = [z for p in descent for z in ([p, p] if p%12 == 5 else [p])]
    _slide(s, j, 'hb', 1, 6, 93, 33, (41, 84), _S, descent)
    ascent = [z for z in reversed(descent) if z >= 57]
    ascent += [z+12 for z in ascent if z >= 82]
    _slide(s, j+1, 'hb', 2, 3-_S, 57, 105, (90, 51), _S, ascent[:-1])


# Printed 274–280. Figures 206–208.
def _dorcon_chord(s, i, t, v):
    for part, p in [('b3 tu cf@-12', 'e2'), ('h1', 'd4'), ('r3', 'd3'), ('h3 r1', 'bb3'),
                   ('r2', 'ab3'), ('cb_pizz', 'e1+e2'), ('va_pizz', 'd3+ab3+bb3+d4+f4')]:
        s.n(i, part, t, 1, p, v)
    s.n(i, 'dr', t, 1, _BD, v)


def _figure206(s):
    """206. Dorcon's entrance. The descending, accented pairs are even
    eighths, cutting across the triplets in the muted trumpets."""
    n, tri = s.n, s.tri
    i = s(274, 2)
    s.bars[i]['direction'] = 'Dorcon, muted trumpets'
    for t in (0, 2, 4):
        _dorcon_chord(s, i, t, 85)
    _dorcon_chord(s, i+1, 0, 85)
    s.eight(i, 'b1 b2 vc h2 h4', 0, "bb3! a ab:2 g! f# f:2 e! f:5/6", [77, 77, 75, 77, 78, 75, 78, 80])
    # Short acciaccatura on the barline.
    n(i, 'b1 b2 vc h2 h4', 5-_F(1, 12), _F(1, 12), 'ab3', 69)
    s.eight(i+1, 'b1 b2 vc h2 h4', 0, 'g3! f', [77, 75])
    for part, seq in [('t1', 'f4*10 g f d eb e f'), ('t2', 'd4*10 e d ab3 bb b d4'),
                     ('t3', 'bb3*10 c4 bb3 f gb g bb')]:
        tri(i, part, 0, seq+':3/2', 78, gate='9/10')
    i += 1
    # The final detached attack in each group is an ordinary eighth.
    tri(i, 'h1 h2 h3 h4', 1, "f3 f g ab ab bb f f e g':3/2", (77, 93))
    for part, p, end in [('t1', 'f4', 'g4'), ('t2', 'd4', 'e4'), ('t3', 'bb3', 'b3'), ('t4', 'g#3', 'g#3')]:
        tri(i, part, 1, p+'*9 '+end+"':3/2", (78, 92))
    n(i, 'r1', 2, 2, 'd4', 65)
    n(i, 'r2', 2, 2, 'bb3', 65)
    n(i, 'va_pizz', 2, 1, 'bb3+d4', 77)
    s.roll(i, 1, 3, _MIL, (54, 90), _F(1, 8))
    for who, p in [('b1', 'g4'), ('b2', 'g3'), ('r1', 'e4'), ('r2', 'd4'),
                  ('r3', 'b3'), ('tu', 'g#3')]:
        n(i, who, 4, _S, p, 95)
    n(i, 'va_pizz', 4, 1, 'g3+g#3+d4', 90)
    n(i, 'v2_pizz', 4, 1, 'g#3+b3+e4+g4', 90)
    n(i, 'dr', 4, _E, _CYM, 83)
    n(i, 'dr', 4, _E, _MIL, 97)
    # 275 second measure. Moving notes are passed to flutes, bassoons
    # and horns, with the second flute holding the repeated D.
    i += 1
    s.bars[i]['direction'] = 'Trumpets remove mutes after beat 4'
    tri(i, 'fl b1 b2@-12 b3@-12 h1 h2@-12', 0, "f4 f g ab ab bb f f e g':3/2", (88, 108))
    for part, p, end in [('f2', 'd4', 'd4'), ('af', 'bb3', 'b3'), ('h3', 'bb3', 'e4'),
                       ('h4', 'ab3', 'd4'), ('t1', 'd5', 'e5'), ('t2', 'bb4', 'd5'),
                       ('t3', 'g#4', 'b4'), ('t4', 'd4', 'g#4')]:
        tri(i, part, 0, p+'*9', (89, 102))
        n(i, part, 3, _S, end, 105)
    for who, p in [('cl', 'd5'), ('c2', 'bb4'), ('r1', 'd4'), ('r2', 'bb3')]:
        n(i, who, 1, 2, p, 88 if who[0] == 'r' else 94)
    s.roll(i, 0, 3, _MIL, (78, 103), _F(1, 8))
    n(i, 'v2_pizz', 1, 1, 'd4+bb4+d5', 91)
    n(i, 'va_pizz', 1, 1, 'bb3', 91)
    n(i, 'vc_pizz', 1, 1, 'bb3', 91)
    for who, p in [('ob cl', 'e5'), ('o2 c2', 'd5'), ('eh', 'b4'), ('bc', 'ab4'),
                  ('r1', 'e4'), ('r2', 'd4'), ('r3', 'b3'), ('tu', 'g#3')]:
        n(i, who, 3, _S, p, 107)
    n(i, 'dr', 3, _E, _CYM, 94)
    n(i, 'dr', 3, _E, _MIL, 108)
    n(i, 'v1_pizz', 3, 1, 'g#3+b3+e4+g#4+d5+e5', 105)
    n(i, 'v2_pizz', 3, 1, 'g#3+g3+e4+g4+b4+d5+e5', 105)
    n(i, 'va_pizz', 3, 1, 'g3+d4+b4', 105)
    n(i, 'vc_pizz', 3, 1, 'ab3', 105)
    tri(i, 'cl c2 b1 b2 vc', 4, 'f3 g ab bb c4 d e f g f:3/2', (54, 76))
    # 276.1. Rising line now in three octaves.
    i += 1
    tri(i, 'fl@12 f2@12 ob o2 eh@-12 bc@-12 v1 v2 va@-12', 2,
        'f4 g ab bb c5 d e f g', (77, 90))
    # Inner horns tie through the division while I and IV rise.
    n(i, 'h2', 0, 5, 'ab3', 68)
    n(i, 'h3', 0, 5, 'bb3', 68)
    for who, p, after in [('h1', 'd4', 'e4'), ('h4', 'd3', 'e3'), ('cb', 'e2', 'e1')]:
        n(i, who, 0, 3, p, 57)
        n(i, who, 3, 2, after, 77)
    n(i, 'b3', 0, 3, 'e3', 55)
    n(i, 'cf', 0, 5, 'e1', 54)
    for who, p in [('af', 'd5'), ('eb', 'e5'), ('cl', 'e5'), ('c2', 'd5'),
                  ('b1', 'bb4'), ('b2', 'ab4'), ('r1', 'e4'), ('r2', 'd4'),
                  ('r3', 'g#3'), ('tu', 'e2')]:
        n(i, who, 3, 2, p, 67 if who[0] in 'rt' else 79)


def _figure207(s):
    """207. Same rhythm as Dorcon's first phrase in the new harmony."""
    n, tri = s.n, s.tri
    i = s(276, 2)
    for j, t in [(i, 0), (i, 2), (i, 4), (i+1, 0)]:
        for part, p in [('b3', 'bb2'), ('cf cb_pizz', 'eb1'), ('h3', 'f4' if j == i and t == 0 else 'db4'),
                       ('h4', 'db4' if j == i and t == 0 else 'bb3'), ('r1', 'f4'), ('r2', 'db4'), ('r3', 'g3'), ('tu', 'eb2'),
                       ('v1_pizz', 'g3+f4+db5+bb5'), ('v2_pizz', 'db4+g4+f5'),
                       ('vc_pizz', 'eb2+bb2+g3+db4')]:
            n(j, part, t, 1, p, 94)
        for key in (_TRI, _CYM, _BD, _TAMB):
            n(j, 'dr', t, 1, key, 92)
        _ruff(s, j, t, 2, 96)
    # The first violins also divide, one stand sounding multiple stops.
    for part, seq, p, end in [
        ('ob o2 cl c2 v1 v2', 'bb5! a ab:2 g! gb f:2 e! f', 'ab5', 'g5! f'),
        ('af eh va h1', 'bb4! a ab:2 g! gb f:2 e! f', 'ab4', 'g4! f'),
        ('bc b1 b2 va h2', 'bb3! a ab:2 g! gb f:2 e! f', 'ab3', 'g3! f')]:
        s.eight(i, part, 0, seq+":5/6", 91)
        _before(s, i+1, 0, part, p, 74)
        s.eight(i+1, part, 0, end, [87, 80])
    for who, seq in [
        ('pic fl t1@-12', 'f6*10 g f db eb e f'),
        ('f2 t2@-12', 'db6*10 eb db bb5 b c6 db'),
        ('eb', 'db6 f db db f db db f db db eb db bb5 b c6 db')]:
        tri(i, who, 0, seq+':3/2', 90, gate='9/10')
    i += 1
    # Wind exchanges, 277.1 and 277.2.
    ripple = "f4 f g ab ab bb f f e g':3/2"
    tri(i, 'fl f2 af ob o2 eh cl c2 bc@-12 b1@-12 b2@-12 b3@-12 h1 h2@-12 h3 h4@-12',
        1, ripple, (78, 92))
    tri(i+1, 'fl@12 f2@12 ob@12 o2@12 eb@12 cl@12 c2@12 af eh bc b1@-12 b2@-12 b3@-12 h1@-12 h2@-12 h3@-12 h4@-12',
        0, ripple, (91, 107))
    for who, p, end in [('t1', 'eb4', 'eb4'), ('t2', 'db4', 'd4'), ('t3', 'bb3', 'b3')]:
        tri(i, who, 1, p+'*9 '+end+"':3/2", (77, 94))
    n(i, 't4', 4, _S, 'g#3', 93)
    n(i, 'r1', 2, 2, 'eb4', 78)
    # The D flat in trombone II carries from the downbeat. Only one
    # cancellation is clear on beat five. Take D natural there as in
    # trumpet II and the corresponding chord of the following bar.
    n(i, 'r2', 2, 2, 'db4', 78)
    n(i, 'va_pizz', 2, 1, 'eb4', 78)
    s.roll(i, 1, 3, _SD, (54, 90), _F(1, 8))
    for part, p in [('r1', 'e4'), ('r2', 'd4'), ('r3', 'b3'), ('tu', 'g#3'),
                   ('v2_pizz', 'g#3+b3+e4+g4'), ('va_pizz', 'g3+g#3+d4')]:
        n(i, part, 4, 1 if 'pizz' in part else _S, p, 94)
    n(i, 'dr', 4, _E, _CYM, 83)
    n(i, 'dr', 4, _E, _SD, 98)
    i += 1
    for part, seq in [('t1', 'eb5*9 e'), ('t2', 'db5*9 d'), ('t3', 'bb4*9 b'),
                     ('t4', 'f4 f g ab ab bb f f e g')]:
        tri(i, part, 0, seq+"':3/2", (90, 105))
    n(i, 'r1', 1, 2, 'eb4', 89)
    n(i, 'r2', 1, 2, 'db4', 89)
    n(i, 'va', 0, 3, 'g3+eb4', 91)
    n(i, 'v2_pizz', 1, 1, 'eb4+bb4+db5+eb5', 94)
    n(i, 'vc_pizz', 1, 1, 'eb4', 94)
    s.roll(i, 0, 3, _SD, (78, 102), _F(1, 8))
    for part, p in [('r1', 'e4'), ('r2', 'd4'), ('r3', 'g#4'), ('tu', 'g#3'),
                   ('v1_pizz', 'g3+g#3+d4+e4+b4+d5+e5+g5'),
                   ('v2_pizz', 'g3+b3+g4+g#4+b4+d5+e5'),
                   ('va', 'e4+d4+g#3'), ('vc_pizz', 'e4+g#3')]:
        n(i, part, 3, 1 if 'pizz' in part else _S, p, 106)
    for key in (_SD, _TAMB):
        n(i, 'dr', 3, _E, key, 107)
    # The viola's last F starts a new triplet. The wind and cello
    # lines end on an ordinary eighth before the rest.
    run = 'f4 g ab bb c5 db eb f g f'
    tri(i, 'ob o2 b1@-12 b2@-12 vc@-12', 4, run+':3/2', (77, 91))
    tri(i, 'va', 4, run, (77, 91))
    # 278.1. The new ascent flattens D and E. Only the flutes go 8va.
    i += 1
    tri(i, 'fl@12 f2@12 cl c2 v1@12 v2 bc@-12', 2, 'f4 g ab bb c5 db eb f g', (91, 104))
    tri(i, 'va', 2+_T, 'g3 ab bb c4 db eb f g', (91, 104))
    n(i, 'cb_pizz', 0, 1, 'eb3', 79)
    n(i, 'cb_pizz', 3, 1, 'eb2', 90)
    n(i, 'b3', 0, 3, 'eb4', 79)
    n(i, 'cf', 0, 5, 'eb2', 77)
    n(i, 'b3', 3, 2, 'eb3', 89)
    for part, p in [('h1', 'f4'), ('h2', 'bb3'), ('h3', 'db4'), ('h4', 'f3')]:
        n(i, part, 0, 5, p, 83)
    for part, p in [('af', 'eb5'), ('ob', 'f5'), ('o2', 'eb5'), ('eh', 'bb4'),
                   ('b1', 'db4'), ('b2', 'f3')]:
        n(i, part, 3, 2, p, 93)
    n(i, 'eb', 3, 2, 'bb5', 95)


def _figure208(s):
    """208. Two swells over E-flat, two over D. On the fourth beat
    the strings return from pizzicato chords to three moving desks."""
    n, tri = s.n, s.tri
    for k in range(4):
        i = s(278, 2)+k
        high = k >= 2
        lo, hi = (76, 105) if high else (53, 91)
        swell, echo = (lo, lo+7, hi-3), (hi, hi-6, lo+4)
        # The opposed beams in the oboes and A clarinets show an
        # exchange of pitches on the second note of the triplet.
        if not high:
            for part, line in (
                ('pic fl af@-24', 'f6*4 g f db eb f'),
                ('f2', 'db6*4 eb db bb5 c6 db'),
                ('cl', 'f5 db f f g f db eb f'),
                ('c2', 'db5 f db db eb db bb4 c5 db'),
                ('ob', 'db6 bb5 db6 db eb db bb5 c6 db'),
                ('o2', 'bb5 db6 bb5 bb c6 bb5 f g bb'),
                ('eh', 'bb4 f bb bb c5 bb4 f g bb'),
                ('bc', 'f4 db f f g f db eb f'),
                ('b1', 'db4 f db db eb db bb3 c4 db'),
                ('b2', 'bb3 g bb bb c4 bb3 f g bb')):
                tri(i, part, 0, line, swell)
            # A slur from G natural to the lower D natural (written)
            # on 278. The higher D on 279 has no cancellation of D sharp.
            n(i, 'eb', 0, _E, 'd#6' if k else 'd5', lo, 3)
            for part, line in (
                ('pic fl eb v1 v2@-12 va@-24 bc@-24 af@-24', 'g6 ab g e f g'),
                ('f2 c2@-12', 'd6 e d b5 d6 e'),
                ('ob v1 v2@-12 va@-24 b1@-24', 'd6 e d b5 d6 e'),
                ('o2 v1 v2@-12 va@-24 b2@-24', 'b5 d6 b5 g# b d6'),
                ('cl', 'g5 ab g e f g'),
                ('eh', 'b4 d5 b4 g# b d5')):
                tri(i, part, 3, line, echo)
            # Desk pairs are in score order, upper then lower.
            sustained = ('eb2 ab2', 'f4 e4', 'bb3 b3', 'db4 d4', 'g3 g#3',
                         'f5 e5', 'db5 d5', 'bb4 b4', 'g4 g#4',
                         'f4 e4', 'db4 d4', 'g3 g#3', 'eb2 g#2')
            pizz = ('db4+g4+f5', 'g3+f4+bb4', 'bb3+g4+db5', 'eb2+bb2+g3+db4')
            for part, p in [('v1', 'f6'), ('v2', 'f5'), ('va', 'f4')]:
                n(i, part, 0, _E, p, lo)
                if k:
                    n(i, part, 0, _E, 'a#3+c#4', lo, {'va':0, 'v2':12, 'v1':24}[part])
            n(i, 'vc', 3, 1, 'g#2+d3+b3', hi)
            n(i, 'ha', 3, 1, 'b4+d5+e5+g5+b5+d6+e6+g6', 105)
            n(i, 'hb', 3, 1, 'g#2+d3+g#3+b3+d4+e4+g#4', 105)
            n(i, 'dr', 3, 2, _CYM, hi)
            _ruff(s, i, 3, 2, hi)
        else:
            for part, line in (
                ('pic fl af@-24', 'ab6*4 bb ab f g ab'),
                ('f2', 'f6*4 g f c d f'),
                ('cl', 'ab5 f ab ab bb ab f g ab'),
                ('c2', 'f5 ab f f g f c d f'),
                ('ob', 'c6 ab5 c6 c d c ab5 bb c6'),
                ('o2', 'ab5 c6 ab5 ab bb ab f g ab'),
                ('eh', 'c5 ab4 c5 c d c ab4 bb c5'),
                ('bc', 'ab4 f ab ab bb ab f g ab'),
                ('b1', 'f4 ab f f g f c d f'),
                ('b2', 'c4 ab3 c4 c d c ab3 bb c4')):
                tri(i, part, 0, line, swell)
            n(i, 'eb', 0, _E, 'ab6' if k == 2 else 'c6', lo)
            for part, line in (
                ('pic v1 v2@-12 va@-24', 'bb6 c7 bb6 g ab bb'),
                ('ob o2', 'bb5 c6 bb5 g ab bb'),
                ('fl f2', 'g6 ab g d f g'),
                ('af', 'bb4 c5 bb4 g ab bb'),
                ('eb', 'd6 f d bb5 c6 d'),
                ('cl', 'bb5 c6 bb5 g ab bb'),
                ('c2', 'g5 ab g d f g'),
                ('eh', 'd5 f d bb4 c5 d'),
                ('bc', 'bb4 ab bb g ab bb'),
                ('v1 v2@-12 va@-24 b1@-24', 'g6 ab g d f g'),
                ('v1 v2@-12 va@-24', 'd6 f d bb5 c6 d'),
                ('b2', 'd4 eb d bb3 c4 d')):
                tri(i, part, 3, line, echo)
            sustained = ('d2 g2', 'f4 g4', 'ab3 bb3', 'c4 d4', 'e3 g3',
                         'ab5 g5', 'f5 d5', 'c5 bb4', 'ab4 g4',
                         'f4 d4', 'c4 bb3', 'ab3 g3', 'd2 g2')
            pizz = ('f4+c5+ab5', 'c4+ab4+f5', 'f3+c4+ab4+c3+ab3+f4', 'd2+ab2+f3')
            for part, p in [('v1', 'ab6+f6+c6'), ('v2', 'ab5+f5+c5'), ('va', 'ab4+f4+c4')]:
                n(i, part, 0, _E, p, lo)
            n(i, 'vc', 3, 1, 'g2+d3+bb3', hi)
            n(i, 'ha', 3, 1, 'g4+bb4+d5+g5+bb5+d6+g6+bb6', 106)
            n(i, 'hb', 3, 1, 'g1+g2+d3+bb3+d4', 106)
            for key in (_TRI, _CYM, _BD, _MIL, _SD):
                n(i, 'dr', 3, 2 if key in (_TRI, _CYM) else 1, key, hi)
            for key in (_MIL, _TAMB):
                s.roll(i, 0, 3, key, swell, _F(1, 8))
        for j, (part, notes) in enumerate(zip(
                ('b3 cf@-12', 'h1', 'h2', 'h3', 'h4', 't1', 't2', 't3', 't4', 'r1', 'r2', 'r3', 'tu'),
                sustained)):
            p, q = notes.split()
            t = int(j >= 5)
            n(i, part, t, 3-t, p, lo+9)
            n(i, part, 3, 2, q, hi-2)
        for part, p in zip(('v1_pizz', 'v2_pizz', 'va_pizz', 'vc_pizz'), pizz):
            n(i, part, 1, 1, p, 90 if high else 77)
        n(i, 'cb', 0, 3, 'd1+d2' if high else 'eb1+eb2', lo+7)
        n(i, 'cb', 3, 1, 'g1+g2' if high else 'ab1+ab2', hi+5)
        if k != 1:
            s.line(i, 'ti', 0, _F(1, 8), ('d3' if high else 'eb3')+'*24', swell)
            n(i, 'ti', 3, 1, 'g2' if high else 'g#2', hi)
        s.roll(i, 0, 3, _CAST, swell, _F(1, 8))
        for key in (_CAST, _TAMB):
            n(i, 'dr', 3, 1, key, hi)


# Printed 280–284. Figure 209 in 3/4.
def _figure209(s):
    """209. The sharps of the winds against the flats of the strings.
    The separate beams show the two oboes and two A clarinets
    crossing on the second triplet note. The cor anglais and bass
    clarinet exchange notes there too."""
    i = s(280, 2)
    n, tri = s.n, s.tri
    for j, order in enumerate(['abc']*4+['bcb', 'cbc']):
        shape = [(53, 55), (55, 61), (62, 75), (75, 64), (65, 81), (82, 95)][j]
        for k, m in enumerate(order):
            for parts, a, b, c in (
                ('pic v1@-12 v2@-24', 'b6*3', 'b6 c#7 b6', 'g#6 a a#'),
                ('ob', 'b5 g# b', 'b5 c#6 b5', 'g#5 a a#'),
                ('o2', 'g#5 b g#', 'g#5 a# g#', 'd#5 e# fx'),
                ('fl v1@-12 v2@-24', 'g#6*3', 'g#6 a# g#', 'd#6 e# fx'),
                ('f2 v1@-12 v2@-24', 'd#6*3', 'd#6 e# d#', 'b5 c#6 cx'),
                ('cl', 'd#5 b4 d#5', 'd#5 e# d#', 'b4 c#5 cx'),
                ('c2', 'b4 d#5 b4', 'b4 c#5 b4', 'g#4 a a#'),
                ('eh', 'g#4 d# g#', 'g#4 a# g#', 'd#4 e# fx'),
                ('bc', 'd#4 g# d#', 'd#4 e# d#', 'b3 c#4 cx')):
                v0, v1 = shape
                v = [round(v0+(v1-v0)*(3*k+r)/8) for r in range(3)]
                tri(i+j, parts, k, {'a':a, 'b':b, 'c':c}[m], v)
    n(i, 'eb', 0, _E, 'f6', 54)
    n(i, 'va', 0, _E, 'cb5+ab4+eb4', 54)
    n(i, 'b3 cf@-12 cb@-12 cb', 0, 21, 'c#2', 67)
    for part, p in [('h1', 'eb4'), ('h3', 'b3'), ('h4', 'db3')]:
        n(i, part, 0, 20, p, 65)
    s.line(i, 'h2', 0, 1, 'ab3:12 g:2 bb:2 ab:4', [62, 71, 81, 89])
    # The long line in octaves. The fourth trumpet and second
    # trombone join on the G-sharp after the first long D-sharp.
    s.line(i+1, 'b1 b2 vc va@12', 0, 1, 'd#4:3 g#3:6 fx:2 a#:2 g#:2 d#4:2',
           [58, 66, 71, 82, 91, 101])
    n(i+1, 't2', 0, 17, 'd#5', 69)
    n(i+1, 't3', 0, 17, 'b4', 69)
    n(i+1, 'r1', 0, 3, 'd#4', 61)
    n(i+1, 'r2', 0, 3, 'b3', 61)
    n(i+2, 'r1', 0, 14, 'b3', 71)
    n(i+1, 'r3', 0, 17, 'd#3', 67)
    n(i+1, 'tu', 0, 17, 'c#2', 67)
    s.line(i+2, 't4 r2@-12', 0, 1, 'g#4:6 fx:2 a#:2 g#:4', [65, 71, 82, 91])
    n(i+6, 't1', 0, 2, 'd#5', 99)
    # Cymbal and bass drum roll from pp up to the crest on p.282.
    for drum in (_CYM, _BD):
        s.roll(i+1, 0, 18, drum, (33, 61, 51, 101), _F(1, 6))


def _chrom(s, i, parts, t, first, count, v, up=False, last=None):
    """Successive semitones in triplets, preserving the leaps between runs."""
    p = _pitches(first)[0][0]
    for k, level in enumerate(_levels(v, count)):
        while t >= s.m[i]:
            t -= s.m[i]
            i += 1
        dur = last if last and k == count-1 else _T
        s.n(i, parts, t, dur, p+(k if up else -k), level)
        t += _T


def _cataract(s):
    """282–284. Chromatic ascent, leap to the fff and successive
    descending scales passed from desk to desk, finally the low basses."""
    i = s(282)
    n, tri = s.n, s.tri
    rise = (93, 111)
    for who, p in [('pic eb@-12 v1@-12 f2@-12 cl@-24 c2@-24 v2@-24', 'b6'),
                  ('fl ob@-12 o2@-12 v1@-12 eh@-24 v2@-24', 'd#6')]:
        _chrom(s, i, who, 0, p, 9, rise, True)
    tri(i, 'af', 0, 'g4 a a# b c5 c# d d# e', rise, -5)
    tri(i, 'bc', 0, 'f5 f# g g# a a# b c6 a5', rise, -14)
    # Paired violin desks a fifth apart. Their points of inflection differ.
    i += 1
    _chrom(s, i, 'pic v1@-12 v2@-24', 0, 'a#7', 18, (115, 88))
    _chrom(s, i, 'v1 v2@-12', 0, 'd6', 18, (115, 88))
    n(i+2, 'pic', 0, _E, 'e6', 86)
    tri(i+2, 'v1 v2@-12', 0, 'e5 f f# g g# a a# a g#', (90, 97, 86))
    tri(i+2, 'v1 v2@-12', 0, 'g#4 a a# b b# c#5 d c# c', (90, 97, 86))
    # 8va in both flutes through the first bar here. They briefly split
    # before returning to unison, a2, on the second note of the next bar.
    tri(i, 'fl', 0, 'a#6 a g# g f# f g# g f# e#', (115, 97))
    tri(i, 'f2', 0, 'a#6 a g# g f# f e d# d c#', (115, 97))
    _chrom(s, i+1, 'fl f2', _T, 'e6', 8, (97, 89))
    _chrom(s, i, 'ob o2 eh@-12 af@-12', 0, 'd6', 10, (115, 97))
    _chrom(s, i+1, 'ob o2 eh@-12', _T, 'c6', 8, (97, 89))
    _chrom(s, i+1, 'af', _T, 'e4', 8, (97, 89))
    _chrom(s, i, 'eb', 0, 'a#6', 16, (115, 92))
    _chrom(s, i+1, 'eb', 2+_T, 'f#6', 2, (92, 89))
    _chrom(s, i, 'cl c2', 0, 'a#5', 10, (115, 97))
    _chrom(s, i+1, 'cl c2', _T, 'e5', 8, (97, 89))
    n(i, 'bc', 0, 5*_T, 'a#4', 114)
    _chrom(s, i, 'bc', 5*_T, 'a4', 13, (108, 88))
    # 282.4, 283.1. At the new f the upper winds start again on E.
    i += 2
    _chrom(s, i, 'fl f2', 0, 'e6', 28, (92, 86, 66, 53), last=_E)
    _chrom(s, i, 'ob o2', 0, 'e6', 19, (92, 86, 68), last=_E)
    _chrom(s, i, 'eh', 0, 'e5', 19, (92, 86, 68))
    _chrom(s, i, 'eh', 6+_T, 'c#4', 9, (68, 53), last=_E)
    _chrom(s, i, 'af', 0, 'g#4', 10, (91, 85))
    _chrom(s, i, 'af', 3+_T, 'f#4', 9, (85, 68))
    _chrom(s, i, 'af', 7, 'g4', 13, (66, 48))
    _chrom(s, i, 'eb', 0, 'e6', 10, (91, 84), last=_E)
    _chrom(s, i, 'cl c2', 0, 'g#5', 18, (92, 70))
    _chrom(s, i, 'bc', 0, 'g#4', 13, (92, 76))
    i += 1
    _chrom(s, i, 'v1', 0, 'g5', 10, (84, 66))
    _chrom(s, i, 'v1', 0, 'b4', 10, (82, 66))
    tri(i+1, 'v1', _T, 'a4 g# g', (65, 60))
    _chrom(s, i, 'v2', 0, 'g4', 5, (84, 77))  # last four notes in unison
    _chrom(s, i+1, 'v2', 0, 'd4', 7, (70, 58))
    _chrom(s, i, 'v2', 0, 'b3', 5, (83, 76))
    _chrom(s, i, 'v2', 5*_T, 'd4', 8, (80, 76, 63))
    _chrom(s, i+1, 'v2', 4*_T, 'f#4', 9, (63, 53))
    i += 1
    _chrom(s, i, 'cl', 0, 'a#4', 19, (70, 47), last=_E)
    _chrom(s, i, 'c2', 0, 'a#3', 10, (70, 56), last=_E)
    _chrom(s, i, 'va', 1, 'g3', 8, (67, 56))
    _chrom(s, i+1, 'va', 2*_T, 'b3', 11, (56, 42))
    _chrom(s, i, 'vc', 2, 'g#3', 21, (66, 41))
    n(i+3, 'vc', 0, _E, 'g2', 40)
    _chrom(s, i+1, 'b1', 0, 'e#3', 19, (59, 41), last=1)
    _chrom(s, i+2, 'bc', 0, 'e3', 16, (56, 40), last=1)
    _chrom(s, i+2, 'cb', 0, 'e3', 18, (54, 42))


def _crest(s):
    """Long lines under the scales. The string divisi resume on 283."""
    n = s.n
    i = s(282)
    # Both extremes of the horn choir move by semitone on beat three.
    for part, p in [('h1', 'e4'), ('h2', 'ab3'), ('h3', 'b3'), ('h4', 'd3'),
                   ('t2', 'e5'), ('t3', 'd5'), ('t4', 'b4'), ('r2', 'd4'),
                   ('r3', 'g#3')]:
        n(i, part, 2, 7, p, 108)
    # Unlike trombone III, the tuba keeps the C sharp tied into p. 283.
    n(i, 'tu', 2, 21, 'c#2', 108)
    s.line(i, 't1 r1@-12 va vc@-12', 2, 1, 'a#5:5 g# f# e#:3', [112, 103, 98, 92])
    n(i, 'b1 b2', 2, 4, 'a#4', 111)
    # A sustained C-sharp passes from one division to another.
    i += 1
    n(i, 'cb', 0, 3, 'c#3', 115)
    n(i, 'cb', 0, 3, 'c#2', 112)
    n(i+1, 'cb', 0, 15, 'c#2', 97)  # one division in unison through 282.3
    n(i+2, 'cb', 0, 18, 'c#1', 89)
    n(i, 'b3', 0, 14, 'c#2', 104)
    n(i, 'cf', 0, 25, 'c#1', 104)
    for who in ['b1', 'b2']:
        s.line(i+1, who, 0, 3, 'e4 e# e e#', [104, 92, 79, 74], 0 if who == 'b1' else -12)
    # Timpani and suspended cymbal continue diminishing until 210.
    s.line(i, 'ti', 0, _F(1, 8), 'c#3*192', (113, 91, 73, 52, 37))
    n(i, 'dr', 0, _E, _BD, 109)
    s.roll(i, 0, 24, _CYM, (107, 84, 68, 49, 33), _F(1, 6))
    j = s(282, 4)
    for part, p in [('h1', 'f4:3 e:3 f:3 e:3 f3'),
                   ('h3', 'eb4:3 d:3 eb:3 d:3 eb3'),
                   ('h4', 'e3:3 d:3 e:3 d:3 eb:3 d:3 f2'),
                   ('t2', 'd#5:3 d:3 b4:2'),
                   ('r2', 'd#4:3 d:3 b3:3 e:3 d#:1')]:
        s.line(j, part, 0, 1, p, (91, 51))
    s.line(j, 'h2', 0, 1, 'b3:12 f:3 d:3 g2', [88, 52, 44, 39])
    n(j, 't3', 0, 6+_E, 'b4', 88)
    s.line(j, 't4', 0, 1, 'g#4:2 a#:2 g#:2 d#:1/2', [90, 84, 78, 72])
    n(j+1, 't1', 0, 3, 'e5', 83)
    n(j+2, 't1', 0, 2, 'd#5', 74)
    s.line(j+1, 'r1', 0, 1, 'e4:3 d#:2 a#3:2 g#:2 d#', [82, 73, 64, 57, 47])
    s.line(j, 'r3', 0, 1, 'b3:2 a#:2 g#:2 d#:3 d:3 b2:6 g', [90, 85, 81, 72, 62, 55, 39])
    s.line(j+4, 'tu', 2, 1, 'a#2:2 g#:2 e#', [50, 42, 39])
    # Lower strings and bassoons, including the quarter tied over 284.
    s.line(j, 'va vc@-12', 2, 1, 'a#4:2 g#:2 d#:2 a#3:2 g#:2', [86, 81, 73, 65, 57])
    n(j+4, 'va', 0, 1, 'd#3', 50)
    s.line(j+4, 'vc', 0, 1, 'd#3:2 a#2:2 g#:2', [54, 47, 40])
    s.line(j+2, 'b3', 2, 1, 'a#2:2 g#:2 d#:1', [65, 58, 51])


# Printed 284–291. Figures 210–213 and the first choral entry.
def _lilt(s, i, part, p, v, beats=5, t=0):
    """The explicit triplet crotchet + quaver figure from 210 on."""
    root = p if isinstance(p, int) else _pitches(p)[0]
    for j, level in enumerate(_levels(v, beats)):
        s.n(i, part, t+j, 2*_T, root, level)
        s.n(i, part, t+j+2*_T, _T, root, level-7)


def _low_rhythm(s, i, v, first=False):
    # Double bass I marks the quarters, II fills in the triplet upbeats.
    # Merge the two coincident attacks, keeping the written arco pickup.
    _lilt(s, i, 'dr', _SD, v-5)
    for j in range(5):
        s.n(i, 'cb' if (first and j == 0) else 'cb_pizz', j, 2*_T, 'c#1', v+3)
        s.n(i, 'cb_pizz', j+2*_T, _T, 'c#1', v-6)


def _trill(s, i, part, t, root, d, v):
    # Natural upper auxiliary, starting on the main note.
    p, = _pitches(root)[0]
    for j, level in enumerate(_levels(v, int(d*6))):
        while t >= s.m[i]:
            t -= s.m[i]
            i += 1
        s.n(i, part+"_trem", t, _F(1, 6), p+2*(j%2), level)
        t += _F(1, 6)


def _figure210(s):
    n = s.n
    k = s(284, 2)
    for i in range(k, s(286, 3)):
        _low_rhythm(s, i, 42, first=i == k)
    n(k, 'ti', 0, 1, 'c#3', 43)
    n(k, 'ha', 0, 3, 'f2+g2', 44)
    n(k, 'vc_pizz', 0, 1, 'g2', 44)
    s.six(k, 'vc_trem', 0, 'e#2+g2*40', 37)
    n(k+1, 'ha', 0, 3, 'b2+d3', 44)
    s.six(k+1, 'vc_trem', 0, 'b2+d3*20', 38)
    n(k+2, 'ha', 0, 3, 'f2+g2+d5+e5', 43)
    for i in (s(285), s(285, 2)):
        s.tri(i, 'vc bc', 0, 'g3:2 b2 g3:7 b2 c#3 d g d', (46, 40, 48))
        s.six(i, 'va_trem', 0, 'f3+g3*16 ab3+bb3*4', 38)
        s.six(i, 'vc_trem', 0, 'b2*16 d3*4', 39)
        s.line(i, 'b1', 0, 1, 'g2:4 bb2', 43)
        s.line(i, 'b2', 0, 1, 'f2:4 ab2', 43)
    i = s(285, 3)
    n(i, 'b1', 0, 1, 'g2', 42)
    n(i, 'b2', 0, 1, 'f2', 42)
    n(i, 'vc bc', 0, _E, 'g3', 44)
    n(i, 'va', 0, _E, 'g3', 44)
    n(i, 'va_pizz', 1, 1, 'd3+g3', 55)
    n(i, 'vc_pizz', 1, 1, 'd3+b3', 55)
    s.six(i, 'va_trem', 0, 'f3+g3*20', 39)
    s.six(i, 'vc_trem', 0, 'f2+g2*20', 39)
    n(i, 'cl', 0, 5+_E, 'g3', 43)
    # Four muted horns, in their printed F notation.
    for part, run, end in [('h1', 'd4 e e# f#*4 g# f# d e e#', 'f#4 a'),
                         ('h2', 'f#3 g g# a*4 b a f# g g#', 'a3 c4'),
                         ('h3', 'a3 c4 c# d*4 e d a3 c4 c#', 'd4 f')]:
        s.tri(i, part, 0, run, [40, 49, 57, 59, 59, 60, 58, 50, 43, 43, 51, 56], -7)
        s.eight(i, part, 4, end, [58, 44], -7)
    n(i, 'h4', 0, 5+_E, 'c3', 43, -7)

    i = s(286)
    n(i, 'cf', 0, 10+_E, 'c#1', 42)
    n(i+1, 'bc', 0, 5+_E, 'c#2', 43)
    for j, parts in enumerate(['af', 'af fl@12 f2@12 b3']):
        s.six(i+j, parts, 1, 'f4 e eb d c# c b3 bb', (78, 54))
        s.tri(i+j, parts, 3, 'g3 a a#', (53, 71))
        s.eight(i+j, parts, 4, "b3 d4'", [76, 56])
        for who, root, end in [('b1', 'd4', 'a3'), ('b2', 'b3', 'f3')]:
            n(i+j, who, 1, 4 if j else 3+_E, root, 54)
            if not j:
                n(i, who, 4+_E, _S, end, 46)
            else:
                other = 'cl' if who == 'b1' else 'c2'
                n(i+j, other, 1, 3+_E, root, 55, 12)
                n(i+j, other, 4+_E, _S, end, 45, 12)
        # Harmonics on the harps. The second bar adds the upper octave.
        n(i+j, 'hb', 1, 2, 'f4+g4', 50)
    n(i+1, 'ha', 1, 2, 'f5+g5', 51)
    _slide(s, i, 'vc', 0, 1, 43, 55, (39, 56))
    n(i, 'v2_pizz', 1, 1, 'a3+d4', 54)
    n(i, 'va_pizz', 1, 1, 'f3+g3+g4', 53)
    _slide(s, i+1, 'vc', 0, 1, 55, 67, (41, 56))
    _slide(s, i+1, 'v1', 0, 1, 67, 79, (41, 56))
    n(i+1, 'v1_pizz', 1, 1, 'g3+d4+b4+g5', 55)
    n(i+1, 'v2_pizz', 1, 1, 'a3+g4+f5', 55)
    n(i+1, 'va_pizz', 1, 1, 'c3+b3+f4+d5', 54)
    for part, lo, hi, t in [('v2', 'f4', 'f5', 1), ('va', 'f3', 'f4', 0), ('vc', 'f2', 'f3', 0)]:
        _trill(s, i, part, t, lo, 6-t, (49, 36, 34, 48))
        _trill(s, i+1, part, 1, hi, 4, (54, 41, 36))
        n(i+2, part, 0, _E, 'f#3' if part == 'vc' else hi, 39)


def _pedal(s, i, v):
    _low_rhythm(s, i, v)
    # Cellos join the two bass divisions, an octave above.
    _lilt(s, i, 'vc_pizz', 'c#2', v)


def _sigh(s, i, parts, v=78, shift=0):
    """The second, higher version of the descending flute call, pp. 287–8."""
    s.six(i, parts, 1, 'c5 b4 bb a g# g f# f', (v+4, v-21), shift)
    s.tri(i, parts, 3, 'd4 e e#', (v-22, v-3), shift)
    s.eight(i, parts, 4, "f#4 a'", [v, v-20], shift)


def _figure211(s):
    n = s.n
    i = s(286, 3)
    for j in range(i, s(288, 2)):
        _pedal(s, j, 53)
    for j in (i, i+1):
        s.tri(j, 'cl c2 va', 0, 'd4:2 f#3 d4:7 f#3 g# a d4 a3', (54, 48, 57))
        for part, p, q in [('h2', 'd3', 'f3'), ('h4', 'c3', 'eb3')]:
            n(j, part, 0, 4, p, 53)
            n(j, part, 4, 1, q, 54)
        s.six(j, 'v1_trem', 0, 'd4+c4*16 f4+eb4*4', 49)
        s.six(j, 'va_trem', 0, 'f#3*16 a3*4', 48)
    j = i+2
    n(j, 'cl c2', 0, _E, 'd4', 51)
    n(j, 'v1', 0, _E, 'd4+c4', 51)
    n(j, 'h2', 0, 1, 'd3', 51)
    n(j, 'h4', 0, 1, 'c3', 50)
    n(j, 'v2_pizz', 1, 1, 'a3+d4+f#4', 55)
    s.six(j, 'v2_trem', 0, 'c4+d4*20', 47)
    s.six(j, 'va_trem', 0, 'c3+d3*20', 47)
    n(j, 'r1', 0, 5+_E, 'c4', 54)
    n(j, 'r2', 0, 5+_E, 'c3', 54)
    # Muted C trumpets take up the three-part horn phrase.
    for who, run, end in [('t1', 'd4 e e# f#*4 g# f# d e e#', 'f#4 a'),
                        ('t2', 'a3 c4 c# d*4 e d a3 c4 c#', 'd4 e'),
                        ('t3', 'f#3 g g# a*4 b a f# g g#', 'a3 c4')]:
        s.tri(j, who, 0, run, [51, 59, 66, 66, 66, 66, 65, 59, 53, 53, 58, 65])
        s.eight(j, who, 4, end, [66, 52])

    i = s(287, 3)
    n(i, 'cf', 0, 10, 'c#1', 54)
    n(i+1, 'bc', 0, 5+_E, 'c#2', 54)
    _sigh(s, i, 'af eh')
    _sigh(s, i+1, 'ob@12 o2 cl@12 c2', 80)
    for j in (i, i+1):
        n(j, 'h1', 1, 4, 'f#4', 65 if j == i else 77)
        n(j, 'h2', 1, 4, 'f#3', 65 if j == i else 77)
        n(j, 'ce', 1, 2, 'c4+d4+c5+d5', 54, 0 if j == i else 12)
        n(j, 'hb', 1, 2, 'f#4+a4', 52)
    n(i+1, 'ha', 1, 2, 'f#5+a5', 56)
    for who, root, res, v in [('cl', 'a4', 'e4', 65), ('c2', 'a3', 'c4', 65),
                           ('fl', 'a5', 'e5', 77), ('f2', 'f#5', 'c5', 76),
                           ('b1', 'a4', 'e4', 77), ('b2', 'a3', 'c4', 77)]:
        j = i if who in ('cl', 'c2') else i+1
        n(j, who, 1, 3+_E, root, v)
        n(j, who, 4+_E, _S, res, v-16)
    _slide(s, i, 'va', 0, 1, 48, 60, (49, 65))
    n(i, 'v1_pizz', 1, 1, 'f#4+d5', 65)
    n(i, 'v2_pizz', 1, 1, 'c4+d4+c5', 65)
    _slide(s, i+1, 'va', 0, 1, 60, 72, (55, 74))
    _slide(s, i+1, 'v2', 0, 1, 74, 86, (55, 74))
    n(i+1, 'v1_pizz', 1, 1, 'd4+a4+d6+f#4+d5+c6', 76)
    for part, lo, hi, t in [('v1', 'c5', 'c6', 1), ('v2', 'c4', 'c5', 0), ('va', 'c3', 'c4', 0)]:
        _trill(s, i, part, t, lo, 6-t, (63, 48, 44, 69))
        _trill(s, i+1, part, 1, hi, 4, (73, 60, 49))


def _figure212(s):
    n = s.n
    i = s(288, 2)
    n(i, 'h1', 0, _E, 'f4', 46)
    n(i, 'h2', 0, _E, 'f3', 46)
    _pedal(s, i, 54)
    for part, p in [('fl', 'b4:4 bb b:5'), ('f2', 'g4:4 ab g:2 g#:2 a'),
                   ('af', 'g3:4 ab g:2 g#:2 a'), ('b1', 'd4:7 e:2 f'),
                   ('b2', 'b3:4 bb b:5'), ('r1', 'f4:7 e:2 d'),
                   ('r2', 'f3:10')]:
        s.line(i, part, 0, 1, p, (53, 55, 76))
    s.tri(i, 't3 v2', 0, 'g4:2 a3 g4:7 a3 c#4 d g d', (54, 50, 55))
    s.tri(i+1, 't3 v2', 0, 'g4:2 a3 g4:3 g#:2 a3 g#4:3 a:2 d', (54, 79, 60))
    s.tri(i+1, 't4 v2', 4, 'f4:2 a3', (77, 61))
    s.six(i, 'v1_trem va_trem@-12', 0, 'g4+f4*16 bb4+ab4*4', 49)
    s.six(i+1, 'v1_trem', 0, 'g4+f4*8 g#4+e4*8 a4+f4+d4*4', (50, 72, 57))
    s.six(i+1, 'va_trem', 0, 'g3+f3*8 g#3+f3*8 a3+f3*4', (50, 72, 57))
    for part, p in [('cb_pizz', 'c#1'), ('vc_pizz', 'c#2'), ('dr', _SD)]:
        _lilt(s, i+1, part, p, (54, 61, 69, 75, 78))
    for part, p in [('fl', 'b4'), ('f2', 'g#4'), ('af', 'g#3'), ('b1', 'd#4'),
                   ('b2', 'b3'), ('r1', 'b3'), ('r2', 'd#3')]:
        n(i+2, part, 0, _E, p, 44)


def _cross_rhythm(s, i, v, first=False, pitch='c#2'):
    """Crotchet pulse plucked against the long–short arco rhythm."""
    p, = _pitches(pitch)[0]
    # The sounding octaves alternate in the second divisi.
    if first:
        s.n(i, 'vc_pizz', 0, 2*_T, p, v+2)
        s.n(i, 'cb_pizz', 0, 2*_T, p-12, v+2)
        s.n(i, 'vc cb', 2*_T, _T, p, v-5)
        _lilt(s, i, 'vc cb', p, v, 4, 1)
    else:
        _lilt(s, i, 'vc cb', p, v)
        s.n(i, 'cb_pizz', 0, 1, p-12, v)
        s.n(i, 'vc_pizz', 0, 1, p, v)
    s.n(i, 'cb_pizz', 1, 1, p, v)
    for j in (2, 3):
        s.n(i, 'vc_pizz cb_pizz', j, 1, p+12, v)
    # In the bar before 213 both impressions have written A2
    # (sounding A1) on the lower double bass staff on beat five.
    s.n(i, 'vc_pizz', 4, 1, p, v)
    s.n(i, 'cb_pizz', 4, 1, 'a1' if i == s(290) else p, v)


def _colours(s, i, v, roll=False):
    _lilt(s, i, 'dr', _SD, v-4)
    _ruff(s, i, 0, 2, v)
    if roll:
        s.roll(i, 0, 5, _TAMB, (v-15, v-4), _F(1, 6))
    else:
        _ruff(s, i, 3, 2, v)
        for t, p in [(1, _CYM), (2, _CAST), (3, _TRI), (3, _TAMB), (4, _CAST)]:
            s.n(i, 'dr', t, _E, p, v-3)


def _first_chorus(s):
    n = s.n
    i = s(289)
    n(i, 'b3', 0, 15+_E, 'c#2', 43)
    # The high flutes answer the muted C trumpets. The inner pair
    # of the flute figure forms a printed second.
    for j in (i, i+1):
        first = j == i
        _cross_rhythm(s, j, 43, first)
        _colours(s, j, 42)
        s.tri(j, 't1', 0, 'd#5*4 e# d# b4 c#5 cx d#', (43, 48, 40))
        s.tri(j, 't2', 0, 'b4*4 c#5 b4 g# a a# b', (43, 48, 40))
        for part, p in [('fl', 'd#6 e# d# b5 c#6 cx d#'), ('f2', 'b5 c#6 b5 a g# a b'),
                       ('af', 'd#5 e# d# b4 c#5 d d#')]:
            s.tri(j, part, 3, p, (42, 48, 40))
        for who, seq in [('cl v1 va@-12 bc@-12', 'b4:2 d# b:7 d# e# f# b fx'),
                        ('c2 v1', 'g#4:2 b3 g#4:7 b3 d4 d# g# d#')]:
            s.tri(j, who, 0, seq, (43, 45, 50, 41))
        if first:
            n(j, 'va', 0, _E, 'd#3', 43)
        # Tenors are printed in the transposing vocal treble clef.
        for part, root, run in [('h1', 'd#4', 'd4 c# c'), ('h2', 'g#3', 'g3 f# f'),
                              ('h3', 'b3', 'a3:2'), ('h4', 'd#3', 'd3 c# c'),
                              ('te', 'd#4', 'd4 c# b#3'), ('te', 'b3', 'a3:2'),
                              ('ba', 'g#3', 'g3 f# e#')]:
            start = int(part in ('te', 'ba'))
            end = 4 if root == 'b3' else 3+_E
            n(j, part, start, end-start, root, 44)
            s.eight(j, part, end, run, (48, 41))
        n(j, 'ha', 1, 2, 'ab3+cb4+eb4+ab4+cb5+eb5', 43)
        n(j, 'ha', 3, 2, 'eb4+cb5+eb5+cb6+eb6', 45)
        s.line(j, 'v2_pizz', 1, 1, 'b3+g#4+d#5+g#3+d#4+b4 d#6+d#5+b5 '
                   'd#6+g#4+d#5+b5 d#6+d#5+b5', [43, 45, 48, 43])
        n(j, 'va_pizz', 1, 1, 'c#3+b3+g#4', 43)
        n(j, 'va_pizz', 3, 1, 'g#3+d#4+b4', 46)

    j = s(290)
    _cross_rhythm(s, j, 47)
    _colours(s, j, 48, roll=True)
    s.six(j, 'ob o2', 0, 'a#5 b a# gx a# gx g# fx cx d# e e# e e# f# g f# g g# a', (43, 54))
    n(j+1, 'ob o2', 0, _E, 'a#5', 52)
    # In the middle of triplet 3, keep the E sharp of triplet 1
    # (G natural in the bass clarinet). Each A clarinet carries its
    # own accidental through the adjacent seconds on the shared staff.
    s.tri(j, 'cl v1 va@-12 bc@-12', 0,
          'b4 d# e# f# b g b e# f# g b g# b c#5 d', (44, 54))
    s.tri(j, 'c2 v1', 0, 'g#4 b3 c#4 d d# e d# d d# e e# f# g g# a', (43, 53))
    for part, root, run in [('h1', 'd#4', 'e4 f f#'), ('h2', 'g#3', 'a3:2'),
                          ('h3', 'b3', 'c4 c# d'), ('h4', 'd#3', 'e3 f f#'),
                          ('te', 'd#4', 'e4 e# f#'), ('te', 'b3', 'b#3 c#4 d'),
                          ('ba', 'g#3', 'a3:2')]:
        start = int(part in ('te', 'ba'))
        end = 4 if root == 'g#3' else 3+_E
        n(j, part, start, end-start, root, 46)
        s.eight(j, part, end, run, (50, 56))
    n(j, 'ha', 1, 2, 'ab3+cb4+eb4+ab4+cb5+eb5', 46)
    n(j, 'v2_pizz', 1, 1, 'b3+g#4+d#5+g#3+d#4+b4', 46)
    n(j, 'va_pizz', 1, 1, 'c#3+b3+g#4', 46)


def _figure213(s):
    n = s.n
    i = s(290, 2)
    # Bassoon II takes the low C sharp from III.
    n(i, 'b2', 0, 15, 'c#2', 54)
    for j in (i, i+1, i+2):
        _cross_rhythm(s, j, 54 if j != i+2 else 64)
        if j < i+2:
            _colours(s, j, 53)
            n(j, 'dr', 0, _E, _TAMB, 51)
        else:
            _lilt(s, j, 'dr', _SD, (50, 75))
            s.roll(j, 0, 5, _TAMB, (42, 69), _F(1, 6))
        n(j, 'ha', 1, 2, 'db3+gb3+bb3+db4+eb4+gb4+bb4+eb5', 54)
        n(j, 'v2_pizz', 1, 1, 'a#3+f#4+d#5+d#4+c#5', 53)
        n(j, 'va_pizz', 1, 1, 'c#3+a#3+f#4', 53)
    for j in (i, i+1):
        # In the crowded third triplet (and its flute answer two
        # beats later) read the last pair as A natural / B sharp.
        # The alto flute's independent line gives the upper note.
        s.tri(j, 't1', 0, 'd#5*4 e# d# a#4 b b# d#5', (55, 59, 52))
        s.tri(j, 't2', 0, 'a#4*4 c#5 a#4 f# g# a a#', (55, 59, 52))
        for who, seq in [('fl', 'd#6 e# d# a5 a# b# d#6'),
                        ('f2', 'a#5 c#6 a#5 e# f# a a#'),
                        ('af', 'd#5 e# d# a4 a# b# d#5')]:
            s.tri(j, who, 3, seq, (53, 61, 54))
        s.tri(j, 'cl v1 va@-12 bc@-12', 0, 'd#5:2 f#4 d#5:7 f#4 g# a d#5 a4', (55, 62, 53))
        s.tri(j, 'c2 v1', 0, 'a#4:2 d# a#:7 d# e e# a# e#', (55, 62, 53))
        for part, root, run, end in [('h1', 'f#4', 'f4', 4), ('h2', 'a#3', 'a3', 4),
                                  ('h3', 'd#4', 'd4 c# c', 3+_E), ('h4', 'f#3', 'f3', 4),
                                  ('al', 'f#4', 'e#4', 4), ('al', 'd#4', 'd4 c# b#3', 3+_E),
                                  ('te', 'd#4', 'd4 c# b#3', 3+_E), ('te', 'a#3', 'gx3', 4)]:
            start = int(part in ('al', 'te'))
            n(j, part, start, end-start, root, 54)
            s.eight(j, part, end, run if end != 4 else run+':2', (59, 53))
        n(j, 'ha', 3, 1, 'db4+gb4+bb4+db5+eb5+gb5+db6+eb6', 59)
        n(j, 'v2_pizz', 2, 1, 'd#6+f#5+a#5+c#5', 54)
        n(j, 'v2_pizz', 3, 1, 'd#6+f#5+a#4+c#4+d#4+c#5+a#5', 57)
        n(j, 'v2_pizz', 4, 1, 'd#6+e#5+a4+c5+a5', 54)
        n(j, 'va_pizz', 3, 1, 'a#3+f#4+d#5', 57)
    j = i+2
    s.six(j, 'ob o2', 0, 'a#5 b a# gx a# gx g# fx cx d# e e# e e# f# g f# g g# a', (53, 77))
    n(j+1, 'ob o2', 0, _E, 'a#5', 77)
    s.tri(j, 'cl v1 va@-12 bc@-12', 0,
          'd#5 f#4 g# a d#5 a#4 d#5 fx4 g# a a# b b# c#5 f#', (55, 78))
    s.tri(j, 'c2 v1', 0, 'a#4 d# e e# a# f# a# e e# f# g g# a a# d#5', (55, 78))
    s.tri(j, 'v2', 3, 'a4 a# b b# c#5 f#', (55, 78))
    s.tri(j, 'v2', 3, 'f#4 g g# a a# d#5', (55, 78))
    for part, seq in [('h1', 'f#4:7 g# a b'), ('h2', 'a#3:7 b c4 db'),
                     ('h3', 'd#4:7 e f gb'), ('h4', 'f#3:7 g# a bb'),
                     ('al', 'f#4:5 g# gx a#'), ('te', 'd#4:5 e e# f#'),
                     ('te', 'a#3:5 b b# c#4')]:
        s.eight(j, part, int(part in ('al', 'te')), seq, (55, 77))


# Printed 292–296. Figures 214 and 215.
def _driving_bass(s, i, v, p='e2', mil=True, drums=None):
    """The bowed divisions and drums now have the same triplets."""
    x, = _pitches(p)[0]
    for desk, k in [('vc', x), ('cb', x-12)]:
        _lilt(s, i, desk, k, v)
    drums = v if drums is None else drums
    _lilt(s, i, 'dr', _SD, drums)
    if mil:
        _lilt(s, i, 'dr', _MIL, tuple(y-3 for y in drums) if isinstance(drums, tuple) else drums-3)
    # The second divisions keep the alternating pizzicato octaves.
    vel = list(_levels(v, 5))
    s.n(i, 'vc_pizz', 0, 1, x, vel[0])
    s.n(i, 'cb_pizz', 0, 1, x-12, vel[0])
    s.n(i, 'cb_pizz', 1, 1, x, vel[1])
    for t in (2, 3, 4):
        s.n(i, 'vc_pizz cb_pizz', t, 1, x+(12 if t != 4 else 0), vel[t])


def _triplet_chords(s, i, start, chords, v, parts='v1 v2 va@-12'):
    """Three-way divisi on each string line. Also the winds in 214."""
    aa, bb, cc = chords
    if parts:
        for seq in chords:
            s.tri(i, parts, start, seq, v)
    return aa, bb, cc


def _figure214(s):
    n = s.n
    i = s(292)
    for who, p in [('cl', 'e#5'), ('c2', 'c#5'), ('bc', 'f4'), ('b2', 'e2')]:
        n(i, who, 0, _E, p, 77)
    n(i, 'b3 cf@-12', 0, 10, 'e2', 76)
    n(i, 'dr', 0, _E, _TAMB, 78)
    for k, v in enumerate([77, 77, 54, 77]):
        j = i+k
        # On 293 the lower strings and two drums continue at mf
        # under the piano wind entry, then swell to the f at 215.
        _driving_bass(s, j, 77 if k < 3 else (77, 88))
        n(j, 'dr', 1, 2, _CYM, v-7)   # sponge stick
        if k < 2:
            n(j, 'dr', 1, 2, _TRI, v)
            n(j, 'dr', 1, 1, _TAMB, v)
            for part, seq in [('t1', 'e#5!:2 a#4! e#5!'), ('t2', 'c#5!:2 e#4! c#5!'),
                             ('t3', 'a#4!:2 c#4! a#4!')]:
                s.tri(j, part, 0, seq.rsplit(' ', 1)[0], v)
                n(j, part, 1, 1+_E, seq.rsplit(' ', 1)[1].strip('!'), v+8)
            s.six(j, 'fl f2 ob o2 eb cl c2', 3*_S, 'c#6 g#5:10 d# e e# f# fx g#', (83, 72, 80))
        else:
            high = 'c#6! d c# b#5 c#6 c b5 c6 b5 a# b a# '
            s.six(j, 'fl f2 ob o2 eb cl c2', 1, high+('e#5 f# fx g#' if k == 2 else 'f#5 g# a a#'),
                  (v, v+7, v-1))

        # Horn chords and the two hands of Harp I. The lowest horn
        # and harp are enharmonically spelt in the original.
        levels = (v-2, v+4)
        horns = ['f4', 'bb3', 'db4', 'f3'] if k != 3 else ['f#4', 'bb3', 'd4', 'f#3']
        for h, p in enumerate(horns, 1):
            if k != 1:
                s.tri(j, 'h'+str(h), 1, _pulse(p, 2), levels, gate='5/6')
            else:
                motion = ['f#4 g g#', 'b3 c4 c#', 'd4 eb e', 'f#3 g g#'][h-1]
                s.tri(j, 'h'+str(h), 1, p+'*4 '+motion, levels, gate='5/6')
        n(j, 'ha', 1, 2, 'f3+bb3+db4+f4+bb4+db5+f5' if k != 3 else
          'gb3+bb3+d4+gb4+bb4+d5+gb5', v)
        if k < 2:
            s.eight(j, 'so te@-12', 1, 'a#4+c#5!:5 a4+c5 g#4+b4 fx4+a#4', (78, 82, 70))
            s.eight(j, 'al ba@-12', 1, 'e#4!:5 e d# cx', (78, 82, 70))
        else:
            n(j, 'so te@-12', 1, 4, 'a#4+c#5' if k == 2 else 'bb4+d5', v+7)
            s.eight(j, 'al ba@-12', 1, 'e#4!:5 e e# a#' if k == 2 else 'f#4!:5 e# f# a#',
                    (v, v+7))

        # The first three beats in the first violins and violas are
        # answered by both violin groups, violas and three wind lines.
        a = 'e#5+c#5+a#4'
        b = 'f#5+d5+b4'
        c = 'f#5+d5+a#4'
        lead = [a+'*9', a+'*7 '+b+' g5+eb5+c5', a+'*9', c+'*9'][k]
        # The strings reach p on beat two of 293.1. The following
        # crescendo runs uninterrupted into the next page.
        swell = [(74, 80), (74, 80), [77, 69, 60, 54, 55, 56, 57, 58, 59], (72, 81)][k]
        s.tri(j, 'v1 va@-12', 0, lead, swell, gate='7/8')
        n(j, 'v2', 0, _E, ['e#5+c#5', a, a, c][k], 77 if k != 3 else 72)
        n(j, 'v2_pizz', 1, 1, 'c#4+a#4+e#5+a#3+e#4+c#5' if k != 3 else
          'd4+a#4+f#5+a#3+f#4+d5', v)
        change = [('e#5 f# e# d d# e', 'c#5 d c# bb4 b c5', 'a#4 b a# g g# a'),
                ('g#5 a g# g b f#', 'e5 f e d# g# d', 'c#5 d c# b#4 e5 b4'),
                ('e#5 f# e# c# d# e#', 'c#5 d c# a#4 b# c#5', 'a#4 b a# e# fx a#'),
                ('f#5 g f# d e f#', 'd5 eb d bb4 c#5 d', 'a#4 b a# f# g# a#')][k]
        tail = [(79, 73), (79, 73), (60, 71), (82, 89)][k]
        _triplet_chords(s, j, 3, change, tail)
        for part, line in zip(('eh', 'b1', 'b2'), change):
            s.tri(j, part, 3, line, (v, 89) if k == 3 else (v+2, v-4), -12)
        for part, p in zip(('eh', 'b1', 'b2'), [('f4', 'c#4', 'a#3'), ('f4', 'c#4', 'a#3'),
                                               ('gb4', 'd4', 'a#3'), ('g4', 'd4', 'a#3')][k]):
            n(j+1, part, 0, _E, p, 90 if k == 3 else v-1)


def _figure215(s):
    n = s.n
    i = s(294)
    g = 'g5+d5+bb4'
    ab = 'ab5+d5+bb4'
    harps = ('g3+bb3+d4+g4+bb4+d5+g5', 'ab3+d4+ab4+bb4+d5+ab5')
    for k, v in enumerate([89, 90, 54, 68]):
        j = i+k
        # On 295 the drums have piano on beat one, the bowed bass
        # divisions diminish into that level one beat later.
        _driving_bass(s, j, [86, 87, (86, 54, 56, 59, 62), (63, 77)][k],
                      drums=(54, 62) if k == 2 else None)
        n(j, 'dr', 1, 2, _CYM, v-6)
        n(j, 'ha', 1, 2, harps[int(k == 3)], v)
        n(j, 'v2', 0, _E, ab if k == 3 else g, 89 if k == 2 else v)
        n(j, 'v2_pizz', 1, 1, 'ab3+d4+bb4+ab5+bb3+ab4+d5' if k == 3 else
          'g3+d4+bb4+g5+bb3+g4+d5', v)
        if k < 2:
            n(j, 'dr', 1, 2, _TRI, v)
            n(j, 'dr', 1, 1, _TAMB, v)
            s.six(j, 'pic fl ob o2 eb cl c2', 3*_S, 'f#6! c#6!:10 g#5 a a# b b# c#6',
                  (v, 78, v+2))
            for h, p, motion in [(1, 'g4', 'ab4 a bb'), (2, 'bb3', 'cb4 c db'),
                               (3, 'd4', 'eb4 e f'), (4, 'g3', 'ab3 a bb')]:
                s.tri(j, 'h'+str(h), 1, _pulse(p, 2) if not k else p+'*4 '+motion, (v-2, v+2), gate='5/6')
            for part, p, q in [('r1', 'g4', 'bb3'), ('r2', 'd4', 'g3'), ('r3', 'bb3', 'd3')]:
                s.tri(j, part, 0, p+'!:2 '+q+'! '+p+'!:3', [76, 74, 77])
            s.eight(j, 'so te@-12', 1, 'bb4+d5!:5 a4+c#5 ab4+c5 g4+b4', (89, 95, 85))
            s.eight(j, 'al ba@-12', 1, 'g4!:5 f# f e', (89, 95, 85))
            s.tri(j, 'v1 va@-12', 0, g+('*9' if not k else '*7 g#5+eb5+b4 a5+e5+c5'),
                  (v-3, v+1), gate='7/8')
            change = [('g5 a g e f f#', 'd5 e d b4 c5 c#', 'bb4 c5 bb4 g ab a'),
                    ('bb5 a g# a c6 ab5', 'f5 e d# e g eb', 'db5 c b4 c5 eb cb')][k]
            top, mid, low = _triplet_chords(s, j, 3, change, (v+2, v-4))
            # The cor anglais has written G (G sharp by the key) at
            # 215+1, beat 5, against the natural C of the strings.
            s.tri(j, 'eh', 3, top if not k else 'bb5 a g# a c#6 ab5', (v+2, v-4), -12)
            for part, line in [('b1', mid), ('b2', low)]:
                s.tri(j, part, 3, line, (v+2, v-4), -12)
            for part, p in [('eh', 'g4'), ('b1', 'd4'), ('b2', 'bb3')]:
                n(j+1, part, 0, _E, p, v-1)
        else:
            # Sudden piano on beat 2. The oboes and clarinets move down
            # an octave, and the bass clarinet takes the cor anglais line.
            dyn = (v, v+12)
            wind = ('f#6 g f# e# f# f e f e d# e d# a#5 b b# c#6' if k == 2 else
                  'f#6 g# f# e# f# f e f e d# e d# a#5 b# c#6 d')
            s.six(j, 'pic fl eb ob@-12 o2@-12 cl@-12 c2@-12', 1, wind, dyn)
            s.eight(j, 'so te@-12', 1, 'bb4+d5!:5 b4+d#5 c5+e5 c#5+f5', dyn)
            n(j, 'al ba@-12', 1, 4, 'g4' if k == 2 else 'ab4', v+7)
            s.tri(j, 'v1 va@-12', 0, (g if k == 2 else ab)+'*3', (87, 61) if k == 2 else v, gate='7/8')
            mid = 'd5 e d b4 c5 c#'
            low = 'bb4 c5 bb4 g ab a'
            for t in (1, 3):
                top = [('g5 a g e f f#', 'g5 a g e f g'),
                     ('ab5 bb ab f f# g', 'ab5 bb ab f g ab')][k-2][t//2]
                _triplet_chords(s, j, t, (top, mid, low), (v+3*(t-1), v+4*t),
                                'v1 va@-12' if t == 1 else 'v1 v2 va@-12')
                if t == 1:
                    for part, line, p in [('bc', top, 'g4' if k == 2 else 'ab4'),
                                        ('b1', mid, 'd4'), ('b2', low, 'bb3')]:
                        # The bass clarinet's written C flat sounds A,
                        # between the strings' A flat and B flat.
                        if part == 'bc' and k == 3:
                            line = 'ab5 a ab f f# g'
                        s.tri(j, part, t, line, (v, v+6), -12)
                        n(j, part, 3, _E, p, v+8)


def _approach216(s):
    """296. The repeated wind arabesque finally breaks upwards."""
    i = s(296)
    n = s.n
    _driving_bass(s, i, (75, 84))
    _driving_bass(s, i+1, (85, 99))
    for k, v in enumerate([65, 77]):
        n(i+k, 'dr', 1, 2, _CYM, v)
        n(i+k, 'ha', 1, 2, ['bb3+d4+a4+bb4+d5+a5', 'bb3+d4+f#4+bb4+d5+f#5+bb5'][k], v+7)
        s.eight(i+k, 'so te@-12', 1, ['bb4+d5!:5 b4+d#5 c5+e c#5+f',
                                    'bb4+d5!:5 c5+e c#+e# d+f#'][k], (v+6, v+20))
        n(i+k, 'al ba@-12', 1, 4, ['a4', 'bb4'][k], v+12)
    s.six(i, 'pic fl eb ob@-12 o2@-12 cl@-12 c2@-12', 1,
          'f#6 g f# e# f# e# e d# b#5 c#6 cx d# f# g f# e# '
          'cx d# e e# g# a g# g d# e e# f# a bb a g# e# f# g g#', (77, 85, 92, 101))
    a = 'a5+d5+bb4'
    ax = 'a#5+f#5+d5'
    n(i, 'v2', 0, _E, a, 73)
    n(i, 'v2_pizz', 1, 1, 'bb3+d4+a4+bb4+f#5+a5', 78)
    s.tri(i, 'v1 va@-12', 0, a+'*3', (75, 78))
    for t, top in [(1, 'a5 bb a f# g g#'), (3, 'a5 bb a f# g a')]:
        mid, low = 'd5 e d b4 c5 c#', 'bb4 c5 bb4 g ab a'
        _triplet_chords(s, i, t, (top, mid, low), (75+2*t, 80+2*t),
                        'v1 va@-12' if t == 1 else 'v1 v2 va@-12')
        if t == 1:
            for part, line, p in [('bc', top, 'a4'), ('b1', mid, 'd4'), ('b2', low, 'bb3')]:
                s.tri(i, part, t, line, (77, 82), -12)
                n(i, part, 3, _E, p, 83)
    j = i+1
    n(j, 'v2', 0, _E, ax, 85)
    n(j, 'v2_pizz', 1, 1, 'bb3+d4+f#4+bb4+d5+f#5+bb5', 90)
    s.tri(j, 'v1 va@-12', 0, ax+'*3', (86, 89))
    for t, ch in [(1, ('a#5 b a# f# g# a', 'f#5 g f# d e e#', 'd5 eb d bb4 c5 c#')),
                 (3, ('a#5 b a# g a a#', 'f#5 g f# d# e# f#', 'd5 eb d b4 c#5 d'))]:
        v = (85+3*t, 91+3*t)
        top, mid, low = _triplet_chords(s, j, t, ch, v, 'v1 va@-12')
        s.tri(j, 'eh b2@-12', t, top, v, -12)
        s.tri(j, 'af bc@-12', t, mid, v)
        s.tri(j, 'b1', t, low, v, -12)
        if t == 3:
            s.tri(j, 'v2 h1@-12 h4@-24', t, top, v)
            s.tri(j, 'v2 h2@-12', t, low, v)
            s.tri(j, 'h3', t, mid, v, -12)


# Printed 297–301. Figures 216 and 217.
def _figure216(s):
    """On 297 the strings slide in both directions, the harps only up."""
    n = s.n
    i = s(297)
    # A,B,C-flat,D,E-flat,F-sharp,G-flat. The two harps are
    # two octaves apart, the individual hands an octave apart.
    for part, p in [('ha', 69), ('ha', 57), ('hb', 45), ('hb', 33)]:
        steps = [p+d+o for o in (0, 12) for d in (0, 2, 2, 5, 6, 9, 9)]+[p+24]
        _slide(s, i, part, 0, 1, p, p+26, (53, 108), 1, steps)
    for part, p in [('v1 v2 va', 69), ('vc', 57), ('cb', 33)]:
        _slide(s, i, part, 0, 1, p, p+24, (41, 106), 0)
        if p == 69:
            _slide(s, i, part, 1, 1, p+24, p, (108, 61))
        else:
            n(i, part, 1, 1, p+24, 103)
            _slide(s, i, part, 2, 1, p+24, p, (99, 55))
    n(i, 'vc_pizz', 1, 1, 'a2+f#3+d4', 106)
    n(i, 'va_pizz', 3, 1, 'b3+d4', 58)
    n(i, 'va_pizz', 4, 1, 'a3', 59)
    # The low instruments swell immediately to the tutti on beat 2.
    for part, p in [('b1', 'd4'), ('b2', 'f#3'), ('h1', 'b4'), ('h3', 'f#4'),
                   ('r1', 'f#4'), ('r2', 'd4'), ('r3', 'a3')]:
        n(i, part, 0, 3, p, 77 if part[0] == 'r' else 81)
    n(i, 'h2', 0, 3+_E, 'd4', 81)
    n(i, 'h4', 0, 3+_E, 'b3', 81)
    n(i, 'cf', 0, 3+_E, 'a1', 81)
    n(i, 'b3', 0, 1, 'a2', 63)
    n(i, 'b3', 1, 2+_E, 'a3', 102)
    s.line(i, 'tu', 0, 1, 'a1 a2:2', [61, 103])
    s.line(i, 'pic', 1, 1, 'b6! b5', [99, 75])
    s.line(i, 'fl', 1, 1, 'a6! b5', [99, 75])
    s.line(i, 'f2', 1, 1, 'f#6! f#5', [99, 75])
    for who, p in [('af eh t3', 'b4'), ('ob eb cl', 'b5'), ('o2 c2', 'a5'), ('t1', 'f#5'),
                  ('t2', 'd5'), ('t4', 'a4'), ('so te@-12', 'd5+f#5'), ('al ba@-12', 'a4+b4')]:
        n(i, who, 1, 2, p, 107)
    for key in (_SD, _MIL):
        n(i, 'dr', 0, _E, key, 44)
    n(i, 'dr', 1, 2, _CYM, 106)
    s.roll(i, 0, 3, _BD, (43, 102, 69, 42), _F(1, 8))
    n(i, 'dr', 3, _E, _BD, 38)
    s.roll(i, 3, 12, _TAMB, (32, 54, 82, 102), _F(1, 6))
    s.roll(i+1, 3, 7, _CAST, (39, 76, 101), _F(1, 6))

    # In the imitative passage the four-note turns are passed between
    # desks a beat apart. The last two notes of each answer vary.
    d = 'd4 e c# d '
    fs = 'f#4 g# e# f# '
    a = 'a4 b g# a '
    c = 'c5 d b4 c5 '
    eb = 'eb5 f d eb '
    ab = 'ab4 bb g ab '
    up = 'g#4 a# fx g# '
    s.six(i, 'af eh', 3, d+fs+a+'c5:2 -:2 '+c+'d5 e c# d f# g# e# f# f#:2', (54, 70, 82))
    s.six(i, 'cl', 4, d+fs+up+'c5:2', (52, 70))
    n(i+1, 'cl', 3, 1, 'c5', 76)
    n(i+1, 'c2', 3, 1, 'a4', 76)
    s.six(i+1, 'cl c2', 4, a, (77, 82))
    s.six(i+1, 'fl f2', 4, a, (77, 82), 12)
    s.six(i+1, 'ob bc@-12', 1, c+eb+'f#5 g# e# f# a:2', (55, 78))
    n(i+1, 'eb', 4, 1, 'eb5', 82)
    s.six(i+1, 'b1', 3, d+fs, (65, 74))
    s.line(i+1, 'b3', 2, 1, 'c3! a2! f#2!', (61, 70))
    s.line(i+1, 'cb_pizz', 0, 1, 'f#3 eb c a2 f#', (53, 78))

    # Horn I/III rearticulate the held notes of II/IV. In the final
    # two beats of 297.2 the trombones and tuba begin to join them.
    for part, seq in [('h1', 'd4 d eb gb f f# f#'), ('h2', '- - - ab3 a c4 b3'),
                     ('h3', 'b3 b b c4 eb d eb'), ('h4', '- a3 f# eb f f# f#')]:
        s.line(i, part, 3, 1, seq, (61, 65, 81))
    for part, p in [('r1', 'b3'), ('r2', 'a3'), ('r3', 'd#3'), ('tu', 'f#2')]:
        n(i+1, part, 4, 1, p, 63)
    s.six(i+1, 'v1', 3, fs+'a4 b -:2', (76, 81), 12)
    s.six(i+1, 'v1', 4, a, (77, 83), 12)
    s.six(i+1, 'v2', 1, c+'eb5 f -:2 d5 e c# d f# g# -:2', (54, 79), 0)
    s.six(i+1, 'v2', 2, eb+'f#5 g# -:2 f#5 g# e# f#', (65, 80))
    s.six(i+1, 'va', 0, a+'c5 d -:2 '+c+'d5 e -:2 '+a, (55, 81))
    s.six(i, 'va', 4, fs+'a4 b -:2 '+ab+'c5 d -:2 '+fs+'a4 b -:2', (54, 80))
    s.six(i, 'vc', 3, d+'f#4 g# -:2 '+fs+'g#4 a# -:2 eb4 f d eb f# g# -:2 '+fs, (54, 81))
    s.six(i, 'vc', 4, d+'f#4 g# -:2 c4 d b3 c4 eb f -:2 '+d+'f#4 g# -:2', (54, 81))


def _join_divisi(s, i):
    """When both divisions converge, give one shared attack to the sampler."""
    heard = {}
    out = []
    for e in s.bars[i]['notes']:
        if e[0] in ('violin1', 'violin2', 'viola', 'cello'):
            k = tuple(e[:4])
            if k in heard:
                heard[k][4] = max(heard[k][4], e[4])+3
                continue
            heard[k] = e
        out.append(e)
    s.bars[i]['notes'] = out


def _climb216(s):
    """298, first bar. The imitation now reaches the upper octave."""
    n = s.n
    i = s(298)
    d = 'd5 e c# d '
    fs = 'f#5 g# e# f# '
    a = 'a5 b g# a '
    c = 'c5 d b4 c5 '
    eb = 'eb5 f d eb '
    ab = 'ab5 bb g ab '
    up = 'g#5 a# fx g# '
    top = 'c6 d b5 c6 '
    v = (83, 91, 99)
    s.six(i, 'pic', 2, fs+a+top, (88, 101), 12)
    s.six(i, 'fl f2', 0, c+eb, (81, 88), 12)
    s.six(i, 'fl', 2, fs+fs+ab, (89, 102), 12)
    s.line(i, 'f2', 2, 1, 'c#6! eb! f#!', (82, 94))
    s.six(i, 'af eh', 1, c+d+'a4 b g# a '+c, (85, 100))
    s.line(i, 'ob', 0, 1, 'f#5! a! c6!', (74, 85))
    s.line(i, 'o2', 0, 1, 'd#5! f! a!', (74, 85))
    s.six(i, 'ob o2', 3, a+top, (93, 102))
    s.six(i, 'eb', 0, ab+top+'d6 e c# d', (85, 93))
    s.line(i, 'eb', 3, 1, 'b5! eb6!', (86, 94))
    s.six(i, 'cl c2', 0, c+eb+fs+fs+up, v)
    s.six(i, 'bc', 0, c+eb+d+'gb5 ab f gb '+ab, v, -12)
    s.six(i, 'b1', 0, ab+'c6:2', (77, 85), -12)
    s.six(i, 'b1 b2', 2, d+fs+c, (86, 98), -12)
    n(i, 'b3', 0, 1, 'eb2', 82)
    s.line(i, 'b3 cf@-12', 1, 1, 'c3 a2 f# eb', (87, 101))
    for part, seq in [('h1', 'f#4 a a a ab'), ('h2', 'c4 eb d eb c'),
                     ('h3', 'eb4 f f# f# f#'), ('h4', 'f#3 a a a ab'),
                     ('t1', '- a4 c5 d# f#'), ('t2', '- - f#4 a c5'),
                     ('t3', '- - - b4 d#5'), ('t4', '- - - - g#4'),
                     ('r1', 'b#3 d#4 d d# f#'), ('r2', 'g#3 a c4 b#3 c4'),
                     ('r3', 'd#3 e# f# f# g#'), ('tu', 'd#2 b#1 a2 f# d#')]:
        s.line(i, part, 0, 1, seq, (69 if part[0] == 'r' or part == 'tu' else 80, 98))
    # Violin I takes the top line with the piccolo after the octave
    # change. Both divisions of II are now below their counterparts.
    s.six(i, 'v1', 0, top, v)
    s.six(i, 'v1', 1, eb+fs+a+top, (86, 101), 12)
    s.six(i, 'v1', 0, ab, v)
    s.six(i, 'v1', 1, c+d+fs+ab, (86, 101), 12)
    s.six(i, 'v2', 0, 'g#5 a# -:2 '+eb+fs+a+top, v)
    s.six(i, 'v2', 0, c+'eb5 f -:2 '+d+fs+ab, v)
    s.six(i, 'va', 0, 'c5 d -:2 '+c+'d5 e -:2 a4 b g# a '+c, v)
    s.six(i, 'va', 0, 'ab4 bb g ab c5 d -:2 f#4 g# e# f# a b -:2 ab bb g ab', v)
    s.six(i, 'vc', 0, 'g#4 a# -:2 eb4 f d eb f# g# -:2 f# g# e# f# g# a# -:2', v)
    s.six(i, 'vc', 0, 'c4 d b3 c4 eb f -:2 d4 e c# d f# g# -:2 c4 d b3 c4', v)
    s.line(i, 'cb_pizz', 0, 1, 'eb3+eb2 c3+c2 a2+a1 f#2+f#1 eb2+eb1', v)
    _join_divisi(s, i-1)
    _join_divisi(s, i)


def _answer216(s):
    """A repeated tutti on C. The castanet and snare releases differ."""
    n = s.n
    for i in (s(298, 2), s(299)):
        first = i == s(298, 2)
        # Some woodwinds lack the cancellation before G sharp. Take the
        # six-note ascent chromatically as in the oboes and bassoons.
        s.six(i, 'pic ob@-12 o2@-12 af@-24 eh@-24', 3*_S,
              'e7! bb6!:10 f f# g g# a bb', (102, 94, 78))
        # The octave line over the E-flat clarinet continues to the barline.
        s.six(i, 'eb', 3*_S, 'e6! bb6!:10 f f# g g# a bb', (102, 94, 78))
        s.six(i, 'fl f2 b1@-24 b2@-24 bc@-24', 1, 'bb6!:10 f f# g g# a bb', (98, 91, 76))
        s.six(i, 'cl c2', 3*_S, 'e6! bb5!:10 f f# g g# a bb', (101, 94, 78))
        s.line(i, 'b3 cf@-12 cb cb@-12', 0, 1, "c2!:3/2 -:1/2 g2' c3'", 105)
        n(i, 'b3', 4, _E, 'g3', 104)
        n(i, 'cf', 4, _E, 'g1', 104)
        n(i, 'cb', 4, _E, 'g2', 104)
        # The two written double-bass octaves converge on G.
        s.line(i, 'tu', 0, 1, "c2! g3:1/2 -:1/2 g2' c3' g2'", 102)
        s.line(i, 'ti', 0, 1, "c3 - g2 c3 g2", 106)
        # The sharp moves from III to IV at the start of the last triplet
        # on p. 299. The viola also changes from C sharp to C natural.
        for h, p, seq in [
            ('h1', 'g4', 'g4 a g e f f#'), ('h2', 'c4', 'c4 d c a3 bb b'),
            ('h3', 'e4', 'e4 f# e c# d d#' if first else 'e4 f# e c d d#'),
            ('h4', 'g3', 'g3 a g e f f#' if first else 'g3 a g e# f f#'),
        ]:
            s.tri(i, h, 0, p+'*3 '+p+':6 '+seq, (104, 102, 87, 78))
        for who, p in [('t1', 'g5'), ('t2', 'e5'), ('t3', 'c5')]:
            s.tri(i, who, 1, _pulse(p, 2), [106, 104, 104, 102, 94, 85, 77])
        n(i, 't4', 3*_S, _S, 'e5', 111)
        n(i, 't4', 1, 2+_E, 'bb4', 103)
        for who, p in [('r1', 'g4'), ('r2', 'e4'), ('r3', 'c4')]:
            n(i, who, 1, 2+_E, p, 97)
        # The glockenspiel is written in octaves and sounds two higher.
        n(i, 'gl', 3*_S, _S, 'e7+e8', 107)
        n(i, 'gl', 1, 2, 'bb6+bb7', 103)
        for who, p in [('ha', 'bb5+e6+g6+bb6'), ('hb', 'c5+e5+g5')]:
            n(i, who, 1, 2, 'g3+c4+e4+g4+'+p, 103)
        n(i, 'dr', 0, 1, _BD, 109)
        n(i, 'dr', 1, 2, _TRI, 105)
        for key in (_MIL, _CYM):
            s.roll(i, 1, 2, key, (97, 104, 79), _F(1, 8))
            n(i, 'dr', 3, 1, key, 77)
        s.roll(i, 1, 2, _SD, (105, 105, 84), _T)
        n(i, 'dr', 1, 1, _CAST, 106)
        n(i, 'dr', 3, 1, _SD if first else _CAST, 80)
        s.roll(i, 1, 1, _TAMB, (101, 98), _F(1, 8))
        n(i, 'dr', 2, _E, _TAMB, 103)
        s.eight(i, 'so', 1, 'g5+e5!:5 f#+d# f+d e+c', (99, 97, 82))
        s.eight(i, 'al', 1, 'c5!:5 b4 bb a', (99, 97, 82))
        s.eight(i, 'te', 1, 'g4!:5 f# f e', (99, 97, 82))
        s.eight(i, 'ba', 1, 'e4+c4!:5 d#4+b3 d4+bb3 c4+a3', (99, 97, 82))
        n(i, 'v1', 1, 1, 'g3+e4+c5', 106)
        n(i, 'v1', 1, 2+_T, 'e5+g5', 106)
        for part, p in [('v2', 'g5+e5+c5'), ('va', 'g3+e4+c5'), ('vc', 'c4+g4')]:
            s.tri(i, part, 0, p+'*9', (104, 107, 98), gate='9/10')
        v = (96, 81)
        s.tri(i, 'v1', 3+_T, 'a5 g e f f#', v)
        s.tri(i, 'v1', 3+_T, 'f#5 e c# d d#', v)
        s.tri(i, 'v2 vc@-12', 3, 'g5 a g e f f#', v)
        s.tri(i, 'v2 vc@-12', 3, 'c5 d c a4 bb b', v)
        n(i, 'v2', 3, _T, 'e5', 96)
        s.tri(i, 'va', 3, 'c5 f#4 e c# d d#' if first else 'c5 f#4 e c d d#', v)
        n(i, 'va', 3, _T, 'e4', 96)
        s.tri(i, 'va', 3, 'g3 a g e f f#', v)


def _figure217(s):
    """299.2. The returning glissando now breaks on a G minor seventh."""
    n = s.n
    i = s(299, 2)
    for part, p in [('ha', 67), ('ha', 55), ('hb', 46), ('hb', 34)]:
        # The same pedal positions, starting at G in I and B-flat in II.
        scale = (0, 3, 3, 5, 7, 10, 10) if part == 'ha' else (0, 2, 4, 7, 7, 9, 12)
        steps = [p+d+o for o in (0, 12) for d in scale]
        _slide(s, i, part, 0, 1, p, p+24, (52, 105), 1, steps)
    for part, p in [('v1 v2 va', 55), ('vc cb', 43)]:
        _slide(s, i, part, 0, 1, p, p+24, (41, 105), 0)
        if p == 55:
            _slide(s, i, part, 1, 1, p+24, p, (108, 61))
        else:
            n(i, part, 1, 1, p+24, 103)
            _slide(s, i, part, 2, 1, p+24, p, (99, 55))
    n(i, 'vc_pizz', 1, 1, 'g2+d3+bb3+f4', 106)
    n(i, 'v2_pizz', 3, 1, 'g4+f4', 56)
    n(i, 'va_pizz', 3, 1, 'bb3+d4', 59)
    n(i, 'cb_pizz', 4, 1, 'a3', 58)
    for part, p in [('b1', 'd4'), ('b2', 'f3'), ('h1', 'g4'), ('h2', 'bb3'),
                   ('h3', 'd4'), ('h4', 'g3'), ('r1', 'f4'), ('r2', 'd4'), ('r3', 'bb3')]:
        n(i, part, 0, 3, p, 77 if part[0] == 'r' else 81)
    n(i, 'cf', 0, 3+_E, 'bb0', 81)
    n(i, 'b3', 0, 1, 'bb1', 63)
    n(i, 'b3', 1, 2+_E, 'bb2', 103)
    s.line(i, 'tu', 0, 1, 'bb1 bb2:2', [61, 103])
    s.line(i, 'pic', 1, 1, 'g7! g6', [99, 75])
    s.line(i, 'fl', 1, 1, 'bb6! f6', [99, 75])
    s.line(i, 'f2', 1, 1, 'f6! d6', [99, 75])
    for part, p in [('af t1', 'g5'), ('ob cl', 'd6'), ('o2 c2', 'bb5'), ('eh t3', 'd5'),
                   ('eb', 'f6'), ('bc', 'f3'), ('t2', 'f5'), ('t4', 'bb4'),
                   ('so te@-12', 'f5+g5'), ('al ba@-12', 'bb4+d5')]:
        n(i, part, 1, 2, p, 94 if part[:2] in ('so', 'al') else 107)
    n(i, 'dr', 1, 2, _CYM, 107)
    s.roll(i, 0, 3, _BD, (43, 102, 69, 42), _F(1, 8))
    n(i, 'dr', 3, _E, _BD, 38)
    s.roll(i, 3, 12, _TAMB, (32, 54, 82, 102), _F(1, 6))
    s.roll(i+1, 3, 7, _CAST, (39, 76, 101), _F(1, 6))
    for part, seq in [('h1', 'g4 f'), ('h2', 'd4 bb3'), ('h3', 'f4 d'), ('h4', 'bb3 a')]:
        s.line(i, part, 3, 1, seq, (60, 67))
    s.six(i, 'af eh', 3, 'f4 g e f g a f# g', (54, 67))
    s.six(i, 'vc', 3, 'f4 g e f g a', (54, 62))
    s.six(i, 'vc va', 4, 'g4 a f# g', (56, 66))
    _join_divisi(s, i)


def _imitate217(s):
    """300.1. Each division enters on the last two notes of another's turn."""
    i = s(300)
    n = s.n
    b = 'b4 c#5 a#4 b '
    d = 'd5 e c# d '
    f = 'f5 g e f '
    g = 'g4 a f# g '
    ab = 'ab5 bb g ab '
    db = 'db5 eb c db '
    s.six(i, 'fl f2', 4, b, (77, 83), 12)
    s.six(i, 'af eh', 0, b+'d5:2 -:2 '+db+f+'g5 a f# g', (66, 81))
    s.six(i, 'ob', 1, d+f+'g#5 a# fx g#', (55, 82))
    n(i, 'ob', 4, 1, 'e#5', 84)
    n(i, 'o2', 4, 1, 'd5', 84)
    s.six(i, 'cl', 0, g+b+'c#5:2', (55, 75))
    n(i, 'cl', 3, 1, 'd#5', 78)
    n(i, 'c2', 3, 1, 'a#4', 78)
    s.six(i, 'cl c2', 4, b, (79, 83))
    s.six(i, 'bc', 1, d+f+ab+'g5:2', (55, 80), -12)
    s.six(i, 'b1', 3, 'f4 g e f '+g, (65, 77))
    s.line(i, 'b3', 2, 1, 'c#3! bb2! g2!', (65, 71))
    s.line(i, 'cb_pizz', 0, 1, 'g3 e c# bb2 g', (58, 77))
    for part, seq in [('h1', 'f4 f# g# f f'), ('h2', 'b3 g# b bb b'),
                     ('h3', 'd4 d f d d'), ('h4', 'g3 e g# g# g')]:
        s.line(i, part, 0, 1, seq, (68, 82))
    for part, p in [('r1', 'b3'), ('r2', 'g3'), ('r3', 'd3'), ('tu', 'g2')]:
        n(i, part, 4, 1, p, 64)
    s.six(i, 'v1', 4, b, (77, 83), 12)
    s.six(i, 'v1', 3, ab+'b5 c#6', (75, 81))
    s.six(i, 'v2', 2, f+'ab5 bb -:2 g5 a f g', (63, 83))
    s.six(i, 'v2', 1, d+'f5 g -:2 '+f+'g5 a', (54, 82))
    s.six(i, 'va', 0, b+'d5 e -:2 '+db+'f5 g -:2 '+b, (57, 83))
    s.six(i, 'va', 0, 'b4 c#5 -:2 '+b+'c#5 d# -:2 g#4 a# fx g# b c#5', (61, 81))
    s.six(i, 'vc', 0, g+'d4 e -:2 f4 g e f ab4 bb -:2 '+g, (60, 82))
    s.six(i, 'vc', 0, 'g5 a -:2 '+d+'f5 g -:2 '+f+'g5 a', (60, 82), -12)
    _join_divisi(s, i)


def _climb217(s):
    i = s(300, 2)
    n = s.n
    v = (83, 92, 101)
    b = 'b5 c#6 a#5 b '
    d = 'd5 e c# d '
    f = 'f5 g e f '
    g = 'g5 a f# g '
    high = 'd6 e c# d '
    ab = 'ab5 bb g ab '
    db = 'db5 eb c db '
    gs = 'g#5 a# fx g# '
    s.six(i, 'pic', 2, ab+b+high, (89, 102), 12)
    s.six(i, 'fl f2', 0, d+f, (82, 91), 12)
    s.six(i, 'fl', 2, f+g+'f5:4', (93, 102), 12)
    s.line(i, 'f2', 2, 1, 'd6! d!', (83, 88))
    s.six(i, 'f2', 4, d, (96, 101), 12)
    n(i, 'af', 0, _E, 'b5', 83)
    n(i, 'eh', 0, _E, 'ab5', 83)
    s.six(i, 'af eh', 1, db+f+'b4 c#5 a#4 b '+d, (86, 99))
    s.line(i, 'ob', 0, 1, 'g#5! b! d6!', (76, 86))
    s.line(i, 'o2', 0, 1, 'f#5! g#! a#!', (76, 86))
    s.six(i, 'ob o2', 3, b+high, (93, 102))
    s.six(i, 'eb', 0, b+'db6 eb c db f6 g e f', (54, 86))
    s.line(i, 'eb', 3, 1, 'f6! g!', (79, 92))
    s.six(i, 'cl c2', 0, d+f+gs+g+b, v)
    s.six(i, 'bc', 0, d+f+f+g+d, v, -12)
    s.six(i, 'b1', 0, b+'c#6:2', (81, 87), -12)
    s.six(i, 'b1 b2', 2, f+g+d, (88, 98), -12)
    n(i, 'b3', 0, 1, 'e2', 83)
    s.line(i, 'b3 cf@-12', 1, 1, 'c#3 bb2 g e', (87, 102))
    for part, seq in [('h1', 'f#4 g# g# a g#'), ('h2', 'b3 b d4 d d'),
                     ('h3', 'd4 f f f f#'), ('h4', 'g#3 g# a# b gb'),
                     ('t1', '- ab4 bb d5 f#'), ('t2', '- - ab4 a d5'),
                     ('t3', '- - - b4 b'), ('t4', '- - - - g#4'),
                     ('r1', 'd4 d# d f f#'), ('r2', 'g#3 b bb b d4'),
                     ('r3', 'e3 e# ab g g#'), ('tu', 'e2 c# bb g e')]:
        s.line(i, part, 0, 1, seq, (70 if part[0] == 'r' or part == 'tu' else 81, 99))
    s.six(i, 'v1', 0, high, (83, 85))
    s.six(i, 'v1', 1, f+ab+b+high, (86, 102), 12)
    s.six(i, 'v1', 0, b, (83, 85))
    s.six(i, 'v1', 1, 'c#5 d# b#4 c#5 '+f+g+b, (86, 102), 12)
    s.six(i, 'v2', 0, 'b5 c#6 -:2 '+f+ab+b+high, v)
    s.six(i, 'v2', 0, d+'f5 g -:2 '+f+g+b, v)
    s.six(i, 'va', 0, 'd5 e -:2 '+db+'f5 g -:2 b4 c#5 a#4 b '+d, v)
    s.six(i, 'va', 0, b+'c#6 d# -:2 '+gs+'b5 c#6 -:2 '+b, v, -12)
    s.six(i, 'vc', 0, 'd5 e -:2 '+f+'ab5 bb -:2 '+g+d, v, -12)
    s.six(i, 'vc', 0, d+'f5 g -:2 '+f+'g5 a -:2 '+d, v, -12)
    s.line(i, 'cb_pizz', 0, 1, 'e3+e2 c#3+c#2 bb2+bb1 g2+g1 e2+e1', v)
    _join_divisi(s, i)


def _answer217(s):
    """301. Two C-sharp dominant tuttis, then the change to 3/4."""
    n = s.n
    for i in (s(301), s(301, 2)):
        s.six(i, 'pic ob@-12 o2@-12 cl@-12 c2@-12 af@-24 eh@-24', 3*_S,
              'e#7! b6!:10 f# g g# a a# b', (102, 94, 78))
        s.six(i, 'eb', 3*_S, 'e#6! b6!:10 f# g g# a a# b', (102, 94, 78))
        s.six(i, 'fl f2', 1, 'b6!:10 f# g g# a a# b', (98, 91, 76))
        # In the first statement the two pairs have no extra accidentals.
        tail = 'f# g# g# a a b' if i == s(301) else 'f# g g# a a# b'
        s.six(i, 'b1 b2', 1, 'b4!:10 '+tail, (98, 91, 76))
        s.line(i, 'bc b3 cf@-12 cb cb@-12', 0, 1, "c#2!:3/2 -:1/2 g#2' c#3'", 105)
        n(i, 'b3', 4, _E, 'g#3', 105)
        n(i, 'cf', 4, _E, 'g#1', 105)
        n(i, 'bc cb', 4, _E, 'g#2', 105)
        s.line(i, 'tu', 0, 1, "c#2! g#3:1/2 -:1/2 g#2' c#3' g#2'", 102)
        s.line(i, 'ti', 0, 1, 'c#3 - g#2 c#3 g#2', 106)
        for part, p, seq in [('h1', 'g#4', 'g#4 a# g# f f# g'), ('h2', 'c#4', 'c#4 d# c# a#3 b c4'),
                           ('h3', 'e#4', 'e#4 fx e# d d# e'), ('h4', 'g#3', 'g#3 a# g# f f# g')]:
            s.tri(i, part, 0, p+'*3 '+p+':6 '+seq, (104, 102, 88, 79))
        for part, p in [('t1', 'g#5'), ('t2', 'e#5'), ('t3', 'c#5')]:
            s.tri(i, part, 1, _pulse(p, 2), [106, 104, 104, 102, 94, 85, 77])
        n(i, 't4', 3*_S, _S, 'e#5', 111)
        n(i, 't4', 1, 2+_E, 'b4', 103)
        for part, p in [('r1', 'g#4'), ('r2', 'e#4'), ('r3', 'c#4')]:
            n(i, part, 1, 2+_E, p, 98)
        n(i, 'gl', 3*_S, _S, 'e#7+e#8', 107)
        n(i, 'gl', 1, 2, 'b6+b7', 103)
        for part, p in [('ha', 'db6+f6+ab6+cb7'), ('hb', 'db5+f5+ab5+cb6')]:
            n(i, part, 1, 2, 'ab3+db4+f4+ab4+'+p, 103)
        n(i, 'dr', 0, 1, _BD, 107)
        n(i, 'dr', 1, 2, _TRI, 105)
        for key in (_MIL, _CYM):
            s.roll(i, 1, 2, key, (97, 104, 79), _F(1, 8))
            n(i, 'dr', 3, _E, key, 77)
        s.roll(i, 1, 2, _SD, (105, 105, 84), _T)
        n(i, 'dr', 3, _E, _SD, 80)
        n(i, 'dr', 1, 1, _CAST, 106)
        s.roll(i, 1, 1, _TAMB, (101, 98), _F(1, 8))
        n(i, 'dr', 2, _E, _TAMB, 103)
        s.eight(i, 'so', 1, 'g#5+e#5!:5 g+e f#+d# e#+cx', (99, 97, 82))
        s.eight(i, 'al', 1, 'c#5!:5 c b4 a#', (99, 97, 82))
        s.eight(i, 'te', 1, 'g#4!:5 g f# e#', (99, 97, 82))
        s.eight(i, 'ba', 1, 'e#4+c#4!:5 e+c d#4+b3 cx4+a#3', (99, 97, 82))
        n(i, 'v1', 1, 1, 'g#3+e#4+c#5+c#4+g#4', 106)
        n(i, 'v1', 1, 2+_T, 'e#5+g#5', 106)
        for part, p in [('v2', 'g#5+e#5'), ('va', 'g#3+e#4+c#5'), ('vc', 'c#4+g#4')]:
            s.tri(i, part, 0, p+'*9', (104, 107, 98), gate='9/10')
        v = (96, 81)
        s.tri(i, 'v1', 3+_T, 'a#5 g# e# f# g', v)
        s.tri(i, 'v1', 3+_T, 'fx5 e# d d# '+('e' if i == s(301) else 'e#'), v)
        s.tri(i, 'v2 vc@-12', 3, 'g#5 a# g# e# f# g', v)
        s.tri(i, 'v2', 3, 'e#5 d# c# a#4 b b#', v)
        s.tri(i, 'vc', 3, 'c#4 d# c# a#3 b b#', v)
        s.tri(i, 'va', 3, 'c#5 g4 f d d# e#', v)
        n(i, 'va', 3, _T, 'e#4', 96)
        s.tri(i, 'va', 3, 'g#3 a# g# e# f# g', v)


# Printed 302–307. Figures 218–220 in 3/4.
def _short_horns(s, i, pitches, v=(40, 54)):
    for part, p in pitches:
        s.tri(i, part, 0, _pulse(p, 1), v)


def _figure218(s):
    """Three beats to a bar. Two different subdivisions move together."""
    # The B pedal, the horn triplets and the ostinato in three lower
    # string voices persist under the changing divisi in the men's choir.
    fall = 'e#5! f# e# e e# e d# d'
    for k in range(4):
        i = s(302, k+1)
        s.six(i, 'fl af', 0, ('-:4 ' if not k else 'b4 b# c#5 d ')+fall, (57, 62, 56))
        s.tri(i, 'bc', 1, 'c#3! d# c# g#2 b d#3', (55, 61, 56))
        s.tri(i, 'b1', 1, 'g#3! a# g# e# f# b', (54, 61, 55))
        s.tri(i, 'b2', 1, 'e#3! f# e# c# d# f#', (54, 61, 55))
        s.line(i, 'b3', 0, 1, "b2' - f#2'", 56)
        _short_horns(s, i, [('h2', 'f3'), ('h3', 'ab3'), ('h4', 'db3')])
        for part, seq in [('te', 'e#4+c#4!:3 d#4+b3' if k < 2 else 'g#4+e#4!:3 f#4+d#4'),
                         ('ba', 'g#3!:3 f#' if k < 2 else 'c#4+g#3!:3 b3+f#3')]:
            s.eight(i, part, 1, seq, [55, 51])
        s.n(i, 'v2_pizz', 1, 1, 'ab3+db4+f4', 56)
        s.tri(i, 'va', 0, 'g#3*4 a# g# e# f# b', (52, 56, 54))
        s.tri(i, 'vc', 0, 'e#3*4 f# e# c# d# f#', (52, 56, 54))
        s.tri(i, 'vc', 0, 'c#3*4 d# c# g#2 b d#3', (52, 56, 54))
        s.line(i, 'cb_pizz', 0, 1, 'b2+b1 - f#2+f#1', 56)
    s.six(i+1, 'fl af', 0, 'b4 c5 e f g#', (56, 63))


def _choir_turn(s, i, chords, v):
    for part, (a, b) in zip(('so', 'al', 'te', 'ba'), chords):
        s.eight(i, part, 1, a+'!:3 '+b, v)


def _echo218(s):
    """303.1–3. The clarinets take the slurred semiquavers from the flutes."""
    for k in range(3):
        i = s(303, k+1)
        change = (k == 2)
        s.six(i, 'cl c2', 0, ('-:4 ' if not k else 'e#5 f# g g# ')+
              'b5! c6 b5 a# b a# a g#', (56, 62, 55), -3)
        s.tri(i, 'bc', 1, 'b#3! c#4 b#3 g# a# '+('c#4' if change else 'd#4'), (55, 60, 53))
        s.tri(i, 'b1', 1, 'g#3! a# g# '+('e' if change else 'e#')+' f# a#', (55, 59, 53))
        s.tri(i, 'b2', 1, 'e3! f# e b#2 c#3 f#' if change else 'e#3! f# e# b#2 d#3 f#', (55, 59, 53))
        _short_horns(s, i, [('h1', 'c4'), ('h2', 'e3' if change else 'f3'), ('h3', 'ab3')])
        _choir_turn(s, i, [('g#4', 'f#4'), ('e4', 'c#4') if change else ('e#4', 'd#4'),
                         ('b#3', 'a#3'), ('g#3', 'f#3')], [55, 50])
        s.n(i, 'v1_pizz' if change else 'v2_pizz', 1, 1,
            'ab3+c4+fb4+ab4' if change else 'ab3+c4+f4+ab4', 56)
        s.tri(i, 'va', 0, 'b#3*4 c#4 b#3 g# a# '+('c#4' if change else 'd#4'), (52, 56, 54))
        s.tri(i, 'va', 0, 'g#3*4 a# g# '+('e' if change else 'e#')+' f# a#', (52, 56, 54))
        s.tri(i, 'vc', 0, 'e3*4 f# e b#2 c#3 f#' if change else 'e#3*4 f# e# b#2 d#3 f#', (52, 56, 54))
        if change:
            s.line(i, 'cf', 0, 1, "f#2' - c2'", 53)
            s.line(i, 'vc_pizz', 0, 1, 'f#2 - c3', 55)
            s.line(i, 'cb_pizz', 0, 1, 'f#2 - c2', 56)
        else:
            s.line(i, 'b3', 0, 1, "g#2' - d#2'", 55)
            s.line(i, 'vc_pizz', 0, 1, ("g#2' - d#2" if k == 0 else 'g#2 - d#2'), 55)
            s.line(i, 'cb_pizz', 0, 1, 'g#1 - d#2', 55)
    s.six(i+1, 'cl c2', 0, 'e#5 f# fx g# b#', (55, 64), -3)


def _eddies(s, i, lines, v):
    """Triplet parts. A fourfold repeated note, then five moving notes."""
    for part, seq in lines:
        root, rest = seq.split(' ', 1)
        s.tri(i, part, 0, root+'*4 '+rest, v)


def _figure219(s):
    """303.4–304.3. Successive entries riding above the lower triplets."""
    n = s.n
    i = s(303, 4)
    j = i+1
    first = 'bb5! cb6 bb5 a bb a ab g e f g ab c6!'
    middle = 'c#6! d c# b#5 c#6 b#5 b a# fx g# a# b e6!'
    s.six(i, 'fl', 1, first+' db c b5 c6 b5 bb a f# g# a a# '+middle+
          ' f e d# e d# d c# a#5 b c#6 d f#!', (54, 66, 75, 91))
    s.six(i, 'ob o2', 1, first, (54, 64))
    s.six(j+1, 'ob o2', 1, middle, (72, 83))
    # Clarinets in A, here in written pitch. Their octave sign spans
    # the last two beats of 304.3 and the arrival on beat two of 304.4.
    # Editorial reading of four unmarked notes. Both scans print
    # 'd#6 e d# d d# d c b#5 a b b# c6 e' and 'g5 ab g f g f f e ...'.
    # Read the unmarked Cs and the first two Fs sharp with the flute.
    # The third F carries an explicit natural.
    s.six(j, 'cl c2', 1, 'd#6! e d# d d# d c# b#5 a b b# c#6 e!', (62, 71), -3)
    s.six(j+2, 'cl c2', 1, 'g5! ab g f# g f# f e c# d e f a!', (78, 91), 9)
    for m, part, line in [
        (0, 'bc', 'd4 e d bb3 b d4'), (0, 'b1', 'bb3 cb4 bb3 f ab cb4'),
        (0, 'b2', 'f3 ab f d fb ab'),
        (1, 'af', 'eb4 f eb c d f'), (1, 'bc', 'c4 d c ab3 bb d4'),
        (1, 'b1', 'ab3 bb ab eb f bb'), (1, 'b2', 'eb3 f eb c d f'),
        (2, 'af', 'f#4 g f# c# e g'), (2, 'bc', 'c#4 e c# bb3 c4 e'),
        (2, 'b1', 'bb3 c4 bb3 f# g c4'), (2, 'b2', 'f#3 g f# c# e g'),
        (3, 'af', 'g#4 a# g# e e# g#'), (3, 'bc', 'e4 f e b3 d4 f'),
        (3, 'b1', 'b3 d4 b3 g# bb d4'), (3, 'b2', 'g#3 a# g# e f g#')]:
        s.tri(i+m, part, 1, line, (56+7*m, 60+7*m, 62+7*m))
    # At 304.2 the third bassoon joins the contrabassoon in octaves
    # on the last beat, splitting the written bass between them.
    for m, seq in enumerate(["e2' - bb1'", "d2' - ab1'", "c2' - gb1'", "bb1' - e1'"]):
        s.line(i+m, 'cf', 0, 1, seq, 55+6*m)
    n(i+2, 'b3', 2, _E, 'gb3', 69)
    n(i+3, 'b3', 2, _E, 'e3', 76)
    for m, chord in enumerate([('d4', 'f3', 'bb3'), ('eb4', 'ab3', 'c4', 'eb3'),
                              ('gb4', 'bb3', 'db4', 'ab3'), ('ab4', 'cb4', 'fb4', 'ab3')]):
        _short_horns(s, i+m, zip(('h1', 'h2', 'h3', 'h4'), chord), (48+8*m, 62+8*m))
    for m, chord in enumerate([
        [('a#4', 'g#4'), ('e#4', 'e4'), ('d4', 'b3'), ('a#3', 'g#3')],
        [('b#4', 'a#4'), ('g#4', 'e#4'), ('d#4', 'd4'), ('b#3', 'a#3')],
        [('c#5', 'c5'), ('a#4', 'g4'), ('f#4', 'e4'), ('c#4', 'c4')],
        [('e5', 'd5'), ('b4+g#4', 'bb4+f4'), ('e4', 'd4'), ('b3', 'a#3')]]):
        _choir_turn(s, i+m, chord, [55+m*8, 58+m*8])
    for m, chord in enumerate(['bb3+d4+f4+bb4', 'c4+eb4+ab4+c5', 'bb3+db4+gb4+bb4+db5',
                              'g#3+a3+e4+g#4+b4+e5']):
        n(i+m, 'v1_pizz', 1, 1, chord, 56+m*7)
    _eddies(s, i, [('va', 'd4 e d bb3 b d4'), ('va', 'bb3 cb4 bb3 f ab cb4'),
                 ('vc', 'f3 ab f d fb ab')], (55, 60))
    _eddies(s, j, [('v2 vc@-12', 'eb4 f eb c d f'), ('va', 'c4 d c ab3 bb d4'),
                 ('va', 'ab3 bb ab eb f bb')], (58, 65))
    _eddies(s, j+1, [('v2 vc@-12', 'f#4 g f# c# e g'), ('va', 'c#4 e c# a#3 c4 e'),
                   ('va', 'bb3 c4 bb3 f# g c4')], (65, 75))
    _eddies(s, j+2, [('v2 va@-12', 'g#4 a# g# e e# g#'), ('v2', 'e4 f e b3 d4 f'),
                   ('va', 'b3 d4 b3 g# bb d4')], (75, 87))
    n(j+2, 'vc', 0, _E, 'g#3', 76)
    for m, (vc, cb) in enumerate([('e2 - bb2', 'e2 - bb1'), ('d2 - ab2', 'd2 - ab1'),
                                ('c3 - gb2', 'c2 - gb2'), ('bb2 - e2', 'bb1 - e2')]):
        s.line(i+m, 'vc_pizz', 0, 1, vc, (55+7*m, 61+7*m))
        s.line(i+m, 'cb_pizz', 0, 1, cb, (55+7*m, 61+7*m))


def _rise220(s):
    """304.4–305.2. The sixteenths reach the piccolos, the triplets
    climb through the divided strings, and the pizzicato line is left
    to the cellos and basses. The two harps meet in the last measure.
    """
    n = s.n
    i = s(304, 4)
    j = i+1
    # After the single grande flûte at 218–219, the second flautist
    # rejoins on piccolo ('à 2' on the first entry in 304.4).
    tail = 'f#5! g e# f# g! ab f# g g#! a fx g# a! bb g# a a#! b gx a#'
    s.six(i, 'pic pic2 ob@-12 o2@-12', 1,
          'f#5! g f# e# f# e# e d# b#4 c#5 cx d# '+tail, (88, 92, 101), 12)
    s.six(j, 'fl', 1, tail, (91, 101), 12)
    s.six(i, 'eb', 1, 'd#5! e d# cx d# cx c# b#4', (88, 92), 3)
    s.six(j, 'eb', 0, 'a4 a# b b# d#5! e cx d# e! f d# e f! gb e f f#! g e# f# g! ab f# g', (92, 101), 15)
    s.six(j, 'cl c2', 1, 'a5! bb g# a bb! cb6 a5 bb b! c6 a#5 b c6! db b5 c6 c#! d b#5 c#6', (92, 101), -3)
    for m, lines in enumerate([
        [('af', 'a4 b a f# g# b'), ('eh', 'f#4 g# f# d e g#'), ('bc', 'd4 e d a3 b e4'),
         ('b1', 'a3 b a f# g# b'), ('b2', 'f#3 g# f# d e g#')],
        # Bassoon I at 305.1 has a damaged accidental over the lower
        # C sharp. Read A natural and let the previous C natural stand.
        [('af', 'c5 db c g4 bb c#5'), ('eh', 'g#4 bb g# e f# bb'), ('bc', 'e4 f# e c c# f#'),
         ('b1', 'c4 c# c g3 a c4'), ('b2', 'e3 f# e c c# f#')],
        [('af', 'e5 f e c# d e'), ('eh', 'c#5 d c# a4 bb d5'), ('bc', 'a4 bb a e g ab'),
         ('b1', 'e4 f e c# d e'), ('b2', 'a3 bb a e g g#')]]):
        for part, seq in lines:
            s.tri(i+m, part, 1, seq, (85+m*5, 90+m*5))
    for m, (low, high) in enumerate([('ab1', 'd3'), ('gb1', 'c3'), ('eb1', 'bb2')]):
        n(i+m, 'cf', 0, _E, low, 86+5*m)
        # The third bassoon answers only on beat three, a written
        # octave above the contrabassoon.
        n(i+m, 'cf', 2, _E, high, 90+5*m, -24)
        n(i+m, 'b3', 2, _E, high, 90+5*m)
    for m, (horns, trumpets) in enumerate([(('d4', 'f#3', 'a3'), ('a4', 'f#4')),
                                         (('c4', 'e3', 'g3'), ('c5', 'g4', 'e4')),
                                         (('e4', 'a3', 'c#4'), ('e5', 'c#5', 'a4'))]):
        _short_horns(s, i+m, zip(('h1', 'h2', 'h3'), horns), (74+8*m, 85+8*m))
        _short_horns(s, i+m, zip(('t1', 't2', 't3'), trumpets), (65+10*m, 78+10*m))
    n(i, 'ha', 1, 2, 'f#3+a3+d4+f#4+a4+d5+f#5', 89)
    n(j, 'ha', 1, 2, 'g3+c4+e4+g4+c5+e5+g5', 95)
    n(j+1, 'ha hb', 1, 2, 'a3+c#4+e4+a4+c#5+e5+a5', 99)
    _choir_turn(s, i, [('f#5', 'e5'), ('d5+a4', 'b4+g#4'), ('f#4', 'e4'), ('d4', 'b3')], [83, 81])
    _choir_turn(s, j, [('g5', 'f#5'), ('e5+c5', 'c#5+bb4'), ('g4', 'f#4'), ('e4+c4', 'c#4+bb3')], [87, 85])
    _choir_turn(s, j+1, [('a5', 'g5'), ('e5+c#5', 'd5+bb4'), ('a4', 'g4'), ('e4+c#4', 'd4+bb3')], [93, 91])
    _eddies(s, i, [('v1 va@-12', 'a4 b a f# g# b'), ('v2 va@-12', 'f#4 g# f# d e g#'),
                 ('v2', 'd4 e d a3 b e4')], (88, 91))
    _eddies(s, j, [('v1', 'c5 c# c g4 a# c#5'), ('v1 va@-12', 'g4 bb g e f# a#'),
                 ('v2 va@-12', 'e4 f# e c c# f#'), ('v2', 'c4 c# c g3 a# c#4')], (92, 96))
    _eddies(s, j+1, [('v1', 'e5 f e c# d e'), ('v1 va@-12', 'c#5 d c# a4 bb d5'),
                   ('v2 va@-12', 'a4 bb a e g g#'), ('v2', 'e4 f e c# d e')], (96, 102))
    for m, (vc, cb) in enumerate([('ab2 - d2', 'ab1 - d2'), ('gb2 - c2', 'gb1 - c2'),
                                ('eb2 - bb2', 'eb1 - bb1')]):
        s.line(i+m, 'vc_pizz', 0, 1, vc, 87+6*m)
        s.line(i+m, 'cb_pizz', 0, 1, cb, 87+6*m)


def _figure220(s):
    """The last four tutti bars before the subito pp, 305.3–306.2."""
    n = s.n
    for i in range(s(305, 3), s(306, 3)):
        first = i < s(306)
        if first:
            # C-sharp to a tied G-sharp. In the flute the first note
            # lies an octave below the piccolos, the arrival in unison.
            a = 'c#6! g#5!:4 d# e e# f# fx g#'
            v = (104, 108, 97, 104)
            s.six(i, 'pic@12 pic2@12 ob o2 cl c2 af@-12 eh@-12 v1', _S, a, v)
            s.six(i, 'fl', _S, 'c#6! g#6!:4 d# e e# f# fx g#', v)
            s.six(i, 'eb@24 bc b1 b2', _E, 'g#4!:4 d# e e# f# fx g#', (108, 98, 104))
        else:
            # The next two bars substitute a chromatic descent.
            s.six(i, 'pic@12 pic2@12 ob o2 cl c2 af@-12 eh@-12 b1@-12 b2@-12 v1', _E,
                  'c#6! b#5 b a# a g# e# f# fx g#', (103, 94, 103))
            s.six(i, 'fl eb', 1, 'b6 a# a g# e# f# fx g#', (103, 95, 102))
            s.six(i, 'bc', 2, 'e#4 f# fx g#', (99, 104))
        s.line(i, 'b3 cf@-12 tu', 0, 1, "a2!:3/2 -:1/2 e2'", 102)
        s.line(i, 'vc cb@-12', 0, 1, "a2!' - e2!'", 102)
        s.line(i, 'ti', 0, 1, 'a2 - e3', 104)
        for part, root, answer in [('h1', 'f4', 'd4 eb e'), ('h2', 'bb3', 'g3 ab a'),
                                 ('h3', 'db4', 'b3 c4 db'), ('h4', 'f3', 'd3 eb e')]:
            _short_horns(s, i, [(part, root)], (100, 106))
            s.tri(i, part, 2, answer, (97, 106))
        for part, seq in [('t1', 'e#5*4 f# e# d'), ('t2', 'c#5*4 d c# b4'),
                         ('t3', 'a#4*4 b a# g'), ('t4', 'e#4*4 f# e# d')]:
            s.tri(i, part, 0, seq+':3/2', (102, 104, 106, 99))
        for part, seq in [('r1', 'e#4!:3 d'), ('r2', 'c#4!:3 b3'), ('r3', 'a#3!:3 g')]:
            s.eight(i, part, _E, seq, [100, 96])
        n(i, 'dr', 0, 1, _BD, 108)
        for key, dur in [(_TRI, 1), (_CYM, 2), (_SD, _E), (_CAST, _E), (_TAMB, _E)]:
            n(i, 'dr', _E, dur, key, 106)
        s.roll(i, _E, _E, _MIL, (106, 106), _F(1, 8))
        n(i, 'dr', 1, 1, _MIL, 100)
        if first:
            s.six(i, 'gl', _S, 'c#7+c#8! g#6+g#7:4', [101, 106])
        else:
            s.six(i, 'gl', _E, 'c#7+c#8! b#6+b#7 b6+b7:2', (101, 106, 102))
        n(i, 'ha hb', _E, 2, 'f3+bb3+db4+f4+bb4+db5+f5+bb5', 105)
        if first:
            s.eight(i, 'so', _E, 'bb5!:2 a g# g', (103, 95, 85))
            s.eight(i, 'al', _E, 'f5+db5!:2 e+c d#+b4 d5+bb4', (103, 95, 85))
            s.eight(i, 'te', _E, 'bb4+f4!:2 a+e g#+d# g+d', (103, 95, 85))
            s.eight(i, 'ba', _E, 'db4+bb3!:2 c4+a3 b+g# bb+g', (103, 95, 85))
        else:
            for part, seq in [('so', 'bb5!:3 f'), ('al', 'f5+db5!:3 db+bb4'),
                             ('te', 'bb4+f4!:3 f+db'), ('ba', 'db4+bb3!:3 bb+f')]:
                s.eight(i, part, _E, seq, [103, 93])
        s.tri(i, 'v2 va@-12', 0, 'f5+c#5*4 f#+d f+c# d+b4 d#5+b#4 e5+c#5', (106, 101, 105))
        s.tri(i, 'v2', 0, 'bb4*4 b bb g g# a', (106, 101, 105))
        s.tri(i, 'va', 0, 'f3*4 f# f d d# e', (106, 101, 105))


def _hush(s):
    """306.3–307.1. Subito pp over the low A, staggered glissandi
    and the last crescendo to 221. Ties do not retrigger the choir."""
    i = s(306, 3)
    j = i+1
    k = j+1
    n = s.n
    n(i, 'cf tu', 0, 9, 'a1', 50)
    for part, p in [('r1', 'e#4'), ('r2', 'c#4'), ('r3', 'a#3')]:
        n(i, part, 0, 9, p, 51)
    for part, p in [('h1', 'f4'), ('h2', 'bb3'), ('h3', 'db4'), ('h4', 'f3')]:
        s.tri(i, part, 0, p+'*18', (51, 65, 84))
        n(k, part, 0, 3, p, 84)
    for part, p in [('t1', 'e#5'), ('t2', 'c#5'), ('t3', 'a#4')]:
        s.tri(k, part, 0, p+'*9', (63, 99))
    for part, p in [('so', 'bb5'), ('al', 'f5+db5'), ('te', 'bb4+f4'), ('ba', 'db4+bb3')]:
        n(i, part, 1, 8, p, 54)
    fall = 'c#6 b#5 b a# a g# e# e c#'
    s.six(i, 'pic@12 pic2@12 cl c2', 1, fall, (43, 57))
    s.six(j, 'fl ob o2 af@-12 eh@-12', 0, fall+' e e# g# a a# b b# c#6', (54, 69, 89))
    s.six(j, 'bc', 1, 'a4 g# f e c# e f g# a:2', (54, 76))
    s.six(k, 'cl c2', 0, 'a4 a# b b# c#5 e e# g# a a# b b#', (76, 101))
    s.six(k, 'pic@12 pic2@12 eb', 1, 'c#5 e e# g# a a# b b#', (87, 102))
    s.six(k, 'fl eh@-12', 1+_S, 'e6 e# g# a', (85, 96))
    s.six(k, 'ob o2', 2, 'a5 a# b b#', (89, 101))
    # The harp changes direction on the last beat of p. 306. Each
    # octave has two strings tuned in unison, C-sharp and D-flat.
    up = [p+a for p in range(33, 94, 12) for a in (0, 1, 4, 4, 7, 8, 11) if p+a <= 97]
    _slide(s, i, 'ha hb', 1, 4, 97, 33, (53, 74), 0, up[-2:0:-1])
    _slide(s, j, 'ha hb', 2, 4, 33, 97, (74, 104), 1, up[:-2])
    n(i, 'vc_pizz cb_pizz@-12', 0, 1, 'a2', 46)
    _slide(s, i, 'v1 v2', 1, 2, 93, 69, (43, 54))
    _slide(s, j, 'vc cb@-24', 0, 2, 81, 57, (55, 74), 0)
    _slide(s, j, 'vc cb@-24', 2, 2, 57, 81, (74, 91))
    _slide(s, k, 'v1 v2', 1, 2, 70, 93, (86, 104), _S)
    # Two slashes on a quarter give four sixteenths. The half-notes
    # continue with the same measured tremolo.
    for m, part, t, p, count, level in [
        (i, 'vc', 1, 'e#3', 20, 42), (i, 'va', 2, 'a#3', 16, 45),
        (j, 'va', 0, 'c#4', 12, 55), (j, 'v2', 1, 'e#4', 8, 65), (j, 'v1', 2, 'a#4', 4, 74)]:
        s.six(m, part+'_trem', t, p+'*'+str(count), (level, 81))
    for part, seq in [('v1', 'c#5*4 e#*4 a#*4'), ('v2', 'a#4*4 c#5*4 e#*4'),
                     ('va', 'e#4*4 a#*4 c#5*4'), ('va', 'c#4*4 e#*4 a#*4'),
                     ('vc', 'e#3*4 a#*4 c#4*4')]:
        s.six(k, part+'_trem', 0, seq, (81, 102))


# Printed 307–308. Figure 221 in 2/4 and the final double bar.
def _closing_choir(s, i, d):
    # Appoggiaturas to the E in both inner voices. In the first bar
    # these F naturals continue the preceding chord.
    if i != s(307, 2):
        _before(s, i, 0, 'al te@-12', 'f5', 99)
    for part, p in [('so', 'a5'), ('al', 'e5+c#5'), ('te', 'a4+e4'), ('ba', 'c#4+a3')]:
        s.n(i, part, 0, d, p, 107)


def _closing_triplets(s, i):
    for part, seq in [
            ('pic@12 ob eb af@-12 eh@-12 t1@-12 bc@-24 h3@-24 t4@-24', 'c#6 d d#'),
            ('pic2@12 o2 cl t2@-12 b1@-24 h2@-24', 'a5 a# b'),
            ('fl c2@-12 h1@-24 t3@-24 b2@-36 h4@-36', 'e6 e# f#')]:
        s.tri(i, part, 0, seq, [107, 103, 101])
    s.tri(i, 'gl', 0, 'a7+c#8 a#7+d8 b7+d#8', [103, 98, 99])
    s.tri(i, 'dr', 0, 'c4*3 c4:3', 104, _SD-60)
    s.n(i, 'dr', 0, 1, _BD, 109)
    s.n(i, 'ha', 1, 1, 'e3+a3+c#4+e4+c#6+e6+a6+c#7', 105)
    s.n(i, 'hb', 1, 1, 'c#3+e3+a3+c#4+a4+c#5+e5+a5', 105)
    s.n(i, 'cb_pizz', 0, 1, 'a1', 108)


def _figure221(s):
    """Four 2/4 measures on p. 307. The upper voices turn to G
    natural on the last eighth, including the top of the glock chord."""
    n = s.n
    for i in range(s(307, 2), s(308)):
        _closing_triplets(s, i)
        _closing_choir(s, i, 1)
        for part, seq in [
                ('pic@12 eb v1 bc@-24', 'e6 g'),
                ('h1 h4@-12', 'a4 g'),
                ('pic2@12 cl v1 t2@-12 r2@-24 b1@-24 vc@-24', 'c#6 d#'),
                ('fl v2@-12 c2@-12 t3@-24 r3@-36 b2@-36 vc@-36', 'a6 b'),
                ('af eh v2 t1 h3@-12 t4@-12', 'e5 f'),
                ('ob', 'e6 d#'), ('o2', 'c#6 b5'), ('h2', 'c#4 b3'),
                ('r1', 'e4 g'), ('va', 'a4+c#5 b4+d#5'), ('va', 'e4 g4+g3'),
                ('cb', 'e2 e1'), ('cb', 'e1 e2'), ('gl', 'c#8+e8 d#8+f8+g8')]:
            s.eight(i, part, 1, seq+"'", [108, 106])
        n(i, 'vc', 1, _E, 'e3', 104)
        for part, p in [('r1', 'c#4'), ('r2', 'a3'), ('r3', 'e3')]:
            n(i, part, 0, _E, p, 109)
        s.line(i, 'b3 cf@-12 tu', 0, 1, 'a2! e2!', 101)
        s.line(i, 'ti', 0, 1, 'a2 e3', 106)
        n(i, 'dr', 0, 1, _TRI, 105)
        n(i, 'dr', 1+_E, _E, _TRI, 104)
        n(i, 'dr', 1, 1, _CYM, 105)
        _ruff(s, i, 1+_E, 3, 109)
        for key in (_CAST, _TAMB):
            s.roll(i, 0, 1, key, (101, 104))
            n(i, 'dr', 1, _E, key, 105)
        n(i, 'dr', 1+_E, _E, _TAMB, 111)
    i = s(307, 2)
    # The upper violins have just reached A6 via the two glissandi.
    n(i, 'v1', 0, _S, 'c#6', 105)
    n(i, 'v2', 0, _S, 'a5', 105)
    n(i, 'va', 0, _S, 'c#5+e5', 105)
    # Both cello divisions play E and C sharp. The upper staff adds
    # low A and holds the quarter, the lower releases on the eighth.
    n(i, 'vc_pizz', 0, 1, 'a2+e3+c#4', 109)
    _double_bar(s)


def _double_bar(s):
    """Printed 308. The second beat of bar 1 already starts the
    sixteenth-note alternation. Continue thirteen quarters to the cut."""
    n = s.n
    i = s(308)
    z = s(308, 8)
    _closing_triplets(s, i)
    _closing_choir(s, i, 14+_E)
    # The viola has three moving notes here, A/E above C sharp.
    for part, seq in [('v1', 'c#6 d d#'), ('v1 va@-12 vc@-24', 'a5 a# b'),
                     ('v2 va@-12 vc@-24', 'e5 f f#'), ('v2 va@-12', 'c#5 d d#')]:
        s.tri(i, part, 0, seq, [108, 105, 104])
    # Each row alternates two sonorities, resolving to its first
    # column in the final bar. Adjacent octaves belong to different desks.
    for parts, a, b in [
            ('pic@12 fl v1 eb af@-12 eh@-12 h1@-24 bc@-24 t1@-12 t4@-24 h4@-36',
             'e6', 'f6'),
            ('pic2@12', 'c#6', 'b5'),
            ('ob cl v1 h3@-24 t2@-12 b1@-24 vc@-24', 'c#6', 'd#6'),
            ('o2 c2 v2 b2@-24 h2@-24 t3@-12 vc@-24', 'a5', 'b5'),
            ('v2 va@-12 cb@-24', 'e5', 'f5'),
            ('va', 'a4+c#5', 'b4+d#5'),
            ('gl', 'a7+c#8+e8', 'b7+f8')]:
        s.six(i, parts, 1, ' '.join([a, b]*26), (104, 99, 105, 108))
        n(z, parts, 0, _E, a, 114)
    # Tied wind bass and brass, the two string-bass divisions, timpani.
    n(i, 'b3 cf@-12 tu', 0, 14, 'a2', 109)
    for part, p, q in [('r1', 'c#4', 'e4'), ('r2', 'a3', 'c#4'), ('r3', 'e3', 'a3')]:
        n(i, part, 0, _E, p, 104)
        n(i, part, 1, 13, q, 108)
        n(z, part, 0, _E, q, 115)
    n(z, 'b3 cf@-12 tu cb@-12 ti', 0, _E, 'a2', 115)
    s.six(i, 'ti', 0, 'a2*56', (103, 99, 111))
    s.six(i, 'cb', 1, 'a2*52', (109, 98, 108))
    # Triangle, castanets and timpani start on beat 1, then cymbals,
    # military drum and tambourine. The caisse claire stops after bar 1.
    for key in (_TRI, _CAST):
        s.roll(i, 0, 14, key, (103, 96, 107))
    s.roll(i, 0, 1, _TAMB, (100, 102))
    for key in (_CYM, _MIL, _TAMB):
        s.roll(i, 1, 13, key, (108, 94, 107))
    for key in (_TRI, _CYM, _BD, _MIL, _SD, _CAST, _TAMB):
        n(z, 'dr', 0, _E, key, 115)


def build():
    """Return new, independent bars for the renderer in performance order."""
    s = _Score()
    _lead(s)
    _first_dance(s)
    _bridge(s)
    _figure202(s)
    _figure203(s)
    _figure204(s)
    _figure205(s)
    _figure206(s)
    _figure207(s)
    _figure208(s)
    _figure209(s)
    _cataract(s)
    _crest(s)
    _figure210(s)
    _figure211(s)
    _figure212(s)
    _first_chorus(s)
    _figure213(s)
    _figure214(s)
    _figure215(s)
    _approach216(s)
    _figure216(s)
    _climb216(s)
    _answer216(s)
    _figure217(s)
    _imitate217(s)
    _climb217(s)
    _answer217(s)
    _figure218(s)
    _echo218(s)
    _figure219(s)
    _rise220(s)
    _figure220(s)
    _hush(s)
    _figure221(s)
    for bar in s.bars:
        bar['notes'].sort(key=lambda event: event[1])
    return s.bars

