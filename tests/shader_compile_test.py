"""Fail if any shader program is first created or compiled outside loading.

Checks three layers:
1. Static guard: no reachable `make_shader(...)` call passes `warm = false` (which skips
   loading-screen warm-up and stalls on first draw in WebGL2 / OpenGL).
2. Live tour (AEGEAN_SHADER_TOUR=1): visits every weather (Fair, Towers, Overcast, Front,
   Rain + cockpit windscreen rain, Thunderstorm + lightning, Fog, Meltemi, Calm), night
   (stars + town lights), dusk, solar eclipse totality, Hotel Ancora bar room (evening & day),
   hotel stay room, far port (Kalyrassa), canal city & rivers (Neravessa), and ashore at the
   dock, asserting zero shader programs are created or first-linked after loading.
3. Title loading -> play handover (AEGEAN_TITLE=1, AEGEAN_SHADER_AUDIT=1): asserts loading
   finishes with 0 pending shaders and zero programs are created or first-linked after the
   loading card drops.
"""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Explicitly unreachable, replaced-at-startup, or debug-flag-only shaders allowed to pass warm=false.
WARM_FALSE_ALLOWLIST = {
    ("src/birds.jo", "bird_sh"),            # replaced by src/curved_world.jo at startup
    ("src/objects.jo", "obj_sh"),           # replaced by src/curved_world.jo at startup
    ("src/objects.jo", "obj_plain_sh"),     # replaced by src/curved_world.jo at startup
    ("src/objects.jo", "obj_inst_sh"),      # replaced by src/curved_world.jo at startup
    ("src/objects.jo", "obj_far_sh"),       # replaced by src/curved_world.jo at startup
    ("src/objects.jo", "bar_room_sh"),      # replaced by src/curved_world.jo at startup
    ("src/objects.jo", "hull_sh"),          # replaced by src/curved_world.jo at startup
    ("src/shadow.jo", "shadow_sh"),         # replaced by curved_shadow_sh; never drawn
    ("src/trails.jo", "trail_sh"),          # replaced by src/curved_world.jo at startup
    ("src/wake.jo", "wake_sh"),             # replaced by src/curved_world.jo at startup
    ("src/world_terrain.jo", "billow_near_sh"),  # unused variant
}


def check_static_warm_false():
    bad = []
    pat = re.compile(r"^\s*([\w.]+)\s*=\s*make_shader\(.*,\s*false\s*\)")
    files = [ROOT / "aegean.jo"] + sorted((ROOT / "src").glob("*.jo"))
    for path in files:
        rel = str(path.relative_to(ROOT))
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            code = line.split("#", 1)[0]
            m = pat.match(code)
            if m:
                target = m.group(1)
                if (rel, target) not in WARM_FALSE_ALLOWLIST:
                    bad.append(f"{rel}:{lineno}: {target} passes warm=false")
    assert not bad, "Reachable shaders must not pass warm=false:\n" + "\n".join(bad)


def run_bin(binary, extra_env, frames=200, timeout=600):
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    with tempfile.TemporaryDirectory(prefix="aegean-shader-audit-") as tmp:
        env.update(
            SLOPPY_NO_AUDIO="1",
            SLOPPY_THREADS=env.get("SLOPPY_THREADS", "1"),
            SLOPPY_FIXED_STEP="1",
            SLOPPY_FRAMES=str(frames),
            SLOPPY_WINDOW="160x90",
            SLOPPY_SAVE_DIR=tmp,
            **extra_env,
        )
        r = subprocess.run(
            [str(binary)],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    out = r.stdout + "\n" + r.stderr
    assert r.returncode == 0, f"aegean binary failed (rc={r.returncode}):\n{out[-3000:]}"
    return out


def main():
    t0 = time.time()
    check_static_warm_false()
    print("ok  static warm=false guard", flush=True)

    with tempfile.TemporaryDirectory(prefix="aegean-shader-bin-") as tmpdir:
        binary = Path(tmpdir) / "aegean-audit"
        build = subprocess.run(
            ["sloppy", "build", "--release", "aegean.jo", "-o", str(binary)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert build.returncode == 0, build.stdout + "\n" + build.stderr

        out = run_bin(binary, {"AEGEAN_TITLE": "0", "AEGEAN_SHADER_TOUR": "1"}, frames=120)
        assert "SHADER_AUDIT_MARK" in out, out[-2000:]
        assert "SHADER_TOUR_DONE stops=18 violations=0" in out, out[-3000:]
        assert "SHADER_COMPILE_OUTSIDE_LOADING" not in out, out[-3000:]
        print(f"ok  scripted tour (18 stops, {time.time() - t0:.1f} s)", flush=True)

        out2 = run_bin(
            binary,
            {"AEGEAN_TITLE": "1", "AEGEAN_TITLE_SEED": "1", "AEGEAN_SHADER_AUDIT": "1", "AEGEAN_TITLE_PICK": "new", "AEGEAN_NO_WORLD": "1"},
            frames=900,
        )
        assert "SHADER_AUDIT_MARK phase=title_ready" in out2, out2[-2000:]
        assert "SHADER_COMPILE_OUTSIDE_LOADING" not in out2, out2[-3000:]
        print(f"ok  title loading -> play handover ({time.time() - t0:.1f} s total)", flush=True)


if __name__ == "__main__":
    main()
