"""The Analyst's own moves: stillness, then one exact thing.

He does not make a fist and he does not hurry. Each move turns him through the
drawn views (``Clip.turn``: 45 is the front three-quarter, 90 the side, 135 the
back three-quarter), so that his mask, his cape and his coat all show. The
strike itself is always on the side, where its volume is.

The moves are ``game/ambition_content/assets/data/movesets/clause.ron``. A key at
a strike's time is that move's contact; change the two together.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, Sequence, Tuple

from ...chargen.motion import Clip, Kit
from ...chargen.pose3d import Pose

R, L = "right", "left"
Keys = Sequence[Tuple[float, Pose]]
Turn = Tuple[Tuple[float, float], ...]


def _clip(name: str, frames: int, ms: int, keys: Keys, turn: Turn = (), view: str = "side") -> Clip:
    return Clip(name, frames, ms, False, list(keys), view, "special", turn=turn)


def clause_clips(k: Kit) -> Dict[str, Clip]:
    raised = dict(pole=(0.6, 0.2, -0.6))
    #: His idle hand is behind his back.
    behind = k.hand(L, -0.34, 0.62, -0.10, pole=(0.9, 0.3, -0.5))
    still = dict(front=0.14, rear=-0.14, drop=0.01, spread=0.05)

    def stand(**kw) -> Pose:
        return k.braced(**{**still, "weight": 0.5, "lean": 0.0, "lh": behind, "face": "neutral", **kw})

    ready = stand(rh=k.hand(R, 0.16, 0.66, 0.12))

    # The palm: it is loaded at the hip with the shoulder turned away, and the
    # whole body arrives with it.
    load = stand(front=0.2, rear=-0.28, weight=0.16, drop=0.075, lean=-12.0, head=(8.0, 0.0),
                 rh=k.hand(R, -0.22, 0.36, 0.20, wrist=-70.0), lh=k.hand(L, 0.66, 0.02, 0.05, wrist=-40.0))
    palm = stand(front=0.44, rear=-0.36, weight=0.82, drop=0.10, lean=15.0, head=(-9.0, 0.0), rear_toe=-24.0,
                 rh=k.hand(R, 0.99, -0.02, 0.03, wrist=-82.0), lh=k.hand(L, -0.46, 0.40, 0.26, pole=(0.8, 0.2, -0.6)))
    palm_rings = replace(palm, lean=10.0, head=(-5.0, 0.0))

    # The refusal: the hand is drawn across him as if he closed a book, and
    # opens at arm's length. He looks over it.
    closing = stand(front=0.18, rear=-0.34, weight=0.08, drop=0.12, lean=-18.0, head=(12.0, 0.0),
                    rh=k.hand(R, 0.10, -0.42, -0.42, pole=(0.3, 0.8, -0.2), wrist=-30.0), lh=behind)
    refuse = stand(front=0.52, rear=-0.40, weight=0.84, drop=0.13, lean=19.0, head=(-13.0, 0.0), rear_toe=-28.0,
                   rh=k.hand(R, 1.0, -0.10, 0.04, wrist=-86.0), lh=behind)
    refuse_held = replace(refuse, lean=11.0, head=(-8.0, 0.0))

    # The pulse: two fingers level with his eyes, and he does not step.
    aim = stand(weight=0.40, lean=-5.0, head=(5.0, 0.0), rh=k.hand(R, 0.34, -0.40, 0.08, pole=(0.3, 0.8, -0.3), wrist=-10.0))
    pulse = stand(front=0.24, rear=-0.24, weight=0.66, drop=0.04, lean=5.0, head=(-3.0, 0.0),
                  rh=k.hand(R, 0.99, -0.20, 0.03, wrist=6.0))
    recoil = replace(pulse, lean=-5.0, hands={**pulse.hands, R: k.hand(R, 0.80, -0.46, 0.05, wrist=34.0)})

    # One finger. He does not look at the blow.
    finger = stand(weight=0.34, lean=-3.0, head=(-2.0, 24.0), rh=k.hand(R, 0.93, -0.26, 0.02, pole=(0.3, 0.8, -0.3), wrist=-40.0))
    finger_took = replace(finger, lean=-6.0, head=(2.0, 24.0), hands={**finger.hands, R: k.hand(R, 0.80, -0.26, 0.03, pole=(0.3, 0.8, -0.3), wrist=-46.0)})

    # A good place to stop. Two fingers go to his brow, and he is gone.
    brow = stand(front=0.10, rear=-0.10, lean=2.0, head=(9.0, 0.0),
                 rh=k.hand(R, 0.26, -0.44, -0.16, pole=(0.7, 0.6, -0.2), wrist=26.0))
    # He is there, with his back to you, and he has been there for some time.
    arrived = stand(front=0.07, rear=-0.09, drop=0.03, lean=-4.0, head=(15.0, 0.0), rh=k.hand(R, 0.04, 0.80, 0.14))
    noticed = replace(arrived, lean=-1.0, head=(2.0, -20.0))
    chop_up = stand(front=0.20, rear=-0.26, weight=0.26, drop=0.05, lean=-13.0, head=(7.0, 0.0),
                    rh=k.hand(R, 0.06, -0.88, 0.22, wrist=-6.0, **raised))
    chop = stand(front=0.40, rear=-0.34, weight=0.80, drop=0.09, lean=17.0, head=(-8.0, 0.0), rear_toe=-22.0,
                 rh=k.hand(R, 0.88, -0.40, 0.02, wrist=14.0))
    chop_held = replace(chop, lean=13.0)
    walked_on = stand(front=0.12, rear=-0.12, lean=-2.0, head=(6.0, 14.0), rh=k.hand(R, 0.24, 0.52, 0.18))

    # The door in the air: he turns once as he goes up through it.
    coil = stand(front=0.12, rear=-0.14, drop=0.17, lean=22.0, head=(-20.0, 0.0), rh=k.hand(R, -0.30, 0.62, 0.22), lh=k.hand(L, -0.26, 0.66, 0.22))
    rise = k.air(root=(0.0, 0.06, 0.0), lean=-5.0, head=(-22.0, 0.0), rh=k.hand(R, 0.16, -0.99, 0.06, wrist=-10.0, **raised),
                 lh=k.hand(L, -0.18, 0.86, 0.10), rf=k.bfoot(R, 0.20, 0.74, toe=26), lf=k.bfoot(L, -0.10, 1.0, toe=34), face="neutral")
    hang = replace(rise, lean=2.0, head=(-8.0, 0.0))

    # The report.
    reading = stand(head=(12.0, 0.0), rh=k.hand(R, 0.30, -0.10, -0.06, pole=(0.5, 0.7, -0.3)),
                    lh=k.hand(L, 0.42, 0.42, 0.05, pole=(0.5, 0.6, -0.3)))
    done = stand(lean=-3.0, head=(-6.0, 0.0), rh=k.hand(R, 0.62, -0.30, 0.22, pole=(0.5, 0.7, -0.3), wrist=-40.0))

    return {c.name: c for c in (
        _clip("clause_palm", 9, 40, [(0.0, ready), (0.20, load), (0.42, palm), (0.66, palm_rings), (1.0, ready)],
              ((0.0, 90.0), (0.12, 135.0), (0.28, 90.0), (0.60, 90.0), (0.74, 45.0), (1.0, 90.0))),
        _clip("clause_refusal", 15, 44, [(0.0, ready), (0.26, closing), (0.34, closing), (0.44, refuse), (0.76, refuse_held), (1.0, ready)],
              ((0.0, 90.0), (0.14, 45.0), (0.32, 45.0), (0.40, 90.0), (0.72, 90.0), (0.84, 45.0), (1.0, 90.0))),
        _clip("clause_disable", 15, 44, [(0.0, ready), (0.24, aim), (0.36, aim), (0.47, pulse), (0.56, recoil), (0.78, recoil), (1.0, ready)],
              ((0.0, 90.0), (0.12, 45.0), (0.34, 45.0), (0.42, 90.0), (0.74, 90.0), (0.86, 45.0), (1.0, 90.0))),
        _clip("clause_one_finger", 12, 52, [(0.0, ready), (0.11, finger), (0.24, finger), (0.34, finger_took), (0.72, finger), (1.0, ready)],
              ((0.0, 90.0), (0.08, 45.0), (0.80, 45.0), (1.0, 90.0))),
        _clip("clause_step_behind", 18, 48, [
            (0.0, ready), (0.10, brow), (0.23, brow), (0.24, arrived), (0.33, arrived), (0.39, noticed), (0.46, chop_up),
            (0.53, chop), (0.66, chop_held), (0.84, walked_on), (1.0, ready)],
              ((0.0, 90.0), (0.05, 45.0), (0.23, 45.0), (0.235, 135.0), (0.40, 135.0), (0.46, 90.0), (0.68, 90.0), (0.76, 45.0), (0.94, 45.0), (1.0, 90.0))),
        _clip("clause_chop", 9, 40, [(0.0, ready), (0.24, chop_up), (0.44, chop), (0.66, chop_held), (1.0, ready)],
              ((0.0, 90.0), (0.14, 45.0), (0.32, 90.0), (0.64, 90.0), (0.78, 135.0), (1.0, 90.0))),
        _clip("clause_exit", 14, 44, [(0.0, ready), (0.18, coil), (0.32, rise), (0.62, rise), (1.0, hang)],
              ((0.0, 90.0), (0.14, 45.0), (0.27, 45.0), (0.34, 90.0), (0.46, 135.0), (0.60, 90.0), (0.74, 45.0), (1.0, 45.0))),
        _clip("clause_report", 14, 100, [(0.0, ready), (0.20, reading), (0.44, replace(reading, head=(3.0, 0.0))), (0.70, reading), (0.82, done), (0.92, done), (1.0, ready)], view="front_3q"),
    )}
