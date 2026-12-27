"""Vig: a loan shark, twenty-three, who owns a pawn shop.

He has the head, the hands and the tail of the shark family
(``_shark_anatomy``) and none of its suits: a quilted vest over a hooded top,
short trousers, bright shoes, a headset and a box of stock prices that he does
not put down. He is slim, and his teeth are new. No drop shadows.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.rig import add, frame_phase, lerp, rotate_point as rot, smooth_track as track, smoothstep as smooth
from ...core.measure import body_metrics_for_box
from . import _shark_anatomy as S
from .loan_shark import B, Draw as SharkDraw, FRAME_SIZE, GROUND, CX

TARGET_NAME = 'vig'
ROWS = [('idle', 32, 85), ('walk', 16, 70), ('talk', 20, 80), ('notice', 10, 70), ('hit', 8, 70), ('death', 18, 85), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'talk'}
INK = S.INK
HOOD, HOOD_D, HOOD_L = '#e2773e', '#ab4c30', '#f7a566'
VEST, VEST_D, VEST_L = '#2f6b6a', '#1f4a50', '#58a096'
SHORTS, SHORTS_D = '#4b4660', '#332f46'
SHOE, SOLE, LACE = '#f0ede4', '#e2553f', '#5b5a70'
BOX, BOX_D, SCREEN = '#8d92a4', '#4c5166', '#b9e07a'


@dataclass(frozen=True)
class Pose:
    hip: tuple
    lean: float = 2.
    neck: float = -2.
    jaw: float = 2.
    mood: float = .1
    blink: float = 0.
    phase: float = 0.
    stride: float = 0.
    tail: float = 0.
    collapse: float = 0.
    box: float = 1.
    wave: float = 0.
    tap: float = 0.


def pose(row, i, n):
    t = frame_phase(i, n, row in LOOPS)
    w = math.tau*t
    y = GROUND-62
    if row == 'idle':
        # He reads, he taps, and once he looks up to see who is there.
        up = track(t, [(0, 0), (.56, 0), (.64, 1), (.84, 1), (.92, 0), (1, 0)])
        return Pose((CX, y+1.3*math.sin(w)), neck=lerp(11, -4, up), tail=6*math.sin(w), phase=w, blink=1. if .50 < t < .56 or .73 < t < .77 else 0.,
                    tap=(1-up)*max(0., math.sin(w*6)), mood=.1+.25*up)
    if row == 'walk':
        return Pose((CX, y+2.4*abs(math.sin(w))), lean=7., neck=6., stride=1., phase=w, tail=10*math.sin(w+.8))
    if row == 'talk':
        return Pose((CX, y+1.2*math.sin(2*w)), neck=-3+3*math.sin(w), jaw=2+9*max(0., math.sin(w*4)), wave=.55+.45*math.sin(w*2), box=.35, phase=w, tail=6*math.sin(w))
    if row == 'notice':
        return Pose((CX, y-2*math.sin(math.pi*t)), lean=-4., neck=-9., mood=.0, wave=.7*smooth(t*2), box=.5, phase=0.)
    if row == 'hit':
        k = math.sin(math.pi*t)
        return Pose((CX, y+4*k), lean=2-18*k, neck=-2-9*k, jaw=2+14*k, blink=.7*k)
    k = 1. if row == 'death_idle' else smooth(t/.8)
    return Pose((CX, y+33*k), lean=lerp(2, -72, k), neck=lerp(-2, -10, k), jaw=lerp(2, 10, k), blink=k, tail=46*k, collapse=k, box=1-k)


def leg(d, q, far):
    phase = q.phase+(math.pi if far else 0)
    swing = q.stride*math.sin(phase)
    root = B(q, -7 if far else 7, -4)
    x = CX+(-9 if far else 9)+21*swing+(26-10)*q.collapse
    foot = x, GROUND-8-q.stride*9*max(0., math.cos(phase))
    knee = ((root[0]+x)*.5+5, lerp(root[1], foot[1], .55)) if not q.collapse > .5 else (CX+12, GROUND-24)
    skin, cloth = (S.SKIN_D, SHORTS_D) if far else (S.SKIN, SHORTS)
    d.tube([knee, add(foot, (0, -8))], skin, 10)
    d.line([add(foot, (-5, -14)), add(foot, (5, -14))], INK, 6.6); d.line([add(foot, (-5, -14)), add(foot, (5, -14))], '#efe9dc', 4.)
    d.tube([root, knee], cloth, 20)
    d.line([add(root, (3, 3)), add(knee, (3, 2))], '#6b6684', 1.4)
    fx, fy = foot
    d.shape([(fx-10, fy-8), (fx-7, fy-12), (fx+2, fy-11), (fx+6, fy-6), (fx+13, fy-6), (fx+22, fy-2), (fx+22, fy+3), (fx+12, fy+4), (fx-8, fy+4), (fx-12, fy+4), (fx-12, fy-2), (fx-12, fy-6), (fx-10, fy-8)], SHOE)
    d.poly([(fx-12, fy+2), (fx+22, fy+1), (fx+22, fy+6), (fx+18, fy+8), (fx-11, fy+8)], SOLE, INK, 1.6)
    d.line([(fx-4, fy-3), (fx+5, fy+1)], SOLE, 2.6)
    for k in range(3):
        d.line([(fx-1+k*3, fy-8+k), (fx+2+k*3, fy-5+k)], LACE, 1.)


def torso(d, q):
    P = lambda pts: [B(q, *v) for v in pts]
    d.shape(P([(-20, -51), (-41, -66), (-45, -88), (-38, -108), (-33, -102), (-25, -85), (-13, -73), (-8, -63), (-10, -54), (-20, -51)]), S.SKIN_D)
    # The hooded top, and the vest over it.
    d.shape(P([(-10, -74), (-24, -73), (-32, -62), (-31, -40), (-30, -20), (-29, -4), (-26, 6), (-14, 9), (0, 9), (14, 9), (25, 7), (28, -4), (29, -22),
               (31, -44), (31, -62), (24, -73), (12, -74), (0, -75), (-10, -74)]), HOOD)
    d.poly(P([(-9, -73), (-24, -71), (-31, -58), (-30, -36), (-29, 1), (-4, 3), (-3, -30)]), VEST, INK, 1.8)
    d.poly(P([(13, -73), (24, -71), (30, -58), (29, -36), (27, 1), (10, 3), (8, -30)]), VEST, INK, 1.8)
    for y in (-54, -38, -22, -7):
        d.curve([B(q, -30, y), B(q, -22, y+4), B(q, -12, y+4), B(q, -4, y+1)], VEST_D, 2.); d.curve([B(q, 9, y+1), B(q, 16, y+4), B(q, 22, y+3), B(q, 29, y)], VEST_D, 2.)
        d.curve([B(q, -27, y+7), B(q, -22, y+8), B(q, -16, y+8), B(q, -9, y+6)], VEST_L, 1.6)
    d.poly(P([(-14, -74), (16, -74), (20, -64), (4, -55), (-18, -64)]), HOOD_D, INK, 1.7)
    for x in (-3, 8):
        d.line([B(q, x, -60), B(q, x-.5, -42)], '#f6efe0', 1.8)
    d.poly(P([(-24, 3), (24, 3), (24, 9), (-24, 9)]), HOOD_D, INK, 1.3)


def arm(d, q, s, elbow, hand, far):
    c, l = (HOOD_D, HOOD) if far else (HOOD, HOOD_L)
    d.tube([s, elbow, hand], c, 15 if far else 17)
    d.line([add(s, (-3, 1)), add(elbow, (-3, 0))], l, 1.6)
    a = math.degrees(math.atan2(hand[1]-elbow[1], hand[0]-elbow[0]))
    K = lambda x, y: add(hand, rot((x, y), a))
    d.poly([K(-8, -8.5), K(-2, -8), K(-2, 8), K(-8, 8.5)], HOOD_D, INK, 1.3)
    S.draw_hand(d, hand, a, not far)


def quote_box(d, at, tilt, tap):
    """The prices of the exchange by radio, in a thick grey box with an aerial,
    keys and a small green screen. No one has a smartphone
    (``tech.no_smartphones`` in the story repository)."""
    P = lambda x, y: add(at, rot((x, y), tilt))
    d.line([P(7, -15), P(9.4, -27)], INK, 4.6); d.line([P(7, -15), P(9.4, -27)], BOX_D, 2.); d.oval(*P(9.6, -28), 2.6, 2.6, SOLE, INK, 1.2)
    d.poly([P(-9, -16), P(9, -16), P(11, -13), P(10, 14), P(8, 16), P(-8, 16), P(-10, 14), P(-11, -13)], BOX, INK, 1.8)
    d.poly([P(-7.5, -12.5), P(7.5, -12.5), P(7.5, -1), P(-7.5, -1)], SCREEN, INK, 1.3)
    # The line on it goes up.
    d.line([P(-5.6, -3), P(-2, -6), P(1, -4.6), P(5.4, -10-1.2*tap)], INK, 1.7)
    for row in range(3):
        for k in range(3):
            d.oval(*P(-5.4+5.4*k, 3.+4.4*row), 1.7, 1.5, SOLE if (row, k) == (2, 2) else BOX_D, None)


def render_frame(row, i, n):
    q = pose(row, i, n)
    d = SharkDraw()
    S.draw_tail(d, q)
    leg(d, q, True)
    far = B(q, 45+7*q.wave, -28-32*q.wave)
    arm(d, q, B(q, 22, -58), B(q, 34+6*q.wave, -34-6*q.wave), far, True)
    leg(d, q, False)
    torso(d, q)
    S.draw_head(d, q)
    # The headset: a band over the crest and a small boom at the jaw.
    c, a = B(q, 6, -84), q.lean+q.neck
    H = lambda x, y: add(c, rot((x, y), a))
    d.curve([H(-19, -10), H(-25, -27), H(-19, -42), H(-3, -42.5)], INK, 5.4); d.curve([H(-19, -10), H(-25, -27), H(-19, -42), H(-3, -42.5)], '#e9e4d8', 2.8)
    d.oval(*H(-18, -4), 7., 8., '#e9e4d8', INK, 1.7, a); d.oval(*H(-18, -4), 3.8, 4.6, SOLE, None, 1., a)
    d.curve([H(-14, 2), H(-6, 14), H(8, 20), H(20, 18)], INK, 2.6); d.oval(*H(21, 18), 3.2, 2.4, INK, None)
    near = B(q, lerp(-14, 24, q.box), lerp(-8, -28, q.box))
    arm(d, q, B(q, -20, -56), B(q, -24+6*q.box, -28), near, False)
    if q.collapse < .5:
        quote_box(d, add(near, rot((6, -9), q.lean+8)), q.lean+14, q.tap)
        S.draw_hand(d, near, q.lean-14, True)
    else:
        quote_box(d, (CX+58, GROUND-4), 84, 0.)
    return d.finish()


TRAITS = ['shark', 'business', 'young', 'peaceful']
ACTOR_METADATA = {
    'actor': {'character_id': 'npc_business_vig', 'display_name': 'Vig'},
    'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Standard', 'mass_class': 'Medium', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 22}}, 'tags': TRAITS,
    'authoring_description': 'A young loan shark in a quilted vest, a hooded top, short trousers and bright shoes, with a headset and a box that tells him the prices.',
    'gameplay_description': 'He owns the pawn shop in the Write-Off and employs Iomal. He does not fight.',
    'animation_bindings': {k: {'animation': r, 'events': []} for k, r in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('interaction.talk', 'talk'), ('combat.notice', 'notice'), ('combat.hurt', 'hit'), ('combat.death', 'death'))},
}


def render(out_dir, **opts):
    from ...authoring.sheet_build import build_sheet
    out = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=Path(out_dir), frame_size=FRAME_SIZE, auto_crop=False,
                      actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box((102, 28, 172, GROUND+2), w, h),
                      animation_key_map={r: r for r, _, _ in ROWS}, sits_on_ground=True)
    return [out[k] for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
