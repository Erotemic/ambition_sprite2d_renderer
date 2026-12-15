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
RIDGE = tuple((i*STEP, (i+1)*STEP, y, BOTTOM) for i, y in enumerate(HEIGHTS))
RIDGE_CHUNKS = tuple(RIDGE[i:i+10] for i in range(0, len(RIDGE), 10))
# Canyon walls and ledges. The open gap between opposing shelves is 48-64
# units; the route changes sides every 64 units of height.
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
LEDGES = tuple((704, (864, 880, 880, 864)[i%4], 64*(i+1), 64*(i+1)-32)
               if i%2 == 0 else
               ((928, 928, 944, 928)[i%4], 1056, 64*(i+1), 64*(i+1)-32)
               for i in range(16))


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
for width in sorted({112, *(b-a for a,b,_,_ in LEDGES)}):
    ART[f'math_mountain_shelf_{width}']=flat_art((width//2+2*PAD,16+2*PAD),partial(shelf,width=width))
for i in range(2):
    ART[f'math_mountain_far_{i}']=flat_art((880,460),partial(distant_fractal,variant=i))
ART['math_mountain_pascal_crystal']=flat_art((350,310),pascal_crystal)
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART)
