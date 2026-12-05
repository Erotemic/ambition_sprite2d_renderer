"""The effects of the giant gnu's blows through a portal (GNU-ton's fight).

A blow of the giant goes into a portal's line by its body and comes out of a
line by the player. These effects are the weight of it, drawn in the giant's
own ink and colours:

* ``gnu_blow_glint`` — a star of light where the limb will come out: the blow
  is cocked and goes NOW (it plays as the giant draws back the last of the way).
* ``gnu_blow_streak`` — the lines of speed of a limb that comes out of a line,
  drawn along +X (the way it comes); the game turns it to the line's normal.
* ``gnu_hammer_quake`` — a fist into the floor: the floor cracks, a ring of
  dust goes out flat along it each way, and stones jump.
* ``gnu_blow_impact`` — a blow that lands on a body: a burst, and its shards.

None of them is a portal: the game draws each portal (its portal
presentation). None has a shadow. Each frame is square: the game draws an
effect into a square (`draw_effect_clip`), turned by the pose it is given.

The sheet is OWNED by the giant (``owners``): it is decoded when the giant's
sheet is, as a fighter's effects are decoded with the fighter.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from ...authoring.fx_motion import Effect, Billow, fade, particles, polar, sparks, trajectory
from ...authoring.array_curves import smoothstep_between as array_smooth
from ..characters.gnu_ton_boss import _svg as svg
from ..characters.gnu_ton_boss import giant_art as art
from ._character_vfx_common import Canvas, make_spec, publish_canonical, publish_catalog, sheet_files

TARGET_NAME = "gnu_ton_blow_fx"
FX = {"cue_family": "gnu_ton", "residency": "OwnedByCharacter", "fade": "InItsFrames", "owners": ["npc_giant_gnu"]}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (256, 256)
#: Design units across a frame (the drawing is about the frame's middle).
VIEW = 512.0

ROWS = [
    ("gnu_blow_glint", 7, 40),
    ("gnu_blow_streak", 7, 33),
    ("gnu_hammer_quake", 10, 45),
    ("gnu_blow_impact", 8, 35),
    # Round 3: two blows that meet (Newton's third law), the scholar's power
    # on the giant's shoulders, the launch into space, and a puff of a push in
    # space.
    ("gnu_blow_clash", 9, 35),
    ("gnu_power_up", 12, 60),
    ("gnu_liftoff", 12, 50),
    ("gnu_thrust_puff", 7, 40),
    # The end of the fight: the golden apple falls on the beaten scholar's
    # head, and he wakes.
    ("gnu_apple_bonk", 14, 55),
]

INK = art.INK
CREAM = "#f4ecd8"
GOLD = art.C["gold"]
GOLD_LIGHT = art.C["gold_light"]
WHITE = "#fffaf0"
DUST = "#cbb994"
DUST_DARK = "#9c8a68"
STONE = "#6b5a48"
STONE_LIGHT = "#8d7a63"


def _star(cx, cy, points, outer, inner, turn=0.0):
    pts = []
    for k in range(points * 2):
        r = outer if k % 2 == 0 else inner
        a = math.radians(turn) + math.pi * k / points
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return svg.poly(pts)


# The encounter uses this local 256px canvas; the original surface positions
# (y=120 and y=160 in 512 design units) map to y=188 and y=208.
GOLD_PALETTE = ((84,43,31),(177,91,34),(245,174,53),(255,234,164),(255,253,240))
ROCK_PALETTE = ((57,43,38),(101,78,54),(150,120,81),(218,187,132))
DUST_PALETTE = ((77,59,48),(130,105,77),(191,160,118),(245,223,172))


def _stone(c, x, y, radius, spin, alpha, tone):
    points = [polar((x,y),spin+a,radius*(.82+.18*math.sin(a*3+tone)))
              for a in (0.,1.08,2.39,3.74,5.02)]
    c.poly(points,ROCK_PALETTE[0],alpha)
    center=(x-.12*radius,y-.22*radius)
    for i in range(len(points)):
        col=ROCK_PALETTE[1+int(2.99*(.5+.5*math.cos(spin+i*math.tau/5+2.1)))]
        c.poly([center,points[i],points[(i+1)%len(points)]],col,alpha)


def _giant_motion(anim: str, p: float) -> Image.Image:
    c=Effect(FRAME_SIZE,scale=2)
    if p>=1.:
        return c.finish()
    center=(128.,128.)
    q=1-(1-p)**2.4
    a=fade(p,.42,1.)
    cream=(255,245,210)
    gold=(246,181,58)
    if anim=='gnu_blow_glint':
        # A narrow line opens into a brief hot crossing, then converges again.
        intensity=math.sin(math.pi*p)**.65
        c.glow(center,54.,gold,.24*intensity,aspect=.64)
        c.glint(center,67*intensity,gold,intensity,angle=-.08,aspect=.55)
        for sign in (-1,1):
            c.arc(center,24+28*q,sign*1.1,sign*1.3,3.2*intensity,gold,intensity*.85,core=cream)
    elif anim=='gnu_blow_streak':
        # A pressure front travels out of the portal along +x. Wake fibres
        # retract from the start rather than the whole sheet translating.
        for i,part in enumerate(particles(36,8)):
            y=128+(i-3.5)*13
            reach=108*(.68+.30*part.speed)*q
            tail=reach*max(0,(p-.22)/.78)**.8
            length=max(.1,reach-tail)
            points=[(128+tail,y),(128+tail+.45*length,y+2*math.sin(i+p*3)),(128+reach,y)]
            c.ribbon(points,[.1,3.7*part.size*a,.08],gold,a,core=cream,core_ratio=.39)
        c.arc((128+90*q,128),16+9*q,-1.2,2.4,3.2*a,cream,a*.86)
    elif anim=='gnu_hammer_quake':
        ground=188.
        origin=(128.,ground-3)
        if p<.35:
            flash=fade(p,.04,.35)
            c.glow(origin,62,gold,.50*flash,aspect=.33)
            c.glint((128.,ground-12),47*flash,gold,flash,angle=0.,aspect=.54)
        # Two separate outward-moving rolls and a connected central plume.
        lobes=[]
        for sign in (-1,1):
            for j in range(5):
                reach=(14+74*q)*(1-.13*j)
                r=(17+13*q)*(1-.09*j)
                lobes.append(Billow((128+sign*reach,ground-6-r*.50-5*q*math.sin(j)),r*1.54,r*.69,.94-.07*j))
        for j in range(6):
            r=(22+16*q)*(1-.10*j)
            lobes.append(Billow((128+math.sin(j*2.1+p*2)*9,ground-16-(6+83*q)*j/5),r,r*.95,.94-.06*j))
        c.cloud(lobes,DUST_PALETTE,phase=3*p,detail=3.8,opacity=.88*a,ground=ground,threshold=.12,softness=.19)
        # A fissure branches from the contact and becomes visible along its
        # length. The geometry is stable; no new cracks appear at random.
        for sign in (-1,1):
            reach=92*min(1.,p*3+.20)
            points=[(128+sign*reach*i/7,ground+(0 if i==0 else 2.5*math.sin(i*2.9)+1.0*i)) for i in range(8)]
            c.line(points,(55,37,30),2.4,fade(p,.4,.86))
            c.line([(x,y-1.2) for x,y in points],(224,185,122),.8,fade(p,.4,.86)*.55)
        for i,part in enumerate(particles(113,14,angle=-math.pi/2,spread=math.pi*.93)):
            t=p-part.delay*.25
            if t<0: continue
            x,y=trajectory(origin,part,t,190.,gravity=118.,drag=.9)
            if 10<x<246 and 12<y<ground-3:
                _stone(c,x,y,3.8*part.size,part.spin*t+i,a,part.tone)
    elif anim in ('gnu_blow_impact','gnu_blow_clash'):
        clash=anim=='gnu_blow_clash'
        hot=fade(p,.08,.58)
        c.glow(center,56 if clash else 46,gold,.42*hot,aspect=.7 if clash else 1.)
        # One broad shock front, not nested static polygons. The opposing
        # clash ejects vertically; an ordinary impact ejects in all directions.
        c.pressure_wave(center,19+83*q,4.8*(1-.7*p),gold,a*.88*fade(p,.28,.82),aspect=.86 if clash else 1.,phase=2*p)
        if clash:
            for sign in (-1,1):
                for i in range(3):
                    dx=sign*(18+65*q+i*8)
                    dy=(i-1)*15
                    c.ribbon([(128+dx,128+dy),(128+dx*.55,128+dy*.5),(128+sign*4,128)],
                             [.08,7*hot,1.2*hot],gold,hot,core=cream,core_ratio=.48)
            c.glint(center,68*hot,gold,hot,angle=math.pi/2,aspect=.50)
            for angle in (-math.pi/2,math.pi/2):
                sparks(c,center,p,seed=51,count=9,speed=177.,angle=angle,spread=1.20,gravity=0.,
                       colors=(gold,cream,(255,138,48)),alpha=a,length=24.,size=2.8)
        else:
            for i,part in enumerate(particles(61,12)):
                ang=part.angle
                root=polar(center,ang,5+12*p)
                tip=polar(center,ang,(24+47*part.speed)*(1+.35*p))
                c.ribbon([root,polar(center,ang+.09,22),tip],[3*hot,6*hot*part.size,.06],gold,hot,core=cream,core_ratio=.48)
            c.glint(center,35*hot,cream,hot,angle=.2,aspect=.83)
            sparks(c,center,p,seed=61,count=20,speed=178.,gravity=16.,colors=(gold,cream,(248,117,41)),alpha=a,length=22.,size=2.4)
    elif anim=='gnu_power_up':
        # Rising elliptical streams wrap a body; no opaque fill over the actor.
        for i in range(4):
            f=(p*1.5+i/4)%1.
            y=226-194*f
            r=51*(1-.42*f)
            envelope=math.sin(math.pi*f)**.65*a
            c.arc((128,y),r,p*5+i*1.6,math.pi*1.58,4.8*envelope,gold,envelope,aspect=.28,core=cream,ripple=1.0)
        for i,part in enumerate(particles(98,24)):
            f=(p*2+i/24)%1.
            x=128+math.sin(part.angle+f*4)*47*(1-.45*f)
            y=224-192*f
            strength=math.sin(math.pi*f)**.6*a
            c.ribbon([(x,y+13),(x+1,y)],[.05,2.7*part.size],gold,strength,core=cream)
    elif anim=='gnu_liftoff':
        ground=208.
        origin=(128.,ground-5)
        c.pressure_wave(origin,18+91*q,4.5*(1-.72*p),gold,a,aspect=.26,phase=1.1*p)
        lobes=[Billow((128+math.sin(j*1.7+p*3)*14,ground-18-(27+127*q)*j/7),
                     (23+26*q)*(1-.075*j),22+14*q,.94-.045*j) for j in range(8)]
        c.cloud(lobes,DUST_PALETTE,phase=4*p,detail=4.2,opacity=.89*a,ground=ground,threshold=.12,softness=.19)
        if p<.44:
            hot=fade(p,.05,.44)
            fire=[Billow((128+5*math.sin(j*2.4),ground-10-j*(7+9*q)),18-j*2,14,.96) for j in range(5)]
            c.cloud(fire,GOLD_PALETTE,phase=p*5,detail=2.,opacity=hot,heat=.18,ground=ground)
        sparks(c,origin,p,seed=78,count=18,speed=154.,angle=-math.pi/2,spread=1.9,gravity=16.,colors=(gold,cream),alpha=a,length=19.,size=2.1)
    elif anim=='gnu_thrust_puff':
        # Expansion and advection away from the source, even in zero gravity.
        lobes=[Billow((128-(7+j*12)*(1+q),128+math.sin(j*2.4+p*4)*5),
                     (14+j*2.0)*(1+q*.65),(14+j*1.3)*(1+q*.6),.96-.085*j) for j in range(6)]
        c.cloud(lobes,((67,75,88),(117,138,152),(194,212,217),(249,255,245)),phase=3*p,detail=2.8,opacity=a,threshold=.12,softness=.20)
    else:
        raise ValueError(anim)
    # Leave room around the published quad; no visible clipped particles.
    pixels=np.array(c.image)
    y,x=np.mgrid[:pixels.shape[0],:pixels.shape[1]]/c.scale
    margin=np.minimum(np.minimum(x,256-x),np.minimum(y,256-y))
    pixels[...,3]=np.round(pixels[...,3]*array_smooth(1.,5.,margin)).astype(np.uint8)
    c.image=Image.fromarray(pixels)
    return c.finish()


APPLE = "#d6a21e"
APPLE_LIGHT = "#f6d763"
LEAF = "#5f9a3c"


def _golden_apple(x: float, y: float, r: float, turn: float) -> list[str]:
    out = [svg.ellipse(x, y, r, r * 0.92, APPLE, INK, 3.0),
           svg.ellipse(x - r * 0.36, y - r * 0.3, r * 0.3, r * 0.22, APPLE_LIGHT)]
    a = math.radians(turn - 90.0)
    sx, sy = x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.9
    ex, ey = x + math.cos(a) * r * 1.5, y + math.sin(a) * r * 1.5
    out.append(svg.path(f"M{sx:.1f},{sy:.1f} L{ex:.1f},{ey:.1f}", "none", INK, 4.0))
    b = math.radians(turn - 40.0)
    leaf = [(ex, ey), (ex + math.cos(b) * r * 0.9, ey + math.sin(b) * r * 0.9 - r * 0.15),
            (ex + math.cos(b) * r * 0.5, ey + math.sin(b) * r * 0.5 + r * 0.2)]
    out.append(svg.path(svg.poly(leaf), LEAF, INK, 2.2))
    return out


def apple_bonk(p: float) -> list[str]:
    """The golden apple falls on a head at the middle (y = 0): it falls from
    the top of the frame under gravity (it gets faster), hits, a star and
    small stars go round, and it bounces off up and to the side."""
    out = []
    hit = 0.42
    if p < hit:
        u = p / hit
        out += _golden_apple(0.0, -230.0 + 200.0 * u * u, 34.0, 20.0 * u)
    else:
        u = (p - hit) / (1.0 - hit)
        # It bounces: up and away, and falls again.
        x, y = 150.0 * u, -30.0 - 260.0 * u + 330.0 * u * u
        if y < 230.0:
            out += _golden_apple(x, y, 34.0, 20.0 + 300.0 * u)
        if u < 0.35:
            f = 1.0 - u / 0.35
            out.append(svg.path(_star(0.0, -40.0, 6, 110.0 * f + 20.0, 34.0 * f + 8.0, 15.0), WHITE, INK, 3.0))
        # The small stars round the head.
        for k in range(3):
            a = 2.0 * math.pi * (k / 3.0 + 1.6 * u)
            sx, sy = 70.0 * math.cos(a), -60.0 + 18.0 * math.sin(a)
            if u < 0.95:
                out.append(svg.path(_star(sx, sy, 5, 16.0, 6.0, 30.0 * k), GOLD_LIGHT, INK, 2.0))
    return out


def render_row(anim: str, p: float) -> Image.Image:
    if anim != "gnu_apple_bonk":
        return _giant_motion(anim, p)
    svg.configure(dx=0.0, dy=0.0, ink=INK, ow=art.OW, colors=art.C)
    svg.part("fx", "Effect", "fx", "fx", 10, apple_bonk(p))
    half = VIEW / 2.0
    return art._raster(art._document((-half, -half, VIEW, VIEW)), FRAME_SIZE)


def _drawer(anim: str):
    def draw(canvas: Canvas, p: float) -> None:
        canvas.image.alpha_composite(render_row(anim, p).resize(canvas.image.size, Image.LANCZOS))

    return draw


DRAWERS = {name: _drawer(name) for name, _, _ in ROWS}

SPECS = {
    "gnu_blow_glint": make_spec("telegraph", "A star of light where the giant's limb will come out of a portal: it goes now.",
                                placement="world", orientation="radial", size=180),
    "gnu_blow_streak": make_spec("motion_smear", "Lines of speed of the giant's limb as it comes out of a portal's line, along +X.",
                                 placement="world", orientation="directional", rotate_safe=True, size=240),
    "gnu_hammer_quake": make_spec("surface_impact", "The giant's fist into the floor: cracks, a flat ring of dust, stones.",
                                  placement="surface", orientation="gravity_relative", rotate_safe=False, size=320),
    "gnu_blow_impact": make_spec("hit_impact", "A blow of the giant that lands on a body: a burst and its shards.",
                                 placement="world", orientation="radial", size=260),
    "gnu_blow_clash": make_spec("hit_impact", "Two blows that meet, along +X: wedges driven at the middle, a ring, sparks square to them.",
                                placement="world", orientation="directional", rotate_safe=True, size=300),
    "gnu_power_up": make_spec("aura", "Rings of gold that go up round a body standing at the bottom, and rising sparks.",
                              placement="world", orientation="gravity_relative", rotate_safe=False, size=420),
    "gnu_liftoff": make_spec("surface_impact", "A launch from the floor: a flat ring of force and a column of fire and smoke.",
                             placement="surface", orientation="gravity_relative", rotate_safe=False, size=440),
    "gnu_thrust_puff": make_spec("motion_smear", "A push in space along +X: a puff of vapour left behind.",
                                 placement="world", orientation="directional", rotate_safe=True, size=160),
    "gnu_apple_bonk": make_spec("story_beat", "A golden apple falls on a head at the middle, a star, and it bounces off.",
                                placement="world", orientation="gravity_relative", rotate_safe=False, size=480),
}

ORIGINS = {name: (FRAME_SIZE[0] * 0.5, FRAME_SIZE[1] * 0.5) for name, _, _ in ROWS}


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(
        fx=FX,
        target_name=TARGET_NAME,
        display_name="Giant GNU blow VFX",
        character_context_id="npc_giant_gnu",
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        origins=ORIGINS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        supersample=1,
        whole_frames=True,
    )


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(
        target_name=TARGET_NAME,
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        supersample=1,
    )
