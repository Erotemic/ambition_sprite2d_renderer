"""The Vandal: a barbarian of the Fall of Rome, with a pot of paint.

A shaggy barbarian with a horned iron helmet (the horns are a legend, and he
likes the legend), a braided ginger beard, a fur vest over a green tunic,
checked trousers bound with straps, and boots. In one hand he has a little
wooden pot of black paint; in the other, a brush.

He does not burn Rome. He paints moustaches on its statues, and on you. He
is quick: at rest he dips his brush and looks for a face to improve. When
he sees you he grins and lifts the brush; his windup draws it back over
his shoulder, and his strike is a swipe that leaves a curled moustache of
paint in the air. A hit slops paint out of the pot; at his death he falls
on his back and the paint runs out in a puddle.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import _history_cast_kit as H
from . import _history_humanoid_rig as R
from ._history_warrior_designs import DESIGNS

TARGET_NAME = "vandal"
DESIGN = DESIGNS[TARGET_NAME]
FRAME_SIZE = R.FRAME_SIZE
GROUND = R.GROUND
BODY_BOX = DESIGN.body_box
ROWS = R.rows(DESIGN)

ACTOR_METADATA = R.actor_metadata(H.enemy_metadata(
    TARGET_NAME, "Vandal", "Biped", "Standard", "Light", "Walk", ["barbarian", "paint", "brush", "horned_helmet"],
    "A barbarian of the Fall of Rome in the History dimension: a horned helmet, a ginger beard, a fur vest, a pot of black "
    "paint and a brush. He paints moustaches on statues: his swipe leaves a curled moustache of paint in the air.",
    "classical",
), DESIGN, "vandal_daub")


def _render_frame(row: str, i: int, n: int):
    return R.render_frame(sys.modules[__name__], DESIGN, row, i, n)


def render(out_dir: str | Path, **opts):
    return R.publish(sys.modules[__name__], DESIGN, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
