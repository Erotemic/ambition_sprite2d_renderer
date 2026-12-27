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

from ...authoring.common_draw import draw_curve, stroke_curve
from . import _toon_loops as TL
from ._district_props import DoorLeaf, Piece, split_door, targets
from ._town_kit import box, mix, scale
from .eureka_props import (BRICK, COPPER, IRON, IRON_LIGHT, OAK, OAK_DARK, PAL, SANDSTONE, SANDSTONE_DARK, Batch, ashlar,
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


# Architecture and street furniture share material colours, not fixed
# layouts. Paint in small room-coordinate windows with the existing canvas.
Q_INK = (62, 57, 52)
Q_STONE = (209, 186, 146)
Q_SHADE = (158, 137, 108)
Q_LIGHT = (246, 232, 197)
Q_GLASS = (76, 111, 136)
Q_METAL = (61, 77, 85)
Q_BRASS = (190, 145, 77)
Q_WOOD = (128, 80, 51)
Q_CREAM = (245, 231, 198)
Q_TEAL = (45, 103, 111)


def local(c, bounds, fn):
    """Clip local details at the already-declared district frame."""
    x0, y0, x1, y1 = bounds
    box = (max(int(c.o[0]), int(x0)), max(int(c.o[1]), int(y0)),
           min(int(c.o[0]+c.W/c.k), int(x1)), min(int(c.o[1]+c.H/c.k), int(y1)))
    # A detail wholly outside this prop's frame paints nothing here.
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    obs_paint(c, box, fn)


def masonry_deck(p, a, b, y, depth=8):
    # The uppermost edge is the actual walk line. No extruded side planes.
    obs_rect(p, a, y, b, y+depth, Q_STONE)
    obs_rect(p, a, y, b, y+2, Q_LIGHT)
    obs_rect(p, a, y+depth-2, b, y+depth, Q_SHADE)
    for x in range(int(a)+24, int(b), 32):
        p.line([(x,y+2),(x,y+depth-2)],Q_SHADE,.8)


def balustrade(c, x0, x1, y):
    """Turned stone balusters, continuous handrail, plinth and end posts."""
    def paint(p):
        obs_rect(p,x0,y-30,x1,y-25,Q_STONE)
        obs_rect(p,x0,y-30,x1,y-28,Q_LIGHT)
        obs_rect(p,x0,y-26,x1,y-24,Q_SHADE)
        obs_rect(p,x0,y-5,x1,y,Q_STONE)
        obs_rect(p,x0,y-5,x1,y-3,Q_LIGHT)
        for x in range(int(x0)+10,int(x1)-5,14):
            # The neck, swelling, shoulder and foot are one continuous profile.
            draw_curve(p,[(x-3.8,y-25),(x-3.6,y-22),(x-1.9,y-20),(x-1.8,y-17),
                (x-1.7,y-14),(x-4.2,y-12),(x-4.3,y-9),
                (x-4.3,y-7),(x-2.9,y-6),(x-3.8,y-5),
                (x-1,y-5),(x+1,y-5),(x+3.8,y-5),
                (x+2.9,y-6),(x+4.3,y-7),(x+4.3,y-9),
                (x+4.2,y-12),(x+1.7,y-14),(x+1.8,y-17),
                (x+1.9,y-20),(x+3.6,y-22),(x+3.8,y-25),
                (x+1,y-25),(x-1,y-25),(x-3.8,y-25)],Q_STONE,Q_SHADE,.65)
            p.line([(x-1.8,y-22),(x-1.1,y-17),(x-2.6,y-11),(x-2.1,y-7)],Q_LIGHT,.8)
        for x in (x0+5,x1-5):
            obs_rect(p,x-5,y-24,x+5,y-5,Q_STONE,Q_SHADE,.8)
            p.line([(x-3.4,y-22),(x-3.4,y-7)],Q_LIGHT,1.3)
    local(c,(x0,y-30,x1,y),paint)


def arch_points(cx, top, radius, bottom):
    return [(cx-radius,bottom), *[(cx-radius*math.cos(t),top+radius-radius*math.sin(t))
            for t in np.linspace(0,math.pi,40)],(cx+radius,bottom)]


def arcade_window(p, x0, x1, top, bottom, *, warm=False):
    """Recessed sash with a voussoir ring around a true semicircular arch."""
    cx=(x0+x1)/2; r=(x1-x0)/2
    p.poly(arch_points(cx,top-4,r+5,bottom),Q_SHADE,None)
    p.poly(arch_points(cx,top-2,r+3,bottom),Q_STONE,Q_INK,.85)
    # Radial stone joints, including the wider keystone.
    for a in np.linspace(0,math.pi,10):
        p.line([(cx+(r+3)*math.cos(a),top+r+1-(r+3)*math.sin(a)),
                (cx+(r-2)*math.cos(a),top+r+1-(r-2)*math.sin(a))],Q_SHADE,.8)
    p.poly([(cx-4,top-6),(cx+4,top-6),(cx+3,top+3),(cx-3,top+3)],Q_LIGHT,Q_SHADE,.7)
    p.poly(arch_points(cx,top+3,r-3,bottom-2),Q_METAL,None)
    inner=arch_points(cx,top+6,r-6,bottom-5)
    p.poly(inner,(172,154,111) if warm else Q_GLASS,None)
    spring=top+r
    # Fanlight divisions follow the arch, not arbitrary rectangles.
    for a in (math.pi/4,math.pi/2,3*math.pi/4):
        p.line([(cx,spring+1),(cx+(r-8)*math.cos(a),spring+1-(r-8)*math.sin(a))],Q_METAL,1.6)
    p.line([(x0+6,spring+1),(x1-6,spring+1)],Q_METAL,2.5)
    for yy in (spring+34,bottom-23):
        if yy<bottom-6:
            p.line([(x0+6,yy),(x1-6,yy)],Q_METAL,1.8)
    p.line([(cx,spring+1),(cx,bottom-4)],Q_METAL,2.2)
    p.line([(x0+9,spring+5),(x0+9,bottom-9)],(171,194,199) if not warm else (224,207,157),1.1)
    p.line([(cx+4,spring+5),(cx+4,bottom-9)],(171,194,199) if not warm else (224,207,157),.8)
    obs_rect(p,x0-4,bottom-1,x1+4,bottom+5,Q_STONE,Q_SHADE,.7)
    obs_rect(p,x0-4,bottom-1,x1+4,bottom+1,Q_LIGHT)


def stone_step(c, a, b, y, ground):
    # Block joints and dressed nosings follow the authored collision line.
    ashlar(c,a,y,b,ground,SANDSTONE_DARK,course=16,block=34,tag=f'step_{a}_{y}',vary=.045)
    local(c,(a,y,b,ground),lambda p:masonry_deck(p,a,b,y,6))


def raised_walk(c, k):
    ashlar(c,16,WALK,WALK_X1,STREET,SANDSTONE,course=14,block=32,tag='arcade',vary=.045)
    def finish(p):
        for x in range(40,WALK_X1-80,120):
            arcade_window(p,x,x+80,WALK+50,STREET-28)
            # Engaged pilasters support the cornice between the bays.
            xx=x-11
            obs_rect(p,xx-5,WALK+20,xx+5,STREET-9,Q_STONE,Q_SHADE,.65)
            p.line([(xx-3,WALK+25),(xx-3,STREET-12)],Q_LIGHT,1.4)
            obs_rect(p,xx-8,WALK+16,xx+8,WALK+22,Q_LIGHT,Q_SHADE,.65)
            obs_rect(p,xx-8,STREET-10,xx+8,STREET-3,Q_STONE,Q_SHADE,.65)
        masonry_deck(p,16,WALK_X1,WALK,10)
        obs_rect(p,16,WALK+10,WALK_X1,WALK+16,Q_SHADE)
        obs_rect(p,16,WALK+10,WALK_X1,WALK+12,Q_LIGHT)
        obs_rect(p,16,STREET-10,WALK_X1,STREET,Q_STONE)
        p.line([(17,STREET-9),(WALK_X1-1,STREET-9)],Q_LIGHT,1.2)
    local(c,(16,WALK,WALK_X1,STREET),finish)
    balustrade(c,16,WALK_X1,WALK)
    for a,b,y in STAIR: stone_step(c,a,b,y,STREET)


def cup(p,x,y,r,col=Q_CREAM):
    # y is the saucer height; handle is a real open loop.
    p.oval((x,y),r*1.25,r*.22,(182,171,145),Q_INK,.65)
    p.oval((x+r*.78,y-r*.63),r*.52,r*.38,col,Q_INK,.65)
    p.oval((x+r*.85,y-r*.63),r*.26,r*.19,Q_METAL,None)
    draw_curve(p,[(x-r*.73,y-r*1.05),(x-r*.69,y-r*.44),(x-r*.46,y),(x,y-.04),
                  (x+r*.46,y),(x+r*.69,y-r*.44),(x+r*.73,y-r*1.05),
                  (x+r*.25,y-r*1.05),(x-r*.25,y-r*1.05),(x-r*.73,y-r*1.05)],col,Q_INK,.65)
    p.oval((x,y-r*1.05),r*.73,r*.2,col,Q_INK,.55)
    p.oval((x,y-r*1.04),r*.56,r*.10,(103,66,44),None)


def cafe(c,k):
    x0,x1,aw=AWNING
    ashlar(c,x0+10,aw-70,x1-10,STREET,SANDSTONE,course=12,block=24,tag='cafe',vary=.05)
    def storefront(p):
        # Live map signage is above the awning; retain its clear wall field.
        masonry_deck(p,x0+6,x1-6,aw-70,6)
        for x in (x0+14,x1-17):
            obs_rect(p,x,aw-63,x+4,STREET,Q_SHADE)
            p.line([(x,aw-62),(x,STREET-2)],Q_LIGHT,1)
        # Glazed timber display window with shelves and espresso machine.
        a,b=x0+27,x0+123; top=aw+15; bottom=STREET-20
        obs_rect(p,a-3,top-3,b+3,bottom+4,Q_WOOD,Q_INK,1)
        obs_rect(p,a,top,b,bottom,(53,78,83),Q_INK,1)
        obs_rect(p,a+3,top+3,b-3,bottom-3,(99,140,145))
        obs_rect(p,a+3,top+38,b-3,bottom-3,(150,120,85))
        # A compact espresso machine behind the glass.
        mx=a+28; my=top+42
        p.box((mx,my),16,13,(157,160,151),Q_INK,.85,r=2)
        p.box((mx,my+1),12,8,(52,68,72),Q_INK,.75,r=1)
        p.oval((mx,my-10),3,3,Q_CREAM,Q_INK,.65)
        p.line([(mx,my-10),(mx+1.8,my-11.6)],Q_INK,.65)
        for dx in (-7,7):
            p.line([(mx+dx,my-3),(mx+dx,my+4)],Q_BRASS,1.5)
            cup(p,mx+dx,my+10,3.8)
        p.line([(mx-13,my+10),(mx+13,my+10)],(203,212,206),1.3)
        # Bottles and stacked porcelain cups, with shelving rather than floating squares.
        for j in range(3):
            xx=a+55+j*10
            p.box((xx,top+33),3.4,7,(110,125+12*j,119),Q_INK,.65,r=1)
            obs_rect(p,xx-1.6,top+23,xx+1.6,top+27,Q_BRASS,Q_INK,.55)
        obs_rect(p,a+45,top+40,b-4,top+43,Q_WOOD,Q_INK,.6)
        for j in range(3):cup(p,a+54+j*11,bottom-5,3.4)
        p.line([(a+7,top+4),(a+36,top+4)],(205,225,219),1)
        p.line([(a+8,top+5),(a+8,top+24)],(205,225,219),1)
        for xx in (a+43,a+46): p.line([(xx,top+2),(xx,bottom-2)],Q_WOOD,1.6)
        obs_rect(p,a-5,bottom,b+5,bottom+5,Q_STONE,Q_SHADE,.7)
        # Full-height recessed door, glazed upper panels, brass kick plate.
        a,b=x0+132,x0+181; top=aw+22; bottom=STREET
        obs_rect(p,a-3,top-4,b+3,bottom,Q_STONE,Q_SHADE,.8)
        obs_rect(p,a,top,b,bottom,Q_WOOD,Q_INK,1)
        for xx in (a+4,a+25):
            obs_rect(p,xx,top+5,xx+17,top+44,(92,137,150),Q_INK,.7)
            p.line([(xx+2,top+7),(xx+2,top+24)],(173,209,209),1)
            obs_rect(p,xx,top+50,xx+17,bottom-8,(102,66,43),Q_INK,.7)
            p.line([(xx+2,top+52),(xx+15,top+52)],(169,120,74),.9)
        obs_rect(p,a+5,bottom-6,b-5,bottom-1,Q_BRASS,Q_INK,.65)
        p.line([(a+19,top+46),(a+19,top+53)],Q_BRASS,1.8)
        p.line([(a+30,top+46),(a+30,top+53)],Q_BRASS,1.8)
        # Compact shop emblem: cup and orbital ellipse, below live signage.
        p.box((x0+100,aw-13),31,8,Q_TEAL,Q_INK,.8,r=2)
        obs_text(p,'COFFEE',x0+106,aw-16,6,Q_CREAM,center=True)
        cup(p,x0+77,aw-9,4,Q_CREAM)
    local(c,(x0+6,aw-70,x1-6,STREET),storefront)
    # Fabric on a continuous rail. Individual shaped scallops retain the
    # walkable top at aw, with alternating colours down the same edge.
    def canopy(p):
        for j in range(10):
            a=x0+j*20; b=a+20; col=Q_TEAL if j%2==0 else Q_CREAM
            p.poly([(a,aw),(b,aw),(b+4,aw+26),(a+4,aw+26)],col,None)
            draw_curve(p,[(a+4,aw+25),(a+4,aw+30),(a+9,aw+32),(a+14,aw+32),
                          (a+19,aw+32),(b+4,aw+30),(b+4,aw+25),
                          (b-3,aw+25),(a+11,aw+25),(a+4,aw+25)],col,None)
            p.line([(a+4,aw+24),(b+4,aw+24)],scale(col,.77),1.5)
            p.line([(a+2,aw+2),(a+6,aw+20)],scale(col,1.13),.9)
        obs_rect(p,x0,aw,x1,aw+3,(92,137,140))
        obs_rect(p,x0,aw,x1,aw+1,(177,199,188))
    local(c,(x0,aw,x1+4,aw+33),canopy)
    # Tables have a shaped rim, central cast pedestal and stable feet.
    for tx in (x1+10,x1+70):
        def table(p):
            y=STREET-34
            p.oval((tx,y),17.8,3,Q_WOOD,Q_INK,.8)
            p.line([(tx-15,y-.9),(tx+15,y-.9)],(196,149,97),1)
            draw_curve(p,[(tx-3,y+2),(tx-2,y+9),(tx-2,y+23),(tx-3,STREET-4),
                          (tx-6,STREET-3),(tx-9,STREET-3),(tx-10,STREET-2),
                          (tx-10,STREET-1),(tx-10,STREET),(tx-10,STREET),
                          (tx-3,STREET),(tx+3,STREET),(tx+10,STREET),
                          (tx+10,STREET-1),(tx+10,STREET-2),(tx+10,STREET-2),
                          (tx+8,STREET-3),(tx+5,STREET-3),(tx+3,STREET-4),
                          (tx+2,y+23),(tx+2,y+9),(tx+3,y+2),
                          (tx+1,y+2),(tx-1,y+2),(tx-3,y+2)],Q_METAL,Q_INK,.7)
            p.line([(tx-1,y+6),(tx-1,STREET-5)],(143,155,154),1)
            cup(p,tx-1,y-3,4.7)
        local(c,(tx-19,STREET-47,tx+19,STREET),table)


def lecture_hall(c,k):
    t0,t1,ty=TERRACE
    ashlar(c,t0,ty,t1,STREET,SANDSTONE,course=14,block=32,tag='hall',vary=.045)
    cols=list(range(t0+20,t1,90))
    def facade(p):
        for a,b in zip(cols,cols[1:]):
            if a==COLLIDER_ARCH:continue
            arcade_window(p,a+22,b-8,ty+40,STREET-30,warm=True)
        a=COLLIDER_ARCH; cx=a+52
        # Preserve the 48-unit collider doorway at street height.
        p.poly(arch_points(cx,ty+39,33,STREET),(133,115,91),Q_SHADE,.9)
        p.poly(arch_points(cx,ty+43,29,STREET),(40,49,59),None)
        obs_rect(p,a+28,STREET-96,a+76,STREET,(51,73,91),Q_INK,1.3)
        for xx in (a+32,a+53):
            obs_rect(p,xx,STREET-90,xx+19,STREET-60,(101,156,176),Q_INK,.75)
            p.line([(xx+2,STREET-88),(xx+2,STREET-68)],(181,211,217),1)
            obs_rect(p,xx,STREET-55,xx+19,STREET-8,(64,86,102),Q_INK,.7)
        p.disk((a+49,STREET-43),1.5,Q_BRASS,Q_INK,.6)
        p.disk((a+56,STREET-43),1.5,Q_BRASS,Q_INK,.6)
        obs_rect(p,a+30,STREET-6,a+74,STREET-1,Q_BRASS,Q_INK,.6)
        # Emblem for the accelerator: a ring and opposing beam markers.
        p.disk((cx,ty+66),13,(39,73,111),Q_BRASS,1.5)
        p.oval((cx,ty+66),8.5,5.5,(39,73,111),Q_CREAM,1.2,angle=-25)
        p.disk((cx-7,ty+69),2,Q_BRASS,None);p.disk((cx+7,ty+63),2,(136,209,220),None)
        for x in cols:
            # Fluted engaged columns with capital and plinth on the same facade plane.
            obs_rect(p,x,ty+16,x+18,STREET-8,Q_STONE,Q_SHADE,.6)
            for j in range(3):
                xx=x+3.5+j*5
                p.line([(xx,ty+26),(xx,STREET-17)],Q_SHADE,1.1)
                p.line([(xx+1.1,ty+26),(xx+1.1,STREET-17)],Q_LIGHT,.7)
            for yy,wide,h in ((ty+10,4,5),(ty+15,2,6),(STREET-14,2,5),(STREET-9,4,9)):
                obs_rect(p,x-wide,yy,x+18+wide,yy+h,Q_STONE,Q_SHADE,.7)
                p.line([(x-wide+.8,yy+1),(x+18+wide-.8,yy+1)],Q_LIGHT,.8)
        masonry_deck(p,t0,t1,ty,10)
        # Entablature below the deck, behind the live hall sign.
        obs_rect(p,t0,ty+10,t1,ty+18,Q_STONE)
        p.line([(t0,ty+10),(t1,ty+10)],Q_SHADE,1.5)
        obs_rect(p,t0,STREET-8,t1,STREET,Q_STONE)
    local(c,(t0,ty,t1,STREET),facade)
    balustrade(c,t0,2080,ty)
    for a,b,y in HALL_STEPS: stone_step(c,a,b,y,STREET)
    east_hall_steps(c)


def east_hall_steps(c):
    for a,b,y in HALL_EAST_STEPS:
        # Some of the easternmost flight is clipped by the existing prop frame.
        # Keep the frame and the authored collision geometry unchanged.
        if a+5 < c.o[0]+c.W/c.k:
            balustrade(c,a+5,b-5,y)
        def flight(p):
            for x in (a+14,b-22):
                p.poly([(x,y+10),(x+12,y+10),(x,y+30)],Q_STONE,Q_SHADE,.8)
            masonry_deck(p,a,b,y,14)
        local(c,(a,y,b,y+31),flight)


def lab_arcs(pen,t):
    """The arcs of the coil on the laboratory's roof. (0, 0) is the top of the coil."""
    for n,(x,y) in enumerate(((-84,-76),(-14,-88),(62,-80))):
        TL.bolt(pen,(t+n*.3)%1,(0,0),(x,y),frames=10,jag=9,width=1.7,seed=61+n)


def fountain(c,k,t):
    """The bottle on its basin, and the water that runs from it."""
    c.still("bottle",lambda q:klein_bottle(q,k))
    TL.loop(fountain_water)(c,k,t)


def fountain_water(pen,t):
    cx,g=1340,STREET
    line=[(cx-37,g-69),(cx-46,g-67),(cx-51,g-57),(cx-53,g-44),(cx-53.4,g-26)]
    pen.line(TL.path(line),5.2,(40,78,104)); pen.line(TL.path(line),3.4,(92,172,202))
    # Lengths of light run down the water.
    dense=[(cx-37-16.4*(1-(1-u)**2.2),g-69+43*u**1.7) for u in np.linspace(0,1,49)]
    for n in range(3):
        a=(t+n/3)%1; i,j=int(a*48),int(min(1,a+.16)*48)
        if j-i>1: pen.line(TL.path(dense[i:j+1]),1.3,(232,250,250))
    # Rings go out over the pool, and drops leave the place where it lands.
    for n in range(2):
        u=(t+n/2)%1; r=3+13*u
        pen.line(TL.oval(cx-53,g-25,r,r*.22),1.5*(1-u)+.3,(196,234,236),1-u)
    pen.fill(TL.oval(cx-53,g-26,5.4,1.9),(226,246,246))
    for n in range(5):
        u=(t+n/5)%1; side=(-1,.8,-.5,1.1,.3)[n]
        r=1.7*(1-u*.7)
        x,y=cx-53+side*11*u,g-27-(30+n%3*12)*u*(1-u)
        pen.fill(TL.oval(x,y,r+.7),(40,78,104)); pen.fill(TL.oval(x,y,r),(214,242,246))


def klein_bottle(c,k):
    """A continuous, curved Klein-bottle glass sculpture on a stone basin."""
    cx,g=1340,STREET
    def paint(p):
        # Dressed circular basin with its original outer radius and ground line.
        p.poly([(cx-80,g-24),(cx+80,g-24),(cx+80,g),(cx-80,g)],Q_STONE,None)
        for x in range(cx-64,cx+70,24):
            p.line([(x,g-19),(x,g-5)],Q_SHADE,.8)
        obs_rect(p,cx-80,g-5,cx+80,g,Q_SHADE)
        p.oval((cx,g-24),80,8,Q_LIGHT,None)
        p.oval((cx,g-24),74,6,(75,143,164),Q_SHADE,.7)
        for r in (52,65):
            p.line([(cx+r*math.cos(a),g-24+4*math.sin(a)) for a in np.linspace(.12,math.pi-.12,36)],(166,218,222),.85)
        # The foot sits in the water instead of leaving the bottle suspended.
        p.oval((cx-10,g-25),20,4,(154,142,115),Q_INK,.8)
        p.box((cx-10,g-36),11,10,(159,156,132),Q_INK,.75,r=3)
        p.oval((cx-10,g-44),13,4,(202,195,160),Q_INK,.7)
        glass=(128,195,205); rim=(55,113,135); highlight=(221,244,234)
        # The neck rises from the shoulder and loops back into the side.
        # Broad outer and inner curves join the body at different tangents.
        neck=[(cx-5,g-94),(cx-4,g-118),(cx+2,g-147),(cx+25,g-153),
              (cx+42,g-158),(cx+64,g-145),(cx+63,g-122),
              (cx+62,g-96),(cx+48,g-72),(cx+25,g-67),
              (cx+19,g-65),(cx+13,g-65),(cx+9,g-67),
              (cx+9,g-72),(cx+9,g-76),(cx+13,g-77),
              (cx+36,g-77),(cx+48,g-99),(cx+49,g-121),
              (cx+50,g-135),(cx+38,g-146),(cx+26,g-140),
              (cx+10,g-132),(cx+9,g-110),(cx+8,g-96),
              (cx+5,g-93),(cx,g-93),(cx-5,g-94)]
        draw_curve(p,neck,glass,rim,1.5,samples=24)
        stroke_curve(p,[(cx+2,g-104),(cx+5,g-125),(cx+10,g-146),(cx+30,g-149),
                        (cx+47,g-151),(cx+59,g-139),(cx+57,g-121),
                        (cx+56,g-100),(cx+46,g-82),(cx+30,g-78)],highlight,2,samples=20)
        # Continuous bulb, tapered shoulder and a round bottom. The inner
        # return appears as a glass overlap rather than a separate pipe cap.
        body=[(cx-3,g-108),(cx-5,g-101),(cx-11,g-99),(cx-20,g-96),
              (cx-42,g-90),(cx-46,g-65),(cx-36,g-52),
              (cx-27,g-38),(cx-4,g-35),(cx+10,g-49),
              (cx+23,g-62),(cx+21,g-80),(cx+8,g-93),
              (cx+6,g-98),(cx+8,g-104),(cx+9,g-108),
              (cx+3,g-108),(cx-1,g-108),(cx-3,g-108)]
        draw_curve(p,body,glass,None,samples=24)
        # No ink across the neck: trace only the exposed curved perimeter.
        stroke_curve(p,body[:-3],rim,1.4,samples=24)
        stroke_curve(p,[(cx-18,g-91),(cx-32,g-86),(cx-39,g-73),(cx-34,g-62),
                        (cx-31,g-55),(cx-28,g-51),(cx-24,g-50)],highlight,2.7)
        stroke_curve(p,[(cx+20,g-71),(cx+8,g-72),(cx-5,g-66),(cx-10,g-60),
                        (cx-13,g-57),(cx-12,g-52),(cx-8,g-49)],(72,139,155),3.8)
        stroke_curve(p,[(cx+20,g-72),(cx+8,g-73),(cx-5,g-67),(cx-10,g-61),
                        (cx-13,g-58),(cx-12,g-53),(cx-8,g-50)],(191,231,226),1.3)
        # Small engraved bronze plaque on the front of the plinth.
        p.box((cx+33,g-12),20,5,(110,92,65),Q_SHADE,.65,r=1)
        obs_text(p,'KLEIN',cx+33,g-15,5,Q_CREAM,center=True)
    local(c,(cx-80,g-168,cx+81,g),paint)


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
    # The coil on the ridge.
    cx=x0+330
    # Two bolted support feet transfer the coil load into the sawtooth roof.
    c.put(c.mask(lambda p:p.poly([(cx-29,top-41),(cx-19,top-41),(cx-19,top-19),(cx-29,top-13)])),IRON)
    c.put(c.mask(lambda p:p.poly([(cx+14,top-41),(cx+23,top-41),(cx+23,top-50),(cx+14,top-46)])),IRON)
    tesla_coil(c, cx, top - 40, top - 170, r_toroid=28, tag="lab_roof_coil")
    # Its arcs move: `quad_lab_arcs`.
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


def court_lamp(p,x,g):
    # Turned cast-iron post and a framed lantern, all in elevation.
    obs_rect(p,x-8,g-6,x+8,g,Q_METAL)
    draw_curve(p,[(x-6,g-6),(x-4,g-10),(x-4,g-24),(x-3,g-30),
                  (x-3,g-64),(x-3,g-105),(x-3,g-139),
                  (x-1,g-139),(x+1,g-139),(x+3,g-139),
                  (x+3,g-105),(x+3,g-64),(x+3,g-30),
                  (x+4,g-24),(x+4,g-10),(x+6,g-6),
                  (x+2,g-6),(x-2,g-6),(x-6,g-6)],Q_METAL,Q_INK,.7)
    p.line([(x-1.5,g-134),(x-1.5,g-29)],(141,155,149),1)
    for yy in (g-30,g-11,g-136):p.oval((x,yy),4.3,1.6,Q_METAL,Q_INK,.7)
    yy=g-148
    p.poly([(x-8,yy-7),(x+8,yy-7),(x+6,yy+7),(x-6,yy+7)],(244,210,144),Q_INK,1)
    for xx in (x-5,x,x+5):p.line([(xx,yy-6),(x+(xx-x)*.7,yy+6)],Q_METAL,.8)
    p.poly([(x-9,yy-7),(x,yy-11),(x+9,yy-7)],Q_METAL,Q_INK,.65)
    p.line([(x-7,yy-7.5),(x,yy-10),(x+7,yy-7.5)],(157,168,158),.8)
    p.poly([(x-6,yy+7),(x+6,yy+7),(x+3,yy+10),(x-3,yy+10)],Q_METAL,Q_INK,.65)


def founders_bulb(p,x,g):
    # The bronze monument is mechanically connected to its plinth.
    obs_rect(p,640,640,768,g,Q_STONE)
    obs_rect(p,640,g-8,768,g,Q_SHADE)
    for xx in (648,760):
        obs_rect(p,xx-3,647,xx+3,g-8,Q_SHADE)
        p.line([(xx-2,649),(xx-2,g-10)],Q_LIGHT,.9)
    masonry_deck(p,632,776,640,6)
    obs_rect(p,670,660,738,680,(142,105,56),Q_SHADE,.8)
    p.line([(671,661),(737,661)],(227,185,111),1.1)
    obs_text(p,'EUREKA',704,664,6,Q_CREAM,center=True)
    obs_text(p,'FOUNDERS',704,673,4.8,(228,204,148),center=True)
    for xx in (673,735):p.disk((xx,670),1.2,Q_BRASS,Q_INK,.5)
    p.oval((x,637),24,3,(130,91,51),Q_INK,.75)
    p.box((x,634),17,3,(184,132,66),Q_INK,.8,r=1)
    bulb=[(x-14,602),(x-17,591),(x-30,587),(x-30,572),
          (x-30,552),(x-17,538),(x,538),
          (x+17,538),(x+30,552),(x+30,572),
          (x+30,587),(x+17,591),(x+14,602),
          (x+7,602),(x-7,602),(x-14,602)]
    draw_curve(p,bulb,(181,130,66),(100,74,43),1.1,samples=20)
    # Broad engraved metal highlights follow the sculpted bulb surface.
    draw_curve(p,[(x-9,543),(x-22,548),(x-27,559),(x-25,571),
                  (x-23,580),(x-19,586),(x-16,587),
                  (x-20,575),(x-15,560),(x-9,552),
                  (x-5,548),(x-5,545),(x-9,543)],(228,179,105),None)
    p.line([(x-8,592),(x-8,572),(x-15,565),(x-11,561),(x-5,566),(x,560),(x+5,566),(x+11,561),(x+15,565),(x+8,572),(x+8,592)],(111,76,42),1.7)
    p.line([(x-6,591),(x-6,573),(x-12,565)],(242,201,128),1)
    obs_rect(p,x-14,602,x+14,632,(166,119,63),Q_INK,.9)
    for yy in (606,613,620,627):
        p.box((x,yy),15,2.1,(142,98,48),(100,74,43),.7,r=1.4)
        p.line([(x-12,yy-1),(x+11,yy-1)],(226,174,90),.8)


def court_bench(p,g):
    # Back and seat remain at the existing y=640 and y=672 heights.
    for x in (870,1004):
        draw_curve(p,[(x,g),(x+1,g-8),(x+1,g-22),(x+2,g-30),
                      (x-2,g-40),(x-2,g-54),(x-1,g-64),
                      (x+1,g-64),(x+4,g-64),(x+6,g-64),
                      (x+5,g-51),(x+5,g-43),(x+8,g-30),
                      (x+5,g-21),(x+7,g-8),(x+8,g),
                      (x+5,g),(x+2,g),(x,g)],Q_METAL,Q_INK,.8)
        p.line([(x+2,g-5),(x+3,g-28),(x+1,g-52)],(141,151,146),.9)
    for yy in (640,650,660,672):
        p.box((940,yy+2.5),80,2.5,Q_WOOD,Q_INK,.65,r=1.3)
        p.line([(862,yy+1),(1018,yy+1)],(195,144,90),.9)
        for x in (874,1008):p.disk((x,yy+2.5),.95,Q_METAL,None)
    # Armrests curve down to the seat supports, not through the wooden back.
    for x in (870,1004):
        stroke_curve(p,[(x-4,671),(x-6,664),(x-3,656),(x+6,656),
                        (x+14,656),(x+15,663),(x+9,672)],Q_METAL,2.8)


def court_arcade(c,k):
    """The arcade under the court's upper walk, open for the busker."""
    g=COURT_FLOOR
    ashlar(c,1232,COURT_WALK,1600,g,SANDSTONE,course=14,block=32,tag='court_arcade',vary=.045)
    def arcade(p):
        for x in range(1280,1560,120):
            cx=x+40; top=COURT_WALK+50
            p.poly(arch_points(cx,top-4,44,g),Q_SHADE,None)
            p.poly(arch_points(cx,top-1,41,g),Q_STONE,Q_INK,.8)
            p.poly(arch_points(cx,top+4,36,g),(67,85,85),None)
            # The arch's own shade falls on the back wall.
            p.poly([*arch_points(cx,top+4,36,top+44),*arch_points(cx+5,top+13,31,top+44)[::-1]],(46,62,66),None)
            for a in np.linspace(0,math.pi,10):
                p.line([(cx+40*math.cos(a),top+40-40*math.sin(a)),(cx+36*math.cos(a),top+40-36*math.sin(a))],Q_SHADE,.8)
            p.poly([(cx-4,top-5),(cx+4,top-5),(cx+3,top+4),(cx-3,top+4)],Q_LIGHT,Q_SHADE,.6)
            p.line([(cx-35,top+40),(cx-35,g-1)],(113,139,127),1.3)
            # Recess brickwork is muted so the busker stands out.
            for n,yy in enumerate(range(int(top+42),g,18)):
                p.line([(cx-34,yy),(cx+34,yy)],(78,95,92),.55)
                for xx in range(int(cx)-26+n%2*13,int(cx)+34,26):
                    p.line([(xx,yy),(xx,min(yy+18,g))],(78,95,92),.45)
            # Imposts, where the round starts.
            for side in (-1,1):
                xx=cx+side*41
                obs_rect(p,xx-5,top+37,xx+5,top+42,Q_LIGHT,Q_SHADE,.7)
            obs_rect(p,cx-46,g-9,cx-36,g,Q_SHADE); obs_rect(p,cx+36,g-9,cx+46,g,Q_SHADE)
        masonry_deck(p,1232,1600,COURT_WALK,10)
        obs_rect(p,1232,COURT_WALK+10,1600,COURT_WALK+15,Q_SHADE)
        # Dentils under the cornice.
        for x in range(1236,1598,12): obs_rect(p,x,COURT_WALK+15,x+6,COURT_WALK+19,Q_STONE,Q_SHADE,.5)
    local(c,(1232,COURT_WALK,1600,g),arcade)


def court_steps(x0,x1,y):
    def draw(c,k): stone_step(c,x0,x1,y,COURT_FLOOR)
    return draw


def busker(c,k):
    """Ottoline Hum's theremin: pitch rod, volume loop and open tip case."""
    g=COURT_FLOOR;tx=1406;cx=1466
    def paint(p):
        # A folding tripod with a telescoping centre column and brace.
        for x in (tx,tx+24):
            p.line([(tx+12,g-39),(x,g-1)],Q_METAL,2.8)
            p.line([(tx+12,g-35),(x+.5,g-3)],(143,159,157),.65)
        p.line([(tx+12,g-39),(tx+12,g-1)],Q_METAL,2.7)
        p.line([(tx+5,g-15),(tx+19,g-15)],Q_METAL,1.3)
        p.box((tx+12,g-29),3,4,(146,155,149),Q_INK,.65,r=1)
        # Wooden cabinet, speaker grille, brass dials, antenna feedthroughs.
        p.box((tx+12,g-46),20,6,Q_WOOD,Q_INK,.9,r=1.3)
        obs_rect(p,tx-7,g-52,tx+31,g-50,(184,136,87))
        obs_rect(p,tx-4,g-49,tx+7,g-43,(57,65,64),Q_INK,.65)
        for xx in range(tx-3,tx+7,2):p.line([(xx,g-48),(xx,g-44)],(147,151,136),.55)
        for xx in (tx+15,tx+25):
            p.disk((xx,g-46),2.6,Q_BRASS,Q_INK,.65)
            p.line([(xx,g-46),(xx+.7,g-47.6)],Q_INK,.55)
        # Distinct horizontal volume loop and upright pitch aerial.
        p.line([(tx+28,g-52),(tx+29,g-55),(tx+29,g-94)],Q_METAL,2.5)
        p.line([(tx+28.5,g-56),(tx+28.5,g-94)],(197,209,204),.85)
        p.disk((tx+29,g-94.5),1.5,(194,207,201),Q_INK,.5)
        p.line([(tx-8,g-47),(tx-11,g-47)],Q_METAL,1.8)
        p.line([(tx-8,g-47),(tx-13,g-55),(tx-18,g-54),(tx-20,g-50),(tx-18,g-46),(tx-13,g-46),(tx-8,g-47)],(162,182,183),1.65)
        # Open instrument case: upright lid, felt liner, hinges, coins.
        p.poly([(cx-17,g-8),(cx-15,g-18),(cx+15,g-18),(cx+17,g-8)],(91,62,47),Q_INK,.8)
        p.poly([(cx-14,g-9),(cx-12,g-16),(cx+12,g-16),(cx+14,g-9)],(136,60,69),None)
        p.poly([(cx-18,g),(cx+18,g),(cx+16,g-8),(cx-16,g-8)],(82,57,45),Q_INK,.8)
        obs_rect(p,cx-15,g-7,cx+15,g-2,(154,77,76),Q_INK,.65)
        for dx,dy in ((-10,4),(-4,5),(6,4),(9,6)):
            p.oval((cx+dx,g-dy),2.1,1.2,Q_BRASS,Q_INK,.6)
        for x in (cx-13,cx+13):p.box((x,g-1),1.6,1,Q_BRASS,None,r=.3)
        # Tip card intentionally small, no invented dialogue.
        p.poly([(cx-2,g-9),(cx+10,g-13),(cx+13,g-5),(cx+1,g-3)],Q_CREAM,Q_INK,.55)
        p.line([(cx+1,g-8),(cx+9,g-10)],Q_SHADE,.65)
    local(c,(1386,g-96,1485,g),paint)


PIECES: Dict[str, Piece] = {
    "court_lamp": Piece((548, COURT_FLOOR - 162, 572, COURT_FLOOR),
                        lambda c, k: local(c, (550, COURT_FLOOR - 159, 570, COURT_FLOOR), lambda p: court_lamp(p, 560, COURT_FLOOR))),
    "court_founders_bulb": Piece((628, 534, 780, COURT_FLOOR),
                                 lambda c, k: local(c, (632, 537, 776, COURT_FLOOR), lambda p: founders_bulb(p, 704, COURT_FLOOR))),
    "court_bench": Piece((856, 636, 1024, COURT_FLOOR),
                         lambda c, k: local(c, (858, 640, 1022, COURT_FLOOR), lambda p: court_bench(p, COURT_FLOOR)),
                         contacts=(("seat", (888, 672)), ("seat_2", (940, 672)), ("seat_3", (992, 672)),)),
    "court_step_low": Piece((1080, 640, 1176, COURT_FLOOR), court_steps(1080, 1176, 640)),
    "court_step_high": Piece((1160, 576, 1256, COURT_FLOOR), court_steps(1160, 1256, 576)),
    "court_arcade": Piece((1232, COURT_WALK, 1600, COURT_FLOOR), court_arcade),
    "court_balustrade": Piece((1232, COURT_WALK - 32, 1600, COURT_WALK), lambda c, k: balustrade(c, 1232, 1600, COURT_WALK)),
    "court_busker": Piece((1380, COURT_FLOOR - 104, 1500, COURT_FLOOR), busker),
    "quad_raised_walk": Piece((16, WALK - 40, 680, STREET), raised_walk),
    "quad_cafe": Piece((990, 480, 1300, STREET), cafe),
    "quad_lecture_hall": Piece((1430, WALK - 40, 2330, STREET), lecture_hall),
    "quad_fountain": Piece((1250, 600, 1430, STREET), fountain, frames=12, frame_ms=80),
    "quad_lab_front": Piece((2330, 300, 2790, STREET), lab_front, body=(2330, 300, 2786, 768)),
    "quad_lab_arcs": TL.body((-112, -112, 100, 6), TL.loop(lab_arcs), px=3, frames=10, frame_ms=70),
}

split_door(PIECES, "quad_lecture_hall", "quad_collider_doors",
           (DoorLeaf((COLLIDER_ARCH + 28, STREET - 96, COLLIDER_ARCH + 52, STREET)), DoorLeaf((COLLIDER_ARCH + 52, STREET - 96, COLLIDER_ARCH + 76, STREET), hinge="right")))
split_door(PIECES, "quad_lab_front", "quad_lab_doors", (DoorLeaf((LAB_DOOR[0], STREET - 104, 2464, STREET)), DoorLeaf((2464, STREET - 104, LAB_DOOR[1], STREET), hinge="right")))

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
