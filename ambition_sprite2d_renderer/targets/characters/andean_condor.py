"""Articulated andean condor with reusable flight parts."""
from __future__ import annotations

import sys
from . import _art_cast_kit as K
from . import _history_americas_kit as A
from ._flight_bird_family import ROWS, LOOPS, TWEENS
from ._flight_bird_variants import CondorBird, CONDOR as SPEC

TARGET_NAME = 'andean_condor'
FRAME_SIZE = SPEC.frame
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Andean Condor", "andean_highlands", "Avian", "Large", "Medium", "Float",
    ["bird", "condor", "floating", "soaring"],
    "The Andean condor of the History dimension's Andean highlands: a huge black bird with a white ruff round its neck, white "
    "patches on its upper wings and a bare grey-red head. It soars on flat wings with the tips spread like fingers, banks to "
    "look down at you, lifts its wings high, and swoops at you feet first.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}
ART = CondorBird(sys.modules[__name__], SPEC)
render_frame = ART.frame
_render_frame = render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
