"""Eastern gray squirrel: bushy tail, bound and upright feeding."""
from ._small_mammals import SquirrelArt, SQUIRREL, metadata
TARGET_NAME='squirrel'
ART=SquirrelArt(TARGET_NAME,SQUIRREL,metadata(TARGET_NAME,'Gray Squirrel',['rodent','squirrel'],
    'A gray squirrel with a curled brush tail, grasping forepaws and a bounding run.',('feed',)))
ACTOR_METADATA=ART.ACTOR_METADATA
ACTOR_METADATA['animation_bindings']['locomotion.jump']={'animation':'jump','events':[]}
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
