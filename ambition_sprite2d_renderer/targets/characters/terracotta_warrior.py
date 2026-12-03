"""The Terracotta Warrior: a clay soldier of the first emperor's army.

A soldier of fired clay as tall as a man, from the army that was buried
with the first emperor of China: a coat of lamellar armour in rows of small
plates over a knee-long robe, puttees and square-toed shoes, a topknot on
the side of his head and a calm moustache. He holds a ji, a halberd with a
spear point and a dagger-axe blade of bronze. He was painted once; a few
patches of red, green and violet are all that is left. He is cracked.

He is slow and very heavy. At rest he does not move, but a little dust
falls from him. When he sees you his head turns with a puff of clay dust;
his windup lifts the ji high over his head with both hands, and his strike
chops it down into the ground in front of him. A hit knocks a chip off
him; at his death he falls apart into shards and a cloud of dust.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import _history_cast_kit as H
from . import _history_humanoid_rig as R
from ._history_warrior_designs import DESIGNS

TARGET_NAME = "terracotta_warrior"
DESIGN = DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)

ACTOR_METADATA = R.actor_metadata(H.enemy_metadata(
    TARGET_NAME, "Terracotta Warrior", "Biped", "Standard", "Heavy", "WalkHeavy", ["clay", "soldier", "halberd", "cracked"],
    "A clay soldier of the first emperor's army in the History dimension: lamellar armour, a topknot, faded paint and "
    "cracks. Slow and heavy: he lifts his halberd over his head and chops it into the ground in front of him.",
    "silk",
), DESIGN, "terracotta_chop")


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
