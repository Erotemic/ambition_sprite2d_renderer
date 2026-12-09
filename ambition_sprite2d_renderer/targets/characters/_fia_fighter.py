"""Combat poses for Fia's ordinary body."""

from ...chargen.motion import Clip, Kit, build_library, rising_palm, split_kick, strike_keys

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
    rear_guard = kit.hand(left, 0.20, -0.11, 0.22)
    guard = kit.braced(front=0.23, rear=-0.27, weight=0.44, drop=0.08,
                       rh=kit.hand(right, 0.36, 0.10), lh=rear_guard, face="determined")
    jab_load = kit.braced(front=0.23, rear=-0.27, weight=0.36, drop=0.09,
                          rh=kit.hand(right, 0.15, 0.16, 0.18), lh=rear_guard)
    jab_contact = kit.braced(front=0.23, rear=-0.27, weight=0.64, drop=0.075, lean=14,
                             rh=kit.hand(right, 0.80, 0.13, 0.05, wrist=-18), lh=rear_guard)
    jab_follow = kit.braced(front=0.23, rear=-0.27, weight=0.66, drop=0.10, lean=17,
                            rh=kit.hand(right, 0.77, 0.24, 0.06, wrist=-8), lh=rear_guard)
    clips["jab"] = Clip("jab", 8, 34, False,
                        strike_keys(guard, jab_load, jab_contact, jab_follow,
                                    phases=(0.16, 2/7, 0.46), recoil=(0.71, jab_load)),
                        category="attack")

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
    clips["air_neutral"] = split_kick(kit, "air_neutral", hover, phases=(0.10, 0.20, 0.62), frames=9, ms=37)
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
