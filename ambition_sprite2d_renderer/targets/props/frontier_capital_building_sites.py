"""Vacant, reserved construction sites in the initial Western capital.

The embassy shells remain available for later story-dependent construction,
but no particular foreign mission is established by these cards. The house
lot is a separate residential parcel near the public lift. Neither these
markers nor their contact widths implement ownership, construction, or
collision; the scene card IDs are stable references for future authoring.
"""
from functools import partial
from random import Random

from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect
from .frontier_capital_story_sites import plaque
from .frontier_capital_layers import INK

WOOD = '#87694e'
LIGHT = '#c9a87a'
DARK = '#59483a'
ROPE = '#b19a78'


def survey_lot(c, label, seed):
    """A front elevation of stakes and a bare, disturbed strip of ground."""
    w,h=c.size;g=h-12; rng=Random(seed)
    # Low broken ground detail, not a projected horizontal plot polygon.
    for i in range(16):
        x=rng.uniform(14,w-14); y=g-rng.uniform(1.5,5.5)
        c.line([(x-3,y),(x+3,y-.5)],'#b99a71',1.0)
    # Keep the boundaries low and open. No foundation, buildings or flag yet.
    for x in (18,w-18):
        c.poly([(x-4,g),(x-4,g-42),(x,g-47),(x+4,g-42),(x+4,g)],WOOD,DARK,1)
        c.line([(x-2,g-38),(x-2,g-2)],LIGHT,.8)
        rect(c,x-4,g-36,x+4,g-30,'#e0c391',DARK,.7)
        c.poly([(x-9,g),(x-5,g-4),(x+7,g-4),(x+11,g)],'#a98b69',DARK,.7)
    # Short tied strings mark the endpoints, leaving the frontage open.
    for x,dx in ((18,1),(w-18,-1)):
        c.line([(x,g-26),(x+dx*13,g-29),(x+dx*27,g-26)],ROPE,1.4)
        c.line([(x+dx*27,g-26),(x+dx*27,g)],WOOD,2.3)
    # Small survey plaque; do not display the future owner's identity.
    sw=116 if label=='HOUSE LOT' else 90; sx=(w-sw)/2
    for x in (sx+10,sx+sw-10):rect(c,x-2,g-38,x+2,g,WOOD,DARK,.8)
    plaque(c,sx,g-53,sw,26,label,2.2,col='#526560')


def district_marker(c):
    w,h=c.size;g=h-12
    for x in (19,w-19):
        rect(c,x-4,28,x+4,g,WOOD,DARK,1)
        c.disk((x,24),4,LIGHT,DARK,.8)
    plaque(c,9,35,w-18,39,'EMBASSY SITES',2.8)


GROUPS=(
    ('mission_a',(410,100),partial(survey_lot,label='LOT A',seed=71),'wood'),
    ('mission_b',(400,100),partial(survey_lot,label='LOT B',seed=72),'wood'),
    ('mission_c',(360,100),partial(survey_lot,label='LOT C',seed=73),'wood'),
    ('house',(270,100),partial(survey_lot,label='HOUSE LOT',seed=74),'wood'),
    ('district_marker',(202,116),district_marker,'wood'),
)
ART={f'frontier_building_site_{name}':flat_art(size,painter,mat) for name,size,painter,mat in GROUPS}
ROLES={name:'middle' for name in ART}
TARGETS=targets(ART)
