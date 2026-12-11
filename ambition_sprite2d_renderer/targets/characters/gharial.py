"""The Gharial of the History dimension: the fish-eating crocodile of Bengal's rivers."""
from . import _art_cast_kit as K
from ._crocodilian_family import CrocodilianArt, GHARIAL, FRAME_SIZE, GROUND, LOOPS

TARGET_NAME = 'gharial'
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Gharial", "Quadruped", "Standard", "Heavy", "Walk", ["crocodilian", "gharial", "slide", "snap"],
    "The gharial, the fish-eating crocodile of the Ganges and the Brahmaputra, of the History dimension's Bengal rooms: "
    "low and long and olive-grey, with a very long thin snout and a round knob at its tip. It slides along on its belly, "
    "draws its head back, then lunges and snaps its snout to the side.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "bengal"]

ART = CrocodilianArt(GHARIAL, ACTOR_METADATA)
ROWS, TWEENS = ART.ROWS, ART.TWEENS
BODY_BOX = ART.BODY_BOX
pose = ART.pose
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
