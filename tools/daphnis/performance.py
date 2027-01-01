"""Map the concert score onto the game's procedural orchestra."""
import math
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache


# Nineteen bars, 61 beats at crotchet = 50, in the opening MIDI.
FIRST_DOWNBEAT = 61 * 60 / 50


def timetable(bars, offset=FIRST_DOWNBEAT):
    """Integrate the conductor's tempo within each bar, including ties across changes."""
    beats, seconds = [Q(0)], [offset]
    slopes = []
    for i, b in enumerate(bars):
        length = Q(b.get('length', Q(b['meter']) * 4))
        tempo = float(b['qpm'])
        end = float(bars[i+1]['qpm']) if b.get('ramp') and i+1 < len(bars) else tempo
        assert min(length, tempo, end) > 0
        delta = (end - tempo) / float(length)
        slopes.append((tempo, delta))
        beats.append(beats[-1] + length)
        seconds.append(seconds[-1] + _elapsed(float(length), tempo, delta))

    def time(beat):
        if beat >= beats[-1]:
            return seconds[-1] + float(beat - beats[-1]) * 60 / float(bars[-1]['qpm'])
        i = bisect_right(beats, beat) - 1
        return seconds[i] + _elapsed(float(beat - beats[i]), *slopes[i])

    return beats, seconds, time


def _elapsed(distance, qpm, delta):
    if abs(delta) < 1e-9:
        return 60 * distance / qpm
    return 60 * math.log1p(distance * delta / qpm) / delta


# Instrument code (MusicInstrument), attack strength at piano.
_DESKS = {
    'piccolo': (2, .405), 'flute': (2, .50), 'alto_flute': (2, .47),
    'oboe': (3, .40), 'english_horn': (3, .43),
    'clarinet_eb': (4, .415), 'clarinet': (4, .365), 'bass_clarinet': (4, .325),
    'bassoon': (5, .36), 'contrabassoon': (5, .33),
    'horn': (1, .29), 'trumpet': (15, .31), 'trombone': (1, .24), 'tuba': (1, .25),
    'timpani': (11, .43), 'drums': (12, .39), 'harp': (7, .47),
    'celesta': (6, .34), 'glockenspiel': (6, .32), 'xylophone': (6, .43),
    'soprano': (14, .44), 'alto': (14, .44), 'tenor': (14, .44), 'bass': (14, .45),
    'violin': (0, .39), 'viola': (0, .39), 'cello': (0, .43), 'contrabass': (0, .42),
}


@lru_cache(maxsize=None)
def _desk(part):
    family = part
    for articulation in ('_trem', '_solo', '_pizz', '_harmonic'):
        family = family.removesuffix(articulation)
    family = family.rstrip('1234')
    instrument, base = _DESKS[family]
    if part.endswith('_pizz'):
        instrument = 7 if family in ('violin', 'viola') else 13
    return instrument, base


SECTIONS = {20: 6, **{i: d for i, d in zip(range(23, 34), (1, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5))},
            'violin1': 1, 'violin2': 2, 'viola': 3, 'cello': 4, 'contrabass': 5,
            'celesta': 6, 'glockenspiel': 7, 'xylophone': 8, 'timpani': 9, 'drums': 10}


for _part in ('violin1', 'violin2', 'viola', 'cello', 'contrabass'):
    SECTIONS[_part + '_pizz'] = 11
    SECTIONS[_part + '_solo'] = 14
for _part in ('harp1', 'harp2'):
    SECTIONS[_part + '_harmonic'] = 12
for _part in ('flute1', 'flute2', 'piccolo', 'alto_flute', 'oboe1', 'oboe2',
              'english_horn', 'clarinet1', 'clarinet2', 'clarinet_eb', 'bassoon1'):
    SECTIONS[_part + '_solo'] = 13


def _balance(page, desk, dur, seconds, p, v):
    """Return playing effort and a separate fader gain. Changing the
    balance should leave the timbre of the played note intact.
    """
    k, base = _desk(desk)
    gain = base * (.82 + max(0, v - 43) * .017)
    if dur < Q(1, 5):
        gain *= .68 if k == 0 else .78
    elif dur >= Q(1, 2) and k in (0, 2, 3, 4, 5):
        gain *= 1.11
    if k == 0 and p > 80:
        gain *= 1 - min(.29, (p - 80) * .018)
    if k in (2, 3, 4) and p > 83 and desk not in ('piccolo', 'clarinet_eb'):
        gain *= 1 - min(.24, (p - 83) * .014)
    tail = 1.0
    if dur >= 1 and k not in (6, 7, 11, 12, 13):
        tail = .92 if dur <= 2 else .82
    # A reed at the foot of its range has much more bite than the
    # murmuring violas. Keep the stage soloist above this inner voice.
    mix = 1.0
    if k == 4 and p < 70:
        mix = .49 if desk == 'bass_clarinet' else .61
    elif k == 5:
        mix = .79
    elif k == 7:
        mix = .85 * 10 ** (-.58 * max(p - 73, 0) / 20)
    elif k == 14:
        mix = 1.14
    elif desk == 'clarinet_eb' and page == 199:
        mix = 1.35
    if k == 0 and dur > Q(1, 4):
        mix *= .86
    if k == 6:
        mix = {'celesta': .37, 'glockenspiel': .255, 'xylophone': .54}[desk]
        mix *= 10 ** (-.36 * max(p - 74, 0) / 20)
    if k == 11:
        mix = .76 if seconds < .21 else .94
    if k == 12:
        mix = {36: .67, 38: .55, 40: .63, 49: .52, 51: .32, 54: .62,
               76: .72, 81: .45}.get(p, .55)
        mix *= 10 ** ((min(v, 108) - 78) * .119 / 20)
    if k == 7 and dur < Q(1, 12):
        mix *= .62
    if k == 15:
        mix *= .50
    if k == 1:
        mix *= .79
    if k in (2, 3, 4) and dur < Q(1, 6):
        mix *= .62
    if k in (0, 1, 2, 3, 4, 5, 14, 15):
        mix *= 10 ** ((min(v, 90) - 72) * .057 / 20)
    if k == 14 and v > 84:
        mix *= .82
    if desk.endswith('_pizz'):
        mix = .67 if k == 13 else .54
    if desk.endswith('_harmonic'):
        mix = .41 if p < 81 else .28
    if 238 <= page <= 240 and k in (0, 2, 3, 4) and p > 72 and not desk.endswith('_solo'):
        mix *= .78 if p >= 83 else .89
    if 224 <= page <= 227:
        if k == 7 and desk.startswith('harp') and dur >= 1:
            mix *= .58
        if k in (3, 4):
            mix *= .88
    if 228 <= page <= 232:
        if k == 0:
            mix *= .51 if v < 48 else .43
        if k in (7, 13):
            mix *= .75
    if SECTIONS.get(desk) == 13:
        if k == 2:
            mix *= 1.63 if p > 83 else 1.47
            if dur < Q(1, 6):
                mix *= 1.43
        if k == 4:
            mix *= .85 if p >= 70 else 1.06
    # The two solo bows have to carry over the muted horns.
    # The answering wind chords die away into the two harp sweeps.
    if page in (247, 248) and dur >= Q(1, 2):
        if k in (1, 2, 3, 4, 5):
            mix *= .54 if k in (2, 3, 4) else .71
            tail = .63
        elif k == 0 and desk.endswith('_solo'):
            mix *= 1.14
    if page in (248, 249) and k in (2, 3, 4) and dur >= 3:
        mix *= .78
        tail = .43
    if page == 250:
        if k == 15:
            mix *= 2.25
        elif k in (2, 3, 4) and p >= 70:
            mix *= .57
        elif k == 0 and p > 70:
            mix *= .75
        elif k == 1 and p > 51:
            mix *= .79
        if k != 15 and dur >= 3:
            tail = .59
    if 251 <= page <= 253 and k in (2, 3, 4) and p >= 64 and not desk.endswith('_solo'):
        mix *= .63
    if page in (256, 257) and p > 70:
        mix *= .73
    if page >= 258:
        # Two oboes and the cor anglais share a close chord over the
        # violins' answering triplets. Let go as the clarinet takes it up.
        if page <= 262:
            if k == 3:
                mix *= .47
                tail = .54 if dur >= 1 else .85
            elif k == 4:
                mix *= .70
                if dur > 1:
                    tail = .50
            elif k in (0, 7, 11, 13):
                mix *= 1.27
        if desk.startswith('harp') and dur >= Q(1, 2):
            # Both hands on each harp can have eight strings sounding at
            # once. Let the attacks glint through the tuttis.
            mix *= .22 if v >= 78 else .50
        if k in (1, 15):
            mix *= .84 if desk.startswith('horn') else .72
        if k in (2, 3, 4) and v >= 85:
            mix *= .62
        # Keep the five-beat rhythm underneath the choir and brass,
        # and bring out the string figures in the gaps between chords.
        if k == 0:
            mix *= 1.25 if dur <= Q(1, 3) else 1.17
        if k == 14:
            mix *= 1.09
        if k == 12:
            mix *= {36: 1.15, 38: 1.37, 40: 1.1, 49: 1.30, 54: 1.41,
                    76: 1.26, 81: 1.23}.get(p, 1.0)
            if seconds < .055 and p != 36:
                mix *= .69
        if k == 11:
            mix *= 1.33
        if k == 6 and desk == 'xylophone':
            mix *= .78
        if v >= 78 and dur >= Q(1, 2) and k in (1, 2, 3, 4, 5, 15):
            tail *= .80 if dur <= 2 else .92
    return k, gain, tail, mix


def perform(bars):
    beats, _, time = timetable(bars)
    same = defaultdict(list)
    for i, b in enumerate(bars):
        for desk, start, duration, p, v in b['notes']:
            at, dur = Q(start), Q(duration)
            assert 0 <= at < beats[i+1] - beats[i] and dur > 0, (i, desk, at, dur)
            assert 0 <= p <= 127 and 1 <= v <= 127, (i, desk, p, v)
            t = time(beats[i] + at)
            end = time(beats[i] + at + dur)
            k, gain, tail, mix = _balance(b['page'], desk, dur, end - t, p, v)
            same[t, end, p, k, desk if k == 6 else ''].append((gain, tail, mix, desk, b['page']))

    # The same instrument and pitch start on the same oscillator phase.
    # A unison should add some weight without multiplying its amplitude.
    out = []
    for (t, end, p, k, _), group in same.items():
        gain, tail, mix, desk, page = max(group)
        mix *= 1.0 + min(.19, .105 * (len(group) - 1))
        length = end - t
        if k == 15 and page == 250:
            length -= min(.059, .20 * length)
        if t > FIRST_DOWNBEAT:
            # Hands and desks breathe a few milliseconds apart. Keep all
            # players in a chord together and never jitter separate tied ends.
            turn = round(t * 1000)
            unit = ((turn * 731 + k * 1939 + (p*97 if k == 12 else 0)) % 293) / 293 - .5
            if k in (11, 12):
                mix *= 1 + unit * .38
                t += unit * .023
            elif page >= 258 and desk.startswith('harp') and length >= .17:
                # A slight roll from the lowest finger to the thumb.
                t += max(-.011, min(.019, (p - 49) * .00064))
            elif page >= 258 and k in (0, 1, 2, 3, 4, 5, 14, 15):
                # Even the short triplets need a little separation
                # between the attacks of different desks.
                t += ((k % 5) - 1 + unit * 2.7) * .0037
                if length > .070:
                    length -= min(.040, length * (.036 if k == 0 else .065))
                mix *= 1.0 + round(unit * 9) * .012
            elif length > .15:
                t += (k % 5 - 1 + unit * 2) * .004
                if k in (0, 1, 2, 3, 4, 5, 14, 15):
                    length -= min(.045, length * .036)
        out.append([t, length, p, k, min(gain, 1.22), min(gain * tail, 1.22), desk, mix, mix])
    return sorted(out)
