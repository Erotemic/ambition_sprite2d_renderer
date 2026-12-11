"""Megalania: shared monitor lizard anatomy and motion."""
from __future__ import annotations

from . import _history_americas_kit as A
from ._varanid_family import VaranidArt, MEGALANIA

TARGET_NAME = 'megalania'
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Megalania", "sahul", "Quadruped", "Large", "Heavy", "Walk", ["lizard", "monitor", "lunge"],
    "The giant monitor lizard of the History dimension's Sahul: long and low, dark olive with pale speckled bands. "
    "It lifts the front of its body and opens its jaws, then lunges low and snaps.",
)

ART = VaranidArt(MEGALANIA, ACTOR_METADATA)
ROWS, TWEENS = ART.ROWS, ART.TWEENS
FRAME_SIZE = ART.FRAME_SIZE
GROUND = ART.GROUND
pose = ART.pose
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
