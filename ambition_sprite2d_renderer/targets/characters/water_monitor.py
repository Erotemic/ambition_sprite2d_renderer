"""Water Monitor: shared monitor lizard anatomy and motion."""
from __future__ import annotations

from . import _art_cast_kit as K
from ._varanid_family import VaranidArt, WATER

TARGET_NAME = 'water_monitor'
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Water Monitor", "Quadruped", "Large", "Medium", "Walk", ["lizard", "reptile", "bite"],
    "The Asian water monitor of the History dimension's room of Srivijaya: a big dark grey-black lizard with rows of "
    "yellow spots in bands, a long neck, a long narrow head with a forked tongue, and a long flat tail. It walks with "
    "its legs out to the sides. It raises its head and tail, then snaps with a short step.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "srivijaya"]

ART = VaranidArt(WATER, ACTOR_METADATA)
ROWS, TWEENS = ART.ROWS, ART.TWEENS
FRAME_SIZE = ART.FRAME_SIZE
GROUND = ART.GROUND
pose = ART.pose
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
