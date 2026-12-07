"""Buckwheat, soba and lasagna effects for Noodly combat and scenery.

These are detached, whole-frame clips. Grain, noodle strands and layered
pasta are different materials, not recolors of one generic particle burst.
No collision, damage, or spawning behaviour is encoded in the artwork.
"""
from __future__ import annotations

from math import cos, sin, pi, tau
from pathlib import Path
from random import Random

from PIL import ImageFilter

from ._character_vfx_common import (
    Canvas, fade, make_spec, publish_catalog, publish_canonical, sheet_files,
    smoothstep,
)

TARGET_NAME = "noodly_grain_pasta_vfx"
# Decoded on demand, not at boot: no move or room names these rows yet.
FX = {"cue_family": "noodly_grain_pasta", "residency": "OwnedByCharacter", "fade": "InItsFrames"}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144, 144)
CENTER = (72., 72.)
TOP = (72., 20.)
ROWS = [
    ("noodly_buckwheat_burst", 12, 48),
    ("noodly_buckwheat_flour_puff", 13, 55),
    ("noodly_buckwheat_shower", 20, 60),
    ("noodly_soba_whip", 11, 42),
    ("noodly_soba_tangle", 16, 58),
    ("noodly_soba_snap", 12, 48),
    ("noodly_lasagna_shatter", 12, 50),
    ("noodly_lasagna_slap", 11, 48),
    ("noodly_lasagna_layer_burst", 13, 50),
]

# Buckwheat groats have a three-sided kernel, not a round wheat berry.
HULL = (66, 42, 31, 255)
GROAT = (171, 143, 89, 255)
GROAT_LIGHT = (225, 205, 148, 255)
GROAT_SHADOW = (112, 95, 63, 255)
FLOUR = (182, 163, 136, 255)
FLOUR_LIGHT = (239, 224, 198, 255)
# Cooked buckwheat soba: warm grey-brown, with a muted pale wet highlight.
SOBA_DARK = (67, 49, 44, 255)
SOBA = (150, 127, 108, 255)
SOBA_LIGHT = (220, 199, 172, 255)
# Lasagna: cream/yellow pasta sheets, red sauce, ricotta and browned cheese.
PASTA_EDGE = (125, 67, 29, 255)
PASTA = (238, 182, 76, 255)
PASTA_LIGHT = (255, 231, 151, 255)
SAUCE_DARK = (117, 34, 20, 255)
SAUCE = (205, 61, 30, 255)
RICOTTA = (255, 239, 197, 255)
CHEESE = (246, 195, 86, 255)
TOAST = (168, 87, 33, 255)
BASIL = (79, 137, 64, 255)


def _life(p, tail=.53):
    return 1-smoothstep(max(0., (p-tail)/(1-tail)))


def _point(o, a, r):
    return o[0]+cos(a)*r, o[1]+sin(a)*r


def _transform(o, angle, scale=1.):
    ct, st = cos(angle)*scale, sin(angle)*scale
    return lambda x, y: (o[0]+ct*x-st*y, o[1]+st*x+ct*y)


def _travel(a, p, speed, origin=CENTER, gravity=12.):
    x, y = _point(origin, a, 5+(1-(1-p)**2)*speed)
    return x, y+gravity*p*p


def _groat(c, o, angle, size, alpha, roasted=False):
    """A plump triangular groat, with a ridge and three visible facets."""
    tr = _transform(o, angle, size)
    pts = [tr(*q) for q in ((-1.,.55),(-.78,-.03),(-.15,-1.),(.22,-.83),
                            (.94,.45),(.64,.81),(-.61,.85))]
    ridge = tr(.02,.29)
    body = (159,108,63,255) if roasted else GROAT
    hi = (223,166,99,255) if roasted else GROAT_LIGHT
    c.polygon(pts,fade(body,alpha),fade(HULL,alpha),.8)
    c.polygon([pts[0],pts[1],pts[2],ridge],fade(hi,.94*alpha))
    c.polygon([pts[2],pts[3],pts[4],ridge],fade(body,alpha))
    c.polygon([pts[4],pts[5],pts[6],pts[0],ridge],fade(GROAT_SHADOW,.83*alpha))
    c.line([tr(-.12,-.77),ridge],fade(GROAT_LIGHT,.83*alpha),.65)


def _grain_burst(c, p):
    rng=Random(810)
    a=_life(p,.56)
    for i in range(28):
        angle=tau*i/28+rng.uniform(-.18,.18)
        speed=rng.uniform(9,49)
        size=rng.uniform(2.1,5.1)*(1-.28*p)
        o=_travel(angle,p,speed,gravity=9.)
        _groat(c,o,rng.uniform(-pi,pi)+p*rng.uniform(-5,5),size,a,i%4==0)
    # A few tiny flour flecks behind the more legible, solid groats.
    for i in range(16):
        angle=tau*i/16+.14
        x,y=_travel(angle,p,rng.uniform(25,52),gravity=5.)
        c.ellipse((x,y),1.1*(1-.4*p),fill=fade(FLOUR_LIGHT,.65*a))


def _flour_puff(c, p):
    """A particulate cloud that expands into separate dusty lobes and vanishes."""
    rng=Random(818)
    a=_life(p,.38)
    spread=1-(1-p)**2
    haze=Canvas(c.frame_size,c.super)
    for i in range(23):
        angle=tau*i/23+rng.uniform(-.34,.34)
        # Mix slower central billows with the expanding outer lobes.
        reach=rng.uniform(3,39)
        o=_point(CENTER,angle,2+spread*reach)
        r=rng.uniform(7,15)*(0.47+.53*spread)
        haze.ellipse(o,r,r*.86,fill=fade(FLOUR,.31*a))
        haze.ellipse((o[0]-r*.2,o[1]-r*.22),r*.70,r*.63,fill=fade(FLOUR_LIGHT,.27*a))
    c.image.alpha_composite(haze.image.filter(ImageFilter.GaussianBlur(c.super*1.05)))
    for i in range(65):
        angle=rng.uniform(0,tau)
        x,y=_point(CENTER,angle,3+spread*rng.uniform(2,54))
        r=rng.uniform(.45,1.75)*(1-.30*p)
        c.ellipse((x,y),r,r*.75,fill=fade(FLOUR_LIGHT if i%3 else FLOUR,.68*a))


def _grain_shower(c,p):
    """A steady local rain of groats; births and deaths fade at the boundaries."""
    rng=Random(853)
    for i in range(18):
        u=(p+i*.381966)%1
        x=72+rng.uniform(-38,38)+sin(tau*u+i)*5
        y=20+98*u*u
        a=smoothstep(min(1,u*8))*smoothstep(min(1,(1-u)*7))
        _groat(c,(x,y),rng.uniform(-pi,pi)+tau*u*(1 if i%2 else -1),rng.uniform(2.6,4.5),a,i%5==0)


def _noodle(c, points, width, a, seed):
    """One round strand, with a soft cylindrical face and sparse flour specks."""
    if a<=.015:
        return
    c.line(points,fade(SOBA_DARK,a),width+1.65)
    c.line(points,fade(SOBA,a),width)
    c.line([(x-.32,y-.62) for x,y in points],fade(SOBA_LIGHT,.82*a),max(.72,width*.35))
    rng=Random(seed)
    for j in range(2,len(points)-1,7):
        x,y=points[j]
        c.ellipse((x+rng.uniform(-.4,.4),y+rng.uniform(-.3,.3)),.42,fill=fade(SOBA_DARK,.55*a))
    for x,y in (points[0],points[-1]):
        c.ellipse((x,y),width*.46,fill=fade(SOBA,a))


def _soba_whip(c,p):
    """Several long flexible strands unfurl +X then trail and recoil."""
    a=_life(p,.52)*smoothstep(min(1,.3+p*5))
    swing=-.88+1.72*p
    # Each strand follows the same swing, delayed and offset. A compact tail
    # stays near the grip; the forward tip is a rounded noodle, not a blade.
    for j in range(4):
        points=[]
        for k in range(45):
            t=k/44
            radius=(8+51*t)*(1-.17*p)
            theta=swing-(.60+j*.115)*t+sin(t*tau+p*tau+j*.63)*.16*t
            points.append(_point(CENTER,theta,radius))
        _noodle(c,points,3.4-j*.32,a*(1-.12*j),880+j)
    for j in range(2):
        theta=swing-.25-j*.30
        path=[_point(CENTER,theta-.25*k/20,38+19*k/20) for k in range(21)]
        c.line(path,fade(SOBA_LIGHT,.44*a),1.5)


def _soba_tangle(c,p):
    """A moving bundle of looping soba strands, for a sustained trap or orb."""
    # Independently shaped closed-ish loops, with different axes and lengths.
    # Writhe without rotating the whole artwork or making a uniform spiral.
    for j in range(7):
        points=[]
        theta=j*2.399963+.11*sin(tau*p+j)
        tr=_transform(CENTER,theta)
        for k in range(65):
            u=tau*k/64
            x=(27+3*sin(tau*p+j))*cos(u)+5*cos(2*u+tau*p+j)
            y=(11+2*cos(tau*p+j))*sin(u)+4*sin(3*u-tau*p+j)
            points.append(tr(x,y))
        _noodle(c,points,3.5 if j%2 else 3.1,1.,900+j)
    # Free noodle ends are short curved strands, not unattached sparkles.
    for j in range(4):
        theta=j*pi*.5+.35
        tr=_transform(CENTER,theta)
        path=[tr(18+22*k/24,6*sin(k/24*pi*1.7+tau*p+j)) for k in range(25)]
        _noodle(c,path,3.,1.,920+j)


def _soba_snap(c,p):
    """Long and short curved fragments fly outward; length persists as they fall."""
    rng=Random(909)
    a=_life(p,.51)
    for i in range(15):
        angle=tau*i/15+rng.uniform(-.21,.21)
        length=rng.uniform(12,26)*(1-.23*p)
        o=_travel(angle,p,rng.uniform(12,45),gravity=8.)
        tr=_transform(o,angle+rng.uniform(-1.7,1.7)+p*rng.uniform(-3,3))
        bend=rng.uniform(2.5,7.)
        path=[tr(length*(k/30-.5),bend*sin(k/30*pi*1.45+i*.23)) for k in range(31)]
        _noodle(c,path,rng.uniform(2.5,3.5),a,940+i)


def _ruffle_points(w,h,phase,warp=1.):
    """A broad pasta sheet with corrugations only on its two cut long edges."""
    upper=[];lower=[]
    for j in range(33):
        u=j/32
        x=w*(u-.5)
        fold=sin(tau*u*4+phase)
        wave=warp*h*.15*sin(pi*u+phase*.3)
        upper.append((x,-h*.5+h*.11*fold+wave))
        lower.append((x,h*.5+h*.11*fold+wave))
    return upper,lower


def _sheet(c,o,angle,w,h,phase,a,warp=1.):
    tr=_transform(o,angle)
    up,lo=_ruffle_points(w,h,phase,warp)
    edge=[tr(x,y) for x,y in up+lo[::-1]]
    c.polygon(edge,fade(PASTA,a),fade(PASTA_EDGE,a),1.15)
    c.polygon([tr(x,y+h*.16) for x,y in up]+[tr(x,y-h*.19) for x,y in lo[::-1]],fade(PASTA_LIGHT,.72*a))
    c.line([tr(x,y+.8) for x,y in up],fade(PASTA_LIGHT,.98*a),1.3)
    c.line([tr(x,y-.55) for x,y in lo],fade(PASTA_EDGE,.72*a),1.0)
    for j in (5,13,21,29):
        x,y=up[j]
        c.line([tr(x,y+.7),tr(x+.4,y+h*.20)],fade(PASTA_EDGE,.55*a),.85)


def _dry_shatter(c,p):
    rng=Random(1012)
    a=_life(p,.53)
    for i in range(12):
        theta=tau*i/12+rng.uniform(-.2,.2)
        o=_travel(theta,p,rng.uniform(12,44),gravity=9.)
        w=rng.uniform(10,24)*(1-.32*p)
        h=rng.uniform(5.5,11.)*(1-.2*p)
        _sheet(c,o,theta+rng.uniform(-1.3,1.3)+p*rng.uniform(-4,4),w,h,i*.8,a)
    for i in range(12):
        theta=rng.uniform(0,tau)
        o=_travel(theta,p,rng.uniform(30,54),gravity=4.)
        tr=_transform(o,theta+p*3)
        c.polygon([tr(-1.8,1.8),tr(0,-2.8),tr(2.5,1.2)],fade(PASTA_LIGHT,a),fade(PASTA_EDGE,a),.6)


def _lasagna_slap(c,p):
    """A wide floppy lasagna sheet flies forward, folds over and fans into a wake."""
    a=_life(p,.49)
    angle=-.95+1.65*p
    center=_point(CENTER,angle,20+20*sin(pi*p))
    # Across the direction of motion: preserve a broad wavy sheet silhouette.
    # The preceding path is suggested by two lighter folded sheet portions.
    for j in (2,1):
        q=max(0,p-.11*j)
        theta=-.95+1.65*q
        o=_point(CENTER,theta,16+19*sin(pi*q))
        _sheet(c,o,theta+pi/2,29-4*j,8,3*q+j,.39*a,1.4)
    _sheet(c,center,angle+pi/2,35+21*sin(pi*p),12+4*sin(pi*p),tau*p,a,2.)
    for j in range(5):
        theta=angle+.13*(j-2)
        x,y=_point(CENTER,theta,44+7*sin(pi*p)+j*2)
        c.ellipse((x,y),2.4*(1-.4*p),1.25,fill=fade(SAUCE,.77*a),outline=fade(SAUCE_DARK,.70*a),width=.6)


def _layer_chunk(c,o,angle,w,h,phase,a):
    """A torn cooked lasagna cross-section: pasta, sauce, ricotta, cheese."""
    tr=_transform(o,angle)
    top,bottom=_ruffle_points(w,h*.47,phase,.8)
    # Local thickness in the view plane. Each strip follows the same wavy edge.
    lower=[(x,y+h*.70) for x,y in bottom]
    c.polygon([tr(*q) for q in top+lower[::-1]],fade(SAUCE_DARK,a),fade(PASTA_EDGE,a),1.)
    for dy,color,thickness in ((.06,PASTA_LIGHT,.10),(.18,SAUCE,.16),(.36,RICOTTA,.16),(.55,PASTA,.12)):
        pts=[tr(x,y+h*dy) for x,y in bottom]
        c.line(pts,fade(color,a),max(1.0,h*thickness))
    c.polygon([tr(*q) for q in top+bottom[::-1]],fade(CHEESE,a),fade(PASTA_EDGE,a),.9)
    c.line([tr(x,y+.3) for x,y in top],fade(PASTA_LIGHT,.95*a),1.)
    for j in (5,13,23,29):
        x,y=top[j]
        c.ellipse(tr(x,y+h*.15),max(.9,h*.11),max(.6,h*.07),fill=fade(TOAST,.90*a))
    if int(phase*10)%3==0:
        c.ellipse(tr(w*.15,0),1.7,1.1,fill=fade(BASIL,a))


def _layer_burst(c,p):
    rng=Random(1103)
    a=_life(p,.53)
    for i in range(9):
        theta=tau*i/9+rng.uniform(-.19,.19)
        o=_travel(theta,p,rng.uniform(12,42),gravity=8.)
        _layer_chunk(c,o,theta+rng.uniform(-1.5,1.5)+p*rng.uniform(-3.3,3.3),
                     rng.uniform(13,23)*(1-.26*p),rng.uniform(8,12)*(1-.25*p),i*.9,a)
    for i in range(19):
        theta=rng.uniform(0,tau)
        o=_travel(theta,p,rng.uniform(28,52),gravity=6.)
        r=rng.uniform(1.5,3.4)*(1-.35*p)
        if i%3:
            c.ellipse(o,r,r*.64,fill=fade(SAUCE if i%2 else RICOTTA,a),outline=fade(SAUCE_DARK,.77*a),width=.6)
        else:
            _sheet(c,o,theta+p*2,r*2.7,r*1.3,i,a)


DRAWERS = dict(zip((name for name,_,_ in ROWS), (
    _grain_burst,_flour_puff,_grain_shower,_soba_whip,_soba_tangle,_soba_snap,
    _dry_shatter,_lasagna_slap,_layer_burst,
)))


def _impact(family, intent, size=128):
    return make_spec(family,intent,placement="contact",extra_anchor="contact",relationship="impact",size=size)


def _swing(family, intent):
    return make_spec(family,intent,placement="source",orientation="positive_x_is_forward",mirror_x=True,
                     extra_anchor="grip",relationship="active",size=128)


SPECS = {
    "noodly_buckwheat_burst": _impact("grain", "Triangular buckwheat groats scatter out of a struck sack or food projectile."),
    "noodly_buckwheat_flour_puff": _impact("flour", "Fine pale buckwheat flour expands and disperses on impact.",120),
    "noodly_buckwheat_shower": make_spec("grain","Continuous falling groats from a grain chute or food-themed emitter.",loop=True,placement="source",orientation="positive_y_points_downstream",extra_anchor="emitter",attachment="follow_source",relationship="sustain",size=120),
    "noodly_soba_whip": _swing("noodle_motion","Long grey-brown soba strands lash forward and curl back about their grip."),
    "noodly_soba_tangle": make_spec("noodle_motion","A compact writhing bundle of tangled soba, for a sustained effect.",loop=True,placement="source",extra_anchor="emitter",attachment="follow_source",relationship="sustain",size=94),
    "noodly_soba_snap": _impact("food_fragments","Curved lengths of soba scatter from a snapped noodle bundle."),
    "noodly_lasagna_shatter": _impact("food_fragments","Dry ruffled lasagna sheets break into sharp curled pieces and crumbs."),
    "noodly_lasagna_slap": _swing("noodle_motion","A broad flexible lasagna sheet flaps through a forward swing, with sauce flecks."),
    "noodly_lasagna_layer_burst": _impact("food_fragments","Cooked lasagna breaks into distinct pasta, sauce, ricotta and browned cheese layers."),
}
ORIGINS = {name: CENTER for name,_,_ in ROWS}
ORIGINS["noodly_buckwheat_shower"] = TOP


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(fx=FX,target_name=TARGET_NAME,display_name="Noodly Grain and Pasta VFX",
        character_context_id="noodly_temple",rows=ROWS,drawers=DRAWERS,specs=SPECS,
        origins=ORIGINS,out_dir=out_dir,frame_size=FRAME_SIZE,whole_frames=True)


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(target_name=TARGET_NAME,rows=ROWS,drawers=DRAWERS,
        specs=SPECS,out_dir=out_dir,frame_size=FRAME_SIZE)
