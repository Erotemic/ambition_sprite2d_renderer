"""Sulawesi warty pig, with its original coat and charge contract."""
from . import _art_cast_kit as K
from ._suidae_family import PigArt, WARTY

TARGET_NAME = WARTY.name
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Sulawesi Warty Pig", "Quadruped", "Medium", "Medium", "Walk", ["pig", "beast", "charge", "tusks"],
    "The Sulawesi warty pig of the History dimension's Sulawesi room: a small, stocky, dark grey-brown pig with short legs, "
    "a long warty face with a pale band on the snout, and a crest of stiff hair on its head and neck. People painted it on "
    "the walls of their caves more than 45,000 years ago. It lifts its head and raises its crest when it sees you, puts "
    "its head down and paws the ground, then steps forward and hooks upward with its tusks.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "sulawesi"]

ART = PigArt(WARTY, ACTOR_METADATA)
FRAME_SIZE, ROWS = ART.FRAME_SIZE, ART.ROWS
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render':render,'actor_metadata':ACTOR_METADATA}}
