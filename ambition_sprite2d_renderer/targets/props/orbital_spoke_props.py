"""Draw the tram tube between the observation deck and the orchard."""

from __future__ import annotations

import math
import random
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_tether_props import detail_window, rect, poly, line, ellipse, fasteners
from .math_town_interiors import letters
from .orbital_station import AMBER, CYAN, GREEN, HULL, HULL_DARK, HULL_LIGHT, INK, LEAF, LEAF_DARK, RED, STEEL, STEEL_DARK, STEEL_LIGHT

W, DECK, TOP = 3200, 576, 120
TRENCH = (1200, 1840, 624)
LIFT_ROOF = (2768, 3200, 416)
LIFT_DOOR = 3040
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}
SPACE = (8, 10, 22)


def hazard_band(c, x0, x1, y0, y1):
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, AMBER)
    c.put(m * c.mask(lambda p: [p.poly([(x, y1), (x + 8, y1), (x + 8 + (y1 - y0), y0), (x + (y1 - y0), y0)]) for x in np.arange(x0 - 20, x1, 16)]), INK)


# A restrained cool enamel/steel palette with amber safety accents.
PANEL = (77, 90, 105)
SEAL = (25, 35, 48)
ALLOY = (184, 200, 212)
TEAL = (48, 93, 112)


def panel(c, x0, y0, x1, y1, colour=PANEL):
    """Flat stamped hull plate, with only an inset lip and fasteners."""
    rect(c, x0, y0, x1, y1, SEAL)
    rect(c, x0+2, y0+2, x1-2, y1-2, colour)
    line(c, [(x0+3,y1-4),(x0+3,y0+3),(x1-4,y0+3)], 1.2, mix(colour, ALLOY,.34))
    line(c, [(x1-3,y0+4),(x1-3,y1-3),(x0+4,y1-3)], 1.3, scale(colour,.62))
    fasteners(c, [(x,y) for x in (x0+7,x1-7) for y in (y0+7,y1-7)], 1.5)


def port(c, x, y, index):
    """A pressure-window flange, bolted seal, inner retainer and glazing."""
    ellipse(c,x,y,44,44,SEAL)
    ellipse(c,x,y,42,42,STEEL_LIGHT)
    ellipse(c,x,y,38,38,STEEL)
    ellipse(c,x,y,32,32,ALLOY)
    ellipse(c,x,y,29,29,SEAL)
    ellipse(c,x,y,26,26,SPACE)
    rng = random.Random(f"spoke-port:{index}")
    pts=[]
    while len(pts)<9:
        dx,dy=rng.uniform(-24,24),rng.uniform(-24,24)
        if dx*dx+dy*dy<24**2:
            pts.append((x+dx,y+dy,rng.uniform(.55,1.25)))
    c.put(c.mask(lambda p:[p.ellipse(a,b,r) for a,b,r in pts]),(228,239,255))
    glass=c.mask(lambda p:p.ellipse(x,y,26))
    c.put(glass*c.mask(lambda p:p.poly([(x-18,y+20),(x-12,y+22),(x+18,y-20),(x+12,y-23)])),(157,205,233),.14)
    fasteners(c,[(x+35*math.cos(i*math.tau/12),y+35*math.sin(i*math.tau/12)) for i in range(12)],1.65)
    # Small identification plate, on the wall below the flange.
    rect(c,x-23,y+51,x+23,y+65,SEAL)
    rect(c,x-21,y+53,x+21,y+63,ALLOY)
    letters(c,f'P-{index:02d}',x,y+55,6,SEAL,.9,centre=True)


def wall_bay(c, x, index):
    left,right=x-88,x+88
    panel(c,left,TOP+58,right,DECK-12,(85,98,111) if index%2==0 else PANEL)
    panel(c,left+9,TOP+68,right-9,TOP+126,TEAL)
    # Louvered air return, mounted in the upper insert.
    rect(c,x-48,TOP+83,x+48,TOP+107,SEAL)
    rect(c,x-46,TOP+85,x+46,TOP+105,STEEL_DARK)
    for y in range(TOP+88,TOP+104,4):
        rect(c,x-42,y,x+42,y+1.7,ALLOY)
    if x == 2200:
        # This bay carries the planet mural instead of a porthole.
        pass
    elif x<LIFT_ROOF[0]-40:
        port(c,x,300,index)
    else:
        panel(c,x-48,266,x+48,340,STEEL)
        for y in range(282,328,9):
            rect(c,x-32,y,x+32,y+3,SEAL)
        fasteners(c,[(x-38,276),(x+38,276),(x-38,330),(x+38,330)])
    # Low service panels are background only, below the window.
    panel(c,left+9,410,right-9,DECK-23,scale(PANEL,.91))
    rect(c,left+19,424,right-19,431,STEEL_DARK)
    rect(c,x-13,451,x+13,455,SEAL)
    rect(c,x-11,451,x+11,452.5,ALLOY)
    if index%3==0:
        rect(c,left+20,473,left+39,489,SEAL)
        rect(c,left+22,475,left+37,487,AMBER)
        letters(c,'HV',left+29.5,478,6,INK,.9,centre=True)


def rib(c,x):
    # Built-up vertical frame, flush to the wall and ending at the floor.
    rect(c,x-10,TOP,x+10,DECK,SEAL)
    rect(c,x-8,TOP,x+8,DECK,STEEL)
    rect(c,x-7,TOP,x-4,DECK,STEEL_LIGHT)
    rect(c,x+5,TOP,x+8,DECK,STEEL_DARK)
    for y in (TOP+55,TOP+220,DECK-60):
        rect(c,x-10,y-6,x+10,y+6,STEEL_DARK)
        rect(c,x-8,y-4,x+8,y+4,ALLOY)
        fasteners(c,[(x,y)],2)


def ceiling_bay(c,x0,x1):
    # Three runs of pipe, independently clamped.  All extend to the next bay.
    for y,col in ((TOP+6,STEEL_LIGHT),(TOP+18,(158,104,72)),(TOP+30,(72,135,160))):
        rect(c,x0,y,x1,y+8,scale(col,.62))
        rect(c,x0,y+1,x1,y+5,col)
        rect(c,x0,y+1,x1,y+2,mix(col,ALLOY,.42))
    for x in range(60,W,120):
        if x<x0-8 or x>x1+8: continue
        rect(c,x,TOP+3,x+6,TOP+42,STEEL_DARK)
        for y in (TOP+6,TOP+18,TOP+30):
            rect(c,x-2,y-1,x+8,y+9,SEAL)
            rect(c,x-1,y-1,x+6,y+8,ALLOY)
            rect(c,x+1,y,x+5,y+7,STEEL)
    for x in range(200,W-16,200):
        if x<x0-24 or x>x1+24: continue
        rect(c,x-24,TOP+40,x+24,TOP+51,SEAL)
        rect(c,x-20,TOP+42,x+20,TOP+48,(245,224,181))
        for u in (-18,-6,6,18):
            rect(c,x+u,TOP+41,x+u+1.5,TOP+50,STEEL)
        c.light(c.mask(lambda p:p.ellipse(x,TOP+64,50,26),blur=8),AMBER,.20)


def rail(c,a,b,y):
    rect(c,a,y-40,b,y-35,STEEL_DARK)
    rect(c,a,y-40,b,y-38,ALLOY)
    rect(c,a,y-37,b,y-35,STEEL)
    for x in range(int(a)+10,int(b)-5,80):
        rect(c,x,y-35,x+4,y,STEEL_DARK)
        rect(c,x,y-35,x+1.5,y-3,STEEL_LIGHT)
        rect(c,x-4,y-5,x+8,y,SEAL)
        rect(c,x-3,y-5,x+7,y-3,ALLOY)


def bench_and_plant(c):
    g=DECK; x=640
    # Keep the original bench footprint and floor contact.
    for q in (x-34,x+34):
        poly(c,[(q-4,g),(q-4,g-19),(q+5,g-19),(q+4,g-7),(q+9,g),(q+2,g)],SEAL)
        rect(c,q-2,g-17,q+1,g-3,ALLOY)
    rect(c,x-40,g-25,x+40,g-19,SEAL)
    rect(c,x-38,g-24,x+38,g-21,STEEL_LIGHT)
    for q in range(x-32,x+36,16):
        rect(c,q,g-24,q+1,g-20,STEEL_DARK)
    poly(c,[(744,g),(740,g-30),(780,g-30),(776,g)],SEAL)
    poly(c,[(746,g-2),(743,g-27),(777,g-27),(774,g-2)],STEEL)
    rect(c,740,g-32,780,g-27,ALLOY)
    rect(c,744,g-31,776,g-29,(69,53,39))
    for dx,dy in ((-24,28),(-10,42),(4,48),(18,40),(28,24)):
        root=(760,g-30); end=(760+dx,g-30-dy)
        mid=(760+dx*.35,g-30-dy*.58)
        line(c,[root,mid,end],1.6,LEAF_DARK)
        ux,uy=dx/max(1,math.hypot(dx,dy)),-dy/max(1,math.hypot(dx,dy))
        nx,ny=-uy,ux
        for t in (.48,.72,.9):
            a=(760+dx*t,g-30-dy*t)
            for side in (-1,1):
                tip=(a[0]+nx*side*7+ux*4,a[1]+ny*side*7+uy*4)
                poly(c,[a,(a[0]+nx*side*3-ux*2,a[1]+ny*side*3-uy*2),tip,(a[0]+ux*4,a[1]+uy*4)],LEAF if side>0 else LEAF_DARK)


def mural(c):
    mx,my=2210,330
    panel(c,mx-90,my-70,mx+90,my+70,ALLOY)
    rect(c,mx-85,my-65,mx+85,my+65,SPACE)
    planet=c.mask(lambda p:p.ellipse(mx,my+10,56,56))
    c.put(planet,(46,102,173))
    c.put(planet*c.mask(lambda p:p.ellipse(mx-14,my-3,45,49)),(80,147,207))
    for pts in ([(-52,-2),(-37,-22),(-18,-17),(-9,-30),(9,-25),(14,-11),(-4,1),(-10,15),(-29,18),(-34,2)],
                [(18,4),(33,-8),(51,0),(48,20),(33,27),(26,44),(17,34),(11,19)]):
        c.put(planet*c.mask(lambda p,pts=pts:p.poly([(mx+a,my+10+b) for a,b in pts])),(103,162,111))
    c.put(planet*c.mask(lambda p:[p.line([(mx-52,my-14),(mx-21,my-10),(mx+4,my-15),(mx+34,my-8),(mx+53,my-12)],3),p.line([(mx-37,my+32),(mx-3,my+26),(mx+25,my+30)],2)]),(225,236,241),.75)
    ellipse(c,mx-67,my-42,1.3,1.3,(230,240,255))
    ellipse(c,mx+66,my-25,1.2,1.2,(230,240,255))
    letters(c,'HOME',mx,my-56,7,ALLOY,.9,centre=True)


def lift(c):
    l0,l1,lf=LIFT_ROOF
    rect(c,l0,lf,l1,lf+16,STEEL_DARK)
    rect(c,l0,lf,l1,lf+3,STEEL_LIGHT)
    for x in range(l0+8,l1,32):
        poly(c,[(x,lf+4),(x+20,lf+4),(x+8,lf+13),(x,lf+13)],STEEL)
    # Existing upper walkway rail; do not add traversal or ladder artwork.
    rect(c,l0+60,lf-26,l1,lf-22,ALLOY)
    for x in range(l0+60,l1,44):
        rect(c,x,lf-22,x+3,lf,STEEL)
        rect(c,x,lf-22,x+1,lf-3,STEEL_LIGHT)
    hazard_band(c,l0,l0+60,lf+4,lf+10)
    dx=LIFT_DOOR
    panel(c,dx-8,DECK-106,dx+56,DECK,STEEL_DARK)
    # Pressure door, separate central meeting seam and latch.
    c.put(c.mask(lambda p:p.arch(dx,DECK-98,dx+48,DECK)),STEEL_LIGHT)
    c.put(c.mask(lambda p:p.arch(dx+3,DECK-95,dx+45,DECK)),STEEL)
    rect(c,dx+23,DECK-94,dx+25,DECK,SEAL)
    for x in (dx+12,dx+36):
        ellipse(c,x,DECK-66,8,10,SEAL)
        ellipse(c,x,DECK-66,5.5,7.5,(74,124,150))
        line(c,[(x-3,DECK-70),(x+1,DECK-73)],1.1,ALLOY)
    rect(c,dx+38,DECK-50,dx+42,DECK-36,AMBER)
    panel(c,dx+62,DECK-108,dx+94,DECK-61,STEEL)
    for y in (DECK-94,DECK-74):
        ellipse(c,dx+80,y,6,6,SEAL)
        ellipse(c,dx+80,y,4,4,GREEN)
    rect(c,dx-22,DECK-146,dx+70,DECK-123,SEAL)
    letters(c,'ORCHARD',dx+24,DECK-139,9,ALLOY,.9,centre=True)


def spoke(c, k):
    # A single wall plate in world coordinates.  Paint repeated hardware in
    # clipped local windows so each detail does not allocate a room-sized mask.
    c.put(c.mask(box(16,TOP,W-16,DECK)),scale(HULL_DARK,.86))
    for i,x in enumerate(range(200,W-16,200),1):
        detail_window(c,(x-88,TOP+58,x+88,DECK-11),wall_bay,x,i)
    for x in range(100,W-16,200):
        detail_window(c,(x-10,TOP,x+10,DECK),rib,x)
    for a in range(16,W-16,400):
        b=min(a+400,W-16)
        detail_window(c,(a,TOP,b,TOP+100),ceiling_bay,a,b)
    for a,b in ((16,1180),(1860,2768)):
        detail_window(c,(a,DECK-41,b,DECK),rail,a,b,DECK)
    t0,t1,tf=TRENCH
    def trench(c):
        rect(c,t0,DECK,t1,tf,STEEL_DARK)
        rect(c,t0,DECK,t1,DECK+5,SEAL)
        for x in range(t0+10,t1-10,28):
            rect(c,x,DECK+12,x+12,tf-4,STEEL)
        for y in (tf-10,tf-4):
            rect(c,t0,y,t1,y+3,ALLOY)
        for x in range(t0+24,t1-16,48):
            fasteners(c,[(x,tf-8)],1.5)
        hazard_band(c,t0-30,t0,DECK-6,DECK)
        hazard_band(c,t1,t1+30,DECK-6,DECK)
        for x in range(t0+100,t1-100,120):
            poly(c,[(x,470),(x+30,480),(x,490)],CYAN,.7)
        rect(c,1450,418,1750,450,SEAL)
        letters(c,'TRAM  /  ORCHARD',1600,427,12,ALLOY,.85,centre=True)
    detail_window(c,(t0-30,416,t1+30,tf),trench)
    detail_window(c,(LIFT_ROOF[0],LIFT_ROOF[2]-28,W,DECK),lift)
    detail_window(c,(598,DECK-88,800,DECK),bench_and_plant)
    detail_window(c,(2118,258,2302,402),mural)


PIECES: Dict[str, Piece] = {
    # One drawing in two frames that overlap by 16 (see `orbital_spur_props`).
    "spoke_west": Piece((16, TOP, 1608, TRENCH[2] + 4), spoke),
    "spoke_east": Piece((1592, TOP, W - 16, TRENCH[2] + 4), spoke),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
