"""Moose on the shared cervid rig."""
from ._cervid_family import MOOSE, make_art

TARGET_NAME = 'moose'
ART = make_art(MOOSE, 'Moose', 'Large', 'Heavy', 'A long-legged moose bull with a high shoulder, heavy muzzle, throat bell and broad palmate antlers.')
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
