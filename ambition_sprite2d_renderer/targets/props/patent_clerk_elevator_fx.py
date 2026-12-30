"""The elevator of the Patent Clerk's thought: a box with a grille that closes, rises with him and opens. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "patent_clerk_elevator_fx"
FRAME_SIZE = (200, 200)
ORIGIN = (100.0, 100.0)
ROWS = [("clerk_elevator", 30, 33)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["special_patent_clerk"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_patent_clerk_elevator_fx", "display_name": "Elevator"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
INK = (24, 20, 34)
BRASS = (222, 170, 82)
BRASS_LIGHT = (255, 222, 146)
WOOD = (126, 74, 52)
#: The grille is shut from the first frame of these to the last.
SHUT = (4, 21)


def _shape(c, points, color, ink=2.6):
    """A flat piece with a thick ink line."""
    for a, b in zip(points, [*points[1:], points[0]]):
        c.ribbon([a, b], [ink * 2, ink * 2], INK, 1.0)
        c.ellipse(a, ink, ink, INK, 1.0)
    c.poly(points, color, 1.0)


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    if index > count - 4:
        return c.finish()
    a = 1.0
    up = smoothstep(min(1.0, (index + 1) / SHUT[0]))
    left, right, floor, roof = 56, 144, 150, 150 - 104 * up
    # The cable, the floor and the roof.
    c.ribbon([(100, 0), (100, roof - 4)], [4.4, 4.4], INK, a * up)
    c.ribbon([(100, 0), (100, roof - 4)], [2.0, 2.0], BRASS_LIGHT, a * up)
    for x in (left, right):
        c.ribbon([(x, floor), (x, roof)], [8.0, 8.0], INK, a)
        c.ribbon([(x, floor), (x, roof)], [4.0, 4.0], BRASS, a)
    if index < SHUT[1] + 3:
        # The grille is lozenges that fold to the sides, so he is seen through it.
        shut = up if index < SHUT[1] else 1.0 - (index - SHUT[1] + 1) / 4
        for side in (-1, 1):
            edge = left if side < 0 else right
            reach = 44 * shut
            for k in range(3):
                x0, x1 = edge - side * reach * k / 3, edge - side * reach * (k + 1) / 3
                for n in range(5):
                    y0, y1 = floor - (floor - roof) * n / 5, floor - (floor - roof) * (n + 1) / 5
                    for points in ([(x0, y0), (x1, y1)], [(x0, y1), (x1, y0)]):
                        c.ribbon(points, [1.7, 1.7], BRASS_LIGHT, 0.85 * a)
    if up > 0.0:
        _shape(c, [(left - 9, floor), (right + 9, floor), (right + 9, floor + 10), (left - 9, floor + 10)], WOOD)
        _shape(c, [(left - 9, roof), (100, roof - 13), (right + 9, roof), (right + 9, roof + 6), (left - 9, roof + 6)], BRASS)
        # The hand over the door goes round once, late.
        angle = math.pi * (1.0 + clamp((index - 6) / 16, 0.0, 1.0))
        c.ribbon([(100, roof + 3), polar((100, roof + 3), angle, 9)], [2.4, 1.2], INK, 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
