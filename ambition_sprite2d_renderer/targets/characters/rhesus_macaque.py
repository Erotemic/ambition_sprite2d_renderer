"""Articulated rhesus macaque, with the shared primate anatomy."""
from __future__ import annotations
import sys
from . import _art_cast_kit as K
from ._primate_family import PrimateArt, RHESUS, FRAME_SIZE, GROUND, ROWS, TWEENS

TARGET_NAME = 'rhesus_macaque'
BODY_BOX = (107, 100, 229, 217)

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Rhesus Macaque", "Quadruped", "Standard", "Light", "Walk", ["monkey", "macaque", "leap", "grab"],
    "The rhesus macaque of the river towns of the History dimension's Bengal rooms: brown-grey fur that turns "
    "orange-brown on the hips, a bare pink-red face and rump, and a tail of medium length. It walks on all fours with "
    "its tail up, crouches low with its teeth bared, and leaps at you with its hands out to grab.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "bengal"]

ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation':'turnaround','events':[]}
ART = PrimateArt(RHESUS,sys.modules[__name__])
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
