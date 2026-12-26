"""The fell sheep of Hobford's hills.

A long black face with a heavy-lidded eye, a topknot, thin black legs, and a
fleece that is drawn as a small cumulus: round tufts, cream on top and
blue-grey below. The joke is that it is one. Hobford's sheep are cloud sheep
(Jon, 2026-11-20), and `sheep_cloud` is the same animal after it has gone up.
`_cloud_sheep_art` draws both.

Rows: `idle` grazes, its head down to the grass and chewing, and it lifts its
head once a cycle to look about; `walk` is a four-beat amble with the head
up; `hit` is a start, the head flung up; `death` is a Hobford sheep's: its
legs go slack, its fleece swells and lifts it off the grass, and as it fades
the cloud it has become takes its place and rises; `transform` is the way
back from a cloud.

It is published as parts. Only the swelling fleece is a flipbook: each of its
tufts moves in its own way. The sheep faces right, its hooves on `GROUND`.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from . import _cloud_sheep_art as art
from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, frame_phase, rotate_point as rot, smooth_track, smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box

TARGET_NAME = "fell_sheep"
FRAME_SIZE = (224, 144)
#: The grass, under the hooves.
GROUND = 138.0
#: The middle of the barrel, standing.
ROOT = (96.0, 78.0)
#: The sheep standing with its head up, from the topknot to the hooves.
BODY_BOX = (32, 29, 191, 138)

# Enough frames that each move reads as motion at game speed (Jon,
# 2026-12-14: "much smoother").
ROWS: List[Tuple[str, int, int]] = [
    ("idle", 32, 110),
    ("walk", 16, 60),
    ("hit", 5, 60),
    ("death", 12, 70),
    ("transform", 12, 70),
]
LOOPS = {"idle", "walk"}
TWEENS = ["idle", "walk", "hit"]
WALK = Gait(22.0, 0.68, 7.0, swing="cosine")
#: A four-beat walk: each fore foot follows the hind foot of its side.
PHASES = {"near_hind": 0.0, "near_fore": 0.75, "far_hind": 0.5, "far_fore": 0.25}
#: Each leg's hip from the barrel's middle, and where its hoof stands.
HIPS = {"near_hind": (-32.0, 20.5), "near_fore": (28.0, 20.5), "far_hind": (-20.0, 18.5), "far_fore": (40.0, 18.5)}
STANDS = {"near_hind": 62.0, "near_fore": 125.0, "far_hind": 76.0, "far_fore": 138.0}
#: How much of a cloud its fleece is when the cloud takes its place.
SWOLLEN = 0.42

ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Fell Sheep"},
    "body": {
        "body_plan": "quadruped",
        "body_kind": "Standard",
        "mass_class": "Light",
        "traits": ["animal", "sheep", "grazer", "flock"],
        "locomotion_hint": "Walk",
    },
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["animal", "art"],
    "authoring_description": (
        "A black-faced fell sheep of Hobford's hills, whose fleece is a small cumulus: it grazes with its head down and "
        "lifts it to look about, ambles with its head up, starts when struck, and swells into a cloud when it is killed."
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
    """`graze` is 0 with the head up and 1 with the muzzle in the grass;
    `walk` a walk's time; `start` flings the head up and back; `puff` is how
    far the fleece has swollen, which lifts the hooves off the grass."""

    graze: float = 0.0
    nod: float = 0.0
    chew: float = 0.0
    eye: str = "open"
    look: Tuple[float, float] = (0.8, 0.0)
    ear: float = 0.0
    tail: float = 0.0
    bob: float = 0.0
    pitch: float = 0.0
    squash: float = 1.0
    walk: float | None = None
    start: float = 0.0
    puff: float = 0.0
    dangle: float = 0.0
    opacity: float = 1.0


def _pose(anim: str, i: int, n: int) -> Pose:
    t = frame_phase(i, n, anim in LOOPS)
    a = math.tau * t
    if anim == "idle":
        # Head up at the loop's seam (as it walked in), down to the grass,
        # cropping, and up again to look about while it chews.
        graze = smooth_track(t, [(0, 0), (0.08, 0), (0.24, 1), (0.74, 1), (0.88, 0), (1, 0)])
        flick = math.sin(math.pi * min(1.0, max(0.0, (t - 0.44) / 0.09)))
        blink = i in (1, 30)
        return Pose(
            graze=graze, nod=5.0 * graze * math.sin(a * 5), chew=math.sin(a * 6),
            eye="blink" if blink else "sleepy" if graze > 0.5 else "open",
            look=(0.8, 0.0) if graze < 0.5 else (1.6, 1.4),
            ear=-24.0 * flick + 3.0 * math.sin(a), tail=16.0 * math.sin(a * 6) * smoothstep(1 - abs(t - 0.6) / 0.12),
            squash=1.0 + 0.012 * math.sin(a * 2), pitch=1.6 * graze,
        )
    if anim == "walk":
        # The fleece rides a little late on the legs, and the ears swing.
        return Pose(
            walk=t, bob=-1.3 * math.cos(2 * a), pitch=1.2 * math.sin(2 * a + 0.6), squash=1.0 + 0.025 * math.sin(2 * a - 0.7),
            nod=3.6 * math.sin(2 * a - 0.5), ear=8.0 * math.sin(2 * a - 1.4), tail=11.0 * math.sin(2 * a - 1.0),
        )
    if anim == "hit":
        k = [0.5, 0.9, 1.0, 0.7, 0.35][min(i, 4)]
        return Pose(start=k, eye="wide", look=(0.0, 0.0), ear=48.0 * k, tail=34.0 * k, squash=1.0 + 0.07 * k, pitch=-3.0 * k, chew=1.2 * k)
    # The fleece swells and it leaves the ground, with some surprise; the way
    # back from a cloud is the same film run the other way.
    away = anim == "transform"
    swell = smoothstep(1.0 - t) if away else smoothstep(min(1.0, t * 1.25))
    fade = 1.0 if away else 1.0 - smoothstep(max(0.0, (t - 0.7) / 0.3))
    return Pose(
        puff=round(swell, 3), eye="shut" if swell > 0.8 else "wide", look=(0.0, 1.0), ear=26.0 * swell,
        dangle=6.0 * swell * math.sin(a * 1.5), nod=-7.0 * swell, opacity=round(fade, 3),
    )


def render_frame(anim: str, i: int, n: int):
    p = _pose(anim, i, n)
    c = art.SheepScene(sys.modules[__name__], subpixel=True)
    lift = 12.0 * p.puff
    root = (ROOT[0] - 2.0 * p.start, ROOT[1] - p.bob - lift - 1.0 * p.start)

    def body(x: float, y: float):
        return add(root, rot((x, y), p.pitch))

    def legs(side: str) -> None:
        for name in (side + "_hind", side + "_fore"):
            hip = HIPS[name]
            near, fore = side == "near", name.endswith("fore")
            foot, angle = (STANDS[name], GROUND - 0.4 - (0.0 if near else 1.6)), 0.0
            if p.walk is not None:
                # The hip drops inside the wool, so a long step still reaches.
                hip = (hip[0], hip[1] + 5.0)
                step, up = WALK.foot_offset(p.walk, PHASES[name])
                foot, angle = (foot[0] + step, foot[1] - up), up * (2.4 if step < 0 else -0.8)
            elif p.start:
                hip = (hip[0], hip[1] + 5.0 * p.start)
                foot = (foot[0] + (3.0 if fore else -3.0) * p.start, foot[1])
            elif p.puff:
                # Hanging: the feet trail and swing.
                foot = (foot[0] + p.dangle * (1.0 if near else -0.8), foot[1] - lift)
                angle = 16.0 * p.puff
            art.leg(c, name, body(*hip), foot, near=near, fore=fore, degrees=angle)

    art.tail(c, body(-56 - 8 * p.puff, -4), p.tail + p.pitch)
    legs("far")
    legs("near")
    up = body(53 + 9 * p.puff, -20 + 2 * p.puff)
    down = (157.0, 96.0)
    # The head goes down round the chest, not through it.
    g = p.graze
    poll = (up[0] + (down[0] - up[0]) * g + 9.0 * math.sin(math.pi * g) - 5.0 * p.start, up[1] + (down[1] - up[1]) * g - 7.0 * p.start)
    art.neck(c, body(38, -6), poll)
    art.fleece(c, root, grow=round(SWOLLEN * p.puff, 3), degrees=p.pitch, squash=p.squash)
    art.head(c, poll, 4.0 + 26.0 * g + p.nod - 20.0 * p.start, eye=p.eye, look=p.look, ear=p.ear - 22.0 * g, chew=p.chew,
             grass=g > 0.6 or (anim == "idle" and i > 16))
    frame = c.finish()
    return frame if p.opacity >= 1.0 else rigdoc.faded_canvas(frame, p.opacity)


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    moved: dict = {}
    sheet = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
        actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
        animation_key_map={name: name for name, _, _ in ROWS}, parts=True, frame_transform_out=moved,
        track_parents=art.PARENTS, tween_rows=TWEENS,
    )
    parts = publish_rig_flipbook(
        TARGET_NAME, ROWS, render_frame, sheet, moved, out_dir, track_parents=art.PARENTS, tween_rows=TWEENS,
        gait_cycle_px={"walk": WALK.stride / WALK.stance},
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [sheet[k] for k in keys if sheet.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
