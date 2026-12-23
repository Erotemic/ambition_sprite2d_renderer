"""Geppetto's baton: a cyan line that sheds pink sparks.

`attack_vfx` of `npc_geppetto`. Drawn by `_strike_fx_common` (style ``energy``);
this module states only whose blow it is.
"""

from __future__ import annotations

from ._strike_fx_common import Palette, renderer, sheet_files

TARGET_NAME = "geppetto_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)

render, ACTOR_METADATA = renderer(
    TARGET_NAME,
    style="energy",
    palette=Palette(core=(244, 255, 255), body=(72, 226, 250), edge=(120, 40, 140), accent=(250, 96, 172)),
    display_name="Geppetto Strike",
    mote="star",
)
