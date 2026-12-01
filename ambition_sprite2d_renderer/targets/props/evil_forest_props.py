"""The road through the Evil dimension's forest (`evil_gate_forest`), from its
gate to Castle Godwin: what the road passes.

Drawn in the room's coordinates (`_district_props`): the road is the floor
(y 656), the gate at its west end (x 64..428), the castle's front at its east
(x 1408). Under the forest's blood-red sky (`backgrounds/evil.py`) everything
here is near-black with a red rim on the side the sky lights.

- `evil_forest_roadside`: a graveyard behind a broken iron fence, its
  headstones leaning and one mausoleum with its door ajar (between the first
  thorns and the second); a dead oak with crows on it and a ring of chain
  (between the road sign and the third thorns); a coach's broken wheel by
  the castle's wall; low fog along the road. It is added after the room's
  other props, so it draws over them: it keeps out of their places.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

PAL = {
    "stone": (60, 52, 56), "stone_light": (120, 90, 90), "trim": (90, 70, 72), "dark": (10, 6, 8),
    "glass_top": (120, 40, 40), "glass_low": (40, 10, 12), "lamp": (255, 110, 60), "wood": (40, 28, 26),
    "leaf": (30, 24, 26), "iron": (20, 16, 18), "brass": (150, 110, 60), "glaze": (150, 60, 40),
}
FLOOR = 656
NEAR_BLACK = (22, 16, 20)
STONE = (58, 52, 58)
RIM = (230, 70, 50)
FOG = (150, 120, 130)
X0, X1, TOP = 430, 1400, 260


def rim(c, m, strength=0.5):
    """Light from the red sky on the left edge of `m`."""
    edge = np.clip(m - np.roll(m, 6, axis=1), 0, 1)
    c.light(edge, RIM, strength)


def headstone(c, x, lean, h, kind, tag):
    w = h * 0.62
    ca, sa = math.cos(lean), math.sin(lean)
    def rot(px, py):
        return (x + px * ca - py * sa, FLOOR + px * sa + py * ca)
    if kind == "round":
        pts = [rot(-w / 2, 0), rot(w / 2, 0), rot(w / 2, -h + w / 2)] + [rot(w / 2 * math.cos(t), -h + w / 2 - w / 2 * math.sin(t)) for t in np.linspace(0, math.pi, 12)] + [rot(-w / 2, -h + w / 2)]
    elif kind == "cross":
        pts = [rot(-4, 0), rot(4, 0), rot(4, -h * 0.66), rot(14, -h * 0.66), rot(14, -h * 0.8), rot(4, -h * 0.8), rot(4, -h), rot(-4, -h), rot(-4, -h * 0.8), rot(-14, -h * 0.8), rot(-14, -h * 0.66), rot(-4, -h * 0.66)]
    else:
        pts = [rot(-w / 2, 0), rot(w / 2, 0), rot(w / 2 - 3, -h), rot(-w / 2 + 3, -h)]
    m = c.mask(lambda p: p.poly(pts))
    c.put(m, STONE)
    c.tone(m * (c.noise(("stone", tag), 6, 6, 2) - 0.5), 0.3)
    # A carved inset and chipped rim; no additional scenery footprint.
    if kind != "cross":
        c.put(m*c.mask(lambda p: p.poly([rot(-w*.36,-5),rot(w*.36,-5),rot(w*.36,-h*.65),rot(0,-h*.81),rot(-w*.36,-h*.65)])),(40,34,39))
        c.put(m*c.mask(lambda p: [p.line([rot(-w*.22,y),rot(w*.22,y)],.85) for y in (-h*.53,-h*.43,-h*.33)]),(96,79,80),.7)
        c.put(m*c.mask(lambda p:p.line([rot(-w*.43,-h*.48),rot(-w*.15,-h*.37),rot(-w*.24,-h*.29)],1)),NEAR_BLACK)
    rim(c, m, 0.45)


def cemetery_ledge(c, x0, x1, top):
    """Draw the capstones at the height of the walking surface."""
    cap = c.mask(box(x0, top, x1, top + 19))
    c.put(cap, STONE)
    c.tone(cap * (c.noise(("cemetery_cap", x0), 7, 4, 2) - 0.5), 0.42)
    joints = c.mask(lambda p: [p.line([(x, top + 3), (x - 2, top + 18)], 1.4) for x in range(x0 + 26, x1, 28)])
    c.put(joints * cap, NEAR_BLACK, 0.72)
    c.put(c.mask(box(x0, top, x1, top + 2)), (127, 100, 103))
    c.put(c.mask(box(x0, top + 16, x1, top + 19)), (33, 25, 30))


def roadside(c, k):
    g = FLOOR
    for x0, x1, top, support in (
        (480, 544, 608, (492, 532)),
        (560, 640, 576, (573, 621)),
        (656, 912, 528, (673, 896)),
        (928, 1040, 592, (948, 1020)),
    ):
        for x in support:
            pier = c.mask(lambda p: p.poly([(x - 8, top + 12), (x + 8, top + 12), (x + 12, g), (x - 12, g)]))
            c.put(pier, scale(STONE, 0.78))
            joints = c.mask(lambda p: [p.line([(x - 13, y), (x + 13, y)], 1.6) for y in range(top + 25, g, 15)])
            c.put(joints * pier, NEAR_BLACK, 0.75)
            rim(c, pier, 0.32)
        cemetery_ledge(c, x0, x1, top)
    # The graveyard fence: iron pales, some fallen.
    rng = c.rand("fence")
    pales = []
    for x in np.arange(534, 900, 11):
        if rng.random() < 0.15:
            continue
        lean = rng.uniform(-0.12, 0.12) if rng.random() < 0.3 else 0.0
        top = g - rng.uniform(40, 46)
        pales.append([(x, g), (x + (g - top) * math.sin(lean), top)])
    c.put(c.mask(lambda p: ([p.line(pl, 1.8) for pl in pales], [p.poly([(b[0] - 3, b[1] + 3), (b[0] + 3, b[1] + 3), (b[0], b[1] - 5)]) for _, b in pales], p.line([(534, g - 34), (900, g - 30)], 1.6), p.line([(534, g - 12), (900, g - 12)], 1.6))), NEAR_BLACK)
    # Headstones and a mausoleum behind it.
    for i, (x, lean, h, kind) in enumerate(((564, -0.12, 38, "round"), (606, 0.08, 50, "cross"), (650, 0.18, 34, "flat"), (790, -0.05, 44, "round"),
                                              (836, 0.22, 30, "flat"), (876, -0.15, 56, "cross"))):
        headstone(c, x, lean, h, kind, i)
    mx = 720
    # Low masonry mausoleum, fitted beneath the existing cemetery capstone.
    maus = c.mask(box(mx-38,g-110,mx+38,g))
    c.put(maus, (62,53,57))
    courses=np.floor((c.y-(g-110))/14)
    u=(c.x-mx+38+7*(courses%2))/16
    c.tone(maus*(np.sin(np.floor(u)*8.43+courses*13.51)*.5),.18)
    c.put(maus*(((c.y-(g-110))%14<1.1)|((u-np.floor(u))<.06)),(29,23,27),.85)
    c.put(c.mask(lambda p:p.poly([(mx-38,g-102),(mx,g-123),(mx+38,g-102)])),(84,66,68))
    c.put(c.mask(lambda p:p.line([(mx-38,g-102),(mx,g-123),(mx+38,g-102)],3)),(127,92,89))
    c.put(c.mask(lambda p:p.arch(mx-23,g-78,mx+23,g)),(101,83,83))
    c.put(c.mask(lambda p:p.arch(mx-16,g-70,mx+16,g)),(6,4,6))
    c.put(c.mask(lambda p:[p.line([(mx+17*math.cos(a),g-53-17*math.sin(a)),(mx+22*math.cos(a),g-53-22*math.sin(a))],1.3) for a in np.linspace(0,math.pi,9)]),(48,38,42))
    c.put(c.mask(lambda p:p.poly([(mx+2,g-54),(mx+16,g-60),(mx+16,g),(mx+2,g)])),(44,37,40))
    c.put(c.mask(lambda p:(p.line([(mx+5,g-52),(mx+5,g-2)],1.2),p.line([(mx+12,g-57),(mx+12,g-2)],1.2),p.ellipse(mx+6,g-27,1.9))),(116,89,77))
    rim(c,maus,.45)
    c.light(c.mask(lambda p:p.ellipse(mx-6,g-30,6,20),blur=6),(120,255,140),.35)
    # A gnarled dead oak, tapering branches and a visible root flare.
    tx=1145
    trunk=c.mask(lambda p:p.poly([(tx-44,g),(tx-18,g-13),(tx-10,g-44),(tx-14,g-103),(tx-7,g-158),
                                   (tx-10,g-202),(tx-2,g-236),(tx+10,g-234),(tx+6,g-200),(tx+14,g-169),
                                   (tx+7,g-125),(tx+17,g-77),(tx+16,g-30),(tx+31,g-9),(tx+48,g)]))
    # Parent limbs are polygons, so their branch junctions taper naturally.
    limbs=[[(tx-2,g-195),(tx-42,g-223),(tx-77,g-247),(tx-139,g-260),(tx-180,g-300),(tx-146,g-255),(tx-77,g-235),(tx-38,g-207),(tx+9,g-180)],
           [(tx+4,g-179),(tx+43,g-210),(tx+78,g-236),(tx+151,g-250),(tx+79,g-227),(tx+47,g-199),(tx+9,g-163)],
           [(tx-4,g-228),(tx+14,g-277),(tx+25,g-302),(tx+50,g-340),(tx+31,g-298),(tx+23,g-271),(tx+9,g-220)]]
    twigs=[[(tx-109,g-248),(tx-119,g-278),(tx-113,g-304)],[(tx-146,g-266),(tx-166,g-263),(tx-188,g-274)],
           [(tx-70,g-242),(tx-78,g-273),(tx-64,g-290)],[(tx-35,g-218),(tx-52,g-251),(tx-49,g-265)],
           [(tx+78,g-233),(tx+99,g-271),(tx+109,g-290)],[(tx+111,g-240),(tx+140,g-267),(tx+161,g-272)],
           [(tx+22,g-292),(tx+9,g-316),(tx+11,g-328)],[(tx+35,g-317),(tx+62,g-322),(tx+74,g-332)]]
    tree=np.maximum(trunk,c.mask(lambda p:([p.poly(q) for q in limbs],[p.line(q,2.5) for q in twigs])))
    c.put(tree,(27,20,24))
    c.put(tree*c.mask(lambda p:[p.line(q,2) for q in [[(tx-13,g-6),(tx-3,g-43),(tx-7,g-100),(tx+1,g-155),(tx-3,g-208)],[(tx+12,g-9),(tx+8,g-48),(tx+12,g-87),(tx+4,g-125)],[(tx-2,g-187),(tx-41,g-216),(tx-77,g-239),(tx-140,g-258)],[(tx+5,g-172),(tx+46,g-202),(tx+80,g-231),(tx+143,g-246)]]]),(79,45,44),.8)
    c.put(tree*c.mask(lambda p:p.ellipse(tx+3,g-86,5,14)),(11,8,11))
    rim(c,tree,.68)
    # Individual chain links hang from the main limb, not from open air.
    for j,y in enumerate(range(g-243,g-167,6)):
        cx=tx+121+j*.09
        if j%2==0:
            c.put(c.mask(lambda p:p.ring(cx,y,2.8,1.15)),(112,89,85))
        else:
            c.put(c.mask(lambda p:p.line([(cx,y-3),(cx,y+3)],1.4)),(89,75,75))
    c.put(c.mask(lambda p:p.ring(tx+123,g-160,9,1.8)),(107,87,84))
    # Birds' feet meet the actual branch surfaces.
    for bx,by,d in ((tx-137,g-259,1),(tx-69,g-241,-1),(tx+77,g-236,1),(tx+140,g-248,-1),(tx+46,g-335,1)):
        c.put(c.mask(lambda p:(p.line([(bx-2,by-5),(bx-2,by),(bx+2,by)],1),p.line([(bx+2,by-5),(bx+2,by)],1))), (38,28,29))
        c.put(c.mask(lambda p:(p.ellipse(bx,by-7,7.5,6),p.ellipse(bx+6*d,by-13,4),p.poly([(bx+9*d,by-14),(bx+15*d,by-12),(bx+9*d,by-11)]),p.poly([(bx-6*d,by-6),(bx-17*d,by-2),(bx-6*d,by-1)]))),(13,10,14))
        c.put(c.mask(lambda p:p.ellipse(bx-2*d,by-7,4.5,3.3)),(43,29,33))
        c.put(c.mask(lambda p:p.ellipse(bx+7*d,by-14,.8)),RIM)
    # Broken wheel and lantern retain their original locations.
    wx,wy,r=1316,g-22,22
    c.put(c.mask(lambda p:(p.ring(wx,wy,r,3.8),[p.line([(wx,wy),(wx+r*math.cos(a),wy+r*math.sin(a))],2.7) for a in np.linspace(.3,math.tau-.6,7)],p.ellipse(wx,wy,5))),(57,38,35))
    c.put(c.mask(lambda p:p.ring(wx,wy,r,1.3)),(108,78,69))
    c.put(c.mask(lambda p:p.ellipse(wx,wy,2.1)),(138,115,96))
    c.put(c.mask(lambda p:p.poly([(1340,g),(1354,g-4),(1356,g-16),(1342,g-14)])),(64,45,35))
    c.put(c.mask(lambda p:p.poly([(1343,g-4),(1351,g-6),(1353,g-14),(1345,g-12)])),(215,91,46))
    c.light(c.mask(lambda p:p.ellipse(1347,g-8,6),blur=3),RIM,.6)
    # Low fog along the road.
    rng = c.rand("fog")
    for _ in range(18):
        fx, fw = rng.uniform(X0, X1), rng.uniform(60, 160)
        c.put(c.mask(lambda p: p.ellipse(fx, g - rng.uniform(4, 14), fw, rng.uniform(10, 18)), blur=10), FOG, 0.12)


PIECES: Dict[str, Piece] = {
    "evil_forest_roadside": Piece((X0, TOP, X1, FLOOR), roadside),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
