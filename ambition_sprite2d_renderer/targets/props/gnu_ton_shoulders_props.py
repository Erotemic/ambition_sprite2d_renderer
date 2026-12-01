"""GNU-ton's arena (`gnu_ton_shoulders`, the Science dimension): the space
apple trees his apple rain falls from (Jon, 2026-11-12: "space apple trees
with apples on them").

Each tree grows on an island of earth that floats in the hall, and the
island's top is a real one-way platform of the room (Jon, 2026-11-21: "the
apple trees in the background should be on real floating platforms. I like
the earth and roots coming out of them"). The island is soil over earth over
a tip of rock, its roots hanging out of its underside, and a crystal in its
rock holds it up; a few crumbs of it float under it. The apples the player
can take are not drawn here: they are the room's own apples
(`GroundItem`, `hang_seconds`), which hang under each crown, ripen, fall and
grow again. A few drawn ones stay high in the crown.

Drawn in room coordinates (`_district_props`) on the room's numbers: the
floor at y 1248, the low one-way ledges at y 1120 (x 176..336 and
2480..2640), and the giant's back near y 788. The outer islands step up from
the low ledges (128 over them); the middle one is over the giant's back,
reached by standing on his shoulders.

- `shoulders_apple_tree_west`, `_middle`, `_east`: one island and tree each.

Animations: ``idle``, 1 frame each. No drop shadows: form shade on a
thing's own faces only.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import mix
from ...core.curves import bezier, catmull_rom_path
from .gnu_ton_orchard_props import paint_apple_tree
from .orbital_station import AMBER, CYAN, HULL, HULL_LIGHT, STEEL_DARK

PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}

ROCK = (92, 84, 110)
ROCK_DARK = (58, 52, 74)
ROCK_LIGHT = (150, 140, 170)
SOIL = (62, 44, 32)
EARTH = (112, 80, 56)
EARTH_DARK = (78, 54, 38)
EARTH_LIGHT = (150, 112, 78)
PEBBLE = (168, 150, 132)
GRASS = (96, 168, 92)
GRASS_LIGHT = (156, 214, 120)
GRASS_DARK = (58, 112, 64)
ROOT = (128, 98, 72)
ROOT_DARK = (84, 62, 46)
ROOT_LIGHT = (176, 142, 108)

#: Each tree: its island's middle x, the y of its top (the one-way row the
#: room places there), its half width (the row's), and its crown's half
#: width and half height. The row's ends are on the 16 px grid.
TREES = {
    "shoulders_apple_tree_west": (464.0, 992.0, 112.0, 92.0, 58.0),
    "shoulders_apple_tree_middle": (1472.0, 656.0, 128.0, 104.0, 64.0),
    "shoulders_apple_tree_east": (2368.0, 992.0, 112.0, 88.0, 56.0),
}
#: The trunk's height over the island's top.
TRUNK = 96.0

# Visible placement extents of the existing LDtk props, measured relative
# to each platform centre. These control real crown/root extremities;
# changing the measured body box would rescale the grass platform in-game.
_PLACED_EXTREMA = (
    (-114, -195.5, 118.5, 177),
    (-135.5, -208, 130, 183.5),
    (-118.5, -190, 115, 166.5),
)


# Each outline is in units of island half-width and depth, keeping the
# two platform ends fixed. The broken underside varies between the islands.
_PROFILES = (
    [(-1,0),(1,0),(.97,.14),(.82,.27),(.86,.36),(.61,.52),(.46,.53),
     (.31,.76),(.08,.99),(-.15,.94),(-.35,.78),(-.37,.66),(-.62,.57),
     (-.78,.32),(-.91,.27)],
    [(-1,0),(1,0),(.95,.21),(.73,.32),(.77,.43),(.49,.53),(.33,.75),
     (.14,.81),(-.04,1),(-.23,.87),(-.45,.8),(-.48,.59),(-.73,.52),
     (-.84,.32),(-.98,.2)],
    [(-1,0),(1,0),(.98,.13),(.83,.2),(.79,.39),(.55,.48),(.45,.68),
     (.26,.95),(.05,.85),(-.11,1),(-.24,.82),(-.5,.71),(-.57,.55),
     (-.8,.47),(-.9,.23)],
)


def _root(c, start, end, width, bend, rng, fork_side=None):
    """A curved, tapered root with attached, independently tapered forks."""
    x,y=start; ex,ey=end
    dy=ey-y
    pts=bezier(start,(x+bend,y+dy*.3),(ex-bend*.7,y+dy*.68),end,n=20)

    def taper(points, radius, colour):
        left,right=[],[]
        for i,(px,py) in enumerate(points):
            a,b=points[max(0,i-1)],points[min(i+1,len(points)-1)]
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=math.hypot(dx,dy) or 1
            r=max(.18,radius*(1-i/(len(points)-1))**1.1)
            nx,ny=-dy/length,dx/length
            left.append((px+nx*r,py+ny*r));right.append((px-nx*r,py-ny*r))
        c.put(c.mask(lambda p:p.poly(left+right[::-1])),colour)
        c.put(c.mask(lambda p:p.poly(points+right[::-1])),ROOT_DARK,.7)

    taper(pts,width,ROOT)
    # The highlight follows the same root, disappearing toward the fine tip.
    c.put(c.mask(lambda p:p.line([(px-width*.25,py) for px,py in pts[:9]],max(.45,width*.28))),ROOT_LIGHT,.8)
    for j,i in enumerate((6,12,15)):
        bx,by=pts[i];side=(-1 if j%2 else 1)*rng.choice((-1,1))
        if fork_side is not None:
            side=fork_side
        reach=rng.uniform(10,20)*(1-j*.18)
        fork=bezier((bx,by),(bx+side*reach*.45,by+3),
                    (bx+side*reach*.88,by+reach*.55),
                    (bx+side*reach,by+reach*1.15),n=12)
        taper(fork,width*(.42-j*.095),ROOT)


def island(c, cx, top, half, seed, variant):
    """An exposed cross section of a soil-covered floating rock.

    The grass lip remains on the authored one-way platform. All roots
    start inside its earth, and all rock shading is clipped to the body.
    """
    rng=c.rand(seed,"island"); depth=half*.95
    def at(u,v):return (cx+u*half,top+v*depth)
    def poly(points,colour,mask=None,opacity=1):
        m=c.mask(lambda p:p.poly([at(*v) for v in points]))
        c.put(m if mask is None else m*mask,colour,opacity)
    def path(points,width,colour,mask=None,opacity=1):
        m=c.mask(lambda p:p.line([at(*v) for v in points],width))
        c.put(m if mask is None else m*mask,colour,opacity)
    profile=_PROFILES[variant]
    left,_,right,low=_PLACED_EXTREMA[variant]
    # Larger roots emerge from the dirt lip and fractured underside, not
    # from a guessed invisible cone. Leave some air between their branches.
    for i,(u,v) in enumerate([(-.79,.23),(-.53,.43),(-.33,.55),(.04,.57),(.35,.45),(.61,.30),(.78,.18)]):
        u+=rng.uniform(-.035,.035)
        start=at(u,v)
        end=at(u+rng.uniform(-.13,.13),min(1.66,v+rng.uniform(.64,1.02)))
        width=rng.uniform(2.3,3.6) if i in (1,2,4,5) else rng.uniform(1.6,2.3)
        bend=rng.uniform(-15,15);fork_side=None
        if i==3:
            end=(end[0],top+low)
        if i==0 and variant in (1,2):
            end=(cx+left+.25,top+depth*.83);bend=-9;fork_side=1
        if i==6 and variant==0:
            end=(cx+right,top+depth*.85);bend=9;fork_side=-1
        _root(c,start,end,width,bend,rng,fork_side=fork_side)
    body=c.mask(lambda p:p.poly([at(*v) for v in profile]))
    c.put(body,ROCK_DARK)
    # Layered rock planes share actual fracture edges. No artificial side
    # extrusion: these are exposed surfaces within the original silhouette.
    poly([(-1,.36),(-.47,.42),(-.28,.57),(-.38,.76),(-.07,1.08),(-1,1.08)],ROCK,body)
    poly([(-.47,.42),(-.02,.49),(.19,.65),(-.07,.82),(-.38,.76),(-.28,.57)],ROCK_LIGHT,body,.74)
    poly([(-.07,.82),(.19,.65),(.44,.57),(.58,.8),(.05,1.13),(-.38,1.05)],ROCK,body)
    poly([(.19,.65),(.21,.39),(.64,.42),(.44,.57)],(118,108,137),body)
    poly([(.44,.57),(.74,.43),(1,.47),(1,1.1),(.58,.8)],(71,64,92),body)
    for points in [[(-.85,.49),(-.68,.53),(-.62,.65)], [(-.28,.57),(-.16,.68),(-.23,.72),(-.07,.82)],
                   [(.19,.65),(.34,.68),(.37,.81),(.52,.86)],[(.08,.9),(.22,.94),(.26,1.1)]]:
        path(points,1.45,ROCK_DARK,body)
        path([(u,v-.018) for u,v in points],.7,ROCK_LIGHT,body,.5)
    # Wavy strata run across the cut face instead of vertically streaked
    # noise. The upper band is humus, the lower one clay-rich earth.
    boundary=[(-1.04,.32),(-.82,.43),(-.59,.38),(-.34,.49),(-.12,.44),
              (.14,.5),(.4,.41),(.62,.43),(.87,.3),(1.04,.34)]
    boundary=[(u,v+rng.uniform(-.035,.035)) for u,v in boundary]
    seam=catmull_rom_path(boundary,steps=5,closed=False)
    earth=c.mask(lambda p:p.poly([at(-1.05,0),at(1.05,0)]+[at(*v) for v in reversed(seam)]))*body
    c.put(earth,EARTH)
    clay=[(-1,.22),(-.78,.26),(-.58,.21),(-.28,.33),(-.08,.25),(.18,.33),(.44,.25),(.7,.22),(1,.14)]
    clay=catmull_rom_path(clay,steps=5,closed=False)
    poly(clay+list(reversed(seam)),EARTH_DARK,earth,.65)
    path(seam,2.0,ROCK_LIGHT,body,.63)
    # Broken-up clods and angular inclusions, all set into the dirt face.
    for colour,count,lo,hi in [(EARTH_LIGHT,18,.09,.36),(EARTH_DARK,23,.08,.43),(PEBBLE,11,.13,.43)]:
        shapes=[]
        for _ in range(count):
            u=rng.uniform(-.86,.86);v=rng.uniform(lo,hi)
            r=rng.uniform(.014,.045);h=r*rng.uniform(.45,.83)
            shapes.append([at(u-r,v),(at(u-r*.32,v-h)),at(u+r*.55,v-h*.65),at(u+r,v+.2*h),at(u+r*.2,v+h)])
        c.put(earth*c.mask(lambda p:[p.poly(q) for q in shapes]),colour,.78)
    # Exposed woody roots connect the topsoil and the hanging tangle.
    for side in (-1,1):
        for j in range(2):
            u=side*(.35+j*.34)
            _root(c,at(u,.035+j*.045),at(u+side*.095,.54+j*.11),2.9-j*.85,side*13,rng)
    # Crystal grows out of a fracture, with angular mineral facets and
    # local reflected cyan on the surrounding rock (not detached halos).
    gu,gv=(.02,.73) if variant!=2 else (.17,.72)
    gx,gy=at(gu,gv)
    c.light(body*c.mask(lambda p:p.ellipse(gx,gy,24,22),blur=5),CYAN,.32)
    for dx,dy,h,w in [(-9,4,13,5.2),(9,6,12,4.5),(0,2,25,8)]:
        x,y=gx+dx,gy+dy
        outline=[(x-w,y+6),(x-w,y-h*.44),(x+w*.15,y-h),(x+w,y-h*.46),(x+w*.72,y+5),(x,y+8)]
        c.put(c.mask(lambda p:p.poly(outline)),(30,93,116))
        c.put(c.mask(lambda p:p.poly([(x-w+1,y-h*.42),(x+w*.15,y-h+1),(x,y-h*.29),(x,y+6),(x-w+1,y+4)])),CYAN)
        c.put(c.mask(lambda p:p.poly([(x+w*.15,y-h+1),(x+w-1,y-h*.46),(x+w*.68,y+4),(x,y+6),(x,y-h*.29)])),(64,157,189))
        c.put(c.mask(lambda p:p.line([(x+w*.15,y-h+2),(x,y-h*.29),(x,y+5)],.8)),(202,251,245))
    # The grass and soil cover the top of every exposed root. The horizontal
    # walking surface spans precisely cx-half..cx+half as before.
    lip=[(cx-half,top-1),(cx+half,top-1),(cx+half*.97,top+9),(cx-half*.97,top+9)]
    c.put(c.mask(lambda p:p.poly(lip)),SOIL)
    c.put(c.mask(lambda p:p.rect(cx-half,top-4,cx+half,top+2)),GRASS)
    edge=[(cx-half,top+1)]+[(cx-half+i*half/12,top+rng.uniform(2,6)) for i in range(1,24)]+[(cx+half,top+1)]
    c.put(c.mask(lambda p:p.poly([(cx-half,top-1),(cx+half,top-1)]+edge[::-1])),GRASS_DARK)
    c.put(c.mask(lambda p:p.rect(cx-half,top-4,cx+half,top-2)),GRASS_LIGHT,.8)
    blades=[[],[],[]]
    for i in range(int(half*2/4)):
        x=cx-half+2+i*4+rng.uniform(-.75,.75);h=rng.uniform(3,9);lean=rng.uniform(-3.5,3.5)
        blades[i%3].append([(x-1.3,top-2),(x+lean*.6-1,top-2-h*.65),(x+lean,top-2-h),(x+lean*.4+1,top-2-h*.4),(x+1.3,top-2)])
    for colour,group in zip((GRASS_DARK,GRASS,GRASS_LIGHT),blades):
        c.put(c.mask(lambda p:[p.poly(q) for q in group]),colour)
    for side in (-1,1):
        x=cx+side*half
        reach=3 if side==1 and variant==2 else 2
        c.put(c.mask(lambda p:p.poly([(x-side*8,top-3),(x+side*reach,top-2),(x+side*1,top+8),(x-side*4,top+4)])),GRASS_DARK)
    # Loose chunks, each with a lit face and fractured edge. The suspension
    # effect belongs to the rock and does not require a painted shadow.
    for i in range(4):
        x,y=at(rng.uniform(-.42,.42),rng.uniform(1.14,1.49));r=rng.uniform(3,7)
        q=[(x-r,y-r*.1),(x-r*.3,y-r*.83),(x+r*.55,y-r*.65),(x+r,y+r*.2),(x+r*.1,y+r*.78)]
        c.put(c.mask(lambda p:p.poly(q)),ROCK_DARK)
        c.put(c.mask(lambda p:p.poly([q[0],q[1],q[2],(x+r*.25,y),(x-r*.3,y+r*.4)])),EARTH if i%2 else ROCK)
        c.put(c.mask(lambda p:p.line([q[0],q[1],q[2]],.9)),EARTH_LIGHT if i%2 else ROCK_LIGHT)


def apple_tree(name):
    cx,top,half,crown_rx,crown_ry=TREES[name]
    variant=list(TREES).index(name)

    def draw(c,k):
        island(c,cx,top,half,name,variant)
        # The canopy retains its room-space centre; keep permanent fruit
        # above the separate GroundItem apples. The middle tree's original
        # circular crown clipped against the frame's top; the new outline
        # meets it tangentially instead of extending outside the frame.
        cy=top-TRUNK-crown_ry*.55
        rx=crown_rx*(1.13 if variant==0 else 1.08 if variant==1 else 1.10)
        ry=crown_ry*1.03
        crown_tip=top+_PLACED_EXTREMA[variant][1]
        paint_apple_tree(c,False,(cx-rx,cx+rx,crown_tip,cy+ry,top-3),name,
                         root_x=cx,fruit=((23,27),(43,18),(63,29),(78,36)),
                         alternate_profile=variant==1,mirror=variant==2)

    return draw

def _frame(name):
    cx, top, half, crown_rx, crown_ry = TREES[name]
    reach = max(crown_rx * 1.1, half + 26)
    crown_top = top - TRUNK - crown_ry * 0.55 - crown_ry - 12
    # On whole units, so the canvas is a whole number of pixels.
    return (math.floor(cx - reach), math.floor(crown_top), math.ceil(cx + reach), math.ceil(top + half * 0.95 + 150))


PIECES: Dict[str, Piece] = {name: Piece(_frame(name), apple_tree(name)) for name in TREES}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
