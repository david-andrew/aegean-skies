"""Part III of Ravel's Daphnis et Chloé, from Durand's 1913 full score.

The existing transcription of 155–157 lives in data/music/source. The
remaining pages are score notation here, ending at the double bar on 308.
"""
from . import dawn, pantomime, dance
from .performance import SECTIONS, perform, timetable


def continuation():
    score = dawn.score()
    pantomime.take(score)
    return score.bars + dance.build()


def _opening_mix(instrument, pitch, seconds):
    if instrument == 7:
        return .94 * 10 ** (-.49 * max(pitch - 74, 0) / 20)
    if instrument == 4 and seconds > .3:
        return .60
    if instrument == 5:
        return .82
    if instrument == 0 and pitch > 85:
        return .93
    return 1.


def part_three(opening):
    """Join the two transcriptions without restriking the horns over 158."""
    bars = continuation()
    beats, seconds, time = timetable(bars)
    assert abs(max(t+d for t, d, *_ in opening) - seconds[0]) < 1.e-5
    events = []
    held = {}
    for t, d, pitch, instrument, attack, end, track in opening:
        mix = _opening_mix(instrument, pitch, d)
        note = [t, d, pitch, instrument, attack, end, track, mix, mix]
        events.append(note)
        if instrument == 1 and abs(t+d-seconds[0]) < 1.e-5:
            held[pitch] = note

    # Preserve the MIDI's part numbers. Assign a track to each further
    # desk so the usual part reader can still isolate and measure it.
    desks = sorted({n[0] for bar in bars for n in bar['notes']})
    tracks = dict(zip(desks, range(34, 34+len(desks))))
    sections = {track: SECTIONS.get(name, -1) for name, track in tracks.items()}
    sections.update({k: v for k, v in SECTIONS.items() if isinstance(k, int)})
    for note in perform(bars):
        t, d, pitch, instrument, _, _, desk, *_ = note
        if t == seconds[0] and desk.startswith('horn'):
            held.pop(pitch)[1] += d
            continue
        note[6] = tracks[desk]
        events.append(note)
    assert not held
    figures = {str(b['rehearsal']): dict(bar=i+20, page=b['page'], seconds=round(seconds[i], 3))
               for i, b in enumerate(bars) if 'rehearsal' in b}
    # The notes drawn in the world use the quarter at the time played.
    # The opening MIDI's single tempo no longer covers the whole work.
    quarters = [(0.0, 1.2)]
    for i in range(len(bars)):
        at = beats[i]
        while at < beats[i+1]:
            stop = min(at + 1, beats[i+1])
            q = (time(stop) - time(at)) / float(stop-at)
            if abs(q / quarters[-1][1] - 1) > .03:
                quarters.append((round(time(at), 3), round(q, 4)))
            at = stop
    performance = dict(
        source="Ravel, Daphnis et Chloé, Part III. Durand 1913, D. & F. 9127, pp. 184–308",
        bars=19+len(bars), duration_after=round(max(t+d for t,d,*_ in events), 4),
        continuation=figures, continuation_tracks=tracks, quarter_map=quarters)
    return sorted(events), performance, sections
