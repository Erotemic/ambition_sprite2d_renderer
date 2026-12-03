"""Masai giraffe on the shared giraffid / okapi family."""
from ._okapi_family import GiraffidArt, MASAI, MASAI_ACTOR_METADATA

TARGET_NAME = 'masai_giraffe'
ART = GiraffidArt(MASAI, MASAI_ACTOR_METADATA)
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
ACTOR_METADATA = MASAI_ACTOR_METADATA
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
