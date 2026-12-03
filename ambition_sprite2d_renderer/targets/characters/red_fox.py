"""A slender red fox with black stockings, pointed ears and a white-tipped brush."""
from ._woodland_carnivores import FoxArt, FOX, wildlife_metadata
TARGET_NAME='red_fox'
ART=FoxArt(TARGET_NAME,FOX,wildlife_metadata(TARGET_NAME,'Red Fox',['canid', 'fox'],'A slender red fox with black stockings, pointed ears and a white-tipped brush.',('forage', 'pounce')))
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
