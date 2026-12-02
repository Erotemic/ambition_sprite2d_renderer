"""Gemsbok: a member of the articulated antelope family."""
from . import _history_africa_kit as H
from ._antelope_family import AntelopeArt, ORYX, ROWS

TARGET_NAME = 'oryx'
ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, 'Gemsbok', 'africa', 'Quadruped', 'Large', 'Heavy', 'Walk',
    ['animal', 'antelope', 'horns'], 'A sturdy desert oryx with pale hide, contrasting black face markings and long straight horns.',
)
ACTOR_METADATA['tags'] = ['animal', 'history', 'africa']
ACTOR_METADATA['actions'] = {'default_preset': 'peaceful'}
ACTOR_METADATA['animation_bindings'].update({
    'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
    'locomotion.run': {'animation': 'run', 'events': []},
})
ART = AntelopeArt(ORYX, ACTOR_METADATA)
FRAME_SIZE = ART.FRAME_SIZE
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
