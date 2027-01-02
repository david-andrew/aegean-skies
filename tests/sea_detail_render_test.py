"""Headless render guard for the approved three-scale circular sea painter.
Run serially: python3 tests/sea_detail_render_test.py. Requires Pillow and Sloppy.
The baseline was rendered from the 171834b painter in precision_view's reference path.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parents[1]

def main():
    baseline = json.loads((ROOT / 'tests/baselines/sea_detail.json').read_text())
    scratch = Path.home() / 'dev/tmp/aegean-skies/sea-detail-test'
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as work:
        shot = Path(work) / 'marks.png'
        env = dict(os.environ, DISPLAY='', WAYLAND_DISPLAY='', SLOPPY_NO_AUDIO='1',
                   SLOPPY_THREADS='1', SLOPPY_FRAMES='2', PRECISION_MARKS='1',
                   SLOPPY_WINDOW='640x360', SLOPPY_SCREENSHOT=str(shot), SLOPPY_SAVE_DIR=work)
        env.pop('DISPLAY', None)
        env.pop('WAYLAND_DISPLAY', None)
        env.pop('PRECISION_BEFORE', None)
        env.pop('PRECISION_AT', None)
        subprocess.run(['sloppy', 'tools/precision_view.jo'], cwd=ROOT, env=env, check=True)
        with Image.open(shot) as image:
            assert image.size == (baseline['width'], baseline['height'])
            pixels = list(image.convert('RGB').getdata())
        signal = sum(max(p)-128 > 32 or 128-min(p) > 32 for p in pixels)
        ratio = signal / baseline['contrast_pixels']
        assert abs(ratio-1) <= baseline['tolerance'], f'Sea detail changed: {signal} pixels, reference ratio {ratio:.3f}'
        print(f'Sea detail: {signal} contrast pixels; reference ratio {ratio:.3f}')
        # Exercise the actual material as well: a wind gate downstream of the
        # painter must not silently erase it. Fair-water baselines are from
        # 171834b; calm retains at least 40% despite losing wave/crest contrast.
        env.pop('PRECISION_MARKS')
        # This view faces north. Keep testing the original light from ahead
        # against 171834b. Also check the game's southern sun against the
        # same angle on the last build before the sky turned. At sunset
        # the sun is due west, so the two views coincide.
        cases = [(hour, count, '1') for hour, count in baseline['material'].items()]
        cases.extend((hour, count, '0') for hour, count in baseline['south_sun'].items())
        for hour, expected, reflect in cases:
            for wind in ['0', '6']:
                env.update(SEA_HOUR=hour, SEA_WIND=wind, SEA_REFLECT_LIGHT=reflect)
                subprocess.run(['sloppy', 'tools/sea_detail_view.jo'], cwd=ROOT, env=env, check=True)
                with Image.open(shot) as image:
                    crop = image.convert('RGB').crop(tuple(baseline['material_roi']))
                difference = ImageChops.difference(crop, crop.filter(ImageFilter.GaussianBlur(2)))
                count = sum(max(p) > 3 for p in difference.getdata())
                ratio = count / expected
                minimum = 0.4 if wind == '0' else 0.9
                report = f'Sea material hour={hour} wind={wind} reflected={reflect}: {count}, reference ratio={ratio:.3f}'
                assert minimum <= ratio <= 1.1, report
                print(report)


if __name__ == '__main__':
    main()
