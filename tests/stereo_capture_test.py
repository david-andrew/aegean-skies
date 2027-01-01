"""Clean captures must keep the whole mix, even when the last frame isn't a picture."""
import os
from pathlib import Path
import subprocess
import tempfile
import wave

from _prebuilt import prebuilt_or_build


ROOT = Path(__file__).resolve().parents[1]


def take(game, folder, condition):
    out = folder / condition
    (out / "save").mkdir(parents=True)
    env = {k: v for k, v in os.environ.items()
           if k not in ("DISPLAY", "WAYLAND_DISPLAY") and not k.startswith("AEGEAN_")}
    env.update(
        SLOPPY_NO_AUDIO="1", SLOPPY_FIXED_STEP="1", SLOPPY_JOYSTICK="0",
        SLOPPY_THREADS="1", SLOPPY_FRAMES="182", SLOPPY_WINDOW="320x180",
        SLOPPY_SCREENSHOT=str(out / "end.png"), SLOPPY_SAVE_DIR=str(out / "save"),
        AEGEAN_NO_WORLD="1", AEGEAN_CAPTURE_READY="1", AEGEAN_TITLE="0",
        AEGEAN_CAPTURE_TAKEOFF=condition, AEGEAN_MISS_TRACE="1", AEGEAN_CAMERA_TRACE="1",
        AEGEAN_CAPTURE_CLEAN="1", AEGEAN_FRAMES_ONLY="1", AEGEAN_FRAMES=f"{out} 1 180 60",
        AEGEAN_AUDIO_CAPTURE=str(out / "mix.wav"), AEGEAN_AUDIO_SECONDS="3",
    )
    run = subprocess.run([str(game)], cwd=ROOT, env=env, text=True,
                         capture_output=True, timeout=240)
    assert run.returncode == 0, run.stderr[-2000:]
    assert sorted(p.name for p in out.glob("f*.png")) == [f"f{i:05}.png" for i in range(3)]
    # play_at pans and attenuates each voice against the last camera.
    # Between two kept pictures the ear must still travel with the plane.
    ears = {int(line.split()[1][2:]): line.split(" x=")[1].split(" dx=")[0]
            for line in run.stdout.splitlines() if line.startswith("CAMTRACE f=")}
    assert all(i in ears for i in range(1, 181)), len(ears)
    assert len({ears[i] for i in range(130, 170)}) > 30
    with wave.open(str(out / "mix.wav"), "rb") as w:
        assert w.getnchannels() == 2 and w.getframerate() == 48000
        assert w.getnframes() == 3 * w.getframerate()
        for _ in range(3):
            assert any(w.readframes(w.getframerate()))
    return [line for line in run.stdout.splitlines() if line.startswith("MISS frame ")]


def main():
    scratch = Path.home() / "dev/tmp/aegean-skies/stereo-test"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        folder = Path(tmp)
        game = prebuilt_or_build("AEGEAN_GAME_BIN", "aegean.jo", folder, "aegean")
        assert not take(game, folder, "1"), "a serviced takeoff acquired the saved engine's wear"
        assert take(game, folder, "worn"), "the worn takeoff lost its misfire"
    print("Clean pictures, uninterrupted stereo, serviced and worn engines OK")


if __name__ == "__main__":
    main()
