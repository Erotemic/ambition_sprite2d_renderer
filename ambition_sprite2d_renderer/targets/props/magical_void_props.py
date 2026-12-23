"""The Void Castle (the Magical dimension, Mary-O's): the keep the void took,
and the Void Lizard's bridge under it.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/magical/make_specs.py`:

- `magical_void_keep` (ground y 640; its stairs down, holes x 480..544 and
  2000..2064): `keep_gate`, the arch the dune road comes in by, its
  portcullis up; `keep_banner`, a banner of void with the lizard on it (the
  room hangs it three times); `keep_star_statue`, the town's star on its
  plinth, the void's ink poured over its face; `keep_stair`, a kerb and a
  rail round a stair's hole (once at each).
- `magical_void_bridge` (floor y 576 at each end, the bridge x 760..1800 at y
  576 over the pit, its bottom y 632): `bridge_span`, the bridge's chains and
  posts (the lava in the pit is the room's animated lava tiles); `bridge_switch`, the switch at its
  east end that drops it (the Void Lizard would rather you did not);
  `bridge_tea_table`, the lizard's table on its bridge: a cup, a pot, a book.

The void is a body with no light in it and a white edge, as the lizard is.
Animations: ``idle``; the statue's Void ink drips. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._void_motion import animated_target, envelope
from ._town_kit import box, mix, scale
from .magical_square_props import CREAM, GOLD, PINK, PINK_DARK, PINK_LIGHT, star

KEEP_FLOOR = 640
STAIR_W = (480, 544)
BANNER_X = 760
BANNER_TOP = 96
STATUE_X = 1310
BRIDGE_FLOOR = 576
SPAN = (760, 1800)
PIT_FLOOR = 632
SWITCH_X = 1900
TABLE_X = 1434

STONE = (78, 62, 104)
STONE_DARK = (54, 42, 76)
STONE_LIGHT = (120, 100, 150)
VOID = (0, 0, 0)
EDGE = (246, 246, 246)
IRON = (64, 58, 78)
IRON_LIGHT = (130, 122, 150)
LAVA = (255, 112, 70)
LAVA_HOT = (255, 206, 110)
LAVA_DEEP = (190, 50, 70)
WOOD = (150, 100, 80)
WOOD_DARK = scale(WOOD, 0.72)
PAL = {"stone": STONE, "stone_light": STONE_LIGHT, "dark": VOID, "lamp": LAVA_HOT}


def void(c, shape, edge=1.6):
    """A shape of void: no light in it, a white edge round it."""
    c.put(c.mask(shape), EDGE)
    c.put(c.mask(lambda p: shape(p, inset=edge)), VOID)


LIZARD = [(-0.52, 0.40), (-0.28, 0.18), (-0.30, 0.02), (-0.20, 0.04), (-0.24, -0.12), (-0.12, -0.06), (-0.14, -0.24),
          (-0.03, -0.16), (-0.04, -0.34), (0.04, -0.26), (0.0, -0.48), (0.12, -0.31), (0.13, -0.46), (0.20, -0.30),
          (0.44, -0.26), (0.44, -0.17), (0.24, -0.12), (0.20, -0.04), (0.14, 0.02), (0.22, 0.10), (0.13, 0.11),
          (0.12, 0.30), (0.18, 0.42), (0.02, 0.42), (0.0, 0.30), (-0.10, 0.42), (-0.24, 0.42), (-0.22, 0.30)]


def lizard_shape(cx, cy, s):
    """The Void Lizard standing, facing east, as its own sheet draws it: a
    spined back, two horns, a long jaw, its tail on the ground behind."""
    def shape(p, inset=0.0):
        k = 1 - inset / (s * 0.4)
        p.poly([(cx + x * s * k, cy + y * s * k) for x, y in LIZARD])
    return shape


def lizard(c, cx, cy, s):
    """The lizard in void, its white edge, its eye and teeth white."""
    void(c, lizard_shape(cx, cy, s), max(1.2, s * 0.02))
    c.put(c.mask(lambda p: p.poly([(cx + 0.20 * s, cy - 0.25 * s), (cx + 0.30 * s, cy - 0.23 * s), (cx + 0.22 * s, cy - 0.21 * s)])), EDGE)
    c.put(c.mask(lambda p: [p.poly([(cx + x * s, cy - 0.17 * s), (cx + (x + 0.03) * s, cy - 0.17 * s), (cx + (x + 0.015) * s, cy - 0.12 * s)]) for x in (0.26, 0.32, 0.38)]), EDGE)


def gate(c, k):
    """The old castle entrance: dressed stone around a raised iron grille."""
    f = KEEP_FLOOR
    # A broad arch, assembled from individually cut voussoirs and piers.
    opening = lambda p: (p.rect(36, 318, 164, f), p.ellipse(100, 318, 64, 61))
    c.put(c.mask(lambda p: (p.rect(5, 292, 195, f), p.ellipse(100, 292, 95, 82))), STONE_DARK)
    c.put(c.mask(lambda p: (p.rect(36, 318, 164, f), p.ellipse(100, 318, 64, 61))), (24, 18, 32))
    for j,y in enumerate(range(298, f, 39)):
        y1=min(y+38,f)
        c.put(c.mask(lambda p: (p.rect(6,y,35,y1),p.rect(165,y,194,y1))), mix(STONE,STONE_LIGHT,0.10+0.08*(j%3)))
    c.put(c.mask(lambda p: [p.line([(a,y+1),(b,y+1)],1.2) for y in range(298,f,39) for a,b in ((7,35),(165,193))]), STONE_LIGHT,0.65)
    for i in range(11):
        a=math.pi+i*math.pi/11+0.012; b=math.pi+(i+1)*math.pi/11-0.012
        pts=[(100+94*math.cos(t),300+82*math.sin(t)) for t in (a,(a+b)/2,b)] + [(100+64*math.cos(t),318+61*math.sin(t)) for t in (b,(a+b)/2,a)]
        c.put(c.mask(lambda p:p.poly(pts)),mix(STONE,STONE_LIGHT,0.18+0.09*(i%3)))
    for y,h in ((292,9),(598,9),(628,12)):
        c.put(c.mask(lambda p:(p.rect(2,y,38,y+h),p.rect(162,y,198,y+h))),STONE_LIGHT)
        c.put(c.mask(lambda p:(p.rect(2,y+h-3,38,y+h),p.rect(162,y+h-3,198,y+h))),STONE_DARK)
    inner=[(36, f),(36,318)]+[(100+64*math.cos(math.pi+t*math.pi/32),318+61*math.sin(math.pi+t*math.pi/32)) for t in range(33)]+[(164,f)]
    c.put(c.mask(lambda p:p.line(inner,2.4)),STONE_LIGHT,0.75)
    # Up in its slots: bars, cross ties, and pointed ends, clipped to the opening.
    aperture=c.mask(opening)
    xs=list(range(45,160,18))
    c.put(c.mask(lambda p:[p.rect(x,252,x+6,357) for x in xs])*aperture,IRON)
    c.put(c.mask(lambda p:[p.rect(x+1,252,x+2.5,357) for x in xs])*aperture,IRON_LIGHT)
    c.put(c.mask(lambda p:[p.poly([(x,357),(x+6,357),(x+3,371)]) for x in xs]),IRON_LIGHT)
    c.put(c.mask(lambda p:[p.rect(36,y,164,y+5) for y in (305,340)])*aperture,IRON)
    c.put(c.mask(lambda p:[p.ellipse(x+3,y+2.5,1.5) for x in xs for y in (305,340)])*aperture,IRON_LIGHT)
    # Heraldic shield over the keystone, fastened to the arch instead of floating.
    shield=[(60,194),(140,194),(138,239),(100,266),(62,239)]
    c.put(c.mask(lambda p:p.poly(shield)),STONE_LIGHT)
    c.put(c.mask(lambda p:p.poly([(64,198),(136,198),(134,237),(100,260),(66,237)])),(0,0,0))
    c.put(c.mask(lizard_shape(100,225,62)), EDGE)
    c.put(c.mask(lambda p:p.poly([(112,209),(120,211),(113,213)])), VOID)


def banner(c, k):
    """An embroidered occupation banner with weighted, forked ends."""
    x, t = BANNER_X, BANNER_TOP
    # Two chains hold it from the vault, which is above the top of the room.
    links = [(x+dx, y) for dx in (-40, 40) for y in range(-6, t-4, 12)]
    c.put(c.mask(lambda p:[p.ellipse(u,v,4,7.5) for u,v in links]),IRON)
    c.put(c.mask(lambda p:[p.ellipse(u-.8,v,2.6,6) for u,v in links]),IRON_LIGHT)
    c.put(c.mask(lambda p:[p.ellipse(u,v,1.4,4.6) for u,v in links]),IRON)
    c.put(c.mask(box(x-54,t-6,x+54,t+2)),IRON)
    c.put(c.mask(lambda p:(p.rect(x-53,t-5,x+53,t-3),[p.ellipse(xx,t-2,6) for xx in (x-54,x+54)])),IRON_LIGHT)
    for dx in (-32,-16,0,16,32):
        c.put(c.mask(box(x+dx-3,t-5,x+dx+3,t+10)),(35,35,35))
        c.put(c.mask(box(x+dx-2,t-3,x+dx+2,t+8)),(156,156,156))
    pts=[(x-44,t+5),(x+44,t+5),(x+41,t+226),(x+20,t+211),(x,t+191),(x-20,t+211),(x-41,t+226)]
    c.put(c.mask(lambda p:p.poly(pts)),(0,0,0))
    c.put(c.mask(lambda p:p.line(pts+[pts[0]],2.2)),(238,238,238))
    c.put(c.mask(lambda p:(p.line([(x-36,t+12),(x-34,t+210)],1),p.line([(x+36,t+12),(x+34,t+210)],1),p.line([(x-34,t+210),(x,t+180),(x+34,t+210)],1))), (120,120,120))
    # The white lizard is heraldry, not a second living Void creature.
    c.put(c.mask(lizard_shape(x,t+87,80)),(246,246,246))
    c.put(c.mask(lambda p:p.poly([(x+16,t+68),(x+25,t+70),(x+17,t+73)])),(0,0,0))
    # A deliberately inverted star emblem at the bottom.
    pts2=[(x+14*(1 if i%2==0 else .47)*math.cos(math.pi/2+i*math.pi/5),t+151+14*(1 if i%2==0 else .47)*math.sin(math.pi/2+i*math.pi/5)) for i in range(10)]
    c.put(c.mask(lambda p:p.line(pts2+[pts2[0]],1.7)),(215,215,215))
    c.put(c.mask(lambda p:[p.line([(x+d,t+17),(x+d*0.92,t+51)],.8) for d in (-27,-13,13,27)]),(81,81,81))


def star_statue(c, k, *, moving=True):
    """The former mascot, desecrated by a stream of ink-black Void."""
    x,f=STATUE_X,KEEP_FLOOR
    # Moulded stone socle and an engraved front panel, square on.
    for a,b,w,col in ((0,10,62,STONE_DARK),(10,17,57,STONE_LIGHT),(17,65,44,STONE),(65,73,53,STONE_DARK),(73,82,58,STONE_LIGHT),(82,86,50,mix(CREAM,STONE_LIGHT,.4))):
        c.put(c.mask(box(x-w,f-b,x+w,f-a)),col)
    c.put(c.mask(box(x-34,f-58,x+34,f-24)),STONE_DARK)
    c.put(c.mask(box(x-30,f-54,x+30,f-28)),STONE_LIGHT)
    star(c,x,f-41,9,STONE_DARK)
    c.put(c.mask(lambda p:[p.line([(x+dx-10,f-42),(x+dx+10,f-42)],1.5) for dx in (-21,21)]),STONE_DARK)
    # Round off the sculpted star's corners, retaining its full iconic outline.
    statue_f = f + 17  # Seat the lower points on the plinth.
    pts=[(x+(70 if i%2==0 else 35)*math.cos(-math.pi/2+i*math.pi/5),statue_f-154+(70 if i%2==0 else 35)*math.sin(-math.pi/2+i*math.pi/5)) for i in range(10)]
    pts=round_corners(pts,.18)
    c.put(c.mask(lambda p:p.poly(pts)),STONE_DARK)
    inner=[(x+(u-x)*.95,statue_f-154+(v-(statue_f-154))*.95) for u,v in pts]
    c.put(c.mask(lambda p:p.poly(inner)),mix(CREAM,STONE_LIGHT,.32))
    c.put(c.mask(lambda p:p.line(inner[:len(inner)//2],1.7)),(245,229,210),.8)
    # Both eyes are cut into the stone, with a surviving smile.
    c.put(c.mask(lambda p:[p.ellipse(x+dx,statue_f-155,5,8) for dx in (-20,20)]),STONE_DARK)
    smile=[(x+t,statue_f-136+6*(1-(t/17)**2)) for t in range(-17,18,2)]
    c.put(c.mask(lambda p:p.line(smile,2)),STONE_DARK)
    # The black coating adheres to the star instead of forming a separate wedge.
    ink=[(x-10,statue_f-222),(x+6,statue_f-225),(x+17,statue_f-200),(x+19,statue_f-185),(x+28,statue_f-177),(x+42,statue_f-173),(x+37,statue_f-162),(x+30,statue_f-159),(x+28,statue_f-142),(x+20,statue_f-140),(x+15,statue_f-157),(x+5,statue_f-159),(x+2,statue_f-169),(x-10,statue_f-164),(x-14,statue_f-149),(x-22,statue_f-150),(x-25,statue_f-163),(x-37,statue_f-168),(x-30,statue_f-181),(x-17,statue_f-191)]
    mask=c.mask(lambda p:p.poly(round_corners(ink,.2)))*c.mask(lambda p:p.poly(pts))
    c.put(mask,(0,0,0))
    c.put(c.mask(lambda p:p.line(pts+[pts[0]],2.0))*c.mask(lambda p:p.poly(round_corners(ink,.2))),EDGE)
    c.put(c.mask(lambda p:p.line(round_corners(ink,.2)+round_corners(ink,.2)[:1],1.4))*c.mask(lambda p:p.poly(pts)),(245,245,245))
    if moving:
        c.put(c.mask(lambda p:(p.ellipse(x+28,statue_f-119,2.7,5.6),p.ellipse(x-16,statue_f-130,2,3.5))), (0,0,0))
    c.put(c.mask(lambda p:p.ellipse(x+30,f-87,21,3.6)),(242,242,242))
    c.put(c.mask(lambda p:p.ellipse(x+30,f-87,19.5,2.5)),(0,0,0))


def stair(c,k):
    x0,x1=STAIR_W; f=KEEP_FLOOR
    for a,b in ((x0-26,x0),(x1,x1+26)):
        c.put(c.mask(box(a,f-12,b,f)),STONE_DARK)
        c.put(c.mask(box(a,f-12,b,f-7)),STONE_LIGHT)
        c.put(c.mask(box(a+2,f-6,b-2,f-2)),STONE)
    # Two newel posts with collars and pointed finials; leave the opening clear.
    for x in (x0-18,x1+18):
        c.put(c.mask(box(x-5,f-19,x+5,f-12)),IRON_LIGHT)
        c.put(c.mask(box(x-3,f-62,x+3,f-18)),IRON)
        c.put(c.mask(box(x-1.7,f-61,x-.4,f-19)),IRON_LIGHT)
        for y in (f-56,f-28): c.put(c.mask(box(x-4,y,x+4,y+3)),IRON_LIGHT)
        c.put(c.mask(lambda p:p.poly([(x-5,f-63),(x,f-72),(x+5,f-63),(x,f-58)])),IRON_LIGHT)


def span(c,k):
    x0,x1=SPAN; f=BRIDGE_FLOOR
    # The lava in the pit is not drawn here: the room lays the animated lava
    # tiles (`super_mary_o_lava_top` and `_body`) under the deck. These draws
    # of the old crust only keep the planks' pattern as it was.
    rng=c.rand('lava_crust')
    for row in range(3):
        x=x0-20+row*17
        while x<x1:
            w=rng.uniform(24,64); rng.uniform(5,10); rng.uniform(1,4)
            x+=w+4
    # Horizontal timber deck with square iron tie plates and a clear walk edge.
    c.put(c.mask(box(x0,f,x1,f+16)),WOOD_DARK)
    planks=[]; x=x0
    while x<x1:
        w=rng.randint(18,31); planks.append((x,min(x+w,x1))); x+=w+1
    for idx,col in enumerate((WOOD,mix(WOOD,WOOD_DARK,.18),mix(WOOD,(213,148,102),.23))):
        c.put(c.mask(lambda p:[p.rect(a,f+2,b,f+11) for j,(a,b) in enumerate(planks) if j%3==idx]),col)
    c.put(c.mask(lambda p:[p.line([(a+3,f+7),(min(a+12,b-1),f+7)],.9) for a,b in planks if b-a>13]),WOOD_DARK)
    c.put(c.mask(box(x0,f,x1,f+2)),mix(WOOD,(255,224,185),.45))
    c.put(c.mask(box(x0,f+12,x1,f+16)),IRON)
    posts=list(range(x0,x1+1,208))
    c.put(c.mask(lambda p:[p.rect(x-6,f-4,x+6,f+16) for x in posts]),IRON)
    c.put(c.mask(lambda p:[p.ellipse(x,f+5,2.1) for x in posts]),IRON_LIGHT)
    for x in posts:
        c.put(c.mask(box(x-4,f-53,x+4,f)),IRON)
        c.put(c.mask(box(x-2.5,f-52,x-1,f-2)),IRON_LIGHT)
        c.put(c.mask(lambda p:p.poly([(x-6,f-54),(x,f-63),(x+6,f-54),(x,f-49)])),IRON_LIGHT)
    # Close-spaced interlocking links following the sag, with no floating ends.
    for a,b in zip(posts,posts[1:]):
        pts=[(a+(b-a)*i/32,f-49+19*math.sin(math.pi*i/32)) for i in range(33)]
        c.put(c.mask(lambda p:p.line(pts,2.3)),IRON)
        c.put(c.mask(lambda p:[p.ellipse(x,y,4.6,2.6) for x,y in pts[1:-1:2]]),IRON_LIGHT)
        c.put(c.mask(lambda p:[p.ellipse(x,y,2.8,1.1) for x,y in pts[1:-1:2]]),IRON)
        c.put(c.mask(lambda p:[p.line([(x-3,y),(x+3,y)],1.7) for x,y in pts[2:-1:2]]),IRON_LIGHT,.7)


def switch(c,k):
    x,f=SWITCH_X,BRIDGE_FLOOR
    # The cable ends in a metal gland rather than passing through the case.
    cable=[(x-100,f-2),(x-70,f-4),(x-42,f-5),(x-29,f-9)]
    c.put(c.mask(lambda p:p.line(cable,4)),IRON)
    c.put(c.mask(lambda p:p.line(cable,1.4)),LAVA_DEEP)
    c.put(c.mask(box(x-33,f-14,x-25,f-4)),IRON_LIGHT)
    c.put(c.mask(box(x-29,f-40,x+29,f)),STONE_DARK)
    c.put(c.mask(box(x-25,f-37,x+25,f-5)),STONE)
    c.put(c.mask(box(x-27,f-40,x+27,f-35)),STONE_LIGHT)
    c.put(c.mask(box(x-29,f-5,x+29,f)),IRON)
    # Recessed front plate, warning star and fastening screws.
    c.put(c.mask(box(x-19,f-30,x+19,f-9)),IRON)
    c.put(c.mask(box(x-16,f-27,x+16,f-12)),STONE_DARK)
    star(c,x,f-20,8,GOLD)
    c.put(c.mask(lambda p:[p.ellipse(x+dx,f+dy,1.4) for dx in (-16,16) for dy in (-27,-12)]),IRON_LIGHT)
    # Low raised button with a dark collar and a bright pink cap.
    c.put(c.mask(lambda p:p.ellipse(x,f-40,26,10)),IRON)
    c.put(c.mask(lambda p:p.ellipse(x,f-42,23,9)),IRON_LIGHT)
    c.put(c.mask(lambda p:p.ellipse(x,f-48,21,12)),PINK_DARK)
    c.put(c.mask(lambda p:p.ellipse(x,f-51,20,9)),PINK)
    c.put(c.mask(lambda p:p.ellipse(x-7,f-54,8,2.8)),PINK_LIGHT)


def tea_table(c, _kit):
    x, f = TABLE_X, BRIDGE_FLOOR
    ink = (53, 35, 39)
    walnut = (113, 66, 47)
    wood_light = (186, 119, 78)
    wood_shade = (82, 47, 39)
    brass = (202, 153, 84)
    linen_shade = (211, 181, 175)
    tea = (122, 68, 38)
    pot_black = (9, 9, 12)
    pot_edge = (249, 247, 245)

    def polygon(colour, points):
        c.put(c.mask(lambda p: p.poly([(x + u, f + v) for u, v in points])), colour)

    def ellipse(colour, u, v, rx, ry):
        c.put(c.mask(lambda p: p.ellipse(x + u, f + v, rx, ry)), colour)

    def stroke(colour, points, width):
        c.put(c.mask(lambda p: p.line([(x + u, f + v) for u, v in points], width)), colour)

    # Draw the rear legs first. Their feet are behind the front feet.
    for side in (-1, 1):
        polygon(ink, [(side * u, v) for u, v in ((23, -43), (30, -43),
                (29, -28), (27, -16), (32, -8), (32, -6), (25, -6), (22, -14), (23, -28))])
        stroke(wood_shade, [(side * 26, -40), (side * 26, -27),
                            (side * 25, -16), (side * 29, -8)], 2.6)
    polygon(ink, [(-29, -16), (29, -16), (29, -11), (-29, -11)])
    stroke(walnut, [(-27, -14.5), (27, -14.5)], 2.1)

    # The front legs have carved knees, narrow ankles, and brass feet.
    for side in (-1, 1):
        polygon(ink, [(side * u, v) for u, v in ((27, -36), (38, -36),
                (39, -29), (36, -22), (31, -14), (32, -6),
                (38, -4), (38, -0.6), (28, -0.6), (26, -4), (27, -16), (31, -25))])
        polygon(walnut, [(side * u, v) for u, v in ((30, -35), (36, -35),
                (37, -29), (34, -23), (29, -15), (30, -6),
                (35, -3), (30, -2), (28, -5), (29, -16), (33, -26))])
        stroke(wood_light, [(side * 33, -33), (side * 35, -29),
                           (side * 32, -22), (side * 29, -15)], 1.1)
        ellipse(brass, side * 34, -1.5, 3.2, 0.8)

    # The apron and the oval tabletop have separate front and top faces.
    polygon(ink, [(-40, -42), (40, -42), (37, -31), (30, -28),
                  (20, -31), (-20, -31), (-30, -28), (-37, -31)])
    polygon(walnut, [(-38, -40), (38, -40), (35, -32), (30, -30),
                     (20, -33), (-20, -33), (-30, -30), (-35, -32)])
    stroke(brass, [(-34, -34), (-27, -32), (-19, -34)], 0.8)
    stroke(brass, [(34, -34), (27, -32), (19, -34)], 0.8)
    ellipse(ink, 0, -42, 44, 8.5)
    ellipse(wood_shade, 0, -42, 42.5, 7)
    ellipse(ink, 0, -45, 44, 7.5)
    ellipse(wood_light, 0, -45, 42.5, 6)
    ellipse(walnut, 0, -45, 39.8, 4.8)
    stroke(brass, [(-35, -40), (-20, -38.6), (0, -38), (20, -38.6), (35, -40)], 0.9)

    # A linen runner drapes over the front edge of the table.
    polygon(linen_shade, [(-14, -50), (13, -50), (17, -39), (17, -28),
                          (12, -25), (6, -27), (0, -25), (-6, -27),
                          (-12, -25), (-17, -28), (-17, -39)])
    polygon(CREAM, [(-13, -50), (12, -50), (15, -39), (15, -29),
                    (12, -27), (6, -29), (0, -27), (-6, -29),
                    (-12, -27), (-15, -29), (-15, -39)])
    stroke(PINK_DARK, [(-13, -33), (-7, -34), (0, -33), (7, -34), (13, -33)], 0.9)
    for u in (-9, 0, 9):
        star(c, x + u, f - 30, 1.65, PINK_DARK)
    stroke(linen_shade, [(-14, -40), (-7, -38.5), (7, -38.5), (14, -40)], 0.8)

    # The Void teapot has a hollow handle and a raised pouring spout.
    stroke(pot_edge, [(-12, -61), (-6, -62), (-3, -59), (-4, -54), (-12, -51)], 3.6)
    stroke(pot_black, [(-12, -61), (-6, -62), (-3, -59), (-4, -54), (-12, -51)], 1.6)
    polygon(pot_edge, [(-27, -53), (-33, -54), (-38, -61), (-43, -64),
                       (-43, -67), (-37, -66), (-32, -60), (-26, -59)])
    polygon(pot_black, [(-28, -55), (-33, -56), (-37, -62), (-42, -65),
                        (-38, -65), (-33, -59), (-27, -58)])
    ellipse(pot_edge, -22, -48, 8, 2.2)
    ellipse(pot_black, -22, -48, 6.6, 1.1)
    ellipse(pot_edge, -22, -56, 11.5, 10)
    ellipse(pot_black, -22, -56, 10.2, 8.7)
    ellipse(pot_edge, -22, -64.5, 8, 2.4)
    ellipse(pot_black, -22, -64.6, 6.5, 1.2)
    ellipse(pot_edge, -22, -67.7, 2.5, 1.5)
    ellipse(pot_black, -22, -67.7, 1.2, 0.6)

    # Two cups have rims, tea, handles and saucers.
    for u, v, colour, shade in ((8, -45, CREAM, linen_shade),
                               (28, -43, PINK_LIGHT, PINK_DARK)):
        ellipse(ink, u, v, 9.6, 3.1)
        ellipse(shade, u, v - 0.6, 8.6, 2.3)
        ellipse(colour, u, v - 1, 7, 1.65)
        stroke(ink, [(u + 4, v - 10), (u + 8, v - 10), (u + 9, v - 7.6),
                     (u + 7, v - 5), (u + 4, v - 4.8)], 2.8)
        stroke(colour, [(u + 4, v - 10), (u + 8, v - 10), (u + 9, v - 7.6),
                        (u + 7, v - 5), (u + 4, v - 4.8)], 1.2)
        polygon(ink, [(u - 6.8, v - 11), (u + 6.8, v - 11),
                      (u + 5, v - 3), (u + 3, v - 1.7), (u - 3, v - 1.7), (u - 5, v - 3)])
        polygon(colour, [(u - 5.8, v - 10), (u + 5.8, v - 10),
                         (u + 4.2, v - 3.7), (u + 2.5, v - 2.7),
                         (u - 2.5, v - 2.7), (u - 4.2, v - 3.7)])
        polygon(shade, [(u + 2.8, v - 9), (u + 5.5, v - 9),
                        (u + 4.2, v - 3.7), (u + 2.5, v - 2.7)])
        ellipse(ink, u, v - 11, 6.8, 2.9)
        ellipse(colour, u, v - 11, 5.9, 2.05)
        ellipse(tea, u, v - 10.7, 4.6, 1.35)
        stroke(brass, [(u - 3.7, v - 4.2), (u, v - 3.8), (u + 3.7, v - 4.2)], 0.8)

    # A small closed book rests at the front of the tabletop.
    polygon(ink, [(-13, -43), (-2, -46), (4, -41), (3, -38), (-8, -35), (-14, -40)])
    polygon((236, 216, 178), [(-13, -40), (-8, -36.2), (2.8, -39.2), (2.8, -41.2), (-8, -38)])
    polygon((124, 60, 88), [(-13, -43), (-2, -45.5), (3.2, -41.2), (-8, -38)])
    stroke(PINK, [(-11.4, -42.6), (-7.3, -39.2), (1.4, -41.6)], 0.7)
    star(c, x - 5, f - 41.5, 1.6, GOLD)


def round_corners(pts, amount=0.16):
    """Sample small quadratic fillets without moving the overall silhouette."""
    out=[]
    for i,b in enumerate(pts):
        a,d=pts[i-1],pts[(i+1)%len(pts)]
        u=tuple(b[j]+(a[j]-b[j])*amount for j in range(2))
        v=tuple(b[j]+(d[j]-b[j])*amount for j in range(2))
        for k in range(7):
            t=k/6; s=1-t
            out.append(tuple(s*s*u[j]+2*s*t*b[j]+t*t*v[j] for j in range(2)))
    return out

PIECES: Dict[str, Piece] = {
    "keep_gate": Piece((0, 150, 200, KEEP_FLOOR), gate),
    "keep_banner": Piece((BANNER_X - 64, 0, BANNER_X + 64, BANNER_TOP + 236), banner),
    "keep_star_statue": Piece((STATUE_X - 90, KEEP_FLOOR - 240, STATUE_X + 90, KEEP_FLOOR), star_statue),
    "keep_stair": Piece((STAIR_W[0] - 32, KEEP_FLOOR - 76, STAIR_W[1] + 32, KEEP_FLOOR), stair),
    "bridge_span": Piece((SPAN[0] - 10, BRIDGE_FLOOR - 70, SPAN[1] + 10, PIT_FLOOR + 8), span),
    "bridge_switch": Piece((SWITCH_X - 110, BRIDGE_FLOOR - 64, SWITCH_X + 36, BRIDGE_FLOOR), switch),
    "bridge_tea_table": Piece((TABLE_X - 48, BRIDGE_FLOOR - 70, TABLE_X + 48, BRIDGE_FLOOR), tea_table),
}

TARGETS = targets(PIECES, PAL)


def _prepare_statue(m):
    x,f=STATUE_X,KEEP_FLOOR
    base=m.base(lambda c,k:star_statue(c,k,moving=False))
    def drop(c,k):
        q=round_corners([(5,1),(8,7),(9,11),(7,14),(3,14),(1,11),(2,7)],.25)
        c.put(c.mask(lambda p:p.poly(q)),VOID)
        c.put(c.mask(lambda p:p.line(q+[q[0]],.9)),EDGE)
    ink=m.raster((0,0,10,16),drop)
    def frame(t):
        out=m.frame(); m.layer(out,base)
        # The coating stays on the face; a bead forms, detaches and runs
        # down to the plinth. The stone beneath never shifts.
        for i,(dx,dy,fall) in enumerate(((25,-126,34),(-17,-135,42))):
            u=(t+i*.47)%1
            yy=f+dy+fall*u*u
            # The second bead traces the adjacent slope before it vanishes.
            xx=x+dx+(5 if i==0 else -4)*u
            m.place(out,ink,xx,yy,name=f'ink_drop_{i}',opacity=envelope(u,.14),scale_y=.75+.45*u)
        bounds=(x+7,f-94,x+53,f-81)
        def ripple(c,k):
            u=(t+.16)%1; r=4+14*u
            pts=[(x+30+r*math.cos(a),f-87+1.5*u*math.sin(a)) for a in [math.pi*j/20 for j in range(21)]]
            c.put(c.mask(lambda p:p.line(pts,.85)),EDGE,.7*envelope(u,.18))
        m.layer(out,m.raster(bounds,ripple),*bounds[:2],name='ink_ripple')
        return out
    return frame


animated_target(TARGETS,PIECES,PAL,'keep_star_statue',[('idle',16,110)],_prepare_statue)

__all__ = ["PIECES", "TARGETS"]

# Static authoring view of existing room-space fixtures. Animated publication
# remains unchanged; this adapter renders the authored rest composition.
from ._district_props import scene_assets as _scene_assets, scene_frame as _scene_frame
SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, PAL, target, row, index, density)
