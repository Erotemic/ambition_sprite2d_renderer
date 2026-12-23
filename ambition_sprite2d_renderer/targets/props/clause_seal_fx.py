"""Clause's large effects: the seal of the refusal, the door and the report.

They are painted in `clause_combat_fx.py`; this sheet is a page of their own.
"""

from __future__ import annotations

from .clause_combat_fx import FX, actor_metadata, render_frame, render_sheet

TARGET_NAME = "clause_seal_fx"
ROWS = [("clause_ward", 16, 32), ("clause_triangle", 16, 38), ("clause_report_panel", 14, 68)]
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = actor_metadata(TARGET_NAME, "Clause Seal Effects", ROWS[0][0])


def render(out_dir, **opts):
    del opts
    return render_sheet(out_dir, TARGET_NAME, ROWS, ACTOR_METADATA)


__all__ = ["ACTOR_METADATA", "FX", "ROWS", "render", "render_frame"]
