"""The Tar Pits (`primeval_tar_pits`, the jungle dimension): out past the end
of the primeval trail, east of the canopy.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/primeval/tar_pits.py`: the ground (y 576),
the two pools (x 520..900 and 1300..1700, the tar from y 576 to their beds
at 624; the room's water is the murky kind, and has no picture of its own),
the mammoth's back (x 600..840, y 480), the dig camp's scaffold (y 480 and
384).

- `tar_pits_pools`: the tar, black and glossy (`tar_pits_bubble` moves on it), a tusk and a
  claw going under, wisps of steam.
- `tar_pits_mammoth`: a mammoth's skeleton half sunk in the first pool, its
  spine walked on, its tusks curling out of the tar.
- `tar_pits_dig_camp`: the paleontologists' camp: a canvas tent, the
  scaffold of planks, a sieve on trestles, buckets, a wheelbarrow of bones,
  a survey grid of string pegged over the ground.
- `tar_pits_bones`: a sabre-tooth's skull and scattered bones by the way in.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ...core.curves import catmull_rom_path
from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import edge_line
from .primeval_props import BONE, LEAF, MOSS, PAL, fern

FLOOR, BED = 576, 624
POOLS = ((520, 900), (1300, 1700))
MAMMOTH_BACK = (600, 840, 480)
SCAFFOLD = ((1980, 2140, 480), (2040, 2200, 384))
TAR = (16, 14, 14)
TAR_SHINE = (120, 116, 130)
CANVAS = (214, 196, 150)
WOOD = (130, 96, 60)
WOOD_DARK = (84, 60, 38)
STRING = (230, 80, 60)
BONE_DARK = (176, 160, 124)


def tar_bubble(pen, t):
    """A bubble swells in the tar and bursts. (0, 0) is on the surface."""
    if t < .72:
        u = t / .72
        r = 10.5 * u ** .7
        wide = 1 + .12 * math.sin(u * 9)
        pen.shape(f"M {-r * wide},1 A {r * wide},{r * 1.05} 0 0 1 {r * wide},1 Z", (36, 30, 36), ink=1.5, shade=(r * .3, r * .2), lit=0)
        pen.line(TL.path([(-r * .62, -r * .36), (-r * .36, -r * .70), (-r * .02, -r * .82)]), 1.7 * min(1, u * 2), (200, 192, 206))
        pen.line(f"M {-r - 5},1.4 H {r + 5}", 1.6, (92, 82, 92))
    else:
        u = (t - .72) / .28
        r = 11 + 9 * u
        pen.line(TL.oval(0, 1, r, 1.8), 1.7 * (1 - u) + .3, (112, 100, 112))
        for dx, high in ((-9, 13), (-3, 19), (4, 17), (10, 11)):
            x, y = dx * (.7 + 1.1 * u), -high * 1.3 * (u + .25) * (1.25 - u)
            pen.fill(TL.oval(x, y, 2.4 * (1 - u) + .5), (36, 30, 36))


def pools(c, k):
    rng = c.rand("tar")
    for x0, x1 in POOLS:
        tar = c.mask(lambda p: p.poly([(x0, FLOOR - 2), (x1, FLOOR - 2), (x1, BED), (x0, BED)]))
        c.put(tar, TAR)
        c.tone(tar * np.clip((BED - c.y) / (BED - FLOOR), 0, 1), 0.22)
        # The gloss: long soft highlights on the surface.
        c.put(c.mask(lambda p: [p.ellipse(rng.uniform(x0 + 40, x1 - 40), FLOOR + 1, rng.uniform(20, 60), 1.4) for _ in range(6)], blur=1), TAR_SHINE, 0.6)
        # A narrow wet highlight. The bubbles move: `tar_pits_bubble`.
        c.put(tar * c.mask(lambda p: p.rect(x0, FLOOR - 1.5, x1, FLOOR - 0.5)), (74, 68, 72), 0.75)
        # The banks: the earth stained black where the tar laps.
        c.put(c.mask(lambda p: (p.ellipse(x0, FLOOR + 2, 26, 6), p.ellipse(x1, FLOOR + 2, 26, 6))), (40, 34, 30), 0.8)
    # The fossil claw and broken tusk in the second pool.
    for i in range(3):
        path = catmull_rom_path([(1460 + i*9,FLOOR+1),(1455+i*10,FLOOR-15),(1449+i*12,FLOOR-28-i*2),(1440+i*15,FLOOR-34-i*2)], closed=False)
        tapered(c,path,5.5,1.2,BONE_DARK,under=FLOOR+2)
        tapered(c,[(x-1,y-1) for x,y in path],2.1,.7,BONE,under=FLOOR)
    tusk = catmull_rom_path([(1629,FLOOR),(1625,550),(1614,536),(1599,532),(1588,537)],closed=False)
    tapered(c,tusk,10,2,BONE_DARK,under=FLOOR+2)
    tapered(c,[(x-1,y-1.3) for x,y in tusk],7,1.2,BONE,under=FLOOR)


def tapered(c, pts, w0, w1, colour, under=None):
    """A bone or tusk along `pts`, `w0` wide at its root and `w1` at its tip;
    none of it under `under` (the ground it goes into)."""
    n = len(pts) - 1
    m = c.mask(lambda p: [p.line([pts[i], pts[i + 1]], w0 + (w1 - w0) * i / n) for i in range(n)])
    c.put(m if under is None else m * (c.y < under), colour)


def mammoth(c, k):
    x0, x1, back = MAMMOTH_BACK
    dark = (117, 101, 77)
    light = (241, 231, 205)
    g = FLOOR
    # Far limbs and ribs first, so nearer skeletal elements overlap them.
    for far in (True, False):
        offset = 9 if far else 0
        shade = BONE_DARK if far else BONE
        for i in range(11):
            x = 616 + i*15.8 + offset
            depth = 112 - max(0, i-6)*5
            bow = 22 - i*.75
            knots = [(x,back+10),(x-bow*.68,back+34),(x-bow,back+depth*.65),(x-5,back+depth)]
            rib = catmull_rom_path(knots,closed=False)
            tapered(c,rib,7.5 if not far else 5.6,3.5, dark,under=g+17)
            tapered(c,[(a-.8,b-.8) for a,b in rib],5.5 if not far else 3.6,2.0,shade,under=g+17)
    # Scapula and pelvis connect to the spine instead of floating below it.
    for points, slot in (([(610,490),(637,493),(645,517),(631,538),(610,529),(601,510)],[(616,503),(630,505),(633,518),(621,523)]), ([(790,488),(821,486),(835,501),(830,517),(812,530),(794,522),(786,506)],[(803,499),(821,498),(824,508),(813,517),(802,511)])):
        m=c.mask(lambda p:p.poly(catmull_rom_path(points)))
        c.put(m,BONE_DARK)
        c.put(m*c.mask(lambda p:p.poly(catmull_rom_path(slot))),dark)
        c.put(m*c.mask(lambda p:p.line(catmull_rom_path(points)[:18],2.3)),BONE)
    # Articulated long bones, including flared ends at joints.
    for x, mid, end, shade in ((622,610,608,BONE_DARK),(645,630,638,BONE),(818,804,806,BONE_DARK),(812,818,830,BONE)):
        y0, ym = 524, 550
        c.put(c.mask(lambda p: (p.line([(x,y0),(mid,ym),(end,g+3)],8),p.ellipse(x,y0,6,5),p.ellipse(mid,ym,6.5,5))),dark)
        c.put(c.mask(lambda p: (p.line([(x-1,y0),(mid-1,ym),(end-1,g+3)],5),p.ellipse(x-1,y0-1,4,3.5),p.ellipse(mid-1,ym-1,4.5,3.5))),shade)
    # The walkable vertebral column: exact top and full horizontal span.
    c.put(c.mask(box(x0,back,x1,back+9)),BONE_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x,back+8,8,7) for x in range(x0+8,x1,16)]),BONE_DARK)
    c.put(c.mask(lambda p: [p.poly([(x-6,back+1),(x+5,back+1),(x+7,back+7),(x+3,back+13),(x-4,back+12),(x-7,back+7)]) for x in range(x0+8,x1,16)]),BONE)
    c.put(c.mask(lambda p: [p.line([(x-4,back+3),(x+3,back+3)],1.7) for x in range(x0+8,x1,16)]),light)
    # Tusk roots are inside the maxilla; curved ivory emerges forward and
    # curls up, narrowing smoothly to the points. The far tusk is darker.
    for far, knots in ((True,[(533,535),(503,553),(470,548),(445,522),(444,494),(460,475)]),(False,[(518,548),(485,566),(443,556),(412,529),(412.5,497),(433,477),(460,470)])):
        tusk=catmull_rom_path(knots,closed=False,steps=12)
        tapered(c,tusk,16 if not far else 13,2.1,dark,under=g)
        tapered(c,[(x-.7,y-1.5) for x,y in tusk],13 if not far else 10,1.0,BONE if not far else BONE_DARK,under=g)
        tapered(c,[(x-1.7,y-3) for x,y in tusk],4.0 if not far else 2.5,.6,light if not far else BONE,under=g)
    # Skull: high domed cranium, large nasal cavity, orbit, cheek arch and
    # forward-sloping tooth-bearing maxilla, with a separate lower jaw.
    jaw=catmull_rom_path([(520,545),(547,552),(573,542),(590,521),(594,533),(579,553),(550,568),(526,565)])
    c.put(c.mask(lambda p:p.poly(jaw)),dark)
    c.put(c.mask(lambda p:p.line(jaw[:24],5)),BONE_DARK)
    shape=catmull_rom_path([(506,541),(510,519),(513,495),(522,466),(537,443),(558,431.25),(578,433.25),(597,452),(605,472),(601,492),(591,508),(582,526),(565,538),(547,543),(532,555),(514,557)])
    skull=c.mask(lambda p:p.poly(shape))
    c.put(skull,dark)
    inner=c.mask(lambda p:p.poly(catmull_rom_path([(510,538),(514,516),(518,492),(526,468),(540,445),(558,435.25),(578,437.25),(594,454),(601,473),(597,491),(586,509),(579,524),(562,535),(545,540),(529,551),(517,552)])))
    c.put(skull*inner,BONE)
    c.tone(skull*inner*np.clip((c.y-451)/112,0,1),-.19)
    c.put(skull*inner*c.mask(lambda p:p.poly(catmull_rom_path([(526,473),(541,446),(559,440),(579,444),(584,460),(566,455),(547,461)]))),light,.6)
    cavities=[[(530,477),(541,470),(550,481),(547,495),(534,514),(525,509),(524,494)],[(563,482),(575,478),(585,485),(584,495),(574,502),(562,498),(558,490)],[(552,514),(566,507),(577,508),(568,521),(554,528),(543,528)]]
    c.put(skull*c.mask(lambda p:[p.poly(catmull_rom_path(q)) for q in cavities]),(76,63,49))
    c.put(skull*c.mask(lambda p:(p.line([(531,479),(525,495),(528,505)],2),p.line([(561,486),(566,480),(576,480)],2),p.line([(548,521),(566,509),(573,510)],2))),BONE_DARK)
    # Distinct cheek arch and enamel molar ridges beneath it.
    c.put(c.mask(lambda p:p.line(catmull_rom_path([(550,511),(566,505),(583,503),(590,494)],closed=False),5.3)),BONE_DARK)
    c.put(c.mask(lambda p:p.line(catmull_rom_path([(550,510),(566,503),(581,501),(589,493)],closed=False),2.4)),BONE)
    c.put(c.mask(lambda p:[p.rect(x,539-(x-550)*.22,x+3,544-(x-550)*.22) for x in range(550,575,4)]),light)
    # Suture seams, chips and the thick rim around the tusk socket.
    c.put(skull*c.mask(lambda p:(p.line([(562,439),(564,451),(560,458),(568,466),(565,475)],1.4),p.line([(595,470),(589,478),(592,486)],1.2),p.line([(518,534),(525,529),(533,532)],1.3))),BONE_DARK)
    c.put(c.mask(lambda p:p.line(catmull_rom_path([(517,550),(526,546),(535,537)],closed=False),3.4)),light)
    c.tone(c.mask(box(POOLS[0][0],g-7,x1,g+6)), -.42)


def dig_camp(c, k):
    g = FLOOR
    timber_hi = (170,132,82)
    iron = (69,76,76)
    steel = (137,151,152)
    # Tent in flat front elevation, with a real canvas hem and flap.
    tx0,tx1,peak=1880,2000,1940
    c.put(c.mask(lambda p:p.poly([(tx0,g),(peak,g-100),(tx1,g)])),WOOD_DARK)
    c.put(c.mask(lambda p:p.poly([(tx0+4,g-2),(peak,g-96),(tx1-4,g-2)])),CANVAS)
    c.put(c.mask(lambda p:p.poly([(peak,g-96),(tx1-4,g-2),(peak+8,g-2)])),(185,164,119))
    c.put(c.mask(lambda p:p.poly([(peak,g-78),(peak+21,g-2),(peak-20,g-2)])),(54,47,37))
    c.put(c.mask(lambda p:p.poly([(peak,g-78),(peak-9,g-31),(peak-20,g-2),(peak-30,g-2),(peak-23,g-32)])),(231,212,165))
    c.put(c.mask(lambda p:p.line([(peak,g-96),(tx0+4,g-2),(tx1-4,g-2),(peak,g-96)],1.9)),(246,229,184))
    c.put(c.mask(lambda p:[p.line([(peak+(x-peak)*.40,g-62),(x,g-4)],1.2) for x in (1896,1910,1975,1986)]),(158,137,100),.75)
    c.put(c.mask(lambda p:(p.line([(peak,g-100),(1860,g-1)],1.2),p.line([(peak,g-100),(2020,g-1)],1.2))), (196,183,151))
    c.put(c.mask(lambda p: [p.line([(x-2,g),(x+2,g-10)],3) for x in (1860,2020)]),iron)
    c.put(c.mask(lambda p:p.line([(1910,g-32),(1920,g-31)],2.3)),WOOD_DARK)
    # Heavy posts and cross-braces attached at real joints. Deck tops must
    # remain at the authored y coordinates; nothing is added as a ladder.
    supports=[(1990,480),(2128,480),(2050,384),(2188,384)]
    c.put(c.mask(lambda p:[p.rect(x-5,y+9,x+5,g) for x,y in supports]),WOOD_DARK)
    c.put(c.mask(lambda p:[p.rect(x-3,y+11,x+1,g-1) for x,y in supports]),WOOD)
    braces=[[(1990,g-11),(2128,490)],[(2128,g-11),(1990,490)],[(2050,474),(2188,395)],[(2188,474),(2050,395)],[(2050,g-11),(2188,490)],[(2188,g-11),(2050,490)]]
    c.put(c.mask(lambda p:[p.line(q,6) for q in braces]),WOOD_DARK)
    c.put(c.mask(lambda p:[p.line([(x,y-1) for x,y in q],2.2) for q in braces]),WOOD)
    c.put(c.mask(lambda p:[p.rect(x-7,g-6,x+7,g+.5) for x,y in supports]),iron)
    for x0,x1,y in SCAFFOLD:
        c.put(c.mask(box(x0,y,x1,y+12)),WOOD_DARK)
        c.put(c.mask(box(x0,y,x1,y+7)),WOOD)
        c.put(c.mask(box(x0,y,x1,y+2)),timber_hi)
        c.put(c.mask(lambda p:[p.line([(x,y+2),(x,y+7)],1.0) for x in range(x0+22,x1,24)]),WOOD_DARK)
        c.put(c.mask(lambda p:[p.ellipse(x,y+5,1.4) for x in range(x0+10,x1,24)]),iron)
        c.put(c.mask(lambda p:[p.rect(x-6,y+8,x+6,y+20) for x in (x0+10,x1-12)]),iron)
        c.put(c.mask(lambda p:[p.ellipse(x,y+12,1.6) for x in (x0+10,x1-12)]),steel)
    # Sieve: a shallow screen in a wooden frame on sturdy trestles.
    c.put(c.mask(lambda p:[p.line(q,5.5) for q in ([(2228,g),(2241,g-43)],[(2322,g),(2309,g-43)],[(2229,g-15),(2317,g-15)])]),WOOD_DARK)
    c.put(c.mask(box(2220,g-52,2330,g-39)),WOOD_DARK)
    c.put(c.mask(box(2223,g-50,2327,g-44)),(104,107,102))
    c.put(c.mask(lambda p:[p.line([(x,g-50),(x,g-44)],.8) for x in range(2225,2327,4)]),steel)
    c.put(c.mask(box(2220,g-43,2330,g-39)),WOOD)
    c.put(c.mask(lambda p:[p.ellipse(x,g-41,1.4) for x in (2227,2323)]),iron)
    # Buckets under the screen, with tapered sides, rolled rims and handles.
    for bx in (2250,2280):
        c.put(c.mask(lambda p:p.poly([(bx-11,g-22),(bx+11,g-22),(bx+8,g),(bx-8,g)])),iron)
        c.put(c.mask(lambda p:p.poly([(bx-9,g-20),(bx+9,g-20),(bx+6.5,g-1),(bx-6.5,g-1)])),steel)
        c.put(c.mask(lambda p:p.ellipse(bx,g-21,11,2.4)),iron)
        c.put(c.mask(lambda p:p.line([(bx-10,g-23),(bx-7,g-30),(bx+6,g-30),(bx+10,g-23)],1.4)),steel)
        c.put(c.mask(lambda p:p.line([(bx-5,g-18),(bx-3,g-4)],1.8)),(191,204,199))
    # Wheelbarrow: the wheel contacts ground, the axle supports the tray,
    # the rear legs and handles are connected to the chassis.
    c.put(c.mask(lambda p:(p.line([(2064,g-11),(2110,g-23),(2160,g-14)],4),p.line([(2105,g-23),(2124,g-.5),(2135,g-.5)],3.8))),WOOD_DARK)
    c.put(c.mask(lambda p:p.ellipse(2064,g-11,11)),(37,37,35))
    c.put(c.mask(lambda p:p.ring(2064,g-11,8,2.1)),steel)
    c.put(c.mask(lambda p:[p.line([(2064,g-11),(2064+7*math.cos(t),g-11+7*math.sin(t))],1.1) for t in np.linspace(0,math.tau,6,endpoint=False)]),steel)
    c.put(c.mask(lambda p:p.ellipse(2064,g-11,2.6)),iron)
    c.put(c.mask(lambda p:p.poly([(2050,g-44),(2120,g-44),(2109,g-20),(2062,g-20)])),iron)
    c.put(c.mask(lambda p:p.poly([(2053,g-41),(2117,g-41),(2106,g-23),(2064,g-23)])),(108,126,100))
    c.put(c.mask(lambda p:p.line([(2048,g-44),(2122,g-44)],3.2)),steel)
    bones=[[(2066+i*9,g-43),(2070+i*8,g-57+i*2)] for i in range(5)]
    c.put(c.mask(lambda p:[p.line(q,3.6) for q in bones]+[p.ellipse(*q[1],3,2.4) for q in bones]),BONE_DARK)
    c.put(c.mask(lambda p:[p.line([(x-.5,y-1) for x,y in q],1.7) for q in bones]),BONE)
    c.put(c.mask(lambda p:p.line([(2150,g-16),(2161,g-13)],5)),(58,47,37))
    # A low survey string with pegged endpoints and paper grid labels.
    gx0,gx1=1740,1860
    c.put(c.mask(lambda p:[p.rect(x-1,g-10,x+1,g) for x in range(gx0,gx1+1,40)]),WOOD)
    c.put(c.mask(lambda p:p.line([(gx0,g-7),(gx0+20,g-5),(gx0+40,g-7),(gx0+60,g-5),(gx0+80,g-7),(gx0+100,g-5),(gx1,g-7)],1.15)),STRING)
    c.put(c.mask(lambda p:[p.rect(x+2,g-12,x+9,g-7) for x in range(gx0,gx1,40)]),CANVAS)


def scattered_bones(c, k):
    g = FLOOR
    # A sabre-tooth skull, partially buried, with a rounded cranium,
    # the zygomatic arch and the distinctive long upper canines.
    sx = 260
    outline = [(sx, g - 7), (sx + 5, g - 25), (sx + 16, g - 34),
               (sx + 30, g - 38), (sx + 49, g - 34), (sx + 56, g - 25),
               (sx + 70, g - 23), (sx + 77, g - 16), (sx + 73, g - 9),
               (sx + 57, g - 8), (sx + 48, g - 3), (sx + 18, g - 3)]
    skull = c.mask(lambda p: p.poly(outline))
    c.put(skull, BONE_DARK)
    c.put(skull * c.mask(lambda p: p.poly([(sx + 3, g - 16), (sx + 10, g - 29), (sx + 30, g - 37), (sx + 48, g - 31), (sx + 54, g - 23), (sx + 73, g - 20), (sx + 70, g - 13), (sx + 50, g - 12), (sx + 40, g - 9), (sx + 18, g - 8)])), BONE)
    c.put(c.mask(lambda p: p.poly([(sx + 34, g - 25), (sx + 45, g - 27), (sx + 52, g - 20), (sx + 48, g - 13), (sx + 39, g - 14)])), (63, 53, 39))
    c.put(c.mask(lambda p: p.poly([(sx + 17, g - 21), (sx + 29, g - 24), (sx + 34, g - 16), (sx + 25, g - 11), (sx + 17, g - 14)])), (97, 82, 60))
    c.put(c.mask(lambda p: p.ellipse(sx + 70, g - 18, 3.2, 2.5)), (76, 64, 46))
    c.put(c.mask(lambda p: p.line([(sx + 16, g - 10), (sx + 34, g - 11), (sx + 48, g - 9), (sx + 59, g - 11)], 3.3)), BONE)
    c.put(c.mask(lambda p: [p.poly([(sx + x, g - 11), (sx + x + 5, g - 11), (sx + x + 2, g - 6)]) for x in (45, 50, 55)]), BONE)
    for x, offset, shade in ((64, 2, BONE_DARK), (59, 0, BONE)):
        points = [(sx + x, g - 14), (sx + x + 1, g - 5), (sx + x + offset, g + 1.6)]
        tapered(c, points, 7, 2.6, shade, under=g + 2)
    c.put(skull * c.mask(lambda p: p.line([(sx + 22, g - 35), (sx + 26, g - 28), (sx + 23, g - 25)], 1.1)), BONE_DARK)
    rng = c.rand("scatter")
    shafts = [[(x, g - 3), (x + rng.uniform(16, 30), g - rng.uniform(2, 8))] for x in (180, 360, 420)]
    c.put(c.mask(lambda p: [p.line(q, 4.2) for q in shafts] + [p.ellipse(px, py, 3.7, 3.1) for q in shafts for px, py in q]), BONE_DARK)
    c.put(c.mask(lambda p: [p.line([(px, py - 1) for px, py in q], 1.5) for q in shafts]), BONE)
    fern(c, 470, g, 50, "tar_fern")
    fern(c, 160, g, 40, "tar_fern2")


PIECES: Dict[str, Piece] = {
    "tar_pits_pools": Piece((500, 440, 1720, 640), pools, body=(500, 496, 1720, 624.5)),
    "tar_pits_bubble": TL.body((-22, -30, 22, 4), TL.loop(tar_bubble, (14, 12, 14)), px=4, frames=16, frame_ms=110),
    # The same bubble half a loop later: props of one kind start together.
    "tar_pits_bubble_late": TL.body((-22, -30, 22, 4), TL.loop(lambda pen, t: tar_bubble(pen, (t + .5) % 1), (14, 12, 14)), px=4, frames=16, frame_ms=110),
    "tar_pits_mammoth": Piece((380, 410, 860, 600), mammoth),
    "tar_pits_dig_camp": Piece((1730, 360, 2380, FLOOR + 4), dig_camp),
    "tar_pits_bones": Piece((120, 500, 520, 600), scattered_bones),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
