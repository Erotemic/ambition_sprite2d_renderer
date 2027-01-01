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

from ...chargen.ground_contact import kneeling_pose
from ...chargen.motion import Clip, Kit
from ...chargen.pose3d import Pose
from ._clause_motion import clause_clips
from ._geppetto_motion import geppetto_clips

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


#: The rows of an agent that is beaten and not dead: it goes down on one knee,
#: and stays there to get its breath. The loop's middle is the end of
#: ``kneel_down`` (`rhai/bossofthegame.rhai`, ``KNEEL_TICKS``). ``kneel_rise`` is
#: how it gets up when the show is over.
YIELD_ROWS: Tuple[str, ...] = ("kneel_down", "kneel_hurt", "kneel_rise")


def yield_clips(k: Kit) -> Dict[str, Clip]:
    ribs = k.hand(L, 0.16, 0.34, -0.16, pole=(0.8, 0.4, -0.2))

    def knee(lean: float, nod: float, face: str = "pained") -> Pose:
        return kneeling_pose(k, lean=lean, head=(nod, 0.0), face=face, rh=k.hand(R, 0.50, 0.50, 0.10, pole=(0.5, 0.6, 0.4)), lh=ribs)

    struck = k.braced(front=0.18, rear=-0.30, weight=0.24, drop=0.05, lean=-16.0, head=(-10.0, 0.0), face="pained", rh=k.hand(R, 0.30, 0.20, 0.30), lh=ribs)
    buckle = k.braced(front=0.34, rear=-0.34, weight=0.6, drop=0.20, lean=30.0, head=(14.0, 0.0), face="pained", rh=k.hand(R, 0.46, 0.56, 0.12), lh=ribs)
    low, high = knee(30.0, 22.0), knee(21.0, 12.0)
    # The hand on the raised knee pushes, the hips come up first, and the back
    # straightens last.
    push = knee(40.0, 8.0, "determined")
    hips = k.braced(front=0.32, rear=-0.26, weight=0.68, drop=0.17, lean=36.0, head=(6.0, 0.0), face="pained", rh=k.hand(R, 0.44, 0.52, 0.12), lh=ribs)
    sway = k.braced(front=0.16, rear=-0.14, weight=0.4, drop=0.03, lean=-7.0, head=(6.0, 0.0), face="pained", rh=k.hand(R, 0.22, 0.60, 0.22), lh=ribs)
    up = k.braced(front=0.10, rear=-0.10, weight=0.5, drop=0.01, lean=2.0, face="neutral", rh=k.hand(R, 0.14, 0.74, 0.16), lh=k.hand(L, -0.04, 0.76, 0.18))
    return {c.name: c for c in (
        _clip("kneel_down", 10, 56, [(0.0, struck), (0.22, struck), (0.52, buckle), (0.76, knee(38.0, 28.0)), (1.0, low)]),
        _clip("kneel_rise", 16, 72, [(0.0, high), (0.16, low), (0.36, push), (0.56, hips), (0.78, sway), (1.0, up)]),
        _clip("kneel_hurt", 12, 93, [(0.0, high), (0.5, low), (1.0, high)], loop=True),
    )}


SIGNATURES: Dict[str, Callable[[Kit], Dict[str, Clip]]] = {"clause": clause_clips, "geppetto": geppetto_clips, "wren": wren_clips}

#: The signature rows of each agent, in sheet order.
SIGNATURE_ROWS: Dict[str, Tuple[str, ...]] = {
    "clause": ("clause_palm", "clause_refusal", "clause_disable", "clause_one_finger", "clause_step_behind", "clause_chop", "clause_exit", "clause_report"),
    "geppetto": ("grab_dash", "geppetto_downbeat", "geppetto_tokens", "geppetto_strings", "geppetto_strung_up", "geppetto_cue_mark", "geppetto_bow", "geppetto_reply", "geppetto_pendulum"),
    "wren": ("wren_overtighten", "wren_torque", "wren_quick_fix", "wren_percussive", "wren_updraft", "wren_toss"),
}

__all__ = ["FIGHTER_ROWS", "SIGNATURE_ROWS", "SIGNATURES", "YIELD_ROWS", "yield_clips"]
