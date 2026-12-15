"""Assemble the GitHub Pages site using only the published scene and renders."""

import argparse
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'docs'
PREVIEW = ROOT / 'out/preview'


def assets():
    (SITE / 'lib').mkdir(exist_ok=True)
    for name in ('three.core.min.js', 'three.module.min.js', 'LICENSE'):
        shutil.copyfile(PREVIEW / 'walk/lib' / name, SITE / 'lib' / name)
    shutil.copyfile(PREVIEW / 'walk/grove.bin.gz', SITE / 'grove.bin')
    for name in ('VI.png', 'VII.png', 'water.jpg', 'detail.jpg', 'branches-before.png', 'branches-after.png'):
        source = ROOT / 'out/web-build' / name if name.startswith('branches-') else PREVIEW / name
        subprocess.run(['magick', str(source), '-strip', str(SITE / name)], check=True)


def build():
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets', action='store_true', help='Refresh the scene, renders and Three.js from out/')
    options = parser.parse_args()
    SITE.mkdir(exist_ok=True)
    (SITE / '.nojekyll').touch()
    if options.assets:
        assets()
    for name in ('gravel.jpg', 'swallow.json', 'glade.webp', 'fawn.bin', 'fawn.webp'):
        shutil.copyfile(ROOT / 'walk' / name, SITE / name)
    (SITE / 'sounds').mkdir(exist_ok=True)
    for name in ('steps.wav', 'brook.mp3', 'swallows.wav', 'hooves.wav'):
        shutil.copyfile(ROOT / 'walk/sounds' / name, SITE / 'sounds' / name)
    for name in ('index.html', 'main.js', 'audio.js', 'forest.js', 'birds.js', 'water.js',
                 'motion.js', 'minimap.js', 'style.css', 'fawn.js', 'gait.js', 'trails.js', 'grass.js', 'wind.js'):
        text = (ROOT / 'walk' / name).read_text(encoding='utf-8')
        text = text.replace('href="../"', 'href="./gallery.html"')
        text = text.replace('grove.bin.gz?', 'grove.bin?')
        (SITE / name).write_text(text, encoding='utf-8')


if __name__ == '__main__':
    build()
