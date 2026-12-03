"""The Hoplite: a Greek citizen soldier of the Classical Shore.

A soldier behind a big round bronze shield (an aspis) with a crimson lambda
on it, in a bronze helmet with a tall crimson crest, a bronze cuirass over a
crimson chiton, bronze greaves, and a red cloak. He holds a long spear (a
dory) with a spike at its butt.

He is the wall of the dimension: his shield comes up first. At rest the
spear stands upright beside him. When he sees you he lifts the shield to
his eyes and levels the spear over its rim (a block). His windup draws the
spear back behind the shield; his strike is a thrust over the rim with a
step. A hit rings on the shield and pushes him back; at his death he falls
on his back and his crest droops.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import _history_cast_kit as H
from . import _history_humanoid_rig as R
from ._history_warrior_designs import DESIGNS

TARGET_NAME = "hoplite"
DESIGN = DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)

ACTOR_METADATA = R.actor_metadata(H.enemy_metadata(
    TARGET_NAME, "Hoplite", "Biped", "Standard", "Medium", "Walk", ["soldier", "shield", "spear", "bronze"],
    "A Greek citizen soldier of the Classical Shore in the History dimension: a round bronze shield with a crimson lambda, "
    "a crested helmet and a long spear. He lifts the shield to his eyes first (a block), then thrusts over its rim.",
    "classical",
), DESIGN, "hoplite_thrust")


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
