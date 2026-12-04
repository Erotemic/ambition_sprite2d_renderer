"""Scenery of the primeval trail (the jungle dimension, `dinosaur.ldtk`).

Drawn in each room's coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/primeval/make_specs.py`.

- `primeval_tyrant_hall_room`: the T-rex's hall (`primeval_tyrant_hall`,
  1792 x 704, floor y 672): a sunken temple the jungle took back. Mossy
  cracked walls, light through holes in the roof, two great carved tyrant
  heads in the walls, his throne with a crown on a cushion (much too small
  for him), braziers, bones, vines; the ledges (y 464) and steps (y 560) by
  each wall as fallen blocks.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

PAL = {
    "stone": (120, 128, 104), "stone_light": (190, 196, 160), "trim": (200, 196, 160), "dark": (30, 36, 30),
    "glass_top": (150, 200, 180), "glass_low": (60, 90, 80), "lamp": (255, 190, 110), "wood": (100, 70, 44),
    "leaf": (64, 120, 56), "iron": (40, 40, 40), "brass": (210, 160, 70), "glaze": (210, 170, 80),
}
TEMPLE = (112, 118, 96)
TEMPLE_DARK = (64, 70, 56)
TEMPLE_LIGHT = (176, 180, 144)
MOSS = (88, 130, 60)
LEAF = (60, 112, 50)
LEAF_LIGHT = (120, 170, 80)
BONE = (230, 222, 196)
GOLD = (236, 196, 84)
VELVET = (150, 40, 50)
FIRE = (255, 160, 60)
SUN = (255, 236, 170)

HALL_W, HALL_H, HALL_FLOOR = 1792, 704, 672
LEDGES = ((16, 208, 464), (1584, 1776, 464))
STEPS = ((240, 368, 560), (1424, 1552, 560))


def blocks(c, m, colour, course=26.0, length=44.0, tag="blocks"):
    """Big temple blocks where `m` is: each its own tone, cracked, mossy."""
    row = np.floor(c.y / course)
    u = c.x / length + (row % 2) * 0.5
    col = np.floor(u)
    h = (np.sin(row * 12.9898 + col * 78.233) * 43758.5453) % 1.0
    c.put(m, colour)
    c.tone(m * (h - 0.5), 0.22)
    fy, fx = c.y / course - row, u - col
    joint = ((fy < 0.06) | (fx < 0.03)).astype(np.float32)
    c.put(m * joint, scale(colour, 0.6), 0.8)
    # A few cracks: where the noise crosses its middle, and only in some blocks.
    cracks = np.clip(1 - np.abs(c.noise((tag, "cracks"), 10, 6, 2) - 0.5) * 90, 0, 1) * (h > 0.6)
    c.put(m * cracks, scale(colour, 0.55), 0.5)
    moss = np.clip((c.noise((tag, "moss"), 10, 6, 3) - 0.55) * 4, 0, 1)
    c.put(m * moss, MOSS, 0.75)


def vine(c, x, top, length, tag, sway=6.0):
    rng = c.rand("vine", tag)
    pts = [(x + sway * math.sin(t / 30.0 + rng.random()), top + t) for t in np.arange(0, length, 4)]
    c.put(c.mask(lambda p: p.line(pts, 1.6)), (70, 90, 50))
    leaves = c.mask(lambda p: [p.ellipse(px + rng.uniform(-5, 5), py, rng.uniform(2.5, 5), rng.uniform(1.6, 3)) for px, py in pts[::2]])
    c.put(leaves, LEAF)
    c.tone(leaves * (c.noise(("vl", tag), 20, 60, 1) - 0.5), 0.4)
    c.put(c.mask(lambda p: [p.ellipse(px + 3, py, 1.6) for px, py in pts[5::9]]), (230, 90, 120))


def fern(c, x, ground, size, tag, frond=None):
    """Pinnate fronds: curved rachises, tapered leaflets and attached tips."""
    rng = c.rand("fern", tag)
    stems, dark, light, veins = [], [], [], []
    for i in range(7):
        a = math.radians(-157 + i * 22 + rng.uniform(-4, 4))
        length = size * rng.uniform(.76, .98)
        if frond is not None and i != frond:
            continue
        dx, dy = length * math.cos(a), length * math.sin(a) * .78
        pts = [(x + dx * t**1.16, ground + dy * t - size * .19 * math.sin(math.pi * t))
               for t in np.linspace(0, 1, 25)]
        stems.append(pts)
        for j in range(4, 24, 2):
            t = j / 24
            px, py = pts[j]
            vx, vy = pts[j + 1][0] - pts[j - 1][0], pts[j + 1][1] - pts[j - 1][1]
            norm = math.hypot(vx, vy) or 1
            tx, ty = vx / norm, vy / norm
            nx, ny = -ty, tx
            reach = size * .115 * math.sin(math.pi * t)**.65 + size * .012
            for side in (-1, 1):
                tip = (px + nx * side * reach + tx * reach * .5, py + ny * side * reach + ty * reach * .5)
                leaf = [(px - tx * reach * .12, py - ty * reach * .12),
                        (px + nx * side * reach * .6 - tx * reach * .2, py + ny * side * reach * .6 - ty * reach * .2),
                        tip,
                        (px + nx * side * reach * .5 + tx * reach * .5, py + ny * side * reach * .5 + ty * reach * .5),
                        (px + tx * reach * .35, py + ty * reach * .35)]
                (light if (side < 0) == (i % 2 == 0) else dark).append(leaf)
                veins.append([(px, py), tip])
    c.put(c.mask(lambda p: [p.line(st, max(.9, size * .022)) for st in stems]), (54, 79, 37))
    c.put(c.mask(lambda p: [p.poly(leaf) for leaf in dark]), (53, 112, 52))
    c.put(c.mask(lambda p: [p.poly(leaf) for leaf in light]), (100, 153, 62))
    c.put(c.mask(lambda p: [p.line(st, max(.5, size * .010)) for st in stems]), (147, 177, 85))
    c.put(c.mask(lambda p: [p.line(v, max(.32, size * .005)) for v in veins]), (164, 185, 96), .32)


def tyrant_head(c, cx, cy, s, facing, tag):
    """A side-profile tyrannosaur relief carved into dressed temple stone."""
    def xy(points):
        return [(cx + x*s*facing, cy + y*s) for x,y in points]
    def poly(points):
        return c.mask(lambda p: p.poly(xy(points)))
    def line(points, width):
        return c.mask(lambda p: p.line(xy(points), width*s))
    # The relief has an attached occiput, heavy brow, deep cheek and long snout.
    outline = [(-88, -2),(-78,-37),(-48,-55),(-6,-56),(14,-44),(49,-45),
               (86,-32),(107,-18),(119,2),(111,14),(88,19),(20,17),
               (-10,31),(-39,37),(-57,29),(-80,19)]
    jaw = [(-65,15),(-40,22),(-10,31),(40,31),(78,25),(111,18),
           (104,41),(76,51),(14,57),(-31,58),(-59,46),(-72,32)]
    # A restrained dark chiseled recess, not a floating detached head.
    c.put(poly([(-93,-8),(-82,-42),(-50,-62),(-4,-63),(17,-50),(53,-51),
                (91,-38),(121,-15),(126,9),(113,31),(110,48),(80,57),
                (10,64),(-37,64),(-68,52),(-86,31)]), (42,48,39))
    c.put(poly(jaw), (145,149,113))
    c.put(poly([(-66,26),(-38,37),(7,47),(73,42),(101,32),(97,45),
                (72,51),(14,57),(-31,58),(-59,46)]), (94,104,79))
    c.put(poly([(-62,16),(-13,15),(55,12),(117,9),(108,29),(78,33),(20,37),(-29,37),(-55,30)]), (27,29,24))
    # Teeth follow the actual gum line, with varied lengths and curvature.
    teeth = []
    for i,x in enumerate(range(-23,106,14)):
        y=15 + (2 if x>68 else 0); length=12+(i%3)*2-(4 if x>82 else 0)
        teeth.append([(x-5,y),(x+5,y),(x+3,y+length*.65),(x-1,y+length)])
    for i,x in enumerate(range(-28,97,14)):
        y=35-(max(0,x-22)*.085); length=8+(i%3)*2
        teeth.append([(x-4,y),(x+5,y),(x+1,y-length),(x-2,y-length*.6)])
    c.put(c.mask(lambda p: [p.poly(xy(t)) for t in teeth]), (224,218,181))
    c.put(poly(outline), (163,169,130))
    c.put(poly([(-78,-37),(-48,-55),(-6,-56),(14,-44),(49,-45),(86,-32),
                (107,-18),(90,-20),(50,-31),(10,-30),(-13,-42),(-46,-42),(-68,-24)]), (199,199,155))
    c.put(poly([(-78,-22),(-64,-4),(-39,7),(-9,5),(18,-3),(41,4),(89,3),
                (116,1),(111,14),(88,19),(20,17),(-10,31),(-39,37),(-57,29),(-80,19),(-88,-2)]), (117,126,91))
    c.put(poly([(-72,-22),(-55,-31),(-26,-21),(-23,-8),(-44,7),(-67,-5)]), (129,138,104))
    c.put(poly([(4,-27),(17,-35),(43,-34),(57,-22),(42,-12),(17,-12),(3,-17)]), (70,80,58))
    c.put(poly([(10,-23),(26,-28),(42,-22),(32,-15),(19,-15)]), (35,40,31))
    c.put(c.mask(lambda p: p.ellipse(cx+27*s*facing,cy-22*s,5*s,4*s)), (205,158,65))
    c.put(c.mask(lambda p: p.ellipse(cx+28*s*facing,cy-22*s,1.6*s,3.4*s)), (38,31,22))
    c.put(line([(0,-30),(17,-39),(43,-39),(60,-28)],4), (202,202,155))
    c.put(c.mask(lambda p: p.ellipse(cx+101*s*facing,cy-6*s,5*s,3*s)), (72,80,58))
    c.put(line([(-66,-13),(-51,-2),(-31,1)],2.5), (87,98,72))
    c.put(line([(53,-20),(75,-18),(90,-11)],2.1), (134,144,105))
    # Fine chisel marks and chipped joints within the carved faces.
    marks = [[(-57,-48),(-47,-37),(-52,-28)], [(-17,-49),(-10,-37)],
             [(69,-34),(65,-26),(72,-22)], [(-55,43),(-44,40),(-35,48)],
             [(45,49),(55,42),(65,44)]]
    c.put(c.mask(lambda p: [p.line(xy(pts),1.3*s) for pts in marks]), (91,100,73), .85)


def brazier(c, x, ground, tag):
    """Cast-bronze bowl on a fitted stone-and-metal pedestal."""
    g=ground
    c.put(c.mask(lambda p: p.poly([(x-19,g),(x+19,g),(x+17,g-8),(x+10,g-12),
        (x+7,g-52),(x+12,g-57),(x-12,g-57),(x-7,g-52),(x-10,g-12),(x-17,g-8)])), (66,67,49))
    c.put(c.mask(lambda p: p.poly([(x-10,g-10),(x-4,g-10),(x-2,g-53),(x-7,g-53)])), (151,131,83))
    c.put(c.mask(box(x-15,g-7,x+15,g-3)), (114,102,70))
    c.put(c.mask(lambda p: p.poly([(x-25,g-72),(x+25,g-72),(x+19,g-63),(x+10,g-57),(x-10,g-57),(x-19,g-63)])), (132,87,46))
    c.put(c.mask(lambda p: p.ellipse(x,g-72,25,6)), (72,49,31))
    c.put(c.mask(lambda p: p.line([(x-24,g-72),(x-15,g-68),(x+15,g-68),(x+24,g-72)],2)), (219,158,67))
    flame=[(-19,-73),(-21,-86),(-15,-95),(-11,-85),(-7,-103),(-2,-115),(0,-95),(8,-88),(12,-103),(19,-91),(21,-80),(16,-73)]
    c.put(c.mask(lambda p:p.poly([(x+dx,g+dy) for dx,dy in flame])), (230,100,34))
    c.put(c.mask(lambda p:p.poly([(x-14,g-74),(x-11,g-91),(x-5,g-84),(x,g-103),
                                 (x+4,g-86),(x+11,g-93),(x+14,g-75)])), (255,174,54))
    c.put(c.mask(lambda p:p.poly([(x-7,g-74),(x-3,g-86),(x+1,g-94),(x+5,g-82),(x+8,g-74)])), (255,232,141))
    c.light(c.mask(lambda p:p.ellipse(x,g-90,60,52),blur=24), FIRE, .33)


def bones(c, x, ground, n, tag):
    rng=c.rand("bones",tag)
    b=[]
    for _ in range(n):
        bx,a,L=x+rng.uniform(-50,50),rng.uniform(-.5,.5),rng.uniform(16,34)
        p0=(bx-L/2*math.cos(a),ground-6-L/2*math.sin(a))
        p1=(bx+L/2*math.cos(a),ground-6+L/2*math.sin(a))
        b.append((p0,p1))
    c.put(c.mask(lambda p:[p.line([p0,p1],4) for p0,p1 in b]+[p.ellipse(q[0],q[1],3.8,3.1) for pair in b for q in pair]),(170,162,134))
    c.put(c.mask(lambda p:[p.line([(a[0],a[1]-1),(b[0],b[1]-1)],1.5) for a,b in b]),BONE)
    sx=x+rng.uniform(-20,20)
    c.put(c.mask(lambda p:p.poly([(sx-13,ground-5),(sx-14,ground-14),(sx-9,ground-20),(sx+2,ground-21),
        (sx+11,ground-15),(sx+12,ground-8),(sx+17,ground-7),(sx+16,ground-1),(sx+2,ground-1),(sx-4,ground-6)])),BONE)
    c.put(c.mask(lambda p:(p.ellipse(sx-5,ground-12,3.6,4),p.ellipse(sx+5,ground-12,3.2,4),
             p.poly([(sx-1,ground-9),(sx+2,ground-5),(sx-3,ground-5)]))), (52,49,38))
    c.put(c.mask(lambda p:[p.line([(sx+i,ground-4),(sx+i,ground-1)],.9) for i in range(4,17,3)]),(102,97,75))


def hall_ledge(c, x0, x1, top, ground):
    """An open arch under a one-way ledge, with an articulated stone arch ring."""
    rim=14
    spring=top+36
    centre=(x0+x1)/2
    radius=(x1-x0)/2-rim
    curve=[(centre+radius*math.cos(a),spring-18*math.sin(a)) for a in np.linspace(math.pi,0,25)]
    arch=[(x0+rim,ground),*curve,(x1-rim,ground)]
    span=c.mask(box(x0,top,x1,ground))
    open_bay=c.mask(lambda p:p.poly(arch))
    masonry=span*(1.0-open_bay)
    blocks(c,masonry,mix(TEMPLE,TEMPLE_LIGHT,.4),24,40,("ledge",x0))
    c.put(masonry*c.mask(lambda p:p.line(curve,12)),(117,123,93))
    c.put(masonry*c.mask(lambda p:p.line(curve,4)),(69,76,56))
    # Radial joints define the voussoirs without closing the open bay.
    radial=[[(centre+radius*math.cos(a),spring-18*math.sin(a)),
             (centre+(radius+7)*math.cos(a),spring-25*math.sin(a))]
            for a in np.linspace(math.pi,0,11)]
    c.put(masonry*c.mask(lambda p:[p.line(pts,1.8) for pts in radial]),TEMPLE_DARK)
    c.put(c.mask(lambda p:(p.rect(x0,top,x1,top+11),p.rect(x0,top+11,x0+rim,top+19),
                           p.rect(x1-rim,top+11,x1,top+19))),TEMPLE_LIGHT)
    c.put(c.mask(box(x0,top,x1,top+3)),mix(TEMPLE_LIGHT,(255,250,220),.5))
    c.put(c.mask(lambda p:[p.rect(x,top+7,x+1.5,top+11) for x in range(int(x0+22),int(x1-3),32)]),TEMPLE_DARK,.75)


def tyrant_hall_room(c, k):
    """The T-rex's hall."""
    w, g = HALL_W, HALL_FLOOR
    k.ground = g
    wall = c.mask(box(0, 0, w, g))
    blocks(c, wall, TEMPLE, tag="hall_wall")
    c.tone(wall, -0.2)
    # Light through holes in the roof: shafts down onto the floor.
    for hx, width in ((520, 70), (900, 110), (1290, 70)):
        c.put(c.mask(lambda p: p.ellipse(hx, 14, width * 0.6, 12)), SUN, 0.9)
        shaft = c.mask(lambda p: p.poly([(hx - width * 0.5, 14), (hx + width * 0.5, 14), (hx + width * 1.1 + 60, g), (hx - width * 0.4 + 60, g)]), blur=10)
        c.light(shaft, SUN, 0.22)
    rng = c.rand("dust")
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(450, 1400), rng.uniform(40, g - 40), 1.0) for _ in range(90)]), SUN, 0.5)
    # Two great heads carved in the walls, facing into the arena.
    tyrant_head(c, 250, 250, 1.3, 1, "head_w")
    tyrant_head(c, w - 250, 250, 1.3, -1, "head_e")
    # The central seat is still much too large for a man and its crown tiny.
    tx=900
    # Carved vertical pilasters frame the reliefs, anchored to wall courses.
    pilasters=[(x-28,x+28) for x in (440,1352)]
    c.put(c.mask(lambda p:[p.rect(a,32,b,g) for a,b in pilasters]),(87,94,70),.94)
    c.put(c.mask(lambda p:[p.rect(a+5,42,a+12,g-4) for a,b in pilasters]),(137,143,106),.9)
    c.put(c.mask(lambda p:[p.rect(b-10,42,b-5,g-4) for a,b in pilasters]),(52,59,45),.9)
    c.put(c.mask(lambda p:[p.rect(a-7,y,b+7,y+9) for a,b in pilasters for y in (29,43,394,637)]),(148,150,111),.95)
    c.put(c.mask(lambda p:[p.rect(a+6,y,b-5,y+2) for a,b in pilasters for y in range(70,g,52)]),TEMPLE_DARK,.75)
    back=[(tx-120,g-150),(tx-120,g-330),(tx-90,g-420),(tx-54,g-437),
          (tx+54,g-437),(tx+90,g-420),(tx+120,g-330),(tx+120,g-150)]
    c.put(c.mask(lambda p:p.poly(back)),(139,145,105))
    c.put(c.mask(lambda p:p.poly([(tx-99,g-156),(tx-99,g-328),(tx-72,g-402),
                                 (tx-49,g-414),(tx+49,g-414),(tx+72,g-402),(tx+99,g-328),(tx+99,g-156)])),(61,70,51))
    c.put(c.mask(lambda p:p.poly([(tx-83,g-160),(tx-83,g-323),(tx-57,g-388),(tx+57,g-388),
                                 (tx+83,g-323),(tx+83,g-160)])),(103,114,82))
    # Framed sun disk and carved tooth motif on the backrest.
    c.put(c.mask(lambda p:p.ellipse(tx,g-302,51,59)),(76,86,59))
    c.put(c.mask(lambda p:p.ellipse(tx,g-302,42,49)),(157,161,117))
    c.put(c.mask(lambda p:p.ellipse(tx,g-302,36,43)),(107,118,85))
    c.put(c.mask(lambda p:p.poly([(tx-23,g-320),(tx+24,g-321),(tx+11,g-278),(tx-2,g-264),(tx-14,g-292)])),(186,185,140))
    c.put(c.mask(lambda p:p.line([(tx-12,g-318),(tx-5,g-293),(tx-2,g-271)],2.5)),(222,214,164))
    # Seat and armrests: join the broad slab to the foundation with visible
    # course joints, chamfered trim, and a recessed decorative panel.
    c.put(c.mask(lambda p:(p.rect(tx-125,g-150,tx+125,g),
                          p.rect(tx-139,g-330,tx-90,g-150),p.rect(tx+90,g-330,tx+139,g-150))),TEMPLE_LIGHT)
    c.put(c.mask(lambda p:(p.rect(tx-131,g-324,tx-104,g-158),p.rect(tx+104,g-324,tx+131,g-158),
                          p.rect(tx-109,g-119,tx+109,g-17))), (116,125,89))
    c.put(c.mask(lambda p:[p.rect(a,y,b,y+2.5) for a,b in ((tx-139,tx-90),(tx+90,tx+139))
                           for y in (g-311,g-272,g-230,g-189)]),TEMPLE_DARK)
    c.put(c.mask(lambda p:[p.rect(tx-108,y,tx+108,y+2.5) for y in (g-104,g-76,g-47)]), (85,95,66))
    c.put(c.mask(lambda p:(p.rect(tx-146,g-333,tx-85,g-321),p.rect(tx+85,g-333,tx+146,g-321),
                          p.rect(tx-133,g-154,tx+133,g-143),p.rect(tx-133,g-13,tx+133,g))), (194,195,149))
    c.put(c.mask(lambda p:[p.rect(a,y,b,y+3) for a,b,y in ((tx-146,tx-85,g-333),(tx+85,tx+146,g-333),
                         (tx-133,tx+133,g-154),(tx-133,tx+133,g-13))]),(222,216,167))
    # Chisel marks and chipped stone keep the throne part of the ruin.
    claw_marks=[]
    for x in (tx-118,tx+118):
        for y in (g-291,g-250,g-210):
            claw_marks.extend([[(x-7,y-5),(x-7,y+4),(x-5,y+8)],
                               [(x,y-7),(x,y+5),(x+2,y+9)],
                               [(x+7,y-5),(x+7,y+4),(x+9,y+8)]])
    c.put(c.mask(lambda p:[p.line(pts,1.6) for pts in claw_marks]),(79,90,62))
    c.put(c.mask(lambda p:[p.line([(x,g-115),(x+5,g-100),(x+2,g-85)],1.9)
                           for x in (tx-86,tx+64)] + [p.line([(tx-56,g-414),(tx-42,g-404),(tx-49,g-391)],2),
                           p.line([(tx+91,g-147),(tx+76,g-128),(tx+90,g-113)],2.1)]), (72,85,58),.83)
    # Small cushion with seams and tassels, and a delicate gold crown.
    c.put(c.mask(lambda p:p.ellipse(tx,g-159,40,11)),(104,31,40))
    c.put(c.mask(lambda p:p.ellipse(tx,g-164,37,8)),VELVET)
    c.put(c.mask(lambda p:p.line([(tx-31,g-163),(tx-14,g-158),(tx+14,g-158),(tx+31,g-163)],1.2)),(224,117,99))
    c.put(c.mask(lambda p:[p.line([(tx+d,g-158),(tx+d*1.1,g-151)],2) for d in (-33,33)]),GOLD)
    crown=[(tx-12,g-168),(tx+12,g-168),(tx+14,g-182),(tx+7,g-176),(tx,g-186),
           (tx-7,g-176),(tx-14,g-182)]
    c.put(c.mask(lambda p:p.poly(crown)),GOLD)
    c.put(c.mask(box(tx-12,g-172,tx+12,g-168)),(155,108,43))
    c.put(c.mask(lambda p:[p.ellipse(tx+d,g-172,1.8) for d in (-7,0,7)]),(177,38,54))
    c.put(c.mask(lambda p:p.line([(tx-13,g-181),(tx-7,g-176),(tx,g-185),(tx+7,g-176),(tx+13,g-181)],1)),(255,233,159))
    # A carved tooth finial rather than a featureless triangular spike.
    c.put(c.mask(lambda p:p.poly([(tx-20,g-435),(tx+19,g-435),(tx+15,g-448),(tx-1,g-470),(tx-9,g-459)])),(193,189,143))
    c.put(c.mask(lambda p:p.poly([(tx-20,g-435),(tx-5,g-436),(tx-2,g-467),(tx-9,g-459)])),(123,130,96))
    for x0, x1, y in LEDGES + STEPS:
        hall_ledge(c, x0, x1, y, g)
    # Braziers, bones, ferns and vines.
    for bx in (640, 1160):
        brazier(c, bx, g, ("br", bx))
    bones(c, 520, g, 7, "b1")
    bones(c, 1290, g, 6, "b2")
    for fx, s in ((420, 70), (1380, 80), (760, 50), (1040, 56)):
        fern(c, fx, g, s, ("f", fx))
    for vx, L in ((120, 180), (380, 120), (700, 90), (1100, 140), (1420, 110), (1680, 190)):
        vine(c, vx, 0, L, ("v", vx))


PIECES: Dict[str, Piece] = {
    "primeval_tyrant_hall_room": Piece((0, 0, HALL_W, HALL_FLOOR), tyrant_hall_room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
