"""The Unlit (the Magical dimension, Mary-O's): where the void is hostile.
Black and white, as the void's own things are.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/magical/make_specs.py`:

- `magical_void_coliseum` (1920 by 1280, floor y 1216): `coliseum_stand_west`,
  `coliseum_stand_east`, the stands either side of the ring, tier on tier,
  and on them the crowd: void stars, come to watch the void learn to fight. Grey
  edges, not white: they are not the ground and they do not fight.
- `ring_seat`: the champion's seat behind the ring's top platform (its walk
  y 926, x 840..1080), empty, in grey line: CHAMPION (vacant).
- `magical_void_ledges` (floor y 576, roof y 64; a gap 160 wide between each
  piece of floor, a one-way ledge over it at y 466, 40 past each side):
  `ledges_gap`, drawn at the first gap (x 520..680) and placed at each:
  the chains that hang the ledge from the roof, and under the floor's line,
  pieces of the castle falling away into the void.
- `magical_void_wastes` (2560 wide, floor y 576): `wastes_dead_things`, what
  the void left out here, in grey line: the star trees with nothing on them,
  a lamp on its side, a wheel.

Animations: ``idle``; debris beneath the ledges falls in a loop. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._void_motion import animated_target, envelope
from .magical_void_depths_props import EDGE, GREY, PAL, VOID, dashed, rounded_star, round_corners

#: The stands' edges are grey: in the void a white edge is a thing you can
#: stand on or be hit by (the terrain, the void's creatures); the crowd is
#: neither.
DIM = (87, 87, 87)


def dim_poly(c, pts, edge=1.4):
    c.put(c.mask(lambda p:p.poly(pts)),VOID)
    c.put(c.mask(lambda p:p.line([*pts,pts[0]],edge)),DIM)

RING_FLOOR = 1216
STAND_W = 440
STAND_TOP = 760
WASTES_FLOOR = 576


def stand(c,x0,x1,toward):
    """A continuous stepped grandstand and a crowd facing the center.

    Keep the seats and spectators grey: they are scenery, not combatants
    or additional collision surfaces.
    """
    tiers=5; rise=(RING_FLOOR-STAND_TOP)/tiers; width=(x1-x0)/tiers
    def X(u): return x0+u if toward>0 else x1-u
    tops=[(i*width,STAND_TOP+i*rise) for i in range(tiers)]
    contour=[(X(0),RING_FLOOR),(X(0),STAND_TOP)]
    for i,(u,y) in enumerate(tops):
        contour.append((X(u+width),y))
        if i<tiers-1: contour.append((X(u+width),y+rise))
    contour.append((X(x1-x0),RING_FLOOR))
    c.put(c.mask(lambda p:p.poly(contour)),(12,12,12))
    c.put(c.mask(lambda p:p.line(contour,2.2)),DIM)
    # Recessed arched openings in the wall below each tier, with a continuous
    # base and shallow cornices; architecture rather than five plain blocks.
    openings=[]; trim=[]; steps=[]
    for i,(u,y) in enumerate(tops):
        cx=X(u+width/2); a,b=sorted((X(u),X(u+width)))
        c.put(c.mask(lambda p:p.rect(a+1,y+2,b-1,min(y+10,RING_FLOOR))), (57,57,57))
        steps.append([(a+2,y+2),(b-2,y+2)])
        lo=y+31; hi=RING_FLOOR-22
        if hi-lo>30:
            rr=min(23,(hi-lo)/2)
            openings.append((cx-rr,lo,cx+rr,hi))
        for yy in range(int(y+18),RING_FLOOR-13,37): trim.append([(a+5,yy),(b-5,yy)])
    c.put(c.mask(lambda p:[p.arch(*v) for v in openings]),(37,37,37))
    c.put(c.mask(lambda p:[p.arch(a+2,y+3,b-2,e-3) for a,y,b,e in openings]),VOID)
    recess = c.mask(lambda p:[p.arch(*v) for v in openings])
    c.put(c.mask(lambda p:[p.line(q,.9) for q in trim])*(1-recess),(36,36,36))
    c.put(c.mask(lambda p:[p.line(q,1.5) for q in steps]),(110,110,110))
    c.put(c.mask(lambda p:p.line([(x0,RING_FLOOR-9),(x1,RING_FLOOR-9)],2)),DIM)
    # Three spectators per tier, with independently authored sizes, lean and
    # expressions. They sit in front of the rear lip, never on a second row.
    rng=c.rand('stands',toward); shapes=[]; eyes=[]; mouths=[]
    for i,(u,y) in enumerate(tops):
        for j in range(3):
            sx=X(u+16+j*27+rng.uniform(-2,2)); r=rng.uniform(11,15); sy=y-r*.70
            tilt=toward*rng.uniform(.08,.33)
            pts=rounded_star(sx,sy,r,.51,tilt,.20); shapes.append(pts)
            ex=sx+toward*r*.22; ey=sy-r*.10
            for off in (-.20,.20):
                x=ex+off*r
                # Short angular eyes, pointed toward the ring.
                eyes.append([(x-2.4,ey-1.3),(x+2.1,ey-.6),(x+1.3,ey+1.5)])
            if (i+j)%3==0: mouths.append([(ex-2,sy+4),(ex+2,sy+4)])
    c.put(c.mask(lambda p:[p.poly(q) for q in shapes]),VOID)
    c.put(c.mask(lambda p:[p.line(q+[q[0]],1.45) for q in shapes]),(131,131,131))
    c.put(c.mask(lambda p:[p.poly(q) for q in eyes]),(179,179,179))
    c.put(c.mask(lambda p:[p.line(q,.85) for q in mouths]),(127,127,127))


def stand_west(c, k):
    stand(c, 40, 40 + STAND_W, 1)


def stand_east(c, k):
    stand(c, 1880 - STAND_W, 1880, -1)


def dead_things(c,k):
    """The star trees and discarded things have lost their substance.
    Render the surviving contours, with the brightest edges reserved for
    real terrain and enemies elsewhere in the room.
    """
    f=WASTES_FLOOR; pale=(113,113,113); faint=(73,73,73)
    # Skeletal tree silhouettes with crooked forks and a few erased crown
    # fragments. Different shapes on each tree, not three copied circles.
    for idx,(x,s,lean) in enumerate(((420,1.0,-.035),(1180,.8,.12),(2100,1.1,-.09))):
        def pts(q): return [(x+(a+lean*(-b))*s,f+b*s) for a,b in q]
        trunk=pts([(-27,0),(-14,-17),(-9,-84),(-17,-143),(-61,-189),(-56,-205),(-16,-174),(-4,-210),(-16,-257),(-5,-265),(9,-218),(30,-256),(42,-251),(21,-200),(62,-231),(68,-216),(30,-177),(17,-132),(14,-71),(25,-13),(35,0)])
        c.put(c.mask(lambda p:p.poly(trunk)),VOID)
        dashed(c,trunk+[trunk[0]],2.0,37,11,pale,.86)
        branches=[[(1,-5),(2,-80),(-5,-133),(-23,-163)],[(12,-156),(9,-192),(12,-221)],[(-28,-176),(-48,-191)]]
        for q in branches: dashed(c,pts(q),1.2,20,15,faint,.85)
        # Fragments of the original leafy crown left like erased chalk.
        for a,b,r in ((-66,-224,48),(0,-270,56),(66,-235,44)):
            arc=pts([(a+r*math.cos(t),b+r*.68*math.sin(t)) for t in [math.pi*.92+i*math.pi*1.12/24 for i in range(25)]])
            dashed(c,arc,1.4,18+idx*4,24,faint,.8)
        # A tiny hollow where star fruit once hung.
        if idx!=1:
            q=rounded_star(x+23*s,f-215*s,9*s,.5,.3)
            dashed(c,q+[q[0]],1.1,14,8,faint,.7)
    # A recognizable broken lamppost: foot, parallel stem, empty collar and
    # detached star head.
    x=760
    pole=[(x,f-2),(x+6,f-16),(x+18,f-16),(x+20,f-11),(x+118,f-11),(x+130,f-17),(x+140,f-13),(x+140,f-3),(x+122,f-5),(x+19,f-4),(x+18,f-2)]
    c.put(c.mask(lambda p:p.line(pole,1.7)),pale)
    q=rounded_star(x+168,f-17,18,.51,.45)
    c.put(c.mask(lambda p:p.line(q+[q[0]],1.7)),pale)
    c.put(c.mask(lambda p:p.line([(x+161,f-31),(x+164,f-18),(x+158,f-12)],1.0)),faint)
    # Half-buried double wheel rim, several spokes missing.
    x=1640; cy=f-9
    for r in (41,35):
        q=[(x+r*math.cos(a),cy+r*math.sin(a)) for a in [math.pi+i*math.pi/28 for i in range(29)]]
        dashed(c,q,1.8,43,10,pale,.85)
    c.put(c.mask(lambda p:[p.line([(x,cy),(x+34*math.cos(a),cy+34*math.sin(a))],1.6) for a in (3.45,4.14,5.0,5.78)]),pale)
    c.put(c.mask(lambda p:p.ring(x,cy,6,1.5)),pale)
    # The small eyes remain, but subordinate to actual enemies.
    c.put(c.mask(lambda p:[p.poly([(x-3,f-62),(x+4,f-60),(x+2,f-56)]) for x in (2380,2396)]),EDGE)


def fallen_branch(c,k):
    # Exact authored walk profile. The branch's bark forks down, not into
    # additional invisible collision surfaces above the walk line.
    top=[(944,512),(996,512),(1032,496),(1080,468),(1140,432),(1204,400),(1264,376),(1280,368),(1328,368)]
    bottom=[(1326,379),(1290,382),(1253,402),(1210,422),(1164,451),(1146,477),(1120,493),(1128,472),(1087,499),(1031,526),(991,535),(965,530),(934,541),(945,526)]
    shape=top+bottom
    c.put(c.mask(lambda p:p.poly(shape)),VOID)
    c.put(c.mask(lambda p:p.line(shape+[shape[0]],1.7)),GREY)
    c.put(c.mask(lambda p:p.line(top,2.3)),EDGE)
    grain=[[(952,519),(990,523),(1035,505),(1092,473)],[(1045,512),(1099,480),(1141,450),(1190,421)],[(1152,446),(1202,414),(1266,385),(1305,374)],[(968,520),(974,525),(970,530)],[(1227,402),(1240,398),(1248,390)]]
    c.put(c.mask(lambda p:[p.line(q,1.4) for q in grain]),DIM)
    c.put(c.mask(lambda p:p.line([(1128,467),(1140,457),(1145,451)],1.2)),GREY)


GAP = (520, 680)
LEDGE_Y, ROOF_Y = WASTES_FLOOR - 110, 64


def chain(c,x,y0,y1):
    # Linked, alternate-facing chain with end mounts and a platform clevis.
    c.put(c.mask(lambda p:p.poly([(x-7,y0),(x+7,y0),(x+4,y0+12),(x-4,y0+12)])),DIM)
    ys=range(int(y0+8),int(y1)-5,12)
    c.put(c.mask(lambda p:[p.ellipse(x,y+6,3.6 if i%2==0 else 2.2,6.7) for i,y in enumerate(ys)]),GREY)
    c.put(c.mask(lambda p:[p.ellipse(x,y+6,1.9 if i%2==0 else .6,4.9) for i,y in enumerate(ys)]),VOID)
    c.put(c.mask(lambda p:p.ellipse(x,y1-7,5.4,7)),GREY)
    c.put(c.mask(lambda p:p.ellipse(x,y1-7,2.7,4.1)),VOID)


def gap(c,k, *, moving=True):
    x0,x1=GAP
    chain(c,x0-30,ROOF_Y,LEDGE_Y); chain(c,x1+30,ROOF_Y,LEDGE_Y)
    f=WASTES_FLOOR; rng=c.rand('gap_stone'); fragments=[]
    # Jagged remnants, concentrated under each original lip rather than a
    # regular row of diamonds in the middle of the hazard.
    for i in range(11):
        dx=rng.uniform(12,148); dy=rng.uniform(10,52); r=rng.uniform(4,13)*(1-dy/100)
        a=rng.uniform(-1,1)
        q=[(x0+dx+r*math.cos(a+j*math.tau/5),f+dy+r*math.sin(a+j*math.tau/5)*.72) for j in range(5)]
        fragments.append(q)
    if moving:
        c.put(c.mask(lambda p:[p.poly(q) for q in fragments]),VOID)
        c.put(c.mask(lambda p:[p.line(q+[q[0]],1.1) for q in fragments]),GREY,.75)
    return fragments


def transfer_step(c,k):
    pts=[(0,0),(96,0),(86,9),(75,11),(57,15),(46,11),(34,14),(14,9)]
    c.put(c.mask(lambda p:p.poly(pts)),VOID)
    c.put(c.mask(lambda p:p.line(pts[1:]+pts[:1],1.2)),GREY)
    c.put(c.mask(lambda p:p.line(pts[:2],2)),EDGE)
    c.put(c.mask(lambda p:p.line([(29,1),(33,6),(34,14)],1)),DIM)
    c.put(c.mask(lambda p:p.line([(69,1),(64,5),(67,9)],1)),DIM)


SEAT_X, SEAT_WALK = 960, RING_FLOOR - 290


def seat(c,k):
    x,f=SEAT_X,SEAT_WALK
    # A tall, empty champion's chair with a carved star crown. Leave the
    # middle quiet behind the room's actual champion label.
    shape=[(x-45,f),(x-45,f-142),(x-55,f-167),(x-39,f-181),(x-28,f-180),(x,f-205),(x+28,f-180),(x+39,f-181),(x+55,f-167),(x+45,f-142),(x+45,f)]
    shape=round_corners(shape,.12)
    c.put(c.mask(lambda p:p.poly(shape)),VOID)
    c.put(c.mask(lambda p:p.line(shape+[shape[0]],2.1)),(115,115,115))
    trim=[(x-34,f-48),(x-34,f-145),(x-41,f-165),(x-25,f-169),(x,f-191),(x+25,f-169),(x+41,f-165),(x+34,f-145),(x+34,f-48)]
    c.put(c.mask(lambda p:p.line(trim,1.1)),DIM)
    q=rounded_star(x,f-164,14,.5)
    c.put(c.mask(lambda p:p.line(q+[q[0]],1.7)),(135,135,135))
    # Worn cushion, shaped arms with curled terminals, connected plinth.
    c.put(c.mask(lambda p:p.poly([(x-48,f-56),(x+48,f-56),(x+44,f-38),(x-44,f-38)])),(42,42,42))
    c.put(c.mask(lambda p:p.line([(x-47,f-54),(x+47,f-54)],2)),GREY,.75)
    for s in (-1,1):
        pts=[(x+s*a,f+y) for a,y in ((44,-50),(44,-67),(51,-76),(61,-76),(65,-67),(64,-54),(60,-45),(60,-10),(65,-4),(65,0),(43,0),(43,-8),(47,-14),(47,-43))]
        c.put(c.mask(lambda p:p.poly(pts)),VOID)
        c.put(c.mask(lambda p:p.line(pts+[pts[0]],1.7)),(103,103,103))
        c.put(c.mask(lambda p:p.ring(x+s*56,f-66,5,1.1)),DIM)
    c.put(c.mask(lambda p:p.rect(x-58,f-38,x+58,f-29)),(24,24,24))
    c.put(c.mask(lambda p:p.line([(x-58,f-38),(x+58,f-38)],1.8)),DIM)
    c.put(c.mask(lambda p:p.line([(x-60,f-5),(x+60,f-5)],1.8)),DIM)


PIECES: Dict[str, Piece] = {
    "coliseum_stand_west": Piece((30, STAND_TOP - 40, 40 + STAND_W + 10, RING_FLOOR), stand_west),
    "coliseum_stand_east": Piece((1880 - STAND_W - 10, STAND_TOP - 40, 1890, RING_FLOOR), stand_east),
    "ring_seat": Piece((SEAT_X - 70, SEAT_WALK - 212, SEAT_X + 70, SEAT_WALK), seat),
    "ledges_gap": Piece((GAP[0] - 44, ROOF_Y, GAP[1] + 44, WASTES_FLOOR + 64), gap),
    "ledges_transfer_step": Piece((0, 0, 96, 16), transfer_step),
    "wastes_dead_things": Piece((300, WASTES_FLOOR - 340, 2420, WASTES_FLOOR), dead_things, px=1.5),
    "wastes_fallen_branch": Piece((928, 364, 1334, 548), fallen_branch),
}

TARGETS = targets(PIECES, PAL)


def _prepare_gap(m):
    fragments=[]
    def structure(c,k): fragments.extend(gap(c,k,moving=False))
    base=m.tiled(m.base(structure))
    parts=[m.fragment(q,GREY,1.1) for q in fragments]
    def frame(t):
        out=m.frame(); m.layers(out,base)
        for i,(img,(x,y),pivot) in enumerate(parts):
            u=(t+(y-WASTES_FLOOR)/58)%1
            margin=img.height/m.px/2+3
            yy=WASTES_FLOOR+margin+(64-2*margin)*u*u
            xx=x+4*math.sin(math.tau*u+i*.8)
            m.place(out,img,xx,yy,name=f'falling_{i}',pivot=pivot,
                    angle=15*math.sin(math.tau*u+i),opacity=.8*envelope(u,.18))
        return out
    return frame


animated_target(TARGETS,PIECES,PAL,'ledges_gap',[('idle',16,100)],_prepare_gap)

__all__ = ["PIECES", "TARGETS"]
