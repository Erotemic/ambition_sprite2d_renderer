"""Holy Ghost Noodle: the incorporeal incarnation of the FSM."""
from ._noodle_incarnation import Incarnation

GHOST=Incarnation('ghost_noodle',display_name='Holy Ghost Noodle',
    description='The FSM returns as an incorporeal, luminous tangle of pasta. Independent translucent strands drift beneath a gentle ghost face and a golden halo. It glides, speaks, manifests spiritual radiance and disperses into light.',
    primary='spirit_pulse',locomotion='glide',body_bbox=(350,160,160,250),feet=(430,680),
    portrait=(438,253,245,220),tags=['spectral','floating'])
TARGETS=GHOST.target()
