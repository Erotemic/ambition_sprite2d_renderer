"""The amber vault (`primeval_amber_vault`, the jungle dimension): behind a
cracked wall at the fossil beds' west end, a pocket of amber the survey
missed, and what is in it.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/primeval/tar_pits.py` (`fossil_beds`,
`amber_vault`): the beds' floor (y 576) and the cracked wall over their way
west (x 16..48, 112 high); the vault's floor (y 576), its roof (to y 64).

- `fossil_cracked_wall`: the strata over the way west, cracked through, a
  glow of amber in the crack (the look of a breakable wall: hit it).
- `amber_vault_room`: walls of amber, lit from inside; in it, set like
  jewels: a mosquito (very full), a beetle, a fern, a tiny three-toed foot,
  and a ranger's sandwich (recent; nobody can explain it). A survey peg with
  its flag, planted by the first one in.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .primeval_props import PAL

FLOOR, ROOF = 576, 64
CRACK = (16, 48, FLOOR - 112)
W = 640
ROCK = (150, 118, 96)
ROCK_DARK = (110, 84, 66)
AMBER = (232, 150, 40)
AMBER_DEEP = (190, 100, 20)
AMBER_LIGHT = (255, 210, 110)
INSECT = (50, 34, 22)
FERN = (90, 110, 40)
BREAD = (220, 190, 130)
LETTUCE = (120, 170, 70)
FLAG = (230, 80, 60)


def cracked_wall(c,k):
    x0,x1,y0=CRACK
    m=c.mask(box(x0,y0,x1,FLOOR))
    c.put(m,ROCK)
    c.tone(m*(c.noise("breakable_strata",4,12,2)-.5),.25)
    seams=[[(x0,y),(x0+10,y+2),(x0+22,y-1),(x1,y+2)] for y in range(int(y0)+14,FLOOR,22)]
    c.put(c.mask(lambda p: [p.line(pts,1.7) for pts in seams]),ROCK_DARK)
    c.put(c.mask(lambda p: [p.line([(x,y+1.6) for x,y in pts],.8) for pts in seams]), scale(ROCK,1.25))
    crack=[(x0+20,y0),(x0+16,y0+13),(x0+10,y0+30),(x0+15,y0+42),(x0+22,y0+58),(x0+18,y0+65),(x0+9,y0+88),(x0+14,y0+99),(x0+16,FLOOR)]
    c.put(c.mask(lambda p: (p.line(crack,5),p.line([(x0+10,y0+30),(x0+3,y0+38),(x0,y0+49)],1.3),p.line([(x0+22,y0+58),(x0+28,y0+48),(x1,y0+45)],1.4),p.line([(x0+9,y0+88),(x0+2,y0+91),(x0,y0+96)],1.4))),scale(ROCK_DARK,.65))
    c.put(c.mask(lambda p: p.line(crack,2.7)),AMBER_DEEP)
    c.put(c.mask(lambda p: p.line(crack,1.1)),AMBER_LIGHT)
    c.light(c.mask(lambda p: p.line(crack,4),blur=4),AMBER,.35)


def gem(c,x,y,rx,ry):
    """Irregular resin nodule with polished translucent layers and inclusions."""
    rng=c.rand("resin_nodule",x,y)
    angles=np.linspace(0,2*math.pi,36,endpoint=False)
    contour=[(x+rx*math.cos(a)*f,y+ry*math.sin(a)*f) for a,f in zip(angles,[rng.uniform(.91,1.0) for _ in angles])]
    m=c.mask(lambda p: p.poly(contour))
    c.put(m,scale(AMBER_DEEP,.66))
    inner=[(x+(xx-x)*.91,y+(yy-y)*.9) for xx,yy in contour]
    mi=c.mask(lambda p: p.poly(inner))
    c.put(mi,AMBER)
    c.tone(mi*np.clip((c.y-y)/ry,-1,1),-.25)
    c.put(mi*c.mask(lambda p: p.ellipse(x-rx*.2,y-ry*.26,rx*.72,ry*.61)),AMBER_LIGHT,.33)
    c.put(mi*c.mask(lambda p: p.line(inner[16:27],max(1,rx*.036))),AMBER_LIGHT,.85)
    c.put(mi*c.mask(lambda p: p.line(inner[:12],max(.8,rx*.025))),AMBER_DEEP,.8)
    c.put(mi*c.mask(lambda p: p.line([(x-rx*.72,y-ry*.21),(x-rx*.59,y-ry*.42),(x-rx*.37,y-ry*.61)],max(1,rx*.035))), (255,231,161),.75)
    bubbles=[(x+rng.uniform(-.75,.75)*rx,y+rng.uniform(-.7,.7)*ry,rng.uniform(.7,2.1)) for _ in range(17)]
    c.put(mi*c.mask(lambda p: [p.ring(xx,yy,rr,.6) for xx,yy,rr in bubbles]),AMBER_LIGHT,.5)


def room(c,k):
    wall=c.mask(box(16,ROOF,W-16,FLOOR))
    c.put(wall,mix(AMBER_DEEP,(60,30,10),.44))
    grain=c.noise("amber_vault",10,6,3)
    c.tone(wall*(grain-.5),.6)
    c.put(wall*(grain>.58),AMBER_DEEP,.32)
    # Subtle resin flow lines, enclosed bubbles and cracks in the host rock.
    flows=[[(16+u*608,yy+16*math.sin(u*5+phase)+9*math.sin(u*12+phase)) for u in np.linspace(0,1,50)] for yy,phase in ((100,0),(136,1.1),(250,2),(389,3.4),(510,1.8),(550,4))]
    c.put(wall*c.mask(lambda p: [p.line(pts,6) for pts in flows],blur=2.3),AMBER_DEEP,.45)
    c.put(wall*c.mask(lambda p: [p.line(pts,1.4) for pts in flows]),AMBER_LIGHT,.27)
    rng=c.rand("resin_wall_bubbles")
    bubbles=[(rng.uniform(26,614),rng.uniform(76,564),rng.uniform(.8,4)) for _ in range(145)]
    c.put(wall*c.mask(lambda p: [p.ring(x,y,r,.65) for x,y,r in bubbles]),AMBER_LIGHT,.26)
    c.light(c.mask(lambda p: p.ellipse(W/2,320,300,220),blur=40),AMBER_LIGHT,.27)
    c.put(c.mask(box(16,16,W-16,ROOF)),ROCK_DARK)
    c.put(c.mask(lambda p: p.poly([(16,64),(16,58),(74,52),(138,58),(201,47),(266,58),(330,49),(388,56),(470,51),(544,58),(624,49),(624,64)])),scale(ROCK_DARK,.72))
    c.put(c.mask(lambda p: p.line([(16,62),(74,57),(138,62),(201,52),(266,62),(330,54),(388,60),(470,56),(544,62),(624,54)],1.6)),ROCK)
    # Full mosquito, with six articulated legs, two veined wings and a long proboscis.
    gem(c,320,210,70,56)
    legs=[[(310,211),(299,225),(284,239)],[(315,215),(310,235),(294,252)],[(320,216),(327,234),(322,250)],[(310,205),(301,192),(283,188)],[(315,204),(318,185),(309,172)],[(320,205),(336,191),(348,176)]]
    c.put(c.mask(lambda p: [p.line(pts,1.55) for pts in legs]),INSECT)
    wings=[[(313,207),(302,187),(305,174),(317,175),(332,197),(326,207)],[(319,205),(333,180),(345,174),(352,181),(343,196),(329,209)]]
    c.put(c.mask(lambda p: [p.poly(pts) for pts in wings]),(115,92,50),.8)
    c.put(c.mask(lambda p: [p.poly([(x*.89+cx*.11,y*.89+cy*.11) for x,y in pts]) for pts,cx,cy in [(wings[0],316,192),(wings[1],337,193)]]),(247,222,164),.7)
    c.put(c.mask(lambda p: [p.line(pts,.7) for pts in ([(315,205),(310,185),(307,177)],[(310,185),(319,182)],[(322,205),(339,187),(348,180)],[(339,187),(340,196)])]),(125,97,55),.8)
    c.put(c.mask(lambda p: (p.ellipse(333,217,20,12),p.ellipse(312,208,10,9),p.ellipse(297,204,7,6),p.line([(291,203),(265,194)],1.6),p.line([(296,200),(286,187),(276,181)],.8),p.line([(300,199),(302,184),(294,176)],.8))),INSECT)
    c.put(c.mask(lambda p: p.ellipse(336,218,15,8.5)),(140,41,29))
    c.put(c.mask(lambda p: [p.line([(xx,211),(xx+2,218),(xx,225)],1.1) for xx in (326,333,340,347)]),(83,31,23),.8)
    c.put(c.mask(lambda p: (p.ellipse(332,214,7,2.5),p.ellipse(296,202,2.9,3.1))),(213,109,53),.85)
    # Beetle: symmetrical elytra, thorax, head and six legs.
    gem(c,130,300,40,34)
    c.put(c.mask(lambda p: ([p.line([(130+sign*6,292+i*8),(130+sign*18,289+i*10),(130+sign*23,285+i*13)],1.6) for sign in (-1,1) for i in range(3)], [p.line([(130+sign*3,282),(130+sign*11,273),(130+sign*15,270)],1.0) for sign in (-1,1)],p.ellipse(130,304,13,17),p.ellipse(130,287,11,7),p.ellipse(130,280,6,5))),INSECT)
    c.put(c.mask(lambda p: (p.ellipse(124,304,5.5,13),p.ellipse(136,304,5.5,13))), (101,65,29))
    c.put(c.mask(lambda p: [p.line([(130+sign*8,295),(130+sign*9,305),(130+sign*6,314)],.85) for sign in (-1,1)]), (194,132,48))
    # Preserved fern with opposed lanceolate pinnae.
    gem(c,510,300,44,40)
    rachis=[(497+t*26,332-64*t) for t in np.linspace(0,1,15)]
    c.put(c.mask(lambda p: p.line(rachis,1.6)),scale(FERN,.66))
    pinnae=[]
    for i,(xx,yy) in enumerate(rachis[1:-1],1):
        length=20*(1-i/15)+4
        for sign in (-1,1):
            pinnae.append([(xx,yy),(xx+sign*length*.48,yy-3),(xx+sign*length,yy-9),(xx+sign*length*.62,yy-10),(xx+sign*length*.28,yy-5)])
    c.put(c.mask(lambda p: [p.poly(pts) for pts in pinnae]),FERN)
    c.put(c.mask(lambda p: [p.line([pts[0],pts[2]],.65) for pts in pinnae]),scale(FERN,.7))
    # Three-toed footprint: pad, articulated digit impressions and claw tips.
    gem(c,200,450,36,30)
    c.put(c.mask(lambda p: (p.ellipse(200,459,7,10),p.poly([(195,458),(183,441),(181,434),(188,439),(201,451)]),p.poly([(197,453),(197,435),(200,426),(203,435),(204,453)]),p.poly([(200,451),(213,438),(219,434),(216,442),(205,458)]))),scale(INSECT,1.3),.92)
    c.put(c.mask(lambda p: [p.ellipse(xx,yy,2.8,4) for xx,yy in ((190,446),(200,443),(210,447),(200,455))]),AMBER_DEEP,.38)
    # The anomalously recent sandwich: two slices, lettuce, cheese and filling.
    gem(c,440,460,46,34)
    c.put(c.mask(lambda p: p.poly([(409,474),(469,474),(469,478),(411,478),(408,476)])),scale(BREAD,.65))
    c.put(c.mask(lambda p: p.poly([(408,471),(470,471),(468,475),(411,475)])),BREAD)
    c.put(c.mask(lambda p: p.poly([(411,468),(417,467),(422,469),(428,467),(434,469),(440,467),(446,469),(451,467),(457,469),(463,467),(468,471),(411,472)])),LETTUCE)
    c.put(c.mask(lambda p: p.poly([(413,465),(466,465),(467,468),(449,470),(446,468),(415,469)])),(232,174,62))
    c.put(c.mask(lambda p: p.poly([(409,465),(437,442),(442,441),(470,465),(469,468),(411,468)])),scale(BREAD,.69))
    c.put(c.mask(lambda p: p.poly([(413,464),(438,445),(441,444),(466,464)])),BREAD)
    c.put(c.mask(lambda p: [p.ellipse(xx,yy,rr,.7) for xx,yy,rr in ((435,452,1.2),(441,450,.7),(429,460,1.4),(444,459,1.1),(453,463,.9),(418,462,.8))]),scale(BREAD,.8))
    # The first surveyor's stake, with its number plate.
    c.put(c.mask(box(590,FLOOR-70,594,FLOOR)),(150,120,80))
    c.put(c.mask(box(590,FLOOR-69,591,FLOOR)),(207,174,113))
    c.put(c.mask(box(581,FLOOR-67,603,FLOOR-52)),scale(FLAG,.4))
    c.put(c.mask(box(582.4,FLOOR-65.6,601.6,FLOOR-53.4)),FLAG)
    c.put(c.mask(box(582.4,FLOOR-65.6,601.6,FLOOR-63.8)),scale(FLAG,1.3))
    c.put(c.mask(lambda p: [p.ellipse(x,FLOOR-59.5,1.1) for x in (585,599)]),scale(FLAG,.4))
    c.put(c.mask(lambda p: p.line([(589.6,FLOOR-61),(592,FLOOR-62.6),(592,FLOOR-56)],1.4)),(250,236,206))


PIECES: Dict[str, Piece] = {
    "fossil_cracked_wall": Piece((CRACK[0], CRACK[2], CRACK[1], FLOOR), cracked_wall),
    "amber_vault_room": Piece((16, 16, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
