"""A Hostile Takeover: a briefcase with teeth, on two legs of a good suit.

It runs at whoever has something, opens, and closes on them. Its locks are its
eyes, a red tie is its tongue, and the contracts in it are already signed. On
defeat it falls open and its papers go everywhere. No drop shadows.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.common_draw import Canvas
from ...authoring.rig import add, frame_phase, lerp, rotate_point as rot, smooth_track as track, smoothstep as smooth
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'hostile_takeover'
FRAME_SIZE = (260, 210)
GROUND, CX = 194., 116.
WINDUP_S, ACTIVE_S, RECOVER_S = .56, .20, .64
TOTAL_S = WINDUP_S+ACTIVE_S+RECOVER_S
ROWS = [('idle', 20, 85), ('walk', 14, 65), ('run', 12, 52), ('notice', 10, 60), ('windup', 12, 50), ('attack_side', 35, 40), ('hit', 8, 65), ('death', 22, 75), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run'}
INK = '#261a24'
HIDE, HIDE_D, HIDE_L = '#7a3f34', '#522a2c', '#a8604a'
GOLD, GOLD_D, GOLD_L = '#e0ac48', '#9a6c2a', '#ffe08e'
GUM, TOOTH, TIE, TIE_D = '#5a1f33', '#fff3dc', '#d2384a', '#8e2238'
SUIT, SUIT_D, SUIT_L = '#3b4764', '#28304a', '#5b6b8c'
SHOE, PAPER, TYPE = '#2a2632', '#f6efdf', '#8a8290'


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    x: float = 0.
    up: float = 0.
    lean: float = 0.
    jaw: float = 4.
    crouch: float = 0.
    lid: float = .35
    blink: float = 0.
    tongue: float = 0.
    fall: float = 0.


def pose(row, i, n):
    t = frame_phase(i, n, row in LOOPS); w = math.tau*t
    if row == 'idle':
        # It breathes with its mouth, and it cannot keep it shut.
        return Pose(t, up=1.2*math.sin(w), jaw=7+4*math.sin(w), blink=1. if .62 < t < .70 else 0., tongue=.35+.3*math.sin(w), lean=1.5*math.sin(w))
    if row in ('walk', 'run'):
        k = 1. if row == 'run' else .65
        return Pose(t, move=k, up=(7 if k == 1 else 3.5)*abs(math.sin(w)), lean=13 if k == 1 else 5, jaw=(18 if k == 1 else 6)+(9 if k == 1 else 3)*math.sin(2*w), tongue=.8 if k == 1 else .3, lid=.5)
    if row == 'notice':
        k = math.sin(math.pi*min(1., t*1.15))
        return Pose(t, up=20*k, lean=-10*k, jaw=5+30*k, lid=0., tongue=.6*k)
    if row == 'windup':
        k = smooth(t*1.4)
        return Pose(t, crouch=13*k, lean=-17*k, jaw=6+44*k+2*math.sin(w*2), lid=.6, tongue=.2)
    if row == 'attack_side':
        s = i*.040
        return Pose(t, crouch=track(s, [(0, 6), (.30, 14), (WINDUP_S-.05, 15), (WINDUP_S+.04, 0), (.95, 8), (1.4, 0)]),
                    x=track(s, [(0, 0), (.45, -13), (WINDUP_S, -9), (WINDUP_S+.13, 44), (.90, 44), (1.4, 0)]),
                    up=track(s, [(0, 0), (WINDUP_S-.04, 0), (WINDUP_S+.06, 24), (WINDUP_S+.19, 3), (.84, 0), (1.4, 0)]),
                    lean=track(s, [(0, 0), (.40, -19), (WINDUP_S-.02, -20), (WINDUP_S+.08, 22), (.80, 18), (1.10, 5), (1.4, 0)]),
                    jaw=track(s, [(0, 7), (.40, 52), (WINDUP_S+.08, 58), (WINDUP_S+.16, 0), (.95, 0), (1.05, 12), (1.12, 2), (1.20, 12), (1.4, 7)]), lid=.6,
                    tongue=track(s, [(0, .3), (.4, .1), (WINDUP_S+.1, 1.), (.78, 0), (1.4, .3)]))
    if row == 'hit':
        k = math.sin(math.pi*t)
        return Pose(t, lean=-20*k, x=-9*k, jaw=5+24*k, blink=k, up=5*k)
    return Pose(1. if row == 'death_idle' else t, fall=1. if row == 'death_idle' else smooth(t/.55), jaw=0, blink=1.)


def sheet(d, at, deg, tick=False):
    P = lambda x, y: add(at, rot((x, y), deg))
    d.poly([P(-9, -12), P(9, -12), P(9, 12), P(-9, 12)], PAPER, INK, 1.3)
    for k, y in enumerate((-7, -3, 1, 5)):
        d.line([P(-6, y), P((6, 4, 6, 1)[k], y)], TYPE, 1.2)
    if tick:
        d.line([P(-1, 7), P(2, 9), P(7, 3)], TIE, 1.8)


def leg(d, q, hip, far):
    phase = math.tau*q.t+(math.pi if far else 0)
    x = CX+q.x*.75+(-13 if far else 13)+q.move*22*math.sin(phase)
    y = GROUND-7-max(q.move*11*max(0., math.cos(phase)), q.up*.85 if not q.move else 0)
    root, foot = add(hip, (-11 if far else 11, 0)), (x, y)
    knee = ((root[0]+x)/2+6+q.crouch*.45, (root[1]+y)/2-1)
    c, l = (SUIT_D, SUIT) if far else (SUIT, SUIT_L)
    ankle = add(foot, (0, -7))
    d.line([root, knee, ankle], INK, 16.6); d.line([root, knee, ankle], c, 13.4); d.line([add(root, (3, 0)), add(knee, (3, 0)), add(ankle, (3, 0))], l, 1.4)
    fx, fy = foot
    d.poly([(fx-9, fy-7), (fx+4, fy-7), (fx+11, fy-3), (fx+20, fy-1), (fx+20, fy+5), (fx-10, fy+5), (fx-10, fy-3)], SHOE, INK, 1.8); d.line([(fx+8, fy-2), (fx+16, fy)], '#6c667a', 1.6)


def case(d, q, at, deg):
    """The case. ``at`` is the middle of its floor; the hinge is at the back."""
    P = lambda x, y: add(at, rot((x, y), deg))
    hinge = (-46, -30)
    U = lambda x, y: P(*add(hinge, rot((x-hinge[0], y-hinge[1]), -q.jaw)))
    poly = lambda f, pts, c, e=INK, w=2.2: d.poly([f(*v) for v in pts], c, e, w)
    # The inside, and what is in it.
    d.poly([P(-44, -30), P(48, -32), U(50, -32), U(-44, -32)], GUM, INK, 1.6)
    if q.jaw > 9:
        for x, a, y in ((-20, -14, -36), (2, 6, -39), (20, -5, -36)):
            c = P(x, y+2)
            sheet(d, c, deg+a-q.jaw*.4, tick=x == 2)
        # The tie is its tongue.
        n = 8
        way = [P(6+(20+34*q.tongue)*k/n, -30+3*math.sin(math.tau*(q.t*2+k/n))*q.tongue+10*q.tongue*(k/n)**2) for k in range(n+1)]
        d.line(way, INK, 13); d.line(way, TIE, 9.4); d.line(way[:-1], TIE_D, 2.); d.poly([add(way[-1], v) for v in ((-6, -6), (5, -6), (9, 3), (-1, 9), (-9, 3))], TIE, INK, 1.4)
    # The lower half, with its corners, seams and teeth.
    poly(P, [(-48, -31), (50, -31), (52, -2), (46, 3), (-46, 3), (-50, -3)], HIDE); poly(P, [(-48, -12), (51, -12), (52, -2), (46, 3), (-46, 3), (-50, -3)], HIDE_D, None)
    d.line([P(-40, -5), P(42, -5)], HIDE_L, 1.4)
    for x in (-50, 42):
        poly(P, [(x, -7), (x+10, -7), (x+10, 4), (x+(4 if x < 0 else 0), 4), (x, 0)], GOLD, INK, 1.4)
    for x in range(-34, 46, 11):
        poly(P, [(x, -31), (x+10, -31), (x+5, -31-(9 if q.jaw > 3 else 4))], TOOTH, INK, 1.2)
    # The upper half: the lid, the handle, the locks that see.
    poly(U, [(-50, -58), (-44, -64), (46, -64), (52, -58), (51, -32), (-48, -32)], HIDE); poly(U, [(-46, -61), (46, -61), (49, -56), (-48, -56)], HIDE_L, None); poly(U, [(-48, -40), (51, -40), (51, -33), (-48, -33)], HIDE_D, None)
    for x in (-51, 43):
        poly(U, [(x+(3 if x < 0 else 0), -65), (x+(10 if x < 0 else 6), -65), (x+10, -54), (x, -54), (x, -60)], GOLD, INK, 1.4)
    h = [U(-16, -64), U(-14, -76), U(14, -76), U(16, -64)]
    d.line(h, INK, 8); d.line(h, HIDE_L, 4.6)
    for x in range(-30, 50, 11):
        poly(U, [(x, -33), (x+10, -33), (x+5, -33+(11 if q.jaw > 3 else 4))], TOOTH, INK, 1.2)
    for x, r in ((8, 9.4), (34, 8.2)):
        c = U(x, -48)
        d.oval(c, r+1.4, r+1.4, INK, None); d.oval(c, r, r, GOLD, None); d.oval(c, r*.74, r*.74, GOLD_L if q.blink < .5 else GOLD_D, INK, 1.)
        if q.blink < .5:
            d.oval(add(c, rot((1.8, .6), deg)), r*.30, r*.42, INK, None)
            for k in range(8):
                a = math.tau*k/8; d.line([add(c, (r*.78*math.cos(a), r*.78*math.sin(a))), add(c, (r*.96*math.cos(a), r*.96*math.sin(a)))], GOLD_D, 1.2)
            # The brow comes down to the middle.
            s = 1 if x < 20 else -1
            d.line([U(x-r-1, -57+s*-1+(4 if s < 0 else 0)*q.lid*1.4-(0 if s < 0 else 2)), U(x+r+1, -57+(5 if s > 0 else -2)*q.lid*1.6)], INK, 3.4)
        else:
            d.line([add(c, (-r*.6, 0)), add(c, (r*.6, 0))], INK, 2.)


def render_frame(row, i, n):
    q = pose(row, i, n)
    d = Canvas(FRAME_SIZE, 3, oval_samples=40)
    if q.fall:
        f, t = q.fall, q.t
        # It sits down, falls open on its back, and lets go of its papers.
        at = (CX+22*f, GROUND-46+42*f-14*math.sin(math.pi*f))
        leg(d, Pose(t, x=20*f, crouch=22*f), (CX+8*f, GROUND-34+22*f), True)
        case(d, Pose(t, jaw=104*f, blink=1.), at, 0.)
        leg(d, Pose(t, x=56*f, crouch=22*f), (CX+44*f, GROUND-30+22*f), False)
        for k in range(8):
            u = min(1., max(0., (t-.14-.03*k)/.62))
            if u > 0:
                x = CX+4+(-104+31*k)*u; y = lerp(GROUND-44, GROUND-3, u)-(78+11*(k % 3))*math.sin(math.pi*u)
                sheet(d, (x+7*math.sin(u*9+k)*(1-u), y), lerp(20*k, (82 if k % 2 else 97), u)+30*math.sin(u*8+k)*(1-u), tick=k == 3)
        return d.finish()
    hip = (CX+q.x*.85, GROUND-37+q.crouch-q.up)
    leg(d, q, hip, True); leg(d, q, hip, False)
    case(d, q, add(hip, (q.x*.15, 0)), q.lean)
    return d.finish()


TRAITS = ['business', 'object', 'biter']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Hostile Takeover'},
    'body': {'body_plan': 'Biped', 'body_kind': 'Standard', 'mass_class': 'Medium', 'locomotion_hint': 'Run', 'traits': TRAITS},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 4}}, 'tags': TRAITS,
    'authoring_description': 'A leather briefcase with teeth, brass locks for eyes and a red tie for a tongue, on two legs in suit trousers.',
    'gameplay_description': 'It runs at the player, opens, leaps and closes. On defeat it falls open and its contracts fly out.',
    'animation_bindings': {
        **{k: {'animation': r, 'events': []} for k, r in (('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'), ('combat.notice', 'notice'), ('combat.windup', 'windup'), ('combat.hurt', 'hit'), ('combat.death', 'death'))},
        'action.melee.primary': {'animation': 'attack_side', 'events': [{'t': WINDUP_S/TOTAL_S, 'event': 'hitbox_active_start', 'source': 'hostile_takeover.jaws'}, {'t': (WINDUP_S+ACTIVE_S)/TOTAL_S, 'event': 'hitbox_active_end', 'source': 'hostile_takeover.jaws'}]}},
}


def render(out_dir, **opts):
    from ...authoring.sheet_build import build_sheet
    out = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=Path(out_dir), frame_size=FRAME_SIZE, auto_crop=False,
                      actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box((72, 88, 164, GROUND), w, h),
                      animation_key_map={r: r for r, _, _ in ROWS}, sits_on_ground=True)
    return [out[k] for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
