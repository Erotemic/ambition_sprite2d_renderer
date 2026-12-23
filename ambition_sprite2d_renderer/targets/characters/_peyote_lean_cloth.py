"""What hangs from Peyote Lean and follows late: the duster, the shoulder cape,
the tail, his ears, the tag on his muzzle.

A hanging piece is three links. Each link wants to hang where its weight, the
air he moves through and the body it hangs from would put it, and gets there
as a damped spring; a link further down is slower, so a swing runs down the
cloth and the hem comes last. The state is a function of the row alone: a loop
starts from its own steady swing, and a one-shot starts from the cloth at
rest.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, List, Sequence, Tuple

Point = Tuple[float, float]


@dataclass(frozen=True)
class Hang:
    """``rest``: the headings (clockwise from down) of its three links when he
    stands. ``speed``: how fast each link answers (rad/s). ``air``: how much
    the air moves each link. ``follow``: how much it turns with the body.
    ``most``: the furthest it swings from rest. ``length``: sheet units; it is
    kept off the floor. ``damp``: 1 does not swing past its place."""

    rest: Tuple[float, float, float]
    speed: Tuple[float, float, float] = (15.0, 11.0, 8.5)
    air: Tuple[float, float, float] = (0.6, 0.95, 1.2)
    follow: float = 0.45
    most: float = 100.0
    length: float = 0.0
    damp: float = 0.62


@dataclass(frozen=True)
class Drive:
    """One moment of what a piece hangs from: the ``anchor`` in sheet units, the
    ``turn`` of the body there, the ``wind`` (the air's push against the
    weight of the cloth: +x back, +y up) and a ``push`` in degrees."""

    anchor: Point
    turn: float
    wind: Point = (0.0, 0.0)
    push: float = 0.0


#: An anchor that moves this fast (sheet units a second) feels as much push from
#: the air as the cloth weighs.
AIR_SPEED = 2600.0
STEP = 1.0 / 120.0


def _wrap(a: float) -> float:
    return (a + 180.0) % 360.0 - 180.0


def _goal(hang: Hang, link: int, drive: Drive, velocity: Point) -> float:
    back = drive.wind[0] + velocity[0] / AIR_SPEED
    up = drive.wind[1] + velocity[1] / AIR_SPEED
    k = hang.air[link]
    blown = math.degrees(math.atan2(back * k, max(0.12, 1.0 - up * k)))
    turn = _wrap(drive.turn)
    # Upright, cloth hangs by its weight; as he goes over, it goes with him.
    follow = hang.follow + (0.96 - hang.follow) * min(1.0, max(0.0, (abs(turn) - 25.0) / 45.0))
    swing = blown * (1.0 - 0.6 * min(1.0, abs(turn) / 90.0)) + drive.push
    return hang.rest[link] + follow * turn + max(-hang.most, min(hang.most, swing))


def _off_floor(heads: List[float], hang: Hang, anchor: Point, turn: float) -> None:
    """Lay each link that would go through the floor along it, the way it leans."""
    y = anchor[1]
    size = hang.length / 3.0
    for i, h in enumerate(heads):
        room = -10.0 - y
        if size and math.cos(math.radians(h)) * size > room:
            c = max(-0.5, min(1.0, room / size))
            lay = math.degrees(math.acos(c))
            lean = _wrap(h) if abs(_wrap(h)) > 8.0 else (_wrap(turn) or 1.0)
            heads[i] = h - _wrap(h) + math.copysign(lay, lean)
        y += math.cos(math.radians(heads[i])) * size


def swing(hang: Hang, drive_at: Callable[[float], Drive], count: int, frame_seconds: float, loop: bool) -> List[Tuple[float, float, float]]:
    """The headings of the three links at each frame of a row. ``drive_at``
    takes the time in the row, zero to one."""
    span = count if loop else max(1, count - 1)
    per = max(2, round(frame_seconds / STEP))
    dt = frame_seconds / per
    total = span * per
    drives = [drive_at(i / total) for i in range(total + 1)]

    def velocity(i: int) -> Point:
        a, b = drives[max(0, i - 1)], drives[min(total, i + 1)]
        n = min(total, i + 1) - max(0, i - 1)
        return ((b.anchor[0] - a.anchor[0]) / (n * dt), (b.anchor[1] - a.anchor[1]) / (n * dt))

    first = drives[0]
    heads = [_goal(hang, k, first, (0.0, 0.0)) for k in range(3)]
    if not loop:
        _off_floor(heads, hang, first.anchor, first.turn)
    rate = [0.0, 0.0, 0.0]
    out: List[Tuple[float, float, float]] = []

    def step(i: int) -> None:
        v = velocity(i)
        for k in range(3):
            w = hang.speed[k]
            goal = _goal(hang, k, drives[i], v)
            # A body that turns right over takes its cloth round with it.
            goal = heads[k] + _wrap(goal - heads[k]) if abs(goal - heads[k]) > 200.0 else goal
            rate[k] += (w * w * (goal - heads[k]) - 2.0 * hang.damp * w * rate[k]) * dt
            heads[k] += rate[k] * dt
        _off_floor(heads, hang, drives[i].anchor, drives[i].turn)

    if loop:
        for _ in range(3):
            for i in range(total):
                step(i)
    for i in range(total + 1):
        if i % per == 0 and len(out) < count:
            out.append((heads[0], heads[1], heads[2]))
        step(min(i, total))
    return out


def shape(heads: Sequence[float], rest: Sequence[float], step: float = 9.0) -> Tuple[float, float, float]:
    """(the turn of the whole piece, its bend half way down, its bend at the
    end). The bends are kept to a grid, so frames share pictures; the turn
    takes up what the grid drops, so the hem stays in its place."""
    a, b, c = (h - r for h, r in zip(heads, rest))
    mid, tip = b - a, c - a
    m, t = round(mid / step) * step, round(tip / step) * step
    lost = (mid - m) * 0.4 + (tip - t) * 0.25
    return a + lost, m, t


__all__ = ["Drive", "Hang", "shape", "swing"]
