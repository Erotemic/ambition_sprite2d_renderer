"""Clause's palms: a gold flash and a clean line.

`attack_vfx` of `npc_clause`. Drawn by `_strike_fx_common` (style ``impact``);
this module states only whose blow it is.
"""

from __future__ import annotations

from ._strike_fx_common import Palette, renderer, sheet_files

TARGET_NAME = "clause_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)

render, ACTOR_METADATA = renderer(
    TARGET_NAME,
    style="impact",
    palette=Palette(core=(255, 252, 236), body=(255, 186, 74), edge=(206, 84, 24), accent=(255, 232, 178)),
    display_name="Clause Strike",
    mote="dot",
)
