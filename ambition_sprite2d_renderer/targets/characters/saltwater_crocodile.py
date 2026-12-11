"""The Saltwater Crocodile of the History dimension: the great crocodile of the coasts and rivers."""
from . import _art_cast_kit as K
from ._crocodilian_family import CrocodilianArt, SALTWATER, FRAME_SIZE, GROUND, LOOPS

TARGET_NAME = 'saltwater_crocodile'
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Saltwater Crocodile", "Quadruped", "Large", "Heavy", "Walk", ["crocodile", "reptile", "lunge", "jaws"],
    "The saltwater crocodile of the History dimension's rooms of the Austronesian islands and of Dong Son: long and low, "
    "olive-grey with dark bands, with a heavy tail and a long snout full of teeth. It lifts its head when it sees you, "
    "opens its jaws wide, and lunges forward with its jaws open until they snap shut.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "austronesian_islands", "dong_son"]

ART = CrocodilianArt(SALTWATER, ACTOR_METADATA)
ROWS, TWEENS = ART.ROWS, ART.TWEENS
BODY_BOX = ART.BODY_BOX
pose = ART.pose
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
