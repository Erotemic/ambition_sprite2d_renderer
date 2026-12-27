"""Hobford (level 1, `intro.ldtk`): a farming village in hill country, newly
on the gate network. Clear morning, the sun from the left.

Drawn in room coordinates (`_district_props`) on the numbers of
`game/ambition_map_assets/ambition_content/generators/intro/make_specs.py`.
Both rooms have their ground at y 512 (`LOW_FLOOR`). Where the room walks
on a one-way board, the piece draws what the board is: its top edge is the
walk line.

`intro_hobford` (`HOUSES`, `village()`):

- `hill_village_cottage`: porch board x 260..340 at 464, roof x 300..540 at 400.
  Limestone, a thatched roof, a door and two windows, a bench by the door.
- `hill_village_smithy`: porch 860..940 at 464, roof 900..1160 at 400, and the
  hay loft over it, x 1000..1120 at 336, with its hoist beam. The old
  smithy sells gate goods now: crates of batteries and lamp oil outside.
- `hill_village_inn`: porch 1460..1540 at 464, roof 1500..1800 at 400. The
  Plough: two storeys under a slate roof, its bay window.
- `hill_village_well`: over the well (x 1248..1312, top 464): its stone curb
  (the solid block), posts, roof, windlass and bucket.
- `hill_village_notice_board`: the board under the room's three notices
  (their middles at x 2090, y 312..396), east of the inn: oak posts, a little roof.

`intro_millstream` (`millstream()`):

- `hill_village_mill`: porch 1520..1680 at 464, the upper floor's gallery
  1600..1820 at 400, the loft door's landing 1720..1840 at 336. A stone
  mill with a timber upper storey, a hoist over the loft door, and the
  wheel on its east end.

The upper row's rooms have their ground at y 672 (`COUNTRY_FLOOR`):

- `hill_survey_station` (`intro_wake_room`): Alice's station east of
  where she stands (x 940): her tent, the theodolite on its tripod, a
  ranging pole and a folding table of maps.
- `hill_meadow_oak` (`intro_high_meadow`): the oak beside the shepherd's
  hut. Nothing stands on it, so its boughs are drawn as boughs, not boards.
- `hill_gate_office` (`intro_gate_clearing`): the guard post under its
  roof board (x 1380..1560 at 480): new prefabricated steel on a stone
  footing, a window with a counter, a cable run, a lamp.

`intro_woods` (`HOLLOW`): `hill_woods_hollow_oak`, the oak split open, its
three shelves the climb's boards, and the gap between its roots that is the
way down into the salt run. `intro_millstream`: `hill_salt_run_hatch`, the
trapdoor in the hollow's floor at the other end.

`intro_fell` (`fell()`): `hill_fell_rocks`, `hill_fell_gorse` (and each
as `_slope`, its foot on the drove road's rise of 0.4), and
`hill_fell_fold_wall` and `hill_fell_cairn`
over the solid blocks they are: drawn about their own origin, placed many
times (`fell()`'s `DRESSING` table says where the ground under each one's
middle is in its frame).

The blocks of the land (a stepping stone, a stream rock, a root, a standing
stone, the meadow's wall and hut) are drawn over the solid blocks they are,
and `hill_gate_barrier` is the look of the clearing's barrier (`LockWall`):
see "the blocks of the land, drawn" below.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Dict

import numpy as np

from ._botanical_art import wild_parts
from ._severable_art import draw_layers, layer_anchors
from . import _toon_loops as TL
from ._district_props import INK, Piece, targets
from ._finish import curve, smooth, solid
from ._town_kit import box, mix, scale
from ._workshop import PIECES as WORKSHOP_PIECES
from ._adit import PIECES as ADIT_PIECES

G = 512
PORCH = G - 48
ROOF = G - 112
LOFT = G - 176

PAL = {
    "stone": (176, 168, 150), "stone_light": (226, 220, 202), "trim": (214, 206, 186), "dark": (34, 32, 30),
    "glass_top": (178, 206, 226), "glass_low": (120, 146, 164), "lamp": (255, 206, 140), "wood": (110, 78, 50),
    "leaf": (78, 120, 62), "iron": (44, 44, 46), "brass": (176, 140, 72), "glaze": (190, 160, 80),
}
LIMESTONE = (214, 202, 174)
LIMESTONE_WARM = (200, 182, 150)
THATCH = (186, 150, 86)
THATCH_DARK = (132, 100, 56)
OAK = (88, 62, 42)
OAK_LIGHT = (150, 112, 74)
SLATE = (84, 92, 104)
DOOR_GREEN = (62, 92, 70)
DOOR_RED = (128, 52, 40)
BOARD = (132, 98, 64)
PAPER = (232, 222, 196)
IRON = (46, 46, 48)


def walk_edge(c, x0, x1, y, colour=OAK):
    """The walked top of a board at `y`: a plank's face and its lit edge."""
    c.put(c.mask(box(x0, y, x1, y + 6)), colour)
    c.put(c.mask(box(x0, y, x1, y + 1.4)), mix(colour, (255, 240, 210), 0.5))
    c.put(c.mask(box(x0, y + 5, x1, y + 6)), scale(colour, 0.6))


def post(c, x, y0, y1, w=6.0, colour=OAK):
    c.put(c.mask(box(x - w / 2, y0, x + w / 2, y1)), colour)
    c.put(c.mask(box(x - w / 2, y0, x - w / 2 + 1.2, y1)), mix(colour, (255, 236, 200), 0.3))


def thatch(c, x0, x1, eave, ridge, tag):
    """A thatched roof whose eave is the walk line at `eave`: a thick, rounded
    mass rising to `ridge`, combed in straw lines, its ridge bound."""
    cx = (x0 + x1) / 2
    pts = [(x0 - 14, eave + 4), (x0 - 6, eave - 6), (x0 + 30, ridge + 8), (cx, ridge), (x1 - 30, ridge + 8), (x1 + 6, eave - 6), (x1 + 14, eave + 4)]
    m = c.mask(lambda p: p.poly(pts), blur=0.6)
    c.put(m, THATCH)
    rng = c.rand(tag, "straw")
    straw = c.mask(lambda p: [p.line([(x, eave + 2), (cx + (x - cx) * 0.55 + rng.uniform(-3, 3), ridge + 10)], 0.7) for x in np.arange(x0 - 10, x1 + 12, 3.2)])
    c.put(straw * m, THATCH_DARK, 0.45)
    c.tone(m * (c.noise((tag, "thatch"), 24, 10, 3) - 0.5), 0.22)
    # The sun side of the roof is lighter, the far side in shade.
    c.tone(m * np.clip((cx - c.x) / max(1.0, x1 - x0), -0.5, 0.5), 0.18)
    # The bound ridge and the cut eave.
    c.put(c.mask(lambda p: p.poly([(x0 + 26, ridge + 10), (cx, ridge - 2), (x1 - 26, ridge + 10), (cx, ridge + 6)])), scale(THATCH, 0.78))
    c.put(c.mask(box(x0 - 14, eave, x1 + 14, eave + 5)), THATCH_DARK)
    c.put(c.mask(box(x0 - 14, eave, x1 + 14, eave + 1.4)), mix(THATCH, (255, 244, 210), 0.45))
    return m


def bench(c, x0, x1, y_seat):
    c.put(c.mask(box(x0, y_seat, x1, y_seat + 4)), OAK_LIGHT)
    for x in (x0 + 4, x1 - 6):
        c.put(c.mask(box(x, y_seat + 4, x + 3, G)), OAK)


def porch(c, x0, x1, wall_x, tag):
    """A lean-to porch roof on two posts: its boards at PORCH from x0 to x1."""
    roof = c.mask(lambda p: p.poly([(x0 - 6, PORCH + 6), (x1, PORCH + 6), (x1, PORCH - 10), (x0 - 6, PORCH - 2)]))
    c.put(roof, SLATE)
    c.tone(roof * (c.noise((tag, "porch"), 20, 4, 2) - 0.5), 0.2)
    walk_edge(c, x0 - 6, x1, PORCH)
    for x in (x0 + 4, wall_x - 6 if wall_x < x1 else x1 - 6):
        post(c, x, PORCH + 6, G, 5)


# Materials for the lower street and the millstream.
def _street_stone(c, x0, y0, x1, y1, colour, tag, *, course=11, span=23):
    """Stone courses with irregular joints and light on the cut faces."""
    rng = c.rand(tag, 'courses')
    bounds = c.mask(box(x0, y0, x1, y1))
    c.put(bounds, scale(colour, 0.61))
    faces = [[] for _ in range(6)]
    lights, darks, chips = [], [], []
    y = y1
    row = 0
    while y > y0:
        top = max(y0, y - rng.uniform(course * .84, course * 1.16))
        x = x0 - (span * .5 if row % 2 else 0)
        while x < x1:
            w = rng.uniform(span * .68, span * 1.34)
            a, b = x + .5, x + w - .5
            t, d = top + .5, y - .45
            if d - t > 1 and b - a > 2:
                pts = [(a,t+1.2),(a+1.7,t),(b-1.7,t+rng.uniform(-.25,.45)),(b,t+1.3),
                       (b-.2,d-1.3),(b-1.3,d),(a+1.5,d),(a,d-1.4)]
                faces[rng.randrange(len(faces))].append(pts)
                lights.append([pts[0],pts[1],pts[2],pts[3],(b-2.5,t+2.4),(a+2.1,t+2.1)])
                darks.append([pts[3],pts[4],pts[5],pts[6],pts[7],(a+1.8,d-1.7),(b-2.0,d-2.0)])
                if rng.random() < .27:
                    u = rng.uniform(a+2,b-2)
                    v = rng.uniform(t+2,max(t+2,d-1.7))
                    chips.append([(u-1.5,v),(u+.3,v-.7),(u+1.8,v+.1)])
            x += w
        y = top
        row += 1
    for i, polys in enumerate(faces):
        c.put(c.mask(lambda pen: [pen.poly(q) for q in polys]) * bounds, scale(colour,.85+i*.057))
    c.put(c.mask(lambda pen: [pen.poly(q) for q in lights])*bounds, scale(colour,1.19), .74)
    c.put(c.mask(lambda pen: [pen.poly(q) for q in darks])*bounds, scale(colour,.70), .75)
    c.put(c.mask(lambda pen: [pen.line(q,.5) for q in chips])*bounds, scale(colour,.72), .52)
    c.tone(bounds*(c.noise((tag,'grain'),28,20,3)-.5),.16)
    c.tone(bounds*np.clip((c.y-y0)/max(1,y1-y0),0,1),-.13)
    return bounds


def _street_beam(c, a, b, w, colour=OAK, *, pegs=False):
    """A timber with a lit edge and end pegs."""
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    if length < .001:
        return
    nx,ny=-dy/length,dx/length
    def shift(p,t):
        return p[0]+nx*t,p[1]+ny*t
    pts=[shift(a,-w/2),shift(b,-w/2),shift(b,w/2),shift(a,w/2)]
    m=c.mask(lambda pen: pen.poly(pts))
    c.put(m,scale(colour,.68))
    c.put(c.mask(lambda pen: pen.line([a,b],w*.76))*m,colour)
    side=-1 if nx+ny>0 else 1
    c.put(c.mask(lambda pen: pen.line([shift(a,side*w*.32),shift(b,side*w*.32)],max(.6,w*.16)))*m,scale(colour,1.46))
    if pegs:
        for t in (.10,.90):
            x,y=a[0]+dx*t,a[1]+dy*t
            c.put(c.mask(lambda pen: pen.ellipse(x,y,w*.15))*m,scale(colour,.48))


def _street_thatch(c,x0,x1,eave,ridge,tag):
    """Overlapping straw courses with a rounded ridge and a cut eave."""
    rng=c.rand(tag,'bundles')
    w=x1-x0
    left,right=x0-13,x1+13
    pts=[(left,eave+4),(left+3,eave-5),(x0+w*.12,ridge+8),(x0+w*.23,ridge+2),
         (x0+w*.76,ridge+2),(x1-w*.10,ridge+10),(right-3,eave-5),(right,eave+4)]
    m=c.mask(lambda pen: pen.poly(pts))
    c.put(m,THATCH_DARK)
    groups=[[] for _ in range(7)]
    strands=[[],[]]
    hems=[]
    depth=eave-ridge
    for i,y in enumerate(np.arange(eave+2,ridge-8,-8.5)):
        t=np.clip((eave-y)/depth,0,1)
        step=8.8-2.5*t
        for x in np.arange(left-8+(i%2)*step*.5,right+8,step):
            bw=step*rng.uniform(.88,1.18)
            dx=(x-(x0+x1)*.5)*.065
            y0=y-rng.uniform(8.7,9.7)
            bottom=y+rng.uniform(-1.2,1.3)
            q=[(x-dx,y0),(x+bw-dx,y0+.6),(x+bw,bottom-1.3),(x+bw*.65,bottom+.4),(x+bw*.18,bottom+.1),(x,bottom-1)]
            groups[rng.randrange(7)].append(q)
            hems.append(q[2:])
            for _ in range(6):
                u=rng.uniform(.08,.92)*bw
                strands[rng.randrange(2)].append([(x+u-dx,y0+2),(x+u-dx*.5+rng.uniform(-.7,.7),(y0+bottom)*.5),(x+u,bottom-1)])
    # Group the straw bundles by shade to limit the number of masks.
    for i,polys in enumerate(groups):
        c.put(c.mask(lambda pen: [pen.poly(q) for q in polys])*m,scale(THATCH,.91+i*.036))
    c.put(c.mask(lambda pen: [pen.line(q,.65) for q in hems])*m,scale(THATCH,.60),.66)
    for lines,col in zip(strands,(scale(THATCH,.64),scale(THATCH,1.34))):
        c.put(c.mask(lambda pen: [pen.line(q,.39) for q in lines])*m,col,.63)
    c.tone(m*np.clip(((x0+x1)*.5-c.x)/w,-.5,.5),.24)
    c.tone(m*(c.noise((tag,'straw'),35,18,3)-.5),.18)
    # A bound ridge and a straight eave at the walk line.
    a,b=x0+w*.22,x0+w*.77
    cap=c.mask(lambda pen: pen.poly([(a-6,ridge+8),(a,ridge),(b,ridge),(b+6,ridge+8),(b-3,ridge+11),(a+3,ridge+11)]))
    c.put(cap,scale(THATCH,.83))
    c.put(c.mask(lambda pen: pen.line([(a,ridge+1.3),(b,ridge+1.3)],2.2))*cap,scale(THATCH,1.28))
    c.put(c.mask(lambda pen: [pen.line([(x,ridge+2),(x-2,ridge+9)],.9) for x in np.arange(a+4,b,7)])*cap,scale(THATCH,.63))
    c.put(c.mask(box(left,eave,right,eave+5)),scale(OAK,.91))
    c.put(c.mask(box(left,eave,right,eave+1.3)),scale(THATCH,1.30))
    c.put(c.mask(lambda pen: [pen.rect(x,eave+2,x+2,eave+5) for x in np.arange(left+4,right,10)]),scale(OAK,.61))


def _street_slate(c,x0,x1,eave,ridge,tag,*,inset=.25,overhang=10):
    """Slate roof with a separate near face, hips, and staggered courses."""
    rng=c.rand(tag,'slates')
    a,b=x0-overhang,x1+overhang
    u,v=x0+(x1-x0)*inset,x1-(x1-x0)*inset
    pts=[(a,eave),(u,ridge),(v,ridge),(b,eave)]
    m=c.mask(lambda pen: pen.poly(pts))
    c.put(m,scale(SLATE,.63))
    faces=[[] for _ in range(6)]
    edges=[]
    for i,y in enumerate(np.arange(eave-5,ridge-6,-5.2)):
        for x in np.arange(a-10+(i%2)*5,b+10,10):
            t=y+rng.uniform(-.25,.25)
            q=[(x+.45,t),(x+9.5,t),(x+9.6,t+4.1),(x+8.6,t+4.8),(x+1.2,t+4.8),(x+.4,t+3.9)]
            faces[rng.randrange(6)].append(q)
            edges.append(q[3:5])
    for i,polys in enumerate(faces):
        c.put(c.mask(lambda pen: [pen.poly(q) for q in polys])*m,scale(SLATE,.86+i*.085))
    c.put(c.mask(lambda pen: [pen.line(q,.65) for q in edges])*m,scale(SLATE,1.38),.70)
    # Hip seams and ridge cap.
    c.tone(c.mask(lambda pen: pen.poly([(a,eave),(u,ridge),(u+12,eave)]))*m,.14)
    c.tone(c.mask(lambda pen: pen.poly([(b,eave),(v,ridge),(v-12,eave)]))*m,-.20)
    c.put(c.mask(lambda pen: pen.line([(a,eave),(u,ridge),(v,ridge),(b,eave)],2.1)),scale(SLATE,.73))
    c.put(c.mask(lambda pen: pen.line([(u,ridge-.6),(v,ridge-.6)],1.8)),scale(SLATE,1.48))
    c.put(c.mask(box(a,eave,b,eave+4)),scale(OAK,.82))
    c.put(c.mask(box(a,eave,b,eave+1.2)),scale(SLATE,1.38))


def _street_wall(c,x0,x1,top,floor,colour,tag):
    m=_street_stone(c,x0,top,x1,floor,colour,tag,course=11,span=24)
    # Corner stones and the foundation have larger faces.
    for a,b in ((x0,x0+10),(x1-10,x1)):
        _street_stone(c,a,top,b,floor,scale(colour,.96),(tag,'corner',a),course=15,span=15)
    _street_stone(c,x0,floor-9,x1,floor,scale(colour,.79),(tag,'plinth'),course=9,span=28)
    c.tone(m*np.clip((c.x-(x1-12))/12,0,1),-.19)
    return m


def _street_porch(c,x0,x1,wall_x,tag,*,floor=G):
    # Braces join the posts to the deck.
    top=floor-48
    _street_slate(c,x0,x1,top,top-10,tag,inset=.18,overhang=4)
    walk_edge(c,x0,x1,top,OAK)
    for x in (x0+5,wall_x-6 if wall_x<x1 else x1-6):
        _street_beam(c,(x,top+6),(x,floor),5.8,pegs=True)
        dx=11 if x<x0+10 else -11
        _street_beam(c,(x,top+20),(x+dx,top+6),3.6,pegs=True)


def _street_chimney(c,x,y_base,w,h,tag):
    top=y_base-h
    _street_stone(c,x-w/2,top,x+w/2,y_base,LIMESTONE_WARM,tag,course=6,span=10)
    c.put(c.mask(box(x+w/2-3,top,x+w/2,y_base)),scale(LIMESTONE_WARM,.64),.72)
    c.put(c.mask(box(x-w/2-2,top-3,x+w/2+2,top+2)),scale(STONE_GREY,.80))
    c.put(c.mask(box(x-w/2-2,top-3,x+w/2+2,top-1.7)),scale(LIMESTONE,1.10))
    c.put(c.mask(box(x-w/2+2,top-2.7,x+w/2-2,top-1.5)),(48,45,41))


def _street_door(c,k,cx,w,h,colour,tag,*,arch=False,glass_lit=0.0):
    k.door(cx,w,h,colour,arch=arch,glass_lit=glass_lit,tag=tag)
    x0,x1=cx-w/2,cx+w/2
    floor=k.ground
    top=floor-h
    # Recessed panels, iron hinges, and a thick threshold.
    y=top+(w*.52 if arch else 5)
    for a,b in ((x0+3,cx-1.4),(cx+1.4,x1-3)):
        c.put(c.mask(box(a,y,b,floor-7)),scale(colour,.66))
        c.put(c.mask(box(a+1,y+1,b-1,floor-8)),scale(colour,1.12))
        c.put(c.mask(box(a+1,y+1,b-1,y+2)),scale(colour,1.37))
    for hy in (y+5,floor-12):
        c.put(c.mask(box(x0+.8,hy,x0+6,hy+2)),IRON)
        c.put(c.mask(lambda pen: pen.ellipse(x0+4.8,hy+1,.6)),(174,164,138))
    c.put(c.mask(lambda pen: pen.ring(x1-5,floor-24,1.8,.9)),(210,167,80))
    c.put(c.mask(box(x0-4,floor-3,x1+4,floor)),scale(LIMESTONE,.77))
    c.put(c.mask(box(x0-4,floor-3,x1+4,floor-2)),scale(LIMESTONE,1.10))


def facade_door(colour, width, height, *, arch=False, glass_lit=0.0):
    def draw(c, k):
        k.ground = height + 1
        _street_door(c, k, (width + 10) / 2, width, height, colour, "facade_door",
                     arch=arch, glass_lit=glass_lit)

    return Piece((0, 0, width + 10, height + 2), draw)


def _street_crate(c,x,y,w,h,mark):
    m=c.mask(box(x,y,x+w,y+h))
    c.put(m,scale(BOARD,.63))
    for i in range(4):
        a=x+i*w/4
        c.put(c.mask(box(a+.5,y+1,a+w/4-.4,y+h-1))*m,scale(BOARD,.95+.10*(i%2)))
    for a,b in (((x+1.5,y+1.5),(x+w-1.5,y+1.5)),((x+1.5,y+h-1.5),(x+w-1.5,y+h-1.5)),
                ((x+1.5,y+1.5),(x+1.5,y+h-1.5)),((x+w-1.5,y+1.5),(x+w-1.5,y+h-1.5))):
        _street_beam(c,a,b,2.6,BOARD,pegs=True)
    cx,cy=x+w/2,y+h/2
    if mark=='battery':
        c.put(c.mask(box(cx-4,cy-5,cx+4,cy+6)),(53,57,51))
        c.put(c.mask(box(cx-2,cy-7,cx+2,cy-5)),(53,57,51))
        c.put(c.mask(lambda pen: pen.line([(cx-2,cy),(cx+2,cy)],.9)),(224,204,151))
    else:
        c.put(c.mask(lambda pen: (pen.poly([(cx,cy-6),(cx-4,cy+1),(cx+4,cy+1)]),pen.ellipse(cx,cy+1,4,4))),(53,57,51))


def _street_barrel(c,x,foot,w,h):
    y=foot-h
    m=c.mask(lambda pen: pen.poly([(x-w*.36,y+1),(x+w*.36,y+1),(x+w*.5,y+h*.42),(x+w*.42,foot-2),
                                   (x+w*.28,foot),(x-w*.28,foot),(x-w*.42,foot-2),(x-w*.5,y+h*.42)]))
    c.put(m,BOARD)
    c.tone(m*np.clip((x-c.x)/(w*.5),-1,1),.30)
    c.put(c.mask(lambda pen: [pen.line([(x+dx*.72,y+2),(x+dx,y+h*.45),(x+dx*.76,foot-1)],.55) for dx in np.linspace(-w*.42,w*.42,6)])*m,scale(BOARD,.56))
    c.put(c.mask(lambda pen: pen.ellipse(x,y+1,w*.36,2.2)),scale(BOARD,.69))
    c.put(c.mask(lambda pen: pen.ellipse(x,y+.7,w*.29,1.2)),scale(BOARD,1.18))
    for yy in (y+h*.25,y+h*.77):
        c.put(c.mask(box(x-w/2,yy,x+w/2,yy+2.2))*m,IRON)
        c.put(c.mask(box(x-w/2,yy,x+w/2,yy+.65))*m,(143,148,145))


def cottage(c, k):
    x0,x1=300,540
    _street_wall(c,x0,x1,ROOF,G,LIMESTONE,'cottage')
    k.eave_shade(x0,x1,ROOF+4,12)
    for cx in (340,410):
        k.window(cx,ROOF+30,22,24,shutters=DOOR_GREEN,flowers=(214,70,80),tag=f'cottage_win{cx}')
    _street_thatch(c,x0,x1,ROOF,ROOF-70,'cottage_thatch')
    _street_chimney(c,500,ROOF-12,16,72,'cottage_chim')
    _street_porch(c,260,340,x0,'cottage')
    # Bench under the porch.
    _street_beam(c,(270,G-18),(297,G-18),4.2,OAK_LIGHT)
    for x in (274,293):
        _street_beam(c,(x,G-16),(x,G),3.5)
    _street_beam(c,(274,G-8),(293,G-8),2.3)


def _smithy_forge(c):
    """Open workshop: masonry hearth and hood behind a stump-mounted anvil."""
    left, right, top = 1040, 1148, G-67
    opening = c.mask(box(left+4,top+4,right-4,G))
    c.put(c.mask(box(left,top,right,G)),scale(OAK,.56))
    c.put(opening,(42,37,33))
    # A back wall, a dark ceiling recess, and visible stone jamb returns.
    back = _street_stone(c,left+10,top+10,right-10,G-5,(99,87,73),'forge_back',course=9,span=18)
    c.tone(back,-.24)
    c.put(c.mask(lambda p:p.poly([(left+4,top+4),(right-4,top+4),(right-10,top+10),(left+10,top+10)])),(35,30,27))
    c.put(c.mask(lambda p:p.poly([(left+4,top+4),(left+10,top+10),(left+10,G-5),(left+4,G)])),(76,62,49))
    c.put(c.mask(lambda p:p.poly([(right-4,top+4),(right-10,top+10),(right-10,G-5),(right-4,G)])),(49,42,36))
    c.put(c.mask(lambda p:p.poly([(left+4,G),(left+10,G-5),(right-10,G-5),(right-4,G)])),(103,87,67))
    # Furnace stack, flared smoke hood and refractory-brick hearth.
    x = 1119
    _street_stone(c,x-7,top+4,x+7,G-43,(112,96,83),'forge_flue',course=6,span=8)
    hood = c.mask(lambda p:p.poly([(x-7,G-47),(x+7,G-47),(x+19,G-33),(x+19,G-29),(x-19,G-29),(x-19,G-33)]))
    c.put(hood,(54,55,54))
    c.tone(hood*np.clip((x-c.x)/18,-1,1),.40)
    c.put(c.mask(lambda p:p.line([(x-7,G-47),(x-19,G-33),(x+19,G-33)],1.2))*hood,(115,115,105))
    c.put(c.mask(lambda p:p.line([(x+7,G-46),(x+18,G-33)],1.0))*hood,(31,32,33))
    c.put(c.mask(box(x-20,G-33,x+20,G-30)),(77,75,69))
    c.put(c.mask(box(x-19,G-31,x+19,G-29)),(31,28,25))
    _street_stone(c,x-17,G-30,x+17,G,(144,108,83),'forge_bricks',course=6,span=10)
    # The arched opening is cut into the masonry; the individual arch bricks
    # radiate from its spring line instead of crossing the mouth.
    spring=G-14
    r=10.0
    c.put(c.mask(lambda p:p.arch(x-12.5,spring-12.5,x+12.5,G-4)),(76,48,36))
    for i in range(9):
        a=math.pi+i*math.pi/9+.035
        b=math.pi+(i+1)*math.pi/9-.035
        q=[(x+rr*math.cos(t),spring+rr*math.sin(t)) for rr,t in ((r,a),(14,a),(14,b),(r,b))]
        c.put(c.mask(lambda p:p.poly(q)),(155+7*(i%3),105+5*(i%3),77+4*(i%3)))
    mouth=c.mask(lambda p:p.arch(x-r,spring-r,x+r,G-5))
    c.put(mouth,(34,24,21))
    # Interior illumination is confined to the workshop surfaces, never an
    # external glow or a baked ground shadow.
    glow=np.exp(-(((c.x-x)/22)**2+((c.y-(G-12))/20)**2)*1.8)
    c.tint(opening*glow,(218,101,44),.36)
    c.put(mouth,(62,30,21))
    c.tint(mouth*np.clip((c.y-(G-24))/17,0,1),(231,85,27),.65)
    rng=c.rand('smithy','embers')
    for j in range(17):
        xx=x+rng.uniform(-9,9); yy=G-rng.uniform(5.5,9.8)
        rr=rng.uniform(.8,2.1)
        coal=[(xx-rr,yy+.5),(xx-rr*.55,yy-rr*.65),(xx+rr*.6,yy-rr),(xx+rr,yy+.5),(xx+.4,yy+rr*.5)]
        c.put(c.mask(lambda p:p.poly(coal))*mouth,((255,163,52),(177,55,25),(255,215,105),(85,39,26))[j%4])
    c.put(c.mask(box(x-17,G-5,x+17,G-2)),(96,66,48))
    c.put(c.mask(box(x-16,G-5,x+16,G-4)),(187,124,76))
    # A compact leather bellows feeds the hearth through a short iron tuyere.
    # Its lower board rests on a trestle, and the nozzle enters the brick side.
    _street_beam(c,(1094,G-13),(1094,G),2.4,BOARD)
    _street_beam(c,(1090,G-3),(1098,G-3),2.1,BOARD)
    bellows=[(1089,G-23),(1100,G-19),(1102,G-15),(1089,G-13)]
    c.put(c.mask(lambda p:p.poly(bellows)),(83,61,43))
    c.put(c.mask(lambda p:p.line([(1089,G-23),(1102,G-16)],2.0)),OAK_LIGHT)
    c.put(c.mask(lambda p:p.line([(1089,G-13),(1102,G-15)],2.0)),OAK)
    c.put(c.mask(lambda p:[p.line([(1089,G-y),(1100,G-17)],.55) for y in (16,19,21)]),(151,108,71),.80)
    c.put(c.mask(lambda p:p.line([(1101,G-16),(1106,G-16)],2.0)),(97,99,95))
    # Anvil: iron feet and a curved waist, a polished face, tapered horn,
    # squared heel and hardy hole. All are attached to the same stump.
    a=1073
    foot=G-16
    stump=c.mask(lambda p:p.poly([(a-9,foot-1),(a+9,foot-1),(a+8,G-1),(a+4,G),(a-8,G),(a-10,G-3)]))
    c.put(stump,(119,81,50))
    c.tone(stump*np.clip((a-c.x)/10,-1,1),.30)
    c.put(c.mask(lambda p:[p.line([(a+d,foot+1),(a+d*.82,G-8),(a+d*1.1,G-1)],.75) for d in (-7,-4,-1,3,6)])*stump,(72,49,35),.80)
    c.put(c.mask(lambda p:p.ellipse(a,foot,9,2.4)),(163,121,75))
    c.put(c.mask(lambda p:p.ellipse(a,foot,6.4,1.5)),(123,88,55))
    c.put(c.mask(box(a-10,G-6,a+9,G-3))*stump,(51,52,49))
    c.put(c.mask(box(a-10,G-6,a+9,G-5))*stump,(118,114,99))
    shape=[(a-22,foot-17),(a-17,foot-17.7),(a-9,foot-21),(a+13,foot-21),
           (a+15,foot-18),(a+15,foot-14),(a+7,foot-14),(a+3,foot-9),
           (a+4,foot-4),(a+10,foot-2),(a+10,foot),(a-10,foot),
           (a-10,foot-2),(a-4,foot-4),(a-3,foot-9),(a-7,foot-14),(a-15,foot-15)]
    body=c.mask(lambda p:p.poly(shape))
    c.put(body,(78,86,90))
    c.tone(body*np.clip((a-c.x)/18,-1,1),.25)
    c.put(c.mask(lambda p:p.poly([(a-22,foot-17),(a-9,foot-21),(a+13,foot-21),(a+15,foot-18),(a-8,foot-18)]))*body,(179,186,184))
    c.put(c.mask(lambda p:p.line([(a-22,foot-17),(a-8,foot-18),(a+15,foot-18)],1.05))*body,(222,223,209))
    c.put(c.mask(lambda p:p.poly([(a-8,foot-17),(a+15,foot-17),(a+15,foot-14),(a+7,foot-14),(a+3,foot-9),(a+4,foot-4),(a+10,foot-2),(a+10,foot),(a+3,foot),(a-1,foot-5),(a-1,foot-10)]))*body,(49,55,59))
    c.put(c.mask(lambda p:p.line([(a-6,foot-13),(a-3,foot-9),(a-4,foot-4),(a-9,foot-2)],1.1))*body,(124,134,135))
    c.put(c.mask(lambda p:p.poly([(a+8,foot-20),(a+11,foot-20),(a+12,foot-18.9),(a+9,foot-18.9)])),(48,51,52))
    c.tint(body*np.clip((c.x-a)/16,0,1),(190,105,52),.20)
    # A hammer and tongs on the back wall, above the work area.
    _street_beam(c,(1061,top+13),(1093,top+13),2.6,BOARD)
    c.put(c.mask(lambda p:p.line([(1067,top+14),(1067,top+26)],1.9)),OAK_LIGHT)
    c.put(c.mask(box(1062,top+14,1072,top+18)),(94,99,99))
    c.put(c.mask(box(1062,top+14,1072,top+15)),(158,162,155))
    c.put(c.mask(lambda p:p.line([(1080,top+14),(1085,top+20),(1083,top+28)],1.15)),(133,136,130))
    c.put(c.mask(lambda p:p.line([(1090,top+14),(1085,top+20),(1088,top+28)],1.15)),(133,136,130))
    c.put(c.mask(lambda p:p.ellipse(1085,top+20,1.2)),(183,177,158))
    # Foreground lintel and jambs, with pegged knee braces.
    _street_beam(c,(left+3,top+3),(right-3,top+3),6.0,pegs=True)
    for x,dx in ((left+3,1),(right-3,-1)):
        _street_beam(c,(x,top+5),(x,G),6.0,pegs=True)
        _street_beam(c,(x,top+18),(x+dx*12,top+5),4.0,pegs=True)
        c.put(c.mask(box(x-3,G-5,x+3,G)),(110,99,83))


def _smithy_loft(c,k):
    """A timber hay loft with inset doors, a threshold and a braced hoist."""
    x0,x1=1000,1120
    k.wall(x0,LOFT,x1,ROOF,(194,172,133),texture='plaster',tag='loft')
    # Inset timber panels, each board with its own grain and shaded lower edge.
    for a,b in ((1004,1038),(1082,1116)):
        panel=c.mask(box(a,LOFT+7,b,ROOF-5))
        c.put(panel,scale(BOARD,.75))
        for i,x in enumerate(np.arange(a,b,6.0)):
            end=min(x+5.6,b)
            c.put(c.mask(box(x+.3,LOFT+7,end,ROOF-5))*panel,scale(BOARD,.94+.07*(i%3)))
            c.put(c.mask(lambda p:p.line([(x+1,LOFT+9),(x+1.4,ROOF-7)],.6))*panel,scale(BOARD,1.35),.75)
        c.tone(panel*(c.noise(('smithy','loft_planks',a),12,6,2)-.5),.18)
    # Deep doorway, inner floor and stacked hay. Doors are swung outward,
    # revealing their inner braces and iron strap hinges.
    c.put(c.mask(box(1037,LOFT+6,1083,ROOF-3)),scale(OAK,.54))
    c.put(c.mask(box(1041,LOFT+11,1079,ROOF-4)),(38,33,28))
    c.put(c.mask(lambda p:p.poly([(1041,LOFT+11),(1046,LOFT+15),(1046,ROOF-8),(1041,ROOF-4)])),(92,65,43))
    c.put(c.mask(lambda p:p.poly([(1041,ROOF-4),(1046,ROOF-8),(1075,ROOF-8),(1079,ROOF-4)])),(116,84,51))
    for i,(x,y,w,h) in enumerate(((1048,ROOF-19,15,11),(1062,ROOF-19,14,11),(1055,ROOF-30,15,11))):
        bale=c.mask(lambda p:p.poly([(x,y+2),(x+2,y),(x+w-2,y),(x+w,y+2),(x+w,y+h-1),(x+w-2,y+h),(x,y+h)]))
        c.put(bale,scale(THATCH,.83+i*.09))
        rng=c.rand('smithy','bale',i)
        straw=[[(x+rng.uniform(0,w),y+rng.uniform(1,h-1)),(x+rng.uniform(0,w),y+rng.uniform(1,h-1))] for _ in range(15)]
        c.put(c.mask(lambda p:[p.line(q,.4) for q in straw])*bale,scale(THATCH,1.38),.72)
        c.put(c.mask(lambda p:[p.line([(x+d,y),(x+d,y+h)],.85) for d in (w*.27,w*.73)])*bale,(89,65,40))
    for x,dx in ((1038,-1),(1082,1)):
        outer=x+dx*15
        door=c.mask(lambda p:p.poly([(x,LOFT+8),(outer,LOFT+12),(outer,ROOF-7),(x,ROOF-3)]))
        c.put(door,scale(BOARD,1.13 if dx<0 else .89))
        for i in (1,2,3):
            xx=x+dx*i*3.6
            c.put(c.mask(lambda p:p.line([(xx,LOFT+8+i),(xx,ROOF-3-i)],.7))*door,scale(OAK,.73))
        for y in (LOFT+17,ROOF-13):
            c.put(c.mask(lambda p:p.line([(x,y),(outer,y+dx*.4)],2.1))*door,scale(OAK,.80))
            c.put(c.mask(box(x-2,y-1,x+2,y+1)),IRON)
        c.put(c.mask(lambda p:p.line([(outer,LOFT+18),(x,ROOF-13)],2.4))*door,scale(OAK,.81))
        c.put(c.mask(lambda p:p.ring(outer-dx*3,LOFT+36,1.7,.7)),(150,136,105))
    # Structural beams frame the panels; the sill supports the open doors.
    for x in (1002,1038,1082,1118):
        _street_beam(c,(x,LOFT+4),(x,ROOF-2),4.8,pegs=True)
    for a,b in (((1002,LOFT+18),(1016,LOFT+5)),((1118,LOFT+18),(1104,LOFT+5))):
        _street_beam(c,a,b,3.8,pegs=True)
    _street_beam(c,(1000,ROOF-2),(1120,ROOF-2),4.0,pegs=True)
    _street_beam(c,(1036,ROOF-4),(1084,ROOF-4),3.4,OAK_LIGHT)
    _street_slate(c,1000,1120,LOFT,LOFT-43,'loft_roof',inset=.36,overhang=6)
    # Separate the sunlit hip and the cooler main slate face. The mask
    # stays within the original roof silhouette and preserves the walk line.
    roof=c.mask(lambda p:p.poly([(994,LOFT),(1043.2,LOFT-43),(1076.8,LOFT-43),(1126,LOFT)]))
    c.tone(roof*np.clip((1126-c.x)/132,0,1),.22)
    c.put(c.mask(lambda p:p.line([(994,LOFT),(1043.2,LOFT-43)],1.8))*roof,scale(SLATE,1.18),.72)
    c.put(c.mask(lambda p:p.line([(1076.8,LOFT-43),(1126,LOFT)],1.6))*roof,scale(SLATE,.64),.85)
    # Roof edges and exposed rafter ends under the fascia.
    c.put(c.mask(lambda p:p.line([(994,LOFT-.8),(1043.2,LOFT-43),(1076.8,LOFT-43),(1126,LOFT-.8)],1.3)),scale(SLATE,1.12))
    walk_edge(c,994,1126,LOFT)
    for x in np.arange(998,1125,8):
        c.put(c.mask(box(x,LOFT+4,x+2.4,LOFT+7)),scale(OAK,.73))
    # Hoist mast, diagonal knee brace, iron straps and a winding drum.
    mast=1115; tip=1146; beam_y=LOFT-29
    _street_beam(c,(mast,ROOF-4),(mast,beam_y),7.4,pegs=True)
    _street_beam(c,(1108,beam_y),(1150,beam_y),6.8,pegs=True)
    _street_beam(c,(mast,LOFT+2),(1143,LOFT-26),5.1,pegs=True)
    for y in (LOFT+9,ROOF-10):
        c.put(c.mask(box(mast-4,y,mast+4,y+2.8)),(68,69,65))
        c.put(c.mask(lambda p:p.ellipse(mast,y+1.4,.8)),(155,148,126))
    # Rope runs from the drum up the mast, around a guide, along the beam
    # and over the grooved tip sheave. The hook hangs from a closed eye.
    drum_y=LOFT+17
    c.put(c.mask(box(mast-6,drum_y-4,mast+5,drum_y+4)),scale(BOARD,.66))
    c.put(c.mask(lambda p:[p.line([(x,drum_y-3),(x+.6,drum_y+3)],.85) for x in np.arange(mast-4,mast+4,1.6)]),(174,139,89))
    for x in (mast-6,mast+5):
        c.put(c.mask(lambda p:p.ellipse(x,drum_y,1.6,5)),(68,70,66))
    c.put(c.mask(lambda p:p.line([(mast-6,drum_y),(mast-10,drum_y),(mast-12,drum_y+6)],1.8)),IRON)
    c.put(c.mask(box(mast-14,drum_y+4.5,mast-10,drum_y+7)),OAK_LIGHT)
    rope=(193,157,104)
    guide=mast+4; sy=beam_y+5; radius=3.7
    for x in (guide,tip):
        c.put(c.mask(lambda p:p.ellipse(x,sy,4.6)),(49,51,50))
        c.put(c.mask(lambda p:p.ellipse(x,sy,3.3)),(139,126,100))
        c.put(c.mask(lambda p:p.ring(x,sy,3.0,.7)),(77,70,57))
        c.put(c.mask(lambda p:p.ellipse(x,sy,1.1)),(198,185,150))
    # Tangent segments and quarter turns follow the two pulley grooves.
    rope_path=[(guide-radius,drum_y-4),(guide-radius,sy)]
    rope_path += [(guide+radius*math.cos(t),sy+radius*math.sin(t)) for t in np.linspace(math.pi,1.5*math.pi,7)]
    rope_path += [(tip+radius*math.cos(t),sy+radius*math.sin(t)) for t in np.linspace(-math.pi/2,0,7)]
    rope_path.append((tip+radius,LOFT+17))
    c.put(c.mask(lambda p:p.line(rope_path,1.15)),rope)
    c.put(c.mask(lambda p:p.ring(tip+3.7,LOFT+18,1.5,.8)),(113,117,112))
    c.put(c.mask(lambda p:p.line([(tip+3.7,LOFT+19.5),(tip+3.7,LOFT+23),(tip+1.2,LOFT+25.5),(tip-1.4,LOFT+24),(tip-1.4,LOFT+21.5)],1.9)),(93,100,101))
    c.put(c.mask(lambda p:p.line([(tip+3,LOFT+21),(tip+2.7,LOFT+23),(tip+1.1,LOFT+24)],.65)),(172,177,167))


def smithy(c,k):
    x0,x1=900,1160
    _street_wall(c,x0,x1,ROOF,G,LIMESTONE_WARM,'smithy')
    k.eave_shade(x0,x1,ROOF+4,12)
    _smithy_forge(c)
    k.window(950,ROOF+32,26,22,shutters=OAK,tag='smithy_win')
    _street_thatch(c,x0,x1,ROOF,ROOF-54,'smithy_thatch')
    _smithy_loft(c,k)
    _street_chimney(c,920,ROOF-24,18,46,'smithy_chim')
    _street_porch(c,860,940,x0,'smithy')


def oil_crate(c, _):
    _street_crate(c, 0, 0, 32, 32, 'oil')


def battery_crate(c, _):
    _street_crate(c, 0, 0, 32, 32, 'battery')


def inn(c,k):
    x0,x1=1500,1800
    _street_wall(c,x0,x1,ROOF,G,LIMESTONE,'inn')
    k.wall(x0,ROOF,x1,ROOF+40,(217,205,180),texture='plaster',tag='inn_upper')
    k.timber(x0,ROOF,x1,ROOF+40,OAK,posts=6,tag='inn_frame')
    k.eave_shade(x0,x1,ROOF+4,10)
    # Projecting bay: the narrow side panes are darker than the front panes.
    x,y=1640,G-73
    bay=[(x,y+8),(x+12,y),(x+88,y),(x+100,y+8),(x+100,G-20),(x,G-20)]
    c.put(c.mask(lambda pen: pen.poly(bay)),scale(OAK,.73))
    for i,(a,b) in enumerate(((x+4,x+13),(x+16,x+37),(x+40,x+60),(x+63,x+84),(x+87,x+96))):
        pane=c.mask(box(a,y+11,b,G-34))
        k.glass(pane,.65,y+11,G-34,f'inn_bay{i}')
        if i in (0,4): c.tone(pane,-.25)
        c.put(c.mask(box(a,y+31,b,y+32.5)),OAK)
    c.put(c.mask(box(x+5,G-32,x+95,G-21)),OAK_LIGHT)
    for bx in np.arange(x+12,x+90,18):
        c.put(c.mask(box(bx,G-30,bx+13,G-23)),scale(OAK_LIGHT,.72))
    c.put(c.mask(lambda pen: pen.poly([(x-4,y+8),(x+10,y-5),(x+90,y-5),(x+104,y+8)])),SLATE)
    c.put(c.mask(box(x-4,y+7,x+104,y+10)),scale(SLATE,.64))
    c.put(c.mask(box(x-4,G-22,x+104,G-18)),OAK)
    for bx in (x+15,x+85): _street_beam(c,(bx,G-18),(bx+3,G-8),4.2)
    for cx in (1540,1680,1760):
        k.window(cx,ROOF+8,20,22,lit=.3,tag=f'inn_up{cx}')
    _street_slate(c,x0,x1,ROOF,ROOF-54,'inn_roof',inset=.25)
    walk_edge(c,x0-10,x1+10,ROOF,scale(SLATE,.83))
    for cx in (1530,1760): _street_chimney(c,cx,ROOF-18,17,72,f'inn_chim{cx}')
    _street_porch(c,1460,1540,x0,'inn')
    for bx,w,h in ((1605,16,24),(1622,14,20)):
        _street_barrel(c,bx,G,w,h)


def well(c,k):
    x0,x1=1248,1312
    cx=(x0+x1)/2
    # Full solid curb, with the dark opening behind its coping stones.
    _street_stone(c,x0,PORCH,x1,G,STONE_GREY,'well_curb',course=10,span=19)
    c.put(c.mask(lambda pen: pen.ellipse(cx,PORCH-1,32,7)),scale(STONE_GREY,1.18))
    c.put(c.mask(lambda pen: pen.ellipse(cx,PORCH-2,25,4.4)),(45,49,47))
    c.put(c.mask(lambda pen: pen.ellipse(cx,PORCH+1,32,4.5)),scale(STONE_GREY,.80))
    c.put(c.mask(box(x0,PORCH,x1,PORCH+5)),scale(STONE_GREY,1.13))
    c.put(c.mask(box(x0,PORCH,x1,PORCH+1.1)),scale(LIMESTONE,1.05))
    for x in (x0+5,x1-5):
        _street_beam(c,(x,PORCH-65),(x,PORCH),6.8,pegs=True)
        dx=12 if x<cx else -12
        _street_beam(c,(x,PORCH-47),(x+dx,PORCH-61),4.2,pegs=True)
    # Drum, flanges, wound rope and a crank connected to the axle.
    yy=PORCH-40
    _street_beam(c,(x0+5,yy),(x1-5,yy),5.5,OAK_LIGHT)
    c.put(c.mask(box(cx-10,yy-5,cx+10,yy+5)),scale(BOARD,.76))
    c.put(c.mask(lambda pen: [pen.line([(x,yy-4),(x+1.2,yy+4)],1.35) for x in np.arange(cx-8,cx+8,2)]),(188,157,104))
    for x in (cx-10,cx+10):
        c.put(c.mask(lambda pen: pen.ellipse(x,yy,2.5,6.1)),OAK_LIGHT)
        c.put(c.mask(lambda pen: pen.ellipse(x+.4,yy,1.2,3.5)),scale(OAK,.71))
    c.put(c.mask(lambda pen: pen.line([(x1-5,yy),(x1+3,yy),(x1+5,yy+8),(x1+10,yy+8)],2.1)),IRON)
    c.put(c.mask(box(x1+6,yy+6.4,x1+11,yy+9.6)),OAK_LIGHT)
    c.put(c.mask(lambda pen: pen.line([(cx,yy+4),(cx,PORCH-23)],1.15)),(193,164,110))
    # Bucket hangs from its bail; the open rim and bands show its volume.
    by=PORCH-17
    c.put(c.mask(lambda pen: pen.line([(cx-6,by+1),(cx-4,by-4),(cx,by-6),(cx+4,by-4),(cx+6,by+1)],1.0)),IRON)
    bucket=c.mask(lambda pen: pen.poly([(cx-7,by),(cx+7,by),(cx+5,by+12),(cx-5,by+12)]))
    c.put(bucket,BOARD)
    c.tone(bucket*np.clip((cx-c.x)/7,-1,1),.27)
    c.put(c.mask(lambda pen: [pen.line([(cx+dx,by+1),(cx+dx*.75,by+11)],.55) for dx in (-4,-2,0,2,4)])*bucket,scale(BOARD,.63))
    c.put(c.mask(lambda pen: pen.ellipse(cx,by,7,2.2)),OAK_LIGHT)
    c.put(c.mask(lambda pen: pen.ellipse(cx,by,5.4,1.25)),(43,45,42))
    for y in (by+3,by+9):
        c.put(c.mask(box(cx-7,y,cx+7,y+1.5))*bucket,IRON)
    _street_slate(c,x0,x1,PORCH-60,PORCH-86,'well_roof',inset=.38,overhang=10)


def _civic_planks(c,x0,y0,x1,y1,colour,tag,*,pitch=12,vertical=False):
    """Paint a plank surface with staggered grain and beveled joints."""
    m=c.mask(box(x0,y0,x1,y1))
    c.put(m,scale(colour,.60))
    rng=c.rand(tag,'planks')
    lo,hi=(x0,x1) if vertical else (y0,y1)
    faces=[[] for _ in range(5)]; lit=[]; grain=[]
    a=lo
    while a<hi:
        b=min(hi,a+pitch*rng.uniform(.86,1.14))
        if vertical:
            faces[rng.randrange(5)].append((a+.35,y0,b-.35,y1))
            lit.append((a+.35,y0,a+1.05,y1))
            for _ in range(3):
                x=rng.uniform(a+.7,max(a+.7,b-.7)); y=rng.uniform(y0,y1)
                grain.append([(x,y),(x+rng.uniform(-.6,.6),min(y1,y+pitch*1.7))])
        else:
            faces[rng.randrange(5)].append((x0,a+.35,x1,b-.35))
            lit.append((x0,a+.35,x1,a+1.05))
            for _ in range(5):
                x=rng.uniform(x0,x1); y=rng.uniform(a+.7,max(a+.7,b-.7))
                grain.append([(x,y),(min(x1,x+pitch*2.2),y+rng.uniform(-.6,.6))])
        a=b
    for i,rs in enumerate(faces):
        c.put(c.mask(lambda pen:[pen.rect(*r) for r in rs])*m,scale(colour,.88+i*.055))
    c.put(c.mask(lambda pen:[pen.rect(*r) for r in lit])*m,scale(colour,1.30),.62)
    c.put(c.mask(lambda pen:[pen.line(q,.5) for q in grain])*m,scale(colour,.65),.48)
    c.tone(m*(c.noise((tag,'wood'),24 if not vertical else 8,8 if not vertical else 24,2)-.5),.16)
    return m


def _civic_fasteners(c,points,r=1.4):
    c.put(c.mask(lambda p:[p.ellipse(x,y,r) for x,y in points]),(49,47,43))
    c.put(c.mask(lambda p:[p.ellipse(x-r*.22,y-r*.28,r*.42) for x,y in points]),(171,170,151))


def notice_board(c,k):
    x0,x1,y0,y1=1860,2320,300,404
    for x in (x0+8,x1-8):
        _street_beam(c,(x,y0-5),(x,G),9,OAK,pegs=True)
        _street_stone(c,x-8,G-12,x+8,G,LIMESTONE_WARM,('notice_foot',x),course=6,span=10)
    for x,sgn in ((x0+8,1),(x1-8,-1)):
        _street_beam(c,(x,y1+30),(x+sgn*34,y1-1),6,OAK,pegs=True)
    _civic_planks(c,x0,y0,x1,y1,scale(BOARD,.69),'village_notice',pitch=15)
    # Leave the three runtime notice lines clear of pins and old paper.
    for y in (y0+2,y1-2):
        _street_beam(c,(x0,y),(x1,y),4.5,OAK_LIGHT,pegs=True)
    for x in (x0+2,x1-2):
        _street_beam(c,(x,y0),(x,y1),4.5,OAK_LIGHT,pegs=True)
    for y in (y0+8,y1-8):
        _civic_fasteners(c,[(x0+8,y),(x1-8,y)],1.5)
    # A shallow shed roof with overlapping slate courses.
    roof=c.mask(lambda p:p.poly([(x0-10,y0),(x1+10,y0),(x1,y0-14),(x0,y0-14)]))
    c.put(roof,(74,82,91))
    for j,y in enumerate((y0-13,y0-8,y0-3)):
        c.put(c.mask(lambda p:p.line([(x0-10,y),(x1+10,y)],1.1))*roof,(139,147,151))
        c.put(c.mask(lambda p:[p.line([(x,y),(x-2,y+5)],.7) for x in np.arange(x0+j*7,x1+10,18)])*roof,(44,51,60))
    c.put(c.mask(box(x0-10,y0-1,x1+10,y0+2)),(52,48,42))


def _lime_plaster(c,x0,x1,y0,y1,colour,tag):
    """Limewash with fine trowel texture and weathering near timber joints."""
    m=c.mask(box(x0,y0,x1,y1))
    c.put(m,colour)
    c.tone(m*(c.noise((tag,"limewash"),18,12,3)-.5),.14)
    c.tone(m*np.clip((c.y-y0)/max(1,y1-y0),0,1),-.075)
    edge=np.maximum(np.clip(1-(c.x-x0)/7,0,1),np.clip(1-(x1-c.x)/7,0,1))
    c.tone(m*edge,-.11)
    return m


def _framed_storey(c,k,x0,x1,y0,y1,posts,tag,*,planks=False):
    """Timber frame with pegged joints and braced end bays."""
    colour=scale(BOARD,.94) if planks else mix(WHITEWASH,LIMESTONE,.30)
    wall=k.wall(x0,y0,x1,y1,colour,texture="none",tag=tag) if planks else _lime_plaster(c,x0,x1,y0,y1,colour,tag)
    if planks:
        c.put(c.mask(lambda p:[p.rect(x,y0,x+.7,y1) for x in np.arange(x0+3,x1,7)])*wall,scale(BOARD,.58))
        c.put(c.mask(lambda p:[p.rect(x+.8,y0,x+1.5,y1) for x in np.arange(x0+3,x1,7)])*wall,scale(BOARD,1.35),.8)
        c.tone(wall*(c.noise((tag,"grain"),36,6,2)-.5),.22)
    for x in posts:
        _street_beam(c,(x,y0+3),(x,y1-3),5.8,pegs=True)
    for a,b in ((posts[0],posts[1]),(posts[-1],posts[-2])):
        _street_beam(c,(a,y1-4),(b,y0+4),4.6,pegs=True)
    for y in (y0+3,y1-3):
        _street_beam(c,(x0,y),(x1,y),6.0,pegs=True)
    k.eave_shade(x0,x1,y0+5,9)


def _gallery(c,x0,x1,y,*,rail=True,posts_to=None,brackets=True):
    """A deck with its upper surface at the room's walk line."""
    if posts_to is not None:
        for x,sign in ((x0+6,1),(x1-6,-1)):
            _street_beam(c,(x,y+7),(x,posts_to),6.0,pegs=True)
            _street_beam(c,(x,y+24),(x+sign*14,y+7),4.0,pegs=True)
    elif brackets:
        for x in np.linspace(x0+12,x1-12,max(2,int((x1-x0)/50))):
            c.put(c.mask(lambda p:p.poly([(x-4,y+8),(x+5,y+8),(x+4,y+25),(x-3,y+19)])),scale(OAK,.72))
            c.put(c.mask(lambda p:p.line([(x-2,y+9),(x-1,y+19),(x+2,y+23)],1.4)),OAK_LIGHT)
    walk_edge(c,x0,x1,y)
    c.put(c.mask(box(x0,y+6,x1,y+10)),scale(OAK,.72))
    c.put(c.mask(lambda p:[p.rect(x,y+2,x+.65,y+6) for x in np.arange(x0+8,x1,12)]),scale(OAK,.62))
    if rail:
        for x in np.linspace(x0+3,x1-3,max(3,int((x1-x0)/22)+1)):
            _street_beam(c,(x,y-21),(x,y),2.8,pegs=False)
        _street_beam(c,(x0,y-21),(x1,y-21),3.8,OAK_LIGHT)
        _street_beam(c,(x0,y-7),(x1,y-7),1.8,OAK)


def _mill_sack(c,x,foot,w,h,tag):
    y=foot-h
    sack=c.mask(lambda p:p.poly([(x-w*.25,y+3),(x-w*.16,y),(x+w*.17,y),(x+w*.25,y+3),
                                (x+w*.42,y+h*.40),(x+w*.5,foot-3),(x+w*.30,foot),
                                (x-w*.34,foot),(x-w*.5,foot-3),(x-w*.41,y+h*.42)]))
    linen=(207,187,143)
    c.put(sack,linen)
    c.tone(sack*np.clip((x-c.x)/(w*.5),-1,1),.24)
    c.tone(sack*(c.noise((tag,"linen"),14,12,2)-.5),.17)
    c.put(c.mask(lambda p:p.line([(x-w*.23,y+4),(x+w*.23,y+4)],1.2)),scale(OAK,.94))
    c.put(c.mask(lambda p:p.line([(x-w*.30,y+h*.37),(x-w*.38,foot-4),(x-w*.18,foot-1)],.7))*sack,scale(linen,.67))


def _mill_wheel_seat(c):
    """What holds the wheel and feeds it: the wheel wall, its bearing and the
    flume. The wheel faces us, so its axle goes back into the wall behind it.
    The wheel turns, so it is its own prop (`hill_mill_wheel`)."""
    wx,wy,r=1960,G-70,61
    # The wheel wall stands out from the mill's east end.
    top=G-118
    wall=_street_stone(c,1896,top,2030,G,scale(LIMESTONE_WARM,.80),'wheel_wall',course=9,span=21)
    c.tone(wall*np.clip((c.x-1896)/134,0,1),-.16)
    c.put(c.mask(box(1893,top-5,2034,top+3)),scale(STONE_GREY,.92))
    c.put(c.mask(box(1893,top-5,2034,top-3.2)),scale(LIMESTONE,1.08))
    # The wall is wet and dark on the side where the water falls.
    c.put(wall*c.mask(lambda p:p.poly([(1998,top),(2030,top),(2030,G),(1990,G)]),blur=5),(70,84,82),.42)
    moss=[(1996+i*4.1,G-4-((i*37)%46),4+(i*7)%5) for i in range(9)]
    c.put(c.mask(lambda p:[p.ellipse(x,y,w,w*.42) for x,y,w in moss])*wall,ALGAE,.8)
    # The bearing block behind the hub.
    _street_beam(c,(wx-21,wy+14),(wx+21,wy+14),9,scale(BOARD,.80),pegs=True)
    c.put(c.mask(box(wx-17,wy-17,wx+17,wy+12)),scale(OAK,.60))
    # The flume: from the mill's wall, over the top of the wheel.
    x0,x1=1890,1970; fy=wy-r-23
    for x in (1903,1938):
        _street_beam(c,(x,fy+10),(x,top),6,pegs=True)
    _street_beam(c,(1938,fy+32),(1962,fy+12),4.4,pegs=True)
    c.put(c.mask(lambda p:p.poly([(x0,fy),(x1,fy+3),(x1,fy+14),(x0,fy+10)])),scale(BOARD,.72))
    c.put(c.mask(lambda p:p.poly([(x0,fy-3),(x1,fy),(x1,fy+5),(x0,fy+2)])),(86,151,165))
    c.put(c.mask(lambda p:p.line([(x0,fy+1),(x1,fy+4)],1.1)),(185,220,217))
    _street_beam(c,(x0,fy+6),(x1,fy+9),6,BOARD)
    for x in (1904,1930,1960):
        c.put(c.mask(box(x,fy+4,x+2,fy+14)),IRON)


MILL_WHEEL = (1880, 340, 2048, 512)
MILL_WATER = (1954, 340, 2068, 512)


def mill_wheel(c,_,t):
    """Two wooden rims and cross-paddles, turned by the water from the flume.

    An overshot wheel: the water (`hill_mill_wheel_water`) goes over the top
    and falls on the east side, so that side goes down. One loop is one spoke of eight, so the last frame meets the
    first."""
    wx,wy,r=1960,G-70,61
    turn=t*math.tau/8
    # Rear rim and spokes are offset to show the wheel's depth.
    def ring(x,y,r,w,colour):
        c.put(c.mask(lambda p:p.ring(x,y,r,w)),colour)
    ring(wx+7,wy-4,r,8,scale(OAK,.74))
    ring(wx+7,wy-4,r-20,4,scale(OAK,.80))
    for a in turn+np.arange(0,math.tau,math.tau/8):
        _street_beam(c,(wx+7,wy-4),(wx+7+(r-3)*math.cos(a),wy-4+(r-3)*math.sin(a)),5,scale(BOARD,.73))
    # Paddles bridge the front and back rim, with the outer edge of each blade
    # at radius 69. The lowest blade stays above the ground.
    for a in turn+np.arange(0,math.tau,math.tau/16):
        ux,uy=math.cos(a),math.sin(a)
        tx,ty=-uy,ux
        def pt(d,t,back=False):
            return (wx+d*ux+t*tx+(7 if back else 0),wy+d*uy+t*ty+(-4 if back else 0))
        q=[pt(r-10,-3),pt(r+8,-3),pt(r+8,-3,True),pt(r-10,-3,True)]
        c.put(c.mask(lambda p:p.poly(q)),scale(BOARD,.86+.22*max(0,-ux)))
        c.put(c.mask(lambda p:p.line(q[1:3],1.0)),scale(BOARD,1.43))
    for a in turn+np.arange(0,math.tau,math.tau/8):
        _street_beam(c,(wx,wy),(wx+(r-3)*math.cos(a),wy+(r-3)*math.sin(a)),6.4,BOARD,pegs=True)
    ring(wx,wy,r,9,scale(OAK,.72))
    ring(wx,wy,r-1.5,5,BOARD)
    ring(wx,wy,r-.5,1.2,scale(BOARD,1.40))
    ring(wx,wy,r-20,4.5,scale(BOARD,.86))
    ring(wx,wy,r-20,1.1,scale(BOARD,1.36))
    for a in turn+np.arange(0,math.tau,math.tau/16):
        x,y=wx+(r-4)*math.cos(a),wy+(r-4)*math.sin(a)
        c.put(c.mask(lambda p:p.ellipse(x,y,1.35)),IRON)
        c.put(c.mask(lambda p:p.ellipse(x-.3,y-.4,.5)),(181,177,158))
    c.put(c.mask(lambda p:p.ellipse(wx,wy,13)),scale(OAK,.66))
    c.put(c.mask(lambda p:p.ellipse(wx,wy,10)),(107,112,111))
    c.put(c.mask(lambda p:p.ring(wx,wy,9,1.4)),(181,184,175))
    c.put(c.mask(lambda p:p.ellipse(wx,wy,4.7)),(50,54,56))


def mill_wheel_water(c,_,t):
    """The water on the wheel: from the flume, round the falling side with the
    paddles, and down into the race. It has no contour, so it is apart from
    the wheel."""
    wx,wy,r=1960,G-70,61
    path=[(1968,wy-r-19),(1974,wy-r-15)]
    path+=[(wx+(r+7)*math.cos(a),wy+(r+7)*math.sin(a)) for a in np.linspace(math.radians(-72),math.radians(16),21)]
    x,y=path[-1]
    path+=[(x+.5*k,y+(G-4-y)*k/6) for k in range(1,7)]
    lengths=np.concatenate([[0],np.cumsum([math.dist(p,q) for p,q in zip(path,path[1:])])]); total=lengths[-1]
    def along(u):
        d=min(max(u,0),1)*total
        return float(np.interp(d,lengths,[p[0] for p in path])),float(np.interp(d,lengths,[p[1] for p in path]))
    def ribbon(width,shift=0):
        return c.mask(lambda p:[p.ellipse(along(i/240)[0]+shift,along(i/240)[1],width*(.7+.5*i/240)) for i in range(241)])
    c.put(ribbon(5.4),(92,160,176),.72)
    c.put(ribbon(3.4,1),(142,204,212),.7)
    for i in range(11):
        u=(t+i/11)%1
        off=(i%3-1)*2.6
        pts=[(along(u+d)[0]+off,along(u+d)[1]) for d in (0,.03,.06,.09)]
        c.put(c.mask(lambda p:p.line(pts,1.8)),(232,248,246),.92)
    # Drops go up from the race and fall back; the foam rolls.
    foot=path[-1][0]
    for i in range(12):
        u=(t+i/12)%1
        side=(i%5-2)*7
        x=foot+side*u+(i%3-1)*3; y=G-6-(26+i%4*7)*4*u*(1-u)
        c.put(c.mask(lambda p:p.ellipse(x,y,2.3-1.1*u)),(206,236,238),.92)
    for i in range(8):
        x=foot-20+i*6.2; w=6.4+2.2*math.sin(math.tau*(t+i*.37))
        c.put(c.mask(lambda p:p.ellipse(x,G-2.5,w,3.8)),(178,220,224),.85)
        c.put(c.mask(lambda p:p.ellipse(x-1,G-3.8,w*.7,2.2)),(236,249,247),.95)


def chimney_smoke(c,_,t):
    """Smoke from a cooking fire. It leaves the flue at (14, 108)."""
    puffs=[((t+i/11)%1,i) for i in range(11)]
    for back,(du,col,k,strength) in enumerate(((1.6,(146,148,156),1,.42),(0,(190,191,195),.9,.5),(-1.9,(222,222,222),.6,.5))):
        for u,i in sorted(puffs,reverse=True):
            x=16+26*u**1.35+2.8*math.sin(math.tau*(u*1.2+i*3/11))*u**.5; y=106-96*u
            r=(3.4+11*u**.75)*(.88+.12*(i%3))
            a=min(1,u*10)*(1-u)**.8*strength
            c.put(c.mask(lambda p:p.ellipse(x+du*r/7,y+du*r/7,r*k,r*k*.88),blur=.5),col,a)


def _cloth(points, t, *, sag=1.0):
    """The y shift of a flag's edge at each x share: still at the pole."""
    return [2.6*sag*u*math.sin(math.tau*(u*1.25-t)) for u in points]


def tower_pennant(c,_,t):
    """The red pennant on the watch tower. Its hoist is at x 2."""
    us=[i/8 for i in range(9)]; dy=_cloth(us,t,sag=1.5)
    top=[(2+34*u,5+4.5*u+d) for u,d in zip(us,dy)]; low=[(2+34*u,15-4.2*u+d) for u,d in zip(us,dy)]
    flag=c.mask(lambda p:p.poly(top+low[::-1]))
    c.put(flag,DOOR_RED)
    c.put(flag*c.mask(lambda p:p.line([(x,y+2) for x,y in top],1.6)),scale(DOOR_RED,1.6))
    for i in range(1,8):
        if math.cos(math.tau*(us[i]*1.25-t))<-.2:
            c.put(flag*c.mask(lambda p:p.poly([top[i],top[i+1],low[i+1],low[i]])),scale(DOOR_RED,.76),.6)



def mill(c,k):
    x0,x1=1600,1900
    upper=G-112
    _street_wall(c,x0,x1,upper,G,LIMESTONE_WARM,"mill")
    _framed_storey(c,k,x0+10,x1-10,LOFT,upper,(1614,1660,1720,1780,1840,1886),"mill_upper",planks=True)
    for cx in (1790,1856):
        k.window(cx,upper+34,22,24,shutters=OAK,tag=f"mill_win{cx}")
    for cx in (1650,1750,1850):
        k.window(cx,LOFT+19,23,27,frame=OAK_LIGHT,tag=f"mill_upper_win{cx}")
    # A dormer gives the loading door a frame and a sill within the roof.
    _street_chimney(c,1640,LOFT-30,16,50,"mill_chim")
    _street_slate(c,x0+10,x1-10,LOFT,LOFT-92,"mill_roof",inset=.28,overhang=14)
    c.put(c.mask(lambda p:p.poly([(1748,LOFT),(1748,LOFT-46),(1780,LOFT-67),(1812,LOFT-46),(1812,LOFT)])),scale(BOARD,.86))
    c.put(c.mask(box(1756,LOFT-45,1804,LOFT)),scale(OAK,.60))
    c.put(c.mask(box(1761,LOFT-40,1799,LOFT)),(41,34,27))
    for x in (1750,1810):
        _street_beam(c,(x,LOFT-45),(x,LOFT),5.2,pegs=True)
    for a,b in (((1744,LOFT-45),(1780,LOFT-70)),((1780,LOFT-70),(1816,LOFT-45))):
        _street_beam(c,a,b,5.4,SLATE)
    # A mast, knee brace and pulley support the suspended sack.
    _street_beam(c,(1808,LOFT),(1808,LOFT-68),6.4,pegs=True)
    _street_beam(c,(1797,LOFT-68),(1840,LOFT-68),6.0,pegs=True)
    _street_beam(c,(1808,LOFT-45),(1835,LOFT-65),4.6,pegs=True)
    c.put(c.mask(lambda p:p.ellipse(1834,LOFT-62,4.8)),IRON)
    c.put(c.mask(lambda p:p.ring(1834,LOFT-62,3.4,1.0)),(157,140,105))
    c.put(c.mask(lambda p:p.line([(1808,LOFT-38),(1808,LOFT-65),(1834,LOFT-65),(1838,LOFT-62),(1838,LOFT-24)],1.1)),(189,153,100))
    _mill_sack(c,1838,LOFT-3,16,21,"hanging_sack")
    _gallery(c,1600,1820,upper)
    _gallery(c,1720,1840,LOFT,rail=False)
    _street_porch(c,1520,1680,x0,"mill_porch")
    for i,(sx,sy) in enumerate(((1536,G),(1554,G),(1545,G-21))):
        _mill_sack(c,sx,sy,19,24,("mill_sack",i))
    _mill_wheel_seat(c)


UPPER = 672


def survey_station(c,k):
    g=UPPER
    # Canvas panels meet at the ridge. The door opens into a dark interior.
    tent=c.mask(lambda p:p.poly([(1060,g),(1107,g-59),(1135,g-54),(1160,g)]))
    c.put(tent,(87,110,76))
    front=c.mask(lambda p:p.poly([(1060,g),(1107,g-59),(1132,g)]))
    c.put(front,(134,151,103))
    c.tone(tent*(c.noise(('survey','canvas'),17,20,2)-.5),.14)
    c.put(c.mask(lambda p:p.poly([(1078,g),(1106,g-49),(1121,g)])),(38,44,35))
    c.put(c.mask(lambda p:p.poly([(1060,g),(1106,g-49),(1096,g-17),(1078,g)])),(157,168,116))
    c.put(c.mask(lambda p:p.poly([(1106,g-49),(1121,g),(1132,g),(1115,g-18)])),(110,128,86))
    c.put(c.mask(lambda p:p.line([(1060,g-1),(1107,g-59),(1135,g-54),(1160,g-1)],1.4)),(63,81,55))
    c.put(c.mask(lambda p:p.line([(1108,g-57),(1132,g-1)],.9)),(181,188,136))
    c.put(c.mask(lambda p:p.line([(1064,g-3),(1093,g-38),(1105,g-55)],.7)),(196,200,149),.65)
    c.put(c.mask(lambda p:p.line([(1136,g-52),(1158,g-3)],.7)),(164,177,123),.7)
    _street_beam(c,(1107,g-59),(1107,g-66),2.2,OAK_LIGHT)
    for a,b in (((1107,g-59),(1046,g-2)),((1135,g-54),(1174,g-2))):
        c.put(c.mask(lambda p:p.line([a,b],.75)),(213,201,162))
        _street_beam(c,(b[0]-1,g-5),(b[0]+1,g),2,OAK)
    # Brass theodolite with a leveled tripod, azimuth circle and telescope.
    tx=990; hy=g-47
    for dx in (-14,14,0):
        a=(tx+dx*.28,hy); b=(tx+dx,g)
        _street_beam(c,a,b,3.2 if dx else 2.5,OAK_LIGHT)
        t=.64
        x=a[0]+(b[0]-a[0])*t; y=a[1]+(b[1]-a[1])*t
        c.put(c.mask(lambda p:p.ellipse(x,y,2.1,1.8)),(58,63,61))
        c.put(c.mask(lambda p:p.line([(b[0],g-5),b],2.2)),(52,58,57))
    c.put(c.mask(lambda p:p.ellipse(tx,hy-1,8,2.8)),(55,61,60))
    c.put(c.mask(box(tx-7,hy-5,tx+7,hy-1)),(178,145,70))
    c.put(c.mask(lambda p:p.ellipse(tx,hy-5,7,2.3)),(228,194,112))
    c.put(c.mask(lambda p:p.ring(tx,hy-11,7,2.4)),(195,160,82))
    c.put(c.mask(box(tx-3,hy-14,tx+3,hy-5)),(144,116,57))
    _street_beam(c,(tx-11,hy-11),(tx+12,hy-16),5.5,(91,108,108))
    c.put(c.mask(lambda p:p.ellipse(tx+12,hy-16,2.8,3.8)),(49,57,60))
    c.put(c.mask(lambda p:p.ellipse(tx+12.4,hy-16,1.5,2.6)),(126,200,205))
    _civic_fasteners(c,[(tx-6,hy-2),(tx+5,hy-2)],.9)
    # Red and white ranging pole with a metal point.
    for i in range(6):
        c.put(c.mask(box(1176,g-90+i*15,1180,g-75+i*15)),(190,60,47) if i%2==0 else (232,230,216))
    c.put(c.mask(box(1179,g-90,1180,g)),(68,62,52),.38)
    c.put(c.mask(box(1176,g-90,1177,g)),(249,239,217),.52)
    # Folding table, folded map and notebook.
    for a,b in (((1020,g-27),(1048,g)),((1048,g-27),(1020,g))):
        _street_beam(c,a,b,2.5,OAK_LIGHT,pegs=True)
    _civic_fasteners(c,[(1034,g-13)],1.5)
    c.put(c.mask(box(1016,g-30,1052,g-26)),OAK)
    c.put(c.mask(lambda p:p.poly([(1016,g-30),(1052,g-30),(1048,g-34),(1020,g-34)])),OAK_LIGHT)
    c.put(c.mask(lambda p:p.poly([(1019,g-31),(1039,g-31),(1043,g-35),(1024,g-35)])),PAPER)
    c.put(c.mask(lambda p:p.line([(1022,g-33),(1028,g-34),(1033,g-32),(1039,g-34)],.65)),(81,126,109))
    c.put(c.mask(box(1041,g-34,1048,g-31)),(49,83,115))


# Oak material shared by the living trees and the obstacles made of their wood.
OAK_BARK_DARK = (55, 46, 35)
OAK_BARK_MID = (104, 79, 54)
OAK_BARK_LIT = (151, 118, 79)
OAK_LEAF_DARK = (43, 69, 42)


def _wood_curve(spine):
    """Smooth authored control points without changing the endpoints."""
    out = []
    for i in range(len(spine)-1):
        a,b,c,d = (spine[max(0,i-1)],spine[i],spine[i+1],spine[min(len(spine)-1,i+2)])
        for t in np.linspace(0,1,7,endpoint=False):
            t2,t3=t*t,t*t*t
            q=tuple(.5*((2*v)+(-u+w)*t+(2*u-5*v+4*w-z)*t2+(-u+3*v-3*w+z)*t3)
                    for u,v,w,z in zip(a,b,c,d))
            out.append((q[0],q[1],max(.2,q[2])))
    return [*out,spine[-1]]


def _wood_strip(spine, lo, hi):
    """A ribbon along a variable-width spine, with offsets in half-widths.

    The normals follow the tangent, so bark grain and taper follow the branch
    rather than running vertically through horizontal limbs.
    """
    sides = []
    for frac in (lo, hi):
        edge = []
        for i, (x, y, r) in enumerate(spine):
            a, b = spine[max(0, i - 1)], spine[min(len(spine) - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = max(math.hypot(dx, dy), 1e-6)
            edge.append((x - dy / length * r * frac, y + dx / length * r * frac))
        sides.append(edge)
    return sides[0] + sides[1][::-1]


def _oak_wood(c, spines, tag, clip=None):
    """Bark on tapered limbs, with curved ridges and interrupted furrows."""
    rng = c.rand(tag, 'bark')
    curves = [_wood_curve(sp) for sp in spines]
    m = c.mask(lambda pen: [pen.poly(_wood_strip(sp, -1, 1)) for sp in curves])
    if clip is not None:
        m *= clip
    c.put(m, OAK_BARK_DARK)
    c.put(c.mask(lambda pen: [pen.poly(_wood_strip(sp, -.96, .95)) for sp in curves]) * m,
          OAK_BARK_MID)
    c.put(c.mask(lambda pen: [pen.poly(_wood_strip(sp, -.90, -.15)) for sp in curves]) * m,
          OAK_BARK_LIT, .52)
    c.put(c.mask(lambda pen: [pen.poly(_wood_strip(sp, .37, .96)) for sp in curves]) * m,
          (78, 57, 42), .69)
    dark, light, plates = [], [], []
    for sp in curves:
        # Bark is a collection of interrupted, interlocking ridges. Use
        # different lengths and widths instead of uniform pinstripes.
        n = max(2, min(12, int(max(q[2] for q in sp) / 4.5)))
        for i in range(n):
            f = -.86 + 1.72 * (i + .5) / n + rng.uniform(-.045,.045)
            phase = rng.uniform(0,math.tau)
            local = [(x, y, r*(.95+.05*math.sin(phase+j*.31))) for j,(x,y,r) in enumerate(sp)]
            w = rng.uniform(.026,.065)
            # Leave gaps and vary the lateral offset at each break.
            start = rng.randrange(0, min(5,len(sp)-2))
            while start < len(sp)-3:
                end = min(len(sp),start+rng.randint(5,15))
                seg=local[start:end]
                drift=f+rng.uniform(-.04,.04)
                dark.append(_wood_strip(seg,drift-w,drift+w))
                light.append(_wood_strip(seg,drift-w-.05,drift-w-.012))
                if rng.random()<.48:
                    plates.append(_wood_strip(seg,drift+w+.015,drift+w+.085))
                start=end+rng.randint(1,4)
    c.put(c.mask(lambda pen: [pen.poly(q) for q in plates]) * m, (133,101,66), .55)
    c.put(c.mask(lambda pen: [pen.poly(q) for q in dark]) * m, OAK_BARK_DARK, .67)
    c.put(c.mask(lambda pen: [pen.poly(q) for q in light]) * m, (174,135,91), .48)
    c.tone(m * (c.noise((tag, 'grain'), 42, 49, 3) - .5), .29)
    return m


def _oak_lobe(rng, x, y, rx, ry):
    """A cluster outline, not a circular stamp. Broad lobes with small bites."""
    pts = []
    phase = rng.uniform(0, math.tau)
    for i in range(40):
        a = math.tau * i / 40
        r = .88 + .08 * math.sin(7 * a + phase) + rng.uniform(-.045, .045)
        pts.append((x + rx * math.cos(a) * r, y + ry * math.sin(a) * r))
    return pts


def _oak_leaf(x, y, length, angle):
    """A simplified lobed oak leaf, oriented along its own midrib."""
    ca, sa = math.cos(angle), math.sin(angle)
    profile = [(-.52, 0), (-.31, -.18), (-.21, -.10), (-.08, -.31),
               (.07, -.16), (.21, -.29), (.32, -.13), (.52, 0),
               (.32, .13), (.21, .29), (.07, .16), (-.08, .31),
               (-.21, .10), (-.31, .18)]
    return [(x + length * (u * ca - v * sa), y + length * (u * sa + v * ca))
            for u, v in profile]


def _oak_crown(c, clusters, tag, *, front=False):
    """Overlapping bough-sized foliage masses with localized leaf sprays.

    Batch masks by depth and color: a tree is a large room-coordinate canvas,
    so avoid allocating a full-size mask for every individual leaf.
    """
    rng = c.rand(tag, 'crown')
    outline, mids, lights = [], [[], [], []], [[], [], []]
    leaves = [[], [], [], []]
    for x, y, rx, ry in clusters:
        q = _oak_lobe(rng, x, y, rx, ry)
        outline.append(q)
        mids[rng.randrange(3)].append([(x + (u-x)*.94-.9, y+(v-y)*.93-1.1) for u,v in q])
        # Offset the sunlit lobes up and left; retain the darker undersides.
        for _ in range(5):
            a = rng.uniform(math.pi, math.tau)
            xx = x + math.cos(a)*rx*rng.uniform(.15,.63) - rx*.08
            yy = y + math.sin(a)*ry*rng.uniform(.15,.62) - ry*.05
            lights[rng.randrange(3)].append(_oak_lobe(rng, xx, yy,
                rx*rng.uniform(.20,.38), ry*rng.uniform(.22,.44)))
        # Individual lobed leaves concentrate in irregular little sprays.
        for _ in range(max(14, int(rx*ry/52))):
            a = rng.uniform(0, math.tau)
            r = rng.uniform(.18,.95)
            xx, yy = x+math.cos(a)*rx*r, y+math.sin(a)*ry*r
            l = rng.uniform(4.5,10.5)
            index = rng.choice((0,1,2,3) if yy < y else (0,0,1,2))
            leaves[index].append(_oak_leaf(xx, yy, l, a+rng.uniform(-.8,.8)))
    m = c.mask(lambda pen: [pen.poly(q) for q in outline])
    c.put(m, OAK_LEAF_DARK)
    mid_colors = [(61,92,46), (74,106,50), (85,117,55)] if front else [(48,76,43),(56,85,45),(65,94,47)]
    hi_colors = [(95,126,59),(110,140,65),(125,149,72)] if front else [(69,99,48),(79,109,52),(92,119,57)]
    for polys,col in zip(mids,mid_colors):
        c.put(c.mask(lambda pen: [pen.poly(q) for q in polys])*m,col)
    for polys,col in zip(lights,hi_colors):
        c.put(c.mask(lambda pen: [pen.poly(q) for q in polys])*m,col,.82)
    for polys,col in zip(leaves,[(42,69,39),(70,100,46),(113,145,65),(155,174,82)] if front else [(40,65,40),(57,85,43),(87,116,52),(114,140,65)]):
        c.put(c.mask(lambda pen: [pen.poly(q) for q in polys])*m,col,.87)
    c.tone(m*(c.noise((tag,'leaf_grain'), 36, 36, 2)-.5),.12)


def _oak_knot(c, x, y, rx, ry, clip):
    """A closed knot, with the grain curling around the dark center."""
    for f,col in ((1.0,OAK_BARK_DARK),(.79,OAK_BARK_LIT),(.60,OAK_BARK_MID),(.38,OAK_BARK_DARK),(.20,(48,39,31))):
        c.put(c.mask(lambda pen: pen.ellipse(x,y,rx*f,ry*f))*clip,col)


def _oak_moss(c, patches, tag, clip):
    rng = c.rand(tag, 'moss')
    blobs, tips = [], []
    for x,y,rx,ry in patches:
        for _ in range(max(8,int(rx*ry/12))):
            a = rng.uniform(0,math.tau); r = rng.uniform(0,1)**.5
            xx,yy=x+math.cos(a)*rx*r,y+math.sin(a)*ry*r
            rr=rng.uniform(1.1,3.1)
            blobs.append((xx,yy,rr,rr*rng.uniform(.55,.90)))
            tips.append((xx-.45,yy-.65,rr*.53,rr*.36))
    c.put(c.mask(lambda pen: [pen.ellipse(*q) for q in blobs])*clip,(72,99,46),.93)
    c.put(c.mask(lambda pen: [pen.ellipse(*q) for q in tips])*clip,(131,153,69),.86)


def meadow_oak(c, k):
    """An old open-grown oak, its root flare on the meadow terrace.

    Boughs curve upwards; there are no implied walkable boards. Keep the
    foliage inside the original 380 x 472 world-unit frame.
    """
    g = UPPER
    back = [(949,334,56,39),(963,290,62,47),(1015,263,64,43),
            (1075,249,64,40),(1135,266,59,47),(1190,308,58,46),
            (1170,357,68,42),(1044,327,61,43),(1094,315,66,47)]
    _oak_crown(c,back,'meadow_back')
    # Each branch runs from its attachment toward the leaves. Draw the
    # distant forks first, then the trunk and near forks.
    forks = [[(1064,474,16),(1024,431,15),(987,396,12),(947,369,8),(929,338,3)],
             [(1062,450,15),(1104,415,15),(1150,390,11),(1196,360,7),(1212,329,3)],
             [(1066,402,14),(1028,366,12),(997,328,9),(979,292,4)],
             [(1067,386,15),(1114,345,12),(1148,310,8),(1162,271,3)],
             [(1061,365,14),(1050,325,12),(1058,284,7),(1071,251,3)],
             [(1014,416,7),(985,377,5),(975,347,2)],
             [(1145,393,7),(1171,350,5),(1176,320,2)]]
    _oak_wood(c,forks,'meadow_forks')
    trunk = [(1068,g,43),(1066,638,31),(1057,584,25),(1061,530,24),
             (1074,480,25),(1066,430,23),(1063,384,20),(1047,339,12),(1035,299,4)]
    # A flared, uneven foot, with roots ending exactly at the ground.
    roots = [[(1060,621,22),(1032,646,17),(1007,661,9),(988,g,0.3)],
             [(1081,623,22),(1101,648,15),(1130,664,8),(1149,g,.3)],
             [(1067,636,19),(1079,657,12),(1091,g,.3)]]
    # Clip only the underground part of the root flare; no detached shadow.
    wood = _oak_wood(c,[trunk,*roots],'meadow_trunk',clip=(c.y < g))
    _oak_knot(c,1055,553,7.0,16.0,wood)
    _oak_knot(c,1080,473,5.0,11.0,wood)
    _oak_moss(c,[(1026,656,18,6),(1108,660,17,6),(1042,628,5,11)],'meadow_foot',wood)
    near = [[(1071,481,14),(1101,447,11),(1130,424,8),(1155,390,3)],
            [(1059,425,12),(1023,394,10),(1000,361,5),(996,331,2)]]
    _oak_wood(c,near,'meadow_near')
    front = [(928,332,42,31),(963,350,52,38),(1004,308,53,38),
             (1018,254,50,40),(1070,246,48,36),(1108,286,57,44),
             (1160,254,48,36),(1198,307,51,39),(1169,354,58,39),
             (1118,375,45,32),(1055,342,48,37)]
    _oak_crown(c,front,'meadow_front',front=True)


def gate_office_door(c, _k):
    g = UPPER
    c.put(c.mask(box(1491,g-95,1529,g-20)),(52,64,70))
    c.put(c.mask(box(1492,g-94,1494,g-20)),(173,186,184))
    c.put(c.mask(box(1494,g-92,1526,g-20)),(69,84,92))
    c.put(c.mask(box(1496,g-63,1524,g-23)),(79,94,100))
    c.put(c.mask(box(1496,g-63,1524,g-61)),(104,119,123))
    c.put(c.mask(box(1520,g-53,1523,g-43)),(166,180,175))
    c.put(c.mask(box(1498,g-86,1522,g-66)),(42,55,62))
    c.put(c.mask(box(1500,g-84,1520,g-68)),(111,146,151))
    c.put(c.mask(lambda p:p.line([(1501,g-71),(1515,g-83)],1.1)),(192,219,212),.75)
    c.put(c.mask(box(1528,g-57,1537,g-44)),(52,63,66))
    c.put(c.mask(box(1530,g-55,1535,g-51)),(103,224,173))
    _civic_fasteners(c,[(1495,g-79),(1495,g-31)],1.2)
    c.put(c.mask(box(1490,g-20,1530,g-15)),(92,104,104))
    c.put(c.mask(box(1490,g-20,1530,g-18)),(181,191,185))


def gate_office(c,k):
    g=UPPER; x0,x1,roof=1388,1552,g-192
    _street_stone(c,x0-4,g-20,x1+4,g,LIMESTONE_WARM,'office_foot',course=8,span=20)
    # Factory-made steel wall panels, corner posts and a bolted roof cap.
    wall=c.mask(box(x0,roof+6,x1,g-20))
    c.put(wall,(80,94,100))
    for i,a in enumerate(range(x0,x1,27)):
        b=min(x1,a+27)
        c.put(c.mask(box(a+1,roof+7,b-1,g-21)),(145+i%2*6,157+i%2*6,161+i%2*6))
        c.put(c.mask(box(a+1,roof+7,a+2.3,g-21)),(191,199,195))
        c.put(c.mask(box(b-2.1,roof+7,b-1,g-21)),(103,116,121))
    c.tone(wall*(c.noise(('office','paint'),15,22,2)-.5),.10)
    c.tone(wall*np.clip((c.y-roof)/192,0,1),-.14)
    for x in (x0+2,x1-2):
        _street_beam(c,(x,roof+6),(x,g-20),5,(87,101,107))
    _civic_fasteners(c,[(x,y) for x in (x0+2,x1-2) for y in range(roof+14,g-20,24)],1.1)
    k.eave_shade(x0,x1,roof+6,10)
    walk_edge(c,1380,1560,roof,(72,85,91))
    c.put(c.mask(box(1380,roof+2,1560,roof+5)),(104,120,123))
    _civic_fasteners(c,[(x,roof+3.5) for x in range(1390,1560,18)],.85)
    # A flat sign panel leaves space for the room's two lines of text.
    c.put(c.mask(box(1401,roof+10,1539,roof+47)),(65,80,87))
    c.put(c.mask(box(1403,roof+12,1537,roof+45)),(77,94,99))
    _civic_fasteners(c,[(x,y) for x in (1405,1535) for y in (roof+14,roof+43)],.8)
    # Service hatch: recessed interior, glass, sliding rails and counter.
    c.put(c.mask(box(1402,roof+53,1461,roof+100)),(52,65,69))
    k.window(1430,roof+60,46,36,frame=(66,77,81),bars=False,tag='post_win')
    c.put(c.mask(box(1408,roof+77,1452,roof+96)),(49,63,66))
    c.put(c.mask(box(1436,roof+81,1448,roof+96)),(82,94,89))
    c.put(c.mask(box(1438,roof+82,1446,roof+88)),(127,218,186))
    c.put(c.mask(box(1400,roof+100,1463,roof+105)),(87,100,103))
    c.put(c.mask(box(1400,roof+100,1463,roof+101.6)),(191,204,199))
    for x in (1405,1457):
        _street_beam(c,(x,roof+105),(x+3,roof+116),3,(80,92,96))
    # A hooded lamp lights the door.
    c.put(c.mask(box(1504,g-113,1516,g-105)),(62,75,79))
    c.put(c.mask(box(1506,g-110,1514,g-105)),(241,216,149))
    c.put(c.mask(box(1503,g-114,1517,g-111)),(104,118,119))
    # Junction box, conduit and status lamp.
    c.put(c.mask(box(1470,roof+62,1484,roof+78)),(61,75,80))
    c.put(c.mask(box(1472,roof+64,1482,roof+70)),(116,216,178))
    c.put(c.mask(lambda p:p.line([(1477,roof+78),(1477,g-30),(1548,g-30),(1548,roof+20),(1558,roof+30),(1558,g-20)],1.8)),(45,54,57))
    c.put(c.mask(lambda p:[p.rect(1556,y,1560,y+1.5) for y in range(roof+38,g-20,24)]),(150,159,156))
    band=c.mask(box(x0,g-26,x1,g-20))
    c.put(band,(216,175,53))
    c.put(band*c.mask(lambda p:[p.poly([(x,g-26),(x+6,g-26),(x+2,g-20),(x-4,g-20)]) for x in range(x0,x1,12)]),(49,52,49))


#: Every piece: its frame in its room, and how it is drawn.
PIECES: Dict[str, Piece] = {
    # intro_hobford
    "hill_village_cottage": Piece((240, 300, 560, 512), cottage),
    "hill_village_smithy": Piece((840, 270, 1180, 512), smithy),
    "hill_village_inn": Piece((1440, 300, 1820, 512), inn),
    "hill_village_well": Piece((1236, 370, 1328, 512), well),
    "hill_village_notice_board": Piece((1840, 280, 2340, 512), notice_board),
    # intro_millstream
    "hill_mill_door": facade_door(OAK, 32, 58, arch=True),
    "hill_mill_flour_sack": Piece((0, 0, 24, 26), lambda c, _: _mill_sack(c, 12, 25, 17, 22, "flour_sack")),
    "hill_village_mill": Piece((1500, 220, 2080, 512), mill),
    # intro_wake_room
    "hill_survey_station": Piece((960, 560, 1200, 672), survey_station),
    # intro_high_meadow
    "hill_meadow_oak": Piece((880, 200, 1260, 672), meadow_oak),
    # intro_gate_clearing
    "hill_gate_office_door": Piece((1488, UPPER - 97, 1540, UPPER - 15), gate_office_door),
    "hill_gate_office": Piece((1370, 460, 1570, 672), gate_office),
}


# ----------------------------------------------- the fell: open hillside
#
# Unlike the pieces above, these are drawn about their own origin and placed
# many times (`intro_fell`, `fell()`): `foot` is the ground under the
# piece's middle, in its frame. A `_slope` piece stands on the fell's
# drove road, which rises east at `FELL_GRADE`: its foot follows the line,
# so no corner floats over the road or sinks into it.

FELL_GRADE = 0.4
STONE_GREY = (150, 146, 136)
GORSE = (58, 84, 44)
GORSE_FLOWER = (238, 196, 52)
FLEECE = (226, 218, 198)
FACE = (36, 32, 30)


def _ground(width, foot, grade):
    """The ground under a piece `width` wide whose middle stands at `foot`,
    rising east at `grade`: y at each x."""
    return lambda x: foot - grade * (x - width / 2)


def _on_the_ground(c, ground):
    """1 above the ground line (with a little sunk in), 0 below it."""
    return (c.y <= ground(c.x) + 1.5).astype(np.float32)


# Use the same light direction for the rock faces, leaves and flowers.
FELL_STONE = (143, 145, 133)
FELL_STONE_EDGE = (69, 77, 70)
FELL_GRASS = (91, 120, 60)
GORSE_SHADE = (38, 62, 40)
GORSE_TIP = (120, 151, 70)


def _fell_poly(c, pts, colour, clip=None, alpha=1.0):
    mask = c.mask(lambda pen: pen.poly(pts))
    if clip is not None:
        mask *= clip
    c.put(mask, colour, alpha)
    return mask


def _fell_line(c, pts, width, colour, clip=None, alpha=1.0):
    mask = c.mask(lambda pen: pen.line(pts, width))
    if clip is not None:
        mask *= clip
    c.put(mask, colour, alpha)


def _grass_tuft(c, x, y, height, rng, clip):
    """Draw tapered blades from one root, not a row of vertical lines."""
    for n in range(5):
        dx = (n - 2) * height * 0.31 + rng.uniform(-0.9, 0.9)
        h = height * rng.uniform(0.55, 1.0)
        root = x + rng.uniform(-1.6, 1.6)
        pts = [(root - 0.65, y), (root + dx * 0.38 - 0.45, y - h * 0.56),
               (root + dx, y - h), (root + dx * 0.38 + 0.65, y - h * 0.45),
               (root + 0.6, y)]
        _fell_poly(c, pts, scale(FELL_GRASS, rng.uniform(0.73, 1.22)), clip)


def _lichen(c, x, y, radius, rng, clip):
    """Draw a small group of irregular lichen patches on the stone face."""
    patches = [(x, y, radius)]
    for _ in range(4):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.25, 0.85) * radius
        patches.append((x + math.cos(a) * radius, y + math.sin(a) * radius * 0.64, r))
    m = c.mask(lambda pen: [pen.ellipse(px, py, r, r * 0.62) for px, py, r in patches]) * clip
    c.put(m, (114, 126, 79), 0.85)
    hi = c.mask(lambda pen: [pen.ellipse(px - r * 0.2, py - r * 0.12, r * 0.63, r * 0.4)
                             for px, py, r in patches]) * clip
    c.put(hi, (177, 183, 119), 0.75)


def _fell_rock(c, x, rx, height, ground, grade, rng, clip, tag):
    """Draw a weathered rock with connected top, front and side faces."""
    base = ground(x)
    lean = rng.uniform(-0.23, 0.23)
    crown = rng.uniform(-0.22, 0.22)
    shoulder = rng.uniform(-0.12, 0.12)

    def pt(u, v):
        # The base follows the ground. The upper rock does not shear.
        xx = u + lean * max(0, v)
        vv = v * (1 + crown * u + shoulder * (1 - abs(u)))
        return (x + xx * rx, base - height * vv - grade * xx * rx * (1 - v) ** 2)

    a = pt(-0.98, -0.025)
    b = pt(-1.0, 0.29)
    d = pt(-0.72, 0.76)
    e = pt(-0.23, 0.98)
    f = pt(0.34, 0.92)
    g = pt(0.77, 0.66)
    h = pt(0.98, 0.27)
    i = pt(0.85, -0.025)
    j = pt(0.16, 0.66)
    k = pt(-0.62, 0.54)
    l = pt(0.35, 0.35)
    m = pt(0.32, 0.025)
    outline = [a, b, d, e, f, g, h, i]
    rock = _fell_poly(c, outline, FELL_STONE_EDGE, clip)
    col = scale(FELL_STONE, rng.uniform(0.92, 1.07))
    # Draw the faces from the top to the shaded side.
    _fell_poly(c, [d, e, f, g, j, k], scale(col, 1.21), rock)
    _fell_poly(c, [a, b, d, k, j, l, m], col, rock)
    _fell_poly(c, [j, g, h, i, m, l], scale(col, 0.73), rock)
    _fell_poly(c, [a, m, l, pt(-0.36, 0.20)], scale(col, 0.86), rock)
    _fell_line(c, [d, e, f], 0.85, mix(col, (239, 229, 199), 0.62), rock, 0.86)
    _fell_line(c, [k, j, g], 0.65, scale(col, 0.83), rock, 0.65)
    _fell_line(c, [j, l, m], 0.7, FELL_STONE_EDGE, rock, 0.7)
    # Larger rocks have fractures. Change their path with the rock shape.
    if rx >= 12:
        start = rng.uniform(-0.55, 0.25)
        drift = rng.uniform(-0.22, 0.22)
        crack = [pt(start + drift * t + rng.uniform(-0.10, 0.10), v)
                 for t, v in enumerate((0.90, 0.73, 0.57, 0.38, 0.22))]
        _fell_line(c, crack, 0.65, scale(col, 0.55), rock, 0.8)
        _fell_line(c, [(px - 0.55, py + 0.55) for px, py in crack], 0.45,
                   scale(col, 1.25), rock, 0.8)
        # Small seams interrupt the broad front face.
        for _ in range(3):
            u, v = rng.uniform(-0.72, 0.2), rng.uniform(0.16, 0.54)
            _fell_line(c, [pt(u, v), pt(u + rng.uniform(0.07, 0.2), v + 0.045)],
                       0.45, scale(col, 0.76), rock, 0.55)
    c.tone(rock * (c.noise((tag, "grain"), 24, 12, 2) - 0.5), 0.15)
    for _ in range(3 if rx >= 18 else 1):
        px, py = pt(rng.uniform(-0.68, 0.32), rng.uniform(0.40, 0.87))
        _lichen(c, px, py, rng.uniform(1.3, 2.3) * min(1, rx / 20), rng, rock)
    # A little moss follows the lower cracks, not the whole outline.
    moss = c.mask(lambda pen: [pen.ellipse(*pt(u, v), rx * 0.07, height * 0.045)
                               for u, v in ((-0.72, 0.11), (-0.59, 0.09), (-0.46, 0.12))]) * rock
    c.put(moss, (91, 115, 68), 0.8)


def rocks(c, width, foot, grade, tag):
    """Draw a group of rocks bedded in the turf."""
    ground = _ground(width, foot, grade)
    clip = _on_the_ground(c, ground)
    rng = c.rand(tag, "rock_group")
    # Draw the distant stones before the large foreground stone.
    for n, (x, rx, h) in enumerate(((87, 25, 29), (108, 12, 14), (36, 27, 36),
                                    (66, 13, 15), (14, 7, 7), (98, 8, 8))):
        _fell_rock(c, x, rx, h, ground, grade, rng, clip, (tag, n))
    for x, h in ((9, 7), (26, 5), (57, 9), (78, 6), (92, 8), (118, 6)):
        _grass_tuft(c, x, ground(x) + 0.5, h, rng, clip)


def _gorse_flower(c, x, y, size, angle, clip):
    """Draw the banner, wings and keel of a gorse flower."""
    ca, sa = math.cos(angle), math.sin(angle)

    def pt(u, v):
        return (x + size * (u * ca - v * sa), y + size * (u * sa + v * ca))

    _fell_poly(c, [pt(-0.85, 0.25), pt(-0.5, -0.75), pt(0.1, -0.96),
                   pt(0.78, -0.52), pt(0.86, 0.13), pt(0.2, 0.73), pt(-0.5, 0.68)],
               (161, 114, 29), clip)
    _fell_poly(c, [pt(-0.68, -0.12), pt(-0.37, -0.7), pt(0.16, -0.83),
                   pt(0.63, -0.49), pt(0.48, 0.12), pt(-0.18, 0.28)],
               (255, 219, 86), clip)
    _fell_poly(c, [pt(-0.65, 0.18), pt(-0.22, -0.02), pt(0.56, 0.12),
                   pt(0.31, 0.55), pt(-0.24, 0.62)], GORSE_FLOWER, clip)
    _fell_line(c, [pt(-0.35, -0.57), pt(0.10, -0.66)], 0.42,
               (255, 239, 154), clip)


def _gorse_spray(c, x, y, rx, ry, rng, clip, colour, flowering):
    """Draw one spiny spray with a dark interior and sunlit tips."""
    outline = []
    for n in range(32):
        a = math.tau * (n + rng.uniform(-0.20, 0.20)) / 32
        r = rng.uniform(0.84, 1.0) if n % 2 == 0 else rng.uniform(0.66, 0.90)
        outline.append((x + math.cos(a) * rx * r, y + math.sin(a) * ry * r))
    m = _fell_poly(c, outline, GORSE_SHADE, clip)
    # The broad leaves of the mass are small, pointed shoots.
    inner = [(x + (px - x) * 0.90 - 0.3, y + (py - y) * 0.89 - 0.45)
             for px, py in outline]
    _fell_poly(c, inner, colour, m)
    c.tone(m * np.clip((x - c.x) / max(rx, 1) * 0.5 + (y - c.y) / max(ry, 1), -1, 1), 0.23)
    # Each shoot starts inside the spray and extends towards its edge.
    for n in range(11):
        a = rng.uniform(-math.pi, math.pi)
        r = rng.uniform(0.28, 0.75)
        px, py = x + math.cos(a) * rx * r, y + math.sin(a) * ry * r
        length = rng.uniform(2.4, 5.2)
        dx, dy = math.cos(a), math.sin(a)
        tip = (px + dx * length, py + dy * length)
        side = (-dy * 0.9, dx * 0.9)
        shade = mix(colour, GORSE_TIP, rng.uniform(0.35, 0.9)) if dx + dy < 0.4 else scale(colour, 0.73)
        _fell_poly(c, [(px - side[0], py - side[1]), tip, (px + side[0], py + side[1])], shade, clip)
        _fell_line(c, [(px, py), (px + dx * length * 0.65, py + dy * length * 0.65)],
                   0.35, scale(shade, 0.78), clip)
    if flowering:
        # Concentrate blossoms in small groups near the outer shoots.
        for _ in range(flowering):
            a = rng.uniform(-math.pi * 0.96, 0.1)
            r = rng.uniform(0.36, 0.75)
            px, py = x + math.cos(a) * rx * r, y + math.sin(a) * ry * r
            _gorse_flower(c, px, py, rng.uniform(1.15, 1.85), rng.uniform(-0.8, 0.8), clip)


def gorse(c, width, foot, grade, tag):
    """Draw a flowering gorse bush with rooted, overlapping branches."""
    ground = _ground(width, foot, grade)
    clip = _on_the_ground(c, ground)
    rng = c.rand(tag, "gorse_sprays")
    # Each root supports a branch. Use ground height at the root, not a
    # continuous polygon cut along the entire slope.
    branches = ((22, -3, 26, 12, 10), (35, -2, 34, 14, 12),
                (50, 4, 36, 14, 11), (69, 4, 29, 13, 11),
                (77, 0, 17, 9, 8), (18, -2, 12, 10, 8),
                (34, -4, 17, 13, 11), (53, 2, 18, 14, 11),
                (72, -2, 12, 12, 8))
    # Draw the dense interior behind the separate flowering branches.
    for x, h, rx, ry in ((27, 15, 16, 12), (47, 18, 19, 14), (65, 14, 16, 11)):
        _gorse_spray(c, x, ground(x) - h, rx, ry, rng, clip, (49, 75, 40), 2)
    for n, (root, dx, h, rx, ry) in enumerate(branches):
        y = ground(root) + 0.7
        x, cy = root + dx, y - h
        bend = (root + dx * 0.32, y - h * 0.48)
        _fell_line(c, [(root, y), bend, (x, cy)], 2.1, (63, 69, 42), clip)
        _fell_line(c, [(root - 0.4, y - 0.8), (bend[0] - 0.4, bend[1]), (x, cy)],
                   0.7, (113, 112, 61), clip)
        for side in (-1, 1):
            tx = x + side * rx * 0.72
            ty = cy + ry * 0.63
            _fell_line(c, [bend, (tx, ty)], 1.0, GORSE_SHADE, clip)
        colour = mix(GORSE, (87, 120, 57), 0.15 + 0.55 * (n / (len(branches) - 1)))
        _gorse_spray(c, x - rx * 0.45, cy + ry * 0.52, rx * 0.62, ry * 0.68,
                     rng, clip, scale(colour, 0.86), 3)
        _gorse_spray(c, x + rx * 0.45, cy + ry * 0.38, rx * 0.64, ry * 0.72,
                     rng, clip, scale(colour, 0.94), 3)
        _gorse_spray(c, x, cy, rx * 0.78, ry, rng, clip, colour, 6 if n < 5 else 4)
    # Low shoots hide most of the woody stems. Keep gaps between the roots.
    for x, h, rx, ry in ((19, 7, 9, 5), (31, 9, 10, 6), (48, 8, 12, 6),
                          (62, 6, 9, 4), (76, 7, 10, 5)):
        _gorse_spray(c, x, ground(x) - h, rx, ry, rng, clip, (68, 99, 49), 2)
    for x, h in ((12, 5), (44, 6), (84, 5)):
        _grass_tuft(c, x, ground(x) + 0.4, h, rng, clip)


def _fell_piece(width, height, draw):
    """A piece `width` wide and `height` tall over its foot, with its draw."""
    return Piece((0, 0, width, height), lambda c, k: draw(c, width, height))


REPAIR_BENCH_FRAME = (0, 0, 86, 48)
REPAIR_BENCH_APPROACH = (24, 48)
RECEIVER_DIAL = (29, 26)
POND_ROD_FRAME = (0, 0, 184, 70)
POND_ROD_APPROACH = (18, 57)
POND_ROD_HANDLE = (30, 26)


def pond_rod(c, _k):
    _street_beam(c, (51, 28), (48, 56), 3, OAK, pegs=False)
    c.put(c.mask(lambda p: p.line([(47, 30), (51, 35), (55, 29)], 2.3)), OAK_LIGHT)
    c.put(c.mask(lambda p: p.line([(28, 27), (58, 32), (96, 31), (133, 27), (174, 31)], 2.8)), PAL["dark"])
    c.put(c.mask(lambda p: p.line([(28, 25), (58, 30), (96, 29), (133, 25), (174, 29)], 1.5)), OAK_LIGHT)
    c.put(c.mask(lambda p: p.line([(27, 28), (45, 31)], 4.4)), OAK)
    c.put(c.mask(lambda p: p.line([(174, 30), (175, 47), (174, 66)], 0.8)), (180, 192, 177))
    c.put(c.mask(lambda p: p.ellipse(174, 66, 3.2, 2.8)), (168, 86, 61))
    c.put(c.mask(lambda p: p.line([(172, 65), (176, 65)], 0.8)), (221, 194, 150))


def repair_bench(c, _k):
    _street_beam(c, (34, 30), (33, 47), 4, OAK, pegs=True)
    _street_beam(c, (77, 30), (78, 47), 4, OAK, pegs=True)
    _street_beam(c, (35, 42), (76, 42), 3.6, OAK_LIGHT)
    c.put(c.mask(box(27, 29, 82, 35)), OAK)
    c.put(c.mask(box(23, 28, 83, 30)), OAK_LIGHT)
    c.put(c.mask(box(25, 30, 82, 31)), scale(OAK_LIGHT, .73))
    _civic_fasteners(c, [(31, 33), (78, 33)], 1.0)

    c.put(c.mask(lambda p: p.poly([(27, 18), (32, 14), (53, 14), (57, 18), (57, 28), (27, 28)])), (56, 52, 45))
    c.put(c.mask(box(28, 18, 54, 27)), (128, 94, 63))
    c.put(c.mask(box(32, 16, 53, 19)), (181, 140, 82))
    c.put(c.mask(box(35, 20, 44, 24)), (52, 70, 63))
    c.put(c.mask(lambda p: p.line([(37, 22), (42, 22)], 0.8)), (201, 190, 127))
    c.put(c.mask(box(46, 20, 53, 26)), (58, 53, 46))
    c.put(c.mask(lambda p: [p.line([(47, y), (52, y)], 0.55) for y in (21.4, 23.0, 24.6)]), (146, 128, 95))
    x, y = RECEIVER_DIAL
    c.put(c.mask(lambda p: p.ellipse(x, y, 2.6)), (51, 43, 34))
    c.put(c.mask(lambda p: p.ellipse(x, y, 1.45)), (219, 175, 90))

    c.put(c.mask(box(61, 25, 75, 28)), (82, 89, 80))
    c.put(c.mask(lambda p: p.line([(64, 25), (71, 25)], 1.2)), (175, 183, 172))
    c.put(c.mask(lambda p: p.line([(59, 28), (59, 25), (61, 23)], 0.8)), (187, 111, 68))


PIECES.update({
    "hill_pond_rod": Piece(POND_ROD_FRAME, pond_rod, contacts=(
        ("approach", POND_ROD_APPROACH), ("work", POND_ROD_HANDLE),
    )),
    "hill_receiver_repair_bench": Piece(REPAIR_BENCH_FRAME, repair_bench, contacts=(
        ("approach", REPAIR_BENCH_APPROACH), ("work", RECEIVER_DIAL),
    )),
    # intro_fell: dressing for its terraces and its drove road
    "hill_fell_rocks": _fell_piece(128, 56, lambda c, w, h: rocks(c, w, h - 4, 0.0, "rocks")),
    "hill_fell_rocks_slope": _fell_piece(128, 56 + 26, lambda c, w, h: rocks(c, w, h - 4 - 26, FELL_GRADE, "rocks_slope")),
    "hill_fell_gorse": _fell_piece(96, 56, lambda c, w, h: gorse(c, w, h - 4, 0.0, "gorse")),
    "hill_fell_gorse_slope": _fell_piece(96, 56 + 20, lambda c, w, h: gorse(c, w, h - 4 - 20, FELL_GRADE, "gorse_slope")),
})


def dry_stone(c, width, height, tag, coping, at=(0.0, 0.0)):
    """Flat stones laid without mortar, filling the box of a solid block
    (`width` x `height` from its top left `at`, its top the walk line) so the
    block reads as stone, with upright coping stones along the top of a wall."""
    ox, oy = at
    rng = c.rand(tag, "stones")
    gaps = scale(STONE_GREY, 0.42)
    c.put(c.mask(box(ox, oy, ox + width, oy + height)), gaps)
    y = 0.0
    rows = []
    while y < height:
        rows.append((y, min(height, y + rng.uniform(6.5, 9.5))))
        y = rows[-1][1]
    for n, (y0, y1) in enumerate(rows):
        x = -rng.uniform(0, 6)
        while x < width:
            x1 = min(width + 1, x + rng.uniform(5, 18))
            j = lambda: rng.uniform(-1.4, 1.4)
            stone = [(x + 0.8 + j(), y0 + 0.9 + j() * 0.5), ((x + x1) / 2 + j(), y0 + 0.5), (x1 - 0.8 + j(), y0 + 0.9 + j() * 0.5),
                     (x1 - 0.4, (y0 + y1) / 2 + j()), (x1 - 0.9 + j(), y1 - 0.8), (x + 0.6 + j(), y1 - 0.7), (x + 0.2, (y0 + y1) / 2 + j())]
            stone = [(px + ox, py + oy) for px, py in stone]
            m = c.mask(lambda pen: pen.poly(stone), blur=0.45) * c.mask(box(ox, oy, ox + width, oy + height))
            shade = rng.uniform(0.82, 1.08)
            c.put(m, scale(STONE_GREY, shade))
            c.tone(m * np.clip((oy + y0 + 2 - c.y) / 3, 0, 1), 0.25)
            c.tone(m * np.clip((c.y - oy - y1 + 2) / 3, 0, 1), -0.25)
            x = x1 + rng.uniform(0.4, 1.2)
    if coping:
        x = 0.0
        while x < width:
            x1 = min(width, x + rng.uniform(3.5, 5.5))
            slab = [(x + ox, oy + 6), (x + 1.0 + ox, oy - 0.2), (x1 + ox, oy - 0.2), (x1 - 1.0 + ox, oy + 6)]
            m = c.mask(lambda pen: pen.poly(slab))
            c.put(m, scale(STONE_GREY, rng.uniform(0.85, 1.05)))
            c.tone(m * np.clip((ox + x + 1.5 - c.x) / 1.5, 0, 1), 0.3)
            x = x1 + 0.6
    c.tone(c.mask(box(ox, oy, ox + width, oy + height)) * (c.noise((tag, "weather"), 4, 3, 2) - 0.5), 0.2)
    moss = c.mask(lambda pen: [pen.ellipse(ox + rng.uniform(0, width), oy + rng.uniform(0, height), rng.uniform(1.0, 2.4), rng.uniform(0.6, 1.4))
                               for _ in range(int(width * height / 260))])
    c.put(moss, (110, 132, 72), 0.4)


def _fell_masonry(c, width, height, tag, coping, *, dressed=None):
    """Draw dry-stacked stones. Keep the solid block's full walk surface."""
    dressed = coping if dressed is None else dressed
    rng = c.rand(tag, "masonry")
    bounds = c.mask(box(0, 0, width, height))
    c.put(bounds, (62, 69, 62))
    # Draw large footings first. Use smaller stones near the top.
    y = float(height)
    cap = 7 if coping else 0
    course_weights = [rng.uniform(0.82, 1.18) for _ in range(4)]
    for n, weight in enumerate(course_weights):
        top = cap if n == len(course_weights) - 1 else y - (height - cap) * weight / sum(course_weights)
        x = -rng.uniform(2.0, 8.0)
        while x < width:
            w = rng.uniform(9, 19) if dressed else rng.uniform(10, 24)
            right = x + w
            h = y - top
            pts = [(x + 0.6, y - h * 0.22), (x + 0.5, top + h * 0.34),
                   (x + w * 0.22, top + rng.uniform(0.1, 0.8)),
                   (x + w * 0.75, top + rng.uniform(0.1, 0.9)),
                   (right - 0.6, top + h * 0.30), (right - 0.5, y - h * 0.23),
                   (x + w * 0.74, y - 0.55), (x + w * 0.20, y - 0.55)]
            if not dressed:
                # Small packing stones fill the gaps between larger stones.
                chip = [(x - 2.4, top + h * 0.72), (x - 0.9, top + h * 0.42),
                        (x + 2.6, top + h * 0.48), (x + 3.3, y - 0.2), (x - 1.9, y - 0.2)]
                _fell_poly(c, chip, scale(FELL_STONE, rng.uniform(0.70, 0.86)), bounds)
                # Round the loose stones and vary their upper faces.
                pts = [(px + rng.uniform(-0.65, 0.65), py + rng.uniform(-0.65, 0.65))
                       for px, py in pts]
                pts = [q for a, b in zip(pts, pts[1:] + pts[:1])
                       for q in ((a[0] * 0.82 + b[0] * 0.18, a[1] * 0.82 + b[1] * 0.18),
                                 (a[0] * 0.18 + b[0] * 0.82, a[1] * 0.18 + b[1] * 0.82))]
            col = scale(FELL_STONE, rng.uniform(0.79, 1.08))
            stone = _fell_poly(c, pts, col, bounds)
            if dressed:
                _fell_poly(c, [pts[1], pts[2], pts[3], pts[4], (right - w * 0.20, top + h * 0.40),
                               (x + w * 0.24, top + h * 0.36)], scale(col, 1.23), stone)
                _fell_poly(c, [pts[4], pts[5], pts[6], pts[7], pts[0],
                               (x + w * 0.30, y - h * 0.29), (right - w * 0.20, top + h * 0.40)],
                           scale(col, 0.76), stone)
                _fell_line(c, [pts[1], pts[2], pts[3]], 0.65, scale(col, 1.28), stone)
            else:
                # The cairn has rounded faces, not squared masonry.
                light = np.clip((x + w * 0.42 - c.x) / max(w * 0.55, 1) +
                                (top + h * 0.50 - c.y) / max(h * 0.55, 1), -1, 1)
                c.tone(stone * light, 0.29)
                _fell_poly(c, [(x + w * 0.17, top + h * 0.24), (x + w * 0.37, top + h * 0.08),
                               (x + w * 0.72, top + h * 0.15), (x + w * 0.83, top + h * 0.32),
                               (x + w * 0.39, top + h * 0.37)], scale(col, 1.20), stone, 0.78)
                _fell_line(c, [(x + w * 0.55, top + h * 0.49), (x + w * 0.76, top + h * 0.57),
                               (x + w * 0.81, top + h * 0.81)], 0.55, scale(col, 0.72), stone, 0.7)
            if rng.random() < 0.42:
                _lichen(c, x + w * 0.34, top + h * 0.44, rng.uniform(0.7, 1.3), rng, stone)
            x = right
        y = top
    if coping:
        # Upright cap stones lock the courses together.
        x = 0.0
        while x < width:
            w = rng.uniform(4.5, 7.0)
            pts = [(x + 0.25, 7.5), (x + 0.65, 0), (x + w - 0.2, 0), (x + w - 0.3, 6.9)]
            col = scale(FELL_STONE, rng.uniform(0.96, 1.15))
            stone = _fell_poly(c, pts, col, bounds)
            _fell_poly(c, [pts[0], pts[1], (x + w * 0.35, 0), (x + w * 0.30, 6.8)],
                       scale(col, 1.2), stone)
            _fell_line(c, [(x + w - 0.6, 1), (x + w - 0.65, 6.4)], 0.65,
                       scale(col, 0.65), stone)
            x += w
    c.tone(bounds * (c.noise((tag, "stone_grain"), 18, 18, 3) - 0.5), 0.16)
    c.tone(bounds * np.clip((c.y - height * 0.65) / (height * 0.35), 0, 1), -0.13)


def cairn(c, width, height):
    """Draw a summit cairn from larger, irregular stones."""
    _fell_masonry(c, width, height, "cairn", coping=False)


PIECES.update({
    # intro_fell: the sheepfold's wall and the cairn on the top, each over
    # the solid block it is (48 x 48 and 64 x 48)
    "hill_fell_fold_wall": Piece((0, 0, 48, 48), lambda c, k: _fell_masonry(c, 48, 48, "fold_wall", coping=True)),
    "hill_fell_cairn": Piece((0, 0, 64, 48), lambda c, k: cairn(c, 64, 48)),
})


# ------------------------------------------- the blocks of the land, drawn
#
# A solid block in an outdoor room is drawn in the room's terrain skin, so a
# well's curb, a stone in a stream or a root in the woods was a cube of earth
# with grass on it. Each piece below fills the box of one such block (its top
# the walk line, `width` x `height` from its top left), and the room places
# it over the block. Scenery draws in front of blocks, so the earth is hidden.

WET = (84, 92, 88)
ALGAE = (70, 96, 64)
BARK = (92, 70, 50)
TURF = (96, 128, 64)


def boulder(c, width, height, tag, water_line=None):
    """A rounded boulder filling its box; below `water_line` (y in the box)
    it is wet and green with weed."""
    rng = c.rand(tag, "boulder")
    # The corners are cut only a little: the block behind is square, and its
    # earth must not show past the stone.
    pts = [(0, height), (-0.5, height * 0.45), (0.5, 3.0), (3.0, 0.2), (width * 0.5, -0.3), (width - 3.0, 0.2), (width - 0.5, 3.0),
           (width + 0.5, height * 0.5), (width, height)]
    pts = [(x + rng.uniform(-1, 1), y + rng.uniform(-0.6, 0.6)) for x, y in pts]
    m = c.mask(lambda pen: pen.poly(pts), blur=0.5)
    c.put(m, STONE_GREY)
    c.tone(m * (c.noise((tag, "grain"), 5, 4, 3) - 0.5), 0.35)
    c.tone(m * np.clip((width * 0.4 - c.x) / width, -0.5, 0.5), 0.3)
    c.tone(m * np.clip((c.y - height * 0.3) / height, 0, 1), -0.2)
    cracks = c.mask(lambda pen: [pen.line([(x, rng.uniform(4, height * 0.4)), (x + rng.uniform(-6, 6), rng.uniform(height * 0.5, height))], 0.6)
                                 for x in (rng.uniform(width * 0.2, width * 0.8) for _ in range(2))])
    c.put(cracks * m, scale(STONE_GREY, 0.55), 0.7)
    if water_line is not None:
        wet = m * (c.y > water_line).astype(np.float32)
        c.put(wet, WET, 0.55)
        weed = c.mask(lambda pen: [pen.line([(x, height), (x + rng.uniform(-2, 2), height - rng.uniform(4, 12))], 0.7)
                                   for x in (rng.uniform(0, width) for _ in range(int(width / 4)))])
        c.put(weed * wet, ALGAE, 0.75)
    else:
        lichen = c.mask(lambda pen: [pen.ellipse(rng.uniform(2, width - 2), rng.uniform(2, height * 0.6), rng.uniform(0.8, 2.0), rng.uniform(0.5, 1.2))
                                     for _ in range(8)])
        c.put(lichen * m, (178, 176, 118), 0.5)


def _stream_weather(c, bounds, width, height, water_line, tag):
    """Wet stone, algae and small weed clusters below the water line."""
    rng=c.rand(tag,'water')
    wet=bounds*(c.y>=water_line)
    c.tint(wet,(74,99,94),.38)
    c.tone(wet*np.clip((c.y-water_line)/max(1,height-water_line),0,1),-.23)
    band=bounds*np.clip(1-np.abs(c.y-water_line-2)/3,0,1)
    c.tint(band,(90,112,68),.54)
    # Moss follows cracks and the water line. Keep all plants inside the block.
    for _ in range(max(5,int(width/7))):
        x=rng.uniform(2,width-2)
        y=rng.choice((rng.uniform(max(2,water_line+2),height-2),height-rng.uniform(2,7)))
        r=rng.uniform(1.6,3.5)
        patch=c.mask(lambda pen: pen.ellipse(x,y,r,r*.43))*wet
        c.put(patch,(64,89,56),.74)
        for j in range(rng.randint(2,4)):
            dx=rng.uniform(-r,r)
            tip=rng.uniform(2,8)
            _fell_line(c,[(x+dx,y),(x+dx*.8,y-tip*.5),(x+dx+rng.uniform(-1.5,1.5),y-tip)],rng.uniform(.55,1.0),rng.choice(((74,107,63),(104,126,73),(49,78,58))),wet,.85)


def stream_rock(c,width,height,tag):
    """A submerged fractured rock over the full solid block."""
    bounds=c.mask(box(0,0,width,height))
    c.put(bounds,(69,78,77))
    m=_fell_poly(c,[(0,3),(6,0),(width-7,0),(width,4),(width,height),(0,height)],(137,144,137),bounds)
    _fell_poly(c,[(0,3),(6,0),(width-7,0),(width-17,8),(width*.36,11),(0,8)],(174,180,166),m)
    _fell_poly(c,[(width*.36,11),(width-17,8),(width,4),(width,height),(width*.64,height),(width*.57,25)],(103,119,116),m)
    _fell_poly(c,[(0,8),(width*.36,11),(width*.57,25),(width*.40,height),(0,height)],(127,137,128),m)
    for q in ([(width*.36,11),(width*.31,19),(width*.42,25),(width*.40,34),(width*.49,height)],
              [(width-17,8),(width-22,18),(width-15,24),(width,27)]):
        _fell_line(c,q,1.1,(67,79,77),m)
        _fell_line(c,[(x-.8,y+.65) for x,y in q],.55,(177,184,169),m,.66)
    c.tone(m*(c.noise((tag,'stone'),18,14,3)-.5),.22)
    _stream_weather(c,bounds,width,height,0,tag)


def stepping_stone(c, width, height, tag):
    """A stone pier with a worn slab at the exact walk line."""
    bounds=_street_stone(c,0,0,width,height,(154,151,135),tag,course=14,span=26)
    _stream_weather(c,bounds,width,height,8,tag)
    # The slab fills the full collision width and has a cut face below its top.
    c.put(c.mask(box(0,0,width,8)),(107,112,103))
    c.put(c.mask(lambda pen: pen.poly([(0,0),(width,0),(width-2,2.6),(width*.58,3.3),(3,2.6)])),(189,187,168))
    c.put(c.mask(lambda pen: pen.poly([(0,3),(width*.58,3.3),(width-2,2.6),(width,7),(0,7)])),(147,148,131))
    _fell_line(c,[(width*.31,0),(width*.32,2.5),(width*.29,5)],.75,(95,103,93),bounds)
    _fell_line(c,[(width*.79,0),(width*.76,2.4),(width*.79,4.6)],.65,(101,108,96),bounds)


def standing_stone(c, width, height, tag):
    """A weathered, carved monolith over the full 48 x 48 solid block."""
    rng = c.rand(tag, 'carving')
    bounds = c.mask(box(0,0,width,height))
    c.put(bounds,(77,83,77))
    face = [(0,5),(5,0),(width-7,0),(width-3,6),(width-8,height-3),(0,height)]
    m = _fell_poly(c,face,(151,151,135),bounds)
    _fell_poly(c,[(0,5),(5,0),(width-7,0),(width-3,6),(width*.52,9),(7,9)],(191,188,164),bounds)
    _fell_poly(c,[(width-3,6),(width,9),(width,height),(width-8,height-3)],(100,108,100),bounds)
    _fell_poly(c,[(0,height-5),(width*.55,height-7),(width-8,height-3),(width,height),(0,height)],(111,117,100),bounds)
    c.tone(bounds*(c.noise((tag,'stone'),13,15,3)-.5),.19)
    for line in [[(6,0),(8,5),(5,12),(9,15)],[(width-6,8),(width-13,12),(width-11,19)],
                 [(3,height-12),(9,height-16),(12,height-13)],[(width-7,height-4),(width-11,height-10),(width-16,height-11)]]:
        _fell_line(c,line,.75,(82,90,82),bounds,.84)
        _fell_line(c,[(x-.6,y+.65) for x,y in line],.5,(189,189,162),bounds,.8)
    cx,cy=width*.45,height*.52
    spiral=[(cx+math.cos(t)*t*1.18,cy+math.sin(t)*t*1.18) for t in np.arange(.6,10.7,.12)]
    # Incised groove: the lower-right rim catches light, the upper wall is dark.
    _fell_line(c,[(x+.65,y+.7) for x,y in spiral],1.7,(203,199,170),m,.85)
    _fell_line(c,spiral,1.35,(82,88,79),m,.95)
    for x,y,r in ((5,10,2.3),(8,39,3.0),(width-7,29,2.5),(width-10,6,2.1),(22,43,1.8)):
        _lichen(c,x,y,r,rng,bounds)


def woods_root(c, width, height, tag):
    """An exposed root running along the path, its crest at the walk line.

    Cover the whole solid block with wood. Grain bends along the root, not
    across it; moss is clustered on the upper surface.
    """
    bounds = c.mask(box(0,0,width,height))
    c.put(bounds,OAK_BARK_DARK)
    spine=[(-9,30,24),(12,23,24),(33,22,25),(57,26,26),(width+10,35,26)]
    _oak_wood(c,[spine],tag)
    # Keep the top surface continuous across the collision block.
    top=[(0,0),(width,0),(width,6),(width*.79,9),(width*.53,7),(width*.25,5),(0,10)]
    _fell_poly(c,top,(119,100,65),bounds)
    _fell_line(c,[(0,0),(width,0)],1.1,(159,133,86),bounds)
    # The lower face is a second, partly buried root.
    _fell_poly(c,[(0,37),(19,32),(36,36),(56,34),(width,40),(width,height),(0,height)],(79,61,43),bounds)
    _fell_line(c,[(0,37),(19,32),(36,36),(56,34),(width,40)],1.0,OAK_BARK_DARK,bounds)
    _oak_knot(c,47,20,9,4.8,bounds)
    _oak_moss(c,[(11,3,12,4),(30,5,10,4),(64,4,16,5),(4,30,5,3)],tag,bounds)
    c.tone(bounds*np.clip((c.y-height*.65)/(height*.35),0,1),-.17)


def shepherds_hut(c, k):
    """The hearth is at the east end. The door leaf belongs to the passage."""
    _street_wall(c, 14, 210, 82, 196, LIMESTONE_WARM, "bothy")
    k.eave_shade(14, 210, 86, 15)
    k.window(141, 110, 38, 41, shutters=DOOR_GREEN, lit=.55,
             flowers=(180, 113, 156), tag="bothy_parlour")
    # Recess the opening behind the 44 by 80 door.
    c.put(c.mask(box(38, 115, 82, 196)), (44, 36, 29))
    for x in (34, 86):
        _street_beam(c, (x, 115), (x, 196), 8, pegs=True)
    _street_beam(c, (26, 111), (94, 111), 9, pegs=True)
    _street_chimney(c, 183, 78, 20, 72, "bothy_flue")
    _street_thatch(c, 14, 210, 82, 25, "bothy_thatch")
    # A casement under a small gable lights the sleeping loft.
    _street_stone(c, 73, 43, 121, 81, LIMESTONE, "bothy_loft", course=7, span=14)
    c.put(c.mask(lambda pen: pen.poly([(73, 44), (97, 22), (121, 44)])), OAK)
    for x in (67, 127):
        _street_beam(c, (97, 20), (x, 47), 6, pegs=True)
    k.window(97, 48, 22, 24, lit=.38, tag="bothy_loft")


def hen_house(c, width, height, tag):
    """The hens can reach the turf roof from the field."""
    _fell_masonry(c,width,height,tag,coping=False,dressed=True)
    bounds=c.mask(box(0,0,width,height))
    # Deep turf, soil and timber at the eave; the walk line remains y=0.
    c.put(c.mask(box(0,0,width,14)),(73,79,46))
    _fell_poly(c,[(0,0),(width,0),(width,5),(width-13,8),(width*.62,6),(width*.35,9),(0,7)],(102,132,63),bounds)
    _fell_poly(c,[(0,8),(22,10),(47,8),(76,11),(111,8),(143,10),(width,7),(width,14),(0,14)],(96,78,49),bounds)
    c.put(c.mask(box(0,13,width,16)),(71,53,37))
    _fell_line(c,[(0,13.3),(width,13.3)],.7,(147,113,71),bounds)
    rng=c.rand(tag,'roof')
    blades=[]
    for _ in range(78):
        x=rng.uniform(0,width); y=rng.uniform(1.0,6.8); h=rng.uniform(1.0,3.3)
        blades.append([(x,y),(x+rng.uniform(-1.8,1.8),max(0,y-h))])
    c.put(c.mask(lambda pen:[pen.line(q,.65) for q in blades])*bounds,(157,174,86),.78)
    _oak_moss(c,[(14,5,14,3),(59,5,16,3),(107,4,19,3),(159,5,16,3)],tag,bounds)
    c.tone(c.mask(box(0,16,width,23))*np.clip((23-c.y)/7,0,1),-.26)
    # A lintel and jamb stones frame a recessed plank door.
    door_x=27
    for x in (door_x-14,door_x+10):
        for y in (23,35,47,58):
            _fell_poly(c,[(x,y),(x+5,y-1),(x+6,y+9),(x,y+10)],(174,172,151),bounds)
    c.put(c.mask(box(door_x-14,19,door_x+16,25)),(185,182,160))
    c.put(c.mask(box(door_x-13,24,door_x+15,26)),(77,78,67))
    c.put(c.mask(box(door_x-9,26,door_x+10,height)),(49,40,32))
    # Deep-set small window with stone sill and wooden crossbars.
    wx=width-47
    c.put(c.mask(box(wx-13,24,wx+13,43)),(168,168,148))
    c.put(c.mask(box(wx-10,27,wx+10,40)),(40,46,42))
    c.put(c.mask(box(wx-8,28,wx+8,39)),(84,111,111))
    c.put(c.mask(box(wx-8,28,wx+8,31)),(133,158,153))
    c.put(c.mask(box(wx-1,28,wx+1,40)),OAK)
    c.put(c.mask(box(wx-9,33,wx+9,35)),OAK)
    c.put(c.mask(box(wx-14,41,wx+14,44)),(191,187,163))
    c.put(c.mask(box(wx-13,44,wx+13,45.5)),(81,85,75))
    # Small weathered moss patches on the masonry, not a green stripe.
    _oak_moss(c,[(7,60,7,3),(68,61,12,3),(151,60,9,4)],(tag,'foot'),bounds)


def _block_piece(width, height, draw, tag):
    return Piece((0, 0, width, height), lambda c, k: draw(c, width, height, tag))


PIECES.update({
    # intro_millstream: the stepping stones and the rock in the stream
    "hill_stepping_stone": _block_piece(80, 96, stepping_stone, "stepping_stone"),
    "hill_stepping_stone_narrow": _block_piece(64, 96, stepping_stone, "stepping_stone_narrow"),
    "hill_stream_rock": _block_piece(64, 48, stream_rock, "stream_rock"),
    # intro_woods: the roots across the path
    "hill_woods_root": _block_piece(80, 48, woods_root, "woods_root"),
    # intro_gate_clearing: the standing stones
    "hill_standing_stone": _block_piece(48, 48, standing_stone, "standing_stone"),
    # intro_high_meadow: the wall on the hilltop, the shepherd's hut
    "hill_meadow_wall": _block_piece(32, 48, lambda c, w, h, t: _fell_masonry(c, w, h, t, coping=True), "meadow_wall"),
    "hill_meadow_hut": Piece((0, 0, 224, 196), shepherds_hut),
    "hill_hen_house": _block_piece(176, 64, hen_house, "meadow_hut"),
})


CRATE = (152, 114, 72)
STENCIL = (44, 38, 34)
BURLAP = (178, 152, 106)


def _freight_box(c,x0,y0,x1,y1,tag):
    """A planked freight case with iron corners and a recessed face."""
    w=x1-x0; h=y1-y0
    _civic_planks(c,x0,y0,x1,y1,CRATE,tag,pitch=10)
    c.put(c.mask(box(x0,y0,x1,y0+3)),scale(CRATE,1.29))
    c.put(c.mask(box(x0,y1-3,x1,y1)),scale(CRATE,.60))
    _street_beam(c,(x0+4,y1-4),(x1-4,y0+4),3.4,scale(CRATE,.81),pegs=True)
    for x in (x0+2.5,x1-2.5):
        _street_beam(c,(x,y0+2.5),(x,y1-2.5),5,scale(CRATE,.86))
    for y in (y0+2.5,y1-2.5):
        _street_beam(c,(x0+2.5,y),(x1-2.5,y),5,scale(CRATE,.96))
    # Corner straps wrap over the face and the lid.
    c.put(c.mask(lambda p:[p.rect(x,y,x+6,y+6) for x in (x0,x1-6) for y in (y0,y1-6)]),(76,82,79))
    c.put(c.mask(lambda p:[p.rect(x,y,x+6,y+.8) for x in (x0,x1-6) for y in (y0,y1-6)]),(157,164,155))
    _civic_fasteners(c,[(x,y) for x in (x0+3,x1-3) for y in (y0+3,y1-3)],.85)
    # A thin shadow on the right-hand edge gives the case thickness.
    c.put(c.mask(box(x1-1.3,y0,x1,y1)),scale(CRATE,.47),.72)


def freight_crates(c,width,height,tag):
    # Both lids cover the full solid-block walk line.
    for i,(a,b) in enumerate(((0,width/2),(width/2,width))):
        _freight_box(c,a,0,b,height,(tag,i))
        cx=(a+b)/2; cy=height*.48
        # A shipping stencil, with a separate small consignment label.
        arrow=[(cx,cy-9),(cx-5,cy-3),(cx-1.8,cy-3),(cx-1.8,cy+7),(cx+1.8,cy+7),(cx+1.8,cy-3),(cx+5,cy-3)]
        c.put(c.mask(lambda p:p.poly(arrow)),STENCIL,.83)
        c.put(c.mask(box(a+7,height-15,a+17,height-8)),(211,198,158))
        c.put(c.mask(lambda p:[p.line([(a+8,y),(a+15,y)],.5) for y in (height-13,height-11)]),STENCIL,.75)
    c.put(c.mask(box(width/2-.45,2,width/2+.45,height)),scale(CRATE,.48))


GOBLIN_DAUB = (150, 46, 34)
ROPE = (164, 134, 86)


def goblins_crate(c,width,height,tag):
    lid=7.0
    _freight_box(c,.5,lid,width-.5,height,tag)
    # Crooked lid with a beveled top and bent nails.
    c.put(c.mask(lambda p:p.poly([(0,lid+1),(width,lid-2.5),(width,lid+2),(0,lid+5)])),scale(CRATE,.71))
    c.put(c.mask(lambda p:p.poly([(0,lid+1),(width,lid-2.5),(width,lid-1),(0,lid+2.6)])),scale(CRATE,1.29))
    _civic_fasteners(c,[(6,lid+2.8),(width-6,lid-.3)],1.0)
    cx,cy=width/2,lid+(height-lid)*.53
    c.put(c.mask(box(cx-11,cy-14,cx+11,cy+13)),scale(CRATE,.97),.55)
    c.put(c.mask(lambda p:p.poly([(cx,cy-11),(cx-6,cy-3),(cx-2,cy-3),(cx-2,cy+8),(cx+2,cy+8),(cx+2,cy-3),(cx+6,cy-3)])),STENCIL,.42)
    # The raiders painted their grin over the shipping stencil.
    c.put(c.mask(lambda p:p.poly([(cx-14,cy-2),(cx-8,cy+7),(cx+7,cy+7),(cx+14,cy-2),(cx+8,cy+1),(cx-8,cy+1)])),GOBLIN_DAUB)
    c.put(c.mask(lambda p:[p.line([(x,cy+1),(x+1,cy+6)],1.3) for x in np.arange(cx-8,cx+9,4)]),scale(CRATE,1.2))
    c.put(c.mask(lambda p:[p.line([(cx+d-3,cy-10),(cx+d+2,cy-7)],2.8) for d in (-7,7)]),GOBLIN_DAUB)
    for x in (13,width-13):
        c.put(c.mask(box(x-2,lid-1,x+2,height)),scale(ROPE,.58))
        c.put(c.mask(box(x-1.3,lid-1,x+1.4,height)),ROPE)
        c.put(c.mask(lambda p:[p.line([(x-1.4,y),(x+1.4,y+1.5)],.75) for y in np.arange(lid,height-1,2.7)]),scale(ROPE,1.27))
    x=width-13;y=lid+13
    c.put(c.mask(lambda p:(p.ellipse(x-2,y,4,2.7),p.ellipse(x+2,y+1,4,2.7))),scale(ROPE,.68))
    c.put(c.mask(lambda p:(p.line([(x-4,y),(x+3,y+3),(x+6,y+8)],1.8),p.line([(x+4,y-1),(x-2,y+2),(x-5,y+7)],1.8))),ROPE)


def _posted_board(c,width,height,tag,board,colour,*,iron=False):
    for x in (17 if iron else 25,width-17 if iron else width-25):
        _street_beam(c,(x,board-4),(x,height),6.5,OAK_LIGHT,pegs=True)
        c.put(c.mask(box(x-4,height-6,x+4,height)),scale(OAK,.70))
    c.put(c.mask(box(0,0,width,board+2)),(58,66,61) if iron else scale(OAK,.57))
    _civic_planks(c,2,2,width-2,board,colour,tag,pitch=18)
    trim=(128,143,130) if iron else OAK_LIGHT
    c.put(c.mask(box(0,0,width,1.4)),trim)
    c.put(c.mask(box(0,board+.8,width,board+2)),scale(trim,.58))
    _civic_fasteners(c,[(x,y) for x in (5,width-5) for y in (5,board-4)],1.1)


def notice_on_posts(c,width,height,tag):
    _posted_board(c,width,height,tag,52,(43,68,54),iron=True)


def fingerpost(c,width,height,tag):
    x=19.5
    _street_beam(c,(x,6),(x,height),7,OAK_LIGHT)
    c.put(c.mask(lambda p:p.poly([(x-4.5,6),(x,1),(x+4.5,6)])),scale(OAK_LIGHT,1.13))
    arm=c.mask(lambda p:p.poly([(10,10.5),(width-13,10.5),(width-1.5,23),(width-13,35.5),(10,35.5)]))
    c.put(arm,scale(OAK,.56))
    face=c.mask(lambda p:p.poly([(12,12),(width-14,12),(width-3.5,23),(width-14,34),(12,34)]))
    c.put(face,(75,58,41))
    c.tone(face*(c.noise((tag,'grain'),18,3,2)-.5),.14)
    c.put(c.mask(lambda p:p.line([(12,12.4),(width-14,12.4),(width-3.5,23)],.9))*face,scale(OAK_LIGHT,1.15))
    _civic_fasteners(c,[(x,16),(x,30)],1.25)


def fallen_trunk(c, width, height, tag):
    """A wind-thrown oak spanning the path. The log's top is the ledge.

    Leave the underpass open, with a torn root plate and stump supporting
    the two ends. The horizontal bark follows the long axis of the log.
    """
    rng=c.rand(tag,'trunk')
    # Root plate, rough earth with branching roots rather than radial spokes.
    plate_pts=[(3,17),(9,8),(27,8),(40,19),(43,36),(36,51),(25,height),(9,height-3),(2,45)]
    plate=c.mask(lambda pen:pen.poly(plate_pts))
    c.put(plate,(79,65,46))
    c.tone(plate*(c.noise((tag,'soil'),8,9,3)-.5),.38)
    roots=[[(20,15,6),(16,30,5),(7,40,3),(4,53,.7)],
           [(24,16,6),(31,31,4),(28,47,3),(35,59,.7)],
           [(19,24,4),(22,40,3),(17,55,1),(13,62,.4)],
           [(30,25,4),(37,33,2),(41,46,.5)]]
    _oak_wood(c,roots,(tag,'roots'))
    sx=width-27
    stump=[(sx-19,height),(sx-16,35),(sx-13,19),(sx-7,13),(sx-2,23),(sx+4,12),(sx+12,21),(sx+16,38),(sx+20,height)]
    sm=c.mask(lambda pen:pen.poly(stump));c.put(sm,OAK_BARK_MID)
    c.put(c.mask(lambda pen:pen.poly([(sx-19,height),(sx-16,35),(sx-13,19),(sx-7,13),(sx-3,36),(sx-8,height)]))*sm,OAK_BARK_LIT,.76)
    c.put(c.mask(lambda pen:[pen.line([(x,height),(x+2,39),(x-1,21)],1.1) for x in np.arange(sx-13,sx+15,4)])*sm,OAK_BARK_DARK,.72)
    # The top must be straight at y=0, but the underside is tapered and
    # irregular. The trunk itself spans the entire one-way platform.
    outline=[(0,0),(width,0),(width,19),(width-9,23),(width-52,24),(width-92,22),(width-142,25),(45,23),(0,27)]
    log=c.mask(lambda pen:pen.poly(outline));c.put(log,OAK_BARK_DARK)
    c.put(c.mask(lambda pen:pen.poly([(0,1),(width,1),(width,18),(width-10,21),(width-53,22),(width-92,20),(width-142,23),(45,21),(0,25)]))*log,OAK_BARK_MID)
    c.put(c.mask(lambda pen:pen.poly([(0,1),(width,1),(width,6),(width-43,8),(width-85,6),(width-140,9),(40,7),(0,10)]))*log,OAK_BARK_LIT,.82)
    grooves=[]
    for i in range(7):
        y=4+i*3
        grooves.append([(x,y+rng.uniform(-1.7,1.7)) for x in np.linspace(-2,width+2,16)])
    c.put(c.mask(lambda pen:[pen.line(q,.85) for q in grooves])*log,OAK_BARK_DARK,.8)
    c.put(c.mask(lambda pen:[pen.line([(x,y-.85) for x,y in q],.55) for q in grooves])*log,(164,124,81),.66)
    _oak_knot(c,78,13,12,4.6,log);_oak_knot(c,165,16,9,3.4,log)
    # Splintered end grain, seen obliquely at the eastern end.
    end=c.mask(lambda pen:pen.poly([(width-7,0),(width,0),(width,19),(width-6,22),(width-9,14),(width-5,8)]))*log
    c.put(end,(185,151,100))
    c.put(c.mask(lambda pen:[pen.line([(width-1+math.cos(a)*r*.36,10+math.sin(a)*r) for a in np.linspace(0,math.tau,36)],.6) for r in (9,6,3)])*end,(132,97,62),.75)
    c.put(c.mask(lambda pen:pen.line([(width-4,2),(width-2,8),(width-5,14)],.8))*end,(91,68,44))
    _oak_moss(c,[(22,2,18,3),(88,2,22,3),(145,2,13,3),(195,2,17,3)],tag,log)


def stake_board(c,width,height,tag):
    _posted_board(c,width,height,tag,64,(74,57,42))


SLATE = (40, 46, 44)
CHALK = (214, 216, 206)


def trade_sign(c, width, height, tag):
    """A painted signboard in an oak frame. Two iron straps hold it. The room
    writes the words over its dark field."""
    _street_beam(c, (0, 3.2), (width, 3.2), 6.4, OAK_LIGHT)
    c.put(c.mask(box(2, 5, width - 2, height)), scale(OAK, .62))
    field = c.mask(box(5, 8, width - 5, height - 3))
    c.put(field, (35, 60, 58))
    c.tone(field * (c.noise((tag, "paint"), 26, 4, 3) - .5), .16)
    gold = (196, 156, 84)
    c.put(c.mask(lambda p: [p.line([(7.5, 10.5), (width - 7.5, 10.5)], .9), p.line([(7.5, height - 5.5), (width - 7.5, height - 5.5)], .9),
                            p.line([(7.5, 10.5), (7.5, height - 5.5)], .9), p.line([(width - 7.5, 10.5), (width - 7.5, height - 5.5)], .9)]), gold)
    for x in (13, width - 13):
        c.put(c.mask(box(x - 2, 0, x + 2, 12)), IRON)
        c.put(c.mask(lambda p: [p.ellipse(x, 3, .9), p.ellipse(x, 9, .9)]), (150, 154, 150))


def chalk_slate(c, width, height, tag):
    """A slate in an oak frame, nailed to the workshop's wall, for a line of
    chalk (the room writes it over it): the old wiping shows as a haze."""
    face = c.mask(box(3, 3, width - 3, height - 3))
    c.put(c.mask(box(0, 0, width, height)), OAK)
    c.put(c.mask(box(0, 0, width, 1.2)), OAK_LIGHT, 0.7)
    c.put(face, SLATE)
    c.put(face * c.noise((tag, "wiped"), 18, 3, 3), CHALK, 0.12)
    for x in (1.5, width - 1.5):
        for y in (1.5, height - 1.5):
            c.put(c.mask(lambda pen: pen.ellipse(x, y, 0.9)), IRON)


PIECES.update({
    **WORKSHOP_PIECES,
    **ADIT_PIECES,
    # The workshop's slates (intro_wake_room), one per width of words.
    **{f"workshop_slate_{w}": _block_piece(w, 32, chalk_slate, f"slate_{w}") for w in (96, 120, 180, 260, 300)},
})


PIECES.update({
    # intro_hobford: the boards for the smithy's goods and the inn's name
    "hill_smithy_sign": _block_piece(164, 52, trade_sign, "smithy_sign"),
    "hill_inn_sign": _block_piece(168, 32, trade_sign, "inn_sign"),
})


PIECES.update({
    # The surveyors' boards (the lane's line and station, the woods' camp)
    "hill_stake_board": _block_piece(200, 100, stake_board, "stake_board"),
})


PIECES.update({
    # intro_woods: the tree down across the path
    "hill_woods_fallen_trunk": _block_piece(240, 64, fallen_trunk, "woods_fallen_trunk"),
})


PIECES.update({
    # intro_freight_yard: the freight crates (solid blocks), the loading
    # stages (one-way decks), the platform's notice, the drove road's post
    "hill_freight_crates": _block_piece(96, 48, freight_crates, "freight_crates"),
    "hill_goblins_crate": _block_piece(76, 58, goblins_crate, "goblins_crate"),
    "hill_siding_notice": _block_piece(240, 112, notice_on_posts, "siding_notice"),
    "hill_fingerpost": _block_piece(150, 120, fingerpost, "fingerpost"),
})


def goldsmith_display(c, width, height, tag):
    """An enamel pendant on velvet and an open case with three rings."""
    gilt, pale = (215, 151, 62), (255, 225, 136)
    c.put(c.mask(box(4, 42, 42, 48)), (69, 44, 35))
    c.put(c.mask(box(4, 42, 42, 44)), gilt)
    bust = c.mask(lambda p: p.poly([(13, 2), (32, 2), (34, 11), (44, 16), (34, 42),
                                    (11, 42), (1, 16), (11, 11)]))
    c.put(bust, (40, 33, 57))
    c.tone(bust * np.clip((25 - c.x) / 18, -1, 1), .44)
    c.put(c.mask(lambda p: p.line([(12, 9), (16, 22), (23, 27), (30, 22), (34, 9)], 1.6)), pale)
    for x, y in ((14, 16), (17, 22), (29, 22), (32, 16)):
        c.put(c.mask(lambda p: p.ellipse(x, y, 1.9)), gilt)
    c.put(c.mask(lambda p: p.poly([(23, 24), (29, 31), (23, 38), (17, 31)])), pale)
    c.put(c.mask(lambda p: p.poly([(23, 26), (27, 31), (23, 36), (19, 31)])), (31, 190, 170))
    c.put(c.mask(lambda p: p.poly([(23, 27), (23, 31), (19, 31)])), (210, 255, 249))
    c.put(c.mask(box(45, 23, 77, 48)), (60, 33, 38))
    c.put(c.mask(box(47, 25, 75, 39)), (100, 44, 65))
    c.put(c.mask(box(45, 40, 77, 42)), gilt)
    c.put(c.mask(box(58, 40, 64, 45)), pale)
    for x, stone in ((52, (235, 84, 79)), (61, (62, 211, 192)), (70, (186, 168, 255))):
        c.put(c.mask(lambda p: p.ellipse(x, 35, 3.8)), gilt)
        c.put(c.mask(lambda p: p.ellipse(x, 35, 2.2)), (41, 23, 43))
        c.put(c.mask(lambda p: p.ellipse(x, 30, 2.4)), stone)


def draughts_board(c, width, height, tag):
    """Pegged tabletop board with two colors of turned pieces."""
    c.put(c.mask(box(0, 14, 74, 22)), (68, 39, 27))
    for i in range(8):
        for j in range(3):
            c.put(c.mask(box(2 + 8.75 * i, 12 + 2 * j, 2 + 8.75 * (i + 1), 14 + 2 * j)),
                  (194, 147, 102) if (i + j) % 2 else (106, 58, 34))
    for x, y in ((6, 11), (16, 14), (27, 10), (37, 14), (54, 12), (68, 15)):
        colour = (202, 65, 48) if x < 34 else (223, 209, 171)
        c.put(c.mask(box(x - 4, y - 3, x + 4, y + 2)), scale(colour, .72))
        c.put(c.mask(lambda p: p.ellipse(x, y - 3, 4, 2.5)), colour)
        c.put(c.mask(lambda p: p.ellipse(x, y - 7, 2.8)), colour)


def gate_pedestal(c, width, height, tag):
    """Place a 28 by 40 switch on the panel at (22, 30)."""
    edge, iron, steel = (31, 43, 48), (67, 89, 95), (139, 158, 160)
    brass = (220, 162, 74)

    def plate(x, y, w, h, colour):
        c.put(c.mask(box(x, y, x + w, y + h)), colour)

    plate(10, 38, 24, 43, edge)
    plate(12, 38, 19, 43, iron)
    plate(12, 38, 3, 43, steel)
    plate(26, 38, 4, 43, (46, 62, 68))
    plate(3, 77, 38, 7, edge)
    plate(5, 78, 34, 3, steel)
    plate(10, 60, 24, 12, edge)
    for x in (11, 19, 27):
        c.put(c.mask(lambda pen: pen.poly([(x, 61), (x + 5, 61), (x + 1, 71), (x - 3, 71)])), brass)
    plate(1, 3, 42, 54, edge)
    plate(3, 5, 38, 50, steel)
    plate(4, 6, 35, 48, iron)
    plate(6, 8, 32, 44, edge)
    plate(7, 9, 30, 42, (125, 108, 83))
    plate(0, 0, 44, 6, edge)
    plate(1, 1, 42, 2, (193, 209, 212))
    for x in (4, 40):
        for y in (9, 52):
            c.put(c.mask(lambda pen: pen.ellipse(x, y, 1.2)), brass)


def gate_barrier(c, width, height, tag):
    """The barrier across the road by the gate office: a tall leaf of the
    same prefabricated steel, too high to climb, mesh between square posts,
    a red and white bar across it and a hazard band at its foot. It is the
    look of the clearing's `LockWall` and fills its box; the lever slides it
    away."""
    steel = (150, 160, 168)
    c.put(c.mask(lambda pen: [pen.line([(x, 0), (x + height * 0.5, height)], 0.5) for x in np.arange(-height, width, 4)]
                 + [pen.line([(x, 0), (x - height * 0.5, height)], 0.5) for x in np.arange(0, width + height, 4)]), (90, 98, 104), 0.9)
    for x0 in (0, width - 4):
        post = c.mask(box(x0, 0, x0 + 4, height))
        c.put(post, steel)
        c.tone(post * np.clip((x0 + 2 - c.x) / 2, -1, 1), 0.2)
    for y in (2, height * 0.5, height - 14):
        c.put(c.mask(box(0, y, width, y + 3)), scale(steel, 0.85))
    bar_y = height - 64
    bar = c.mask(box(-0.5, bar_y, width + 0.5, bar_y + 7))
    c.put(bar, (236, 236, 230))
    c.put(bar * c.mask(lambda pen: [pen.poly([(x, bar_y), (x + 4, bar_y), (x + 1, bar_y + 7), (x - 3, bar_y + 7)]) for x in np.arange(-4, width + 4, 8)]), (196, 40, 36))
    band = c.mask(box(0, height - 10, width, height))
    c.put(band, (220, 180, 40))
    c.put(band * c.mask(lambda pen: [pen.poly([(x, height - 10), (x + 4, height - 10), (x + 1, height), (x - 3, height)]) for x in np.arange(-4, width + 4, 8)]), (30, 30, 30))
    c.put(c.mask(lambda pen: pen.ellipse(width / 2, 5, 3)), (230, 70, 50))
    c.put(c.mask(lambda pen: pen.ellipse(width / 2 - 0.8, 4.2, 1.2)), (255, 200, 180))


def hollow_oak(c, k):
    """Ancient split oak. Its three shelves are wood, not separate boards.

    The walk lines are the room's HOLLOW entries: x=1700..1796 at 448,
    x=1600..1696 at 384, x=1700..1796 at 320. The salt-run entrance is
    x=1640..1688 at the foot. Keep these coordinates and the frame fixed.
    """
    g=G
    back=[(1518,150,65,44),(1542,101,75,54),(1601,78,70,50),
          (1682,77,80,48),(1760,78,70,49),(1840,97,76,54),
          (1911,144,52,46),(1877,202,71,47),(1788,174,75,55),
          (1650,166,83,58),(1555,211,70,48)]
    _oak_crown(c,back,'hollow_back')
    forks=[[(1602,274,34),(1575,223,29),(1542,181,22),(1514,148,10),(1505,113,3)],
           [(1618,222,28),(1634,167,20),(1621,121,12),(1597,82,4)],
           [(1791,261,35),(1817,215,29),(1850,170,20),(1895,140,8),(1910,110,3)],
           [(1776,221,28),(1754,168,21),(1764,121,11),(1790,80,3)],
           [(1706,277,28),(1712,210,25),(1692,158,18),(1699,111,9),(1706,76,3)]]
    _oak_wood(c,forks,'hollow_forks')
    # Broad living trunk with a split center. The edge ridges twist as the
    # wood flares into its roots. The cavity is cut into this material.
    outer=[(1490,g),(1526,491),(1548,462),(1556,405),(1565,346),
           (1573,289),(1563,245),(1554,210),(1572,177),(1600,154),
           (1633,177),(1661,215),(1690,229),(1722,217),(1755,175),
           (1785,154),(1815,171),(1838,204),(1827,254),(1836,302),
           (1841,361),(1847,423),(1863,471),(1886,493),(1920,g)]
    trunk=c.mask(lambda pen:pen.poly(outer));c.put(trunk,OAK_BARK_DARK)
    c.put(c.mask(lambda pen:pen.poly([(x+(2 if x<1700 else -2),y) for x,y in outer]))*trunk,OAK_BARK_MID)
    # The flanks have broad convex ribs, bark fissures and root flare.
    left=[[(1533,g,39),(1574,467,34),(1590,407,32),(1596,347,31),(1599,287,31),(1587,228,26),(1598,183,12)],
          [(1591,g,26),(1603,466,22),(1614,407,18),(1610,352,15),(1615,300,13),(1631,256,8)]]
    right=[[(1880,g,40),(1843,469,34),(1822,412,31),(1815,353,31),(1812,294,30),(1817,233,27),(1794,180,14)],
           [(1818,g,27),(1805,469,23),(1798,414,18),(1802,359,16),(1792,310,13),(1776,267,8)]]
    upper=[[(1652,344,26),(1641,291,22),(1629,245,19),(1609,197,15)],
           [(1749,344,27),(1758,290,22),(1771,245,19),(1790,196,15)]]
    _oak_wood(c,upper,'hollow_split_wood',clip=trunk)
    wood=_oak_wood(c,left+right,'hollow_flanks',clip=(c.y < g+2))
    _oak_knot(c,1578,388,10,23,wood);_oak_knot(c,1831,428,8,18,wood)
    # Irregular split with a tapering, jagged top. Nested contours reveal
    # the warm exposed wood and the recessed, dark interior.
    rim=[(1588,g+3),(1589,465),(1592,414),(1594,362),(1602,315),
         (1615,277),(1639,246),(1664,231),(1686,240),(1701,220),
         (1720,249),(1746,244),(1771,265),(1791,302),(1804,351),
         (1810,405),(1815,462),(1817,g+3)]
    rm=c.mask(lambda pen:pen.poly(rim));c.put(rm,(143,104,67))
    hollow=[(1600,g+4),(1600,464),(1604,413),(1607,362),(1615,316),
            (1627,285),(1646,260),(1665,249),(1688,258),(1701,240),
            (1721,267),(1743,260),(1761,280),(1779,314),(1792,356),
            (1798,406),(1804,464),(1806,g+4)]
    hm=c.mask(lambda pen:pen.poly(hollow));c.put(hm,(49,39,30))
    c.tone(hm*np.clip((c.y-270)/230,0,1),.28)
    # Subtle interior ridges, brighter toward the opening, never flat boards.
    interior=[];rng=c.rand('hollow','inside')
    for x in np.arange(1606,1806,12):
        interior.append([(x,g+4),(x+rng.uniform(-5,5),455),(x+rng.uniform(-7,7),390),
                         (x+rng.uniform(-8,8),324),(1700+(x-1700)*.60,252)])
    c.put(c.mask(lambda pen:[pen.line(q,2.1) for q in interior])*hm,(72,54,38),.47)
    c.put(c.mask(lambda pen:[pen.line([(x-1.8,y) for x,y in q],.75) for q in interior])*hm,(107,77,49),.28)
    # Exposed sapwood follows the jagged rim, with brighter left edge.
    c.put(c.mask(lambda pen:pen.line(rim[:10],3.0))*rm,(187,142,88),.78)
    c.put(c.mask(lambda pen:pen.line(rim[10:],3.2))*rm,(88,62,43),.8)
    # Three shelves merge into the sides. Their tops exactly match HOLLOW.
    for x0,top,side in ((1700,448,1),(1600,384,-1),(1700,320,1)):
        x1=x0+96
        if side>0:
            pts=[(x0,top),(x1,top),(x1+12,top-8),(x1+21,top+4),(x1+11,top+27),
                 (x1-11,top+23),(x1-42,top+14),(x0+13,top+10)]
            grain=[(x0+5,top+4),(x0+35,top+7),(x1-15,top+12),(x1+10,top+20)]
        else:
            pts=[(x0-20,top+4),(x0-11,top-8),(x0,top),(x1,top),(x1-13,top+10),
                 (x0+42,top+14),(x0+11,top+23),(x0-11,top+27)]
            grain=[(x1-5,top+4),(x1-35,top+7),(x0+15,top+12),(x0-10,top+20)]
        lip=c.mask(lambda pen:pen.poly(pts));c.put(lip,OAK_BARK_DARK)
        c.put(c.mask(lambda pen:pen.poly([(x0,top),(x1,top),(x1-8,top+7),(x0+8,top+7)]))*lip,(174,131,83))
        c.put(c.mask(lambda pen:pen.line(grain,4.0))*lip,(117,84,52))
        c.put(c.mask(lambda pen:pen.line([(x,y+3) for x,y in grain],1.1))*lip,(150,108,64))
        c.put(c.mask(box(x0,top,x1,top+2)),(204,160,102))
    # Twisted roots spread along the ground and around the salt-run mouth.
    roots=[[(1568,465,23),(1537,486,22),(1507,501,12),(1449,g+5,1)],
           [(1844,465,23),(1872,487,21),(1904,501,12),(1960,g+5,1)],
           [(1588,448,18),(1607,478,16),(1630,505,10),(1636,g+6,1)],
           [(1812,448,18),(1762,478,17),(1706,507,11),(1692,g+6,1)]]
    rootmask=_oak_wood(c,roots,'hollow_roots',clip=(c.y < g+6))
    _oak_moss(c,[(1500,501,24,5),(1889,500,22,6),(1620,494,8,5),(1720,503,13,5)],'hollow_foot',rootmask)
    # A dark, irregular tunnel opening is visible above the floor, not a
    # detached black disk. It meets the cavity and extends into the roots.
    mouth=[(1640,g+12),(1640,g-14),(1645,g-29),(1657,g-37),(1672,g-34),
           (1683,g-24),(1688,g-11),(1688,g+12),(1676,g+17),(1650,g+16)]
    mm=c.mask(lambda pen:pen.poly(mouth));c.put(mm,(28,24,20))
    c.put(c.mask(lambda pen:pen.poly([(1640,g+21),(1640,g-14),(1645,g-29),(1657,g-37),(1663,g-33),(1651,g-21),(1648,g+22)]))*mm,(104,76,48))
    c.put(c.mask(lambda pen:pen.poly([(1672,g-34),(1683,g-24),(1688,g-11),(1688,g+21),(1681,g+25),(1680,g-12)]))*mm,(69,49,33))
    # Foreground boughs hide the fork tips, not the climb or entrance.
    front=[(1509,138,56,43),(1547,91,60,49),(1607,67,63,39),
           (1670,76,64,46),(1736,65,63,38),(1800,80,63,47),
           (1863,109,65,46),(1911,156,48,40),(1857,192,62,41),
           (1765,163,63,42),(1664,151,64,41),(1563,186,63,42)]
    _oak_crown(c,front,'hollow_front',front=True)


def hatch(c, width, height, tag):
    """A trapdoor of tarred boards in the floor of the millstream's hollow,
    its iron ring: the way down into the salt run."""
    c.put(c.mask(box(0, 2, width, height)), (52, 40, 30))
    c.put(c.mask(lambda pen: [pen.line([(x, 2), (x, height)], 0.6) for x in np.arange(8, width, 8)]), (30, 22, 16), 0.9)
    c.put(c.mask(box(0, 2, width, 4)), (96, 74, 50))
    c.put(c.mask(lambda pen: pen.ring(width / 2, 7, 3.2, 1.2)), IRON)


def lantern(c, width, height, tag):
    """A smugglers' tin lantern on an iron bracket driven into the rock: the
    salt run's lamps (each a `LightSource` in the room). The bracket comes
    from the wall at the top left; the lantern hangs from its end."""
    tin = (70, 66, 60)
    c.put(c.mask(lambda pen: pen.line([(1, 3), (width * 0.62, 3)], 1.4)), IRON)
    c.put(c.mask(lambda pen: pen.line([(width * 0.62, 3), (width * 0.62, 9)], 0.8)), IRON)
    cx = width * 0.62
    body = c.mask(lambda pen: pen.poly([(cx - 6, 14), (cx + 6, 14), (cx + 7, height - 6), (cx - 7, height - 6)]), blur=0.4)
    glass = c.mask(lambda pen: pen.poly([(cx - 4, 16), (cx + 4, 16), (cx + 5, height - 8), (cx - 5, height - 8)]), blur=0.4)
    c.put(body, tin)
    c.put(glass, PAL["lamp"])
    c.put(glass * c.mask(lambda pen: pen.ellipse(cx, height * 0.6, 2.4, 4.0), blur=1.0), (255, 244, 214))
    c.put(c.mask(lambda pen: pen.poly([(cx - 7, 14), (cx, 8), (cx + 7, 14)])), tin)
    c.put(c.mask(box(cx - 8, height - 6, cx + 8, height - 3)), tin)
    c.put(c.mask(lambda pen: pen.ring(cx, 8, 2.0, 0.8)), IRON)


def ladder(c, width, height, tag):
    """The smugglers' ladder up to a trapdoor overhead: two rails of rough
    timber and their rungs, and the trapdoor from below, daylight at its
    seams. The salt run's ways out at both ends."""
    wood, dark = (92, 68, 44), (46, 34, 24)
    door = 14
    c.put(c.mask(box(2, 0, width - 2, door)), dark)
    c.put(c.mask(lambda pen: [pen.line([(x, 1), (x, door - 1)], 0.5) for x in np.arange(10, width - 4, 9)]), (26, 18, 12), 0.9)
    seams = c.mask(lambda pen: [pen.line([(2, door), (width - 2, door)], 0.8), pen.line([(2, 0), (2, door)], 0.6),
                                pen.line([(width - 2, 0), (width - 2, door)], 0.6)], blur=0.8)
    c.put(seams, (255, 236, 190), 0.85)
    for x in (10, width - 10):
        c.put(c.mask(lambda pen: pen.line([(x, door), (x + 1, height)], 2.2), blur=0.3), wood)
        c.put(c.mask(lambda pen: pen.line([(x - 1.5, door), (x - 0.5, height)], 0.6)), dark, 0.6)
    c.put(c.mask(lambda pen: [pen.line([(10, y), (width - 10, y + 1)], 1.6) for y in np.arange(door + 12, height - 4, 16)],
                 blur=0.3), wood)


PIECES.update({
    # intro_salt_run: its ladders up to the hatch and up through the roots
    # (48 x 192, floor to the room's top)
    "hill_salt_run_ladder": _block_piece(48, 192, ladder, "salt_run_ladder"),
})


PIECES.update({
    # intro_woods: the hollow oak, in room coordinates
    "hill_woods_hollow_oak": Piece((1440, 20, 1970, 548), hollow_oak),
    # intro_salt_run: a lamp on its bracket (24 x 40)
    "hill_salt_run_lantern": _block_piece(24, 40, lantern, "salt_run_lantern"),
    # intro_millstream: the hatch in the hollow's floor (48 x 16)
    "hill_salt_run_hatch": _block_piece(48, 16, hatch, "salt_run_hatch"),
})


PIECES.update({
    # intro_gate_clearing: the barrier's look (`LockWall` look, 24 x 176)
    "hill_goldsmith_display": _block_piece(78, 48, goldsmith_display, "goldsmith"),
    "hill_draughts_board": _block_piece(74, 22, draughts_board, "draughts"),
    "hill_gate_pedestal": _block_piece(44, 84, gate_pedestal, "gate_pedestal"),
    "hill_gate_barrier": _block_piece(24, 176, gate_barrier, "gate_barrier"),
})


# ------------------------------------------------ the village built uphill
#
# `intro_hobford` is a hill room (`village()`): its lower street is at VG
# and the upper street runs along the top of the terrace wall behind it, at
# VU. These pieces are drawn in that room's coordinates; each one says the
# boards it draws (their tops are the walk lines the room places).

VG, VU = 1280, 976
ROOF_SLATE = (84, 92, 104)
WHITEWASH = (232, 228, 214)
DOOR_BLUE = (58, 82, 120)
GLOW = (120, 236, 220)
LASER = (255, 92, 120)


def _porch_at(c,x0,x1,wall_x,floor,tag):
    _street_porch(c,x0,x1,wall_x,tag,floor=floor)


def _landing(c,x0,x1,y,posts_to=None,tag="landing"):
    _gallery(c,x0,x1,y,posts_to=posts_to)


#: The terrace wall's run, and its buttresses. The wall is drawn in four
#: pieces whose seams are under buttresses: each piece masks only its own
#: stones on its own canvas (one piece of the whole wall took 400 s).
TERRACE_X = (1140, 2400)
BUTTRESSES = (1440, 1740, 2040, 2340)
TERRACE_STAIR = (1120, 1216, VG - 240)


def _hedge(c, x, y, r, clip, tag):
    """A rounded bush: a dark mass, a lit mass and loose leaves."""
    rng = c.rand("hedge", tag)
    lobes = [(x + rng.uniform(-r, r), y - rng.uniform(-.1, .45) * r, r * rng.uniform(.42, .66)) for _ in range(7)]
    for shift, size, colour in ((0, 1.0, (44, 76, 42)), (-.10, .84, (66, 104, 50)), (-.24, .52, (92, 132, 60))):
        c.put(c.mask(lambda p: [p.ellipse(lx + shift * r, ly + shift * r, lr * size, lr * size * .82) for lx, ly, lr in lobes]) * clip, colour)
    leaves = [(rng.choice(lobes), rng.uniform(0, math.tau), rng.uniform(.3, 1.02)) for _ in range(int(r * 3))]
    for colour, half in (((48, 82, 44), 0), ((122, 158, 74), 1)):
        c.put(c.mask(lambda p: [p.ellipse(lx + math.cos(t) * lr * d, ly + math.sin(t) * lr * d * .8, 1.7, 1.0)
                                for i, ((lx, ly, lr), t, d) in enumerate(leaves) if i % 2 == half]) * clip, colour)


def terrace_bank(c, k):
    """The grass of the bank the upper town is built into, behind the upper
    street (VU), rising east: a field wall along it, bushes, and on the
    street a lamp and two tubs of flowers. It is a quiet, dusty green, so the
    houses and the people in front of it stand out."""
    x0, x1 = TERRACE_X
    rng = c.rand("terrace", "bank")
    ridge = [(x0, VU), (x0 + 120, VU - 46), (1500, VU - 92), (1800, VU - 118), (2100, VU - 160), (x1, VU - 182), (x1, VU)]
    rx, ry = [q[0] for q in ridge[:-1]], [q[1] for q in ridge[:-1]]

    def crest(x):
        return float(np.interp(x, rx, ry))

    bank = c.mask(lambda p: p.poly(ridge))
    turf = mix(TURF, (150, 164, 128), .30)
    c.put(bank, turf)
    # Broad mown swathes follow the slope.
    for i, tone in enumerate((.10, -.07, .07, -.10)):
        lo, hi = .14 + i * .22, .25 + i * .22
        xs = np.linspace(x0, x1, 60)
        band = [(x, crest(x) + (VU - crest(x)) * lo) for x in xs] + [(x, crest(x) + (VU - crest(x)) * hi) for x in xs[::-1]]
        c.tone(c.mask(lambda p: p.poly(band)) * bank, tone)
    blades = [(rng.uniform(x0 + 20, x1), rng.uniform(0, 1)) for _ in range(620)]
    for colour, pick in ((scale(turf, .80), 0), (scale(turf, 1.17), 1)):
        c.put(c.mask(lambda p: [p.line([(x, y), (x + d, y - 3.6)], .8) for i, (x, u) in enumerate(blades) if i % 2 == pick
                                for y in (crest(x) + 4 + (VU - crest(x) - 4) * u,) for d in (-1.2, 1.0)]) * bank, colour)
    c.put(c.mask(lambda p: p.line(ridge[:-1], 1.8)) * bank, scale(turf, 1.24))
    # The field wall: laid stones under a row of upright copes.
    wall_line = [(x0 + 80, VU - 30), (1500, VU - 70), (1800, VU - 94), (2100, VU - 132), (x1, VU - 152)]
    wx, wy = [q[0] for q in wall_line], [q[1] for q in wall_line]
    stone = mix(STONE_GREY, turf, .22)
    c.put(c.mask(lambda p: p.poly(wall_line + [(x, y + 10) for x, y in wall_line[::-1]])), scale(stone, .58))
    for row in range(3):
        x = wx[0] - rng.uniform(0, 6)
        while x < x1:
            w = rng.uniform(6, 12) if row else rng.uniform(3.4, 5.4)
            y = float(np.interp(x + w / 2, wx, wy)) + (-3.4 if not row else -.2 + (row - 1) * 5)
            h = 4.4 if row else 4.2
            tilt = (float(np.interp(x + w, wx, wy)) - float(np.interp(x, wx, wy))) / 2
            quad = [(x + .4, y - tilt), (x + w - .4, y + tilt), (x + w - .5, y + h + tilt), (x + .5, y + h - tilt)]
            c.put(c.mask(lambda p: p.poly(quad)), scale(stone, rng.uniform(.86, 1.14)))
            c.put(c.mask(lambda p: p.line(quad[:2], .7)), scale(stone, 1.3))
            x += w
    for i in range(9):
        bx = x0 + 150 + i * (x1 - x0 - 190) / 8 + rng.uniform(-30, 30)
        _hedge(c, bx, crest(bx) + rng.uniform(4, 12), rng.uniform(13, 21), c.mask(lambda p: p.rect(x0, VU - 260, x1, VU)), i)
    k.ground = VU
    k.lamp(1470, h=58, lit=0.0, tag="terrace_lamp")
    for tx in (1880, 1930):
        tub = c.mask(lambda p: p.poly([(tx - 10, VU - 16), (tx + 10, VU - 16), (tx + 8, VU), (tx - 8, VU)]))
        c.put(tub, BOARD)
        for hy in (VU - 13, VU - 5):
            c.put(c.mask(box(tx - 10, hy, tx + 10, hy + 1.6)) * tub, IRON)
        k.flowerbox(tx - 10, tx + 10, VU - 18, (226, 86, 96), f"terrace_tub{tx}")


#: The terrace is behind the lower street's houses. Its stone is cooler,
#: darker and quieter than theirs.
TERRACE_STONE = (118, 124, 127)
#: Blind arches in the terrace wall: centre and half width.
TERRACE_ARCHES = ((1330, 62), (1590, 78), (1890, 78), (2190, 78))


def _blind_arch(c, cx, half, wall):
    """A shallow bay: shaded stone under one ring of dressed blocks."""
    spring, foot = VU + 40 + half, VG
    inner = c.mask(lambda p: p.arch(cx - half, spring - half, cx + half, foot))
    c.put(inner * wall, scale(TERRACE_STONE, .50))
    bay = scale(TERRACE_STONE, .74)
    rng = c.rand("terrace", "bay", cx)
    y, row = foot, 0
    while y > spring - half:
        x = cx - half - (15 if row % 2 else 0)
        while x < cx + half:
            w = rng.uniform(22, 36)
            c.put(c.mask(box(x + .6, y - 15.4, x + w - .6, y - .6)) * inner * wall, scale(bay, rng.uniform(.93, 1.05)))
            x += w
        y -= 16
        row += 1
    # The reveal shades the top of the bay and its sunny side.
    c.tone(inner * wall * np.clip(1 - (c.y - spring + half) / 70, 0, 1), -.30)
    c.tone(inner * wall * np.clip(1 - (c.x - cx + half) / 12, 0, 1), -.34)
    ring = mix(TERRACE_STONE, LIMESTONE, .24)
    blocks = 13
    for i in range(blocks):
        t0, t1 = math.pi * (i + .06) / blocks, math.pi * (i + .94) / blocks
        r0, r1 = half, half + (15 if i == blocks // 2 else 12)
        quad = [(cx - math.cos(t) * r, spring - math.sin(t) * r) for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
        c.put(c.mask(lambda p: p.poly(quad)) * wall, scale(ring, .93 + (i * 7 % 5) * .03))
        c.put(c.mask(lambda p: p.line(quad[1:3], 1.0)) * wall, scale(ring, 1.18))
    for side in (-1, 1):
        for n in range(int((foot - spring) // 18) + 1):
            x, y0 = cx + side * half, spring + n * 18
            w = 13 if n % 2 else 9
            c.put(c.mask(box(min(x, x + side * w), y0 + .6, max(x, x + side * w), min(foot, y0 + 17.4))) * wall, scale(ring, .95 + .06 * (n % 3)))


#: The gate road's viaduct over the west houses: its decks (x0, x1, y) from the
#: outpost's meadow down to the upper street, each a hop from the next
#: (`generators/intro/make_specs.py`: `GATE_ROAD_STEPS`), and its open arches
#: (middle, half width, top). The fields show through them.
VIADUCT_DECKS = ((0, 432, 8), (432, 592, 72), (592, 752, 136), (752, 912, 200), (912, 1088, 264), (1088, 1216, 312))
VIADUCT_ARCHES = ((132, 90, 66), (340, 90, 66), (548, 88, 190), (752, 86, 254), (952, 84, 318))


def gate_viaduct(c, k):
    """The old stone viaduct that brings the gate's road down into Hobford, in
    the stone of the terrace wall that it joins."""
    g = 616
    edge = [(0, 8)]
    for (x0, x1, y), after in zip(VIADUCT_DECKS, [*VIADUCT_DECKS[1:], None]):
        edge += [(x0, y), (x1, y)]
        if after:
            # A buttressed step: the wall goes down to the next deck.
            edge += [(x1, after[2])]
    body = c.mask(lambda p: p.poly([*edge, (1216, g), (0, g)]))
    holes = c.mask(lambda p: [p.arch(x - h, top, x + h, g + 4) for x, h, top in VIADUCT_ARCHES])
    keep = body * (1 - np.asarray(holes))
    # Courses on their own canvas, cut to the viaduct's shape.
    from ._town_kit import Canvas
    face = Canvas(c.tag, 1216, g, origin=(0, 0), ppu=c.k / 2)
    _street_stone(face, 0, 0, 1216, g, TERRACE_STONE, "viaduct", course=16, span=33)
    face.tint(face.mask(box(0, 0, 1216, g)), TERRACE_STONE, .34)
    c.paint(keep, face.rgb)
    # The ring of each arch, and the dark of its thickness on the east side.
    for x, h, top in VIADUCT_ARCHES:
        spring = top + h
        for i in range(15):
            a, b = math.pi + i * math.pi / 15 + .012, math.pi + (i + 1) * math.pi / 15 - .012
            q = [(x + r * math.cos(t), spring + r * math.sin(t)) for r, t in ((h, a), (h + 15, a), (h + 15, b), (h, b))]
            c.put(c.mask(lambda p: p.poly(q)) * body, scale(TERRACE_STONE, 1.16 + .07 * (i % 2)))
        inner = c.mask(lambda p: p.arch(x - h, top, x + h, g + 4)) * (1 - np.asarray(c.mask(lambda p: p.arch(x - h - 13, top + 9, x + h - 13, g + 4))))
        c.put(inner, scale(TERRACE_STONE, .58))
        c.put(inner * c.mask(lambda p: [p.rect(x, y, x + h, y + 1.2) for y in range(top + 20, g, 17)]), scale(TERRACE_STONE, .44))
        for side in (-1, 1):
            c.put(c.mask(box(x + side * (h + 8) - 13, spring - 5, x + side * (h + 8) + 13, spring + 6)) * keep, scale(TERRACE_STONE, 1.24))
    # Piers carry most of the light on the west, as the terrace wall does.
    rng = c.rand("viaduct", "life")
    moss = [(rng.uniform(0, 1216), rng.uniform(3, 14), rng.uniform(6, 16)) for _ in range(90)]
    c.put(c.mask(lambda p: [p.ellipse(x, g + 1, w, h) for x, h, w in moss]) * keep, (78, 94, 74), .8)
    leaves = [[], [], []]
    stems = []
    for bx, top, foot in ((30, 60, 320), (236, 60, 250), (444, 130, 380), (650, 196, 420), (858, 260, 470), (1066, 330, 560), (1130, 340, 480)):
        for i in range(3):
            lean, phase = rng.uniform(-14, 14), rng.uniform(0, math.tau)
            n = int((foot - top) / 9)
            path = [(bx + (i - 1) * 7 + lean * j / n + 4 * math.sin(j * .6 + phase), top + (foot - top) * j / n * (.7 + .15 * i)) for j in range(n + 1)]
            stems.append(path)
            for j, (x, y) in enumerate(path[1:]):
                side = (-1) ** j
                leaves[(i + j) % 3].append([(x, y), (x + side * 4, y + 2), (x + side * 8, y - 2), (x + side * 4, y - 5)])
    c.put(c.mask(lambda p: [p.line(q, 1.2) for q in stems]) * keep, (72, 83, 46))
    for colour, polys in zip(((63, 91, 50), (83, 117, 62), (109, 139, 77)), leaves):
        c.put(c.mask(lambda p: [p.poly(q) for q in polys]) * keep, colour)
    # Each deck: a coping to walk on, with grass in its joints.
    coping = mix(STONE_GREY, LIMESTONE, .40)
    for x0, x1, y in VIADUCT_DECKS:
        walk_edge(c, x0, x1 + (6 if x1 < 1216 else 0), y, coping)
        c.put(c.mask(lambda p: [p.rect(x, y + 2, x + .8, y + 6) for x in np.arange(x0 + 12, x1, 26)]), scale(coping, .63))
        c.put(c.mask(box(x0, y + 16, x1, y + 20)) * keep, scale(TERRACE_STONE, 1.2))
        c.put(c.mask(lambda p: [p.poly([(x, y), (x + 2, y - rng.uniform(3, 8)), (x + 4, y)]) for x in np.arange(x0 + 6, x1 - 4, 19)]), (104, 134, 66))


def terrace_wall(sx0, sx1):
    """The terrace wall from `sx0` to `sx1`: dressed stone from the lower
    street (VG) up to the upper street (VU), its coping the upper street's
    walk line, ivy and a spout. Its west end carries the stone stair off the
    smithy's loft: a landing x 1120..1216 at VG - 240 on a corbel, and steps
    cut in the wall's face up to the coping."""

    def draw(c, k):
        x0, x1 = max(TERRACE_X[0], sx0), sx1
        rng = c.rand("terrace", "wall", sx0)
        stone = TERRACE_STONE
        wall=_street_stone(c,x0,VU+6,x1,VG,stone,("terrace_wall",sx0),course=16,span=33)
        # The faces keep little contrast between them: this is a backdrop.
        c.tint(wall, stone, .42)
        for cx, half in TERRACE_ARCHES:
            if sx0 <= cx < sx1:
                _blind_arch(c, cx, half, wall)
        # Moss at the foot, and a drip course under the coping.
        rngm = c.rand("terrace", "moss", sx0)
        moss = [(rngm.uniform(x0, x1), rngm.uniform(3, 15), rngm.uniform(5, 15)) for _ in range(int((x1 - x0) / 9))]
        c.put(c.mask(lambda p: [p.ellipse(x, VG + 1, w, h) for x, h, w in moss]) * wall, (78, 94, 74), .8)
        c.put(c.mask(box(x0, VU + 22, x1, VU + 28)), scale(stone, 1.10))
        c.put(c.mask(box(x0, VU + 22, x1, VU + 23.2)), scale(stone, 1.34))
        c.put(c.mask(box(x0, VU + 28, x1, VU + 30)), scale(stone, .60))
        if sx0 <= 1560 < sx1:
            spout = (1560, VU + 70)
            c.put(c.mask(box(spout[0] - 6, spout[1], spout[0] + 6, spout[1] + 8)), IRON)
            streak = c.mask(lambda p: p.poly([(spout[0] - 5, spout[1] + 8), (spout[0] + 5, spout[1] + 8), (spout[0] + 9, VG), (spout[0] - 9, VG)]), blur=2.0)
            c.put(streak, ALGAE, 0.45)
        # Rooted vines with a visible stem and alternating pointed leaves.
        vines=[]; leaves=[[],[],[]]
        for bx in (1240,1318,1625,1970,2250,2300):
            if not sx0+24<bx<sx1-24:
                continue
            for i in range(rng.randint(2,4)):
                height=rng.uniform(52,194)
                lean=rng.uniform(-22,22)
                phase=rng.uniform(0,math.tau)
                path=[(bx+(i-1)*6+lean*j/15+math.sin(j*.62+phase)*rng.uniform(4,12),VG-3-j*height/15) for j in range(16)]
                vines.append(path)
                for j,(x,y) in enumerate(path[1:]):
                    side=(-1)**j
                    leaves[(j+i)%3].append([(x,y),(x+side*4,y+2),(x+side*7,y-2),(x+side*4,y-5),(x+side*2,y-4)])
        c.put(c.mask(lambda p:[p.line(q,1.2) for q in vines])*wall,(72,83,46))
        for colour,polys in zip(((63,91,50),(83,117,62),(109,139,77)),leaves):
            c.put(c.mask(lambda p:[p.poly(q) for q in polys])*wall,colour)
        coping = mix(STONE_GREY, LIMESTONE, .40)
        walk_edge(c,x0-4,x1,VU,coping)
        c.put(c.mask(lambda p:[p.rect(x,VU+2,x+.8,VU+6) for x in np.arange(x0+12,x1,26)]),scale(coping,.63))
        for bx in BUTTRESSES:
            if bx + 24 < sx0 or bx - 24 > sx1:
                continue
            butt = c.mask(lambda p: p.poly([(bx - 22, VG), (bx - 14, VU + 30), (bx + 14, VU + 30), (bx + 22, VG)]))
            c.put(butt, scale(stone, 1.06))
            c.put(c.mask(lambda p:p.poly([(bx+5,VU+30),(bx+14,VU+30),(bx+22,VG),(bx+9,VG)]))*butt,scale(stone,.80))
            c.put(butt * c.mask(lambda p: [p.rect(bx - 24, y, bx + 24, y + 0.7) for y in np.arange(VU + 40, VG, 14)]), scale(stone, 0.6), 0.8)
            c.tone(butt * np.clip((bx - c.x) / 22, -1, 1), 0.20)
            c.put(c.mask(lambda p:[p.rect(bx-24,y+.8,bx+24,y+1.7) for y in np.arange(VU+40,VG,14)])*butt,scale(stone,1.16),.8)
            c.put(c.mask(lambda p: p.poly([(bx - 16, VU + 30), (bx, VU + 16), (bx + 16, VU + 30)])), scale(stone, 1.2))
        if sx0 <= TERRACE_STAIR[0]:
            lx0, lx1, ly = TERRACE_STAIR
            wx = TERRACE_X[0]
            _street_stone(c,wx-2,ly,wx+30,VG,mix(LIMESTONE_WARM,STONE_GREY,.3),"terrace_corbel_post",course=15,span=20)
            # Three corbel courses carry the landing. Each one steps back.
            block = mix(STONE_GREY, LIMESTONE, .28)
            for n, inset in enumerate((6, 18, 32)):
                y0 = ly + 9 + n * 11
                _street_stone(c, lx0 + inset, y0, lx1 - inset * .4, y0 + 11, scale(block, .92 - n * .08), ("corbel", n), course=11, span=20)
                c.put(c.mask(box(lx0 + inset, y0 + 9.4, lx1 - inset * .4, y0 + 11)), scale(block, .46))
            c.put(c.mask(box(lx0, ly, lx1, ly + 9)), block)
            c.put(c.mask(lambda p: [p.rect(x, ly + 2, x + .9, ly + 9) for x in range(lx0 + 24, lx1, 24)]), scale(block, .60))
            c.put(c.mask(box(lx0, ly, lx1, ly + 1.8)), scale(block, 1.28))
            c.put(c.mask(box(lx0, ly + 7.6, lx1, ly + 9.4)), scale(block, .50))
            # The steps to the coping: a worn tread on a block with a dark foot.
            for n in range(4):
                sy, a, b = ly - 16 * (n + 1), lx1 - 30 + n * 10, lx1 + 10 + n * 10
                c.put(c.mask(box(a, sy, b, sy + 16)), scale(block, .84 + .04 * n))
                c.put(c.mask(box(a - 2, sy, b, sy + 4)), scale(block, 1.10))
                c.put(c.mask(box(a - 2, sy, b, sy + 1.3)), scale(block, 1.34))
                c.put(c.mask(box(a, sy + 4, b, sy + 6)), scale(block, .58))
                c.put(c.mask(box(a - .4, sy + 4, a + .9, sy + 16)), scale(block, 1.12))

    return draw


def upper_cottage(c,k):
    """A whitewashed cottage with a low porch."""
    k.ground=VU
    x0,x1,eave=1280,1440,VU-112
    _lime_plaster(c,x0,x1,eave,VU,WHITEWASH,"upper_cottage")
    _street_stone(c,x0,VU-12,x1,VU,LIMESTONE_WARM,"upper_plinth",course=10,span=20)
    for x in (x0+3,x1-9):
        _street_stone(c,x,eave+3,x+6,VU-12,scale(LIMESTONE,.97),("upper_corner",x),course=13,span=12)
    k.eave_shade(x0,x1,eave+4,10)
    k.window(1340,eave+30,24,27,shutters=DOOR_BLUE,flowers=(240,200,70),tag="upper_cottage_win")
    _street_thatch(c,x0,x1,eave,eave-62,"upper_cottage_thatch")
    _street_chimney(c,1300,eave-26,14,36,"upper_cottage_chim")
    _porch_at(c,1240,1320,x0,VU,"upper_cottage")


def satellite_dish(c, _):
    eave = VU - 112
    dx,dy=1390,eave-66
    _street_beam(c,(dx-9,eave-34),(dx+10,eave-34),3.8,IRON,pegs=True)
    _street_beam(c,(dx,eave-34),(dx,dy+8),3.6,(113,120,122))
    _street_beam(c,(dx+8,eave-34),(dx,dy+15),2.0,IRON)
    bowl=[(dx-10,dy-16),(dx-13,dy-7),(dx-12,dy+4),(dx-6,dy+14),(dx+2,dy+17),(dx+10,dy+12),(dx+3,dy+5),(dx-2,dy-5),(dx-3,dy-15)]
    c.put(c.mask(lambda p:p.poly(bowl)),(105,118,124))
    face=c.mask(lambda p:p.poly([(dx-8,dy-17),(dx-1,dy-13),(dx+7,dy-3),(dx+12,dy+8),(dx+10,dy+12),(dx+3,dy+11),(dx-5,dy+2),(dx-10,dy-9)]))
    c.put(face,(218,224,224))
    c.tone(face*np.clip((dx-c.x)/12,-1,1),.19)
    c.put(c.mask(lambda p:p.line([(dx-8,dy-17),(dx-1,dy-13),(dx+7,dy-3),(dx+12,dy+8)],1.3)),(245,247,241))
    c.put(c.mask(lambda p:p.line([(dx+6,dy+10),(dx+19,dy-3)],1.9)),(80,87,91))
    c.put(c.mask(lambda p:p.poly([(dx+15,dy-7),(dx+20,dy-9),(dx+24,dy-4),(dx+19,dy)])),(132,142,145))
    c.put(c.mask(lambda p:p.line([(dx+20,dy-8),(dx+23,dy-5)],1.4)),(218,225,222))
    c.put(c.mask(lambda p:p.line([(dx+19,dy),(dx+10,dy+13),(dx+1,eave-34),(dx-5,eave-33)],.85)),(43,45,44))


def guild_hall(c, k):
    """The adventurers' guild: three storeys stacked into the bank, x
    1520..1840. Its boards (on the 16 px grid, as the room's boards are): the
    stair's west landing x 1480..1560 at VU - 64,
    the first-floor gallery 1520..1840 at VU - 112, the east landing
    1800..1880 at VU - 176, and the top gallery 1520..1840 at VU - 224, where
    the trophy room's door is (x 1576..1624). By the front door a rack of
    laser swords and a drinks machine off the freight."""
    x0, x1 = 1520, 1840
    first, top, eaves = VU - 112, VU - 224, VU - 336
    # The ground floor: rough stone, the double door, two windows.
    k.ground = VU
    _street_wall(c,x0,x1,first,VU,mix(LIMESTONE_WARM,STONE_GREY,.25),"guild_ground")
    for cx in (1580, 1780):
        k.window(cx, first + 34, 24, 30, kind="arch", lit=0.45, tag=f"guild_win{cx}")
    # The first floor: oak frame on plaster, jettied out over the gallery.
    _framed_storey(c,k,x0+6,x1-6,top,first,(1530,1560,1640,1720,1800,1830),"guild_first")
    for cx in (1600, 1680, 1760):
        k.window(cx, top + 34, 22, 28, lit=0.35, tag=f"guild_first_win{cx}")
    # The top floor: the trophy room, its window lit the plate's cold green;
    # through it a chair stands on the ceiling.
    _framed_storey(c,k,x0+14,x1-14,eaves,top,(1538,1568,1640,1684,1796,1822),"guild_top")
    wx0, wx1, wy0, wy1 = 1690, 1790, eaves + 26, eaves + 82
    pane = c.mask(box(wx0, wy0, wx1, wy1))
    c.put(c.mask(box(wx0 - 3, wy0 - 3, wx1 + 3, wy1 + 3)), OAK)
    c.put(pane, (30, 52, 54))
    c.light(pane * np.clip((wy1 - c.y) / (wy1 - wy0), 0, 1), GLOW, 0.55)
    # The chair stands on the ceiling. The legs meet the upper edge of the
    # pane, and the shaped back extends down below the seat.
    chair_wood=(73,52,35)
    for x,dx in ((1710,-2),(1732,2),(1739,3),(1760,4)):
        c.put(c.mask(lambda p:p.line([(x,wy0),(x+dx,wy0+21)],2.4))*pane,chair_wood)
    seat=[(1708,wy0+19),(1743,wy0+19),(1762,wy0+24),(1722,wy0+24)]
    c.put(c.mask(lambda p:p.poly(seat))*pane,(118,83,49))
    c.put(c.mask(lambda p:p.line([(1722,wy0+24),(1762,wy0+24)],2.8))*pane,chair_wood)
    c.put(c.mask(lambda p:p.line([(1743,wy0+20),(1747,wy0+42),(1759,wy0+43),(1762,wy0+24)],3.2))*pane,chair_wood)
    c.put(c.mask(lambda p:p.line([(1746,wy0+36),(1760,wy0+37)],3.0))*pane,(100,70,43))
    # Beveled window frame and mullions sit in front of the furniture.
    for x in (wx0-2,wx1-1,1738,1770):
        c.put(c.mask(box(x,wy0-2,x+2,wy1+2)),scale(OAK,.83))
        c.put(c.mask(box(x,wy0-2,x+.6,wy1+2)),OAK_LIGHT)
    for y in (wy0-2,wy1,wy0+30):
        c.put(c.mask(box(wx0-2,y,wx1+2,y+2)),OAK)
        c.put(c.mask(box(wx0-2,y,wx1+2,y+.6)),OAK_LIGHT)
    c.put(c.mask(lambda p:p.poly([(wx0+3,wy0+3),(wx0+9,wy0+3),(wx0+36,wy1-2),(wx0+31,wy1-2)]))*pane,(168,224,216),.12)
    # The roof, and on its ridge a weathervane cut as a laser sword.
    _street_chimney(c,1560,eaves-20,16,46,"guild_chim")
    _street_slate(c,x0+14,x1-14,eaves,eaves-72,"guild_roof",inset=.31,overhang=16)
    vx, vy = 1680, eaves - 72
    c.put(c.mask(lambda p:p.line([(vx,vy),(vx,vy-26)],2.1)),IRON)
    c.put(c.mask(lambda p:p.ellipse(vx,vy-10,2.7)),(175,140,76))
    c.put(c.mask(lambda p:p.line([(vx-17,vy-26),(vx-5,vy-26)],3.2)),(74,79,82))
    c.put(c.mask(lambda p:p.line([(vx-6,vy-31),(vx-6,vy-21)],2.2)),(178,145,82))
    c.put(c.mask(lambda p:p.poly([(vx-5,vy-28),(vx+18,vy-28),(vx+24,vy-26),(vx+18,vy-24),(vx-5,vy-24)])),LASER)
    c.put(c.mask(lambda p:p.line([(vx-4,vy-26),(vx+21,vy-26)],1.0)),(255,212,218))
    # The galleries and the stair's landings.
    for y in (first,top):
        _gallery(c,x0,x1,y)
    _landing(c, 1480, 1560, VU - 64, posts_to=VU, tag="guild_west_landing")
    _landing(c, 1800, 1880, VU - 176, tag="guild_east_landing")
    # The guild's sign: crossed swords on a board, one blade glowing.
    sx, sy = 1846, first + 20
    c.put(c.mask(lambda p: (p.line([(x1, sy - 6), (sx + 30, sy - 6)], 1.4), p.line([(x1, sy + 8), (sx + 4, sy - 6)], 0.8))), IRON)
    # Beveled shield with two crossed swords, one an imported laser blade.
    shield=c.mask(lambda p:p.poly([(sx,sy),(sx+32,sy),(sx+30,sy+20),(sx+16,sy+30),(sx+2,sy+20)]))
    c.put(shield,scale(OAK,.66))
    inner=c.mask(lambda p:p.poly([(sx+2,sy+2),(sx+30,sy+2),(sx+28,sy+19),(sx+16,sy+27),(sx+4,sy+19)]))
    c.put(inner,DOOR_BLUE)
    c.put(c.mask(lambda p:p.line([(sx+2,sy+2),(sx+30,sy+2),(sx+28,sy+19),(sx+16,sy+27),(sx+4,sy+19),(sx+2,sy+2)],1.0)),(185,151,89))
    for sign,colour in ((1,(214,221,222)),(-1,LASER)):
        start=(sx+16-10*sign,sy+22); end=(sx+16+10*sign,sy+4)
        guard=(sx+16-5*sign,sy+17)
        c.put(c.mask(lambda p:p.line([start,guard],2.6)),(75,61,48))
        c.put(c.mask(lambda p:p.line([(guard[0]-3,guard[1]-3*sign),(guard[0]+3,guard[1]+3*sign)],1.6)),(208,174,104))
        c.put(c.mask(lambda p:p.line([guard,end],2.2)),colour)
        c.put(c.mask(lambda p:p.line([guard,end],.7)),(255,236,218))
    # By the door: the rack of laser swords, hilts up, blades dark but one,
    # and the drinks machine humming beside the old oak.
    k.ground = VU
    rx=1622
    for x in (rx-17,rx+17):
        _street_beam(c,(x,VU-44),(x,VU),4.0,pegs=True)
    _street_beam(c,(rx-19,VU-37),(rx+19,VU-37),5.2,pegs=True)
    _street_beam(c,(rx-19,VU-5),(rx+19,VU-5),5.2,pegs=True)
    for n,hx in enumerate((rx-11,rx,rx+11)):
        c.put(c.mask(box(hx-2,VU-52,hx+2,VU-36)),(74,79,83))
        c.put(c.mask(lambda p:[p.rect(hx-2,y,hx+2,y+.7) for y in np.arange(VU-50,VU-39,2.3)]),IRON)
        c.put(c.mask(box(hx-3.5,VU-39,hx+3.5,VU-36)),(185,151,89))
        c.put(c.mask(box(hx-1.4,VU-36,hx+1.4,VU-32)),(117,128,130))
        if n==1:
            blade=c.mask(box(hx-1.7,VU-32,hx+1.7,VU-7))
            c.put(blade,(105,210,252))
            c.put(c.mask(box(hx-.55,VU-32,hx+.55,VU-7)),(226,253,255))
            c.light(c.mask(box(hx-3,VU-32,hx+3,VU-7),blur=2), (120,210,255),.45)
    # Imported drinks machine with a beveled cabinet, glazed stock display,
    # selection buttons, coin slot and a recessed dispensing hatch.
    a,b=1712,1748; y=VU-70
    case=c.mask(lambda p:p.poly([(a,y+4),(a+4,y),(b-4,y),(b,y+4),(b,VU),(a,VU)]))
    c.put(case,(143,35,42))
    c.put(c.mask(box(a+2,y+4,b-5,VU-2))*case,(181,45,51))
    c.put(c.mask(box(a+3,y+3,b-5,y+5))*case,(226,111,103))
    c.put(c.mask(box(b-5,y+5,b,VU))*case,(99,29,37))
    c.put(c.mask(box(a+4,y+10,b-12,y+43)),(43,49,52))
    c.put(c.mask(box(a+5,y+11,b-13,y+42)),(168,203,212))
    for row in range(3):
        yy=y+14+row*9
        for i,x in enumerate((a+7,a+12,a+17)):
            colour=((212,111,55),(77,143,169),(160,189,81))[(i+row)%3]
            c.put(c.mask(box(x,yy,x+3.8,yy+6)),colour)
            c.put(c.mask(box(x,yy,x+3.8,yy+.8)),(221,228,220))
            c.put(c.mask(box(x,yy+3,x+3.8,yy+4)),scale(colour,.72))
        c.put(c.mask(box(a+5,yy+6,b-13,yy+7)),(73,88,91))
    c.put(c.mask(lambda p:p.poly([(a+6,y+12),(a+9,y+12),(b-14,y+28),(b-14,y+31)])),(236,250,248),.42)
    c.put(c.mask(box(b-10,y+13,b-5,y+32)),(47,50,53))
    for yy in (y+16,y+21,y+26):
        c.put(c.mask(lambda p:p.ellipse(b-7.5,yy,1.25)),(193,212,174))
    c.put(c.mask(box(b-10,y+35,b-5,y+38)),IRON)
    c.put(c.mask(box(a+5,VU-19,b-7,VU-9)),scale(IRON,.70))
    c.put(c.mask(box(a+6,VU-11,b-8,VU-9)),(116,119,119))
    c.put(c.mask(box(a+3,VU-4,b-3,VU)),(54,56,57))


def watch_tower(c,k):
    """Stone base, timber climbing stage, bell and imported floodlight."""
    x0,x1=2060,2220
    base_top,look=VU-128,VU-448
    # Rear posts and braces are in shadow; front posts carry the landings.
    for x in (x0+17,x1-17):
        _street_beam(c,(x,look),(x,base_top),7.0,scale(OAK,.77))
    for i,y in enumerate(range(base_top,look,-64)):
        a,b=((x0+12,y),(x1-12,y-64)) if i%2==0 else ((x1-12,y),(x0+12,y-64))
        _street_beam(c,a,b,6.2,scale(BOARD,.82),pegs=True)
    for x in (x0+5,x1-5):
        _street_beam(c,(x,look),(x,base_top),10,BOARD,pegs=True)
    k.ground=VU
    stone=mix(STONE_GREY,LIMESTONE,.35)
    _street_wall(c,x0,x1,base_top,VU,stone,"tower_base")
    # Recessed doorway with radial arch blocks.
    cx=2140; top=VU-74; r=20; cy=top+r
    surround=c.mask(lambda p:p.arch(cx-r-7,top-7,cx+r+7,VU))
    c.put(surround,scale(stone,.70))
    for i in range(9):
        a=math.pi+i*math.pi/9+.014; b=math.pi+(i+1)*math.pi/9-.014
        q=[(cx+rr*math.cos(t),cy+rr*math.sin(t)) for rr,t in ((r+6,a),(r+6,b),(r,b),(r,a))]
        c.put(c.mask(lambda p:p.poly(q)),scale(stone,.96+.055*(i%3)))
        c.put(c.mask(lambda p:p.line(q[:2],.8)),scale(stone,1.22))
    for x in (cx-r-7,cx+r):
        _street_stone(c,x,cy,x+7,VU,stone,("tower_jamb",x),course=12,span=12)
    door=c.mask(lambda p:p.arch(cx-r,top,cx+r,VU))
    c.put(door,scale(OAK,.50))
    c.put(c.mask(lambda p:p.poly([(2182,VU-108),(2196,VU-108),(2193,VU-73),(2185,VU-73)])),scale(stone,.65))
    c.put(c.mask(box(2187,VU-104,2191,VU-77)),(34,32,29))
    walk_edge(c,x0-2,x1+2,base_top,mix(stone,LIMESTONE,.35))
    c.put(c.mask(lambda p:[p.rect(x,base_top+2,x+.7,base_top+6) for x in np.arange(x0+12,x1,16)]),scale(stone,.62))
    _landing(c,2040,2120,VU-64,posts_to=VU,tag="tower_step")
    for a,b,y in ((2140,2220,VU-192),(2060,2140,VU-256),(2140,2220,VU-320),(2060,2140,VU-384)):
        _gallery(c,a,b,y,rail=False)
        # The outer post and diagonal knee carry the free end of each deck.
        anchor=b-6 if a==2140 else a+6
        end=a+7 if a==2140 else b-7
        _street_beam(c,(anchor,y+31),(end,y+9),5.0,BOARD,pegs=True)
    _gallery(c,2040,2240,look)
    for x,sign in ((2046,1),(2234,-1)):
        _street_beam(c,(x,look-72),(x,look),7.5,pegs=True)
        _street_beam(c,(x,look-49),(x+sign*19,look-71),4.5,pegs=True)
    _street_slate(c,2036,2244,look-72,look-128,"tower_roof",inset=.48,overhang=10)
    # Bell: wooden yoke, bronze shoulder and flared lip, with a clapper.
    _street_beam(c,(2115,look-66),(2165,look-66),6.5,pegs=True)
    c.put(c.mask(box(2137,look-66,2143,look-53)),IRON)
    bell=c.mask(lambda p:p.poly([(2134,look-53),(2146,look-53),(2150,look-48),(2151,look-40),(2157,look-33),(2123,look-33),(2129,look-40),(2130,look-48)]))
    c.put(bell,(166,123,57))
    c.tone(bell*np.clip((2140-c.x)/17,-1,1),.30)
    c.put(c.mask(lambda p:p.ellipse(2140,look-33,17,3)),(105,72,36))
    c.put(c.mask(lambda p:p.ellipse(2140,look-32,13,1.8)),(52,42,30))
    c.put(c.mask(lambda p:p.line([(2126,look-34),(2154,look-34)],1.3)),(219,173,86))
    c.put(c.mask(lambda p:p.line([(2140,look-34),(2140,look-27)],1.8)),IRON)
    c.put(c.mask(lambda p:p.ellipse(2140,look-27,3)),(126,91,46))
    # The finial. The pennant on it is its own prop (`hill_tower_pennant`).
    c.put(c.mask(lambda p:p.line([(2140,look-128),(2140,look-158)],1.8)),IRON)
    c.put(c.mask(lambda p:p.ellipse(2140,look-158,2.4)),(186,151,85))
    # A metal floodlight on a bolted yoke. Cable follows the tower post.
    fx,fy=2222,look-34
    _street_beam(c,(fx-8,look-22),(fx-8,fy+9),3.0,IRON,pegs=True)
    c.put(c.mask(lambda p:p.line([(fx-12,fy+5),(fx-9,fy+11),(fx+2,fy+10),(fx+5,fy+4)],2.4)),(91,99,101))
    housing=c.mask(lambda p:p.poly([(fx-18,fy-7),(fx-14,fy-11),(fx+3,fy-12),(fx+7,fy-7),(fx+7,fy+8),(fx+2,fy+11),(fx-17,fy+7)]))
    c.put(housing,(113,124,129))
    c.put(c.mask(lambda p:p.line([(fx-17,fy-7),(fx-13,fy-10),(fx+3,fy-11)],1.3)),(188,197,196))
    c.put(c.mask(lambda p:[p.line([(x,fy-7),(x,fy+7)],1.1) for x in (fx-15,fx-11,fx-7)])*housing,(64,72,76))
    c.put(c.mask(lambda p:p.ellipse(fx+5,fy-1,4.5,10.3)),(52,59,62))
    c.put(c.mask(lambda p:p.ellipse(fx+6,fy-1,3.2,8.2)),(212,228,227))
    c.put(c.mask(lambda p:p.ellipse(fx+6.5,fy-2,1.4,5.5)),(247,250,229))
    c.put(c.mask(lambda p:p.ellipse(fx-8,fy+6,1.5)),(178,185,182))
    cable=[(fx-17,fy+4),(fx-20,fy+13),(fx-14,look+9),(x1-5,look+15),(x1-5,base_top)]
    c.put(c.mask(lambda p:p.line(cable,1.2)),(32,34,34))
    c.put(c.mask(lambda p:[p.rect(x1-7,y,x1-3,y+1.3) for y in np.arange(look+25,base_top,32)]),(134,137,129))


#: The guild's trophy room (`intro_guild_trophy_room`): floor at 384, the
#: ceiling's underside at 64, the gravity plate's field over x 480..1248.
TROPHY_FLOOR, TROPHY_CEILING, PLATE_X = 384, 64, 480


def _trophy_shield(c,x,y):
    # The point faces the ceiling because the shield is inverted.
    outer=[(x-28,y-13),(x,y-30),(x+28,y-13),(x+28,y+28),(x-28,y+28)]
    c.put(c.mask(lambda p:p.poly(outer)),scale(OAK,.59))
    inner=[(x-24,y-11),(x,y-25),(x+24,y-11),(x+24,y+24),(x-24,y+24)]
    m=c.mask(lambda p:p.poly(inner))
    c.put(m,(126,87,51))
    c.put(c.mask(lambda p:[p.line([(a,y-28),(a,y+28)],.65) for a in np.arange(x-22,x+24,7)])*m,scale(OAK,.8))
    c.put(c.mask(lambda p:p.line(outer[:3],1.4)),(190,150,86))
    _civic_fasteners(c,[(x-23,y+23),(x+23,y+23),(x,y-23)],1.1)


def guild_chair(c, _k):
    """A joined oak chair, side on, its back to the west: turned front leg,
    pegged rails, a carved splat. The guild hangs a pair of them from the
    ceiling, which is the same chair upside down."""
    g, seat, ink = 62, 34, (36, 24, 18)
    oak = (158, 108, 66)
    far = scale(oak, .66)
    solid(c, c.mask(box(9, seat + 3, 12, g)), far, ink=ink, ink_width=.5, light=.1, shade=.35, lip=0, foot=0)
    solid(c, c.mask(box(23, seat + 3, 26, g)), far, ink=ink, ink_width=.5, light=.1, shade=.35, lip=0, foot=0)
    for y in (g - 9, g - 17):
        solid(c, c.mask(box(6, y, 29, y + 2.6)), scale(oak, .8), ink=ink, ink_width=.5, light=.2, shade=.3, lip=.5, foot=0)
    back = smooth(c, [(4.4, g), (4.4, g), (8.6, g), (8.6, g), (9, seat + 2), (7.4, 18), (4.4, 2.4), (4.4, 2.4), (1.2, 3.2), (1.2, 3.2), (3.4, 19), (4.8, seat + 2)])
    solid(c, back, oak, ink=ink, ink_width=.7, light=.3, shade=.3, lip=0, foot=0, grain=.2, grain_tag="guild back", vertical=True)
    c.put(c.mask(lambda p: p.line(curve([(2.4, 4.4), (4.4, 19), (5.8, seat), (5.4, g - 2)], closed=False), .6)), mix(oak, (255, 232, 190), .5), .8)
    crest = smooth(c, [(.7, 4.4), (.9, 1.6), (3, .7), (5.2, 1.5), (5.8, 4.4), (4.8, 6.2), (2.2, 6.2)])
    solid(c, crest, mix(oak, (255, 232, 190), .12), ink=ink, ink_width=.6, light=.4, shade=.3, lip=.6, foot=0)
    # The ladder's slats, end on, let into the stile.
    for y in (11, 18, 25):
        solid(c, c.mask(box(4.8 + y * .08, y, 8.2 + y * .06, y + 3.6)), scale(oak, .74), ink=ink, ink_width=.4, light=.25, shade=.3, lip=.4, foot=0)
    solid(c, c.mask(box(5.6, seat + 2, 29.4, seat + 7)), scale(oak, .9), ink=ink, ink_width=.6, light=.15, shade=.35, lip=0, foot=.5, grain=.18, grain_tag="guild rail")
    c.put(c.mask(lambda p: [p.ellipse(x, seat + 4.4, .8, .8) for x in (7.6, 27.4)]), (74, 46, 32))
    board = smooth(c, [(4, seat + 2.4), (4, seat + 2.4), (4.4, seat - .4), (29, seat - .8), (31.6, seat + .6), (31, seat + 2.6), (31, seat + 2.6)])
    solid(c, board, mix(oak, (255, 232, 190), .1), ink=ink, ink_width=.6, light=.4, shade=.25, lip=.8, foot=0, grain=.16, grain_tag="guild seat")
    solid(c, c.mask(box(25.6, seat + 7, 29.4, g)), oak, ink=ink, ink_width=.6, light=.25, shade=.3, lip=0, foot=0, grain=.16, grain_tag="guild leg", vertical=True)
    for y, r in ((seat + 9, 2.7), (seat + 12, 2.2), (g - 4.4, 2.6)):
        solid(c, c.mask(lambda p, y=y, r=r: p.ellipse(27.5, y, r, 1.4)), oak, ink=ink, ink_width=.45, light=.4, shade=.3, lip=0, foot=0)


def trophy_room(c,k):
    """The guild furnished the ceiling above its inverted gravity plate."""
    f,ceil,x1=TROPHY_FLOOR,TROPHY_CEILING,1248
    # Lime plaster above a carved oak dado. The back wall fills the room.
    _lime_plaster(c,32,x1,ceil,f,(185,172,145),'trophy_lime')
    _civic_planks(c,32,f-80,x1,f,scale(BOARD,.89),'trophy_dado',pitch=18,vertical=True)
    c.put(c.mask(box(32,f-83,x1,f-78)),scale(OAK,.68))
    c.put(c.mask(box(32,f-83,x1,f-81)),scale(OAK_LIGHT,1.22))
    c.put(c.mask(box(32,ceil,x1,ceil+9)),scale(OAK,.70))
    c.put(c.mask(box(32,ceil+7,x1,ceil+9)),scale(OAK_LIGHT,1.22))
    # Broad wall bays frame the exhibits without crossing the room's signs.
    for x in (40,460,690,1020,1240):
        _street_beam(c,(x,ceil+9),(x,f-3),9,scale(OAK_LIGHT,.76),pegs=True)
    c.put(c.mask(box(32,f-5,x1,f)),scale(OAK,.64))
    # A faint cool field stops at the authored gravity boundary.
    field=c.mask(box(PLATE_X,ceil,x1,f))
    c.tint(field,(129,169,166),.16)
    c.light(field*np.clip((c.y-(f-66))/66,0,1),GLOW,.15)
    # The plate is a segmented imported machine set flush with the floor.
    c.put(c.mask(box(PLATE_X,f-9,x1,f)),(44,55,62))
    for a in range(PLATE_X+2,x1,48):
        b=min(x1-1,a+46)
        c.put(c.mask(box(a,f-8,b,f-1)),(91,108,112))
        c.put(c.mask(box(a,f-8,b,f-6.5)),(177,190,184))
        c.put(c.mask(box(a+4,f-5,b-4,f-2)),(41,57,63))
        c.put(c.mask(box(a+6,f-4.4,b-6,f-2.8)),(111,235,208))
    # The plate's direction arrows point toward the floor.
    for ax in (PLATE_X+38,860,1160):
        c.put(c.mask(lambda p:p.poly([(ax-2,f-33),(ax+2,f-33),(ax+2,f-18),(ax+8,f-18),(ax,f-10),(ax-8,f-18),(ax-2,f-18)])),(232,188,66))
    _trophy_shield(c, 930, f - 120)


def trophy_banner(colour):
    def draw(c, _k):
        bx, f = 29, 158
        c.put(c.mask(lambda p:p.line([(bx,f-9),(bx,f-22)],3)),(111,95,58))
        pts=[(bx-21,f-22),(bx+21,f-22),(bx+21,f-140),(bx,f-156),(bx-21,f-140)]
        m=c.mask(lambda p:p.poly(pts));c.put(m,colour)
        c.tone(m*(.5+.5*np.cos((c.x-bx)*.33)),.16)
        c.put(c.mask(lambda p:p.line(pts+[pts[0]],1.7)),(201,164,93))
        for dx in (-10,10):
            c.put(c.mask(lambda p:p.line([(bx+dx,f-107),(bx-dx,f-61)],2.0)),(219,208,167))
            c.put(c.mask(lambda p:p.line([(bx-dx-4,f-66),(bx-dx+4,f-60)],1.7)),(206,164,83))
        c.put(c.mask(box(bx-25,f-25,bx+25,f-20)),scale(OAK,.72))
        c.put(c.mask(lambda p:[p.ellipse(bx+d,f-22,3) for d in (-25,25)]),(191,149,76))

    return draw


def trophy_register(c, _k):
    f = TROPHY_FLOOR
    c.put(c.mask(lambda p:p.poly([(216,f-51),(236,f-58),(256,f-51),(256,f-49),(216,f-49)])),(105,49,41))
    c.put(c.mask(lambda p:p.poly([(217,f-52),(235,f-59),(235,f-51),(217,f-50)])),PAPER)
    c.put(c.mask(lambda p:p.poly([(237,f-59),(255,f-52),(255,f-50),(237,f-51)])),(217,203,166))
    c.put(c.mask(lambda p:p.line([(236,f-59),(236,f-51)],.8)),(118,98,70))
    c.put(c.mask(lambda p:p.ellipse(280,f-53,5,2.6)),(68,56,43))
    c.put(c.mask(box(277,f-59,283,f-53)),(54,62,64))
    c.put(c.mask(lambda p:p.line([(281,f-57),(286,f-73)],1.1)),(217,211,185))


def trophy_counter(c, _k):
    f = TROPHY_FLOOR
    _civic_planks(c,180,f-46,300,f,scale(BOARD,.93),'trophy_counter',pitch=16,vertical=True)
    for a,b in ((184,234),(246,296)):
        c.put(c.mask(box(a,f-41,b,f-8)),scale(OAK,.65))
        c.put(c.mask(box(a+2,f-39,b-2,f-10)),scale(BOARD,1.03))
        c.put(c.mask(box(a+4,f-37,b-4,f-35)),scale(OAK_LIGHT,1.15))
    c.put(c.mask(box(176,f-50,304,f-44)),scale(OAK,.68))
    c.put(c.mask(box(176,f-50,304,f-48)),scale(OAK_LIGHT,1.30))


def trophy_coat_stand(c, _k):
    f = TROPHY_FLOOR
    _street_beam(c,(373,f-98),(373,f-3),4.2,OAK_LIGHT)
    for a,b in (((373,f-5),(359,f)),((373,f-5),(387,f)),((373,f-92),(360,f-85)),((373,f-92),(386,f-85))):
        _street_beam(c,a,b,3.4,OAK_LIGHT)
    cloak=c.mask(lambda p:p.poly([(359,f-85),(367,f-88),(370,f-65),(375,f-39),(352,f-44),(354,f-68)]))
    c.put(cloak,(79,66,114))
    c.put(c.mask(lambda p:p.poly([(360,f-84),(363,f-83),(361,f-45),(355,f-46)]))*cloak,(123,102,156))
    c.put(c.mask(lambda p:p.line([(367,f-84),(365,f-65),(370,f-43)],1.4))*cloak,(49,42,80))
    c.put(c.mask(lambda p:p.ellipse(387,f-86,11,2.2)),(72,53,39))
    c.put(c.mask(lambda p:p.poly([(380,f-86),(382,f-94),(390,f-95),(394,f-86)])),(117,87,52))


def trophy_ceiling_rug(c, _k):
    ceil = TROPHY_CEILING
    c.put(c.mask(box(700,ceil,1000,ceil+5)),(116,46,45))
    c.put(c.mask(box(708,ceil+1,992,ceil+4)),(188,141,77))
    c.put(c.mask(lambda p:[p.poly([(x,ceil+1),(x+4,ceil+2.5),(x,ceil+4),(x-4,ceil+2.5)]) for x in range(718,992,16)]),(110,57,51))
    c.put(c.mask(lambda p:[p.line([(x,ceil+4),(x,ceil+7)],.7) for x in range(700,1001,4)]),(181,141,81))


def trophy_tankard(c, _k):
    ceil = TROPHY_CEILING
    tank=c.mask(lambda p:p.poly([(840,ceil+48),(851,ceil+48),(853,ceil+63),(838,ceil+63)]))
    c.put(tank,(125,137,139));c.tone(tank*np.clip((845-c.x)/7,-1,1),.36)
    c.put(c.mask(lambda p:p.ring(854,ceil+55,4,1.6)),(117,128,129))
    c.put(c.mask(lambda p:p.ellipse(845.5,ceil+63,7.5,2.0)),(188,198,191))
    c.put(c.mask(lambda p:p.ellipse(845.5,ceil+63.3,5.7,1.2)),(59,69,69))


def trophy_ceiling_table(c, _k):
    ceil = TROPHY_CEILING
    for x in (790,900):
        _street_beam(c,(x,ceil+5),(x,ceil+41),6.2,OAK_LIGHT,pegs=True)
    _street_beam(c,(791,ceil+19),(899,ceil+19),3.8,OAK)
    c.put(c.mask(box(776,ceil+36,920,ceil+41)),scale(OAK,.78))
    c.put(c.mask(box(770,ceil+41,926,ceil+48)),scale(OAK_LIGHT,.87))
    c.put(c.mask(box(770,ceil+46,926,ceil+48)),scale(OAK_LIGHT,1.35))


def trophy_chandelier(c, k, t):
    """It hangs from the floor: here down is up, for its flames too."""
    c.still("chandelier", chandelier_frame)
    low = 2 * TROPHY_FLOOR

    def lit(pen, u):
        pen.out.append(f'<g transform="matrix(1 0 0 -1 0 {low})">')
        for n, (x, y) in enumerate(CHANDELIER_WICKS):
            TL.fire(pen, u, [(x, low - y, 9.5, 2.1, n * 1.6)], look=TL.LAMP_FIRE, ink=.7)
        pen.out.append("</g>")

    TL.loop(lit)(c, k, t)


#: The end of each wick of the chandelier.
CHANDELIER_WICKS = tuple((640 + dx, TROPHY_FLOOR - 66 + (2 if abs(dx) < 25 else 0)) for dx in (-30, -15, 0, 15, 30))


def chandelier_frame(c):
    f = TROPHY_FLOOR
    chx=640
    c.put(c.mask(lambda p:p.ellipse(chx,f-9,10,3)),(109,91,53))
    c.put(c.mask(lambda p:[p.ring(chx,f-12-i*4.5,2.2,1.0) for i in range(12)]),(69,70,66))
    for dx in (-31,0,31):
        c.put(c.mask(lambda p:p.line([(chx,f-62),(chx+dx*.7,f-70),(chx+dx,f-78)],2.2)),(112,92,55))
    c.put(c.mask(lambda p:p.ellipse(chx,f-78,35,7)),(71,63,46))
    c.put(c.mask(lambda p:p.ellipse(chx,f-79,32,4.7)),(161,126,65))
    c.put(c.mask(lambda p:p.ellipse(chx,f-79,28,2.7)),(77,66,48))
    for dx in (-30,-15,0,15,30):
        x=chx+dx;y=f-78+(2 if abs(dx)<25 else 0)
        c.put(c.mask(lambda p:p.ellipse(x,y,4,1.9)),(177,139,69))
        c.put(c.mask(box(x-2,y,x+2,y+12)),(224,210,166))
        c.light(c.mask(lambda p:p.ellipse(x,y+15,7),blur=4),(255,189,89),.28)


def trophy_helmet_display(c, _k):
    f = TROPHY_FLOOR
    x=760;y=f-120
    _trophy_shield(c,x,y)
    helm=c.mask(lambda p:p.poly([(x-16,y+11),(x-16,y-4),(x-12,y-12),(x+12,y-12),(x+16,y-4),(x+16,y+11),(x+10,y+20),(x-10,y+20)]))
    c.put(helm,(104,117,83));c.tone(helm*np.clip((x-c.x)/17,-1,1),.32)
    c.put(c.mask(lambda p:p.poly([(x-14,y-5),(x-23,y-18),(x-19,y+3),(x-13,y+8)])),(187,178,139))
    c.put(c.mask(lambda p:p.poly([(x+14,y-5),(x+23,y-18),(x+19,y+3),(x+13,y+8)])),(158,151,116))
    c.put(c.mask(box(x-12,y-6,x+12,y-1)),(39,44,39))
    c.put(c.mask(box(x-2,y-9,x+2,y+18)),(142,152,108))
    _civic_fasteners(c,[(x-11,y+9),(x+11,y+9)],1.3)


def trophy_cloud_jar(c, k, t):
    """A cloud in a jar. It turns over slowly."""
    c.still("jar", cloud_jar_glass)
    x, y = 930, TROPHY_FLOOR - 126

    def cloud(pen, u):
        spots = [(x + 4.2 * math.cos(a) * (1 + .1 * math.sin(math.tau * u + n)), y + 4.6 * math.sin(a), 4.5 + .6 * math.sin(math.tau * u + n * 2.1))
                 for n, a in enumerate(math.tau * (q / 5 + u / 5) for q in range(5))]
        pen.puffs([(x, y, 6), *spots], (222, 230, 228), ink=.9, curls=0)
        pen.line(f"M {x - 10},{y - 7} L {x - 10},{y + 16} L {x - 6},{y + 20}", 1.5, (211, 241, 231))

    TL.loop(cloud, (58, 74, 88))(c, k, t)


def cloud_jar_glass(c):
    x, y = 930, TROPHY_FLOOR - 120
    jar=c.mask(lambda p:p.poly([(x-7,y+17),(x-12,y+12),(x-13,y-13),(x-9,y-18),(x+9,y-18),(x+13,y-13),(x+12,y+12),(x+7,y+17)]))
    c.put(jar,(113,157,164));c.put(c.mask(lambda p:p.ellipse(x,y-5,10,10))*jar,(169,199,200))
    c.put(c.mask(box(x-9,y+16,x+9,y+21)),(157,121,61))
    c.put(c.mask(box(x-9,y+16,x+9,y+17.2)),(224,191,113))
    c.put(c.mask(box(x-7,y+18,x+7,y+19)),(101,81,48))




PIECES.update({
    # intro_hobford, the hill room: the terrace wall under the upper street
    # and the bank behind it; the upper street's cottage, guild and tower.
    "hill_village_terrace_bank": Piece((1100, VU - 200, 2400, VU + 2), terrace_bank),
    # Each wall runs two units under the next one. A shared edge would show as
    # a line, because both edges are soft in a reduced tier.
    "hobford_gate_viaduct": Piece((0, 0, 1216, 616), gate_viaduct),
    **{f"hill_village_terrace_wall_{n}": Piece((x0, VU - 8, x1 + (2 if x1 < 2400 else 0), VG),
                                               terrace_wall(x0, x1 + (2 if x1 < 2400 else 0)))
       for n, (x0, x1) in enumerate(((1100, 1440), (1440, 1740), (1740, 2040), (2040, 2400)))},
    "hill_village_upper_cottage": Piece((1220, VU - 220, 1460, VU), upper_cottage),
    "hill_roof_satellite_dish": Piece((1373, VU - 198, 1417, VU - 142), satellite_dish),
    "hill_oil_crate": Piece((0, 0, 32, 32), oil_crate),
    "hill_battery_crate": Piece((0, 0, 32, 32), battery_crate),
    "hill_cottage_green_door": facade_door(DOOR_GREEN, 28, 54),
    "hill_cottage_blue_door": facade_door(DOOR_BLUE, 26, 52),
    "hill_inn_red_door": facade_door(DOOR_RED, 30, 56, arch=True),
    "hill_guild_oak_door": facade_door(OAK, 40, 70, arch=True, glass_lit=.5),
    "hill_village_guild_hall": Piece((1440, VU - 460, 1900, VU), guild_hall),
    "hill_village_watch_tower": Piece((2010, VU - 620, 2270, VU), watch_tower),
    # intro_guild_trophy_room: the room seen from inside, in its coordinates
    "hill_guild_banner_blue": Piece((0, 0, 58, 158), trophy_banner((55, 76, 124))),
    "hill_guild_banner_red": Piece((0, 0, 58, 158), trophy_banner((126, 49, 44))),
    "hill_guild_register": Piece((214, 308, 289, 336), trophy_register),
    "hill_guild_counter": Piece((175, 333, 306, 384), trophy_counter),
    "hill_guild_coat_stand": Piece((350, 282, 401, 384), trophy_coat_stand),
    "hill_guild_ceiling_rug": Piece((698, 64, 1003, 74), trophy_ceiling_rug),
    "hill_guild_tankard": Piece((835, 111, 860, 130), trophy_tankard),
    "hill_guild_ceiling_table": Piece((768, 67, 928, 114), trophy_ceiling_table),
    "hill_guild_chandelier": Piece((603, 300, 678, 381), trophy_chandelier, px=4, frames=10, frame_ms=90, ink=INK,
                                   body=(605, 300, 675.25, 378.25)),
    "hill_guild_helmet_display": Piece((732, 234, 787, 292), trophy_helmet_display),
    "hill_guild_cloud_jar": Piece((915, 244, 945, 287), trophy_cloud_jar, px=6, frames=16, frame_ms=140, ink=INK),
    "hill_guild_chair": Piece((0, 0, 33, 62), guild_chair),
    "hill_guild_trophy_room": Piece((32, TROPHY_CEILING, 1248, TROPHY_FLOOR), trophy_room),
})


def _ground_at_the_floor(draw, ground):
    """A piece stands on its room's ground: doors and lamps on it."""

    def drawn(c, k, *t):
        k.ground = ground
        draw(c, k, *t)

    return drawn



def wild_grass(c, _, part=None):
    """Paint the shared botanical components or one complete component."""
    draw_layers(c, wild_parts, part)


#: Walls and rooms behind the houses. They have no contour.
BACKDROPS = {name for name in PIECES if name.startswith((
    "hill_village_terrace_", "hobford_gate_viaduct", "hill_guild_trophy_room", "workshop_rear_wall", "hill_salt_"))}
#: Art that rooms draw larger than its frame. The factor keeps its samples.
ENLARGED = {"hill_oil_crate": 1.5, "hill_battery_crate": 1.5, "hill_mill_flour_sack": 1.75,
            "hill_guild_cloud_jar": 1.5, "hill_guild_tankard": 1.25}


def _published(name, p):
    drawn = _ground_at_the_floor(p.draw, UPPER if p.frame[3] == UPPER else G)
    if p.sever_parts or p.frames > 1:
        return replace(p, draw=drawn)
    return Piece.foreground(p.frame, drawn, enlarged=ENLARGED.get(name, 1), ink=0.0 if name in BACKDROPS else INK,
                            traits=p.traits, contacts=p.contacts)


PIECES = {name: _published(name, p) for name, p in PIECES.items()}

# Things that move. Each is apart from the still art that it stands on.
PIECES.update({
    "hill_mill_wheel": Piece(MILL_WHEEL, mill_wheel, px=3, frames=12, frame_ms=95, ink=INK),
    "hill_mill_wheel_water": Piece(MILL_WATER, mill_wheel_water, px=3, frames=12, frame_ms=95),
    "hill_chimney_smoke": Piece((0, 0, 60, 110), chimney_smoke, px=2.5, frames=18, frame_ms=110),
    "hill_tower_pennant": Piece((0, 0, 40, 24), tower_pennant, px=4, frames=10, frame_ms=90, ink=INK),
})

PIECES["hill_wild_grass_tuft"] = Piece((0, 0, 44, 38), wild_grass, px=4, sever_parts=9, sever_anchors=layer_anchors(wild_parts))

TARGETS = targets(PIECES, PAL)


# Opt-in source preview adapter for scene authoring. Publication stays unchanged.
SCENE_ASSETS = {name: {'size': (int(piece.frame[2]-piece.frame[0]), int(piece.frame[3]-piece.frame[1]))}
                for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    from ._district_props import draw
    if row != 'idle' or index != 0 or density not in (1, 2, 3):
        raise ValueError('Hill village prop has one idle frame and source density 1-3')
    piece = PIECES[target]
    return draw(target, replace(piece, px=float(density)), PAL), SCENE_ASSETS[target]['size']


__all__ = ["PAL", "PIECES", "TARGETS", "SCENE_ASSETS", "source_frame"]
