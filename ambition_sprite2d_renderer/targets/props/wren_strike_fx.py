"""Wren's wrench: a heavy gold sweep over violet.

`attack_vfx` of `npc_wren`. Drawn by `_strike_fx_common` (style ``arc``);
this module states only whose blow it is.
"""

from __future__ import annotations

from ._strike_fx_common import Palette, renderer, sheet_files

TARGET_NAME = "wren_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)

render, ACTOR_METADATA = renderer(
    TARGET_NAME,
    style="arc",
    palette=Palette(core=(255, 252, 232), body=(246, 188, 82), edge=(100, 62, 176), accent=(196, 164, 244)),
    display_name="Wren Strike",
    mote="dot",
)
