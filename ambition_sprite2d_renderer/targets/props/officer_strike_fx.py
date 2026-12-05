"""The Officer's strike: crisp badge-flash impact art."""

from __future__ import annotations

from ._easter_strike_fx import ROWS, draw_frame as _draw_frame, renderer, sheet_files

TARGET_NAME = "officer_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)


def draw_frame(animation: str, frame_idx: int, frame_count: int):
    return _draw_frame("officer", animation, frame_idx, frame_count)


render, ACTOR_METADATA = renderer(TARGET_NAME, kind="officer")
