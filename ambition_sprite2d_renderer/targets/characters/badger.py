"""A low-slung grey badger with black facial stripes and long digging claws."""
from ._woodland_carnivores import BadgerArt, BADGER, wildlife_metadata
TARGET_NAME='badger'
ART=BadgerArt(TARGET_NAME,BADGER,wildlife_metadata(TARGET_NAME,'Eurasian Badger',['mustelid', 'badger'],'A low-slung grey badger with black facial stripes and long digging claws.',('dig', 'forage')))
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
