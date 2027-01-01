"""What Galwah does, as key poses. He is a fencer and a savate kicker with no sword: long lunges, straight arms, high feet.

``MOVES`` maps a row to (its (time, pose) keys, his face). A key is a pose, or (pose, view). A view with ``~`` is drawn mirrored:
he has turned his back. ``ROWS`` says how many frames a row has, how long one is, and if it loops. ``HITS`` says when a move
hits, in row time, and ``STRIKE`` with what.

Angles are on the screen: 0 is forward, 90 is down, -90 is up, 180 is behind him. An arm is (upper, lower), a leg is (thigh, shin,
foot) and a foot at 0 is flat. A place in ``feet`` is (from the middle of his hips as he stands, foot, height off the floor).
In the quarter view his far arm and far foot lead. A kick is seen from the side, with the near leg.
"""
from __future__ import annotations

from dataclasses import replace

from . import items
from .pose import Pose

BACK, FRONT = (-112, 0, 0), (92, 0, 0)               # his feet on guard, near and far
DEEP = (292, 0, 0)                                   # the front foot of a long lunge
#: Arms. Behind him for balance, and on guard.
TRAILING = (164, 178)
ON_HIP = (128, 52)
READY = (48, -14)
TWO = ("fist", "two")


def on(feet=(BACK, FRONT), hips=(0, 26), near=ON_HIP, far=READY, lean=3, head=0, hands=TWO, scarf=0, **more):
    """On the floor. The hips go down by themselves until both feet reach, so a long step makes a straight back leg."""
    return Pose(stance=feet, root=hips, arms=(near, far), lean=lean, head=head, hands=hands, scarf=scarf, **more)


def kick(near, stand=FRONT, hips=(60, 0), lean=-12, arms=((120, 80), (30, -30)), hands=("fist", "fist"), flare=22, **more):
    """His near leg is free with the angles ``near`` and he stands on his far foot. Seen from the side."""
    return Pose(stance=(None, stand), legs=(near, None), root=hips, arms=arms, lean=lean, hands=hands, flare=flare, **more), "side"


def air(near, far, arms=((120, 70), (40, -20)), hips=(0, -46), lean=0, hands=("fist", "fist"), **more):
    """Off the floor."""
    return Pose(grounded=False, legs=(near, far), root=hips, arms=arms, lean=lean, hands=hands, **more)


def side(pose): return pose, "side"
def view(name, pose): return pose, name


G = on()
SIDE_G = side(replace(G, arms=((60, -20), (74, -30)), hands=("fist", "fist")))
HANG = air((70, 112, 24), (52, 120, 30))
square = lambda thigh, shin, toes=0: (thigh, shin, shin - 90 + toes)       # a foot with its toes ``toes`` degrees down from square

# ---- thrusts: far arm, far foot ----------------------------------------------------------------------------------------------------
COCKED = on(hips=(-44, 34), far=(128, -24), near=(110, 40), lean=-6, head=3)
WINDUP = on(feet=(BACK, (74, -14, 12)), hips=(-74, 44), far=(166, -26), near=(16, -4), lean=-13, head=8, hands=("open", "two"), scarf=-6)
LUNGE = on(feet=((-140, 12, 0), DEEP), hips=(100, 60), far=(0, -1), near=TRAILING, lean=17, head=-4, hands=("open", "two"), scarf=58, sweep=22)
SLIDE = replace(on(feet=(None, (372, -24, 0)), hips=(112, 170), far=(-3, -2), near=(138, 34), lean=-4, head=4, hands=("fist", "two"), scarf=104, sweep=10), legs=((100, 174, 92), None))
SMASH = on(feet=((-232, 46, 0), (346, 0, 0)), hips=(112, 112), far=(3, 1), near=(-158, -62), lean=31, head=-12, hands=("open", "two"), scarf=104, sweep=26)

# ---- crouched ----------------------------------------------------------------------------------------------------------------------
LOW = on(hips=(-6, 150), near=(116, 40), far=(60, 0), lean=20, head=-10, hands=("fist", "fist"))
SWEEP_FOOT = (18, 0, 0)                                # he turns on his far foot


def sweep(x, up=4, pitch=-16, lean=-14, **more):
    """A straight leg just over the floor, with the foot at ``x``."""
    return side(on(**{**dict(feet=((x, pitch, up), SWEEP_FOOT), hips=(-30, 232), near=(150, 120), far=(10, -34), lean=lean, head=8, hands=("open", "fist"), scarf=40), **more}))


# ---- the smash up ------------------------------------------------------------------------------------------------------------------
SPRING = side(on(feet=((-84, 26, 0), (40, 0, 0)), hips=(-10, 170), near=(140, 96), far=(126, 74), lean=26, head=-14, hands=("fist", "fist")))
STAR = kick(square(-70, -72, 34), stand=(4, 34, 34), hips=(-16, -60), lean=-34, head=22, arms=((166, 172), (-12, -18)), hands=("open", "open"), scarf=14, flare=26)

# ---- the shot ----------------------------------------------------------------------------------------------------------------------
STAND = dict(feet=((64, 0, 0), (-62, 0, 0)), hips=(0, 6))                 # side on: the near foot in front
AT_REST, FREE = (84, 66), (128, 74)                                      # the near arm at his side; the far hand behind his back
GRIP = (10, -22)                                                          # where his fist takes the pistol, from his hips
duel = lambda near=AT_REST, lean=-2, hands=("fist", "fist"), **more: side(on(near=near, far=FREE, lean=lean, hands=hands, **{**STAND, **more}))
take = lambda **more: duel(near=None, drive=GRIP, sweep=66, lean=3, hands=("grasp", "fist"), **more)
held = lambda near, angle, lean=-3, **more: duel(near=near, lean=lean, tool="pistol", angle=angle, hands=("grasp", "fist"), **{**dict(sweep=60), **more})
SHOT = .558                                                              # when the pistol fires: ``movesets/galwah.ron`` has 0.48 s of 0.86 s
AIM = held((-3, -3), -3, sweep=36)
BRUSH = duel(near=(74, 24), sweep=10, hands=("open", "fist"))
CLEAR = duel(near=(118, 78), sweep=66, hands=("open", "fist"))
HOLSTERED = items.HANG - items.SWING + 2                                                         # the way of the pistol as it leaves the holster
FIRING = [(0, duel()), (.07, BRUSH), (.15, CLEAR), (.215, take()), (.245, take(tool="pistol", angle=HOLSTERED)), (.275, duel(near=None, drive=(18, -84), sweep=66, lean=2, hands=("grasp", "fist"), tool="pistol", angle=94)), (.33, held((96, 20), 40, lean=0)), (.40, AIM), (SHOT - .01, AIM)]
STOWING = [(.58, held((-7, -10), -12, lean=-6, sweep=38, scarf=8)), (.635, held((-34, -46), -48, lean=-15, head=6, sweep=44, scarf=26)), (.70, held((-22, -28), -30, lean=-10, head=4, sweep=40)), (.79, held((60, 20), 34, lean=0)), (.86, take(tool="pistol", angle=HOLSTERED)), (.89, take()), (.94, CLEAR), (1, duel())]


def aloft(keys):
    """The same work of the hands, off the floor."""
    return [(t, (replace(p, stance=None, legs=((62, 104, 12), (100, 132, 34)), grounded=False, root=(p.root[0], -46), flare=12), v)) for t, (p, v) in keys]


# ---- the permutation ---------------------------------------------------------------------------------------------------------------
#: A run through the other one: he is low and almost flat, one leg pushes and the other is off the floor, and the coat is level behind him.
DART = side(on(feet=((-250, 62, 96), (70, 20, 0)), hips=(20, 40), far=(2, -4), near=(196, 204), lean=52, head=-30, hands=("open", "two"), scarf=96, flare=10))
CUFFED = view("quarter~", on(feet=((-96, 0, 0), (14, 0, 0)), hips=(0, 2), near=None, far=(66, -92), drive=(26, -176), lean=-4, head=-6, hands=("grasp", "grasp"), rolls=(60, 300)))

# ---- counting ----------------------------------------------------------------------------------------------------------------------
COUNT = ("point", "count_two", "count_three", "count_four", "count_five")


def beat(n, down=0, **more):
    """His far hand shows ``n`` fingers. ``down``: the small dip before the next one."""
    return on(feet=((-84, 0, 0), (52, 0, 0)), hips=(0, 8 + down * .5), far=(34 + down * .7, -80 + down * .5), near=(120, 40), lean=-3 + down * .1, head=-3, hands=("fist", COUNT[n - 1]), rolls=(None, 0), **more)


BEAT = .115                                             # one beat of the count, as a part of the row
counting = [(BEAT * n + d, beat(n + 1 + (d == .085), 14 if d == .085 else 0)) for n in range(5) for d in ((0, .07, .085) if n < 4 else (0, .06))]
OVERHEAD = on(feet=((-96, 0, 0), (60, -18, 34)), hips=(-34, 0), far=(-104, -82), near=(60, 10), lean=-12, head=6, hands=("fist", "count_five"), rolls=(None, 0))
SLAP = on(feet=((-212, 66, 92), (118, 0, 0)), hips=(122, 48), far=(8, 5), near=(-160, -148), lean=25, head=-8, hands=("open", "count_five"), rolls=(None, 0), scarf=70, flare=24)
PUZZLED = on(feet=((-84, 0, 0), (52, 0, 0)), hips=(-4, 8), far=(52, -72), near=(120, 40), lean=-1, head=12, hands=("fist", "count_five"), rolls=(None, 0))

COLLAR_STEP = on(feet=((-160, 20, 0), (144, -12, 48)), hips=(10, 76),
                 far=(76, -50), near=(28, -16), lean=18, scarf=54)
COLLAR_REACH = replace(LUNGE, hands=("open", "open"), arms=((138, 148), (17, 2)),
                       lean=22, head=-10, scarf=70)
COLLAR_PULL = on(feet=((-86, 16, 0), (215, 0, 0)), hips=(67, 84),
                 far=(42, -35), near=(66, -16), hands=("open", "fist"), lean=6, scarf=18)

MOVES = dict(
    grab_dash=([(0, COLLAR_STEP), (.22, COLLAR_REACH), (.31, COLLAR_REACH),
                (.46, replace(COLLAR_REACH, hands=("open", "fist"))),
                (.65, COLLAR_PULL), (.80, replace(COLLAR_PULL, lean=-6)), (1, G)], "determined"),
    fight_idle=([(0, G), (.5, replace(G, root=(3, 34), arms=(ON_HIP, (51, -10)), scarf=5)), (1, G)], "determined"),
    # an advance: the front foot goes, then the back foot follows. They never cross
    fight_walk=([(0, G), (.2, replace(G, stance=((-126, 6, 0), (112, -10, 16)), root=(4, 28), scarf=8)), (.45, replace(G, stance=((-140, 10, 0), (112, 0, 0)), root=(8, 36), scarf=12)), (.7, replace(G, stance=((-112, 0, 14), (92, 0, 0)), root=(4, 28), scarf=8)), (1, G)], "determined"),
    jab=([(0, G), (.18, COCKED), (.36, on(feet=(BACK, (132, 0, 0)), hips=(34, 34), far=(-4, -5), near=(150, 128), lean=11, scarf=24)), (.54, on(feet=(BACK, (132, 0, 0)), hips=(36, 36), far=(-2, -3), near=(150, 128), lean=12, scarf=14)), (1, G)], "determined"),
    jab_2=([(0, side(on(feet=(BACK, (132, 0, 0)), hips=(26, 36), near=(150, 20), far=(20, -10), lean=6, hands=("two", "fist")))), (.16, side(on(feet=(BACK, (132, 0, 0)), hips=(10, 40), near=(164, 10), far=(16, -16), lean=0, hands=("two", "fist")))),
            (.34, side(on(feet=((-112, 14, 0), (140, 0, 0)), hips=(56, 36), near=(-9, -10), far=(150, 120), lean=16, hands=("two", "fist"), scarf=34))), (.54, side(on(feet=((-112, 14, 0), (140, 0, 0)), hips=(56, 38), near=(-7, -8), far=(150, 120), lean=16, hands=("two", "fist"), scarf=20))), (1, G)], "determined"),
    jab_3=([(0, SIDE_G), (.22, kick(square(2, 118), hips=(66, 10), lean=-6)), (.38, kick(square(-6, -8, 18), hips=(74, 2), lean=-20, head=10, arms=((150, 140), (24, -40)), scarf=26)), (.56, kick(square(-4, -6, 18), hips=(74, 2), lean=-20, head=10, arms=((150, 140), (24, -40)), scarf=12)), (.74, kick(square(16, 108), hips=(66, 10), lean=-6)), (1, SIDE_G)], "angry"),
    attack_side=([(0, G), (.2, WINDUP), (.27, replace(WINDUP, root=(-80, 48))), (.38, replace(LUNGE, root=(92, 50))), (.46, LUNGE), (.6, replace(LUNGE, root=(96, 66), lean=18, scarf=26)), (.8, on(hips=(22, 40), feet=(BACK, (130, 0, 0)), near=(140, 90), lean=8)), (1, G)], "angry"),
    attack_up=([(0, SIDE_G), (.2, side(on(hips=(16, 84), near=(130, 70), far=(80, 0), lean=16, head=-10, hands=("fist", "fist")))), (.32, kick(square(20, 34, 26), hips=(72, 18), lean=-10, scarf=20)), (.42, kick(square(-52, -54, 34), stand=(92, 0, 0), hips=(66, 0), lean=-31, head=20, arms=((140, 130), (4, -50)), scarf=16)),
                (.56, kick(square(-54, -56, 34), hips=(66, 0), lean=-32, head=20, arms=((142, 132), (4, -50)), scarf=4)), (.76, kick(square(-4, 96), hips=(66, 8), lean=-10)), (1, SIDE_G)], "determined"),
    attack_down=([(0, side(replace(LOW, stance=((-90, 24, 0), SWEEP_FOOT)))), (.2, sweep(-190, 14, 40, lean=16, scarf=0, near=(60, 10), far=(120, 60), hands=("fist", "fist"))), (.33, sweep(120, 6, -8, lean=-4)), (.40, sweep(354, flare=18)), (.6, sweep(344, scarf=16, flare=12)), (.8, sweep(110, 12, -4, lean=8, hips=(-14, 180), scarf=6)), (1, side(replace(LOW, stance=((-90, 24, 0), SWEEP_FOOT))))], "determined"),
    # he slides on one knee, upright, with the coat level behind him: a lunge without the step
    dash_attack=([(0, on(feet=((-150, 40, 0), (150, -16, 30)), hips=(20, 60), far=(150, -20), near=(20, -10), lean=14, head=-6, scarf=70, hands=("fist", "two"))), (.13, replace(SLIDE, root=(94, 148), lean=8)), (.24, SLIDE), (.56, replace(SLIDE, root=(106, 170), lean=-2, scarf=66)), (.78, on(feet=((-150, 20, 0), (140, 0, 0)), hips=(10, 90), near=ON_HIP, lean=2, scarf=14)), (1, G)], "angry"),
    smash_forward=([(0, G), (.16, WINDUP), (.32, replace(WINDUP, stance=(BACK, (60, -24, 26)), root=(-92, 62), lean=-18, arms=((12, -8), (176, -34)))), (.40, replace(LUNGE, stance=((-130, 14, 0), (190, -22, 40)), root=(40, 20), lean=10, arms=((120, 150), (60, -12)), scarf=40)), (.46, SMASH), (.54, replace(SMASH, root=(118, 122), lean=33, scarf=86)), (.70, replace(SMASH, root=(108, 124), lean=31, scarf=20, arms=((-176, -140), (3, 1)))),
                    (.86, on(hips=(30, 46), feet=((-130, 8, 0), (150, 0, 0)), near=(140, 90), lean=10)), (1, G)], "angry"),
    smash_up=([(0, SIDE_G), (.16, SPRING), (.31, (replace(SPRING[0], root=(-14, 182), lean=30), "side")), (.38, kick(square(10, 20, 30), stand=(8, 20, 0), hips=(-6, 20), lean=0, arms=((130, 110), (30, 0)), scarf=-10)), (.44, STAR), (.58, (replace(STAR[0], root=(-18, -52), lean=-36, flare=34, scarf=4), "side")), (.76, kick(square(6, 100), stand=(20, 0, 0), hips=(-4, 30), lean=-6)), (1, SIDE_G)], "angry"),
    smash_down=([(0, SIDE_G), (.18, side(on(feet=((-70, 20, 0), SWEEP_FOOT), hips=(-12, 176), near=(100, 0), far=(130, 60), lean=24, head=-12, hands=("fist", "fist")))), (.32, sweep(-150, 14, 34, lean=22, hips=(-14, 190), near=(60, 6), far=(134, 70), hands=("fist", "fist"))), (.37, sweep(150, 8)), (.41, sweep(358, 14, -18, flare=26)), (.53, sweep(346, 12, flare=20)),
                 (.56, (sweep(150, 8, flare=30)[0], "side~")), (.60, (sweep(358, 14, -18, flare=26)[0], "side~")), (.72, (sweep(346, 12, flare=12)[0], "side~")), (.80, (sweep(60, 10, 0, lean=10, hips=(-14, 170))[0], "side~")), (.84, sweep(-60, 10, 20, lean=14, hips=(-10, 150), scarf=10)), (1, SIDE_G)], "angry"),
    air_forward=([(0, HANG), (.16, side(air((10, 118, 34), (40, 134, 40), lean=-4, arms=((60, 0), (40, -30))))), (.24, side(air((4, 124, 34), (40, 138, 40), lean=-6, arms=((56, -4), (36, -34))))), (.36, side(air(square(33, 34, 12), (28, 150, 60), lean=-30, head=16, arms=((176, 160), (150, 130)), hands=("open", "open"), scarf=20))), (.54, side(air(square(34, 35, 12), (28, 150, 60), lean=-30, head=16, arms=((176, 160), (150, 130)), hands=("open", "open"), scarf=8))), (.76, side(air((40, 110, 24), (50, 128, 36), lean=-8))), (1, HANG)], "angry"),
    air_back=([(0, HANG), (.18, side(air((30, 128, 36), (56, 116, 24), lean=20, arms=((60, -10), (40, -20))))), (.25, side(air((26, 132, 40), (56, 116, 24), lean=26, arms=((56, -14), (40, -20))))), (.36, side(air((184, 186, 96), (70, 128, 30), lean=52, head=-30, arms=((40, 10), (24, 0)), scarf=-10))), (.54, side(air((182, 184, 94), (70, 128, 30), lean=52, head=-30, arms=((40, 10), (24, 0)), scarf=-4))), (.76, side(air((100, 140, 40), (64, 118, 24), lean=18))), (1, HANG)], "angry"),
    # the bicycle: he lies back, the far leg goes up first and pulls the near leg over it
    air_up=([(0, HANG), (.16, side(air((96, 130, 40), (10, 60, -10), lean=-20, head=10))), (.28, side(air((70, 110, 10), square(-62, -58, 24), lean=-54, head=30, hips=(20, -60), arms=((110, 60), (60, 10)), scarf=20))), (.40, side(air(square(-84, -86, 40), (30, 80, 10), lean=-74, head=44, hips=(34, -70), arms=((120, 100), (70, 40)), hands=("open", "open"), scarf=30))),
             (.56, side(air(square(-104, -106, 40), (34, 86, 10), lean=-76, head=44, hips=(34, -66), arms=((120, 100), (70, 40)), hands=("open", "open"), scarf=16))), (.76, side(air((20, 90, 10), (60, 120, 30), lean=-34, head=20, hips=(16, -52)))), (1, HANG)], "determined"),
    air_down=([(0, HANG), (.18, side(air((-8, 100, 10), (30, 128, 30), lean=6, arms=((-30, -80), (-20, -70)), hips=(0, -70)))), (.27, side(air((-14, 98, 8), (30, 130, 30), lean=8, arms=((-36, -86), (-24, -76)), hips=(0, -76)))), (.36, side(air((88, 90, 0), (22, 132, 26), lean=-4, head=12, arms=((-152, -128), (-30, -56)), hands=("open", "open"), hips=(0, -20), flare=52))),
               (.62, side(air((88, 90, 0), (22, 132, 26), lean=-4, head=12, arms=((-150, -124), (-32, -60)), hands=("open", "open"), hips=(0, -20), flare=40))), (.8, side(air((60, 112, 20), (46, 124, 30), lean=2, flare=10))), (1, HANG)], "angry"),
    special_neutral=(FIRING + STOWING, ((0, "worried"), (.15, "determined"), (SHOT, "pained"), (.67, "worried"))),
    special_air=(aloft(FIRING + STOWING), ((0, "worried"), (.15, "determined"), (SHOT, "pained"), (.67, "worried"))),
    duel=(FIRING + STOWING, ((0, "worried"), (.15, "determined"), (SHOT, "pained"), (.67, "worried"))),
    draw=([(t / .40, k) for t, k in FIRING[:-1]], "determined"),
    special_side=([(0, G), (.14, on(feet=(BACK, (74, 0, 0)), hips=(-56, 92), far=(140, -10), near=(100, 20), lean=12, head=-6, scarf=0)), (.24, (replace(DART[0], root=(14, 36)), "side")), (.33, (replace(DART[0], stance=((-206, 50, 70), (76, 14, 0)), root=(26, 48), lean=55), "side")), (.42, (replace(DART[0], root=(34, 44), scarf=110), "side")),
                   (.50, view("front", on(feet=((-90, 0, 0), (90, 0, 0)), hips=(0, 60), near=(160, 176), far=(20, 4), lean=0, hands=("open", "open"), flare=46))), (.57, view("side~", on(feet=((-60, 20, 0), (120, -10, 0)), hips=(-24, 60), near=(40, 10), far=(150, 170), lean=-14, head=6, hands=("open", "open"), scarf=-30, flare=16))), (.70, CUFFED), (.80, (replace(CUFFED[0], drive=(34, -186), head=-10), "quarter~")), (.88, CUFFED), (1, CUFFED)], ((0, "determined"), (.2, "angry"), (.55, "smug"))),
    # up a wall that is not there: one foot pushes, then the other, and a hand reaches for the ledge
    special_up=([(0, SIDE_G), (.12, (replace(SPRING[0], root=(-10, 140)), "side")), (.24, side(air((112, 118, 50), (-4, 92, 8), lean=12, hips=(0, -60), arms=((-40, -70), (110, 60)), hands=("open", "fist"), scarf=-26))), (.36, side(air((-6, 94, 6), (70, 128, 30), lean=2, hips=(0, -86), arms=((-34, -66), (110, 60)), hands=("open", "fist"), scarf=-20))),
                 (.46, side(air((30, 52, -30), (76, 122, 30), lean=-6, hips=(0, -92), arms=((-34, -70), (120, 70)), hands=("open", "fist"), scarf=-20))), (.58, side(air((108, 112, 52), (6, 98, 10), lean=10, hips=(6, -112), arms=((-38, -74), (112, 70)), hands=("open", "fist"), scarf=-30))), (.80, side(air((104, 118, 52), (24, 108, 16), lean=8, hips=(6, -112), arms=((-40, -78), (108, 76)), hands=("open", "fist"), scarf=-16))), (1, side(air((92, 118, 40), (46, 116, 24), lean=4, hips=(2, -84), arms=((-50, -80), (110, 60)), hands=("grasp", "fist"))))], "determined"),
    special_down=(counting + [(.62, PUZZLED), (.8, replace(PUZZLED, head=16, rolls=(None, 0))), (.9, replace(PUZZLED, head=8, arms=((120, 40), (60, -50)))), (1, G)], ((0, "smug"), (.6, "surprised"), (.7, "worried"))),
    # the five that he counted come down flat: high over his head, then he falls on it, all on the front foot
    special_down_hit=([(0, beat(5)), (.14, OVERHEAD), (.24, replace(OVERHEAD, root=(-42, 2), lean=-16)), (.29, replace(SLAP, stance=((-150, 40, 40), (118, 0, 0)), root=(56, 8), lean=8, arms=((-170, -160), (-40, -24)))), (.325, replace(SLAP, root=(112, 40), lean=23, arms=((-160, -150), (2, 2)))), (.38, SLAP), (.58, replace(SLAP, root=(126, 52), lean=26, arms=((-158, -146), (10, 7)), scarf=30, flare=16)), (.82, on(hips=(24, 44), feet=(BACK, (150, 0, 0)), lean=8)), (1, G)], "angry"),
)


def _spin():
    """One and a half turns about his own axis with both arms and one leg out. The coat is a disc round him."""
    turn = (("quarter", 0), ("front", 1), ("side~", 0), ("back", 1), ("side", 0), ("front", 1), ("side~", 0), ("back", 1), ("side", 0)); out = [(0, HANG), (.14, air((74, 124, 30), (60, 126, 30), arms=((70, -30), (60, -40)), lean=6))]
    for k, (seen, flat) in enumerate(turn):
        t = .22 + .42 * k / (len(turn) - 1); o = -1 if seen == "back" else 1
        pose = air((90 + o * 38, 90 + o * 44, 10), (90 - o * 20, 90 + o * 34, 20), arms=((90 + o * 86, 90 + o * 92), (90 - o * 86, 90 - o * 92)), flare=58, hands=("open", "open")) if flat else air(square(24, 26, 24), (84, 140, 40), arms=((172, 178), (8, 2)), lean=-8, flare=46, scarf=20, hands=("open", "open"))
        out += [(t, (pose, seen)), (t + .42 / (len(turn) - 1) - .002, (pose, seen))]        # he turns at once from one side to the next
    return out + [(.80, side(air((66, 116, 24), (50, 124, 30), flare=14))), (1, HANG)]


#: Two attacks that start where a kept clip has him: on his back, and on the ledge.
MOVES["getup_attack"] = [(0, ("kept", "getup", 0.0)), (.26, ("kept", "getup", .5)), (.40, sweep(150, 8, lean=2)), (.46, sweep(354, flare=18)), (.62, sweep(344, flare=10)), (.82, side(replace(LOW, stance=((-90, 24, 0), SWEEP_FOOT)))), (1, SIDE_G)], "angry"
MOVES["ledge_attack"] = [(0, ("kept", "ledge_getup", 0.0)), (.3, ("kept", "ledge_getup", .6)), (.42, kick(square(8, 96), hips=(60, 40), lean=8)), (.52, kick(square(-6, -8, 18), hips=(74, 6), lean=-20, head=10, arms=((150, 140), (24, -40)), scarf=26)), (.68, kick(square(-4, -6, 18), hips=(74, 6), lean=-20, head=10, arms=((150, 140), (24, -40)), scarf=8)), (.82, kick(square(16, 108), hips=(66, 10), lean=-6)), (1, SIDE_G)], "angry"
MOVES["air_neutral"] = _spin(), "angry"


def _charge(pose, seen="quarter", down=6):
    """Held at the end of the wind-up: he shakes a little."""
    low = replace(pose, root=(pose.root[0], pose.root[1] + down)); return [(0, (pose, seen)), (.25, (low, seen)), (.5, (pose, seen)), (.75, (low, seen)), (1, (pose, seen))]


MOVES["smash_forward_charge"] = _charge(MOVES["smash_forward"][0][2][1]), "angry"
MOVES["smash_up_charge"] = _charge(*MOVES["smash_up"][0][2][1]), "angry"
MOVES["smash_down_charge"] = _charge(*MOVES["smash_down"][0][2][1]), "angry"


# ---- writing: his finger follows the strokes ----------------------------------------------------------------------------------------

FINGER = 46                                              # from the middle of his fist to the tip of his finger
SHOULDER = (41, 76)


def writing(chalk, crossed=0.0, **more):
    """His far hand is where the chalk is."""
    x, y = items.pen_at(chalk, crossed); d = ((x - SHOULDER[0]) ** 2 + (y - SHOULDER[1]) ** 2) ** .5; k = 1 - FINGER / d
    guide = (SHOULDER[0] + (x - SHOULDER[0]) * k, SHOULDER[1] + (y - SHOULDER[1]) * k)
    return Pose(**{**dict(stance=((-92, 0, 0), (40, 0, 0)), root=(0, 4), arms=((122, 40), (20, -20)), lean=0, head=-4 + y * .06, hands=("fist", "point"), chalk=chalk, crossed=crossed, guide=(guide[0] - 15.5, guide[1] - 254)), **more})


def taunt(t):
    """He writes three lines, stops, frowns, and crosses the third one out."""
    if t < .60: return writing(max(.01, t / .60))
    if t < .74: return writing(1.0, 0.0, head=8, lean=-4)
    return writing(1.0, max(.01, min(1.0, (t - .74) / .14)), lean=3)


def theorem(t):
    """The same proof, and this time it holds."""
    return writing(max(.01, min(1.0, t / .8)), lean=3) if t < .86 else writing(1.0, lean=-4, head=-8, guide=None, arms=((122, 40), (56, -40)), hands=("fist", "fist"))


def rest(t):
    """He looks at his watch, and has no time."""
    look = max(0.0, min(1.0, t / .15, (.75 - t) / .15)); mix = lambda a, b: a + (b - a) * look
    return Pose(arms=((mix(110, 100), mix(92, -38)), None), head=mix(0, 14), lean=mix(0, 2), hands=("grasp" if look > .5 else "rest", "rest"), watch=look > .5)


#: Rows that are a function of time: (pose at t, faces).
MADE = dict(taunt=(taunt, ((0, "smug"), (.55, "surprised"), (.64, "worried"), (.74, "angry"))), theorem=(theorem, ((0, "determined"), (.86, "smug"))), rest=(rest, ((0, "calm"), (.12, "worried"), (.75, "calm"))))

#: (frames, milliseconds, loop).
ROWS = dict(fight_idle=(10, 90, True), fight_walk=(8, 80, True), jab=(9, 30, False), jab_2=(9, 30, False), jab_3=(12, 32, False), attack_side=(13, 34, False), attack_up=(12, 34, False), attack_down=(11, 32, False), dash_attack=(14, 34, False), grab_dash=(10, 63, False),
            smash_forward=(18, 36, False), smash_up=(18, 36, False), smash_down=(20, 34, False), smash_forward_charge=(4, 60, True), smash_up_charge=(4, 60, True), smash_down_charge=(4, 60, True),
            air_neutral=(18, 28, False), air_forward=(12, 34, False), air_back=(12, 32, False), air_up=(14, 32, False), air_down=(14, 34, False),
            special_neutral=(20, 50, False), special_air=(20, 50, False), duel=(20, 43, False), draw=(12, 43, False), special_side=(18, 36, False), special_up=(16, 36, False), special_down=(20, 62, False), special_down_hit=(14, 36, False),
            getup_attack=(14, 38, False), ledge_attack=(14, 32, False), taunt=(20, 80, False), theorem=(18, 62, False), rest=(10, 130, True))

HITS = dict(getup_attack=[(.40, .64)], ledge_attack=[(.46, .70)], jab=[(.30, .56)], jab_2=[(.28, .56)], jab_3=[(.32, .58)], attack_side=[(.37, .60)], attack_up=[(.30, .58)], attack_down=[(.30, .62)], dash_attack=[(.14, .58)], smash_forward=[(.42, .60)], smash_up=[(.39, .60)], smash_down=[(.38, .54), (.57, .70)],
            air_neutral=[(.22, .64)], air_forward=[(.31, .56)], air_back=[(.31, .56)], air_up=[(.26, .58)], air_down=[(.33, .64)], special_neutral=[(SHOT, .60)], special_air=[(SHOT, .60)], duel=[(SHOT, .60)], special_side=[(.20, .46)], special_up=[(.20, .52)], special_down_hit=[(.32, .58)])

#: What strikes: "foot", "hand" or "shot", and which one: 0 is near, 1 is far.
STRIKE = dict(getup_attack=[("foot", 0)], ledge_attack=[("foot", 0)], jab=[("hand", 1)], jab_2=[("hand", 0)], jab_3=[("foot", 0)], attack_side=[("hand", 1)], attack_up=[("foot", 0)], attack_down=[("foot", 0)], dash_attack=[("hand", 1)], smash_forward=[("hand", 1)], smash_up=[("foot", 0)], smash_down=[("foot", 0)],
              air_neutral=[("hand", 0), ("hand", 1), ("foot", 0)], air_forward=[("foot", 0)], air_back=[("foot", 0)], air_up=[("foot", 0), ("foot", 1)], air_down=[("foot", 0)], special_neutral=[("shot", 0)], special_air=[("shot", 0)], duel=[("shot", 0)], special_side=[("hand", 1)], special_up=[("hand", 0)], special_down_hit=[("hand", 1)])
