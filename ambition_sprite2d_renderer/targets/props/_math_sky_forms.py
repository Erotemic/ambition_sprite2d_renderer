"""Free-floating mathematical objects, painted as bounded static XY cards.

Only the mathematical solids use a fixed orthographic projection. There is
no perspective baked into the town, no mesh dependency, and no animation
frames to publish. Each object has an independent transparent silhouette.
"""
from itertools import combinations
from math import cos, sin, pi, sqrt
from functools import partial

from ...core.curves import bezier_segments

INK = '#405b78'
IVORY = '#f5e6bf'
GOLD = '#d7a75d'
BLUE = '#6395b9'
JADE = '#76b4a3'
CORAL = '#cf8c79'
VIOLET = '#a99bc6'


def rotate(v, yaw=.38, pitch=.54):
    x,y,z=v
    x,z=cos(yaw)*x+sin(yaw)*z,-sin(yaw)*x+cos(yaw)*z
    return x,cos(pitch)*y-sin(pitch)*z,sin(pitch)*y+cos(pitch)*z


def project(c,v):
    return c.size[0]/2+v[0],c.size[1]/2-v[1]


def normal(a,b,d):
    u=[y-x for x,y in zip(a,b)];v=[y-x for x,y in zip(a,d)]
    return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])


def shade(base, n):
    length=sqrt(sum(x*x for x in n)) or 1
    light=sum(x*y for x,y in zip(n,(-.35,.65,.67)))/length
    f=.76+.23*abs(light)
    return tuple(min(255,round(v*f+19*max(0,light))) for v in base)


def mesh(c,faces,base,edge=IVORY,width=1.25):
    # Fixed orthographic painter's order; sufficient for these small,
    # opaque, low-resolution convex facets and sampled parametric strips.
    for face in sorted(faces,key=lambda f:sum(v[2] for v in f)/len(f)):
        n=normal(*face[:3]); col=shade(base,n)
        c.poly([project(c,v) for v in face],col,edge,width)


def icosahedron(c):
    phi=(1+sqrt(5))/2
    raw=[p for a in (-1,1) for b in (-phi,phi) for p in ((0,a,b),(a,b,0),(b,0,a))]
    edge=lambda a,b:abs(sum((x-y)**2 for x,y in zip(a,b))-4)<1e-6
    verts=[rotate(tuple(x*68 for x in v),.29,.23) for v in raw]
    faces=[[verts[i] for i in t] for t in combinations(range(12),3)
           if all(edge(raw[i],raw[j]) for i,j in combinations(t,2))]
    mesh(c,faces,(100,164,191),IVORY,2.6)


def torus(c):
    # 24 x 10 quads, not a dense implicit surface.
    nu,nv=24,10
    def v(i,j):
        u=2*pi*i/nu;t=2*pi*j/nv;r=100+35*cos(t)
        return rotate((r*cos(u),r*sin(u),35*sin(t)),.23,.72)
    faces=[[v(i,j),v(i+1,j),v(i+1,j+1),v(i,j+1)] for i in range(nu) for j in range(nv)]
    mesh(c,faces,(206,155,93),'#edce98',1.15)


def mobius(c):
    # A single half twist, with two edge curves identified at the seam.
    n=64
    def v(i,s):
        t=2*pi*i/n;r=102+s*31*cos(t/2)
        return rotate((r*cos(t),r*sin(t),s*31*sin(t/2)),.35,.62)
    faces=[[v(i,-1),v(i+1,-1),v(i+1,1),v(i,1)] for i in range(n)]
    mesh(c,faces,(125,174,155),'#c9e4cd',1.3)


def trefoil(c):
    n=180
    def v(i):
        t=2*pi*i/n;r=70+29*cos(3*t)
        return rotate((r*cos(2*t),r*sin(2*t),29*sin(3*t)),.25,.28)
    # Draw continuous depth-sorted arcs, not individually outlined segments.
    # The overlap is only a sample or two, so the crossings remain readable.
    arcs=[[v(j) for j in range(i-1,i+13)] for i in range(0,n,12)]
    for arc in sorted(arcs,key=lambda a:sum(p[2] for p in a)/len(a)):
        pts=[project(c,p) for p in arc]
        c.line(pts,'#775a8d',17)
        c.line(pts,VIOLET,12)
        c.line([(x-2,y-2) for x,y in pts],'#e1cfea',3)


def ring(c,center,r,color,width=2):
    x,y=center
    c.line([(x+r*cos(2*pi*i/96),y+r*sin(2*pi*i/96)) for i in range(96)],color,width,True)


def arrow(c,a,b,color,width=3):
    x,y=b;dx=x-a[0];dy=y-a[1];n=sqrt(dx*dx+dy*dy) or 1;u,v=dx/n,dy/n
    c.line([a,b],color,width)
    c.poly([b,(x-12*u+5*v,y-12*v-5*u),(x-12*u-5*v,y-12*v+5*u)],color,None)


def roots(c):
    x,y=c.size[0]/2,c.size[1]/2;r=101
    pts=[(x+r*cos(2*pi*i/7),y-r*sin(2*pi*i/7)) for i in range(7)]
    ring(c,(x,y),r,IVORY,3.5)
    for i,p in enumerate(pts):
        c.line([p,pts[(i+2)%7]],'#a4c6db',2.2)
        c.line([(x,y),p],'#b5cbd7',1.6)
    arrow(c,(x-120,y),(x+122,y),IVORY,2.2)
    arrow(c,(x,y+120),(x,y-122),IVORY,2.2)
    for i,p in enumerate(pts):c.disk(p,6.5,(GOLD,JADE,CORAL,BLUE,VIOLET,JADE,CORAL)[i],IVORY,1.6)
    c.disk((x,y),4,IVORY,None)


def petersen(c):
    x,y=c.size[0]/2,c.size[1]/2
    def point(i,r):
        t=2*pi*i/5-pi/2;return x+r*cos(t),y+r*sin(t)
    a=[point(i,108) for i in range(5)];b=[point(i,56) for i in range(5)]
    for i in range(5):
        for p,q,col in ((a[i],a[(i+1)%5],GOLD),(b[i],b[(i+2)%5],CORAL),(a[i],b[i],JADE)):
            c.line([p,q],INK,6);c.line([p,q],col,3.5)
    for p in a+b:c.disk(p,8,IVORY,INK,1.5)


def rose(c):
    x,y=c.size[0]/2,c.size[1]/2;r=116
    for i in range(5):
        a=2*pi*i/5
        def p(t,f=1):
            return x+f*r*cos(5*t)*cos(t+a),y-f*r*cos(5*t)*sin(t+a)
        ts=[-pi/10+pi/5*j/40 for j in range(41)]
        c.poly([p(t) for t in ts],(CORAL,GOLD,JADE,BLUE,VIOLET)[i],IVORY,2.5)
        for f in (.35,.65):c.line([p(t,f) for t in ts],IVORY,1.4)
    c.disk((x,y),5,IVORY,None)


def affine_grid(c):
    x,y=c.size[0]/2,c.size[1]/2
    def p(i,j):return x+32*i+18*j,y-27*j+5*i
    # A finite patch of a lattice, with the two basis vectors picked out.
    for i in range(-3,4):
        for j in range(-3,4):
            if i<3:c.line([p(i,j),p(i+1,j)],'#d1e1e1',2.4)
            if j<3:c.line([p(i,j),p(i,j+1)],'#d1e1e1',2.4)
            c.disk(p(i,j),2.7,IVORY,None)
    c.poly([p(0,0),p(1,0),p(1,1),p(0,1)],'#a9c7bb',IVORY,1.2)
    arrow(c,p(0,0),p(2,0),CORAL,4.5)
    arrow(c,p(0,0),p(0,2),GOLD,4.5)


def glyph(c,kind):
    # Flat typographic silhouettes, not outlined tubes. Coordinates are
    # authored in each target's fixed logical frame, independent of fonts.
    w,h=c.size
    def opposite(points):
        return [(w-x,h-y) for x,y in points]

    if kind=='integral':
        # Smooth, slightly inclined stem with two symmetric curled terminals.
        # Draw one half of the outline and rotate it by pi for the other.
        half=bezier_segments((69,120),[
            ((73,90),(75,54),(84,34)),
            ((92,16),(105,12),(117,18)),
            ((128,23),(131,33),(124,40)),
            ((118,46),(108,43),(107,36)),
            ((106,31),(109,27),(115,28)),
            ((105,22),(99,29),(97,43)),
            ((94,64),(94,93),(91,120)),
        ],samples=12)
        outline=half+opposite(half)[1:]
        holes=[]
        fill='#648eaa'
    elif kind=='sigma':
        # The display-style summation glyph: broad bars, diagonal spine,
        # and small flared serifs at the right-hand terminals.
        outline=[(23,24),(151,24),(156,65),(148,65),(139,43),
                 (58,43),(113,108),(56,177),(139,177),(148,154),
                 (156,154),(151,196),(23,196),(23,187),(87,110),(23,34)]
        holes=[]
        fill='#b99563'
    elif kind=='infinity':
        # A single filled figure-eight with two genuine transparent counters.
        # The crossing is part of the glyph, not an overlapping tube.
        half=bezier_segments((120,55),[
            ((95,25),(75,15),(51,20)),
            ((25,24),(12,46),(12,75)),
            ((12,104),(30,125),(53,130)),
            ((78,135),(100,117),(120,95)),
        ],samples=16)
        outline=half+opposite(half)[1:]
        left=bezier_segments((103,75),[
            ((82,50),(68,37),(51,40)),
            ((34,43),(28,58),(28,75)),
            ((28,92),(38,108),(53,110)),
            ((70,113),(86,97),(103,75)),
        ],samples=16)
        holes=[left,opposite(left)]
        fill='#65998f'
    else:
        raise ValueError(f'Unknown math glyph: {kind}')
    c.poly(outline,fill,IVORY,2.2)
    for hole in holes:
        c.poly(hole,(0,0,0,0),IVORY,1.8)


SKY_GROUPS=(
    ('float_icosahedron',(320,320),icosahedron,'stone'),
    ('float_torus',(320,320),torus,'stone'),
    ('float_mobius',(320,320),mobius,'stone'),
    ('float_trefoil',(280,280),trefoil,'stone'),
    ('float_roots',(280,280),roots,'air'),
    ('float_petersen',(270,270),petersen,'air'),
    ('float_rose',(280,280),rose,'air'),
    ('float_lattice',(360,270),affine_grid,'air'),
    ('float_integral',(160,240),partial(glyph,kind='integral'),'air'),
    ('float_sigma',(180,220),partial(glyph,kind='sigma'),'air'),
    ('float_infinity',(240,150),partial(glyph,kind='infinity'),'air'),
)
