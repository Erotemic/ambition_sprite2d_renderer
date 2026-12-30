"""Mallory's thin lines: the other one of her comes apart into them, and they show the two ways of her seeds."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "mallory_lines_fx"
FRAME_SIZE = (320, 320)
FRAME_MS, COUNT = 36, 15
INK = (36, 8, 20)
#: The two colours of the lines, for the red form and the golden one.
COLOURS = {"": ((230, 34, 62), (255, 208, 214)), "_gold": ((246, 184, 56), (255, 246, 206))}
ROWS = [(f"mallory_{what}{form}", COUNT, FRAME_MS) for what in ("unravel", "two_ways") for form in COLOURS]
#: Pixels of the picture for one of the world. The move draws a row `320 / PX / 56` times the usual size.
UNRAVEL_PX, WAYS_PX = 1.6, 0.44
#: The flight of the two seeds, as `movesets/mallory.ron` has it: degrees at the start, the time as one, the growth, and the speed.
SPREAD, PARTS_S, GROWTH, SPEED, TURN = 1.5, 0.25, 5.0, 420.0, 400.0
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_mallory", "npc_mallory_malice", "npc_mallory_heart_of_gold"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_mallory_lines_fx", "display_name": "Sensitive Lines"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 160.0, "y": 160.0}}},
    "tags": ["fx", "overlay"],
}


def _curl(k: int, t: float):
    """One line of her outline, which leaves its place and rolls up."""
    side, high = (-1 if k % 2 else 1), -34 + 68 * (k // 2 + 0.5) / 7
    points, angle = [], -math.pi / 2 + side * 0.25 * math.sin(k * 1.7)
    x = side * (11 + 5 * math.sin(k * 2.1)) + side * 26 * t ** 1.4
    y = high - 20 * t + 5 * math.sin(k)
    for step in range(30):
        points.append((x, y))
        angle += side * t * (0.05 + 0.022 * step)
        x += 2.5 * math.cos(angle)
        y += 2.5 * math.sin(angle)
    return points


def _way(side: float, seconds: float):
    """Where a seed is, each hundredth of a second."""
    x = y = 0.0
    angle, points = math.radians(side * SPREAD), [(0.0, 0.0)]
    for step in range(round(seconds * 100)):
        if step / 100 > PARTS_S:
            most = math.radians(TURN) / 100
            angle += max(-most, min(most, angle * GROWTH / 100))
        x, y = x + SPEED / 100 * math.cos(angle), y + SPEED / 100 * math.sin(angle)
        points.append((x, y))
    return points


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    t = index / (count - 2)
    main, pale = COLOURS["_gold" if row.endswith("_gold") else ""]
    if "unravel" in row:
        for k in range(14):
            line = [(160 + UNRAVEL_PX * x, 160 + UNRAVEL_PX * y) for x, y in _curl(k, t)]
            left = line[round(len(line) * max(0.0, t - 0.35) / 0.65 * 0.9):]
            if len(left) < 3:
                continue
            wide = 1.5 * (1 - t) ** 0.6 + 0.5
            taper = [wide * min(1.0, 4 * n / len(left), 4 * (len(left) - 1 - n) / len(left)) + 0.2 for n in range(len(left))]
            c.ribbon(left, [w + 1.5 for w in taper], INK, 1.0)
            c.ribbon(left, taper, main if k % 3 else pale, 1.0)
        return c.finish()
    # The two ways: a dash of light runs along each, and the line behind it stays for a moment.
    for side in (-1, 1):
        way = [(160 + WAYS_PX * x, 160 + WAYS_PX * y) for x, y in _way(side, 0.84)]
        head = max(2, round(len(way) * min(1.0, 0.25 + 1.5 * t)))
        tail = round(len(way) * max(0.0, 1.8 * t - 0.8))
        line = way[tail:head]
        if len(line) < 3:
            continue
        for start in range(0, len(line) - 3, 5):
            c.ribbon(line[start:start + 4], [1.7, 1.7, 1.7, 1.0][: len(line[start:start + 4])], main, 1.0)
        c.ribbon(line[-3:], [3.2, 3.2, 1.6], pale, 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": 160.0, "y": 160.0}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
