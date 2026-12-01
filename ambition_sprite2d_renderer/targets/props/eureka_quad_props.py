"""Eureka's quad (`eureka_quad`, gate address SCIENCE), filled in between the
Patent Office and the observatory.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/eureka/make_specs.py` (`quad`): the street
(y 768); the raised walk (y 576, x 16..576) and its stair (y 704 at x
560..656, y 640 at x 600..664); the cafe's awning (y 656, x 1000..1200);
the lecture hall's steps (y 704 at x 1440..1536, y 640 at x 1520..1616) and
its terrace (y 576, x 1600..2320); the lab's door (x 2440..2488).

- `quad_raised_walk`: an arcade of sandstone arches under the walk, its
  balustrade, the stair's stone treads.
- `quad_cafe`: the Uncertain Cup: a shopfront under a striped awning (its
  top walked on), cups in the window, two tables out front.
- `quad_lecture_hall`: a colonnade under the terrace, tall windows lit
  between the columns, the hall's steps, the terrace's balustrade.
- `quad_fountain`: a fountain whose basin is a Klein bottle, pouring into
  itself.
- `quad_lab_front`: Tezla Laboratories: red brick and a sawtooth roof, a
  tesla coil on the ridge, sparking.
- `court_furniture` (the gate court, `court`): the founders' plinth with a
  bronze light bulb on it, a bench, lamp posts, the steps, the raised walk
  on its arcade.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import (BRICK, COPPER, IRON, IRON_LIGHT, OAK, OAK_DARK, PAL, SANDSTONE, SANDSTONE_DARK, Batch, arc, ashlar, bolt_points,
                           edge_line, tesla_coil, obs_paint, obs_rect, obs_text)

STREET, WALK = 768, 576
WALK_X1 = 576
STAIR = ((560, 656, 704), (600, 664, 640))
AWNING = (1000, 1200, 656)
HALL_STEPS = ((1440, 1536, 704), (1520, 1616, 640))
HALL_EAST_STEPS = ((2304, 2400, 720), (2240, 2336, 672), (2176, 2272, 624))
TERRACE = (1600, 2320, 576)
#: The lecture hall's arch that is the stair down to the collider.
COLLIDER_ARCH = 1800
LAB_DOOR = (2440, 2488)
TRIM = (238, 230, 210)
GLASS = (150, 200, 226)
LAMP = (255, 222, 150)
WATER = (140, 200, 230)


def balustrade(c, x0, x1, y):
    c.put(c.mask(box(x0, y - 30, x1, y - 24)), TRIM)
    c.put(c.mask(lambda p: [p.ellipse(x, y - 13, 3.2, 9) for x in np.arange(x0 + 8, x1 - 4, 14)]), TRIM)
    c.tone(c.mask(lambda p: [p.ellipse(x + 1.5, y - 13, 1.6, 9) for x in np.arange(x0 + 8, x1 - 4, 14)]), -0.2)


def raised_walk(c, k):
    ashlar(c, 16, WALK, WALK_X1, STREET, SANDSTONE, tag="arcade")
    for x in range(40, WALK_X1 - 80, 120):
        sill = STREET - 28
        c.put(c.mask(lambda p: p.arch(x, WALK + 50, x + 80, sill)), IRON)
        c.put(c.mask(lambda p: p.arch(x + 4, WALK + 54, x + 76, sill)), GLASS, 0.7)
        c.put(c.mask(box(x + 38, WALK + 55, x + 42, sill)), TRIM)
        c.put(c.mask(box(x + 4, WALK + 104, x + 76, WALK + 108)), TRIM)
        c.put(c.mask(box(x - 4, sill, x + 84, sill + 6)), TRIM)
    edge_line(c, 16, WALK_X1, WALK, TRIM, 8)
    balustrade(c, 16, WALK_X1, WALK)
    for x0, x1, y in STAIR:
        c.put(c.mask(box(x0, y, x1, STREET)), SANDSTONE_DARK)
        edge_line(c, x0, x1, y, TRIM, 5)


def cafe(c, k):
    x0, x1, aw = AWNING
    ashlar(c, x0 + 10, aw - 70, x1 - 10, STREET, SANDSTONE, tag="cafe")
    edge_line(c, x0 + 6, x1 - 6, aw - 70, TRIM, 6)
    win = c.mask(box(x0 + 30, aw + 14, x0 + 120, STREET - 20))
    c.put(win, GLASS)
    c.light(win * np.clip((c.y - (aw + 14)) / 80, 0, 1), LAMP, 0.4)
    c.put(c.mask(lambda p: [p.rect(x, aw + 60, x + 8, aw + 70) for x in range(x0 + 40, x0 + 116, 16)]), (240, 240, 236))
    c.put(c.mask(box(x0 + 132, aw + 32, x0 + 180, STREET - 38)), OAK_DARK)
    c.put(c.mask(box(x0 + 136, aw + 36, x0 + 176, STREET - 42)), GLASS)
    c.put(c.mask(box(x0 + 154, aw + 36, x0 + 158, STREET - 42)), TRIM)
    c.put(c.mask(box(x0 + 128, STREET - 42, x0 + 184, STREET - 36)), TRIM)
    # The awning: stripes, scalloped, its top the walk line.
    stripes = c.mask(lambda p: [p.poly([(x, aw), (x + 20, aw), (x + 24, aw + 26), (x + 4, aw + 26)]) for x in range(x0, x1, 40)])
    c.put(c.mask(lambda p: p.poly([(x0, aw), (x1, aw), (x1 + 4, aw + 26), (x0 + 4, aw + 26)])), (240, 236, 224))
    c.put(stripes, (60, 110, 120))
    c.put(c.mask(lambda p: [p.ellipse(x + 10, aw + 26, 10, 6) for x in range(x0, x1, 20)]), (60, 110, 120))
    edge_line(c, x0, x1, aw, (90, 140, 150), 3)
    # Tables out front, a cup on each.
    for tx in (x1 + 10, x1 + 70):
        c.put(c.mask(lambda p: (p.ellipse(tx, STREET - 34, 18, 3), p.rect(tx - 1.5, STREET - 34, tx + 1.5, STREET), p.rect(tx - 10, STREET - 2, tx + 10, STREET))), IRON)
        c.put(c.mask(lambda p: p.rect(tx - 3, STREET - 42, tx + 3, STREET - 36)), (240, 240, 236))


def lecture_hall(c, k):
    t0, t1, ty = TERRACE
    ashlar(c, t0, ty, t1, STREET, SANDSTONE, tag="hall")
    edge_line(c, t0, t1, ty, TRIM, 10)
    # Tall windows between columns, lit.
    cols = list(range(t0 + 20, t1, 90))
    for a, b in zip(cols, cols[1:]):
        if a == COLLIDER_ARCH:
            continue
        w = c.mask(lambda p: p.arch(a + 22, ty + 40, b - 8, STREET - 30))
        c.put(w, (60, 80, 100))
        c.light(w, LAMP, 0.35)
        c.put(w * c.mask(lambda p: [p.rect(x, ty + 40, x + 1.4, STREET) for x in np.arange(a + 30, b - 8, 12)]), (90, 80, 70))
    # One arch is the stair down to the collider (the quad's door zone,
    # x 1828..1876): a doorway to the street, its door, the ring's plaque.
    a, b = COLLIDER_ARCH, COLLIDER_ARCH + 90
    c.put(c.mask(lambda p: p.arch(a + 22, ty + 40, b - 8, STREET)), (24, 28, 36))
    c.put(c.mask(lambda p: [p.rect(a + 26, y, b - 12, y + 2) for y in range(STREET - 40, STREET, 10)]), (50, 56, 66))
    c.put(c.mask(box(a + 28, STREET - 96, a + 76, STREET)), (60, 90, 120))
    c.put(c.mask(lambda p: p.rect(a + 32, STREET - 90, a + 72, STREET - 60)), (150, 200, 226), 0.6)
    c.put(c.mask(lambda p: p.ellipse(a + 68, STREET - 46, 2.4)), (220, 200, 120))
    c.put(c.mask(lambda p: p.ellipse(a + 52, ty + 66, 13)), (40, 70, 140))
    c.put(c.mask(lambda p: p.ring(a + 52, ty + 66, 8, 2)), (240, 220, 140))
    b = Batch(c)
    for x in cols:
        b.add(TRIM, 1.0, box(x, ty + 16, x + 18, STREET - 8))
        b.add(SANDSTONE_DARK, 1.0, box(x + 13, ty + 16, x + 18, STREET - 8))
        b.add(TRIM, 1.0, box(x - 4, ty + 10, x + 22, ty + 18))
        b.add(TRIM, 1.0, box(x - 4, STREET - 10, x + 22, STREET))
    b.draw()
    balustrade(c, t0, 2080, ty)
    for x0, x1, y in HALL_STEPS:
        c.put(c.mask(box(x0, y, x1, STREET)), SANDSTONE_DARK)
        edge_line(c, x0, x1, y, TRIM, 5)
    east_hall_steps(c)


def east_hall_steps(c):
    for x0, x1, y in HALL_EAST_STEPS:
        balustrade(c, x0 + 5, x1 - 5, y)
        for x in (x0 + 14, x1 - 22):
            c.put(c.mask(lambda p: p.poly([(x, y + 11), (x + 12, y + 11), (x, y + 30)])), SANDSTONE_DARK)
        c.put(c.mask(box(x0, y, x1, y + 14)), SANDSTONE_DARK)
        edge_line(c, x0, x1, y, TRIM, 6)


def fountain(c, k):
    cx, g = 1340, STREET
    c.put(c.mask(lambda p: (p.rect(cx - 80, g - 24, cx + 80, g), p.ellipse(cx, g - 24, 80, 8))), SANDSTONE_DARK)
    c.put(c.mask(lambda p: p.ellipse(cx, g - 24, 72, 6)), WATER)
    # The Klein bottle: a bulb whose neck bends down and back into its own side.
    glass = (180, 220, 236)
    c.put(c.mask(lambda p: p.ellipse(cx - 10, g - 70, 30, 34)), glass, 0.8)
    neck = [(cx + 6, g - 102), (cx + 14, g - 140), (cx + 44, g - 150), (cx + 60, g - 120), (cx + 50, g - 80), (cx + 26, g - 66), (cx + 10, g - 66)]
    c.put(c.mask(lambda p: p.line(neck, 10)), glass, 0.8)
    c.put(c.mask(lambda p: p.line(neck, 2)), (240, 250, 255))
    c.put(c.mask(lambda p: p.ring(cx - 10, g - 70, 30, 1.6)), (240, 250, 255))
    # Water pouring out of the mouth and back into itself.
    c.put(c.mask(lambda p: p.line([(cx - 40, g - 70), (cx - 50, g - 50), (cx - 52, g - 26)], 3)), WATER, 0.9)
    c.put(c.mask(lambda p: [p.ellipse(cx + dx, g - 30, 3, 2) for dx in (-56, -48, 30)]), (230, 245, 255))


def lab_front(c, k):
    d0, d1 = LAB_DOOR
    x0, x1, top = 2340, 2780, 560
    ashlar(c, x0, top, x1, STREET, BRICK, course=10, block=20, tag="lab_brick", vary=0.1)
    # Sheet-metal sawtooth roof with raised ribs and inset skylights.
    for x in range(x0,x1,88):
        roof=c.mask(lambda p:p.poly([(x,top),(x+88,top),(x+88,top-50)]))
        c.put(roof,(79,93,105))
        c.tone(roof*np.clip((top-c.y)/50,0,1),.22)
        c.put(roof*c.mask(lambda p:[p.line([(x+i,top),(x+i,top-54)],1.1) for i in range(12,88,12)]),(48,62,77),.70)
        c.put(c.mask(lambda p:p.line([(x,top-.5),(x+87,top-49)],2)),(162,179,187))
        c.put(c.mask(lambda p:p.poly([(x+67,top-1),(x+87,top-1),(x+87,top-46)])),(34,53,68))
        c.put(c.mask(lambda p:p.poly([(x+71,top-3),(x+84,top-3),(x+84,top-38)])),(128,182,205))
        c.put(c.mask(lambda p:p.line([(x+78,top-3),(x+84,top-17)],1.4)),(224,232,229))
    c.put(c.mask(box(x0-6,top-4,x1+6,top+6)),IRON_LIGHT)
    c.put(c.mask(box(x0-6,top+3,x1+6,top+6)),IRON)
    # Masonry pilasters and dressed sills support the window arches.
    for x in (x0+8,x0+180,x0+272,x1-15):
        c.put(c.mask(box(x,top+8,x+8,STREET)),(115,65,52))
        c.put(c.mask(box(x,top+8,x+2,STREET)),(184,112,82))
    for x in (x0+30,x0+210,x0+300,x0+380):
        y=top+50
        c.put(c.mask(lambda p:p.arch(x-4,y-5,x+44,y+71)),(103,58,49))
        c.put(c.mask(lambda p:p.arch(x,y,x+40,y+70)),(57,74,89))
        glass=c.mask(lambda p:p.arch(x+3,y+3,x+37,y+67))
        c.put(glass,(104,153,179))
        c.tone(glass*np.clip((c.y-y)/70,0,1),-.42)
        c.put(glass*c.mask(lambda p:p.poly([(x+5,y+12),(x+18,y+4),(x+37,y+24),(x+37,y+32)])),(192,221,232),.40)
        c.put(c.mask(lambda p:(p.rect(x+19,y+3,x+21,y+69),p.rect(x+1,y+36,x+39,y+39))),(42,54,68))
        c.put(c.mask(box(x-5,y+68,x+45,y+72)),SANDSTONE_DARK)
    # Recessed brass-trimmed double doors, glazing and kickplates.
    c.put(c.mask(box(d0-12,STREET-116,d1+12,STREET)),IRON)
    c.put(c.mask(box(d0-9,STREET-112,d1+9,STREET)),(131,139,147))
    c.put(c.mask(box(d0-4,STREET-107,d1+4,STREET)),(42,44,47))
    c.put(c.mask(box(d0,STREET-104,d1,STREET)),OAK)
    mid=(d0+d1)/2
    for left,right in ((d0+3,mid-2),(mid+2,d1-3)):
        c.put(c.mask(box(left,STREET-98,right,STREET-50)),(52,67,81))
        c.put(c.mask(box(left+2,STREET-96,right-2,STREET-52)),(102,155,180))
        c.put(c.mask(box(left,STREET-44,right,STREET-8)),OAK_DARK)
        c.put(c.mask(box(left+2,STREET-42,right-2,STREET-10)),(151,105,66))
        c.put(c.mask(box(left,STREET-7,right,STREET-2)),(191,147,81))
    c.put(c.mask(lambda p:[p.ellipse(mid+dx,STREET-48,2.5) for dx in (-4,4)]),(221,181,93))
    # The coil on the ridge, sparking at the sky.
    cx=x0+330
    # Two bolted support feet transfer the coil load into the sawtooth roof.
    c.put(c.mask(lambda p:p.poly([(cx-29,top-41),(cx-19,top-41),(cx-19,top-19),(cx-29,top-13)])),IRON)
    c.put(c.mask(lambda p:p.poly([(cx+14,top-41),(cx+23,top-41),(cx+23,top-50),(cx+14,top-46)])),IRON)
    tesla_coil(c, cx, top - 40, top - 170, r_toroid=28, tag="lab_roof_coil")
    rng = c.rand("roof_arc")
    for _ in range(3):
        arc(c, bolt_points(rng, (x0 + 330, top - 176), (x0 + 330 + rng.uniform(-90, 90), top - 260), n=8, jag=10), width=1.6)
    east_hall_steps(c)
    # Local facade detailing leaves the roof silhouette, staircase and doors intact.
    def finish(p):
        dark=(76,54,47); iron=(53,63,72); silver=(167,181,188); cream=(225,205,159)
        for xx in (x0+30,x0+210,x0+300,x0+380):
            cx=xx+20; y=top+50
            # Brick voussoirs aligned with the existing arched openings.
            for t in np.linspace(0,math.pi,11):
                a=(cx+21*math.cos(t),y+20-21*math.sin(t))
                b=(cx+25*math.cos(t),y+20-25*math.sin(t))
                p.line([a,b],dark,1)
            p.line([(xx-4,y+69),(xx+44,y+69)],cream,1.3)
        # Enamel nameplate and the building's high-voltage insignia.
        mid=(d0+d1)/2
        p.box((mid,top+28),57,15,(43,58,66),dark,1.25,r=2)
        p.line([(mid-52,top+16),(mid+52,top+16)],(185,150,94),1)
        obs_text(p,'TEZLA',mid,top+19,8,cream,center=True)
        obs_text(p,'LABORATORIES',mid,top+31,5.2,cream,center=True)
        for xx in (mid-53,mid+53): p.disk((xx,top+28),1.4,silver,dark,.65)
        # Hinged door hardware and recessed mail / notice slot.
        for xx in (d0+2,d1-2):
            for yy in (STREET-91,STREET-16):
                obs_rect(p,xx-1.2,yy,xx+1.2,yy+5,(177,143,86),dark,.55)
        for xx in (mid-8,mid+8):
            p.line([(xx,STREET-49),(xx,STREET-39)],(199,165,104),1.6)
        # A wall-mounted utility box adjacent to the doorway, not a platform.
        xx=d1+16; yy=STREET-75
        p.box((xx,yy),8,11,iron,dark,1,r=1)
        p.disk((xx,yy-3),2,(209,166,79),None)
        p.line([(xx,yy+11),(xx,STREET-8)],iron,2)
        # Standing seam fasteners and a complete pair of rooftop mount shoes.
        for xx in range(x0+12,x1-10,22): p.disk((xx,top+1),1.1,dark,None)
        for dx in (-25,18):
            p.line([(x0+330+dx,top-40),(x0+330+dx,top-25)],iron,4)
            p.line([(x0+330+dx-2,top-39),(x0+330+dx-2,top-28)],silver,.9)
    obs_paint(c,(x0-6,top-55,x1+6,STREET),finish,preserve_alpha=True)


#: The gate court's numbers (`make_specs.py` `court`): its floor, the
#: plinth (x 640..768, top 640), the bench (x 860..1020, top 672), the steps
#: (y 640 at x 1080..1176, y 576 at x 1160..1256), the raised walk (y 512
#: from x 1232).
COURT_FLOOR, COURT_WALK = 704, 512


def court(c, k):
    g = COURT_FLOOR
    # The founders' plinth, and on it a bronze light bulb, lit.
    c.put(c.mask(box(640, 640, 768, g)), SANDSTONE_DARK)
    edge_line(c, 632, 776, 640, TRIM, 6)
    c.put(c.mask(box(670, 660, 738, 680)), (170, 130, 60))
    bx, by = 704, 572
    c.put(c.mask(lambda p: (p.ellipse(bx, by, 30, 34), p.rect(bx - 14, by + 26, bx + 14, 634))), (176, 132, 70))
    c.put(c.mask(lambda p: [p.rect(bx - 15, y, bx + 15, y + 3) for y in (608, 616, 624)]), (120, 90, 48))
    c.light(c.mask(lambda p: p.ellipse(bx - 8, by - 10, 12), blur=6), LAMP, 0.6)
    c.light(c.mask(lambda p: p.ellipse(bx, by, 70), blur=20), LAMP, 0.2)
    # The bench: slats on iron legs.
    c.put(c.mask(lambda p: [p.rect(860, y, 1020, y + 5) for y in (672, 650, 640)]), OAK)
    c.put(c.mask(lambda p: [p.rect(x, 640, x + 6, g) for x in (870, 1004)]), IRON)
    # Lamp posts.
    for lx in (560, 1040):
        c.put(c.mask(lambda p: (p.rect(lx - 3, g - 140, lx + 3, g), p.rect(lx - 8, g - 6, lx + 8, g))), IRON)
        c.put(c.mask(lambda p: p.ellipse(lx, g - 148, 9, 11)), LAMP)
        c.light(c.mask(lambda p: p.ellipse(lx, g - 148, 40), blur=12), LAMP, 0.3)
    # The steps and the raised walk on its arcade, its balustrade.
    for x0, x1, y in ((1080, 1176, 640), (1160, 1256, 576)):
        c.put(c.mask(box(x0, y, x1, g)), SANDSTONE_DARK)
        edge_line(c, x0, x1, y, TRIM, 5)
    ashlar(c, 1232, COURT_WALK, 1600, g, SANDSTONE, tag="court_arcade")
    c.put(c.mask(lambda p: [p.arch(x, COURT_WALK + 50, x + 80, g) for x in range(1280, 1560, 120)]), (70, 80, 90))
    c.put(c.mask(lambda p: [p.arch(x + 4, COURT_WALK + 54, x + 76, g) for x in range(1280, 1560, 120)]), (110, 150, 120), 0.6)
    edge_line(c, 1232, 1600, COURT_WALK, TRIM, 8)
    balustrade(c, 1232, 1600, COURT_WALK)


def busker(c, k):
    """The busker's kit in the arcade's middle arch: a theremin on its stand
    (a box, its pitch antenna up and its volume loop out), an open case with
    a few coins and a card."""
    g = COURT_FLOOR
    tx = 1406
    c.put(c.mask(lambda p: (p.line([(tx, g), (tx + 12, g - 40)], 2), p.line([(tx + 24, g), (tx + 12, g - 40)], 2), p.line([(tx + 12, g), (tx + 12, g - 40)], 2))), IRON)
    c.put(c.mask(box(tx - 8, g - 52, tx + 32, g - 40)), OAK_DARK)
    c.put(c.mask(lambda p: p.rect(tx - 8, g - 53, tx + 32, g - 51)), OAK)
    c.put(c.mask(lambda p: (p.rect(tx + 28, g - 96, tx + 30, g - 52), p.ring(tx - 14, g - 50, 6, 1.6), p.line([(tx - 8, g - 48), (tx - 8, g - 46)], 1.6))), IRON_LIGHT)
    c.put(c.mask(lambda p: [p.line([(tx + 34 + i * 6, g - 80 - i * 4), (tx + 38 + i * 6, g - 86 - i * 4)], 1.2) for i in range(3)]), LAMP, 0.7)
    cx = 1466
    c.put(c.mask(lambda p: p.poly([(cx - 18, g), (cx + 18, g), (cx + 16, g - 8), (cx - 16, g - 8)])), (60, 40, 50))
    c.put(c.mask(lambda p: p.rect(cx - 15, g - 7, cx + 15, g - 2)), (150, 40, 60))
    c.put(c.mask(lambda p: [p.ellipse(cx + dx, g - 5, 2) for dx in (-8, -2, 5)]), (230, 200, 90))
    c.put(c.mask(lambda p: p.poly([(cx - 4, g - 8), (cx + 12, g - 12), (cx + 14, g - 4), (cx - 2, g - 2)])), TRIM)


PIECES: Dict[str, Piece] = {
    "court_furniture": Piece((520, 470, 1600, COURT_FLOOR), court),
    "court_busker": Piece((1380, COURT_FLOOR - 104, 1500, COURT_FLOOR), busker),
    "quad_raised_walk": Piece((16, WALK - 40, 680, STREET), raised_walk),
    "quad_cafe": Piece((990, 480, 1300, STREET), cafe),
    "quad_lecture_hall": Piece((1430, WALK - 40, 2330, STREET), lecture_hall),
    "quad_fountain": Piece((1250, 600, 1430, STREET), fountain),
    "quad_lab_front": Piece((2330, 300, 2790, STREET), lab_front),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
