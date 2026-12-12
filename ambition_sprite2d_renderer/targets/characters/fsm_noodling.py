"""The Flying Spaghetti Monster's smaller bell floats and lashes its noodles.

Reuse the monster's bell, meatball, eye, and noodle parts. The sheet
builder crops the frame to the small body.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import smooth_track
from ...authoring.sheet_build import build_sheet
from ...core.slash_envelope import convex_hull
from . import _solo_shape_rig as SR
from . import flying_spaghetti_monster_boss as god

TARGET_NAME = "fsm_noodling"
# The god's work frame; the builder crops to the body.
FRAME_SIZE = god.FRAME_SIZE
SNAP_FRAMES = 9
SNAP_CONTACT = (3, 4)
ROWS: List[Tuple[str, int, int]] = [
    ("idle", 6, 120),
    ("walk", 6, 100),
    ("brain_windup", 6, 65),
    ("attack", SNAP_FRAMES, 65),
    ("hurt", 3, 90),
    ("death", 6, 110),
]
LOOPING = {"idle", "walk", "brain_windup"}
# Its size relative to the god.
SCALE = 0.36
CENTRE = god.BELL_CENTRE
BELL_RX, BELL_TOP, BELL_SKIRT = 70.0, 44.0, 22.0
# (rim degrees, length, phase, tip curl)
NOODLES = [(150, 90, 0.0, -10), (118, 110, 1.3, 9), (90, 118, 2.4, -9), (62, 110, 0.7, 10), (30, 90, 1.9, -9)]
NOODLE_WIDTH = 10.0 * SCALE * 2.2

ACTOR_METADATA = {
    "actor": {
        "character_id": "npc_fsm_noodling",
        "display_name": "Noodling",
    },
    "body": {
        "body_plan": "Blob",
        "body_kind": "Small",
        "mass_class": "Light",
        "locomotion_hint": "Float",
        "traits": ["floating", "noodle", "minion"],
    },
    "brain": {"default_preset": "aerial"},
    "tags": ["enemy", "floating", "minion"],
    "authoring_description": (
        "A lesser appendage of the Flying Spaghetti Monster: a palm-sized bell of "
        "noodles with one meatball and two stalk eyes, sent swimming after whoever "
        "angered its god."
    ),
}


def _pose(anim: str, i: int, n: int):
    loop = anim in LOOPING
    t = i / float(n) if loop else i / float(max(1, n - 1))
    cyc = math.tau * t
    beat = max(0.0, math.sin(cyc)) ** 2
    p = dict(bob=0.0, tilt=0.0, squash=0.0, trail=0.0, flare=0.0, limp=0.0,
             lunge=0.0, coil=0.0, lash=0.0, eyes="open", aim=20.0, hurt=0.0)
    if anim == "idle":
        p.update(bob=-8 * beat + 4, squash=0.08 * beat, flare=0.4 * beat, aim=20 + 30 * math.sin(cyc))
    elif anim == "walk":
        p.update(bob=-6 * beat, tilt=8, trail=32 + 6 * math.cos(cyc), squash=0.06 * beat, aim=0)
    elif anim == "brain_windup":
        p.update(bob=-4-3*beat, tilt=-16, squash=.12, trail=26, coil=.9,
                 eyes="angry", aim=17)
    elif anim == "attack":
        lash = smooth_track(t, [(0,0),(.125,.12),(.375,1),(.50,.86),(.75,.22),(1,0)])
        coil = smooth_track(t, [(0,.9),(.25,.25),(.375,0),(.625,0),(1,0)])
        p.update(lunge=lash, lash=lash, coil=coil, tilt=16*lash-16*coil,
                 squash=.10*coil-.10*lash, trail=25*lash+20*coil, eyes="angry", aim=14)
    elif anim == "hurt":
        h = math.sin(math.pi * min(1.0, (i + 1) / n))
        p.update(hurt=h, squash=0.14 * h, tilt=-10 * h, flare=0.8 * h, eyes="squeeze")
    elif anim == "death":
        c = 0.5 - 0.5 * math.cos(math.pi * t)
        p.update(bob=30 * c, tilt=30 * c, limp=c, squash=0.14 * c, eyes="dead" if c > 0.3 else "squeeze", aim=90)
    p["time"] = cyc
    return p


def _bell_piece(phase: float, sx: float, sy: float, w: float):
    """The small bell's strands at ``phase`` and squash, untilted, about
    CENTRE: one piece per churn step and squash step, turned by the tilt."""

    def paint(draw) -> None:
        cx, cy = CENTRE
        for k in range(14):
            a0 = god._hash(k, 31) * math.tau
            sweep = 2.4 + 1.6 * god._hash(k, 32)
            r0 = 0.4 + 0.45 * god._hash(k, 33)
            pts = []
            for m in range(21):
                a = a0 + sweep * m / 20
                r = min(1.0, max(0.15, r0 + 0.2 * math.sin(2.3 * a + phase + k)))
                ry = BELL_TOP if math.sin(a) < 0 else BELL_SKIRT
                pts.append((cx + math.cos(a) * BELL_RX * r * sx * SCALE, cy + (math.sin(a) * ry * r - 6) * sy * SCALE))
            god._draw_noodle(draw, pts, w, god.NOODLE_BACK if k < 5 else god.NOODLE, highlight=k >= 5)

    half = (BELL_RX * SCALE * 1.3 + 10, BELL_TOP * SCALE * 1.3 + 14)
    return god._piece(("noodling_bell", phase, sx, sy), CENTRE, half, paint)


def _layout(p):
    squash = SR.q(p["squash"], 0.02)
    sx, sy = 1.0 + squash, 1.0 - squash
    cx, cy = CENTRE[0] + 17 * p["lunge"], CENTRE[1] + p["bob"]

    def P(x: float, y: float) -> god.Point:
        rx, ry = god._rot(x * sx * SCALE, y * sy * SCALE, p["tilt"])
        return (cx + rx, cy + ry)

    paths = []
    for k, (rim, length, phase, curl) in enumerate(NOODLES):
        base = P(math.cos(math.radians(rim)) * BELL_RX * 0.8, math.sin(math.radians(rim)) * BELL_SKIRT * 0.9)
        heading = 90.0 - (90.0 - rim) * (0.8 + 0.8 * p["flare"]) + p["trail"] + p["tilt"]
        if k >= 3:
            heading = god._lerp(heading, 137.0-9*(k-3), p["coil"])
            heading = god._lerp(heading, 13.0+13*(k-3), p["lash"])
        if p["limp"] > 0:
            heading = god._lerp(heading, 90.0 - (90.0 - rim) * 1.6, p["limp"])
        segs = 10
        seg = length * SCALE / segs
        turns, angle = [], heading
        for j in range(segs):
            s = j / (segs - 1)
            wv = 11.0 * (0.45 + 0.55 * s) * math.sin(0.7 * j - p["time"] - phase) * (1 - p["limp"])
            tip = curl * max(0.0, (s - 0.6) / 0.4) * (1 - p["limp"])
            droop = (90.0 - angle) * (0.05 + 0.14 * s) + 8.0 * math.sin(j * 1.3 + phase * 3.0) * (1 - 0.5 * s)
            turn = god._lerp(wv + tip + p["trail"] * 0.05 * s, droop, p["limp"])
            turns.append(turn)
            angle += turn
        paths.append(god._smooth(god._chain(base, heading, seg, turns)))
    return P, (cx, cy), (sx, sy), paths


def snap_hitbox():
    frames = [{} for _ in range(SNAP_FRAMES)]
    for i in SNAP_CONTACT:
        _, _, _, paths = _layout(_pose('attack', i, SNAP_FRAMES))
        points = []
        for path in paths[-2:]:
            for point in path[len(path)//2:]:
                x, y = god._cv(point)
                r = .65 * NOODLE_WIDTH
                points.extend(((x+dx)/god.SUPER, (y+dy)/god.SUPER)
                              for dx, dy in ((-r, -r), (-r, r), (r, -r), (r, r)))
        frames[i] = {'poly': convex_hull(points)}
    return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame.get('poly', []))}


def _render_frame(anim: str, i: int, n: int) -> Image.Image:
    """Draw the bell, meatball, eyes, and flexible noodle parts."""
    p = _pose(anim, i, n)
    img = Image.new("RGBA", god.CANVAS_SIZE, (0, 0, 0, 0))
    P, (cx, cy), (sx, sy), paths = _layout(p)
    w = NOODLE_WIDTH
    for k, path in enumerate(paths):
        god._noodle(img, None, path, w, god.NOODLE if k % 2 else god.NOODLE_BACK, k % 2 == 1, f"noodle{k}")
    bell = _bell_piece(SR.q(p["time"] * 0.5, god.BELL_PHASE_STEP), sx, sy, w)
    SR.place(img, bell, god._cv((cx, cy)), p["tilt"], "bell")
    eyes = []
    for side in (-1.0, 1.0):
        a = P(side * 10, -20)
        b = P(side * 34, -52)
        c = P(side * 26 + 4 * math.sin(p["time"] + side), -80 + 20 * p["limp"])
        if p["limp"] > 0:
            c = (c[0] + side * 16 * p["limp"], c[1] + 20 * p["limp"])
        god._noodle(img, None, god._smooth([a, b, c]), w * 0.9, god.NOODLE, True, f"stalk{int(side)}")
        eyes.append(c)
    ball = god._meatball_piece(round(30.0 * SCALE * 1.4, 2), SR.q(0.04 + p["squash"] * 0.5, 0.01), 17)
    SR.place(img, ball, god._cv(P(0, -18)), 0.0, "meatball")
    aim = SR.q(p["aim"], 5.0)
    for k, c in enumerate(eyes):
        SR.place(img, god._eye_piece(round(16.0 * SCALE * 1.5, 2), aim, p["eyes"], -1.0 if k == 0 else 1.0), god._cv(c), 0.0, f"eye{k}")
    if anim == "hurt" and i == 0:
        flash = Image.new("RGBA", img.size, (255, 255, 255, 0))
        flash.putalpha(img.getchannel("A").point(lambda v: v * 150 // 255))
        # Through rigdoc's seams: the body's shapes, then the flash as one picture.
        flashed = Image.new("RGBA", img.size, (0, 0, 0, 0))
        rigdoc.composite_canvas(flashed, img)
        rigdoc.composite_canvas(flashed, flash)
        img = flashed
    return god._downsample(img)


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    frame_transform: dict = {}
    outputs = build_sheet(parts=True, 
        frame_transform_out=frame_transform,
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_render_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        auto_crop=True,
        crop_margin=6,
        actor_metadata=ACTOR_METADATA,
        attack_hitboxes={'attack': snap_hitbox()},
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, _render_frame, outputs, frame_transform, Path(out_dir))
    return [outputs[k] for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")] + list(parts.values())


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Render the FSM's noodling minion.")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[2] / "generated" / TARGET_NAME)
    args = parser.parse_args(argv)
    for path in render(args.out_dir):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
