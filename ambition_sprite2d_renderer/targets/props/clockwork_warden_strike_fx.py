"""The Clockwork Warden's pincers: a crescent of hot brass with a verdigris edge.

Drawn by `_strike_fx_common` (style ``blade``); this module states only whose
blow it is.
"""

from __future__ import annotations

from ._strike_fx_common import Palette, renderer, sheet_files

TARGET_NAME = "clockwork_warden_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)

render, ACTOR_METADATA = renderer(
    TARGET_NAME,
    style="blade",
    palette=Palette(core=(255, 247, 214), body=(236, 178, 74), edge=(38, 74, 70), accent=(255, 208, 110)),
    display_name="Clockwork Warden Pincers",
    mote="dot",
)
