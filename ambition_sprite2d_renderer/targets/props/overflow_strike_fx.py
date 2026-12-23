"""Overflow's claws: a violet surge that runs past its own edge in cells.

Drawn by `_strike_fx_common` (style ``energy``); this module states only whose
blow it is.
"""

from __future__ import annotations

from ._strike_fx_common import Palette, renderer, sheet_files

TARGET_NAME = "overflow_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)

render, ACTOR_METADATA = renderer(
    TARGET_NAME,
    style="energy",
    palette=Palette(core=(255, 236, 252), body=(214, 84, 214), edge=(52, 24, 104), accent=(255, 104, 160)),
    display_name="Overflow Claws",
    mote="cell",
)
