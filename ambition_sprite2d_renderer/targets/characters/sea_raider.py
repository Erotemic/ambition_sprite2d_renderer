"""Bronze Age Sea Raider with the historical warriors' articulated rig.

Preserve the original feather headdress, striped linen corselet, short
linen kilt, bronze bossed shield and double-edged sword. The catalog's
Lunge already moves the actor forward; the clip supplies the anticipation,
cut and recovery rather than a second baked-in translation.
"""
from __future__ import annotations

import sys
from pathlib import Path

from . import _history_africa_kit as H
from . import _history_humanoid_rig as R
from ._history_warrior_designs import DESIGNS

TARGET_NAME = 'sea_raider'
DESIGN = DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)

ACTOR_METADATA = R.actor_metadata(H.enemy_metadata(
    TARGET_NAME, 'Sea Raider', 'bronze_age', 'Biped', 'Standard', 'Medium',
    'Walk', ['raider', 'sword', 'shield', 'bronze'],
    'One of the Sea Peoples of the Bronze Age collapse in the History dimension: '
    'a headdress of upright feathers, a round shield with bosses and a long '
    'bronze sword. He runs in fast and cuts.'), DESIGN, 'sea_raider_cut')


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
