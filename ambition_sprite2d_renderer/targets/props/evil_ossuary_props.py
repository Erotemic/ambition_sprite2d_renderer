"""The ossuary of the other founders (`evil_other_founders`, the Evil
dimension): behind a cracked wall at the catacombs' west end, where the
castle put the founders before the founder: six of them, struck from the
record and from their busts.

Use the room dimensions in `evil_moor/make_specs.py`.

- `catacombs_cracked_wall`: the wall the castle bricked over the way west:
  skulls set in mortar, cracked through (the look of a breakable wall:
  hit it).
- `ossuary_room`: six busts on plinths, their faces chiselled off, each in
  his own hat (a tricorn, a crown, a mitre, a top hat, a bowler, a fez); a
  sunburst of thigh bones on the wall; candles; a brass plaque, scratched
  out.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .evil_catacombs_props import BONE, BONE_DARK, CANDLE, STONE_DARK, catacomb_vault
from .evil_inn_props import PAL

W, FLOOR, CEILING = 640, 512, 32
CRACK = (16, 48, FLOOR - 112)
BRASS = (190, 150, 70)
MARBLE = (196, 190, 182)
MARBLE_DARK = (140, 134, 128)
HATS = ((40, 36, 40), (220, 180, 80), (230, 226, 216), (30, 28, 32), (50, 44, 40), (150, 40, 40))


def cracked_wall(c, k):
    x0, x1, y0 = CRACK
    m = c.mask(box(x0, y0, x1, FLOOR))
    c.put(m, (46, 40, 42))
    # Uneven mortar courses, with complete skulls laid in the infill.
    c.put(m * c.mask(lambda p: [p.line([(x0, y), (x1, y+1)], 1.2)
                                for y in range(y0+16, FLOOR, 16)]), (86, 75, 69))
    for j, y in enumerate(range(y0+9, FLOOR-2, 16)):
        x = x0 + (10 if j % 2 == 0 else 22)
        c.put(c.mask(lambda p: (p.ellipse(x,y-2,7.1,6.2),
              p.poly([(x-5,y),(x+5,y),(x+3.8,y+6),(x-3.7,y+6)]))), BONE_DARK)
        c.put(c.mask(lambda p: p.line([(x-5,y-5),(x-2,y-7),(x+2,y-7)],1.2)), BONE, .85)
        c.put(c.mask(lambda p: (p.ellipse(x-2.6,y-1,1.6,2),p.ellipse(x+2.6,y-1.3,1.7,2),
                                p.poly([(x,y+1),(x-1.3,y+3),(x+1.3,y+3)]))), (35,29,30))
        c.put(c.mask(lambda p: [p.line([(x+dx,y+4),(x+dx,y+6)],.75) for dx in (-2,0,2)]), (65,54,48))
    # Deep fracture remains conspicuous at gameplay scale.
    fracture=[(x0+18,y0),(x0+13,y0+18),(x0+10,y0+30),(x0+16,y0+43),
              (x0+22,y0+56),(x0+15,y0+70),(x0+8,y0+84),(x0+13,y0+101),(x0+16,FLOOR)]
    branches=[[(x0+22,y0+56),(x0+28,y0+61),(x1,y0+64)],
              [(x0+10,y0+30),(x0+3,y0+33),(x0,y0+41)]]
    c.put(m*c.mask(lambda p:p.line([(x+1.7,y) for x,y in fracture],2.5)),(129,109,94),.85)
    c.put(m*c.mask(lambda p: (p.line(fracture,2.6),[p.line(q,1.4) for q in branches])),(14,10,12))


def stone_shelf(c, x0, x1, y):
    for x in (x0+14,x1-14):
        c.put(c.mask(lambda p: p.poly([(x-11,y+12),(x+12,y+12),(x+6,y+26),(x-5,y+39),(x-11,y+39)])),(58,49,50))
        c.put(c.mask(lambda p: p.line([(x-9,y+16),(x+8,y+16),(x+3,y+25),(x-7,y+36)],1.5)),(117,98,87))
    c.put(c.mask(box(x0,y,x1,y+16)),(99,83,78))
    c.put(c.mask(box(x0,y,x1,y+3)),(174,151,132))
    c.put(c.mask(box(x0+2,y+11,x1-2,y+15)),(70,58,59))
    c.put(c.mask(lambda p:[p.line([(x,y+4),(x-1,y+11)],1) for x in range(x0+26,x1-4,27)]),(62,51,54))


def room(c, k):
    catacomb_vault(c, 16, W-16)
    # A mortuary relief: real long-bone ends, a jaw and a recessed skull.
    cx, cy = W/2, 128
    c.put(c.mask(lambda p:p.ellipse(cx,cy,79,79)),(44,36,39))
    c.put(c.mask(lambda p:p.ring(cx,cy,78,3)),(108,87,76))
    c.put(c.mask(lambda p:p.ring(cx,cy,72,1.3)),(137,111,83),.7)
    shafts=[]; tips=[]; highlights=[]
    for a in np.linspace(0,2*np.pi,16,endpoint=False):
        u=np.array([np.cos(a),np.sin(a)]); v=np.array([-u[1],u[0]])
        start=np.array([cx,cy])+30*u; end=np.array([cx,cy])+65*u
        shafts.append([tuple(start),tuple(end)])
        highlights.append([tuple(start-1.2*v),tuple(end-1.2*v)])
        for q in (start,end):
            for d in (-2.4,2.4):
                tips.append(tuple(q+d*v))
    c.put(c.mask(lambda p:[p.line(q,5.4) for q in shafts]),(160,139,113))
    c.put(c.mask(lambda p:[p.ellipse(x,y,3.8,3.6) for x,y in tips]),(181,159,131))
    c.put(c.mask(lambda p:[p.line(q,1.35) for q in highlights]),BONE,.8)
    c.put(c.mask(lambda p:(p.ellipse(cx,cy-5,21,19),p.poly([(cx-15,cy+2),(cx+15,cy+2),(cx+11,cy+19),(cx-11,cy+19)]))),BONE_DARK)
    c.put(c.mask(lambda p:p.ellipse(cx,cy-8,19,15)),BONE)
    c.put(c.mask(lambda p:(p.ellipse(cx-8,cy-4,5.5,6.2),p.ellipse(cx+8,cy-4,5.2,6.4),p.poly([(cx,cy+2),(cx-3,cy+9),(cx+3,cy+9)]))),(39,32,34))
    c.put(c.mask(lambda p:(p.rect(cx-9,cy+12,cx+9,cy+14),[p.line([(cx+dx,cy+11),(cx+dx,cy+18)],.8) for dx in (-6,-3,0,3,6)])),(75,61,52))
    # Leave the two existing game-supplied lines of text unobscured.
    c.put(c.mask(box(211,204,429,263)),(48,40,42))
    c.put(c.mask(box(214,207,426,260)),(132,105,72))
    c.put(c.mask(box(218,210,422,257)),(50,40,44))
    c.put(c.mask(lambda p:[p.ellipse(x,y,1.8) for x in (217,423) for y in (210,257)]),(208,164,95))
    stone_shelf(c,144,224,448)
    stone_shelf(c,256,384,384)
    stone_shelf(c,416,496,448)
    c.put(c.mask(box(281,379,359,384)),(87,69,59))
    # Place both pairs on their actual ledges. The taller inner pedestals
    # preserve the stepped arrangement without leaving busts suspended.
    positions=((70,512,48),(164,448,48),(204,448,86),(436,448,86),(476,448,48),(570,512,48))
    for i,(x,base,height) in enumerate(positions):
        top=base-height
        half=19 if i in (1,2,3,4) else 25
        c.put(c.mask(box(x-half,base-7,x+half,base)),(121,111,105))
        c.put(c.mask(box(x-half+3,top,x+half-3,base-7)),(129,118,111))
        c.put(c.mask(box(x-half+5,top+5,x+half-5,base-10)),(155,143,134))
        c.put(c.mask(box(x-half,top-5,x+half,top+1)),(189,175,164))
        c.put(c.mask(box(x-half+2,top+1,x+half-2,top+4)),(99,87,83))
        c.put(c.mask(box(x-12,top+12,x+12,top+25)),(105,83,51))
        c.put(c.mask(box(x-10,top+14,x+10,top+23)),(176,138,69))
        c.put(c.mask(lambda p:[p.line([(x+dx,top+14),(x+dx+4,top+23)],1) for dx in (-9,-3,3)]),(65,49,43))
        # Sculpted shoulders, collar and broken face on each distinct bust.
        neck=top-25; head=top-42
        c.put(c.mask(lambda p:p.poly([(x-18,top-5),(x-16,top-15),(x-8,neck),(x-7,head+10),(x+7,head+10),(x+8,neck),(x+16,top-15),(x+18,top-5)])),MARBLE_DARK)
        c.put(c.mask(lambda p:p.poly([(x-17,top-5),(x-14,top-15),(x-7,neck),(x-2,neck+9),(x+7,neck),(x+15,top-14),(x+17,top-5)])),MARBLE)
        c.put(c.mask(lambda p:p.poly([(x-8,neck),(x,neck+11),(x+8,neck),(x+4,top-8),(x-2,top-8)])),(118,106,102))
        c.put(c.mask(lambda p:p.poly([(x-8,neck),(x-13,neck+6),(x-3,neck+10),(x-4,neck+2)])),(226,215,200))
        c.put(c.mask(lambda p:p.ellipse(x,head,15.5,19)),MARBLE)
        c.put(c.mask(lambda p:(p.ellipse(x-13,head,3,5),p.ellipse(x+13,head,3,5))),MARBLE_DARK)
        # Chisel marks are chipped stone, not a gray rectangle across a face.
        damage=[(x-10,head-11),(x-2,head-13),(x+9,head-10),(x+11,head-1),
                (x+6,head+9),(x-1,head+12),(x-9,head+7),(x-12,head-3)]
        c.put(c.mask(lambda p:p.poly(damage)),(119,108,103))
        c.put(c.mask(lambda p:[p.line([(x+dx,head-9),(x+dx+1.8,head+1),(x+dx-.8,head+7)],1.1) for dx in (-7,-3,1,5)]),(80,70,69),.85)
        c.put(c.mask(lambda p:p.line(damage[:3],1.3)),(232,218,201))
        hat=HATS[i]; y=head-16
        if i==0:
            c.put(c.mask(lambda p:p.poly([(x-22,y+3),(x-18,y-8),(x-5,y-5),(x,y-15),(x+6,y-5),(x+18,y-8),(x+22,y+3),(x,y+1)])),hat)
            c.put(c.mask(lambda p:p.line([(x-21,y+2),(x,y-1),(x+21,y+2)],1.8)),(150,129,88))
        elif i==1:
            c.put(c.mask(lambda p:p.poly([(x-15,y+4),(x-15,y-12),(x-7,y-5),(x,y-17),(x+7,y-5),(x+15,y-12),(x+15,y+4)])),hat)
            c.put(c.mask(box(x-15,y,x+15,y+4)),(150,109,42))
            c.put(c.mask(lambda p:[p.ellipse(x+dx,y-3,1.9,2.5) for dx in (-10,0,10)]),(111,49,46))
        elif i==2:
            c.put(c.mask(lambda p:p.poly([(x-13,y+4),(x-11,y-13),(x,y-27),(x+11,y-13),(x+13,y+4)])),hat)
            c.put(c.mask(lambda p:(p.rect(x-2,y-22,x+2,y+4),p.rect(x-12,y-1,x+12,y+3))),(174,131,54))
            c.put(c.mask(lambda p:p.line([(x-11,y-2),(x-8,y-13),(x,y-24)],1.2)),(249,241,217))
        elif i==3:
            c.put(c.mask(lambda p:(p.rect(x-18,y,x+18,y+4),p.poly([(x-12,y),(x-13,y-31),(x+13,y-31),(x+12,y)]))),hat)
            c.put(c.mask(box(x-12,y-7,x+12,y-1)),(85,62,59))
            c.put(c.mask(box(x-11,y-29,x-8,y-9)),(62,55,58))
        elif i==4:
            c.put(c.mask(lambda p:(p.ellipse(x,y-3,15,13),p.rect(x-18,y,x+18,y+3))),hat)
            c.put(c.mask(box(x-13,y-4,x+13,y)),(93,78,65))
            c.put(c.mask(lambda p:p.line([(x-12,y-8),(x-8,y-13),(x,y-15)],1.4)),(103,91,82))
        else:
            c.put(c.mask(lambda p:p.poly([(x-14,y+4),(x-11,y-18),(x+11,y-18),(x+14,y+4)])),hat)
            c.put(c.mask(lambda p:(p.ellipse(x,y-18,11,2),p.line([(x,y-18),(x+9,y-11),(x+11,y-3)],1.5))),(67,42,42))
            c.put(c.mask(lambda p:p.line([(x-10,y-16),(x-12,y+1)],1.5)),(196,84,76))
    for x,y in ((131,416),(249,351),(391,351),(509,416)):
        c.light(c.mask(lambda p:p.ellipse(x,y+6,58,55),blur=12),CANDLE,.19)
        c.put(c.mask(lambda p:(p.rect(x-8,y+19,x+8,y+23),p.poly([(x-6,y+23),(x+7,y+23),(x-4,y+33),(x-6,y+33)]))),(99,70,45))
        c.put(c.mask(lambda p:(p.rect(x-3,y+4,x+3,y+19),p.rect(x-4,y+9,x-2,y+15))),(220,208,180))
        c.put(c.mask(lambda p:p.poly([(x,y-6),(x+3,y),(x+1,y+4),(x-2,y+4),(x-3,y)])),(255,178,87))
        c.put(c.mask(lambda p:p.ellipse(x,y+1,1.3,2.8)),(255,238,184))


PIECES: Dict[str, Piece] = {
    "catacombs_cracked_wall": Piece((CRACK[0], CRACK[2], CRACK[1], FLOOR), cracked_wall),
    "ossuary_room": Piece((16, 0, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
