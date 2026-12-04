"""Small sheet-metal vessels with actual rims, formed seams and weathering."""
from dataclasses import dataclass
from functools import partial
from math import pi, sin, cos
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, clipped, tint, curve, cubic

INK='#343e45'

@dataclass(frozen=True)
class Metal:
    size: tuple[int,int]
    palette: tuple[str,str,str,str]
    radius: float
    height: float
    kind: str
    aged: bool=False


def rolled_edge(c,cx,y,r,ry,palette,*,back=False):
    dark,mid,light,shine=palette
    if back:
        c.oval((cx,y),r,ry,mid,INK,1.35)
        c.oval((cx,y+.45),r-2.2,max(1.,ry-1.7),tint(dark,'#273039',.55),INK,.8)
        c.line([(cx+(r-2.9)*cos(a),y+max(1.,ry-2.1)*sin(a)) for a in [pi+i*pi/28 for i in range(29)]],light,.65)
    else:
        path=[(cx+r*cos(a),y+ry*sin(a)) for a in [i*pi/40 for i in range(41)]]
        c.line(path,INK,3.8);c.line(path,mid,2.65)
        c.line([(x,y-.8) for x,y in path],shine,.85)
        c.line([(x,y+.65) for x,y in path[5:-4]],dark,.65)


def wear(layer,xy,seed,palette,aged):
    """Scratches, chipped paint, and irregular oxide patches on the surface."""
    rng=Random(seed);dark,mid,light,shine=palette
    for _ in range(15 if aged else 7):
        u=rng.uniform(-.83,.83);t=rng.uniform(.16,.94)
        x,y=xy(u,t);length=rng.uniform(1.4,6.0)
        layer.line([(x,y),(x+length*.7,y-length*.18)],tint(mid,dark,.47),.65)
        layer.line([(x+.4,y+.8),(x+length*.6,y-length*.18+.8)],tint(light,shine,.27),.5)
    if not aged:return
    # Flaking, broken-edged rust spreads from seams and rim; it is not a
    # set of orange spots stamped over the steel.
    for u,t,r in ((-.86,.11,4.4),(.78,.33,3.7),(.54,.88,6.),(-.66,.97,4.8),(.13,.67,3.2)):
        x,y=xy(u,t)
        pts=[]
        for i in range(13):
            a=i*2*pi/13;k=r*rng.uniform(.54,1.20)
            pts.append((x+k*cos(a),y+k*.72*sin(a)))
        layer.poly(pts,'#77503b',None)
        for _ in range(int(r*4)):
            a=rng.uniform(0,2*pi);rr=r*rng.uniform(.12,.80)
            layer.disk((x+rr*cos(a),y+rr*.6*sin(a)),rng.uniform(.45,1.05),rng.choice(('#ab7146','#bd895b','#614c40','#966144')),None)
        layer.line(pts[1:5],tint(mid,light,.5),.6)


def round_vessel(spec,seed):
    c=Canvas(spec.size);w,h=spec.size;cx=w/2;R=spec.radius;H=spec.height
    foot=h-6;top=foot-H;dark,mid,light,shine=spec.palette
    basin=spec.kind=='basin';drum=spec.kind=='drum';pail=spec.kind=='pail'
    ry=R*(.235 if basin else .155)
    # Width narrows toward the bottom of a pail, and the basin is a shallow
    # dished piece of sheet metal. Only the industrial drum is cylindrical.
    def radius(t):
        if drum:return R*(.985+.015*sin(pi*t))
        if basin:return R*(.50+.50*(1-t)**.64)
        return R*(.74+.26*(1-t))
    def xy(u,t):
        r=radius(t)
        dent=-3.5*sin(pi*min(1.,max(0.,(t-.47)/.42))) if pail else 0.
        return (cx+u*r+max(0.,u)**4*dent,
                top+(foot-top-ry*.60)*t+ry*(1-.40*t)*(1-u*u))
    # The closed silhouette follows the front curved lip and curved base.
    ts=[i/36 for i in range(37)];us=[i/20-1 for i in range(41)]
    contour=[xy(u,0) for u in us]+[xy(1,t) for t in ts[1:]]+\
        [xy(u,1) for u in reversed(us[:-1])]+[xy(-1,t) for t in reversed(ts[1:-1])]
    if not drum:
        rolled_edge(c,cx,top,R,ry,spec.palette,back=True)
        # The dark interior contains its own wall and low reflected light.
        c.line([(cx+(R-3.3)*cos(a),top+(ry-1.6)*sin(a)+.4) for a in [pi+i*pi/32 for i in range(33)]],tint(dark,light,.3),1.0)
        c.line([(cx-R*.53,top+.8),(cx-R*.26,top-1.3),(cx+R*.29,top-.7)],tint(dark,light,.30),.9)
    else:
        c.oval((cx,top),R,ry,mid,INK,1.4)
        c.oval((cx,top),R-3,ry-1.5,dark,None)
        c.oval((cx-1,top-.3),R-4,ry-2.1,mid,None)
        # Filler plug and recessed rolled seams on a closed drum.
        c.oval((cx+R*.46,top-1.3),3.6,2.0,light,INK,.8)
        c.line([(cx+R*.46-1.7,top-1.6),(cx+R*.46+1.9,top-1.6)],dark,.75)
    mask=surface(c,contour,spec.palette,kind='metal',seed=seed)
    d=Canvas(spec.size)
    # A pail has one seam and cold reflected light, not four decorative
    # vertical strips. The drum instead has reinforcing rolled hoops.
    if drum:
        for t in (.22,.73):
            path=[xy(u,t) for u in us]
            d.line(path,dark,4.0);d.line([(x,y-1.1) for x,y in path],light,2.0)
            d.line([(x,y-1.9) for x,y in path],shine,.75)
        # Paint stencil / label, with paint worn through on the face.
        q=[xy(-.57,.40),xy(.46,.40),xy(.46,.61),xy(-.57,.61)]
        d.poly(q,'#b4ad85','#66685d',.75)
        a,b=xy(-.43,.46);e,f=xy(.32,.46)
        d.line([(a,b),(e,f)],'#6e6a52',1.45)
        for u in (-.38,-.13,.12):
            x,y=xy(u,.55);d.line([(x-1.5,y),(x+1.5,y)],'#6e6a52',1.)
    else:
        seam=[xy(.72,t) for t in ts[3:-3]]
        d.line(seam,dark,.9)
        d.line([(x-.85,y) for x,y in seam],tint(mid,light,.55),.65)
        # Broad dent: small coherent dark and bright facets plus a contour
        # deformation, rather than a brown shape glued to the front.
        if pail or basin:
            t=.63 if pail else .44;u=.59
            q=[xy(u-.22,t-.12),xy(u+.26,t-.09),xy(u+.31,t+.17),xy(u-.01,t+.19)]
            d.poly(q,tint(mid,dark,.68),None)
            d.poly([q[0],q[3],xy(u-.19,t+.14)],light,None)
            d.line([q[0],q[1],q[2]],tint(mid,dark,.85),.7)
    wear(d,xy,seed,spec.palette,spec.aged)
    clipped(c,d,mask)
    c.line(contour,INK,1.35,closed=True)
    # Narrow raised bottom crimp, as on spun or rolled sheet metal.
    path=[xy(u,.96) for u in us[1:-1]]
    c.line(path,dark,2.6);c.line([(x,y-.7) for x,y in path],light,.85)
    rolled_edge(c,cx,top,R,ry,spec.palette)
    if not basin and not drum:
        # Bent wire bail: holes in its attachment lugs, a short central
        # wooden grip, and an empty transparent area inside the arch.
        a=(cx-R*.94,top+8);b=(cx+R*.94,top+8)
        arch=cubic(a,(a[0]-3,top-29),(b[0]+3,top-29),b)
        c.line(arch,INK,2.85);c.line([(x-.35,y-.35) for x,y in arch],light,1.25)
        for x,y in (a,b):
            c.oval((x,y),3.8,4.2,mid,INK,.9)
            c.disk((x,y),1.55,dark,INK,.5)
            c.disk((x-.35,y-.40),.7,light,None)
        mid_arch=arch[8:13]
        c.line(mid_arch,'#473b2c',5.2);c.line(mid_arch,'#92734e',3.6)
        c.line([(x,y-.8) for x,y in mid_arch],'#b8996a',.9)
    return (c.finish(),)


def oil_tin(spec,seed):
    """A flat-sided rectangular oil tin with folded seams and a capped neck."""
    c=Canvas(spec.size);w,h=spec.size;cx=w/2;foot=h-5;R=spec.radius;top=foot-spec.height
    dark,mid,light,shine=spec.palette
    # Folded corners and a shallow roof, not another generic bucket.
    shape=[(cx-R,top+5),(cx-R+5,top),(cx+R-5,top),(cx+R,top+4),
           (cx+R,foot-3),(cx+R-4,foot),(cx-R+3,foot),(cx-R,foot-4)]
    mask=surface(c,shape,spec.palette,kind='metal',seed=seed)
    d=Canvas(spec.size)
    def xy(u,t):return(cx+u*R,top+t*(foot-top))
    for u in (-.84,.81):
        d.line([xy(u,.10),xy(u,.91)],dark,1.9)
        d.line([xy(u-.038,.1),xy(u-.038,.91)],shine,.85)
    # Pressed rectangular panel and faded paper manufacturer's label.
    d.box((cx,top+(foot-top)*.48),R*.66,(foot-top)*.31,mid,dark,1.15,r=2.5)
    d.line([xy(-.61,.20),xy(.60,.20)],light,1.2)
    d.box((cx,top+(foot-top)*.47),R*.53,(foot-top)*.21,'#c7b28c','#5f655b',.8,r=1.)
    d.line([xy(-.49,.36),xy(.49,.36)],'#985a40',2.1)
    x,y=xy(0,.44)
    d.poly([(x,y-4),(x+4,y+1),(x,y+6),(x-4,y+1)],'#855c39',None)
    for t in (.57,.61):d.line([xy(-.31,t),xy(.32,t)],'#807961',.75)
    wear(d,xy,seed,spec.palette,spec.aged)
    clipped(c,d,mask);c.line(shape,INK,1.35,closed=True)
    for y in (top+3,foot-3):
        c.line([(cx-R+2,y),(cx+R-2,y)],INK,3.1)
        c.line([(cx-R+2,y-.65),(cx+R-2,y-.65)],light,1.4)
    # Cap with knurling and separate riveted folding handle.
    x=cx-R*.51
    c.box((x,top-3.6),5.1,3.7,mid,INK,1.,r=1.)
    c.box((x,top-7.4),6.2,2.8,dark,INK,.8,r=1.)
    for dx in (-4,-2,0,2,4):c.line([(x+dx,top-9.4),(x+dx,top-6)],light,.65)
    a=(cx+1,top-.8);b=(cx+R*.78,top-.8)
    arch=cubic(a,(a[0]-1,top-17),(b[0],top-17),b)
    c.line(arch,INK,3.7);c.line(arch,mid,2.1)
    c.line([(x-.4,y-.7) for x,y in arch],light,.7)
    return (c.finish(),)


SPECS={
 'incidental_tin_bucket':Metal((72,82),('#4d626c','#91a5aa','#c3d1cc','#e5eae1'),28,43,'bucket'),
 'incidental_rusty_pail':Metal((74,84),('#515c5c','#84918a','#b3b7a3','#d4d7be'),28,46,'pail',True),
 'incidental_battered_wash_basin':Metal((94,52),('#536773','#899fa7','#bbc9c9','#e1e7dd'),39,24,'basin',True),
 'incidental_oil_tin_canister':Metal((68,88),('#535d57','#818f80','#b1b79b','#d4d3b3'),24,61,'oil',True),
 'incidental_small_metal_drum':Metal((78,92),('#414f59','#607d8c','#8ea8ac','#c1d0ca'),27,68,'drum',True),
}
ART={name:PropArt(spec.size,partial(oil_tin if spec.kind=='oil' else round_vessel,spec,1950+i),'metal') for i,(name,spec) in enumerate(SPECS.items())}
TARGETS=targets(ART)
