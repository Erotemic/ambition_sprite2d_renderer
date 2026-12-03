"""White-tailed Deer on the shared cervid rig."""
from ._cervid_family import WHITE_TAILED_DEER, make_art

TARGET_NAME = 'white_tailed_deer'
ART = make_art(WHITE_TAILED_DEER, 'White-tailed Deer', 'Standard', 'Medium', 'A slender reddish-brown buck with branched antlers, pale throat and raised white tail.')
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
