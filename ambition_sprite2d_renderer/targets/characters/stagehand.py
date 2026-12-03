"""Stagehand, articulated Amphitheatre performer."""
from __future__ import annotations

import sys
from pathlib import Path

from . import _art_cast_kit as K
from . import _history_humanoid_rig as R
from . import _stage_humanoids as COSTUME

TARGET_NAME = 'stagehand'
DESIGN = COSTUME.DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)
EXTRA_TRACK_PARENTS = COSTUME.EXTRA_TRACK_PARENTS
ACTOR_METADATA = R.actor_metadata(K.enemy_metadata(
    TARGET_NAME, 'Stagehand', 'Biped', 'Standard', 'Light', 'Walk',
    ['stage', 'crew', 'sandbag'], 'A stage crew member in black with beanie, headset and gaffer tape. He carries a tied burlap counterweight on a rope, cues his headset and swings the weight overhead.'), DESIGN, 'stagehand_sandbag')


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
