"""Shared combat choreography for every Fia form."""

from dataclasses import replace
from ...chargen.motion import Clip, Kit, build_library, strike_keys


# Author at actual published frame landmarks: a non-looping clip samples
# key phase i/(n-1), while the displayed frame starts at i*ms.
def attack_clip(name, frames, ms, keys, category="attack"):
    if keys[0][0] != 0 or keys[-1][0] != frames - 1:
        raise ValueError(f"{name}: first and last pose must be present")
    return Clip(name, frames, ms, False, [(i/(frames-1), p) for i,p in keys], category=category)

FIGHTER_ROWS = (
    "jump_squat", "double_jump",
    "air_forward", "air_back", "air_up", "air_down", "dash_attack",
    "smash_forward", "smash_up", "smash_down", "grab", "pummel",
    "throw_forward", "throw_back", "throw_up", "throw_down", "taunt",
    "hit_high", "hit_mid", "hit_low", "hit_air", "launch_up",
    "launch_horizontal", "launch_down", "land_light", "land_hard",
    "land_recovery", "air_dodge", "spot_dodge", "roll", "roll_back",
    "prone_face_up", "prone_face_down", "getup", "getup_roll", "getup_attack",
    "fia_lift", "fia_set_pin", "fia_rising_palm", "fia_body_drop", "fia_collar",
    "fia_dragon_dash", "fia_redirect", "fia_turn_throw",
)

GROUND_ROLL_ROWS = ("roll", "roll_back")


def aerial_clips(kit):
    right, left = "right", "left"
    # The far arm leads and the near arm trails, so no arm crosses her face.
    extension = kit.air(
        lean=6, head=(-12, 0), face="determined",
        rh=kit.hand(right, -.38, .66, .24), lh=kit.hand(left, .64, -.42, .20, pole=(.3, .8, .2)),
        rf=kit.bfoot(right, .12, .94, .06, toe=22),
        lf=kit.bfoot(left, -.32, .91, .07, toe=34),
    )
    drive = kit.air(
        lean=14, head=(-10, 0), face="determined",
        rh=kit.hand(right, -.46, .50, .32, pole=(.5, .3, -.8)), lh=kit.hand(left, .68, -.22, .24, pole=(.3, .8, .1)),
        rf=kit.bfoot(right, .48, .42, .08, toe=12),
        lf=kit.bfoot(left, -.32, .78, .08, toe=31),
    )
    balance = kit.air(
        lean=3, head=(3, 0), face="determined",
        rh=kit.hand(right, -.34, .38, .44, pole=(.7, .5, -.5)), lh=kit.hand(left, .56, .10, .34, pole=(.6, .6, -.4)),
        rf=kit.bfoot(right, .24, .77, .07, toe=5),
        lf=kit.bfoot(left, -.13, .85, .09, toe=15),
        open_right=1., open_left=1.,
    )
    lift = kit.air(
        spin=12, lean=7, head=(-10, 0), face="determined",
        rh=kit.hand(right, -.34, .56, .24), lh=kit.hand(left, .62, -.28, .18, pole=(.3, .8, .2)),
        rf=kit.bfoot(right, .47, .35, .06, toe=12),
        lf=kit.bfoot(left, -.22, .84, .08, toe=26),
    )
    fold = kit.air(
        spin=64, lean=31, head=(27, 0), face="determined",
        rh=kit.hand(right, .50, .42, .23), lh=kit.hand(left, .44, .43, .25),
        rf=kit.bfoot(right, .23, .24, .08, toe=18),
        lf=kit.bfoot(left, .17, .38, .12, toe=22),
    )
    tuck = kit.air(
        spin=176, lean=55, head=(43, 0), face="determined",
        rh=kit.hand(right, .36, .48, .25), lh=kit.hand(left, .29, .42, .30),
        rf=kit.bfoot(right, .10, .19, .08, toe=28),
        lf=kit.bfoot(left, .04, .24, .13, toe=24),
    )
    open_out = kit.air(
        spin=306, lean=12, head=(2, 0), face="determined",
        rh=kit.hand(right, .24, .58, .41), lh=kit.hand(left, -.13, .65, .40),
        rf=kit.bfoot(right, .39, .65, .07, toe=6),
        lf=kit.bfoot(left, .01, .73, .09, toe=14),
        open_right=1., open_left=1.,
    )
    return {
        "jump": attack_clip("jump", 8, 42, [
            (0, extension), (2, drive), (6, balance), (7, balance),
        ], category="air"),
        "double_jump": attack_clip("double_jump", 10, 34, [
            (0, lift),
            (2, fold),
            (4, tuck),
            (5, replace(tuck, spin=239)),
            (7, open_out),
            (8, replace(balance, spin=344)),
            (9, replace(balance, spin=360)),
        ], category="air"),
    }


def dragon_dash(kit):
    """She hangs in the air and gathers, flies level behind her far fist, and
    swings upright to stop. The flight is frames 4 to 10 (200 to 500 ms)."""
    right, left = "right", "left"
    gather = kit.air(
        spin=-8, lean=16, head=(-10, 0), face="determined",
        rh=kit.hand(right, -.42, .46, .30, pole=(.6, .3, -.8)), lh=kit.hand(left, .46, .16, .20, pole=(.5, .6, -.3)),
        rf=kit.bfoot(right, .34, .40, .07, toe=16), lf=kit.bfoot(left, .02, .62, .09, toe=26),
    )

    def flight(reach, trail):
        return kit.air(
            spin=66, lean=8, head=(-58, 0), face="angry", vis="e",
            lh=kit.hand(left, .30 * reach, -.93 * reach, .12, pole=(.4, .3, .6)),
            rh=kit.hand(right, -.16, .82, .20, pole=(.5, .2, -.8)),
            rf=kit.bfoot(right, -.04 - .05 * trail, .97, .05, toe=46),
            lf=kit.bfoot(left, .26 - .08 * trail, .74, .07, toe=40),
        )

    brake = kit.air(
        spin=-14, lean=-6, head=(10, 0), face="determined",
        rh=kit.hand(right, -.34, .36, .44, pole=(.7, .5, -.5)), lh=kit.hand(left, .50, .02, .34, pole=(.6, .6, -.4)),
        rf=kit.bfoot(right, .44, .62, .07, toe=8), lf=kit.bfoot(left, .10, .76, .09, toe=12),
        open_right=1., open_left=1.,
    )
    hang = kit.air(
        lean=3, head=(3, 0), face="determined",
        rh=kit.hand(right, -.34, .38, .44, pole=(.7, .5, -.5)), lh=kit.hand(left, .56, .10, .34, pole=(.6, .6, -.4)),
        rf=kit.bfoot(right, .24, .77, .07, toe=5), lf=kit.bfoot(left, -.13, .85, .09, toe=15),
        open_right=1., open_left=1.,
    )
    return attack_clip("fia_dragon_dash", 17, 50, [
        (0, hang), (1, gather), (3, gather), (4, flight(.9, 0.)), (5, flight(1., 1.)), (7, flight(1., 0.)),
        (9, flight(1., 1.)), (10, flight(1., 0.)), (12, brake), (13, brake), (16, hang),
    ], "aerial")


def turning_techniques(kit):
    """The two techniques that send a body behind her. In each, the lead foot is
    planted, the hips and shoulders turn over it, and the hands follow last.

    ``fia_redirect`` takes an incoming limb on the lead palm (40 to 220 ms) and
    leads it past her. ``fia_turn_throw`` draws a held foe close to her hip,
    turns under it, and lets go behind her at 264 ms."""
    right, left = "right", "left"

    def stand(weight, drop, lean, turn, rh, lh, *, rear_toe=-9., rear_lift=0., **kw):
        return kit.braced(front=.30, rear=-.30, spread=.09, weight=weight, drop=drop, lean=lean, side=turn,
                          head=(-.6 * lean, 0), front_toe=6, rear_toe=rear_toe, rear_lift=rear_lift,
                          rh=kit.hand(right, *rh, pole=(.5, .7, -.4)), lh=kit.hand(left, *lh, pole=(.5, .7, -.4)), **kw)

    guard = stand(.46, .085, 7, 0, (.40, .02, .17), (.20, -.15, .23))
    # The lead palm is out and open, and the rear one waits under it.
    meet = stand(.36, .11, -3, -6, (.80, -.22, .08), (.46, .24, .10), open_right=1., open_left=1.)
    take = stand(.44, .13, 1, -2, (.66, -.10, .10), (.56, .12, .06), open_right=1., open_left=1.)
    lead = stand(.60, .145, 4, 10, (.18, .12, .34), (.34, .10, .22), rear_toe=4., rear_lift=.03, open_right=1., open_left=1.)
    past = stand(.66, .13, -5, 16, (-.72, .04, .30), (-.46, .18, .36), rear_toe=14., rear_lift=.045,
                 open_right=1., open_left=1., vis="e")
    settle = stand(.55, .10, 3, 5, (.10, .18, .30), (.06, .10, .30), rear_toe=0., rear_lift=.012)

    hold = stand(.50, .09, 9, 0, (.72, .20, .10), (.68, .26, .02))
    draw = stand(.36, .15, -6, -9, (.34, .30, .18), (.30, .36, .14), rear_toe=-16.)
    under = stand(.62, .19, 12, 8, (.20, -.06, .36), (.26, .02, .30), rear_toe=8., rear_lift=.035, face="angry")
    cast = stand(.70, .12, -14, 18, (-.86, -.20, .22), (-.74, -.06, .34), rear_toe=18., rear_lift=.05, face="angry", vis="a")
    spent = stand(.68, .14, -9, 15, (-.60, .34, .30), (-.50, .40, .36), rear_toe=14., rear_lift=.04)
    return {
        "fia_redirect": attack_clip("fia_redirect", 14, 40, [
            (0, guard), (1, meet), (4, take), (6, lead), (8, past), (9, past), (11, settle), (13, guard)], "special"),
        "fia_turn_throw": attack_clip("fia_turn_throw", 14, 33, [
            (0, hold), (3, draw), (4, draw), (6, under), (8, cast), (9, cast), (10, spent), (12, settle), (13, guard)], "grab"),
    }


def ground_roll(kit, name, direction):
    right, left = "right", "left"
    forward = direction > 0
    load = kit.crouch(
        .18, lean=23 * direction, head=(15, 0), face="determined",
        rh=kit.hand(right, .60 if forward else .43, -.14 if forward else -.30, .20),
        lh=kit.hand(left, .52 if forward else .37, .10 if forward else -.19, .24),
        rf=kit.foot(right, .16 * direction, out=.07),
        lf=kit.foot(left, -.12 * direction, out=.08),
        open_right=1., open_left=1.,
    )
    reach = kit.air(
        spin=43 * direction, lean=22 * direction, head=(31, 0), face="determined",
        rh=kit.hand(right, .59 if forward else .25, -.56 if forward else -.53, .20),
        lh=kit.hand(left, .47 if forward else .23, -.39 if forward else -.43, .24),
        rf=kit.bfoot(right, .08, .40, .07, toe=25),
        lf=kit.bfoot(left, -.19, .65, .09, toe=28),
        open_right=1., open_left=1.,
    )
    brace = kit.air(
        spin=85 * direction, lean=28 if forward else 31, head=(47, 0), face="determined",
        rh=kit.hand(right, .70 if forward else -.23, -.39 if forward else -.56, .16),
        lh=kit.hand(left, .58 if forward else -.11, -.37 if forward else -.35, .22),
        rf=kit.bfoot(right, .16, .31, .07, toe=21),
        lf=kit.bfoot(left, .05, .43, .09, toe=19),
        open_right=1., open_left=1.,
    )
    shoulder = kit.air(
        spin=149 if forward else -126, lean=59, head=(55, 0), face="determined",
        rh=kit.hand(right, -.12 if forward else .17, -.64 if forward else -.29, .24),
        lh=kit.hand(left, .04 if forward else .23, -.46 if forward else -.19, .29),
        rf=kit.bfoot(right, .24, .25, .07, toe=20),
        lf=kit.bfoot(left, .19, .33, .09, toe=14),
        open_right=.85, open_left=.85,
    )
    back = replace(
        shoulder, spin=215 if forward else -225, lean=56, head=(43, 0),
        hands={right: kit.hand(right, .05 if forward else .21, -.50 if forward else -.54, .25),
               left: kit.hand(left, .16, -.39 if forward else -.38, .27)},
        feet={right: kit.bfoot(right, .13, .27, .07, toe=25),
              left: kit.bfoot(left, .07, .34, .10, toe=18)},
    )
    release = replace(
        back, spin=260 * direction, lean=39, head=(27, 0),
        hands={right: kit.hand(right, .42 if forward else .31, -.09 if forward else -.36, .28),
               left: kit.hand(left, .33 if forward else .22, -.04 if forward else -.19, .30)},
        feet={right: kit.bfoot(right, .29, .43, .07, toe=19),
              left: kit.bfoot(left, .10, .39, .10, toe=20)},
    )
    step = kit.air(
        spin=301 * direction, lean=22, head=(12, 0), face="determined",
        rh=kit.hand(right, .49, .33 if forward else .17, .22),
        lh=kit.hand(left, .19 if forward else .38, .54 if forward else .10, .28),
        rf=kit.bfoot(right, .45 if forward else -.12, .61, .07, toe=8),
        lf=kit.bfoot(left, .14, .45, .10, toe=22),
    )
    settle = kit.crouch(
        .14, spin=360 * direction, lean=15 * direction, head=(-4, 0),
        rf=kit.foot(right, .15 * direction, out=.07),
        lf=kit.foot(left, -.10 * direction, out=.08), face="determined",
    )
    return attack_clip(name, 12, 40, [
        (0, kit.stand()), (2, load), (3, reach), (4, brace), (5, shoulder), (6, back),
        (7, release), (8, step), (9, settle), (11, kit.stand(spin=360 * direction)),
    ], category="defense")


def fighter_library(fig):
    clips = build_library(fig, walk_stride=0.871, run_stride_scale=1.15)
    kit = Kit(fig)
    clips.update(aerial_clips(kit))
    clips.update({row: ground_roll(kit, row, direction)
                  for row, direction in zip(GROUND_ROLL_ROWS, (1, -1))})
    squat = clips["jump_squat"]
    load, swing = (pose for _, pose in squat.keys[1:])
    clips["jump_squat"] = replace(squat, ms=16, keys=[(0., load), (.5, load), (1., swing)])
    right, left = "right", "left"
    # Small, direct blow with a planted base and a visible return to guard.
    # Tap Check: active 66.7--116.7 ms. 8 x 31 ms, contact on frame 2 (62 ms).
    rear_guard = kit.hand(left, 0.20, -0.15, 0.23, pole=(.65,.4,-.4))
    jab_feet = dict(front=.28, rear=-.30, spread=.075, front_toe=4, rear_toe=-9)
    def jab(**kw):
        return kit.braced(**jab_feet, lh=rear_guard, **kw)
    guard = jab(weight=.46, drop=.085, lean=7, head=(-5,0), rh=kit.hand(right,.40,.02,.17), face='determined')
    jab_load = jab(weight=.32, drop=.095, lean=-4, side=-3, head=(1,0),
                   rh=kit.hand(right,-.10,.22,.24,pole=(.7,.5,-.25)), face='determined')
    jab_contact = jab(weight=.68, drop=.075, lean=17, side=5, head=(-11,0),
                      rh=kit.hand(right,.96,-.42,.055,pole=(.35,.6,-.4),wrist=0), face='angry',vis='e')
    jab_follow = jab(weight=.72, drop=.08, lean=19, side=4, head=(-10,0),
                     rh=kit.hand(right,.94,-.35,.07,pole=(.35,.6,-.4),wrist=3),face='determined')
    jab_recoil = jab(weight=.58, drop=.09, lean=9, head=(-6,0),rh=kit.hand(right,.52,.04,.16),face='determined')
    clips['jab'] = attack_clip('jab',8,31,[(0,guard),(1,jab_load),(2,jab_contact),(3,jab_follow),(4,jab_recoil),(6,guard),(7,guard)])

    # Press Brake: the held load is visible at the authored charge point
    # (166.7 ms); the striking hand reaches extension at 231 ms, before
    # the 233.3 ms active edge. Both ankles stay on the same base.
    heavy_feet = dict(front=.36,rear=-.38,spread=.09,front_toe=8,rear_toe=-13)
    def heavy(**kw):return kit.braced(**heavy_feet,**kw)
    heavy_guard=heavy(weight=.46,drop=.085,lean=7,head=(-5,0),rh=kit.hand(right,.38,.04,.16),lh=rear_guard,face='determined')
    smash_load=heavy(weight=.21,drop=.145,lean=-16,side=-6,head=(8,0),
                     rh=kit.hand(right,-.32,.55,.27,pole=(.65,.65,-.25),wrist=-10),
                     lh=kit.hand(left,.56,-.14,.12,pole=(.5,.6,-.3)),face='angry',vis='e')
    smash_drive=heavy(weight=.46,drop=.115,lean=5,side=1,head=(-3,0),
                      rh=kit.hand(right,.48,.28,.18,pole=(.65,.65,-.25)),lh=rear_guard,face='angry')
    smash_hit=heavy(weight=.79,drop=.105,lean=23,side=7,head=(-15,0),
                    rh=kit.hand(right,.88,-.47,.035,pole=(.65,.65,-.25),wrist=-3),
                    lh=kit.hand(left,.12,-.11,.24,pole=(.55,.5,-.3)),face='angry',vis='a')
    smash_follow=heavy(weight=.81,drop=.13,lean=28,side=6,head=(-14,0),
                       rh=kit.hand(right,.91,-.40,.065,pole=(.65,.65,-.25)),lh=rear_guard,face='angry',vis='e')
    smash_recoil=heavy(weight=.64,drop=.14,lean=19,head=(-11,0),rh=kit.hand(right,.52,.13,.16),lh=rear_guard,face='determined')
    clips['smash_forward']=attack_clip('smash_forward',15,33,
        [(0,heavy_guard),(3,smash_load),(5,smash_load),(6,smash_drive),(7,smash_hit),(8,smash_hit),(9,smash_follow),(11,smash_recoil),(14,heavy_guard)],'smash')

    # Bench Test: a low, deliberate one-fisted energy punch. The free palm
    # gathers near the striking fist, then pulls back to counterbalance.
    # Active 233.3--300 ms; the release is frame 7 of 20 x 33 ms.
    bench_guard=heavy(weight=.44,drop=.11,lean=9,head=(-4,0),
                      rh=kit.hand(right,.23,.34,.12),lh=kit.hand(left,.37,.24,.02),face='determined')
    bench_gather=heavy(weight=.28,drop=.17,lean=-7,side=-4,head=(6,0),
                       rh=kit.hand(right,-.03,.44,.10,pole=(.7,.55,-.4)),
                       lh=kit.hand(left,.16,.35,.02,pole=(.55,.5,-.5)),open_left=1.,face='determined')
    bench_drive=heavy(weight=.49,drop=.13,lean=10,side=1,head=(-5,0),
                      rh=kit.hand(right,.48,.22,.12,pole=(.5,.7,-.35)),lh=kit.hand(left,.20,-.07,.23),face='angry')
    bench_hit=heavy(weight=.80,drop=.15,lean=25,side=5,head=(-14,0),
                    rh=kit.hand(right,.93,-.04,.035,pole=(.3,.8,-.2),wrist=3),
                    lh=kit.hand(left,.02,.55,.26,pole=(.5,.75,-.5)),face='angry',vis='a')
    bench_follow=heavy(weight=.82,drop=.16,lean=28,side=4,head=(-16,0),
                       rh=kit.hand(right,.91,.04,.04),lh=kit.hand(left,-.02,.58,.27,pole=(.5,.75,-.5)),face='angry',vis='e')
    bench_recover=heavy(weight=.62,drop=.13,lean=15,head=(-8,0),
                        rh=kit.hand(right,.50,.24,.17),lh=rear_guard,face='determined')
    clips['special']=attack_clip('special',20,33,
        [(0,bench_guard),(3,bench_gather),(5,bench_gather),(6,bench_drive),(7,bench_hit),(8,bench_hit),(9,bench_follow),(11,bench_follow),(14,bench_recover),(19,bench_guard)],'special')

    pin_load = kit.braced(front=0.29, rear=-0.31, weight=0.32, drop=0.12,
                          rh=kit.hand(right, 0.18, 0.22, 0.18), lh=rear_guard)
    pin_contact = kit.braced(front=0.29, rear=-0.31, weight=0.68, drop=0.08, lean=16,
                             rh=kit.hand(right, 0.87, 0.16, 0.04, wrist=-26), lh=rear_guard)
    pin_follow = kit.braced(front=0.29, rear=-0.31, weight=0.71, drop=0.065, lean=18,
                            rh=kit.hand(right, 0.88, 0.11, 0.04, wrist=-29), lh=rear_guard)
    clips["fia_set_pin"] = Clip(
        "fia_set_pin", 8, 35, False,
        strike_keys(guard, pin_load, pin_contact, pin_follow,
                    phases=(0.15, 2/7, 4/7), recoil=(5/7, jab_load)), category="attack",
    )

    hover = kit.air(lean=7, rh=kit.hand(right, 0.35, 0.26), lh=rear_guard)
    # Rising Palm (83--183 ms) and Lift Check (83--200 ms) have
    # two independently authored active heights. Reach the lower volume
    # at its first edge and the overhead volume at the second edge.
    palm_feet = dict(front=.28, rear=-.30, spread=.075, front_toe=5, rear_toe=-9)
    palm_load = kit.braced(**palm_feet, weight=.34, drop=.15, lean=12,
        rh=kit.hand(right,.18,.46,.19,pole=(.55,.6,-.3)),lh=rear_guard,face='determined')
    palm_low = kit.braced(**palm_feet, weight=.58, drop=.09, lean=6, head=(-3,0),
        rh=kit.hand(right,.77,-.12,.08,pole=(.55,.65,-.3),wrist=-12),
        lh=rear_guard,open_right=1.,face='angry',vis='e')
    palm_high = kit.braced(**palm_feet, weight=.68, drop=.035, lean=-8, head=(-5,0),
        rh=kit.hand(right,.39,-.86,.08,pole=(.55,.65,-.3),wrist=-15),
        lh=kit.hand(left,.19,.22,.24),open_right=1.,face='angry',vis='e')
    palm_follow = kit.braced(**palm_feet, weight=.61, drop=.07, lean=-11, head=(-3,0),
        rh=kit.hand(right,.24,-.86,.15,pole=(.55,.65,-.3),wrist=-8),
        lh=rear_guard,open_right=1.,face='determined')
    palm_recover = kit.braced(**palm_feet, weight=.52, drop=.085, lean=3,
        rh=kit.hand(right,.43,-.14,.18,pole=(.55,.65,-.3)),lh=rear_guard,face='determined')
    clips['fia_rising_palm']=attack_clip('fia_rising_palm',12,26,
        [(0,guard),(2,palm_load),(3,palm_low),(4,palm_high),(6,palm_high),
         (7,palm_follow),(9,palm_recover),(11,guard)])

    lift_load=kit.air(lean=12,head=(-4,0),rh=kit.hand(right,.16,.44,.23,pole=(.55,.65,-.3)),
        lh=rear_guard,rf=kit.bfoot(right,.37,.36),lf=kit.bfoot(left,-.16,.56),face='determined')
    lift_low=kit.air(lean=1,head=(-3,0),rh=kit.hand(right,.74,-.19,.08,pole=(.55,.65,-.3),wrist=-13),
        lh=rear_guard,rf=kit.bfoot(right,.25,.47),lf=kit.bfoot(left,-.27,.72),open_right=1.,face='angry')
    lift_high=kit.air(lean=-14,head=(-7,0),rh=kit.hand(right,.29,-.92,.085,pole=(.55,.65,-.3),wrist=-12),
        lh=kit.hand(left,.12,.38,.26),rf=kit.bfoot(right,.22,.42),lf=kit.bfoot(left,-.40,.82),
        open_right=1.,face='angry',vis='e')
    lift_follow=kit.air(lean=-9,head=(-5,0),rh=kit.hand(right,.25,-.76,.15,pole=(.55,.65,-.3)),
        lh=rear_guard,rf=kit.bfoot(right,.22,.53),lf=kit.bfoot(left,-.26,.70),open_right=1.)
    lift_recover=kit.air(lean=2,rh=kit.hand(right,.40,-.08,.18,pole=(.55,.65,-.3)),lh=rear_guard)
    clips['air_up']=attack_clip('air_up',13,26,
        [(0,hover),(2,lift_load),(3,lift_low),(5,lift_high),(7,lift_high),(8,lift_follow),(10,lift_recover),(12,hover)],'aerial')

    # Flywheel: fast symmetrical threat with a deliberate asymmetry in
    # the counterbalancing arms. The heel split appears at 44 ms, remains
    # extended through the late hit, and folds only after 233.3 ms.
    tuck=kit.air(lean=18,head=(-9,0),rh=kit.hand(right,.22,.18,.23),lh=kit.hand(left,.10,.32,.28),
                 rf=kit.bfoot(right,.25,.29,toe=-12),lf=kit.bfoot(left,-.02,.39,toe=14),face='determined')
    split=kit.air(lean=-4,head=(1,0),rh=kit.hand(right,.62,-.20,.28,pole=(.5,.4,-.6)),
                  lh=kit.hand(left,-.55,.16,.30,pole=(.55,.4,-.6)),
                  rf=kit.bfoot(right,.96,.22,toe=-12),lf=kit.bfoot(left,-.94,.25,toe=18),face='angry',vis='e')
    hold=kit.air(lean=1,head=(-4,0),rh=kit.hand(right,.47,-.05,.30),lh=kit.hand(left,-.42,.50,.30,pole=(.55,.75,-.4)),
                 rf=kit.bfoot(right,.87,.27,toe=-9),lf=kit.bfoot(left,-.83,.30,toe=20),face='determined')
    fold=kit.air(lean=9,head=(-4,0),rh=kit.hand(right,.30,.18,.24),lh=rear_guard,
                 rf=kit.bfoot(right,.35,.44),lf=kit.bfoot(left,-.22,.56))
    clips['air_neutral']=attack_clip('air_neutral',15,22,
        [(0,hover),(1,tuck),(2,split),(4,split),(5,hold),(10,hold),(11,fold),(14,hover)],'aerial')
    load = kit.air(lean=-7, rh=kit.hand(right, -0.08, 0.08, 0.26), lh=rear_guard,
                   rf=kit.bfoot(right, 0.48, 0.27, toe=-18), lf=kit.bfoot(left, -0.15, 0.76))
    contact = kit.air(lean=21, rh=kit.hand(right, 0.92, 0.40, 0.04, wrist=-12), lh=rear_guard,
                      rf=kit.bfoot(right, 0.19, 0.44), lf=kit.bfoot(left, -0.43, 0.65, toe=25),
                      face="determined")
    follow = kit.air(lean=27, rh=kit.hand(right, 0.93, 0.49, 0.04), lh=rear_guard,
                     rf=kit.bfoot(right, 0.09, 0.52), lf=kit.bfoot(left, -0.46, 0.59, toe=23))
    retreat = kit.air(lean=9, rh=kit.hand(right, 0.44, 0.33), lh=rear_guard,
                      rf=kit.bfoot(right, 0.17, 0.62), lf=kit.bfoot(left, -0.11, 0.68))
    clips["air_forward"] = Clip(
        "air_forward", 10, 43, False,
        strike_keys(hover, load, contact, follow,
                    phases=(0.14, 3/9, 5/9), recoil=(7/9, retreat)), category="attack",
    )

    # Backstop: drive the heel behind her instead of starting the hit
    # while the leg is still tucked. Maintain a clear bent support knee.
    back_load=kit.air(lean=14,head=(-8,0),rh=kit.hand(right,.39,-.07,.23),
        lh=kit.hand(left,.12,.25,.30),rf=kit.bfoot(right,.42,.31,toe=-15),
        lf=kit.bfoot(left,.16,.65,toe=-6),face='determined')
    back_drive=kit.air(lean=22,head=(-3,0),rh=kit.hand(right,.54,.03,.25),
        lh=kit.hand(left,.12,.28,.26),rf=kit.bfoot(right,-.38,.51,toe=13),
        lf=kit.bfoot(left,.34,.39),face='angry')
    back_hit=kit.air(lean=33,head=(7,0),rh=kit.hand(right,.61,-.06,.22),
        lh=kit.hand(left,.26,.34,.32),rf=kit.bfoot(right,-.98,.13,toe=15),
        lf=kit.bfoot(left,.42,.34,toe=-10),face='angry',vis='e')
    back_hold=kit.air(lean=30,head=(5,0),rh=kit.hand(right,.55,.02,.24),
        lh=kit.hand(left,.19,.30,.31),rf=kit.bfoot(right,-.94,.16,toe=15),
        lf=kit.bfoot(left,.39,.42),face='determined')
    back_fold=kit.air(lean=17,head=(-5,0),rh=kit.hand(right,.40,.13,.22),lh=rear_guard,
        rf=kit.bfoot(right,-.47,.48,toe=12),lf=kit.bfoot(left,.18,.58))
    clips['air_back']=attack_clip('air_back',15,25,
        [(0,hover),(2,back_load),(4,back_drive),(5,back_hit),(8,back_hit),(9,back_hold),(10,back_hold),(12,back_fold),(14,hover)],'aerial')

    # Drop Stamp and the longer body-drop special share a physical stomp
    # but not a clock. The heel must be extended for each active window.
    drop_guard=kit.air(lean=6,head=(-3,0),rh=kit.hand(right,.42,.18,.23,pole=(.6,.65,-.35)),
        lh=kit.hand(left,.17,.30,.26,pole=(.6,.65,-.35)),
        rf=kit.bfoot(right,.26,.54),lf=kit.bfoot(left,-.15,.72),face='determined')
    def stamp(lean, head, fwd, down, rf, lf, face='determined',vis='rest'):
        # Keep both arms in the same bend hemisphere. Crossing a projected
        # forearm singularity can cause the exporter to subdivide this clip
        # until its minimum frame duration stretches past the move clock.
        return kit.air(lean=lean,head=(head,0),rh=kit.hand(right,fwd,down,.23,pole=(.6,.65,-.35)),
            lh=kit.hand(left,.17,.30,.26,pole=(.6,.65,-.35)),rf=rf,lf=lf,face=face,vis=vis)
    drop_load=stamp(-8,6,.43,.12,kit.bfoot(right,.50,.24,toe=-20),
        kit.bfoot(left,.05,.42,toe=8))
    drop_drive=stamp(3,7,.44,.18,kit.bfoot(right,.27,.75,toe=-15),
        kit.bfoot(left,-.21,.60,toe=8),'angry')
    drop_hit=stamp(10,11,.46,.25,kit.bfoot(right,.09,.99,toe=-12),
        kit.bfoot(left,-.25,.85,toe=12),'angry','e')
    drop_follow=stamp(13,8,.43,.27,kit.bfoot(right,.13,.93,toe=-10),
        kit.bfoot(left,-.29,.78,toe=12))
    drop_fold=stamp(8,2,.40,.23,kit.bfoot(right,.30,.55),kit.bfoot(left,-.10,.64))
    clips['air_down']=attack_clip('air_down',17,25,
        [(0,drop_guard),(3,drop_load),(5,drop_drive),(7,drop_hit),(9,drop_hit),(10,drop_follow),(13,drop_fold),(16,drop_guard)],'aerial')
    clips['fia_body_drop']=attack_clip('fia_body_drop',20,32,
        [(0,drop_guard),(2,drop_load),(4,drop_drive),(5,drop_hit),(9,drop_hit),(10,drop_follow),
         (13,drop_fold),(19,drop_guard)],'special')

    # Kickstart: 116.7 ms impulse and jet. Make the push-off leg straight
    # on the previous published frame, then settle gradually into freefall.
    launch_load=kit.air(lean=18,head=(-6,0),rh=kit.hand(right,.37,.22,.20),
        lh=kit.hand(left,.12,.35,.24),rf=kit.bfoot(right,.34,.28,toe=-20),
        lf=kit.bfoot(left,-.13,.34,toe=12),face='determined')
    launch_drive=kit.air(lean=0,head=(-8,0),rh=kit.hand(right,.38,.05,.17),
        lh=kit.hand(left,-.04,.38,.24),rf=kit.bfoot(right,.12,.71,toe=18),
        lf=kit.bfoot(left,-.18,.69,toe=18),face='angry')
    launch_hit=kit.air(lean=-16,head=(-10,0),rh=kit.hand(right,.38,-.27,.20),
        lh=kit.hand(left,-.15,.43,.25),rf=kit.bfoot(right,.05,.98,toe=24),
        lf=kit.bfoot(left,-.20,.94,toe=21),face='angry',vis='e')
    launch_follow=kit.air(lean=-10,head=(-5,0),rh=kit.hand(right,.32,-.16,.23),
        lh=kit.hand(left,-.18,.42,.26),rf=kit.bfoot(right,.07,.89,toe=15),
        lf=kit.bfoot(left,-.23,.87,toe=17),face='determined')
    launch_float=kit.air(lean=1,head=(-3,0),rh=kit.hand(right,.35,.14,.25),lh=rear_guard,
        rf=kit.bfoot(right,.21,.64),lf=kit.bfoot(left,-.21,.77))
    clips['fia_lift']=attack_clip('fia_lift',16,31,
        [(0,hover),(1,launch_load),(2,launch_drive),(3,launch_hit),(5,launch_hit),
         (6,launch_follow),(10,launch_float),(15,hover)],'ability')
    # Match the shared dash's ten frames to its 400 ms move.
    clips['dash_attack']=replace(clips['dash_attack'],ms=40)
    down_ready,down_load,down_hit,down_follow,down_end = [p for _,p in clips['attack_down'].keys]
    # Keep both feet in place. Turn over the lead foot as the hand sweeps
    # through the close contact at 83 ms and the far contact at 117 ms.
    def sweep(weight, drop, lean, turn, reach, down, depth, rear_toe, rear_lift):
        return kit.braced(front=.30, rear=-.30, spread=.09, weight=weight,
            drop=drop, lean=lean, side=turn, head=(-.65*lean, 0),
            front_toe=8, rear_toe=rear_toe, rear_lift=rear_lift,
            rh=kit.hand(right, reach, down, depth, pole=(.62,.53,-.39), wrist=-14),
            lh=kit.hand(left, .48, .50, .14, pole=(.10,1.,-.50)),
            open_right=1., face='determined')

    sweep_load = sweep(.27, .13, -10, -13, -.27, .20, .25, -19, 0.)
    sweep_close = sweep(.55, .16, 13, 4, .43, .61, .32, -4, .03)
    sweep_turn = sweep(.67, .15, 17, 10, .68, .58, .22, 6, .04)
    sweep_far = sweep(.76, .14, 20, 14, .90, .52, .06, 14, .05)
    sweep_exit = sweep(.77, .13, 13, 15, .53, .30, -.23, 18, .045)
    sweep_recover = sweep(.57, .10, 8, 3, .35, .10, .05, -4, .01)
    clips['attack_down'] = attack_clip('attack_down', 12, 24, [
        (0, guard), (2, sweep_load), (3, sweep_close), (4, sweep_turn), (5, sweep_far),
        (6, sweep_far), (8, sweep_exit), (10, sweep_recover), (11, guard),
    ])

    clips['fia_collar']=attack_clip('fia_collar',16,33,
        [(0,down_ready),(1,down_load),(3,down_hit),(5,down_hit),(7,down_follow),(10,down_follow),(15,down_end)],'special')
    clips["fia_dragon_dash"] = dragon_dash(kit)
    clips.update(turning_techniques(kit))
    # Kickstand: the existing double-handed slam must reach its low
    # release before the 200 ms ground-collapse event.
    ready,load,hit,follow,end = [p for _,p in clips['smash_down'].keys]
    clips['smash_down']=attack_clip('smash_down',20,32,
        [(0,ready),(3,load),(4,load),(6,hit),(8,hit),(10,follow),(19,end)],'smash')
    return clips
