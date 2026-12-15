"""Math Town scenic elevations: limestone, lapis, gardens and geometric ridges.

All targets are independent XY cards. Architecture is a frontal elevation,
not a projection of a cuboid. Background windows are non-enterable scenery;
no decorative street-level doors are painted. Scene placement supplies depth.
"""
from functools import partial
from math import cos, sin, pi, exp
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._math_sky_forms import SKY_GROUPS
from ._incidental_prop_art import targets
from ._scenery_surface_art import contour_mask, clipped


def rect(c, x0, y0, x1, y1, color):
    c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color,None)


def stone(c, x0, y0, x1, y1, seed, course=24, length=47):
    rng=Random(seed)
    rect(c,x0,y0,x1,y1,'#a59b8b')
    d=Canvas(c.size,super_scale=c.s)
    palette=('#d8cbb2','#d2c4ac','#e1d6bf','#c9bca5','#d9cfbc','#e6dcc8')
    row=0; y=y0
    while y<y1:
        x=x0-(length*.48 if row%2 else 0)
        while x<x1:
            step=rng.uniform(length*.75,length*1.28)
            a,b=x+1,x+step-1
            d.poly([(a,y+1),(b,y+1),(b,y+course-1),(a,y+course-1)],rng.choice(palette),None)
            d.line([(a+1,y+2),(b-1,y+2)],'#f0e5ce',1.1)
            d.line([(a+1,y+course-2),(b-1,y+course-2)],'#b3a58f',1)
            x+=step
        y+=course;row+=1
    clipped(c,d,contour_mask(c,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]))


def ridge(c, variant):
    w,h=c.size; rng=Random(2710+variant)
    # Irregular polygonal mountains, broad shoulders and asymmetric strata.
    # Broad fractured summits, sloping shoulders and occasional sharp peaks.
    profiles=(
        ((0,.95),(.07,.68),(.13,.54),(.18,.57),(.24,.26),(.29,.23),(.33,.32),(.39,.45),(.45,.42),(.50,.59),(.57,.38),(.64,.12),(.69,.25),(.72,.22),(.78,.44),(.83,.49),(.88,.34),(.94,.63),(1,.95)),
        ((0,.95),(.06,.72),(.12,.62),(.18,.34),(.23,.37),(.28,.18),(.33,.20),(.39,.46),(.44,.48),(.50,.64),(.56,.49),(.61,.33),(.66,.37),(.71,.24),(.76,.11),(.82,.35),(.88,.43),(.93,.64),(1,.95)),
    )
    crest=[(18+(w-36)*x,h*y) for x,y in profiles[variant]]; foot=h-16
    c.poly(crest+[(w-18,foot),(18,foot)],'#91a8bd',None)
    d=Canvas(c.size,super_scale=c.s)
    for i in range(len(crest)-1):
        a,b=crest[i:i+2]; mx=(a[0]+b[0])/2; my=max(a[1],b[1])+(foot-max(a[1],b[1]))*.40
        c.poly([a,b,(mx,my)],rng.choice(('#b9c9d5','#a9bdce','#c5d1dc','#9aafc5')),None)
        c.poly([a,(mx,my),(mx-18,foot),(a[0],foot)],rng.choice(('#a0b3c4','#91a6bd','#afbecd')),None)
        c.poly([b,(b[0],foot),(mx-18,foot),(mx,my)],rng.choice(('#8d9fb7','#a1b4c8','#b2c2d0')),None)
        if i%3==0:
            d.line([a,(mx,my),(mx-18,foot)],'#b8c8d4',1.3)
    clipped(c,d,contour_mask(c,crest+[(w-18,foot),(18,foot)]))


def cloud(c, variant):
    w,h=c.size;rng=Random(2790+variant)
    # Wispy, overlapping pale masses with translucent lower fringes.
    for i in range(15):
        x=58+(w-116)*i/14; y=h*.55+12*sin(i*.6+variant)
        rx=rng.uniform(25,48);ry=rng.uniform(10,23)
        c.oval((x,y),rx,ry,(220,231,239,130),None)
    for i in range(12):
        x=65+(w-130)*i/11;y=h*.43+10*sin(i*.8+variant)
        c.oval((x,y),rng.uniform(24,42),rng.uniform(12,25),(248,249,245,188),None)


def hill(c, variant):
    w,h=c.size; rng=Random(2720+variant)
    crest=[(18+(w-36)*i/100, 42+24*sin(i/100*pi*2+variant)+14*sin(i/100*pi*5+.6)+65*abs(2*i/100-1)**6) for i in range(101)]
    shape=crest+[(w-18,h-16),(18,h-16)]
    c.poly(shape,'#9baa91',None)
    d=Canvas(c.size,super_scale=c.s)
    for i,col in enumerate(('#a8b69c','#a0b095','#8fa58a','#819b82')):
        d.poly([(x,y+12+i*34+7*sin(x*.016+i)) for x,y in crest]+[(w-18,h-16),(18,h-16)],col,None)
    for _ in range(320):
        x=rng.uniform(24,w-24); y=rng.uniform(90,h-20)
        d.line([(x,y),(x+rng.uniform(3,12),y-1)],rng.choice(('#8da287','#b5bca1','#9cae8d')),1)
    clipped(c,d,contour_mask(c,shape))


def arch(c,x,y,w,h,col):
    r=w/2; spring=y+r
    c.poly([(x-r,y+h),(x-r,spring)]+[(x+r*cos(pi-i*pi/32),spring-r*sin(pi-i*pi/32)) for i in range(33)]+[(x+r,y+h)],col,None)


def window(c,x,y,w,h,glass='#627f9b'):
    arch(c,x,y,w+8,h+4,'#f1e6cf');arch(c,x,y+4,w,h-3,glass)
    c.line([(x,y+7),(x,y+h-2)],'#b7c7c8',1.6)
    c.line([(x-w*.45,y+h*.59),(x+w*.45,y+h*.59)],'#a8b8c0',1.5)
    rect(c,x-w*.65,y+h,x+w*.65,y+h+4,'#b8a98f')


def roof(c,x0,x1,y,kind):
    mid=(x0+x1)/2; w=x1-x0
    if kind=='dome':
        h=w*.43; pts=[(mid+w*.50*cos(i*pi/40),y-h*sin(i*pi/40)) for i in range(41)]
        c.poly(pts,'#557fad',None)
        for f in (-.76,-.4,0,.4,.76):
            c.line([(mid+w*.50*f*cos(i*pi/40),y-h*sin(i*pi/40)) for i in range(21)],'#8faac7',1.6)
        c.line(pts,'#416a95',2);c.disk((mid,y-h-4),4,'#c8a56a',None)
    elif kind=='gable':
        c.poly([(x0-5,y),(mid,y-w*.26),(x1+5,y)],'#b87860',None)
        for i in range(1,6):
            a=i/6;c.line([(x0+(mid-x0)*a,y-w*.26*a),(x1+(mid-x1)*a,y-w*.26*a)],'#d99c7d',1.3)
    else:
        rect(c,x0-4,y-9,x1+4,y,'#b6ad9b')
        rect(c,x0-6,y-11,x1+6,y-7,'#e8ddc7')
    rect(c,x0-5,y,x1+5,y+7,'#c2b59f');rect(c,x0-5,y,x1+5,y+2,'#f0e7d4')


def retaining(c, variant):
    w,h=c.size; x0,x1=12,w-12; y0,y1=16,h-12
    stone(c,x0,y0,x1,y1,2740+variant,28,61)
    rect(c,x0,y0,x1,y0+10,'#e8dec9');rect(c,x0,y0+10,x1,y0+14,'#b5a58d')
    if variant==1:
        # Inlaid triangular and hexagonal frieze; all ornament is in XY.
        rect(c,x0,y0+20,x1,y0+53,'#b6b5a7')
        for x in range(36,w-29,44):
            y=y0+36;r=13
            c.poly([(x+r*cos(pi*i/3),y+r*sin(pi*i/3)) for i in range(6)],'#7893a5',None)
            c.poly([(x+r*.67*cos(pi*i/3),y+r*.67*sin(pi*i/3)) for i in range(6)],'#e4d8b8',None)
            c.poly([(x,y-r*.52),(x+r*.46,y+r*.28),(x-r*.46,y+r*.28)],'#a67d5d',None)
        rect(c,x0,y0+53,x1,y0+57,'#e4d9c3')


def arcade(c):
    w,h=c.size; x0,x1=16,w-16; top=18; foot=h-16
    # Transparent openings, not painted dark rectangles.
    d=Canvas(c.size,super_scale=c.s)
    stone(d,x0,top,x1,foot,2750,23,49)
    count=6; span=(x1-x0)/count
    for i in range(count):
        x=x0+(i+.5)*span; arch(d,x,top+36,span-18,foot-top-35,(0,0,0,0))
        # Voussoirs trace the actual semicircular opening.
        r=(span-18)/2; cy=top+36+r
        for j in range(9):
            a=pi*j/9;b=pi*(j+1)/9-.025
            d.poly([(x+(r+9)*cos(a),cy-(r+9)*sin(a)),(x+(r+9)*cos(b),cy-(r+9)*sin(b)),(x+r*cos(b),cy-r*sin(b)),(x+r*cos(a),cy-r*sin(a))],('#e3d5bc' if j%2 else '#c8b99f'),None)
    c.image.alpha_composite(d.image)
    rect(c,x0,top,x1,top+10,'#eee4ce');rect(c,x0,top+11,x1,top+16,'#a89c88')


def hedge(c,variant):
    w,h=c.size;rng=Random(2760+variant);base=h-16
    rect(c,16,base-22,w-16,base,'#9b8b70')
    rect(c,16,base-25,w-16,base-20,'#d4c6a9')
    for i in range(18):
        x=37+(w-74)*i/17;y=base-31+rng.uniform(-4,4)
        rx=rng.uniform(18,26);ry=rng.uniform(20,31)
        c.oval((x,y),rx,ry,'#577b61',None)
        for j in range(22):
            a=rng.uniform(-.8,.8);b=rng.uniform(-.85,.55)
            if a*a+b*b<.85:
                c.oval((x+a*rx,y+b*ry),rng.uniform(2,6),rng.uniform(2,4),rng.choice(('#6b9068','#87a57b','#4c7059','#9fb28a')),None)
        if variant:
            for j in range(4):
                c.disk((x+rng.uniform(-9,9),y+rng.uniform(-14,2)),2,rng.choice(('#d7b57f','#d6a5a1','#f0d7a7')),None)


def cypress(c):
    w,h=c.size; rng=Random(2770);base=h-15
    for i in range(3):
        x=w*(.21+.29*i); ht=(h-35)*(.82 if i==1 else .68)
        rect(c,x-3,base-ht*.38,x+3,base,'#80745c')
        pts=[(x,base-ht),(x+15,base-ht*.73),(x+23,base-ht*.37),(x+14,base-9),(x-14,base-9),(x-23,base-ht*.37),(x-15,base-ht*.73)]
        c.poly(pts,'#557c69',None)
        for j in range(95):
            y=rng.uniform(base-ht*.94,base-16); t=(base-y)/ht; dx=18*sin(pi*t)**.6
            xx=x+rng.uniform(-dx,dx);c.line([(xx,y),(xx+rng.uniform(-2,3),y-4)],rng.choice(('#6c9276','#446b5b','#83a185')),1.5)


def rail(c):
    w,h=c.size; foot=h-14; top=16
    rect(c,14,foot-12,w-14,foot,'#b4a58e')
    for x in range(26,w-25,32):
        c.poly([(x-7,foot-12),(x-3,foot-23),(x-5,top+12),(x+5,top+12),(x+3,foot-23),(x+7,foot-12)],'#d9cbb0',None)
        c.line([(x-3,top+15),(x-2,foot-24)],'#f0e6d1',1.3)
    rect(c,14,top,w-14,top+12,'#e6dbc2');rect(c,14,top+10,w-14,top+14,'#b4a48b')


def entrance(c):
    w,h=c.size; x=w/2; top=10; foot=h-10
    arch(c,x,top,w-18,foot-top,'#e8d7b6')
    arch(c,x,top+4,w-26,foot-top-4,'#3e627e')
    for dx in (-8,0,8):
        c.line([(x+dx,top+20),(x+dx,foot-2)],'#7392a5',1.3)
    rect(c,x-12,foot-20,x+12,foot-17,'#9c845a')
    c.disk((x+7,foot-29),2.3,'#d9ba7d',None)


def integral_height(t, variant):
    """Mountain elevation f(t), 0 <= t <= 1, in normalized height units.

    The window makes the two ends meet the same baseline. A sum of smooth
    Gaussian peaks or a polynomial bump gives the silhouette, not a drawn
    plot pasted on a mountain. The last term preserves a rocky shoulder.
    """
    if variant == 0:
        f = (.67*exp(-((t-.26)/.105)**2) + .91*exp(-((t-.66)/.125)**2)
             + .24*exp(-((t-.85)/.065)**2))
    else:
        f = (.83*max(0., 1-((t-.30)/.25)**2)**2
             + .74*max(0., 1-((t-.75)/.23)**2)**2
             + .16*sin(3*pi*t)**2)
    return f * min(1., 12*t, 12*(1-t))


def integral_ridge(c, variant):
    w,h=c.size; x0,x1=18,w-18; foot=h-17; height=h-43
    def xy(t): return (x0+(x1-x0)*t, foot-height*integral_height(t,variant))
    crest=[xy(i/320) for i in range(321)]
    shape=crest+[(x1,foot),(x0,foot)]
    c.poly(shape,'#859fb8' if variant==0 else '#8ba5b6',None)
    d=Canvas(c.size,super_scale=c.s)
    # Rock faces follow the curve; a few faceted shoulders remain.
    rng=Random(8140+variant)
    for i in range(24):
        a,b=i/24,(i+1)/24; pa,pb=xy(a),xy(b)
        m=(pa[0]+(pb[0]-pa[0])*.62, max(pa[1],pb[1])+(foot-max(pa[1],pb[1]))*.34)
        d.poly([pa,pb,m,(pb[0]+10,foot),(pa[0]-9,foot)],rng.choice(('#9bb1c5','#a6bacb','#94aabd','#a0b5c8','#91a9c0')),None)
        if i%4==0:
            d.poly([pa,pb,m], '#b8c9d6',None)
    # Lower sums of f: actual inscribed rectangular strata, not arbitrary
    # lines. Keep their contrast close to the stone so they read as geology.
    n=19 if variant==0 else 15
    for i in range(n):
        a,b=i/n,(i+1)/n
        lower=min(integral_height(a+(b-a)*j/24,variant) for j in range(25))
        if lower<.06: continue
        x=x0+(x1-x0)*a; xx=x0+(x1-x0)*b; y=foot-height*lower
        d.poly([(x,y),(xx,y),(xx,foot),(x,foot)],(73,110,144,22 if i%2 else 42),None)
        d.line([(x,y),(xx,y)],(214,227,234,150),1.4)
        d.line([(x,y),(x,foot)],(91,125,154,115),1.3)
    clipped(c,d,contour_mask(c,shape))
    c.line(crest,'#c0d3df',2.0)


def locus(c):
    """A suspended planar geometric locus, not a model of the world manifold."""
    w,h=c.size; cy=h/2; r=87; x=w/2
    for dx,col in ((-45,'#9ab6cc'),(45,'#b3b9a4')):
        c.line([(x+dx+r*cos(i*pi/64),cy+r*sin(i*pi/64)) for i in range(128)],col,5,True)
        c.line([(x+dx+(r-3)*cos(i*pi/64),cy+(r-3)*sin(i*pi/64)) for i in range(128)],'#e0e7e4',1.5,True)
    y=(r*r-45*45)**.5
    c.line([(x,cy-y),(x,cy+y)],'#c3cbd0',2.5)
    for yy in (cy-y,cy+y): c.disk((x,yy),4,'#e0c28e','#9ba8b2',1)


# Explicit graph data, independent of the painter. The three grounded
# components are connected only through the ground line. The BR and RB
# stalks are +1/2 and -1/2; the mixed component is a game, not asserted
# to be a surreal number. Future cut logic can reuse these node/edge IDs.
HACKENBUSH_NODES = {
    'L0':(51,240), 'L1':(46,181), 'L2':(66,139),
    'M0':(154,240), 'M1':(154,179), 'M2':(119,130), 'M3':(181,119),
    'M4':(90,85), 'M5':(136,71), 'M6':(161,59), 'M7':(222,79),
    'M8':(203,36), 'M9':(104,36), 'M10':(150,25),
    'R0':(257,240), 'R1':(263,180), 'R2':(244,139),
}
HACKENBUSH_EDGES = (
    ('L0','L1','blue'),('L1','L2','red'),
    ('M0','M1','green'),('M1','M2','blue'),('M1','M3','red'),
    ('M2','M4','red'),('M2','M5','blue'),('M3','M6','green'),('M3','M7','blue'),
    ('M6','M8','red'),('M4','M9','green'),('M5','M10','red'),
    ('R0','R1','red'),('R1','R2','blue'),
)
HACKENBUSH_GROUND = ('L0','M0','R0')
BRANCH_COLORS = {
    'blue':('#254e86','#397dc2','#8fc9ef'),
    'red':('#823e40','#c9534b','#f2a08a'),
    'green':('#356b4c','#58a76b','#b0d88d'),
}


def hackenbush(c):
    # Frontal living graph in a limestone garden bed. Each edge is one
    # color all the way between junctions; no foliage obscures adjacency.
    stone(c,18,240,290,278,8129,18,44)
    rect(c,13,239,295,249,'#ded2b5')
    rect(c,20,234,288,240,'#6c7455')
    for i in range(26,285,12):
        c.line([(i,237),(i+4,234)],'#a2aa78',1.4)
    for a,b,color in HACKENBUSH_EDGES:
        p,q=HACKENBUSH_NODES[a],HACKENBUSH_NODES[b]
        dark,base,light=BRANCH_COLORS[color]
        c.line([p,q],dark,10)
        c.line([p,q],base,7.5)
        c.line([(p[0]-1.6,p[1]),(q[0]-1.6,q[1])],light,1.8)
    # Small neutral junctions separate edge colors. Terminal buds are
    # simply rounded ends, not new graph edges.
    degree={n:0 for n in HACKENBUSH_NODES}
    for a,b,_ in HACKENBUSH_EDGES: degree[a]+=1; degree[b]+=1
    for n,(x,y) in HACKENBUSH_NODES.items():
        if degree[n]>1: c.disk((x,y),4.6,'#d9cda9','#57655c',1.3)
        elif n in HACKENBUSH_GROUND: c.disk((x,y),5,'#8b8063','#525c4c',1.2)
    rect(c,18,273,290,278,'#b0a186')


# The following buildings use their mathematical construction as the mass
# of the building. All apertures are transparent. All faces are XY elevations.
LIME='#e5d8bd'; LIGHT='#f6ebd2'; JOINT='#a69a83'; LAPIS='#456f9b'; GLASS='#42677e'; GOLD='#bd9558'


def ring_points(cx,cy,r,a=0,b=2*pi,n=120):
    return [(cx+r*cos(a+(b-a)*i/n),cy+r*sin(a+(b-a)*i/n)) for i in range(n+1)]


def sector(c,cx,cy,ro,ri,a,b,col):
    c.poly(ring_points(cx,cy,ro,a,b,18)+ring_points(cx,cy,ri,a,b,18)[::-1],col,None)


def cornice(c,x0,x1,y):
    rect(c,x0,y,x1,y+9,JOINT);rect(c,x0-4,y-5,x1+4,y+2,LIGHT)


def annular_archive(c):
    """An annular library with a real open central court in its elevation."""
    w,h=c.size; x=w/2; y=246; ro=216; ri=118; foot=h-16
    # Stone podium and buttresses meet the ring below its central opening.
    stone(c,76,440,w-76,foot,9101,24,49)
    for xx in (112, w-112):
        stone(c,xx-32,366,xx+32,foot,9102+int(xx),23,37)
        cornice(c,xx-35,xx+35,414)
    for xx in range(115,w-90,58): window(c,xx,foot-64,23,38)
    cornice(c,76,w-76,foot-13)
    # Each voussoir is a room bay, not a drawn mathematical label.
    n=32
    for i in range(n):
        a=2*pi*i/n;b=2*pi*(i+1)/n
        sector(c,x,y,ro,ri,a,b-.004,('#d7c6a8','#e5d8bd','#dfd0b4','#e9dec8')[i%4])
        sector(c,x,y,ro-16,ro-29,a+.022,b-.022,LAPIS)
        sector(c,x,y,ro-39,ri+23,a+.035,b-.035,GLASS)
        sector(c,x,y,ro-41,ri+45,a+.045,b-.045,'#729bb1')
        m=(a+b)/2
        c.line([(x+(ri+24)*cos(m),y+(ri+24)*sin(m)),(x+(ro-39)*cos(m),y+(ro-39)*sin(m))],LIGHT,1.5)
        c.line([(x+ri*cos(a),y+ri*sin(a)),(x+ro*cos(a),y+ro*sin(a))],JOINT,1.2)
    for r,col,sw in ((ro,LIGHT,6),(ro-12,JOINT,2),(ro-33,LIGHT,4),(ri+15,GOLD,3),(ri,LIGHT,7)):
        c.line(ring_points(x,y,r),col,sw,True)
    # The courtyard is not painted sky. No bridge crosses the aperture.
    for i in range(12):
        a=2*pi*i/12
        c.disk((x+(ro-7)*cos(a),y+(ro-7)*sin(a)),3.5,GOLD,None)
    cornice(c,76,w-76,foot-92)


def hyperbolic_tower(c):
    """A tower with a hyperbolic elevation and a ruled-looking lattice."""
    w,h=c.size;x=w/2;top=38;bot=h-65;foot=h-16
    def half(t): return 63*(1+5.5*(t-.5)**2)**.5
    def edge(t,sign):return (x+sign*half(t),top+(bot-top)*t)
    left=[edge(i/100,-1) for i in range(101)];right=[edge(i/100,1) for i in range(101)]
    shape=left+right[::-1]
    c.poly(shape,'#42697f',None)
    d=Canvas(c.size,super_scale=c.s)
    # Glass floors and diagonal lattice members are clipped to the facade.
    for j in range(15):
        y=top+(bot-top)*j/15
        rect(d,20,y+3,w-20,y+(bot-top)/15-5,('#7299ad','#648ba3','#80a4b4')[j%3])
        rect(d,20,y,w-20,y+4,LIME)
    for i in range(-5,6):
        for s in (-1,1):
            c0=x+i*31
            d.line([(c0-s*143,top),(c0+s*143,bot)],'#d6c7a9',4)
            d.line([(c0-s*143+2,top),(c0+s*143+2,bot)],'#f0e3c7',1.1)
    clipped(c,d,contour_mask(c,shape))
    c.line(left,JOINT,10);c.line(right,JOINT,10)
    c.line(left,LIGHT,5);c.line(right,LIGHT,5)
    for t in (0,.25,.5,.75,1):
        a,b=edge(t,-1),edge(t,1)
        rect(c,a[0]-7,a[1]-5,b[0]+7,b[1]+6,LIME)
        c.line([(a[0]-7,a[1]-5),(b[0]+7,b[1]-5)],LIGHT,3)
    stone(c,x-120,bot+6,x+120,foot,9120,18,42)
    for xx in (x-77,x-25,x+25,x+77):window(c,xx,bot+17,19,24)
    cornice(c,x-120,x+120,foot-8)
    # A narrow crown, rather than a conventional dome.
    c.poly([(x-101,top-5),(x-74,top-22),(x+74,top-22),(x+101,top-5)],LAPIS,LIGHT,2)


def sierpinski_college(c):
    """A finite Sierpinski-inspired masonry complex with open triangles."""
    w,h=c.size;foot=h-16; a=(w/2,24);b=(45,foot-35);d=(w-45,foot-35)
    def mid(p,q):return ((p[0]+q[0])/2,(p[1]+q[1])/2)
    def tri(p,q,r,depth):
        if depth==0:
            c.poly([p,q,r],LIME,JOINT,2)
            # A triangular glazed bay follows each surviving solid cell.
            cx=(p[0]+q[0]+r[0])/3;cy=(p[1]+q[1]+r[1])/3
            pts=[(cx+(v[0]-cx)*.69,cy+(v[1]-cy)*.69) for v in (p,q,r)]
            c.poly(pts,GLASS,LIGHT,3)
            # Horizontal floor slabs and mullions inside each triangular bay.
            pane=Canvas(c.size,super_scale=c.s)
            x0=min(v[0] for v in pts);x1=max(v[0] for v in pts)
            y0=min(v[1] for v in pts);y1=max(v[1] for v in pts)
            for j in range(1,5):
                yy=y0+(y1-y0)*j/5
                pane.line([(x0,yy),(x1,yy)],LIGHT,2.8)
                pane.line([(x0,yy+3),(x1,yy+3)],'#779bad',1.4)
            for j in range(1,5):
                xx=x0+(x1-x0)*j/5
                pane.line([(xx,y0),(xx,y1)],'#a8c3cc',1.5)
            clipped(c,pane,contour_mask(c,pts))
            return
        pq,qr,rp=mid(p,q),mid(q,r),mid(r,p)
        tri(p,pq,rp,depth-1);tri(pq,q,qr,depth-1);tri(rp,qr,r,depth-1)
        # Stone edges reinforce the recursive openings without filling them.
        c.line([pq,qr,rp],LIGHT,6,True)
        c.line([pq,qr,rp],GOLD,1.4,True)
    tri(a,b,d,2)
    c.line([a,b,d],LIGHT,8,True)
    c.line([a,b,d],JOINT,1.6,True)
    stone(c,34,foot-35,w-34,foot,9129,18,43)
    cornice(c,34,w-34,foot-35)
    for x in range(68,w-60,47): window(c,x,foot-29,18,19)


def spiral_conservatory(c):
    """A glazed gallery on a logarithmic spiral in the facade plane."""
    w,h=c.size; x=w*.50;y=h*.49;foot=h-16
    # One broad ribbon of rooms follows r = r0 exp(k theta).
    # Its inner edge and outer edge are offset from the same centerline.
    def point(t,offset=0):
        r=24*exp(.205*t)+offset
        a=t-2.35
        return (x+r*cos(a),y+r*sin(a))
    t0,t1=2.0,10.1
    # A low inhabited base and a pair of supporting columns.
    stone(c,62,foot-82,w-62,foot,9132,22,50)
    for xx in range(105,w-80,62):window(c,xx,foot-65,27,41)
    # Supports meet the actual ribbon at sampled positions.
    for t in (5.8,8.3):
        xx,yy=point(t,0)
        stone(c,xx-13,yy,xx+13,foot-80,9133+int(xx),20,22)
        cornice(c,xx-16,xx+16,foot-83)
    for i in range(48):
        a=t0+(t1-t0)*i/48;b=t0+(t1-t0)*(i+1)/48
        def ribbon(lo,hi,aa=a,bb=b):
            ts=[aa+(bb-aa)*j/8 for j in range(9)]
            return [point(t,hi) for t in ts]+[point(t,lo) for t in ts[::-1]]
        c.poly(ribbon(-23,23),LIME,None)
        c.poly(ribbon(-16,16,a+.014,b-.014),('#49788f','#719aa8','#5e8b9e')[i%3],None)
        c.line([point(a,-23),point(a,23)],LIGHT,2.5)
    for offset,col,sw in ((-23,LIGHT,4),(23,LIGHT,5),(19,GOLD,1.6)):
        c.line([point(t0+(t1-t0)*i/240,offset) for i in range(241)],col,sw)
    cornice(c,62,w-62,foot-82)


# V4: affine elevations. All points are in the XY plane. The same small
# module can be transformed without rendering a mesh or sampling a field.
def affine_block(c, x, foot, width, height, shear, taper, variant):
    # u is a horizontal floor coordinate; v is height above the foot.
    # A constant shear gives parallel walls. Taper is optional and linear.
    def p(u,v):
        return (x+width*(u-.5)*(1+taper*v)+shear*v,foot-height*v)
    def cell(u0,v0,u1,v1,col,edge=None,sw=1):
        c.poly([p(u0,v0),p(u1,v0),p(u1,v1),p(u0,v1)],col,edge,sw)
    colors=('#d9cbb2','#e8dfcc','#c4d1c8','#d4c1a8')
    cell(0,0,1,1,colors[variant%4],JOINT,1.4)
    rows=max(2,round(height/44)); cols=max(2,round(width/43))
    for j in range(rows):
        v0=j/rows;v1=(j+1)/rows
        cell(0,v0,1,v0+.018,LIGHT)
        for i in range(cols):
            u0=(i+.17)/cols;u1=(i+.83)/cols
            cell(u0,v0+.19/rows,u1,v1-.16/rows,LIGHT)
            cell(u0+.027,v0+.24/rows,u1-.027,v1-.21/rows,('#456e91','#638da0','#547d8e')[(i+j+variant)%3])
            c.line([p((u0+u1)/2,v0+.24/rows),p((u0+u1)/2,v1-.21/rows)],'#abc2ca',1.2)
    for u in (0,.5,1):c.line([p(u,0),p(u,1)],LIGHT,4)
    cell(-.045,.96,1.045,1.025,LIME,JOINT,1.3)
    cell(-.045,1.025,1.045,1.055,LAPIS if variant%2==0 else '#b57658',LIGHT,1.3)


def affine_skyline(c,variant):
    w,h=c.size;foot=h-16
    # A row of related buildings: same coordinate system, different matrices.
    # Leave air between the upper levels. Their feet share a datum.
    layouts=(
        ((105,105,175,-22,0),(280,115,245,26,-.05),(465,110,200,-26,.05),(650,112,220,24,.05)),
        ((110,112,245,28,-.10),(290,112,162,-24,.05),(475,116,252,25,-.10),(660,112,193,-20,.05)),
    )
    blocks=layouts[variant%2]
    # Connect adjacent feet. Paint the galleries behind the taller blocks.
    for left,right in zip(blocks,blocks[1:]):
        a=left[0]+left[1]/2-10;b=right[0]-right[1]/2+10
        rect(c,a,foot-46,b,foot,'#d8cbb2');cornice(c,a,b,foot-46)
        window(c,(a+b)/2,foot-33,18,22)
    for i,(x,width,height,shear,taper) in enumerate(blocks):
        affine_block(c,x,foot,width,height,shear,taper,i+variant)


def ellipse_hall(c):
    # The same unit circle under three diagonal linear maps. The two
    # principal directions of each ellipse determine its window bays.
    w,h=c.size;foot=h-16
    rect(c,40,foot-82,w-40,foot,'#d5c7ac')
    cornice(c,40,w-40,foot-82)
    for xx in range(70,w-55,50):window(c,xx,foot-62,22,37)
    for i,(x,rx,ry) in enumerate(((165,118,70),(390,101,110),(615,118,70))):
        cy=foot-81-ry
        def e(t,r=1):return (x+rx*r*cos(t),cy+ry*r*sin(t))
        c.poly([e(2*pi*j/96) for j in range(96)],LIME,JOINT,2)
        c.poly([e(2*pi*j/96,.83) for j in range(96)],GLASS,LIGHT,3)
        # Radial bays and the major/minor axes share the same ellipse map.
        for j in range(16):
            a=2*pi*j/16+.055;b=2*pi*(j+1)/16-.055
            c.poly([e(a,.75),e(b,.75),e(b,.39),e(a,.39)],('#6b98ac','#537e98','#7fa3ad')[j%3],None)
            c.line([e(a,.38),e(a,.83)],LIGHT,2)
        for t in (0,pi/2):c.line([e(t,.83),e(t+pi,.83)],LIME,5)
        c.poly([e(2*pi*j/64,.37) for j in range(64)],'#759eaf',LIGHT,3)
        c.disk((x,cy),5,GOLD,LIGHT,1)
        # Horizontal lower connection, not an oblique surface.
        rect(c,x-30,foot-100,x+30,foot-80,LIME)
        c.line([(x-30,foot-100),(x+30,foot-100)],LIGHT,2)
    cornice(c,40,w-40,foot-8)


def lattice_hall(c):
    # An inhabited oblique lattice with a real open middle bay. Each cell
    # is an affine image of a square. Only a finite set of cells is painted.
    w,h=c.size;foot=h-16
    u=(64,0);v=(29,-47);origin=(60,foot-48)
    def p(i,j):return (origin[0]+i*u[0]+j*v[0],origin[1]+i*u[1]+j*v[1])
    # The wings connect by a high bridge, leaving a large aperture below.
    cells=[(i,j) for j in range(5) for i in range(8)
           if (j==4 or i in (0,1,2,5,6,7)) and not (j==4 and i in (0,7))]
    for i,j in cells:
        pts=[p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)]
        c.poly(pts,('#e3d5b8','#d4c6a9','#e8ddc7')[(i+j)%3],JOINT,1.4)
        pane=[p(i+.12,j+.15),p(i+.88,j+.15),p(i+.88,j+.85),p(i+.12,j+.85)]
        c.poly(pane,('#47768e','#638fa5','#7399a8')[(i+2*j)%3],LIGHT,2.3)
        c.line([p(i+.5,j+.15),p(i+.5,j+.85)],'#a9c4ca',1.4)
        c.line([p(i+.12,j+.5),p(i+.88,j+.5)],'#a9c4ca',1.4)
    # Separate podiums preserve the open gap at ground level.
    for a,b in ((40,263),(380,606)):
        rect(c,a,foot-48,b,foot,'#d2c3a7');cornice(c,a,b,foot-48)
        for x in range(a+24,b-16,44):window(c,x,foot-37,18,25)
    # Top rail follows the basis, with no extruded depth.
    for i in range(1,7):
        c.line([p(i,5),p(i+1,5)],LIGHT,5)
        c.disk(p(i,5),3.2,GOLD,None)


# V5: entry elevations at one logical pixel per world unit. The three
# interiors have 48 x 96 exit zones. The entry apertures use that same size.
# Only the facade studies use these assets until the street is enlarged.
ENTRY_WIDTH = 48
ENTRY_HEIGHT = 96


def full_entry(c, x, foot):
    top = foot-ENTRY_HEIGHT
    arch(c,x,top-9,ENTRY_WIDTH+20,ENTRY_HEIGHT+9,LIGHT)
    arch(c,x,top,ENTRY_WIDTH,ENTRY_HEIGHT,'#355873')
    for dx in (-14,0,14):
        c.line([(x+dx,top+26),(x+dx,foot-2)],'#7392a5',1.7)
    c.line([(x-22,foot-24),(x+22,foot-24)],GOLD,2)
    c.disk((x+12,foot-43),2.7,GOLD,None)


def affine_wing(c,x0,x1,foot,height,shear,cols,variant=0):
    # One high hall with a clerestory, not many miniature floors.
    def p(u,v): return (x0+(x1-x0)*u+shear*v,foot-height*v)
    def cell(a,b,d,e,col,edge=None,sw=1):
        c.poly([p(a,b),p(d,b),p(d,e),p(a,e)],col,edge,sw)
    cell(0,0,1,1,LIME,JOINT,2)
    for j in range(1,10):
        c.line([p(0,j/10),p(1,j/10)],'#cbbda4',1.2)
    for i in range(cols):
        a=(i+.15)/cols;b=(i+.85)/cols
        for lo,hi in ((.16,.54),(.67,.88)):
            cell(a,lo,b,hi,LIGHT,JOINT,1.4)
            cell(a+.018,lo+.025,b-.018,hi-.025,('#4d7891','#608a9f','#7295a4')[(i+variant)%3])
            c.line([p((a+b)/2,lo+.025),p((a+b)/2,hi-.025)],'#b4cbd0',2)
            c.line([p(a+.018,(lo+hi)/2),p(b-.018,(lo+hi)/2)],'#b4cbd0',2)
    for u in (0,1): c.line([p(u,0),p(u,1)],LIGHT,6)
    cell(-.02,.965,1.02,1.015,LIGHT,JOINT,1.5)


def scale_cafe(c):
    w,h=c.size; foot=h-16; x=w/2
    # The 720-unit facade has two related affine wings. The entrance and
    # main floor remain vertical. The windows are sized for the cafe hall.
    stone(c,x-130,foot-280,x+130,foot,5159,28,52)
    affine_wing(c,48,302,foot,280,-24,3,0)
    affine_wing(c,w-302,w-48,foot,280,24,3,1)
    stone(c,x-88,foot-300,x+88,foot,5160,28,52)
    full_entry(c,x,foot)
    window(c,x,foot-260,68,90)
    # Two sinusoidal roof crests share the same horizontal eave.
    a,b=34,w-34; y=foot-286
    pts=[(a+(b-a)*i/128,y-76*sin(2*pi*i/128)**2) for i in range(129)]
    c.poly(pts+[(b,y),(a,y)],'#b87860',None)
    for f in (.25,.5,.75):
        c.line([(xx,y+(yy-y)*f) for xx,yy in pts],'#dca28a',1.6)
    c.line(pts,LIGHT,3)
    cornice(c,a,b,y)
    # The sign is over the only actual entrance.
    rect(c,x-62,foot-133,x+62,foot-112,'#526d69')
    c.line([(x-54,foot-123),(x+54,foot-123)],GOLD,1.6)
    c.oval((x,foot-123),11,6,'#e9d4ad',None)


def scale_office(c):
    w,h=c.size;foot=h-16;x=w/2
    # Two oppositely sheared wings share a central vertical survey hall.
    stone(c,x-150,foot-308,x+150,foot,5169,26,55)
    affine_wing(c,40,x-135,foot,308,35,3,2)
    affine_wing(c,x+135,w-40,foot,308,-35,3,0)
    stone(c,x-110,foot-324,x+110,foot,5170,26,55)
    full_entry(c,x,foot)
    cy=foot-224;rx,ry=72,65
    pts=[(x+rx*cos(2*pi*i/96),cy+ry*sin(2*pi*i/96)) for i in range(96)]
    c.poly(pts,LIGHT,JOINT,2)
    c.oval((x,cy),rx-8,ry-8,GLASS,None)
    for i in range(12):
        a=2*pi*i/12
        c.line([(x,cy),(x+(rx-8)*cos(a),cy+(ry-8)*sin(a))],LIGHT,2)
    c.oval((x,cy),20,18,'#7197ac',LIGHT,2)
    # A parabola is the roof, not a painted graph on a gable.
    a,b=x-132,x+132;y=foot-324
    crest=[(a+(b-a)*i/64,y-56*4*(i/64)*(1-i/64)) for i in range(65)]
    c.poly(crest+[(b,y),(a,y)],LAPIS,None)
    c.line(crest,LIGHT,3);cornice(c,a,b,y)
    for xx in (x-106,x+106): c.line([(xx,foot),(xx,foot-324)],LIGHT,5)


def scale_observatory(c):
    w,h=c.size;foot=h-16;x=w/2
    # The drum and elliptical dome have the scale of the telescope room.
    a,b=32,w-32;eave=foot-390
    stone(c,a,eave,b,foot,5180,30,60)
    full_entry(c,x,foot)
    for xx in (x-240,x-120,x+120,x+240):
        window(c,xx,foot-150,56,100)
        window(c,xx,foot-320,44,82)
    cornice(c,a,b,eave);cornice(c,a,b,foot-190)
    rx=(b-a)/2;ry=240
    def e(t):return (x+rx*cos(t),eave-ry*sin(t))
    c.poly([e(pi*i/128) for i in range(129)],'#7897b1',None)
    for i in range(1,12):
        t=pi*i/12
        c.line([(x+rx*cos(t)*(1-v),eave-ry*(sin(t)*(1-v)+v)) for v in (j/32 for j in range(33))],LIGHT,2)
    for f in (.25,.5,.75):
        dx=rx*(1-f*f)**.5;yy=eave-ry*f
        c.line([(x-dx,yy),(x+dx,yy)],'#a9bdce',2)
    c.line([e(pi*i/128) for i in range(129)],LIGHT,4)
    rect(c,x-12,eave-ry+7,x+12,eave,'#304b62')
    c.line([(x,eave-ry*.55),(x+65,eave-ry-8)],GOLD,9)
    c.line([(x,eave-ry*.55),(x+65,eave-ry-8)],LIGHT,2)
    cornice(c,a,b,eave)


# V6: the foundations are architecture, with open bays and an underside.
def vault_bay(c):
    w,h=c.size; x=w/2; top=16; foot=h-16; rx=236; ry=100; spring=166
    stone(c,14,top,w-14,foot,6130,27,58)
    def curve(a,outer=0):
        return (x+(rx+outer)*cos(a),spring-(ry+outer)*sin(a))
    opening=[(x-rx,foot+2)]+[curve(pi*(1-i/64)) for i in range(65)]+[(x+rx,foot+2)]
    c.poly(opening,(0,0,0,0),None)
    # Radial voussoirs and an inset band following the elliptical vault.
    for i in range(17):
        a=pi*i/17;b=pi*(i+1)/17-.009
        p=[curve(a+(b-a)*j/6,24) for j in range(7)]+[curve(a+(b-a)*j/6) for j in range(6,-1,-1)]
        c.poly(p,('#d5c5a8','#e8dcc3','#c8b89e')[i%3],JOINT,1)
    c.line([curve(pi*i/64) for i in range(65)],LIGHT,4)
    for xx in (x-rx,x+rx):
        rect(c,xx-12 if xx<x else xx,spring,xx if xx<x else xx+12,foot,'#b4a48a')
        c.line([(xx,spring),(xx,foot)],LIGHT,3)
    cornice(c,18,w-18,top+10)
    # A small triangular mosaic in each spandrel, not a fake door.
    for xx in (52,w-52):
        c.poly([(xx,54),(xx+17,83),(xx-17,83)],LAPIS,LIGHT,2)
        c.poly([(xx,65),(xx+8,79),(xx-8,79)],GOLD,None)


def vault_back(c,open_air=False):
    w,h=c.size; foot=h-16
    rect(c,14,16,w-14,foot,'#596a73')
    rng=Random(6137)
    for j,y in enumerate(range(17,foot,26)):
        x=15-(30 if j%2 else 0)
        while x<w-14:
            a=max(15,x+1); b=min(w-15,x+58)
            if a<b:
                rect(c,a,y+1,b,min(foot-1,y+24),rng.choice(('#8c9896','#929d98','#83928f','#9ba39a','#879692')))
                c.line([(a,y+2),(b,y+2)],'#aeb4a9',1)
            x+=60
    rect(c,14,foot-28,w-14,foot,'#718381')
    rect(c,14,20,w-14,30,'#a9b1a4')
    for x in (110,w-110):
        if open_air:
            arch(c,x,65,104,156,'#b9b8a6')
            arch(c,x,72,86,143,(0,0,0,0))
            # mullions are real silhouettes over the opening.
            c.line([(x,84),(x,213)],'#b9b8a6',4)
        else:
            arch(c,x,68,94,122,'#b6b9a9')
            arch(c,x,74,80,112,'#536e80')
            c.line([(x,82),(x,185)],'#9cafa9',2)
        c.line([(x-54,224 if open_air else 194),(x+54,224 if open_air else 194)],'#d3cbb5',5)
    # Brass wall lamps flank the proposed door locations.
    for x in (w*.34,w*.66):
        c.oval((x,foot-137),22,30,(191,165,105,95),None)
        c.line([(x-9,foot-151),(x,foot-160),(x+9,foot-151)],'#645e4e',3)
        c.poly([(x-8,foot-151),(x+8,foot-151),(x+6,foot-132),(x-6,foot-132)],'#f4dca0','#857450',2)
        c.line([(x,foot-151),(x,foot-132)],'#b29a67',1.5)


def vault_door(c):
    w,h=c.size;foot=h-16;x=w/2
    full_entry(c,x,foot)
    # A small brass lintel plate, left blank until a room is assigned.
    rect(c,x-20,foot-118,x+20,foot-110,'#9d8c62')


def sky_bridge(c):
    w,h=c.size; a,b=14,w-14; top=16; bot=h-16
    rect(c,a,top,b,top+25,'#d7c9ad');cornice(c,a+4,b-4,top+4)
    rect(c,a,bot-12,b,bot,'#c1b49a')
    for i in range(8):
        x=a+(b-a)*i/8;xx=a+(b-a)*(i+1)/8
        c.poly([(x,top+25),(x+9,top+25),(xx,bot-12),(xx-9,bot-12)],'#d3c4a7',JOINT,1.2)
        c.poly([(xx-9,top+25),(xx,top+25),(x+9,bot-12),(x,bot-12)],'#e6d8bd',JOINT,1.2)
        c.line([(x,top+25),(x,bot-12)],LIGHT,4)
    c.line([(a,top+25),(b,top+25)],LIGHT,3)
    c.line([(a,bot-12),(b,bot-12)],LIGHT,3)


def hanging_pier(c):
    w,h=c.size; x=w/2; top=16; foot=h-16
    # Inverted stepped stone buttress, frontal elevation, not a rock slab.
    shape=[(18,top),(w-18,top),(w-18,70),(w-60,70),(w-60,145),(w-102,145),(w-102,220),(x+46,220),(x+46,foot-28),(x,foot),(x-46,foot-28),(x-46,220),(102,220),(102,145),(60,145),(60,70),(18,70)]
    d=Canvas(c.size,super_scale=c.s)
    stone(d,18,top,w-18,foot,6140,26,58)
    clipped(c,d,contour_mask(c,shape))
    c.line(shape,'#b2a58d',2,True)
    for y,half in ((70,w/2-18),(145,w/2-60),(220,w/2-102)):
        c.line([(x-half,y),(x+half,y)],LIGHT,4)
    c.poly([(x-18,86),(x+18,86),(x,122)],LAPIS,LIGHT,2)
    c.line([(x,145),(x,foot-30)],'#d4c6a9',5)


def fractal_tree(c,variant=0):
    w,h=c.size; foot=h-16; rng=Random(6148+variant)
    def branch(x,y,length,angle,depth,width):
        xx=x+length*sin(angle);yy=y-length*cos(angle)
        c.line([(x,y),(xx,yy)],'#746e53',width)
        if depth==0:
            for a in (-.85,-.15,.55,1.25):
                cx=xx+10*sin(angle+a);cy=yy-10*cos(angle+a)
                r=rng.uniform(6,10)
                c.poly([(cx+r*cos(pi*j/3+angle),cy+r*sin(pi*j/3+angle)) for j in range(6)],rng.choice(('#577e66','#7b9b72','#a5b28a','#668b72')),None)
                c.line([(xx,yy),(cx,cy)],'#71845f',1.3)
            return
        branch(xx,yy,length*.68,angle-.53,depth-1,width*.68)
        branch(xx,yy,length*.72,angle+.48,depth-1,width*.68)
    branch(w/2,foot,94,0,4,10)
    rect(c,w/2-36,foot-8,w/2+36,foot,'#a69b81')
    rect(c,w/2-40,foot-11,w/2+40,foot-7,'#e2d4b9')


def shaft_ladder(c):
    w,h=c.size; a,b=20,w-20; top,bot=16,h-16
    for x in (a,b):
        c.line([(x,top),(x,bot)],'#6c766d',8)
        c.line([(x-1,top),(x-1,bot)],'#c7b991',2)
    for y in range(top+8,bot,27):
        c.line([(a,y),(b,y)],'#b7a477',6)
        c.line([(a,y-1),(b,y-1)],LIGHT,1.4)
    for y in (top+20,bot-20):
        for x in (a,b):c.disk((x,y),5,GOLD,JOINT,1)


def sky_polytope(c):
    # A fixed linear projection of the 16 vertices of a 4-cube. This is
    # a planar drawing, not an expensive runtime 4D renderer.
    from itertools import product
    w,h=c.size; axes=((66,8),(10,65),(40,-34),(-28,-42))
    vertices=list(product((-1,1),repeat=4))
    def p(v):return (w/2+sum(a*u for (a,b),u in zip(axes,v)),h/2+sum(b*u for (a,b),u in zip(axes,v)))
    for v in vertices:
        for j in range(4):
            if v[j]<0:
                u=list(v);u[j]=1
                c.line([p(v),p(u)],('#dbe5e5','#d7dfd6','#b7d2d8','#c7c9dd')[j],2.6)
    for v in vertices:c.disk(p(v),3.2,'#e9e6d4',None)

GROUPS=(
 ('vault_bay',(620,350),vault_bay,'stone'),
 ('vault_back',(620,340),partial(vault_back,open_air=False),'stone'),
 ('vault_back_open',(620,340),partial(vault_back,open_air=True),'stone'),
 ('vault_door',(90,150),vault_door,'wood'),
 ('sky_bridge',(660,154),sky_bridge,'stone'),
 ('hanging_pier',(350,320),hanging_pier,'stone'),
 ('fractal_tree',(340,320),fractal_tree,'plant'),
 ('sky_polytope',(340,320),sky_polytope,'stone'),
 ('shaft_ladder',(90,404),shaft_ladder,'metal'),
 ('entry_door',(58,106),entrance,'wood'),
 ('scale_cafe',(788,410),scale_cafe,'stone'),
 ('scale_office',(920,430),scale_office,'stone'),
 ('scale_observatory',(784,670),scale_observatory,'stone'),
 ('cloud_a',(530,125),partial(cloud,variant=0),'air'),
 ('cloud_b',(530,125),partial(cloud,variant=1),'air'),
 ('ridge_a',(1000,400),partial(ridge,variant=0),'stone'),
 ('ridge_b',(1000,400),partial(ridge,variant=1),'stone'),
 ('hill_a',(900,230),partial(hill,variant=0),'soil'),
 ('hill_b',(900,230),partial(hill,variant=1),'soil'),
 ('skyline_a',(780,340),partial(affine_skyline,variant=0),'stone'),
 ('skyline_b',(780,340),partial(affine_skyline,variant=1),'stone'),
 ('retaining_plain',(660,340),partial(retaining,variant=0),'stone'),
 ('retaining_mosaic',(660,340),partial(retaining,variant=1),'stone'),
 ('arcade',(680,190),arcade,'stone'),
 ('garden_hedge',(620,110),partial(hedge,variant=0),'plant'),
 ('flower_hedge',(620,110),partial(hedge,variant=1),'plant'),
 ('cypress_grove',(210,190),cypress,'plant'),
 ('balustrade',(480,82),rail,'stone'),
 ('integral_ridge_a',(1000,400),partial(integral_ridge,variant=0),'stone'),
 ('integral_ridge_b',(1000,400),partial(integral_ridge,variant=1),'stone'),
 ('locus',(310,210),locus,'stone'),
 ('hackenbush',(308,294),hackenbush,'plant'),
 ('civic_a',(780,340),ellipse_hall,'stone'),
 ('civic_b',(780,340),lattice_hall,'stone'),
 ('annular_archive',(540,580),annular_archive,'stone'),
 ('hyperbolic_tower',(300,620),hyperbolic_tower,'stone'),
 ('sierpinski_college',(660,530),sierpinski_college,'stone'),
 ('spiral_conservatory',(570,530),spiral_conservatory,'stone'),
) + SKY_GROUPS
ART={'math_layer_'+name:flat_art(size,draw,material) for name,size,draw,material in GROUPS}
ROLES={name:('middle' if name.endswith('entry_door') or name.startswith('math_layer_scale_') else 'backdrop') for name in ART}
TARGETS=targets(ART)
