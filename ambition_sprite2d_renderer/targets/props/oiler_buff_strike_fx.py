"""Brass fists and steam: Oiler's blows at max power.

`attack_vfx` of `npc_oiler_buff`. Drawn by `_strike_fx_common` (style
``impact``: speed streaks along the blow, a compression flash and sparks where
it lands); this module states only whose blow it is. At running speed his
strikes are chalk ribbons (`oiler_strike_fx`); at max power he punches.
"""

from __future__ import annotations

from ._strike_fx_common import Palette, renderer, sheet_files
from ._oiler_combat_finish import brawler_strike

TARGET_NAME = "oiler_buff_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)

render, ACTOR_METADATA = renderer(
    TARGET_NAME,
    style="impact",
    palette=Palette(core=(255, 250, 232), body=(242, 184, 78), edge=(98, 54, 18), accent=(236, 240, 238)),
    display_name="Oiler Max Power Strike",
    mote="dot",
    detail=brawler_strike,
)
