"""The Desert Bandit: a quick raider of the Silk Road.

A lean raider on foot (his camel left without him) in an indigo head wrap
that covers his face to the eyes, a loose ochre coat to the knee with a
crimson sash, baggy sand trousers and soft boots. He has a curved sword of
bright steel with a gold hilt. The tails of his wrap and of his sash fly
out behind him.

He is fast and he does not stay. At rest he bounces on his toes and turns
his sword over in his hand. He runs low. When he sees you his eyes narrow
and the sword comes up; his windup coils him low with the sword back by
his hip, and his strike is a lunge and a wide slash that leaves an arc of
light. A hit throws him back; at his death he falls, and his sword drops
point first into the sand and stands there.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import _history_cast_kit as H
from . import _history_humanoid_rig as R
from ._history_warrior_designs import DESIGNS

TARGET_NAME = "desert_bandit"
DESIGN = DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)

ACTOR_METADATA = R.actor_metadata(H.enemy_metadata(
    TARGET_NAME, "Desert Bandit", "Biped", "Standard", "Light", "Walk", ["raider", "curved_sword", "face_wrap", "fast"],
    "A quick raider of the Silk Road in the History dimension: an indigo face wrap, an ochre coat, a crimson sash and a "
    "curved sword. He coils low, lunges with a wide slash, and is gone again.",
    "silk",
), DESIGN, "desert_bandit_slash")


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
