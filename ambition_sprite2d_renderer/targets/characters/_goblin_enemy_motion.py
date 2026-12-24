"""Ground combat poses for the raid swordsman and hammer brute.

The enemy clips and fighter clips share the articulation fields. Each enemy attack samples the full action
clock (startup, active, recovery), so it needs no separate windup row.
"""
from __future__ import annotations

from . import _goblin_moves as M
from . import _goblin_reactions as R

# Frames at 40 ms. These windows match the character catalog action sets.
# The move clock in the game selects floor(phase * frames).
SWORD = (9, 3, 9)
MAUL = (15, 3, 18)
SPEAR = (10, 3, 10)
SECONDARY_CLOCKS = {
    "spear_butt": (32, 20, 11, 16),
    "shoulder_check": (45, 20, 13, 20),
    "club_sweep": (34, 40, 14, 18),
    "forearm_check": (22, 40, 8, 11),
    "gavel_rap": (24, 40, 10, 13),
}


def attack_frames(heavy, spear=False):
    return SPEAR if spear else MAUL if heavy else SWORD


def attack_pose(heavy, spear=False):
    startup, active, recovery = attack_frames(heavy, spear)
    n = startup + active + recovery
    def key(i, **p):
        return (i / (n - 1), p)
    ready=idle(0.,heavy,spear)
    if heavy:
        # Carry the hammer low, pull its mass up behind the shoulder, drive
        # it into the lane, and lift it again after the impact.
        home = M.S(by=6, tilt=17, nu=105, nl=24, wa=30, fu=112, fl=82, grip=1,
                   nleg=M.g(13), fleg=M.g(-12), squint=.2)
        # Keep the original intermediate poses and contact geometry.
        chamber = {**home, "by":11, "tilt":25, "bx":-4, "spine":4, "twist":-.5, "hips":-.35, "nheel":12, "grip":1, "nu":145, "nl":189, "wa":174,
                   "fu":95, "fl":62, "nleg":M.g(14), "fleg":M.g(-13), "head":9}
        return M.keyed([
            key(0, **ready),
            key(4, **chamber),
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
            key(n-1, **{**ready,"nu":ready["nu"]+360,"nl":ready["nl"]+360,"wa":ready["wa"]+360}),
        ], home)
    keys = M.thrust_keys if spear else M.sword_cut_keys
    poses = keys((startup-1)/(n-1),startup/(n-1),(startup+active-1)/(n-1),home=ready)
    if spear:
        for _, pose in poses:
            pose["grip"] = 1.0
    return M.keyed(poses)


def spear_butt_pose():
    """Turn the shaft over the hands. Drive its capped end forward."""
    frames, _, first, end = SECONDARY_CLOCKS["spear_butt"]
    ready = idle(0.0, False, True)
    raise_shaft = M.S(by=8, tilt=7, spine=-10, twist=-.55, hips=-.4, grip=1,
                      nu=114, nl=-12, wa=-54, fu=108, fl=55,
                      nleg=M.g(12), fleg=M.g(-14), head=-8, squint=.36)
    chamber = M.S(by=9, tilt=6, spine=-10, twist=-.66, hips=-.4, grip=1,
                  nu=129, nl=-20, wa=-149, fu=128, fl=33,
                  nleg=M.g(13), fleg=M.g(-13), head=-6, squint=.52)
    strike = M.S(by=7, tilt=25, spine=11, twist=.64, hips=.36, grip=1,
                 nu=58, nl=-8, wa=-177, fu=131, fl=40,
                 nleg=M.g(24), fleg=M.g(-14, 5), head=9, mouth=.58, ease="in")
    release = {**strike, "wa": -176, "head": 8, "mouth": .38}
    recover = M.S(by=7, tilt=13, spine=2, twist=.24, hips=.08, grip=1,
                  nu=68, nl=-6, wa=-141, fu=120, fl=50,
                  nleg=M.g(19), fleg=M.g(-12), head=4)
    return M.keyed([(i / (frames - 1), pose) for i, pose in (
        (0, ready), (6, raise_shaft), (first - 1, chamber), (first, strike),
        (end - 1, release), (21, recover), (frames - 1, ready),
    )])


def shoulder_check_pose():
    """Lower the shoulder and carry the maul behind it."""
    frames, _, first, end = SECONDARY_CLOCKS["shoulder_check"]
    ready = idle(0.0, True)
    load = M.S(by=12, tilt=18, spine=-3, twist=-.5, hips=-.28, grip=1,
               nu=117, nl=72, wa=157, fu=101, fl=85,
               nleg=M.g(19), fleg=M.g(-14), head=9, squint=.4)
    chamber = M.S(by=15, tilt=22, spine=2, twist=-.62, hips=-.38, grip=1,
                  nu=135, nl=55, wa=154, fu=106, fl=78,
                  nleg=M.g(20), fleg=M.g(-14), head=8, squint=.6)
    strike = M.S(by=10, tilt=41, spine=17, twist=.65, hips=.5, grip=1,
                 nu=124, nl=61, wa=150, fu=110, fl=75,
                 nleg=M.g(27), fleg=M.g(-14, 12), head=18, hx=-5,
                 mouth=.75, ease="in")
    release = {**strike, "nleg": M.g(3), "fleg": M.g(-14, 14),
               "head": 13, "mouth": .45}
    recover = M.S(by=14, tilt=24, spine=8, twist=.3, hips=.1, grip=1,
                  nu=108, nl=50, wa=116, fu=104, fl=81,
                  nleg=M.g(9), fleg=M.g(-11), head=8)
    return M.keyed([(i / (frames - 1), pose) for i, pose in (
        (0, ready), (8, load), (first - 1, chamber), (first, strike),
        (end - 1, release), (25, recover), (frames - 1, ready),
    )])


def club_sweep_pose():
    """Pull the club back at hip height. Move it low across the body."""
    frames, _, first, end = SECONDARY_CLOCKS["club_sweep"]
    ready = idle(0.0, True)
    gather = M.S(by=12, tilt=3, spine=-7, twist=-.55, hips=-.35,
                 nu=122, nl=102, wa=142, fu=57, fl=-58,
                 nleg=M.g(16), fleg=M.g(-15), head=-5, squint=.35)
    load = M.S(by=16, tilt=-4, spine=-10, twist=-.78, hips=-.45,
               nu=139, nl=105, wa=162, fu=45, fl=-77,
               nleg=M.g(17), fleg=M.g(-15), head=-6, squint=.55)
    strike = M.S(by=15, tilt=28, spine=16, twist=.65, hips=.54,
                 nu=46, nl=18, wa=13, fu=102, fl=84,
                 nleg=M.g(23), fleg=M.g(-16, 6), fheel=23,
                 head=11, mouth=.65, ease="in")
    finish = {**strike, "by": 16, "nu": 58, "nl": 24, "wa": 27,
              "tilt": 29, "head": 13, "mouth": .4}
    recover = M.S(by=13, tilt=15, spine=6, twist=.3, hips=.23,
                  nu=73, nl=40, wa=41, fu=115, fl=65,
                  nleg=M.g(21), fleg=M.g(-13), head=7)
    return M.keyed([(i / (frames - 1), pose) for i, pose in (
        (0, ready), (6, gather), (first - 1, load), (first, strike),
        (end - 1, finish), (23, recover), (frames - 1, ready),
    )])


def forearm_check_pose():
    """Keep the club back. Drive the bent free arm forward."""
    frames, _, first, end = SECONDARY_CLOCKS["forearm_check"]
    ready = idle(0.0, True)
    load = M.S(by=10, tilt=-4, spine=-7, twist=-.65, hips=-.34,
               nu=122, nl=85, wa=138, fu=129, fl=-63, fz=1,
               nleg=M.g(14), fleg=M.g(-15), head=-7, squint=.5)
    strike = M.S(bx=2, by=12, tilt=27, spine=14, twist=-.38, hips=.49,
                 nu=131, nl=90, wa=142, fu=12, fl=-23, fz=1,
                 nleg=M.g(21), fleg=M.g(-15), fheel=21,
                 hx=-5, head=10, mouth=.7, ease="in")
    finish = {**strike, "fu": 22, "fl": -16, "tilt": 22, "mouth": .4}
    recover = M.S(by=11, tilt=12, spine=5, twist=.3,
                  nu=115, nl=76, wa=126, fu=90, fl=-27, fz=1,
                  nleg=M.g(17), fleg=M.g(-14), head=5)
    return M.keyed([(i / (frames - 1), pose) for i, pose in (
        (0, ready), (first - 1, load), (first, strike),
        (end - 1, finish), (15, recover), (frames - 1, ready),
    )])


def gavel_rap_pose():
    """Show the free palm. Snap the gavel down with the feet planted."""
    frames, _, first, end = SECONDARY_CLOCKS["gavel_rap"]
    ready = idle(0.0, False)
    warn = M.S(by=4, tilt=3, spine=-5, twist=-.58, hips=-.16,
               nu=50, nl=-67, wa=-78, fu=22, fl=-36, fz=1,
               nleg=M.g(14), fleg=M.g(-10), head=-2, squint=.35)
    load = M.S(by=5, tilt=-8, spine=-9, twist=-.73, hips=-.24,
               nu=-28, nl=-93, wa=-100, fu=16, fl=-32, fz=1,
               nleg=M.g(14), fleg=M.g(-10), head=-4, squint=.55)
    strike = M.S(by=7, tilt=21, spine=9, twist=.18, hips=.25,
                 nu=28, nl=4, wa=10, fu=105, fl=48,
                 nleg=M.g(14), fleg=M.g(-10), head=9, mouth=.45,
                 ease="in")
    finish = {**strike, "nl": 10, "wa": 23, "head": 12, "mouth": .22}
    recover = M.S(by=6, tilt=15, spine=2, twist=.13, hips=.16,
                  nu=55, nl=38, wa=31, fu=109, fl=60,
                  nleg=M.g(14), fleg=M.g(-10), head=5)
    return M.keyed([(i / (frames - 1), pose) for i, pose in (
        (0, ready), (4, warn), (first - 1, load), (first, strike),
        (end - 1, finish), (17, recover), (frames - 1, ready),
    )])


def gait(t, heavy, kind, spear=False):
    pose = M.gait(t,kind,heavy=heavy,spear=spear)
    if spear:
        pose["grip"] = 1.0
    return pose


def transitions(heavy, spear):
    """Use the same movement curves with the enemy's resting grip."""
    home=idle(0.,heavy,spear)
    names=('dash_startup','run_stop','walk_stop','jump_squat','jump','double_jump','land','land_hard')
    def keys(name):
        track=M.locomotion_keys(name,heavy=heavy,spear=spear,home=home)
        # The support hand stays on the haft, as it does in the gaits.
        return [(key[0],{**key[1],'grip':1.0},*key[2:]) for key in track] if spear else track
    return {name:M.keyed(M._snap(name,keys(name))) for name in names}


def idle(t, heavy, spear=False):
    return R.ready(M,t,heavy=heavy,spear=spear)


def notice(t, heavy, spear=False):
    return R.notice(M,t,heavy=heavy,spear=spear)


def reactions(heavy, spear=False):
    return {name:R.clip(M,name,heavy=heavy,spear=spear) for name in R.REACTIONS}
