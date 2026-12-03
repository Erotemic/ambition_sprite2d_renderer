"""Elk on the shared cervid rig."""
from ._cervid_family import ELK, make_art

TARGET_NAME = 'elk'
ART = make_art(ELK, 'Elk', 'Large', 'Heavy', 'A tall wapiti bull with long swept antlers, a dark neck ruff and buff rump.')
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
