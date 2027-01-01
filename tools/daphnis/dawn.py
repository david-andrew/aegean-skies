"""Ravel, Daphnis et Chloé. The remainder of Lever du jour, Durand 1913, D. & F. 9127.

The first nineteen measures (155–157) are in the existing concert-pitch MIDI.
All page numbers here refer to the printed folios of the full ballet.
"""
from .bars import Q, Score, pitch, gradient


def _figures(scale, starts):
    # Four divided string lines. The starting degrees of the *inner* two
    # change independently as the five-note collections turn under the tune.
    steps = [pitch(n) for n in scale.split()]
    assert len(steps) == 5
    def degree(i):
        return steps[i % 5] - 12 * (i // 5)
    return [tuple(degree(j + k) for k in starts)
            for j in (0, 2, 1, 3, 2, 4, 3, 5, 4, 3, 2, 1)]


_D = _figures('B5 A5 F#5 E5 D5', (0, 4, 2, 5))
_C = _figures('B5 A5 G5 E5 C5', (0, 3, 2, 5))
_Em = _figures('B5 G5 F#5 E5 D5', (0, 3, 1, 5))
_Fm = _figures('B5 A5 F#5 E5 C#5', (0, 4, 2, 5))
# The lower note of the first dyad remains D, then falls to C sharp.
_Fm[0] = _D[0]
_Gm = _figures('B5 A#5 G#5 F#5 D#5', (0, 4, 2, 5))
_C7 = _figures('B5 G#5 E#5 D#5 C#5', (0, 3, 1, 5))
_B = _figures('B5 G#5 F#5 D#5 C#5', (0, 3, 2, 5))
_A = _figures('B5 A5 F#5 D#5 C#5', (0, 3, 2, 5))
_Am = _figures('C6 A5 G5 E5 D5', (0, 3, 2, 5))
_E7 = _figures('C#6 B5 G5 E5 D#5', (0, 3, 2, 5))


def _wave(bar, desk, pattern, v=46, at=0, count=None):
    for i in range(count if count is not None else int(bar.size - at)):
        level = v[i] if isinstance(v, list) else v
        bar.run(desk, pattern, at + i, 1,
                [level + k for k in (1, 0, 1, 2, 3, 4, 4, 3, 2, 1, 0, -1)])


def _release(bar, desk, notes, v):
    bar.hold(desk, notes, v, Q(1, 5))


def _clar_viola(b, line, rhythm, v, *, at=0, shift=0):
    b.line('clarinet1', line, rhythm, v, at, shift=shift)
    b.line('viola', line, rhythm, v, at, shift=shift)


def _first_light(s):
    # p.193. Release of 157 on the downbeat. The filigree passes from
    # firsts to seconds while clarinet and violas take up the theme.
    b = s.bar(193, 158, direction='pp expressif')
    b.hold('alto_flute', 'B4', 40, Q(1, 8))
    b.hold('bass_clarinet', 'D2', 41, .5)
    b.hold('horn1 horn2 horn3 horn4', 'F#4/A3/D4/F#3', 40, .5)
    b.hold('harp1', 'B5', 48, .5)
    _release(b, 'violin1', 'B5/D5/F#5/B4', 42)
    _wave(b, 'violin2', _D, 40)
    _clar_viola(b, 'B3 F#3 E3 A3', 'qqee', [48, 51, 45, 50])
    b.hold('cello', 'F#3', 44, 5)
    b.line('contrabass', 'A2 B2', 'hq', 44)
    b.hold('contrabass', 'D2', 42, 18)

    b = s.bar(194)
    _wave(b, 'violin2', _D, 40)
    _clar_viola(b, 'B3 F#3 A3 C#4', 'deee', (52, 55))
    b.hold('cello', 'E3', 42, 1, 2)
    b.line('contrabass', 'A2 B2', (1, 3), 45)

    b = s.bar(194)
    _wave(b, 'violin2', _D, [40, 40, 43])
    _clar_viola(b, 'A3 B3 D4 E4', 'qqee', [51, 48, 52, 57])
    b.hold('bass_clarinet', 'F#3', 44, .5, 2.5)
    b.line('cello', 'F#3 F#3 F#3', 'hee', (44, 50))
    b.line('contrabass', 'A2 B2', 1, (45, 48), 1)

    b = s.bar(195)
    _wave(b, 'violin2', _D, 44)
    _clar_viola(b, 'E4 F#4 D4 C#4', 'deee', (57, 52))
    b.line('bass_clarinet', 'C#4 B3 F#3', 'qde', [53, 57, 51])
    b.hold('bassoon1 bassoon2', 'F#4/F#3', 51, 9)
    b.hold('contrabassoon', 'D2', 48, 9)
    b.line('cello', 'C#4 B3 F#3', 'qde', (55, 49))
    b.hold('contrabass', 'A2', 47)

    b = s.bar(195)
    _wave(b, 'violin2', _D, 45)
    _clar_viola(b, 'F#3 C#4 B3', 'dqe', [49, 55, 52])
    b.line('bass_clarinet', 'C#3 B2 A2', 1, 52)
    b.line('cello', 'C#3 B2 A2', 1, 51)
    b.hold('contrabass', 'F#3', 46, 6)

    b = s.bar(196)
    _wave(b, 'violin2', _D, [44, 42, 40])
    _clar_viola(b, 'C#4 F#3 E3 F#3 B3', 'eqeee', (54, 46))
    b.line('bass_clarinet', 'G#2 A2 B2', 1, (52, 43))
    b.line('cello', 'G#2 A2 B2', 1, (52, 42))

    # At 159 the little onstage flute is a separate player. The tightly
    # beamed turns are spread over the space to the next principal note.
    b = s.bar(196, 159, meter='4/4', direction='Piccolo on stage')
    _release(b, 'violin2', 'B5/D5/F#5/B4', 39)
    _wave(b, 'violin1', _C, 41)
    _clar_viola(b, 'A3', [2.5], 44)
    b.hold('bass_clarinet', 'B2', 43, 7)
    b.hold('bassoon1 bassoon2 contrabassoon', 'E4/E3/A1', 43, .5)
    b.hold('horn1 horn2 horn3 horn4', 'E4/A3/C4/E3', 43, 5.5)
    b.hold('tuba', 'A1', 42, 7)
    b.hold('cello', 'C4/E3', 46, 2.5)
    b.hold('contrabass', 'A2/A1', 44, 7)
    b.run('piccolo', 'A5 B5 C6 D6 E6 F#6 G6 A6 B6', .5, .5, (64, 77))
    b.hold('piccolo', 'A6', 79, Q(7, 4) + Q(1, 16), 1)
    b.run('piccolo', 'A6 B6 A6 G6', Q(45, 16), Q(3, 16), (74, 68))
    b.hold('piccolo', 'F#6', 70, Q(5, 8), 3)
    b.run('piccolo', 'G6 F#6 E6 D6 C6 B5', Q(29, 8), Q(3, 8), (70, 57))

    b = s.bar(197, meter='3/4')
    _wave(b, 'violin1', _C, 44)
    b.run('piccolo', 'A5 B5 C6 D6 E6 F#6 G6 F#6', 0, .75, (60, 68))
    b.hold('piccolo', 'E6', 62, .25, .75)
    b.line('clarinet1 clarinet2', 'E4/E3 F#4/F#3', 1, (53, 57), 1)
    b.line('viola', 'E4/E3 F#4/F#3', 1, (54, 57), 1)
    b.hold('bassoon1 bassoon2', 'C4/A3', 53, 2, 1)
    b.hold('cello', 'C4/A3', 54, 2, 1)

    b = s.bar(197)
    _release(b, 'violin1', 'B5/E5/G5/B4', 45)
    _wave(b, 'violin2', _Em, 47)
    b.hold('bass_clarinet', 'B2', 45, .5)
    b.hold('tuba', 'E2', 43, .5)
    line = 'F#4/F#3 G4/G3 F#4/F#3 E4/E3 D4/D3'
    b.line('clarinet1 clarinet2', line, 'qeeee', (57, 53))
    b.line('viola', line, 'qeeee', (57, 53))
    b.line('bassoon1 bassoon2', 'D4/B3 B3/G3', 'hq', 54)
    b.hold('bassoon3 contrabassoon', 'E3/B1', 50)
    b.line('cello', 'D4/B3 B3/G3', 'hq', 54)
    b.hold('contrabass', 'B2/E2', 51)

    b = s.bar(198)
    _release(b, 'violin2', 'B5/F#5/D5/B4', 48)
    _wave(b, 'violin1', _Fm, [46, 47, 50])
    b.line('clarinet1 clarinet2', 'F#4/F#3 C#4/C#3', 1, 55)
    b.line('clarinet1', 'B3 C#4', .5, (53, 60), 2)
    b.line('bass_clarinet', 'B2 C#3', .5, (55, 64), 2)
    b.line('bassoon1 bassoon2', 'C#4/A3 A3/F#3', 'qh', 55)
    b.hold('bassoon3 contrabassoon', 'B2/B1', 51)
    b.line('viola', 'F#4/F#3 C#4/C#3 B3 C#4', 'qqee', [57, 53, 54, 60])
    b.line('cello', 'C#4 F#3 B2 C#3', 'qqee', [55, 53, 55, 59])
    b.line('cello', 'A3 F#3/A3', 'hq', (53, 58))
    b.hold('contrabass', 'B2/B1', 50)

    b = s.bar(198)
    _release(b, 'violin1', 'B5/E5/G5/B4', 48)
    _wave(b, 'violin2', _Em, [51, 54, 59])
    line = 'D4/D3 F#4/F#3 C#4/C#3 D4/D3 E4/E3'
    b.line('clarinet1 clarinet2', line, 'eeqee', (60, 72))
    b.line('viola', line, 'eeqee', (60, 72))
    b.hold('bass_clarinet', 'D3', 64, .5)
    b.hold('bassoon1 bassoon2 bassoon3 contrabassoon', 'B3/G3/E3/B1', 60)
    b.hold('cello', 'B3/G3', 58)
    b.hold('contrabass', 'B2/E2', 54)


def _second_shepherd(s):
    # A separate small clarinet in E flat, off in the distance. Written C6
    # sounds E flat 6. The nine little notes are fitted to the second beat.
    b = s.bar(199, 160, direction='Petite clarinette on stage')
    _release(b, 'violin2', 'B5/D#5/G#5/B4', 65)
    _wave(b, 'violin1', _Gm, 61)
    b.hold('flute1 flute2', 'D#5/B4', 75, 3.5)
    b.hold('clarinet1 clarinet2', 'B4/B3', 74)
    b.line('bass_clarinet', 'D#3 E#3 F#3', 1, (72, 76))
    b.hold('bassoon1 bassoon2', 'D#4/B3', 70, .5)
    b.hold('bassoon3 contrabassoon', 'G#2/G#1', 68)
    b.hold('horn1 horn2 horn3 horn4', 'D#4/G#3/B3/D#3', 70)
    b.hold('clarinet_eb', 'Eb6', 77, .5, .5)
    b.run('clarinet_eb', 'Eb6 Db6 Eb6 Gb6 Eb6 Db6 Ab5 B5 Eb6', 1, 1, (74, 78))
    b.hold('clarinet_eb', 'Eb6', 78, 1, 2)
    b.hold('viola', 'B4/B3', 77)
    b.line('cello', 'D#3 E#3 F#3', 1, 74)
    b.hold('cello', 'D#4', 71)
    b.hold('contrabass', 'G#2/G#1', 67)

    b = s.bar(199)
    _release(b, 'violin1', 'B5/D#5/G#5/B4', 63)
    _wave(b, 'violin2', _C7, 59)
    b.line('alto_flute', 'G3 G#3 A3', 1, 75)
    b.line('clarinet1 clarinet2', 'B4/B3 C#5/C#4 D#4/D#3 E#4/E#3', 'eede', (74, 68))
    b.hold('bass_clarinet', 'G3', 72, .5)
    b.hold('bassoon1 bassoon2', 'E#4/B3', 71)
    b.hold('bassoon3', 'E#3', 69, .5)
    b.hold('contrabassoon', 'E#1', 66)
    b.hold('horn1 horn3', 'D#4/B3', 68, .5)
    b.run('clarinet_eb', 'Eb6 F6 Eb6', 0, .5, 74)
    b.hold('clarinet_eb', 'Eb6', 73, .5, .5)
    b.run('clarinet_eb', 'Eb6 Gb6 Eb6', 1, 1, (72, 62))
    b.hold('clarinet_eb', 'Eb6', 58, 1.5, 2)
    b.line('viola', 'B4/B3 C#5/C#4 D#4/D#3 E#4/E#3', 'eede', (74, 68))
    b.line('cello', 'G3 G#3 A3', 1, 72)
    b.hold('cello', 'E#4', 70)
    b.hold('contrabass', 'E#2', 66)

    # p.200. The middle pitches move by semitones on three different
    # staves. Keep the double sharps, particularly the two Fs in the alto flute.
    b = s.bar(200)
    _release(b, 'violin2', 'B5/D#5/G#5/B4', 60)
    _wave(b, 'violin1', _B, 58)
    b.hold('flute1', 'E4', 69)
    b.line('alto_flute', 'B3 C#4 Cx4', 1, 70)
    b.hold('clarinet1 clarinet2', 'B4/B3', 67)
    b.line('bass_clarinet', 'B2 C#3 D3', 1, 69)
    b.hold('bassoon1 bassoon2 bassoon3', 'F#4/F#3/D#2', 63)
    b.hold('viola', 'B4/B3', 68)
    b.line('cello', 'B3/B2 C#4/C#3 Cx4/Cx3', 1, 70)
    b.hold('contrabass', 'D#2', 63)

    b = s.bar(200)
    _release(b, 'violin1', 'B5/D#5/G#5/B4', 57)
    _wave(b, 'violin2', _C7, 56)
    b.line('flute1', 'G4 A4 G4', 'qde', (68, 63))
    b.line('alto_flute', 'D#4 E4 E#4', 1, 69)
    line = 'B4/B3 C#5/C#4 A4/A3 G#4/G#3'
    b.line('clarinet1 clarinet2', line, 'eede', (66, 62))
    b.line('bass_clarinet', 'D#3 E3 E#3', 1, 67)
    b.line('bassoon1 bassoon2', 'G#4/B3 A4/C#4 G#4/B3', 'qde', (68, 61))
    b.hold('bassoon3', 'C#2', 62)
    b.line('viola', line, 'eede', (70, 63))
    b.line('cello', 'D#4/D#3 E4/E3 E#4/E#3', 1, 67)
    b.hold('contrabass', 'C#2', 62)

    b = s.bar(201)
    _release(b, 'violin2', 'B5/D#5/F#5/B4', 55)
    _wave(b, 'violin1', _A, 51, count=2)
    _wave(b, 'violin1', _C, 50, 2)
    b.line('flute1 flute2', 'C#4 D#4 E4 F#4', 'deee', (61, 67))
    b.line('alto_flute', 'F#4 G#4 A4', 1, 62)
    line = 'C#4/C#3 D#4/D#3 E4/E3 F#4/F#3'
    b.line('clarinet1 clarinet2', line, 'deee', (60, 64))
    b.line('bass_clarinet', 'F#3 G#3 A3', 1, 60)
    b.line('bassoon1 bassoon2', 'C#4/A3 E4/C4', 'hq', 60)
    b.line('bassoon3 contrabassoon', 'B2/B1 A2/A1', 'hq', 58)
    b.line('viola', line, 'deee', (59, 66))
    b.line('cello', 'F#4/F#3 G#4/G#3 A4/A3', 1, 61)
    b.line('contrabass', 'B2/B1 A2/A1', 'hq', 58)

    b = s.bar(201)
    _release(b, 'violin1', 'B5/E5/G5/B4', 51)
    _wave(b, 'violin2', _Am, [50, 57], count=2)
    _wave(b, 'violin2', _E7, 60, 2)
    rising = 'G4 A4 A#4 B#4 D#5 C#5'
    for desk in ('flute1 flute2', 'oboe1', 'english_horn'):
        b.line(desk, rising, .5, [55, 59, 64, 69, 73, 68], shift=-12 if desk == 'english_horn' else 0)
    b.line('alto_flute', 'A#4 B4', 'hq', (63, 69))
    b.line('clarinet1 clarinet2', 'G4/G3 G4/E4', 'hq', 63)
    b.line('bass_clarinet', 'A#3 B3', 'hq', 64)
    b.line('bassoon1 bassoon2', 'F#4/A#3 F#4/B3', 'hq', 60)
    b.line('bassoon3 contrabassoon', 'F#2/F#1 E3/E2', 'hq', 61)
    b.hold('horn1 horn3 horn4', 'G4/E4/G3', 55, 3.5)
    b.line('horn2', 'Bb3 B3', 'hq', 57)
    b.line('viola', rising, .5, (58, 73))
    b.line('viola', rising, .5, (58, 73), shift=-12)
    b.line('cello', 'A#4/A#3 B4/B3', 'hq', 66)
    b.line('contrabass', 'F#2/F#1 E2', 'hq', 60)

    b = s.bar(202)
    leading = _figures('C#6 A#5 Fx5 E#5 D#5', (0, 3, 2, 5))
    turn = _figures('D#6 C#6 A#5 Fx5 E#5', (0, 3, 2, 5))
    _wave(b, 'violin2', leading, [63, 67], count=2)
    _wave(b, 'violin2', turn, 59, 2)
    scale = 'C#5 D#5 E#5 Fx5 Gx5 A#5'
    for desk in ('flute1', 'oboe1', 'oboe2', 'violin1'):
        b.line(desk, scale, .5, [65, 68, 74, 79, 72, 65], shift=-12 if desk == 'oboe2' else 0)
    b.line('violin1', scale, .5, [65, 68, 74, 79, 72, 65], shift=-12)
    b.line('flute2', 'E#4 G4', 'qh', (67, 72))
    b.line('alto_flute', 'C#5 D#5 E5 E#5', 'qqee', [64, 74, 70, 63])
    b.line('english_horn', 'A#4 C#5', 'qh', 68)
    b.line('clarinet1 clarinet2', 'A4/E4 C#5/F#4', 'qh', 70)
    b.line('bass_clarinet', 'C#4 D#4 E4 E#4', 'qqee', [67, 74, 70, 64])
    b.line('bassoon1 bassoon2', 'A#3/E#3 D4/Fx3', 'qh', 69)
    b.hold('bassoon3 contrabassoon', 'D#3/D#2', 66)
    b.hold('horn2', 'Bb3', 64, .5)
    b.line('viola', 'C#5/C#4 D#5/D#4 E5/E4 E#5/E#4', 'qqee', [66, 75, 69, 61])
    b.line('cello', 'A#3/E#3 D4/G3', 'qh', 67)
    b.hold('contrabass', 'D#3/D#2', 63)



# The same twelve-note curves, now hocketed between pairs of winds.
# Each row is a full downward turn and return, repeated on each beat.
_OVER_D = _figures('E6 D6 B5 A5 F#5', (0, 2, 4, 5))
_OVER_C = _figures('E6 D6 C6 A5 G5', (0, 2, 4, 5))
_OVER_B = _figures('E6 D6 B5 A5 G5', (0, 2, 4, 5))


def _wood(b, pattern, desks, v, at=0, count=None):
    for j, name in enumerate(desks):
        if name:
            _wave(b, name, [(x[j],) for x in pattern], v, at, count)


def _harp(b, desk, span, v, at=0, count=None):
    # All seven pedals enter the glissando. Preserve the neighbouring
    # enharmonic strings that sound in unison on this pedal setting.
    down = [pitch(p) for p in span.split()]
    down += [p - 12 for p in down] + [down[0] - 24]
    for i in range(count if count is not None else int(b.size - at)):
        level = v[i] if isinstance(v, list) else v
        b.run(desk, down[:-1], at + i, .5, (level, level - 7))
        b.run(desk, down[:0:-1], at + i + .5, .5, (level - 7, level))


_GL_D = 'E6 D6 Cb6 B5 A5 Gb5 F#5'
_GL_C = 'E6 D6 C6 B#5 A5 G5 Fb5'
_GL_B = 'E6 D6 Cb6 B5 A5 G5 Fb5'
_FIRST = ('flute1', 'oboe1', 'clarinet1', 'english_horn')
_SECOND = ('flute2', 'clarinet_eb', 'clarinet2', 'oboe2')


def _change(b, desks, v, notes='E6 B5 F#5 E5'):
    for name, p in zip(desks, notes.split()):
        if name:
            b.hold(name, p, v, Q(21, 100))


def _violins(b, tune, rhythm, v, at=0):
    # Two divided sections in unison, one line in each of two octaves.
    # The performance folds these exact unisons after all ties close.
    for shift in (0, -12):
        b.line('violin1 violin2', tune, rhythm, v, at, shift=shift)


def _dawn_choir(s):
    b = s.bar(202, 161, direction='Chorus behind the scene')
    _wood(b, _OVER_D, _FIRST, 46)
    _harp(b, 'harp1', _GL_D, 52)
    b.hold('flute2 oboe2 clarinet2 bass_clarinet', 'G4/B4/G4/E4', 54, .5)
    b.hold('bassoon1 bassoon2', 'D4/F#3', 56, .5)
    b.hold('alto_flute', 'F#5', 60, 5)
    b.hold('bassoon3', 'D3', 51, 6)
    b.line('contrabassoon', 'A1 B1', 'hq', (51, 55))
    b.hold('horn1', 'F#4', 54, 6)
    b.line('horn2', 'A3 B3', 'hq', (52, 56))
    b.hold('horn3 horn4', 'D4/F#3', 52, 6)
    b.line('alto tenor bass', 'E4/B3/F#3 D4/A3/E3 E4/B3/F#3', (1.5, .5, 1.5), [53, 50, 55])
    _violins(b, 'B5 F#5 E5 A5', 'qqee', [60, 57, 59, 65])
    b.hold('viola', 'F#5/F#4', 54, 5)
    b.hold('cello', 'F#3', 55, 5)
    b.line('cello', 'A3 B3', 'hq', 51)
    b.line('contrabass', 'A2 B2', 'hq', 50)
    b.hold('contrabass', 'D2', 52, 18)

    b = s.bar(203)
    _wood(b, _OVER_D, _FIRST, 49)
    _harp(b, 'harp1', _GL_D, 54)
    b.hold('alto_flute', 'E5', 57, 1, 2)
    b.line('contrabassoon', 'A1 B1', (1, 3), 53)
    b.line('horn2', 'A3 B3', (1, 3), 56)
    b.line('alto tenor bass', 'D4/A3/E3 E4/B3/F#3', 'eh', [53, 57], .5)
    _violins(b, 'B5 F#5 A5 C#6', 'deee', (61, 68))
    b.hold('viola', 'E5/E4', 57, 1, 2)
    b.hold('cello', 'E3', 56, 1, 2)
    b.line('cello', 'A3 B3', (1, 3), 54)
    b.line('contrabass', 'A2 B2', (1, 3), 54)

    b = s.bar(203)
    _change(b, _FIRST, 54)
    _wood(b, _OVER_D, _SECOND, 53)
    _harp(b, 'harp1', _GL_D, 55)
    b.line('alto_flute', 'F#5 F#4', (2.5, .5), (62, 58))
    b.hold('bassoon1', 'F#3', 54, .5, 2.5)
    b.hold('bassoon3', 'D3', 55, 9)
    b.line('contrabassoon', 'A1 B1', 1, 55, 1)
    b.hold('horn1 horn3 horn4', 'F#4/D4/F#3', 56, 9.5)
    b.line('horn2', 'A3 B3', 1, 56, 1)
    b.line('alto tenor bass', 'E4/B3/F#3 D4/A3/E3 E4/B3/F#3', 'deq', [59, 56, 62])
    _violins(b, 'A5 B5 D6 E6', 'qqee', [64, 61, 67, 70])
    b.line('viola', 'F#5/F#4 F#5/F#4 F#5/F#4', 'hee', (59, 62))
    b.line('cello', 'F#3 F#3 F#3', 'hee', (58, 61))
    b.line('cello', 'A3 B3', 1, 57, 1)
    b.line('contrabass', 'A2 B2', 1, 57, 1)

    b = s.bar(204)
    _wood(b, _OVER_D, _SECOND, 55)
    _harp(b, 'harp1', _GL_D, 57)
    b.line('alto_flute', 'C#5 B4 F#4', 'qde', (68, 59))
    b.line('bassoon1', 'C#4 B3 F#3', (1, 1.5, 1), (65, 55))
    b.hold('contrabassoon', 'A1', 56, 9.5)
    b.hold('horn2', 'A3', 56, 9.5)
    b.line('alto tenor', 'E4/C#4 F#4/B3', 'qh', (57, 48))
    b.hold('bass', 'F#3', 53)
    _violins(b, 'E6 F#6 D6 C#6', 'deee', (70, 63))
    b.line('viola', 'C#6/C#5 B5/B4 F#5/F#4', 'qde', (67, 57))
    b.line('cello', 'C#4 B3 F#3', 'qde', (68, 59))
    b.hold('cello', 'F#4', 54, 6)
    b.hold('contrabass', 'A2', 54, 6)

    b = s.bar(204)
    _change(b, _SECOND, 52)
    _wood(b, _OVER_D, _FIRST, 52)
    _harp(b, 'harp1', _GL_D, 57)
    b.line('alto_flute', 'C#4 B3 A3', 1, 59)
    _violins(b, 'F#5 C#6 B5', 'dqe', [60, 67, 63])
    b.line('viola', 'C#5 B4 A4', 1, 63)
    b.line('cello', 'C#4 B3 A3', 1, 62)

    b = s.bar(205)
    _wood(b, _OVER_D, _FIRST, [53, 50, 49])
    _harp(b, 'harp1', _GL_D, [56, 53, 51])
    b.line('alto_flute', 'G#3 A3 B3', 1, (62, 55))
    _violins(b, 'C#6 F#5 E5 F#5 B5', 'eqeee', [68, 62, 59, 62, 64])
    b.line('viola', 'G#4 A4 B4', 1, (65, 61))
    b.line('cello', 'G#3 A3 B3', 1, (63, 57))

    b = s.bar(205, 162, meter='4/4', direction='Chorus closer')
    _change(b, _FIRST, 51, 'E6 C6 G5 E5')
    _wood(b, _OVER_C, _SECOND, 53)
    b.hold('harp1', 'E6', 54, .5)
    _harp(b, 'harp2', _GL_C, 57)
    b.hold('alto_flute', 'A3', 53, .5)
    b.hold('bassoon3', 'C3', 56, .5)
    b.hold('trombone1 trombone2 trombone3 tuba', 'E4/C4/G3/C2', 54, 7)
    b.line('soprano alto tenor', 'A4/E4/C4 G4/E4/A3 A4/E4/C4 G4/D4/A3', 'dede', [70, 76, 79, 75])
    for part, notes in [('violin1', 'A5/C5'), ('violin2', 'E5/A4'),
                        ('viola', 'E4/C4'), ('cello', 'G3')]:
        b.hold(part, notes, 63, 4.5)
    b.hold('cello', 'E3', 60, 7)
    b.hold('contrabass', 'G2/C2', 58, 7)

    b = s.bar(206, meter='3/4')
    _wood(b, _OVER_C, _SECOND, 55)
    _harp(b, 'harp2', _GL_C, 59)
    b.line('piccolo alto_flute bass_clarinet', 'E6/E5/E4 F#6/F#5/F#4', 1, (55, 63), 1)
    b.line('soprano tenor', 'A4/C4 G4/G3 A4/A3', 'deq', [74, 71, 73])
    b.hold('alto', 'E4', 72)
    b.line('violin1', 'E6 F#6', 1, (56, 62), 1)
    b.line('violin2', 'E6/E5 F#6/F#5', 1, (56, 62), 1)
    b.line('viola', 'E5/E4 F#5/F#4', 1, (57, 63), 1)
    b.line('cello', 'E4 F#4', 1, (57, 64), 1)


def _octaves(b, tune, rhythm, v, at=0):
    # Piccolo, alto flute, bass clarinet and divided strings in three octaves.
    for desks, octave in [('piccolo violin1 violin2', 1), ('alto_flute violin2 viola', 0),
                          ('bass_clarinet viola cello', -1)]:
        b.line(desks, tune, rhythm, v, at, shift=12 * octave)


def _procession(s):
    b = s.bar(206, direction='Shepherds enter')
    _change(b, _SECOND, 54, 'E6 C6 G5 E5')
    _wood(b, _OVER_B, _FIRST, 55, count=1)
    _wood(b, _OVER_C, _FIRST, [56, 59], 1)
    _harp(b, 'harp1', _GL_B, 60, count=1)
    b.hold('harp1', 'E6', 56, .5, 1)
    _harp(b, 'harp2', _GL_C, 60, 1)
    _octaves(b, 'F#5 G5 F#5 E5 D5', 'qeeee', [64, 68, 66, 64, 62])
    b.line('bassoon1 bassoon2', 'B3/G3 C4/E3 D4/F#3', 'qde', (57, 63))
    b.hold('bassoon3 contrabassoon cello contrabass', 'A2/A1/A2/A1', 56, 9)
    b.line('horn1 horn3', 'E4/B3 G4/C4 A4/D4', 'qde', (56, 61))
    b.line('horn2 horn4', 'G3/E3 G3/E3 A3/F#3', 'hee', (56, 60))
    b.line('trumpet3 trumpet4', 'B4/G4 C5/E4 D5/F#4', 'qde', (53, 61))
    b.hold('trombone1 trombone2 trombone3 tuba', 'E4/B3/G3/A1', 55, .5)
    b.line('soprano tenor', 'B4/B3 E4/C4', 1, (68, 57))
    b.hold('alto tenor', 'G4/E4', 66, 2)

    b = s.bar(207)
    other = _figures('E6 C#6 B5 A5 F#5', (0, 1, 3, 5))
    _wood(b, _OVER_B, _FIRST, 55, count=1)
    _wood(b, other, _FIRST, 57, 1, 1)
    _wood(b, _OVER_B, _FIRST, 60, 2)
    b.hold('harp2', 'E6', 56, .5)
    _harp(b, 'harp1', _GL_B, 58, count=1)
    b.hold('harp1', 'E6', 57, .5, 1)
    _harp(b, 'harp2', 'E6 Db6 C#6 B5 A5 Gb5 F#5', 58, 1, 1)
    b.hold('harp2', 'E6', 57, .5, 2)
    _harp(b, 'harp1', _GL_B, 60, 2)
    _octaves(b, 'F#5 C#5 B4 D5', 'qqee', [62, 59, 62, 67])
    b.line('bassoon1 bassoon2', 'B3/G3 C#4/A3 E4/B3', 1, (58, 63))
    b.line('horn1 horn2 horn3 horn4', 'E4/G3/B3/E3 F#4/A3/C#4/F#3 G4/B3/D4/G3', 1, (57, 65))
    b.line('trumpet3 trumpet4', 'B4/G4 C#5/A4 D5/B4', 1, (56, 64))

    b = s.bar(207)
    _change(b, _FIRST, 55, 'E6 B5 G5 E5')
    _wood(b, _OVER_B, _SECOND, [58, 60, 61])
    _harp(b, 'harp1', _GL_B, [60, 61, 63])
    _octaves(b, 'E5 G5 D5 E5 G5', 'eeqee', [65, 69, 64, 67, 73])
    b.line('bassoon1 bassoon2', 'E4/G3 D4/B3 E4/G3', 1, (62, 67))
    b.line('horn1 horn2', 'E4/G3 G4/B3', 'qh', (61, 66))
    b.line('horn3 horn4', 'B3/E3 D4/G3 E4/G3', 1, (63, 70))
    b.line('trumpet1', 'E5 D5 E5', 1, (54, 68))
    b.hold('trumpet3 trumpet4', 'B4/G4', 64)


def _curve(b, desks, notes, at, count, levels, shift=0, *, span=1):
    n = [pitch(p) + shift for p in notes.split()]
    assert len(n) == 8
    # On this crest the inner intervals change even within a turn.
    pattern = n + n[5:1:-1]
    for i, v in enumerate(gradient(levels, count)):
        b.run(desks, pattern, at + i * span, span, [v + d for d in (2, 1, 1, 0, 0, -1, -2, -3, -2, -1, 0, 1)])


def _long_gliss(b, part, start, stop, scale, at, span, v):
    a, z = pitch(start), pitch(stop)
    pcs = [pitch(name) % 12 for name in scale.split()]
    keys = [n for n in range(min(a, z), max(a, z) + 1) for _ in range(pcs.count(n % 12))]
    assert keys and keys[0] == min(a, z) and keys[-1] == max(a, z)
    b.run(part, (keys[::-1] if a > z else keys)[:-1], at, span, v)


def _awaken(s):
    # 163. Four layers of the woodwind pattern descend into the strings.
    bright = 'B5 G#5 A#5 E#5 G#5 D#5 E#5 B4'
    flutes = 'F#6 D#6 E#6 B5 D#6 G#5 B5 E#5'
    middle = 'G#5 D#5 E#5 B4 D#5 G#4 B4 E#4'
    small = 'D#6 B5 C#6 G#5 B5 E#5 G#5 D#5'
    lower = 'D#5 B4 C#5 G#4 B4 E#4 G#4 D#4'
    low = 'G#4 D#4 E#4 B3 D#4 G#3 B3 E#3'
    pedals = 'B6 Ab6 G#6 F#6 E#6 D#6 Cb6'
    b = s.bar(208, 163, direction='Daphnis wakes')
    _curve(b, 'piccolo', bright, 0, 2, (86, 92), 12)
    b.hold('piccolo', 'B6', 83, .5, 2)
    _curve(b, 'flute1 flute2', flutes, 0, 3, (86, 93))
    _curve(b, 'oboe1 clarinet1', bright, 0, 3, (87, 94))
    _curve(b, 'oboe2 clarinet2', middle, 0, 3, (87, 94))
    _curve(b, 'clarinet_eb', small, 0, 3, (85, 91))
    b.hold('alto_flute', 'G#5', 88, 1)
    b.hold('bass_clarinet', 'G#4', 85, 4)
    b.hold('bassoon1 bassoon2', 'D#4/B3', 86, 4)
    b.hold('bassoon3 contrabassoon', 'E#2/E#1', 83, 6.5)
    b.hold('horn1 horn2 horn3 horn4', 'G#4/B3/D#4/G#3', 83)
    b.hold('trumpet1', 'G#5', 86, 2)
    b.hold('trumpet3', 'D#5', 85)
    b.hold('trumpet4', 'B4', 83, 4)
    b.hold('trombone1 trombone2 trombone3 tuba', 'G#4/D#4/B3/E#2', 86, 4)
    b.hold('harp1', 'B6', 99, .5)
    _long_gliss(b, 'harp2', 'B6', 'E#1', pedals, 0, 1, (99, 91))
    _long_gliss(b, 'harp2', 'D#6', 'E#1', pedals, 2, 1, (91, 82))
    _long_gliss(b, 'harp2', 'E#1', 'D#6', pedals, 1, 1, (87, 98))
    b.line('soprano', 'D#5/B4 C#5/G#4 D#5/B4', 'deq', (88, 97))
    b.line('alto', 'G#4 E#4 G#4', 'deq', (89, 96))
    b.line('tenor', 'D#4/B3 C#4/G#3 D#4/B3', 'deq', (88, 96))
    b.line('bass', 'G#3 E#3 G#3', 'deq', (88, 94))
    v = [86, 91, 96]
    b.line('violin1', 'B6/G#6 G#6/D#6 D#6/B5', 'qqh', v)
    b.line('violin2', 'D#6/B5 B5/G#5 G#5/D#5', 'qqh', v)
    b.line('viola', 'G#5/D#5 D#5/B4 B4/G#4', 'qqh', v)
    b.line('cello', 'B4/G#4 G#4/D#4 D#4/B3', 'qqh', v)
    b.hold('contrabass', 'G#2/E#1', 90, 9.25)

    b = s.bar(208)
    b.hold('flute1 flute2', 'F#6', 86, .5)
    _curve(b, 'oboe1', bright, 0, 2, (88, 71))
    b.hold('oboe1', 'B5', 68, .25, 2)
    _curve(b, 'oboe2', middle, 0, 3, (88, 66))
    _curve(b, 'english_horn', lower, 0, 3, (87, 66))
    _curve(b, 'clarinet_eb', small, 0, 1, 81)
    b.hold('clarinet_eb', 'D#6', 71, .5, 1)
    _curve(b, 'clarinet1', bright, 0, 1, 81)
    _curve(b, 'clarinet2', middle, 0, 1, 81)
    b.hold('clarinet1 clarinet2', 'B5/G#5', 74, .5, 1)
    _curve(b, 'flute1', bright, 1, 1, 77)
    _curve(b, 'flute2', middle, 1, 1, 77)
    b.hold('flute1 flute2', 'B5/G#5', 68, .25, 2)
    _curve(b, 'alto_flute', 'B4 G#4 A#4 E#4 G#4 D#4 E#4 B3', 1, 2, (76, 67))
    _curve(b, 'clarinet1', 'B4 G#4 A#4 E#4 G#4 D#4 E#4 B3', 2, 1, 77)
    _curve(b, 'clarinet2', low, 2, 1, 78)
    b.line('bass_clarinet', 'D#4 B3', 1, (73, 66), 1)
    b.line('bassoon1', 'D#4 B3', 'ee', (75, 68), 1, gate=Q(4, 5))
    b.hold('horn1 horn2 horn3 horn4', 'D#4/G#3/B3/D#3', 70, 6.5)
    _long_gliss(b, 'harp2', 'E#1', 'B5', pedals, 0, 1, (77, 82))
    _long_gliss(b, 'harp2', 'B5', 'E#2', pedals, 1, 1, (81, 69))
    _long_gliss(b, 'harp2', 'E#2', 'D#5', pedals, 2, 1, (71, 61))
    b.line('soprano', '~D#5/~B4 C#5/G#4 D#5/B4', 'eeq', (94, 65))
    b.line('alto', '~G#4 E#4 G#4', 'eeq', (94, 66))
    b.line('tenor', '~D#4/~B3 C#4/G#3 D#4/B3 C#4/G#3', 'eede', (93, 64))
    b.line('bass', '~G#3 E#3 G#3 E#3', 'eede', (92, 64))
    b.line('violin1', 'B5/G#5 G#5/D#5', 1, (84, 70), 1)
    b.line('violin2', 'D#5/B4 B4/G#4', 1, (83, 70), 1)
    b.line('viola', 'G#4/D#4 D#4/B3', 1, (82, 71), 1)
    b.line('cello', 'B3/G#3 G#3/D#3', 1, (80, 70), 1)

    b = s.bar(209)
    _curve(b, 'flute1', lower, 0, 2, (66, 58))
    b.hold('flute1', 'D#5', 54, .25, 2)
    b.hold('alto_flute', 'B4', 64, .25)
    b.hold('oboe2', 'G#5', 64, .25)
    _curve(b, 'english_horn', lower, 0, 1, 61)
    b.hold('english_horn', 'D#5', 59, .5, 1)
    _curve(b, 'clarinet1', 'B4 G#4 A#4 E#4 G#4 D#4 E#4 B3', 0, 3, (60, 46))
    _curve(b, 'clarinet2', low, 0, 3, (61, 45))
    b.hold('bass_clarinet', 'G#3', 60, 1)
    b.hold('harp2', 'D#5', 63, 1)
    b.hold('tenor bass', 'D#4/G#3', 61, 1)
    b.hold('tenor', 'B3', 60, 1)
    b.line('violin1', 'D#5/B4 B4', 'qe', [65, 52])
    b.line('violin2', '~B4/~G#4 G#4/E#4', 'hq', (64, 49))
    b.hold('viola', '~D#4', 66, 2.5)
    b.hold('viola', '~B3', 66, 3)
    b.hold('cello', '~G#3/~D#3', 65, 3.25)



_SIXTH = Q(1, 6)


def _sextuplets(b, desk, v, calls, shift=0):
    # Each turn leaves the first sixth of the beat to the crossing line.
    for beat, (tune, level) in enumerate(zip(calls, v)):
        lo, hi = level - 5, level + 3
        if beat < 2:
            b.line(desk, tune, [_SIXTH, _SIXTH, 2 * _SIXTH, _SIXTH],
                   [hi, lo, hi, lo], beat + _SIXTH, shift=shift)
        else:
            b.line(desk, tune, _SIXTH, [level, hi, lo, hi, hi + 5], beat + _SIXTH, shift=shift)


def _look(s):
    b = s.bar(209, 164, direction='Searching')
    for part in ('clarinet1 clarinet2', 'viola'):
        _sextuplets(b, part, [53, 50, 55],
                    ['B3 D#3 A#3 D#3', 'A3 D#3 G#3 D#3', 'E#3 F#3 Fx3 G#3 D#4'])
    b.hold('bass_clarinet', 'E3', 41)
    b.hold('bassoon1 bassoon2', 'D4/B3', 41, 3.5)
    b.hold('contrabassoon', 'E#1', 41, 3.5)
    _curve(b, 'violin1', 'B4 E#4 G#4 D#4 E#4 B3 D#4 G#3', 0, 3, [41, 43, 45])
    _curve(b, 'violin1', 'G#4 D#4 E#4 B3 D#4 F#3 B3 F3', 0, 3, [41, 43, 45])
    b.hold('violin2', '~G#4/~E#4', 43, Q(1, 12))
    for i in range(3):
        b.line('violin2', 'D#4/A3 D#4/A3' if i < 2 else 'E4/B3 D#4/A3',
               2 * _SIXTH, [44, 48], i + _SIXTH, gate=Q(1, 2))
    b.line('cello_pizz', 'D#4 E#3', 1, (55, 49), 1)

    b = s.bar(210)
    calls = ['D#5 F#4 D5 F#4', 'C#5 F#4 B4 F#4', 'A4 B4 B#4 C#5 G#5']
    _sextuplets(b, 'oboe1 oboe2 violin1', [54, 51, 55], calls)
    b.hold('violin1', 'B4', 51, _SIXTH)
    _sextuplets(b, 'violin1', [54, 51, 54], calls[:2] + ['A3 B3 B#3 C#4 G#4'])
    b.hold('violin1', 'G#4', 48, _SIXTH)
    b.line('english_horn', 'D#4 D#4', 1, 54, .5, gate=Q(1, 5))
    b.line('alto_flute english_horn', 'A3/A3 B3/B3 B#3/B#3 C#4/C#4 G#4/D#4',
           _SIXTH, (51, 59), 2 + _SIXTH)
    b.hold('bass_clarinet', 'D2', 51)
    b.hold('bassoon1 bassoon2', 'D#4/G3', 57, 2.5, 2)
    b.line('bassoon3', 'B3 C4', .5, 54, 2)
    b.hold('horn1 horn2 horn3', 'D#4/A3/B3', 53, 2.5)
    _curve(b, 'violin2', 'D#5 A4 B4 F#4 A4 D#4 F#4 D4', 0, 3, [46, 49, 54])
    _curve(b, 'violin2', 'B4 F#4 A4 D#4 F#4 B3 D#4 G3', 0, 3, [46, 49, 53])
    for i in range(3):
        b.line('viola', 'D#4/B3/A3 D4/B3/A3' if i < 2 else 'D4/B3/A3 D4/A#3/A3',
               2 * _SIXTH, [54, 56], i + _SIXTH, gate=Q(4, 7))
    b.hold('cello', 'D#2', 48, .5)
    b.line('cello_pizz', 'D#4 D#3', 1, (55, 53), 1)
    b.hold('contrabass_pizz', 'D#2', 54, Q(4, 5))

    b = s.bar(210)
    _curve(b, 'clarinet1', 'B4 G#4 A#4 E#4 G#4 D#4 E#4 B3', 0, 1, 57)
    _curve(b, 'clarinet2', 'G#4 D#4 E#4 B3 D#4 B3 D#4 A#3', 0, 1, 57)
    for desks, shift in [('english_horn', 0), ('bass_clarinet cello', -12)]:
        b.line(desks, 'F#3 G#3 A3 B3 C#4 G#4 F#4',
               [_SIXTH] * 5 + [Q(1, 9)] * 2, (54, 73), _SIXTH, shift=shift)
    b.line('viola', 'F#3 G#3 A3 B#3 D#4 G#4 F#3 G#3 A3 B3 D#4', _SIXTH, (56, 75), _SIXTH)
    b.hold('contrabass', 'D#2', 54)
    b.hold('bassoon3', '~C4', 56, 1)
    b.hold('contrabassoon', 'E#2', 54, 2)
    b.line('bassoon3', 'C4 F#3 G#3 A3 B#3 D#4', _SIXTH, (62, 77), 1)
    b.line('bassoon3', 'G#4 F#4', Q(1, 12), (78, 72), 2)
    b.hold('contrabassoon', 'D#1', 75, 1, 2)
    b.hold('horn1 horn2', 'A4/Bb3', 75, 1.5, 1)
    b.hold('horn3 horn4', 'Eb4/A3', 73, 1.5, 1)
    b.hold('horn1 horn4', 'G#4/G#3', 74, .5, 2.5)
    _curve(b, 'oboe1', 'D6 A5 B5 F#5 A5 D5 F#5 C#5', 1, 2, (65, 76))
    _curve(b, 'oboe2', 'A5 F#5 D5 C#5 D5 A4 C#5 F#4', 1, 2, (65, 76))
    b.line('clarinet1 clarinet2', 'B4/G#4 F#4 G4 A4 B4 D#5', _SIXTH, (61, 80), 1)
    b.hold('violin2', 'D#5/B4', 55, .25)
    b.line('violin2', 'F#4 G#4 A4 B#4 D#5', _SIXTH, (62, 75), 1 + _SIXTH)
    _curve(b, 'clarinet_eb', 'D#6 A5 C6 F#5 A5 E5 F#5 C5', 2, 1, 78)
    for desk, shift in [('flute1 flute2 clarinet1 clarinet2 violin1 violin2', 12),
                        ('english_horn viola', 0), ('bassoon1 bassoon2 cello', -12)]:
        b.line(desk, 'F#4 G#4 A4 B#4 D#5', _SIXTH, (77, 91), 2 + _SIXTH, shift=shift)



_SWELL = 'F#6 D6 E6 B5 D6 G5 B5 F#5'
_MIDDLE = 'B5 G5 B5 F#5 G5 D5 F#5 B4'
_INSIDE = 'G5 E5 G5 D5 E5 B4 D5 G4'
_FALL = 'B4 G4 B4 E4 G4 D4 E4 B3'
_ECHO = 'G4 E4 G4 D4 E4 B3 D4 G3'


def _embrace(b, tune, rhythm, levels):
    for desks, shift in [('piccolo violin1 violin2', 12), ('viola', 0),
                         ('cello bassoon1 bassoon2', -12)]:
        b.line(desks, tune, rhythm, levels, shift=shift)


def _embrace_winds(b, levels, piccolo_clarinet=False):
    _curve(b, 'flute1 flute2', _SWELL, 0, 3, levels, span=1.5)
    _curve(b, 'alto_flute english_horn', _SWELL, 0, 3, levels, -12, span=1.5)
    _curve(b, 'oboe1 clarinet1', _MIDDLE, 0, 3, levels, span=1.5)
    _curve(b, 'oboe2 clarinet2', _INSIDE, 0, 3, levels, span=1.5)
    if piccolo_clarinet:
        _curve(b, 'clarinet_eb', _SWELL, 0, 3, levels, span=1.5)


def _reunion(s):
    b = s.bar(211, 165, meter='9/8', qpm=75, direction='Très expressif')
    _embrace(b, 'F#5 B4 A#4 D5 B4', 'qheee', [94, 90, 91, 95, 93])
    b.hold('clarinet_eb', 'F#6', 88, .5)
    _embrace_winds(b, [83, 87, 90])
    b.hold('bassoon3 contrabassoon', 'E2/E1', 86, 15)
    b.hold('horn1 horn2 horn3 horn4', 'G4/B3/D4/G3', 86, 12)
    b.hold('trombone1 trombone2 trombone3 tuba', 'G4/D4/B3/E2', 77, 11.5)
    b.hold('contrabass', 'E2/E1', 85, 6)

    b = s.bar(211)
    _embrace(b, 'F#5 C#6 B5 C#6 B5 F#5', 'qdeeee', [98, 104, 99, 101, 96, 90])
    _embrace_winds(b, [94, 102, 93], True)
    b.hold('trumpet1 trumpet2', 'G5/D5', 89, 1, 1.5)
    b.line('trumpet3', 'F#4 B#4 B4', 'qde', [57, 82, 72])
    b.hold('trumpet4', 'G4', 87, 1, 1.5)
    b.line('contrabass', 'E3/E2 E2/E1', [1.5, 4.5], [105, 94], 1.5)

    b = s.bar(212, meter='3/4', qpm=50)
    b.hold('piccolo', '~F#6', 84, .5)
    b.line('flute1 violin1 violin2', 'F#6 C#6 B5', 'eqe', (95, 84))
    b.line('viola', 'F#5 C#5 B4', 'eqe', (93, 84))
    b.line('bassoon1 bassoon2 cello', 'F#4 C#4 B3', 'eqe', (93, 84))
    b.line('violin1 violin2', 'F#5 C#5', .5, (85, 81), 2)
    b.line('viola bassoon1 bassoon2', 'F#4 C#4', .5, (85, 81), 2)
    _curve(b, 'oboe1 clarinet1', _MIDDLE, 0, 2, (83, 77))
    _curve(b, 'oboe2 clarinet2', _INSIDE, 0, 2, (83, 77))
    _curve(b, 'clarinet_eb', _SWELL, 0, 2, (81, 75))
    b.hold('clarinet_eb', 'F#6', 76, .5, 2)
    _curve(b, 'alto_flute english_horn', _SWELL, 0, 2, (83, 77), -12)
    b.hold('oboe1 oboe2', 'B5/G5', 75, .5, 2)
    b.hold('oboe1 oboe2', 'C#5', 74, .5, 2.5)
    for desks, line in [('flute1 clarinet1', _SWELL),
                        ('flute2 clarinet2', _MIDDLE),
                        ('alto_flute english_horn', _INSIDE)]:
        _curve(b, desks, line, 2, 1, 73, -12)

    b = s.bar(212)
    b.line('violin1 violin2', '~C#5 B4', .5, (76, 73))
    b.line('viola bassoon1 bassoon2', '~C#4 B3', .5, (75, 71))
    b.line('violin2 viola', 'F#4 C#4', 1, (68, 63), 1)
    b.line('bassoon1 bassoon2 cello', 'F#3 C#3', 1, (68, 62), 1)
    b.line('oboe1 oboe2', '~C#5 B4', .5, (73, 67))
    for desks, line in [('flute1 clarinet1', _SWELL),
                        ('flute2 clarinet2', _MIDDLE),
                        ('alto_flute english_horn', _INSIDE)]:
        _curve(b, desks, line, 0, 1, 69, -12)
    b.hold('clarinet1 clarinet2', 'F#5/B4', 62, .5, 1)
    b.hold('alto_flute english_horn', 'G4', 64, .5, 1)
    b.hold('english_horn', 'C#4', 62, 1, 2)
    _curve(b, 'flute1 flute2', _FALL, 1, 2, (68, 67))
    _curve(b, 'oboe1 oboe2', _ECHO, 1, 2, (65, 62))
    _curve(b, 'bass_clarinet', _SWELL, 1, 2, (78, 70), -24)
    b.hold('horn1 horn2 horn3 horn4', 'G4/B3/D4/G3', 67)
    b.hold('contrabass', '~E2/~E1', 69, 3.5)

    b = s.bar(213)
    b.hold('flute1 flute2', 'B4', 63, Q(21, 100))
    _curve(b, 'alto_flute', 'F#4 D4 E4 B3 D4 A3 B3 F#3', 0, 1, 63)
    b.hold('alto_flute', 'F#4', 60, Q(21, 100), 1)
    b.hold('oboe1 oboe2', 'G4', 61, Q(21, 100))
    _curve(b, 'clarinet2', 'F#4 D4 E4 B3 D4 G3 B3 E3', 0, 3, (63, 47))
    _curve(b, 'bass_clarinet', 'D4 B3 D4 G3 B3 F#3 G3 D3', 0, 3, (67, 50))
    b.line('violin2', '~C#4 B3', 'qe', (61, 57))
    b.line('viola english_horn', '~C#4 B3 F#3', [1, Q(4, 3), Q(7, 6)], (60, 52))
    b.line('cello bassoon1 bassoon2', '~C#3 B2 F#2', [1, Q(4, 3), Q(2, 3)], (62, 51))
    b.hold('bassoon3', 'E2', 56, 1.5)
    b.hold('contrabassoon', 'E1', 56)
    b.hold('horn1', '~G4', 61, 1.5)
    b.hold('horn2', '~B3', 61, 3.5)
    b.line('horn3', 'B3 B3', 'qh', (61, 54))
    b.hold('horn4', 'B2', 58, 3.5)
    b.hold('contrabass', 'F#1', 55, 1.5, 2)


def _crown(s):
    # Two muted trombones and a third in the bass. The muted chord is
    # sustained through the harps' change of direction.
    pedals = 'D4 C4 Bb3 A#3 Gb3 F#3 E3'
    turn = 'D4 Bb3 C4 F#3 Bb3 E3 F#3 D3'
    b = s.bar(213, 166, direction='The crown')
    b.hold('clarinet2', 'F#4', 49, .25)
    _curve(b, 'clarinet1', turn, 0, 3, (40, 45))
    b.hold('bass_clarinet', 'D4', 49, .25)
    b.hold('contrabassoon', 'E1', 43, 6)
    b.hold('trombone1 trombone2 trombone3', 'F#3/D3/Bb2', 42, 6.5)
    _harp(b, 'harp2', pedals, 47)
    b.hold('violin1 alto_flute', 'D4', 45, 3.5, .5)
    b.hold('cello', 'B2', 51, .5)
    b.hold('contrabass', 'E1', 50, .5)

    b = s.bar(214)
    _curve(b, 'clarinet1', turn, 0, 3, [46, 45, 43])
    _harp(b, 'harp2', pedals, 49)
    b.hold('violin1 alto_flute', 'Bb3', 52, 2, 1)

    b = s.bar(214, 167)
    b.line('violin1 alto_flute', 'E4 G3', [Q(2, 3), _SIXTH], (49, 45))
    b.hold('clarinet1', 'D4', 44, .25)
    _curve(b, 'bass_clarinet', 'D4 A3 B3 G3 A3 F#3 G3 D3', 0, 3, [42, 45, 48])
    b.line('bassoon3 cello', 'B2 E2 G2 A2', 'qqee', (42, 48))
    b.line('contrabass', 'B2 E2 G2 A2', 'qqee', (44, 48))
    b.hold('contrabassoon contrabass', 'A1/A1', 42)
    b.hold('horn1 horn2 horn3 horn4', 'B3/D3/G3/B2', 43)
    b.hold('harp2', 'D4', 51, 1)
    b.roll('timpani', 'A2 A2', 0, 3, 34, (26, 33))



_LOW = 'D4 A3 B3 G3 A3 E3 G3 D3'
_LOW2 = 'G4 D4 E4 B3 D4 A3 B3 G3'
_RISING = 'D5 A4 B4 G4 A4 E4 G4 D4'
_UPPER = 'E6 B5 D6 A5 B5 G5 A5 E5'
_UPPER2 = 'B5 E5 G5 D5 E5 B4 D5 A4'


def _step(b, desk, octave, v, down=False):
    tune = 'B3 E3 G3 A3' if down else 'E3 B2 D3 E3'
    b.line(desk, tune, 'qqee', [v, v - 4, v + 1, v + 5], shift=12*(octave-3))


def _rumble(b, note, v, cymbal=0):
    b.roll('timpani', note, 0, 3, 34 if note == 'A2' else 39, (v, v + 4))
    if cymbal:
        b.run('drums', [49] * 24, 0, 3, (cymbal, cymbal + 5))


def _ascent(s):
    b = s.bar(215)
    _curve(b, 'bass_clarinet', _LOW, 0, 3, [48, 50, 53])
    _step(b, 'bassoon1 cello contrabass', 3, 53)
    b.hold('bassoon3 contrabassoon cello contrabass', 'A2/~A1/A2/~A1', 53, 9)
    b.hold('horn1 horn2 horn3 horn4', '~B3/~D3/~G3/~B2', 49, 9)
    _rumble(b, 'A2', 34)

    b = s.bar(215)
    _curve(b, 'alto_flute', _LOW2, 0, 3, [53, 55, 57])
    _curve(b, 'clarinet1', _LOW, 0, 3, [54, 56, 59])
    b.hold('bass_clarinet', 'D4', 55, .25)
    _step(b, 'bassoon1 viola contrabass', 3, 57, True)
    _step(b, 'bassoon2 cello', 2, 56, True)
    _rumble(b, 'A2', 37)

    b = s.bar(216)
    _curve(b, 'alto_flute', _LOW2, 0, 3, (57, 63))
    _curve(b, 'clarinet1', _LOW, 0, 3, (57, 63))
    _step(b, 'english_horn bass_clarinet cello contrabass', 3, 60)
    _step(b, 'viola', 4, 61)
    b.hold('bassoon1 bassoon2', 'B3/B2', 58, .5)
    _rumble(b, 'A2', 41)

    b = s.bar(216)
    _curve(b, 'flute2 oboe1', _RISING, 0, 3, [71, 75, 78])
    _curve(b, 'clarinet2', 'G4 E4 G4 D4 E4 B3 D4 G3', 0, 3, (74, 78))
    b.hold('alto_flute clarinet1', 'G4/D4', 61, .25)
    _step(b, 'english_horn violin2', 4, 74, True)
    _step(b, 'bass_clarinet viola', 3, 73, True)
    b.hold('bassoon3 contrabassoon cello contrabass', 'G2/G1/B3/G2', 71, 6)
    b.hold('cello contrabass', 'G2/G1', 70, 6)
    b.hold('horn1 horn2 horn3 horn4', 'G4/B3/D4/G3', 70, 6)
    _rumble(b, 'D3', 45, 24)

    b = s.bar(217)
    _curve(b, 'flute1', _RISING, 0, 3, (73, 79))
    _curve(b, 'english_horn', _LOW, 0, 3, (72, 80), 12)
    _curve(b, 'clarinet1', _LOW2, 0, 3, (73, 80), 12)
    _curve(b, 'clarinet2', _LOW2, 0, 3, (73, 80))
    b.hold('flute2 oboe1', 'B4', 74, .25)
    _step(b, 'oboe2 violin2', 5, 79)
    _step(b, 'bassoon1 viola', 4, 78)
    _step(b, 'bassoon2 cello', 3, 77)
    b.hold('bass_clarinet', 'B3/G3', 75)
    _rumble(b, 'D3', 49, 27)

    b = s.bar(217)
    _curve(b, 'flute1', _UPPER, 0, 3, (78, 87))
    _curve(b, 'flute2', _UPPER2, 0, 3, (78, 87))
    _curve(b, 'alto_flute', _RISING, 0, 3, (78, 84))
    _curve(b, 'oboe1', _UPPER, 0, 3, (78, 85))
    _curve(b, 'oboe2', _UPPER2, 0, 3, (78, 85))
    _curve(b, 'english_horn', _LOW2, 0, 3, (77, 84), 12)
    _step(b, 'violin1', 5, 87, True)
    _step(b, 'viola clarinet1', 4, 84, True)
    _step(b, 'trumpet2 violin2', 4, 81, True)
    _step(b, 'trombone1 cello viola', 3, 78, True)
    b.hold('clarinet2', 'G4', 79, .5)
    b.hold('bass_clarinet', 'G3', 76, 1)
    b.hold('bassoon1 bassoon2', 'E4/G3', 76)
    b.hold('bassoon3 contrabassoon cello contrabass', 'E2/E1/E2/E1', 77, 6)
    b.hold('contrabass', 'E2', 81, 6)
    b.hold('horn1 horn2 horn3 horn4', 'G4/B3/D4/G3', 81, 6)
    _rumble(b, 'D3', 54, 29)

    b = s.bar(218)
    _step(b, 'piccolo violin1', 6, 91)
    _step(b, 'trumpet1 oboe1 violin2', 5, 88)
    _step(b, 'trombone1 cello viola', 4, 87)
    _curve(b, 'flute1 clarinet_eb', _UPPER, 0, 3, (86, 94))
    _curve(b, 'flute2', _UPPER2, 0, 3, (86, 94))
    b.hold('alto_flute', 'D5', 81, .5)
    _curve(b, 'oboe2', _UPPER2, 0, 3, (84, 92))
    _curve(b, 'english_horn', _LOW2, 0, 3, (82, 91), 12)
    _curve(b, 'clarinet1', _UPPER2, 0, 3, (82, 91))
    _curve(b, 'clarinet2', _LOW2, 0, 3, (82, 92), 12)
    b.hold('bassoon1 bassoon2', 'D4/B3', 84)
    b.hold('trumpet2 trumpet3 trombone2 trombone3', 'D5/G4/B3/E3', 83)
    _rumble(b, 'D3', 59, 32)



_TURN_B = 'B5 F#5 A5 E5 F#5 D5 E5 B4'
_TURN_F = 'F#5 D5 E5 B4 D5 A4 B4 F#4'
_TURN_D = 'D5 A4 B4 F#4 A4 E4 F#4 D4'
_WIDE = 'B6 A6 Gb6 F#6 E6 D6 Cb6'


def _bright_keys(b, i, v):
    # Three spans per bar. The celesta's two hands cross over the central B.
    # J. de Timbres sounds above the celesta, then drops one octave on p.219.
    cycle = ('B6 A6 F#6 D6 B5 A5 F#5 D5 B4 A4 F#4 D4 F#4 A4 B4 D5 F#5 A5 B5 D6 F#6 A6')
    for j in range(3):
        b.run('celesta', cycle, j, 1, (v, v-4), shift=12)
    if i < 2:
        pattern = 'B5 A5 F#5 E5 D5 E5 F#5 A5 F#5 E5 D5 B4 D5 E5 A5 E5 D5 B4'.split()
        for j, name in enumerate(pattern):
            b.line('glockenspiel', name, _SIXTH, v, j * _SIXTH,
                   shift=12 if i and j >= 6 else 24)
    else:
        b.run('glockenspiel', 'B5 F#5 E5 B4 F#5 A5 D5 B4 D5 F#5 E5 B4', 0, 3, (v, v-7), shift=12)
    for j in range(3):
        a, z = ('B6', 'D1') if (i + j) % 2 == 0 else ('D1', 'B6')
        _long_gliss(b, 'harp1', a, z, _WIDE, j, 1, (v-2, v))
        _long_gliss(b, 'harp2', z, a, _WIDE, j, 1, (v-2, v))


def _chant(b, group, a, z, j, v):
    if j == 0:
        b.line(group, f'{a} {z} {a}', 'deq', [v, v-4, v+2])
    elif j == 1:
        b.line(group, f'~{a} {z} {a} {z}', 'eede', [v, v-4, v+1, v-4])
    else:
        b.line(group, a, 1, v)


def _choir(b, j, v):
    _chant(b, 'soprano', 'E5/B4', 'D5/A4', j, v)
    _chant(b, 'alto', 'F#4', 'E4', j, v)
    _chant(b, 'tenor', 'E4/B3', 'D4/A3', 0 if j == 2 else j, v)
    _chant(b, 'bass', 'F#3', 'E3', 0 if j == 2 else j, v)


def _pedal(b, v, up, last=False):
    # The neighbouring notes above the pedal trade places with the horn.
    a, z = ('A', 'B') if up else ('B', 'A')
    b.line('horn1', 'F#4 F#4 E4', 'hee', [v, v+1, v-3])
    b.line('horn3 bassoon2', f'{a}3/{a}2 {z}3/{z}2', 'hq', (v, v + 1))
    b.line('contrabass', f'{a}2 {z}2', 'hq', (v-3, v+1))
    if not last:
        b.line('cello', f'{a}3 {z}3', 'hq', (v, v+1))
        b.line('trombone3', f'{a}3 {z}3', 'hq', (v-2, v+1))
    else:
        b.line('bassoon1 cello', 'B3 F#3 E3', 'qde', (v, v-6))
    _rumble(b, 'D3', max(26, v-30), v-55 if v > 78 else 0)


def _daybreak(s):
    for i, v in enumerate((99, 96, 91)):
        b = s.bar(218 if i == 0 else 219, 168 if i == 0 else None)
        if i == 0:
            b.hold('bassoon3 contrabassoon cello contrabass', 'D2/D1/D2/D1', 99, 18)
            b.hold('bassoon1', 'F#3', 102, 9)
            b.hold('horn2 horn4', 'D4/F#3', 101, 15)
            b.hold('trumpet1 trumpet2 trumpet4', 'F#5/D5/F#4', 99, 9)
            b.hold('trombone1 trombone2 tuba', 'F#4/D4/D2', 99, 12)
        lead = [v+2, v+5, v]
        b.line('violin1', 'B6/B5 F#6/F#5 E6/E5', 'qde', lead)
        b.line('viola', 'B4 F#4 E4', 'qde', lead)
        b.line('flute1 oboe1 oboe2', 'B5 F#5 E5', 'qde', lead)
        b.line('english_horn alto_flute', 'B4 F#4 E4', 'qde', lead)
        b.line('trumpet3', 'A4 B4' if i != 1 else 'B4 A4', 'hq', (v, v+3))
        b.line('bass_clarinet', 'B2 A2' if i != 1 else 'A2 B2', 'hq', (v, v+2))
        _curve(b, 'piccolo', _TURN_B, 0, 3, v-5, 12)
        _curve(b, 'flute2 clarinet_eb', _TURN_F, 0, 3, v-3)
        _curve(b, 'clarinet1', _TURN_B, 0, 3, v-3)
        _curve(b, 'clarinet2', _TURN_B, 0, 3, v-3, -12)
        _wave(b, 'violin2', _D, v-4)
        _bright_keys(b, i, v+3)
        _choir(b, i, v+7)
        _pedal(b, v, i != 1)
        b.run('drums', [81] * 12, 0, 3, (v-48, v-51))

    # 169. The figures move down a staff at a time until they are alone
    # in the lower strings.
    b = s.bar(220, 169)
    b.hold('piccolo', 'B6', 83, .5)
    b.hold('clarinet_eb', 'F#5', 78, .5)
    b.hold('alto_flute', 'E4', 81, .5)
    b.hold('bassoon1', 'F#3', 79, .5)
    b.line('bassoon1', 'F#3 E3', 'de', (75, 72), 1)
    b.hold('trumpet3', 'B4', 77, .5)
    b.line('violin1', 'B5/B4 F#5/F#4 E5/E4', 'qde', (85, 77))
    b.line('oboe1', 'B5 F#5 E5', 'qde', (83, 75))
    b.line('clarinet1', 'B5 F#5 E5', 'qde', (80, 73))
    b.line('clarinet2', 'B4 F#4 E4', 'qde', (81, 74))
    b.line('viola', 'B3 F#3 E3', 'qde', (83, 74))
    b.line('bass_clarinet', 'A2 B2', 'hq', (75, 71))
    _curve(b, 'flute1', _TURN_B, 0, 3, (80, 75))
    _curve(b, 'flute2', _TURN_F, 0, 3, (80, 75))
    _curve(b, 'oboe2', _TURN_B, 0, 3, (79, 74), -12)
    _curve(b, 'english_horn', _TURN_F, 0, 3, (79, 75), -12)
    _wave(b, 'violin2', _D, [79, 77, 75])
    _chant(b, 'tenor', 'E4/B3', 'D4/A3', 1, 92)
    _chant(b, 'bass', 'F#3', 'E3', 1, 92)
    _pedal(b, 81, False)
    b.line('glockenspiel', 'B4 F#4 E4', 'qde', (80, 68), shift=12)
    for i in range(3):
        a, z = ('D1', 'B5') if i != 1 else ('B5', 'D1')
        _long_gliss(b, 'harp1', a, z, _WIDE, i, 1, (85, 78))
    b.hold('harp2', 'B6', 81, 1)

    b = s.bar(220)
    b.hold('flute1 flute2', 'B5/F#5', 74, .5)
    b.hold('violin2', 'B5/D5/F#5/B4', 73, .25)
    b.hold('violin1', 'B3', 73, 1)
    b.line('violin1 oboe1', 'B4 F#4 E4', 'qde', (75, 68))
    b.hold('oboe2 english_horn', 'B4/F#4', 67, .25)
    b.hold('bass_clarinet', 'B2', 65, .5)
    _curve(b, 'alto_flute', _TURN_B, 0, 3, (70, 64), -12)
    _curve(b, 'clarinet1', _TURN_F, 0, 3, (69, 65), -12)
    _curve(b, 'clarinet2', _TURN_D, 0, 3, (69, 65), -12)
    _curve(b, 'viola', _TURN_B, 0, 3, (70, 63), -12)
    _curve(b, 'viola', _TURN_F, 0, 3, (70, 63), -12)
    _curve(b, 'viola', _TURN_D, 0, 3, (70, 63), -12)
    b.hold('tenor', 'E4/B3', 86, 1)
    b.line('bass', 'F#3/B2 D3/A2 E3/B2', 'deq', (82, 73))
    b.hold('harp1', 'B5', 78, 1)
    _pedal(b, 70, True, True)

    b = s.bar(221)
    b.hold('flute1 alto_flute oboe1', 'B4/B4/B3', 62, .25)
    b.line('english_horn', 'B3 F#3 E3', 'qde', (66, 61))
    b.hold('clarinet1 clarinet2', 'F#4/D4', 60, .25)
    _curve(b, 'bass_clarinet', _TURN_D, 0, 3, (62, 56), -12)
    b.hold('horn1 horn3 horn2', 'F#4/B3/D4', 64, .5)
    b.hold('horn4', '~F#3', 63, 9.5)
    b.hold('violin1', 'B3', 64, .5)
    _curve(b, 'viola', _TURN_D, 0, 3, (62, 55), -12)
    b.roll('viola', 'F#4/D4 A4/E4', 0, 3, 24, (62, 53))
    b.line('cello', 'B3 F#3 E3', 'qde', (65, 57))
    b.hold('bassoon1', 'F#3', 61, .5)
    b.line('contrabass bassoon2', 'B2 A2', 'hq', (59, 54))
    _rumble(b, 'D3', 35)

    for i in range(2):
        v = 54 - 6 * i
        b = s.bar(221, qpm=49 if i == 0 else 46, ramp=True,
                  direction='Retenez' if i else None)
        if not i:
            b.hold('bass_clarinet', 'D4', 54, .25)
            b.hold('timpani', 'D3', 32, 1)
            b.hold('horn3', 'B3', 53, .5)
            b.hold('viola', 'F#4/D4', 53, .25)
            b.hold('contrabassoon', 'D1', 50, 6.5)
            b.hold('contrabass', 'D2', 50, 6.5)
            b.roll('cello', 'F#3/D3 A3/E3', 0, 3, 24, (54, 47))
            b.line('bassoon2 contrabass', 'A2 B2', (2, 3), 54)
        else:
            b.hold('cello', 'F#3', 49)
            b.hold('bassoon2 contrabass', 'A2', 46, 1.5, 2)
        b.line('clarinet2 viola', 'B3 F#3 E3', 'qde', (v+1, v-4))
        b.roll('cello', 'A2 D2' if i else 'D2 A2', 0, 3, 9, (v, v-3))


def _lammon(s):
    # The two oboes trade the same 9/8 figure across the bar line.
    # Three dotted quarters pass in the time of everyone else's three quarters.
    short = Q(1, 3)
    long = 2 * short

    def call(b, desk, v, tail=False, at=0):
        upper = 'C5 E4 F#4 E5 C5 E4' if tail else 'F#4 E5 C5 E4 F#4 E5'
        b.line(desk, upper, [long, short] * 3, v, at)

    b = s.bar(222, 170, qpm=43, direction='Lammon')
    b.line('oboe1_solo', 'E5 C5 E4 F#4 E5', [short, long, short, long, short], (53, 58), long)
    b.hold('clarinet2', 'B3', 45, .5)
    b.line('clarinet1', 'B3 - F#3 E3', 'eede', (44, 41))
    b.hold('bass_clarinet', 'D2', 43, 6)
    b.hold('bassoon1', 'F#3', 44, 6)
    b.hold('bassoon2', '~A2', 44, 5.5, .5)
    b.hold('viola cello', 'B3/F#3', 42, .5)
    b.line('cello', 'A2 B2', [2, 3], (41, 45))

    b = s.bar(222)
    call(b, 'oboe1_solo', [56, 54, 53, 59, 56, 53], True)
    b.line('alto_flute violin1', 'E4 C4', 'hq', (52, 60))
    b.line('clarinet1', 'B3 F#3 E3', [1, 1.5, 1], (44, 41))
    b.hold('cello', 'A2', 43, 1, 2)

    b = s.bar(222)
    b.hold('oboe1_solo', 'F#4', 54, short)
    call(b, 'oboe2_solo', (54, 58))
    b.line('alto_flute violin1', 'G4 Bb3', 'qh', (63, 51))
    b.hold('bass_clarinet', 'Bb2', 67, .5)
    b.hold('bassoon1 bassoon2', 'E3/G2', 65, .5)
    # The old horn bass clef is transposed up a fourth.
    b.hold('horn1 horn2 horn3 horn4', 'Bb3/G2/E3/C2', 62, 3.5)
    b.hold('cello', 'C2', 53, .5)
    for i, name in enumerate(('C2', 'G2', 'E3', 'Bb3')):
        b.hold('cello_pizz', name, 69 - i, 1 - Q(i, 46), Q(i, 46))
    b.hold('contrabass_pizz', 'C2/C1', 65, 1)

    b = s.bar(222, qpm=44)
    call(b, 'oboe2_solo', (56, 51), True)

    b = s.bar(222, 171, qpm=45)
    b.hold('oboe2_solo', 'F#4', 49, short)
    call(b, 'oboe1_solo', (49, 55))
    b.line('piccolo violin1_solo', 'E6 C6', 'hq', (44, 54))
    b.line('flute1 violin2_solo', 'E5 C5', 'hq', (44, 53))
    b.hold('violin2', 'C6/A5/E5/C5', 44)
    b.hold('viola', 'A4/E4/C4', 45)
    b.hold('cello contrabass', 'E3/A2', 43)

    b = s.bar(223)
    call(b, 'oboe1_solo', (55, 50), True)
    b.line('piccolo violin1_solo', 'G6 A#5', 1, (56, 43))
    b.line('flute1 violin2_solo', 'G5 A#4', 1, (55, 44))
    b.hold('violin1_pizz', 'A#5/C5/E4/G3', 64, 1)
    b.hold('violin1_pizz', 'E5/A#4/E4/B3', 61, 1)
    b.hold('violin2', 'A#5/E5/C5/A#4', 48)
    b.hold('viola', 'G4/E4/C#4', 49)
    b.hold('cello_pizz', 'E4/A#3/C#3/F#2', 60, 1)
    b.hold('contrabass_pizz', 'F#2', 63, 1)
    b.hold('cello contrabass', 'C#3/F#2', 49)

    b = s.bar(223, qpm=46)
    b.line('oboe1_solo', 'F#4 E5 C5 E4', [long, short, 1 + long, short], (53, 47))
    # Quiet artificial harmonics. The touched fourth speaks two octaves
    # above the stopped note. Lower strings hold through the change at 172.
    b.hold('violin1', 'F#7', 42, 2, 2)
    b.hold('viola cello', 'F#4/F#3', 44, 10, 2)

    b = s.bar(223)
    b.hold('oboe1_solo', 'F#4', 46, short)
    b.hold('flute1', 'F#4', 43, 3, 1)
    b.hold('violin1', 'F#7', 40, 1, 1)
    b.line('clarinet1_solo', 'F#4 E5', 'hq', (54, 61))

    b = s.bar(223)
    b.hold('flute1', 'F#4', 42, .5, 1)
    b.hold('violin1', 'F#7', 42, 3, 1)
    b.line('clarinet1_solo', 'Db5 E4', 'hq', (62, 57))

    b = s.bar(223, qpm=48, ramp=True)
    b.hold('flute1', 'F#4', 42, 2, 1)
    b.line('clarinet1_solo', 'F#4 F#4', 'qe', (55, 43))
    b.hold('violin1', 'F#7', 39, .25, 1)
    b.hold('oboe1 oboe2 english_horn', 'A5/F#5/D5', 42, .25, 2.75)


def score():
    s = Score()
    _first_light(s)
    _second_shepherd(s)
    _dawn_choir(s)
    _procession(s)
    _awaken(s)
    _look(s)
    _reunion(s)
    _crown(s)
    _ascent(s)
    _daybreak(s)
    _lammon(s)
    return s


def build():
    return score().bars
