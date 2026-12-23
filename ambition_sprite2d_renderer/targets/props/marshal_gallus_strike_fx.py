"""A spurred kick: speed lines of red dust and sparks off the steel. Marshal
Gallus and Rocq both kick this way.

Drawn by `_strike_fx_common` (style ``impact``); this module states only whose
blow it is.
"""

from __future__ import annotations

from ._strike_fx_common import Palette, renderer, sheet_files

TARGET_NAME = "marshal_gallus_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)

render, ACTOR_METADATA = renderer(
    TARGET_NAME,
    style="impact",
    palette=Palette(core=(255, 248, 226), body=(242, 164, 92), edge=(110, 48, 34), accent=(255, 214, 128)),
    display_name="Spurred Kick",
    mote="dot",
)
