"""Squelch in office: the ambassador's paper sash, over the same body.

The Magic dimension's would-be diplomat (`squelch.py`) wears it at the
lemonade-stand embassy and in the Hall. The title is in crayon.
"""
from __future__ import annotations

import copy

from . import squelch as base

TARGET_NAME = 'squelch_ambassador'
FRAME_SIZE = base.FRAME_SIZE
BODY_BOX = base.BODY_BOX
ROWS = base.ROWS
ACTOR_METADATA = copy.deepcopy(base.ACTOR_METADATA)
ACTOR_METADATA['actor']['character_id'] = TARGET_NAME
ACTOR_METADATA['actor']['display_name'] = 'Squelch, Ambassador'


def _render_frame(row, i, n):
    return base._render_frame(row, i, n, ambassador=True)


def render(out_dir, **opts):
    del opts
    return base.render_look(TARGET_NAME, _render_frame, ACTOR_METADATA, out_dir)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
