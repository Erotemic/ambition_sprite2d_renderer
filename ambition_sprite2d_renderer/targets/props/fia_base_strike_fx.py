"""Draw Fia's red strike rings on the shared swing coordinates."""
from functools import partial

from ._strike_fx_common import ROWS, actor_metadata, sheet_files
from .fia_strike_fx import render_frame as draw_strike, render_sheet

TARGET_NAME = "fia_base_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)
ACTOR_METADATA = actor_metadata(TARGET_NAME, "Fia Strike")
render_frame = partial(draw_strike, red=True)


def render(out_dir, **opts):
    return render_sheet(out_dir, TARGET_NAME, ACTOR_METADATA, render_frame)
