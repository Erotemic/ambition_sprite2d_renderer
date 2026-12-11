"""The Black Caiman of the History dimension: the great crocodilian of the Amazon."""
from . import _art_cast_kit as K
from ._crocodilian_family import CrocodilianArt, CAIMAN, FRAME_SIZE, GROUND, LOOPS

TARGET_NAME = 'black_caiman'
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Black Caiman", "Quadruped", "Standard", "Heavy", "Walk", ["crocodilian", "caiman", "lurk", "lunge"],
    "The black caiman of the Amazon, of the History dimension's Amazonia rooms: dark, almost black, with pale "
    "grey-yellow bands on its lower jaw and faint pale bands on its flanks, a heavy broad head with bony ridges over "
    "the eyes, and a heavy tail. It lurks low, draws back, then lunges forward with its jaws open.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "amazonia"]

ART = CrocodilianArt(CAIMAN, ACTOR_METADATA)
ROWS, TWEENS = ART.ROWS, ART.TWEENS
BODY_BOX = ART.BODY_BOX
pose = ART.pose
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
