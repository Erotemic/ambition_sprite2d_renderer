"""The Castle Allotments (`evil_castle_allotments`, the Evil dimension): out
of town, west of the Searchlight Moor: where the castle grows its
vegetables. Evil needs its greens.

Use the room dimensions in `evil_moor/make_specs.py`.

- `allotment_west`: the gardener's shed (tools on the wall, seed packets,
  a mug), the fence and its gate, the greenhouse (whitewashed panes, a
  grapevine of nightshade inside, its roof walked on), the water butt.
- `allotment_beds`: raised beds of the castle's vegetables: pumpkins that
  grow their own scowls and glow, cabbages with teeth, mandrakes (only
  their leaves; do not pull), a trellis of nightshade; a compost heap
  steaming; the scarecrow in the castle's helmet; the show bench with the
  prize marrow and its rosette.

Silhouettes against the moor's red sky, lit on their left by it, as the
moor. Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import Batch, edge_line
from .evil_forest_props import NEAR_BLACK, PAL, rim

FLOOR = 656
BEDS = ((960, 1160, 624), (1240, 1440, 624), (1520, 1720, 624))
BUTT = (860, 900, 592)
ROOF = (470, 850, 512)
FENCE_X = 380
TIMBER = (34, 26, 24)
EARTH = (40, 28, 24)
LEAF = (34, 52, 32)
LEAF_LIGHT = (70, 96, 52)
PUMPKIN = (200, 90, 30)
GLOW = (255, 170, 60)
CABBAGE = (90, 70, 110)
GLASS = (150, 150, 140)
WOOD = (91, 61, 43)
EDGE = (164, 117, 72)


def rack(c, x0, x1, y, posts):
    for x in posts:
        c.put(c.mask(box(x, y + 13, x + 6, FLOOR)), TIMBER)
        c.put(c.mask(lambda p: p.line([(x + 3, y + 41), (x + 25, y + 13)], 4)), TIMBER)
    c.put(c.mask(box(x0, y, x1, y + 16)), WOOD)
    c.put(c.mask(box(x0, y, x1, y + 4)), EDGE)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 9, 1.4) for x in range(x0 + 10, x1, 26)]), TIMBER)


def notice(c, x0, x1, y0, y1):
    c.put(c.mask(box(x0, y0, x1, y1)), WOOD)
    c.put(c.mask(box(x0 + 4, y0 + 4, x1 - 4, y1 - 4)), (45, 33, 29))
    c.put(c.mask(lambda p: [p.ellipse(x, y0 + 9, 1.6) for x in (x0 + 9, x1 - 9)]), EDGE)


def west(c, k):
    g = FLOOR
    # The shed: boards, a lean roof, the tools on its wall.
    shed = c.mask(lambda p: p.poly([(60, g), (60, g - 120), (280, g - 140), (280, g)]))
    c.put(shed, (68, 46, 35))
    col = np.floor((c.x - 60) / 16)
    c.tone(shed * (np.sin(col * 5.72) * .5 + (c.noise("shed_grain", 8, 26, 2) - .5) * .6), .20)
    c.put(shed * c.mask(lambda p: [p.rect(x, g - 150, x + 1.4, g) for x in range(72, 280, 16)]), NEAR_BLACK)
    c.put(shed * c.mask(lambda p: [p.rect(x + 2, g - 150, x + 3, g) for x in range(72, 280, 16)]), EDGE, .26)
    c.put(c.mask(lambda p: (p.rect(60, g - 120, 67, g), p.rect(273, g - 140, 280, g), p.rect(60, g - 8, 280, g))), TIMBER)
    rim(c, shed)
    c.put(c.mask(lambda p: p.poly([(48, g - 116), (292, g - 142), (292, g - 150), (48, g - 124)])), NEAR_BLACK)
    c.put(c.mask(lambda p: p.line([(48, g - 118), (292, g - 144)], 3)), EDGE)
    c.put(c.mask(box(106, g - 94, 164, g - 46)), TIMBER)
    c.put(c.mask(box(110, g - 90, 160, g - 50)), (144, 60, 35))  # its one window, lit
    c.put(c.mask(box(110, g - 90, 160, g - 87)), (216, 119, 65))
    c.put(c.mask(lambda p: (p.rect(134, g - 90, 136, g - 50), p.rect(110, g - 71, 160, g - 69))), TIMBER)
    # Tool pegs and recognizable shovel, hoe, and rake; no new traversal.
    c.put(c.mask(box(178, g - 78, 252, g - 72)), WOOD)
    c.put(c.mask(lambda p: [p.ellipse(x, g - 74, 2) for x in (190, 214, 238)]), EDGE)
    for x, h in ((190, 60), (214, 64), (238, 58)):
        c.put(c.mask(lambda p: p.line([(x, g - h), (x, g - 20)], 3)), (151, 105, 65))
    c.put(c.mask(lambda p: (p.ellipse(190, g - 64, 5, 4), p.poly([(183, g - 22), (197, g - 22), (197, g - 12), (190, g - 6), (183, g - 12)]), p.rect(208, g - 24, 222, g - 20), p.line([(231, g - 21), (245, g - 21)], 2.2), [p.line([(232 + i * 3, g - 21), (232 + i * 3, g - 13)], 1.3) for i in range(5)])), (128, 124, 112))
    # The fence, its gate open.
    c.put(c.mask(lambda p: ([p.rect(x, g - 40, x + 4, g) for x in range(300, FENCE_X + 20, 14)], p.rect(296, g - 32, FENCE_X + 24, g - 29), p.rect(296, g - 16, FENCE_X + 24, g - 13))), TIMBER)
    c.put(c.mask(lambda p: [p.poly([(x, g - 40), (x + 2, g - 46), (x + 4, g - 40)]) for x in range(300, FENCE_X + 20, 14)]), TIMBER)
    # The greenhouse: a frame of glazing bars, panes whitewashed, its roof
    # (walked on) a ridge of glass over a gutter.
    x0, x1, roof = ROOF
    walls = c.mask(box(x0, roof + 10, x1, g))
    # Vines inside the glazing, with actual connected stems and clusters.
    c.put(walls, (104, 116, 101), .48)
    rng = c.rand("greenhouse")
    for x in range(x0 + 27, x1 - 18, 48):
        pts = [(x, g - 8), (x + rng.uniform(-12, 12), g - 42), (x + rng.uniform(-14, 14), g - 82), (x + rng.uniform(-12, 12), roof + 18)]
        c.put(c.mask(lambda p: p.line(pts, 2.6)), LEAF)
        for j in range(3):
            a, b = pts[j], pts[j+1]
            xx, yy = (a[0]+b[0])/2, (a[1]+b[1])/2
            c.put(c.mask(lambda p: (p.line([(xx-12, yy-7), (xx, yy), (xx+12, yy-8)], 1.3), p.poly([(xx, yy), (xx-8, yy-11), (xx-19, yy-12), (xx-15, yy-3)]), p.poly([(xx, yy), (xx+8, yy-13), (xx+20, yy-12), (xx+15, yy-3)]))), LEAF_LIGHT)
            c.put(c.mask(lambda p: (p.ellipse(xx-8, yy+4, 3.5), p.ellipse(xx-3, yy+8, 3), p.ellipse(xx+2, yy+3, 3.2))), (70, 44, 84))
    c.put(walls, GLASS, .23)
    c.put(walls * c.mask(lambda p: [p.line([(x, roof + 15), (x - 21, roof + 51)], 2.2) for x in range(x0 + 32, x1, 38)]), (205, 205, 180), .46)
    c.put(walls * c.mask(lambda p: [p.rect(x0, y, x1, y + 3) for y in range(roof + 10, g, 36)]), (48, 53, 45))
    c.put(walls * c.mask(lambda p: [p.rect(x, roof + 10, x + 4, g) for x in range(x0, x1 + 1, 38)]), (56, 55, 44))
    c.put(c.mask(lambda p: (p.rect(x0, roof+10, x0+6, g), p.rect(x1-6, roof+10, x1, g), p.rect(x0, g-9, x1, g))), TIMBER)
    c.put(c.mask(box(x0 - 4, roof, x1 + 4, roof + 10)), (69, 58, 46))
    edge_line(c, x0, x1, roof, (122, 102, 76), 4)
    c.put(c.mask(lambda p: [p.ellipse(x, roof+7, 1.6) for x in range(x0+9,x1,19)]), EDGE)
    # The water butt, walked on.
    bx0, bx1, btop = BUTT
    butt = c.mask(box(bx0, btop, bx1, g))
    c.put(butt, WOOD)
    c.put(butt * c.mask(lambda p: [p.line([(x, btop+3), (x, g)], 1.2) for x in range(bx0+5,bx1,6)]), TIMBER)
    c.put(butt * c.mask(lambda p: [p.rect(bx0, y, bx1, y + 4) for y in (btop + 10, g - 16)]), (86, 84, 77))
    c.put(c.mask(lambda p: (p.ellipse(bx1-9, g-21, 3), p.line([(bx1-9,g-21),(bx1-3,g-21),(bx1-3,g-16)],3))), (176, 128, 63))
    edge_line(c, bx0, bx1, btop, (90, 60, 50), 3)
    rim(c, butt)
    c.put(c.mask(box(151, 620, 217, g)), WOOD)
    c.put(c.mask(lambda p: [p.rect(x, 620, x + 2, g) for x in (164, 183, 201)]), TIMBER)
    rack(c, 144, 224, 608, ())
    rack(c, 192, 272, 544, (207, 251))
    rack(c, 352, 448, 544, (368, 417))
    rack(c, 912, 992, 560, (921, 969))
    c.put(c.mask(lambda p: [p.rect(x, 463, x + 5, 544) for x in (238, 397)]), TIMBER)
    notice(c, 208, 468, 409, 475)


def pumpkin(b, x, g, r):
    b.add(PUMPKIN, 1.0, lambda p: (p.ellipse(x, g - r, r * 1.25, r), p.ellipse(x - r * 0.5, g - r, r * 0.8, r * 0.95), p.ellipse(x + r * 0.5, g - r, r * 0.8, r * 0.95)))
    b.add(scale(PUMPKIN, 0.6), 1.0, lambda p: [p.line([(x + d, g - 2 * r + 2), (x + d * 1.1, g - 2)], 1) for d in (-r * 0.45, r * 0.45)])
    b.add((239, 128, 48), 1.0, lambda p: p.line([(x-r*.75,g-r*1.65),(x-r*.92,g-r),(x-r*.7,g-r*.35)], 1.6))
    b.add((146, 61, 30), 1.0, lambda p: p.line([(x+r*.75,g-r*1.65),(x+r*.92,g-r),(x+r*.7,g-r*.25)], 1.5))
    # Its scowl: brows down, a ragged grin, lit from inside.
    b.add(GLOW, 1.0, lambda p: (p.poly([(x - r * 0.6, g - r * 1.25), (x - r * 0.15, g - r * 1.05), (x - r * 0.55, g - r * 0.95)]),
                                p.poly([(x + r * 0.6, g - r * 1.25), (x + r * 0.15, g - r * 1.05), (x + r * 0.55, g - r * 0.95)]),
                                p.poly([(x - r * 0.7, g - r * 0.7), (x - r * 0.35, g - r * 0.5), (x, g - r * 0.65), (x + r * 0.35, g - r * 0.5), (x + r * 0.7, g - r * 0.7), (x + r * 0.4, g - r * 0.3), (x - r * 0.4, g - r * 0.3)])))
    b.add(LEAF, 1.0, lambda p: p.line([(x, g - 2 * r), (x + 3, g - 2 * r - 7)], 3))


def beds(c, k):
    g = FLOOR
    rng = c.rand("beds")
    # The beds: boarded boxes of earth, their tops walked on.
    for x0, x1, top in BEDS:
        bed = c.mask(box(x0, top, x1, g))
        c.put(bed, WOOD)
        c.tone(bed * (c.noise(("bed_planks", x0), 18, 4, 2) - .5), .27)
        c.put(bed * c.mask(lambda p: p.rect(x0, top + 14, x1, top + 16)), NEAR_BLACK)
        c.put(bed * c.mask(lambda p: [p.rect(x,top+3,x+5,g) for x in (x0+7,x1-12)]), TIMBER)
        c.put(bed * c.mask(lambda p: [p.ellipse(x,y,1.5) for x in (x0+9,x1-10) for y in (top+8,g-6)]), EDGE)
        c.put(c.mask(box(x0 + 4, top - 4, x1 - 4, top + 2)), EARTH)
        edge_line(c, x0, x1, top, (90, 60, 50), 3)
        rim(c, bed)
    # Pumpkins in the first bed, scowling, glowing.
    b = Batch(c)
    (p0, p1, ptop), (c0, c1, ctop), (m0, m1, mtop) = BEDS
    for x, r in ((p0 + 34, 13), (p0 + 84, 16), (p0 + 134, 12), (p0 + 172, 10)):
        pumpkin(b, x, ptop - 2, r)
    b.draw()
    c.light(c.mask(lambda p: [p.ellipse(x, ptop - 16, 30) for x in (p0 + 34, p0 + 84, p0 + 134)], blur=12), GLOW, 0.25)
    c.put(c.mask(lambda p: p.line([(p0 + 10, ptop - 4), (p0 + 60, ptop - 10), (p0 + 110, ptop - 4), (p0 + 190, ptop - 8)], 1.6)), LEAF)
    # Cabbages with teeth in the second.
    for x in range(c0 + 26, c1 - 10, 44):
        head = c.mask(lambda p: p.ellipse(x, ctop - 14, 16, 13))
        c.put(head, scale(CABBAGE, .7))
        for d in (-10, 10):
            c.put(c.mask(lambda p: p.poly([(x,ctop-3),(x+d*1.5,ctop-4),(x+d*1.8,ctop-17),(x+d*.7,ctop-23),(x+d*.4,ctop-9)])), (83, 87, 68))
        c.put(head * c.mask(lambda p: p.ellipse(x,ctop-16,11,11)), CABBAGE)
        c.put(head * c.mask(lambda p: [p.line([(x + d, ctop - 2), (x + d * 0.5, ctop - 12), (x + d * 0.7, ctop - 26)], 1.2) for d in (-10, -4, 4, 10)]), (146, 114, 143), .65)
        c.put(c.mask(lambda p: p.poly([(x - 10, ctop - 12), (x + 10, ctop - 12), (x + 8, ctop - 6), (x - 8, ctop - 6)])), (20, 8, 16))
        c.put(c.mask(lambda p: [p.poly([(x + d - 2, ctop - 12), (x + d + 2, ctop - 12), (x + d, ctop - 8)]) for d in (-7, -2, 3, 8)]), (236, 228, 210))
        c.put(c.mask(lambda p: [p.ellipse(x + d, ctop - 20, 1.6) for d in (-5, 5)]), (255, 210, 80))
    # Mandrakes in the third: only their leaves show. Do not pull.
    for x in range(m0 + 20, m1 - 10, 30):
        for dx in (-12,-5,6,13):
            ty = mtop - 24 - abs(dx)*.55
            c.put(c.mask(lambda p: p.poly([(x,mtop-2),(x+dx*.7-4,ty+13),(x+dx,ty),(x+dx+5,ty+10),(x+3,mtop-2)])), LEAF_LIGHT if dx<0 else LEAF)
            c.put(c.mask(lambda p: p.line([(x,mtop-3),(x+dx,ty+3)],1.0)), (112,132,69))
    # The trellis of nightshade.
    tx0, tx1 = 1760, 1830
    c.put(c.mask(lambda p: ([p.rect(x, g - 200, x + 4, g) for x in (tx0, tx1)], [p.line([(tx0, y), (tx1, y + 40)], 1.4) for y in range(g - 200, g - 40, 40)], [p.line([(tx1, y), (tx0, y + 40)], 1.4) for y in range(g - 200, g - 40, 40)])), TIMBER)
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(tx0 - 6, tx1 + 6), rng.uniform(g - 200, g - 10), 6, 4) for _ in range(40)]), LEAF)
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(tx0, tx1), rng.uniform(g - 190, g - 20), 2.6) for _ in range(24)]), (40, 20, 70))
    # The compost heap, steaming, a fork in it.
    heap = c.mask(lambda p: p.ellipse(1205, g, 34, 26))
    c.put(heap * (c.y <= g), EARTH)
    c.put(heap * (c.y <= g) * np.clip((c.noise("compost", 6, 6, 2) - 0.5) * 3, 0, 1), LEAF)
    c.put(c.mask(lambda p: (p.line([(1214, g - 20), (1236, g - 64)], 2.2), [p.line([(1210 + d, g - 18), (1212 + d, g - 4)], 1) for d in (-2, 2, 6)])), (110, 100, 96))
    for i in range(4):
        c.put(c.mask(lambda p: p.ellipse(1195 + i * 6, g - 34 - i * 16, 8 + i * 3, 5 + i * 2), blur=4), (150, 120, 130), 0.3)
    # The scarecrow in the castle's helmet, arms out.
    sx = 1900
    c.put(c.mask(lambda p: (p.rect(sx - 2, g - 110, sx + 2, g), p.rect(sx - 34, g - 92, sx + 34, g - 88))), TIMBER)
    coat = c.mask(lambda p: p.poly([(sx - 26, g - 92), (sx + 26, g - 92), (sx + 18, g - 44), (sx - 18, g - 44)]))
    c.put(coat, (81, 76, 57))
    c.put(c.mask(lambda p: (p.poly([(sx-26,g-92),(sx-35,g-90),(sx-33,g-79),(sx-20,g-78)]), p.poly([(sx+26,g-92),(sx+35,g-90),(sx+33,g-79),(sx+20,g-78)]))), (81,76,57))
    c.put(c.mask(lambda p: (p.line([(sx,g-91),(sx,g-44)],1.4),p.poly([(sx-13,g-92),(sx,g-78),(sx+13,g-92)]))), TIMBER)
    c.put(c.mask(lambda p: [p.ellipse(sx+3,g-73+i*7,1.4) for i in range(4)]), EDGE)
    c.put(c.mask(lambda p: p.rect(sx-15,g-57,sx-6,g-49)), (108,85,62))
    rim(c, coat)
    c.put(c.mask(lambda p: [p.line([(sx + s * 30, g - 90), (sx + s * 36, g - 80 + dy)], 1) for s in (-1, 1) for dy in (0, 4, 8)]), (200, 170, 100))
    c.put(c.mask(lambda p: p.ellipse(sx, g - 104, 10, 11)), (200, 170, 100))
    helm = c.mask(lambda p: (p.ellipse(sx, g - 110, 13, 10), p.rect(sx - 15, g - 108, sx + 15, g - 104)))
    c.put(helm * (c.y < g - 103), (70, 70, 76))
    c.put(c.mask(lambda p: p.rect(sx - 9, g - 108, sx + 9, g - 106)), NEAR_BLACK)
    c.put(c.mask(lambda p: (p.ellipse(sx-4,g-101,1.5),p.ellipse(sx+4,g-101,1.5),p.line([(sx-4,g-96),(sx+4,g-96)],1.4))), (75,49,35))
    # The show bench between the beds: the prize marrow, its rosette.
    c.put(c.mask(lambda p: (p.rect(1450, g - 36, 1510, g - 32), p.rect(1454, g - 32, 1458, g), p.rect(1502, g - 32, 1506, g))), TIMBER)
    c.put(c.mask(lambda p: p.ellipse(1480, g - 46, 24, 9)), (70, 110, 50))
    c.put(c.mask(lambda p: [p.line([(1464 + i * 8, g - 52), (1468 + i * 8, g - 40)], 1) for i in range(4)]), (110, 150, 70))
    c.put(c.mask(lambda p: (p.ellipse(1488, g - 60, 6), p.poly([(1485, g - 56), (1482, g - 44), (1487, g - 48)]), p.poly([(1491, g - 56), (1494, g - 44), (1489, g - 48)]))), (180, 30, 40))
    c.put(c.mask(lambda p: p.ellipse(1488, g - 60, 2.4)), (240, 200, 90))
    posts = (1031, 1178, 1291, 1440, 1578, 1718)
    c.put(c.mask(lambda p: p.line([(1008, 572), (1144, 584), (1280, 575), (1420, 590),
                                  (1578, 575), (1655, 583), (1744, 572)], 2.4)), LEAF)
    c.put(c.mask(lambda p: [p.ellipse(x, 576 + j % 4 * 3, 7, 4) for j, x in enumerate(range(1013, 1744, 19))]), LEAF_LIGHT)
    rack(c, 1008, 1744, 560, posts)
    rack(c, 1760, 1856, 608, (1776, 1827))
    c.put(c.mask(lambda p: [p.rect(x, y, x + 5, 560)
                            for x, y in ((1204, 494), (1325, 494), (1387, 476),
                                         (1538, 476), (1570, 481), (1727, 481))]), TIMBER)
    notice(c, 1158, 1378, 465, 501)
    notice(c, 1378, 1550, 421, 484)
    notice(c, 1558, 1786, 448, 488)

PIECES: Dict[str, Piece] = {
    "allotment_west": Piece((40, 400, 1008, FLOOR), west),
    "allotment_beds": Piece((940, 420, 1960, FLOOR), beds),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
