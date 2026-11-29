"""The Bug: a beetle loose on the Unfinished dimension (gate address
INSTALLING, `docs/planning/game/unfinished-dimension.md`).

A beetle the size of a cat whose shell is the texture the world shows when a
texture is missing: a checkerboard of a dull magenta and near-black, held
down to suit the dimension's paper and grey (Jon found the concept sheets
too colourful). Six legs, two feelers. Now and then a slice of it slips
sideways and slips back: it does not render quite right.

It scuttles; when it sees you it rears with its feelers up. Its windup
braces the legs, opens the jaws and sends a missing-texture error across
the shell toward the head. The bite releases in a short, torn-frame rush;
the displaced strips settle back into place during recovery. A hit tears it
into slices that slide apart; at its death it breaks into squares that fall
and go out.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from PIL import Image

from . import _art_cast_kit as K
from ...authoring.skeleton import two_bone_ik_points

TARGET_NAME = "glitch_bug"
FRAME_SIZE = (96, 96)
# Match the existing glitch_bug_bite catalog action. The windup row is
# pinned over startup; the attack row is sampled at whole-move progress.
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 400, 120, 450
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVERY_MS
# 39 samples put the active window at indices 16..20. The row clock is
# 975 ms (25 ms/sample); the move's normalized clock is authoritative.
ROWS = [(name, 8, 50) if name == 'windup' else
        (name, 39, 25) if name == 'attack_side' else (name, count, ms)
        for name, count, ms in K.ENEMY_ROWS]
GROUND = 90.0

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Bug", "Multileg", "Small", "Light", "Walk", ["beetle", "bug", "glitch"],
    "A beetle loose on the Unfinished dimension, its shell the checkerboard of a missing texture. It scuttles, rears, "
    "braces as its checkerboard error propagates into the mandibles, and releases in a short torn-frame bite.",
)
ACTOR_METADATA["tags"] = ["enemy", "unfinished"]
# These markers describe presentation, not a new damaging volume or timing rule.
ACTOR_METADATA["animation_bindings"]["action.melee.primary"] = {
    "animation": "attack_side", "events": [
        {"t": WINDUP_MS/MOVE_MS, "event": "hitbox_active_start", "source": "glitch_bug.bite"},
        {"t": (WINDUP_MS+ACTIVE_MS)/MOVE_MS, "event": "hitbox_active_end", "source": "glitch_bug.bite"},
    ],
}

# Missing-texture colors, tempered for the Unfinished dimension. The gray
# cuticle, black checks and magenta checks share the same light direction.
INK = (23, 21, 29, 255)
CUTICLE = (87, 81, 93, 255)
CUTICLE_LIGHT = (145, 135, 148, 255)
CUTICLE_SHADE = (49, 45, 57, 255)
CHECK_A = (177, 87, 156, 255)
CHECK_B = (45, 40, 51, 255)
EYE = (226, 218, 223, 255)
ERROR = (218, 117, 185, 255)
ERROR_LIGHT = (245, 195, 226, 255)


def _smooth(v):
    v = max(0., min(1., v))
    return v*v*(3.-2.*v)


def _track(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a,x), (b,y) in zip(keys, keys[1:]):
        if t <= b:
            return x+(y-x)*_smooth((t-a)/(b-a))
    return keys[-1][1]


def _mix(a, b, t):
    t = max(0., min(1., t))
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))


@dataclass(frozen=True)
class _AttackPose:
    # All displacements are local visual pose offsets. The engine moves
    # the actor; these do not encode the 90-pixel rush a second time.
    x: float = 43.
    bob: float = 0.
    tilt: float = 0.
    load: float = 0.
    reach: float = 0.
    settle: float = 0.
    feelers: float = .25
    jaw: float = 0.
    aim: float = 0.
    charge: float = 0.
    wave: float = -1.
    tear: float = 0.
    trail: float = 0.
    snap: float = 0.


def _attack_pose(anim, i, n):
    """One authored timeline; the startup pin and attack prefix agree.

    Normalize against the same frame bins used by the runtime. Reserve the
    containing bin for the active boundary so the first damaging sample
    already shows a bite. No anticipation is hidden inside the active window.
    """
    if anim == 'windup':
        ms = WINDUP_MS * i / n
    else:
        ms = MOVE_MS * i / n
        # The first/last active bins straddle a boundary by a few ms.
        first = math.floor(WINDUP_MS*n/MOVE_MS)
        after = math.ceil((WINDUP_MS+ACTIVE_MS)*n/MOVE_MS)
        if first <= i < after:
            ms = WINDUP_MS + ACTIVE_MS*(i-first)/max(1,after-first)
        elif i >= after:
            ms = WINDUP_MS+ACTIVE_MS + RECOVERY_MS*(i-after)/max(1,n-1-after)
    if ms < WINDUP_MS:
        u = ms/WINDUP_MS
        load = _track(u, [(0.,0.),(.35,.60),(.78,1.),(1.,1.)])
        return _AttackPose(x=43.-2.8*load, bob=2.4*load, tilt=-17.*load,
                           load=load, feelers=.25+.63*load, jaw=.98*load,
                           aim=.8*load, charge=load, wave=-.25+1.35*u,
                           tear=.55*load)
    if ms < WINDUP_MS+ACTIVE_MS:
        u = (ms-WINDUP_MS)/ACTIVE_MS
        return _AttackPose(x=47.+1.5*_track(u,[(0.,0.),(.38,1.),(1.,.25)]),
                           bob=_track(u,[(0.,-2.4),(.40,-2.),(1.,1.8)]),
                           tilt=_track(u,[(0.,-5.),(.40,3.),(1.,6.)]),
                           reach=_track(u,[(0.,1.),(.60,1.),(1.,.78)]),
                           feelers=.07, jaw=_track(u,[(0.,1.),(.28,.95),(.62,0.),(1.,0.)]),
                           aim=1., charge=1.-.65*u, wave=1.15,
                           tear=1.-.35*u, trail=1.-.40*u,
                           snap=_track(u,[(0.,0.),(.25,.15),(.55,1.),(.90,.1),(1.,0.)]))
    u = (ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS
    ease = _smooth(min(1.,u/.84))
    settle = _track(u,[(0.,.70),(.18,1.),(.48,.48),(.90,0.),(1.,0.)])
    return _AttackPose(x=43.+4.*(1.-ease), bob=2.8*settle,
                       tilt=7.*settle, reach=.65*(1.-ease), settle=settle,
                       feelers=.25+.35*settle, jaw=.10*settle,
                       aim=.7*(1.-ease), charge=.23*(1.-ease), wave=1.15,
                       tear=.62*(1.-ease), trail=.24*(1.-ease))

Point = Tuple[float, float]


class _Body:
    """One transform for shell, head, and all anatomical attachments.

    This is a baked flipbook on purpose: the visible raster itself tears
    across part boundaries on a hit, and disintegrates into pixels at death.
    Retain the existing publication contract rather than baking an extra rig.
    """

    def __init__(self, frame: K.Frame, x: float, bob: float, tilt: float):
        self.frame = frame
        self.x, self.bob, self.tilt = x, bob, tilt

    def p(self, *points: Point) -> List[Point]:
        pts = [(self.x + x, GROUND + self.bob + y) for x, y in points]
        return K.turn(pts, self.x - 22., GROUND - 2., self.tilt)

    def poly(self, points, fill, body=True):
        self.frame.poly(self.p(*points), fill, body=body)

    def oval(self, x, y, rx, ry, fill, body=True):
        self.poly(K.ellipse_points(x, y, rx, ry, 40), fill, body)

    def limb(self, points, width, fill, body=True):
        self.frame.limb(self.p(*points), width, fill, body=body)

    def ink(self, points, width, fill):
        self.frame.ink(self.p(*points), width, fill)


def _shell(p: _Body, q: _AttackPose = _AttackPose()) -> None:
    """A domed elytron, with the missing-texture grid on its curved surface.

    The grid is a tessellation of one projected half-ellipsoid. Adjacent
    cells share the same parametric boundary; no square spills over the
    silhouette. The ribs and edge of the wing case remain readable at 1x.
    """
    cx, cy, rx, ry = -9., -19.2, 21.5, 12.2

    def point(u, v):
        return (cx + rx * math.sin(u) * math.cos(v), cy + ry * math.sin(v))

    # The opposite elytron peeks above the near one, as a raised curved
    # strip. Use the same pattern geometry rather than a separate decal.
    p.oval(cx+.8, cy-2.0, rx-.5, ry, CHECK_B)
    cols, rows, sub = 8, 5, 5
    near_cells = []
    for row in range(rows):
        v0, v1 = (math.pi * (k / rows - .5) for k in (row, row + 1))
        for col in range(cols):
            u0, u1 = (math.pi * (k / cols - .5) for k in (col, col + 1))
            # Curved vertical edges and matching horizontal edges.
            us = [u0 + (u1-u0)*j/sub for j in range(sub+1)]
            vs = [v0 + (v1-v0)*j/sub for j in range(sub+1)]
            cell = ([point(u, v0) for u in us]
                    + [point(u1, v) for v in vs[1:]]
                    + [point(u, v1) for u in reversed(us[:-1])]
                    + [point(u0, v) for v in reversed(vs[1:-1])])
            u, v = (u0+u1)/2, (v0+v1)/2
            # A broad top-left light and an occluded lower/rear rim.
            light = .88 - .25*math.sin(v) - .11*math.sin(u)
            base = CHECK_A if (col + row) % 2 == 0 else CHECK_B
            # The charge follows the surface's own cell coordinates, not
            # a floating glow. Previously traversed cells retain a dim
            # error state; the bright leading band travels toward the head.
            longitude = (u+math.pi*.5)/math.pi
            band = max(0., 1.-abs(longitude-q.wave)/.34)
            passed = _smooth((q.wave-longitude)/.28)
            energy = q.charge * max(.44*passed, band)
            lit = _mix(K.shade(base,light), ERROR_LIGHT if (col+row)%2==0 else ERROR,
                       energy*(1.0 if (col+row)%2==0 else .72))
            near_cells.append((cell, lit))
            # First paint the far case (slightly smaller/darker). The near
            # case covers its lower portion in the next pass.
            p.poly([(cx+.8+(x-cx)*(rx-.5)/rx, y-2.) for x,y in cell],
                   _mix(K.shade(base,light*.74), K.shade(ERROR_LIGHT if (col+row)%2==0 else ERROR,.74),
                        energy*(1.0 if (col+row)%2==0 else .72)), body=False)
    p.oval(cx, cy, rx, ry, CHECK_B)
    for cell, color in near_cells:
        p.poly(cell, color, body=False)
    # Elytra meet at the dorsal ridge, not at a vertical stripe across the
    # abdomen. A lower turned rim gives the wing case real thickness.
    # The top half of the near case defines the actual overlap seam.
    upper = [(cx+rx*math.cos(a),cy+ry*math.sin(a))
             for a in [math.pi+math.pi*j/30 for j in range(31)]]
    p.ink(upper, .65, INK)
    rim = [(cx+rx*math.cos(a), cy+ry*math.sin(a))
           for a in [math.pi*j/30 for j in range(31)]]
    p.ink(rim, 1.15, INK)
    p.ink([(-27., -22.8), (-23.5, -26.2), (-18., -28.5), (-12.5, -29.4)],
          .8, (193, 133, 180, 255))


def _tapered_segment(f: K.Frame, a: Point, b: Point, r0: float, r1: float,
                     color, light, near: bool) -> None:
    """An insect's tapered chitin segment with a narrow lit ridge."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    d = math.hypot(dx, dy) or 1.
    nx, ny = -dy/d, dx/d
    poly = [(a[0]+nx*r0, a[1]+ny*r0), (b[0]+nx*r1, b[1]+ny*r1),
            (b[0]-nx*r1, b[1]-ny*r1), (a[0]-nx*r0, a[1]-ny*r0)]
    f.poly(poly, INK)
    # Recess the fill slightly to keep each joint readable at overlaps.
    inset = .45 if near else .36
    f.poly([(a[0]+nx*(r0-inset), a[1]+ny*(r0-inset)),
            (b[0]+nx*(r1-inset), b[1]+ny*(r1-inset)),
            (b[0]-nx*(r1-inset), b[1]-ny*(r1-inset)),
            (a[0]-nx*(r0-inset), a[1]-ny*(r0-inset))], color, body=False)
    if near:
        f.ink([(a[0]-nx*.55*r0, a[1]-ny*.55*r0),
               (b[0]-nx*.48*r1, b[1]-ny*.48*r1)], .55, light)


def _legs(p: _Body, phase: float, stride: float, rear: float, near: bool,
          q: _AttackPose = _AttackPose()) -> None:
    """Six thoracic legs in alternating tripods, rooted on the body.

    Stance goes rearward and the return swing goes forward above ground.
    Use the existing two-link IK so the segments don't stretch as the
    beetle crouches or rears. Rear tarsi stay down during the notice pose.
    """
    f = p.frame
    for j, (root_x, foot_x, upper, lower, bend) in enumerate((
            (1.0, -25., 15., 18., -1.),
            (7.0, -3., 8., 11., -1.),
            (12.0, 26., 12., 15., 1.))):
        a = p.p((root_x, -11. if near else -14.))[0]
        ph = phase + (0.5 if (j + int(near)) % 2 else 0.)
        travel = math.cos(math.tau*ph)*stride
        lift = max(0., -math.sin(math.tau*ph))*stride*.82
        # Keep stance targets on the world ground, not on the tilted torso.
        # Front legs curl up when the body rears.
        foot_y = GROUND - (1.7 if near else 4.8) - lift
        if j:
            foot_y -= rear*(6. if j == 1 else 13.)
        # Braced stance: keep the rear contact planted as the body loads,
        # spread the front tarsus. During the strike tuck the two rearward
        # pairs and extend the front pair to catch the floor on recovery.
        # All targets still go through the same two-bone IK.
        stance = (p.x-q.x+43.) if q.load else p.x
        brace = q.load * (0., -3., 2.)[j]
        sweep = q.reach * (-8., -5., 6.)[j]
        foot_y -= q.reach * (4., 5., 2.5)[j] * (1.-.70*q.settle)
        b = (stance + foot_x + travel + (0. if near else 5.) - rear*j*1.5 + brace+sweep, foot_y)
        knee, tip = two_bone_ik_points(a, b, upper, lower, bend=bend)
        color = CUTICLE if near else (54, 49, 62, 255)
        lit = CUTICLE_LIGHT if near else (81, 74, 88, 255)
        rad = 1. if near else .8
        # Coxa, femur, tibia, and a short hooked tarsus.
        f.ellipse(*a, 2.25*rad, 2.15*rad, INK)
        f.ellipse(*a, 1.55*rad, 1.45*rad, color, body=False)
        _tapered_segment(f, a, knee, 2.15*rad, 1.5*rad, color, lit, near)
        _tapered_segment(f, knee, tip, 1.55*rad, .86*rad, color, lit, near)
        f.ellipse(*knee, 1.8*rad, 1.8*rad, INK)
        f.ellipse(*knee, 1.05*rad, 1.05*rad, lit, body=False)
        foot = [(tip[0], tip[1]), (tip[0]+2.6, min(GROUND,tip[1]+.65))]
        f.limb(foot, 1.65*rad, INK)
        if near:
            f.ink([(tip[0]+.4,tip[1]-.25),(tip[0]+2.,tip[1]+.1)], .55, lit)


def _head(p: _Body, feelers: float, jaw: float, t: float,
          q: _AttackPose = _AttackPose()) -> None:
    # Far antenna first; both roots are on the head, including in a rear.
    for far in (True, False):
        x, y = (20., -19.5) if far else (24., -19.)
        a = (x, y)
        elbow = (x + (1. if far else 5.) - 5.*feelers, y-6.-4.*feelers)
        tip = (elbow[0]+(5. if far else 6.)-3.*feelers,
               elbow[1]-3.2-4.*feelers + .8*math.sin(t+int(far)))
        # Both antennae lock on the target instead of bouncing during the
        # tell. They fold forward on the release, remaining rooted to the head.
        elbow = tuple(a+(b-a)*q.aim for a,b in zip(elbow,(x+3.5,y-6.0 if far else y-4.8)))
        tip = tuple(a+(b-a)*q.aim for a,b in zip(tip,(x+9.5,y-8.8 if far else y-6.7)))
        p.limb([a,elbow,tip], 1.35 if far else 1.7, CUTICLE_SHADE if far else CUTICLE)
        p.oval(*tip, 1.7, 1.15, _mix(INK, ERROR, q.charge*.75))
        if not far:
            p.ink([elbow,tip], .55, CUTICLE_LIGHT)

    # A short, angular head with cheek plates and pale dead-pixel eyes.
    p.poly([(15.,-21.),(22.,-22.),(28.,-18.5),(30.,-14.),
            (27.,-10.),(20.,-9.5),(15.,-13.)], INK)
    p.poly([(16.,-20.),(22.,-20.8),(26.8,-18.),(28.4,-14.2),
            (25.8,-10.9),(20.,-11.),(16.,-14.)], CUTICLE, body=False)
    p.poly([(17.,-19.),(22.,-20.),(26.,-18.2),(23.5,-17.3),(17.5,-17.6)],
           CUTICLE_LIGHT, body=False)
    p.poly([(21.,-17.8),(26.5,-17.),(27.3,-15.),(22.8,-14.2)], INK, body=False)
    p.poly([(22.,-17.1),(26.,-16.5),(25.3,-15.4),(22.8,-15.)],
           _mix(EYE,ERROR_LIGHT,q.charge), body=False)
    if q.charge > .35:
        p.ink([(23.5,-17.0),(26.1,-16.55)], .95, ERROR_LIGHT)
    p.ink([(21.,-11.5),(25.4,-12.),(27.1,-13.6)], .6, CUTICLE_SHADE)

    # Two chitin pincers curve inward. Opening is a rotation around each
    # mandible's real hinge, not a detached line extension.
    for sign, x, y, shade in ((-1.,27.,-15.9,CUTICLE_SHADE),(1.,27.,-12.4,CUTICLE)):
        shape = [(x-1.5,y-.8),(x+4.5,y+1.2*sign),(x+8.,y+.2*sign),
                 (x+6.7,y-2.2*sign),(x+3.6,y-.7*sign),(x-.6,y+1.4)]
        # The hinge is also the rotation point of the painted jaw.
        # The upper and lower tips open around their own fixed hinges.
        # Only the combat pose has the slightly exaggerated biting profile.
        extra = 1.8*max(q.load,q.reach)
        shape = [(px+extra*max(0.,(px-x)/8.),py) for px,py in shape]
        angle = sign*(3.+(34.+15.*max(q.load,q.reach))*jaw)
        p.poly(K.turn(shape,x,y,angle), INK)
        ridge = [(x+.4,y),(x+4.1,y-.55*sign),(x+6.5,y+.3*sign)]
        p.ink(K.turn(ridge,x,y,angle), 1.0, _mix(shade,ERROR_LIGHT,q.charge*.8))
    # A small square error at the actual point of closure, not an arc or
    # a projectile. Its size stays within the mandible reach.
    if q.snap > .1:
        r = 1.1+1.15*q.snap
        p.poly([(34.-r,-14.-r),(34.+r,-14.-r),(34.+r,-14.+r),(34.-r,-14.+r)],
               K.alpha(ERROR_LIGHT,.75*q.snap),body=False)


def _render_frame(anim: str, i: int, n: int):
    t = K.phase(i, n, anim in K.LOOPS)
    cyc = math.tau*t
    f = K.Frame(FRAME_SIZE)
    x, bob, tilt, stride, rear, feelers, jaw, gait = 43.,0.,0.,0.,0.,.25,0.,2.*t
    q = _AttackPose()
    if anim == 'idle':
        bob = .5*math.sin(cyc)
        feelers = .25 + .15*math.sin(cyc)
    elif anim == 'walk':
        stride = 4.5
        # Two full tripod cycles in one row.
        bob = -.7*abs(math.sin(2.*cyc))
        feelers = .32 + .12*math.sin(2.*cyc)
    elif anim == 'notice':
        rear = math.sin(math.pi*min(1., t*1.4))
        tilt, feelers, jaw = -22.*rear, .25+.75*rear, .45*rear
    elif anim in ('windup','attack_side'):
        q = _attack_pose(anim,i,n)
        x,bob,tilt,feelers,jaw = q.x,q.bob,q.tilt,q.feelers,q.jaw
        rear = .58*q.load
    elif anim == 'hit':
        recoil = math.sin(math.pi*t)
        x, tilt, rear, jaw = x-1.*recoil,-8.*recoil,.35*recoil,.5*recoil
    p = _Body(f,x,bob,tilt)
    _legs(p,gait,stride,rear,False,q)
    # Abdomen, thorax, then near limbs under the hard wing case.
    p.oval(-8.,-14.5,20.,7.,CUTICLE_SHADE)
    p.oval(7.,-13.5,11.,8.,CUTICLE_SHADE)
    _legs(p,gait,stride,rear,True,q)
    _shell(p,q)
    # Pronotum is a separate collar/shield joining elytron and head.
    p.poly([(8.,-26.),(16.,-25.),(21.,-20.),(21.,-13.),(16.,-9.),
            (9.,-10.),(6.,-15.),(6.5,-22.)],INK)
    p.poly([(9.,-24.6),(15.6,-23.8),(19.6,-19.5),(19.4,-13.5),
            (15.5,-10.6),(10.,-11.6),(7.4,-15.4),(8.,-21.)],CUTICLE,body=False)
    p.poly([(9.,-24.4),(15.,-23.7),(18.6,-20.1),(14.8,-19.7),(9.,-21.3)],
           CUTICLE_LIGHT,body=False)
    p.ink([(9.,-22.),(8.5,-17.),(10.7,-12.)], .8, CUTICLE_SHADE)
    # A broken check on the collar suggests the texture error continues.
    p.poly([(13.,-20.6),(16.4,-20.1),(16.2,-17.2),(12.8,-17.6)],
           _mix(K.shade(CHECK_A,.84),ERROR_LIGHT,q.charge*_smooth(q.wave-.3)),body=False)
    p.poly([(16.2,-17.2),(18.9,-16.8),(18.6,-14.),(15.8,-14.2)],_mix(CHECK_A,ERROR_LIGHT,q.charge*_smooth(q.wave-.5)),body=False)
    _head(p,feelers,jaw,cyc,q)
    image = f.finish(outline=INK,width=.75)
    if anim in ('windup','attack_side'):
        return _attack_glitch(image,q)
    return _glitch(image,anim,i,t)


def _attack_glitch(image: Image.Image, q: _AttackPose) -> Image.Image:
    """Readable glitch: displace broad shell slices, not the feet or jaws.

    The bite releases the same visual error as a rearward, blocky afterimage.
    The primary head stays at its posed location, and the trail is always
    behind the actor; no apparent second strike or extra forward reach.
    """
    if q.tear <= .02 and q.trail <= .02:
        return image
    w,h = image.size
    bbox = image.getchannel('A').getbbox()
    x0,y0,x1,y1 = bbox
    # Limit the tear to the upper shell. Keep head and leg tips registered.
    seam = max(x0+2, min(x1-2, round(q.x+12)))
    mid = round(y0+.36*(y1-y0))
    bands = [(mid-4,mid-1,-round(5.*q.tear)),
             (mid,mid+4,round(3.*q.tear)),
             (mid+5,mid+7,-round(3.*q.tear))]
    out = Image.new('RGBA',image.size)
    if q.trail > .04:
        # A few coarse, low-alpha echoes of actual body pixels. Use clipped
        # source masks rather than drawing speed lines of arbitrary length.
        for a,b,dx in [(mid-7,mid-3,-10),(mid-1,mid+2,-14),(mid+5,mid+9,-9)]:
            dx = max(2-x0, round(dx*q.trail))
            tile=image.crop((x0,a,seam,b))
            tint=Image.new('RGBA',tile.size,ERROR)
            tint.putalpha(tile.getchannel('A').point(lambda v:round(v*.43*q.trail)))
            out.alpha_composite(tint,(x0+dx,a))
    # Recompose non-overlapping bands. Preserve the head independently.
    pos=0
    for a,b,dx in bands:
        out.alpha_composite(image.crop((0,pos,w,a)),(0,pos))
        dx = max(2-x0,dx) if dx < 0 else dx
        out.alpha_composite(image.crop((0,a,seam,b)),(dx,a))
        out.alpha_composite(image.crop((seam,a,w,b)),(seam,a))
        pos=b
    out.alpha_composite(image.crop((0,pos,w,h)),(0,pos))
    return out


def _glitch(image: Image.Image, anim: str, i: int, t: float) -> Image.Image:
    """A few actual scanline offsets across the occupied image, not the canvas.

    Death deliberately pixelates and sheds the source fragments. No detached
    shadow and no clamping fragments into a pile at the bottom of the frame.
    """
    w,h = image.size
    bbox = image.getchannel('A').getbbox()
    if bbox is None:
        return image
    x0,y0,x1,y1 = bbox
    if anim == 'death':
        if t <= 0.: return image
        out = Image.new('RGBA',image.size)
        if t >= 1.: return out
        size = 4
        # Block size stays fixed in screen pixels. Blocks keep source colors,
        # but a stable hash assigns their horizontal drift and fall speed.
        for y in range(y0//size*size,y1,size):
            for x in range(x0//size*size,x1,size):
                tile = image.crop((x,y,x+size,y+size))
                if tile.getchannel('A').getbbox() is None: continue
                k = random.Random((x << 16) + y + 8191).random()
                if k < .75*t*t: continue
                tile = tile.resize((1,1),Image.Resampling.BOX).resize((size,size),Image.Resampling.NEAREST)
                tile.putalpha(tile.getchannel('A').point(lambda a: round(a*(1.-t*t))))
                dx = round((k-.5)*18.*t)
                dy = round((.25+.75*k)*h*.58*t*t)
                # A fragment that leaves the canvas vanishes as a whole
                # block instead of producing a visibly truncated square.
                if x+dx < 0 or x+dx+size > w or y+dy+size > h:
                    continue
                out.alpha_composite(tile,(x+dx,y+dy))
        return out
    if anim == 'hit':
        k = round(6.*math.sin(math.pi*t))
        if k == 0: return image
        mid = y0 + (y1-y0)//2
        bands = [(0,mid-4,0),(mid-4,mid,-k),(mid,mid+4,k),(mid+4,h,-k//2)]
    elif (anim == 'idle' and i == 2) or (anim == 'walk' and i == 5):
        mid = y0 + round(.44*(y1-y0))
        bands = [(0,mid,0),(mid,mid+3,4),(mid+3,mid+5,-2),(mid+5,h,0)]
    else:
        return image
    out = Image.new('RGBA',image.size)
    for a,b,dx in bands:
        out.alpha_composite(image.crop((0,a,w,b)),(dx,a))
    return out


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
