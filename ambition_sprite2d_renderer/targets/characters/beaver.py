"""North American beaver: broad incisors and scaly paddle tail."""
from ._small_mammals import BeaverArt, BEAVER, metadata
TARGET_NAME='beaver'
ART=BeaverArt(TARGET_NAME,BEAVER,metadata(TARGET_NAME,'Beaver',['rodent','beaver'],
    'A stocky beaver with paired incisors, webbed hind feet and a broad scaly paddle tail.',('gnaw','swim','tail_slap')))
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
