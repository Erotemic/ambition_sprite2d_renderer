"""Clear dashi and three different seaweed materials for Noodly scenery/combat.

Dashi is a translucent amber liquid, kombu a broad leathery kelp blade,
wakame a soft lobed frond, and nori a thin dry toasted sheet. All motion is
local to a fixed semantic origin; these clips do not define gameplay.
"""
from __future__ import annotations

from math import cos, sin, pi, tau, hypot
from pathlib import Path
from random import Random

from ._character_vfx_common import (
    Canvas, fade, make_spec, publish_catalog, publish_canonical, sheet_files,
    smoothstep,
)

TARGET_NAME = "noodly_dashi_seaweed_vfx"
# Decoded on demand, not at boot: no move or room names these rows yet.
FX = {"cue_family": "noodly_dashi_seaweed", "residency": "OwnedByCharacter", "fade": "InItsFrames"}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144, 144)
CENTER = (72., 72.)
SURFACE = (72., 100.)
TOP = (72., 16.)
ROWS = [
    ("noodly_dashi_splash", 14, 45),
    ("noodly_dashi_pour", 20, 55),
    ("noodly_dashi_ripple", 16, 65),
    ("noodly_kombu_whip", 14, 45),
    ("noodly_kombu_drift", 24, 60),
    ("noodly_wakame_bloom", 20, 55),
    ("noodly_wakame_scatter", 14, 50),
    ("noodly_nori_shred", 14, 48),
]

BROTH_DARK = (124, 78, 31, 255)
BROTH = (216, 153, 66, 255)
BROTH_LIGHT = (255, 208, 116, 255)
GLINT = (255, 244, 200, 255)
KELP_DARK = (32, 42, 31, 255)
KELP = (90, 112, 57, 255)
KELP_LIGHT = (165, 184, 91, 255)
KELP_SHADE = (53, 77, 40, 255)
WAKAME_DARK = (26, 64, 43, 255)
WAKAME = (59, 140, 86, 255)
WAKAME_LIGHT = (137, 204, 125, 255)
NORI_DARK = (26, 38, 32, 255)
NORI = (55, 76, 51, 255)
NORI_LIGHT = (133, 153, 96, 255)


def _life(p, tail=.55):
    return 1-smoothstep(max(0., (p-tail)/(1-tail)))


def _point(o, angle, radius):
    return o[0]+cos(angle)*radius, o[1]+sin(angle)*radius


def _transform(o, angle):
    ct, st = cos(angle), sin(angle)
    return lambda x, y: (o[0]+ct*x-st*y, o[1]+st*x+ct*y)


def _droplet(c, o, r, angle, a, stretch=1.4):
    """Transparent, refractive-looking drop with a dark lower meniscus."""
    tr = _transform(o, angle)
    pts = [tr(r*cos(t),r*stretch*sin(t)) for t in (tau*i/32 for i in range(32))]
    c.polygon(pts,fade(BROTH,.52*a),fade(BROTH_DARK,.72*a),.8)
    c.line([tr(r*.80*cos(t),r*stretch*.85*sin(t)) for t in (pi+pi*i/14 for i in range(15))],fade(GLINT,.91*a),1.0)
    c.ellipse(tr(-r*.27,-r*.32),max(.45,r*.28),max(.48,r*.38),fill=fade(GLINT,.88*a))


def _splash(c,p):
    """A thin, irregular liquid crown rises and collapses into separate drops."""
    a = _life(p,.45)
    ox, oy = SURFACE
    growth = sin(pi*min(1.,p*1.06))**.68
    width = 9+44*(1-(1-p)**2)
    height = 37*growth
    n = 80
    rim=[]; inner=[]; foot=[]
    for i in range(n+1):
        t=pi*i/n
        x=ox+width*cos(t)
        # Unequal cusps and a curved shoulder, strongest at the center.
        h=height*sin(t)**.67*(.64+.24*cos(8*t+.4)+.10*cos(13*t))
        rim.append((x,oy-h-3*sin(t)))
        inner.append((ox+.89*width*cos(t),oy-h*.76+2*sin(t)))
        foot.append((ox+.97*width*cos(t),oy+6*sin(t)))
    c.polygon(rim+foot[::-1],fade(BROTH,.48*a),fade(BROTH_DARK,.65*a),1.)
    c.polygon(rim+inner[::-1],fade(BROTH_LIGHT,.57*a))
    c.line(rim,fade(GLINT,.94*a),1.8)
    c.line(foot,fade(BROTH_LIGHT,.77*a),1.2)
    c.arc(SURFACE,width+3,7+3*p,8,172,fade(GLINT,.65*a),1.5)
    rng=Random(2471)
    for i in range(23):
        dx=rng.uniform(-50,50); launch=rng.uniform(29,65)
        x=ox+dx*(.11+.89*p)
        y=oy-5-launch*(4*p*(1-p))+rng.uniform(-5,4)*p
        r=rng.uniform(1.45,3.3)*(1-.20*p)
        _droplet(c,(x,y),r,-.48*dx/50,a,1.65 if i%3 else 1.15)


def _pour(c,p):
    """A continuous clear stream, with moving streaks and an impact crown."""
    # All geometry is periodic, including the short-lived droplets.
    theta=tau*p
    left=[]; right=[]; streak=[]
    for i in range(61):
        u=i/60
        y=TOP[1]+87*u
        x=72+6*u*u+1.4*sin(theta-5*u)*u
        r=4.9-2.5*u+.7*sin(theta*2-9*u)*u
        left.append((x-r,y)); right.append((x+r,y)); streak.append((x-r*.49,y))
    c.polygon(left+right[::-1],fade(BROTH,.54),fade(BROTH_DARK,.72),.9)
    c.line(left,fade(GLINT,.94),1.45)
    c.line(right,fade(BROTH_LIGHT,.74),1.1)
    for j in range(4):
        u=(p+j*.25)%1
        if .06<u<.96:
            k=int(u*60)
            c.line(streak[k:min(k+7,61)],fade(GLINT,.62),1.6)
    # Water spreads outward at the landing point; not an opaque golden blob.
    for j in range(3):
        u=(p+j/3)%1
        c.ellipse((78,105),5+30*u,2+5*u,outline=fade(BROTH_LIGHT,.8*sin(pi*u)),width=1.5)
    rng=Random(2481)
    for i in range(12):
        u=(p+i*.381966)%1
        dx=rng.uniform(9,31)*(1 if i%2 else -1)
        x=78+dx*u; y=104-rng.uniform(10,22)*4*u*(1-u)
        _droplet(c,(x,y),rng.uniform(1.3,2.6),dx*.018,sin(pi*u)**.65,1.3)


def _ripple(c,p):
    """Looping concentric menisci, with small clear bubbles, on a broth surface."""
    for j in range(4):
        u=(p+j/4)%1
        rx=4+50*u; ry=1.5+13*u
        a=sin(pi*u)**.75
        c.ellipse(SURFACE,rx,ry,outline=fade(BROTH_DARK,.64*a),width=2.4)
        c.arc(SURFACE,rx,ry,195,352,fade(GLINT,.90*a),1.4)
        c.arc(SURFACE,rx,ry,12,165,fade(BROTH_LIGHT,.83*a),1.25)
    rng=Random(2488)
    for i in range(7):
        u=(p+i*.381966)%1
        x=72+rng.uniform(-25,25); y=98+rng.uniform(-6,4)-13*u
        r=1.5+2.5*u
        a=sin(pi*u)**.8
        c.ellipse((x,y),r,r*.90,fill=fade(BROTH,.22*a),outline=fade(GLINT,.88*a),width=1.)
        c.ellipse((x-r*.35,y-r*.40),.7,fill=fade(GLINT,.91*a))


def _blade(c, path, width, a, phase, *, wakame=False):
    """Swept leaf with a continuous midrib, undulating margins and tapered tip.

    The material follows the local tangent; it does not shear a flat leaf
    sprite or leave its painted details behind as the blade bends.
    """
    if a<.012:
        return
    dark,body,light,shade = ((WAKAME_DARK,WAKAME,WAKAME_LIGHT,(39,101,67,255)) if wakame
                             else (KELP_DARK,KELP,KELP_LIGHT,KELP_SHADE))
    left=[]; right=[]; rib=[]; rib_shadow=[]
    for i,(x,y) in enumerate(path):
        t=i/(len(path)-1)
        before=path[max(0,i-1)]; after=path[min(i+1,len(path)-1)]
        dx=after[0]-before[0]; dy=after[1]-before[1]
        length=max(.001,hypot(dx,dy)); nx=-dy/length; ny=dx/length
        profile=.10+.90*sin(pi*t)**(.64 if wakame else .54)
        freq=5 if wakame else 2.6
        r=width*.5*profile
        l=r*(1+(.34 if wakame else .13)*sin(tau*freq*t+phase))
        q=r*(1+(.36 if wakame else .12)*sin(tau*freq*t+phase+1.6))
        left.append((x-nx*l,y-ny*l)); right.append((x+nx*q,y+ny*q))
        rib.append((x-nx*.55,y-ny*.55)); rib_shadow.append((x+nx*.65,y+ny*.65))
    c.polygon(left+right[::-1],fade(body,a),fade(dark,a),1.25)
    c.polygon(path+right[::-1],fade(shade,.74*a))
    c.line(left,fade(light,.77*a),1.15)
    c.line(rib_shadow,fade(dark,.68*a),1.6)
    c.line(rib,fade(light,.77*a),1.0 if wakame else 1.35)
    stride=5 if wakame else 7
    for i in range(5,len(path)-4,stride):
        x,y=path[i]
        for side in (left,right):
            ex,ey=side[min(i+2,len(path)-1)]
            c.line([(x,y),(x+(ex-x)*.82,y+(ey-y)*.82)],fade(light,.48*a),.7)


def _kombu_whip(c,p):
    a=_life(p,.61)
    theta=-1.00+1.85*p
    for j in range(3):
        path=[]
        for i in range(57):
            u=i/56
            r=3+(47+8*j)*u
            angle=theta-j*.20-.63*u+.24*sin(tau*u+tau*p+j*.6)*u
            path.append(_point(CENTER,angle,r))
        _blade(c,path,13.5-j*2.6,a,1.2*j+tau*p)
    # A few clear brine droplets, secondary to the actual kelp silhouette.
    for j in range(5):
        o=_point(CENTER,theta-.9+j*.20,35+18*p)
        _droplet(c,o,1.2+(j%2)*.55,theta,.58*a,1.5)


def _kombu_drift(c,p):
    for j,(x,length,width) in enumerate(((55,91,19),(78,99,23),(94,69,13))):
        path=[]
        for i in range(65):
            u=i/64
            # Suspended blades sway along their length, with fixed root ends.
            xx=x+u*(9*sin(tau*p-4*u+j)+4*sin(tau*p*2-7*u+j))
            path.append((xx,TOP[1]+length*u))
        _blade(c,path,width,1.,j+tau*p)


def _wakame_bloom(c,p):
    """A rehydrated cluster unfolds lobed fronds and gently pulses."""
    for j in range(6):
        theta=tau*j/6+.19*sin(tau*p+j)
        path=[]
        for i in range(53):
            u=i/52
            r=u*(28+9*sin(tau*p+j)+8*(j%2))
            path.append(_point(CENTER,theta+.52*sin(pi*u)+.20*sin(tau*p+j+5*u)*u,r))
        _blade(c,path,15+3*(j%2),.96,j*.9+tau*p,wakame=True)
    c.ellipse(CENTER,4.6,3.6,fill=WAKAME_DARK,outline=WAKAME_LIGHT,width=.8)


def _wakame_scatter(c,p):
    rng=Random(2501)
    a=_life(p,.52)
    for i in range(14):
        theta=tau*i/14+rng.uniform(-.22,.22)
        radius=4+(1-(1-p)**2)*rng.uniform(13,43)
        x,y=_point(CENTER,theta,radius); y+=8*p*p
        angle=theta+rng.uniform(-1.5,1.5)+p*rng.uniform(-3,3)
        length=rng.uniform(13,25); width=rng.uniform(6,12)
        tr=_transform((x,y),angle)
        path=[tr(length*(u-.5),4*sin(pi*u+i)) for u in (k/36 for k in range(37))]
        _blade(c,path,width,a,i+2*p,wakame=True)


def _nori_shred(c,p):
    """Dry nori tears into broad, angular paper-like chips with toasted specks."""
    rng=Random(2531)
    a=_life(p,.55)
    for i in range(18):
        theta=tau*i/18+rng.uniform(-.24,.24)
        x,y=_point(CENTER,theta,3+(1-(1-p)**2)*rng.uniform(10,46)); y+=9*p*p
        tr=_transform((x,y),theta+rng.uniform(-1.8,1.8)+p*rng.uniform(-5,5))
        w=rng.uniform(7,16)*(1-.23*p); h=rng.uniform(5,12)
        # The chip tumbles about its long axis: visible projected width changes.
        h*=.28+.72*abs(cos(i*.77+tau*p*.75))
        pts=[(-.50,-.43),(-.18,-.50),(.07,-.34),(.43,-.48),(.50,.18),(.27,.50),(-.13,.38),(-.46,.49)]
        edge=[tr(u*w,v*h) for u,v in pts]
        c.polygon(edge,fade(NORI,a),fade(NORI_DARK,a),.9)
        c.polygon([edge[0],edge[1],edge[2],edge[3],tr(.05*w,.05*h)],fade(NORI_LIGHT,.46*a))
        c.line(edge[:4],fade(NORI_LIGHT,.87*a),1.)
        for k in range(4):
            xx=(k/4-.35)*w
            c.ellipse(tr(xx,(-.07+.17*sin(k*1.8+i))*h),.60,fill=fade(NORI_LIGHT,.59*a))


DRAWERS = dict(zip((name for name,_,_ in ROWS), (
    _splash,_pour,_ripple,_kombu_whip,_kombu_drift,_wakame_bloom,_wakame_scatter,_nori_shred,
)))
SPECS = {
    "noodly_dashi_splash": make_spec("broth", "A clear amber crown and droplets from a hot broth impact.", placement="surface",orientation="positive_y_points_toward_surface",extra_anchor="contact",relationship="impact",size=128),
    "noodly_dashi_pour": make_spec("broth", "A continuous falling stream of dashi with a small landing splash.",loop=True,placement="source",orientation="positive_y_points_downstream",extra_anchor="emitter",attachment="follow_source",relationship="sustain",size=128),
    "noodly_dashi_ripple": make_spec("broth", "Overlapping translucent broth ripples and small bubbles.",loop=True,placement="surface",orientation="positive_y_points_toward_surface",extra_anchor="emitter",attachment="follow_source",relationship="sustain",size=120),
    "noodly_kombu_whip": make_spec("kelp", "Broad leathery kombu blades lash forward in a flexible sweep.",placement="source",orientation="positive_x_is_forward",mirror_x=True,extra_anchor="grip",relationship="active",size=128),
    "noodly_kombu_drift": make_spec("kelp", "Long suspended kelp blades sway from fixed root ends.",loop=True,placement="source",orientation="positive_y_points_downstream",extra_anchor="emitter",attachment="follow_source",relationship="sustain",size=128),
    "noodly_wakame_bloom": make_spec("seaweed", "A cluster of hydrated wakame fronds pulses and unfolds.",loop=True,placement="source",extra_anchor="emitter",attachment="follow_source",relationship="sustain",size=112),
    "noodly_wakame_scatter": make_spec("seaweed", "Wet lobed seaweed fragments scatter from a struck bundle.",placement="contact",extra_anchor="contact",relationship="impact",size=128),
    "noodly_nori_shred": make_spec("seaweed", "Dry toasted nori tears into angular dark-green flakes.",placement="contact",extra_anchor="contact",relationship="impact",size=128),
}
ORIGINS = {name: CENTER for name,_,_ in ROWS}
ORIGINS.update(noodly_dashi_splash=SURFACE,noodly_dashi_ripple=SURFACE,
               noodly_dashi_pour=TOP,noodly_kombu_drift=TOP)


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(fx=FX,target_name=TARGET_NAME,display_name="Noodly Dashi and Seaweed VFX",
        character_context_id="noodly_temple",rows=ROWS,drawers=DRAWERS,specs=SPECS,
        origins=ORIGINS,out_dir=out_dir,frame_size=FRAME_SIZE,whole_frames=True)


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(target_name=TARGET_NAME,rows=ROWS,drawers=DRAWERS,
        specs=SPECS,out_dir=out_dir,frame_size=FRAME_SIZE)
