"""Draw the pipes, valves, pool walls, and key recess in the Noodly Cistern."""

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


PIECES = {"noodly_cistern_plumbing": Piece.foreground((16, 96, 1584, 864), cistern)}
TARGETS = targets(PIECES, {"accent": CREAM})


# Opt-in source preview adapter. The publication recipe above is unchanged.
SCENE_ASSETS = {name: {'size': (int(piece.frame[2]-piece.frame[0]), int(piece.frame[3]-piece.frame[1]))}
                for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    from dataclasses import replace
    from ._district_props import draw
    if row != 'idle' or index != 0 or density not in (1,2,3):
        raise ValueError('Cistern fixture has one idle frame and source density 1-3')
    piece = PIECES[target]
    # Reuse the same room-coordinate drawing, not a new interpretation of the pipes.
    return draw(target, replace(piece, px=float(density)), {'accent': CREAM}), SCENE_ASSETS[target]['size']
