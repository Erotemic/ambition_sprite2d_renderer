"""Foreground framing cards for the Magic Dimension maximalist pass.

These are intentionally dense, near-camera cards used to frame scenes without
placing clutter on the player plane.
"""
from functools import partial
from math import cos, sin, pi
from random import Random
from PIL import Image, ImageChops

from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve
from .magical_maximal_layers import star, petals, leaf, INK, GOLD, CREAM


def _fade_lr(c, side='left', frac=0.16):
    fw, fh = c.image.size
    mask = Image.new('L', (fw, 1))
    vals = []
    for x in range(fw):
        if side == 'left':
            d = min(1.0, max(0.0, x / (fw * frac)))
        elif side == 'right':
            d = min(1.0, max(0.0, (fw - 1 - x) / (fw * frac)))
        else:
            d = 1.0
        vals.append(round(255 * d**0.9))
    mask.putdata(vals)
    c.image.putalpha(ImageChops.multiply(c.image.getchannel('A'), mask.resize((fw, fh))))


def _fade_top(c, frac=0.28):
    fw, fh = c.image.size
    mask = Image.new('L', (1, fh))
    vals = []
    for y in range(fh):
        d = 1.0 if y > fh * frac else y / (fh * frac)
        vals.append(round(255 * max(0.0, min(1.0, d))**0.9))
    mask.putdata(vals)
    c.image.putalpha(ImageChops.multiply(c.image.getchannel('A'), mask.resize((fw, fh))))


def floral_screen(c, variant=0):
    w, h = c.size
    rng = Random(1200 + variant)
    xoff = 0 if variant == 0 else 18
    for j in range(9):
        cx = xoff + w * (0.16 + 0.072 * j) + rng.uniform(-10, 10)
        cy = h * (0.60 + rng.uniform(-0.06, 0.05))
        rx = w * rng.uniform(0.10, 0.16)
        ry = h * rng.uniform(0.18, 0.28)
        col = rng.choice(('#6db7a4', '#88c7af', '#b2e0b9', '#c39cd8', '#e28eb9'))
        pts = [(cx + rx * cos(a) * (1 + 0.08 * sin(5 * a + j)), cy + ry * sin(a) * (1 + 0.06 * cos(6 * a - j)))
               for a in [i * 2 * pi / 64 for i in range(64)]]
        c.poly(pts, col, None)
    for x in (42, 78, 114, 150, 186, 222):
        x += xoff
        c.line(curve([(x, h - 18), (x + rng.uniform(-8, 8), h * 0.78), (x + rng.uniform(-14, 20), h * 0.60), (x + rng.uniform(-24, 28), h * 0.42)]), '#8d6796', 8)
        c.line(curve([(x + 2, h - 20), (x + rng.uniform(-6, 10), h * 0.77), (x + rng.uniform(-10, 18), h * 0.59), (x + rng.uniform(-20, 24), h * 0.43)]), '#c3a4ca', 1.6)
    for _ in range(95):
        x = rng.uniform(12, w - 12)
        y = rng.uniform(h * 0.32, h * 0.78)
        r = rng.uniform(4, 10)
        if rng.random() < 0.28:
            star(c, x, y, r, rng.choice((GOLD, CREAM, '#ffb0cd')), INK)
        else:
            petals(c, x, y, r, rng.choice(('#f6b2d0', '#f8dd8b', '#f7e9d8', '#d3b2ef')), rng.randint(0, 1))
    _fade_lr(c, 'left' if variant == 0 else 'right')


def overhead_bloom(c, variant=0):
    w, h = c.size
    rng = Random(1330 + variant)
    for basey in (24, 58):
        pts = curve([(18, basey + rng.uniform(-8, 5)), (w * 0.22, basey + 20 + rng.uniform(-5, 10)),
                     (w * 0.49, basey + rng.uniform(-12, 12)), (w * 0.78, basey + 24 + rng.uniform(-6, 9)), (w - 18, basey + rng.uniform(-6, 7))])
        c.line(pts, '#8a6294', 11 if basey == 24 else 8)
        c.line(pts, '#b794be', 1.6)
    for x in [50 + i * 58 for i in range(int((w - 100) / 58) + 1)]:
        y = rng.uniform(18, 95)
        for side in (-1, 1):
            leaf(c, x, y, side * rng.uniform(18, 30), rng.uniform(12, 24), 0.28, rng.choice(('#69b4a5', '#84d0b3', '#cb99dc')))
            leaf(c, x + side * 8, y + 8, side * rng.uniform(12, 28), rng.uniform(12, 24), 0.26, rng.choice(('#7cc2ae', '#b2ddb1', '#d89ebe')))
        if rng.random() < 0.6:
            petals(c, x + rng.uniform(-10, 10), y + rng.uniform(4, 24), rng.uniform(5, 9), rng.choice(('#f4c95f', '#f8dbe7', '#f6afcf')), rng.randint(0, 1))
    for x in range(50, w - 40, 100):
        if (x // 100 + variant) % 2 == 0:
            c.line(curve([(x, 32), (x + 4, 86), (x - 2, 140)]), '#9a72ad', 2)
            star(c, x - 2, 148, 6, GOLD)
    _fade_top(c)


def wetland_reeds(c, variant=0):
    w, h = c.size
    rng = Random(1440 + variant)
    floor = h - 40
    xoff = 16 if variant == 0 else 24
    for i in range(55):
        x = xoff + 18 + i * (w - 92) / 54 + rng.uniform(-5, 5)
        ytop = rng.uniform(h * 0.15, h * 0.55)
        bend = rng.uniform(-26, 26)
        col = rng.choice(('#5d9b7b', '#6ab08b', '#8cb688', '#a7c39b'))
        c.line(curve([(x, floor), (x + bend * 0.24, h * 0.72), (x + bend * 0.7, h * 0.44), (x + bend, ytop)]), col, rng.uniform(2.6, 4.4))
        if i % 5 == (variant % 5):
            heady = ytop + rng.uniform(6, 18)
            c.oval((x + bend, heady), 5, 18, '#8f5d73', INK, .8, angle=rng.uniform(-25, 25))
    for j in range(12):
        cx = rng.uniform(48 + xoff * 0.4, w - 54)
        cy = rng.uniform(h * 0.62, h * 0.86)
        rx = rng.uniform(26, 54)
        ry = rng.uniform(18, 32)
        pts = [(cx + rx * cos(a) * (1 + 0.06 * sin(5 * a)), cy + ry * sin(a) * (1 + 0.07 * cos(6 * a))) for a in [i * 2 * pi / 50 for i in range(50)]]
        c.poly(pts, rng.choice(('#7bb88d', '#95cf9e', '#d7a3d0', '#f0c57d')), None)
        for _ in range(5):
            petals(c, cx + rng.uniform(-rx * 0.35, rx * 0.35), cy + rng.uniform(-ry * 0.25, ry * 0.25), rng.uniform(5, 9), rng.choice(('#f4c95f', '#f6b0cf', '#fff0d0')), rng.randint(0, 1))
    _fade_lr(c, 'left' if variant == 0 else 'right', 0.14)


def desert_frame(c, variant=0):
    w, h = c.size
    rng = Random(1550 + variant)
    floor = h - 26
    crest = curve([(18, h * 0.68 if variant == 0 else h * 0.60), (w * 0.20, h * 0.48), (w * 0.42, h * 0.56), (w * 0.68, h * 0.36), (w - 18, h * 0.50)])
    c.poly(crest + [(w - 18, floor), (18, floor)], '#d494a6', '#a16b90', 2)
    for frac, col in ((.10, '#e9b8a8'), (.24, '#c07ca1'), (.42, '#f2cfaa'), (.58, '#b16c93'), (.76, '#e6b29d')):
        line = [(x, y + (floor - y) * (frac + .03 * sin(x * 0.018 + frac * 7))) for x, y in crest]
        c.poly(line + [(w - 18, floor), (18, floor)], col, None)
    for x in [58 + i * 60 for i in range(int((w - 116) / 60) + 1)]:
        y0 = min(crest, key=lambda p: abs(p[0] - x))[1]
        if (x // 60 + variant) % 2 == 0:
            col = rng.choice(('#66b5a9', '#7cc9b2', '#b78fd0'))
            c.line(curve([(x, y0 + 30), (x - 2, y0 + 6), (x + 4, y0 - 16)]), col, 12)
            for side in (-1, 1):
                c.line(curve([(x, y0 + 10), (x + side * 12, y0 - 2), (x + side * 18, y0 - 18)]), col, 8)
            petals(c, x, y0 - 22, 9, rng.choice(('#f4d37d', '#f7c2d5')), rng.randint(0, 1))
        else:
            rx = rng.uniform(6, 12)
            ht = rng.uniform(24, 50)
            drift = rng.uniform(-5, 5)
            q = [(x - rx, y0 + 14), (x - rx * 0.5 + drift, y0 - ht * 0.5), (x + drift, y0 - ht), (x + rx * 0.5 + drift, y0 - ht * 0.5), (x + rx, y0 + 14)]
            c.poly(q, rng.choice(('#8b77c9', '#55bfc0', '#db8ec0', '#f0be7e')), INK, 1)
            c.poly([q[0], q[1], q[2], (x + drift * 0.5, y0 - ht * 0.58), (x, y0 + 10)], '#f6e7ff', None)
    _fade_lr(c, 'left' if variant == 0 else 'right', 0.13)


def cloud_frame(c, variant=0):
    w, h = c.size
    rng = Random(1660 + variant)
    specs = [(.22, .74, .17, .13), (.40, .67, .19, .14), (.60, .78, .18, .12), (.78, .69, .16, .13)]
    if variant:
        specs = [(.20, .67, .15, .12), (.38, .79, .20, .14), (.64, .69, .18, .13), (.82, .76, .13, .11)]
    for u, v, rx, ry in specs:
        cx, cy = u * w, v * h
        for dx, dy, sx, sy, col in ((-.20, .12, 1.0, 1.0, '#cfaee6'), (.18, .10, 1.0, 1.0, '#f3dff7'), (0, -.06, 1.1, 1.15, '#fff1ea')):
            c.oval((cx + rx * w * dx, cy + ry * h * dy), rx * w * sx, ry * h * sy, col, None)
    for x in range(90, w - 60, 120):
        c.line(curve([(x, 16), (x + 4, 60), (x - 3, 116)]), '#c19ad5', 2)
        if (x // 120 + variant) % 2 == 0:
            star(c, x - 2, 124, 7, GOLD)
        else:
            petals(c, x, 122, 7, '#f7cfe8', 1)
    _fade_top(c, 0.18)


def cave_root_screen(c, variant=0):
    w, h = c.size
    rng = Random(1770 + variant)
    xoff = 0 if variant == 0 else 16
    floor = h - 18
    for x in range(25 + xoff, w - 20, 36):
        length = rng.uniform(h * 0.40, h * 0.92)
        dx = rng.uniform(-18, 18)
        q = curve([(x, 8), (x + dx * 0.2, length * 0.28), (x - dx * 0.2, length * 0.54), (x + dx, length)])
        c.line(q, '#6c4a87', rng.uniform(4.5, 8.5))
        c.line([(a - 1, b) for a, b in q], '#b790ca', 1.2)
        if rng.random() < 0.7:
            y = length * rng.uniform(0.65, 0.95)
            xx = min(q, key=lambda p: abs(p[1] - y))[0]
            star(c, xx + rng.uniform(-4, 4), y + 10, rng.uniform(4, 7), GOLD)
    for i in range(9):
        x = xoff + 30 + i * (w - 76) / 8 + rng.uniform(-8, 8)
        y = floor - rng.uniform(18, 48)
        rx = rng.uniform(18, 34)
        ry = rng.uniform(10, 18)
        pts = [(x + rx * cos(a) * (1 + 0.09 * sin(5 * a + i)), y + ry * sin(a) * (1 + 0.07 * cos(6 * a - i))) for a in [k * 2 * pi / 48 for k in range(48)]]
        c.poly(pts, rng.choice(('#8d6eb9', '#a982ca', '#db9ac4', '#6fb8bf')), None)
        if i % 2 == 0:
            petals(c, x, y - rng.uniform(8, 14), 8, '#f8df8a', i % 2)
    _fade_lr(c, 'left' if variant == 0 else 'right', 0.12)


GROUPS = (
    ('floral_screen_left', (340, 700), partial(floral_screen, variant=0), 'plant'),
    ('floral_screen_right', (340, 700), partial(floral_screen, variant=1), 'plant'),
    ('overhead_bloom_0', (1240, 240), partial(overhead_bloom, variant=0), 'plant'),
    ('overhead_bloom_1', (1240, 240), partial(overhead_bloom, variant=1), 'plant'),
    ('wetland_reeds_left', (360, 740), partial(wetland_reeds, variant=0), 'plant'),
    ('wetland_reeds_right', (360, 740), partial(wetland_reeds, variant=1), 'plant'),
    ('desert_frame_left', (420, 520), partial(desert_frame, variant=0), 'stone'),
    ('desert_frame_right', (420, 520), partial(desert_frame, variant=1), 'stone'),
    ('cloud_frame_0', (1280, 220), partial(cloud_frame, variant=0), 'air'),
    ('cloud_frame_1', (1280, 220), partial(cloud_frame, variant=1), 'air'),
    ('cave_root_screen_left', (360, 700), partial(cave_root_screen, variant=0), 'plant'),
    ('cave_root_screen_right', (360, 700), partial(cave_root_screen, variant=1), 'plant'),
)
ART = {'magical_foreground_' + n: flat_art(size, fn, material) for n, size, fn, material in GROUPS}
TARGETS = targets(ART)
