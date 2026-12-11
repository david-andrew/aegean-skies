"""Land risen from the sea: what is drawn of it is what is stood on (tools/risen_land_check.jo),
under software rendering. Run: python3 tests/risen_land_draw_test.py. Requires Sloppy.
"""
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    env = dict(os.environ, SLOPPY_SOFTWARE='1', SLOPPY_SOFT_SCALE='1', SLOPPY_NO_AUDIO='1', SLOPPY_THREADS='1')
    for name in ('DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(name, None)
    done = subprocess.run(['sloppy', '--release', 'tools/risen_land_check.jo'], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    lines = [line for line in done.stdout.splitlines() if line.startswith('RISEN')]
    assert done.returncode == 0 and lines and lines[-1].startswith('RISEN LAND PASS'), \
        'the new land is not drawn where it is stood on\n' + '\n'.join(done.stdout.splitlines()[-20:])
    print(lines[-1])


if __name__ == '__main__':
    main()
