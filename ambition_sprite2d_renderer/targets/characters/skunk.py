"""A striped skunk with a raised white plume and a tail-up threat display."""
from ._woodland_carnivores import SkunkArt, SKUNK, wildlife_metadata
TARGET_NAME='skunk'
ART=SkunkArt(TARGET_NAME,SKUNK,wildlife_metadata(TARGET_NAME,'Striped Skunk',['mephitid', 'skunk'],'A striped skunk with a raised white plume and a tail-up threat display.',('threat', 'forage')))
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
