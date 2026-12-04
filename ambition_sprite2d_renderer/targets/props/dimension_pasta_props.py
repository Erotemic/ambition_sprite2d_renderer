"""Dried pasta from Brothlehem: physical shapes, not generic yellow shards."""
from functools import partial
from math import sin, cos, pi, radians
from ...authoring.common_draw import Canvas
from ._scenery_surface_art import surface, curve, clipped, tint
from ._incidental_prop_art import PropArt, targets

INK='#89562f'
PALETTE=('#b0793e','#db9d50','#edc16b','#f9dfa0')


def local(x,y,angle):
    a=radians(angle)
    return lambda u,v:(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))


def tube(size,x,y,length,r,angle,seed,cut=.28):
    """Hollow ridged pasta, with an obliquely cut near lip."""
    c=Canvas(size); pt=local(x,y,angle)
    left=-length/2; right=length/2
    def lip(a, inset=0):
        rr=r-inset
        return pt(left+cut*rr*sin(a)-.38*rr*cos(a),rr*sin(a))
    # The back end is a rounded rim; the near opening is drawn last.
    outline=[pt(left+cut*(-r),-r),pt(right,-r),pt(right+r*.20,-r*.78),
             pt(right+r*.26,r*.68),pt(right,r),pt(left+cut*r,r)]
    mask=surface(c,outline,PALETTE,kind='shell',seed=seed)
    d=Canvas(size)
    for j in range(8):
        a=-pi/2+(j+.45)*pi/8; v=r*sin(a)
        start=left+cut*v+1
        pts=[pt(start,v),pt(start+(right-start)*.45,v-.3),pt(right-.3,v)]
        d.line(pts,tint(PALETTE[0],PALETTE[1],.25),.95)
        d.line([pt(start+.3,v-.8),pt(right-.6,v-.8)],PALETTE[-1],.65)
    clipped(c,d,mask)
    c.line(outline,INK,1.05,closed=True)
    outer=[lip(i*2*pi/40) for i in range(40)]
    inner=[lip(i*2*pi/40,1.85) for i in range(40)]
    c.poly(outer,PALETTE[2],INK,1.05)
    c.poly(inner,'#7b4d28',None)
    c.poly([lip(a,2.3) for a in [pi+(i*pi/24) for i in range(25)]]+[pt(left+.6,0)],'#b37b40',None)
    c.line([lip(a,.8) for a in [pi+i*pi/22 for i in range(23)]],PALETTE[-1],.8)
    return c.finish()


def shell(size,x,y,L,R,angle,seed):
    """A fluted conchiglia, wide hollow mouth with tapered, folded ends."""
    c=Canvas(size);pt=local(x,y,angle)
    # Parameterization of the exterior fan; ridges converge at both tips.
    def xy(t,u):
        belly=sin(pi*t)**.66
        return pt(L*(t-.5),R*u*belly-R*.16*sin(pi*t))
    ts=[i/40 for i in range(41)]
    contour=[xy(t,-.94) for t in ts]+[xy(t,1.) for t in reversed(ts)]
    mask=surface(c,contour,PALETTE,kind='shell',seed=seed)
    d=Canvas(size)
    for u in (-.87,-.68,-.46,-.23,0,.23,.46,.69,.88):
        pts=[xy(t,u) for t in ts[2:-2]]
        d.line(pts,PALETTE[0],1.35)
        d.line([xy(t,u-.065) for t in ts[4:-4]],PALETTE[-1],.95)
    clipped(c,d,mask)
    c.line(contour,INK,1.10,closed=True)
    # The opening is a concave crescent, not a black ellipse floating on top.
    mouth=curve([xy(.03,.10),xy(.24,.53),xy(.52,.70),xy(.78,.52),xy(.97,.08),
                 xy(.75,.95),xy(.48,.98),xy(.22,.84)],closed=True)
    c.poly(mouth,'#a36b32',INK,.9)
    hollow=curve([xy(.13,.29),xy(.33,.60),xy(.53,.75),xy(.78,.56),xy(.88,.30),
                  xy(.73,.82),xy(.47,.89),xy(.26,.71)],closed=True)
    c.poly(hollow,'#79502b',None)
    c.line([xy(t,.97) for t in ts[3:-3]],PALETTE[2],2.0)
    c.line([xy(t,.94) for t in ts[5:-5]],PALETTE[-1],.9)
    return c.finish()


def pasta(size,kind,items):
    fn=shell if kind=='shell' else tube
    return tuple(fn(size,*item,3000+i) for i,item in enumerate(items))

SPECS={
    'noodle_incidental_conchiglie':((112,70),'shell',((64,27,44,20,-26),(37,43,51,23,15),(78,49,37,18,8))),
    'noodle_incidental_rigatoni':((108,68),'tube',((65,24,40,11,-26),(37,43,43,13,18),(77,49,38,10,-12))),
}
ART={n:PropArt(s,partial(pasta,s,k,items),'dry_pasta',True) for n,(s,k,items) in SPECS.items()}
TARGETS=targets(ART)
