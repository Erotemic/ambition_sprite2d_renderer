"""Scenery of the Neural dimension (gate address LATENT): the Cortex, the
living half, and the Weights, the built half
(`docs/planning/game/neural-dimension.md`).

The rooms are written by
`game/ambition_map_assets/ambition_content/generators/neural/make_specs.py`.
Each piece is drawn in its room's coordinates (`_district_props`): where the
room places a walk line (a synapse cap, a branch of the dendrite tree, a
logic gate), the piece draws the light top edge of the thing walked on at
that y. The numbers here are the generator's; change them together.

- The Callosum (floor y 640): the signpost; the synapse caps (y 560, 464)
  and the arch of fibre over them (y 368).
- The Neural Cathedral (floor y 1024): the gallery of memories over its
  ledge (y 544); the dendrite tree and its branches (y 896, 768, 640).
- The Weights (floor y 1024): the logic gates over the spikes (y 928, 848);
  the classifier's board; the racks (y 896, 768) up to the deck (y 640).
- The Echo Chamber (floor y 512): its ring of screens.
- The Register (floor y 576): the eight cells over the fight, dark. The
  boss's script (`rhai/overflow.rhai`) lights the ones that are set.

Nothing here is writing: the words of the rooms are their signs.

Animations: ``idle``, 1 frame each.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ...core.curves import catmull_rom_path
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

PAL = {
    "stone": (200, 120, 170), "stone_light": (255, 190, 220), "trim": (230, 170, 210), "dark": (30, 16, 40),
    "glass_top": (150, 210, 255), "glass_low": (40, 50, 90), "lamp": (255, 220, 170), "wood": (110, 60, 90),
    "leaf": (110, 200, 190), "iron": (40, 44, 70), "brass": (210, 170, 90), "glaze": (230, 180, 120),
}

FLESH = (204, 104, 156)
FLESH_LIGHT = (255, 178, 210)
FLESH_DARK = (110, 44, 96)
DENDRITE = (150, 70, 130)
DENDRITE_DARK = (80, 32, 76)
GLOW = (255, 228, 160)
SPARK = (255, 244, 200)
FLUID = (100, 236, 220)
FRAME = (210, 170, 110)
FRAME_DARK = (120, 86, 52)
WOOD = (120, 80, 56)
WOOD_DARK = (70, 44, 32)
SIGN = (236, 214, 176)
PANEL = (28, 34, 70)
PANEL_LIGHT = (70, 84, 140)
TRACE = (80, 210, 255)
NODE = (170, 245, 255)
VIOLET = (170, 100, 255)
WARN = (255, 76, 96)
SCREEN = (30, 50, 90)
SCREEN_LIGHT = (120, 180, 240)

#: The Callosum.
CALLOSUM_FLOOR = 640
CAPS = ((1104, 576, 112), (1280, 512, 144), (1488, 448, 96))
ARCH = (1600, 2000, 368)
FIBRE_CLIMB = (2032, 320, 32, 320)
#: The Neural Cathedral.
CATHEDRAL_FLOOR = 1024
GALLERY = (600, 1240, 544)
BRANCHES = ((1300, 1500, 896), (1560, 1760, 768), (1300, 1500, 640))
#: The Weights.
WEIGHTS_FLOOR = 1024
GATES = ((1080, 1200, 928, "and"), (1240, 1360, 848, "or"))
#: The Echo Chamber.
ECHO_FLOOR = 512


# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------


def glow_bulb(c, x, y, r, colour=GLOW, strength=0.6):
    c.light(c.mask(lambda p: p.ellipse(x, y, r * 3.0, r * 3.0), blur=r * 1.5), colour, strength * 0.5)
    c.put(c.mask(lambda p: p.ellipse(x, y, r, r)), mix(colour, (255, 255, 255), 0.4))


def synapse_cap(c, x0, x1, top, stem_to):
    """A flattened axon terminal, with a branching stem and vesicles."""
    cx = (x0 + x1) / 2
    w = x1 - x0
    stem = [(cx-19,top+12),(cx-11,top+38),(cx-9,stem_to-12),(cx-20,stem_to),
            (cx+18,stem_to),(cx+9,stem_to-12),(cx+12,top+38),(cx+19,top+12)]
    c.put(c.mask(lambda p:p.poly(catmull_rom_path(stem[:4],closed=False)+catmull_rom_path(stem[4:],closed=False))), DENDRITE_DARK)
    c.put(c.mask(lambda p:p.poly([(cx-13,top+16),(cx-5,top+42),(cx-5,stem_to),(cx+8,stem_to),(cx+7,top+42),(cx+13,top+16)])), DENDRITE)
    c.put(c.mask(lambda p:p.line([(cx-6,top+22),(cx-1,top+44),(cx-2,stem_to)],2.2)), FLESH_LIGHT, .65)
    cap = [(x0-4,top),(x1+4,top),(x1+6,top+7),(x1-5,top+17),(cx+w*.27,top+22),
           (cx,top+28),(cx-w*.27,top+22),(x0+5,top+17),(x0-6,top+7)]
    c.put(c.mask(lambda p:p.poly(cap)), DENDRITE_DARK)
    c.put(c.mask(lambda p:p.poly([(x0,top),(x1,top),(x1+2,top+7),(x1-9,top+13),(cx,top+20),(x0+9,top+13),(x0-2,top+7)])), FLESH)
    c.put(c.mask(box(x0,top,x1,top+3)), FLESH_LIGHT)
    c.put(c.mask(lambda p:[p.line([(cx,top+24),(cx+dx*.5,top+15),(cx+dx,top+8)],1.7) for dx in (-w*.38,-w*.19,w*.19,w*.38)]), FLESH_DARK)
    c.put(c.mask(lambda p:[p.ellipse(cx+dx,top+13,3.2,4.0) for dx in (-w*.32,-w*.16,0,w*.16,w*.32)]), GLOW)
    c.light(c.mask(lambda p:p.ellipse(cx,top+17,w*.43,8),blur=4), GLOW,.32)


def branch(c, pts, w, colour=DENDRITE):
    m = c.mask(lambda p: p.line(pts, w))
    c.put(m, colour)
    c.light(m * c.mask(lambda p: p.line([(x - w * 0.25, y - w * 0.25) for x, y in pts], w * 0.35), blur=1), FLESH_LIGHT, 0.35)
    return m


def picture(c, x0, y0, x1, y1, scene, tag):
    """Framed miniature memory, with small readable landscape silhouettes."""
    h = y1-y0
    w = x1-x0
    cx = (x0+x1)/2
    c.put(c.mask(box(x0-5,y0-5,x1+5,y1+5)), FRAME_DARK)
    c.put(c.mask(box(x0-4,y0-4,x1+4,y1+3)), FRAME)
    c.put(c.mask(lambda p:(p.rect(x0-4,y0-4,x1+4,y0-2),p.rect(x0-4,y0-4,x0-2,y1+3))), (252,222,158))
    sky = c.mask(box(x0,y0,x1,y1))
    c.paint(sky,c.ramp([(y0,(127,177,222)),(y1,(249,210,185))]))
    if scene in ('hills','house'):
        c.put(c.mask(lambda p:p.poly([(x0,y1),(x0,y0+h*.56),(x0+w*.24,y0+h*.37),(x0+w*.43,y0+h*.57),(x0+w*.74,y0+h*.29),(x1,y0+h*.52),(x1,y1)])), (106,137,139))
        c.put(c.mask(lambda p:p.poly([(x0,y1),(x0,y0+h*.77),(x0+w*.37,y0+h*.56),(x1,y0+h*.8),(x1,y1)])), (111,163,105))
        c.put(c.mask(lambda p:p.ellipse(x1-h*.22,y0+h*.2,h*.095)), (255,235,169))
        if scene=='house':
            c.put(c.mask(box(cx-h*.26,y0+h*.46,cx+h*.26,y0+h*.81)), (235,207,170))
            c.put(c.mask(lambda p:p.poly([(cx-h*.34,y0+h*.47),(cx,y0+h*.23),(cx+h*.34,y0+h*.47)])), (142,62,69))
            c.put(c.mask(lambda p:(p.rect(cx-h*.08,y0+h*.62,cx+h*.07,y0+h*.81),p.rect(cx+h*.12,y0+h*.55,cx+h*.2,y0+h*.67))), (66,76,92))
            c.put(c.mask(lambda p:p.poly([(cx-h*.08,y0+h*.81),(cx+h*.07,y0+h*.81),(cx+h*.17,y1),(cx-h*.24,y1)])), (213,180,141))
        else:
            c.put(c.mask(lambda p:[p.poly([(xx-3,y1),(xx,y0+h*.62),(xx+3,y1)]) for xx in (x0+8,x0+15,x1-8)]), (51,109,90))
    elif scene=='sea':
        c.put(c.mask(box(x0,y0+h*.55,x1,y1)), (65,119,173))
        c.put(c.mask(lambda p:[p.line([(x0+6+i*13,y0+h*.7+j*6),(x0+15+i*13,y0+h*.7+j*6)],1) for i in range(4) for j in range(2)]), (159,207,221))
        c.put(c.mask(lambda p:p.poly([(cx-h*.24,y0+h*.59),(cx+h*.3,y0+h*.59),(cx+h*.16,y0+h*.69),(cx-h*.13,y0+h*.69)])), (123,67,55))
        c.put(c.mask(lambda p:(p.poly([(cx,y0+h*.2),(cx,y0+h*.57),(cx-h*.25,y0+h*.57)]),p.poly([(cx+2,y0+h*.27),(cx+2,y0+h*.57),(cx+h*.24,y0+h*.57)]))), (246,239,215))
    else:
        c.put(sky,(171,125,107))
        c.put(c.mask(box(x0,y0+h*.73,x1,y1)), (102,68,63))
        c.put(c.mask(box(x0+7,y0+6,x0+21,y0+25)), (222,205,157))
        c.put(c.mask(lambda p:(p.rect(cx-14,y0+h*.6,cx+14,y0+h*.7),p.rect(cx-12,y0+h*.7,cx-9,y0+h*.95),p.rect(cx+9,y0+h*.7,cx+12,y0+h*.95))), (101,68,48))
        c.put(c.mask(lambda p:(p.ellipse(cx,y0+h*.56,4,3),p.rect(cx-1,y0+h*.4,cx+1,y0+h*.56))), (240,214,160))
    c.tint(sky,(236,200,230),.16)
    c.put(c.mask(lambda p:[p.ellipse(x,y,1.4) for x in (x0-2,x1+2) for y in (y0-2,y1+2)]), FRAME_DARK)


# ---------------------------------------------------------------------------
# The Callosum
# ---------------------------------------------------------------------------


def signpost(c,k):
    """Three signs at the existing text anchors, topped by a brain."""
    x=740
    c.put(c.mask(box(x-8,470,x+8,CALLOSUM_FLOOR)), WOOD_DARK)
    c.put(c.mask(box(x-5,470,x+4,CALLOSUM_FLOOR)), WOOD)
    c.put(c.mask(lambda p:p.line([(x-2,478),(x-2,635)],1.5)), (162,104,73))
    for y,d in ((500,-1),(540,0),(580,1)):
        if d<0: pts=[(x-70,y),(x+20,y),(x+20,y+26),(x-70,y+26),(x-84,y+13)]
        elif d>0: pts=[(x-20,y),(x+70,y),(x+84,y+13),(x+70,y+26),(x-20,y+26)]
        else: pts=[(x-46,y+6),(x+46,y+6),(x+46,y+30),(x-46,y+30)]
        c.put(c.mask(lambda p:p.poly(pts)), (81,50,55))
        c.put(c.mask(lambda p:p.line(pts+[pts[0]],2)), FRAME)
        # The game supplies the labels; retain an empty high-contrast field.
        c.put(c.mask(lambda p:[p.ellipse(xx,yy,1.4) for xx,yy in pts]), FRAME_DARK)
    c.put(c.mask(lambda p:p.ellipse(x,473,20,5)), FRAME_DARK)
    c.put(c.mask(lambda p:[p.ellipse(x+dx,cy,rx,ry) for dx,cy,rx,ry in ((-11,459,13,13),(10,459,13,13),(-12,466,12,8),(11,466,12,8),(0,455,9,12))]), FLESH_DARK)
    c.put(c.mask(lambda p:[p.ellipse(x+dx,cy,rx,ry) for dx,cy,rx,ry in ((-11,457,11,11),(10,457,11,11),(-11,464,10,7),(10,464,10,7),(0,452,7,9))]), FLESH)
    c.put(c.mask(lambda p:[p.line([(x+dx,447),(x+dx-3,452),(x+dx+2,456),(x+dx-2,461),(x+dx,467)],1.7) for dx in (-12,-5,4,12)]), FLESH_DARK)
    c.put(c.mask(lambda p:p.line([(x-17,452),(x-12,447),(x-7,448)],1.4)), FLESH_LIGHT)
    for lx in (x-30,x+30):
        c.put(c.mask(lambda p:p.line([(x,485),(lx,485),(lx,477)],3)), FRAME_DARK)
        c.put(c.mask(lambda p:p.ellipse(lx,474,5,7)), FRAME)
        glow_bulb(c,lx,474,3.3)


def callosum_caps(c,k):
    """Keep the original synapse ledges and fibre-climb span."""
    g=CALLOSUM_FLOOR
    a0,a1,top=ARCH
    x,climb_top,width,height=FIBRE_CLIMB
    centre=x+width/2
    arch=[(a0-40,g),(a0-22,top+108),(a0-9,top+42),(a0+22,top+13),
          (a0+90,top+13),(a1-65,top+13),(a1-12,top+16),(centre,top+42)]
    arch=catmull_rom_path(arch,closed=False)
    c.put(c.mask(lambda p:p.line(arch,24)), DENDRITE_DARK)
    for i in range(4):
        offset=i*4-5
        c.put(c.mask(lambda p:p.line([(xx+offset*.28,yy+offset) for xx,yy in arch],3.5)), mix(DENDRITE,FLESH_LIGHT,i/4))
    c.put(c.mask(box(a0,top+3,a1,top+12)), DENDRITE)
    c.put(c.mask(box(a0,top,a1,top+4)), FLESH_LIGHT)
    c.put(c.mask(lambda p:[p.ellipse(xx,top+13,5,4) for xx in range(a0+24,a1-8,40)]), FLESH_DARK)
    c.put(c.mask(lambda p:[p.ellipse(xx,top+12,2.8,2.3) for xx in range(a0+24,a1-8,40)]), GLOW)
    # Existing organic climbing fibres, not a new ladder or new rungs.
    for offset in (-11,-5,0,5,11):
        pts=[(centre+offset+3*math.sin(y/36+offset),y) for y in range(climb_top,climb_top+height+1,16)]
        branch(c,pts,5,mix(DENDRITE,FLESH_LIGHT,.35))
    for y in range(climb_top+24,climb_top+height,40):
        c.put(c.mask(lambda p:p.line([(x+3,y+6),(centre,y),(x+width-3,y+6)],2)), GLOW)
        glow_bulb(c,centre,y,3,SPARK,.8)
    for xx,yy,w in CAPS:
        synapse_cap(c,xx,xx+w,yy,g)
    for (xa,ya,wa),(xb,yb,wb) in zip(CAPS,CAPS[1:]):
        pts=[(xa+wa*.8,ya+14),(xa+wa+14,ya-8),(xb-14,yb+26),(xb+wb*.15,yb+16)]
        c.light(c.mask(lambda p:p.line(pts,3),blur=2),SPARK,.8)
        c.put(c.mask(lambda p:p.line(pts,1.2)),SPARK,.55)


# ---------------------------------------------------------------------------
# The Neural Cathedral
# ---------------------------------------------------------------------------


def memory_frames(c,k):
    """Framed scenes and a single connected strip of perforated film."""
    x0,x1,_=GALLERY
    for i,scene in enumerate(('hills','house','sea','room','hills','sea')):
        fx=x0+40+i*100; fy=340+(i%2)*40
        c.put(c.mask(lambda p:p.line([(fx+10,fy-5),(fx+35,fy-40),(fx+60,fy-5)],1.8)),FLESH_LIGHT,.8)
        c.put(c.mask(lambda p:p.ellipse(fx+35,fy-40,3.5)),FRAME)
        picture(c,fx,fy,fx+70,fy+52,scene,('memory',i))
    def y_at(x): return 469+9*math.sin((x-x0)/62)
    xs=list(range(x0+20,x1-5,5))
    c.put(c.mask(lambda p:p.line([(x,y_at(x)) for x in xs],22)), (37,27,46))
    c.put(c.mask(lambda p:[p.line([(x,y_at(x)+dy) for x in xs],1.3) for dy in (-10,10)]), FRAME_DARK)
    for i,col in enumerate(((157,184,194),(214,175,156),(107,160,170))):
        c.put(c.mask(lambda p:[p.poly([(x,y_at(x)-6),(x+16,y_at(x+16)-6),(x+16,y_at(x+16)+6),(x,y_at(x)+6)]) for j,x in enumerate(range(x0+28,x1-23,21)) if j%3==i]),col)
    c.put(c.mask(lambda p:[p.rect(x,y_at(x)+dy-1.3,x+3,y_at(x)+dy+1.3) for x in range(x0+26,x1-10,9) for dy in (-8,8)]), (228,207,185))


def dendrite_tree(c,k):
    """Organic tapered dendrite trunk, with unchanged flat branch tops."""
    g=CATHEDRAL_FLOOR; t=1530
    outline=[(t-66,g),(t-31,g-39),(t-27,934),(t-17,865),(t-14,800),(t-28,713),(t-22,640),(t-8,600),
             (t+7,595),(t+15,642),(t+8,713),(t+27,800),(t+16,873),(t+12,940),(t+31,g-20),(t+63,g)]
    c.put(c.mask(lambda p:p.poly(catmull_rom_path(outline,closed=False))), DENDRITE_DARK)
    c.put(c.mask(lambda p:p.poly(catmull_rom_path([(t-34,g),(t-18,940),(t-8,866),(t-3,798),(t-17,712),(t-12,646),(t,604),(t+6,648),(t-2,713),(t+15,800),(t+5,872),(t+4,939),(t+19,g)],closed=False))), DENDRITE)
    c.put(c.mask(lambda p:p.line([(t-13,g),(t-10,945),(t+3,864),(t+4,800),(t-12,713),(t-5,646),(t+2,608)],3)), FLESH_LIGHT,.65)
    for x0,x1,top in BRANCHES:
        left=x1<t; near=x1 if left else x0; far=x0 if left else x1; mid=(near+t)/2
        pts=[(t,top+46),(mid,top+26),(near,top+11),((near+far)/2,top+13),(far,top+6)]
        pts=catmull_rom_path(pts,closed=False)
        c.put(c.mask(lambda p:p.line(pts,24)) * (c.y >= top),DENDRITE_DARK)
        c.put(c.mask(lambda p:p.line(pts,12)) * (c.y >= top),DENDRITE)
        c.put(c.mask(lambda p:p.poly([(x0,top),(x1,top),(x1-9,top+14),((x0+x1)/2,top+21),(x0+9,top+14)])),FLESH_DARK)
        c.put(c.mask(lambda p:p.poly([(x0,top),(x1,top),(x1-8,top+8),((x0+x1)/2,top+13),(x0+8,top+8)])),FLESH)
        c.put(c.mask(box(x0,top,x1,top+3)),FLESH_LIGHT)
        c.put(c.mask(lambda p:[p.line([(xx,top+7),(xx+(-4 if left else 4),top+13)],1.6) for xx in range(x0+20,x1-10,18)]),FLESH_DARK)
        c.put(c.mask(lambda p:p.ellipse(far,top+8,9,7)),FLESH_DARK)
        glow_bulb(c,far,top+8,4.5)
        # Small offshoots descend from the underside; no new false walk tops.
        for xx in (x0+48,x0+112):
            dx=-11 if left else 11
            c.put(c.mask(lambda p:p.line([(xx,top+14),(xx+dx,top+27),(xx+dx*1.5,top+37)],3)),DENDRITE)
            glow_bulb(c,xx+dx*1.5,top+37,2.3,FLUID,.5)
    for dx in (-57,-30,27,55):
        c.put(c.mask(lambda p:p.line([(t-5,g-30),(t+dx*.55,g-12),(t+dx,g)],5)),FLESH_DARK)


# ---------------------------------------------------------------------------
# The Weights
# ---------------------------------------------------------------------------


def gate_shape(c,x0,x1,top,kind):
    """Chip packages retain the AND/OR silhouettes and full ledge spans."""
    cy=top+26; w=x1-x0
    if kind=='and':
        body=c.mask(lambda p:(p.rect(x0,top,x0+w*.55,top+52),p.ellipse(x0+w*.55,cy,w*.45,26)))
    else:
        body=c.mask(lambda p:p.poly([(x0,top),(x0+w*.5,top),(x1,cy),(x0+w*.5,top+52),(x0,top+52),(x0+w*.18,cy)]))
    c.put(body,(18,24,49))
    c.put(np.clip((body-c.soften(body,2))*3,0,1),PANEL_LIGHT)
    # The flat walk cap is a structural part of the package, not a detached line.
    c.put(c.mask(lambda p:p.poly([(x0,top),(x1,top),(x1-5,top+10),(x0+w*.62,top+21),(x0+8,top+10)])), PANEL_LIGHT)
    c.put(c.mask(box(x0,top,x1,top+4)),TRACE)
    c.put(c.mask(lambda p:p.line([(x0+5,top+5),(x1-6,top+5)],1.5)),NODE,.65)
    for y in (cy-12,cy+12):
        c.put(c.mask(lambda p:p.line([(x0-30,y),(x0+17,y)],4)),PANEL_LIGHT)
        c.put(c.mask(lambda p:p.line([(x0-30,y),(x0+17,y)],1.7)),TRACE)
        c.put(c.mask(lambda p:p.ellipse(x0-30,y,3.4)),NODE)
    c.put(c.mask(lambda p:p.line([(x0+w*.76,cy),(x1+30,cy)],4)),PANEL_LIGHT)
    c.put(c.mask(lambda p:p.line([(x0+w*.76,cy),(x1+30,cy)],1.8)),TRACE)
    # A smaller recognizable gate diagram on the face.
    if kind=='and':
        bow=[(x0+52+16*math.cos(a),cy+14*math.sin(a)) for a in np.linspace(-math.pi/2,math.pi/2,17)]
        sym=[(x0+30,cy+14),(x0+30,cy-14),*bow,(x0+30,cy+14)]
    else:
        t=np.linspace(0,1,13)
        upper=[(x0+25+52*u,cy-14*(1-u**2.4)) for u in t]
        hollow=[(x0+25+8*math.sin(math.pi*u),cy+14-28*u) for u in t]
        sym=[*upper,*[(x,2*cy-y) for x,y in reversed(upper)],*hollow]
    c.put(c.mask(lambda p:p.line(sym,2)),NODE)
    c.put(c.mask(lambda p:[p.ellipse(x0+22,y,2.3) for y in (cy-9,cy+9)]),TRACE)
    glow_bulb(c,x1+30,cy,3,NODE,.6)


def red_herring_board(c,k,t):
    """The board, on: the corners track the rabbit and the bar is never sure
    by less than nine parts in ten."""
    c.still("board",lambda q:herring_picture(q,k))
    x0,y0,y1=1560,600,760; rx,ry=1730,690
    grow=2.6*math.sin(math.tau*t)
    c.put(c.mask(lambda p:[p.line([(xx+sx*14,yy),(xx,yy),(xx,yy+sy*14)],2) for xx,sx in ((rx-72-grow,1),(rx+76+grow,-1)) for yy,sy in ((ry-78-grow*.4,1),(ry+41+grow,-1))]),WARN,.85)
    c.put(c.mask(box(x0+12,y0+12,x0+24,y1-12)),(96,33,48))
    c.put(c.mask(box(x0+14,y0+15+5*(1+math.sin(math.tau*2*t+1)),x0+22,y1-15)),WARN)


def herring_picture(c,k):
    """A biased classifier, with a recognizable rabbit and example cards."""
    x0,y0,x1,y1=1560,600,1900,760
    c.put(c.mask(box(x0-8,y0-8,x1+8,y1+8)),(19,26,51))
    c.put(c.mask(box(x0-5,y0-5,x1+5,y1+5)),PANEL_LIGHT)
    scr=c.mask(box(x0,y0,x1,y1)); c.put(scr,(38,14,25))
    c.put(scr*(.5+.5*np.sin(c.y*1.4)),(63,23,39),.32)
    c.put(c.mask(lambda p:[p.line([(x,y0+14),(x,y1-14)],.7) for x in range(x0+42,x1-15,24)]), (86,34,55),.55)
    c.put(c.mask(lambda p:[p.line([(x0+42,y),(x1-14,y)],.7) for y in range(y0+14,y1-10,24)]),(86,34,55),.55)
    rx,ry=1730,690
    rabbit=c.mask(lambda p:(p.ellipse(rx-5,ry,43,22),p.ellipse(rx-32,ry+10,23,22),p.ellipse(rx+38,ry-18,19,17),
        p.poly([(rx+29,ry-29),(rx+25,ry-51),(rx+28,ry-69),(rx+36,ry-65),(rx+42,ry-29)]),
        p.poly([(rx+40,ry-30),(rx+46,ry-68),(rx+55,ry-70),(rx+57,ry-58),(rx+49,ry-28)]),
        p.ellipse(rx-50,ry-6,11,11),p.ellipse(rx-29,ry+31,26,6),p.ellipse(rx+35,ry+27,19,5),
        p.line([(rx+17,ry+9),(rx+22,ry+24),(rx+35,ry+27)],9)))
    c.put(rabbit,WARN); c.light(c.soften(rabbit,4),WARN,.28)
    c.put(c.mask(lambda p:(p.ellipse(rx+44,ry-22,3.5),p.ellipse(rx+55,ry-13,2.3))), (70,17,33))
    c.put(c.mask(lambda p:p.line([(rx-40,ry-5),(rx-15,ry-15),(rx+10,ry-13)],1.7)),(255,174,170))
    # Example cards; labels remain in the map.
    c.put(c.mask(lambda p:[p.ellipse(xx,y0-4,1.8) for xx in (x0+8,x1-8)]),NODE)
    for i in range(4):
        px=x0+20+i*84; cy=y1+46
        c.put(c.mask(box(px-2,y1+18,px+62,y1+72)),PANEL_LIGHT)
        c.put(c.mask(box(px,y1+20,px+60,y1+70)),SCREEN)
        if i<3:
            cx=px+30
            c.put(c.mask(lambda p:(p.ellipse(cx,cy+3,15,12),p.poly([(cx-14,cy-1),(cx-12,cy-16),(cx-3,cy-7)]),p.poly([(cx+14,cy-1),(cx+12,cy-16),(cx+3,cy-7)]))),SCREEN_LIGHT)
            c.put(c.mask(lambda p:[p.ellipse(cx+dx,cy+1,1.9,2.4) for dx in (-5,5)]),PANEL)
            c.put(c.mask(lambda p:p.poly([(cx-2,cy+5),(cx+2,cy+5),(cx,cy+8)])),PANEL)
        else:
            c.put(c.mask(lambda p:p.ring(px+30,cy,12,1.8)),SCREEN_LIGHT,.65)
            c.put(c.mask(lambda p:p.ellipse(px+30,cy+17,1.6)),TRACE)


def weights_racks(c,k):
    """Server cabinets with replaceable modules; retain their walk tops."""
    g=WEIGHTS_FLOOR; rng=c.rand('rack lights')
    racks=((1960,2140,896),(2180,2360,768))
    slots=[(x0+8,x1-8,y) for x0,x1,top in racks for y in range(top+14,g-12,24)]
    c.put(c.mask(lambda p:[p.rect(x0,top,x1,g) for x0,x1,top in racks]),PANEL)
    c.put(c.mask(lambda p:[p.rect(x0+6,top+8,x1-6,g-5) for x0,x1,top in racks]),(13,21,43))
    c.put(c.mask(lambda p:[p.rect(x0,top,x1,top+3) for x0,x1,top in racks]),TRACE)
    c.put(c.mask(lambda p:[p.rect(x0,y,x1,y+20) for x0,x1,y in slots]),PANEL_LIGHT)
    c.put(c.mask(lambda p:[p.rect(x0+3,y+3,x1-3,y+17) for x0,x1,y in slots]),(32,44,76))
    c.put(c.mask(lambda p:[p.rect(x0+10+i*23,y+5,x0+28+i*23,y+15) for x0,x1,y in slots for i in range(4)]),(17,27,50))
    c.put(c.mask(lambda p:[p.line([(x0+12+i*23,y+7),(x0+26+i*23,y+7)],1) for x0,x1,y in slots for i in range(4)]),(83,105,146))
    c.put(c.mask(lambda p:[p.rect(x1-15,y+5,x1-6,y+15) for x0,x1,y in slots]),(110,130,159))
    lights=[(x0+13+i*23,y+12,rng.random()) for x0,x1,y in slots for i in range(4)]
    c.put(c.mask(lambda p:[p.ellipse(x,y,1.8) for x,y,r in lights if r<.8]),FLUID)
    c.put(c.mask(lambda p:[p.ellipse(x,y,1.8) for x,y,r in lights if r>=.8]),(255,170,80))
    c.put(c.mask(lambda p:[p.ellipse(xx,yy,1.6) for x0,x1,top in racks for xx in (x0+4,x1-4) for yy in range(top+9,g-5,28)]),(129,151,178))
    c.put(c.mask(box(1960,612,2384,615)),TRACE,.8)
    c.put(c.mask(lambda p:[p.rect(x,615,x+3,640) for x in range(1964,2384,24)]),PANEL_LIGHT)


# ---------------------------------------------------------------------------
# The Echo Chamber
# ---------------------------------------------------------------------------


def echo_screens(c,k):
    """Draw the wall and monitor rails."""
    g=ECHO_FLOOR
    wall=c.mask(box(16,32,1264,g))
    c.paint(wall,c.ramp([(32,(22,21,44)),(g,(46,32,73))]))
    rows = (140, 240, 340)
    c.put(c.mask(lambda p:[p.rect(x-2,112,x+2,466) for x in range(64,1240,96)]),(58,56,90))
    c.put(c.mask(lambda p:[p.rect(30,y+72,1250,y+82) for y in rows]),(25,24,53))
    c.put(c.mask(lambda p:[p.rect(30,y+74,1250,y+76) for y in rows]),PANEL_LIGHT)
    c.light(c.mask(lambda p:p.ellipse(640,g-10,220,60),blur=30),VIOLET,.35)
    c.put(c.mask(box(16,g-6,1264,g)),VIOLET,.4)


def echo_monitor(direction):
    def draw(c, _k, t):
        for bounds, colour in (
            ((1, 1, 87, 81), (14, 21, 43)),
            ((3, 3, 85, 79), PANEL_LIGHT),
            ((6, 6, 82, 72), (60, 101, 148)),
            ((8, 8, 80, 29), (116, 174, 218)),
            ((6, 54, 82, 72), (43, 71, 116)),
        ):
            c.put(c.mask(box(*bounds)), colour)

        head = 44 - direction * 10
        profile = [(-13, 63), (-13, 51), (-5, 45), (-6, 40), (-10, 31),
                   (-10, 22), (-6, 17), (2, 16), (9, 20), (10, 27),
                   (15, 32), (10, 34), (10, 38), (7, 42), (2, 43),
                   (2, 47), (14, 54), (14, 63)]
        c.put(c.mask(lambda p: p.poly([(head + direction * x, 6 + y) for x, y in profile])), (19, 29, 55))
        c.put(c.mask(lambda p: p.ellipse(head + direction * 6, 34, 1.1)), (174, 217, 236))
        bubble = 44 + direction * 17
        c.put(c.mask(lambda p: (
            p.ellipse(bubble, 24, 13.7, 10),
            p.poly([(bubble - direction * 3, 30), (bubble - direction * 11, 37),
                    (bubble + direction * 5, 31)]),
        )), (229, 241, 248))
        # The dots of the reply come one after the other.
        c.put(c.mask(lambda p: [p.ellipse(bubble + dx, 24, 1.6) for dx in (-6, 0, 6)[:int(t * 4 + .01)]]), (55, 73, 103))
        c.put(c.mask(lambda p: p.ellipse(78, 76, 1.5)), FLUID)
        c.put(c.mask(box(10, 75, 20, 77)), (22, 30, 60))

    return draw


#: The Register: the middle of each cell, which the script lights.
REGISTER_CELLS = tuple(640 + (i - 3.5) * 76 for i in range(8))
REGISTER_CELL_Y = 104


def rounded(x0, y0, x1, y1, r):
    """A box with corners cut round by `r`."""
    corners = ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180))
    pts = [(x + r * math.cos(math.radians(a + d)), y + r * math.sin(math.radians(a + d)))
           for x, y, a in corners for d in range(0, 91, 15)]
    return lambda p: p.poly(pts)


def register_cells(c, k):
    """A brass-framed bank of eight dark glass cells, hung from the ceiling."""
    x0, x1, top, low = 304, 976, 58, 150
    c.put(c.mask(lambda p: [p.rect(x - 7, 44, x + 7, top + 6) for x in (372, 564, 716, 908)]), PANEL)
    c.put(c.mask(lambda p: [p.rect(x - 7, 44, x - 4, top + 6) for x in (372, 564, 716, 908)]), PANEL_LIGHT)
    c.put(c.mask(rounded(x0, top, x1, low, 10)), FRAME_DARK)
    c.put(c.mask(rounded(x0 + 2, top + 1, x1 - 2, low - 4, 9)), FRAME)
    c.put(c.mask(rounded(x0 + 8, top + 7, x1 - 8, low - 9, 6)), PANEL)
    c.put(c.mask(box(x0 + 12, top + 2, x1 - 12, top + 4)), (252, 222, 158))
    # Cooling fins at the ends, and a bolt at each corner.
    c.put(c.mask(lambda p: [p.rect(x, top + 14, x + 3, low - 16) for a in (314, 938) for x in range(a, a + 26, 6)]), PANEL_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2.4) for x in (x0 + 5, x1 - 5) for y in (top + 8, low - 11)]), FRAME_DARK)
    # The bus that joins the cells, and its drops.
    c.put(c.mask(box(344, low - 20, 936, low - 17)), TRACE, 0.55)
    for x in REGISTER_CELLS:
        y0, y1 = REGISTER_CELL_Y - 33, REGISTER_CELL_Y + 33
        c.put(c.mask(rounded(x - 24, y0, x + 24, y1, 11)), (110, 130, 159))
        glass = c.mask(rounded(x - 21, y0 + 3, x + 21, y1 - 3, 9))
        c.paint(glass, c.ramp([(y0, (26, 36, 72)), (y1, (9, 13, 30))]))
        # The dark filament, its two posts, and the shine of the glass.
        c.put(c.mask(lambda p: p.line([(x, y0 + 12), (x, y1 - 12)], 4)), (62, 78, 118))
        c.put(c.mask(lambda p: (p.rect(x - 8, y0 + 8, x + 8, y0 + 11), p.rect(x - 8, y1 - 11, x + 8, y1 - 8))), FRAME)
        c.put(c.mask(lambda p: p.line([(x - 15, y0 + 13), (x - 15, y1 - 22)], 2.6)), (150, 190, 230), 0.55)


#: Every piece: its frame in its room, and how it is drawn.
PIECES: Dict[str, Piece] = {
    # neural_callosum
    "neural_signpost": Piece((640, 440, 840, 640), signpost),
    "neural_callosum_caps": Piece((1076, 312, 2080, 640), callosum_caps),
    # neural_cathedral
    "neural_memory_frames": Piece((620, 290, 1240, 500), memory_frames),
    "neural_dendrite_tree": Piece((1260, 590, 1800, 1024), dendrite_tree),
    # neural_weights
    **{f"neural_{kind}_gate": Piece((x0 - 40, top - 8, x1 + 40, top + 60),
                                    lambda c, k, gate=(x0, x1, top, kind): gate_shape(c, *gate)) for x0, x1, top, kind in GATES},
    "neural_red_herring_board": Piece((1540, 580, 1920, 840), red_herring_board, px=2.0, frames=8, frame_ms=170),
    "neural_weights_racks": Piece((1950, 600, 2384, 1024), weights_racks),
    # neural_echo_chamber
    "neural_echo_monitor_left": Piece((0, 0, 88, 82), echo_monitor(-1), frames=4, frame_ms=380),
    "neural_echo_monitor_right": Piece((0, 0, 88, 82), echo_monitor(1), frames=4, frame_ms=380),
    "neural_echo_screens": Piece((16, 32, 1264, 512), echo_screens),
    # neural_register
    "neural_register_cells": Piece((288, 44, 992, 158), register_cells),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
