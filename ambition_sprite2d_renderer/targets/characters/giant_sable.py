"""Giant sable antelope of Ndongo and Matamba."""
from . import _history_africa_kit as H
from ._antelope_family import AntelopeArt, SABLE, ROWS

TARGET_NAME = 'giant_sable'
ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, "Giant Sable", "ndongo", "Quadruped", "Large", "Heavy", "Walk", ["antelope", "horns", "charge"],
    "The giant sable antelope of Angola (the palanca negra) in the History dimension's Ndongo and Matamba: a glossy black bull "
    "with a white belly, white marks on its black face, a stiff mane and huge horns that sweep back in a curve. It lowers its "
    "horns at you, paws the ground, and charges, then throws its horns up.",
)

ACTOR_METADATA['animation_bindings'].update({
    'locomotion.turnaround': {'animation':'turnaround','events':[]},
    'locomotion.run': {'animation':'run','events':[]},
})
ART = AntelopeArt(SABLE,ACTOR_METADATA)
FRAME_SIZE = ART.FRAME_SIZE
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
