"""Impala: a member of the articulated antelope family."""
from . import _history_africa_kit as H
from ._antelope_family import AntelopeArt, IMPALA, ROWS

TARGET_NAME = 'impala'
ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, 'Impala', 'africa', 'Quadruped', 'Standard', 'Medium', 'Walk',
    ['animal', 'antelope', 'horns'], 'A slender tawny antelope with a pale belly, dark rump markings and lyre-shaped horns.',
)
ACTOR_METADATA['tags'] = ['animal', 'history', 'africa']
ACTOR_METADATA['actions'] = {'default_preset': 'peaceful'}
ACTOR_METADATA['animation_bindings'].update({
    'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
    'locomotion.run': {'animation': 'run', 'events': []},
})
ART = AntelopeArt(IMPALA, ACTOR_METADATA)
FRAME_SIZE = ART.FRAME_SIZE
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
