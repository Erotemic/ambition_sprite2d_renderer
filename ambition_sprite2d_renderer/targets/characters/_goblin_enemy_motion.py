"""Ground combat poses for the raid swordsman and hammer brute.

The enemy clips and fighter clips share the articulation fields. Each enemy attack samples the full action
clock (startup, active, recovery), so it needs no separate windup row.
"""
from __future__ import annotations

import math

from . import _goblin_moves as M

# Frames at 40 ms. These windows match the character catalog action sets.
# The move clock in the game selects floor(phase * frames).
SWORD = (9, 3, 9)
MAUL = (15, 3, 18)


def attack_frames(heavy):
    return MAUL if heavy else SWORD


def attack_pose(heavy):
    startup, active, recovery = attack_frames(heavy)
    n = startup + active + recovery
    def key(i, **p):
        return (i / (n - 1), p)
    if heavy:
        # Carry the hammer low, pull its mass up behind the shoulder, drive
        # it into the lane, and lift it again after the impact.
        home = M.S(by=6, tilt=17, nu=105, nl=24, wa=30, fu=112, fl=82, grip=1,
                   nleg=M.g(13), fleg=M.g(-12), squint=.2)
        return M.keyed([
            key(0, **home),
            key(4, by=11, tilt=25, bx=-4, spine=4, twist=-.5, hips=-.35, nheel=12, grip=1, nu=145, nl=189, wa=174,
                fu=95, fl=62, nleg=M.g(14), fleg=M.g(-13), head=9),
            key(10, by=2, tilt=-15, bx=-3, spine=-12, twist=-.85, hips=-.4, nheel=18, grip=1, nu=250, nl=232, wa=245,
                fu=-48, fl=-65, head=-9, hy=-1, mouth=.5),
            key(startup-2, by=0, tilt=-20, spine=-14, twist=-1, hips=-.45, nheel=14, grip=1, nu=274, nl=240, wa=262,
                fu=-42, fl=-70, head=-3, mouth=.5),
            key(startup-1, nu=337, nl=308, wa=312, tilt=4, spine=-2, twist=-.05, hips=.25, nheel=0, fheel=12, ease='in'),
            key(startup, bx=0, by=9, tilt=28, spine=12, twist=.8, hips=.6, fheel=25, head=12, nu=392, nl=344, wa=377,
                fu=65, fl=-10, fz=1, nleg=M.g(17), fleg=M.g(-13),
                mouth=.9, fx__trail=1, ease='in'),
            key(startup+active-1, bx=1, by=11, tilt=30, spine=14, twist=.75, hips=.7, fheel=30, head=19, nu=413,
                nl=370, wa=399, fu=78, fl=12, fx__trail=.7),
            key(startup+active, fx__trail=0, fz=0, mouth=.35),
            key(startup+active+6, bx=1, by=12, tilt=23, spine=7, twist=.4, hips=.35, fheel=12, grip=1, head=15, nu=408,
                nl=390, wa=395, fu=90, fl=38),
            key(n-5, bx=1, by=8, tilt=20, spine=2, twist=.15, hips=.1, fheel=0, grip=1, nu=445, nl=395, wa=392, head=6,
                nleg=M.g(14), fleg=M.g(-12)),
            key(n-1, **{**home,"nu":465,"nl":384,"wa":390}),
        ], home)
    home = M.S()
    return M.keyed([
        key(0, **home),
        key(3, by=7, bx=-3, tilt=-8, spine=-8, twist=-.75, hips=-.3, nheel=12, head=-5, nu=-80, nl=-118, wa=-125,
            fu=82, fl=24, nleg=M.g(13), fleg=M.g(-12), mouth=.2),
        key(startup-2, by=4, bx=-4, tilt=-14, spine=-12, twist=-1, hips=-.5, nheel=18, head=-5, nu=-113, nl=-142,
            wa=-151, fu=62, fl=22, mouth=.45, squint=.35),
        key(startup-1, nu=-51, nl=-65, wa=-65, tilt=0, spine=-2, twist=-.1, hips=.2, nheel=0, fheel=12, ease='in'),
        key(startup, bx=-2, by=6, tilt=23, spine=11, twist=.95, hips=.65, fheel=27, head=8, nu=8, nl=-4, wa=6,
            fu=152, fl=98, nleg=M.g(18), fleg=M.g(-12), mouth=.9,
            fx__trail=1, ease='in'),
        key(startup+active-1, bx=-1, by=8, tilt=27, spine=13, twist=.8, hips=.75, fheel=30, head=12, nu=30,
            nl=20, wa=33, fx__trail=.65),
        key(startup+active, fx__trail=0, mouth=.35),
        key(n-5, bx=-2, by=6, tilt=0, spine=2, twist=.2, hips=.2, fheel=8, head=-6, nu=48, nl=5, wa=-20,
            nleg=M.g(14), fleg=M.g(-12), fu=90, fl=44, squint=.2),
        key(n-1, **home),
    ], home)


def gait(t, heavy, running):
    """Feet use planted targets and the existing leg IK."""
    w = math.tau * t
    if heavy:
        stride = 12 if running else 9
        p = M.S(by=6+2*(1-math.cos(2*w)), tilt=18+5*math.sin(w),
                hx=1.2, head=8-3*math.cos(2*w),
                grip=1, nu=104+8*math.sin(w), nl=23+8*math.sin(w),
                wa=26+7*math.sin(w), fu=100-14*math.sin(w),
                fl=64-13*math.sin(w), squint=.24)
        p['nleg'] = M.step(t, 4, stride, 5 if running else 3.5)
        p['fleg'] = M.step(t+.5, -1, stride, 5 if running else 3.5)
    else:
        stride = 16 if running else 11
        p = M.S(by=5+1.5*(1-math.cos(2*w)), tilt=(30 if running else 13)+4*math.sin(w),
                hx=3 if running else 1, head=9-4*math.cos(2*w),
                nu=(135 if running else 35)+15*math.sin(w),
                nl=(152 if running else 8)+12*math.sin(w),
                wa=(166 if running else -28)+12*math.sin(w),
                fu=95-46*math.sin(w), fl=40-42*math.sin(w),
                squint=.25, mouth=.25 if running else 0)
        p['nleg'] = M.step(t, 4, stride, 9 if running else 5)
        p['fleg'] = M.step(t+.5, -1, stride, 9 if running else 5)
    return p


def idle(t, heavy):
    if not heavy:
        return M.idle(t)
    w = math.tau*t
    return M.S(by=6+.6*math.sin(w), tilt=17+math.sin(w), grip=1, nu=105,
               nl=24+2*math.sin(w), wa=30+2*math.sin(w), fu=112,
               fl=82, head=3, nleg=M.g(13), fleg=M.g(-12), squint=.2)


def notice(t, heavy):
    # The engine pins this pose with a room clock. Keep its first and last
    # frames the same. A startle one-shot would start at an arbitrary frame.
    p = idle(t, heavy)
    p.update(by=2 if heavy else 1, tilt=-6, head=-10, mouth=.5,
             nu=55 if heavy else -10, nl=-25 if heavy else -60,
             wa=-30 if heavy else -65, squint=0.)
    return p
