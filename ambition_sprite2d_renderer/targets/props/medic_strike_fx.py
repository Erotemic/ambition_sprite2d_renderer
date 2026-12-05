"""The Medic's strike: triage pulse streaks and medical crosses."""

from __future__ import annotations

from ._easter_strike_fx import ROWS, draw_frame as _draw_frame, renderer, sheet_files

TARGET_NAME = "medic_strike_fx"
SHEET_FILES = sheet_files(TARGET_NAME)


def draw_frame(animation: str, frame_idx: int, frame_count: int):
    return _draw_frame("medic", animation, frame_idx, frame_count)


render, ACTOR_METADATA = renderer(TARGET_NAME, kind="medic")
