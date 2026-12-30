"""The door that stays when Clause leaves by the triangle (`smash.two_doors`).

It opens, lines of a page climb in it for as long as a foe can fall through, and it folds. The large
flash of his own exit is `clause_triangle` (`clause_seal_fx.py`); this one is quiet, so a fight can
go on before it.
"""

from __future__ import annotations

from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from .clause_combat_fx import AMBER, EMBER, GOLD, PALE

TARGET_NAME = "clause_door_fx"
FRAME_SIZE = (180, 180)
MIDDLE = 90.0
FRAME_MS = 70
#: The door stands for 1.5 s, and the first one for the climb before that too.
COUNT = 28
#: From the middle to a point of the triangle.
SIZE = 78.0
ROWS = [("clause_door", COUNT, FRAME_MS)]
FX = {"cue_family": "agent_combat", "residency": "OwnedByCharacter", "owners": ["npc_clause"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_clause_door_fx", "display_name": "Clause's Door"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "agent", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "clause_door", "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": MIDDLE, "y": MIDDLE}}},
    "tags": ["fx", "agent", "overlay"],
}


def _triangle(size: float):
    # Its middle of mass is over the middle of the picture, so it stands on its base.
    return [(MIDDLE, MIDDLE - size), (MIDDLE + 0.866 * size, MIDDLE + 0.5 * size), (MIDDLE - 0.866 * size, MIDDLE + 0.5 * size)]


def render_frame(row: str, index: int, count: int):
    del row
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    size = SIZE * smoothstep(min(1.0, (index + 1) / 3)) * smoothstep(min(1.0, (count - 1 - index) / 3))
    if size < 4:
        return c.finish()
    outer = _triangle(size)
    c.poly(outer, EMBER, 0.62)
    top, bottom = MIDDLE - size, MIDDLE + 0.5 * size
    for i in range(6):
        # The lines climb, and each is as wide as the door is there.
        part = (i / 6 - index * 0.055) % 1.0
        y = top + (bottom - top) * part
        half = (y - top) * 0.577 - 9
        if half > 5:
            c.line([(MIDDLE - half, y), (MIDDLE + half * (0.9 if i % 2 else 0.35), y)], (GOLD, AMBER)[i % 2], 3.0, 0.9)
    for width, color in ((8.5, EMBER), (5.2, GOLD), (1.8, PALE)):
        c.line([*outer, outer[0], outer[1]], color, width, 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": MIDDLE, "y": MIDDLE}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
