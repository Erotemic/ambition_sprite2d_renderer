"""The Viking Raider: a raider of the Viking north.

A raider with a big ginger beard in two braids, a conical iron helmet with
a nose guard and NO horns (no Viking wore horns in battle: the horns are
from an opera costume of 1876). He wears a blue wool tunic with a belt,
brown trousers with wraps round the shins, and a short red cloak. He holds
a round wooden shield painted red and white with an iron boss, and a
bearded axe.

At rest the axe is on his shoulder. When he sees you he bangs the axe on
the rim of his shield. His windup lifts the axe high behind his head, with
the shield in front; his strike is a step and a chop down in front of him.
A hit thuds on the shield and pushes him back; at his death he falls on
his back.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import _history_cast_kit as H
from . import _history_humanoid_rig as R
from ._history_warrior_designs import DESIGNS

TARGET_NAME = "viking_raider"
DESIGN = DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)

ACTOR_METADATA = R.actor_metadata(H.enemy_metadata(
    TARGET_NAME, "Viking Raider", "Biped", "Standard", "Medium", "Walk", ["soldier", "shield", "axe", "viking"],
    "A raider of the Viking north in the History dimension: a ginger beard in braids, a conical iron helmet with a nose "
    "guard and no horns, a round red and white shield and a bearded axe. He bangs the axe on his shield, lifts it high "
    "and chops down with a step.",
    "viking",
), DESIGN, "viking_raider_chop")


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
