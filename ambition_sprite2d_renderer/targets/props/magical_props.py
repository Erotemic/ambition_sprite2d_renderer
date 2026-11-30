"""The rest of the Magical dimension's first rooms (Mary-O's): the gate
garden, the Starless Hollow under it, the dune road out of town.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/magical/make_specs.py`:

- `magical_gate_garden` (ground y 640; the star steps, one-way, at y 512 x
  960..1120 and y 416 x 1180..1308; the hatch's hole x 1376..1440):
  `garden_hill_low`, `garden_hill_high`, a round hill under each step, its
  flat top the step; `garden_hatch`, the hatch's boards over the hole and its
  lid propped open; `garden_star_tree`, a round tree whose fruit are stars;
  `garden_beds`, star flowers by the arrival; `garden_pipe`, Mary-O's
  front door: a pink pipe in the grass, her name on a plate, a mat.
- `magical_starless_hollow` (floor y 576, roof y 64; the shafts x 352..416
  and 2624..2688): where the stars go when nobody is looking, and sleep.
  `hollow_star_heap`, `hollow_star_heap_east`, stars asleep in a heap;
  `hollow_shaft_light_west`, `hollow_shaft_light_east`, the day falling down
  each shaft; `hollow_star_roots`, stars stuck in the roof like roots.
- `magical_stardune_road` (ground y 640; the dunes, one-way, at y 528 x
  1200..1392, y 448 x 1500..1692, y 512 x 2200..2456): `road_dunes`,
  `road_dune_far`, a dune under each; `road_cart`, a star cart left on the
  road, a wheel off, its stars spilled; `road_lamp`, the last star lamp,
  bent, the void's ink climbing it.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .magical_square_props import CREAM, GOLD, GOLD_DARK, INK, LILAC, LILAC_DARK, MINT, MINT_DARK, PINK, PINK_DARK, PINK_LIGHT, WOOD, star

FLOOR = 640
HOLLOW_FLOOR, HOLLOW_ROOF = 576, 64
STEP_LOW = (960, 1120, 512)
STEP_HIGH = (1180, 1308, 416)
HATCH = (1376, 1440)
TREE_X = 1720
SHAFT_WEST, SHAFT_EAST = (352, 416), (2624, 2688)
HEAP_X, HEAP_EAST_X = 1250, 2300
HOLLOW_RIB = ((1016, 512), (1088, 512), (1136, 500), (1192, 476),
              (1248, 452), (1304, 442), (1348, 442))
DUNE_A, DUNE_B, DUNE_C = (1200, 1392, 528), (1500, 1692, 448), (2200, 2456, 512)
CART_X = 520
LAMP_X = 2940
PAL = {"stone": LILAC, "stone_light": CREAM, "dark": INK, "lamp": GOLD}

WOOD_DARK = scale(WOOD, 0.75)
STAR_ASLEEP = (232, 214, 150)
STAR_ASLEEP_DARK = (176, 160, 110)
SAND = (240, 204, 170)
SAND_DARK = (214, 168, 140)
SAND_LIGHT = (252, 230, 204)
VOID = (40, 18, 60)
VOID_GLOSS = (110, 70, 150)


def slope(x_top, x_foot, top, n=14, s_curve=False):
    """The points of a side from a walk's end at `top` down to the ground at
    `x_foot`: a hill's round shoulder (a quarter ellipse), or a dune's S
    (`s_curve`: round over the top, easing out at the foot)."""
    pts = []
    for i in range(n + 1):
        t = i / n
        if s_curve:
            u = t * t * (3 - 2 * t)
            pts.append((x_top + (x_foot - x_top) * t, top + (FLOOR - top) * u))
        else:
            a = t * math.pi / 2
            pts.append((x_top + (x_foot - x_top) * math.sin(a), top + (FLOOR - top) * (1 - math.cos(a))))
    return pts


def mound(x0, x1, top, flare, s_curve=False):
    """A flat-topped mound: its top `x0..x1` at `top`, its feet `flare` out."""
    return [*slope(x0, x0 - flare, top, s_curve=s_curve)[::-1], *slope(x1, x1 + flare, top, s_curve=s_curve)]


def hill(c, x0, x1, top, body, cap, dots):
    """A soft, grassy hill with its original flat walking surface."""
    flare = min(60, (FLOOR - top) * 0.4)
    outline = mound(x0, x1, top, flare)
    land = c.mask(lambda p: p.poly(outline))
    h = FLOOR - top
    edge = mix(body, dots, 0.74)
    # One consistent side-view contour, no extruded side strip.
    c.put(land, body)
    c.put(land * c.mask(lambda p: p.line(outline, 5.0)), edge)
    # A darker band of earth where the hill meets the ground.
    c.put(land * c.mask(box(x0-flare, FLOOR-11, x1+flare, FLOOR)), mix(body, dots, 0.40))
    # The grassy lip conforms to the actual shoulders. Its flat upper edge
    # remains at the authored platform, with a softly scalloped lower edge.
    grass = c.mask(lambda p: (p.rect(x0-flare, top, x1+flare, top+17),
                              [p.ellipse(x, top+17, 10, 6+(i%3)*2) for i,x in enumerate(range(int(x0-flare), int(x1+flare)+1, 14))]))
    c.put(land * grass, MINT_DARK)
    soft_grass = c.mask(lambda p: (p.rect(x0-flare, top, x1+flare, top+13),
                                   [p.ellipse(x, top+13, 10, 6+(i%3)*2) for i,x in enumerate(range(int(x0-flare), int(x1+flare)+1, 14))]))
    c.put(land * soft_grass, cap)
    c.put(c.mask(box(x0, top-2, x1, top+2)), mix(cap, CREAM, 0.55))
    # Clusters of short grass marks and a few light clover leaves, rather
    # than a row of identical dots. Keep these inside the grass band.
    blades = [(x0+12+i*27, top+8+(i%2)*3) for i in range(max(1,int((x1-x0-18)/27)))]
    c.put(land * c.mask(lambda p: [p.line([(x-3,y-2),(x,y+3),(x+4,y-3)], 1.5) for x,y in blades]), MINT_DARK, 0.9)
    # Small rounded stones and little carved star/flower-like flecks. Batch
    # the masks to keep large hill renders economical.
    marks = []
    for row in range(1 if h < 160 else 3):
        for j in range(3):
            x = x0 + (x1-x0)*(j+0.5)/3 + (row%2)*12-6
            y = top + 49 + row*52 + (j%2)*17
            if y < FLOOR-23:
                marks.append((x,y, 5+(j+row)%3))
    c.put(land * c.mask(lambda p: [p.ellipse(x,y,r,r*0.65) for x,y,r in marks]), mix(body, dots, 0.68))
    c.put(land * c.mask(lambda p: [p.ellipse(x-1,y-1,r*0.55,r*0.28) for x,y,r in marks]), mix(body, CREAM, 0.42))
    flowers = [(x0+21, FLOOR-24), (x1-26, FLOOR-35)]
    if h > 160:
        flowers += [(x0+30,top+103),(x1-27,top+142)]
    c.put(land * c.mask(lambda p: [p.ellipse(x+dx,y+dy,3.4) for x,y in flowers for dx,dy in ((0,-4),(-4,0),(4,0),(0,4))]), mix(body, CREAM, 0.50))
    c.put(land * c.mask(lambda p: [p.ellipse(x,y,2.4) for x,y in flowers]), dots, 0.8)


def flower(c, x, y, colour, r=7):
    c.put(c.mask(lambda p: p.line([(x, y), (x, FLOOR)], 2)), MINT_DARK)
    star(c, x, y, r, colour, 0.5)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.3)), CREAM)


def hill_low(c, k):
    x0, x1, top = STEP_LOW
    hill(c, x0, x1, top, PINK, MINT, PINK_DARK)


def hill_high(c, k):
    x0, x1, top = STEP_HIGH
    hill(c, x0, x1, top, LILAC, MINT, LILAC_DARK)
    flower(c, x1 + 40, FLOOR - 12, GOLD)


def moon_step(c, _kit):
    """Draw a floating stone. Put its walking surface at y 4."""
    stone = c.mask(lambda p: p.poly([
        (2, 4), (82, 4), (78, 15), (67, 23), (55, 27), (35, 28),
        (20, 24), (8, 15),
    ]))
    c.put(stone, LILAC_DARK)
    c.put(stone * c.mask(lambda p: p.poly([
        (4, 4), (79, 4), (65, 14), (41, 18), (20, 14),
    ])), LILAC)
    c.put(c.mask(box(2, 4, 82, 7)), CREAM)
    star(c, 42, 16, 6.5, GOLD, 0.2)
    c.put(c.mask(lambda p: [p.ellipse(x, 14, 1.8) for x in (27, 57)]), MINT)


def hatch(c, k):
    x0, x1 = HATCH
    f = FLOOR
    # The original one-way walking surface is still exactly at f. The
    # horizontal slats, stone jambs and propped lid read as one assembly.
    c.put(c.mask(box(x0-4, f, x1+4, f+10)), WOOD_DARK)
    c.put(c.mask(box(x0-2, f+1, x1+2, f+7)), WOOD)
    c.put(c.mask(lambda p: [p.rect(x, f+1, x+1.4, f+9) for x in range(x0+10,x1,12)]), WOOD_DARK)
    c.put(c.mask(box(x0-3,f,x1+3,f+1.5)), mix(WOOD, CREAM, 0.6))
    c.put(c.mask(lambda p: [p.ellipse(x,f+5,1.1) for x in (x0+3,x1-3)]), INK)
    # Carved masonry curb, visible hinge and iron fittings.
    for a,b in ((x0-22,x0-2),(x1+2,x1+22)):
        c.put(c.mask(lambda p: p.poly([(a,f),(a,f-11),(a+3,f-15),(b-3,f-15),(b,f-11),(b,f)])), LILAC_DARK)
        c.put(c.mask(box(a+2,f-11,b-2,f-2)), CREAM)
        c.put(c.mask(box(a+4,f-13,b-4,f-11)), (255,255,244))
        c.put(c.mask(lambda p: p.line([(a+5,f-5),(b-5,f-5)],1.4)), mix(CREAM,LILAC_DARK,0.5))
    # Flat face of the raised lid, seen in the plane of the room.
    lid = [(x0-23,f-14),(x0-3,f-23),(x0-41,f-88),(x0-62,f-77)]
    c.put(c.mask(lambda p: p.poly(lid)), INK)
    c.put(c.mask(lambda p: p.poly([(x0-23,f-18),(x0-7,f-24),(x0-42,f-84),(x0-58,f-76)])), WOOD)
    c.put(c.mask(lambda p: p.line([(x0-50,f-79),(x0-15,f-23)],1.5)), mix(WOOD, CREAM, 0.50))
    c.put(c.mask(lambda p: p.line([(x0-44,f-81),(x0-9,f-25)],1.2)), WOOD_DARK)
    # End bands, rivets, and a star-shaped brass escutcheon.
    bands = [[(x0-58,f-75),(x0-41,f-83)],[(x0-25,f-23),(x0-9,f-31)]]
    c.put(c.mask(lambda p: [p.line(b,4.4) for b in bands]), GOLD_DARK)
    c.put(c.mask(lambda p: [p.line(b,2.0) for b in bands]), GOLD)
    c.put(c.mask(lambda p: [p.ellipse(x,y,1.3) for x,y in ((x0-54,f-77),(x0-43,f-82),(x0-23,f-24),(x0-12,f-30))]), INK)
    star(c,x0-33,f-52,10,GOLD_DARK)
    star(c,x0-33,f-52,7.5,GOLD)
    c.put(c.mask(lambda p: p.ring(x0-42,f-68,3.5,1.8)), INK)
    c.put(c.mask(lambda p: (p.rect(x0-20,f-19,x0-8,f-14),p.ellipse(x0-14,f-17,5,3.4))), GOLD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x0-14,f-18,3,1.5)), GOLD)


def star_tree(c, k):
    x, f = TREE_X, FLOOR
    def xy(u,v):
        return x+u, f+v

    def poly(p, pts):
        p.poly([xy(u,v) for u,v in pts])

    def line(p, pts, width):
        p.line([xy(u,v) for u,v in pts],width)

    # Pink bark and visible branches, with flared roots instead of a thin
    # straight triangle. The trunk remains centred on the old floor anchor.
    bark_edge = mix(PINK_DARK, INK, 0.43)
    trunk = [(-42,0),(-24,-14),(-17,-56),(-15,-116),(-22,-167),(-49,-201),(-87,-228),(-76,-240),(-31,-215),(-7,-181),(7,-215),(29,-253),(43,-244),(25,-197),(20,-168),(53,-195),(89,-214),(98,-202),(55,-176),(22,-138),(17,-70),(22,-22),(42,0)]
    c.put(c.mask(lambda p: poly(p,trunk)), bark_edge)
    inside = [(-31,0),(-18,-14),(-11,-60),(-9,-115),(-16,-168),(-44,-206),(-78,-229),(-75,-233),(-28,-209),(-6,-171),(12,-216),(32,-244),(36,-242),(20,-197),(13,-160),(55,-190),(89,-209),(91,-204),(51,-179),(16,-140),(10,-70),(16,-20),(31,0)]
    c.put(c.mask(lambda p: poly(p,inside)), PINK_DARK)
    c.put(c.mask(lambda p: line(p,[(-14,-5),(-5,-35),(-4,-96),(-8,-139),(-19,-169)],5.5)), PINK)
    c.put(c.mask(lambda p: [line(p,pts,w) for pts,w in [([(8,-29),(3,-59),(7,-84)],2.5),([(-9,-112),(-3,-125),(-6,-143)],2.5),([(16,-158),(32,-180),(45,-188)],3),([(-24,-193),(-39,-208),(-57,-219)],3)]]), bark_edge,0.8)
    c.put(c.mask(lambda p: p.ellipse(*xy(-3,-77),6,10)), bark_edge)
    c.put(c.mask(lambda p: p.ellipse(*xy(-4,-78),2.5,5)), PINK)
    # A single connected, irregular crown. Offset leaf lobes overlap to
    # form organic foliage rather than a group of separate circular discs.
    lobes = [(0,-269,75,72),(-111,-250,57,62),(-83,-302,61,60),(-34,-337,60,53),(31,-337,69,57),(85,-300,60,61),(119,-246,49,60),(67,-214,66,58),(7,-212,64,55),(-59,-217,64,54)]
    canopy = c.mask(lambda p: [p.ellipse(*xy(u,v),rx,ry) for u,v,rx,ry in lobes])
    c.put(canopy, MINT_DARK)
    c.put(c.mask(lambda p: [p.ellipse(*xy(u,v-2),rx-4.5,ry-4.5) for u,v,rx,ry in lobes]), MINT)
    # Scalloped leaf clusters, in a subtle second foliage colour. Each is
    # drawn from a tapered leaf contour rather than a circular shine spot.
    light = mix(MINT, CREAM, 0.40)
    shade = mix(MINT,MINT_DARK,0.55)
    def leaf(p,u,v,angle,length,width):
        a=math.radians(angle)
        def local(t,b):
            return (u+t*math.cos(a)-b*math.sin(a),v+t*math.sin(a)+b*math.cos(a))
        pts=[local(-length/2,0),local(-length*.23,-width*.48),local(length*.14,-width*.52),local(length/2,0),local(length*.18,width*.47),local(-length*.2,width*.48)]
        poly(p,pts)
    clusters=[(-120,-275),(-80,-324),(-29,-354),(43,-357),(91,-310),(133,-255),(-87,-220),(-28,-237),(26,-279),(81,-227)]
    light_leaves=[(u+du,v+dv,a,l,w) for u,v in clusters for du,dv,a,l,w in ((-8,-2,-55,28,12),(6,-7,-15,26,11),(7,8,45,21,10))]
    c.put(canopy*c.mask(lambda p: [leaf(p,*args) for args in light_leaves]), light,0.85)
    shadow_leaves=[(-124,-231,25,24,10),(-45,-279,-60,28,12),(8,-321,45,24,11),(104,-268,-35,26,12),(38,-191,25,23,10),(-47,-183,48,26,11)]
    c.put(canopy*c.mask(lambda p: [leaf(p,*args) for args in shadow_leaves]),shade)
    # The stars are fruit, hanging from little stems, with a thick golden
    # contour and an inset highlight. A fallen fruit still rests by the foot.
    fruits = [(-126,-260,15),(-67,-310,14),(-9,-336,16),(61,-316,15),(120,-245,14),(-53,-230,15),(23,-248,18),(75,-195,14),(-5,-181,13)]
    c.put(canopy*c.mask(lambda p: [line(p,[(u+2,v-r-11),(u-1,v-r-4),(u,v-r+2)],2.8) for u,v,r in fruits]),MINT_DARK)
    for u,v,r in fruits + [(69,-13,12)]:
        star(c,x+u,f+v,r,GOLD_DARK,0.53)
        star(c,x+u,f+v-0.6,r*0.79,GOLD,0.53)
        c.put(c.mask(lambda p: p.ellipse(*xy(u-2.3,v-3.4),r*0.17,r*0.10)),CREAM)


def beds(c, k):
    c.put(c.mask(box(64, FLOOR - 8, 300, FLOOR)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x, FLOOR - 26, x + 5, FLOOR) for x in range(64, 300, 26)]), CREAM)
    c.put(c.mask(box(60, FLOOR - 22, 304, FLOOR - 18)), CREAM)
    for i, x in enumerate(range(80, 290, 22)):
        flower(c, x, FLOOR - 34 - (i * 7) % 14, (GOLD, PINK_LIGHT, LILAC)[i % 3])


def asleep(c, x, y, r, tilt=0.0, light=0.25):
    """A star asleep: dim, its eyes shut, a faint glow left in it."""
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 1.5), blur=r * 0.45), GOLD, light)
    pts = []
    for i in range(10):
        a = -math.pi / 2 + tilt + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.5
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    c.put(c.mask(lambda p: p.poly(pts)), STAR_ASLEEP)
    c.put(c.mask(lambda p: p.ellipse(x + r * 0.15, y + r * 0.2, r * 0.42)), STAR_ASLEEP_DARK, 0.35)
    # Shut eyes: two little arcs, and a smile.
    for ex in (-0.22, 0.22):
        c.put(c.mask(lambda p: p.line([(x + (ex - 0.1) * r, y - 0.02 * r), (x + ex * r, y + 0.06 * r), (x + (ex + 0.1) * r, y - 0.02 * r)], max(1.0, r * 0.05))), INK)
    c.put(c.mask(lambda p: p.line([(x - 0.08 * r, y + 0.22 * r), (x, y + 0.27 * r), (x + 0.08 * r, y + 0.22 * r)], max(0.8, r * 0.04))), INK, 0.7)


def zzz(c, x, y, s):
    for i, (dx, dy, k) in enumerate(((0, 0, 1.0), (10, -14, 0.8), (18, -26, 0.6))):
        w = s * k
        c.put(c.mask(lambda p: p.line([(x + dx, y + dy), (x + dx + w, y + dy), (x + dx, y + dy + w), (x + dx + w, y + dy + w)], 1.4)), CREAM, 0.7 - i * 0.15)


def heap(c, cx, n_back, seed):
    f = HOLLOW_FLOOR
    for i in range(n_back):
        dx = ((i * 41 + seed) % 180) - 90
        r = 20 + (i * 7 + seed) % 10
        asleep(c, cx + dx, f - r * 0.7 - (14 if abs(dx) < 50 else 0), r, tilt=((i * 13) % 7 - 3) * 0.12, light=0.08)
    asleep(c, cx - 10, f - 54, 38, tilt=0.15, light=0.16)
    zzz(c, cx + 26, f - 110, 11)


def star_heap(c, k):
    heap(c, HEAP_X, 7, 3)


def star_heap_east(c, k):
    heap(c, HEAP_EAST_X, 5, 11)


def hollow_rib(c, _kit):
    """Draw the stone ramp above the sleeping stars."""
    floor = HOLLOW_FLOOR
    foot = [(1026, 518), (1052, 518), (1049, 541), (1058, floor),
            (1018, floor), (1030, 549)]
    support = [(1324, 447), (1348, 442), (1345, 489), (1338, 523),
               (1345, 552), (1358, floor), (1321, floor), (1329, 551),
               (1324, 526), (1313, 497)]
    c.put(c.mask(lambda p: (p.poly(foot), p.poly(support))), scale(VOID_GLOSS, 0.65))
    underside = [(x, min(floor, y + 12 + i % 3 * 4)) for i, (x, y) in enumerate(HOLLOW_RIB)]
    c.put(c.mask(lambda p: p.poly([*HOLLOW_RIB, *reversed(underside)])), VOID_GLOSS)
    c.put(c.mask(lambda p: p.line(HOLLOW_RIB, 2.8)), LILAC)
    c.put(c.mask(lambda p: [
        p.line([(x, y + 5), (x + 6, y + 14)], 1.3) for x, y in HOLLOW_RIB[2:-1]
    ]), scale(VOID_GLOSS, 0.72))


def shaft_light(c, x0, x1):
    top, f = HOLLOW_ROOF, HOLLOW_FLOOR
    cx = (x0 + x1) / 2
    # The day comes down the shaft and spreads a little as it falls.
    c.put(c.mask(lambda p: p.poly([(x0, 0), (x1, 0), (x1 + 40, f), (x0 - 40, f)]), blur=18), PINK_LIGHT, 0.16)
    c.put(c.mask(lambda p: p.poly([(x0 + 14, 0), (x1 - 14, 0), (x1 + 10, f), (x0 - 10, f)]), blur=10), CREAM, 0.12)
    c.put(c.mask(lambda p: p.ellipse(cx, f, 90, 10), blur=6), CREAM, 0.3)
    # The shaft's stone lip, where the roof breaks.
    for a, b in ((x0 - 18, x0), (x1, x1 + 18)):
        c.put(c.mask(box(a, top - 8, b, top + 6)), LILAC_DARK)
        c.put(c.mask(box(a, top - 8, b, top - 4)), LILAC)


def shaft_light_west(c, k):
    shaft_light(c, *SHAFT_WEST)


def shaft_light_east(c, k):
    shaft_light(c, *SHAFT_EAST)


ROOTS = (700, 2420)


def star_roots(c, k):
    top = HOLLOW_ROOF
    x0, x1 = ROOTS
    for i, x in enumerate(range(x0 + 20, x1 - 20, 97)):
        ln = 30 + (i * 37) % 60
        c.put(c.mask(lambda p: p.line([(x, top), (x + (i % 3 - 1) * 8, top + ln)], 2.2)), LILAC_DARK)
        if i % 2 == 0:
            asleep(c, x + (i % 3 - 1) * 8, top + ln + 10, 9 + i % 4, tilt=0.3 * (i % 3 - 1), light=0.15)
        else:
            c.put(c.mask(lambda p: p.ellipse(x + (i % 3 - 1) * 8, top + ln, 3)), GOLD_DARK, 0.6)


def dune(c, x0, x1, top):
    """A soft dune under a walk (`x0..x1` at `top`): a round rise, its lee
    in shade, ripples of wind."""
    w = x1 - x0
    flare = 110
    c.put(c.mask(lambda p: p.poly(mound(x0, x1, top, flare, True))), SAND)
    c.put(c.mask(lambda p: p.poly([*slope(x1, x1 + flare, top, s_curve=True), *slope(x1 - 30, x1 + flare - 60, top + 10, s_curve=True)[::-1]])), SAND_DARK)
    c.put(c.mask(box(x0, top, x1, top + 3)), SAND_LIGHT)
    for j in range(3):
        y = top + 30 + j * 24
        if y > FLOOR - 10:
            break
        c.put(c.mask(lambda p: p.line([(x0 - 10 - j * 14, y), (x0 + w * 0.4, y - 5), (x1 - 20 + j * 4, y + 2)], 1.4)), SAND_DARK, 0.5)
    star(c, x0 + w * 0.7, top + 40, 4, GOLD_DARK)


def dunes(c, k):
    dune(c, *DUNE_A)
    dune(c, *DUNE_B)


def spring_crates(c, _kit):
    """Draw the cargo step below the star spring."""
    bottom = FLOOR
    c.put(c.mask(box(784, 576, 872, bottom)), WOOD_DARK)
    for x0, x1 in ((784, 831), (832, 872)):
        c.put(c.mask(box(x0 + 2, 580, x1 - 2, bottom - 4)), WOOD)
        c.put(c.mask(lambda p: [
            p.line([(x0 + 4, y), (x1 - 4, y)], 1.2) for y in (589, 604, 620)
        ]), WOOD_DARK)
        c.put(c.mask(lambda p: p.line([(x0 + 5, 586), (x1 - 6, bottom - 7)], 5)), SAND_DARK)
    c.put(c.mask(box(784, 576, 872, 579)), SAND_LIGHT)
    star(c, 851, 604, 9, GOLD)


def dune_far(c, k):
    dune(c, *DUNE_C)


def cart(c, k):
    x, f = CART_X, FLOOR
    # The bed, tipped: its east wheel off and lying by it.
    bed = [(x - 70, f - 52), (x + 64, f - 30), (x + 60, f - 6), (x - 74, f - 28)]
    c.put(c.mask(lambda p: p.poly(bed)), PINK)
    c.put(c.mask(lambda p: p.poly([(x - 74, f - 28), (x + 60, f - 6), (x + 60, f - 12), (x - 72, f - 34)])), PINK_DARK)
    c.put(c.mask(lambda p: p.line([(x - 70, f - 52), (x + 64, f - 30)], 3)), CREAM)
    # The shafts it was pulled by, down in the sand.
    c.put(c.mask(lambda p: p.line([(x - 72, f - 40), (x - 130, f - 4)], 3)), WOOD)
    # Its west wheel, still on.
    c.put(c.mask(lambda p: p.ring(x - 40, f - 22, 20, 4)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.line([(x - 40 + 18 * math.cos(a), f - 22 + 18 * math.sin(a)), (x - 40, f - 22)], 2) for a in (0.3, 1.35, 2.4, 3.45, 4.5, 5.55)]), WOOD)
    c.put(c.mask(lambda p: p.ellipse(x - 40, f - 22, 4)), GOLD)
    # The other, off and flat on the road.
    c.put(c.mask(lambda p: p.ellipse(x + 104, f - 4, 22, 5)), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x + 104, f - 6, 16, 3)), WOOD)
    # The load, spilled: stars, asleep where they rolled.
    for dx, dy, r in ((-20, -66, 12), (10, -58, 10), (36, -46, 9), (82, -10, 9), (130, -10, 8)):
        asleep(c, x + dx, f + dy, r, tilt=dx * 0.01, light=0.12)


def lamp(c, k):
    x, f = LAMP_X, FLOOR
    # The post, bent toward the castle; its star cold.
    post = [(x - 4, f), (x + 4, f), (x + 6, f - 90), (x + 30, f - 150), (x + 24, f - 154), (x - 2, f - 94)]
    c.put(c.mask(lambda p: p.poly(post)), LILAC_DARK)
    c.put(c.mask(box(x - 12, f - 8, x + 12, f)), LILAC_DARK)
    star(c, x + 34, f - 164, 11, STAR_ASLEEP_DARK, 0.5)
    # The void's ink, climbing it from the ground, glossy.
    goo = [(x - 26, f), (x + 26, f), (x + 14, f - 10), (x + 8, f - 40), (x + 10, f - 62), (x + 2, f - 58), (x - 2, f - 30), (x - 12, f - 12)]
    c.put(c.mask(lambda p: p.poly(goo)), VOID)
    c.put(c.mask(lambda p: [p.ellipse(x + 9, f - 64, 4, 6), p.ellipse(x - 20, f - 3, 9, 4)]), VOID)
    c.put(c.mask(lambda p: p.line([(x + 4, f - 50), (x + 6, f - 24)], 1.4)), VOID_GLOSS, 0.8)
    # A little of it drips from the arm; the castle is that way.
    c.put(c.mask(lambda p: [p.ellipse(x + 22, f - 140, 3, 5), p.ellipse(x + 22, f - 118, 2, 3)]), VOID)


PIPE_X = 1960


def pipe(c, k):
    x, f = PIPE_X, FLOOR
    # The pipe: a body, a lip, highlights, as the old games had them, in pink.
    c.put(c.mask(box(x - 30, f - 70, x + 30, f)), PINK)
    c.put(c.mask(box(x - 38, f - 96, x + 38, f - 70)), PINK)
    c.put(c.mask(box(x + 16, f - 70, x + 30, f)), PINK_DARK)
    c.put(c.mask(box(x + 22, f - 96, x + 38, f - 70)), PINK_DARK)
    c.put(c.mask(box(x - 24, f - 66, x - 16, f - 4)), PINK_LIGHT)
    c.put(c.mask(box(x - 32, f - 92, x - 24, f - 74)), PINK_LIGHT)
    c.put(c.mask(box(x - 38, f - 72, x + 38, f - 69)), PINK_DARK)
    # Her name on a plate, and a mat.
    c.put(c.mask(box(x - 22, f - 50, x + 22, f - 36)), CREAM)
    c.put(c.mask(lambda p: [p.rect(x - 16 + i * 8, f - 45, x - 12 + i * 8, f - 41) for i in range(5)]), INK, 0.7)
    c.put(c.mask(lambda p: p.ellipse(x + 50, f - 2, 18, 3)), LILAC)
    star(c, x, f - 82, 6, GOLD)


PIECES: Dict[str, Piece] = {
    "garden_hill_low": Piece((STEP_LOW[0] - 80, STEP_LOW[2] - 4, STEP_LOW[1] + 80, FLOOR), hill_low),
    "garden_moon_step": Piece((0, 0, 84, 32), moon_step),
    "garden_hill_high": Piece((STEP_HIGH[0] - 80, STEP_HIGH[2] - 4, STEP_HIGH[1] + 80, FLOOR), hill_high),
    "garden_hatch": Piece((HATCH[0] - 64, FLOOR - 92, HATCH[1] + 28, FLOOR + 12), hatch),
    "garden_star_tree": Piece((TREE_X - 190, FLOOR - 400, TREE_X + 190, FLOOR), star_tree),
    "garden_pipe": Piece((PIPE_X - 44, FLOOR - 100, PIPE_X + 72, FLOOR), pipe),
    "garden_beds": Piece((56, FLOOR - 60, 310, FLOOR), beds),
    "hollow_star_heap": Piece((HEAP_X - 150, HOLLOW_FLOOR - 140, HEAP_X + 150, HOLLOW_FLOOR), star_heap),
    "hollow_star_rib": Piece((1016, 434, 1366, HOLLOW_FLOOR), hollow_rib),
    "hollow_star_heap_east": Piece((HEAP_EAST_X - 150, HOLLOW_FLOOR - 140, HEAP_EAST_X + 150, HOLLOW_FLOOR), star_heap_east),
    "hollow_shaft_light_west": Piece((SHAFT_WEST[0] - 100, 0, SHAFT_WEST[1] + 100, HOLLOW_FLOOR + 12), shaft_light_west),
    "hollow_shaft_light_east": Piece((SHAFT_EAST[0] - 100, 0, SHAFT_EAST[1] + 100, HOLLOW_FLOOR + 12), shaft_light_east),
    "hollow_star_roots": Piece((ROOTS[0], HOLLOW_ROOF, ROOTS[1], HOLLOW_ROOF + 120), star_roots),
    "road_dunes": Piece((DUNE_A[0] - 120, DUNE_B[2] - 4, DUNE_B[1] + 120, FLOOR), dunes),
    "road_spring_crates": Piece((780, 572, 876, FLOOR), spring_crates),
    "road_dune_far": Piece((DUNE_C[0] - 120, DUNE_C[2] - 4, DUNE_C[1] + 120, FLOOR), dune_far),
    "road_cart": Piece((CART_X - 140, FLOOR - 90, CART_X + 140, FLOOR), cart),
    "road_lamp": Piece((LAMP_X - 40, FLOOR - 190, LAMP_X + 60, FLOOR), lamp),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
