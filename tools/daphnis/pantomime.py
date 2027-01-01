"""Pantomime. Ravel, Daphnis et Chloé, Durand D. & F. 9127, printed p. 224 on."""
from .bars import Q, pitch, gradient
from .dawn import _long_gliss


# Battery in concert order uses the GM key numbers. G.C. is bass drum
# (36), Tamb. the deeper military drum (40), C.Cl. snare (38), T.de B.
# tambourine (54), Cast. castanets (76), Trg. triangle (81). A soft
# mallet on a suspended cymbal (51) differs from two plates struck (49).


def _syrinx(s):
    # The middle F sharps stay in the same bow over the change to 6/8.
    b = s.bar(224, 172, meter='6/8', qpm=52, direction='Lent')
    b.hold('viola cello', '~F#4/~F#3', 43, 11.75)
    b.hold('flute1', '~F#4', 43, .25)
    b.hold('flute2', 'F#4', 40, 11)
    trio = 'oboe1 oboe2 english_horn'
    b.line(trio, 'E5/C#5/G#4 D5/B4/F#4 E5/C#5/G#4 B5/F#5/D5',
           [2.25, .25, .25, .25], [48, 53, 56, 59])
    b.hold('violin1', 'F#7', 42, 3.25, 1.5)
    b.hold('harp2', 'Gb7/Gb6/Gb5/Gb4', 51, 1.5, 1.5)

    b = s.bar(224)
    b.line(trio, 'E5/C#5/G#4 D5/B4/F#4 E5/C#5/G#4', 'hee', [60, 52, 62])
    b.hold('harp1_harmonic', 'Gb6', 52, 1.5, 1.5)
    b.hold('harp2_harmonic', 'Gb5/Gb4', 50, 1.5, 1.5)

    b = s.bar(224)
    b.line(trio, 'C#6/F#5/D5 B5/E5/C#5 A5/D5/B4 C#6/F#5/D5 '
           'B5/E5/C#5 A5/D5/B4 D5/B4/F#4', 'eeelsss', [66, 64, 62, 63, 58, 54, 52])
    b.hold('violin1', 'F#7', 43, 3.25, 1.5)
    b.hold('harp2', 'Gb7/Gb6/Gb5/Gb4', 54, 1.5, 1.5)

    b = s.bar(224)
    b.line(trio, 'E5/C#5/G#4 F#5/D5/A4', 'qq', (50, 44))
    b.hold('harp1_harmonic', 'Gb6', 48, 1.5, 1.5)
    b.hold('harp2_harmonic', 'Gb5/Gb4', 49, 1.5, 1.5)
    b.hold('violin1', 'G5/Eb5', 44, .25, 2.75)
    b.hold('violin2', 'C5/Ab4', 44, .25, 2.75)
    b.hold('viola', 'G4', 44, .25, 2.75)
    b.hold('cello', 'C4/F3', 45, .25, 2.75)

    # 173. Divisi, chromatically inflected in contrary motion.
    b = s.bar(225, 173, qpm=52, ramp=True)
    b.line('violin1', 'B4/F#4 G4/E4 A4/F#4 G5/Eb5',
           [2.25, .25, .25, .25], [46, 50, 55, 52])
    b.line('violin2', 'E4/C4 G4/B3 A4/Db4 C5/Ab4',
           [2.25, .25, .25, .25], [46, 51, 55, 52])
    b.hold('viola', 'B4', 45, .5)
    b.line('viola', 'E5 A4 G4', 'qss', (49, 54), 1.5)
    b.line('viola', 'E3 F3', [1.25, .25], (46, 50), 1.5)
    b.line('cello', 'F#3/D3 E3/A2 C4/F3', [2.25, .5, .25], [47, 53, 51])
    b.hold('harp2', 'Fb6/Fb5/Fb4', 51, 1.5, 1.5)

    b = s.bar(225, qpm=44, ramp=True, direction='Très ralenti')
    b.line('violin1', 'B4/F#4 G4/E4 A4/F#4', 'hee', [60, 55, 52])
    b.line('violin2', 'E4/C4 G4/B3 A4/C#4', 'hee', [59, 55, 51])
    b.hold('viola', 'F#4/D3', 51, .5)
    b.line('viola', 'E5/E3 A4/E3', 'qe', (55, 49), 1.5)
    b.line('cello', 'F#3/D3 E3/A2', 'hq', (60, 53))
    b.hold('harp1_harmonic', 'Fb6', 53, 1.5, 1.5)
    b.hold('harp2_harmonic', 'Fb5/Fb4', 52, 1.5, 1.5)

    b = s.bar(225, qpm=36, ramp=True)
    b.line('violin1', 'A4 A#4 E#4', [.5, .25, 2.25], [49, 46, 44])
    b.line('violin1', 'E#4 C#4', [1, 2], (48, 43))
    b.line('violin2', 'A4 A#4 E#4', [.5, .25, 2.25], [48, 46, 44])
    b.line('violin2', 'C#4 G#3', [1, 2], (47, 43))
    b.hold('viola', 'E#3', 46)
    b.hold('cello', 'G#2/C#2', 46)
    b.hold('harp2', 'Eb6/Eb5/Eb4', 51, 1.5, 1.5)
    b.hold('piccolo flute1', 'D#6/D#4', 44, 2.5, 1.5)

    b = s.bar(225, qpm=40, ramp=True)
    b.hold('piccolo flute1', 'D6/D4', 49, 2, 1)
    b.hold('harp1_harmonic', 'D6', 54, 1.5, 1.5)
    b.hold('harp2_harmonic', 'D5/D4', 53, 1.5, 1.5)
    _long_gliss(b, 'harp1', 'C#3', 'C#6', 'C#3 D3 E#3 F3 G#3 Ab3 B3', 2.5, .5, (53, 81))
    b.hold('horn1 horn2 horn3 horn4', 'D4/G#3/B3/E#3', 56, 2, 2.5)
    b.hold('viola_pizz', 'D4/B3/E#3/G#3', 54, .5, 2.5)
    b.hold('cello_pizz', 'C#3', 55, .5, 2.5)


def _pan(s):
    # The oboe's turn passes to the clarinet, one tone lower.
    rhythm = [.5, .25, .25, .75, .25, .25, .25, .25, .25]
    b = s.bar(226, 174, qpm=52, direction='Au mouvement')
    b.hold('piccolo flute1', 'C#6/C#4', 47, .5)
    b.line('oboe1_solo', 'C#6 B5 A5 G#5 F#5 G#5 F#5 C#5 G#4', rhythm, (77, 52))
    b.line('horn1 horn2 horn3 horn4', 'D#4/A3/B3/F#3 F#4/B3/D#4/A3',
           'eq', (69, 61), 1.5)
    b.hold('harp1', 'C#6', 83, .5)
    b.hold('harp2_harmonic', 'Db5/Db4/C#3', 64, 1.5)
    b.hold('contrabass', 'C#2', 78)

    b = s.bar(226, qpm=50, length=Q(25, 8), direction='Cédez très peu')
    b.line('flute1_solo', 'C#5 B4 F#4 E#4 F#4 A4 F#5',
           'eeelsst', [76, 70, 56, 53, 56, 64, 71])
    b.hold('oboe1_solo', 'F#4', 50, .5)
    b.line('bassoon1', 'D4 C#4', 'de', (56, 46))
    b.hold('horn1 horn2 horn3 horn4', 'G#4/D4/F#4/G#3', 55, .5)
    b.line('harp2', 'E3 G#5', 'st', (49, 59), 2.5)
    # Three upper pizzicati against two thirty-seconds.
    for desk, figure in (
            ('violin1_pizz', 'E4 A4 A4 F#5'), ('violin1_pizz', 'C#4 A4 A4 F#5'),
            ('viola_pizz', 'E3 C#4 A4 G#3/D#5')):
        b.run(desk, figure.split()[:-1], 2.5, .25, (51, 58))
        b.hold(desk, figure.split()[-1], 68, .125, 2.75)
    b.line('violin2', 'G#4/F#4 G4/F4 E4/D4 D#4/C#4 E4/C#4',
           [.5, .5, .5, .5, .75], [53, 48, 45, 44, 53])
    b.hold('violin2', 'C#5/G#4/A4/D#4', 66, .125, 2.75)
    b.line('cello', 'G#3/E2 E3/A2 B3/A#3/F#3/E3', [1.5, 1.25, .125], [55, 50, 63])
    b.hold('contrabass', 'E2', 56, .5)
    b.line('contrabass_pizz', 'E2 - A2', 'qeq', [54, 46, 43])
    # The short fermata belongs to the rest after the thirty-second.

    b = s.bar(226, qpm=52, direction='Au mouvement')
    b.line('flute1', 'E#4 F#4', 'qq', (54, 45))
    b.line('horn1', 'C#4 D4', 'ss', (48, 55), 2.5)
    b.hold('horn2 horn4', 'C4/F#3', 52, .5, 2.5)
    _long_gliss(b, 'harp1', 'F#3', 'F#5', 'F#3 Gb3 A3 B#3 C#4 D4 E#4', 2.5, .5, (50, 72))
    b.hold('violin2', 'E4/C#4', 52, 2)
    b.hold('cello', 'E3/A2', 54, 2)
    b.hold('cello_pizz', 'C4/F#3/A2/D2', 48, .5, 2.5)
    b.line('contrabass_pizz', 'A2 E2', 'ee', (54, 46))
    b.hold('contrabass', 'D2', 51, 3.5, 2.5)

    b = s.bar(226, qpm=51, ramp=True)
    b.line('clarinet1_solo', 'B5 A5 G5 F#5 E5 F#5 E5 B4 F#4', rhythm, (57, 45))
    b.line('horn1', 'D#4 E4 F#4', 'deq', (57, 64))
    b.hold('horn2', '~C4', 50)
    b.hold('horn3', 'E4', 55, 1, 2)
    b.line('horn4', '~F#3 G3 G#3', 'deq', (55, 51))
    b.hold('harp1', 'F#5', 75, 1.5)

    b = s.bar(227, qpm=44, ramp=True, direction='Cédez, pressez')
    b.line('oboe1 oboe2', 'F#4/E#4 G#4/B3 A4/E#4 B4/G#4 E5/C#5 G#5/E#5 C#6/A5',
           [.875, .0625, .0625, .125, .125, .125, .125], [44, 49, 53, 58, 61, 63, 65], 1.5)
    b.line('english_horn', 'E5 D5 A4 G#4', .5, (54, 44))
    b.hold('clarinet1', 'G4', 43, .5)
    b.hold('horn1 horn2 horn3 horn4', 'A4/B3/F#4/B3', 52, .5)
    b.line('violin2', 'B4/A4 A#4/G#4 G4/E#4 E#4', 'eeed', (54, 43))
    b.line('viola', 'F#4/B3 C#4/E#3', 'dd', (55, 46))
    b.line('cello', 'G2 G#2/C#2', 'dd', (55, 45))
    b.hold('contrabass', 'E2', 52, .5)

    b = s.bar(227, 175, qpm=56)
    b.hold('oboe1 oboe2', 'E#6/C#6', 61, .25)
    b.hold('violin1_pizz', 'E#6/C#6/G#5', 45, 1)
    b.hold('cello_pizz', 'C#4', 77, 1, 1.5)
    b.hold('contrabass', 'C#4', 72, 13.5, 1.5)
    b.hold('bassoon1', 'C#4', 84, 5.5, 2.5)
    b.hold('violin1', 'E6/D6', 87, .5, 2.5)
    b.hold('violin2', 'B5/G#5', 90, .5, 2.5)
    b.hold('viola', 'E5/D5', 89, .5, 2.5)

    for i in range(2):
        b = s.bar(227, qpm=53-i*2)
        if not i:
            b.hold('piccolo oboe1', 'C#7/C#6', 83, 3, 1.5)
            b.hold('harp1 harp2', 'Db7', 89, 1.5, 1.5)
            b.hold('harp1 harp2', 'C#6', 85, 1.5, 1.5)
        else:
            b.hold('piccolo oboe1', 'C#6/C#5', 72, .5, 1.5)
            b.hold('flute1 english_horn', 'C#6/C#5', 74, 2.5, 1.5)
            b.hold('harp1', 'Db6/C#5', 73, 1.5, 1.5)
        for desk, figure in (
                ('violin1', 'A5/G5 G5/F5 A5/G5 E6/D6'),
                ('violin2', 'E5/C#5 D5/B4 E5/C#5 B5/G#5'),
                ('viola', 'A4/G4 G4/F4 A4/G4 E5/D5')):
            if i:
                b.line(desk, figure.split()[:3], 'hee', [81, 74, 69])
            else:
                b.line(desk, figure, [2.25, .25, .25, .25], [88, 89, 92, 94])

    b = s.bar(227, qpm=49, ramp=True)
    b.hold('flute1', 'C#5', 63, .5, 1.5)
    b.hold('clarinet1 clarinet2', 'B4/A4', 64)
    b.hold('bassoon1 bassoon2', 'B3/A3', 64)
    b.hold('horn1 horn3', 'F#4/D#4', 61)
    b.hold('harp1', 'Db5/Db4', 62, 1.5, 1.5)
    b.hold('violin1', 'B4/A4', 65, .5)
    b.hold('violin2', 'F#4/D#4', 65, .5)
    b.hold('viola', 'B3/A3', 64, .5)
    b.hold('cello', 'C#5', 62, 6)

    b = s.bar(227, qpm=42, ramp=True, direction='Retenez')
    b.hold('clarinet1 clarinet2', 'C#5/B4', 59)
    b.hold('bassoon1 bassoon2', 'C#4/B3', 59)
    b.hold('horn1 horn3', 'G#4/E#4', 58)
    b.hold('harp1', 'Db4/Db3', 53, 1.5, 1.5)


def _pluck(b, desk, chord, velocity, at=Q(1, 2)):
    # Pizzicato, marked with the vertical arpeggio sign. The bass catches
    # the pulse. The bowing desk above it is independent of this one.
    chord = sorted({pitch(p) for p in chord.split('/')})
    for i, p in enumerate(chord):
        lag = Q(i, 96)
        b.hold(desk + '_pizz', p, velocity, 1 - lag, at + lag)


def _pan_pipe(s):
    # 176. The horn players exchange the stopped C sharp so each can breathe.
    # Dotted line over the opening 8va ends at the foot of printed 228.
    def pedal(page, qpm, v, number=None, *, raised=False):
        b = s.bar(page, number, qpm=qpm, meter='2/4', ramp=True,
                  direction='Très lent' if number == 176 else None)
        b.hold('harp2_harmonic', 'C#4', v, 1.5, .5)
        if number != 176:
            b.hold('contrabass_pizz', 'F#2', v, 1)
        b.hold('contrabass_pizz', 'C#2', v-2, .5, 1.5)
        b.hold('cello_pizz', 'C#4', v, 1, .5)
        if page == 228:
            strings = 'D5/F#4/C4 C5/D4/C4 A4/D4/C#4'
        elif raised:
            strings = 'D#5/F#4/C#4 D#5/C#5/D#4 A4/D#4'
        elif number == 177:
            strings = 'E5/C#5/E4 E5/A4/G4 A4/G#4/C#4'
        else:
            strings = 'E5/C#5/E4 E5/A4/F#4 A4/F#4/C#4'
        for desk, chord in zip(('violin1', 'violin1', 'viola'), strings.split()):
            _pluck(b, desk, chord, v)
        return b

    b = pedal(228, 34, 42, 176)
    b.line('clarinet1 clarinet2', 'C#5/B4 D5/B#4', 'ee', (53, 33))
    b.line('bassoon1 bassoon2', 'C#4/B3 D4/B#3', 'ee', (52, 32))
    b.line('horn1 horn3', 'G#4/E#4 A4/F#4', 'ee', (52, 33))
    b.hold('horn2', 'C#4', 48, 6.5, .5)
    b.hold('violin2', 'D5/C5', 36, 12, .5)
    b.hold('violin2', 'A4/F#4', 35, 20, .5)
    b.hold('viola', 'D4/C4', 38, 12, .5)
    b.hold('cello', 'C#3', 42, .5)
    b.hold('contrabass', '~C#4', 41, 1)
    b.hold('contrabass_pizz', 'F#2', 42, 1)
    b = pedal(228, 33, 41)

    b = pedal(228, 30, 40)
    b.run('flute1_solo', 'A5 B5 C#6 D6 E6 F#6 G#6 A6', 1.5, .5, (53, 64))

    b = pedal(228, 32, 41)
    b.hold('horn4', 'C#4', 51, 6.5, .5)
    b.line('flute1_solo', 'G#6 A6 F#6 E6', [1.25, .25, .25, .25], [61, 59, 54, 53])

    b = pedal(228, 34, 42)
    b.line('flute1_solo', 'G#6 A6 F#6 C#6 E6 F#6', [Q(7, 6)] + [Q(1, 6)]*5,
           [61, 61, 54, 50, 53, 56])

    b = pedal(228, 36, 42)
    b.line('flute1_solo', 'G#6 F#6 G#6 F#6 E#6 F#6 E#6 E6 F6 E6',
           [1.125, .125, .125, .125] + [Q(1, 12)]*6, (61, 54))

    b = pedal(229, 38, 43, raised=True)
    b.hold('horn2', 'C#4', 53, 9.5, .5)
    b.hold('violin2', 'D#5/C#5', 39, 4, .5)
    b.hold('viola', 'D#4/C#4', 40, 4, .5)
    b.line('flute1_solo', 'C#6 C#6 D#6 B5 A5', 'qssss', [57, 56, 60, 55, 53])

    b = pedal(229, 39, 42, raised=True)
    b.line('flute1_solo', 'C#6 D#6 C#6 B5 C#6 B5 A5 B5 A5 F#5 C#5',
           [Q(2, 3), Q(1, 6), Q(1, 6)] + [.125]*8, (59, 48))

    b = pedal(229, 33, 43)
    b.line('flute1_solo', 'C#5 F#5 E#5 E5 C#5', 'lssse', [49, 56, 57, 55, 51])
    b.hold('violin2', 'E5', 39, 5.5, .5)
    b.hold('violin2', '~C#5', 38, 5.5, .5)
    b.hold('viola', 'E4', 39, 5.75, .5)

    b = pedal(229, 31, 45)
    b.line('flute1_solo', '~C#5 C#5', [1, 2.5], (50, 51))

    b = pedal(229, 32, 54, 177)
    b.hold('violin2', '~A4', 43, 1.75, .5)
    b.hold('violin2', 'G4', 43, 1.75, .5)
    b.hold('flute1_solo', 'C#5', 73, .25, 1.75)

    def echo(qpm, v, chromatic, at=0):
        b = s.bar(230, qpm=qpm, ramp=True)
        b.hold('harp1', 'D4', v, 1.5, .5)
        b.hold('contrabass_pizz', 'F#2', v, 1)
        b.hold('contrabass_pizz', 'C#2', v-2, .5, 1.5)
        b.hold('cello_pizz', 'D4', v, 1, .5)
        _pluck(b, 'violin1', 'D4/B4/E5', v)
        _pluck(b, 'violin1', 'E4/D5/E5', v)
        _pluck(b, 'violin2', 'G#4/B4/E5' if chromatic else 'G4/B4/E5', v)
        _pluck(b, 'viola', 'D4/G#4' if chromatic else 'D4/G4', v)
        b.hold('viola', 'G#4' if chromatic else 'G4', v-5, 2.5 if not at else 2, at)
        return b

    b = echo(36, 76, False)
    b.line('flute1_solo', 'B4 E5 B4', 'sse', [76, 79, 73])
    b.hold('flute1_solo', '~B4', 70, 2, 1)
    b.line('horn2', '~C#4 D4', 'ee', (62, 73))
    b.hold('horn4', 'D4', 67, 8, .5)
    b.hold('violin2', 'E5', 65, 8.5)
    b.hold('violin2', 'D5', 65, 8, .5)
    b.hold('viola', 'B4', 65, 10)
    b.hold('cello', 'E4', 63, 8.5)

    b = echo(35, 59, True, .5)
    b.line('flute1_solo', 'B4 C#5 F#4 C#5', .25, (65, 55), 1)
    b = echo(33, 43, False, .5)
    b.run('flute1_solo', 'B4 F#5 E5', 0, .5, [51, 59, 57])
    b.line('flute1_solo', 'B4 B4 B4', [.75, .5, .25], [56, 54, 52], .5)

    # The same B accelerates through triplets, four, six and eight to the half-beat.
    b = echo(35, 52, True, .5)
    b.run('flute1_solo', '~B4 B4 B4', 0, .5, (51, 56), gate=Q(7, 8))
    for i, (n, v) in enumerate(((4, 57), (6, 64)), 1):
        b.run('flute1_solo', ['B4'] * n, .5*i, .5, (v, v+5), gate=Q(7, 8))
    b.run('flute1_solo', 'B4 B4 C#5 D5 E5 F#5 G#5 A5', 1.5, .5, (71, 85))

    b = s.bar(230, qpm=37, ramp=True)
    b.line('flute1_solo', 'B5 B5', 'sl', [85, 91])
    b.run('flute1_solo', 'A#5 B5 A#5', 1, .5, (86, 80))
    b.run('flute1_solo', 'G#5 A#5 G#5 E#5 F#5 E#5', 1.5, .5, (79, 75))
    b.hold('horn2', 'C#4', 77, 1.5, .5)
    b.hold('horn4', 'D#4', 73, .5, .5)
    b.hold('harp1_harmonic', 'D#5/Eb4', 84, 1.5, .5)
    b.hold('violin2', 'E#5/D#5', 76, 1.5, .5)
    b.hold('viola', '~G#4', 74, 1.5, .5)
    b.hold('cello', 'E#4', 76, 1.5, .5)
    b.hold('contrabass_pizz', 'F#2', 84, 1)
    b.hold('contrabass_pizz', 'C#2', 82, .5, 1.5)
    for desk, pitches in [('violin1', 'E#5/B4/D#4'), ('violin1', 'D#5/D#4'),
                           ('violin2', 'E#5/B4/E#4'), ('viola', 'G#4/D#4'),
                           ('cello', 'D#4')]:
        _pluck(b, desk, pitches, 84)


def _answer(s):
    # The flautist answers a third lower while the stopped horn and the
    # bowed semitones pass up to the next pair of harmonics in the left harp.
    solo = 'flute1_solo'

    def under(qpm, v, held, chromatic=False):
        b = s.bar(231, qpm=qpm, ramp=True)
        b.hold('contrabass_pizz', 'F#2', v, 1)
        b.hold('contrabass_pizz', 'C#2', v-2, .5, 1.5)
        if held:
            b.hold('harp2_harmonic', 'E4/Fb4', v, 1.5, .5)
            _pluck(b, 'violin1', 'G#5/A#4/E4' if chromatic else 'G5/A4/E4', v)
            _pluck(b, 'violin1', 'E5/A#4/G4' if chromatic else 'E5/A4/G4', v)
            _pluck(b, 'violin2', 'E#5/C#5/E4' if chromatic else 'E5/C#5/E4', v)
            _pluck(b, 'viola', 'E4', v)
            _pluck(b, 'cello', 'E4', v)
        else:
            b.hold('harp2_harmonic', 'D#4' if chromatic else 'D#4/Eb4', v, 1.5, .5)
            _pluck(b, 'violin1', 'F#5/A#4/D#4' if chromatic else 'E#5/A4/D#4', v)
            _pluck(b, 'violin1', 'D#5/D#4', v)
            _pluck(b, 'violin2', 'F#5/D#5/D#4' if chromatic else 'E#5/A4/D#4', v)
            _pluck(b, 'viola', 'D#4' if chromatic else 'B#4/D#4', v)
            _pluck(b, 'cello', 'D#4', v)
        return b

    b = under(36, 82, False)
    b.line(solo, 'D#5 G#5 D#5 E#5 A4 E#5', 'sslsss', [77, 78, 74, 78, 73, 75])
    b.hold('horn2', 'D4', 73, 4.5)
    b.hold('violin2', '~E#5', 72, 2.5)
    b.hold('violin2', '~D#5', 72, 4.5)
    b.hold('viola', '~B4/~G#4', 74, .5)
    b.hold('viola', 'B#4/A4', 69, 2, .5)
    b.hold('cello', '~E#4', 73, 2.5)

    b = under(35, 75, False, True)
    b.run(solo, 'D#5 G#5 F#5', 0, .5, [74, 80, 75])
    b.line(solo, 'D#5 E#5 D#5 A#4', 'lsss', [73, 72, 67, 63], .5)
    b.hold('violin2', 'F#5', 67, 2, .5)
    b.hold('viola', 'C#5/A#4', 67, 2, .5)
    b.hold('cello', 'F#4', 66, 2, .5)

    b = under(32, 42, True)
    b.data['direction'] = 'Retenu légèrement'
    b.line(solo, '~A#4 D#5 A#4', [.25, .25, 1.5], [64, 63, 54])
    b.hold('horn2', 'E4', 54, .5, .5)
    b.hold('horn4', 'E4', 43, 5.5, .5)
    b.hold('violin2', 'G5', 39, 4, .5)
    b.hold('violin2', 'E5', 40, 5.5, .5)
    b.hold('viola', 'A4', 38, 6)
    b.hold('viola', 'C5', 39, 4, .5)
    b.hold('cello', 'G4', 39, 4, .5)

    b = under(33, 55, True)
    b.hold(solo, '~A#4', 50, .5)
    b.line(solo, 'A#4 B#4', [.5, .25], (53, 58), .75)
    b.run(solo, 'D#5 C#5 B#4', 1.5, .5, (62, 55))

    b = under(30, 52, True, True)
    b.data['direction'] = 'Rallentissez'
    b.line(solo, 'B#4 A#4 B#4 C#5 D#5 E5 F#5 G#5 A#5',
           [.25, .875, .125, .125, .125, .125, .125, .125, .125], (58, 49))
    b.hold('violin2', 'G#5', 51, 1.5, .5)
    b.hold('viola', 'C#5', 51, 1.5, .5)
    b.hold('cello', 'G#4', 50, 1.5, .5)

    # 178. The fast line continues through the accented wind chord.
    b = s.bar(232, 178, qpm=33, ramp=True, direction='Au mouvement')
    b.line(solo, 'D6 Eb6 C6 Bb5', [1.25, .25, .25, .25], (41, 55))
    b.hold('violin1', 'G4/Eb4', 36, 2.25, .5)
    b.hold('viola', 'C4/Bb3', 37, 2, .5)
    b.hold('cello', 'C2', 37, 2, .5)
    b.hold('contrabass', 'C2', 38, 1, .5)

    b = s.bar(232, qpm=34, ramp=True)
    b.line(solo, 'D6 Eb6 C6 G5 Bb5 C6', [Q(7, 6)] + [Q(1, 6)]*5, (59, 73))
    b.hold('clarinet1', 'A#3', 61, 2, .5)
    b.hold('bassoon1 bassoon2', 'Eb4/C4', 56, 2.25, .5)
    b.hold('violin2_pizz', 'G4/Bb3/Eb4/C4', 76, 1, .5)
    b.hold('viola', 'G5', 52, 2, .5)
    b.hold('cello', 'G4', 53, 2, .5)
    b.hold('contrabass_pizz', 'C3', 75, 1, .5)

    b = s.bar(232, qpm=35, ramp=True)
    b.line(solo, 'D6 C6 Bb5 Ab5 Gb5 Eb5', [Q(7, 6)] + [Q(1, 6)]*5, (86, 51))
    b.hold('oboe1 oboe2 english_horn', 'Ab5/Gb5/C5', 91, .5, .5)
    b.hold('clarinet1 clarinet2', 'Bb4/Ab4', 90, .5, .5)
    b.hold('horn1 horn2 horn3 horn4', 'Gb4/C4/Eb4/Bb3', 76, 3.5, .5)
    b.hold('violin1_pizz', 'Ab5/C5/Eb4/Gb5/Ab4/B3', 88, 1, .5)
    b.hold('violin2_pizz', 'Eb5/Gb4/Bb3/Bb4/B3', 87, 1, .5)
    b.hold('viola', 'F5', 86, .5, .5)
    b.hold('cello', 'F4', 86, .5, .5)

    b = s.bar(232, qpm=28, ramp=True, direction='Retenu')
    b.run(solo, 'Bb4 Ab4 Bb4 C5 Eb5 Gb5', 0, 1, (53, 62))
    b.run(solo, 'Ab5 Bb5 C6', 1, 1, (65, 52), gate=Q(15, 16))


def _reeds(s):
    def trill(b, span, count, start, end):
        # Lean on the main note. As the phrase gathers strength,
        # let the fingers speed up, then relax with the diminuendo.
        v = gradient((start, end), count)
        weights = [205 - value + (6 if i % 2 == 0 else -6) for i, value in enumerate(v)]
        lengths = [Q(span)*w / sum(weights) for w in weights]
        b.line('flute1_solo', ['D#6', 'E#6']*(count//2)+['D#6']*(count%2),
               lengths, v)

    # 179. Flute I trills on the high D sharp. Each time she lets go,
    # flute II comes back up to meet her on the next entrance.
    pedals = 'C#2 Db2 Eb2 F#2 Gb2 A#2 Bb2'
    for i in range(2):
        b = s.bar(233, 179 if i == 0 else None, qpm=33, direction='Au mouvement')
        if i:
            b.hold('flute2', 'D#6', 59, .25)
        trill(b, 2, 46, 42, 67)
        b = s.bar(233, qpm=34, ramp=True, direction='Pressez')
        trill(b, .9375, 21, 70, 99)
        b.hold('flute1_solo', 'F#6' if i else 'E#6', 93, .0625, .9375)
        scale = ('F#6 E6 C#6 A5 F#5 E5 C#5 A4 G4 A4 C#5 E5 F#5 A5 C#6 F#6' if i else
                 'F6 D6 C6 A5 F5 D5 C5 A4 F4 A4 C5 D5 F5 A5 C6 F6')
        b.run('flute2', scale, 1, 1, (97, 45))
        b.hold('horn1', 'C#4', 65)
        top = 'F#6' if i else 'C#6'
        _long_gliss(b, 'harp1', 'C#2', top, pedals, 0, 1, (85, 95))
        b.hold('harp1', top, 102, .5, 1)
        b.hold('harp2', 'C#4/Db4', 93, 1, 1)
        b.line('violin1', 'D#5/C#5 F#5/E5' if i else 'D#5/C#5 E#5/D5', 'qq', (51, 77))
        b.line('violin1', 'A#4/F#4 C#5/A4' if i else 'A#4/F#4 B#4/A4', 'qq', (50, 75))
        b.line('violin2_pizz', 'D#5/F#4 A5/C#5/E4' if i else 'D#5/F#4 A5/C5/D4',
               'qq', (56, 89))
        b.line('violin2_pizz', 'C#5/D#4 E5/A4/G#4' if i else 'C#5/D#4 F5/A4/F4',
               'qq', (54, 90))
        b.line('viola', 'D#4 G4/E4' if i else 'D#4 E#4', 'qq', (49, 77))
        b.line('viola_pizz', 'A#4/C#4 F#5/A4/C#4' if i else 'A#4/C#4 D5/D4',
               'qq', (55, 86))
        b.line('cello_pizz', 'C#4/F#3/A#2/C#2 C#4', 'qq', (53, 85))
        b.hold('contrabass_pizz', 'C#2', 52, 1)

    # The third trill stays up for three more measures.
    b = s.bar(234, qpm=33, direction='Au mouvement')
    b.hold('flute2', 'D#6', 57, .25)
    trill(b, 2, 46, 44, 96)

    b = s.bar(234)
    trill(b, 2, 46, 98, 73)
    b.line('piccolo', 'C#6 C#7 - C#6 C#7', 'sssss', [88, 86, 0, 76, 75], gate=Q(2, 3))
    b.line('harp1', 'Db6 Db7 Db6 Db7', 'sesq', [91, 89, 77, 76])
    b.line('harp2', 'Db5 Db6 Db5 Db6', 'sesq', [86, 86, 72, 71])
    b.line('harp1', 'Bb5/Gb5/Eb5/Db5 Bb5/Gb5/Eb5/Db5', 'ls', (89, 73))
    b.line('harp2', 'Bb4/Gb4/Eb4/Db4 Bb4/Gb4/Eb4/Db4', 'ls', (86, 72))
    b.line('violin1_pizz', 'C#5 C#6 C#5 C#6', 'sesq', [90, 89, 77, 76])
    b.line('violin1_pizz', 'A#5/C#5/D#4 A#5/C#5/D#4', [.5, .25], (88, 74))
    b.line('violin2_pizz', 'F#5/A#4/B3/D#5/F#4 F#5/A#4/B3/D#5/F#4', [.5, .25], (89, 76))
    b.hold('viola_pizz', 'C#4', 88, 1)
    b = s.bar(234)
    trill(b, 2, 46, 72, 49)
    b.line('piccolo', 'C#6 C#7', 'ss', (57, 54), gate=Q(2, 3))
    b.line('harp1', 'Db6 Db7', 'ss', (56, 54))
    b.hold('harp1', 'Bb5/Gb5/Eb5/Db5', 55, 1)
    b.hold('violin1_pizz', 'C#6/D#5/A#5/C#5', 55, 1)

    b = s.bar(234)
    trill(b, 1.5, 34, 48, 43)
    b.run('flute1_solo', 'D#6 D6 C#6 B#5 C#6 Cx6 D#6 E6', 1.5, .5, (48, 81))


def _shimmer(b, second):
    # Celesta, the two divisi playing the same harmony an octave below
    # (tremolo in the first desks, separate strokes in the seconds).
    chords = (['C#6/Fx5/D#5/A#4', 'B5/Fx5/C#5/A4', 'B5/E#5/C#5/G#4', 'A5/E#5/B4/G4'],
              ['A5/D#5/B4/F#4', 'G5/D#5/A4/F4', 'G5/C#5/A4/E4', 'G#5/C#5/G#4/E4'])[second]
    levels = (75, 55) if second else (88, 76)
    b.line('celesta', chords, .5, levels, shift=12, gate=Q(3, 5))
    b.line('violin2', chords, .5, levels, gate=Q(4, 5))
    for i, (v, chord) in enumerate(zip(gradient(levels, 4), chords)):
        b.roll('violin1', chord, i*.5, .5, 4, (v-1, v-9))


def _vigour(s):
    solo = 'flute1_solo'

    def splash(b):
        b.line(solo, 'E#6 E#6 G6 E6 D#6 D#6 F6 D6', .25, (88, 75), gate=Q(9, 10))
        b.hold('flute2', 'E#6', 77, .25)
        b.hold('drums', 49, 41, 2)
        b.hold('drums', 81, 57, 2)
        _shimmer(b, False)

    def fall(b):
        b.line(solo, 'C#6 C#6 E#6 B#5 B5 B5 D#6 G#5', .25, (74, 53), gate=Q(9, 10))
        _shimmer(b, True)

    def scale(b, notes, upper, levels):
        start = notes.split()[0]
        b.hold('flute2', start, levels[0], .25)
        b.run(solo, notes, 0, 1, (levels[0], levels[0] + (levels[1] - levels[0])//2))
        b.run(solo, upper, 1, 1, (sum(levels)//2, levels[1]))

    def horns(b, chord, strength):
        b.hold('horn1 horn2 horn3 horn4', chord, strength)

    def snap(b, at, v, *voices):
        for part, chord in zip(('violin1', 'violin2', 'viola', 'cello', 'contrabass'), voices):
            if chord:
                _pluck(b, part, chord, v, at)

    b = s.bar(234, 180, qpm=132, direction='Vif')
    splash(b)
    b = s.bar(235)
    fall(b)

    b = s.bar(235)
    scale(b, 'B#4 C#5 D#5 E#5 Fx5 G#5 A#5', 'B#5 C#6 D#6 E#6 Fx6 G#6 A#6', (50, 82))
    horns(b, 'B4/E4/G4/Db4', 43)
    b.hold('violin1', 'B#4/Fx4/E#4/C#4', 55, .5)
    low = ('C5/G4/G3/F4', 'Db4/G3/Bb2/Eb2', 'Eb2')
    snap(b, 0, 54, '', '', *low)
    snap(b, 1, 56, 'C6/Db5/F4/F5/G4/G3', 'G5/G4/G3/C5/Db4')

    b = s.bar(235)
    scale(b, 'B6 A6 G6 F6 E6 D6 C6', 'B5 A5 G5 F5 E5 D5 C5', (91, 57))
    horns(b, 'B4/E4/G4/C4', 65)
    snap(b, 0, 88, 'B5/C5/E4/E5/C#5/G4/A3', 'G5/B4/C4/B5/C5/E4')
    snap(b, 1, 75, '', '', 'B4/G4/G3/E4', 'C4/E3/A2', 'A2')

    b = s.bar(235)
    scale(b, 'A#4 B4 C#5 D#5 E#5 F#5 G#5', 'A#5 B5 C#6 D#6 E#6 F#6 G#6', (53, 81))
    horns(b, 'Bb4/Eb4/F4/Cb4', 52)
    snap(b, 0, 52, '', '', 'A#4/D#4/B3/E#3', 'B3/E#3/G#2/C#2', 'C#2')
    snap(b, 1, 54, 'A#5/B4/E#4/E#5/B4/D#4', 'D#5/A#4/B3/B4/E#4/G#3')

    b = s.bar(236)
    scale(b, 'A6 G6 F6 E6 D6 C6 Bb5', 'A5 G5 F5 E5 D5 C5 Bb4', (91, 55))
    horns(b, 'A4/D4/F4/Bb3', 64)
    snap(b, 0, 86, 'A5/Bb4/D4/F#5/A4', 'D5/F4/G3/A5/A4/D4')
    snap(b, 1, 75, '', '', 'A4/F4/A3/D4/Bb3', 'Bb3/D3/G2', 'G2')

    b = s.bar(236)
    scale(b, 'Gx4 A#4 B4 C#5 D#5 E#5', 'Fx5 G#5 A#5 B5 C#6 D#6', (57, 90))
    b.hold('horn1 horn2 horn3 horn4', 'F4/Db4/Eb4/A3', 58, 2.5)
    snap(b, 0, 55, '', '', *low)
    _long_gliss(b, 'harp1', 'F3', 'F6', 'F3 G#3 Ab3 B3 C#4 Db4 Eb4', 0, 2, (52, 92))

    b = s.bar(236, 181)
    b.hold('harp1', 'F6', 92, .5)
    splash(b)
    b = s.bar(236)
    fall(b)

    b = s.bar(237)
    scale(b, 'G#5 F5 E5 D#5 C5 B4', 'A#4 G#4 F4 E4 D#4 C4', (52, 91))
    horns(b, 'B4/E4/G4/C4', 44)
    b.hold('violin1', 'D5/C5/B4/G4/E4', 53, .5)
    snap(b, 0, 54, '', 'B5/C5/E4/E5/C#5/G4/A3', '', '', 'G3')
    snap(b, 1, 75, '', '', 'B4/G4/G3/E4', 'C4/E3/A2', 'A2')

    b = s.bar(237)
    scale(b, 'D#4 E#4 F#4 G#4 A#4 B4', 'C#5 D#5 E#5 F#5 Fx5 G#5', (97, 53))
    horns(b, 'Bb4/Eb4/Gb4/Db4', 64)
    snap(b, 0, 87, '', '', 'A#4/D#4/A#3/C#4/F#3', 'F#4/A#3/C#3/F#2', 'F#2')
    snap(b, 1, 76, 'A#5/C#5/D#4/F#5/A#4/C#4', 'D#5/F#4/G#3/A#5/C#5/D#4', '', '', 'F#3')

    b = s.bar(237)
    scale(b, 'A5 G5 F5 E5 D5 C5', 'Bb4 A4 G4 F4 E4 D4', (51, 95))
    horns(b, 'A4/D4/F4/Bb3', 50)
    snap(b, 0, 53, 'A5/Bb4/D4/F5/A4', 'D5/D4/G3/A5/A4', '', '', 'G3')
    snap(b, 1, 79, '', '', 'A4/F4/A3/D4/Bb3', 'Bb3/D3/G2', 'G2')

    b = s.bar(237, ramp=True)
    scale(b, 'C#4 D#4 E4 F#4 G#4 A#4', 'B4 C#5 D#5 E5 F#5 G#5 A#5', (101, 57))
    b.hold('horn1 horn2 horn3 horn4', 'Ab4/Db4/F4/Cb4', 60, 2.5)
    snap(b, 0, 90, '', '', 'G#4/B3/E3/C#4', 'E4/G3/B2/E2', 'E2')
    snap(b, 1, 80, 'G#5/B4/C#4/E5/E#4/G#3', 'E5/G#4/B3/C#5/E4/G#3', '', '', 'F3')


def _pursuit(s):
    # 182. The same courtship gesture twice, against two different bass notes.
    reeds = 'oboe1 oboe2 english_horn clarinet1 clarinet2 bassoon1'
    strings = 'violin1 violin2 viola cello'
    first = 'G#5/E5/Gb4/D#5/B4/E4'
    second = 'F#5/E5/Fb4/C#5/A#4/E4'

    def divided(b, at, v, *chords):
        for part, chord in zip(strings.split(), chords):
            b.hold(part, chord, v, 1, at)

    for j in range(4):
        b = (s.bar(238, 182, qpm=142, direction='Un peu plus animé') if j == 0
             else s.bar(238, qpm=142 + j, ramp=True))
        v = 53 + j * 2
        divided(b, 0, v, 'G#5/E5', 'D#5/B4', 'G#4/E4')
        b.hold('flute2', 'B5', v, .25)
        if j % 2 == 0:
            b.line('flute1_solo', 'B5 B5 A#5 B5 C#6 C#6 D#6 C#6', .25,
                   [68, 57, 65, 60, 68, 63, 71, 66], gate=Q(7, 8))
            b.hold(reeds, first, v, .5)
            b.hold(reeds, second, v, .5, 1)
            divided(b, 1, v, 'F#5/E5', 'C#5/A#4', 'F#4/E4')
        else:
            b.hold('flute1', 'B5', v, .25)
            b.run('piccolo', 'B5 C#6 D#6 E6 F#6 G#6 A#6 B6', 0, 1, (61, 89))
            b.hold('piccolo', 'C#7', 93, .5, 1)
            b.hold(reeds, first, v + 12, 1)
            b.hold(reeds, 'C#6/A#5/B4/F#5/D#5/B3' if j == 1 else 'C#6/A#5/B4/G#5/E#5/A#3', 91, .5, 1)
            _long_gliss(b, 'harp1', 'Cb5', 'Db7', 'Cb5 Db5 Eb5 Fb5 Gb5 Ab5 Bb5', 0, 1, (62, 90))
            b.hold('harp1', 'Db7', 91, .5, 1)
            b.hold('drums', [81], 85, .5, 1)
            b.hold('drums', [49], 77, .5, 1)
            if j == 1:
                divided(b, 1, 87, 'A#5/C#5/D#4/C#6/D#5/F#4', 'C#6/D#5/F#4/F#5/A#4/B3', 'D#5/D#4', 'B3')
            else:
                divided(b, 1, 92, 'C#6/E#5/G#4/A#5/C#5/E#4', 'G#5/A#4/C#4/C#6/E#5/G#4', 'C#5/C#4', 'A#3')

    # 183. A single stopped note continues under the ascending second-inversion chords.
    winds = 'flute1 flute2 oboe1 oboe2 clarinet1 clarinet2'
    b = s.bar(239, 183, qpm=148, ramp=True, direction='En animant toujours davantage')
    b.hold('horn1', 'G4', 86, 11.5)
    for j in range(4):
        if j:
            b = s.bar(239, qpm=148 + 4 * j, ramp=True)
        v = 76 + j
        b.hold('drums', [54], 71, .5)
        b.hold(winds, 'F6/E6/B5/A5/F5/D5', v, Q(41, 100))
        b.hold('harp2', 'F6/D6/A5/G4', v, 1)
        divided(b, 0, v, 'B5/A5', 'F5/D5', 'G4')
        b.line('piccolo', 'D7 D7 C#7 D7', .25, [v, v-7, v+1, v-3], gate=Q(4, 5))
        if j % 2 == 0:
            b.line('piccolo', 'E7 E7 F7 E7', .25, (v+7, v), 1, gate=Q(4, 5))
            b.hold(winds, 'F6/D#6/A#5/G#5/F5/C#5', v, Q(41, 100), 1)
            b.hold('drums', [54], 72, .5, 1)
            b.hold('harp2', 'E6/C#6/Bb5/G4', v + 3, 1, 1)
            divided(b, 1, v, 'A#5/G#5', 'F5/C#5', 'G4')
        else:
            b.line('piccolo', 'B6 B6 A6 B6', .25, [96, 82, 80, 78], 1, gate=Q(4, 5))
            b.hold(winds, 'D#6/B5/G5/F5/C#5/B4', 94, Q(9, 20), 1)
            b.hold('alto_flute english_horn bassoon1', 'D5/Eb5/G4', 91, Q(9, 20), 1)
            b.hold('drums', [81], 86, .5, 1)
            b.line('drums', [[40], [40]], .25, (85, 91), .5)
            b.hold('drums', [54], 87, .5, 1)
            b.hold('harp1', 'Bb5/Eb5/Bb4', 88, 1, 1)
            b.hold('harp2', 'C#6/Bb5/G5/F5/C#5/Bb4/G4', 91, 1, 1)
            divided(b, 1, 92, 'G5/D#5/F5/C#5', 'G5/Eb5/G4/Bb4', 'Eb5/G4/Bb4', 'G4')

    b = s.bar(239, qpm=166, ramp=True)
    b.line('piccolo', 'D7 D7 C#7 D7 E7 E7 D7 E7', .25, (79, 89), gate=Q(4, 5))
    b.hold(winds, 'F6/E6/B5/A5/F5/D5', 78, Q(11, 25))
    b.hold(winds, 'G6/E6/C#6/B5/G5/E5', 87, Q(9, 20), 1)
    b.line('alto_flute english_horn bassoon1', 'B4/Cb5/G4 C#5/Db5/G4', 1, (79, 88), gate=Q(2, 5))
    b.line('harp2', 'F6/D6/B5/A5/D5/B4/G4 G6/E6/C#6/B5/E5/C#5/G4', 1, (81, 89))
    divided(b, 0, 78, 'B5/A5', 'F5/D5', 'B4/A4', 'G4')
    divided(b, 1, 87, 'C#6/B5', 'G5/E5', 'C#5/B4', 'G4')
    b.line('drums', [[81, 40, 54]] * 2, 1, (78, 87), gate=Q(1, 2))

    b = s.bar(240, qpm=172, length=Q(9, 4), direction='Très court')
    b.line('piccolo', 'F7 F7 E7 F7 G7 G7 F7 G7', .25, (88, 106), gate=Q(4, 5))
    b.hold(winds, 'Ab6/F6/D6/C6/Ab5/Gb5', 94, Q(11, 25))
    b.hold(winds, 'Bb6/G6/Eb6/Db6/Bb5/Ab5', 106, Q(9, 20), 1)
    b.line('alto_flute english_horn bassoon1', 'C5/D5/G4 Db5/Eb5/G4', 1, (93, 104), gate=Q(2, 5))
    b.line('harp2', 'Ab6/F6/D6/F5/D5/Bb4 Bb6/G6/Eb6/Bb5/G5/Eb5', 1, (91, 105))
    b.hold('harp1', 'Bb5/D5/Bb4/Db5/Ab4', 101, 1, 1)
    b.line('drums', [[81, 40, 54]] * 2, 1, (90, 101), gate=Q(1, 2))
    b.hold('drums', [49], 81, .5, 1)
    divided(b, 0, 94, 'D6/C6', 'Ab5/F5', 'D5/C5', 'G4')
    divided(b, 1, 105, 'Eb6/G5/Bb4/Db6/Ab4', 'Bb5/Db5/G4/G5/Eb5', 'Eb5/Db5', 'G4')


def _languor(s):
    # 184. Each flute leaps an octave on the third triplet. The harp
    # crosses the bar in the space between two successive leaps.
    def octaves(b, part, first, second, levels):
        p, q = pitch(first), pitch(second)
        b.run(part, [p, p, p+12, q, q, q+12], 0, 2, levels)

    def colour(b, root, high, chord, harp, harmonics, horn=False):
        v = 45
        b.line('contrabass', [root, high], 1, [v, v+11])
        b.hold('violin2', chord[0], v, 4)
        b.hold('viola', chord[1], v, 4)
        b.hold('cello', chord[2], v, 4)
        b.hold('violin1', chord[3], v+12, 3, 1)
        b.hold('violin2', chord[4], v+12, 3, 1)
        if horn:
            b.hold('horn1', 'E4', 54, 1, 1)
        b.run('harp1', harp, 1, 1, (75, 66) if horn else (62, 55))
        b.line('harp2_harmonic', harmonics, 1, 45, 1, shift=12)

    def left(page, a, z, levels, bass, horn=False, part='flute1_solo'):
        b = s.bar(page)
        octaves(b, part, a, z, levels)
        b.run('harp1', 'F#4 A#4 F#5' if part == 'flute2_solo' else 'E4 G#4 E5', 0, 1, (65, 54))
        b.hold('contrabass', bass, 50, 1, 1)
        if horn:
            b.line('horn1', 'C#4 G#3', 1, (48, 40))

    e = ('D4', 'G#4/G#3', 'C3/C2', 'E5/G#4', 'E4')
    c = ('B3', 'E4/G#3', 'C3/F2', 'E5/B4', 'G#4')
    active = [60, 64, 72, 63, 60, 55]
    release = [61, 56, 55, 52, 50, 47]
    b = s.bar(240, 184, qpm=132, direction='Au premier mouvement, avec un peu plus de langueur')
    octaves(b, 'flute1_solo', 'G#5', 'E5', active)
    colour(b, 'C2', 'C3', e, 'C3 G#3 D4', 'Fb4/Eb5/Fb5')
    left(240, 'B4', 'G#4', release, 'C3')
    b = s.bar(240)
    octaves(b, 'flute1_solo', 'G#4', 'E5', active)
    colour(b, 'F2', 'C3', c, 'B2 G#3 B3', 'Fb4/Eb5/Ab5', True)
    left(240, 'G#4', 'C#5', release, 'C3', True)
    b = s.bar(240)
    octaves(b, 'flute1_solo', 'G#5', 'E5', active)
    colour(b, 'C2', 'C3', e, 'C3 G#3 D4', 'Fb4/Eb5/Fb5')
    left(241, 'B4', 'G#4', release, 'C3')
    b = s.bar(241)
    octaves(b, 'flute1_solo', 'G#4', 'E5', active)
    colour(b, 'F2', 'C3', c, 'B2 G#3 B3', 'Fb4/Eb5/Ab5', True)
    left(241, 'G#4', 'C#5', release, 'C3', True)

    # 185. Second flute, one tone higher. The celesta joins the string harmonics.
    b = s.bar(241, 185, qpm=140, ramp=True, direction='Animez un peu')
    octaves(b, 'flute2_solo', 'A#5', 'F#5', [74, 78, 84, 76, 69, 65])
    b.line('contrabass', 'D2 D3', 1, (52, 64))
    b.hold('violin1', 'A#4', 52, 4)
    b.hold('violin2', 'E4/A#3', 54, 4)
    b.hold('cello', 'D3/D2', 51, 4)
    b.hold('violin1', 'F#4', 75, 3, 1)
    b.hold('viola', 'F#5/A#4', 72, 3, 1)
    b.hold('celesta', 'F#6/A#5/F#5', 63, 3, 1)
    b.run('harp1', 'D3 A#3 E4', 1, 1, (79, 69))
    b.line('harp2_harmonic', 'Gb4/Eb5/Gb5', 1, 49, 1, shift=12)
    left(241, 'C#5', 'A#4', (69, 51), 'D3', part='flute2_solo')

    b = s.bar(241, qpm=144, ramp=True)
    octaves(b, 'flute2_solo', 'A#4', 'F#5', [65, 73, 76, 73, 70, 66])
    b.line('contrabass', 'G2 D3', 1, (53, 66))
    b.hold('violin1', 'F#4', 53, 4.5)
    b.hold('violin2', 'C#4/A#3', 56, 4)
    b.hold('cello', 'D3/G2', 52, 4)
    b.hold('violin1', 'A#4', 74, 3, 1)
    b.hold('viola', 'F#5/C#5', 73, 3, 1)
    b.hold('celesta', 'F#6/C#6/A#5', 61, 3, 1)
    b.run('harp1', 'D3 A#3 C#4', 1, 1, (79, 69))
    b.line('harp2_harmonic', 'Gb4/Ab5/Bb5', 1, 49, 1, shift=12)
    b.hold('bassoon1_solo', 'F#4', 78, 1, 1)
    b = s.bar(242, qpm=146, ramp=True)
    octaves(b, 'flute2_solo', 'D#5', 'A#4', (67, 56))
    b.run('harp1', 'F#4 A#4 F#5', 0, 1, (65, 54))
    b.line('bassoon1_solo', 'D#4 G#3', 1, (69, 55))
    b.hold('contrabass', 'D3', 56, 1, 1)


    # 186. The little triplets give way to a whirl in semiquavers.
    b = s.bar(242, 186, qpm=148, ramp=True, direction='En animant toujours')
    octaves(b, 'flute1_solo', 'C#5', 'D#5', (61, 69))
    b.hold('horn1 horn2 horn4', 'G4/C#4/G3', 49, 8)
    b.hold('horn3', 'C#4', 43)

    b.hold('violin2', 'G3', 43, .5)
    b.hold('cello', 'C#2', 50, 4.5)
    b.hold('contrabass', 'D#2', 47, 1)
    b.line('violin1_pizz violin2_pizz', 'C#5/C#4 D#5/D#4', 1, (56, 61))
    b.line('viola_trem', 'C#4 D#4', 1, (47, 54))

    b = s.bar(242, qpm=152, ramp=True)
    b.run('drums', [51]*6, 0, 2, (33, 38))
    octaves(b, 'flute1_solo', 'E#5', 'Fx5', (71, 79))
    b.hold('horn3', 'D#4', 53)
    b.line('violin1_pizz violin2_pizz', 'E#5/E#4 Fx5/Fx4', 1, (63, 72))
    b.line('viola_trem', 'E#4 Fx4', 1, (59, 64))

    b = s.bar(242, qpm=156, ramp=True)
    b.run('drums', [51]*6, 0, 2, (41, 46))
    b.run('flute1_solo', 'A5 A5 A5 A#5 A#5 A#5', 0, 2, (78, 88), gate=Q(6, 7))
    b.line('piccolo', 'A6 A#6', [1, .5], (77, 89), .5)
    b.line('celesta', 'A6 A#6', [1, .5], (60, 74), .5)
    b.line('celesta', 'A5 A#5', 1, (64, 72))
    b.hold('horn3', 'E4', 64)
    b.hold('contrabass', 'D#2', 59, 4)
    b.line('violin1_pizz', 'A5 A#5', 1, (77, 85))
    b.line('violin1_pizz', 'A4 A#4', 1, (77, 85))
    b.hold('violin2_trem', 'E#5', 54)
    b.line('violin2_trem', 'A4 A#4', 1, (55, 63))
    b.hold('viola_trem cello_trem', 'D#5/E4', 58)
    b.hold('viola', 'A4', 57, .5)

    b = s.bar(242, qpm=160, ramp=True)
    b.run('drums', [51]*6, 0, 2, (49, 54))
    b.run('flute1_solo', 'B5 B5 B5 B#5 B#5 B#5', 0, 2, (87, 79), gate=Q(6, 7))
    b.line('piccolo', '~A#6 B6 B#6', 'eqe', (86, 79))
    b.line('celesta', '~A#6 B6 B#6', 'eqe', (74, 68))
    b.line('celesta', 'B5 B#5', 1, (72, 65))
    b.hold('horn3', 'F4', 58)
    b.line('violin1_pizz', 'B5 B#5', 1, (80, 72))
    b.line('violin1_pizz', 'B4 B#4', 1, (78, 71))
    b.hold('violin2_trem', 'F5', 61)
    b.line('violin2_trem', 'B4 B#4', 1, (68, 76))
    b.hold('viola_trem cello_trem', 'G4/F4', 69)

    def whirl(b, notes, levels, strings, reeds, arpeggios):
        b.line('piccolo', notes, .25, levels, shift=12)
        b.line('flute1 flute2', notes, .25, levels)
        b.line('celesta', notes, .25, levels, shift=12)
        b.line('celesta', notes, .25, levels)
        b.line('oboe1 oboe2 clarinet1 clarinet2', [x for r in reeds for x in (r, r)], .5, levels)
        for part, notes in zip(('violin1', 'violin2_trem', 'viola_trem', 'cello_trem'), strings):
            b.line(part, notes, 1, levels)
        b.line('harp1', arpeggios, 1, levels)
        b.line('harp1', arpeggios, 1, levels, shift=12)
        b.run('drums', [40]*10, 0, 2, tuple(v - 26 for v in levels))

    b = s.bar(242, qpm=164, ramp=True)
    b.run('drums', [51]*6, 0, 2, (57, 62))
    b.hold('alto_flute english_horn bass_clarinet bassoon1', 'E5/C#5/D3/D#3', 82, 4)
    b.hold('horn1 horn2 horn3 horn4', 'G4/C#4/F4/A3', 81, 4)
    b.hold('contrabass_trem', 'D#3', 78, 4)
    whirl(b, 'C#6 D6 C#6 D6 D#6 E6 D#6 E6', (78, 89),
          ('G5/C#5/E5 A5/C#5/G5/A4', 'G5/C#5 A5/E5', 'A4/E4 C#5/G4', 'C#4/A3 E4/C#4'),
          ('G5/E5/C#5/A4', 'A5/G5/E5/C#5'), 'C#5/A4/G4/E4 E5/C#5/A4/G4')

    b = s.bar(243, qpm=168)
    b.run('drums', [51]*6, 0, 2, (65, 74))
    whirl(b, 'E#6 F#6 E#6 F#6 Fx6 G#6 Gx6 A#6', (90, 105),
          ('C#6/E5/G5/C#5 E6/G5/A5/C#5', 'C#6/G5 A5/E6', 'F5/A4 A5/C#5', 'G4/E4 A4/G4'),
          ('C#6/A5/G5/E5', 'E6/C#6/A5/G5'), 'F5/D5/C#5/A4 A5/G5/E5/C#5')

    # 187. The piccolo, flute and alto flute hand off one continuous run.
    b = s.bar(243, 187, qpm=126, ramp=True, direction='Moins animé')
    b.hold('drums', [81, 54], 101, .5)
    b.hold('drums', [49, 40], 86, .5)
    b.hold('oboe1 oboe2 english_horn clarinet1 clarinet2 bass_clarinet bassoon1',
           'E6/D6/Db5/B5/G5/G#3/E#3', 103, .5)
    b.hold('horn1 horn2 horn3 horn4', 'G#4/E4/E4/B3', 107, .5)
    b.hold('harp1', 'E7/D7/Bb6/G#6/E6/D6/Bb5/G#5', 104, 1)
    b.hold('harp2', 'E5/D5/B4/G#4/D4/E4/B3/G#3', 105, 1)
    b.hold('violin1', 'E6/G#5/B4/E4/D5/E5/G#3', 104, 1)
    b.hold('violin2', 'E6/G#5/B4/E4/A#5/D4', 106, .5)
    b.hold('viola', 'A#5/D4/E5/G#4/B3', 106, .5)
    b.hold('cello', 'B4/G#4', 107, .5)
    b.hold('contrabass', 'G#3', 106, .5)
    down = 'A#6 G#6 F#6 E6 D6 C#6 B5'
    b.run('piccolo', down, 0, 1, (101, 87), shift=12)
    b.hold('piccolo', 'A#6', 87, .25, 1)
    b.hold('flute1 flute2 alto_flute', 'A#6/A#6/E5', 105, .25)
    b.hold('celesta', 'A#7/A#6', 101, .5)
    b.run('flute1_solo', down, 1, 1, (105, 98))

    b = s.bar(243, qpm=119, ramp=True)
    b.run('flute1_solo', 'A#5 G#5 F#5 E5 D5 C#5 B4', 0, 1, (97, 91))
    b.hold('flute1_solo', 'A#4', 89, .25, 1)
    b.run('alto_flute_solo', 'A#4 G#4 F#4 E4 D4 C#4 B#3', 1, 1, (100, 92))
    b = s.bar(243, qpm=105, ramp=True)
    b.run('alto_flute_solo', 'A#3 G#3 Fx3 G#3 A#3 B#3', 0, 1, (92, 81))
    b.hold('alto_flute_solo', 'D#4', 79, 1, 1)


def _echo(s):
    # 188. The solo is suspended under two swells. Play through the fermata
    # on beat three and let the harp ring until the alto flute moves again.
    for repeat in (False, True):
        b = (s.bar(244, qpm=43, ramp=True) if repeat
             else s.bar(244, 188, meter='4/4', qpm=45, ramp=True, direction='Très lent'))
        b.line('alto_flute_solo', 'D#4 G#3 Fx3 A#3 G#3', 'qdeee',
               [82, 70, 65, 76, 72] if repeat else [72, 68, 62, 71, 68])
        b = s.bar(244, qpm=40 if repeat else 42, direction='Pressez le deuxième temps')
        b.hold('alto_flute_solo', 'D#4', 79 if repeat else 72)
        if repeat:
            chords = ('F4/B3/Eb4/E3', 'G1', 'B3/D#3/G2')
            figure = 'G3 B3 Eb4 F4 G4 B4 Eb5 F5 G5 B5 Eb6'
            part, end = 'harp2', 'Eb6'
            _long_gliss(b, part, 'G1', end, 'G1 A1 B1 Cb2 D#2 Eb2 F2', 1, 1, (53, 94))
            turns = 'D#6/G5/B5 E#6/A5/C#6'
        else:
            chords = ('F4/Cb4/Eb4/F3', 'C#2', 'B3/E#3/G#2/C#2')
            figure = 'G#3 B3 D#4 E#4 G#4 B4 D#5 E#5 G#5 B5 D#6'
            part, end = 'harp1', 'D#6'
            _long_gliss(b, part, 'C#2', end, 'C#2 Db2 Eb2 F2 G#2 Ab2 B2', 1, 1, (54, 94))
            turns = 'D#6/G#5/B5 E#6/A#5/C#6'
        b.hold('horn1 horn2 horn3 horn4', chords[0], 49, 2.25, 1)
        b.hold('contrabass', chords[1], 48, 2.25, 1)
        _pluck(b, 'cello', chords[2], 57, 1)
        b.hold(part, end, 96, .5, 2)
        # Start two violas and three violin desks a third apart.
        keys = [pitch(x) for x in figure.split()]
        keys = [keys[2] - 12, keys[3] - 12] + keys
        for idx, desk in enumerate(('viola', 'viola', 'violin2', 'violin2', 'violin1')):
            b.run(desk, keys[idx:idx+8], 1, 1, (53, 89))
            b.hold(desk, keys[idx+8], 93, Q(1, 5), 2)
        b.roll('piccolo', 'D#6 E#6', 2, 1, 14, (86, 36))
        lower = turns.split()
        for i, desk in enumerate(('flute1', 'flute2')):
            pair = ' '.join(c.split('/')[2-i] for c in lower)
            b.roll(desk, pair, 2, 1, 14, (84, 37))
            b.hold(desk, pair.split()[0], 39, Q(29, 100), 3)
        b.hold('piccolo', 'D#6', 41, Q(29, 100), 3)


def _embrace(s):
    # 189 and 190. The same ascent twice. The paired harps are set
    # differently on the repeat, so the second response slips towards B flat.
    fl = 'flute1 flute2'
    ob = 'oboe1 oboe2'
    cl = 'clarinet1 clarinet2'
    horns = 'horn1 horn2 horn3 horn4'
    strings = ('violin1', 'violin2', 'viola', 'cello')

    def voice(b, at, chord, sustain, v):
        for part, notes in zip(strings, chord.split()):
            b.hold(part, notes, v, sustain, at)

    def slide(b, part, start, stop, v):
        a, z = pitch(start), pitch(stop)
        b.run(part, list(range(a, z)), 0, Q(6, 25), (v-14, v-6))
        b.hold(part, stop, v, Q(69, 25), Q(6, 25))

    def steps(b, parts, notes, v=51):
        b.line(parts, notes, 'qqq', (v+4, v-8))

    for page in (245, 246):
        v = 46 if page == 245 else 50
        b = s.bar(page, page-56, meter='3/4', qpm=80,
                  direction='Au mouvement' if page == 246 else None)
        b.hold(fl, 'D#6/D#5', v)
        if page == 245:
            b.hold('alto_flute_solo', '~D#4', v, .5)
        else:
            b.hold('alto_flute_solo', 'D#4', v)
        b.hold('english_horn bass_clarinet', 'Eb5/Eb4', v)
        b.hold('bassoon2 bassoon3', 'C#3/C#2', v, 9)
        b.hold('contrabass', 'C#2', v, 9)
        for at, sustain in ((0, Q(91, 100)), (1, 2)):
            b.hold(ob, 'A#5/G#5', v, sustain, at)
            b.hold(cl, 'E5/D#5', v, sustain, at)
            b.hold('bassoon1', 'D#4', v, sustain, at)
            b.hold(horns, 'B4/E4/G#4/B3', v, sustain, at)
        for part, notes in (
                ('violin1', 'D#4 B4 G#5 D#6'), ('violin1', 'B3 G#4 D#5 B5'),
                ('violin2', 'G#3 D#4 B4 G#5'), ('violin2', 'G#3 D#4 B4 D#5'),
                ('viola', 'C#3 G#3 D#4 B4'), ('viola', 'C#3 G#3 D#4 G#4')):
            b.line(part, notes, [Q(1, 12)] * 3 + [Q(11, 4)], (v-4, v+4))
        slide(b, 'cello', 'D#3', 'D#4', v+7)

        b = s.bar(page, qpm=80)
        b.hold(fl, 'G#5/G#4', v+5)
        b.hold('alto_flute english_horn bass_clarinet', 'G#3/Bb4/Bb3', v+5)
        for at, sustain in ((0, Q(91, 100)), (1, 2)):
            b.hold(ob, 'G#5/E5', v+4, sustain, at)
            b.hold(cl, 'C#5/B#4', v+4, sustain, at)
            b.hold('bassoon1', 'C#4', v+5, sustain, at)
            b.hold(horns, 'A#4/B3/F#4/A#3', v+6, sustain, at)
        voice(b, 0, 'G#5/E5 C#5/G#4 E4/C#4 G#3', 3, v+6)

        b = s.bar(page, qpm=79, ramp=True, direction='Cédez très peu')
        steps(b, fl, 'Fx5/Fx4 A#5/A#4 G#5/G#4', v+6)
        steps(b, 'alto_flute', 'F#3 A3 G#3', v+4)
        steps(b, ob, 'Fx5/D#5 A#5/F#5 G#5/E5', v+4)
        steps(b, 'english_horn', 'G4 Cb5 Bb4', v+5)
        steps(b, cl, 'C#5/B4 D#5/C#5 C#5/B#4', v+4)
        steps(b, 'bass_clarinet', 'G3 Cb4 Bb3', v+5)
        steps(b, 'bassoon1', 'B#3 D#4 C#4', v+6)
        steps(b, horns, 'G4/B3/E4/A3 B4/C#4/G#4/B3 A#4/B3/F#4/A#3', v+6)
        for j, chord in enumerate(('Fx5/D#5 B#4/Fx4 D#4/B#3 Fx3',
                                   'A#5/F#5 D#5/A#4 F#4/D#4 A#3',
                                   'G#5/E5 C#5/G#4 E4/C#4 G#3')):
            voice(b, j, chord, 1, v+8-j*5)

        b = s.bar(page, qpm=73, direction='Pressez')
        if page == 245:
            low, high = 'B1', 'B2'
            stop, pedal = 'Ab6', 'Cb2 Db2 Eb2 F#2 Gb2 Ab2 B2'
            start, landing = 'Cb2', 'Ab5'
            chord = 'F#4/D#4/B3/B1'
        else:
            low, high = 'Bb1', 'Bb2'
            stop, pedal = 'Ab6', 'Bb1 C2 D2 E#2 F2 G#2 Ab2'
            start, landing = 'Bb1', 'Ab5'
            chord = 'Db4/Bb3/Ab3/Bb1'
        b.hold('trombone1 trombone2 trombone3 tuba', chord, 71 if page == 245 else 83, 2, 2)
        b.hold('contrabass', low+'/'+high, v+28, 4 if page == 245 else 7.5, 2)
        b.line('timpani', [low] * 7, Q(1, 7), (v, v+36), 2)
        for desk in ('harp1', 'harp2'):
            _long_gliss(b, desk, start, stop, pedal, 2, 1, (85, 106))
            _long_gliss(b, desk, pitch(start)-12, landing, pedal, 2, 1, (80, 103))

        b = s.bar(page, qpm=61, direction='Plus lent')
        b.hold('timpani', low, 86, .5)
        b.hold('harp1 harp2', stop, 107, 1)
        b.hold('harp1 harp2', landing, 103, 1)
        if page == 245:
            b.line('flute1 alto_flute', 'G#6/G#5 A#6/A#5', 1, (60, 77))
            b.line(ob, 'D#6/B5 E#6/Cx6', 1, (60, 76))
            b.line('english_horn', 'Ab5 Bb5', 1, (58, 75))
            b.line(cl, 'D#5/B4 E#5/C#5', 1, (56, 77))
            b.line('bassoon1 bassoon2 bassoon3', 'D#4/B3/B2 Cx4/A#3/B2', 1, (61, 78))
            b.line('horn1 horn3', 'G#4/E#4 Fx4/D#4', 1, (59, 79))
            b.hold('horn2 horn4', 'F#3/F#3', 82, 6)
            voice(b, 0, 'G#6/D#6/B5 G#5/D#5/B4 G#4/E#4 D#4', 1, 87)
            voice(b, 1, 'A#6/E#6/Cx6 A#5/E#5/Cx5 Fx4/D#4 Cx4', 2, 80)

            b = s.bar(page, qpm=64, ramp=True)
            b.line('flute1', 'D#6 Cx6', 1, (52, 69))
            b.line(ob, 'B5/G#5 A#5/Fx5', 1, (54, 70))
            b.line('clarinet1', 'D#5 C#5', 1, (53, 66))
            b.line('bassoon1 bassoon2 bassoon3', 'D#4/B3/F#2 E#4/Cx4/F#2', 1, (55, 72))
            b.line('horn1 horn3', 'G#4/E#4 A#4/F4', 1, (55, 70))
            voice(b, 0, 'D#6/B5 G#5/D#5 G#4/F#4 D#4', 1, 75)
            voice(b, 1, 'Cx6/A#5 Fx5/Cx5 A#4/Fx4 E#4', 2, 61)
            b.hold('contrabass', 'F#2/F#1', 64)
        else:
            b.line('piccolo alto_flute english_horn', 'Ab6/Ab4/Bb4 Bb6/Bb4/Cb5', 1, (69, 87))
            b.line(fl, 'G6 F6', 1, (67, 86))
            b.line(ob, 'D6/A5 C6/Bb5', 1, (68, 84))
            b.line(cl, 'Gb5/D5 F5/Db5', 1, (65, 88))
            b.line('bassoon1 bassoon2 bassoon3 contrabassoon', 'G4/D#4/Bb2/Bb1 F4/C4/Bb2/Bb1', 1, (69, 88))
            b.line('bass_clarinet', 'Bb2 Bb2', 1, (62, 89))
            b.hold(horns, 'B4/B3/Ab4/Ab3', 86)
            voice(b, 0, 'Ab6/D6/A5 Ab5/G5/D5 Ab4/G4 D4', 1, 103)
            voice(b, 1, 'Bb6/C6/G5 Bb5/F5/C5 Bb4/F4 C4', 2, 91)

            b = s.bar(page, qpm=63)
            b.line(fl, 'C6 D6', 1, (55, 76))
            b.line(ob, 'G#5/E5 A5/F#5', 1, (51, 69))
            b.line(cl, 'C5/G#4 D5/A4', 1, (53, 74))
            b.line('bass_clarinet', 'Bb2 Ab2', 1, (57, 78))
            b.line('bassoon1 bassoon2 bassoon3 contrabassoon', 'Bb3/F#3/Bb2/Bb1 C4/A3/Bb2/Bb1', 1, (54, 79))
            b.line('horn1 horn2', 'E4/B3 F#4/C4', 1, (56, 74))
            b.hold('horn3 horn4', 'Gb4/Gb3', 65)
            voice(b, 0, 'C6/G#5 E5/C5/A#4 E4/C4 Bb3', 1, 76)
            voice(b, 1, 'D6/A5 F#5/D5/B4 F#4/D4 C4', 2.5, 68)


def _duet(s):
    # 191. The two soloists emerge from the high divided desks.
    b = s.bar(247, 191, qpm=61, direction='Même mouvement')
    b.hold('bass_clarinet', 'Eb2', 44, 6)
    b.line('horn1', 'Ab4 G4', 'qh', (49, 44))
    b.hold('horn2 horn3 horn4', 'B3/Db4/F3', 46)
    b.line('violin1_solo', 'F6 Eb6 Db6 C6', 'qeeq', [64, 66, 65, 69])
    b.line('viola_solo', 'F5 Eb5 Db5 C5', 'qeeq', [61, 63, 63, 65])

    b = s.bar(247, qpm=60, ramp=True)
    b.line('horn1', 'Ab4 G4', 'qh', (50, 47))
    b.hold('horn2 horn3', 'B3/D4', 48)
    b.line('horn4', 'Ab3 A3', 'qh', (56, 49))
    b.line('violin1_solo', 'C6 Bb5 C6 B5 F5 C5', .5, [64, 62, 71, 65, 61, 56])
    b.line('viola_solo', 'C5 Bb4 C5 B4 F4 C4', .5, [63, 61, 66, 62, 60, 54])

    b = s.bar(247, qpm=58, ramp=True, direction='Retenez peu à peu')
    b.hold('bass_clarinet', 'A2', 50, .5)
    b.hold('horn1 horn2 horn3 horn4', 'E4/C4/C4/A3', 50, .5)
    b.line('violin1_solo', 'B4 A4 E4', 1, (57, 48))
    b.hold('viola_solo', 'C#4', 54, .5)
    b.line('violin2', 'C4 B3', 'hq', (54, 43))
    b.hold('viola', 'G#4/G3', 48)
    b.hold('cello', 'A2', 46)
    b.hold('contrabass_pizz', 'A2', 56, 1)
    b = s.bar(247, qpm=54)
    b.hold('violin1_solo', 'D#4', 49)
    b.line('violin2', 'B3 A#3', 'hq', (48, 45))
    b.hold('viola', 'E#3', 49)
    b.hold('cello', 'C#2', 46)
    b.hold('contrabass_pizz', 'C#2', 53, 1)

    b = s.bar(247, qpm=54, ramp=True)
    b.hold('violin2 viola cello', 'A3/E3/F#2', 52, .5)
    b.hold('contrabass_pizz', 'F#2/F#1', 58, 1)
    b.hold('bass_clarinet', 'Gb2', 53)
    b.line('horn1 horn2 horn3 horn4', 'C#4/A3/A3/F3 E4/B3/C4/G3', 'qh', (44, 62))
    b.line('violin1_solo', 'D#4 E4 G4 A4 C5 D#5', .5, (46, 71))
    b = s.bar(247, qpm=55, ramp=True)
    b.hold('cello_pizz', 'F#3', 67, 1)
    b.hold('bass_clarinet', 'Gb3', 58, .5)
    b.line('bassoon1 bassoon2', 'G4/E4 A#4/G4', 'qh', (66, 55))
    b.line('clarinet1 clarinet2', 'C#5/B4 Eb5/C#5', 'qh', (65, 57))
    b.hold('horn1 horn3 horn4', 'D4/D4/F#3', 61, .5)
    b.hold('horn2', 'F#3', 58)
    b.line('violin1_solo', 'D#5 E5 G5 A5 C6 D#6', .5, (68, 58))

    b = s.bar(248, qpm=56, ramp=True)
    b.hold('viola_pizz', 'F#4', 58, 1)
    b.hold('bassoon1', 'F#4', 49, .5)
    b.hold('horn2', 'C#4', 47, .5)
    b.hold('clarinet1 clarinet2', 'F5/D#5', 52, .5)
    b.hold('flute1 flute2', 'D#6/A5', 53)
    b.hold('alto_flute', 'F#4', 54, 3.5)
    b.hold('oboe1 oboe2', 'G5/E5', 50)
    b.line('violin1_solo', 'D#6 E6 G6', 1, (66, 56))
    b = s.bar(248, qpm=58, ramp=True)
    b.hold('flute1 flute2', 'E6/C6', 48)
    b.hold('oboe1 oboe2', 'G#5/F5', 49)
    b.line('violin1_solo', 'G6 A6 G#6', 1, (53, 41))
    b.hold('harp1_harmonic', 'F#4', 49, 3)
    b.hold('contrabass', 'F#2', 52)

    # 192. Six two-beat harp sweeps change direction against the
    # one-beat woodwind groups, throughout all four bars.
    reeds = ('piccolo', 'flute1', 'flute2', 'clarinet1', 'clarinet2')
    down = ('C#7 B6 G#6 F#6 D#6 C#6 B5 G#5', 'G#6 F#6 D#6 C#6 B5 G#5 F#5 D#5',
            'D#6 C#6 B5 G#5 F#5 D#5 C#5 B4', 'C#6 B5 G#5 F#5 D#5 C#5 B4 G#4',
            'G#5 F#5 D#5 C#5 B4 G#4 F#4 D#4')
    up = ('F#5 G#5 B5 C#6 D#6 F#6 G#6 B6', 'C#5 D#5 F#5 G#5 B5 C#6 D#6 F#6',
          'G#4 B4 C#5 D#5 F#5 G#5 B5 C#6', 'F#4 G#4 B4 C#5 D#5 F#5 G#5 B5',
          'C#4 D#4 F#4 G#4 B4 C#5 D#5 F#5')
    pedals = 'B1 C#2 D#2 Eb2 F#2 G#2 Ab2'
    for j, (page, v) in enumerate(((248, 49), (248, 54), (249, 59), (249, 54))):
        b = (s.bar(page, 192, qpm=80, direction='Au mouvement') if not j
             else s.bar(page, qpm=79 if j < 3 else 76))
        if not j:
            b.hold('oboe1 oboe2', 'F#5/D#5', 52, 15.5)
            b.hold('bassoon3 contrabassoon', 'B2/B1', 51, 15.5)
            b.hold('contrabass', 'B2/B1', 47, 12.5)
            b.hold('drums', [81, 51], 40, 15.5)
            b.roll('violin1_solo', 'C#7 B6', 0, 2, 16, (47, 36))
        for k in range(3):
            falling = (j+k) % 2 == 0
            for part, phrase in zip(reeds, down if falling else up):
                b.line(part, phrase, .125, (v-4, v+7) if falling else (v+7, v-4), k)
        # The muted first violins are in octaves above the second violins.
        for part, pair in (
                ('violin1', 'C#7/F#6/C#6 B6/G#6/D#6'),
                ('violin2', 'D#6/F#5/D#5 B5/G#5/B4'),
                ('viola', 'C#5/F#4/C#4 D#5/G#4/D#4'),
                ('cello', 'D#4/G#3 B3/G#3')):
            b.roll(part+'_trem', pair, 0, 3, 24, (v-5, v))
        for part, start, stop in (('harp1', 'C#7', 'B1'), ('harp2', 'B1', 'C#7')):
            for k in range(3):
                step = 3*j+k
                a, z = (start, stop) if step % 4 < 2 else (stop, start)
                if step >= 10:
                    z = 'F#6' if part == 'harp1' else 'F#4'
                x, y = pitch(a), pitch(z)
                pcs = [pitch(p) % 12 for p in pedals.split()]
                stroke = [n for n in range(min(x, y), max(x, y)+1) for _ in range(pcs.count(n % 12))]
                stroke = (stroke if y > x else stroke[::-1])[:-1]
                for pos, key in enumerate(stroke):
                    at = Q(pos * 2, len(stroke))
                    if int(at) == step % 2:
                        b.hold(part, key, v+3, Q(2, len(stroke)), at%1+k)

    b = s.bar(249, qpm=53, length=Q(7, 2), direction='Point d’orgue')
    b.hold('flute1 flute2 clarinet1 clarinet2', 'F#6/D#6/B5/B4', 46)
    b.hold('harp1 harp2', 'F#6/F#4', 47, 1)
    b.hold('violin1', 'B6/F#6/D#6', 43, .5)
    b.hold('violin2', 'D#6/F#5/D#5', 46, .5)
    b.hold('viola', 'D#5/F#4/D#4', 44, .5)
    b.hold('cello', 'D#4/F#3', 45, .5)


def _oath(s):
    # 193. A pedal A below a two-note rocking rhythm in the winds,
    # trombones and strings. The trumpets answer in repeated triplets.
    ob = 'oboe1 oboe2 english_horn'
    horns = 'horn1 horn2 horn3 horn4'
    tr = 'trumpet1 trumpet2 trumpet3 trumpet4'
    all_parts = (
        ('piccolo', 'F#6', 'E6'),
        ('flute1 flute2', 'D#6/B5', 'C#6/A5'),
        (ob, 'F#5/D#5/B4', 'E5/C#5/A4'),
        ('clarinet_eb clarinet1 clarinet2', 'F#6/D#6/B5', 'E6/C#6/A5'),
        ('bassoon1 bassoon2', 'D#4/B3', 'C#4/A3'),
        (horns, 'F#4/B3/D#4/F#3', 'E4/A3/C#4/E3'),
        ('trombone1 trombone2 trombone3', 'F#4/D#4/F#3', 'E4/C#4/E3'),
        ('violin1', 'F#6/D#6/B5', 'E6/C#6/A5'),
        ('violin2', 'F#5/D#5/B4', 'E5/C#5/A4'),
        ('viola', 'F#4/D#4', 'E4/C#4'),
        ('cello', 'B3/F#3', 'A3/E3'))
    reduced = (
        ('flute1 flute2 alto_flute', 'F#5/D#5/B4', 'E5/C#5/A4'),
        all_parts[2], all_parts[5], *all_parts[8:])
    rhythm = 'dede'
    third = Q(1, 3)

    def rocking(b, desks, v):
        for desk, a, z in desks:
            b.line(desk, [a, z, a, z], rhythm, [v, v-5, v-1, v-6])

    b = s.bar(250, 193, meter='4/4', qpm=50, direction='Lent')
    b.hold('bass_clarinet bassoon3 contrabassoon tuba', 'A2/A2/A1/A1', 78, 20.5)
    b.hold('contrabass', 'A2/A1', 80, 20.5)
    rocking(b, all_parts, 87)
    bright = 'D#5/D#4/D#5/D#4'
    dark = 'B4/B3/B4/B3'
    b.line(tr, [bright]*4, [Q(5, 6), third, Q(4, 3), 1], [88, 84, 91, 94], .5)

    b = s.bar(250, qpm=49)
    for desk, a, _ in all_parts:
        b.hold(desk, a, 78, 5 if desk.startswith('trombone') else 4)
    b.line(tr, ['~D#5/~D#4/~D#5/~D#4', 'E5/E4/E5/E4', bright, dark], 1, (94, 81))
    b = s.bar(250, qpm=51)
    rocking(b, reduced, 83)
    b.line(tr, ['~B4/~B3/~B4/~B3', dark, bright, dark], [third]*3 + [1], (78, 87))
    b.hold('trumpet3 trumpet4', '~B4/~B3', 87, .5, 2)
    b.line('trumpet1 trumpet2', '~B4/~B3 B4/B3 D#5/D#4 B4/B3', .5, (84, 73), 2)

    b = s.bar(250, qpm=52)
    for desk, a, _ in reduced:
        if desk != horns:
            b.hold(desk, a, 69)
    b.hold('horn1 horn3 horn4', 'F#4/D#4/F#3', 64)
    b.hold('horn2', 'B3', 67, Q(4, 3))
    b.run('horn2', 'G#3 F#3 C#3 D#3 G#3', Q(4, 3), Q(5, 3), (64, 57))
    b.hold('horn2', 'B3', 55, 1, 3)
    b.hold('trumpet1 trumpet2', '~B4/~B3', 76, .5)
    b.hold('trumpet1', '~B4', 74, Q(5, 6), .5)
    b.run('trumpet1', 'G#4 F#4 C#4 D#4 G#4', Q(4, 3), Q(5, 3), (70, 61))
    b.hold('trumpet1', 'B4', 57, 1.5, 3)
    b.hold('violin1', 'B4/B3', 49, 1, 3)
    b = s.bar(250, qpm=50)
    b.line('alto_flute bassoon1', 'B4/B3 D#5/D#4 C#5/C#4', 'qhq', (57, 48))
    b.line('violin1', 'B4/B3 D#5/D#4 C#5/C#4', 'qhq', (56, 45))
    for desk, a, z in (all_parts[5], *all_parts[-2:]):
        b.line(desk, [a, z, a, z, a], [1.5, .5, Q(4, 3), third, third], (59, 49))


def _revellers(s):
    # R194. The accents fall every two beats across groups of five.
    third = Q(1, 3)
    fast = 'flute1 flute2'
    clar = 'clarinet_eb clarinet1'

    def grace(b, parts, a, z, at, length, v):
        b.hold(parts, a, v-6, .125, at)
        b.hold(parts, z, v, length-Q(1, 8), at+Q(1, 8))

    def short(b, part, a, z, at, v):
        b.line(part, a, third, [v+4, v+6, v, v-5, v-3, v-4], at, gate=Q(7, 8))
        if z:
            b.line(part, z, third, [v+6, v-4, v-2], at+2, gate=Q(4, 5))

    a = 'D6/B5 Eb6/C6 D6/B5 B5/G5 C6/Ab5 C#6/A5'
    z = 'D6/B5 D6/B5 D6/B5'
    cz = 'D6/B5 B5/D6 D6/B5'
    entry = 'D5 Eb5 F#5 G5 A#5 B5 C#6'

    for first in (True, False):
        page = 251
        b = (s.bar(page, 194, meter='5/4', qpm=168, direction='Animé') if first
             else s.bar(page))
        v = 74 if first else 77
        if first:
            b.hold('alto_flute bassoon1', 'G5/G4', 58, 1)
            b.hold('horn1 horn2 horn3 horn4', 'G4/C4/Eb4/G3', 52, .5)
            b.hold('violin1', 'G5/G4', 57, 1)
            b.hold('viola', 'G4/Eb4', 58, .5)
            b.hold('cello', 'C4/G3', 59, .5)
        b.hold('drums', [81, 54], v, .5)
        b.hold('drums', [49], 56, .5)
        b.hold('drums', [54], v-3, .5, 3)
        b.run('harp1', entry, 0, .5, (68, 87))
        b.hold('harp1', 'D6', 86, 2, .5)
        b.line(fast, z, third, [v+5, v-5, v], gate=Q(4, 5))
        b.line(clar, cz, third, [v+5, v-5, v], gate=Q(4, 5))
        for at in (1, 3):
            short(b, fast, a, None, at, v)
            short(b, clar, a, None, at, v)
        for at in (0, 3):
            grace(b, 'oboe1 oboe2', 'F#5/D5', 'G5/Eb5', at, 2 if at == 0 else 1, v)
            b.hold('violin2_pizz', 'G5/Eb5', v, 1, at)
            if not first:
                b.hold('violin1_pizz', 'D6/B5', v, 1, at)
        grace(b, 'trumpet1 trumpet2', 'F#5/D5', 'G5/Eb5', 0, 1, v)

    b = s.bar(252)
    for desk, phrase, beat in ((fast, a, z), (clar, a, cz)):
        short(b, desk, phrase, None, 0, 79)
        b.line(desk, beat, third, [88, 72, 76], 2, gate=Q(5, 6))
        short(b, desk, phrase, None, 3, 81)
    for at in (0, 2, 4):
        grace(b, 'oboe1 oboe2', 'F#5/D5', 'G5/Eb5', at, 2, 80)
        grace(b, 'trumpet1 trumpet2', 'F#5/D5', 'G5/Eb5', at, 1, 83)
        b.hold('violin1_pizz', 'D6/B5', 80, 1, at)
        b.hold('violin2_pizz', 'G5/Eb5', 80, 1, at)
        b.run('harp1', entry, at, .25, (78, 91))
        b.hold('harp1', 'D6', 88, 1.75, at+.25)
        b.hold('drums', [54, 81], 82, 2 if at == 2 else .5, at)
        b.hold('drums', [49], 61+(at*3), .5, at)
    b = s.bar(252)
    b.line(fast, 'B5/G5 C6/Ab5 C#6/A5', third, (76, 83))
    b.line(clar, 'B5/G5 C6/Ab5 C#6/A5', third, (78, 86))
    b.hold('drums', [49, 81, 54], 91, .5, 1)
    for harp in ('harp1', 'harp2'):
        b.run(harp, entry, .5, .5, (81, 104))
        b.hold(harp, 'D6', 102, 2, 1)
    grace(b, 'trumpet1 trumpet2', 'F#5/D5', 'G5/Eb5', 1, .5, 100)
    b.hold('violin1_pizz', 'D6/B5', 102, 1, 1)
    b.hold('violin2_pizz', 'G5/Eb5', 100, 1, 1)
    # Four chromatic triplets collapse the full wind chord onto the slow bar.
    for part, start in zip('flute1 flute2 oboe1 oboe2 english_horn clarinet_eb clarinet1 clarinet2'.split(),
                           'D6 B5 G5 Eb5 Eb5 D6 B5 G5'.split()):
        b.run(part, list(range(pitch(start), pitch(start)-12, -1)), 1, 4, (104, 48))

    b = s.bar(253, 195, meter='4/4', qpm=50, direction='Lent')
    b.hold('flute1 flute2 oboe1 oboe2 english_horn clarinet_eb clarinet1 clarinet2',
           'D5/B4/G4/Eb4/G4/D5/B4/G4', 52, .5)
    b.line('alto_flute_solo violin1_solo violin2_solo', 'G4 C4 B3 D4 C4', 'qdeee',
           [62, 56, 58, 66, 61])
    b.hold('bassoon1 bassoon2', 'A2', 53, 4.5)
    b.hold('trombone1 trombone2 trombone3 tuba', 'F4/Db4/C4/G3', 54)

    # The figure returns, softer and lower, on flutes and oboes.
    motif = 'B4/G4 C#5/A4 B4/G4 G4/Eb4 A4/F4 A#4/F#4'
    for j in range(2):
        b = s.bar(253, meter='5/4', qpm=168, direction='Animé' if not j else None)
        v = 74 + 4*j
        if not j:
            b.hold('alto_flute_solo', 'A4', 60, 1)
            b.hold('trombone1 trombone2 trombone3 tuba', 'G#4/E4/D#4/A3', 77, 1)
            b.hold('violin1 violin2', 'B4/G4', 77, 1)
        for pair in (fast, 'oboe1 oboe2'):
            b.line(pair, 'B4/G4 B4/G4 B4/G4', third, [v+4, v-5, v], gate=Q(7, 8))
            short(b, pair, motif, None, 1, v)
            short(b, pair, motif, None, 3, v+3)
        for at in (0, 3):
            grace(b, 'clarinet1 clarinet2', 'D#4/B3', 'E4/C#4', at, 1, v+3)
            if at or j:
                b.hold('violin1_pizz violin2_pizz', 'B4/G4', v+3, 1, at)
        grace(b, 'horn1 horn3', 'C#4/Fx3', 'E4/G#3', 0, 1, v)
        b.run('harp1', 'C#4 D#4 E4 F#4 G#4 A#4', 0, .5, (63, 79))
        b.hold('harp1', 'B4', 80, 1, .5)
        b.hold('viola_pizz', 'B4/G4', 76, 1)
        b.hold('drums', [49], 53, .5)
        b.line('drums', [40, 40, 40], [Q(1, 10), Q(1, 10), .5], [55, 63, 79])
        for at in (0, 3):
            b.line('drums', [76, 76], [Q(1, 8), .5], [54, 82], at)


def _steps(s):
    # 196–197. The bass and the snare play long-short against continuous
    # triplets. The tune rises from the viola to the alto flute, then the violins.
    third = Q(1, 3)
    pickup = [2*third, third, 2, third, third, third, third, third, third]
    duple = [2*third, third]
    turn = 'B3 D#3 E#3 F#3 B3 F#3'

    def tune(b, desk, v, shift=0):
        if b.size == 2:
            b.line(desk, turn, third, (v+4, v), shift=shift)
        else:
            b.line(desk, 'B3 D#3 B3 ~B3 D#3 E#3 F#3 B3 F#3', pickup,
                   [v, v-6, v+3, v+3, v, v-2, v+1, v-2, v-4], shift=shift)

    def snare(b, v):
        for j in range(int(b.size)):
            b.line('drums', [[38], [38]], duple, [v+6 if j in (0, 3) else v, v-9],
                   j, gate=Q(3, 5))

    def swing(b, part, pair, last, v):
        for k in range(int(b.size)):
            notes = last if k == b.size-1 else pair
            b.line(part, notes, duple, [v+3 if k == 0 else v, v-7], k, gate=Q(3, 4))

    for j, v in enumerate((49, 56, 61, 68)):
        b = (s.bar(254, 196) if not j else s.bar(254, meter='2/4' if j == 2 else None))
        off = int(b.size) - 2
        if not j:
            b.hold('flute1 flute2 oboe1 oboe2', 'B4/G4/B4/G4', 42, .5)
            b.hold('bassoon3', 'C#2', 46, 14.5)
        tune(b, 'viola', v)
        tune(b, 'clarinet1', v)
        b.hold('clarinet2', 'F3', v-7, 1)
        b.hold('bass_clarinet bassoon2', 'F3/D#3', v-1, off+1)
        b.hold('bass_clarinet bassoon2', 'C3/F#3', v-5, 1, off+1)
        for k in range(off):
            b.line('cello', 'G3 F3 G3', third, [v, v-6, v], k)
            b.line('cello', 'F3 G3 F3', third, [v-2, v-4, v-3], k)
        b.line('cello', 'G3 F3 G3 D#3 C#3 D#3', third, (v+3, v-4), off)
        b.line('cello', 'F3 G3 F3 C3 D3 C3', third, (v+2, v-6), off)
        swing(b, 'contrabass', 'C#2 C#2', 'C#2 C#2', v)
        snare(b, v-3)

    b = s.bar(255, meter='5/4')
    b.hold('alto_flute', 'G3', 72, 1, 1)
    b.hold('clarinet1 clarinet2', 'B3/F3', 57, .5)
    b.line('bass_clarinet', 'F3 F3', 'eq', (53, 72))
    b.hold('bassoon1', 'D#3', 61, .5)
    b.hold('bassoon2', 'D#3', 68, 4.5)
    b.hold('bassoon2', 'D4', 77, .5, 4.5)
    b.hold('contrabassoon', 'C#2', 71)
    b.line('horn1 horn3', ['G3/E3']*13+['A3/E#3'], [third]*12 + [.5, .5],
           [55, 58, 63, 68, 62, 56, 53, 52, 50, 55, 60, 66, 74, 83], gate=Q(7, 8))
    b.line('trumpet1 trumpet2',
           'A3/F#3 B3/G#3 C#4/G#3 D#4/A3 B3/G#3 B3/G#3 B3/G#3 E#4/B3 B3/G#3 '
           'A3/F#3 C#4/G#3 D4/G#3 D#4/A3 F#4/D4', [third]*12 + [.5, .5],
           [55, 59, 64, 69, 61, 58, 55, 53, 51, 55, 65, 69, 75, 86])
    b.hold('viola_trem', 'G3/F3', 67, 4.5)
    b.hold('viola', 'A3/F#3', 77, .5, 4.5)
    b.hold('cello', 'G3/F3', 54, .5)
    swing(b, 'contrabass', 'C#2 C#2', 'C#2 C#2', 63)
    snare(b, 61)

    for j in range(4):
        b = (s.bar(255, 197, direction='Subitement doux') if not j else
             s.bar(255) if j == 1 else s.bar(256, meter='2/4'))
        v = (46, 54, 59, 65)[j]
        if j < 2:
            b.run('drums', [51]*12, 0, 5, (24+3*j, 27+4*j))
        else:
            b.run('drums', [51]*5, 0, 2, (30+3*j, 33+4*j))
        tune(b, 'alto_flute', v+7, 12)
        tune(b, 'violin2', v+5, 12)
        b.hold('horn2 horn4', 'G3/E3', v-2, b.size-1)
        b.hold('horn2 horn4', 'G#3/E#3', v+1, 1, b.size-1)
        swing(b, 'bassoon1 bassoon2', 'D#4/B3 D#4/B3', 'D#4/B#3 D#4/B#3', v)
        swing(b, 'bassoon3', 'G2 G2', 'C#3 C#3', v)
        swing(b, 'contrabassoon', 'G1 G1', 'G1 G1', v)
        swing(b, 'cello', 'G3/F3 G3/F3', 'G#3/F#3 G#3/F#3', v+5)
        swing(b, 'contrabass', 'G2/G1 G2/G1', 'G2/C#2 G2/C#2', v)
        for k in range(int(b.size)):
            b.line('viola', 'D#4 B#3 D#4' if k == b.size-1 else 'D#4 B3 D#4',
                   third, [v+3, v-3, v+1], k)
            b.line('viola', 'B#3 D#4 B#3' if k == b.size-1 else 'B3 D#4 B3',
                   third, [v+2, v-2, v-1], k)
        snare(b, v-3)
        if j >= 2:
            b.line('drums', [40]*3, [Q(1, 6), Q(1, 6), 1], (v-9, v+8), Q(2, 3))

    for j, v in enumerate((75, 82, 91, 98)):
        b = s.bar(256)
        high = j >= 2
        b.hold('drums', [36], v-12, 1)
        b.hold('drums', [54], v-10, 1, 1)
        b.line('drums', [40]*3, [Q(1, 6), Q(1, 6), 1], (v-10, v+2), Q(2, 3))
        if j == 0:
            b.hold('drums', [81], 62, 8)
        b.run('drums', [51]*5, 0, 2, (39+6*j, 44+6*j))
        snare(b, v-8)
        tune(b, 'violin2', v, 12)
        tune(b, 'alto_flute', v, 12)
        tune(b, 'oboe1 oboe2', v, 24)
        tune(b, 'english_horn', v, 12)
        tune(b, 'violin1', v, 24)
        swing(b, 'bassoon1 bassoon2', 'D#4/Fx3 D#4/Fx3', 'D#4/A3 D#4/A3', v)
        swing(b, 'bassoon3', 'D#2 D#2', 'B2 B2', v)
        swing(b, 'bass_clarinet', 'D#2 D#2', 'B2 B2', v)
        swing(b, 'horn1 horn2 horn3 horn4', 'G4/C#4/B3/G3 G4/C#4/B3/G3',
              'F#4/C4/B3/G3 F#4/C4/B3/G3', v)
        swing(b, 'viola', 'Fx4/C#4 Fx4/C#4', 'F#4/C#4 F#4/C#4', v)
        swing(b, 'cello', 'D#4/G3 D#4/G3', 'D#4/A3 D#4/A3', v)
        swing(b, 'contrabass', 'D#2/D#1 D#2/D#1', 'B2/B1 B2/B1', v)
        b.line('harp2', 'Eb2/Eb3/G3/E4 Gb2/Bb3/Eb4/F#4', 1, (v, v+2))
        upper = 'Cb6/G5/Eb5 F#5/Db5'
        if high:
            upper = 'Cb6/G5/Eb5/Cb5 F#5/Db5/A4'
            b.line('harp1', upper, 1, (v, v+3), shift=12)
            b.line('harp1', upper, 1, (v, v+3))
            tune(b, 'piccolo', v+1, 36)
            tune(b, 'clarinet1 clarinet2', v, 24)
            swing(b, 'flute1 flute2', 'G#6/B5 G#6/B5', 'G#6/D#6 G#6/D#6', v)
            swing(b, 'trumpet1 trumpet2 trumpet3 trumpet4', 'G5/C#5/D#5/G4 G5/C#5/D#5/G4',
                  'F#5/C#5/D#5/A4 F#5/C#5/D#5/A4', v)
            swing(b, 'trombone1 trombone2 trombone3 tuba', 'D#4/C4/Fx3/D#2 D#4/C4/Fx3/D#2',
                  'D#4/C4/A3/B2 D#4/C4/A3/B2', v)
        else:
            b.line('harp1', upper, 1, (v, v+3))
            b.line('harp1', 'Cb5/Eb4 Ab4/Db4', 1, (v, v+3))
            swing(b, 'flute1 flute2', 'Fx5 Fx5', 'F#5 F#5', v)
            swing(b, 'clarinet1 clarinet2', 'C#5 C#5', 'C#5 C#5', v)


    # 198. Triplets tumble through the orchestra in successive octaves.
    # The flutes jump above the strings after the four repeated attacks.
    b = s.bar(257, 198, meter='5/4', qpm=168)
    answer = s.bar(257)

    def down(note, count=12):
        return list(range(pitch(note), pitch(note)-count, -1))

    first = {'oboe1': 'D#6 C#6 D#6', 'clarinet_eb': 'G6 Eb6 G6',
             'clarinet1': 'C#6 D#6 C#6'}
    for desk, note in (('violin1', 'B5'), ('violin2', 'Fx5'), ('violin2', 'D#5'),
                       ('viola', 'C#5'), ('viola', 'Fx4'), ('piccolo', 'B6'),
                       ('flute1', 'Fx6'), ('flute2', 'D#6'), ('oboe1', 'D#6'),
                       ('clarinet_eb', 'G6'), ('clarinet1', 'C#6')):
        b.line(desk, first.get(desk, [note]*3), third, [107, 99, 103], gate=Q(7, 8))
        if desk in ('flute1', 'flute2'):
            high = 'A#6' if desk == 'flute1' else 'F#6'
            b.line(desk, [note]+down(high, 11), third, (106, 90), 1)
        else:
            b.line(desk, down(note), third, (105, 88), 1)
        if desk not in ('flute1', 'flute2', 'oboe1', 'clarinet1'):
            answer.hold(desk, pitch(note)-12, 84, .5)
    b.hold('alto_flute english_horn', 'B4/B4', 103, .5)
    b.line('alto_flute', down('G5'), third, (104, 89), 1)
    b.line('english_horn', down('G5'), third, (103, 88), 1)
    b.hold('bass_clarinet bassoon1 bassoon2 bassoon3', 'D#2/D#4/Fx3/D#2', 103, .5)
    b.hold('horn1 horn2 horn3 horn4', 'G4/C#4/D#4/G3', 105, .5)
    b.line('trumpet1 trumpet2 trumpet3 trumpet4', ['G5/C#5/D#5/G4']*4, [third]*3+[.5],
           [107, 99, 101, 104], gate=Q(7, 8))
    b.hold('trombone1 trombone2 trombone3 tuba', 'D#4/C#4/G3/D#2', 105, .5)
    b.hold('cello', 'D#4/G3', 104, .5)
    b.hold('contrabass', 'D#2/D#1', 106, .5)
    b.hold('harp1', 'Cb7/G6/Eb6/Cb6/G5/Eb5/Cb5', 108, 4)
    b.hold('harp2', 'Eb1/Eb2/G3/Eb4/G4', 106, 4)
    b.hold('drums', [36], 94, 1)
    for note in [81, 40, 38]:
        b.run('drums', [note]*5, 0, 1, (81, 72))
        b.hold('drums', note, 74, .5, 1)
    b.run('drums', [51]*17, 0, 5, (68, 37))
    answer.hold('drums', 51, 31, .5)
    for measure, count, levels in ((b, 32, (72, 58)), (answer, 30, (53, 32))):
        v = gradient(levels, count)
        # Shake, turnaround, return. The little discs don't all hit at once.
        measure.run('drums', [54]*count, 0, 5,
                    [value-(9 if i%2 else 0) for i, value in enumerate(v)])

    for desk, high in (('flute1 oboe1', 'B5'), ('flute2 oboe2', 'Fx5'),
                       ('alto_flute', 'G4'), ('english_horn', 'C#5'),
                       ('clarinet1 clarinet2', 'D#5')):
        arrival = pitch(high) - 12
        end = [arrival] * 3
        if desk in ('english_horn', 'clarinet1 clarinet2'):
            end = [arrival, arrival + (2 if desk == 'english_horn' else -2), arrival]
        answer.line(desk, down(high)+end, third, (91, 54))
    answer.line('bass_clarinet', down('G4'), third, (95, 58))
    answer.line('bass_clarinet', 'G3 G3', .5, (57, 54), 4)


def take(s):
    _syrinx(s)
    _pan(s)
    _pan_pipe(s)
    _answer(s)
    _reeds(s)
    _vigour(s)
    _pursuit(s)
    _languor(s)
    _echo(s)
    _embrace(s)
    _duet(s)
    _oath(s)
    _revellers(s)
    _steps(s)
