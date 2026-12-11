"""Cave Bear: articulated History Dimension ursid."""
from ._ursid_family import UrsidArt, CAVE, FRAME_SIZE, GROUND

TARGET_NAME = 'cave_bear'
BASE_METADATA = {'actor': {'character_id': 'cave_bear', 'display_name': 'Cave Bear'},
 'body': {'body_plan': 'Quadruped',
          'body_kind': 'Large',
          'mass_class': 'Heavy',
          'traits': ['bear', 'claws', 'rears', 'ice_age'],
          'locomotion_hint': 'Walk'},
 'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
 'tags': ['enemy', 'history', 'ice_age'],
 'authoring_description': 'The huge bear of the caves of Ice Age Europe in the History dimension: '
                          'dark brown, with a steep forehead and long pale claws. It roars when it '
                          'sees you, rears up on its hind legs with its claws out, and comes down '
                          'on you with both paws.',
 'animation_bindings': {'default': {'animation': 'idle', 'events': []},
                        'locomotion.walk': {'animation': 'walk', 'events': []},
                        'combat.hurt': {'animation': 'hit', 'events': []},
                        'combat.death': {'animation': 'death', 'events': []}}}
ART = UrsidArt(CAVE, BASE_METADATA)
ROWS, TWEENS = ART.ROWS, ART.TWEENS
ACTOR_METADATA = ART.ACTOR_METADATA
BODY_BOX = ART.BODY_BOX
render_frame = ART.render_frame
_render_frame = render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
