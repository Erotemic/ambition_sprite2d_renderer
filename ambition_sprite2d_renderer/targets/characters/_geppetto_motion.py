"""The Orchestrator keeps time with his right hand and pulls with his left."""

from dataclasses import replace
from typing import Dict
from ...chargen.motion import Clip, Kit
from ...chargen.pose3d import Pose

R, L = "right", "left"


def geppetto_clips(k: Kit) -> Dict[str, Clip]:
    """The Orchestrator. The baton is in his right fist, and the thread is
    in his left."""

    def stance(**kw) -> Pose:
        return k.braced(
            **{
                "front": 0.2,
                "rear": -0.2,
                "weight": 0.5,
                "drop": 0.03,
                "lean": 2.0,
                "face": "determined",
                **kw,
            }
        )

    raised = dict(pole=(0.6, 0.2, -0.6))
    ready = stance(
        rh=k.hand(R, 0.5, 0.3, 0.12, item=40.0), lh=k.hand(L, 0.3, 0.4, 0.16)
    )
    up_beat = stance(
        weight=0.36,
        lean=-9.0,
        head=(-8.0, 0.0),
        rh=k.hand(R, 0.12, -0.86, 0.2, item=100.0, **raised),
        lh=k.hand(L, 0.1, -0.7, 0.3, **raised),
    )
    down_beat = stance(
        front=0.3,
        rear=-0.3,
        weight=0.76,
        drop=0.08,
        lean=20.0,
        rh=k.hand(R, 0.94, 0.16, 0.06, item=-6.0),
        lh=k.hand(L, -0.2, 0.3, 0.4),
        rear_toe=-18.0,
        face="angry",
    )
    point = stance(
        front=0.26,
        rear=-0.24,
        weight=0.66,
        lean=9.0,
        rh=k.hand(R, 0.97, 0.02, 0.05, item=0.0),
        lh=k.hand(L, -0.1, 0.5, 0.35),
    )
    flick = replace(
        point,
        lean=5.0,
        hands={**point.hands, R: k.hand(R, 0.82, -0.18, 0.06, item=34.0)},
    )
    cast = stance(
        front=0.28,
        rear=-0.26,
        weight=0.72,
        lean=14.0,
        rh=k.hand(R, -0.1, 0.4, 0.3, item=120.0),
        lh=k.hand(L, 0.97, 0.04, 0.02),
    )
    haul = stance(
        front=0.26,
        rear=-0.3,
        weight=0.24,
        drop=0.09,
        lean=-15.0,
        head=(6.0, 0.0),
        rh=k.hand(R, 0.2, 0.2, 0.2, item=70.0),
        lh=k.hand(L, 0.08, 0.32, 0.25),
        front_toe=14.0,
        face="angry",
    )
    bow = stance(
        front=0.2,
        rear=-0.2,
        weight=0.5,
        drop=0.05,
        lean=42.0,
        head=(10.0, 0.0),
        rh=k.hand(R, -0.4, 0.4, 0.4, item=160.0),
        lh=k.hand(L, 0.3, 0.4, -0.05),
        face="smug",
    )
    hung = k.air(
        root=(0.0, 0.05, 0.0),
        lean=-6.0,
        head=(-20.0, 0.0),
        rh=k.hand(R, 0.25, 0.4, 0.3, item=30.0),
        lh=k.hand(L, 0.53, -0.84, 0.16, **raised),
        rf=k.bfoot(R, 0.37, 0.54, toe=16),
        lf=k.bfoot(L, -0.27, 0.94, toe=29),
    )
    place = stance(
        front=0.26,
        rear=-0.24,
        drop=0.2,
        lean=26.0,
        head=(-6.0, 0.0),
        rh=k.hand(R, 0.3, 0.0, 0.3, item=80.0),
        lh=k.hand(L, 0.6, 0.86, 0.05),
    )
    # The left hand sets the distance. The baton marks contact.
    high = stance(
        weight=0.62,
        lean=-4,
        head=(-17, 0),
        front_lift=0.10,
        front_toe=15,
        rh=k.hand(R, 0.28, -0.92, 0.14, item=82, **raised),
        lh=k.hand(L, -0.28, 0.43, 0.41),
    )
    low = stance(
        weight=0.78,
        front=0.38,
        rear=-0.38,
        drop=0.32,
        lean=29,
        head=(-15, 0),
        rh=k.hand(R, 0.78, 0.56, 0.08, item=-22),
        lh=k.hand(L, -0.54, -0.25, 0.34),
        rear_toe=-19,
    )
    sweep = stance(
        weight=0.46,
        front=0.37,
        rear=-0.4,
        drop=0.25,
        lean=13,
        rh=k.hand(R, -0.67, 0.42, 0.25, item=211),
        lh=k.hand(L, 0.68, 0.46, 0.08),
    )
    gather = stance(
        weight=0.2,
        lean=-12,
        front_lift=0.18,
        front_toe=23,
        drop=0.14,
        rh=k.hand(R, -0.57, -0.35, 0.32, item=145, **raised),
        lh=k.hand(L, 0.71, -0.23, 0.15),
    )
    skim = stance(
        front=0.52,
        rear=-0.4,
        weight=0.76,
        drop=0.19,
        lean=37,
        head=(-16, 0),
        rh=k.hand(R, 0.78, -0.37, 0.10, item=7),
        lh=k.hand(L, -0.64, 0.16, 0.16),
        rear_toe=-30,
    )
    cross = stance(
        weight=0.47,
        lean=-4,
        drop=0.14,
        rh=k.hand(R, 0.12, 0.51, 0.04, item=-42),
        lh=k.hand(L, 0.23, 0.05, 0.3),
    )
    flourish = stance(
        lean=-6,
        weight=0.56,
        head=(-15, 0),
        rh=k.hand(R, 0.43, -0.78, 0.23, item=66, **raised),
        lh=k.hand(L, -0.33, -0.74, 0.36, **raised),
    )
    low_note = replace(
        point, hands={**point.hands, R: k.hand(R, 0.9, 0.31, 0.08, item=-22)}
    )
    high_note = replace(
        point, hands={**point.hands, R: k.hand(R, 0.86, -0.31, 0.11, item=25)}
    )
    coil = k.air(
        lean=14,
        head=(-7, 0),
        rf=k.bfoot(R, 0.45, 0.48),
        lf=k.bfoot(L, -0.25, 0.55),
        rh=k.hand(R, 0.2, 0.2, 0.32, item=118),
        lh=k.hand(L, 0.38, 0.32, 0.18),
    )
    fan = k.air(
        lean=-10,
        rf=k.bfoot(R, 0.5, 0.71),
        lf=k.bfoot(L, -0.5, 0.68),
        rh=k.hand(R, 0.92, 0.0, 0.12, item=0),
        lh=k.hand(L, -0.88, 0.03, 0.13),
    )
    back = k.air(
        lean=16,
        head=(-14, 0),
        rf=k.bfoot(R, 0.36, 0.7),
        lf=k.bfoot(L, -0.71, 0.32),
        rh=k.hand(R, -0.91, 0.14, 0.18, item=170),
        lh=k.hand(L, 0.66, -0.14, 0.22),
    )
    reach = k.air(
        lean=-8,
        head=(-19, 0),
        rf=k.bfoot(R, 0.07, 0.98),
        lf=k.bfoot(L, -0.43, 0.55),
        rh=k.hand(R, 0.46, -0.88, 0.18, item=85, **raised),
        lh=k.hand(L, -0.2, 0.74, 0.25),
    )
    dive = k.air(
        lean=26,
        head=(11, 0),
        rf=k.bfoot(R, -0.42, 0.61),
        lf=k.bfoot(L, -0.65, 0.36),
        rh=k.hand(R, 0.78, 0.63, 0.12, item=-71),
        lh=k.hand(L, -0.91, -0.32, 0.19, **raised),
    )

    def beat(name, count, keys, ms=40, view="side"):
        return Clip(name, count, ms, False, list(keys), view, "special")

    return {
        c.name: c
        for c in (
            beat(
                "jab",
                7,
                [(0, ready), (0.18, flick), (0.3, point), (0.45, point), (1, ready)],
            ),
            beat(
                "geppetto_reply",
                8,
                [
                    (0, point),
                    (0.16, cross),
                    (0.36, high_note),
                    (0.6, flick),
                    (1, ready),
                ],
            ),
            beat(
                "attack_side",
                9,
                [
                    (0, ready),
                    (0.16, gather),
                    (0.32, point),
                    (0.45, point),
                    (0.64, flick),
                    (1, ready),
                ],
            ),
            beat(
                "attack_up",
                10,
                [
                    (0, ready),
                    (0.16, place),
                    (0.31, high),
                    (0.48, flourish),
                    (0.74, flick),
                    (1, ready),
                ],
            ),
            beat(
                "attack_down",
                10,
                [
                    (0, ready),
                    (0.13, cross),
                    (0.30, low),
                    (0.48, low),
                    (0.75, place),
                    (1, ready),
                ],
            ),
            beat(
                "dash_attack",
                12,
                [
                    (0, ready),
                    (0.14, gather),
                    (0.25, skim),
                    (0.43, skim),
                    (0.68, low),
                    (1, ready),
                ],
                48,
            ),
            beat(
                "geppetto_downbeat",
                15,
                [
                    (0, ready),
                    (0.2, gather),
                    (0.28, up_beat),
                    (0.36, down_beat),
                    (0.48, low_note),
                    (0.63, down_beat),
                    (1, ready),
                ],
                48,
            ),
            beat(
                "smash_up",
                14,
                [
                    (0, ready),
                    (0.20, place),
                    (0.27, cross),
                    (0.36, flourish),
                    (0.49, high),
                    (0.62, flourish),
                    (1, ready),
                ],
                50,
            ),
            beat(
                "smash_down",
                15,
                [
                    (0, ready),
                    (0.18, up_beat),
                    (0.28, low),
                    (0.4, sweep),
                    (0.56, place),
                    (1, ready),
                ],
                50,
                "front_3q",
            ),
            beat(
                "air_neutral",
                13,
                [
                    (0, coil),
                    (0.15, fan),
                    (0.33, replace(fan, spin=145)),
                    (0.56, replace(fan, spin=312)),
                    (0.71, replace(fan, spin=360)),
                    (1, replace(coil, spin=360)),
                ],
            ),
            beat(
                "air_forward",
                12,
                [
                    (0, coil),
                    (0.17, reach),
                    (0.33, fan),
                    (0.46, replace(fan, lean=21)),
                    (0.65, dive),
                    (1, coil),
                ],
                48,
            ),
            beat(
                "air_back",
                12,
                [
                    (0, coil),
                    (0.14, fan),
                    (0.26, back),
                    (0.4, back),
                    (0.69, coil),
                    (1, hung),
                ],
                46,
            ),
            beat(
                "air_up",
                11,
                [(0, coil), (0.26, reach), (0.42, reach), (0.64, hung), (1, coil)],
                44,
            ),
            beat(
                "air_down",
                14,
                [
                    (0, fan),
                    (0.23, coil),
                    (0.32, dive),
                    (0.5, dive),
                    (0.68, coil),
                    (1, hung),
                ],
                48,
            ),
            beat(
                "geppetto_tokens",
                16,
                [
                    (0, ready),
                    (0.10, flick),
                    (0.22, low_note),
                    (0.35, up_beat),
                    (0.45, point),
                    (0.56, cross),
                    (0.68, high_note),
                    (0.81, flick),
                    (1, ready),
                ],
                44,
            ),
            beat(
                "geppetto_strings",
                16,
                [
                    (0, ready),
                    (0.12, gather),
                    (0.28, cast),
                    (0.41, cast),
                    (0.52, haul),
                    (0.66, haul),
                    (0.84, flick),
                    (1, ready),
                ],
                44,
            ),
            beat(
                "geppetto_strung_up",
                14,
                [
                    (0, coil),
                    (0.17, coil),
                    (0.25, hung),
                    (0.46, replace(hung, lean=-18)),
                    (0.7, hung),
                    (0.82, fan),
                    (1, coil),
                ],
                50,
            ),
            beat(
                "geppetto_cue_mark",
                12,
                [
                    (0, ready),
                    (0.13, up_beat),
                    (0.32, place),
                    (0.49, place),
                    (0.66, flourish),
                    (1, ready),
                ],
                49,
                "front_3q",
            ),
            beat(
                "geppetto_pendulum",
                14,
                [
                    (0, fan),
                    (0.16, coil),
                    (0.29, dive),
                    (0.48, dive),
                    (0.64, coil),
                    (0.78, hung),
                    (1, fan),
                ],
                45,
            ),
            beat(
                "geppetto_bow",
                16,
                [
                    (0, ready),
                    (0.18, flourish),
                    (0.36, bow),
                    (0.65, bow),
                    (0.83, flourish),
                    (1, ready),
                ],
                85,
                "front_3q",
            ),
        )
    }
