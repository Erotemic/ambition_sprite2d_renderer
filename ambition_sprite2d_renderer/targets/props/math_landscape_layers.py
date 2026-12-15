"""Math Dimension V11: static landscape elevations and abstract sky objects.

All terrain and vegetation share a 16-unit foot inset. The only unsupported
forms are explicitly mathematical objects. Curves, finite Voronoi cells,
finite graphs and linear maps are cheap, resolution-bounded constructions.
"""
from functools import partial
from math import cos, sin, pi, exp, sqrt, hypot, atan2
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import contour_mask, clipped
from .math_town_layers import BRANCH_COLORS, stone
from .math_biome_layers import leaf, box


def function_range(c, variant=0):
    w,h=c.size; foot=h-16; rng=Random(711+variant)
    # Gaussian mixtures and a compactly windowed Fourier sum. The mountain
    # is literally the region between its graph and a horizontal datum.
    def f(t):
        if variant==0:
            return .10+.65*exp(-((t-.24)/.12)**2)+.81*exp(-((t-.68)/.17)**2)+.18*exp(-((t-.89)/.05)**2)
        return .12+sin(pi*t)**2*(.44+.24*cos(5*pi*t)+.13*cos(13*pi*t+.5))
    def point(t):return (16+(w-32)*t,foot-(h-48)*f(t))
    crest=[point(i/180) for i in range(181)]
    outline=crest+[(w-16,foot),(16,foot)]
    palette=(('#718fa2','#8da9b5','#a3bbc0','#c6d4ce'),('#718f8d','#87a7a1','#a5bdb0','#d0d8ba'))[variant]
    c.poly(outline,palette[0],None)
    for j in range(1,6):
        line=[(x,min(foot-1,y+(foot-y)*j/6+4*sin(x*.023+j))) for x,y in crest]
        c.poly(line+[(w-16,foot),(16,foot)],palette[1 if j%2 else 0],None)
        c.line(line,palette[2],1.3)
    # Vertical integration slices terminate exactly at the graph, not above.
    for i in range(1,32):
        x,y=point(i/32); c.line([(x,y+2),(x,foot-2)],palette[2],1.4)
        if i%4==0:
            c.line([(x-3,foot-7),(x+3,foot-7)],palette[3],1.3)
    d=Canvas(c.size,super_scale=c.s)
    for _ in range(100):
        t=rng.random();x,y=point(t);yy=rng.uniform(y+2,foot-2)
        d.line([(x,yy),(x+rng.uniform(3,11),yy-1)],palette[2],.8)
    clipped(c,d,contour_mask(c,outline))
    c.line(crest,palette[3],2.8)


def dyadic_cliff(c):
    w,h=c.size; foot=h-16; left=16; right=w-16; span=right-left
    # A visible finite partial sum of 1/2 + 1/4 + ... . A last tiny residual
    # occupies the rest of the interval. This is a rock, not a new staircase.
    widths=[span/2**k for k in range(1,7)];widths.append(span-sum(widths))
    x=left; palette=('#a0a38a','#b4b49b','#9b9e85','#c2c3a5')
    for i,ww in enumerate(widths):
        top=foot-(h-40)*(1-.74**(i+1)); x1=x+ww
        box(c,x,top,x1,foot,palette[i%4]);box(c,x,top,x1,top+6,'#d1d2b2')
        for j in range(1,5):
            yy=top+(foot-top)*j/5
            c.line([(x,yy),(x1,yy)],'#858f7d',1.2)
        if ww>20:
            c.line([(x+ww*.33,top+7),(x+ww*.33,foot-2)],'#d1cdb0',1.5)
        x=x1


def clip_halfplane(poly,a,b):
    """Clip a convex polygon to points no farther from a than from b."""
    nx,ny=b[0]-a[0],b[1]-a[1]; k=(b[0]**2+b[1]**2-a[0]**2-a[1]**2)/2
    def dist(p):return nx*p[0]+ny*p[1]-k
    result=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        dp,dq=dist(p),dist(q)
        if dp<=0:result.append(p)
        if (dp<=0)!=(dq<=0):
            t=dp/(dp-dq);result.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
    return result


def voronoi_rock(c,variant=0):
    w,h=c.size; rng=Random(891+variant); foot=h-16
    crest=[(16+(w-32)*i/40,foot-(h-45)*sin(pi*i/40)**.72*(.82+.10*cos(i*.47+variant))) for i in range(41)]
    outline=crest+[(w-16,foot),(16,foot)]
    palette=(('#7c9998','#8da9a4','#a3b8a7','#b5c4b2','#73938e'),('#b6a68b','#c5b99a','#a99a86','#d0c4a5','#a0a18b'))[variant]
    sites=[(rng.uniform(16,w-16),rng.uniform(16,foot)) for _ in range(42)]
    d=Canvas(c.size,super_scale=c.s)
    for i,a in enumerate(sites):
        p=[(16,16),(w-16,16),(w-16,foot),(16,foot)]
        for j,b in enumerate(sites):
            if i!=j and p:p=clip_halfplane(p,a,b)
        if not p:continue
        d.poly(p,palette[i%len(palette)],palette[-1],2.2)
        # A fine inner facet follows the actual cell boundary.
        cx=sum(x for x,y in p)/len(p);cy=sum(y for x,y in p)/len(p)
        inner=[(cx+.85*(x-cx),cy+.85*(y-cy)) for x,y in p]
        d.line(inner,palette[3],1,True)
    clipped(c,d,contour_mask(c,outline));c.line(crest,palette[3],2.2)


def reeds(c,variant=0):
    w,h=c.size; rng=Random(800+variant); foot=h-16
    for i in range(21):
        x=43+(w-86)*i/20; height=rng.uniform(.3,.86)*(h-32); dx=rng.uniform(-13,13)
        c.line([(x,foot),(x+dx*.4,foot-height*.55),(x+dx,foot-height)],'#4d7967',2.5)
        for j in range(2):
            y=foot-height*(.24+j*.23)
            leaf(c,x,y,-.9 if (i+j)%2 else -2.2,height*.42,3.4,'#719b72','#a9bd89')
        if i%3==0:c.oval((x+dx,foot-height),3.2,9,'#937e58',None)


def hackenbush(c,variant=0):
    w,h=c.size; foot=h-16
    # Each stalk is a finite graph with an explicit ground vertex. The first
    # two variants are blue-red... and red-blue... dyadic stalks; the third
    # is a red/blue/green game, not asserted to be a surreal number.
    def edge(p,q,col,width):
        dark,base,light=BRANCH_COLORS[col]
        # Straight graph edges, with flat facets rather than rounded tubing.
        dx,dy=q[0]-p[0],q[1]-p[1]; norm=hypot(dx,dy)
        nx,ny=-dy/norm*width/2,dx/norm*width/2
        c.poly([(p[0]+nx,p[1]+ny),(q[0]+nx,q[1]+ny),
                (q[0]-nx,q[1]-ny),(p[0]-nx,p[1]-ny)],base,dark,1.4)
        c.line([(p[0]+nx*.55,p[1]+ny*.55),(q[0]+nx*.55,q[1]+ny*.55)],light,1.2)
    if variant<2:
        for i,(x,n) in enumerate(((w*.21,2),(w*.49,3),(w*.77,4))):
            p=(x,foot-2)
            for j in range(n):
                q=(x+((-1)**j)*11,foot-2-(j+1)*(h-48)/4)
                col=('blue' if variant==0 else 'red') if j==0 else ('red' if variant==0 else 'blue')
                edge(p,q,col,11-j*.8);p=q
            c.poly([(x-8,foot),(x-5,foot-5),(x+5,foot-5),(x+8,foot)],'#6e795d',None)
    else:
        # A connected, branching game; color is constant on each edge.
        points=[(.50,1),(.49,.77),(.35,.56),(.67,.54),(.21,.37),(.41,.31),(.59,.31),(.79,.30),(.12,.15),(.30,.12),(.48,.10),(.68,.12),(.87,.11)]
        p=[(x*w,24+y*(foot-26)) for x,y in points]
        edges=[(0,1,'green'),(1,2,'blue'),(1,3,'red'),(2,4,'red'),(2,5,'green'),(3,6,'blue'),(3,7,'green'),(4,8,'blue'),(4,9,'red'),(5,10,'blue'),(6,11,'red'),(7,12,'blue')]
        for a,b,col in edges:edge(p[a],p[b],col,14 if a==0 else 9)
        for i in range(1,8):c.disk(p[i],4.3,'#ded5ae','#657a6e',1.1)
        c.poly([(p[0][0]-11,foot),(p[0][0]-6,foot-5),(p[0][0]+6,foot-5),(p[0][0]+11,foot)],'#6e795d',None)


def converging_aqueduct(c):
    w,h=c.size; left,right=18,w-18; base=h-16; deck=34
    stone(c,left,deck,right,base,893,17,34)
    # Open arch cutouts, half-width toward the left (the dam is west).
    total=right-left; widths=[total/2**k for k in range(1,7)];widths.append(total-sum(widths))
    x=right
    for ww in widths:
        pier=max(3,ww*.10); a=x-ww+pier/2;b=x-pier/2; r=(b-a)/2; cx=(a+b)/2
        if r>2:
            spring=deck+29+min(65,r*.35);rise=min(r,70)
            arc=[(cx+r*cos(pi-i*pi/36),spring-rise*sin(i*pi/36)) for i in range(37)]
            # The arch crown cannot cut the deck, even for the largest span.
            spring=max(spring,deck+21+rise)
            arc=[(cx+r*cos(pi-i*pi/36),spring-rise*sin(i*pi/36)) for i in range(37)]
            c.poly([(a,base+2),*arc,(b,base+2)],(0,0,0,0),None)
            c.line(arc,'#eee2c5',max(2,min(6,r*.09)))
        x-=ww
    box(c,left,deck-8,right,deck+5,'#e9dec6');box(c,left,deck+5,right,deck+9,'#b1a38b')
    box(c,left,deck-11,right,deck-8,'#7bafb5')


def affine_cliff(c,variant=0):
    w,h=c.size; foot=h-16
    # Repeated affine images of a rectangular slab, with the same shear in
    # each local family. Each slab has its own vertical strata, not 3D tops.
    palette=(('#809e9c','#99b5ac','#aec2b1','#c6d0bc'),('#9d9eb2','#b1b1c1','#c4bec8','#d3cbd0'))[variant]
    for i in range(7):
        a=20+i*(w-55)/7; width=(w-65)/7+12; height=(h-52)*(.35+.6*sin(pi*(i+.6)/7)**2); shear=(.22 if variant==0 else -.24)*height
        top=foot-height
        p=[(a,foot),(a+width,foot),(a+width+shear,top),(a+shear,top)]
        # Keep the whole family within the frame; shift outer slabs inwards.
        shift=max(18-min(x for x,y in p),0)-max(max(x for x,y in p)-(w-18),0)
        p=[(x+shift,y) for x,y in p]
        c.poly(p,palette[i%3],palette[3],1.7)
        for j in range(1,6):
            t=j/6; c.line([(p[0][0]+t*shear,foot-t*height),(p[1][0]+t*shear,foot-t*height)],palette[3],1.5)
        for j in range(1,4):
            t=j/4; c.line([(p[0][0]+t*width,foot-1),(p[3][0]+t*width,top+2)],palette[0],1.1)


def eigenspace(c):
    w,h=c.size; cx,cy=w/2,h/2; theta=-.48; u=(cos(theta),sin(theta));v=(-u[1],u[0]);r=min(w,h)*.37
    def p(a,b):return (cx+r*(a*u[0]+b*v[0]),cy+r*(a*u[1]+b*v[1]))
    # Unit circle and image under a symmetric positive-definite map with
    # eigenvalues 1.65 and .53. Axes are its actual eigenvectors.
    c.poly([p(1.65*cos(i*pi/90),.53*sin(i*pi/90)) for i in range(180)],'#739fa9','#cce1d5',2.5)
    for j in range(-5,6):
        a=j/5; b=sqrt(max(0,1-a*a));c.line([p(1.65*a,-.53*b),p(1.65*a,.53*b)],'#a4c3c0',1.4)
        c.line([p(-1.65*b,.53*a),p(1.65*b,.53*a)],'#a4c3c0',1.4)
    c.line([p(cos(i*pi/90),sin(i*pi/90)) for i in range(181)],'#f0e4bd',2.6)
    for a,b,col in ((1.8,0,'#e8c37b'),(0,1.15,'#b6dbb5')):
        end=p(a,b);c.line([p(-a,-b),end],col,3.3)
        ang=atan2(end[1]-cy,end[0]-cx);c.poly([end,(end[0]-13*cos(ang-.35),end[1]-13*sin(ang-.35)),(end[0]-13*cos(ang+.35),end[1]-13*sin(ang+.35))],col,None)
    c.disk((cx,cy),4,'#e8e4c8',None)


def vector_field(c):
    w,h=c.size;cx,cy=w/2,h/2
    # Sample the linear saddle field (x,-y) on a bounded lattice.
    for i in range(-5,6):
        for j in range(-3,4):
            x,y=cx+i*36,cy+j*36; mag=hypot(i,j)
            if not mag:c.disk((x,y),3,'#e9dcb0',None);continue
            ux,uy=i/mag,-j/mag; length=9+mag*3.2;end=(x+ux*length,y+uy*length)
            col='#c8dcb5' if abs(i)>abs(j) else '#d8bd90'
            c.line([(x,y),end],col,2.5);c.poly([end,(end[0]-ux*8-uy*4,end[1]-uy*8+ux*4),(end[0]-ux*8+uy*4,end[1]-uy*8-ux*4)],col,None)


def subspace_planes(c):
    w,h=c.size;cx,cy=w/2,h/2
    # Two distinct projected planes through the same line. Their common
    # axis is the actual intersection, not two arbitrary overlapping grids.
    u=(w*.36,-h*.10);vs=((w*.07,h*.31),(-w*.10,h*.32))
    for j,v in enumerate(vs):
        def p(a,b):return (cx+a*u[0]+b*v[0],cy+a*u[1]+b*v[1])
        c.poly([p(-1,-1),p(1,-1),p(1,1),p(-1,1)],('#6d9ba6','#9d9ab7')[j],('#b9d4cf','#d9c8d7')[j],2.3)
        for i in range(-5,6):
            t=i/5;c.line([p(t,-1),p(t,1)],('#b9d4cf','#d9c8d7')[j],1.2)
            if i:c.line([p(-1,t),p(1,t)],('#b9d4cf','#d9c8d7')[j],1.2)
    c.line([(cx-u[0]*1.13,cy-u[1]*1.13),(cx+u[0]*1.13,cy+u[1]*1.13)],'#f0d69b',4)


GROUPS=(
    ('gaussian_range',(1040,480),partial(function_range,variant=0),'stone'),
    ('fourier_range',(1040,430),partial(function_range,variant=1),'stone'),
    ('dyadic_cliff',(800,300),dyadic_cliff,'stone'),
    ('voronoi_a',(580,320),partial(voronoi_rock,variant=0),'stone'),
    ('voronoi_b',(580,320),partial(voronoi_rock,variant=1),'stone'),
    ('reeds_a',(320,150),partial(reeds,variant=0),'plant'),
    ('reeds_b',(320,150),partial(reeds,variant=1),'plant'),
    ('hackenbush_positive',(300,350),partial(hackenbush,variant=0),'plant'),
    ('hackenbush_negative',(300,350),partial(hackenbush,variant=1),'plant'),
    ('hackenbush_game',(330,390),partial(hackenbush,variant=2),'plant'),
    ('converging_aqueduct',(960,290),converging_aqueduct,'stone'),
    ('affine_cliff_a',(820,420),partial(affine_cliff,variant=0),'stone'),
    ('affine_cliff_b',(820,420),partial(affine_cliff,variant=1),'stone'),
    ('eigenspace',(520,330),eigenspace,'stone'),
    ('vector_field',(480,340),vector_field,'stone'),
    ('subspace_planes',(560,390),subspace_planes,'stone'),
)
ART={'math_landscape_'+name:flat_art(size,draw,material) for name,size,draw,material in GROUPS}
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART)
