"""Water Monitor: shared monitor lizard anatomy and motion."""
from __future__ import annotations

from . import _art_cast_kit as K
from ._varanid_family import VaranidArt, WATER, ROWS, TWEENS

TARGET_NAME = 'water_monitor'
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Water Monitor", "Quadruped", "Large", "Medium", "Walk", ["lizard", "reptile", "tail_whip", "bite"],
    "The Asian water monitor of the History dimension's room of Srivijaya: a big dark grey-black lizard with rows of "
    "yellow spots in bands, a long neck, a long narrow head with a forked tongue, and a long flat tail. It walks with "
    "its legs out to the sides. It lifts its head when it sees you, swings its tail, whips you with its tail and bites.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "srivijaya"]

ART = VaranidArt(WATER, ACTOR_METADATA)
FRAME_SIZE = ART.FRAME_SIZE
GROUND = ART.GROUND
pose = ART.pose
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
