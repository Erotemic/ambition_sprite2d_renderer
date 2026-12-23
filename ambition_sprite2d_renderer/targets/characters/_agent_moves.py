"""The fighting rows of the bossofthegame's named agents.

Each agent is a full fighter: the motion library's fighting rows
(``FIGHTER_ROWS``), and the clips of the moves that only that agent has
(``SIGNATURES``). The moves are
``game/ambition_content/assets/data/movesets/{clause,geppetto,wren}.ron``; a
clip here has the name that its move asks for.

* Clause fights as in Jon's comic: he does not make a fist. An open palm,
  one raised finger, a step behind, and a chop to the neck.
* Geppetto conducts: the baton gives the beat and his thread pulls.
* Wren swings a wrench with the whole body, and dives.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Callable, Dict, List, Sequence, Tuple

from ...chargen.motion import Clip, Kit
from ...chargen.pose3d import Pose

R, L = "right", "left"

#: The library's rows that a fighter shows and a resident does not.
FIGHTER_ROWS: Tuple[str, ...] = (
    "smash_forward", "smash_up", "smash_down", "smash_charge", "dash_attack", "air_forward", "air_back", "air_up", "air_down",
    "double_jump", "jump_squat", "land_hard", "roll", "roll_back", "spot_dodge", "air_dodge", "grab", "grab_hold", "pummel",
    "throw_forward", "throw_back", "throw_up", "throw_down", "grabbed", "hit_air", "launch", "launch_up", "knockdown", "prone",
    "getup", "getup_attack", "tech", "dizzy", "ledge_grab", "ledge_climb", "shoot", "taunt",
)

Keys = List[Tuple[float, Pose]]


def _clip(name: str, frames: int, ms: int, keys: Sequence[Tuple[float, Pose]], view: str = "side", loop: bool = False) -> Clip:
    return Clip(name, frames, ms, loop, list(keys), view, "special")


def clause_clips(k: Kit) -> Dict[str, Clip]:
    """The Analyst. He stays upright, and his free arm hangs still."""
    calm = dict(front=0.16, rear=-0.16, drop=0.02, spread=0.05)
    rest = k.relax(L)

    def stand(**kw) -> Pose:
        return k.braced(**{**calm, "weight": 0.5, "lean": 1.0, "lh": rest, "face": "neutral", **kw})

    ready = stand(rh=k.hand(R, 0.18, 0.62, 0.12))
    palm_in = stand(weight=0.34, lean=-5.0, rh=k.hand(R, 0.22, 0.22, 0.10, wrist=-62.0))
    palm = stand(front=0.3, rear=-0.26, weight=0.72, drop=0.05, lean=8.0, rh=k.hand(R, 0.97, 0.04, 0.05, wrist=-74.0), rear_toe=-14.0)
    chop_up = stand(weight=0.42, lean=-6.0, rh=k.hand(R, 0.24, -0.62, 0.24, pole=(0.6, 0.2, -0.6), wrist=-10.0))
    chop = stand(front=0.28, rear=-0.24, weight=0.74, drop=0.05, lean=13.0, rh=k.hand(R, 0.88, 0.0, 0.05, wrist=0.0), rear_toe=-16.0)
    chop_held = replace(chop, lean=10.0)
    finger = stand(weight=0.42, lean=-2.0, head=(-3.0, 0.0), rh=k.hand(R, 0.62, -0.16, 0.06, pole=(0.3, 0.7, -0.4), wrist=-52.0))
    think = stand(head=(10.0, 0.0), rh=k.hand(R, 0.30, -0.10, -0.06, pole=(0.5, 0.7, -0.3)), lh=k.hand(L, 0.42, 0.42, 0.05, pole=(0.5, 0.6, -0.3)))
    step = k.pose(root=(0.05, -0.05, 0.0), lean=22.0, head=(-12.0, 0.0), rh=k.hand(R, -0.35, 0.6, 0.2), lh=k.hand(L, -0.3, 0.65, 0.2),
                  rf=k.foot(R, 0.32), lf=k.foot(L, -0.34, 0.03, toe=-24), face="neutral")
    rise = k.air(root=(0.0, 0.05, 0.0), lean=-3.0, head=(-14.0, 0.0), rh=k.hand(R, 0.2, -0.92, 0.12, pole=(0.6, 0.2, -0.6), wrist=-30.0),
                 lh=k.hand(L, 0.0, 0.8, 0.2), rf=k.bfoot(R, 0.12, 0.9), lf=k.bfoot(L, -0.05, 0.98), face="neutral")
    return {c.name: c for c in (
        # The two palms of the tilts, and the great one of the smash.
        _clip("clause_palm", 8, 45, [(0.0, ready), (0.26, palm_in), (0.44, palm), (0.68, palm), (1.0, ready)]),
        _clip("clause_refusal", 12, 55, [(0.0, ready), (0.3, palm_in), (0.44, palm), (0.78, replace(palm, lean=5.0)), (1.0, ready)]),
        _clip("clause_disable", 12, 55, [(0.0, ready), (0.34, replace(palm_in, lean=-8.0)), (0.48, palm), (0.74, palm), (1.0, ready)]),
        # One finger stops the blow.
        _clip("clause_one_finger", 10, 60, [(0.0, ready), (0.12, finger), (0.72, finger), (1.0, ready)]),
        # He is behind you. The chop is small.
        _clip("clause_step_behind", 14, 50, [(0.0, ready), (0.16, step), (0.30, step), (0.42, chop_up), (0.56, chop), (0.78, chop_held), (1.0, ready)]),
        _clip("clause_chop", 8, 45, [(0.0, ready), (0.26, chop_up), (0.44, chop), (0.66, chop_held), (1.0, ready)]),
        _clip("clause_exit", 10, 65, [(0.0, ready), (0.22, step), (0.4, rise), (1.0, rise)]),
        _clip("clause_report", 14, 100, [(0.0, ready), (0.22, think), (0.5, replace(think, head=(4.0, 0.0))), (0.82, think), (1.0, ready)], "front_3q"),
    )}


def geppetto_clips(k: Kit) -> Dict[str, Clip]:
    """The Orchestrator. The baton is in his right fist, and the thread is
    in his left."""
    def stance(**kw) -> Pose:
        return k.braced(**{"front": 0.2, "rear": -0.2, "weight": 0.5, "drop": 0.03, "lean": 2.0, "face": "determined", **kw})

    raised = dict(pole=(0.6, 0.2, -0.6))
    ready = stance(rh=k.hand(R, 0.5, 0.3, 0.12, item=40.0), lh=k.hand(L, 0.3, 0.4, 0.16))
    up_beat = stance(weight=0.36, lean=-9.0, head=(-8.0, 0.0), rh=k.hand(R, 0.12, -0.86, 0.2, item=100.0, **raised), lh=k.hand(L, 0.1, -0.7, 0.3, **raised))
    down_beat = stance(front=0.3, rear=-0.3, weight=0.76, drop=0.08, lean=20.0, rh=k.hand(R, 0.94, 0.16, 0.06, item=-6.0), lh=k.hand(L, -0.2, 0.3, 0.4),
                       rear_toe=-18.0, face="angry")
    point = stance(front=0.26, rear=-0.24, weight=0.66, lean=9.0, rh=k.hand(R, 0.97, 0.02, 0.05, item=0.0), lh=k.hand(L, -0.1, 0.5, 0.35))
    flick = replace(point, lean=5.0, hands={**point.hands, R: k.hand(R, 0.82, -0.18, 0.06, item=34.0)})
    cast = stance(front=0.28, rear=-0.26, weight=0.72, lean=14.0, rh=k.hand(R, -0.1, 0.4, 0.3, item=120.0), lh=k.hand(L, 0.97, 0.04, 0.02))
    haul = stance(front=0.26, rear=-0.3, weight=0.24, drop=0.09, lean=-15.0, head=(6.0, 0.0), rh=k.hand(R, 0.2, 0.2, 0.2, item=70.0),
                  lh=k.hand(L, 0.08, 0.32, 0.25), front_toe=14.0, face="angry")
    bow = stance(front=0.2, rear=-0.2, weight=0.5, drop=0.05, lean=42.0, head=(10.0, 0.0), rh=k.hand(R, -0.4, 0.4, 0.4, item=160.0), lh=k.hand(L, 0.3, 0.4, -0.05), face="smug")
    hung = k.air(root=(0.0, 0.05, 0.0), lean=-6.0, head=(-20.0, 0.0), rh=k.hand(R, 0.25, 0.4, 0.3, item=30.0), lh=k.hand(L, 0.12, -0.96, 0.1, **raised),
                 rf=k.bfoot(R, 0.22, 0.8), lf=k.bfoot(L, -0.1, 0.95))
    place = stance(front=0.26, rear=-0.24, drop=0.2, lean=26.0, head=(-6.0, 0.0), rh=k.hand(R, 0.3, 0.0, 0.3, item=80.0), lh=k.hand(L, 0.6, 0.86, 0.05))
    return {c.name: c for c in (
        _clip("geppetto_downbeat", 12, 52, [(0.0, ready), (0.32, up_beat), (0.46, down_beat), (0.72, replace(down_beat, lean=16.0)), (1.0, ready)]),
        _clip("geppetto_tokens", 14, 52, [(0.0, ready), (0.18, flick), (0.28, point), (0.38, flick), (0.48, point), (0.58, flick), (0.68, point), (1.0, ready)]),
        _clip("geppetto_strings", 13, 50, [(0.0, ready), (0.2, replace(ready, lean=-8.0)), (0.36, cast), (0.52, cast), (0.72, haul), (0.86, haul), (1.0, ready)]),
        _clip("geppetto_strung_up", 10, 65, [(0.0, ready), (0.2, place), (0.38, hung), (1.0, hung)]),
        _clip("geppetto_cue_mark", 10, 58, [(0.0, ready), (0.35, place), (0.62, place), (1.0, ready)]),
        _clip("geppetto_bow", 14, 95, [(0.0, ready), (0.35, bow), (0.7, bow), (1.0, ready)], "front_3q"),
    )}


def wren_clips(k: Kit) -> Dict[str, Clip]:
    """The Generalist. The wrench is heavy, so the body goes first."""
    raised = dict(pole=(0.6, 0.2, -0.6))

    def stance(**kw) -> Pose:
        return k.braced(**{"front": 0.26, "rear": -0.26, "weight": 0.5, "drop": 0.08, "lean": 9.0, "face": "determined", **kw})

    ready = stance(rh=k.hand(R, 0.32, 0.5, 0.16, item=40.0))
    behind = stance(weight=0.26, drop=0.1, lean=-14.0, rh=k.hand(R, -0.5, -0.3, 0.3, item=150.0, **raised), lh=k.hand(L, 0.6, 0.2, 0.1))
    through = stance(front=0.36, rear=-0.34, weight=0.82, drop=0.14, lean=27.0, rh=k.hand(R, 0.92, 0.2, 0.05, item=-12.0), lh=k.hand(L, -0.4, 0.4, 0.35),
                     rear_toe=-24.0, face="angry")
    over = stance(weight=0.4, drop=0.02, lean=-12.0, head=(-10.0, 0.0), rh=k.hand(R, 0.05, -0.92, 0.12, item=110.0, **raised), lh=k.hand(L, 0.12, -0.84, 0.16, **raised))
    slam = stance(front=0.32, rear=-0.3, weight=0.72, drop=0.22, lean=38.0, head=(-12.0, 0.0), rh=k.hand(R, 0.66, 0.66, 0.06, item=-40.0), lh=k.hand(L, 0.56, 0.68, 0.0),
                  rear_toe=-20.0, face="angry")
    tuck = k.air(root=(0.0, 0.08, 0.0), lean=18.0, rh=k.hand(R, 0.9, 0.2, 0.1, item=0.0), lh=k.hand(L, -0.3, 0.5, 0.4), rf=k.bfoot(R, 0.45, 0.45), lf=k.bfoot(L, 0.2, 0.5), face="angry")
    dash = k.pose(root=(0.06, -0.1, 0.0), lean=46.0, head=(-30.0, 0.0), rh=k.hand(R, -0.5, 0.1, 0.3, item=170.0), lh=k.hand(L, 0.8, 0.1, 0.1),
                  rf=k.foot(R, 0.3, 0.05), lf=k.foot(L, -0.5, 0.12, toe=-40), face="determined")
    wings = k.air(root=(0.0, 0.1, 0.0), lean=-8.0, head=(-22.0, 0.0), rh=k.hand(R, 0.25, -0.9, 0.12, item=88.0, **raised), lh=k.hand(L, -0.3, -0.3, 0.6),
                  rf=k.bfoot(R, 0.3, 0.6), lf=k.bfoot(L, -0.12, 0.95), face="happy")
    toss = k.pose(lean=-3.0, head=(-20.0, 0.0), rh=k.hand(R, 0.35, -0.3, 0.2, item=120.0), lh=k.hand_on_waist(L), rf=k.foot(R, 0.1, 0.0, 0.05), lf=k.foot(L, -0.1, 0.0, 0.05), face="happy")
    turn = lambda a: replace(tuck, spin=float(a))
    return {c.name: c for c in (
        _clip("wren_overtighten", 12, 52, [(0.0, ready), (0.32, behind), (0.46, through), (0.74, replace(through, lean=23.0)), (1.0, ready)]),
        _clip("wren_torque", 12, 46, [(0.0, ready), (0.14, behind), (0.28, turn(70)), (0.42, turn(180)), (0.56, turn(290)), (0.70, turn(360)), (1.0, replace(ready, spin=360.0))]),
        _clip("wren_quick_fix", 12, 50, [(0.0, ready), (0.2, dash), (0.48, dash), (0.6, through), (0.8, through), (1.0, ready)]),
        _clip("wren_percussive", 13, 54, [(0.0, ready), (0.34, over), (0.47, slam), (0.78, slam), (1.0, ready)]),
        _clip("wren_updraft", 10, 60, [(0.0, ready), (0.2, slam), (0.36, wings), (1.0, wings)]),
        _clip("wren_toss", 14, 90, [(0.0, ready), (0.3, toss), (0.6, replace(toss, head=(-6.0, 0.0))), (0.8, toss), (1.0, ready)], "front_3q"),
    )}


SIGNATURES: Dict[str, Callable[[Kit], Dict[str, Clip]]] = {"clause": clause_clips, "geppetto": geppetto_clips, "wren": wren_clips}

#: The signature rows of each agent, in sheet order.
SIGNATURE_ROWS: Dict[str, Tuple[str, ...]] = {
    "clause": ("clause_palm", "clause_refusal", "clause_disable", "clause_one_finger", "clause_step_behind", "clause_chop", "clause_exit", "clause_report"),
    "geppetto": ("geppetto_downbeat", "geppetto_tokens", "geppetto_strings", "geppetto_strung_up", "geppetto_cue_mark", "geppetto_bow"),
    "wren": ("wren_overtighten", "wren_torque", "wren_quick_fix", "wren_percussive", "wren_updraft", "wren_toss"),
}

__all__ = ["FIGHTER_ROWS", "SIGNATURE_ROWS", "SIGNATURES"]
