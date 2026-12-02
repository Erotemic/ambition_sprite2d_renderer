"""Greater Kudu: a member of the articulated antelope family."""
from . import _history_africa_kit as H
from ._antelope_family import AntelopeArt, KUDU, ROWS

TARGET_NAME = 'greater_kudu'
ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, 'Greater Kudu', 'africa', 'Quadruped', 'Large', 'Heavy', 'Walk',
    ['animal', 'antelope', 'horns'], 'A tall striped antelope with broad ears, a throat fringe and paired spiral horns.',
)
ACTOR_METADATA['tags'] = ['animal', 'history', 'africa']
ACTOR_METADATA['actions'] = {'default_preset': 'peaceful'}
ACTOR_METADATA['animation_bindings'].update({
    'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
    'locomotion.run': {'animation': 'run', 'events': []},
})
ART = AntelopeArt(KUDU, ACTOR_METADATA)
FRAME_SIZE = ART.FRAME_SIZE
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
