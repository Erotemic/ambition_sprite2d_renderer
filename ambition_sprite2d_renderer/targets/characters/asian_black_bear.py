"""Asian Black Bear: articulated History Dimension ursid."""
from ._ursid_family import UrsidArt, MOON, FRAME_SIZE, ROWS, GROUND, TWEENS

TARGET_NAME = 'asian_black_bear'
BASE_METADATA = {'actor': {'character_id': 'asian_black_bear', 'display_name': 'Asian Black Bear'},
 'body': {'body_plan': 'Quadruped',
          'body_kind': 'Large',
          'mass_class': 'Heavy',
          'traits': ['bear', 'claws', 'rears', 'swipe'],
          'locomotion_hint': 'Walk'},
 'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
 'tags': ['enemy', 'history', 'jomon'],
 'authoring_description': "The Asian black bear (the moon bear) of the History dimension's Jomon "
                          'room: a black bear with a ruff of long hair, a cream V on its chest, '
                          'large round ears set wide and a short tan muzzle. It rears up on its '
                          'hind legs when it sees you, rears again with a forepaw high, and swipes '
                          'at you with its claws.',
 'animation_bindings': {'default': {'animation': 'idle', 'events': []},
                        'locomotion.walk': {'animation': 'walk', 'events': []},
                        'combat.hurt': {'animation': 'hit', 'events': []},
                        'combat.death': {'animation': 'death', 'events': []}}}
ART = UrsidArt(MOON, BASE_METADATA)
ACTOR_METADATA = ART.ACTOR_METADATA
BODY_BOX = ART.BODY_BOX
render_frame = ART.render_frame
_render_frame = render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
