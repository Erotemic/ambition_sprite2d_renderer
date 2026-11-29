"""Three one-shot blasts for the clockwork and cellular Automaton dimension.

Use a flipbook: the blast changes topology, breaks into fragments and fades.
The frames include the fade. All rows use the same center and frame size.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.draw import blending_draw, resize_transparent_sprite

TARGET_NAME = "automaton_explosions"
FX = {"cue_family": "automaton_explosion", "residency": "Core", "fade": "InItsFrames"}
ROWS = [
    ("automaton_clockwork_rupture", 12, 48),
    ("automaton_electrical_overload", 12, 48),
    ("automaton_cellular_cascade", 12, 48),
]
FRAME_SIZE = (144, 144)
CENTER = 72.
SUPER = 3
SHEET_FILES = [f"{TARGET_NAME}_{suffix}" for suffix in
               ("spritesheet.png", "spritesheet.yaml", "spritesheet.ron", "actor.ron")]
ACTOR_METADATA = {
    "actor": {"character_id": "fx_automaton_explosions", "display_name": "Automaton Explosions"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light",
             "locomotion_hint": "Stationary", "traits": ["fx", "explosion", "overlay"]},
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": CENTER, "y": CENTER}}},
    "tags": ["fx", "explosion", "overlay"],
}

INK = (42, 32, 55)
WHITE = (255, 252, 236)
BRASS = (218, 164, 79)
GOLD = (255, 218, 126)
ORANGE = (247, 126, 56)
STEEL = (117, 119, 153)
SMOKE = (94, 80, 116)
CYAN = (92, 220, 255)
BLUE = (62, 116, 225)
VIOLET = (124, 85, 202)
LIME = (190, 245, 84)


def _clamp(t):
    return min(1., max(0., t))


def _smooth(t):
    t = _clamp(t)
    return t*t*(3.-2.*t)


def _fade(t, start, end=1.):
    return 1.-_smooth((t-start)/(end-start))


def _out(t):
    return 1.-(1.-_clamp(t))**2.5


def _ink(color, alpha):
    return (*color, round(255*_clamp(alpha)))


def _polar(a, r):
    return math.cos(a)*r, math.sin(a)*r


def _add(a,b):
    return a[0]+b[0], a[1]+b[1]


def _transform(points, center, angle, sx=1.):
    co, si = math.cos(angle), math.sin(angle)
    return [(center[0]+co*x*sx-si*y, center[1]+si*x*sx+co*y) for x,y in points]


class Canvas:
    """Paint in pixels relative to the blast center."""
    def __init__(self):
        self.image = Image.new("RGBA", tuple(n*SUPER for n in FRAME_SIZE))
        self.draw = blending_draw(self.image)

    def pt(self, p):
        return tuple(round((v+CENTER)*SUPER) for v in p)

    # Skip alpha values that round to zero. The shared painter treats zero
    # alpha as an eraser, not a transparent overlay.
    def poly(self, pts, color, alpha=1., edge=None, width=.8):
        if round(255*_clamp(alpha)) == 0:
            return
        pts = [self.pt(p) for p in pts]
        self.draw.polygon(pts, fill=_ink(color,alpha))
        if edge is not None:
            self.draw.line(pts+[pts[0]], fill=_ink(edge,alpha), width=max(1,round(width*SUPER)), joint="curve")

    def line(self, pts, color, width, alpha=1.):
        if round(255*_clamp(alpha)) == 0:
            return
        self.draw.line([self.pt(p) for p in pts], fill=_ink(color,alpha), width=max(1,round(width*SUPER)), joint="curve")

    def disk(self, p, r, color, alpha=1., ry=None):
        if round(255*_clamp(alpha)) == 0 or r <= 0:
            return
        ry = r if ry is None else ry
        self.draw.ellipse([self.pt((p[0]-r,p[1]-ry)),self.pt((p[0]+r,p[1]+ry))],fill=_ink(color,alpha))

    def square(self, p, size, color, alpha=1.):
        if round(255*_clamp(alpha)) == 0 or size <= 0:
            return
        r=size/2
        self.draw.rectangle([self.pt((p[0]-r,p[1]-r)),self.pt((p[0]+r,p[1]+r))],fill=_ink(color,alpha))

    def arc(self, r, a, span, color, width, alpha):
        if round(255*_clamp(alpha)) == 0:
            return
        pts = [_polar(a+span*i/24,r) for i in range(25)]
        self.line(pts,color,width,alpha)

    def finish(self):
        return resize_transparent_sprite(self.image, FRAME_SIZE)


def _star(r, n, phase, inner=.52):
    return [_polar(phase+math.pi*i/n,r*(1. if i%2==0 else inner)) for i in range(2*n)]


def _flash(c, t, color, phase, spokes):
    # The first three frames carry the impact. The center clears before the debris.
    strength = _fade(t,.12,.46)
    r = 20.+24.*_out((t+.075)/.29)
    c.poly(_star(r,spokes,phase,.53),color,strength,INK,1.1)
    c.poly(_star(r*.83,spokes,phase+.09,.62),GOLD if color==ORANGE else CYAN,strength)
    c.poly(_star(r*.62,spokes,phase+.09,.56),WHITE,strength*.97)
    c.disk((0.,0.),r*.30,WHITE,strength)


def _pressure(c,t,color,phase,segments=5):
    r=18.+39.*_out((t+.07)/.67)
    alpha=_fade(t,.24,.75)*_smooth((t+.04)/.14)
    for i in range(segments):
        a=phase+math.tau*i/segments
        c.arc(r,a,math.tau/segments*.77,color,2.7-1.5*t,alpha*.85)
        c.arc(r-1.8,a+.04,math.tau/segments*.68,WHITE,.8,alpha*.7)


def _gear(c,p,r,angle,alpha,tilt):
    # Draw the hole on a local layer. It must not erase the flash behind the gear.
    local=Image.new("RGBA",c.image.size)
    d=ImageDraw.Draw(local)
    sx=.47+.53*abs(math.cos(tilt))
    def pts(rad, teeth=False):
        n=32
        return [c.pt(q) for q in _transform([_polar(math.tau*i/n,rad*(.77 if teeth and i%4 in (0,3) else 1.)) for i in range(n)],p,angle,sx)]
    outer=pts(r,True)
    d.polygon(outer,fill=_ink(BRASS,alpha))
    d.line(outer+[outer[0]],fill=_ink(INK,alpha),width=SUPER,joint="curve")
    d.polygon(pts(r*.67),fill=_ink(GOLD,alpha))
    d.polygon(pts(r*.44),fill=_ink((151,104,64),alpha))
    d.polygon(pts(r*.29),fill=(0,0,0,0))
    c.image.alpha_composite(local)


def _clockwork(c,t):
    rng=random.Random(53017)
    # Expanding smoke lobes remain close to the point of rupture.
    puffs=[]
    for i in range(12):
        a=i*math.tau/12+rng.uniform(-.24,.24)
        p=_polar(a,5.+rng.uniform(13,27)*_out(t+.09))
        p=_add(p,(0.,-4.*t))
        r=rng.uniform(8,13)*(.84+.45*t)
        alpha=.88*_fade(t,.32,.95)*_smooth((t+.09)/.18)
        puffs.append((p,r,alpha))
    # Paint the dark contour first, then the overlapping cloud body.
    for p,r,alpha in puffs:
        c.disk(p,r+1.5,INK,alpha*.85)
    for p,r,alpha in puffs:
        c.disk(p,r,SMOKE,alpha)
        c.disk(_add(p,(-2,-3)),r*.62,STEEL,alpha*.24)
    c.disk((0,-3*t),12+10*t,SMOKE,.86*_fade(t,.32,.92)*_smooth((t+.09)/.18))
    _pressure(c,t,GOLD,.27)
    _flash(c,t,ORANGE,.21,9)
    # Fixed fragment trajectories. Large fragments keep their physical shape.
    for i in range(14):
        a=math.tau*i/14+rng.uniform(-.17,.17)
        reach=rng.uniform(38,53)
        spin=rng.uniform(-7.,7.)
        r=rng.uniform(3.1,6.2)
        p=_polar(a,5.+reach*_out(t+.10))
        p=_add(p,(0.,6.*t*t))
        alpha=_fade(t,.64,.98)*_smooth((t+.035)/.14)
        angle=a+spin*t
        if i in (1,5,9,12):
            _gear(c,p,r+2.7,angle,alpha,spin*t*.9+i)
        elif i%3==0:
            shape=[(-r,-r*.55),(r*.4,-r*.75),(r,r*.12),(r*.2,r*.65),(-r*.7,r*.4)]
            c.poly(_transform(shape,p,angle),STEEL,alpha,INK)
            c.line(_transform([(-r*.7,-r*.43),(r*.38,-r*.6)],p,angle),GOLD,.9,alpha)
        else:
            shape=[(-r*.3,-r*.7),(r*.3,-r*.7),(r*.3,r*.7),(-r*.3,r*.7)]
            c.poly(_transform(shape,p,angle),BRASS,alpha,INK)
            c.line(_transform([(-r*.5,-r*.65),(r*.5,-r*.65)],p,angle),GOLD,1.6,alpha)
    for i in range(18):
        a=rng.uniform(0,math.tau); reach=rng.uniform(33,59)
        p=_polar(a,reach*_out(t+.14)); q=_polar(a,max(0.,reach*_out(t+.14)-7.*_fade(t,.4)))
        alpha=_fade(t,.44,.9)
        c.line([q,p],ORANGE,1.6,alpha); c.disk(p,1.1,GOLD,alpha)


def _electrical(c,t):
    rng=random.Random(62031)
    _pressure(c,t,CYAN,.11,6)
    # A short expanding ionized cloud, not a solid disc that hides the arcs.
    c.disk((0,0),14+20*_out(t/.4),VIOLET,.28*_fade(t,.13,.58))
    c.disk((0,0),8+16*_out(t/.3),BLUE,.50*_fade(t,.12,.51))
    _flash(c,t,CYAN,.44,7)
    for i in range(8):
        a=math.tau*i/8+rng.uniform(-.22,.22)
        reach=rng.uniform(43,58); life=rng.uniform(.55,.83)
        r=reach*_out(t/.62+.23)
        alpha=_fade(t,.28,life)
        # Stable branch offsets; the root retracts as the arc breaks apart.
        offsets=[0.]+[rng.uniform(-7,7) for _ in range(4)]+[0.]
        root=3.+r*_smooth((t-.25)/.42)*.63
        pts=[]
        for j,offset in enumerate(offsets):
            u=j/5; p=_polar(a,root+(r-root)*u)
            pts.append(_add(p,_polar(a+math.pi/2,offset*_smooth(t/.18))))
        c.line(pts,VIOLET,6.0,alpha*.64)
        c.line(pts,BLUE,3.7,alpha)
        c.line(pts,CYAN,2.5,alpha)
        c.line(pts,WHITE,1.1,alpha)
        branch=[pts[3],_add(pts[3],_polar(a+(-1)**i*.83,9.)),_add(pts[3],_polar(a+(-1)**i*.49,15.))]
        c.line(branch,BLUE,2.6,alpha*.85); c.line(branch,CYAN,1.1,alpha)
    for i in range(22):
        a=rng.uniform(0,math.tau); reach=rng.uniform(33,60)
        r=reach*_out(t+.05)
        p=_polar(a,r); alpha=_fade(t,rng.uniform(.32,.57),.98)
        c.line([_polar(a,max(0,r-4.5)),p],CYAN,1.5,alpha)
        c.poly(_transform([(0,-2.1),(1.5,0),(0,2.1),(-1.5,0)],p,a),WHITE,alpha)


def _cellular(c,t):
    # A grid-aligned activation front. The cell lifetime depends on its arrival
    # time. Cells stay on the lattice until they extinguish.
    rng=random.Random(78491)
    pitch=7.
    for gy in range(-8,9):
        for gx in range(-8,9):
            d=math.hypot(gx,gy)
            delay=.045*d+rng.uniform(-.025,.025)
            age=t+.17-delay
            life=.19+rng.uniform(0,.17)
            keep=rng.random()
            if d>7.9 or age<=0 or age>=life or (d>2.8 and keep<.19):
                continue
            p=(gx*pitch,gy*pitch)
            bright=_fade(age/life,.18)
            alpha=_smooth(age/.045)*_fade(age/life,.45)*_fade(t,.68)
            color=LIME if (gx+gy)%4==0 else CYAN
            c.square(p,6.8,INK,alpha*.88)
            c.square(p,5.9,VIOLET,alpha)
            c.square(p,4.8,color,alpha)
            if bright>.4:
                c.square(p,3.2,WHITE,alpha*bright)
    # Broken square wavefronts, with a dense bright center on the first frames.
    r=17.+35.*_out((t+.07)/.68)
    alpha=_fade(t,.32,.77)
    for side in range(4):
        a=side*math.pi/2
        pts=_transform([(r*.83,r*.12),(r*.83,r*.55),(r*.38,r*.55)],(0,0),a)
        c.line(pts,VIOLET,3.2,alpha*.55)
        c.line(pts,CYAN,1.3,alpha*.8)
    flash=_fade(t,.10,.38)
    radius=17.+15.*_out((t+.04)/.24)
    c.poly([(0,-radius),(radius*.28,-radius*.28),(radius,0),(radius*.28,radius*.28),(0,radius),(-radius*.28,radius*.28),(-radius,0),(-radius*.28,-radius*.28)],CYAN,flash)
    c.square((0,0),radius*.87,WHITE,flash)
    # The bright core steps out along the same grid as the activation front.
    for x,y in ((-2,0),(2,0),(0,-2),(0,2),(-1,-1),(1,1)):
        c.square((x*pitch,y*pitch),5.8,WHITE,flash*.86)
    # Pixel debris leaves the front in small, quantized steps.
    for i in range(24):
        a=rng.uniform(0,math.tau); reach=rng.uniform(32,59)
        r=reach*_out(t+.03); p=_polar(a,r)
        p=tuple(round(v/2)*2 for v in p)
        alpha=_fade(t,.52,.99)*_smooth((t-.14)/.14)
        c.square(p,rng.choice((2.,3.,4.)),LIME if i%3==0 else CYAN,alpha)


_DRAW = dict(zip((row[0] for row in ROWS), (_clockwork,_electrical,_cellular)))


def _draw_frame(anim, frame_idx, nframes):
    c=Canvas()
    if frame_idx < nframes-1:
        _DRAW[anim](c,frame_idx/(nframes-1))
    return c.finish()


def _frame_meta(anim, frame_idx, nframes):
    return {"anchors": {"origin": {"x": CENTER, "y": CENTER}, "core": {"x": CENTER, "y": CENTER}},
            "effect": {"kind": anim, "progress": round(frame_idx/(nframes-1),4)}}


def render(out_dir: str | Path, **opts) -> list[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs=build_sheet(fx=FX,target=TARGET_NAME,rows=ROWS,render_fn=_draw_frame,
                        out_dir=out_dir,frame_size=FRAME_SIZE,frame_meta_fn=_frame_meta,
                        auto_crop=False,actor_metadata=ACTOR_METADATA)
    return [outputs[k] for k in ("spritesheet","yaml","ron","actor","preview","canonical","canonical_transparent")]


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    return write_canonical(TARGET_NAME,ROWS,_draw_frame,Path(out_dir),frame_size=FRAME_SIZE)
