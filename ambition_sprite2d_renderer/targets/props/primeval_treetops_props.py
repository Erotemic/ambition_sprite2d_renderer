"""The treetops over the primeval run (`primeval_treetops`, the jungle
dimension): up the great tree's rope ladder out of the run, east along the
canopy, and down through a gap in the leaves into the rookery.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/primeval/treetops.py`: in the run, its
floor (y 480) and the hole in its ceiling over the great tree (x 896..960);
in the treetops, the canopy's floor (y 512 to the room's foot, 576), the
hole the tree comes up through (x 96..160, its hatch), the platforms
(`PLATFORMS`, walked on), the gap down to the rookery (x 2720..2800). The
rope ladders are the engine's.

- `run_great_tree`: the great tree in the run: a buttressed trunk from the
  floor up through the room's top, lianas hanging, a ranger's sign nailed on.
- `treetops_west`: the canopy's leaves, the great tree's crown round its
  hatch; the canopy research station on its deck (a hut of planks and
  thatch, its door hanging, a weather vane, a notebook left open); rope
  bridges between the crowns.
- `treetops_east`: a pterosaur's nest on the highest crown (sticks, three
  eggs, one hatched: the shell, footprints); more bridges; the gap in the
  leaves at the east end, lianas hanging down it.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .primeval_props import LEAF, LEAF_LIGHT, MOSS, PAL

RUN_FLOOR = 480
TREE = (896, 960)
W, G, H = 2880, 512, 576
HATCH = (96, 160)
GAP = (2720, 2800)
#: The platforms (x0, x1, y), walked on: the station's deck, the bridges, the
#: nest's crown.
PLATFORMS = ((280, 560, 400), (640, 960, 336), (1040, 1360, 400), (1440, 1760, 288), (1840, 2160, 384), (2240, 2560, 320))
STATION, NEST = PLATFORMS[0], PLATFORMS[3]
BARK = (92, 64, 44)
BARK_DARK = (60, 42, 30)
BARK_LIGHT = (140, 104, 70)
LIANA = (70, 96, 44)
PLANK = (150, 112, 70)
PLANK_DARK = (100, 74, 48)
ROPE = (196, 170, 120)
THATCH = (170, 140, 80)
PAPER = (236, 228, 200)
EGG = (226, 214, 180)
LEAF_DARK = (34, 70, 32)


def bark(c, m, seed):
    """Longitudinal bark ridges instead of transverse camouflage patches."""
    c.put(m, BARK)
    c.tone(m * (c.noise((seed, "grain"), 45, 3, 3) - .5), .34)
    c.put(m * (c.noise((seed, "fissures"), 64, 4, 2) > .76), BARK_DARK, .62)
    c.put(m * (c.noise((seed, "ridge"), 60, 4, 2) > .72), BARK_LIGHT, .39)


def foliage_clusters(c, clusters, rng, clip=None):
    """Batched irregular leaf masses, with pointed, overlapping leaves."""
    contours, mids, darks, lights, veins = [], [], [], [], []
    for x, y, rx, ry in clusters:
        outline = []
        for i in range(30):
            a = math.tau * i / 30
            radius = rng.uniform(.85, 1.07)
            outline.append((x + rx * radius * math.cos(a), y + ry * radius * math.sin(a)))
        contours.append(outline)
        # All individual blades remain inside their lobe. Paint broader dark
        # leaves at the lower rim and younger leaves higher in the crown.
        for _ in range(max(12, int(rx * ry / 37))):
            a = rng.uniform(0, math.tau)
            rad = math.sqrt(rng.random()) * .79
            px, py = x + rx * rad * math.cos(a), y + ry * rad * math.sin(a)
            angle = rng.uniform(-math.pi, math.pi)
            length = min(rx * .24, ry * .7) * rng.uniform(.62, 1.22)
            dx, dy = length * math.cos(angle), length * math.sin(angle)
            nx, ny = -.36 * dy, .36 * dx
            leaf = [(px-dx, py-dy),
                    (px-dx*.54+nx*.75, py-dy*.54+ny*.75),
                    (px+dx*.05+nx, py+dy*.05+ny),
                    (px+dx*.54+nx*.61, py+dy*.54+ny*.61),
                    (px+dx, py+dy),
                    (px+dx*.40-nx*.68, py+dy*.40-ny*.68),
                    (px-dx*.12-nx*.90, py-dy*.12-ny*.90),
                    (px-dx*.63-nx*.45, py-dy*.63-ny*.45)]
            if py > y + ry * .28:
                darks.append(leaf)
            elif py < y - ry * .28 and rng.random() < .6:
                lights.append(leaf)
            else:
                mids.append(leaf)
            if rng.random() < .16:
                veins.append([(px-dx*.72, py-dy*.72), (px+dx*.72, py+dy*.72)])
    mass = c.mask(lambda p: [p.poly(poly) for poly in contours])
    if clip is not None:
        mass *= clip
    c.put(mass, LEAF_DARK)
    c.put(mass * c.mask(lambda p: [p.poly(poly) for poly in darks]), (45, 87, 40))
    c.put(mass * c.mask(lambda p: [p.poly(poly) for poly in mids]), LEAF)
    c.put(mass * c.mask(lambda p: [p.poly(poly) for poly in lights]), (84, 135, 59))
    c.put(mass * c.mask(lambda p: [p.line(v, .7) for v in veins]), LEAF_LIGHT, .43)
    return mass


def lianas(c, xs, y0, rng):
    stems, fine, leaves, lit, tendrils = [], [], [], [], []
    for x in xs:
        ln = rng.uniform(80, 180)
        wave = rng.uniform(3, 8)
        phase = rng.uniform(0, math.tau)
        pts = [(x + wave * (math.sin(phase + t/28) - math.sin(phase)), y0+t)
               for t in np.linspace(0, ln, 31)]
        stems.append(pts)
        fine.append([(a-.7, b) for a,b in pts])
        for j in range(3, 29, 4):
            a,b = pts[j]
            side = (-1)**j if rng.random() < .5 else 1
            length = rng.uniform(7, 12)
            tip = (a+side*length, b+length*.75)
            blade = [(a,b), (a+side*length*.64,b-3), tip, (a+side*2,b+length*.82)]
            (lit if rng.random() < .4 else leaves).append(blade)
        a,b = pts[-1]
        tendrils.append([(a+5*math.sin(t),b+4*t) for t in np.linspace(0,2.5,12)])
    c.put(c.mask(lambda p: [p.line(st, 3) for st in stems]), (38, 64, 29))
    c.put(c.mask(lambda p: [p.line(st, 1.2) for st in fine]), LIANA)
    c.put(c.mask(lambda p: [p.poly(leaf) for leaf in leaves]), LEAF)
    c.put(c.mask(lambda p: [p.poly(leaf) for leaf in lit]), LEAF_LIGHT)
    c.put(c.mask(lambda p: [p.line(st, 1.1) for st in tendrils]), LIANA)


def great_tree(c, k):
    t0, t1 = TREE
    # Keep the entrance at the same x span and all roots on RUN_FLOOR.
    contour = [(t0-40, 0), (t0-37, 94), (t0-43, 180), (t0-38, 254),
               (t0-44, 324), (t0-60, 376), (t0-83, 434), (t0-110, RUN_FLOOR),
               (t0-67, RUN_FLOOR), (t0-34, RUN_FLOOR-15), (t0-15, RUN_FLOOR),
               (t1+10, RUN_FLOOR), (t1+33, RUN_FLOOR-12), (t1+68, RUN_FLOOR),
               (t1+120, RUN_FLOOR), (t1+87, 450), (t1+62, 407), (t1+43, 356),
               (t1+37, 288), (t1+42, 218), (t1+34, 130), (t1+40, 0)]
    m = c.mask(lambda p: p.poly(contour))
    bark(c, m, "great_tree")
    rng = c.rand("great_tree_grain")
    ridges, highlights, cracks = [], [], []
    for i in range(15):
        x = t0 - 36 + 10*i
        end = x + (i-7)*8
        pts = [(x, 0), (x+rng.uniform(-5, 5), 96), (x+rng.uniform(-7, 7), 192),
               (x+rng.uniform(-6, 6), 292), (x+(end-x)*.32, 370), (x+(end-x)*.68, 435), (end, RUN_FLOOR)]
        ridges.append(pts)
        highlights.append([(a-3,b) for a,b in pts])
        for j in (1, 3, 5):
            a,b=pts[j];cracks.append([(a,b), (a+rng.uniform(-6, 6),b+14), (a+rng.uniform(-7,7),b+28)])
    c.put(m*c.mask(lambda p: [p.line(st, 3.2) for st in ridges]), BARK_DARK, .78)
    c.put(m*c.mask(lambda p: [p.line(st, 1.6) for st in highlights]), BARK_LIGHT, .64)
    c.put(m*c.mask(lambda p: [p.line(st, 1.2) for st in cracks]), BARK_DARK, .78)
    roots = [[(t0-22,270),(t0-32,363),(t0-62,426),(t0-103,479)],
             [(t0+16,319),(t0+10,396),(t0-17,449),(t0-35,479)],
             [(t1+10,304),(t1+22,385),(t1+51,441),(t1+81,479)]]
    c.put(m*c.mask(lambda p: [p.line(st, 11) for st in roots]), BARK_DARK, .85)
    c.put(m*c.mask(lambda p: [p.line([(x-3,y-1) for x,y in st], 4) for st in roots]), BARK_LIGHT, .8)
    # An embedded knot, bark swelling and dark split.
    c.put(m*c.mask(lambda p: p.ellipse(t0+18, 220, 14, 28)), BARK_LIGHT, .7)
    c.put(m*c.mask(lambda p: p.ellipse(t0+18, 221, 8, 19)), BARK_DARK)
    c.put(m*c.mask(lambda p: p.line([(t0+18,205),(t0+15,222),(t0+20,236)],2)), (34,29,23))
    lianas(c, (t0-30, t0-6, t1+20, t1+34), 0, c.rand("great_tree_lianas"))
    mr = c.rand("tree_moss")
    clusters = [(mr.uniform(t0-80,t1+90), mr.uniform(RUN_FLOOR-46,RUN_FLOOR-5), mr.uniform(6,18), mr.uniform(3,8)) for _ in range(36)]
    c.put(m*c.mask(lambda p: [p.ellipse(*spec) for spec in clusters]), MOSS, .87)
    c.put(m*c.mask(lambda p: [p.ellipse(x-2,y-2,rx*.58,ry*.4) for x,y,rx,ry in clusters]), LEAF_LIGHT, .43)
    # The existing ranger sign is still nailed to the right side of the trunk.
    c.put(c.mask(box(t1+4,300,t1+34,340)), PLANK_DARK)
    c.put(c.mask(box(t1+6,302,t1+32,337)), PLANK)
    c.put(c.mask(lambda p: [p.line([(t1+10,y),(t1+28,y)],1.3) for y in (310,318,326)]), BARK_DARK)
    c.put(c.mask(lambda p: [p.ellipse(t1+19,y,1.8) for y in (304,334)]), (62,65,57))


def leaves(c, x0, x1, seed):
    """Dense crown floor, clipped to its section so both exits stay open."""
    rng = c.rand(seed)
    m = c.mask(lambda p: p.rect(x0, G+6, x1, H))
    c.put(m, LEAF_DARK)
    # Explicitly clip the crowns at the room hatch and rookery gap rather than
    # relying on the neighboring prop to obscure overhanging leaf ellipses.
    clip = c.mask(lambda p: p.rect(x0, G-16, x1, H))
    clusters = [(x, G+17+rng.uniform(-5, 7), rng.uniform(32, 54), rng.uniform(17, 27))
                for x in range(int(x0), int(x1)+45, 36)]
    # The background leaf floor is opaque below G+6, while the crown lobe
    # tips at the top vary in height. Render all leaf masks within this band.
    # Lower lobes fill the leafy floor rather than leaving a rectangular band.
    lower = [(x, G+51+rng.uniform(-6,8),rng.uniform(37,58),rng.uniform(15,24))
             for x in range(int(x0)+10,int(x1)+35,40)]
    foliage_clusters(c, lower, rng, clip=clip)
    foliage_clusters(c, clusters, rng, clip=clip)
    return m


def platform(c, x0, x1, y, rope=True):
    # Two timber knee braces support the long deck from the host trunk. Their
    # upper ends terminate below the authored walk line, not in the railing.
    mid = (x0+x1)/2
    reach = (x1-x0)*.37
    left, right = mid-reach, mid+reach
    forks = [[(mid-10,y+66),(mid-18,y+39),(left+12,y+17),(left,y+10),
              (left+23,y+10),(mid-3,y+34),(mid+2,y+67)],
             [(mid-3,y+64),(mid+9,y+36),(right-23,y+10),(right,y+10),
              (right-12,y+20),(mid+21,y+44),(mid+12,y+67)]]
    c.put(c.mask(lambda p: [p.poly(fork) for fork in forks]), BARK_DARK)
    c.put(c.mask(lambda p: (p.line([(left+15,y+14),(mid-15,y+42),(mid-6,y+62)],3),
                            p.line([(right-15,y+14),(mid+15,y+42),(mid+7,y+62)],3))), BARK_LIGHT,.76)
    # Iron straps pin the added wooden knee braces to the living trunk.
    c.put(c.mask(lambda p: p.rect(mid-13,y+49,mid+13,y+56)), (69,69,59))
    c.put(c.mask(lambda p: p.rect(mid-12,y+49,mid+12,y+51)), (111,113,96))
    c.put(c.mask(lambda p: [p.ellipse(x,y+53,1.5) for x in (mid-9,mid+9)]), (178,175,147))
    # Walkable edge is fixed; the boards and supporting beam extend down.
    c.put(c.mask(box(x0, y, x1, y+8)), PLANK_DARK)
    c.put(c.mask(lambda p: [p.rect(x, y, min(x+13,x1), y+5) for x in range(int(x0),int(x1),16)]), PLANK)
    c.put(c.mask(box(x0,y,x1,y+1.2)), (190,148,91))
    c.put(c.mask(box(x0+4,y+8,x1-4,y+13)), BARK_DARK)
    c.put(c.mask(lambda p: [p.line([(x,y+3),(min(x+8,x1-2),y+3)],.65) for x in range(int(x0)+3,int(x1)-3,32)]), BARK_LIGHT,.8)
    c.put(c.mask(lambda p: [p.ellipse(x,y+9,1.2) for x in range(int(x0)+7,int(x1)-3,24)]), (77,76,65))
    if rope:
        posts = (x0+4, x1-4)
        c.put(c.mask(lambda p: [p.rect(x-2,y-32,x+2,y+5) for x in posts]), BARK_DARK)
        c.put(c.mask(lambda p: [p.rect(x-1,y-31,x+1,y+3) for x in posts]), PLANK)
        ropes=[]
        for dy in (0, 13):
            ropes.append([(x0+4+(x1-x0-8)*t,y-30+dy+12*4*t*(1-t)) for t in np.linspace(0,1,33)])
        c.put(c.mask(lambda p: [p.line(st,2.4) for st in ropes]), (96,74,48))
        c.put(c.mask(lambda p: [p.line([(x,y-.5) for x,y in st],1.1) for st in ropes]), ROPE)
        # Short lashings at the end posts; no climbable ladder geometry.
        c.put(c.mask(lambda p: [p.line([(x-3,y+dy),(x+3,y+dy)],1.2) for x in posts for dy in (-29,-26,-16,-13)]), ROPE)


def crown(c, x, top, rng):
    """A tapered trunk with real forks supporting its foliage lobes."""
    base = G+20
    trunk = [(x-26,base),(x-16,base-50),(x-14,top+49),(x-10,top-8),
             (x+10,top-9),(x+12,top+34),(x+16,base-42),(x+27,base)]
    branches = [[(x-12,top+62),(x-32,top+28),(x-75,top+3),(x-89,top-15),(x-77,top-15),(x-27,top+11),(x+1,top+39)],
                [(x+5,top+52),(x+26,top+24),(x+70,top+4),(x+90,top-13),(x+80,top-14),(x+19,top+8),(x+3,top+23)]]
    m = c.mask(lambda p: (p.poly(trunk), [p.poly(branch) for branch in branches]))
    bark(c, m, f"crown_{x}")
    grain = [[(x-12,base),(x-7,base-55),(x-6,top+42),(x-3,top-6)],
             [(x+8,base),(x+5,top+67),(x+5,top+22),(x+2,top-4)],
             [(x-7,top+50),(x-29,top+23),(x-71,top+1)],
             [(x+7,top+39),(x+28,top+16),(x+76,top-6)]]
    c.put(m*c.mask(lambda p: [p.line(st,2.1) for st in grain]), BARK_DARK,.8)
    c.put(m*c.mask(lambda p: [p.line([(a-2,b) for a,b in st],1.1) for st in grain]), BARK_LIGHT,.75)
    clusters = [(x-75,top-6,50,25),(x+73,top-7,53,24),(x-36,top-30,48,28),
                (x+35,top-35,54,27),(x+3,top-13,68,30)]
    foliage_clusters(c,clusters,rng)


def canopy_west_tree(c, _kit):
    """Draw the branch steps to the west perches in Primeval Canopy."""
    trunk = [
        (493, 672), (521, 646), (527, 598), (516, 554), (529, 516),
        (557, 471), (591, 431), (609, 384), (623, 379), (623, 432),
        (595, 482), (568, 527), (553, 571), (564, 621), (578, 646),
        (618, 672), (579, 672), (548, 655), (524, 672),
    ]
    branches = (
        [(264, 616), (384, 616), (437, 609), (527, 579), (548, 581),
         (546, 606), (462, 631), (398, 643), (320, 637), (276, 626)],
        [(335, 565), (415, 564), (489, 567), (530, 540), (552, 554),
         (510, 589), (459, 591), (389, 579), (346, 576)],
        [(448, 504), (544, 504), (561, 486), (578, 496), (561, 522),
         (528, 530), (484, 522), (456, 513)],
        [(575, 454), (619, 445), (664, 454), (722, 455), (741, 450),
         (726, 469), (674, 475), (625, 471), (590, 496)],
    )
    wood = c.mask(lambda p: (p.poly(trunk), [p.poly(branch) for branch in branches]))
    # Grain follows each branch instead of a screen-aligned bark texture.
    c.put(wood, BARK)
    paths = [
        [(522,665),(538,620),(536,577),(543,532),(572,480),(611,422),(615,392)],
        [(545,661),(551,625),(544,582),(554,536),(582,487),(618,432)],
        [(567,663),(553,629),(547,610),(550,566),(566,520),(597,471)],
        [(275,620),(330,626),(387,628),(439,619),(485,602),(534,588)],
        [(340,569),(395,572),(460,579),(500,574),(543,548)],
        [(451,508),(491,512),(531,516),(566,496)],
        [(587,473),(626,457),(663,462),(699,466),(731,459)],
    ]
    c.put(wood*c.mask(lambda p: [p.line(st, 7) for st in paths]), BARK_DARK,.83)
    c.put(wood*c.mask(lambda p: [p.line([(x-2,y-2) for x,y in st],2.3) for st in paths]), BARK_LIGHT,.77)
    fine=[]
    rr=c.rand("canopy_bark")
    for path in paths:
        for offset in (-7,7):
            fine.append([(x+offset+rr.uniform(-1.5,1.5),y+rr.uniform(-2,2)) for x,y in path])
    c.put(wood*c.mask(lambda p: [p.line(st,.95) for st in fine]),BARK_DARK,.55)
    c.put(wood*c.mask(lambda p: p.ellipse(542,588,7,15)), BARK_DARK,.9)
    c.put(wood*c.mask(lambda p: p.ellipse(541,587,3,10)), (39,30,22))
    # Moss is drawn on the exact existing collision edges, never higher.
    c.put(c.mask(lambda p: [p.line([(x0, y+1), (x1, y+1)], 2) for x0,x1,y in ((264,384,616),(448,544,504))]), MOSS)
    rng = c.rand("canopy_west_leaves")
    clusters = ((587,388,36,15),(622,372,55,24),(661,379,50,15),
                (697,400,45,15),(638,399,47,16),(560,409,33,12))
    foliage_clusters(c,clusters,rng)


def west(c, k):
    rng = c.rand("treetops_w")
    for x, top in ((420, 330), (800, 270), (1200, 330)):
        crown(c, x, top, rng)
    leaves(c, 16, HATCH[0], "tt_w0")
    leaves(c, HATCH[1], 1440, "tt_w1")
    # The great tree's top through the leaves, round its hatch.
    h0, h1 = HATCH
    t = c.mask(lambda p: (p.rect(h0 - 30, G - 60, h0, H), p.rect(h1, G - 60, h1 + 30, H)))
    bark(c, t, "great_top")
    c.put(c.mask(box(h0, G, h1, G + 8)), PLANK)
    c.put(c.mask(lambda p: [p.rect(x, G, x + 1.4, G + 8) for x in range(h0 + 14, h1, 16)]), PLANK_DARK)
    foliage_clusters(c, [(h0-20,G-70,54,29),(h1+30,G-70,54,29)], rng)
    # The lianas grow out of the crowns, behind the inhabited deck.
    lianas(c, (372, 478), 312, rng)
    lianas(c, (746, 864), 250, rng)
    lianas(c, (1152, 1260), 310, rng)
    # The research station on its deck: planks, thatch, its door hanging.
    x0, x1, y = STATION
    platform(c, x0, x1, y, rope=False)
    hx0, hx1 = x0 + 40, x0 + 200
    hut = c.mask(box(hx0,y-110,hx1,y))
    c.put(hut, PLANK)
    c.put(hut*c.mask(lambda p: [p.rect(x,y-110,x+1.4,y) for x in range(hx0,hx1,14)]), PLANK_DARK)
    c.put(hut*c.mask(lambda p: [p.line([(x+4,y-103),(x+2,y-63),(x+5,y-7)],.9) for x in range(hx0,hx1,14)]), BARK_LIGHT,.65)
    c.put(c.mask(lambda p: [p.rect(x,y-110,x+7,y) for x in (hx0,hx1-7)]), BARK_DARK)
    c.put(c.mask(box(hx0,y-11,hx1,y)), PLANK_DARK)
    roof=c.mask(lambda p: p.poly([(hx0-20,y-106),((hx0+hx1)/2,y-160),(hx1+20,y-106)]))
    c.put(roof, THATCH)
    c.put(roof*c.mask(lambda p: [p.rect(hx0-20,yy,hx1+20,yy+2) for yy in range(y-154,y-105,9)]), scale(THATCH,.72))
    c.put(roof*c.mask(lambda p: [p.line([(x,y-160),(x-18,y-106)],1.1) for x in range(hx0-10,hx1+40,5)]), scale(THATCH,.79))
    c.put(c.mask(lambda p: p.line([(hx0-20,y-106),((hx0+hx1)/2,y-160),(hx1+20,y-106)],3)), scale(THATCH,.65))
    c.put(c.mask(box(hx0+15,y-85,hx0+61,y)), BARK_DARK)
    c.put(c.mask(box(hx0+20,y-80,hx0+56,y)), (30,24,20))
    door=[(hx0+56,y-80),(hx0+80,y-74),(hx0+80,y-4),(hx0+56,y)]
    c.put(c.mask(lambda p: p.poly(door)), PLANK_DARK)
    c.put(c.mask(lambda p: [p.line([(hx0+v,y-78),(hx0+v,y-3)],1) for v in (62,70,77)]), BARK_LIGHT)
    c.put(c.mask(lambda p: [p.rect(hx0+55,yy,hx0+64,yy+3) for yy in (y-65,y-20)]), (75,77,65))
    c.put(c.mask(lambda p: p.ellipse(hx0+76,y-38,2)), ROPE)
    c.put(c.mask(box(hx0+95,y-85,hx0+145,y-49)), BARK_DARK)
    c.put(c.mask(box(hx0+100,y-80,hx0+140,y-54)), (159,189,177))
    c.put(c.mask(lambda p: (p.rect(hx0+119,y-80,hx0+121,y-54),p.rect(hx0+100,y-67,hx0+140,y-65))), PLANK_DARK)
    c.put(c.mask(lambda p: p.line([(hx0+103,y-76),(hx0+111,y-76),(hx0+111,y-70)],1)), (218,224,199))
    mid=(hx0+hx1)/2
    c.put(c.mask(lambda p: p.line([(mid,y-160),(mid,y-190)],2.2)), (97,104,83))
    c.put(c.mask(lambda p: p.line([(mid-1,y-160),(mid-1,y-188)],.7)), ROPE)
    c.put(c.mask(lambda p: p.ellipse(mid,y-190,2)), (180,154,89))
    # A weather vane of tin: an arrow with a broad tail.
    c.put(c.mask(lambda p: (p.line([(mid-16,y-182),(mid+13,y-182)],2),p.poly([(mid+11,y-187),(mid+21,y-182),(mid+11,y-177)]),p.poly([(mid-21,y-188),(mid-13,y-184),(mid-13,y-180),(mid-21,y-176),(mid-18,y-182)]))), (180,154,89))
    # Crate and open field notebook with a central spine and entries.
    c.put(c.mask(box(x1-90,y-30,x1-50,y)), PLANK_DARK)
    c.put(c.mask(box(x1-87,y-27,x1-53,y-3)), PLANK)
    c.put(c.mask(lambda p: (p.line([(x1-85,y-26),(x1-55,y-4)],3),p.line([(x1-55,y-26),(x1-85,y-4)],3))), BARK_DARK)
    c.put(c.mask(lambda p: p.poly([(x1-96,y-31),(x1-71,y-35),(x1-44,y-31),(x1-46,y-27),(x1-71,y-29),(x1-94,y-27)])), PAPER)
    c.put(c.mask(lambda p: p.line([(x1-71,y-35),(x1-71,y-29)],1)), BARK_DARK)
    c.put(c.mask(lambda p: [p.line([(xx,y-32),(xx+6,y-31)],.65) for xx in (x1-89,x1-64)]), (110,104,79))
    # Bolt the supply ladder to the deck at its east end.
    c.put(c.mask(box(521, y, 560, y + 14)), BARK_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 7, 2.3) for x in (524, 555)]), ROPE)
    c.put(c.mask(lambda p: p.line([(527, G - 3), (491, G - 3), (491, G - 21)], 2.5)), ROPE)
    c.put(c.mask(box(473, G - 21, 508, G)), PLANK_DARK)
    c.put(c.mask(box(473, G - 21, 508, G - 18)), PLANK)
    for x0, x1, y in PLATFORMS[1:3]:
        platform(c, x0, x1, y)


def east(c, k):
    rng = c.rand("treetops_e")
    for x, top in ((1600, 230), (2000, 320), (2400, 260)):
        crown(c, x, top, rng)
    leaves(c, 1440, GAP[0], "tt_e0")
    leaves(c, GAP[1], W - 16, "tt_e1")
    lianas(c, (1547,1662),210,rng)
    lianas(c, (1942,2062),300,rng)
    lianas(c, (2346,2460),240,rng)
    for x0, x1, y in PLATFORMS[3:]:
        platform(c, x0, x1, y)
    # The nest on the highest crown: sticks, three eggs, one hatched.
    x0, x1, y = NEST
    nx = x0 + 90
    # Interwoven branches surround eggs; the base remains on the deck.
    c.put(c.mask(lambda p: p.ellipse(nx,y-12,70,12)), BARK_DARK)
    twigs=[]
    for i in range(54):
        x=nx+rng.uniform(-62,62)
        yy=y-rng.uniform(3,16)
        length=rng.uniform(12,34)
        twigs.append([(x-length*.5,yy-3),(x,yy+2),(x+length*.5,yy-2)])
    c.put(c.mask(lambda p: [p.line(st,2.5) for st in twigs]), BARK_LIGHT)
    c.put(c.mask(lambda p: [p.line(st,1.1) for st in twigs[::2]]), PLANK_DARK)
    for j, ex in enumerate((nx-30,nx,nx+28)):
        if j==2:
            shell=[(ex-14,y-20),(ex-10,y-36),(ex-4,y-28),(ex+2,y-38),(ex+8,y-28),(ex+14,y-34),(ex+14,y-20),(ex+8,y-15),(ex-8,y-15)]
            c.put(c.mask(lambda p: p.poly(shell)), (165,149,116))
            c.put(c.mask(lambda p: p.poly([(ex-11,y-21),(ex-8,y-31),(ex-3,y-25),(ex+2,y-33),(ex+8,y-24),(ex+12,y-30),(ex+11,y-20),(ex+6,y-17),(ex-8,y-17)])), EGG)
        else:
            c.put(c.mask(lambda p: p.ellipse(ex,y-32,14,18)), (167,151,116))
            c.put(c.mask(lambda p: p.ellipse(ex-1,y-34,11.5,15)), EGG)
            c.put(c.mask(lambda p: p.ellipse(ex-4,y-39,4,7)), (246,234,203),.7)
            c.put(c.mask(lambda p: [p.ellipse(ex+dx,y-34+dy,1.6,1.2) for dx,dy in ((-5,-4),(4,2),(-2,8),(6,-9),(-6,7))]), (154,133,94))
    # The foreground weave obscures the very bottom of the shells.
    c.put(c.mask(lambda p: [p.line([(x,y-13),(x+12,y-9),(x+24,y-13)],2.3) for x in range(nx-60,nx+43,12)]), PLANK)
    # Footprints going off the crown: three toes, a long stride.
    c.put(c.mask(lambda p: [p.line([(x, y + 3), (x + dx, y + 6)], 1) for x in range(int(nx) + 80, int(x1) - 10, 40) for dx in (-4, 0, 4)]), PLANK_DARK)
    # The gap at the east end, lianas hanging down it.
    lianas(c, (GAP[0]-10, GAP[1]+10), G+3, rng)


PIECES: Dict[str, Piece] = {
    "run_great_tree": Piece((TREE[0] - 120, 0, TREE[1] + 130, RUN_FLOOR), great_tree),
    "canopy_west_tree": Piece((252, 340, 756, 672), canopy_west_tree),
    "treetops_west": Piece((16, 60, 1440, H), west),
    "treetops_east": Piece((1440, 60, W - 16, H), east),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
