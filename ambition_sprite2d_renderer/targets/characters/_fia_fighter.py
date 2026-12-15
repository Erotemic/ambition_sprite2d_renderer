"""Shared combat choreography for every Fia form."""

from ...chargen.motion import Clip, Kit, build_library, rising_palm, split_kick, strike_keys


# Author at actual published frame landmarks: a non-looping clip samples
# key phase i/(n-1), while the displayed frame starts at i*ms.
def attack_clip(name, frames, ms, keys, category="attack"):
    if keys[0][0] != 0 or keys[-1][0] != frames - 1:
        raise ValueError(f"{name}: first and last pose must be present")
    return Clip(name, frames, ms, False, [(i/(frames-1), p) for i,p in keys], category=category)

FIGHTER_ROWS = (
    "air_forward", "air_back", "air_up", "air_down", "dash_attack",
    "smash_forward", "smash_up", "smash_down", "grab", "pummel",
    "throw_forward", "throw_back", "throw_up", "throw_down", "taunt",
    "hit_high", "hit_mid", "hit_low", "hit_air", "launch_up",
    "launch_horizontal", "launch_down", "land_light", "land_hard",
    "land_recovery", "air_dodge", "spot_dodge", "roll", "roll_back",
    "prone_face_up", "prone_face_down", "getup", "getup_roll", "getup_attack",
    "fia_lift", "fia_set_pin", "fia_rising_palm",
)


def fighter_library(fig):
    clips = build_library(fig, walk_stride_scale=3.35, run_stride_scale=1.15)
    kit = Kit(fig)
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
                    lh=kit.hand(left,-.15,.19,.24,pole=(.65,.45,-.4)),face='angry',vis='a')
    bench_follow=heavy(weight=.82,drop=.16,lean=28,side=4,head=(-16,0),
                       rh=kit.hand(right,.91,.04,.04),lh=kit.hand(left,-.20,.23,.27),face='angry',vis='e')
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
    clips["fia_rising_palm"] = rising_palm(
        kit, "fia_rising_palm", guard, airborne=False, reach=0.43, phases=(0.18, 0.41, 0.57),
    )
    clips["air_up"] = rising_palm(
        kit, "air_up", hover, airborne=True, reach=0.37, phases=(0.17, 0.40, 0.60),
    )
    # Flywheel: fast symmetrical threat with a deliberate asymmetry in
    # the counterbalancing arms. The heel split appears at 44 ms, remains
    # extended through the late hit, and folds only after 233.3 ms.
    tuck=kit.air(lean=18,head=(-9,0),rh=kit.hand(right,.22,.18,.23),lh=kit.hand(left,.10,.32,.28),
                 rf=kit.bfoot(right,.25,.29,toe=-12),lf=kit.bfoot(left,-.02,.39,toe=14),face='determined')
    split=kit.air(lean=-4,head=(1,0),rh=kit.hand(right,.62,-.20,.28,pole=(.5,.4,-.6)),
                  lh=kit.hand(left,-.55,.16,.30,pole=(.55,.4,-.6)),
                  rf=kit.bfoot(right,.96,.22,toe=-12),lf=kit.bfoot(left,-.94,.25,toe=18),face='angry',vis='e')
    hold=kit.air(lean=1,head=(-4,0),rh=kit.hand(right,.47,-.05,.30),lh=kit.hand(left,-.45,.22,.30),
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
        "air_forward", 10, 46, False,
        strike_keys(hover, load, contact, follow,
                    phases=(0.14, 3/9, 5/9), recoil=(7/9, retreat)), category="attack",
    )

    load = kit.air(lean=23, rf=kit.bfoot(right, 0.30, 0.36, toe=-28),
                   lf=kit.bfoot(left, -0.22, 0.40, toe=18),
                   rh=kit.hand(right, 0.37, 0.36), lh=kit.hand(left, 0.13, 0.48))
    thrust = kit.air(lean=-17, head=(-17, 0),
                     rf=kit.bfoot(right, 0.02, 0.94, toe=30), lf=kit.bfoot(left, -0.26, 0.90, toe=27),
                     rh=kit.hand(right, 0.32, -0.14), lh=kit.hand(left, -0.11, 0.44))
    clips["fia_lift"] = Clip("fia_lift", 9, 56, False,
                            [(0.0, hover), (0.18, load), (0.33, thrust), (0.58, retreat), (1.0, hover)],
                            category="ability")
    return clips
