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
    """Paint a contiguous stepped elevation; clip all detail to its solid."""
    left,right,top,bottom = bounds(rects)
    def p(x,y): return (PAD+(x-left)/SCALE, PAD+(top-y)/SCALE)
    def poly(points, col): c.poly([p(x,y) for x,y in points], col, None)
    crest = [q for a,b,y,_ in rects for q in ((a,y),(b,y))]
    outline = crest+[(right,bottom),(left,bottom)]
    palette = (('#657a83','#819698','#9aadaa','#b6c5b5','#d4d8c5','#4c626e') if theme=='ridge' else
               ('#766d8c','#91849f','#a89bb1','#c1b3c3','#e1d5ce','#514c70'))
    poly(outline,palette[0])
    # Faceted geology uses a world-space triangulation. The lattice is
    # jittered deterministically, so neighboring cards share the same rock
    # structure at their boundaries. All facets are clipped to the profile.
    d = Canvas(c.size, super_scale=c.s)
    def line(points,col,width=1): d.line([p(x,y) for x,y in points],col,width)
    def fill(points,col): d.poly([p(x,y) for x,y in points],col,None)
    def vertex(i,j):
        rng=Random(137*i+827*j+1931)
        return (i*136+rng.uniform(-35,35),j*152+rng.uniform(-45,45))
    facets=(('#657a83','#6e848b','#788e91','#83989a','#5c727d') if theme=='ridge' else
            ('#766d8c','#807692','#8a7e9b','#9487a2','#6c6384'))
    for i in range(left//136-2,right//136+2):
        for j in range(bottom//152-2,top//152+2):
            a,b,e,f=vertex(i,j),vertex(i+1,j),vertex(i+1,j+1),vertex(i,j+1)
            rng=Random(i*1277+j*1237+712)
            fill([a,b,e],rng.choice(facets));fill([a,e,f],rng.choice(facets))
            if rng.random()<.38:line([a,e],palette[5],.65)
    # Continuous tilted sediment bands cross the facets. Use different
    # thicknesses and angles, rather than a repeated vertical stripe.
    xs = list(range(left,right+1,16))
    if xs[-1]!=right: xs.append(right)
    for j,y0 in enumerate(range(BOTTOM-320,1400,116)):
        def y(x): return y0+.047*x+26*sin(x/200+j*.57)+10*sin(x/67+j)
        edge=[(x,y(x)) for x in xs]
        thickness=(12,23,8,35)[j%4]
        fill(edge+[(x,y(x)-thickness) for x in reversed(xs)],palette[1 if j%3 else 2])
        line(edge,palette[3],1.05)
        line([(x,y(x)-thickness) for x in xs],palette[5],.65)
    if theme=='gorge':
        # Three generations of Cantor bands cut across the cliff face.
        for j in range(4):
            y=210+j*224
            for depth in (1,2,3):
                for a,b in cantor_intervals(depth):
                    # Repeated in 528-unit local panels. The dark intervals
                    # are mineral seams, not holes or collision cutouts.
                    for k in range(left//528-1,right//528+2):
                        x=k*528
                        line([(x+a*528,y+depth*22),(x+b*528,y+depth*22)],palette[4],3.1 if depth==1 else 1.8)
    rng=Random(1200+left)
    for _ in range(max(18,(right-left)*(top-bottom)//4200)):
        x=rng.uniform(left,right);y=rng.uniform(bottom,top)
        line([(x,y),(x+rng.uniform(5,19),y+rng.uniform(-4,4))],palette[2],.65)
    clipped(c,d,contour_mask(c,[p(x,y) for x,y in outline]))
    # A thin cap follows the exact walkable surface. Vertical risers remain
    # rock. The cap is inside the solid, not an extra collision layer.
    for a,b,y,_ in rects:
        cap = '#b6c4a1' if theme=='ridge' and y<650 else '#d5d9cf' if theme=='ridge' else '#d2c5ce'
        poly([(a,y),(b,y),(b,y-9),(a,y-9)],cap)
        c.line([p(a,y-9),p(b,y-9)],palette[5],.85)
        if y>0 and theme=='ridge':
            poly([(a,y-9),(b,y-9),(b,y-16),(a,y-20)],palette[2])
    c.line([p(x,y) for x,y in crest],palette[4],1.25)


def shelf(c, width):
    # The whole visible shelf is a 32-unit solid rectangle. The ledge
    # touches the canyon wall; the triangular facets are inside its face.
    a,b,t,d = PAD,PAD+width//SCALE,PAD,PAD+16
    c.poly([(a,t),(b,t),(b,d),(a,d)],'#82758e',None)
    c.poly([(a,t),(b,t),(b,t+4),(a,t+4)],'#dfd5d5',None)
    for x in range(a,b,20):
        end=min(b,x+20)
        c.poly([(x,t+4),(end,t+4),(end,d)],'#a79ab0',None)
        c.line([(x,t+4),(end,d)],'#655b78',.8)
    c.line([(a,d-1),(b,d-1)],'#544c6c',1.2)


def distant_fractal(c, variant):
    w,h=c.size; foot=h-PAD
    def point(i):
        t=i/256
        envelope=sin(pi*t)**.7
        y=envelope*(.34+.47*takagi(t+(variant*.17),5)+.18*sin((4+variant)*pi*t)**2)
        return (PAD+(w-2*PAD)*t,foot-(h-2*PAD)*y)
    crest=[point(i) for i in range(257)]
    colors=(('#728b9d','#91a7b1','#b8c9ca'),('#8d879f','#a6a0b4','#c6c2cd'))[variant]
    c.poly(crest+[(w-PAD,foot),(PAD,foot)],colors[0],None)
    for j in (1,2,3):
        line=[(x,y+(foot-y)*j/4) for x,y in crest]
        c.poly(line+[(w-PAD,foot),(PAD,foot)],colors[j%2],None)
        c.line(line,colors[2],1)
    c.line(crest,colors[2],2)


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
