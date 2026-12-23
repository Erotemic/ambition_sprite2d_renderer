"""Alice's motion: her own clips on the character generator's pose kit.

The motion library (``chargen.motion.build_library``) moves any generated
body. Alice is a fighter with a range pole, so the rows she fights in are her
own: the pole points along every thrust and sweep (``Kit.hand(item=)``), her
far fist closes on it for a two-handed blow (``two_hand``), and each strike
keys its effects (``fx.*``) for ``alice_v2.py`` to draw. Every other row (a
roll, a ledge, a ladder, a hit) is the library's, with her pole in her fist.

Her moves follow ``game/ambition_content/assets/data/movesets/alice.ron``:
she sends, so her kit is reach and recovery. A strike has a short wind-up,
a fast contact and a follow-through past the target; contact sits near the
part of the clip where the move's hitbox is active.

Channels a key may name (``Kit.pose(**extra)``):

* ``prop.staff`` (1: the pole in her right fist; 0: it is put away) and
  ``prop.letter`` (1: a sealed letter in her left fist);
* ``fx.trail``, ``fx.spark``, ``fx.shield``, ``fx.blink``, ``fx.charge``,
  ``fx.cast``, ``fx.aim``, ``fx.dart``, ``fx.speed``, ``fx.dust``,
  ``fx.whirl``, ``fx.compass``, ``fx.pin``, ``fx.key``, ``fx.burst``,
  ``fx.letter``: effect strengths.

``ROWS`` is the sheet: every row the first Alice sheet published (so the
game finds each one by name), then the rows her moveset asks for that the
first sheet did not have (``jab``, the smashes, her specials, the grab).
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Dict, List, Sequence, Tuple

from ...chargen.motion import Clip, Kit, build_library, running_poses, strike_keys
from ...chargen.combat_turn import with_combat_turns
from ...chargen.pose3d import Pose
from ._alice_v2_contacts import with_contacts

R, L = "right", "left"
#: How far (cm) along the pole her far fist closes, for a two-handed grip.
TWO = 24.0

#: The rows of the first Alice sheet, in its order.
CONTRACT_ROWS: Tuple[str, ...] = (
    "idle", "walk", "run", "jump", "fall", "slash", "hit", "death", "blink_out", "blink_in", "dash", "crouch", "wall_slide",
    "wall_jump", "ledge_grab", "climb", "swim", "interact", "talk", "block", "land", "roll", "slide", "crouch_walk", "pickup",
    "throw", "aim", "shoot", "charge", "cast", "celebrate", "sit", "sleep", "hover", "stomp", "dash_startup", "land_hard",
    "land_recovery", "wall_grab", "ledge_climb", "ledge_getup", "ledge_roll", "ledge_getup_attack", "float_glide",
    "attack_side", "attack_up", "attack_down", "air_neutral", "air_forward", "air_back", "air_down", "air_up", "idle_front",
    "idle_side",
)
#: The rows her moveset names that the first sheet had not (it fell back).
MOVESET_ROWS: Tuple[str, ...] = (
    "jab", "dash_attack", "smash_forward", "smash_up", "smash_down", "taunt", "one_time_pad", "key_exchange", "elliptic_curve",
    "hash_collision", "collision_dive", "grab", "grab_dash", "grab_hold", "grab_release", "pummel", "throw_forward", "throw_back", "throw_up", "throw_down",
)
#: The library's rows a fighter is drawn in when she is hit, thrown, on the
#: floor, getting up, stopping or turning (the game's reaction vocabulary,
#: `body_state_clip`). Posed by the library with her pole in her fist.
FIGHTER_ROWS: Tuple[str, ...] = (
    "fight_idle", "fight_walk", "smash_charge",
    "smash_charge_forward", "smash_charge_up", "smash_charge_down",
    "hit_high", "hit_mid", "hit_low", "hit_air", "launch", "launch_up", "launch_horizontal", "launch_down", "meteor", "tumble",
    "knockdown", "prone", "prone_face_up", "prone_face_down", "prone_damage", "getup", "getup_roll", "getup_attack", "tech",
    "tech_roll", "wall_tech", "ceiling_tech", "ground_bounce", "splat", "grabbed", "grabbed_pummel", "grab_escape", "dizzy",
    "stumble", "run_stop", "walk_stop", "skid", "teeter", "teeter_start", "jump_squat", "double_jump", "land_light", "air_dodge",
    "spot_dodge", "roll_back", "shield_break_launch", "shield_break_fall", "shield_break_collapse", "shield_break_recover",
)
#: The turns, composed from her views (`chargen.sheets.COMPOSED`): through
#: the front, and through the back.
TURN_ROWS: Tuple[str, ...] = ("turnaround", "turn_away")
#: The rows her rigs solve.
SOLVED_ROWS: Tuple[str, ...] = CONTRACT_ROWS + MOVESET_ROWS + FIGHTER_ROWS
ROWS: Tuple[str, ...] = SOLVED_ROWS + TURN_ROWS

#: Rows in which the pole is put away (both hands are busy).
POLE_AWAY = (
    "grab", "grab_dash", "grab_hold", "grab_release", "pummel",
    "throw_forward", "throw_back", "throw_up", "throw_down",
    "grabbed", "grabbed_pummel", "grab_escape",
    "climb", "ledge_grab", "ledge_climb", "ledge_getup", "ledge_roll", "wall_grab", "wall_slide", "swim", "sleep")

#: An extra channel's value in a key that does not name it.
EXTRA_DEFAULTS = {"prop.staff": 1.0}


def _x(p: Pose, **ch: float) -> Pose:
    """``p`` with extra channels (``prop_staff`` names ``prop.staff``)."""
    return replace(p, extra={**p.extra, **{k.replace("_", ".", 1): float(v) for k, v in ch.items()}})


def _seq(name: str, frames: int, ms: int, loop: bool, keys: Sequence[Tuple[float, Pose]], view: str = "side", cat: str = "alice") -> Clip:
    """A clip whose keys all name the same extra channels: a channel one key
    names and another does not is that channel's default there, so a blend
    never fades the pole out by accident."""
    names = set()
    for _t, p in keys:
        names |= set(p.extra)
    filled = [(t, replace(p, extra={**{n: EXTRA_DEFAULTS.get(n, 0.0) for n in names}, **p.extra})) for t, p in keys]
    return Clip(name, frames, ms, loop, filled, view, cat)


def _cycle(poses: Sequence[Pose]) -> List[Tuple[float, Pose]]:
    n = len(poses)
    return [(i / n, p) for i, p in enumerate(poses)] + [(1.0, poses[0])]


def _even(poses: Sequence[Pose]) -> List[Tuple[float, Pose]]:
    n = len(poses)
    return [(i / max(1, n - 1), p) for i, p in enumerate(poses)]


def alice_library(fig) -> Dict[str, Clip]:
    """Every clip of her sheet: the library's (posed for a staff), with her
    own in place of the rows she fights and talks in."""
    lib = build_library(fig, "staff")
    k = Kit(fig)
    out: Dict[str, Clip] = dict(lib)

    def add(c: Clip) -> None:
        out[c.name] = c

    def pole(fwd, down, item, out_=0.06, two=TWO, pole_=(0.3, 0.6, -0.5), **kw):
        """Her right fist at (fwd, down) with the pole pointing ``item``."""
        return k.hand(R, fwd, down, out_, pole=pole_, item=item, two_hand=two, **kw)

    def carry(fwd, down, item, out_=0.2, **kw):
        return k.hand(R, fwd, down, out_, pole=(0.25, 0.2, -1.0), item=item, **kw)

    # ---- stance ------------------------------------------------------------------------------
    def ready(**kw) -> Pose:
        """Her guard: side on, knees soft, the pole held low and level like a
        spear in both hands, its point at the opponent's chest."""
        base = dict(root=(0.0, -0.035, 0.0), lean=7.0, head=(-3.0, 0.0), rh=pole(0.42, 0.62, 12.0),
                    lh=k.hand(L, 0.2, 0.7, 0.05, pole=(0.3, 0.6, -0.5)), rf=k.foot(R, 0.15, 0.0, 0.03), lf=k.foot(L, -0.15, 0.0, 0.03, toe=-6),
                    face="determined")
        base.update(kw)
        return k.pose(**base)

    def staff_stance(fwd=0.40, down=0.42, pitch=12.0, *, lean=8.0, two=TWO, out_=0.09,
                     pole_=(0.4, 0.65, -0.4), **kw) -> Pose:
        """Plant the feet with the shared braced stance; aim the pole along
        its intended sagittal pitch, independent of trunk lean. The weapon
        direction remains a trunk-space vector for the multiview solver.
        """
        base = dict(lean=lean, head=(-0.65 * lean, 0.0), front_toe=4.0, rear_toe=-8.0,
                    rh=pole(fwd, down, pitch + lean, out_=out_, two=two, pole_=pole_),
                    lh=k.hand(L, 0.18, 0.36, 0.12, pole=(0.4, 0.65, -0.4)))
        base.update(kw)
        return k.braced(**base)

    fight_guard = staff_stance()
    guard = ready()

    # Runtime combat idle/walk were missing from her published rows. Keep
    # the letter/courier idle for peaceful scenes; never draw her guard as a
    # fist-fighter with a vertical pole inadvertently following a wrist.
    add(_seq("fight_idle", 8, 110, True, _cycle([
        staff_stance(0.40 + 0.02 * math.cos(a), 0.42 + 0.018 * math.sin(a), 12 + 2 * math.sin(a),
                     weight=0.52 + 0.028 * math.cos(a), drop=0.065 + 0.004 * math.sin(a), lean=8 + math.sin(a),
                     front_toe=4 + 2 * math.sin(a), rear_toe=-8 - 3 * math.cos(a), rear_lift=max(0.0, 0.01 * math.cos(a)))
        for a in (0, math.pi/2, math.pi, 3*math.pi/2)]), cat="idle"))
    add(_seq("fight_walk", 8, 95, True, _cycle([
        staff_stance(0.42, 0.42, 10 + 2 * math.sin(a), lean=11,
                     front=0.24 + 0.05 * math.cos(a), rear=-0.24 - 0.05 * math.cos(a),
                     drop=0.065 - 0.006 * abs(math.sin(a)), weight=0.52 + 0.04 * math.sin(a),
                     front_lift=max(0.0, -math.sin(a))*0.065, rear_lift=max(0.0, math.sin(a))*0.065,
                     front_toe=5 + 4 * max(0.0, -math.sin(a)), rear_toe=-8 - 10 * max(0.0, math.sin(a)))
        for a in (math.tau*i/8 for i in range(8))]), cat="locomotion"))


    def at_ease(lean=0.0, dy=0.0, head=(0.0, 0.0), item=86.0, fwd=-0.08, **kw) -> Pose:
        """Standing easy, the pole upright in her right fist, at her side."""
        base = dict(root=(0.0, dy, 0.0), lean=lean, head=head, rh=carry(fwd, 0.74, item, 0.27))
        base.update(kw)
        return k.pose(**base)

    def holding(lift: float = 0.0, **kw) -> Pose:
        """At ease with a sealed letter in her left hand (she carries
        messages), and a smile, as the first Alice stood."""
        kw.setdefault("face", "happy")
        return _x(at_ease(lh=k.hand(L, 0.24 + lift, 0.64 - lift, 0.16, pole=(0.3, 0.4, -0.8), item=64.0), **kw), prop_letter=1.0)

    idle_keys = _cycle([holding(), holding(0.01, lean=1.0, dy=-0.004, head=(1.5, 0.0), item=87.0),
                        holding(0.02, lean=1.4, dy=-0.006, head=(2.0, 1.0), item=88.0), holding(0.01, lean=0.6, dy=-0.003, head=(0.8, 0.5), item=87.0)])
    add(_seq("idle", 8, 120, True, idle_keys, view="front_3q", cat="idle"))
    add(_seq("idle_side", 8, 120, True, idle_keys, view="side", cat="idle"))
    add(_seq("idle_front", 8, 120, True, idle_keys, view="front", cat="idle"))
    add(_seq("idle_back", 8, 120, True, idle_keys, view="back_3q", cat="idle"))

    # ---- locomotion: the pole carried --------------------------------------------------------
    def walk_pose(ph: float) -> Pose:
        c = math.cos(ph)
        phase = ph / math.tau
        return k.pose(root=(0.0, -0.012 * abs(c) + 0.006, 0.0), lean=3.0, head=(-1.5, 0.0),
                      rf=k.step(R, phase, 0.32, 0.16),
                      lf=k.step(L, phase + 0.5, 0.32, 0.16),
                      rh=carry(0.24 - 0.08 * c, 0.74, 62.0 + 3.0 * c, 0.2), lh=k.hand(L, 0.12 + 0.3 * c, 0.88, 0.16, pole=(0.25, 0.2, -1.0)))

    walk = _cycle([walk_pose(2 * math.pi * i / 8) for i in range(8)])
    add(_seq("walk", 8, 60, True, walk, view="front_3q", cat="locomotion"))
    add(_seq("walk_away", 8, 100, True, walk, view="back_3q", cat="locomotion"))
    add(_seq("walk_toward", 8, 100, True, walk, view="front_3q", cat="locomotion"))

    def run_poses(sprint: bool) -> List[Pose]:
        poses = running_poses(k, sprint=sprint, stride_scale=1.35)
        out = []
        for i, pose in enumerate(poses):
            c = math.cos(math.tau * i / len(poses))
            hands = {**pose.hands, R: carry(0.3 - 0.08 * c, 0.62, 18.0 + 4.0 * c, 0.14)}
            out.append(replace(pose, hands=hands, lean=pose.lean + 2.0))
        return out

    run = _cycle(run_poses(False))
    dash = run_poses(True)
    add(_seq("run", 8, 43, True, run, cat="locomotion"))
    add(_seq("dash", 6, 43, True, _cycle([_x(p, fx_speed=0.6) for p in dash]), cat="locomotion"))
    add(_seq("dash_startup", 4, 50, False, _even([at_ease(), _x(k.crouch(0.1, lean=26, rh=carry(-0.1, 0.6, 10.0), lh=k.hand(L, 0.45, 0.55)),
                                                                 fx_speed=0.3), _x(dash[0], fx_speed=0.6)]), cat="locomotion"))

    # ---- talk, interact, the letter ---------------------------------------------------------------
    def talk_keys() -> List[Tuple[float, Pose]]:
        vs = ("a", "rest", "e", "o", "m", "a")
        poses = []
        for i, v in enumerate(vs):
            g = (0.0, 0.5, 1.0, 0.75, 0.25, 0.0)[i]
            poses.append(_x(k.pose(lean=-1 + g, head=((-1) ** i * 2.0, 0.0), rh=carry(-0.08, 0.74, 86.0, 0.27),
                                   lh=k.hand(L, 0.18 + 0.35 * g, 0.85 - 0.5 * g, 0.12 + 0.05 * g, pole=(0.4, 0.4, -0.6), item=40.0 + 30.0 * g),
                                   face="neutral", vis=v), prop_letter=1.0))
        return _cycle(poses)

    add(_seq("talk", 8, 110, True, talk_keys(), view="front_3q", cat="social"))
    read = _x(k.pose(root=(0.0, -0.01, 0.0), lean=6, head=(14.0, -6.0), rh=carry(-0.08, 0.74, 86.0, 0.27),
                     lh=k.hand(L, 0.45, 0.2, 0.0, pole=(0.4, 0.6, -0.5), item=60.0), face="determined"), prop_letter=1.0)
    add(_seq("interact", 6, 90, False, _even([_x(at_ease(), prop_letter=1.0), read, _x(replace(read, head=(16.0, 4.0)), prop_letter=1.0),
                                              _x(at_ease(), prop_letter=1.0)]), view="front_3q", cat="social"))
    wind = _x(k.pose(lean=-12, side=4, rh=carry(0.2, 0.7, 70.0), lh=k.hand(L, -0.45, -0.55, 0.3, pole=(0.5, 0.2, -0.6), item=130.0),
                     rf=k.foot(R, 0.2), lf=k.foot(L, -0.22), face="determined"), prop_letter=1.0)
    release = _x(k.pose(root=(0.03, -0.03, 0.0), lean=18, rh=carry(0.1, 0.7, 60.0), lh=k.hand(L, 0.95, 0.15, 0.05, item=10.0),
                        rf=k.foot(R, 0.25), lf=k.foot(L, -0.2, toe=-12), face="determined", vis="a"), prop_letter=0.0, fx_letter=1.0)
    add(_seq("throw", 7, 72, False, [(0.0, _x(at_ease(), prop_letter=1.0)), (0.3, wind), (0.5, release),
                                     (0.75, _x(replace(release, lean=14), fx_letter=0.0)), (1.0, at_ease())], cat="item"))

    # ---- defence -------------------------------------------------------------------------------
    bar = ready(root=(0.0, -0.06, 0.0), lean=4.0, rh=pole(0.48, 0.4, 84.0, two=28.0), face="determined")
    add(_seq("block", 6, 85, True, _cycle([_x(bar, fx_shield=1.0), _x(replace(bar, lean=5.0), fx_shield=0.92)]), cat="defense"))
    add(_seq("shield_hold", 6, 85, True, out["block"].keys, cat="defense"))

    # ---- strikes with the pole -------------------------------------------------------------------
    def strike(name: str, wind_: Pose, hit: Pose, follow: Pose, frames: int = 8, ms: int = 65, start: Pose = guard, end=None,
               at=(0.28, 0.45, 0.62), *, recoil: Pose | None = None, recover_at=0.78, through_trail=0.0) -> None:
        keys = strike_keys(
            start, wind_, _x(hit, fx_trail=1.0, fx_spark=1.0),
            _x(follow, fx_trail=through_trail, fx_spark=0.35),
            phases=at, recoil=None if recoil is None else (recover_at, recoil), end=end,
        )
        add(_seq(name, frames, ms, False, keys, cat="attack"))

    # Ground strikes: a surveyor's pole is a long reach weapon, not a
    # sword. A thrust's point stays level as the torso drives forward.
    strike("jab", staff_stance(0.12, 0.39, 8, lean=0, weight=0.37, drop=0.065, front_toe=4, rear_toe=-12, rear_lift=0.01),
           staff_stance(0.91, 0.22, 3, lean=12, weight=0.67, drop=0.065, front_toe=7, rear_toe=-20, rear_lift=0.035, face="angry"),
           staff_stance(0.98, 0.22, 1, lean=15, weight=0.72, drop=0.07, front_toe=5, rear_toe=-16, rear_lift=0.025),
           frames=7, ms=40, start=fight_guard, at=(1/6, 1/3, 0.46),
           recoil=staff_stance(0.25, 0.34, 15, lean=4, weight=0.45, front_toe=4, rear_toe=-10), recover_at=2/3)
    side_base = dict(front=0.32, rear=-0.30, drop=0.10)
    strike("attack_side", staff_stance(-0.06, 0.38, 12, lean=-8, weight=0.30, front_toe=10, rear_toe=-18, rear_lift=0.015, **side_base),
           staff_stance(0.94, 0.16, 1, lean=20, weight=0.70, front_toe=12, rear_toe=-28, rear_lift=0.045, face="angry", **side_base),
           staff_stance(1.02, 0.18, -2, lean=25, weight=0.79, front_toe=8, rear_toe=-24, rear_lift=0.035, **side_base),
           start=fight_guard, at=(1/7, 2/7, 3/7), through_trail=0.65,
           recoil=staff_stance(0.32, 0.35, 17, lean=5, weight=0.43, front_toe=6, rear_toe=-12, **side_base), recover_at=5/7)
    strike("slash", staff_stance(0.06, -0.70, 140, lean=-14, weight=0.28, front_toe=9, rear_toe=-18, rear_lift=0.015,
                                  pole_=(0.6, 0.2, -0.6), **side_base),
           staff_stance(0.86, -0.02, 8, lean=21, weight=0.70, front_toe=12, rear_toe=-28, rear_lift=0.045, face="angry", **side_base),
           staff_stance(0.81, 0.34, -32, lean=23, weight=0.79, front_toe=8, rear_toe=-22, rear_lift=0.03,
                        front=0.32, rear=-0.30, drop=0.08),
           ms=66, start=fight_guard, at=(0.24, 0.40, 0.57), through_trail=0.45,
           recoil=staff_stance(0.58, 0.30, -9, lean=16, weight=0.58, front_toe=6, rear_toe=-14, **side_base), recover_at=0.80)
    strike("attack_up", staff_stance(0.25, 0.60, -6, lean=12, drop=0.14, weight=0.36, front_toe=3, rear_toe=-14, rear_lift=0.01, face="angry"),
           staff_stance(0.35, -0.78, 83, lean=-8, drop=0.052, weight=0.65, front_toe=10, rear_toe=-18, rear_lift=0.05, head=(-18, 0), face="angry", pole_=(0.6, 0.2, -0.6)),
           staff_stance(0.05, -0.83, 112, lean=-11, drop=0.06, weight=0.60, front_toe=8, rear_toe=-16, rear_lift=0.035, pole_=(0.6, 0.2, -0.6)), start=fight_guard)
    # Low sweep: the point passes above the floor, rather than digging
    # into it. The wrist pitch is relative to the leaning trunk.
    low = staff_stance(0.43, 0.66, 3, lean=14, front=0.31, rear=-0.29, drop=0.14, front_toe=4, rear_toe=-8)
    strike("attack_down", staff_stance(0.05, 0.49, 17, lean=9, front=0.31, rear=-0.29, drop=0.15, weight=0.34, front_toe=5, rear_toe=-12, rear_lift=0.01, face="angry"),
           _x(staff_stance(0.87, 0.58, -7, lean=25, front=0.31, rear=-0.29, drop=0.18, weight=0.70, front_toe=10, rear_toe=-18, rear_lift=0.03, face="angry"), fx_dust=0.8),
           staff_stance(0.70, 0.59, -3, lean=20, front=0.31, rear=-0.29, drop=0.18, weight=0.73, front_toe=8, rear_toe=-14, rear_lift=0.02), start=low)
    dash_start = staff_stance(0.29, 0.46, 10, lean=20, front=0.16, rear=-0.40, weight=0.46, drop=0.09)
    add(_seq("dash_attack", 10, 40, False, [(0.0, dash_start),
        (0.18, _x(staff_stance(0.20, 0.45, 7, lean=22, front=0.35, rear=-0.40, weight=0.4, drop=0.12,
                                rf=k.foot(R, 0.35, 0.10, 0.055, toe=12), rear_toe=-16, face="angry"), fx_speed=0.8)),
        (0.32, _x(staff_stance(0.95, 0.20, 0, lean=28, front=0.44, rear=-0.40, weight=0.73, drop=0.14,
                                front_toe=10, rear_lift=0.06, rear_toe=-20, face="angry"), fx_trail=1.0, fx_spark=1.0, fx_speed=1.0)),
        (0.55, _x(staff_stance(0.84, 0.34, -3, lean=23, front=0.44, rear=-0.40, weight=0.76, drop=0.14, front_toe=8, rear_toe=-16, rear_lift=0.04), fx_spark=0.3, fx_dust=0.8)),
        (1.0, fight_guard)], cat="attack"))

    # ---- smashes -------------------------------------------------------------------------------
    heavy = dict(front=0.35, rear=-0.34)
    coil = _x(staff_stance(-0.30, 0.32, 12, lean=-14, side=-5, weight=0.26, drop=0.12,
                            front_toe=10, rear_toe=-20, rear_lift=0.015,
                            face="angry", vis="e", **heavy), fx_charge=0.7)
    drive = staff_stance(0.94, 0.20, 2, lean=25, weight=0.76, drop=0.12, front_toe=12, rear_toe=-30, rear_lift=0.045, face="angry", vis="a", **heavy)
    drive_follow = staff_stance(0.86, 0.29, -3, lean=29, weight=0.80, drop=0.135, front_toe=8, rear_toe=-24, rear_lift=0.035, face="angry", **heavy)
    add(_seq("smash_forward", 10, 54, False, [(0.0, fight_guard), (0.25, coil), (0.32, coil),
        (0.42, _x(drive, fx_trail=1.0, fx_spark=1.0, fx_burst=1.0)),
        (0.58, _x(drive_follow, fx_spark=0.4)), (0.8, staff_stance(0.60, 0.40, 8, lean=15, weight=0.58, drop=0.09, **heavy)),
        (1.0, fight_guard)], cat="smash"))
    upbase = dict(front=0.25, rear=-0.26)
    sup_wind = _x(staff_stance(0.27, 0.62, 150, lean=18, weight=0.35, drop=0.19, front_toe=3, rear_toe=-16, rear_lift=0.015, face="angry", **upbase), fx_charge=0.6)
    sup_hit = staff_stance(0.34, -0.85, 87, lean=-9, head=(-22, 0), weight=0.62, drop=0.05,
                            front_toe=12, rear_toe=-18, rear_lift=0.05,
                            pole_=(0.6, 0.2, -0.6), face="angry", vis="a", **upbase)
    sup_follow = staff_stance(0.02, -0.84, 119, lean=-12, head=(-20, 0), weight=0.58, drop=0.065,
                               front_toe=8, rear_toe=-14, rear_lift=0.035,
                               pole_=(0.6, 0.2, -0.6), **upbase)
    add(_seq("smash_up", 10, 54, False, [(0.0, fight_guard), (0.28, sup_wind),
        (0.44, _x(sup_hit, fx_trail=1.0, fx_spark=1.0, fx_burst=1.0)),
        (0.62, _x(sup_follow, fx_spark=0.3)), (1.0, fight_guard)], cat="smash"))
    lowbase = dict(front=0.34, rear=-0.32)
    sd_wind = _x(staff_stance(0.22, 0.31, 68, lean=6, weight=0.38, drop=0.13, front_toe=6, rear_toe=-14, rear_lift=0.01, face="angry", **lowbase), fx_charge=0.6)
    sd_front = _x(staff_stance(0.85, 0.52, -5, lean=28, weight=0.71, drop=0.19, front_toe=10, rear_toe=-22, rear_lift=0.035, face="angry", vis="a", **lowbase),
                  fx_trail=1.0, fx_spark=1.0, fx_dust=1.0)
    # The rear sweep releases the assisting hand while the near hand
    # takes the long pole behind her. Its low line stays above the ground.
    sd_back = _x(staff_stance(-0.10, 0.45, 180, lean=-6, weight=0.30, drop=0.19, two=0.0,
                              front_toe=8, rear_toe=-16, rear_lift=0.025,
                              pole_=(0.5, 0.3, -0.6), lh=k.hand(L, 0.46, 0.12, 0.24), face="angry", vis="a", **lowbase),
                  fx_trail=1.0, fx_spark=1.0, fx_dust=1.0)
    add(_seq("smash_down", 11, 51, False, [(0.0, fight_guard), (0.25, sd_wind), (0.4, sd_front), (0.58, sd_back), (0.60, sd_back),
        (0.75, _x(staff_stance(-0.12, 0.43, 148, lean=-4, weight=0.40, drop=0.12, front_toe=6, rear_toe=-12, rear_lift=0.015, **lowbase), fx_spark=0.2)),
        (1.0, fight_guard)], cat="smash"))
    for direction, loaded in (("forward", coil), ("up", sup_wind), ("down", sd_wind)):
        # Charge progress is sampled by the runtime. A held charge has a
        # small settling motion and ends in the same windup as its release.
        initial = replace(loaded, root=(loaded.root[0], loaded.root[1] - 0.006*k.H, loaded.root[2]))
        add(_seq(f"smash_charge_{direction}", 8, 70, False, [(0.0, initial), (0.5, loaded), (1.0, loaded)], cat="smash"))
    add(_seq("smash_charge", 8, 70, False, out["smash_charge_forward"].keys, cat="smash"))

    # ---- aerials -------------------------------------------------------------------------------
    def air(**kw) -> Pose:
        base = dict(lean=6.0, rh=pole(0.4, 0.55, 20.0), lh=k.hand(L, 0.15, 0.6, 0.2), rf=k.bfoot(R, 0.25, 0.72), lf=k.bfoot(L, -0.1, 0.82),
                    face="determined")
        base.update(kw)
        return k.air(**base)

    hang = air()
    # Neutral air: the pole swung all round her, noise in every direction.
    spin = []
    for i in range(9):
        th = 360.0 * i / 8.0
        r = math.radians(th)
        spin.append((0.08 + 0.84 * i / 8.0, _x(air(rh=pole(0.55 * math.cos(r), 0.25 - 0.55 * math.sin(r), th + 8.0, two=0.0,
                                                          pole_=(0.4, 0.5, -0.6)), rf=k.bfoot(R, 0.35, 0.55), lf=k.bfoot(L, 0.25, 0.6)),
                                                fx_compass=1.0 if 0 < i < 8 else 0.0)))
    add(_seq("air_neutral", 12, 40, False, [(0.0, hang)] + spin + [(1.0, hang)], cat="aerial"))
    # Keep the pole close during the load. Cut forward and down while the
    # rear leg balances the reach. Pull both knees clear of the pole.
    strike("air_forward", air(lean=-12, side=-4, rh=pole(0.15, -0.44, 104, pole_=(0.6, 0.2, -0.6)),
                               rf=k.bfoot(R, 0.52, 0.43, toe=-12), lf=k.bfoot(L, -0.08, 0.68, toe=18)),
           air(lean=24, head=(-9, 0), rh=pole(0.82, 0.22, 2),
               rf=k.bfoot(R, -0.43, 0.80, toe=24), lf=k.bfoot(L, 0.48, 0.39, toe=-18), face="angry"),
           air(lean=32, head=(-10, 0), rh=pole(0.72, 0.48, -18),
               rf=k.bfoot(R, -0.38, 0.58, toe=28), lf=k.bfoot(L, 0.38, 0.43, toe=-12)),
           frames=8, ms=48, start=hang, end=hang, at=(0.15, 0.26, 0.50), through_trail=0.45,
           recoil=air(lean=12, rh=pole(0.30, 0.28, 16), rf=k.bfoot(R, 0.20, 0.55, toe=8),
                      lf=k.bfoot(L, -0.18, 0.76, toe=12)), recover_at=0.76)
    # Back air uses one hand throughout, with the free arm as counterweight.
    # Interpolating two_hand to zero would keep closing that fist on the
    # pole until contact, then snap it to the free-arm pose. Start and end
    # close to the airborne guard, and recover over the shoulder.
    back_hang = air(rh=pole(0.4, 0.55, 20, two=0.0), lh=k.hand(L, 0.24, 0.32, 0.23))
    strike("air_back", air(lean=12, rh=pole(-0.12, -0.42, 116, two=0.0, pole_=(0.6, 0.2, -0.6)),
                            lh=k.hand(L, 0.40, 0.12, 0.28),
                            rf=k.bfoot(R, 0.48, 0.43, toe=-12), lf=k.bfoot(L, -0.14, 0.74, toe=18)),
           air(lean=-16, side=-8, head=(6, 0), rh=pole(-0.91, 0.02, 158, two=0.0, pole_=(0.8, 0.3, -0.3)),
               lh=k.hand(L, 0.60, 0.08, 0.35), rf=k.bfoot(R, 0.42, 0.72, toe=-16), lf=k.bfoot(L, 0.52, 0.42, toe=10), face="angry"),
           air(lean=-22, side=-5, head=(9, 0), rh=pole(-0.97, 0.12, 168, two=0.0, pole_=(0.8, 0.3, -0.3)),
               lh=k.hand(L, 0.65, 0.18, 0.30), rf=k.bfoot(R, 0.53, 0.56, toe=-18), lf=k.bfoot(L, 0.31, 0.62, toe=12)),
           frames=8, ms=50, start=back_hang, end=back_hang, at=(0.18, 0.36, 0.53), through_trail=0.4,
           recoil=air(lean=-4, rh=pole(-0.08, -0.46, 112, two=0.0, pole_=(0.6, 0.2, -0.6)),
                      lh=k.hand(L, 0.38, 0.04, 0.26), rf=k.bfoot(R, 0.29, 0.59), lf=k.bfoot(L, -0.12, 0.78)), recover_at=0.76)
    # Public key opens from a tight airborne load into an overhead reach,
    # then carries the pole past vertical. The long rear leg opposes that
    # upward pull before both knees gather for the brake. Its first high
    # pose is exported before the existing .07 s active window opens.
    strike("air_up", air(lean=16, head=(-5, 0), rh=pole(0.30, 0.28, 11),
                           rf=k.bfoot(R, 0.49, 0.40, toe=-14), lf=k.bfoot(L, 0.24, 0.52, toe=10)),
           air(lean=-10, head=(-22, 0), rh=pole(0.74, -0.38, 48, pole_=(0.6, 0.2, -0.6)),
               rf=k.bfoot(R, 0.22, 0.76, toe=-12), lf=k.bfoot(L, -0.30, 0.90, toe=24), face="angry"),
           air(lean=-18, head=(-18, 0), rh=pole(0.10, -0.67, 104, pole_=(0.6, 0.2, -0.6)),
               rf=k.bfoot(R, 0.46, 0.51, toe=-18), lf=k.bfoot(L, -0.36, 0.78, toe=24)),
           frames=12, ms=27, start=hang, end=hang, at=(0.09, 0.18, 0.46), through_trail=0.65,
           recoil=air(lean=-5, head=(-9, 0), rh=pole(0.30, -0.35, 91, pole_=(0.6, 0.2, -0.6)),
                      rf=k.bfoot(R, 0.38, 0.49, toe=-10), lf=k.bfoot(L, -0.05, 0.64, toe=12)), recover_at=0.70)
    # Known plaintext folds the legs clear of a downward drive. Contact
    # comes during the existing .11-.18 s window, then the hips and pole
    # keep moving before a separate pullback; it is not a held windup.
    strike("air_down", air(lean=-10, head=(-8, 0), rh=pole(0.50, -0.20, 70, pole_=(0.6, 0.2, -0.6)),
                             rf=k.bfoot(R, 0.50, 0.33, toe=-16), lf=k.bfoot(L, 0.30, 0.47, toe=14)),
           air(lean=16, head=(12, 0), rh=pole(0.36, 0.79, -62, pole_=(0.4, 0.5, -0.6)),
               rf=k.bfoot(R, -0.22, 0.62, toe=26), lf=k.bfoot(L, 0.40, 0.42, toe=-14), face="angry"),
           air(lean=24, head=(10, 0), rh=pole(0.36, 0.79, -56, pole_=(0.4, 0.5, -0.6)),
               rf=k.bfoot(R, -0.32, 0.48, toe=28), lf=k.bfoot(L, 0.32, 0.45, toe=-16)),
           frames=8, ms=50, start=hang, end=hang, at=(0.12, 0.27, 0.43), through_trail=0.65,
           recoil=air(lean=6, head=(8, 0), rh=pole(0.36, 0.40, -29),
                      rf=k.bfoot(R, 0.34, 0.46, toe=-10), lf=k.bfoot(L, -0.12, 0.66, toe=18)), recover_at=0.67)

    # ---- specials ------------------------------------------------------------------------------
    # One-time pad: her hardest blow, used once. She takes a hit while she
    # raises the pole (armour), then brings it down with everything.
    pad_base = dict(front=0.36, rear=-0.32)
    high = _x(staff_stance(0.10, -0.60, 110, lean=-10, head=(-12, 0), weight=0.34, drop=0.075,
                          rf=k.foot(R, 0.36, 0.055, 0.055, toe=12), rear_toe=-14,
                          pole_=(0.6, 0.2, -0.6), face="angry", vis="e", **pad_base), fx_charge=0.8)
    higher = _x(staff_stance(0.42, -0.56, 145, lean=-14, head=(-12, 0), weight=0.28, drop=0.10,
                            front_toe=10, rear_toe=-20, rear_lift=0.015,
                            pole_=(0.6, 0.2, -0.6), face="angry", vis="e", **pad_base), fx_charge=1.0)
    pad_hit = _x(staff_stance(0.88, -0.06, -9, lean=26, head=(-9, 0), weight=0.73, drop=0.13,
                             front_toe=12, rear_toe=-30, rear_lift=0.05, face="angry", vis="a", **pad_base),
                 fx_trail=1.0, fx_spark=1.0, fx_burst=1.0)
    # Keep the grip high while the point continues down. The previous low
    # grip drove a 122 cm pole through the floor during the recovery.
    pad_through = _x(staff_stance(0.82, 0.26, -26, lean=31, head=(-8, 0), weight=0.79, drop=0.15,
                                 front_toe=7, rear_toe=-24, rear_lift=0.03, face="angry", **pad_base),
                     fx_trail=0.65, fx_spark=0.4, fx_dust=0.8)
    add(_seq("one_time_pad", 11, 60, False, [(0.0, fight_guard), (0.14, high), (0.20, higher), (0.32, pad_hit),
        (0.42, pad_through), (0.46, _x(pad_through, fx_trail=0.0, fx_spark=0.2, fx_dust=0.35)),
        (0.62, staff_stance(0.62, 0.36, -12, lean=18, weight=0.62, drop=0.12,
                           front_toe=6, rear_toe=-16, **pad_base)),
        (0.82, staff_stance(0.35, 0.32, 13, lean=9, weight=0.48, drop=0.08,
                           front_toe=4, rear_toe=-10, **pad_base)), (1.0, fight_guard)], cat="special"))
    # Key exchange: she crosses the gap low and fast, and arrives agreed.
    cross = _x(staff_stance(0.96, 0.16, 1, lean=30, head=(-10, 0), front=0.46, rear=-0.40,
                            weight=0.70, drop=0.13, rf=k.foot(R, 0.46, 0.05, 0.055, toe=12),
                            rear_lift=0.11, rear_toe=-28, face="angry"), fx_speed=1.0, fx_trail=1.0, fx_spark=1.0)
    planted = _x(staff_stance(0.98, 0.20, -2, lean=26, head=(-9, 0), front=0.46, rear=-0.40,
                              weight=0.78, drop=0.16, front_toe=8, rear_lift=0.07, rear_toe=-24, face="angry"),
                 fx_speed=0.45, fx_trail=0.8, fx_spark=0.7, fx_key=1.0, fx_dust=0.6)
    add(_seq("key_exchange", 10, 58, False, [(0.0, fight_guard),
        (0.16, _x(staff_stance(0.12, 0.48, 6, lean=18, front=0.24, rear=-0.36, weight=0.26, drop=0.15,
                              rf=k.foot(R, 0.24, 0.04, 0.055, toe=12), rear_toe=-18), fx_speed=0.3)),
        (0.28, cross), (0.38, planted),
        (0.57, _x(staff_stance(0.76, 0.24, 3, lean=8, front=0.46, rear=-0.28, weight=0.68, drop=0.15,
                              front_toe=4, rf=k.foot(R, 0.46, 0.0, 0.055, toe=4),
                              lf=k.foot(L, -0.28, 0.08, 0.055, toe=-12)), fx_key=0.45)),
        (0.78, staff_stance(0.40, 0.40, 12, lean=6, weight=0.48, drop=0.075,
                           rf=k.foot(R, 0.24, 0.04, 0.055, toe=8))), (1.0, fight_guard)], cat="special"))
    # Alice raises the staff and extends her feet toward the opening.
    drop = k.air(lean=-4, head=(-6.0, 0.0), rh=pole(0.15, -0.9, 92.0, pole_=(0.6, 0.2, -0.6)), lh=k.hand(L, 0.0, -0.75, 0.3, pole=(0.6, 0.2, -0.6)),
                 rf=k.bfoot(R, 0.05, 0.98, toe=-20), lf=k.bfoot(L, -0.02, 0.98, toe=-20), face="determined")
    cast = k.pose(lean=-9, head=(-17.0, 0.0),
                  rh=pole(0.25, -0.83, 100.0, pole_=(0.6, 0.2, -0.6)),
                  rf=k.foot(R, 0.04, 0.15, toe=24), lf=k.foot(L, -0.10, 0.21, toe=34))
    unveil = replace(cast, lean=-3.0, head=(-8.0, 0.0))
    add(_seq("elliptic_curve", 18, 49, False, [
        (0.0, guard), (0.13, _x(cast, fx_spark=0.55)),
        (0.32, unveil), (0.49, _x(drop, fx_trail=0.75, fx_spark=1.0)),
        (0.66, drop), (1.0, replace(drop, lean=-2.0)),
    ], cat="special"))
    # Hash collision keeps both feet planted while the weight crosses the
    # base: front pin, rear pin, then an uncoiling launcher. A 122 cm pole
    # needs a high grip even for a low strike; the old knee-height grip
    # pushed its head through the floor. Keep the transfer's head clear too.
    # The assisting elbow stays back and up as its fist closes on the
    # shaft. That keeps the rear view's bent-arm solution on one branch
    # through the pins and rising pull; no joint limit changes are needed.
    hash_left = k.hand(L, -0.40, -0.40, 0.16, pole=(0.4, -0.5, -0.5))
    hash_guard = replace(fight_guard, hands={**fight_guard.hands, L: hash_left})
    hash_base = dict(front=0.32, rear=-0.30, lh=hash_left)
    hash_load = staff_stance(-0.16, 0.08, -34, lean=10, weight=0.42, drop=0.06,
                             head=(3, 0), front_toe=6, rear_toe=-12, **hash_base)
    pin_front = _x(staff_stance(-0.20, 0.20, -62, lean=16, weight=0.70, drop=0.075,
                                head=(6, 0), front_toe=3, rear_toe=-14, face="angry", **hash_base),
                   fx_pin=1.0, fx_dust=0.8)
    front_rebound = _x(staff_stance(-0.20, 0.12, -66, lean=14, weight=0.62, drop=0.065,
                                    head=(6, 0), front_toe=4, rear_toe=-12, **hash_base),
                       fx_pin=0.65, fx_dust=0.35)
    pin_back = _x(staff_stance(-0.40, -0.20, -100, lean=-6, weight=0.32, drop=0.13,
                               head=(8, 0), front_toe=8, rear_toe=-8, face="angry", **hash_base),
                  fx_pin=1.0, fx_dust=0.8)
    launch_start = _x(staff_stance(-0.22, -0.42, 30, lean=6, weight=0.50, drop=0.10,
                                   head=(-12, 0), front_toe=4, rear_toe=-15,
                                   pole_=(0.6, 0.2, -0.6), face="angry", **hash_base),
                      fx_trail=1.0, fx_spark=0.8)
    launch = _x(staff_stance(0.34, -0.68, 78, lean=-7, weight=0.65, drop=0.055,
                             head=(-22, 0), front_toe=10, rear_toe=-20, rear_lift=0.035,
                             pole_=(0.6, 0.2, -0.6), face="angry", vis="a", **hash_base),
                fx_trail=1.0, fx_spark=1.0, fx_burst=1.0)
    launch_through = _x(staff_stance(0.08, -0.68, 116, lean=-13, weight=0.62, drop=0.055,
                                     head=(-18, 0), front_toe=8, rear_toe=-16, rear_lift=0.025,
                                     pole_=(0.6, 0.2, -0.6), face="angry", **hash_base),
                        fx_trail=0.65, fx_spark=0.5)
    # Gameplay selects floor(phase * frames), while a one-shot rig authors
    # i/(frames-1). Sixteen cells give the two short pin windows distinct
    # samples from each other and the launcher, within the existing 656 ms.
    add(_seq("hash_collision", 16, 41, False, [(0.0, hash_guard), (0.10, hash_load),
        (3/15, pin_front), (4/15, front_rebound), (5/15, pin_back),
        (6/15, launch_start), (7/15, launch), (8/15, launch_through),
        (0.68, _x(staff_stance(0.10, -0.48, 112, lean=-8, weight=0.48, drop=0.085,
                               head=(-14, 0), front_toe=5, rear_toe=-12,
                               pole_=(0.6, 0.2, -0.6), **hash_base), fx_spark=0.15)),
        (0.84, staff_stance(0.28, 0.18, 48, lean=4, weight=0.50, drop=0.075,
                            front_toe=4, rear_toe=-10, **hash_base)), (1.0, hash_guard)], cat="special"))
    # Collision dive: in the air, she arrives at the output point first.
    dive = _x(air(spin=24.0, lean=18.0, head=(18.0, 0.0), rh=pole(0.35, 0.95, -86.0), rf=k.bfoot(R, -0.05, 0.95), lf=k.bfoot(L, -0.1, 0.92),
                  face="angry"), fx_speed=1.0, fx_trail=1.0)
    add(_seq("collision_dive", 8, 54, False, [(0.0, hang), (0.2, air(lean=-6.0, rh=pole(0.25, -0.55, 92.0, pole_=(0.6, 0.2, -0.6)),
                                                                     rf=k.bfoot(R, 0.35, 0.5), lf=k.bfoot(L, 0.3, 0.55))),
                                              (0.42, _x(dive, fx_spark=1.0)), (1.0, _x(replace(dive, spin=26.0), fx_spark=0.4))], cat="special"))

    # ---- ranged and gathering ----------------------------------------------------------------------
    sight = _x(ready(root=(0.0, -0.03, 0.0), lean=4.0, head=(2.0, 0.0), rh=pole(0.78, -0.02, 0.0, two=30.0)), fx_aim=1.0)
    add(_seq("aim", 6, 100, True, _cycle([sight, _x(replace(sight, lean=4.6), fx_aim=0.9)]), cat="ranged"))
    recoil = _x(ready(root=(-0.02, -0.03, 0.0), lean=-2.0, head=(0.0, 0.0), rh=pole(0.62, 0.0, 10.0, two=30.0), vis="o"), fx_dart=1.0, fx_aim=0.3)
    add(_seq("shoot", 6, 58, False, [(0.0, sight), (0.3, _x(sight, fx_dart=0.6)), (0.5, recoil), (1.0, sight)], cat="ranged"))
    gather = _x(k.pose(root=(0.0, -0.02, 0.0), lean=-4, head=(-6.0, 0.0), rh=pole(0.45, 0.25, 84.0, two=26.0), face="determined", vis="m"),
                fx_charge=1.0)
    add(_seq("charge", 8, 76, True, _cycle([gather, _x(replace(gather, lean=-6.0), fx_charge=0.8)]), cat="ranged"))
    add(_seq("cast", 8, 80, False, [(0.0, at_ease()), (0.35, gather),
                                    (0.55, _x(ready(root=(0.04, -0.04, 0.0), lean=14, rh=pole(0.95, 0.05, 30.0), face="angry", vis="a"), fx_cast=1.0)),
                                    (0.8, _x(ready(lean=10, rh=pole(0.85, 0.15, 24.0)), fx_cast=0.5)), (1.0, at_ease())], cat="ranged"))

    # ---- the blink: plain poses, the game takes her body apart --------------------------------------
    gone = _x(k.crouch(0.08, lean=16, head=(-8.0, 0.0), rh=carry(0.1, 0.65, 60.0), lh=k.hand(L, 0.35, 0.3, 0.1), face="determined"), fx_blink=1.0)
    add(_seq("blink_out", 6, 58, False, [(0.0, _x(at_ease(), fx_blink=0.0)), (0.45, _x(gone, fx_blink=0.6)), (1.0, gone)], cat="special"))
    add(_seq("blink_in", 6, 58, False, [(0.0, gone), (0.55, _x(gone, fx_blink=0.6)), (1.0, _x(at_ease(), fx_blink=0.0))], cat="special"))

    # ---- show ---------------------------------------------------------------------------------------
    hop = k.pose(root=(0.0, 0.05, 0.0), lean=-6, head=(-14.0, 0.0), rh=carry(0.2, -0.9, 90.0, 0.2), lh=k.hand(L, 0.3, 0.3, 0.4),
                 rf=k.foot(R, 0.05, 0.12, toe=30), lf=k.foot(L, -0.05, 0.1, toe=30), face="happy", vis="a")
    add(_seq("celebrate", 8, 92, False, [(0.0, at_ease()), (0.18, k.crouch(0.1, face="happy")), (0.38, hop),
                                         (0.6, replace(hop, root=(0.0, 0.0, 0.0), lean=-4.0)), (0.8, replace(hop, root=(0.0, 0.0, 0.0), lean=-3.0)),
                                         (1.0, k.pose(rh=carry(0.2, -0.85, 90.0, 0.2), face="happy", vis="e"))], view="front_3q", cat="social"))
    twirl = []
    for i in range(7):
        th = 90.0 + 360.0 * i / 6.0
        r = math.radians(th)
        twirl.append((0.1 + 0.55 * i / 6.0, _x(k.pose(lean=-2, rh=pole(0.45 + 0.25 * math.cos(r), 0.2 - 0.25 * math.sin(r), th, two=0.0,
                                                                         pole_=(0.4, 0.5, -0.6)), face="smug"), fx_whirl=0.8)))
    add(_seq("taunt", 10, 90, False, [(0.0, at_ease())] + twirl + [(0.82, k.pose(rh=carry(-0.08, 0.74, 88.0, 0.27), face="smug", vis="e")),
                                                                     (1.0, at_ease(face="smug"))], view="front_3q", cat="social"))

    # Plant the front foot before the hands close. Keep the rear heel up in a run.
    grip = k.guard(root=(0.02, -0.045, 0), lean=10,
                   rh=k.hand(R, 0.72, 0.22, 0.12), lh=k.hand(L, 0.69, 0.35, -0.06), face="determined")
    reach = k.guard(root=(0.05, -0.065, 0), lean=22, head=(-6, 0),
                    rh=k.hand(R, 0.98, 0.13, 0.09), lh=k.hand(L, 0.91, 0.32, -0.03),
                    rf=k.foot(R, 0.34, 0, 0.06), lf=k.foot(L, -0.25, 0, 0.04, toe=-10), face="determined")
    load = k.guard(root=(-0.04, -0.075, 0), lean=-3, rh=k.hand(R, 0.35, 0.12, 0.25),
                   lh=k.hand(L, 0.42, 0.32, -0.04), face="determined")
    lunge = replace(reach, lean=30, feet={R: k.foot(R, 0.46, 0, 0.05), L: k.foot(L, -0.34, 0.12, 0.05, toe=-28)})
    add(_seq("grab", 11, 30, False, [(0, guard), (0.10, load), (0.20, reach),
        (0.33, reach), (0.50, grip), (0.72, load), (1, guard)], cat="grab"))
    add(_seq("grab_dash", 12, 48, False, [(0, out["run"].keys[0][1]), (0.09, load),
        (0.18, lunge), (0.28, lunge), (0.46, reach), (0.64, grip), (1, guard)], cat="grab"))
    add(_seq("grab_hold", 8, 85, True, _cycle([grip, replace(grip, lean=12, head=(-4, 0)),
                                                grip, replace(grip, lean=8)]), cat="grab"))
    add(_seq("grab_release", 5, 50, False, [(0, grip), (0.3, reach), (1, guard)], cat="grab"))

    # ---- on the floor the pole lies along her, not through the floor -------------------------------
    def pole_flat(p: Pose) -> Pose:
        return replace(p, hands={**p.hands, R: replace(p.hands[R], item=pole(0.0, 0.0, 90.0).item)})

    for name in ("prone_face_up", "prone_face_down"):
        c = out[name]
        out[name] = replace(c, keys=[(t, pole_flat(p)) for t, p in c.keys])

    # ---- the pole is put away where both hands are busy ---------------------------------------------
    for name in POLE_AWAY:
        c = out[name]
        out[name] = replace(c, keys=[(t, _x(p, prop_staff=0.0)) for t, p in c.keys])
    return with_contacts(with_combat_turns(out, staff=True))


__all__ = ["CONTRACT_ROWS", "FIGHTER_ROWS", "MOVESET_ROWS", "POLE_AWAY", "ROWS", "SOLVED_ROWS", "TURN_ROWS", "alice_library"]
