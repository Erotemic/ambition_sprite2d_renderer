"""North American raccoon: dark eye mask, long fingers and ringed tail."""
from ._small_mammals import RaccoonArt, RACCOON, metadata
TARGET_NAME='raccoon'
ART=RaccoonArt(TARGET_NAME,RACCOON,metadata(TARGET_NAME,'Raccoon',['procyonid','raccoon'],
    'A stocky raccoon with a pale brow, dark eye mask, five-digit paws and a ringed brush tail.',('forage',)))
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
