"""The strike effects of the Smash cast: one recipe, a style and a palette each.

A fighter that names an attack sheet (`attack_vfx` in its catalog row) has its
strikes drawn with that sheet's rows (`rendering/slash_visuals.rs`); one that
names none draws a flat stand-in wedge. Each public `*_strike_fx` module is
one fighter's sheet: it states a STYLE (what kind of blow it is) and a PALETTE
(whose blow it is), and this module draws it.

Every row is in SWING SPACE, as `gnu_ton_slash.py` and `robot_slash.py` are:
the game stretches the frame onto the hit volume and turns it along the
strike, so `x = 0` is the hand end of the volume, `x = REACH` its far end, and
`y` runs across it about `AXIS_Y`.

Jon's rule for a strike effect (2026-10-12): it TRAVELS and FOLLOWS THROUGH.
The whole blow is there on the first frame (it lands with its picture), then
it goes from the end it started at, thins, and sheds bits that fly back and
out; the last frame is clear. Nothing is drawn ahead of the tip, and no frame
is the same at both ends.

Rows (the names `SlashSource` reads):

- ``side``: the forward blow, bowed a little over the axis.
- ``up``: the blow over the head, a bigger bow that curls at its end.
- ``down``: the low blow, bowed under the axis.
- ``poke``: a straight thrust.
- ``rise`` / ``fall``: a blow that goes from low to high (or high to low)
  across the front; the game turns it, so a rise to the left is a fall.

Styles:

- ``arc``: a bright arc whose head travels from the hand to the tip over the
  first half of the row, the tail after it; it thins and goes out on the
  follow through (a sampled, advected surface).
- ``blade``: a crescent with a hard bright edge and fibres behind it.
- ``impact``: a fist or a kick: speed streaks along the blow and a brief compression flash and ballistic sparks
  where it lands.
- ``ink``: a pen stroke that lifts, with drops off its tip.
- ``shard``: a faceted crescent that breaks into triangles.
- ``energy``: a glowing ribbon that sheds motes (``mote`` names their shape:
  ``cell``, ``star``, ``dot`` or ``chalk``).

Each palette has a light core, a body colour and a darker edge, so a blow
reads in a dark room and a light one.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...authoring.rig import clamp, smoothstep_between as _smooth
from ...authoring.array_curves import smoothstep_between as array_smooth
from ...authoring.fx_motion import Effect, fade, particles, polar, sparks

RGB = Tuple[int, int, int]
Point = Tuple[float, float]

FRAME_SIZE = (192, 96)
REACH = float(FRAME_SIZE[0])
AXIS_Y = FRAME_SIZE[1] / 2.0
HALF = FRAME_SIZE[1] / 2.0
# Six frames of 24 ms: the blow is up for the live part of a quick move and its
# trail is gone a little after.
ROWS: List[Tuple[str, int, int]] = [
    ("side", 6, 24),
    ("up", 6, 24),
    ("down", 6, 24),
    ("poke", 6, 24),
    ("rise", 6, 24),
    ("fall", 6, 24),
]


@dataclass(frozen=True)
class Palette:
    """A light core, the body colour, and the darker edge that keeps it legible
    on a light room. `accent` is the colour of what flies off."""

    core: RGB
    body: RGB
    edge: RGB
    accent: RGB


@dataclass(frozen=True)
class Path_:
    """The line of a blow in swing space: from `start` to `end` (x as a part of
    the reach, y in half heights, down positive), bowed by `bow` half heights,
    with a curl of `hook` at its end. `belly` is its widest (half heights) and
    `peak` where along it that is."""

    start: Point
    end: Point
    bow: float
    belly: float
    peak: float
    hook: float = 0.0
    #: A band about the line (a thrust, a streak) rather than a crescent on
    #: one side of it.
    centred: bool = False


PATHS: Dict[str, Path_] = {
    "side": Path_((0.05, 0.3), (0.95, 0.05), bow=-0.78, belly=1.0, peak=0.58),
    "up": Path_((0.05, 0.4), (0.9, 0.0), bow=-0.86, belly=0.95, peak=0.5, hook=1.0),
    "down": Path_((0.05, -0.3), (0.95, -0.05), bow=0.78, belly=0.95, peak=0.62),
    "poke": Path_((0.06, 0.0), (0.97, 0.0), bow=0.0, belly=0.62, peak=0.8, centred=True),
    "rise": Path_((0.06, 0.78), (0.93, -0.66), bow=-0.36, belly=0.9, peak=0.6, hook=0.6),
    "fall": Path_((0.06, -0.78), (0.93, 0.66), bow=0.36, belly=0.9, peak=0.6, hook=0.6),
}


def swing_point(path: Path_, t: float) -> Point:
    """The line of the blow at `t` (0 at the hand, 1 at the tip), in pixels."""
    x0, y0 = path.start
    x1, y1 = path.end
    x = REACH * (x0 + (x1 - x0) * t)
    y = AXIS_Y + HALF * (y0 + (y1 - y0) * t) + HALF * path.bow * math.sin(math.pi * t) ** 0.85
    if path.hook > 0.0 and t > 0.62:
        # The follow through: the end of the blow comes round toward the hand,
        # on the side it was bowed to.
        k = _smooth(0.62, 1.0, t)
        x -= REACH * 0.14 * path.hook * k * k
        curl = -1.0 if (path.bow < 0.0 or (path.bow == 0.0 and y1 < y0)) else 1.0
        y += HALF * 0.42 * path.hook * k * k * curl
    return x, min(FRAME_SIZE[1] - 1.0, max(1.0, y))


def _width(path: Path_, t: float) -> float:
    """The full width of the blow at `t`: a point at each end, widest at `peak`."""
    k = clamp(t) ** (math.log(0.5) / math.log(path.peak))
    return path.belly * HALF * math.sin(math.pi * k) ** 1.1


def swing_normal(path: Path_, t: float) -> Point:
    """The unit normal of the line at `t`, toward the inside of its bow."""
    a = swing_point(path, max(0.0, t - 0.01))
    b = swing_point(path, min(1.0, t + 0.01))
    tx, ty = b[0] - a[0], b[1] - a[1]
    n = math.hypot(tx, ty) or 1.0
    nx, ny = -ty / n, tx / n
    # Toward the inside: away from the side the line is bowed to.
    inside = 1.0 if path.bow <= 0.0 else -1.0
    if ny * inside < 0.0:
        nx, ny = -nx, -ny
    return nx, ny


# --- Sampled motion and material ------------------------------------------------


@lru_cache(maxsize=6)
def _curve_coordinates(path: Path_, scale: int):
    """Invert the monotone swing curve by x, then measure signed normal distance.

    Coordinates are fixed throughout a clip. A cut is swept along this curve,
    not rotated or translated as a complete picture. Path_ remains the one
    description of the six swing directions.
    """
    y, x = np.mgrid[:FRAME_SIZE[1]*scale, :FRAME_SIZE[0]*scale].astype(np.float32)
    x = (x+.5)/scale
    y = (y+.5)/scale
    ts = np.linspace(0., 1., 161)
    points = np.array([swing_point(path, float(t)) for t in ts])
    along = np.interp(x, points[:,0], ts).astype(np.float32)
    py = np.interp(along, ts, points[:,1]).astype(np.float32)
    ny = np.interp(along, ts, [swing_normal(path,float(t))[1] for t in ts]).astype(np.float32)
    # Normal distance to first order about the curve. At this resolution it
    # keeps the edge sharp without a per-pixel nearest-segment search.
    across = (y-py)*ny
    valid = (x >= points[0,0]) & (x <= points[-1,0])
    width = np.interp(along,ts,[_width(path,float(t)) for t in ts]).astype(np.float32)
    return along,across,width,valid


def _mix_field(a: RGB, b: RGB, t):
    return np.asarray(a,dtype=np.float32) + (np.asarray(b,dtype=np.float32)-np.asarray(a,dtype=np.float32))*np.clip(t,0,1)[...,None]


def _surface(c: Effect, path: Path_, pal: Palette, p: float, style: str):
    u,d,w,valid = _curve_coordinates(path,c.scale)
    # The full stroke is present at contact, except the deliberately travelling
    # arc. Follow-through starts at the hand and leaves the tip last.
    head = min(1., .58+.50*_smooth(0.,.45,p)) if style == 'arc' else 1.
    tail = .86*_smooth(.05,.96,p)
    thin = 1.-.81*_smooth(.12,1.,p)
    opacity = fade(p,.35,1.)
    segment = np.clip((u-tail)/max(.001,head-tail),0,1)
    tips = np.maximum(0.,np.sin(np.pi*segment))**.48
    ends = array_smooth(tail,tail+.045,u)*(1-array_smooth(head-.045,head,u))*valid
    # Slight advected folds have a fixed spatial frequency; they do not jump
    # randomly between drawings. Blade edges are especially clean.
    fold = np.sin(27*u-9*p+1.8*np.sin(u*13+2*p))
    w = np.maximum(.18,w*thin*tips*(.65+.35*segment))
    if style == 'impact':
        w *= .54
    elif style == 'blade':
        w *= .64
    elif style == 'energy':
        w *= .76
    centered = path.centred or style == 'impact'
    q = np.abs(d)/(w*.53) if centered else d/w
    inside = array_smooth(-.045,.035,q)*(1-array_smooth(.87,1.03,q))
    if centered:
        inside = 1-array_smooth(.79,1.04,q)
    # A hot clean edge and translucent material behind it; ink instead has
    # dark mass, a thin wet specular reflection, and tapering dry brush fibres.
    if style == 'ink':
        bristle = .5+.25*np.sin(37*q+3*np.sin(u*18))+ .25*np.sin(61*q-5*u)
        coverage = inside*(.74+.26*bristle)
        value = .12+.30*(1-np.clip(q,0,1))+.43*np.exp(-((q-.14)/.065)**2)
        rgb = _mix_field(pal.edge,pal.body,value)
        rgb = np.where((q<.095)[...,None],_mix_field(pal.body,pal.core,.60*np.ones_like(q)),rgb)
    elif style == 'shard':
        facet = (np.floor(u*9+q*1.3).astype(np.int32)%3)/2
        value = .26+.40*facet+.21*np.clip(1-q,0,1)+.20*np.exp(-((q-.10)/.08)**2)
        rgb = _mix_field(pal.edge,pal.core,value)
        coverage = inside*(.8+.2*facet)
    else:
        hot = np.exp(-((q-(0.08 if not centered else 0.))/ (.21 if style=='impact' else .13))**2)
        body = .64*np.maximum(0,1-np.clip(q,0,1)) + .12*fold
        value = np.maximum(hot,body)
        rgb = _mix_field(pal.edge,pal.body,np.clip(value*1.9,0,1))
        rgb = rgb + (np.asarray(pal.core,dtype=np.float32)-rgb)*np.clip((value-.54)/.46,0,1)[...,None]
        coverage = inside*(.26+.74*np.maximum(hot,(1-np.clip(q,0,1))**1.5))
        if style == 'energy':
            # A narrow filament travelling through the broader plasma sheet.
            filament = np.exp(-((q-(.44+.12*fold))/.052)**2)
            rgb = rgb+(np.asarray(pal.core,dtype=np.float32)-rgb)*(.64*filament)[...,None]
            coverage = np.maximum(coverage,inside*.85*filament)
    # A crisp narrow dark rim is material, not a separate drop shadow.
    edge = np.exp(-((q-.985)/.055)**2)
    c.field(pal.edge,edge*ends*opacity*.56)
    c.field(rgb,coverage*ends*opacity)
    # Parallel air fibres follow the same curve and retract at different rates.
    # Ink fibres have a ragged alpha; hard blades have fewer, cleaner strands.
    offsets = {'impact':(.79,1.16,1.5),'blade':(1.12,1.38),'arc':(1.12,1.42),
               'ink':(.89,1.12,1.30),'shard':(1.12,),'energy':(1.06,1.29,1.52)}[style]
    for i,off in enumerate(offsets):
        lag = tail+.06+.045*i
        env = array_smooth(lag,lag+.13,u)*(1-array_smooth(head-.14,head-.03,u))*valid
        v = off*(.93+.07*np.sin(10*u+3*p+i))
        line = np.exp(-((q-v)/(.034+.013*(style=='energy')))**2)
        a = line*env*opacity*(.55-.1*i)
        if style=='ink':
            a *= .35+.65*np.sin(55*u+i*3-2*p)**2
        c.field(pal.accent if style=='ink' else pal.body,a)


def _shed(c: Effect, path: Path_, pal: Palette, p: float, style: str, mote: str):
    """A fixed population leaves the spent edge, with material-specific shapes."""
    if p <= .02 or p >= 1.:
        return
    for i,part in enumerate(particles(87+len(style),12 if style=='energy' else 8)):
        u = .24+.68*part.tone
        if style == "arc" and u > min(1.,.58+.50*_smooth(0.,.45,p)):
            continue
        age = max(0.,p-.055-.22*(1-u)-part.delay*.35)
        if age<=0.:
            continue
        x,y = swing_point(path,u)
        nx,ny = swing_normal(path,u)
        # The motes fall behind the cut, and move away from its inner surface.
        distance = (1-math.exp(-2.2*age))*20*part.speed
        at = (x-46*age*part.speed-nx*distance, y-ny*distance+15*age**2)
        a = fade(p,.43,1.)*min(1.,age*12)
        r = part.size*(2.8 if style in ('ink','shard') else 1.55)*(1-.55*age)
        if not (4<at[0]<REACH-4 and 4<at[1]<FRAME_SIZE[1]-4):
            continue
        if style=='ink':
            c.ribbon([(at[0]+r*3,at[1]-r),at],[.08,r],pal.edge,a,core=pal.body,core_ratio=.26)
            c.ellipse(at,r,r*.68,pal.edge,a)
        elif style=='shard' or mote=='cell':
            sides=3 if style=='shard' else 4
            ang=part.spin*age+i
            pts=[polar(at,ang+math.tau*j/sides,r*1.6) for j in range(sides)]
            c.poly(pts,pal.edge,a)
            c.poly([at,pts[0],pts[1]],pal.core,a)
            c.poly([at,pts[1],pts[2]],pal.body,a)
        elif mote=='chalk':
            # Dry chalk grains, not hot metal sparks.
            c.poly([(at[0]-r,at[1]-r*.55),(at[0]+r*1.5,at[1]-r*.27),
                    (at[0]+r,at[1]+r*.62),(at[0]-r*1.3,at[1]+r*.4)],pal.accent,a)
            c.ellipse((at[0]+r*2.1,at[1]-.7*r),r*.32,r*.32,pal.core,a*.65)
        elif mote=='star':
            c.glint(at,r*2.7,pal.body,a,angle=part.spin*age,aspect=.65)
        else:
            tail=(at[0]+r*(5+age*3),at[1]+ny*r*2)
            c.ribbon([tail,at],[.08,r],pal.accent,a,core=pal.core,core_ratio=.42)


def _impact_contact(c: Effect,path: Path_,pal: Palette,p: float):
    bx,by = swing_point(path,.78)
    # Compression is strongest immediately at contact, then breaks into a
    # sideways spray. No circular icon stays stuck to the end of the punch.
    origin=(min(REACH-31,max(31,bx)),min(70,max(26,by)))
    a=fade(p,.05,.58)
    c.glow(origin,27.,pal.body,.30*a,aspect=.68)
    for i,part in enumerate(particles(519,9,angle=math.pi,spread=math.tau)):
        ang=part.angle
        length=(13+15*part.speed)*(1+.35*p)
        root=polar(origin,ang,3+13*p)
        tip=polar(origin,ang,length+15*p)
        c.ribbon([root,polar(origin,ang+.07,length*.55),tip],
                 [2.5*a,4*a*part.size,.05],pal.body,a,core=pal.core,core_ratio=.42)
    if p<.65:
        c.glint(origin,17*(1-.64*p),pal.core,a,angle=.11,aspect=.66,arms=4)
    sparks(c,origin,p,seed=71,count=12,speed=62.,gravity=8.,colors=(pal.body,pal.accent,pal.core),
           alpha=fade(p,.42,1.),length=13.,size=1.5)


STYLES = frozenset(('arc','blade','impact','ink','shard','energy'))
StrikeDetail = Callable[[Effect, Path_, Palette, float], None]


def draw_frame(style: str, palette: Palette, mote: str, animation: str, frame_idx: int,
               frame_count: int, *, detail: StrikeDetail | None = None, surface: bool = True) -> Image.Image:
    """Draw one frame in swing space. The last frame is clear.

    An optional detail painter replaces the standard contact flash. It uses
    the same path and phase as the surface and debris. With no `surface` it is
    the whole blow: jaws and claws are not one sheet of air.
    """
    if style not in STYLES:
        raise ValueError(f'unknown strike style {style!r}')
    p = frame_idx / max(1, frame_count-1)
    c = Effect(FRAME_SIZE,scale=3)
    if p >= 1.:
        return c.finish()
    path = PATHS[animation]
    if surface:
        _surface(c,path,palette,p,style)
    if detail is not None:
        detail(c, path, palette, p)
    elif style=='impact':
        _impact_contact(c,path,palette,p)
    if surface:
        _shed(c,path,palette,p,style,mote)
    # Feather only the very edge of the logical canvas: a rotated hit volume
    # must not expose a hard rectangular cutoff on its sides.
    arr=np.array(c.image)
    y,x=np.mgrid[:arr.shape[0],:arr.shape[1]]/c.scale
    margin=np.minimum(np.minimum(x,REACH-x),np.minimum(y,FRAME_SIZE[1]-y))
    arr[...,3]=np.round(arr[...,3]*array_smooth(1.,4.,margin)).astype(np.uint8)
    c.image=Image.fromarray(arr)
    result=c.finish()
    return result


def _frame_meta(animation: str, frame_idx: int, frame_count: int) -> dict:
    return {
        "anchors": {
            "origin": {"x": 0.0, "y": AXIS_Y},
            "tip": {"x": REACH, "y": AXIS_Y},
        },
        "effect": {"kind": animation, "progress": round(frame_idx / max(1, frame_count - 1), 4)},
    }


def sheet_files(target: str) -> Tuple[str, ...]:
    return (
        f"{target}_spritesheet.png",
        f"{target}_spritesheet.yaml",
        f"{target}_spritesheet.ron",
        f"{target}_actor.ron",
    )


def actor_metadata(target: str, display_name: str) -> dict:
    return {
        "actor": {"character_id": f"fx_{target}", "display_name": display_name},
        "body": {
            "body_plan": "Effect",
            "body_kind": "Slash",
            "locomotion_hint": "Stationary",
            "traits": ["fx", "slash", "melee", "overlay"],
        },
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {
            "default": {"animation": "side", "events": []},
            "action.melee.side": {"animation": "side", "events": []},
            "action.melee.up": {"animation": "up", "events": []},
            "action.melee.down_air": {"animation": "down", "events": []},
        },
        "sockets": {
            "origin": {"source": f"{target}.geometry", "point": {"x": 0.0, "y": AXIS_Y}},
        },
        "tags": ["fx", "slash", "melee", "overlay"],
    }


def renderer(target: str, style: str, palette: Palette, display_name: str, mote: str = "dot",
             *, detail: StrikeDetail | None = None, surface: bool = True):
    """The `render(out_dir, **opts)` of one fighter's strike sheet."""
    if style not in STYLES:
        raise ValueError(f"unknown strike style {style!r}")
    metadata = actor_metadata(target, display_name)

    def render_frame(animation: str, i: int, n: int) -> Image.Image:
        return draw_frame(style, palette, mote, animation, i, n, detail=detail, surface=surface)

    def render(out_dir: str | Path, **opts) -> List[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=target,
            rows=ROWS,
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=opts.get("frame_size") or FRAME_SIZE,
            frame_meta_fn=_frame_meta,
            # The game samples this sheet as a grid of whole frames.
            auto_crop=False,
            actor_metadata=metadata,
        )
        return [
            outputs["canonical"],
            outputs["canonical_transparent"],
            outputs["spritesheet"],
            outputs["yaml"],
            outputs["ron"],
            outputs["actor"],
            outputs["preview"],
        ]

    # Preview tools use the same frame producer and row clocks as publication.
    render.render_frame = render_frame
    render.rows = tuple(ROWS)
    return render, metadata
