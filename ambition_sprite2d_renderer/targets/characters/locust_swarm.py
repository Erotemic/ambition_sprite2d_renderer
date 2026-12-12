"""Desert locusts with neighbor-steered flight and a loose, ragged formation."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import math
import random
from pathlib import Path
import sys

from . import _art_cast_kit as K
from . import _history_ancient_kit as H
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.rig import frame_phase, smooth_track, smoothstep, lerp
from ...authoring import rigdoc
from ...authoring.flock import FlockSettings, flock_loop, sample_loop
from ...core.slash_envelope import convex_hull

TARGET_NAME = 'locust_swarm'
FRAME_SIZE = (128, 128)
GROUND = 124.
STREAM_FRAMES = 12
STREAM_CONTACT = (4, 5, 6, 7)
ROWS = [('brain_windup' if name == 'windup' else name,
         count * (6 if name in ('idle', 'walk') else 2), duration // 2)
        for name, count, duration in K.ENEMY_ROWS]
LOOPS = (set(K.LOOPS) - {'windup'}) | {'brain_windup'}
TWEENS = ['idle', 'walk', 'brain_windup']
COUNT = 54
NEAR_COUNT = 10
FLOCK = FlockSettings()
ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, 'Locust Swarm', 'crescent', 'Amorphous', 'Standard', 'Light', 'Float',
    ['insect', 'swarm', 'famine'],
    'A cloud of desert locusts of the History dimension\'s Fertile Crescent that flies as one body. '
    'It bunches, swerves, and then throws itself forward in a long stream.',
)


class SwarmScene(PartScene):
    # Tiny insects need much less scratch space than a humanoid.
    local_size = (128, 112)
    center = (64, 56)


@dataclass(frozen=True)
class Insect:
    index: int
    near: bool
    size: float
    wobble: float
    wing_phase: float
    landing_x: float
    landing_y: float
    fall_delay: float


def make_insects():
    rng = random.Random('locust:swarm:flock')
    return tuple(Insect(i, i >= COUNT-NEAR_COUNT,
                        rng.choice((.73, .85, .95)) if i >= COUNT-NEAR_COUNT else rng.choice((.40, .49, .58, .65)),
                        rng.uniform(-1., 1.), rng.uniform(0., math.tau),
                        rng.uniform(15., 113.), rng.uniform(107., 113.),
                        rng.uniform(0., .30)) for i in range(COUNT))


BUGS = make_insects()


@dataclass(frozen=True)
class Formation:
    x: float = 64.
    y: float = 59.
    rx: float = 48.
    ry: float = 40.
    jet: float = 0.
    scatter: float = 0.
    fall: float = 0.
    fade: float = 1.


def formation(anim, t):
    w = math.tau * t
    if anim == 'idle':
        return Formation(y=59. + 2.2 * math.sin(w), rx=48.+1.3*math.sin(w), ry=40.-1.6*math.sin(w))
    elif anim == 'walk':
        return Formation(y=59.+1.7*math.sin(2*w), rx=48., ry=36.)
    elif anim == 'notice':
        k = smooth_track(t, [(0.,0.),(.4,1.),(1.,.7)])
        return Formation(rx=48.-8*k, ry=40.-5*k)
    elif anim == 'brain_windup':
        return Formation(x=52., y=59.+math.sin(w), rx=30.+1.5*math.sin(w), ry=33.+1.5*math.cos(w))
    elif anim == 'attack_side':
        j = smooth_track(t, [(0.,0.),(.43,1.),(.65,.86),(1.,0.)])
        recover = smoothstep((t-.62)/.38)
        return Formation(x=57.+4*j+7*recover, y=59., rx=36.+15*j+12*recover-3*j*recover,
                         ry=30.-9*j+10*recover, jet=j)
    elif anim == 'hit':
        k = math.sin(math.pi*t)
        return Formation(x=64.-3*k, rx=48.+2*k, ry=40.+4*k, scatter=k)
    elif anim == 'death':
        return Formation(rx=48.+2*math.sin(math.pi*t), ry=40.+4*math.sin(math.pi*t),
                         scatter=smoothstep(t/.5), fall=t,
                         fade=1.-smoothstep((t-.64)/.36))
    else:
        return Formation()


@dataclass(frozen=True)
class Flight:
    at: tuple[float, float]
    heading: float
    flap: float
    landed: bool


@lru_cache(maxsize=None)
def flight_track(anim):
    # A cached deterministic loop, rather than running a new simulation for
    # each frame or baking any additional image sequence.
    if anim == 'brain_windup':
        # A shorter, calmer loop for combat anticipation. Wingbeats stay
        # active, but the compressed cloud need not exchange its entire volume.
        return flock_loop(COUNT, .36, settings=replace(FLOCK, speed=24., wander=95., centering=1.1), seed=184)
    if anim == 'walk':
        return flock_loop(COUNT, 2.16, settings=FLOCK, seed=226)
    return flock_loop(COUNT, 2.52, settings=FLOCK, seed=184)


def flock_sample(anim, t, f):
    row = anim if anim in LOOPS else 'idle'
    # One-shot clips sample a moving portion of the flock instead of
    # squeezing a full 2.52-second trajectory into a 420-ms attack.
    phase = t if anim in LOOPS else .31 + t * dict((r, n*ms/2520.) for r,n,ms in ROWS)[anim]
    positions, tangent = sample_loop(flight_track(row), phase)
    return positions, tangent


def insect_pose(bug, anim, t, f, sample=None):
    positions, tangent = flock_sample(anim,t,f) if sample is None else sample
    px, py, _depth = positions[bug.index]
    vx, vy, _ = tangent[bug.index]
    u, v = px / FLOCK.radii[0], py / FLOCK.radii[1]
    x = f.x + f.rx*u
    y = f.y + f.ry*v
    # Project the actual flight tangent, then mix a forward airspeed for
    # the travelling/charging swarm. Vector blending avoids angle wrap.
    vx *= f.rx / FLOCK.radii[0]
    vy *= f.ry / FLOCK.radii[1]
    speed = math.hypot(vx, vy)
    if anim == 'walk' or f.jet:
        bias = .33 if anim == 'walk' else .80*f.jet
        vx = (1.-bias)*vx + bias*max(speed,.18)
        vy *= 1.-bias
    angle = math.degrees(math.atan2(vy, vx))
    if f.scatter:
        angle += 25.*f.scatter*bug.wobble
    fall = smoothstep((f.fall-bug.fall_delay)/(.82-bug.fall_delay))
    if fall:
        x = lerp(x, bug.landing_x, fall)
        y = lerp(y, bug.landing_y, fall**1.5)
        resting = 12.*bug.wobble + (180. if bug.index % 2 else 0.)
        angle += math.remainder(resting-angle,360.)*fall
    cycles = {'idle': 13, 'walk': 11, 'brain_windup': 2}.get(anim, 4)
    flap = .5+.5*math.sin(cycles*math.tau*t+bug.wing_phase)
    if fall:
        flap = lerp(flap, .08, fall)
    return Flight((x,y),angle,flap,fall >= .995)


def is_stream_front(f, flight):
    x, y = flight.at
    return x > f.x + f.rx*.16 and abs(y - f.y) < f.ry*.74


def stream_hitbox():
    row = 'attack_side'
    frames = [{} for _ in range(STREAM_FRAMES)]
    for i in STREAM_CONTACT:
        t = frame_phase(i, STREAM_FRAMES, False)
        f = formation(row, t)
        sample = flock_sample(row, t, f)
        points = []
        for bug in BUGS:
            flight = insect_pose(bug, row, t, f, sample)
            if is_stream_front(f, flight):
                x, y = flight.at
                points.extend((x + dx, y + dy) for dx, dy in ((-3, -2), (-3, 2), (5, -2), (5, 2)))
        frames[i] = {'poly': convex_hull(points)}
    return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame.get('poly', []))}


def insect(c, bug, pose, leading=False):
    """One dorsal-oblique locust; all geometry is part-local and shared.

    A locust has a short pronotum, tapered segmented abdomen, six legs
    (the hind femora are conspicuously enlarged), and two wing pairs. At
    swarm scale the four overlapping wings are rendered as one wing fan.
    """
    z = bug.size
    near = bug.near
    ink = '#4b3022' if near else '#513721'
    yellow = '#d9ad47' if near else '#c4a355'
    light = '#ffe79b' if leading else '#f7da77' if near else '#e0c381'
    shade = '#97702f' if near else '#78613e'
    membrane = (255,239,196,235) if near else (240,224,179,206)
    forewing = (190,149,68,235) if near else (148,127,81,208)
    vein = (122,91,49,182) if near else (113,94,63,150)
    name = f'locust_{bug.index:02d}'
    c.bind(name, pose.at, degrees=pose.heading)
    # Rotate and foreshorten the wing fan about its thoracic attachment.
    def P(pts): return [(x*z,y*z) for x,y in pts]
    def poly(pts,fill,edge=ink,w=.55): c.poly(P(pts),fill,edge,w*z)
    def line(pts,col,w=.55): c.line(P(pts),col,w*z)
    def oval(x,y,rx,ry,col,edge=ink,w=.5,angle=0.): c.oval((x*z,y*z),rx*z,ry*z,col,edge,w*z,angle)
    def paint_wings(flare=1., root=(0.,0.)):
        # Long narrow tegmina over the membranous hindwings. The far pair
        # is foreshortened; this is an oblique view rather than a butterfly.
        def wing_poly(pts, fill, edge, width):
            c.poly([(x*z+root[0],y*z*flare+root[1]) for x,y in pts],fill,edge,width*z)
        def wing_line(pts, fill, width):
            c.line([(x*z+root[0],y*z*flare+root[1]) for x,y in pts],fill,width*z)
        for sign,spread in ((-1,1.),(1,.63)):
            def W(pts):return [(x, y*sign*spread) for x,y in pts]
            wing_poly(W([(.6,0),(-1.4,2.4),(-5.5,5.9),(-10.5,6.3),(-11.4,4.5),(-7.5,1.3)]),membrane,vein,.36)
            for x,y in [(-5.5,5.6),(-9.,5.9),(-10.6,4.5)]:
                wing_line(W([(0.,0.),(x*.52,y*.42),(x,y)]),vein,.36)
            wing_poly(W([(.8,0),(-2.,1.6),(-7.5,3.6),(-11.2,2.9),(-9.,1.1),(-4.,.1)]),forewing,ink,.40)
            wing_line(W([(-.8,.4),(-5.8,1.9),(-9.5,2.65)]),light,.38)

    def paint_body():
        # All three leg pairs. The hind knee folds rearward; the tibia
        # extends back past the end of the abdomen during flight.
        for s in (-1,1):
            line([(2.1,s*.8),(3.5,s*2.6),(5.,s*3.3)],ink,.65)
            line([(.5,s*.9),(.9,s*3.0),(-1.2,s*4.0)],ink,.63)
            poly([(-1.,s*.5),(-2.,s*1.2),(-4.8,s*4.1),(-5.8,s*3.8),(-4.7,s*1.9)],shade,ink,.50)
            line([(-5.1,s*3.7),(-7.,s*2.8),(-9.3,s*4.4)],ink,.75)
            line([(-2.1,s*1.4),(-4.8,s*3.6)],light,.40)
        poly([(-1.,-2.05),(-4.2,-1.9),(-7.6,-1.1),(-9.,-.15),(-7.7,.95),(-4.6,1.8),(-1.,1.9)],yellow)
        for x in (-3.0,-4.7,-6.3):
            line([(x,-1.18),(x-.3,.05),(x-.2,1.07)],shade,.56)
        poly([(-2.5,-1.65),(-.6,-2.05),(1.9,-1.55),(2.2,1.45),(-.4,2.15),(-2.5,1.4)],light)
        line([(-1.8,-1.2),(-1.55,1.3)],shade,.55)
        oval(3.0,0.,2.0,1.85,yellow)
        oval(3.8,-.8,.72,.63,ink,None)
        oval(3.8,.8,.72,.63,ink,None)
        line([(4.2,-.8),(5.7,-1.65),(7.5,-2.6)],ink,.50)
        line([(4.2,.8),(5.9,1.6),(7.4,2.8)],ink,.50)

    if near:
        c.attach(name+'_wings', name, offset=(.5*z,-.30*z), degrees=-11.+22.*pose.flap)
        with c.part(name+'_wings', key=('wings',near,z), scale_y=.23+.77*pose.flap):
            paint_wings()
        with c.part(name, key=('insect_body',near,z,leading)):
            paint_body()
    else:
        # The background insects use a few reusable wingbeat rasters.
        # Keep the entire swarm under the normal 64-draw budget.
        step = round(pose.flap*4)
        with c.part(name,key=('distant_insect',z,step,leading)):
            paint_wings(.25+.75*step/4, (.5*z,-.3*z))
            paint_body()


def _render_frame(anim,i,n):
    t = frame_phase(i,n,anim in LOOPS)
    f = formation(anim,t)
    c = SwarmScene(sys.modules[__name__],subpixel=True)
    if f.fade > 0.:
        sample = flock_sample(anim,t,f)
        for bug in BUGS:
            flight = insect_pose(bug,anim,t,f,sample)
            leading = anim == 'attack_side' and i in STREAM_CONTACT and is_stream_front(f, flight)
            insect(c,bug,flight,leading)
    im = c.finish()
    return rigdoc.faded_canvas(im,f.fade) if f.fade < 1. else im


def render(out_dir: str | Path, **opts):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform = {}
    sheet = build_sheet(TARGET_NAME, ROWS, _render_frame, out_dir,
                        frame_size=FRAME_SIZE, auto_crop=False, actor_metadata=ACTOR_METADATA,
                        animation_key_map={name:name for name,_,_ in ROWS}, parts=True,
                        attack_hitboxes={'attack_side': stream_hitbox()},
                        frame_transform_out=transform, tween_rows=TWEENS)
    parts = publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,sheet,transform,out_dir,tween_rows=TWEENS,require_parts=True)
    return [sheet[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if sheet.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {'render':render,'actor_metadata':ACTOR_METADATA}}
