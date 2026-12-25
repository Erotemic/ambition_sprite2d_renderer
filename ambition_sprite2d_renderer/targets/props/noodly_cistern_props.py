"""Draw the pipe parts, valves, pool tiles and key recess of the Noodly Cistern."""

from __future__ import annotations

from ._noodly_detail import arch_courses
import math
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

COPPER = (175, 97, 64)
VERDIGRIS = (67, 124, 117)
IRON = (104, 112, 144)
JOINT = (59, 40, 46)
CREAM = (247, 222, 170)
OPEN = (63, 118, 148)
SHUT = (153, 87, 37)
POOL_TOP, POOL_BED = 784, 864
ROOM_W = 1600
POOLS = ((176, 384), (608, 768), (896, 1040), (1152, 1264))


def pipe(c, points, metal):
    """Fit flanged joints and clamps to the existing mirrored pipe runs."""
    points=[(ROOM_W-x,y) for x,y in points]
    c.put(c.mask(lambda p:p.line(points,15)),JOINT)
    c.put(c.mask(lambda p:p.line(points,12)),metal)
    c.put(c.mask(lambda p:p.line([(x-2,y-2) for x,y in points],2)),mix(metal,CREAM,.57))
    c.put(c.mask(lambda p:p.line([(x+3,y+3) for x,y in points],2)),scale(metal,.72))
    # Orthogonal flange bands along each run, set away from junctions.
    clamps=[]
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        length=abs(x1-x0)+abs(y1-y0)
        for step in range(28,int(length)-20,75):
            t=step/length; clamps.append((x0+(x1-x0)*t,y0+(y1-y0)*t,x0==x1))
    def bands(p,half,thick):
        for x,y,vertical in clamps:
            if vertical: p.rect(x-half,y-thick,x+half,y+thick)
            else:
                # The uppermost run defines the placed fixture bounds.
                h = min(half, 7) if y == 132 else half
                p.rect(x-thick,y-h,x+thick,y+h)
    c.put(c.mask(lambda p:bands(p,10,3.5)),JOINT)
    c.put(c.mask(lambda p:bands(p,8,2)),mix(metal,CREAM,.35))
    c.put(c.mask(lambda p:[p.ellipse(x,y,7 if y == 132 else 10) for x,y in points]),JOINT)
    c.put(c.mask(lambda p:[p.ellipse(x,y,5.7 if y == 132 else 7.8) for x,y in points]),metal)
    c.put(c.mask(lambda p:[p.ring(x,y,5 if y == 132 else 6.5,1.5) for x,y in points]),mix(metal,CREAM,.48))


def plate(c, x, y, wheel, colour, shut=False):
    """Draw a plate with the Roman numeral of the wheel."""
    c.put(c.mask(box(x - 13, y - 10, x + 13, y + 10)), JOINT)
    c.put(c.mask(box(x - 11, y - 8, x + 11, y + 8)), colour)
    bars = [x + 5 * (i - (wheel - 1) / 2) for i in range(wheel)]
    c.put(c.mask(lambda p: [p.rect(b - 1, y - 5, b + 1, y + 5) for b in bars]), CREAM)
    if shut:
        c.put(c.mask(lambda p: p.line([(x - 9, y + 7), (x + 9, y - 7)], 2)), JOINT)


def valve(c, x, y, wheel, metal):
    """Draw the valve above the lever."""
    c.put(c.mask(box(x - 5, y + 15, x + 5, y + 46)), JOINT)
    c.put(c.mask(lambda p: p.ellipse(x, y, 21)), JOINT)
    c.put(c.mask(lambda p: p.ellipse(x, y, 17)), scale(metal, 0.5))
    c.put(c.mask(lambda p: p.ring(x, y, 16, 3)), mix(metal, CREAM, 0.45))
    c.put(c.mask(lambda p: (p.line([(x - 14, y), (x + 14, y)], 2),
                            p.line([(x, y - 14), (x, y + 14)], 2))), metal)
    plate(c, x, y, wheel, scale(metal, 0.67))
    # The numbered hub stays in its original position. Add an eight-spoke
    # wheel, a bolted valve bonnet, and a stem collar above the actual lever.
    c.put(c.mask(box(x-7,y+19,x+7,y+35)),JOINT)
    c.put(c.mask(box(x-5,y+20,x+5,y+34)),metal)
    c.put(c.mask(box(x-10,y+31,x+10,y+36)),mix(metal,CREAM,.4))
    c.put(c.mask(lambda p:p.ring(x,y,21,3)),JOINT)
    c.put(c.mask(lambda p:p.ring(x,y,19,2.5)),mix(metal,CREAM,.55))
    c.put(c.mask(lambda p:[p.line([(x+13*math.cos(a),y+13*math.sin(a)),(x+17*math.cos(a),y+17*math.sin(a))],2.2) for a in (i*math.tau/8 for i in range(8))]),metal)


def pool_walls(c):
    """Draw the tile courses below the water surface."""
    enamel = c.ramp([(POOL_TOP, (92, 129, 113)), (POOL_BED, (42, 68, 70))])
    for x0, x1 in POOLS:
        water = c.mask(box(x0, POOL_TOP, x1, POOL_BED))
        c.paint(water, enamel)
        c.put(water * c.mask(lambda p: [p.rect(x0, y, x1, y + 2)
                                       for y in range(POOL_TOP + 16, POOL_BED, 16)]), (36, 67, 67))
        c.put(water * c.mask(lambda p: [p.rect(x, y, x + 2, y + 16)
                                       for y in range(POOL_TOP, POOL_BED, 16)
                                       for x in range(x0 + (y // 16 % 2) * 12, x1, 24)]), (36, 67, 67))
    # Glazed tile courses and a gold-green coping stripe below the surface.
    c.put(c.mask(lambda p:[p.rect(x0,POOL_TOP,x1,POOL_TOP+3) for x0,x1 in POOLS]),(114,157,137))
    c.put(c.mask(lambda p:[p.rect(x0,POOL_TOP+3,x1,POOL_TOP+5) for x0,x1 in POOLS]),(54,89,83))
    c.put(c.mask(lambda p:[p.rect(x,yy+3,min(x+16,x1),yy+5) for x0,x1 in POOLS for yy in range(POOL_TOP+16,POOL_BED,16) for x in range(x0+(yy//16%2)*12+3,x1-3,24)]),(137,171,146),.28)


def cistern(c, k):
    pool_walls(c)
    pipe(c, [(768, 714), (768, 522), (584, 522), (584, 324), (514, 324)], VERDIGRIS)
    pipe(c, [(702, 314), (733, 314), (733, 232), (888, 232), (888, 478),
             (1014, 478), (1014, 734), (1173, 734)], IRON)
    pipe(c, [(282, 714), (300, 714), (300, 559), (386, 559), (386, 132),
             (836, 132), (836, 298), (910, 298)], COPPER)
    pipe(c, [(386, 559), (425, 559), (425, 704), (479, 704)], COPPER)
    pipe(c, [(836, 298), (836, 432), (958, 432), (958, 680), (1039, 680)], COPPER)
    for x, y, n, colour in ((282, 714, 1, COPPER), (768, 714, 2, VERDIGRIS), (702, 314, 3, IRON)):
        valve(c, ROOM_W - x, y, n, colour)
    for x, y, n, shuts in ((520, 324, 2, False), (468, 704, 1, False), (898, 298, 1, True),
                            (1027, 680, 1, True), (1176, 734, 3, False)):
        plate(c, ROOM_W - x, y, n, SHUT if shuts else OPEN, shut=shuts)

    above_shelf = c.mask(box(143, 165, 305, 304))
    c.put(above_shelf * c.mask(lambda p: p.arch(143, 165, 305, 304)), (79, 65, 65))
    c.put(above_shelf * c.mask(lambda p: p.arch(154, 178, 294, 304)), (54, 75, 59))
    c.put(c.mask(lambda p: (p.ellipse(231, 210, 7, 4), p.ellipse(217, 204, 7, 4),
                            p.line([(226, 218), (222, 199)], 2))), (140, 158, 98))
    c.put(c.mask(box(144, 304, 304, 311)), (109, 127, 96))
    c.put(c.mask(box(144, 304, 304, 307)), CREAM)
    c.put(c.mask(lambda p: p.ellipse(224, 237, 29)), (62, 93, 61))
    arch_courses(c,143,165,305,304,12,(99,91,80),JOINT,(150,158,100))
    c.put(c.mask(lambda p:p.ring(224,237,29,2.5)),(153,174,104))
    c.put(c.mask(lambda p:(p.poly([(211,241),(213,231),(220,223),(235,222),(232,235),(224,244)]),p.poly([(223,242),(230,231),(241,230),(244,234),(237,242)]))), (140,158,98))
    c.put(c.mask(lambda p:p.line([(212,245),(234,225)],1.6)),(54,75,59))
    c.put(c.mask(box(144,304,304,307)),CREAM)


# ------------------------------------------------ the parts the room lays
#
# The room's generator lays these along any route (`pipe_run` in
# `generators/noodly_temple/make_specs.py`). A length of pipe is the same all
# along, so a prop with the `Structure` draw can stretch it to its run.
METALS = {"copper": COPPER, "verdigris": VERDIGRIS, "iron": IRON}
#: Half of the pipe's thickness, and of a clamp's and a joint's.
PIPE_R, CLAMP_R, JOINT_R = 7.5, 10, 10


def length(metal, upright):
    def bands(c, r0, r1, colour, opacity=1.0):
        c.put(c.mask(box(r0, 0, r1, 64) if upright else box(0, r0, 64, r1)), colour, opacity)

    def draw(c, _k):
        bands(c, 0, 15, JOINT)
        bands(c, 1.5, 13.5, metal)
        bands(c, 1.5, 4, mix(metal, CREAM, .22))
        bands(c, 4, 6.2, mix(metal, CREAM, .6))
        bands(c, 9.6, 11.6, scale(metal, .8))
        bands(c, 11.6, 13.5, scale(metal, .62))
    return draw


def clamp(metal, upright):
    def band(c, r, half, colour, shift=0.0):
        rect = (CLAMP_R - r, 4 + shift - half, CLAMP_R + r, 4 + shift + half)
        if not upright:
            rect = (rect[1], rect[0], rect[3], rect[2])
        c.put(c.mask(box(*rect)), colour)

    def draw(c, _k):
        band(c, 10, 3.5, JOINT)
        band(c, 8.4, 2, mix(metal, CREAM, .32))
        band(c, 8.4, .7, mix(metal, CREAM, .6), -1.2)
        for r in (-8.2, 8.2):
            at = (CLAMP_R + r, 4) if upright else (4, CLAMP_R + r)
            c.put(c.mask(lambda p: p.ellipse(*at, 1.5)), scale(metal, .55))
    return draw


def joint(metal):
    def draw(c, _k):
        o = JOINT_R
        c.put(c.mask(lambda p: p.ellipse(o, o, 10)), JOINT)
        c.put(c.mask(lambda p: p.ellipse(o, o, 8)), scale(metal, .8))
        c.put(c.mask(lambda p: p.ellipse(o - .8, o - .8, 7)), metal)
        c.put(c.mask(lambda p: p.ring(o, o, 6.4, 1.5)), mix(metal, CREAM, .48))
        c.put(c.mask(lambda p: p.ellipse(o - 2, o - 2.4, 2.2, 1.6)), mix(metal, CREAM, .7))
    return draw


def pool_tiles(width):
    """Glazed square tiles of 16, so that a pool of any whole number of
    tiles is covered without a cut one."""
    def draw(c, _k):
        enamel = c.ramp([(0, (92, 129, 113)), (80, (42, 68, 70))])
        c.paint(c.mask(box(0, 0, width, 80)), enamel)
        cells = [(x, y) for x in range(0, width, 16) for y in range(0, 80, 16)]
        rng = c.rand("pool tiles", width)
        dim = [cell for cell in cells if rng.random() < .3]
        c.put(c.mask(lambda p: [p.rect(x, y, x + 16, y + 16) for x, y in dim]), (36, 67, 67), .3)
        c.put(c.mask(lambda p: [p.rect(x + 2, y + 2.5, x + 14, y + 4) for x, y in cells]), (150, 184, 158), .32)
        c.put(c.mask(lambda p: [p.rect(x + 2, y + 4, x + 3.4, y + 11) for x, y in cells]), (150, 184, 158), .2)
        c.put(c.mask(lambda p: ([p.rect(0, y - .8, width, y + .8) for y in range(16, 80, 16)],
                                [p.rect(x, 0, x + .8, 80) for x in range(0, width, 16)],
                                [p.rect(x - .8, 0, x, 80) for x in range(16, width + 1, 16)])), (36, 60, 62))
        # The coping, in the temple's bronze green.
        c.put(c.mask(box(0, 0, width, 5)), (54, 89, 83))
        c.put(c.mask(box(0, 0, width, 3)), (128, 170, 146))
    return draw


def niche(c, _k):
    """The recess over the shelf of the Pesto Key, with its basil leaf."""
    above_shelf = c.mask(box(143, 165, 305, 304))
    c.put(above_shelf * c.mask(lambda p: p.arch(143, 165, 305, 304)), (79, 65, 65))
    recess = above_shelf * c.mask(lambda p: p.arch(155, 177, 293, 304))
    c.paint(recess, c.ramp([(177, (34, 50, 42)), (304, (60, 84, 63))]))
    # Courses of the wall in the recess, and the shade that its arch throws.
    c.put(recess * c.mask(lambda p: ([p.rect(150, y, 298, y + 1.2) for y in range(196, 304, 18)],
                                     [p.rect(x, y, x + 1.2, y + 18) for n, y in enumerate(range(178, 304, 18))
                                      for x in range(158 + n % 2 * 13, 298, 26)])), (30, 45, 39), .5)
    c.put(recess * (1 - c.mask(lambda p: p.arch(160, 184, 298, 310))), (20, 30, 30), .5)
    c.put(c.mask(lambda p: p.ellipse(224, 237, 29)), (62, 93, 61))
    c.put(c.mask(lambda p: p.ring(224, 237, 29, 2.5)), (153, 174, 104))
    c.put(c.mask(lambda p: p.ring(224, 237, 25, 1)), (101, 128, 80))
    c.put(c.mask(lambda p: (p.poly([(211, 241), (213, 231), (220, 223), (235, 222), (232, 235), (224, 244)]),
                            p.poly([(223, 242), (230, 231), (241, 230), (244, 234), (237, 242)]))), (140, 158, 98))
    c.put(c.mask(lambda p: p.line([(212, 245), (234, 225)], 1.6)), (54, 75, 59))
    c.put(c.mask(lambda p: (p.ellipse(231, 210, 7, 4), p.ellipse(217, 204, 7, 4),
                            p.line([(226, 218), (222, 199)], 2))), (140, 158, 98))
    arch_courses(c, 143, 165, 305, 304, 12, (99, 91, 80), JOINT, (150, 158, 100))
    c.put(c.mask(box(144, 304, 304, 311)), (109, 127, 96))
    c.put(c.mask(box(144, 304, 304, 307)), CREAM)


def part(size, draw):
    return Piece((0, 0, *size), draw, px=2.0)


PIECES = {
    **{f"noodly_pipe_{name}_level": part((64, 15), length(metal, False)) for name, metal in METALS.items()},
    **{f"noodly_pipe_{name}_upright": part((15, 64), length(metal, True)) for name, metal in METALS.items()},
    **{f"noodly_pipe_{name}_clamp_level": part((8, 20), clamp(metal, False)) for name, metal in METALS.items()},
    **{f"noodly_pipe_{name}_clamp_upright": part((20, 8), clamp(metal, True)) for name, metal in METALS.items()},
    **{f"noodly_pipe_{name}_joint": part((20, 20), joint(metal)) for name, metal in METALS.items()},
    **{f"noodly_valve_{n}": part((46, 70), lambda c, k, n=n, metal=METALS[name]: valve(c, 23, 23, n, metal))
       for n, name in ((1, "copper"), (2, "verdigris"), (3, "iron"))},
    **{f"noodly_pipe_plate_{n}": part((28, 22), lambda c, k, n=n: plate(c, 14, 11, n, OPEN)) for n in (1, 2, 3)},
    "noodly_pipe_plate_1_shut": part((28, 22), lambda c, k: plate(c, 14, 11, 1, SHUT, shut=True)),
    "noodly_pool_tiles": part((64, 80), pool_tiles(64)),
    "noodly_pesto_niche": Piece((140, 160, 308, 314), niche, px=2.5),
}
# The scene editor's study of this room shows the whole of the plumbing as
# one picture. No room places it.
SCENE_PIECES = {"noodly_cistern_plumbing": Piece.foreground((16, 96, 1584, 864), cistern)}
TARGETS = targets({**PIECES, **SCENE_PIECES}, {"accent": CREAM})
SCENE_ASSETS = {name: {'size': (int(piece.frame[2]-piece.frame[0]), int(piece.frame[3]-piece.frame[1]))}
                for name, piece in SCENE_PIECES.items()}


def source_frame(target, row, index, density=1):
    from dataclasses import replace
    from ._district_props import draw
    if row != 'idle' or index != 0 or density not in (1,2,3):
        raise ValueError('Cistern fixture has one idle frame and source density 1-3')
    piece = SCENE_PIECES[target]
    # Reuse the same room-coordinate drawing, not a new interpretation of the pipes.
    return draw(target, replace(piece, px=float(density)), {'accent': CREAM}), SCENE_ASSETS[target]['size']
