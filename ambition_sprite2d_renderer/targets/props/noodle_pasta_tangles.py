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
GOLD = ('#a78342', '#d5b26a', '#ebcf8b', '#fff0bd')
WHEAT = ('#9d8957', '#cdb783', '#e9d8a3', '#fff3c6')
AMBER = ('#aa8346', '#dab273', '#f0cc84', '#ffe8ac')
OLIVE = ('#8e8057', '#c2ac79', '#e0cf9a', '#f5e7bc')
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


def dry_elbow(c, center, radius, width, angle, sweep, pal=GOLD, *, seed=0):
    """One finite, rigid extruded-pasta elbow in frontal elevation.

    Constant circular bend, parallel cut ends, longitudinal die grooves and
    fine semolina speckle. No hollow ellipse, receding face, or organic taper.
    An assembly interlocks *separate* pieces rather than knotting a single
    long fleshy tube through itself.
    """
    cx,cy=center
    n=max(32,round(abs(sweep)*radius/3))
    samples=[(cx+radius*cos(angle+sweep*i/n),cy+radius*sin(angle+sweep*i/n)) for i in range(n+1)]
    # Short tangent arms distinguish cut elbow macaroni from a continuous ring.
    sign=1 if sweep>0 else -1
    a=angle; b=angle+sweep; arm=width*.38
    samples.insert(0,(samples[0][0]+sign*sin(a)*arm,samples[0][1]-sign*cos(a)*arm))
    samples.append((samples[-1][0]-sign*sin(b)*arm,samples[-1][1]+sign*cos(b)*arm))
    # Sample the exact arc and avoid spline overshoot at the cut ends.
    base=path_basis(samples if len(samples)>=65 else [(samples[i][0]+(samples[i+1][0]-samples[i][0])*j/3,samples[i][1]+(samples[i+1][1]-samples[i][1])*j/3) for i in range(len(samples)-1) for j in range(3)]+[samples[-1]])
    def rail(u):return [(x+nx*width*.5*u,y+ny*width*.5*u) for x,y,nx,ny,d in base]
    outer=rail(-1)+rail(1)[::-1]
    c.poly(outer,pal[1],pal[0],.95)
    # Broad matte middle, softly shaded edges; grooves are deliberate die
    # marks, not wrinkles. Keep highlights narrow and avoid wet specularity.
    c.poly(rail(-.79)+rail(.76)[::-1],pal[2],None)
    for u in (-.70,-.39,-.08,.23,.54,.82):
        c.line(rail(u),blend(pal[0],pal[1],.70),max(.85,width*.042))
        c.line(rail(u+.065),blend(pal[2],pal[3],.56),max(.55,width*.027))
    rng=Random(seed)
    for _ in range(max(8,round(radius*width*.012))):
        x,y,nx,ny,d=base[rng.randrange(4,len(base)-4)]
        u=rng.uniform(-.69,.69);r=rng.uniform(.35,.85)
        c.disk((x+nx*width*.5*u,y+ny*width*.5*u),r,blend(pal[1],pal[2],rng.uniform(.48,.85)),None)
    # Flat cuts in the drawing plane. The thin rim is an edge treatment, not
    # a face projected from a second direction.
    for j in (0,-1):
        x,y,nx,ny,d=base[j]
        c.line([(x-nx*width*.46,y-ny*width*.46),(x+nx*width*.46,y+ny*width*.46)],pal[0],max(1.4,width*.075))
        c.line([(x-nx*width*.38,y-ny*width*.38),(x+nx*width*.38,y+ny*width*.38)],pal[3],max(.7,width*.032))


def tangle(c, hanging=False, compact=False):
    w,h=c.size
    # A bed of finite elbows of different sizes, overlapping like a pile of
    # dried macaroni. The largest upper pieces have short discrete bends;
    # no intestine-like long self-crossing loops or uniform snake tapers.
    pieces=[
        (.19,.58,.123,.083,195,155),(.42,.40,.155,.087,197,156),
        (.72,.45,.141,.077,222,150),(.83,.67,.106,.064,305,140),
        (.35,.66,.142,.088,35,160),(.63,.70,.124,.077,110,160),
        (.12,.77,.080,.057,230,140),(.86,.82,.077,.057,175,130),
        (.51,.84,.085,.063,195,145),(.24,.87,.071,.054,212,143),
        (.72,.86,.078,.054,236,130),
        (.52,.65,.103,.067,12,153),(.29,.72,.078,.064,244,148),
    ]
    for i,(u,v,r,wd,a,sw) in enumerate(pieces):
        if compact:
            u=.5+(u-.5)*.88; v=.23+v*.73; r*=.88; wd*=.94
        if hanging:
            u,v=1-u,1-v;a+=180
        dry_elbow(c,(w*u,h*v),w*r,w*wd,a*pi/180,sw*pi/180,PAL[i%3],seed=182+i+17*compact)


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
    for j in reversed(range(9)):
        path=[(x,y-4-j*31+sin(x*.025+j*.9)*5+sin(x*.071+j*1.9)*2.6) for x,y in edge]
        # A wide flat pasta sheet: the matte face is a single broad band,
        # bounded by a pale crimped cut edge, not a round tube gradient.
        top=[(x,y-29-3*sin(x*.031+j)) for x,y in path]
        bottom=[(x,y+1.8*sin(x*.48+j*.9)+.8*sin(x*.91)) for x,y in path]
        p=PAL[(j+variant)%3]
        layer.poly(top+bottom[::-1],blend(p[1],p[2],.68),None)
        layer.line(top,blend(p[0],p[1],.73),1.4)
        layer.line(bottom,p[3],3.1)
        layer.line([(x,y-5) for x,y in bottom],p[1],1.0)
        # Small torn sheet seams divide the immense contour into distinct
        # pasta fragments instead of concentric anatomical tissue.
        for x0 in (w*.18+13*j,w*.47-9*j,w*.79+4*j):
            x,y=min(path,key=lambda q:abs(q[0]-x0))
            layer.line([(x-2,y-22),(x+2,y-15),(x-1,y-10),(x+3,y-4)],p[1],1.15)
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
        strand(c,[(x,ey-12),(x+drift*.25,ey+length*.3),(x+drift,ey+length*.68),(x+drift*.8,ey+length)],rng.uniform(8,15),PAL[(i+variant)%3],seed=500+i,ruffle=.035,taper=.02)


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
    """Fringe of independent, flat dry-pasta ribbons with staggered ends."""
    w,h=c.size;rng=Random(14)
    for i,u in enumerate((.13,.22,.32,.43,.55,.66,.76,.86)):
        x=w*u;end=h*rng.uniform(.48,.91);drift=rng.uniform(-21,21);p=PAL[i%3]
        # Flat fettuccine strip with a gently buckled silhouette, square-cut
        # tip and a narrow flour-colored edge. No inflated braid or helix.
        pts=curve([(x,h*.07),(x+drift*.18,h*.22),(x+drift*.7,end*.68),(x+drift,end)])
        width=rng.uniform(10,21);left=[];right=[]
        for j,(xx,yy,nx,ny,d) in enumerate(path_basis(pts)):
            r=width*.5*(1+.055*sin(d*.43+i))
            left.append((xx+nx*r,yy+ny*r));right.append((xx-nx*r,yy-ny*r))
        c.poly(left+right[::-1],p[2],p[1],.8)
        c.line(left,p[3],1.25)
        c.line(right,p[1],.9)
        c.line([left[-1],right[-1]],p[3],1.0)
    # Thin attachment seam is intended to be occluded by the ceiling layer.
    c.poly(profile(c,[(.09,.06),(.89,.055),(.91,.108),(.1,.115)]),WHEAT[1],None)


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
