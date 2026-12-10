"""Render both sisters at identical scale, with floor alignment intact."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import eve, mallory

BG = (239, 237, 242, 255)
INK = (46, 39, 62, 255)
SUB = (92, 86, 103, 255)


def _font(size):
    try:
        return ImageFont.truetype('DejaVuSans.ttf', size)
    except OSError:
        return ImageFont.load_default()


def mesh_height(meshes):
    ys = np.concatenate([mesh.vertices[:, 1] for mesh, _ in meshes])
    return float(np.ptp(ys))


def make_sheet(angles, *, size=320, ss=2, paired=True):
    """Crop horizontal transparent margins only; never fit visible heights."""
    m = mallory.head_scene() + mallory.uniform_full(pose='dossier')
    e = eve.head_scene() + eve.body_scene(full=True, book=True)
    frames = []
    for a in angles:
        pair = [mallory.render(m, a, size=size, ss=ss, full=True),
                eve.render(e, a, size=size, ss=ss, mode='full')]
        # Keep the original vertical frame so the common ground stays fixed.
        frames.append([im.crop((im.getbbox()[0], 0, im.getbbox()[2], size)) for im in pair])
    margin, gap, header = 24, 28, 100
    cell = max(im.width for pair in frames for im in pair) + 40
    if paired:
        width = 2*margin + len(angles)*(2*cell+gap)-gap
        height = header+size+66
    else:
        width = 2*margin + len(angles)*(cell+gap)-gap
        height = header+2*(size+48)+18
    sheet = Image.new('RGBA', (width, height), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 16), 'Mallory & Eve | shared-scale polish', font=_font(26), fill=INK)
    draw.text((margin, 52), f'Eve: {100*mesh_height(e)/mesh_height(m):.1f}% of Mallory height; common floor and scale.', font=_font(15), fill=SUB)
    for col, (a, pair) in enumerate(zip(angles, frames)):
        for row, im in enumerate(pair):
            if paired:
                x = margin+col*(2*cell+gap)+row*cell
                y = header
            else:
                x = margin+col*(cell+gap)
                y = header+row*(size+48)
            sheet.alpha_composite(im, (x+(cell-im.width)//2, y))
            name = ('Mallory', 'Eve')[row]
            draw.text((x+cell//2, y+size+12), f'{name} {a}°', font=_font(14), fill=INK, anchor='mt')
    return sheet


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--sheet', choices=('hero', 'turnaround'), default='hero')
    parser.add_argument('--size', type=int, default=320)
    parser.add_argument('--supersample', type=int, default=2)
    args = parser.parse_args(argv)
    if args.size < 64 or args.supersample < 1:
        parser.error('size must be at least 64 and supersample at least 1')
    hero = args.sheet == 'hero'
    angles = (0, 45, 90) if hero else (-45, 0, 45, 90, 135, 180)
    sheet = make_sheet(angles, size=args.size, ss=args.supersample, paired=hero)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)


if __name__ == '__main__':
    main()
