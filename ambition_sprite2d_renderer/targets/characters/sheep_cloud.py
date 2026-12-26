"""A cloud sheep of Hobford: what a fell sheep becomes when it is killed.

Hobford's sheep are cloud sheep (Jon, 2026-11-20): struck down, a sheep
rises into the air as a cloud. This is the cloud: the sheep's own fleece
(`_cloud_sheep_art`) grown to a whole cumulus with a flat base, with the
sheep still in it. Its long black face looks out of the front with its eyes
shut, its ear and its topknot are its own, and its four black legs hang.

Rows: `idle` billows (each tuft swells and settles in its own time) and the
legs hang and sway; `walk` is the same drift with the legs paddling at the
air; `hit` blows the tufts apart and the eyes open; `transform` takes up the
sheep where `fell_sheep`'s own rows let it go, and fills out to the cloud;
`death` lets the cloud come apart and shrink away.

It is published as parts. The billowing fleece is a flipbook, since each of
its tufts moves in its own way. The cloud faces right, its hooves on `FOOT`.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from . import _cloud_sheep_art as art
from .fell_sheep import SWOLLEN
from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase, smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = "sheep_cloud"
FRAME_SIZE = (312, 208)
#: The soles of the hanging hooves, and the middle of the fleece.
FOOT = 192.0
ROOT = (142.0, 110.0)
#: The cloud at rest, from its crown to its hooves.
BODY_BOX = (22, 33, 284, 192)

ROWS: List[Tuple[str, int, int]] = [
    ("idle", 24, 85),
    ("walk", 24, 60),
    ("hit", 5, 60),
    ("death", 12, 70),
    ("transform", 12, 70),
]
LOOPS = {"idle", "walk"}
TWEENS = ["idle", "walk"]
#: The cloud's head comes straight out of the fleece, and it eats no grass.
PARENTS = {name: parent for name, parent in art.PARENTS.items() if name not in ("neck", "grass")} | {"head": "fleece"}
#: Each leg's hip from the fleece's middle, on the sheep and on the cloud.
HIPS = {
    "near_hind": ((-32, 20), (-54, 22)), "near_fore": ((28, 20), (48, 22)),
    "far_hind": ((-20, 18), (-34, 20)), "far_fore": ((40, 18), (68, 20)),
}

ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Cloud Sheep"},
    "body": {
        "body_plan": "cloud",
        "body_kind": "Floating",
        "mass_class": "Light",
        "traits": ["animal", "sheep", "cloud", "floating"],
        "locomotion_hint": "Float",
    },
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["animal", "art"],
    "authoring_description": (
        "A cloud sheep of Hobford: a fell sheep after it is killed, risen into the air as a small cumulus. White and "
        "sunlit on top, flat and blue-grey below, with the sheep's black face looking out of the front, eyes shut, and "
        "its four black legs hanging under the cloud. It billows and drifts; struck, it blows apart and gathers again."
    ),
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "combat.hurt": {"animation": "hit", "events": []},
        "combat.death": {"animation": "death", "events": []},
    },
}


@dataclass(frozen=True)
class Pose:
    """`grow` is how much of a cloud it is (`SWOLLEN` as it leaves the
    sheep); `billow` a loop's time; `spread` blows the tufts apart; `sway`
    each hoof's swing; `gone` 0 to 1 as it comes apart."""

    sway: Tuple[float, float, float, float]
    grow: float = 1.0
    billow: float | None = None
    spread: float = 0.0
    eye: str = "shut"
    nod: float = 0.0
    ear: float = 0.0
    bob: float = 0.0
    kick: float = 0.0
    gone: float = 0.0


def _pose(anim: str, i: int, n: int) -> Pose:
    t = frame_phase(i, n, anim in LOOPS)
    a = math.tau * t
    if anim in LOOPS:
        drift = dict(billow=round(t, 4), bob=2.4 * math.sin(a), nod=2.4 * math.sin(a - 0.9), ear=6.0 * math.sin(a - 1.6))
        if anim == "idle":
            return Pose(sway=tuple(4.0 * math.sin(a - late) for late in (0.4, 0.9, 1.3, 1.8)), **drift)
        # Paddling at the air, in diagonal pairs.
        pair = 9.0 * math.sin(2 * a)
        return Pose(sway=(pair, -pair, -pair, pair), kick=1.0, **drift)
    if anim == "hit":
        k = [0.55, 0.9, 1.0, 0.7, 0.4][min(i, 4)]
        return Pose(sway=(-9.0 * k, 9.0 * k, -7.0 * k, 11.0 * k), spread=k, eye="wide", nod=-16.0 * k, ear=44.0 * k, bob=3.0 * k)
    s = smoothstep(t)
    if anim == "transform":
        sway = 6.0 * (1.0 - s) * math.cos(a)
        return Pose(sway=(sway, sway, -sway, -sway), grow=round(SWOLLEN + (1.0 - SWOLLEN) * s, 3), nod=-7.0 * (1.0 - s))
    # death: the tufts drift apart, each smaller, and the sheep goes with them.
    return Pose(sway=(5.0 * s, 5.0 * s, -5.0 * s, -5.0 * s), gone=round(s, 3), bob=12.0 * s, nod=-9.0 * s)


def render_frame(anim: str, i: int, n: int):
    p = _pose(anim, i, n)
    c = art.SheepScene(sys.modules[__name__], subpixel=True)
    root = (ROOT[0], ROOT[1] - p.bob)

    def between(sheep, cloud):
        return tuple(at + s + (k - s) * p.grow for at, s, k in zip(root, sheep, cloud))

    for name, swing in zip(("far_hind", "far_fore", "near_hind", "near_fore"), p.sway):
        near = name.startswith("near")
        hip = between(*HIPS[name])
        lift = abs(swing) * 0.35 + (4.0 * p.kick if swing > 0 else 0.0) * abs(swing) / 9.0
        foot = (hip[0] + swing - 1.0, between((0, 60), (0, FOOT - ROOT[1] - 0.4))[1] - lift - (0.0 if near else 1.6))
        art.leg(c, name, hip, foot, near=near, fore=name.endswith("fore"), degrees=8.0 - swing * 1.4, lengths=(26.0, 24.0))
    art.tail(c, between((-56, -4), (-111, 4)), 5.0 * math.sin(math.tau * (p.billow or 0.0) - 1.2), 1.15)
    poll = between((53, -20), (103, -10))
    art.fleece(c, root, grow=p.grow, billow=p.billow, spread=p.spread, gone=p.gone)
    art.head(c, (poll[0] + 5.0 * p.spread, poll[1] - 4.0 * p.spread), 2.0 + p.nod, eye=p.eye, look=(0.0, 0.0), ear=p.ear)
    frame = c.finish()
    return frame if p.gone <= 0.6 else rigdoc.faded_canvas(frame, round((1.0 - p.gone) / 0.4, 3))


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    moved: dict = {}
    sheet = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
        actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
        animation_key_map={name: name for name, _, _ in ROWS}, parts=True, frame_transform_out=moved,
        track_parents=PARENTS, tween_rows=TWEENS,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, sheet, moved, out_dir, track_parents=PARENTS, tween_rows=TWEENS)
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [sheet[k] for k in keys if sheet.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
