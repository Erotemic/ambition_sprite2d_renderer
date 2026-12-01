"""The Smoking Mountain (`primeval_smoking_mountain`, the jungle dimension):
past the tar pits, a mountain of basalt shelves up to a smoking crater.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/primeval/smoking_mountain.py`: the shelves
walked on (SHELVES: x0, x1, top), the lava pits between them (PITS: x0,
x1, the lava's top, the bed), the crater's lava (CRATER), the room's floor
(y 960).

- `volcano_west`, `volcano_east`: one drawing in two frames (a frame is at
  most a sheet's page wide). Basalt in layers, each shelf's top a lit edge,
  ferns clinging; lava glowing in the pits and in the crater, its plume of
  smoke; on the rim a deckchair and a telescope pointed at the sky, for the
  meteor watch.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
import random
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box
from .primeval_props import BONE, PAL, fern

H = 960
SHELVES = ((0, 520, 896), (660, 1000, 800), (1000, 1300, 704), (1440, 1760, 608), (1760, 2000, 512), (2000, 2200, 416))
PITS = ((520, 660, 912, 944), (1300, 1440, 752, 784))
CRATER = (2200, 2384, 448, 480)
FOOTHOLD = (576, 624, 848)
BASALT = (58, 52, 54)
BASALT_LIGHT = (104, 94, 92)
LAVA = (255, 120, 40)
LAVA_HOT = (255, 220, 120)
CRUST = (90, 30, 20)


def basalt_foothold(c):
    """A jointed basalt column in the first fissure; its flat top is the ledge."""
    left, right, top = FOOTHOLD
    outline = [(left, top), (right, top), (right, 901), (right - 6, 920),
               (right, 944), (left, 944), (left + 3, 923), (left, 902)]
    rock = c.mask(lambda p: p.poly(outline))
    c.put(rock, (52, 46, 51))
    c.put(rock * c.mask(lambda p: p.poly([
        (left + 4, top + 4), (left + 18, top + 2), (left + 20, 881),
        (left + 14, 918), (left + 6, 936), (left + 8, 887),
    ])), (100, 89, 87))
    c.put(rock * c.mask(lambda p: p.poly([
        (right - 17, top + 4), (right - 5, top + 3), (right - 7, 896),
        (right - 12, 913), (right - 8, 938), (right - 21, 929),
    ])), (76, 68, 71))
    c.put(rock * c.mask(lambda p: [p.line([(x, top + 8), (x + 2, 884),
        (x - 1, 912), (x + 2, 944)], 2) for x in (left + 20, right - 8)]), (39, 33, 38))
    c.put(rock * c.mask(lambda p: p.poly([(left, 926), (left + 10, 908),
        (left + 20, 924), (right - 8, 911), (right, 931), (right, 944), (left, 944)])), (134, 68, 43), .55)
    c.put(c.mask(box(left, top, right, top + 5)), BASALT_LIGHT)
    c.put(c.mask(box(left, top, right, top + 1.5)), (164, 142, 123))


def volcano(c, k):
    # Generate the same geology in world coordinates for both overlapping tiles.
    # Neither tile-local random seeds nor frame-scaled noise may affect the seam.
    rng = random.Random(1843)
    cone_outline = [(-300, H), (0, 890), (260, 817), (490, 771), (760, 714),
                    (1050, 639), (1192, 605.344262295082), (1208, 601.5409836065573), (1330, 576), (1600, 510), (1850, 452),
                    (2020, 412), (2140, 380), (2220, 391), (2300, 380),
                    (2420, 380), (2700, H)]
    cone = c.mask(lambda p: p.poly(cone_outline))
    c.put(cone, (110, 88, 80))
    # Long beds follow the cone instead of forming parallel horizontal stripes.
    strata = []
    for i in range(12):
        pts = [(x, 882 - .232 * x + 28 * i + 8 * math.sin(x / 142 + i * .66))
               for x in range(-320, 2721, 40)]
        strata.append(pts)
    c.put(cone * c.mask(lambda p: [p.line(pts, 10) for pts in strata]), (85, 69, 68), .75)
    c.put(cone * c.mask(lambda p: [p.line([(x, y - 4) for x, y in pts], 2.5)
                                    for pts in strata]), (158, 119, 94), .55)
    # Erosion channels and exposed older beds, still strictly side-on.
    erosion = [[(2180 + i * 29, 393), (1800 + i * 21, 490),
                (1340 + i * 35, 645), (1040 + i * 31, 790), (840 + i * 33, H)]
               for i in range(-4, 6)]
    c.put(cone * c.mask(lambda p: [p.line(pts, 5) for pts in erosion]), (77, 63, 62), .34)
    del cone
    # Keep the cone visible behind the crater. The beds and right wall
    # also get basalt columns, below their original lava surfaces.
    c.put(c.mask(lambda p: [p.rect(x0, bed, x1, H) for x0, x1, _, bed in PITS + (CRATER,)]), BASALT)
    c.put(c.mask(box(2384, 480, 2400, H)), BASALT)
    # Natural cooling joints: each shelf is a row of angular columns with
    # staggered widths, fractures and darker seams. Batch by pigment so even
    # large room-sized canvases do not allocate a mask for every column.
    rock_spans = SHELVES + tuple((x0,x1,bed) for x0,x1,_,bed in PITS + (CRATER,)) + ((2384,2400,480),)
    c.put(c.mask(lambda p: [p.rect(x0, top, x1, H) for x0, x1, top in rock_spans]), (48, 44, 49))
    columns = [[], [], [], []]
    fissures, thin_joints, ledges, chips = [], [], [], []
    for x0, x1, top in rock_spans:
        x = x0
        while x < x1:
            w = min(x1 - x, rng.uniform(27, 65))
            if w <= 3:
                break
            z = min(H-top, rng.uniform(8, 24))
            dx = rng.uniform(-5, 5)
            mid = min(H, top + rng.uniform(70, 155))
            bend = min(H, mid + rng.uniform(40, 110))
            poly = [(x + .8, top + 4), (x + w - 1.2, top + 4),
                    (x + w - 1.2, mid), (x + w - 1.2, bend),
                    (x + w - 1.2, H), (x + .8, H),
                    (max(x + .8, min(x+w-2, x + dx + 4)), bend), (x + .8, mid)]
            columns[rng.randrange(len(columns))].append(poly)
            if w > 15:
                ledges.append([(x + 3, top + 8), (x + w * .34, top + z),
                               (x + w * .31, min(H, mid)), (x + 4, min(H, mid + 18))])
                for y in range(int(top + rng.uniform(28, 68)), H - 6, rng.randint(62, 112)):
                    thin_joints.append([(x + 1, y), (x + w * .43, y + rng.uniform(-7, 5)),
                                        (x + w - 1, y + rng.uniform(-3, 8))])
                fissures.append([(x + w * .68, min(H,top + 10)), (x + w * .58, max(top+4, min(H, mid - 12))),
                                 (x + w * .69, min(H, mid + 11)), (x + w * .55, bend)])
            x += w
        # The rim remains fully opaque and at the authored walking height.
        if (x0,x1,top) not in SHELVES:
            continue
        for x in range(int(x0 + 8), int(x1 - 8), 24):
            chips.append([(x, top + 4), (x + 9, top + 4), (x + 5, top + rng.uniform(9, 15))])
    for color, polys in zip(((66, 60, 66), (78, 69, 72), (61, 55, 59), (88, 78, 78)), columns):
        c.put(c.mask(lambda p: [p.poly(poly) for poly in polys]), color)
    c.put(c.mask(lambda p: [p.poly(poly) for poly in ledges]), (111, 96, 90), .43)
    c.put(c.mask(lambda p: [p.line(pts, 2.5) for pts in thin_joints]), (42, 37, 43), .85)
    c.put(c.mask(lambda p: [p.line(pts, 1.8) for pts in fissures]), (43, 37, 42), .75)
    c.put(c.mask(lambda p: [p.rect(x0, top, x1, top + 5) for x0, x1, top in SHELVES]), BASALT_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x0, top, x1, top + 1.5) for x0, x1, top in SHELVES]), (157, 137, 124))
    c.put(c.mask(lambda p: [p.poly(poly) for poly in chips]), (111, 96, 90))
    # Molten flows: coherent crust rafts, hot channels and bubbles. The lava
    # surface is at the existing top coordinate, including the crater.
    lava_ranges = PITS + (CRATER,)
    c.put(c.mask(lambda p: [p.rect(x0, top, x1, bed) for x0, x1, top, bed in lava_ranges]), (205, 62, 22))
    c.put(c.mask(lambda p: [p.rect(x0, top, x1, top + 9) for x0, x1, top, bed in lava_ranges]), (255, 149, 44))
    rafts, currents, bubbles = [], [], []
    for x0, x1, top, bed in lava_ranges:
        x = x0 + 6
        while x < x1 - 9:
            width = min(rng.uniform(15, 35), x1 - x - 3)
            y = top + rng.uniform(11, 18)
            rafts.append([(x, y + 4), (x + width*.27, y), (x + width*.83, y + 2),
                          (x + width, y + 8), (x + width*.68, min(bed-2, y + 13)), (x + 3, min(bed-2, y + 10))])
            currents.append([(x, y + 4), (x + width*.27, y), (x + width*.83, y + 2)])
            bubbles.append((x + width*.4, top + 5, rng.uniform(2.5, 5.5)))
            x += width + rng.uniform(5, 12)
    c.put(c.mask(lambda p: [p.poly(poly) for poly in rafts]), CRUST)
    c.put(c.mask(lambda p: [p.line(pts, 1.5) for pts in currents]), (255, 162, 56), .9)
    c.put(c.mask(lambda p: [p.rect(x0, top, x1, top + 2.5) for x0, x1, top, bed in lava_ranges]), LAVA_HOT)
    c.put(c.mask(lambda p: [p.ellipse(x, y, r, r*.46) for x, y, r in bubbles]), (255, 207, 100))
    c.light(c.mask(lambda p: [p.ellipse((x0+x1)/2, top, (x1-x0)*.75, 55)
                             for x0, x1, top, bed in lava_ranges], blur=23), LAVA, .36)
    if c.o[0] < FOOTHOLD[0]:
        basalt_foothold(c)
    # A tapered column of smoke, with irregular billows rather than a stack
    # of identical ovals. All parts are on the east tile, clear of the seam.
    if c.o[0] > 0:
        plumes = [(2292, 420, 28, 38), (2292, 385, 48, 45), (2281, 336, 52, 48), (2263, 287, 60, 47),
                  (2234, 239, 68, 51), (2202, 186, 83, 61), (2175, 130, 100, 65),
                  (2130, 68, 126, 78), (2115, 8, 144, 75)]
        c.put(c.mask(lambda p: [p.ellipse(x, y, rx, ry) for x,y,rx,ry in plumes], blur=11), (77, 68, 73), .64)
        c.put(c.mask(lambda p: [p.ellipse(x-rx*.15, y-ry*.14, rx*.72, ry*.72)
                                for x,y,rx,ry in plumes], blur=14), (139, 124, 120), .34)
        c.put(c.mask(lambda p: [p.ellipse(x+rx*.12, y+ry*.23, rx*.54, ry*.37)
                                for x,y,rx,ry in plumes], blur=8), (94, 82, 83), .29)
        sparks = [(rng.uniform(1860,2380), rng.uniform(40,410), rng.uniform(.7,2.2)) for _ in range(40)]
        c.put(c.mask(lambda p: [p.ellipse(x,y,r) for x,y,r in sparks]), (255, 158, 72), .8)
    # Draw only the ferns visible in this tile. Their anchors are well outside
    # the overlap, so the existing fern routine remains the source of truth.
    for x0, x1, top in SHELVES[:5]:
        fx = x0 + (x1 - x0)*.3
        if c.o[0]-40 <= fx <= c.o[0] + c.W/c.k+40:
            fern(c, fx, top, 36, ("vfern", x0))
    if c.o[0] == 0:
        c.put(c.mask(lambda p: [p.line([(x,893),(x+24,890)],5) for x in (180,300)] +
                     [p.ellipse(x+dx, y, 4, 3.2) for x in (180,300) for dx,y in ((0,893),(24,890))]), BONE)
    # Meteor watch: the chair is planted on its crossed frame; the telescope
    # has an objective, eyepiece, cradle and adjustable tripod.
    if c.o[0] > 0:
        rx, ry = 2060, SHELVES[-1][2]
        c.put(c.mask(lambda p: [p.line([(rx,ry-1),(rx+29,ry-29)],5),
                    p.line([(rx+32,ry-1),(rx+3,ry-46)],5),
                    p.line([(rx+1,ry-48),(rx+9,ry-50),(rx+35,ry-23)],4),
                    p.line([(rx+4,ry-23),(rx+35,ry-23)],4)]), (94,65,46))
        c.put(c.mask(lambda p: p.poly([(rx+4,ry-47),(rx+11,ry-48),(rx+34,ry-24),(rx+27,ry-22),(rx+12,ry-28)])), (65,122,137))
        c.put(c.mask(lambda p: p.line([(rx+8,ry-45),(rx+14,ry-42),(rx+30,ry-26)],1.5)), (157,189,181))
        c.put(c.mask(lambda p: [p.ellipse(rx+18,ry-20,3), p.ellipse(rx+2,ry-3,3),p.ellipse(rx+31,ry-3,3)]), (187,157,95))
        px, py = rx+71, ry-40
        c.put(c.mask(lambda p: [p.line([(px,py),(px+dx,ry-2)],4) for dx in (-17,0,17)]), (70,57,48))
        c.put(c.mask(lambda p: [p.line([(px,py+19),(px+dx*.53,py+24)],2) for dx in (-17,17)]), (128,100,64))
        c.put(c.mask(lambda p: p.ellipse(px,py,6,5)), (154,123,64))
        c.put(c.mask(lambda p: p.poly([(rx+52,ry-34),(rx+92,ry-63),(rx+99,ry-52),(rx+59,ry-25)])), (164,122,60))
        c.put(c.mask(lambda p: p.line([(rx+56,ry-34),(rx+94,ry-60)],3)), (238,196,110))
        c.put(c.mask(lambda p: [p.line([(rx+x,ry+y),(rx+x+6,ry+y+10)],4) for x,y in ((58,-39),(83,-57),(93,-64))]), (104,83,52))
        c.put(c.mask(lambda p: p.ellipse(rx+98,ry-57,3.5,5.5)), (139,201,213))
        c.put(c.mask(lambda p: p.line([(rx+47,ry-26),(rx+56,ry-32)],5)), (55,49,46))


PIECES: Dict[str, Piece] = {
    # One drawing in two frames that overlap by 16: a frame's edge column is
    # filtered soft, so a seam where two frames only meet shows the sky
    # through it; overlapped, the later frame's soft edge lies on the
    # earlier frame's same pixels.
    "volcano_west": Piece((0, 300, 1208, H), volcano),
    "volcano_east": Piece((1192, 0, 2400, H), volcano),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
