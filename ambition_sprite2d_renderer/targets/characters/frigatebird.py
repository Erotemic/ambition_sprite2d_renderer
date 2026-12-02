"""Articulated frigatebird with reusable flight parts."""
from __future__ import annotations

import sys
from . import _art_cast_kit as K
from . import _history_americas_kit as A
from ._flight_bird_family import ROWS, LOOPS, TWEENS
from ._flight_bird_variants import FrigateBird, FRIGATE as SPEC

TARGET_NAME = 'frigatebird'
FRAME_SIZE = SPEC.frame
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Frigatebird", "wayfinders", "Avian", "Small", "Light", "Float", ["bird", "seabird", "floating", "pouch"],
    "A great frigatebird of the History dimension's open ocean: black, with long crooked wings, a forked tail and a red "
    "throat pouch puffed up. It glides, lifts its wings high, and swoops at you hooked bill first.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}
ART = FrigateBird(sys.modules[__name__], SPEC)
render_frame = ART.frame
_render_frame = render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
