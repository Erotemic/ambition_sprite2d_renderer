"""Bob's wrench moves, as key poses.

He is slow, heavy and planted. He loads with his whole body, the wrench goes round in one big arc, and it carries him on
after the hit. The near (right) hand is at the end of the grip and drives; the far (left) hand guides, further up the handle.
``MOVES`` maps a row to its (time, pose) keys and his face. ``HITS`` says when the move hits, as a part of the row: the same
times as in the game (``movesets/bob.ron``), so the tool is at its place while the hit is active.
"""
from __future__ import annotations

import math
from dataclasses import replace

from .rig import Pose

BACK, FRONT = (-104, 0, 0), (76, 0, 0)         # where his feet stand on guard


def heavy(fist, angle, two=96, hips=(0, 40), back=BACK, front=FRONT, lean=4, head=0, shrug=0, elbow=1, scarf=0, **more):
    """Both hands on the wrench, or one if ``two`` is None. The fist is from his hips."""
    return Pose(drive=fist, angle=angle, two=two, root=hips, stance=(back, front), lean=lean, head=head, shrug=shrug, elbow=elbow, scarf=scarf,
                **{**dict(tool='wrench', hands=('grasp', 'grasp' if two else 'fist')), **more})


def air(fist, angle, two=96, near=(62, 118, 20), far=(100, 146, 34), hips=(0, -40), **more):
    """Off the floor: the legs are angles."""
    return replace(heavy(fist, angle, two, hips=hips, **more), stance=None, grounded=False, legs=(near, far))


def side(pose):
    """He has turned side-on, so his back shoulder goes in behind the tool."""
    return pose, 'side'


G = heavy((-14, -66), -50, 100, hips=(-4, 42))
HANG = air((-14, -66), -46, 100)
OVER = heavy((-112, -262), -152, 80, hips=(-34, 44), front=(84, 0, 0), lean=-9, head=6, shrug=34, elbow=-1)                # over his back shoulder
COIL = replace(OVER, drive=(-122, -252), angle=-164, root=(-42, 52), lean=-12)
SCOOP = heavy((-6, 14), 52, 90, hips=(-24, 112), front=(96, 0, 0), lean=20, head=-10)                                      # low, before a lift
LIFTED = heavy((-92, -322), -108, 80, hips=(-10, 22), lean=-7, head=4, shrug=46, elbow=-1)                                  # straight up, over his back shoulder
WIND = heavy((-128, -150), -172, 80, hips=(-34, 52), lean=-8, head=4, elbow=-.4)                                           # behind him
BLOCK = heavy((58, -40), -86, 124, hips=(-12, 56), lean=2, head=4)
PLATE = dict(tool='bulkhead', two=None, hands=('grasp', 'fist'))
GUN = dict(tool="rivet_gun", two=None, hands=('grasp', 'fist'), guide=(96, -40))
CARRY = heavy((26, -80), 0, hips=(-4, 42), guide=(120, -60), **PLATE)


def stepping(u):
    """Guard, on the move: the feet go one after the other and never cross."""
    a = u * 2 * math.pi; up = lambda s: max(0, s) * 16; k, s = math.cos(a), math.sin(a)
    return replace(G, root=(-4 + 4 * s, 44 - 6 * abs(s)), stance=((BACK[0] + 20 * k, 0, up(-s)), (FRONT[0] + 4 - 20 * k, 0, up(s))))


def shot(kick, lean=4, hips=(-6, 44), fist=(52, -120), angle=0, head=0, **more):
    return heavy(fist, angle, hips=hips, lean=lean, head=head, kick=kick, **{**GUN, **more})


def spin(u):
    """The loose bearing: the wrench goes round him in one hand, and he hangs from its weight."""
    a = 2 * math.pi * u; return air((34 + 34 * math.cos(a), -112 + 26 * math.sin(a)), -46 + 360 * u, None, near=(58, 128, 24), far=(96, 150, 36), lean=6 * math.cos(a), scarf=30 * math.sin(a), hands=('grasp', 'open'), guide=(-60 - 20 * math.cos(a), -150))


def drilling(u):
    """The torque rush: the wrench is a level drill, and the head of it turns."""
    return side(heavy((128, -112 + 5 * math.sin(u * 40)), -2 + 5 * math.sin(u * 60), None, hips=(66, 62), back=(-140, 26, 0), front=(170, 0, 0), lean=24, head=-10, scarf=78, guide=(-90, -80), kick=.02 + 6 * u))


MOVES = dict(
    fight_idle=([(0, G), (.5, replace(G, root=(-3, 48), drive=(-13, -63), scarf=6)), (1, G)], 'determined'),
    fight_walk=([(i / 8, stepping(i / 8)) for i in range(9)], 'determined'),
    shield_raise=([(0, G), (1, BLOCK)], 'determined'),
    block=([(0, BLOCK), (.5, replace(BLOCK, root=(-13, 60))), (1, BLOCK)], 'determined'),
    shield_hit=([(0, BLOCK), (.25, replace(BLOCK, root=(-40, 66), lean=-8, drive=(44, -44), scarf=-2)), (1, BLOCK)], 'strain'),
    shield_release=([(0, BLOCK), (1, G)], 'determined'),
    parry=([(0, G), (.25, heavy((92, -150), -64, 100, hips=(16, 40), lean=8)), (.5, heavy((98, -156), -58, 100, hips=(18, 40), lean=8)), (1, G)], 'determined'),
    # the jab string: a tap with the jaws, a slap back up, and a short chop
    jab=([(0, G), (.16, heavy((-70, -84), -14, hips=(-22, 48), lean=-2)), (.28, heavy((70, -106), -5, 88, hips=(28, 50), back=(-104, 6, 0), lean=12, scarf=16)), (.44, heavy((66, -104), -4, 88, hips=(26, 51), back=(-104, 5, 0), lean=11, scarf=10)), (1, G)], 'determined'),
    jab_2=([(0, heavy((40, -60), 14, 88, hips=(14, 52), lean=10)), (.16, heavy((-10, -30), 40, 88, hips=(-4, 64), lean=12)), (.3, heavy((86, -150), -34, 84, hips=(30, 44), back=(-104, 5, 0), lean=6, scarf=16)), (.46, heavy((76, -176), -56, 84, hips=(26, 42), lean=2, shrug=8)), (1, G)], 'determined'),
    jab_3=([(0, G), (.2, heavy((-84, -246), -128, 80, hips=(-24, 42), lean=-6, shrug=26, elbow=-1)), (.26, heavy((-78, -250), -134, 80, hips=(-26, 44), lean=-7, shrug=28, elbow=-1)), (.35, heavy((104, -70), 4, 86, hips=(40, 62), back=(-104, 7, 0), lean=18, scarf=40)), (.46, heavy((96, -30), 26, 86, hips=(40, 72), back=(-104, 7, 0), lean=22, scarf=20)), (1, G)], 'angry'),
    # the wrench swing: from behind him, over and flat across the front
    attack_side=([(0, G), (.14, WIND), (.23, replace(WIND, angle=-180, root=(-40, 56))), (.29, heavy((20, -210), -76, 84, hips=(10, 46), front=(110, -6, 10), lean=6, elbow=-.4, shrug=8, scarf=30)), (.37, heavy((122, -96), -2, 88, hips=(50, 62), back=(-104, 8, 0), front=(130, 0, 0), lean=18, scarf=60)),
                  (.5, heavy((104, -34), 34, 88, hips=(52, 70), back=(-104, 8, 0), front=(130, 0, 0), lean=22, scarf=34)), (.74, heavy((40, -40), 14, 92, hips=(24, 56), front=(106, 0, 0), lean=12)), (1, G)], 'angry'),
    slash=([(0, G), (.16, WIND), (.26, replace(WIND, angle=-178)), (.34, heavy((24, -210), -74, 84, hips=(10, 46), lean=6, elbow=-.4, shrug=8, scarf=30)), (.43, heavy((120, -94), 0, 88, hips=(44, 60), back=(-104, 8, 0), front=(120, 0, 0), lean=18, scarf=54)), (.56, heavy((100, -34), 34, 88, hips=(44, 66), back=(-104, 7, 0), front=(120, 0, 0), lean=21)), (1, G)], 'angry'),
    attack_up=([(0, G), (.16, SCOOP), (.22, replace(SCOOP, root=(-26, 118))), (.32, heavy((104, -170), -36, 84, hips=(22, 46), lean=2, scarf=-2, shrug=8)), (.4, heavy((-106, -326), -82, 80, hips=(6, 24), lean=-6, head=-8, shrug=44, elbow=-1, scarf=-4)), (.52, heavy((-106, -318), -112, 80, hips=(-4, 26), lean=-9, head=-8, shrug=42, elbow=-1)), (.76, heavy((-76, -160), -84, 92, hips=(-4, 38), lean=0, elbow=-.2)), (1, G)], 'determined'),
    # the shim: down low, and in under the feet
    attack_down=([(0, G), (.18, heavy((-60, -20), 2, 92, hips=(-40, 108), front=(110, 0, 0), lean=14, head=-8)), (.31, heavy((92, 6), 11, 84, hips=(22, 128), back=(-120, 12, 0), front=(132, 0, 0), lean=36, head=-18, scarf=40)), (.46, heavy((88, 8), 12, 84, hips=(20, 128), back=(-120, 12, 0), front=(132, 0, 0), lean=35, head=-18, scarf=26)), (1, replace(G, root=(-4, 60)))], 'determined'),
    dash_attack=([(0, side(heavy((-10, -96), -14, None, hips=(16, 48), lean=16, scarf=60, guide=(60, -90)))), (.12, side(heavy((40, -106), -8, None, hips=(40, 56), front=(120, -8, 16), lean=22, scarf=80, guide=(-50, -80)))), (.22, side(heavy((134, -112), -3, None, hips=(72, 74), back=(-140, 20, 0), front=(168, 0, 0), lean=28, head=-12, scarf=90, guide=(-90, -70)))),
                  (.45, side(heavy((128, -108), 0, None, hips=(78, 80), back=(-140, 20, 0), front=(168, 0, 0), lean=28, head=-12, scarf=60, guide=(-90, -70)))), (.72, side(heavy((40, -80), -14, None, hips=(40, 56), front=(120, 0, 0), lean=12, scarf=20, guide=(40, -70)))), (1, G)], 'angry'),
    # the smashes: a long load, then all of his weight
    smash_forward=([(0, G), (.14, OVER), (.28, COIL), (.34, replace(COIL, root=(-44, 56), angle=-168)), (.4, heavy((58, -256), -66, 80, hips=(24, 40), front=(130, -8, 16), lean=6, shrug=24, elbow=-.8, scarf=50)), (.45, heavy((136, -70), 14, 86, hips=(72, 84), back=(-112, 12, 0), front=(160, 0, 0), lean=30, head=-10, scarf=96)),
                    (.53, heavy((116, 0), 40, 86, hips=(74, 100), back=(-112, 14, 0), front=(160, 0, 0), lean=36, head=-14, scarf=60)), (.72, heavy((112, 2), 40, 86, hips=(72, 100), back=(-112, 14, 0), front=(160, 0, 0), lean=35, head=-14, scarf=10)), (.88, heavy((40, -44), 6, 92, hips=(28, 60), front=(110, 0, 0), lean=14)), (1, G)], 'angry'),
    smash_up=([(0, G), (.14, SCOOP), (.28, replace(SCOOP, root=(-28, 122), drive=(-14, 18), angle=60)), (.36, heavy((108, -160), -30, 84, hips=(24, 44), lean=2, scarf=-4, shrug=10)), (.43, heavy((-106, -334), -84, 78, hips=(4, 4), back=(-90, 14, 0), front=(66, 14, 0), lean=-6, head=-12, shrug=56, elbow=-1, scarf=-5)),
               (.52, heavy((-106, -330), -112, 78, hips=(-4, 8), back=(-90, 10, 0), front=(66, 8, 0), lean=-9, head=-12, shrug=54, elbow=-1)), (.74, heavy((-92, -226), -104, 84, hips=(-6, 40), lean=-3, shrug=20, elbow=-.6)), (1, G)], 'angry'),
    smash_down=([(0, G), (.14, LIFTED), (.28, replace(LIFTED, drive=(-98, -328), angle=-118, root=(-16, 16), shrug=50)), (.32, heavy((66, -224), -36, 80, hips=(8, 50), lean=8, shrug=20, elbow=-.5, scarf=30)), (.37, heavy((84, -6), 84, 84, hips=(20, 116), back=(-122, 0, 0), front=(112, 0, 0), lean=30, head=-12, scarf=70)), (.5, heavy((84, -4), 84, 84, hips=(20, 118), back=(-122, 0, 0), front=(112, 0, 0), lean=30, head=-12, scarf=20)),
                 (.74, heavy((70, -40), 70, 88, hips=(10, 88), back=(-116, 0, 0), front=(100, 0, 0), lean=20)), (1, G)], 'angry'),
    # ---- in the air
    air_neutral=([(0, HANG)] + [(.1 + .1 * i / 2, spin(i / 2 * .3)) for i in range(2)] + [(.2 + .36 * i / 12, spin(.3 + 1.7 * i / 12)) for i in range(13)] + [(.8, air((-10, -80), 674, None, guide=(30, -90)))] + [(1, replace(HANG, angle=674))], 'determined'),
    air_forward=([(0, HANG), (.16, air((-70, -270), -128, 80, near=(48, 118, 10), far=(104, 142, 30), lean=-10, shrug=30, elbow=-1)), (.24, air((-60, -274), -132, 80, near=(48, 118, 10), far=(104, 142, 30), lean=-12, shrug=32, elbow=-1)), (.36, air((122, -80), 6, 86, near=(104, 146, 50), far=(48, 104, 6), lean=20, head=-8, scarf=70)),
                  (.47, air((92, 0), 48, 86, near=(108, 150, 56), far=(52, 108, 8), lean=26, head=-10, scarf=50)), (.72, air((30, -40), 10, 92, lean=12)), (1, HANG)], 'angry'),
    air_back=([(0, HANG), (.18, air((60, -140), -40, None, near=(48, 110, 10), lean=12, guide=(90, -60), elbow=.5)), (.25, air((20, -240), -84, None, near=(50, 112, 10), lean=4, shrug=14, elbow=-1, guide=(90, -80))), (.34, air((-196, -170), -182, None, near=(44, 76, 0), far=(60, 122, 20), lean=-14, head=8, elbow=-.6, scarf=-2, guide=(80, -110))),
               (.46, air((-190, -110), -206, None, near=(44, 76, 0), far=(60, 122, 20), lean=-15, head=8, elbow=-.6, scarf=-4, guide=(80, -110))), (.74, air((-40, -170), -110, None, lean=-4, elbow=-.6, shrug=6, guide=(60, -80))), (1, HANG)], 'angry'),
    air_up=([(0, HANG), (.14, air((50, -90), 6, 88, near=(46, 126, 20), far=(74, 146, 36), lean=12)), (.23, air((90, -180), -28, 84, near=(60, 120, 24), lean=6, shrug=10)), (.35, air((-106, -330), -86, 78, near=(84, 112, 30), far=(108, 130, 46), lean=-6, head=-12, shrug=50, elbow=-1, scarf=-6)), (.48, air((-90, -306), -130, 78, near=(84, 114, 30), far=(110, 134, 46), lean=-10, head=-10, shrug=44, elbow=-1, scarf=-2)), (.74, air((-60, -160), -84, 90, lean=0, elbow=-.2)), (1, HANG)], 'determined'),
    air_down=([(0, HANG), (.16, air((-80, -300), -96, 80, near=(36, 126, 10), far=(60, 140, 26), lean=-4, shrug=34, elbow=-1)), (.25, air((-84, -306), -104, 80, near=(34, 128, 10), far=(58, 142, 26), lean=-5, shrug=36, elbow=-1)), (.3, air((84, -190), -20, 80, near=(30, 120, 4), far=(90, 152, 40), lean=4, shrug=10, scarf=60)), (.37, air((62, -36), 88, 76, near=(28, 118, 4), far=(124, 166, 60), lean=14, head=6, scarf=110)), (.6, air((62, -34), 88, 76, near=(28, 118, 4), far=(124, 166, 60), lean=14, head=6, scarf=90)), (.8, air((30, -30), 40, 90, lean=8)), (1, HANG)], 'angry'),
    air_land=([(0, heavy((20, -30), -20, 92, hips=(0, 104), lean=18, scarf=40)), (.4, heavy((14, -36), -24, 94, hips=(0, 92), lean=15)), (1, G)], 'strain'),
    # ---- specials: the rivet gun, the torque rush, the antenna and the bulkhead
    rivet_gun=([(0, G), (.12, shot(0, lean=0, fist=(40, -112), angle=-6)), (.22, shot(0)), (.255, shot(1, lean=1, fist=(38, -124), angle=-5)), (.3, shot(0)), (.325, shot(1, lean=1, fist=(36, -124), angle=-6)), (.37, shot(0)), (.395, shot(1, lean=0, fist=(34, -126), angle=-7)), (.44, shot(0, lean=10, hips=(24, 54), fist=(74, -116))),
                (.48, shot(1, lean=-8, hips=(-30, 50), fist=(26, -140), angle=-14, head=6, scarf=50)), (.62, shot(.6, lean=-7, hips=(-28, 50), fist=(28, -138), angle=-12, head=5, scarf=20)), (.8, shot(0, lean=2, fist=(44, -112))), (1, G)], 'strain'),
    torque_rush=([(0, G), (.1, side(heavy((-70, -76), -12, None, hips=(-36, 62), lean=-6, guide=(70, -80)))), (.19, side(heavy((-84, -78), -10, None, hips=(-44, 70), lean=-8, guide=(70, -80))))] + [(.25 + .4 * i / 10, drilling(i / 10)) for i in range(11)] + [(.82, side(heavy((40, -80), -10, None, hips=(30, 58), front=(120, 0, 0), lean=12, guide=(40, -70)))), (1, G)], 'angry'),
    antenna_launch=([(0, G), (.1, heavy((40, -4), 40, 88, hips=(-6, 122), lean=20, head=-8)), (.15, heavy((38, 0), 44, 88, hips=(-6, 128), lean=22, head=-8)), (.24, air((70, -230), -60, 82, near=(82, 100, 40), far=(98, 116, 50), hips=(0, -70), lean=0, shrug=24, elbow=-.8, scarf=-12)), (.34, air((-106, -334), -88, 78, near=(86, 96, 46), far=(98, 108, 52), hips=(0, -150), lean=-2, head=-12, shrug=56, elbow=-1, scarf=-16)),
                     (.7, air((-106, -332), -88, 78, near=(84, 100, 40), far=(100, 118, 50), hips=(0, -150), lean=-2, head=-10, shrug=54, elbow=-1, scarf=-11)), (1, air((-106, -280), -86, 82, hips=(0, -90), lean=0, shrug=30, elbow=-1, scarf=-5))], 'determined'),
    bulkhead_drop=([(0, G), (.07, CARRY), (.17, heavy((-62, -336), -52, hips=(-14, 24), lean=-6, head=-8, shrug=60, elbow=-1, guide=(110, -300), **PLATE)), (.24, heavy((-66, -340), -58, hips=(-18, 22), lean=-7, head=-8, shrug=62, elbow=-1, guide=(108, -304), **PLATE)), (.3, heavy((104, -20), 0, hips=(10, 100), lean=28, head=-14, loose=(52, 311), scarf=70, guide=(140, -20), **PLATE)),
                    (.42, heavy((104, -16), 0, hips=(10, 104), lean=29, head=-14, loose=(52, 311), scarf=20, guide=(140, -16), **PLATE)), (.66, heavy((100, -40), 0, hips=(6, 80), lean=20, head=-6, loose=(52, 311), guide=(136, -40), **PLATE)), (.8, heavy((60, -70), 0, hips=(0, 60), lean=8, guide=(120, -60), **PLATE)), (.9, CARRY), (1, G)], 'strain'),
    bulkhead_dive=([(0, HANG), (.1, air((20, -120), 10, guide=(110, -80), **PLATE)), (.2, air((-70, -306), -50, lean=-8, shrug=40, elbow=-1, near=(40, 126, 10), guide=(100, -240), **PLATE)), (.3, air((52, 26), 64, lean=26, head=-14, near=(116, 150, 60), far=(130, 160, 66), scarf=110, guide=(120, -10), **PLATE)), (.62, air((52, 28), 64, lean=26, head=-14, near=(116, 150, 60), far=(130, 160, 66), scarf=90, guide=(120, -8), **PLATE)), (.85, air((20, -110), 10, lean=8, guide=(110, -80), **PLATE)), (1, HANG)], 'angry'),
    receive_counter=([(0, replace(heavy((-128, -120), -176, None, hips=(-30, 50), lean=-4, elbow=-.4), tool=None, other='analyzer', guide=(128, -190), hands=('fist', 'grasp'))), (.16, replace(WIND, two=None, guide=(80, -140))), (.24, heavy((40, -220), -60, 84, hips=(20, 46), lean=8, elbow=-.4, shrug=10, scarf=40)), (.32, heavy((132, -92), 2, 88, hips=(60, 66), back=(-104, 9, 0), front=(140, 0, 0), lean=22, scarf=80)),
                      (.46, heavy((108, -30), 36, 88, hips=(60, 74), back=(-104, 9, 0), front=(140, 0, 0), lean=25, scarf=40)), (1, G)], 'angry'),
    # ---- the taunt: he runs through the multi-tool, and the last thing that forms is a very small spoon
    taunt=([(0, heavy((122, -104), -48, None, hips=(0, 16), lean=2, guide=(-52, -40), head=0, tool='wrench', hands=('grasp', 'fist'))),
            (0.12, heavy((122, -104), -70, None, hips=(0, 16), lean=0, guide=(-52, -40), head=0, tool='wrench', hands=('grasp', 'fist'))),
            (0.16, heavy((122, -104), -74, None, hips=(0, 16), lean=-3, guide=(-52, -40), head=0, tool='hammer', hands=('grasp', 'fist'))),
            (0.3, heavy((122, -104), -52, None, hips=(0, 16), lean=0, guide=(-52, -40), head=0, tool='hammer', hands=('grasp', 'fist'))),
            (0.34, heavy((122, -104), -48, None, hips=(0, 16), lean=2, guide=(-52, -40), head=0, tool='drill', hands=('grasp', 'fist'))),
            (0.48, heavy((122, -104), -70, None, hips=(0, 16), lean=0, guide=(-52, -40), head=0, tool='drill', hands=('grasp', 'fist'))),
            (0.52, heavy((122, -104), -74, None, hips=(0, 16), lean=-3, guide=(-52, -40), head=0, tool='cog', hands=('grasp', 'fist'))),
            (0.62, heavy((122, -104), -52, None, hips=(0, 16), lean=0, guide=(-52, -40), head=0, tool='cog', hands=('grasp', 'fist'))),
            (0.66, heavy((122, -104), -48, None, hips=(0, 16), lean=2, guide=(-52, -40), head=8, tool='spoon', hands=('grasp', 'fist'))),
            (0.9, heavy((122, -104), -56, None, hips=(0, 16), lean=0, guide=(-52, -40), head=10, tool='spoon', hands=('grasp', 'fist'))), (1, replace(G, root=(-4, 36)))], ((0, 'determined'), (.52, 'happy'), (.66, 'worried'), (.92, 'happy'))),
)
for name, pose in (('smash_forward_charge', COIL), ('smash_up_charge', replace(SCOOP, root=(-28, 122), drive=(-14, 18), angle=60)), ('smash_down_charge', replace(LIFTED, drive=(-98, -328), angle=-118, root=(-16, 16), shrug=50))):
    low = replace(pose, root=(pose.root[0], pose.root[1] + 5)); MOVES[name] = [(0, pose), (.25, low), (.5, pose), (.75, low), (1, pose)], 'strain'

#: The tool that the handle becomes in each move. A move that is not here uses the wrench, or names its tool in its poses.
TOOL = dict(attack_up='valve', attack_down='pry_bar', smash_forward='hammer', smash_up='hook', smash_down='pile_driver', air_neutral='cog', air_back='weight', air_up='jack', air_down='pile_driver', torque_rush='drill', antenna_launch='antenna')
TOOL.update(smash_forward_charge='hammer', smash_up_charge='hook', smash_down_charge='pile_driver')
for name, tool in TOOL.items():
    become = lambda x: (become(x[0]), x[1]) if isinstance(x, tuple) else replace(x, tool=tool)
    MOVES[name] = [(t, become(x)) for t, x in MOVES[name][0]], MOVES[name][1]

HITS = dict(jab=[(.26, .44)], jab_2=[(.26, .46)], jab_3=[(.28, .47)], attack_side=[(.27, .49)], slash=[(.32, .56)], attack_up=[(.25, .47)], attack_down=[(.27, .45)], dash_attack=[(.13, .45)],
            smash_forward=[(.37, .54)], smash_up=[(.32, .52)], smash_down=[(.33, .5)], air_neutral=[(.2, .56)], air_forward=[(.26, .47)], air_back=[(.26, .46)], air_up=[(.24, .48)], air_down=[(.3, .6)],
            rivet_gun=[(.25, .28), (.32, .35), (.39, .43), (.46, .63)], torque_rush=[(.24, .65)], antenna_launch=[(.17, .39)], bulkhead_drop=[(.26, .42)], bulkhead_dive=[(.25, .6)], receive_counter=[(.22, .46)])

#: Effects on the ground: (starts, full, starts to end, gone).
GROUND_FX = dict(jab_3={"fx.shock": (.33, .37, .44, .6)}, smash_forward={"fx.shock": (.43, .47, .54, .7)}, smash_down={"fx.shock": (.34, .37, .46, .64), "fx.shock_back": (.34, .37, .46, .64)},
                 bulkhead_drop={"fx.shock": (.28, .31, .4, .56), "fx.shock_back": (.3, .34, .4, .56)}, antenna_launch={"fx.shock": (.12, .15, .2, .3), "fx.mast": (.17, .34, .66, .9)})
