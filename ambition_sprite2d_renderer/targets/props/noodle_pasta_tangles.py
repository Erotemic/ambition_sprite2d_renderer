"""Natural pasta tangles and aperture profiles: flat, static scene cards.

Paths and materials are authored in XY; no projected end faces or cast shadows.
The individual formations overlap only within their own elevation. Place
multiple independent cards at different Z for parallax.
"""
from functools import partial
from math import cos, hypot, pi, sin
from random import Random

from ._incidental_prop_art import targets
from ._noodle_flat_art import clip, flat_art
from ._scenery_surface_art import curve
from ...authoring.common_draw import Canvas
from PIL import ImageColor

# Pale dry-pasta palettes, with compressed ochre seams and flour highlights.
GOLD = ('#947044', '#c29b61', '#e2c38a', '#f5e2b3')
WHEAT = ('#8e7951', '#bda46c', '#ddc795', '#efe2b8')
AMBER = ('#946b42', '#c4975d', '#e3bd7e', '#f7dda0')
OLIVE = ('#756c4e', '#a49a66', '#c8ba83', '#e0d2a0')
PAL = (GOLD, WHEAT, AMBER, OLIVE)


def profile(c, points):
    w,h=c.size
    return [(w*x,h*y) for x,y in points]


def path_basis(points):
    """Sample a nonzero tangent and accumulated distance in logical units."""
    path=curve(points) if len(points)<65 else points
    d=0.
    out=[]
    for i,(x,y) in enumerate(path):
        a,b=path[max(0,i-1)],path[min(len(path)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        if length<1e-6:
            continue
        if i:d+=hypot(x-path[i-1][0],y-path[i-1][1])
        out.append((x,y,-dy/length,dx/length,d))
    return out


def blend(a,b,t):
    return tuple(round(x*(1-t)+y*t) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))


def strand(c,points,width,pal=GOLD,*,seed=0,ruffle=.065,taper=.14,grain=True):
    """Curved ribbon/tube silhouette with local material shading.

    Each cross-section is centered on a planar path. Shading is a narrow
    material gradient, not a projected side. Grain samples remain on the
    ribbon as the source density changes. Open ends are rounded and blunt.
    """
    samples=path_basis(points)
    if len(samples)<2:return
    total=max(1.,samples[-1][-1]);rng=Random(seed);p=rng.uniform(0,2*pi)
    rails=[]
    for x,y,nx,ny,d in samples:
        t=d/total
        r=width*.5*(1-taper*t)*(1+ruffle*sin(d*.29+p)+ruffle*.45*sin(d*.71+p))
        rails.append((x,y,nx,ny,r,d))
    # Paint short local cross-sections, rather than a single self-intersecting
    # outline polygon. At every self crossing the later segment covers the
    # earlier one. Adjacent strips share their actual boundary vertices.
    def point(v,t):
        x,y,nx,ny,r,d=v
        return x+nx*r*t,y+ny*r*t
    strips=[(-1.,-.90,pal[0]),(-.90,-.70,pal[1]),(-.70,-.43,blend(pal[1],pal[2],.43)),
            (-.43,-.13,blend(pal[1],pal[2],.83)),(-.13,.25,pal[2]),
            (.25,.42,blend(pal[2],pal[3],.48)),(.42,.57,blend(pal[2],pal[3],.66)),
            (.57,.79,blend(pal[2],pal[3],.20)),(.79,.94,blend(pal[2],pal[1],.60)),(.94,1.,pal[1])]
    for j,(a,b) in enumerate(zip(rails,rails[1:])):
        c.poly([point(a,-1),point(b,-1),point(b,1),point(a,1)],pal[1],None)
        for lo,hi,color in strips:
            c.poly([point(a,lo),point(b,lo),point(b,hi),point(a,hi)],color,None)
        if grain and width>=10 and j%3==0:
            u=rng.uniform(-.66,.66);x,y=point(a,u);_,_,nx,ny,r,_=a
            q=min(1.4,width*.045)*rng.uniform(.55,1.15)
            c.line([(x+ny*q,y-nx*q),(x-ny*q,y+nx*q)],blend(pal[1],pal[2],rng.uniform(.45,.8)),max(.45,width*.024))

    # Front-view rounded material ends; no drawn hollow in perspective.
    for j in (0,-1):
        x,y,nx,ny,r,d=rails[j]
        c.line([(x-nx*r*.81,y-ny*r*.81),(x+nx*r*.81,y+ny*r*.81)],blend(pal[0],pal[1],.57),max(.7,width*.052))


def tangle(c, hanging=False, compact=False):
    w,h=c.size
    # Each path has its own irregular loop size and curl direction, with
    # deliberately staggered starts/ends in the root mat.
    stems=[
        ([(.10,.88),(.17,.63),(.13,.30),(.25,.17),(.39,.26),(.31,.49),(.20,.44),(.27,.28),(.40,.42),(.48,.86)],.068),
        ([(.29,.88),(.37,.66),(.53,.51),(.48,.23),(.60,.10),(.73,.22),(.68,.42),(.54,.44),(.52,.27),(.65,.29),(.75,.62),(.82,.87)],.077),
        ([(.67,.89),(.54,.68),(.40,.58),(.38,.35),(.29,.24),(.20,.37),(.31,.57),(.52,.59),(.63,.48),(.76,.51),(.90,.68),(.92,.88)],.064),
        ([(.09,.84),(.25,.74),(.43,.77),(.62,.60),(.77,.34),(.87,.25),(.91,.37),(.83,.51),(.71,.49),(.66,.36),(.77,.26)],.051),
        ([(.20,.88),(.32,.72),(.52,.83),(.70,.73),(.78,.53),(.64,.37),(.54,.47),(.57,.64),(.72,.69),(.88,.60)],.055),
        ([(.44,.88),(.46,.67),(.30,.53),(.16,.63),(.13,.77),(.27,.81),(.43,.74),(.61,.83),(.80,.86)],.047),
        ([(.12,.88),(.24,.82),(.37,.91),(.53,.87),(.65,.91),(.79,.83),(.91,.88)],.040),
    ]
    # Different compositions use different silhouettes, not a projected view.
    if compact:
        stems=stems[1:]+stems[:1]
        def adjust(x,y):return (.5+(x-.5)*.91,.19+.75*y+.035*sin(x*13))
    else:
        def adjust(x,y):return x,y
    for i,(pts,width) in enumerate(stems):
        pts=[adjust(x,y) for x,y in pts]
        if hanging:pts=[(1-x,1-y) for x,y in pts]
        strand(c,profile(c,pts),w*width,PAL[i%4],seed=81+i+9*compact,ruffle=.05,taper=.04)
    # Finer noodle connections bind the bottom into a single geological mass.
    for i in range(5):
        pts=[(.08,.88-i*.018),(.22,.84-i*.016),(.42,.89-i*.017),(.62,.85-i*.018),(.82,.89-i*.014),(.93,.85-i*.016)]
        if hanging:pts=[(1-x,1-y) for x,y in pts]
        strand(c,profile(c,pts),w*(.014+i*.003),PAL[(i+1)%4],seed=90+i,grain=False)


def aperture(c, variant=0):
    """Asymmetric, deeply scalloped cavern aperture, with folded ribbons."""
    w,h=c.size
    edges=(
        [( .025,.75),(.08,.64),(.14,.78),(.20,.65),(.26,.38),(.34,.29),(.41,.36),(.50,.18),(.58,.20),(.64,.31),(.70,.27),(.77,.42),(.82,.63),(.89,.72),(.94,.55),(.975,.69)],
        [(.025,.64),(.08,.84),(.15,.68),(.22,.47),(.29,.35),(.38,.31),(.45,.46),(.51,.39),(.59,.19),(.68,.16),(.75,.24),(.82,.39),(.86,.65),(.93,.79),(.975,.72)],
    )
    edge=curve(profile(c,edges[variant]));shape=[(13,12),(w-13,12)]+edge[::-1]
    c.poly(shape,OLIVE[0],None)
    layer=Canvas(c.size,super_scale=c.s)
    # Closely packed folds with broken wave phase and widths; all detail
    # clipped to the elevation, never into the transparent opening.
    for j in range(10):
        path=[(x,y-3-j*25+sin(x*.025+j*.9)*6+sin(x*.071+j*1.9)*2.4) for x,y in edge]
        strand(layer,path,25+(j%3)*5,PAL[(j+variant)%4],seed=210+j+variant*12,ruffle=.07,taper=.025)
    rng=Random(330+variant)
    for i in range(85):
        x=rng.uniform(16,w-16);y=rng.uniform(14,h*.79)
        # Subtle short dried-pasta stress lines in the fold face.
        l=rng.uniform(3,11)
        layer.line([(x,y),(x+l*.56,y+1.8),(x+l,y+.7)],blend(OLIVE[1],OLIVE[2],rng.uniform(.3,.8)),rng.uniform(.45,1.0))
    clip(c,layer,shape)
    for i,u in enumerate((.07,.14,.19,.26,.72,.78,.85,.92)):
        x=w*u;ey=min(edge,key=lambda xy:abs(xy[0]-x))[1]
        length=min(h-22-ey,rng.uniform(28,h*.18))
        if length<12:continue
        drift=rng.uniform(-25,25)
        strand(c,[(x,ey-12),(x+drift*.25,ey+length*.3),(x+drift,ey+length*.68),(x+drift*.8,ey+length)],rng.uniform(11,21),PAL[(i+variant)%4],seed=500+i,ruffle=.075)


def ring_pasta(c,center,rx,ry,angle,seed):
    """Tortellini silhouette with an actual transparent central opening."""
    cx,cy=center;rot=angle
    def at(x,y):return cx+cos(rot)*x-sin(rot)*y,cy+sin(rot)*x+cos(rot)*y
    # Puffy irregular crescent folded back toward its pinched join.
    pts=[]
    for k in range(105):
        a=2*pi*k/104
        pts.append(at(rx*cos(a)*(1+.07*sin(3*a+seed)),ry*sin(a)*(1+.08*cos(2*a+seed))))
    strand(c,pts,min(rx,ry)*.91,GOLD if seed%2 else WHEAT,seed=seed,ruffle=.10,taper=.04)
    # Folded filled-pasta flap rising from the ring: curved triangular
    # silhouette, a crimped outer seam and a pointed joined tip.
    flap=[at(a*rx,b*ry) for a,b in ((-.78,-.63),(-.68,-1.02),(-.33,-1.30),(.17,-1.36),(.58,-1.14),(.82,-.82),(.60,-.49),(.24,-.64),(-.19,-.68),(-.53,-.48))]
    c.poly(curve(flap,closed=True),GOLD[2],GOLD[0],.75)
    c.line(curve([at(a*rx,b*ry) for a,b in ((-.60,-.83),(-.28,-1.12),(.16,-1.17),(.51,-.94))]),GOLD[3],max(1.,ry*.065))
    c.line(curve([at(a*rx,b*ry) for a,b in ((-.58,-.59),(-.24,-.79),(.19,-.81),(.57,-.59))]),GOLD[1],max(.8,ry*.045))
    x,y=at(0,ry*.95)
    c.oval((x,y),rx*.25,ry*.18,WHEAT[2],WHEAT[1],.8,angle=rot*180/pi)
    for j in range(5):
        a=at(rx*(j-2)*.09,ry*.83);b=at(rx*(j-2)*.12,ry*1.06)
        c.line([a,b],WHEAT[1],.75)


def tortellini(c):
    w,h=c.size
    for i,(x,y,rx,ry,angle) in enumerate(((.18,.66,.095,.16,-.3),(.34,.42,.13,.20,.22),(.57,.39,.155,.22,-.12),(.78,.56,.13,.18,.40),(.86,.74,.08,.12,-.43),(.30,.76,.12,.15,-.34),(.54,.76,.13,.17,.24),(.71,.81,.10,.11,-.13))):
        ring_pasta(c,(w*(.5+(x-.5)*.90),h*(.46+(y-.5)*.89)),w*rx*.90,h*ry*.89,angle,35+i)


def ravioli(c):
    """Overlapping stamped dough cushions, viewed straight on in XY."""
    w,h=c.size;rng=Random(707)
    pieces=((.19,.68,.11,.21,-.20),(.31,.46,.12,.23,.13),(.52,.37,.14,.26,-.13),(.70,.49,.13,.21,.16),(.82,.68,.11,.18,-.20),(.27,.77,.13,.16,.17),(.50,.77,.15,.17,-.08),(.73,.78,.13,.15,.12))
    for i,(u,v,rx,ry,angle) in enumerate(pieces):
        x,y=w*(.5+(u-.5)*.94),h*(.46+(v-.5)*.90);rx*=w*.90;ry*=h*.90;p=PAL[i%3]
        def at(a,b):return x+cos(angle)*a-sin(angle)*b,y+sin(angle)*a+cos(angle)*b
        # Rounded square outline with a small crimped pasta edge.
        pts=[]
        for k in range(128):
            a=2*pi*k/128;co,si=cos(a),sin(a)
            r=1+.024*cos(28*a+i)
            pts.append(at(rx*r*(1 if co>=0 else -1)*abs(co)**.48,ry*r*(1 if si>=0 else -1)*abs(si)**.48))
        c.poly(pts,p[1],p[0],.9)
        for f,color in ((.86,p[2]),(.73,blend(p[2],p[3],.35)),(.50,blend(p[2],p[3],.55))):
            c.poly([(x+(a-x)*f,y+(b-y)*f) for a,b in pts],color,None)
        for k in range(0,len(pts),4):
            a,b=pts[k];c.line([(x+(a-x)*.86,y+(b-y)*.86),(x+(a-x)*.98,y+(b-y)*.98)],p[0],.7)
        for j in range(12):
            xx,yy=at(rng.uniform(-.53,.53)*rx,rng.uniform(-.53,.53)*ry)
            c.disk((xx,yy),rng.uniform(.45,1.05),blend(p[1],p[2],.60),None)


def braid(c):
    """A loose hanging knot of pasta ribbons with an irregular open fringe."""
    w,h=c.size;rng=Random(14)
    for i,u in enumerate((.14,.23,.34,.44,.55,.64,.74,.83)):
        x=w*u;end=h*rng.uniform(.65,.91);sign=1 if i%2 else -1
        pts=[(x,h*.07),(x+sign*w*.07,h*.24),(x-sign*w*.095,h*.40),(x+sign*w*.065,h*.53),(x-sign*w*.025,end)]
        strand(c,pts,rng.uniform(12,23),PAL[i%4],seed=210+i,ruffle=.12,taper=.28)
    for i in range(3):
        strand(c,profile(c,[(.10,.16+i*.04),(.30,.13+i*.045),(.52,.21+i*.045),(.69,.17+i*.045),(.88,.18+i*.04)]),10+i*3,PAL[i],seed=401+i)


GROUPS=(
    ('noodle_karst_elbow_reef',(440,340),tangle,'backdrop'),
    ('noodle_karst_macaroni_knot',(440,340),partial(tangle,compact=True),'middle'),
    ('noodle_karst_hanging_knot',(440,340),partial(tangle,hanging=True),'foreground'),
    ('noodle_karst_scalloped_aperture',(820,370),aperture,'backdrop'),
    ('noodle_karst_offset_aperture',(820,370),partial(aperture,variant=1),'foreground'),
    ('noodle_karst_tortellini_bank',(360,230),tortellini,'middle'),
    ('noodle_karst_ravioli_bank',(360,230),ravioli,'middle'),
    ('noodle_karst_braided_fringe',(320,350),braid,'foreground'),
)
ART={name:flat_art(size,draw,'food') for name,size,draw,role in GROUPS}
ROLES={name:role for name,size,draw,role in GROUPS}
TARGETS=targets(ART)
