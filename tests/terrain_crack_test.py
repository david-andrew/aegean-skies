"""Check for holes in the ground along four flight paths, a pan and two cold arrivals.
Run serially: python3 tests/terrain_crack_test.py. Requires Sloppy.
"""
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
# (the woods glide, a low fast flight over hills, a mountain approach, in to a harbour along the coast)
PATHS = {
    'woods glide': (None, None, None),
    'hills': ('-118000 1250 -128000 0 0 -80 0 -0.1', None, None),
    'mountain': ('-125000 900 -135000 70 -2 0 -1.5708 -0.12', None, None),
    'coast': ('-118500 300 -85800 -29.5 -1.5 -34 0.7147 -0.12', None, None),
    'pan 150m': (None, '-128200 285 -129900 0 24 -0.08', '240 360 480 600 720'),
    # The first mixed-level tiles inland of Pheryarenia were only open for
    # a few frames as they unfolded. All later stills missed the cracks.
    'fishing port arrival': ('-55826.164 96.6414 -188598.64 0 0 0 1.2866 -0.5175', None,
                             '24 40 61 78 80 84 90 96 115 144'),
    # Low enough to pin the exact ground under the observer. Its perimeter
    # initially cuts through the interior of a much larger triangle.
    'low arrival': ('-117950 54 -84897 0 0 0 1.2866 -0.21', None, '24 31 40 55 68 78 85 96 130'),
}


def main():
    env = dict(os.environ, SLOPPY_SOFTWARE='1', SLOPPY_NO_AUDIO='1', SLOPPY_THREADS='1')
    for name in ('DISPLAY', 'WAYLAND_DISPLAY', 'AEGEAN_POP_PATH', 'AEGEAN_POP_ORBIT', 'AEGEAN_CRACK_STILLS', 'AEGEAN_CRACK_OUT', 'AEGEAN_CRACK_TILES'):
        env.pop(name, None)
    for name, (path, orbit, stills) in PATHS.items():
        run_env = dict(env)
        if path:
            run_env['AEGEAN_POP_PATH'] = path
        if orbit:
            run_env['AEGEAN_POP_ORBIT'] = orbit
        if stills:
            run_env['AEGEAN_CRACK_STILLS'] = stills
        if name in ('fishing port arrival', 'low arrival'):
            run_env['AEGEAN_CRACK_TILES'] = '4'
        if name == 'low arrival':
            # Test the inset directly, without a second mesh of beach cells.
            run_env['AEGEAN_COAST'] = '0'
        done = subprocess.run(['sloppy', '--release', 'tools/terrain_crack_check.jo'], cwd=ROOT, env=run_env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = [line for line in done.stdout.splitlines() if line.startswith('TERRAIN CRACKS')]
        assert done.returncode == 0 and lines and lines[-1].startswith('TERRAIN CRACKS PASS'), \
            f'{name}: cracks in the ground\n' + '\n'.join(lines or done.stdout.splitlines()[-20:])
        print(f'{name}: {lines[-1]}')


if __name__ == '__main__':
    main()
