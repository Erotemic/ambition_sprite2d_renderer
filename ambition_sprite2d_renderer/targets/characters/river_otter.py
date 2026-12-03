"""A long-bodied river otter with a tapered tail, whiskers and webbed hind feet."""
from ._woodland_carnivores import OtterArt, OTTER, wildlife_metadata
TARGET_NAME='river_otter'
ART=OtterArt(TARGET_NAME,OTTER,wildlife_metadata(TARGET_NAME,'North American River Otter',['mustelid', 'otter'],'A long-bodied river otter with a tapered tail, whiskers and webbed hind feet.',('swim', 'forage')))
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
