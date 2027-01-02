"""Furniture and fittings that more than one place has, drawn with the cartoon
pen. Look here before you draw a sofa, a plant, a rope on posts, a rail or a lift
again, and add what is missing here and not in the module of one room.

A drawing works in its own coordinates (y down, its foot on the bottom of its
frame, or at the `foot` or the `y` that it is given). `T(draw)` makes a
`Piece.draw` of it. A place gives its own colours where a function takes them.
`stamp` puts the picture of a prop of another kit on a canvas, so that a good
drawing is used again and not copied.
"""
from __future__ import annotations

import math

import numpy as np

from ._toon_pen import Toon, blend, box as rect, oval, path, poly, spiral, toon

INKY, COOL, WARM = (34, 20, 44), (64, 34, 84), (255, 246, 220)
PLUM, PLUM_DARK, PLUM_DEEP, PLUM_LIGHT = (104, 66, 106), (62, 38, 70), (40, 26, 50), (156, 112, 154)
MARI, CREAM, LILAC_DARK = (240, 168, 48), (248, 238, 222), (182, 160, 186)
VELVET, VELVET_DARK, VELVET_LIGHT = (232, 156, 44), (178, 104, 34), (255, 206, 112)
BRASS, BRASS_DARK, BRASS_LIGHT = (232, 176, 72), (166, 104, 42), (255, 228, 154)
OAK, OAK_DARK, OAK_LIGHT = (142, 84, 58), (94, 52, 46), (190, 126, 84)
CHROME, CHROME_DARK, CHROME_LIGHT = (164, 170, 190), (100, 102, 126), (226, 232, 242)
LEAF, LEAF_DARK = (74, 134, 86), (38, 86, 70)


def T(draw, *args, **kw):
    return toon(lambda p: draw(p, *args, **kw), INKY, COOL, WARM)


def stamp(c, image, x0, y0, x1, y1):
    """Put `image` on the canvas `c`, in the box from (x0, y0) to (x1, y1)."""
    from PIL import Image

    size = (round((x1 - x0) * c.k), round((y1 - y0) * c.k))
    left, top = round((x0 - c.o[0]) * c.k), round((y0 - c.o[1]) * c.k)
    sheet = Image.new("RGBA", (c.W, c.H))
    # Premultiplied, so that no dark or light edge comes from clear pixels.
    small = image.convert("RGBA").convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    sheet.paste(small, (left, top))
    data = np.asarray(sheet, np.float32)
    c.paint(data[..., 3] / 255.0, data[..., :3])


def fitted(draw, own, place, **kw):
    """A `Piece.draw` that puts the drawing of one of these, whose box is `own`,
    in the box `place` of another piece's frame."""
    def run(c, _k):
        size = (round((place[2] - place[0]) * c.k), round((place[3] - place[1]) * c.k))
        pen = Toon(INKY, COOL, WARM)
        draw(pen, **kw)
        stamp(c, pen.image(own[0], own[1], own[2] - own[0], own[3] - own[1], size), *place)
    return run


#: The boxes of the pieces, for `fitted`: x0, y0, x1, y1.
PLANT_BOX, COAT_STAND_BOX, TOPIARY_BOX = (-20, -12, 76, 96), (-4, -8, 56, 92), (5, -3, 51, 96.5)


def rope_on_posts(p, x0, x1, foot, high=48, *, sag=19, s=1.0, cloth=(196, 40, 52), metal=BRASS, warm=WARM):
    """A soft rope between two posts. `high` is the height of the balls."""
    top = foot - high
    a, b = x0 + 2 * s, x1 - 2 * s
    hang = lambda dx, dy: path([(a + dx + (b - a - 2 * dx) * i / 8, top + (7 + dy) * s + sag * s * math.sin(i / 8 * math.pi)) for i in range(9)])
    p.line(hang(0, 0), 11 * s)
    p.line(hang(0, 0), 6.6 * s, cloth)
    p.line(hang(2 * s, -2), 1.8 * s, blend(cloth, warm, .5))
    for x in (x0, x1):
        at = lambda dx, y: f"{x + dx * s},{y}"
        p.shape(f"M {at(-13, foot)} C {at(-12, foot - 8 * s)} {at(-4, foot - 7 * s)} {at(-3.4, foot - 14 * s)} L {at(-3.4, top + 4 * s)} L {at(3.4, top + 4 * s)} L {at(3.4, foot - 14 * s)} "
                f"C {at(4, foot - 7 * s)} {at(12, foot - 8 * s)} {at(13, foot)} Z", metal, 2.4 * s ** .5, 3 * s, 1.6 * s)
        p.shape(oval(x, top, 7 * s), metal, 2.4 * s ** .5, 2.6 * s, 1.8 * s)


def chain(p, x, y0, y1, s=1.0):
    """A chain that hangs: a link from the front, then one from the side. A length
    of a multiple of 20 `s` meets the next one."""
    n = round((y1 - y0) / (20 * s))
    for k in range(n):
        y = y0 + 20 * s * k
        p.line(f"M {x},{y + 12.4 * s} L {x},{y + 17.8 * s}", 5.6 * s)
        p.line(f"M {x},{y + 11 * s} L {x},{y + 19 * s}", 3 * s, CHROME)
    for k in range(n):
        y = y0 + 20 * s * k
        link = rect(x - 3.6 * s, y - 1 * s, x + 3.6 * s, y + 11 * s, 3.6 * s)
        p.line(link, 5 * s)
        p.line(link, 2.6 * s, CHROME)
        p.line(f"M {x - 4 * s},{y + 2 * s} L {x - 4 * s},{y + 8 * s}", s, CHROME_LIGHT)


def desk_bell(p, x, foot):
    """A bell for a counter: a brass dome on a wooden foot, with the button on top."""
    y = foot - 30
    p.shape(rect(x - 11, y + 26.4, x + 11, foot, 1.4), OAK, ink=1.4, shade=0, lit=0)
    p.shape(f"M {x - 8.6},{y + 26.6} Q {x - 8},{y + 15.6} {x},{y + 15.6} Q {x + 8},{y + 15.6} {x + 8.6},{y + 26.6} Z", BRASS, ink=1.6, shade=(3, 0), lit=0, dark=BRASS_DARK,
            marks=lambda: p.line(f"M {x - 4.6},{y + 24} Q {x - 4.4},{y + 19.4} {x - 1.4},{y + 18.4}", 1.8, BRASS_LIGHT))
    p.line(f"M {x},{y + 15} L {x},{y + 12.6}", 2)
    p.shape(oval(x, y + 11.6, 3, 1.7), BRASS_LIGHT, ink=1.3, shade=0, lit=0)


def brass_rail(p, x0, x1, y, high=21):
    """A brass rail on turned balusters, over the walk at `y`."""
    n = max(1, int((x1 - x0 - 15) // 13))
    for k in range(n):
        baluster(p, x0 + 13 + k * (x1 - x0 - 15) / n, y, high - 2)
    p.line(f"M {x0},{y - high} L {x1},{y - high}", 6)
    p.line(f"M {x0},{y - high} L {x1},{y - high}", 3.4, BRASS)
    p.line(f"M {x0 + 4},{y - high - 1} L {x1 - 3},{y - high - 1}", 1, BRASS_LIGHT)


def _blade(p, root, tip, bend, wide, tone):
    """A broad leaf on its stalk: the light half, the dark half and the rib."""
    (x0, y0), (x1, y1) = root, tip
    dx, dy = x1 - x0, y1 - y0
    q = math.hypot(dx, dy)
    nx, ny = -dy / q, dx / q
    at = lambda u, v: (x0 + dx * u + nx * (v + bend * 4 * u * (1 - u)), y0 + dy * u + ny * (v + bend * 4 * u * (1 - u)))
    p.line(path([at(u, 0) for u in (0, .15, .3, .45)]), 3.2)
    p.line(path([at(u, 0) for u in (0, .15, .3, .45)]), 1.4, LEAF)
    side = lambda s: [at(u, s * wide * k) for u, k in ((.36, .30), (.46, .80), (.60, 1.0), (.76, .78), (.90, .36))]
    p.shape(path([at(.30, 0), *side(1), at(1.02, 0), *side(-1)[::-1]], close=True), tone, ink=1.8, shade=0, lit=0,
            marks=lambda: (p.fill(poly([at(.26, 0), *[at(u, wide * 1.3) for u in (.3, .6, .9)], at(1.1, 0)]), blend(tone, LEAF_DARK, .7)),
                           [p.line("M {:.1f},{:.1f} L {:.1f},{:.1f}".format(*at(u, 0), *at(u + .12, s * wide * .8)), .9, blend(tone, (226, 240, 170), .35)) for u in (.46, .58, .70) for s in (-1, 1)]))
    p.line(path([at(u, 0) for u in (.28, .5, .75, .98)]), 1.2, blend(tone, (226, 240, 170), .5))


def broadleaf_plant(p, pot=PLUM, pot_dark=PLUM_DARK, pot_light=PLUM_LIGHT, mark=MARI):
    """A rubber plant in a glazed pot on three small feet."""
    light = blend(LEAF, (150, 200, 110), .35)
    for root, tip, bend, wide, tone in (((26, 70), (2, 12), -5, 8, LEAF_DARK), ((30, 70), (56, 10), 5, 8, LEAF_DARK), ((28, 70), (28, -6), 0, 8.4, LEAF),
                                        ((26, 70), (-14, 36), -7, 8, LEAF), ((30, 70), (70, 38), 7, 8, LEAF), ((27, 70), (14, 26), -3, 7.6, light),
                                        ((29, 70), (43, 28), 3, 7.6, light), ((26, 70), (-6, 60), -8, 6.6, light), ((30, 70), (62, 60), 8, 6.6, light)):
        _blade(p, root, tip, bend, wide, tone)
    _glazed_pot(p, 28, pot, pot_dark, pot_light, mark)


def _glazed_pot(p, x, pot, pot_dark, pot_light, mark):
    """A pot on three small feet, its middle at `x`, from 67 down to 95."""
    for side in (-10, 10):
        p.shape(oval(x + side, 93, 3.2, 2.8), BRASS_DARK, ink=1.5, shade=0, lit=0)
    p.shape(f"M {x - 17},72 L {x + 17},72 Q {x + 18},86 {x + 10},93 L {x - 10},93 Q {x - 18},86 {x - 17},72 Z", pot, ink=2, shade=(7, 0), lit=0, dark=pot_dark,
            marks=lambda: (p.fill(f"M {x - 14},74 L {x - 9},74 Q {x - 9},84 {x - 5},91 L {x - 9},91 Q {x - 15},84 {x - 14},74 Z", pot_light),
                           [p.fill(poly([(at, 77), (at + 3.4, 82), (at, 87), (at - 3.4, 82)]), mark) for at in (x - 7, x + 2, x + 11)]))
    p.shape(rect(x - 19, 67, x + 19, 74, 3), BRASS, ink=2, shade=(0, 3), lit=0, dark=BRASS_DARK)
    p.fill(oval(x, 68.4, 15, 1.4), INKY)


def topiary(p, pot=(196, 98, 62), pot_dark=(146, 62, 46), pot_light=(226, 142, 98), mark=CREAM):
    """A clipped bay tree in the same pot: a round head on a bare stem."""
    p.shape(rect(26, 38, 30, 69, 1), OAK, ink=1.7, shade=(1.6, 0), lit=0, dark=OAK_DARK)
    head = [(28 + 13 * math.cos(math.tau * k / 9), 21 + 13 * math.sin(math.tau * k / 9), 7.4) for k in range(9)]
    p.puffs([*head, (24, 16, 9), (33, 24, 9), (27, 22, 10)], LEAF, ink=2, curls=1.3, shine=.4)
    _glazed_pot(p, 28, pot, pot_dark, pot_light, mark)


def button_sofa(p, cloth=VELVET, cloth_dark=VELVET_DARK, cloth_light=VELVET_LIGHT):
    """A button-back sofa of velvet. Its back is one long roll."""
    for x in (10, 122):
        p.shape(f"M {x - 4},36 L {x + 4},36 L {x + 2.4},43.6 L {x - 2.4},43.6 Z", OAK_DARK, ink=1.6, shade=0, lit=0)

    def tufts():
        for r, y in enumerate((9, 18)):
            for n in range(-1, 9):
                x = 18 + n * 16 + (8 if r else 0)
                p.line(f"M {x},{y} Q {x + 4},{y + 6} {x + 8},{y + 9}", 1.1, cloth_dark)
                p.line(f"M {x},{y} Q {x - 4},{y + 6} {x - 8},{y + 9}", 1.1, cloth_dark)
                p.fill(oval(x, y, 1.7), cloth_dark)
                p.fill(oval(x - 1.6, y - 2.6, 2.4, 1.2), cloth_light)
    p.shape("M 10,30 L 10,10 Q 10,1.4 20,1.4 L 112,1.4 Q 122,1.4 122,10 L 122,30 Z", cloth, ink=2, shade=0, lit=(0, 2.2), marks=tufts, light=cloth_light)
    p.shape(rect(8, 31, 124, 39.4, 2), cloth_dark, ink=1.8, shade=0, lit=0)
    for a, b in ((14, 48.6), (48.6, 83.4), (83.4, 118)):
        p.shape(rect(a, 22, b, 32.6, 4), cloth, ink=1.8, shade=(0, 3.4), lit=(0, 2.4), dark=cloth_dark, light=cloth_light)
    for s, o in ((1, 0), (-1, 132)):
        f = lambda u: o + s * u
        p.shape(f"M {f(2)},39.4 L {f(2)},20 Q {f(-1)},9.4 {f(9)},9.4 Q {f(18.4)},9.6 {f(17)},19 Q {f(16.4)},22 {f(15.6)},24 L {f(15.6)},39.4 Z", cloth, ink=2, shade=0, lit=0)
        p.fill(rect(min(f(4), f(13.6)), 25, max(f(4), f(13.6)), 38), blend(cloth, cloth_dark, .35))
        p.line(spiral(f(8.8), 17.2, 5.8, 1.5, s), 1.5, cloth_dark)
        for y in (26, 31, 36):
            p.fill(oval(f(3.8), y, 1), BRASS_LIGHT)


def _coat(p, x, y, s, tone, long):
    """A coat on its hanger: a shoulder, a sleeve, lapels and buttons."""
    dark = blend(tone, INKY, .38)
    p.line(f"M {x},{y - 3} q 3,-1 2.4,-4 q -1.4,-2.8 -4,-.6", 1.4)
    p.shape(f"M {x - 4},{y} Q {x - 10},{y + 2} {x - 11},{y + 10} L {x - 12},{y + long * .72} L {x - 7.4},{y + long * .74} L {x - 7.6},{y + long} L {x + 7.6},{y + long} L {x + 7.4},{y + long * .74} "
            f"L {x + 12},{y + long * .72} L {x + 11},{y + 10} Q {x + 10},{y + 2} {x + 4},{y} Z", tone, ink=1.8, shade=(3.4, 0), lit=0, dark=dark)
    for q in (-1, 1):
        p.line(f"M {x + q * 7},{y + 13} L {x + q * 7.4},{y + long * .72}", 1.2, dark)
        p.shape(poly([(x + q * 4, y), (x + q * 7, y + 12), (x, y + 21)]), blend(tone, CREAM, .25), ink=1.2, shade=0, lit=0)
    p.line(f"M {x},{y + 21} L {x},{y + long}", 1.3, dark)
    for k in range(3):
        p.fill(oval(x + 2.6, y + 27 + k * 7, 1.1), BRASS_LIGHT)


def coat_stand(p, coats=(PLUM, VELVET, (182, 160, 186)), hat=None):
    """A stand of bent wood with three coats: east, west and middle. None is an
    empty hook. `hat` is the colour of a hat on the east hook."""
    for s in (-1, 1):
        d = path([(26, 74), (26 + s * 5, 84), (26 + s * 17, 90.4)])
        p.line(d, 5.6)
        p.line(d, 2.8, OAK)
    p.shape(rect(23.4, 7, 28.6, 90, 1.5), OAK, ink=1.8, shade=(2, 0), lit=0, dark=OAK_DARK)
    for s in (-1, 1):
        d = path([(26, 22), (26 + s * 9, 19), (26 + s * 17, 11), (26 + s * 14, 6.4)])
        p.line(d, 5)
        p.line(d, 2.4, OAK_LIGHT)
        p.shape(oval(26 + s * 14, 5.6, 2.1), BRASS, ink=1.3, shade=0, lit=0)
    for x, y, long, tone in zip((41, 11, 26), (16, 16, 18), (50, 50, 54), coats):
        if tone:
            _coat(p, x, y, 1, tone, long)
    p.shape(oval(26, 5, 4.2), BRASS, ink=1.7, shade=(1.4, 1.4), lit=0, dark=BRASS_DARK)
    p.shape(rect(20.6, 79, 31.4, 84, 1.6), BRASS, ink=1.5, shade=0, lit=0)
    if hat:
        dark = blend(hat, INKY, .4)
        p.shape("M 33,5 Q 33,-6 40,-5 Q 47,-6 47,5 Z", hat, ink=1.8, shade=(3, 0), lit=0, dark=dark)
        p.fill(rect(33.8, 1.6, 46.4, 4.4), dark)
        p.shape(oval(40, 5.6, 11.4, 2.6), hat, ink=1.8, shade=(0, 1.4), lit=0, dark=dark)


def baluster(p, x, y, high):
    p.line(f"M {x},{y} L {x},{y - high}", 3.6)
    p.line(f"M {x},{y} L {x},{y - high}", 1.5, BRASS)
    p.shape(oval(x, y - high * .42, 2.3, 4.2), BRASS, ink=1.3, shade=0, lit=(.8, .8), light=BRASS_LIGHT)


def stage_lamp(p, x, y, s=1.0):
    """A stage lamp that hangs from a bar, with its fins and its lens."""
    p.line(f"M {x},{y} L {x},{y + 4 * s}", 2.6)
    p.shape(rect(x - 6 * s, y + 3 * s, x + 6 * s, y + 9 * s, 2), CHROME_DARK, ink=1.5, shade=0, lit=(0, 1.4), light=CHROME)
    p.shape(poly([(x - 6 * s, y + 8 * s), (x + 6 * s, y + 8 * s), (x + 9.6 * s, y + 22 * s), (x - 9.6 * s, y + 22 * s)]), (74, 66, 92), ink=1.7, shade=(3, 0), lit=(2, 0), light=CHROME_DARK, dark=(48, 42, 64),
            marks=lambda: [p.line(f"M {x - 10 * s},{y + k * s} L {x + 10 * s},{y + k * s}", 1, INKY) for k in (12, 15.4)])
    p.shape(rect(x - 10.6 * s, y + 20.6 * s, x + 10.6 * s, y + 24.6 * s, 1.6), BRASS_LIGHT, ink=1.5, shade=0, lit=0)


def lamp_bar(p, x0, x1, y, lamps, hang):
    for x in hang:
        p.shape(rect(x - 1.8, hang[x], x + 1.8, y + 2), CHROME_DARK, ink=1.4, shade=0, lit=0)
    for x in lamps:
        stage_lamp(p, x, y + 9)
    p.shape(rect(x0, y, x1, y + 11, 2.4), CHROME_DARK, ink=1.9, shade=(0, 4), lit=(0, 2.4), dark=(74, 74, 98), light=CHROME_LIGHT)
    for x in range(int(x0) + 8, int(x1) - 4, 16):
        p.fill(oval(x, y + 6.4, 1.2), INKY)


def singers_microphone(p):
    """A singer's microphone and its speaker, kept dusted."""
    # The speaker: a wooden case, grille cloth and two brass rings.
    p.shape(rect(33, 21, 81, 73.4, 4), PLUM_DARK, ink=2, shade=(4, 0), lit=(2, 2), dark=PLUM_DEEP, light=PLUM_LIGHT)

    def cloth():
        for k in range(-60, 60, 5):
            p.line(f"M {57 + k},24 l 50,50", .8, PLUM_LIGHT)
            p.line(f"M {57 + k},24 l -50,50", .8, PLUM_LIGHT)
    p.shape(rect(37.6, 25.6, 76.4, 69, 3), PLUM_DEEP, ink=1.4, shade=0, lit=0, marks=cloth)
    for x, y, r in ((57, 34, 5.6), (57, 54, 13)):
        p.shape(oval(x, y, r + 1.6), BRASS, ink=1.5, shade=(1.6, 1.6), lit=0, dark=BRASS_DARK)
        p.shape(oval(x, y, r - 1), (62, 54, 82), ink=1.2, shade=0, lit=0)
        if r > 8:
            p.line(oval(x, y, r - 4), 1, CHROME_DARK)
        p.shape(oval(x, y, r * .34), CHROME, ink=1.1, shade=0, lit=(.8, .8), light=CHROME_LIGHT)
    for x in (39.4, 74.6):
        for y in (27.4, 67):
            p.fill(oval(x, y, 1), BRASS_LIGHT)
    # The stand and its heavy foot.
    p.shape("M 2,73.4 Q 3,68 14,67.6 Q 25,68 26,73.4 Z", CHROME_DARK, ink=1.7, shade=0, lit=(0, 1.8), light=CHROME_LIGHT)
    p.shape(rect(12.4, 22, 15.6, 69), CHROME, ink=1.5, shade=(1.2, 0), lit=0, dark=CHROME_DARK)
    p.shape(rect(11, 42, 17, 47, 1.4), CHROME_LIGHT, ink=1.3, shade=0, lit=0)
    p.line(path([(14, 66), (22, 68), (27, 62), (33, 64)]), 1.8)
    # The head: a chrome capsule with ribs.
    p.shape("M 9.6,20 L 18.4,20 L 17,25 L 11,25 Z", CHROME_DARK, ink=1.4, shade=0, lit=0)

    def ribs():
        for x in (10, 14, 18):
            p.line(f"M {x},1 L {x},20", 1.5, INKY)
        p.fill(rect(4, 9.4, 24, 12.6), BRASS)
    p.shape("M 6.6,14 L 6.6,8.4 Q 6.6,.8 14,.8 Q 21.4,.8 21.4,8.4 L 21.4,14 Q 21,20.6 14,20.6 Q 7,20.6 6.6,14 Z", CHROME, ink=1.8, shade=(3, 0), lit=(1.6, 1.6), marks=ribs, dark=CHROME_DARK, light=CHROME_LIGHT)


def water_cooler_case(p):
    """The cooler without its bubbles: a glass bottle upside down in an old
    enamelled case, with two taps and a tray."""
    def shine():
        p.fill(rect(5, 0, 29, 6), (206, 238, 250))
        p.fill("M 9.4,8 Q 8.6,18 10,26 L 13,26 Q 12,18 12.6,8 Z", (232, 248, 255))
        for y in (12, 20):
            p.line(f"M 5,{y} Q 17,{y + 3} 29,{y}", 1.1, (98, 164, 206))
    p.shape("M 9,1.2 L 25,1.2 Q 29,1.6 29,6 L 29,24 Q 29,30 22,31.6 L 21,36 L 13,36 L 12,31.6 Q 5,30 5,24 L 5,6 Q 5,1.6 9,1.2 Z", (142, 202, 234), ink=1.8, shade=(3.4, 0), lit=0, dark=(92, 158, 204), marks=shine)
    for x in (6.6, 27.4):
        p.shape(rect(x - 2.6, 80, x + 2.6, 83.4, 1), OAK_DARK, ink=1.4, shade=0, lit=0)
    p.shape(rect(2, 37, 32, 81, 3.4), (246, 236, 222), ink=1.9, shade=(5, 0), lit=0, dark=LILAC_DARK)
    p.shape(rect(1, 34, 33, 39.6, 2), BRASS, ink=1.7, shade=(0, 2.4), lit=0, dark=BRASS_DARK)
    p.shape(rect(6, 43, 28, 60, 2.4), PLUM_DARK, ink=1.5, shade=0, lit=0)
    for x, tone in ((12, (206, 62, 66)), (22, (84, 146, 206))):
        p.shape(rect(x - 1.6, 45, x + 1.6, 52, .8), CHROME, ink=1.1, shade=0, lit=0)
        p.shape(oval(x, 45.4, 3, 1.9), tone, ink=1.2, shade=0, lit=0)
    p.shape(rect(7, 57.4, 27, 61, 1), CHROME, ink=1.3, shade=0, lit=0)
    p.shape(poly([(17, 65), (21, 71), (17, 77), (13, 71)]), MARI, ink=1.3, shade=0, lit=0)


def open_car(frame, span, floor):
    """An open car of the lift: a floor, two posts and a roof with a crown. It is
    seen through, so a rider is never hidden."""
    p = Toon(INKY, COOL, WARM)
    (x0, x1), top = span, floor
    for x, s in ((x0 + 4, 1), (x1 - 4, -1)):
        d = f"M {x + s * 2},52 Q {x + s * 11},53 {x + s * 11},62 L {x + s * 11},76 Q {x + s * 11},85 {x + s * 2},86"
        p.line(d, 5.6)
        p.line(d, 2.8, BRASS_LIGHT)
        p.shape(rect(x - 3.6, 14, x + 3.6, top + 2), BRASS, ink=2, shade=(2.4, 0), lit=(1.2, 0), dark=BRASS_DARK, light=BRASS_LIGHT)
        for y in (20, top - 9):
            p.shape(rect(x - 5, y, x + 5, y + 6, 1.4), BRASS_DARK, ink=1.5, shade=0, lit=(0, 1.8), light=BRASS)
        p.shape(f"M {x + s * 3},16 L {x + s * 19},16 Q {x + s * 6},19 {x + s * 3},31 Z", BRASS_DARK, ink=1.6, shade=0, lit=0)
    m = (x0 + x1) / 2
    p.shape(f"M {x0 - 4},16 L {x0 - 4},9 Q {m},-1 {x1 + 4},9 L {x1 + 4},16 Z", PLUM, ink=2.2, shade=(0, 3), lit=(0, 2.4), dark=PLUM_DARK, light=PLUM_LIGHT)
    p.shape(poly([(m, 2.6), (m + 6, 9), (m, 15.4), (m - 6, 9)]), MARI, ink=1.6, shade=0, lit=0)
    p.shape(rect(x0, top, x1, top + 17, 2.4), PLUM_DARK, ink=2.2, shade=0, lit=0, marks=lambda: [p.fill(poly([(x, top + 7), (x + 4, top + 11), (x, top + 15), (x - 4, top + 11)]), MARI) for x in np.arange(x0 + 10, x1 - 4, 15.3)])
    p.shape(rect(x0 - 1, top, x1 + 1, top + 5, 1), CREAM, ink=1.8, shade=(0, 1.6), lit=0, dark=LILAC_DARK)
    return p.image(0, 0, *frame, frame)


__all__ = ["T", "stamp", "rope_on_posts", "chain", "desk_bell", "brass_rail", "baluster", "button_sofa", "broadleaf_plant", "coat_stand", "stage_lamp", "lamp_bar",
           "singers_microphone", "water_cooler_case", "open_car"]
