"""Static mathematical mountain elevations and their exact XY solid outlines.

World units are integers on the 16-unit collision grid. The art uses half
resolution, with a 16-pixel transparent margin. No terrain mesh is needed.
"""
from functools import partial
from math import sin, pi
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask
from ._math_fracture_surface import chipped_contour, fracture_face, exposed_cap, mix

GRID = 16
SCALE = 2
PAD = 16
BOTTOM = -192
STEP = 48
# A piecewise linear envelope with broad plateaus. Add a finite Takagi sum
# on each nonflat interval. The samples, not the smooth curve, are solid.
KNOTS = ((0, 0), (10, 320), (16, 544), (20, 544), (30, 960),
         (36, 1152), (40, 1152), (47, 864), (52, 1056), (55, 1056),
         (66, 480), (71, 480), (80, 0))


def takagi(t, terms=4):
    return sum(abs(2**n*t-round(2**n*t))/2**n for n in range(terms))


def profile():
    heights = []
    for (a, y), (b, z) in zip(KNOTS, KNOTS[1:]):
        amp = min(96, (b-a)*max(0, 60-abs(z-y)/(b-a))/4) if y != z else 0
        for i in range(a, b):
            t = (i-a)/(b-a)
            heights.append(GRID*round((y+(z-y)*t+amp*takagi(t))/GRID))
    heights.append(KNOTS[-1][1])
    return tuple(heights)


HEIGHTS = profile()
# Each strip is [left, right, top, bottom], Y up.
# Each pair keeps its original span. Move the internal boundary on the
# collision grid to make short steps and broad terraces.
def ridge_rects():
    x=0
    rects=[]
    for i,y in enumerate(HEIGHTS):
        shift=(16,-16,0,16,0,-16)[(i//2)%6]
        width=STEP+(shift if i%2==0 else -shift)
        if i==len(HEIGHTS)-1:
            width=STEP
        rects.append((x,x+width,y,BOTTOM))
        x+=width
    return tuple(rects)

RIDGE = ridge_rects()
RIDGE_CHUNKS = tuple(RIDGE[i:i+10] for i in range(0, len(RIDGE), 10))
# An upper route crosses the saddle. The deck stays above the lower path.
# Rear-plane support rock is separate from the collision rectangles.
RIDGE_BRIDGE = ((2144,2192,1104,1072),(2192,2256,1120,1072),
                (2256,2336,1120,1088),(2336,2400,1104,1072),
                (2400,2432,1088,1072))
RIDGE_BRIDGE_SUPPORT = ((2128,2176,1104,880),(2176,2208,1104,1024),
                        (2208,2352,1120,1088),(2352,2400,1104,1024),
                        (2400,2448,1104,880))
# The gorge has a floor passage, two walls, and a set of solid masses.
GORGE_FLOOR = (-256, 2080, 0, BOTTOM)
TUNNEL_CEILING = 144
# The outer shoulders rise in steps to the two rim plateaus. The lower
# tunnel remains open beneath the mountain on both sides.
LEFT_WALL = tuple((a,b,y,TUNNEL_CEILING) for a,b,y in (
    (0,80,704),(80,160,768),(160,256,832),(256,336,896),
    (336,432,960),(432,512,1024),(512,608,1088),(608,704,1088)))
RIGHT_WALL = tuple((a,b,y,TUNNEL_CEILING) for a,b,y in (
    (1056,1248,1088),(1248,1360,1088),(1360,1456,1024),
    (1456,1552,960),(1552,1648,896),(1648,1744,832),(1744,1824,768)))
# Each terrace is a group of contiguous strips. The root is thick and
# the outer tip is thin. The exposed walking surface has variable width.
def wall_terrace(side, tip, top, root_depth, tip_depth, tip_drop=0):
    wall = 704 if side == 'left' else 1056
    width = abs(tip-wall)
    assert side in ('left','right') and width>=3*GRID and width%GRID==0
    root = width//GRID//3*GRID
    middle = width//GRID//3*GRID
    if side == 'left':
        return ((wall,wall+root,top,top-root_depth),
                (wall+root,tip-middle,top,top-((root_depth+tip_depth)//(2*GRID))*GRID),
                (tip-middle,tip,top-tip_drop,top-tip_drop-tip_depth))
    return ((tip,tip+middle,top-tip_drop,top-tip_drop-tip_depth),
            (tip+middle,wall-root,top,top-((root_depth+tip_depth)//(2*GRID))*GRID),
            (wall-root,wall,top,top-root_depth))


# Local stone colors and silhouettes remain independent of camera depth.
# The two middle branches meet at the floating Cantor knot.
GORGE_MASSES = {
    'foot': ((752,832,48,0),(832,896,96,0),(896,944,48,0)),
    'west_step': wall_terrace('left',816,160,32,16),
    'west_turn': wall_terrace('left',784,208,64,32),
    'east_bench': wall_terrace('right',848,272,96,32),
    'east_turn': wall_terrace('right',928,320,64,32),
    'west_bench': wall_terrace('left',880,384,64,32),
    'east_notch': wall_terrace('right',928,432,64,32),
    'west_crossing': wall_terrace('left',864,496,80,32),
    'west_branch': wall_terrace('left',832,560,64,32),
    'east_branch': wall_terrace('right',928,560,64,16),
    'west_branch_tip': wall_terrace('left',800,624,64,32),
    'east_branch_tip': wall_terrace('right',992,624,64,16),
    'cantor_knot': ((848,880,672,640),(880,928,688,640),(928,960,672,640)),
    'west_upper': wall_terrace('left',800,752,80,32),
    'west_upper_turn': wall_terrace('left',752,800,64,16),
    'east_upper_bench': wall_terrace('right',816,864,96,32),
    'east_upper_turn': wall_terrace('right',912,912,80,48),
    'west_last': wall_terrace('left',848,976,64,32),
    'west_exit': wall_terrace('left',800,1024,64,32),
    'east_exit': wall_terrace('right',928,1024,80,48),
}
GORGE_ROUTES = {
    'west_branch': ('foot','west_step','west_turn','east_bench','east_turn',
                    'west_bench','east_notch','west_crossing','west_branch',
                    'west_branch_tip','cantor_knot','west_upper','west_upper_turn',
                    'east_upper_bench','east_upper_turn','west_last','west_exit'),
    'east_branch': ('foot','west_step','west_turn','east_bench','east_turn',
                    'west_bench','east_notch','west_crossing','east_branch',
                    'east_branch_tip','cantor_knot','west_upper','west_upper_turn',
                    'east_upper_bench','east_upper_turn','west_last','east_exit'),
}
LEDGES = tuple(rect for rects in GORGE_MASSES.values() for rect in rects)



def bounds(rects):
    return min(r[0] for r in rects), max(r[1] for r in rects), max(r[2] for r in rects), min(r[3] for r in rects)


def frame_size(rects):
    a,b,t,d = bounds(rects)
    return ((b-a)//SCALE+2*PAD, (t-d)//SCALE+2*PAD)


def cantor_intervals(depth):
    intervals = [(0., 1.)]
    for _ in range(depth):
        intervals = [(a, a+(b-a)/3) for a,b in intervals]+[(b-(b-a)/3,b) for a,b in intervals]
    return sorted(intervals)


def rock(c, rects, theme='ridge'):
    """Paint weathered rock and retain the exact walkable step coordinates."""
    left,right,top,bottom = bounds(rects)
    def p(x,y): return (PAD+(x-left)/SCALE, PAD+(top-y)/SCALE)
    crest = [q for a,b,y,_ in rects for q in ((a,y),(b,y))]
    original=crest+[(right,bottom),(left,bottom)]
    vertices=[p(x,y) for x,y in original]
    colors=('#3b505b','#667e85','#94aaa6','#c3cbb0') if theme=='ridge' else ('#4e435b','#786985','#a396b0','#cdbfcb')
    # Preserve every top edge and every exterior join. A single tile can
    # be cropped and repeated; do not carve a gap at its end.
    if len(rects)>1:
        preserve=[i for i,(a,b) in enumerate(zip(original,original[1:]+original[:1]))
                  if b[0]>a[0] or a[0]==b[0] and a[0] in (left,right)]
        if theme=='ridge':
            preserve.append(len(vertices)-2)
        outline=chipped_contour(vertices,322+left,amplitude=4.8,preserve=preserve,inward=True)
    else:
        outline=vertices
    fracture_face(c,outline,colors,465 if theme=='ridge' else 533,step=42,
                  origin=(left/SCALE-PAD,-top/SCALE-PAD),edge=False)
    layer=Canvas(c.size,super_scale=c.s)
    for a,b,y,_ in rects:
        exposed_cap(c,layer,p(a,y),p(b,y),colors,487+a,4.5)
    if theme=='gorge':
        # The inlaid Cantor sets remain legible as inclusions in the rock.
        for j in range(4):
            y=210+j*224
            for depth in (1,2,3):
                for a,b in cantor_intervals(depth):
                    for k in range(left//528-1,right//528+2):
                        x=k*528
                        layer.line([p(x+a*528,y+depth*22),p(x+b*528,y+depth*22)],
                                   mix(colors[2],colors[3],.36),1.8 if depth==1 else .9)
    # Broken ribs mark the near edge of the canyon wall. Keep its physical
    # connection to every ledge; all the variation is inside the face.
    if theme=='gorge' and len(rects)>1:
        x=right if left==0 else left
        direction=-1 if x==right else 1
        rng=Random(661+left)
        for y in range(bottom+12,top,48):
            w=rng.uniform(8,28)
            layer.poly([p(x,y),p(x+direction*w,y+9),
                        p(x+direction*w*.48,y+32),p(x,y+39)],
                       mix(colors[0],colors[1],.42),None)
            layer.line([p(x+direction*w,y+9),p(x+direction*w*.48,y+32)],colors[2],.75)
    clipped(c,layer,contour_mask(c,outline))


def terrace_rock(c, rects, theme='gorge'):
    """Paint the union of contiguous strips with one outer contour."""
    left,right,top,bottom=bounds(rects)
    def p(x,y):
        return (PAD+(x-left)/SCALE,PAD+(top-y)/SCALE)
    upper=[q for a,b,t,d in rects for q in ((a,t),(b,t))]
    lower=[q for a,b,t,d in reversed(rects) for q in ((b,d),(a,d))]
    # Remove adjacent equal vertices. Clip the texture to one solid face.
    def dedup(points):
        return [p(*q) for i,q in enumerate(points) if i==0 or q!=points[i-1]]
    upper,lower=dedup(upper),dedup(lower)
    vertices=upper+lower
    preserve=tuple(range(len(upper)))+(len(vertices)-1,)
    outline=chipped_contour(vertices,840+left+top,amplitude=4,preserve=preserve,inward=True)
    colors=('#3b505b','#667e85','#94aaa6','#c3cbb0') if theme=='ridge' else ('#4e435b','#786985','#a396b0','#cdbfcb')
    fracture_face(c,outline,colors,465 if theme=='ridge' else 533,step=29,origin=(left/SCALE-PAD,-top/SCALE-PAD))
    layer=Canvas(c.size,super_scale=c.s)
    for a,b,t,d in rects:
        exposed_cap(c,layer,p(a,t),p(b,t),colors,487+a+t,4.5)
    clipped(c,layer,contour_mask(c,outline))


def shelf(c, width):
    """Retain the exact top. Give the shallow ledge a fractured underside."""
    a,b,t,d = PAD,PAD+width//SCALE,PAD,PAD+16
    raw=[(a,t),(b,t),(b,d),(a,d)]
    # The ends still reach the wall. A narrow taper breaks the lower edge.
    outline=chipped_contour(raw,600+width,amplitude=3.2,preserve=(0,1,3),inward=True)
    colors=('#4d415b','#796a86','#a194ad','#d0c2ce')
    fracture_face(c,outline,colors,600+width,step=15)
    layer=Canvas(c.size,super_scale=c.s)
    exposed_cap(c,layer,(a,t),(b,t),colors,width,3.2)
    clipped(c,layer,contour_mask(c,outline))


def distant_fractal(c, variant):
    w,h=c.size; foot=h-PAD
    def point(i):
        t=i/384
        envelope=sin(pi*t)**.72
        y=envelope*(.28+.63*takagi(t+(variant*.17),7)+.19*sin((4+variant)*pi*t)**2)
        return (PAD+(w-2*PAD)*t,foot-(h-2*PAD)*y)
    crest=[point(i) for i in range(385)]
    colors=('#637e94','#829ba8','#a4b7bd','#c0ced0') if variant==0 else ('#77748c','#918ca4','#aea9bb','#c4c0cd')
    outline=crest+[(w-PAD,foot),(PAD,foot)]
    fracture_face(c,outline,colors,772+variant,step=73,edge=False)
    # Subtle folded layers follow the fractal silhouette. No bright border.
    layer=Canvas(c.size,super_scale=c.s)
    for j in (1,2):
        line=[(x,y+(foot-y)*j/4) for x,y in crest]
        layer.line(line,mix(colors[1],colors[2],.35),1.7)
    clipped(c,layer,contour_mask(c,outline))


def pascal_crystal(c):
    # Pascal's triangle mod 2: the odd coefficients are the Sierpinski set.
    w,h=c.size; n=16; side=(w-40)/n; height=(h-40)/n
    for r in range(n):
        for k in range(r+1):
            if k & ~r: continue
            x=w/2+(k-r/2)*side; y=20+r*height
            c.poly([(x,y),(x+side*.47,y+height*.9),(x-side*.47,y+height*.9)],
                   ('#81a6b0','#9ebcc0','#c1d6ce')[(r+k)%3],'#e0e2d1',1)


ART={}
# Each card is an independently publishable static sprite. Use the same
# world rectangles in the scene recipe and in the collision proposal.
TERRAIN={}
for i,rects in enumerate(RIDGE_CHUNKS):
    TERRAIN[f'ridge_{i:02}']=rects
for name,rects in (('gorge_left',LEFT_WALL),('gorge_right',RIGHT_WALL),('gorge_floor',((0, 384, 0, BOTTOM),)),('ridge_approach',((0,384,0,BOTTOM),))):
    TERRAIN[name]=rects
for name,rects in TERRAIN.items():
    ART['math_mountain_'+name]=flat_art(frame_size(rects),partial(rock,rects=rects,theme='ridge' if name.startswith('ridge') else 'gorge'))
for name,rects in (('ridge_bridge',RIDGE_BRIDGE),('ridge_bridge_support',RIDGE_BRIDGE_SUPPORT)):
    TERRAIN[name]=rects
    ART['math_mountain_'+name]=flat_art(frame_size(rects),partial(terrace_rock,rects=rects,theme='ridge'))
for name,rects in GORGE_MASSES.items():
    ART['math_mountain_gorge_mass_'+name]=flat_art(frame_size(rects),partial(terrace_rock,rects=rects))
for width in (112,128,160,176):
    ART[f'math_mountain_shelf_{width}']=flat_art((width//2+2*PAD,16+2*PAD),partial(shelf,width=width))
for i in range(2):
    ART[f'math_mountain_far_{i}']=flat_art((880,460),partial(distant_fractal,variant=i))
ART['math_mountain_pascal_crystal']=flat_art((350,310),pascal_crystal)
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART)
