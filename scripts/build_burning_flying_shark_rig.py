#!/usr/bin/env python3
"""Build the burning flying shark's rig document from its SVG.

The SVG ``data/characters/burning_flying_shark/burning_flying_shark.svg`` owns
the art and says where every joint is; ``rigbuild.creature_rig``, with the
``fish`` anatomy, derives the skeleton from it, binds every part to its bone,
and refreshes the SVG's rig catalog. This script supplies only what the
drawing cannot state: the frame, the rows and the clips. It never draws.

    uv run python scripts/build_burning_flying_shark_rig.py

The clips keep the sheet contract the game already reads: the same four rows,
frame counts and durations as before the SVG redesign; ``notice`` and
``windup`` are the telegraph rows the game pins before a fight.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ambition_sprite2d_renderer.rigbuild import fish as F  # noqa: E402
from ambition_sprite2d_renderer.rigbuild.fish import Pose, eyes, track  # noqa: E402

PKG = ROOT / "ambition_sprite2d_renderer"


def idle(i: int, n: int, t: float) -> Pose:
    """Hovering: a slow tail beat, the fins sculling, the flames lazy."""
    p = F.swim(t, tail=8.0, fin=10.0, bob=4.0)
    p["jaw"] = 4.0 + 3.0 * max(0.0, math.sin(math.tau * t + 0.8))
    p["fx.flame"] = 0.85
    p.update(eyes("open"))
    return p


def fly(i: int, n: int, t: float) -> Pose:
    p = F.swim(t, tail=13.0, fin=20.0, bob=6.0, pitch=-2.0)
    p["jaw"] = 3.0
    p["fx.flame"] = 1.0
    p.update(eyes("open"))
    return p


def chomp(i: int, n: int, t: float) -> Pose:
    """Rear back with the jaws wide (the telegraph), lunge, snap shut."""
    p = F.swim(t, tail=10.0, fin=14.0, bob=2.0)
    p["root_x"] = track([0, -12, 16, 22, 10, 0], t)
    p["root_y"] = track([0, -4, 2, 4, 2, 0], t)
    p["body"] += track([0, -12, 6, 8, 3, 0], t)
    p["head"] += track([0, -10, 4, 2, 1, 0], t)
    p["jaw"] = track([4, 30, 36, 2, 8, 4], t)
    p["near_pec"] += track([0, -16, 18, 14, 6, 0], t)
    p["far_pec"] += track([0, -12, 14, 10, 4, 0], t)
    p["fx.flame"] = 1.0
    p["fx.flare"] = track([0, 0.4, 1, 0.8, 0.3, 0], t)
    p["fx.bite"] = track([0, 0, 0.4, 1, 0.3, 0], t)
    # The eye rolls back under its membrane for the bite.
    p.update(eyes("shut" if 0.3 < t < 0.7 else "angry" if 0.05 < t < 0.95 else "open"))
    return p


def dive(i: int, n: int, t: float) -> Pose:
    """Nose down, fins swept back, the tail driving: the flames stream long."""
    p = F.swim(t, beats=2.0, tail=10.0, fin=6.0, bob=3.0, pitch=26.0)
    p["near_pec"] += 22.0
    p["far_pec"] += 18.0
    p["dorsal"] += 8.0
    p["jaw"] = 10.0
    p["root_y"] += 18.0
    p["fx.flame"] = 1.0
    p["fx.flare"] = 1.0
    p["fx.speed"] = 0.75 + 0.25 * math.sin(math.tau * 2.0 * t)
    p.update(eyes("angry"))
    return p


def notice(i: int, n: int, t: float) -> Pose:
    """It has seen you: pulled up short in the air, its head snapped round and
    down onto you, the jaws parted, the fins flung out and the flames flaring.
    The game loops it, so every frame is the whole pose with a shiver."""
    shiver = track([0, 1, -1], t)
    p = F.swim(0.0, tail=0.0, fin=0.0, bob=0.0)
    p["root_x"] = -4.0
    p["root_y"] = -5.0
    p["body"] = -6.0 + 0.5 * shiver
    p["head"] = 8.0 + shiver
    p["jaw"] = 14.0 + 2.0 * shiver
    p["near_pec"] = -24.0 + 2.0 * shiver
    p["far_pec"] = -18.0 - 2.0 * shiver
    p["dorsal"] = -6.0
    p["tail1"] = 6.0
    p["tail2"] = 10.0
    p["fluke"] = 14.0 + 2.0 * shiver
    p["fx.flame"] = 1.0
    p["fx.flare"] = 0.6
    p.update(eyes("angry"))
    return p


def windup(i: int, n: int, t: float) -> Pose:
    """The bite held back: reared away from you with its jaws gaping, the body
    coiled into a bow (the head and the tail both drawn up), the fins
    cocked, the flames roaring. Every frame is the whole pose with a shiver."""
    shiver = track([0, 1, -1], t)
    p = F.swim(0.0, tail=0.0, fin=0.0, bob=0.0)
    p["root_x"] = -14.0 + 0.6 * shiver
    p["root_y"] = -6.0
    p["body"] = -12.0 + 0.8 * shiver
    p["head"] = -12.0
    p["jaw"] = 40.0 + 2.0 * shiver
    p["near_pec"] = -22.0 + 2.0 * shiver
    p["far_pec"] = -16.0 - 2.0 * shiver
    p["dorsal"] = 6.0
    p["tail1"] = 16.0
    p["tail2"] = 22.0 - shiver
    p["fluke"] = 26.0 + 2.0 * shiver
    p["fx.flame"] = 1.0
    p["fx.flare"] = 0.8 + 0.2 * abs(shiver)
    p.update(eyes("angry"))
    return p


def hurt(i: int, n: int, t: float) -> Pose:
    """Struck: thrown back from the blow, the body jack-knifed, the jaws
    flung open, the eye squeezed shut and the flames guttering."""
    s = math.sin(math.pi * t)
    p = F.swim(0.0, tail=0.0, fin=0.0, bob=0.0)
    p["root_x"] = -12.0 * s
    p["root_y"] = -3.0 * s
    p["body"] = 14.0 * s
    p["head"] = -16.0 * s
    p["jaw"] = 4.0 + 22.0 * s
    p["near_pec"] = 20.0 * s
    p["far_pec"] = 16.0 * s
    p["tail1"] = -14.0 * s
    p["tail2"] = -18.0 * s
    p["fluke"] = -20.0 * s
    p["fx.flame"] = 1.0 - 0.6 * s
    p.update(eyes("shut" if 0.15 < t < 0.85 else "open"))
    return p


def death(i: int, n: int, t: float) -> Pose:
    """Its fire goes out: it rolls belly up as it sinks, the jaws slack, the
    fins and tail gone limp."""
    u = t
    p = F.swim(0.0, tail=0.0, fin=0.0, bob=0.0)
    p["root_y"] = 30.0 * u * u
    p["body"] = 30.0 * u
    p["head"] = 12.0 * u
    p["jaw"] = 4.0 + 14.0 * u
    p["near_pec"] = 30.0 * u
    p["far_pec"] = 26.0 * u
    p["dorsal"] = 10.0 * u
    p["tail1"] = 10.0 * u
    p["tail2"] = 14.0 * u
    p["fluke"] = 18.0 * u
    p["fx.flame"] = max(0.0, 1.0 - 1.6 * u)
    p.update(eyes("dead" if u > 0.3 else "open"))
    return p


def transform(i: int, n: int, t: float) -> Pose:
    """Its arrival in this look: it rears and shudders with its jaws wide, and
    the fire catches along its back, flares and settles. The burning sheet
    shows the fire catching; the unlit sheet (`flying_shark`) draws no fire,
    so the same row is the shark shaking itself out."""
    rear = track([0, 1, 1, 0.4, 0], t)
    shiver = math.sin(math.tau * 5.0 * t) * track([0, 1, 1, 0.3, 0], t)
    p = F.swim(t, tail=0.4, fin=0.6, bob=0.0)
    p["root_y"] = -6.0 * rear
    p["body"] = -8.0 * rear + 1.5 * shiver
    p["head"] = -10.0 * rear + 2.0 * shiver
    p["jaw"] = 4.0 + 16.0 * track([0, 1, 0.8, 0.2, 0], t)
    p["near_pec"] = -26.0 * rear + 3.0 * shiver
    p["far_pec"] = -20.0 * rear - 3.0 * shiver
    p["fluke"] = 10.0 * rear + 3.0 * shiver
    p["fx.flame"] = track([0, 0.15, 0.7, 1, 1], t)
    p["fx.flare"] = track([0, 0.2, 1, 0.6, 0], t)
    p.update(eyes("angry" if 0.2 < t < 0.8 else "open"))
    return p


def death_idle(i: int, n: int, t: float) -> Pose:
    """Dead where it came down: the last frame of ``death`` held."""
    return death(0, 1, 1.0)


CLIPS: Dict[str, Callable[[int, int, float], Pose]] = {
    "idle": idle,
    "fly": fly,
    "chomp": chomp,
    "dive": dive,
    "notice": notice,
    "windup": windup,
    "hurt": hurt,
    "death": death,
    "death_idle": death_idle,
    "transform": transform,
}

DEFAULTS: Pose = {"eye.open": 1.0, "jaw": 4.0}

SPEC = F.fish_spec(
    name="burning_flying_shark",
    svg_path=PKG / "data" / "characters" / "burning_flying_shark" / "burning_flying_shark.svg",
    rig_path=PKG / "targets" / "characters" / "rigged" / "burning_flying_shark" / "burning_flying_shark_side.rig.json",
    view_label="Shark - Side Right",
    # Drawn at 620x360 units, published at the size the shark always had.
    scale=0.36,
    svg_center_x=310.0,
    svg_ground_y=340.0,
    frame_size=(223, 130),
    # The old sheet sampled every row as a loop (frame i at t = i / n).
    rows=[
        ("idle", 6, 135, True),
        ("fly", 8, 90, True),
        ("chomp", 6, 82, False),
        ("dive", 8, 82, True),
        # The game holds ``notice`` on first sight of its foe and ``windup``
        # over its bite's startup (the telegraph).
        ("notice", 3, 110, False),
        ("windup", 3, 90, False),
        # Struck, and its death: it drew ``idle`` for both.
        ("hurt", 4, 80, False),
        ("death", 8, 100, False),
        ("death_idle", 1, 100, True),
        # Its arrival in the burning or the unlit look (`<<transform>>`).
        ("transform", 12, 70, False),
    ],
    clips=CLIPS,
    defaults=DEFAULTS,
    jaw_length=22.0,
)


def main(argv: List[str] | None = None) -> int:
    del argv
    for path in F.write(SPEC):
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
