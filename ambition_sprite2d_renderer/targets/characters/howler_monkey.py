"""Articulated howler monkey, with the shared primate anatomy."""
from __future__ import annotations
import sys
from . import _art_cast_kit as K
from . import _history_americas_kit as A
from ._primate_family import PrimateArt, HOWLER, FRAME_SIZE, GROUND, ROWS, TWEENS

TARGET_NAME = 'howler_monkey'
BODY_BOX = (99, 92, 237, 217)

ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Howler Monkey", "olmec_heartland", "Quadruped", "Standard", "Light", "Walk", ["monkey", "howler", "throw"],
    "A mantled howler monkey of the History dimension's Olmec forest: dark fur with a golden fringe, a bare dark face and "
    "a curling tail. It howls, stands up on its hind legs and throws ripe red fruit at you.",
)

ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation':'turnaround','events':[]}
ART = PrimateArt(HOWLER,sys.modules[__name__])
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
