"""Everyday woven baskets: shared curved warp and weft, five constructions."""
from dataclasses import dataclass
from functools import partial
from math import sin, pi, cos
from random import Random

from ...authoring.common_draw import Canvas, mix_color
from ...core.curves import bezier_path
from ...core.draw import rgba
from ._incidental_prop_art import PropArt, targets

INK='#513b2d'


@dataclass(frozen=True)
class Basket:
    size: tuple[int,int]
    radius: float
    depth: float
    foot_ratio: float
    cane: str = '#a88249'
    handle: bool = False
    lid: bool = False
    filled: bool = False
    tight: bool = False


def shade(c,t):
    return mix_color(rgba(c) if isinstance(c,str) else c,
                     rgba('#4c382b' if t<0 else '#edcf95'),abs(t))


def basket(spec, seed):
    c=Canvas(spec.size);w,h=spec.size;cx=w/2;y=h-5;R=spec.radius
    ry=max(3.8,R*.20);rim=y-spec.depth-ry*.50
    rng=Random(seed)
    base=spec.cane;light=shade(base,.55);dark=shade(base,-.58)
    # Radius and shallow front curvature at a fractional height. The walls
    # share one parameterization with the weave, so the strips follow the body.
    def radius(t):return R*(spec.foot_ratio+(1-spec.foot_ratio)*(1-t)**.70+.045*sin(pi*t))
    def xy(u,t):return cx+u*radius(t),rim+(y-rim-ry*.66)*(t)+ry*(1-.34*t)*(1-u*u)
    # The handle is a bent, bound reed bundle. Its interior is transparent.
    if spec.handle:
        arch=bezier_path([(cx-R*.81,rim+1),(cx-R*.81,rim-ry*4.6),
                          (cx+R*.82,rim-ry*4.6),(cx+R*.81,rim+1)],samples=42)
        c.line(arch,INK,6.6);c.line(arch,base,4.9)
        c.line([(x-.9,y-.8) for x,y in arch],light,1.15)
        for i in range(1,len(arch)-1,4):
            x0,y0=arch[i];dx=arch[i+1][0]-arch[i-1][0];dy=arch[i+1][1]-arch[i-1][1]
            length=max(.1,(dx*dx+dy*dy)**.5)
            nx,ny=-dy/length,dx/length
            c.line([(x0-2.3*nx-.6,y0-2.3*ny),(x0+2.3*nx+.7,y0+2.3*ny)],dark,.85)
    # Back lip and the dark hollow, visible above the woven front face.
    c.oval((cx,rim),R,ry,base,INK,1.35)
    c.oval((cx,rim),R-3,ry-1.9,dark,INK,.8)
    if not spec.lid:
        for i in range(1,4):
            c.line([(cx-R*(.91-.10*i)*cos(a*pi/16),rim-ry*(.82-.16*i)*sin(a*pi/16)+i*.45)
                    for a in range(17)],shade(base,-.28+.04*i),.85)
    if spec.filled:
        # Produce rests in the open mouth, behind the front wall.
        for x0,dy,r in ((-.47,-3,6),(.25,-6,7),(.48,-1,6),(-.1,-2,6)):
            px=cx+x0*R;py=rim+dy
            c.oval((px,py),r,r*.92,'#a75036','#5c3e32',.8)
            c.oval((px-r*.25,py-r*.3),r*.42,r*.32,'#d98251',None)
            c.line([(px,py-r*.8),(px+1,py-r*1.25)],'#5b4831',1.0)
            c.poly([(px,py-r),(px+4,py-r-4),(px+7,py-r-2),(px+4,py-r+.8)],'#778454','#4d603c',.6)
    ts=[i/32 for i in range(33)]
    front=[xy(-1,t) for t in ts]+[xy(u,1) for u in (-.75,-.50,-.25,0,.25,.50,.75,1)]+[xy(1,t) for t in reversed(ts)]+[xy(u,0) for u in (.75,.50,.25,0,-.25,-.50,-.75)]
    c.poly(front,base,INK,1.25)
    # Broad coherent form shade, then alternating over-under intersections.
    def patch(t0,t1,u0,u1,col):
        pts=[xy(u0+(u1-u0)*i/6,t0) for i in range(7)]+[xy(u1-(u1-u0)*i/6,t1) for i in range(7)]
        c.poly(pts,col,None)
    patch(.02,.99,.47,.98,shade(base,-.22))
    patch(.03,.98,-.91,-.52,shade(base,.20))
    rows=max(4,round(spec.depth/(4.2 if spec.tight else 5.6)))
    columns=max(7,round(2*R/(5.8 if spec.tight else 8)))
    # Vertical stakes show through gaps in the weavers. The weave is drawn
    # with alternating crossing order instead of a grid of painted rectangles.
    for j in range(columns+1):
        u=-.95+1.9*j/columns
        c.line([xy(u,t) for t in ts[1:-1]],dark,2.5 if not spec.tight else 1.75)
        c.line([xy(u-.015,t) for t in ts[1:-1]],light,.65)
    for i in range(rows):
        t0=(i+.09)/rows;t1=(i+.88)/rows
        for j in range(columns):
            u0=-.965+1.93*j/columns;u1=-.965+1.93*(j+1)/columns
            # Short reeds cross in alternating cells, while the shadowed
            # warp stake remains visible between the over segments.
            margin=.018 if (i+j)%2==0 else .005
            u0+=margin;u1-=margin
            center=(u0+u1)/2
            brightness=(.12 if (i+j)%2==0 else -.11)-.14*max(0,center)+rng.uniform(-.09,.13)
            color=shade(base,brightness)
            patch(t0,t1,u0,u1,color)
            c.line([xy(u0+(u1-u0)*k/6,t0+.018/rows) for k in range(7)],shade(color,.36),.65)
            c.line([xy(u0+(u1-u0)*k/6,t1-.03/rows) for k in range(7)],shade(color,-.28),.60)
        # The dark row separation follows the actual projected curve.
        c.line([xy(-.96+1.92*k/24,(i+.97)/rows) for k in range(25)],dark,.75)
    # Rounded, tightly bound rim and lower hoop.
    front_lip=[(cx+R*cos(a*pi/24),rim+ry*sin(a*pi/24)) for a in range(25)]
    c.line(front_lip,INK,4.6);c.line(front_lip,base,3.3)
    c.line([(x,y-.9) for x,y in front_lip],light,.9)
    for k in range(2,24,4):
        x0,y0=front_lip[k]
        c.line([(x0-.7,y0-2),(x0+.7,y0+2)],dark,.9)
        c.line([(x0+.3,y0-1.8),(x0+1.4,y0+1.7)],light,.55)
    c.line([xy(-.94+1.88*k/24,.965) for k in range(25)],dark,2.6)
    c.line([xy(-.94+1.88*k/24,.945) for k in range(25)],light,.95)
    if spec.handle:
        for u in (-.81,.81):
            px=cx+u*R;py=rim+ry*.55
            for dy in (-2.4,0,2.4):
                c.line([(px-3.0,py+dy),(px+3,py+dy-1)],dark,1.75)
                c.line([(px-2.5,py+dy-.5),(px+2.3,py+dy-1.3)],light,.65)
    if spec.lid:
        # The removable lid is a shallower dome with concentric woven coils.
        c.oval((cx,rim-1.8),R+1.1,ry+2,base,INK,1.35)
        for f in (.91,.73,.54,.36,.18):
            c.oval((cx,rim-2.7),R*f,(ry+1.1)*f,shade(base,.17*f),dark,.85)
        for i in range(12):
            a=i*pi/6
            c.line([(cx+R*.31*cos(a),rim-2.7+ry*.31*sin(a)),(cx+R*.88*cos(a),rim-2.7+ry*.90*sin(a))],light,.75)
        loop=bezier_path([(cx-5,rim-ry-1),(cx-5,rim-ry-10),(cx+5,rim-ry-10),(cx+5,rim-ry-1)],samples=20)
        c.line(loop,INK,3.8);c.line(loop,base,2.5)
        c.box((cx,rim+ry+3),3,6,base,INK,.9,r=2)
        c.line([(cx-1,rim+ry),(cx-1,rim+ry+7)],light,.9)
    if spec.filled:
        # A linen napkin is visibly draped over, rather than painted into,
        # the woven wall. The runtime may later model it as an attachment.
        pts=[(cx-R*.77,rim-1),(cx-R*.47,rim+1),(cx-R*.35,rim+ry+1),
             (cx-R*.42,rim+ry+17),(cx-R*.66,rim+ry+14),(cx-R*.81,rim+ry+15)]
        c.poly(pts,'#d8c6a6','#665445',.8)
        for dy in (0,3):
            c.line([(cx-R*.76,rim+ry+9+dy),(cx-R*.52,rim+ry+10+dy),(cx-R*.43,rim+ry+11+dy)],'#a65d4b',.85)
        c.line([(cx-R*.62,rim+1),(cx-R*.54,rim+ry+8)],'#f3dfb9',1.2)
    return (c.finish(),)


SPECS={
 'incidental_gathering_basket': Basket((100,48),42,25,.62,'#aa844d'),
 'incidental_storage_basket': Basket((79,91),32,69,.75,'#947747',tight=True),
 'incidental_market_basket': Basket((93,84),38,31,.66,'#b28c53',handle=True),
 'incidental_lidded_hamper': Basket((81,89),32,58,.80,'#9b7849',lid=True,tight=True),
 'incidental_produce_basket': Basket((90,81),36,29,.73,'#aa8450',handle=True,filled=True),
}
ART={name:PropArt(spec.size,partial(basket,spec,730+i),'wood') for i,(name,spec) in enumerate(SPECS.items())}
TARGETS=targets(ART)
