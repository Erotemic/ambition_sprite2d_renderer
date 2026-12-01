"""Draw the damaged spur from the entry at the east to the west cache."""

from __future__ import annotations

import math
import random
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box
from .eureka_tether_props import detail_window, rect, poly, line, ellipse, fasteners
from .math_town_interiors import letters
from .orbital_station import AMBER, CYAN, HULL, HULL_DARK, RED, STEEL, STEEL_DARK, STEEL_LIGHT, INK

FLOOR, CEILING = 832, 64
HOLES = ((672, 800), (1200, 1360), (1872, 2000))
BULKHEAD = (1504, 1664, 608)
BREACH = (2040, 160, 2260, 440)
PAL = {"stone": HULL, "stone_light": STEEL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}
ARC = (190, 220, 255)
FROST = (220, 236, 246)
CABLE = (40, 40, 46)


def bolt(rng, a, b, n=10, jag=10.0):
    (x0, y0), (x1, y1) = a, b
    pts = [a]
    for i in range(1, n):
        t = i / n
        pts.append((x0 + (x1 - x0) * t + rng.uniform(-jag, jag), y0 + (y1 - y0) * t + rng.uniform(-jag / 2, jag / 2)))
    return pts + [b]


ALLOY = (185, 202, 213)
EXPOSED = (111, 123, 135)
CERAMIC = (219, 205, 177)
COPPER = (175, 109, 67)
SOOT = (32, 35, 41)


def breach(c):
    """Torn, layered pressure hull: outer plating, insulation and inner skin.

    Keep the puncture in its original room-space envelope. A room-coordinate
    seed makes both overlapping scenery targets draw the same scene.
    """
    rng=random.Random('orbital-spur-breach')
    bx0,by0,bx1,by1=BREACH
    cx,cy=(bx0+bx1)/2,(by0+by1)/2
    # Alternating short and long tear lengths, rather than detached spikes.
    radii=(.84,.97,.77,.92,.79,.96,.86,.94,.73,.88,.83,.98,.82,.94,.75,.91,.84,.95)
    angles=[i*math.tau/len(radii) for i in range(len(radii))]
    def ring(extra):
        return [(cx+((bx1-bx0)/2*r+extra)*math.cos(t),
                 cy+((by1-by0)/2*r+extra)*math.sin(t)) for t,r in zip(angles,radii)]
    hole=ring(-6); rim=ring(6); outer=ring(20)
    poly(c,outer,SOOT)
    poly(c,rim,EXPOSED)
    for i,(x,y) in enumerate(rim):
        dx,dy=math.cos(angles[i]),math.sin(angles[i]); nx,ny=-dy,dx
        # Torn insulation showing between two sheets of bent metal.
        prev=rim[(i-1)%len(rim)]; nxt=rim[(i+1)%len(rim)]
        if i%3!=2:
            p0=((prev[0]+x)/2,(prev[1]+y)/2)
            p1=((nxt[0]+x)/2,(nxt[1]+y)/2)
            poly(c,[p0,(x+dx*10,y+dy*10),p1,(x-dx*3,y-dy*3)],CERAMIC if i%2 else (151,160,153))
        if i%2==0:
            base1=(x-nx*12,y-ny*12);base2=(x+nx*13,y+ny*13)
            shoulder=(x+dx*14-nx*8,y+dy*14-ny*8)
            tip=(x+dx*31+nx*(3 if i%4==0 else -6),y+dy*31+ny*(3 if i%4==0 else -6))
            poly(c,[base1,shoulder,tip,(x+dx*20+nx*12,y+dy*20+ny*12),base2],STEEL_DARK)
            poly(c,[base1,shoulder,tip,(x+dx*10,y+dy*10)],STEEL)
            line(c,[shoulder,tip],1.4,ALLOY)
            line(c,[base1,(x+dx*8,y+dy*8),base2],1,EXPOSED)
    poly(c,hole,(6,8,16))
    mask=c.mask(lambda p:p.poly(hole))
    stars=[]
    for _ in range(90):
        x,y=rng.uniform(bx0,bx1),rng.uniform(by0,by1)
        stars.append((x,y,rng.uniform(.45,1.25)))
    c.put(mask*c.mask(lambda p:[p.ellipse(x,y,r) for x,y,r in stars]),(223,237,250),.95)
    c.light(mask*c.mask(lambda p:p.ellipse(cx-45,cy-80,76,65),blur=24),CYAN,.07)
    # Highlights follow the actual torn edge. Short fractures and bare bolts
    # make the rim look like broken construction, not a row of triangles.
    for i,(a,b) in enumerate(zip(hole,hole[1:]+hole[:1])):
        line(c,[a,b],1.8,ALLOY if i%3!=0 else STEEL_DARK)
        if i%3==1:
            dx,dy=math.cos(angles[i]),math.sin(angles[i]); x,y=rim[i]
            q=(x+dx*17,y+dy*17)
            line(c,[q,(q[0]+dx*6-dy*4,q[1]+dy*6+dx*4),(q[0]+dx*14,q[1]+dy*14)],1,INK)
        if i%4==0:
            x,y=outer[i];ellipse(c,x,y,2,2,SOOT)
            ellipse(c,x-.4,y-.5,1.1,1.1,ALLOY)


def emergency_lamp(c,x):
    g=CEILING
    rect(c,x-10,g,x+10,g+10,INK)
    rect(c,x-9,g,x+9,g+7,STEEL)
    rect(c,x-8,g+1,x+8,g+2,ALLOY)
    ellipse(c,x,g+12,8,5,SOOT)
    ellipse(c,x,g+12,6.6,4.1,RED)
    ellipse(c,x-1.5,g+11,3.8,2,(255,177,122))
    for u in (-5,0,5):
        line(c,[(x+u,g+8.5),(x+u,g+15.5)],1,STEEL_DARK)
    # The light still only affects scenery already painted under it.
    c.light(c.mask(lambda p:p.poly([(x-10,g+14),(x+10,g+14),(x+70,g+260),(x-70,g+260)]),blur=18),RED,.2)


def damaged_edge(c,x,d):
    # Preserve the existing deck lip and its height. Expose the corrugated
    # core and a bent metal flap, without drawing a floor across the gap.
    y=FLOOR
    pts=[(x-d*30,y),(x,y),(x+d*10,y-26),(x-d*6,y-30)]
    poly(c,pts,STEEL_DARK)
    poly(c,[(x-d*30,y),(x-d*6,y-30),(x+d*1,y-25),(x-d*9,y-5)],EXPOSED)
    poly(c,[(x-d*25,y),(x-d*3,y-23),(x+d*8,y-26),(x+d*2,y-10),(x,y)],STEEL)
    line(c,[(x-d*30,y),(x-d*6,y-30),(x+d*10,y-26)],1.2,ALLOY)
    for n in (6,11,16):
        line(c,[(x-d*n,y-1),(x-d*(n-4),y-10)],1,SOOT)


def broken_wiring(c,h0,h1):
    mid=(h0+h1)/2
    # Independent deterministic stream per hole: no discontinuity at the
    # overlap, even if only one of the two room targets is rebuilt.
    rng=random.Random(f'spur-wiring-{h0}')
    ends=[(mid-30,FLOOR-120),(mid+6,FLOOR-80),(mid+34,FLOOR-150)]
    for i,(x,y) in enumerate(ends):
        mount=x+(-20,-15,22)[i]; drift=(-18,17,14)[i]
        points=[(mount,CEILING),(mount,CEILING+36),(mount+drift,CEILING+150),
                (mount+drift*.6,y-155),(x+(-5,8,-5)[i],y-55),(x,y-3)]
        line(c,points,7.4,SOOT)
        line(c,points,5.2,((69,83,94),(94,62,45),(56,81,94))[i])
        line(c,[(a-1.3,b) for a,b in points],.9,EXPOSED)
        rect(c,mount-5,CEILING,mount+5,CEILING+11,STEEL_DARK)
        rect(c,mount-4,CEILING+3,mount+4,CEILING+7,ALLOY)
        # Clamp and frayed conductors at each severed end.
        line(c,[(x-4,y-12),(x+4,y-12)],3,STEEL_LIGHT)
        ellipse(c,x,y-4,3.9,4.8,SOOT)
        for q in (-2,0,2):
            line(c,[(x+q,y-6),(x+q*1.4,y-1),(x+q*1.7,y+2)],1.5,COPPER)
        if i<2:
            # Ground the spark in the original hazard gap; end at the
            # existing y=FLOOR+20, not beyond the prop's bottom edge.
            arc=bolt(rng,(x,y+2),(x+(-9,16)[i],FLOOR+20),n=11,jag=10)
            c.light(c.mask(lambda p:p.line(arc,6),blur=5),ARC,.6)
            line(c,arc,1.35,(250,252,255))
            a,b=arc[4],arc[5]
            line(c,[a,(a[0]+(-9 if i==0 else 9),a[1]+6),(b[0]+(-5 if i==0 else 5),b[1]+4)],.8,(167,201,247))


def bulkhead(c):
    x0,x1,kb=BULKHEAD; g=CEILING
    rect(c,x0,g,x1,kb,STEEL_DARK)
    rect(c,x0+3,g,x1-3,kb-3,STEEL)
    rect(c,x0+4,g,x0+9,kb-4,STEEL_LIGHT)
    rect(c,x1-10,g,x1-4,kb-4,SOOT)
    # Bent segmented shutoff plate with ribbed load-bearing sides.
    for y in range(g+16,kb-20,76):
        y1=min(y+62,kb-20)
        rect(c,x0+16,y,x1-16,y1,SOOT)
        rect(c,x0+18,y+2,x1-18,y1-2,(78,91,106))
        rect(c,x0+19,y+2,x1-19,y+4,EXPOSED)
        fasteners(c,[(x0+22,y+7),(x1-22,y+7),(x0+22,y1-7),(x1-22,y1-7)],1.8)
    poly(c,[(x0,kb-120),(x1,kb-150),(x1,kb-110),(x0,kb-90)],SOOT)
    poly(c,[(x0+3,kb-120),(x1-4,kb-149),(x1-4,kb-139),(x0+3,kb-108)],(113,116,114))
    line(c,[(x0+5,kb-116),(x0+45,kb-124),(x0+62,kb-137),(x1-5,kb-147)],1.7,ALLOY)
    # The original hazard edge still ends at the same pass-under height.
    rect(c,x0,kb-14,x1,kb,AMBER)
    band=c.mask(box(x0,kb-14,x1,kb))
    c.put(band*c.mask(lambda p:[p.poly([(x,kb),(x+12,kb),(x+26,kb-14),(x+14,kb-14)]) for x in range(x0-28,x1,28)]),INK)
    rect(c,x0,kb-2,x1,kb,ALLOY)
    rect(c,x0+32,kb-221,x1-32,kb-184,INK)
    rect(c,x0+34,kb-219,x1-34,kb-186,STEEL_DARK)
    letters(c,'BULKHEAD',(x0+x1)/2,kb-215,9,ALLOY,.9,centre=True)
    letters(c,'JAMMED',(x0+x1)/2,kb-201,8,RED,.85,centre=True)
    for x in (x0+14,x1-14):
        ellipse(c,x,kb-204,4,4,SOOT)
        ellipse(c,x,kb-204,2.6,2.6,RED)


def mess(c):
    # The original tipped table, loose trays, cup and calendar. The debris
    # stays at the authored floor line instead of creating a new platform.
    g=FLOOR; tx=324
    poly(c,[(tx,g),(tx+10,g),(tx+70,g-60),(tx+60,g-66)],INK)
    poly(c,[(tx+3,g-2),(tx+8,g-2),(tx+67,g-60),(tx+60,g-63)],STEEL_LIGHT)
    for off in (18,49):
        x=tx+off;y=g-off
        poly(c,[(x,y),(x+4,y-3),(x+20,min(g,y+16)),(x+17,min(g,y+20))],STEEL_DARK)
        line(c,[(x+4,y),(x+17,min(g-1,y+15))],1.3,EXPOSED)
    rect(c,tx+40,g-10,tx+110,g-4,STEEL_DARK)
    rect(c,tx+41,g-9,tx+109,g-7,ALLOY)
    for x in (394,420):
        poly(c,[(x,g),(x+22,g),(x+20,g-5),(x+2,g-5)],SOOT)
        rect(c,x+3,g-4,x+19,g-2,(196,120,60))
        line(c,[(x+5,g-3),(x+17,g-3)],1,(238,191,109))
    # Porcelain cup with an open handle, not a solid tab.
    c.put(c.mask(lambda p:p.ring(461,g-5,2.5,1.3)),(230,230,236))
    poly(c,[(448,g-10),(458,g-10),(457,g-2),(455,g),(451,g),(449,g-2)],(230,230,236))
    ellipse(c,453,g-10,5,1.6,(90,69,53))
    line(c,[(449,g-8),(450,g-3),(452,g-1)],1,(191,194,198))
    # Calendar: day grid, spiral binding and the marked date retained.
    rect(c,364,560,414,620,SOOT)
    rect(c,365,561,413,619,(236,232,220))
    rect(c,365,561,413,572,RED)
    for x in range(368,413,7):
        line(c,[(x,560),(x,564)],1.3,STEEL_DARK)
    letters(c,'CREW',389,565,5,(250,235,213),.9,centre=True)
    for j in range(4):
        for i in range(7):
            x,y=368+i*6.5,577+j*8
            rect(c,x,y,x+4,y+4,(124,124,134))
    c.put(c.mask(lambda p:p.ring(389.5,595,4.2,1.2)),RED)


def spur(c, k):
    # The room's own background remains visible; add no wall, platform or
    # traversal geometry where the original prop was transparent.
    bx0,by0,bx1,by1=BREACH
    detail_window(c,(bx0-34,by0-34,bx1+34,by1+34),breach)
    for x in range(120,2560,320):
        detail_window(c,(x-86,CEILING,x+86,CEILING+280),emergency_lamp,x)
    for h0,h1 in HOLES:
        for x,d in ((h0,1),(h1,-1)):
            detail_window(c,(x-32,FLOOR-32,x+32,FLOOR+2),damaged_edge,x,d)
        mid=(h0+h1)/2
        detail_window(c,(mid-105,CEILING,mid+105,FLOOR+24),broken_wiring,h0,h1)
    k0,k1,kb=BULKHEAD
    detail_window(c,(k0,CEILING,k1,kb+1),bulkhead)
    detail_window(c,(320,558,466,FLOOR+2),mess)
    detail_window(c,(94,736,202,844),lambda c:c.light(c.mask(lambda p:p.ellipse(148,790,40),blur=10),CYAN,.25))


PIECES: Dict[str, Piece] = {
    # One drawing in two frames that overlap by 16: a frame's edge column is
    # filtered soft, so a seam where two frames only meet shows the sky
    # through it; overlapped, the later frame's soft edge lies on the
    # earlier frame's same pixels.
    "spur_west": Piece((16, CEILING, 1288, FLOOR + 32), spur),
    "spur_east": Piece((1272, CEILING, 2544, FLOOR + 32), spur),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
