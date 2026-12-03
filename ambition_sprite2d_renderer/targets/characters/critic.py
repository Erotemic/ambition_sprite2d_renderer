"""Critic, articulated Amphitheatre performer."""
from __future__ import annotations

import sys
from pathlib import Path

from . import _art_cast_kit as K
from . import _history_humanoid_rig as R
from . import _stage_humanoids as COSTUME

TARGET_NAME = 'critic'
DESIGN = COSTUME.DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)
EXTRA_TRACK_PARENTS = COSTUME.EXTRA_TRACK_PARENTS
ACTOR_METADATA = R.actor_metadata(K.enemy_metadata(
    TARGET_NAME, 'Critic', 'Biped', 'Standard', 'Medium', 'Walk',
    ['stage', 'critic', 'tomato'], 'A portly theatre critic in a velvet-lined opera cape, gold waistcoat, top hat and monocle. He writes reviews, throws tomatoes and swats with his notepad.'), DESIGN, 'critic_tomato')
ACTOR_METADATA['animation_bindings']['action.ranged.primary'] = {'animation':'shoot','events':[]}


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
