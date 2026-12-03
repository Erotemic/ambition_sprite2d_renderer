"""Reindeer on the shared cervid rig."""
from ._cervid_family import REINDEER, make_art

TARGET_NAME = 'reindeer'
ART = make_art(REINDEER, 'Reindeer', 'Standard', 'Medium', 'A compact reindeer with broad hooves, pale neck ruff and tall branching antlers.')
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
