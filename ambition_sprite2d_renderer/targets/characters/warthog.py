"""Warthog in the shared suid family."""
from ._suidae_family import PigArt, WARTHOG

ART = PigArt(WARTHOG)
TARGET_NAME = ART.TARGET_NAME
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE, ROWS = ART.FRAME_SIZE, ART.ROWS
render_frame = _render_frame = ART.render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render':render,'actor_metadata':ACTOR_METADATA}}
