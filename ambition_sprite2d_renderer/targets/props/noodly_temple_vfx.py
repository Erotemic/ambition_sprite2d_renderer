"""Detached, deforming effects for the Noodly Temple and its wider dimension.

Liquids, particulate food, steam and curved wakes are baked flipbooks, not
articulated rigid parts. Their whole canvases keep the contact/emitter still
while the effect changes size. These are visual clips, not damage or triggers.
All row names are globally distinct; the published FX record registers them.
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

TARGET_NAME = "noodly_temple_vfx"
# These can be fired by scenery as well as the FSM: no character owns them.
# The frames already fade (including each emitter's periodic births/deaths).
# Decoded on demand, not at boot: no move or room names these rows yet.
FX = {"cue_family": "noodly_temple", "residency": "OwnedByCharacter", "fade": "InItsFrames"}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144, 144)
ROWS = [
    ("noodly_marinara_splat", 10, 48),
    ("noodly_meatball_burst", 11, 48),
    ("noodly_sauce_splash", 11, 48),
    ("noodly_sauce_boil", 16, 72),
    ("noodly_steam_plume", 16, 78),
    ("noodly_cistern_bubbles", 12, 75),
    ("noodly_bell_ring", 12, 54),
    ("noodly_pasta_shatter", 11, 50),
    ("noodly_parmesan_burst", 11, 52),
    ("noodly_pool_noodle_swish", 9, 42),
]

INK = (67, 28, 22, 255)
RED = (194, 43, 22, 255)
RED_LIGHT = (245, 94, 34, 255)
HOT = (255, 179, 84, 255)
MEAT = (142, 75, 43, 255)
CRUST = (202, 124, 68, 255)
PASTA = (239, 185, 81, 255)
PASTA_LIGHT = (255, 230, 148, 255)
PASTA_DARK = (150, 91, 40, 255)
CHEESE = (250, 222, 141, 255)
BASIL = (84, 146, 62, 255)
STEAM = (235, 226, 204, 255)
STEAM_LIGHT = (255, 250, 231, 255)
BRONZE = (163, 103, 53, 255)
GOLD = (255, 201, 101, 255)
WATER = (66, 164, 196, 255)
WATER_LIGHT = (198, 247, 248, 255)
FOAM = (66, 200, 220, 255)
FOAM_LIGHT = (164, 240, 248, 255)
FOAM_DARK = (26, 126, 158, 255)
CENTER = (72., 72.)
SURFACE = (72., 108.)


def _life(p: float, end_start: float = .53) -> float:
    return (1 - smoothstep(max(0., (p-end_start)/(1-end_start))))


def _point(o, a, r):
    return o[0]+cos(a)*r, o[1]+sin(a)*r


def _path(o, a, b, radius, count=32):
    return [_point(o, a+(b-a)*j/count, radius) for j in range(count+1)]


def _drop(c, x, y, a, r, stretch, alpha, color=RED, bright=HOT, outline=INK):
    """A broad liquid head with a taper opposite its direction of travel."""
    if r < .65 or alpha <= .015:
        return
    def tr(u, v):
        return x+cos(a)*u-sin(a)*v, y+sin(a)*u+cos(a)*v
    pts = [tr(r*cos(tau*i/24), r*.78*sin(tau*i/24)) for i in range(24)]
    pts[10:15] = [tr(-r*stretch, 0)]
    c.polygon(pts, fade(color, alpha), fade(outline, .90*alpha), max(.65,r*.20))
    c.ellipse(tr(r*.26, -r*.28), max(.45,r*.32), max(.36,r*.20), fill=fade(bright, .84*alpha))


def _sauce_blob(c, o, radius, alpha, seed=0):
    """An irregular connected liquid sheet, with dark edges and warm sheen."""
    rng = Random(seed)
    points = []
    for i in range(60):
        a = tau*i/60
        r = radius*(.80+.17*cos(7*a+.7)+.12*sin(5*a+1.4)+.03*rng.random())
        points.append(_point(o,a,r))
    c.polygon(points, fade(RED,alpha), fade(INK,alpha), 1.5)
    c.polygon([(o[0]+.78*(x-o[0]),o[1]+.68*(y-o[1])-radius*.09) for x,y in points], fade(RED_LIGHT,.85*alpha))
    c.line(_path((o[0]-radius*.08,o[1]-radius*.06), pi*1.10, pi*1.58, radius*.52), fade(HOT,.82*alpha), max(1.1,radius*.09))


def _splat(c: Canvas, p: float):
    alpha = _life(p,.38)
    spread = 1-(1-p)**3
    _sauce_blob(c, CENTER, (8+25*spread)*(1-.32*p), alpha, 12)
    rng = Random(50)
    for i in range(13):
        a=tau*i/13+rng.uniform(-.15,.15)
        reach=8+spread*rng.uniform(24,60)
        x,y=_point(CENTER,a,reach)
        _drop(c,x,y,a,rng.uniform(2.2,5.2)*(1-.67*p),1.6+.8*p,alpha)


def _meatball(c: Canvas, p: float):
    alpha=_life(p,.45)
    reach=1-(1-p)**2
    if p<.48:
        _sauce_blob(c,CENTER,10+20*reach,alpha*_life(p/.48,.22),21)
    rng=Random(93)
    for i in range(9):
        a=tau*i/9+rng.uniform(-.18,.18)
        x,y=_point(CENTER,a,8+reach*rng.uniform(29,52))
        y+=12*p*p
        r=rng.uniform(6.0,10.0)*(1-.43*p)
        angle=a+p*(2 if i%2 else -2)
        pts=[_point((x,y),angle+tau*k/7,r*rng.uniform(.72,1.08)) for k in range(7)]
        c.polygon(pts,fade(MEAT,alpha),fade(INK,alpha),1.1)
        c.polygon([(x+(u-x)*.68-r*.13,y+(v-y)*.62-r*.15) for u,v in pts],fade(CRUST,.90*alpha))
        c.line([_point((x,y),angle,r*.70),_point((x,y),angle+.9,r*.82)],fade(RED_LIGHT,alpha),max(1,r*.25))
        for k in range(2):
            c.ellipse(_point((x,y), angle+k*2.6, r*.38),max(.6,r*.14),fill=fade(INK,.55*alpha))
    for i in range(10):
        a=tau*i/10+.24
        x,y=_point(CENTER,a,14+reach*rng.uniform(31,56))
        _drop(c,x,y+8*p*p,a,3.0*(1-.64*p),1.8,alpha)


def _curve(points, count=8):
    """Open Catmull-Rom interpolation, with clamped endpoint tangents."""
    out=[]
    for i in range(len(points)-1):
        a,b,c,d=points[max(0,i-1)],points[i],points[i+1],points[min(len(points)-1,i+2)]
        for j in range(count):
            t=j/count
            out.append(tuple(.5*((2*b[k])+(-a[k]+c[k])*t+
                (2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+
                (-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in (0,1)))
    return out+[points[-1]]


def _splash(c: Canvas, p: float):
    """Surface-normal liquid crown with fluid fingers and a falling sheet."""
    x,y=SURFACE
    alpha=_life(p,.54)
    width=12+40*(1-(1-p)**2)
    height=9+39*sin(pi*p)**.75
    controls=[(-1.,0),(-.91,.32),(-.87,.70),(-.76,.92),(-.69,.57),
              (-.49,.22),(-.35,.37),(-.24,.76),(-.13,1.04),(-.06,.74),
              (.08,.28),(.27,.27),(.45,.74),(.57,.85),(.64,.50),(.81,.18),(.96,.23),(1.,0)]
    rim=_curve([(x+u*width,y-v*height) for u,v in controls])
    # Close the narrow near-side lip below the crown. Both layers belong to
    # the moving liquid, not to a baked ground shadow.
    base=_curve([(x+width,y),(x+width*.6,y+3),(x-width*.5,y+4),(x-width,y)])
    c.polygon(rim+base,fade(RED,alpha),fade(INK,alpha),1.6)
    c.polygon([(x+(u-x)*.93,y+(v-y)*.83+1) for u,v in rim]+base,fade(RED_LIGHT,.90*alpha))
    c.line([(u,y+(v-y)*.95+1.2) for u,v in rim[8:-8]],fade(HOT,.86*alpha),1.5)
    c.line(_curve([(x-width*.7,y-2),(x-width*.34,y-5),(x+width*.2,y-3),(x+width*.7,y-2)]),fade(HOT,.85*alpha),1.3)
    rng=Random(20)
    for i in range(12):
        vx=rng.uniform(-48,48)
        vy=rng.uniform(93,157)
        xx=x+vx*p
        yy=y-7-vy*p+vy*.85*p*p
        a= -pi/2+vx/95
        _drop(c,xx,yy,a,rng.uniform(2.0,4.3)*(1-.6*p),2.,alpha)


def _boil(c: Canvas, p: float):
    # Bubble cycles are phase-staggered, and vanish at both ends of each
    # particle lifetime. The loop never needs a duplicated last frame.
    x,y=SURFACE
    rng=Random(81)
    for i in range(7):
        u=(p+i/7)%1
        xx=x-43+i*14.3+rng.uniform(-2,2)
        r=rng.uniform(4.5,7.0)
        if u<.68:
            t=u/.68
            h=smoothstep(min(1,t*3))
            a=smoothstep(min(1,t*5))
            c.ellipse((xx,y-2.5-r*.50*h),r*(.45+.55*h),r*(.15+.65*h),fade(RED,a),fade(INK,a),1.15)
            c.arc((xx,y-3-r*.50*h),r*.77*h+.3,r*.53*h+.3,194,305,fade(HOT,.95*a),1.45)
        else:
            t=(u-.68)/.32
            a=sin(pi*t)
            c.ellipse((xx,y-2),r*(1+t*.8),r*.34,outline=fade(HOT,.75*a),width=1.2)
            for j in (-1,1):
                _drop(c,xx+j*(2+8*t),y-4-20*t*(1-t),-pi/2+j*.6,1.9*(1-.45*t),1.4,a,RED_LIGHT,HOT)


def _steam(c: Canvas,p: float):
    """Rising, curling transparent wisps with a smooth, diffuse silhouette."""
    vapour=Canvas(c.frame_size,c.super)
    for lane in range(3):
        for k in range(3):
            u=(p+k/3+lane*.13)%1
            a=sin(pi*u)**1.6
            x=72+(lane-1)*24+sin(tau*(u*.85+lane*.22))*(3+10*u)
            y=112-86*u
            # Ribbon segments stretch upward as the steam rises and expand.
            r=4.5+8*u
            length=14+17*u
            centerline=[(x+sin(q*1.65+u*4+lane)*r*.72,y-q*length)
                        for q in (0,.25,.50,.75,1)]
            path=_curve(centerline)
            left=[];right=[]
            for j,(xx,yy) in enumerate(path):
                t=j/(len(path)-1)
                w=r*sin(pi*t)**.8
                left.append((xx-w,yy));right.append((xx+w,yy))
            vapour.polygon(left+right[::-1],fade(STEAM,.26*a))
            vapour.line(path,fade(STEAM_LIGHT,.22*a),max(1.2,r*.56))
    # Feather the vapor's alpha rather than creating stacked opaque smoke balls.
    c.image.alpha_composite(vapour.image.filter(ImageFilter.GaussianBlur(c.super*1.35)))


def _bubbles(c: Canvas,p: float):
    """A local column of clear water bubbles rising and popping in little rings."""
    rng=Random(31)
    for i in range(8):
        u=(p+i*.382)%1
        x=72+rng.uniform(-45,45)+sin(u*tau+i)*3
        r=rng.uniform(2.5,5.3)
        if u<.78:
            t=u/.78
            a=sin(pi*min(1,t*.83+.04)) * smoothstep(min(1,t*4))
            y=108-49*t
            c.ellipse((x,y),r,r*.95,fill=fade(WATER,.16*a),outline=fade(WATER_LIGHT,.82*a),width=1.3)
            c.arc((x,y),r*.73,r*.70,190,275,fade((255,255,246,255),a),1.15)
        else:
            t=(u-.78)/.22
            a=sin(pi*t)
            c.ellipse((x,57),r*(1+t*1.8),r*.38,outline=fade(WATER_LIGHT,.73*a),width=1.1)


def _bell(c: Canvas,p: float):
    """Expanding opposed sound arcs: leave the bell itself visible."""
    for i in range(3):
        t=(p-i*.15)/.70
        if not 0<=t<=1:
            continue
        a=sin(pi*t)**.72
        r=13+50*t
        for side in (0,pi):
            pts=_path(CENTER,side-.75,side+.75,r,24)
            c.line(pts,fade(BRONZE,.86*a),4.2*(1-.60*t))
            c.line(pts,fade(GOLD,.96*a),2.2*(1-.48*t))
        for side in (-1,1):
            c.star((72+side*r*.77,72-r*.71),2.8*(1-.45*t),fade(PASTA_LIGHT,a))
    if p<.37:
        a=_life(p/.37,.15)
        c.star((72,91),8*(.5+p),fade(PASTA_LIGHT,a),inner=.22)


def _pasta(c: Canvas,p: float):
    """Angular snapped spaghetti and little curved tubular pasta fragments."""
    rng=Random(172)
    alpha=_life(p,.56)
    for i in range(20):
        a=tau*i/20+rng.uniform(-.16,.16)
        x,y=_point(CENTER,a,6+(1-(1-p)**2)*rng.uniform(27,56))
        y+=12*p*p
        theta=a+rng.uniform(-1.6,1.6)+p*rng.uniform(-3,3)
        length=rng.uniform(5,17)*(1-.43*p)
        u,v=cos(theta)*length*.5,sin(theta)*length*.5
        pts=[(x-u,y-v),(x-sin(theta)*1.8,y+cos(theta)*1.8),(x+u,y+v)]
        w=rng.uniform(2.2,4.3)*(1-.30*p)
        c.line(pts,fade(PASTA_DARK,alpha),w+1.2)
        c.line(pts,fade(PASTA,alpha),w)
        c.line([(xx-.45,yy-.6) for xx,yy in pts],fade(PASTA_LIGHT,.85*alpha),max(.8,w*.33))
        if i%4==0:
            c.ellipse(pts[-1],max(1,w*.49),max(.9,w*.35),fade(PASTA_LIGHT,alpha),fade(PASTA_DARK,alpha),.65)


def _parmesan(c: Canvas,p: float):
    """Ivory flakes and small golden crumbs, with occasional green basil."""
    rng=Random(207)
    alpha=_life(p,.56)
    for i in range(29):
        a=tau*i/29+rng.uniform(-.13,.13)
        r=7+(1-(1-p)**2)*rng.uniform(22,54)
        x,y=_point(CENTER,a,r)
        y+=8*p*p
        size=rng.uniform(2.0,6.0)*(1-.36*p)
        angle=a+p*rng.uniform(-4,4)
        pts=[_point((x,y),angle+k*tau/4,size*rng.uniform(.63,1.05)) for k in range(4)]
        color=BASIL if i%9==0 else CHEESE if i%3 else PASTA_LIGHT
        c.polygon(pts,fade(color,alpha),fade(PASTA_DARK,.66*alpha),.75)
        c.line([pts[0],pts[1]],fade(STEAM_LIGHT,.70*alpha),.75)


def _swish(c: Canvas,p: float):
    """A flexible foam-colored wake, not a metal sword slash or another weapon.

    Authored +X forward at the middle of the swing. Rotate/mirror about grip.
    The effect is detached; it does not change the held prop's actual pose.
    """
    a=_life(p,.45)*smoothstep(min(1,p*5+.25))
    start=-1.12+1.5*p
    length=.26+1.28*sin(pi*p)**.70
    end=start+length
    # Broad bent ribbon tapering at its old end; highlights follow the wake.
    outer=[]; inner=[]
    for i in range(33):
        t=i/32
        theta=start+(end-start)*t
        r=48+9*t+4*sin(pi*t)
        half=1.0+7.2*sin(pi*t)**.75
        outer.append(_point(CENTER,theta,r+half))
        inner.append(_point(CENTER,theta,r-half))
    c.polygon(outer+inner[::-1],fade(FOAM,.63*a))
    c.line(outer,fade(FOAM_LIGHT,.93*a),2.2)
    c.line(inner,fade(FOAM_DARK,.69*a),1.5)
    for i in range(3):
        theta=end-.1-i*.17
        pts=[_point(CENTER,theta-.27,35+i*7),_point(CENTER,theta,43+i*7)]
        c.line(pts,fade(FOAM_LIGHT,.64*a),2.5-i*.43)


DRAWERS = {
    "noodly_marinara_splat": _splat, "noodly_meatball_burst": _meatball,
    "noodly_sauce_splash": _splash, "noodly_sauce_boil": _boil,
    "noodly_steam_plume": _steam, "noodly_cistern_bubbles": _bubbles,
    "noodly_bell_ring": _bell, "noodly_pasta_shatter": _pasta,
    "noodly_parmesan_burst": _parmesan, "noodly_pool_noodle_swish": _swish,
}
SPECS = {
    "noodly_marinara_splat": make_spec("sauce", "Radial sauce sheet and droplets at projectile or melee contact.", placement="contact", extra_anchor="contact", relationship="impact"),
    "noodly_meatball_burst": make_spec("food_fragments", "Roasted fragments and marinara when a meatball breaks or an attack dissipates.", placement="contact", extra_anchor="contact", relationship="impact"),
    "noodly_sauce_splash": make_spec("sauce", "A crown of hot sauce rising off a tray or other surface.", placement="surface", orientation="positive_y_points_toward_surface", extra_anchor="contact", relationship="impact"),
    "noodly_sauce_boil": make_spec("boiling", "Staggered red bubbles popping just above the sauce; overlay, not a replacement tray.", loop=True, placement="surface", orientation="positive_y_points_toward_surface", extra_anchor="emitter", attachment="follow_source", relationship="sustain", size=100),
    "noodly_steam_plume": make_spec("steam", "Warm vapor from the scullery, sauce trays and hot pots.", loop=True, placement="surface", orientation="positive_y_points_toward_surface", extra_anchor="emitter", attachment="follow_source", relationship="sustain", size=112),
    "noodly_cistern_bubbles": make_spec("water", "Transparent rising bubbles inside a cistern pool, with local pops; origin at the bottom of the column.", loop=True, placement="surface", orientation="positive_y_points_toward_surface", extra_anchor="emitter", attachment="follow_source", relationship="sustain", size=104),
    "noodly_bell_ring": make_spec("resonance", "Expanding gold sound waves for the three belfry bells or encounter bell.", placement="source", extra_anchor="emitter", relationship="release", size=128),
    "noodly_pasta_shatter": make_spec("food_fragments", "Snapped pasta shards from broken noodles, ceramic-like pasta structures or enemy defeat.", placement="contact", extra_anchor="contact", relationship="impact", size=128),
    "noodly_parmesan_burst": make_spec("food_fragments", "A flurry of ivory Parmesan shavings, toasted crumbs and basil.", placement="contact", extra_anchor="contact", relationship="impact", size=128),
    "noodly_pool_noodle_swish": make_spec("motion", "Flexible cyan foam wake for a pool-noodle swing, +X forward about the grip.", placement="source", orientation="positive_x_is_forward", mirror_x=True, extra_anchor="grip", relationship="active", size=128),
}
ORIGINS = {name: CENTER for name, _, _ in ROWS}
for name in ("noodly_sauce_splash", "noodly_sauce_boil", "noodly_steam_plume", "noodly_cistern_bubbles"):
    ORIGINS[name] = SURFACE


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(fx=FX, target_name=TARGET_NAME,
        display_name="Noodly Temple VFX", character_context_id="noodly_temple",
        rows=ROWS, drawers=DRAWERS, specs=SPECS, origins=ORIGINS,
        out_dir=out_dir, frame_size=FRAME_SIZE, whole_frames=True)


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(target_name=TARGET_NAME, rows=ROWS, drawers=DRAWERS,
        specs=SPECS, out_dir=out_dir, frame_size=FRAME_SIZE)
