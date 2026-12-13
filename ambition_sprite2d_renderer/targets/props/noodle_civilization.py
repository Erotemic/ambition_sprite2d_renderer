"""Independent Noodle settlement scenery, in the Foodworks oblique basis.

Buildings, roof modules and civic fixtures are static art. Open archways have
transparent traversal gaps. Detached blades/wheels are sprite components, not
runtime joints. The existing room-specific Brothlehem kit is not modified.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, clipped
from .noodle_restaurant import paint, oval, rounded, arc, stroke, INK, TEAL, WOOD, CREAM, GREEN, STEEL, IRON, RED, MAPLE
from .noodle_foodworks import p, box, face, brace, cylinder, BRASS, COPPER, STONE, registered
from .noodle_dungeon import emblem, lantern, wheel, cord
from .noodle_temple_architecture import PASTA, TOAST, CHEESE, RICOTTA, FIZZ, FOAM, masonry, noodle, tubular, mouth, ravioli
from ...authoring.common_draw import Canvas

PLASTER = ('#a18c69','#d5bd90','#eddbb4','#fff1cc')
CRUST = ('#825031','#b7773e','#dca55d','#ffe0a0')
GLAZE = ('#3c6970','#659b9d','#a2c9b9','#e4eee0')
CLAY = ('#854837','#bd7956','#e8a97c','#f9dbb0')
GLASS = ('#3d5b5a','#5f8684','#b0c9ad','#f6e6ae')
SLATE = ('#455a5c','#6c8886','#9db6ac','#dce5cc')
CANVAS = ('#977748','#c7a86d','#ead29c','#fff4cf')


def grain(c, pts, seed=0, density=95, pal=CRUST):
    """Clipped crumb pores; no stray dots beyond the loaf contour."""
    from ._scenery_surface_art import contour_mask
    mask=contour_mask(c,pts)
    d=Canvas(c.size,super_scale=c.s); rng=Random(seed)
    x0,y0=min(x for x,y in pts),min(y for x,y in pts)
    x1,y1=max(x for x,y in pts),max(y for x,y in pts)
    for _ in range(int((x1-x0)*(y1-y0)/density)):
        x,y=rng.uniform(x0,x1),rng.uniform(y0,y1)
        d.oval((x,y),rng.uniform(.55,1.55),rng.uniform(.45,1),rng.choice((pal[0],pal[3])),None,angle=rng.uniform(-60,60))
    clipped(c,d,mask)


def arch_shape(x,y,w,h):
    # x,y denote centerline and sill. The semicircle is above a straight jamb.
    r=w/2; top=y-h+r
    return [(x-r,y),(x-r,top)]+arc(x,top,r,r,pi,2*pi,24)+[(x+r,y)]


def opening(c,x,y,w,h,door=False,frame=WOOD):
    pts=arch_shape(x,y,w+7,h+5); paint(c,pts,frame,7)
    pts=arch_shape(x,y-2,w,h-2)
    paint(c,pts,WOOD if door else GLASS,9,edge=INK)
    if door:
        for dx in (-w/4,0,w/4):
            top=y-h+4+(dx*dx)/(w*.8)
            c.line([(x+dx,top),(x+dx,y-3)],WOOD[0],.85)
        c.line([(x-w*.42,y-h*.32),(x+w*.42,y-h*.32)],WOOD[2],1.25)
        c.disk((x+w*.25,y-h*.42),2.25,BRASS[2],INK,.6)
    else:
        c.line([(x,y-h+5),(x,y-3)],frame[0],2.)
        c.line([(x-w*.45,y-h*.48),(x+w*.45,y-h*.48)],frame[0],2.)
        c.line([(x-w*.35,y-h*.68),(x-2,y-h*.83)],GLASS[3],1.25)
        stroke(c,[(x-w*.58,y),(x+w*.58,y)],frame,3.6)


def entry(c,x,h=0,d=-1,w=30,tall=49):
    a,b=p(x,d,h); opening(c,a,b,w,tall,True)
    box(c,x-w*.62,x+w*.62,d-9,d+3,h,h+4,STONE)


def window(c,x,h,d=-1,w=25,tall=31,frame=WOOD):
    opening(c,*p(x,d,h),w,tall,False,frame)


def loaf(c,kind='cottage'):
    # The front is the rounded bread cross section; right flank is crust.
    hw,dep,ht=(64,46,123) if kind=='cottage' else (88,42,106) if kind=='longhouse' else (44,37,88)
    a,b=p(0,0,0); backx,backy=p(0,dep,0); roof=ht-hw*.55
    front=[p(-hw,0,7),p(-hw,0,roof)]+[(a+hw*cos(t),b-roof-hw*.55*(-sin(t))) for t in [pi+i*pi/40 for i in range(41)]]+[p(hw,0,7)]
    side=[(x+backx-a,y+backy-b) for x,y in front]
    paint(c,side,CRUST,3)
    # Exposed right face wraps from the rounded crown to the foundation.
    ridge=front[2:]
    paint(c,ridge+[(x+backx-a,y+backy-b) for x,y in reversed(ridge)],CRUST,11)
    for k in range(3):
        xx,yy=p(hw*.38+hw*.13*k,dep*.60,ht-13-hw*.09*k)
        stroke(c,curve([(xx-9,yy-5),(xx,yy),(xx+9,yy+6)]),TOAST,4.)
    paint(c,front,CRUST,4)
    inner=[(a+(x-a)*.93,b-5+(y-b+5)*.91) for x,y in front]
    paint(c,inner,RICOTTA,6); grain(c,inner,seed=12,pal=PLASTER,density=62)
    box(c,-hw-3,hw+3,-2,dep+2,0,7,STONE)
    entry(c,0,w=30 if kind!='bun' else 22,tall=48 if kind!='bun' else 39,h=7)
    for x in (-hw*.60,hw*.60): window(c,x,38 if kind!='bun' else 29,w=23 if kind!='bun' else 15,tall=29 if kind!='bun' else 22)
    if kind=='longhouse':
        window(c,-45,72,w=22,tall=23); window(c,45,72,w=22,tall=23)
    if kind=='cottage':
        box(c,hw*.55,hw*.55+15,dep-10,dep+5,ht-25,ht+10,CLAY)
        box(c,hw*.55-3,hw*.55+18,dep-12,dep+8,ht+7,ht+13,BRASS)


def roof(c,hw,dep,eave,rise,pal=PASTA,tiles=True):
    # Ridge parallel to depth; exposed right slope and front gable are separate.
    left=p(-hw,-4,eave); peak=p(0,-4,eave+rise); right=p(hw,-4,eave)
    backpeak=p(0,dep+4,eave+rise); backright=p(hw,dep+4,eave)
    paint(c,[peak,backpeak,backright,right],pal,13)
    if tiles:
        for i in range(1,6):
            t=i/6; x=hw*t; h=eave+rise*(1-t)
            c.line([p(x,-4,h),p(x,dep+4,h)],pal[0],1.45)
            c.line([p(x-1,-4,h+.3),p(x-1,dep+4,h+.3)],pal[3],.7)
        for i in range(6):
            x0=hw*i/6; x1=hw*(i+1)/6
            for dd in range(3+(i%2)*5,int(dep)+2,12):
                c.line([p(x0,dd,eave+rise*(1-x0/hw)),p(x1,dd,eave+rise*(1-x1/hw))],pal[0],.85)
    paint(c,[left,peak,right],PLASTER,8)
    stroke(c,[left,peak,right],pal,7.)
    stroke(c,[peak,backpeak],pal,5.8)
    stroke(c,[right,backright],pal,5.)
    c.line([left,right],WOOD[0],2.)


def masonry_house(c,kind='house'):
    hw,dep,eave,rise=(61,47,103,44) if kind!='barn' else (82,54,104,43)
    box(c,-hw,hw,0,dep,0,eave,PLASTER if kind!='barn' else WOOD)
    masonry(c,-hw,hw,8,eave,seed=12) if kind!='barn' else None
    if kind=='barn':
        for x in range(-int(hw)+5,int(hw),10): c.line([p(x,-.2,5),p(x,-.2,eave)],WOOD[0],.75)
    for x in (-hw+3,hw-3): box(c,x-4,x+4,-2,1,7,eave,WOOD)
    box(c,-hw-3,hw+3,-3,dep+2,0,8,STONE)
    roof(c,hw+7,dep,eave,rise,PASTA if kind!='barn' else TOAST)
    if kind=='barn':
        entry(c,0,h=8,w=52,tall=66)
        for x in (-57,57): window(c,x,54,w=22,tall=28)
        a,b=p(0,-5,eave+13); oval(c,a,b,11,11,WOOD,3); wheel(c,a,b,7,BRASS)
    else:
        entry(c,0,h=8)
        for x in (-38,38):window(c,x,38,w=24,tall=34)
        window(c,0,76,w=23,tall=22)
        a,b=p(0,-6,eave+13);emblem(c,a,b,8)
        for x in (-38,38):
            box(c,x-16,x+16,-9,-1,35,40,TEAL)
            for off in (-10,0,9):
                a,b=p(x+off,-5,42); c.oval((a,b),5,3,GREEN[2],GREEN[0],.6,angle=25*off/9)


def ceramic_house(c,kind='teapot'):
    a,b=p(0,23,0); rx,ry=(61,57) if kind=='teapot' else (58,67)
    cy=b-ry-12; pal=GLAZE if kind=='teapot' else CLAY
    if kind=='teapot':
        # A genuinely open handle, a rising spout with an open lip.
        stroke(c,curve([(a+39,cy-31),(a+79,cy-43),(a+93,cy-8),(a+70,cy+26),(a+49,cy+18)]),pal,15)
        pts=curve([(a-39,cy+8),(a-79,cy-1),(a-97,cy-32),(a-105,cy-45)])
        tubular(c,pts,25,pal)
        oval(c,a-105,cy-46,12,6,BRASS,3)
        oval(c,a-105,cy-46,8,3.4,IRON,4)
    oval(c,a,b-7,rx*.85,9,STONE,4)
    oval(c,a,cy,rx,ry,pal,3)
    # Curved bands that follow the body, behind windows and door.
    for yy in (cy-28,cy+15):
        span=rx*(1-((yy-cy)/ry)**2)**.5*.9
        stroke(c,arc(a,yy,span,8,0,pi),BRASS,3)
    oval(c,a,cy-ry+4,rx*.61,12,pal,5)
    oval(c,a,cy-ry-5,rx*.59,10,BRASS,6)
    oval(c,a,cy-ry-13,7,9,pal,7)
    opening(c,a,b-9,31,49,True,BRASS)
    for x in (-34,34):opening(c,a+x,cy+3,21,31,False,BRASS)
    emblem(c,a,cy-22,9)
    box(c,-23,23,-5,14,0,5,STONE)
    if kind=='jar':
        for x in (-48,48):
            a1,b1=p(x,8,7);oval(c,a1,b1,8,6,STONE,3)


def bowl_tower(c):
    a,b=p(0,17,0)
    box(c,-40,40,0,39,0,9,STONE)
    # Central load-bearing column and glazed collars join the bowl stories.
    cylinder(c,0,17,7,171,22,GLAZE,seed=16)
    for h in (53,107,161):
        cylinder(c,0,17,h-5,h+3,28,BRASS,seed=17)
    for level in range(3):
        y=b-40-54*level; r=53-7*level
        pts=[(a-r,y-19),(a-r*.85,y+10),(a-r*.51,y+22),(a+r*.51,y+22),(a+r*.85,y+10),(a+r,y-19)]
        paint(c,curve(pts),GLAZE,level+6)
        oval(c,a,y-18,r,12,BRASS,level+3)
        oval(c,a,y-18,r-5,8,GLAZE,level+2)
        if level==0:opening(c,a,y+21,24,39,True,BRASS)
        else:opening(c,a,y+9,21,27,False,BRASS)
        for dx in (-r*.65,r*.65):c.disk((a+dx,y-5),2.3,BRASS[2],None)
    oval(c,a,b-180,30,9,PASTA,5);oval(c,a,b-191,8,10,BRASS,4)
    # Steps reach the low door rather than projecting through the base.
    box(c,-17,17,-6,7,0,5,STONE)


def awning(c,hw=61,d=-4,h=82,pal=TEAL):
    depth=24
    for i in range(8):
        a=-hw+2*hw*i/8; b=-hw+2*hw*(i+1)/8
        col=pal if i%2==0 else CREAM
        poly=[p(a,d,h+12),p(b,d,h+12),p(b,d-depth,h),p(a,d-depth,h)]
        paint(c,poly,col,i,edge=col[0],width=.65)
        x,y=p((a+b)/2,d-depth,h)
        pts=[p(a,d-depth,h),p(b,d-depth,h)]+arc(x,y,hw/8,5,0,pi,12)
        paint(c,pts,col,i,edge=col[0],width=.65)
    stroke(c,[p(-hw,d-depth,h+.5),p(hw,d-depth,h+.5)],WOOD,2.)


def icon(c,x,y,kind):
    if kind=='noodle':
        paint(c,[(x-12,y),(x-7,y+9),(x+7,y+9),(x+12,y)],CREAM,4)
        c.line([(x-12,y),(x+12,y)],BRASS[3],1.4)
        for dx in (-6,0,6):stroke(c,curve([(x+dx,y-3),(x+dx-2,y-8),(x+dx+1,y-13)]),PASTA,1.8)
    elif kind=='bakery':
        oval(c,x,y,12,8,TOAST,2)
        for dx in (-5,1,7):c.line([(x+dx-2,y-5),(x+dx+2,y+1)],CREAM[3],1.8)
    elif kind=='tea':
        oval(c,x,y+2,9,8,GLAZE,4);c.line([(x-8,y-3),(x+8,y-3)],CREAM[3],1.5)
        stroke(c,curve([(x+7,y-4),(x+14,y-4),(x+14,y+3),(x+7,y+4)]),CREAM,2.)
        stroke(c,[(x-3,y-9),(x+3,y-9)],BRASS,2.)
    elif kind=='inn':
        c.disk((x-2,y),9,CREAM[2],None);c.disk((x+2,y-3),8,TEAL[1],None)
        c.disk((x+7,y+5),1.6,CREAM[3],None)
    elif kind=='market':
        for dx,dy in ((-6,4),(5,4),(0,-4)):oval(c,x+dx,y+dy,5,5,TOAST,4)
    else:emblem(c,x,y,8)


def storefront(c,kind='noodle'):
    hw=72; dep=45; eave=115
    box(c,-hw,hw,0,dep,0,eave,PLASTER)
    box(c,-hw-3,hw+3,0,dep+2,0,8,STONE)
    for x in (-67,67):box(c,x-5,x+5,-2,1,7,eave,TEAL)
    roof(c,hw+5,dep,eave,37,TOAST if kind=='bakery' else GLAZE if kind=='tea' else PASTA)
    entry(c,40,h=8,w=30,tall=49)
    # Recessed serving/display opening, mullions and counter.
    a,b=p(-23,-2,39);rounded(c,a,b-15,35,22,WOOD,r=4)
    rounded(c,a,b-15,29,17,GLASS,r=2)
    if kind=='bakery':
        for i in (-17,0,17):oval(c,a+i,b-8,7,5,TOAST,4)
    elif kind=='tea':
        for i in (-17,0,17):oval(c,a+i,b-8,6,6,GLAZE,4)
    else:
        for i in (-17,0,17):oval(c,a+i,b-8,7,4,CREAM,4)
    c.line([(a,b-31),(a,b+1)],WOOD[0],1.5)
    box(c,-60,14,-13,-1,34,40,WOOD)
    awning(c,hw-3,d=-2,h=79,pal=TEAL if kind!='bakery' else CLAY)
    a,b=p(0,-3,99);rounded(c,a,b,27,12,TEAL,r=5);icon(c,a,b,kind)
    for x in (-63,63):lantern(c,*p(x,-7,72))


def sign(c,kind='noodle',post=False):
    if post:
        box(c,-6,6,0,12,0,114,WOOD);box(c,-12,12,-2,16,0,6,STONE)
        brace(c,(0,0,108),(42,0,108),BRASS,5)
        a,b=p(32,0,94)
    else:
        a,b=p(0,8,75)
        stroke(c,[(a-22,b-30),(a+22,b-30)],WOOD,6)
    for dx in (-13,13):stroke(c,[(a+dx,b-23),(a+dx,b-13)],IRON,2)
    rounded(c,a,b,24,17,BRASS,r=5);rounded(c,a,b,20,13,TEAL,r=4)
    icon(c,a,b,kind)


def rotor(c,x,y,angle=0):
    for i in range(4):
        t=angle+i*pi/2; ux,uy=cos(t),sin(t);vx,vy=-uy,ux
        def q(a,b):return (x+a*ux+b*vx,y+a*uy+b*vy)
        stroke(c,[q(0,0),q(61,0)],WOOD,6)
        poly=[q(15,-3),q(61,-3),q(61,19),q(22,17)]
        paint(c,poly,CANVAS,i+4)
        for r in range(23,61,9):c.line([q(r,-3),q(r,17+(r-22)*2/39)],WOOD[1],.8)
        stroke(c,[q(22,17),q(61,19)],WOOD,2.2)
    oval(c,x,y,10,10,BRASS,4);emblem(c,x,y,5)


def windmill(c,phase=0,blades=True):
    dep=32; a,b=p(0,dep/2,0)
    pts=[p(-48,0,7),p(48,0,7),p(31,0,143),p(-31,0,143)]
    paint(c,[p(48,0,7),p(48,dep,7),p(31,dep,143),p(31,0,143)],STONE,2)
    paint(c,pts,PLASTER,4)
    for h in range(18,140,16):
        hw=48-17*h/143;c.line([p(-hw+.8,0,h),p(hw-.8,0,h)],PLASTER[0],.8)
        for x in range(-int(hw)+12+(h//16%2)*8,int(hw)-5,23):c.line([p(x,0,h),p(x,0,min(h+16,142))],PLASTER[0],.7)
    box(c,-51,51,0,dep,0,7,STONE)
    roof(c,38,dep,143,35,TOAST)
    entry(c,-13,h=7,w=26,tall=44);window(c,20,68,w=17,tall=24)
    a,b=p(0,-8,135);oval(c,a,b,12,12,BRASS,5)
    if blades:rotor(c,a,b,phase)


def waterwheel(c,x,y,r=44):
    for i in range(12):
        t=i*pi/6; u,v=cos(t),sin(t); a,b=-v,u
        pts=[(x+r*.85*u+8*a,y+r*.85*v+8*b),(x+r*1.12*u+8*a,y+r*1.12*v+8*b),(x+r*1.12*u-8*a,y+r*1.12*v-8*b),(x+r*.85*u-8*a,y+r*.85*v-8*b)]
        paint(c,pts,WOOD,i)
    stroke(c,arc(x,y,r,r),WOOD,8)
    stroke(c,arc(x,y,r-7,r-7),BRASS,3)
    for i in range(8):
        t=i*pi/4;stroke(c,[(x,y),(x+(r-6)*cos(t),y+(r-6)*sin(t))],WOOD,5.)
    oval(c,x,y,10,10,BRASS,8);emblem(c,x,y,5)


def millhouse(c,withwheel=True):
    hw=46;dep=40;eave=94
    box(c,-hw,hw,0,dep,0,eave,PLASTER);box(c,-hw-3,hw+3,-3,dep+3,0,8,STONE)
    roof(c,hw+6,dep,eave,38,PASTA)
    entry(c,-19,h=8,w=27,tall=43);window(c,17,56,w=19,tall=28)
    a,b=p(43,-9,54);stroke(c,[p(12,-9,54),(a+33,b)],IRON,9)
    if withwheel:waterwheel(c,a+23,b,37)
    box(c,59,77,2,23,0,11,STONE)


def aqueduct(c,water=False):
    # Two arches with actual transparent openings below the trough.
    for x in (-82,0,82):
        box(c,x-9,x+9,0,31,0,65,STONE)
        masonry(c,x-9,x+9,6,61,seed=7)
        box(c,x-12,x+12,-2,33,0,8,STONE)
    for x in (-41,41):
        a,b=p(x,5,64)
        tubular(c,arc(a,b,41,35,pi,2*pi,36),20,PASTA)
        for i in range(1,8):
            t=pi+i*pi/8;x1,y1=a+41*cos(t),b+35*sin(t)
            c.line([(x1-8*cos(t),y1-8*sin(t)),(x1+9*cos(t),y1+9*sin(t))],PASTA[0],1.3)
    box(c,-95,95,0,34,94,108,STONE)
    box(c,-94,94,24,35,108,119,PASTA)
    box(c,-94,94,5,24,108,111,SLATE)
    if water:
        paint(c,[p(-92,6,113),p(92,6,113),p(92,24,113),p(-92,24,113)],FIZZ,8)
        for x in range(-84,84,16):c.line([p(x,15,114),p(x+8,15,114)],FOAM,.9)
    box(c,-94,94,0,5,108,119,PASTA)


def pier(c):
    box(c,-16,16,0,35,0,108,STONE);masonry(c,-16,16,8,102,seed=5)
    box(c,-22,22,-3,38,0,10,STONE);box(c,-21,21,-2,37,99,111,PASTA)
    emblem(c,*p(0,-3,105),7)


def walkway(c,covered=True):
    # rear posts first; front supports last, no filled back wall.
    for x in (-83,0,83):box(c,x-4,x+4,36,45,8,96,WOOD)
    box(c,-91,91,0,48,0,8,STONE)
    for x in range(-80,81,16):c.line([p(x,0,8.2),p(x,48,8.2)],STONE[0],.8)
    for x in (-83,0,83):
        box(c,x-4,x+4,0,8,8,96,WOOD);box(c,x-7,x+7,-2,10,8,16,BRASS)
    if covered:
        # Low pitched canopy with depthwise pasta tiles.
        pts=[p(-96,-6,99),p(96,-6,99),p(96,24,122),p(-96,24,122)]
        paint(c,pts,PASTA,5)
        paint(c,[p(-96,24,122),p(96,24,122),p(96,53,99),p(-96,53,99)],TOAST,4)
        for x in range(-94,95,12):stroke(c,[p(x,-6,99),p(x,24,122)],PASTA,2.5)
        stroke(c,[p(-96,-6,99),p(96,-6,99)],BRASS,5)
        for x in (-42,42):lantern(c,*p(x,0,91))


def basin(c,x,y,rx=45,ry=13,filled=True):
    # Base, outer ceramic, rear rim, translucent-looking liquid, foreground rim.
    oval(c,x,y+12,rx*.80,ry*.58,STONE,4)
    poly=[(x-rx,y),(x-rx*.82,y+12),(x-rx*.45,y+18),(x+rx*.45,y+18),(x+rx*.82,y+12),(x+rx,y)]
    paint(c,curve(poly),GLAZE,7)
    oval(c,x,y,rx,ry,BRASS,6)
    oval(c,x,y,rx-5,ry-4,FIZZ if filled else SLATE,8)
    if filled:
        for dx,dy,r in ((-19,-1,2.2),(11,2,2.8),(25,-3,1.6),(0,-3,1.8)):
            c.disk((x+dx,y+dy),r,None,FOAM,.8)
    stroke(c,arc(x,y,rx-1,ry,0,pi),BRASS,3.)


def fountain(c,active=True):
    a,b=p(0,20,0);basin(c,a,b-23,58,19,active)
    cylinder(c,0,20,12,68,9,GLAZE,seed=4)
    basin(c,a,b-72,31,10,active)
    cylinder(c,0,20,67,96,6,BRASS,seed=5)
    oval(c,a,b-96,9,6,BRASS,4)
    if active:
        for s in (-1,1):
            pts=curve([(a,b-100),(a+s*15,b-113),(a+s*26,b-100),(a+s*26,b-73)])
            c.line(pts,(168,223,193,190),4.4);c.line(pts,FOAM,1.2)
            pts=curve([(a+s*27,b-74),(a+s*37,b-56),(a+s*42,b-29)])
            c.line(pts,(168,223,193,170),4);c.line(pts,FOAM,.8)
        for dx,dy,r in ((-39,-37,3),(35,-42,3.4),(16,-83,2.4),(-17,-80,2.8),(0,-119,2.5)):
            c.disk((a+dx,b+dy),r,None,FOAM,.85)


def pavilion(c,bath=False):
    hw,dep=77,50
    box(c,-hw-5,hw+5,-3,dep+5,0,8,STONE)
    for x in (-hw+7,hw-7):box(c,x-5,x+5,dep-8,dep,8,116,WOOD)
    if bath:basin(c,*p(0,22,31),49,16,True)
    else:
        box(c,-57,57,30,43,23,29,WOOD)
        for x in (-48,48):box(c,x-4,x+4,33,40,8,23,WOOD)
    for x in (-hw+7,hw-7):
        box(c,x-5,x+5,0,11,8,116,WOOD);box(c,x-8,x+8,-2,13,8,17,BRASS)
    # Overhanging cap; a scalloped shell of pasta instead of clay shingles.
    roof(c,hw+10,dep,116,38,PASTA)
    for x in (-48,48):lantern(c,*p(x,-6,106))
    if bath:
        for x in (-14,12):
            a,b=p(x,25,46); c.line(curve([(a,b),(a-3,b-11),(a+3,b-22),(a,b-33)]),(230,250,222,125),2.8)


def fence(c,gate=False,opened=False):
    hw=65
    for x in (-hw,hw):
        box(c,x-6,x+6,0,12,0,47,WOOD);box(c,x-9,x+9,-2,14,0,6,STONE)
        oval(c,*p(x,6,50),7,6,BRASS,3)
    if gate and opened:
        # Both leaves pivot away, leaving the center open.
        for s in (-1,1):
            x=s*hw;tip=x-s*30
            for h in (14,38):noodle(c,[p(x,0,h),p(tip,27,h)],4.2)
            for t in (.25,.5,.75):noodle(c,[p(x+(tip-x)*t,27*t,9),p(x+(tip-x)*t,27*t,43)],3.4)
    else:
        for h in (13,37):
            noodle(c,[p(-hw,0,h),p(hw,0,h)],5.)
            for x in range(-61,62,8):c.line([p(x,0,h-1),p(x+3,0,h+1)],PASTA[0],.6)
        for x in range(-49,50,14):
            noodle(c,curve([p(x,0,7),p(x-1,0,28),p(x,0,47)]),3.5)
        if gate:
            for x in (-2,2):brace(c,(x,-1,8),(x,-1,46),BRASS,2.5)
            emblem(c,*p(0,-3,28),7)


def streetlamp(c,double=False):
    box(c,-11,11,0,17,0,8,STONE);cylinder(c,0,7,7,103,4,TEAL,seed=2)
    oval(c,*p(0,7,105),6,5,BRASS,4)
    for s in ((-1,1) if double else (1,)):
        a,b=p(0,7,97);x,y=p(s*24,7,86)
        stroke(c,curve([(a,b),(a+s*15,b-7),(x,y-8),(x,y)]),BRASS,3.8)
        lantern(c,x,y+3)


def irrigation(c,water=True,bent=False):
    # Simple open trough with back rim first and a connected, lower front wall.
    path=[(-83,4),(83,4)] if not bent else [(-64,6),(10,6),(45,45),(64,45)]
    for i in range(len(path)-1):
        x,d=path[i];xx,dd=path[i+1]
        poly=[p(x,d+19,10),p(xx,dd+19,10),p(xx,dd+19,24),p(x,d+19,24)]
        paint(c,poly,STONE,i)
        level=19 if water else 8
        paint(c,[p(x,d+2,level),p(xx,dd+2,level),p(xx,dd+19,level),p(x,d+19,level)],FIZZ if water else SLATE,i+3)
        if water:
            c.line([p(x,d+12,level+.3),p(xx,dd+12,level+.3)],FOAM,1.1)
            for t in (.18,.46,.78):
                a,b=p(x+(xx-x)*t,d+12+(dd-d)*t,level+.4); c.oval((a,b),2,1,None,FOAM,.75)
        paint(c,[p(x,d,0),p(xx,dd,0),p(xx,dd,15),p(x,d,15)],STONE,i+5)
        stroke(c,[p(x,d,15),p(xx,dd,15)],PASTA,3.0)


def cart(c,loaded=False):
    # Back wheel, chassis, contents, then foreground wheel.
    a,b=p(34,37,18);waterwheel(c,a,b,15)
    box(c,-52,52,0,36,16,24,WOOD)
    box(c,-53,53,30,38,24,53,WOOD)
    if loaded:
        rng=Random(21)
        for x in (-37,-11,16,39):
            a,b=p(x,rng.uniform(9,24),47)
            oval(c,a,b,15,20,CANVAS,7)
            stroke(c,[(a-5,b-14),(a+5,b-14)],WOOD,2.)
    box(c,-53,53,0,7,24,46,WOOD)
    for x in range(-48,51,16):brace(c,(x,-1,25),(x,-1,46),BRASS,2.)
    for x in (-35,35):
        a,b=p(x,-5,18);wheel(c,a,b,17,WOOD)
    for d in (4,29):brace(c,(50,d,22),(83,d,32),WOOD,4.)


def well(c):
    a,b=p(0,16,0)
    cylinder(c,0,16,0,38,35,STONE,seed=4)
    oval(c,a,b-38,35,12,BRASS,4);oval(c,a,b-38,29,8,FIZZ,6)
    for x in (-31,31):box(c,x-4,x+4,5,13,25,100,WOOD)
    roof(c,44,31,100,25,PASTA)
    stroke(c,[(a-28,b-83),(a+28,b-83)],WOOD,5)
    wheel(c,a+28,b-83,9)
    stroke(c,[(a,b-83),(a,b-46)],CANVAS,2.)
    oval(c,a,b-45,6,3,BRASS,3);rounded(c,a,b-40,6,6,WOOD,r=2)


def wall(c,kind='pasta'):
    pal=RICOTTA if kind=='cheese' else PASTA
    box(c,-83,83,0,24,0,43,pal)
    for h in (14,28):
        c.line([p(-83,0,h),p(83,0,h)],pal[0],1.)
        for x in range(-72+(h//14%2)*10,78,24):c.line([p(x,0,h-14),p(x,0,h)],pal[0],.85)
    for x in range(-76,77,19):
        a,b=p(x,5,43);ravioli(c,a,b,12,5)


def shingle(c):
    for j in reversed(range(3)):
        for i in range(5):
            a,b=p(-52+i*24+(j%2)*5,7+j*13,22+j*7);ravioli(c,a,b,14,8)


def garden_planter(c):
    box(c,-49,49,0,30,0,25,GLAZE)
    box(c,-45,45,3,27,25,28,WOOD)
    box(c,-50,50,27,32,24,30,GLAZE)
    rng=Random(45)
    for i in range(9):
        x=-38+i*9;d=rng.uniform(7,23);a,b=p(x,d,28)
        for j in range(3):
            dx=rng.uniform(-9,9);dy=rng.uniform(9,22)
            stroke(c,[(a,b),(a+dx,b-dy)],GREEN,1.6)
            c.oval((a+dx,b-dy),4.5,3,GREEN[2],GREEN[0],.6,angle=rng.uniform(-45,45))
        if i%2==0:
            for k in range(5):
                t=k*2*pi/5;c.disk((a+4*cos(t),b-19+4*sin(t)),3.5,'#f9db67','#bd9441',.45)
            c.disk((a,b-19),2.3,'#e8a83d',None)
    box(c,-50,50,-2,3,23,29,GLAZE)
    for x in (-50,46):box(c,x,x+4,3,27,23,29,GLAZE)


GROUPS=(
 ((232,190),'wood',(('bread_loaf_cottage',loaf),('bread_longhouse',partial(loaf,kind='longhouse')),('bun_hut',partial(loaf,kind='bun')))),
 ((236,198),'stone',(('pasta_roof_cottage',masonry_house),('grain_barn',partial(masonry_house,kind='barn')))),
 ((252,206),'ceramic',(('teapot_house',ceramic_house),('ceramic_jar_house',partial(ceramic_house,kind='jar')))),
 ((152,232),'ceramic',(('stacked_bowl_tower',bowl_tower),)),
 ((218,206),'wood',(('noodle_shop',storefront),('bakery_shop',partial(storefront,kind='bakery')),('tea_house',partial(storefront,kind='tea')))),
 ((96,82),'wood',(('noodle_hanging_sign',sign),('bakery_hanging_sign',partial(sign,kind='bakery')),('tea_hanging_sign',partial(sign,kind='tea')),('inn_hanging_sign',partial(sign,kind='inn')))),
 ((112,140),'wood',(('market_signpost',partial(sign,kind='market',post=True)),)),
 ((174,226),'wood',(('wheat_windmill',windmill),('wheat_windmill_quarter_turn',partial(windmill,phase=pi/4)),('wheat_windmill_tower',partial(windmill,blades=False)))),
 ((152,152),'wood',(('wheat_windmill_rotor',lambda c:rotor(c,144,135)),)),
 ((206,180),'wood',(('waterwheel_mill',millhouse),('waterwheel_mill_body',partial(millhouse,withwheel=False)))),
 ((112,112),'wood',(('waterwheel',lambda c:waterwheel(c,144,150)),)),
 ((240,152),'stone',(('macaroni_aqueduct_dry',aqueduct),('macaroni_aqueduct_filled',partial(aqueduct,water=True)))),
 ((78,150),'stone',(('aqueduct_pier',pier),)),
 ((242,162),'wood',(('covered_walkway',walkway),('open_walkway',partial(walkway,covered=False)))),
 ((150,148),'ceramic',(('civic_fountain_quiet',partial(fountain,active=False)),('civic_fountain_fizzing',fountain))),
 ((222,204),'wood',(('garden_pavilion',pavilion),('public_soda_bath',partial(pavilion,bath=True)))),
 ((170,90),'wood',(('spaghetti_fence',fence),('spaghetti_gate_closed',partial(fence,gate=True)),('spaghetti_gate_open',partial(fence,gate=True,opened=True)))),
 ((90,140),'metal',(('street_lantern',streetlamp),('double_street_lantern',partial(streetlamp,double=True)))),
 ((212,84),'stone',(('irrigation_channel_empty',partial(irrigation,water=False)),('irrigation_channel_filled',irrigation),('irrigation_channel_bend',partial(irrigation,bent=True)))),
 ((178,100),'wood',(('farm_cart_empty',cart),('farm_cart_grain',partial(cart,loaded=True)))),
 ((134,170),'stone',(('village_well',well),)),
 ((194,78),'stone',(('pasta_masonry_wall',wall),('cheese_masonry_wall',partial(wall,kind='cheese')))),
 ((158,72),'food',(('ravioli_roof_shingles',shingle),)),
 ((138,90),'ceramic',(('buttercup_window_planter',garden_planter),)),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(fn for _,fn in variants)
    for name,draw in variants:ART['noodle_civilization_'+name]=registered(size,draw,peers,material)
TARGETS=targets(ART)
