"""Articulated golden eagle with reusable flight parts."""
from __future__ import annotations

import sys
from . import _art_cast_kit as K
from . import _history_americas_kit as A
from ._flight_bird_family import FlightBird, EAGLE as SPEC, ROWS, LOOPS, TWEENS

TARGET_NAME = 'golden_eagle'
FRAME_SIZE = SPEC.frame
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Golden Eagle", "Avian", "Small", "Light", "Float", ["history", "steppe", "bird", "eagle", "floating"],
    "A falconer's golden eagle of the Steppe in the History dimension, its leather hood pushed back on its head. It "
    "hovers on deep wing beats, lifts its wings high, and dives at you talons first.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}
ART = FlightBird(sys.modules[__name__], SPEC)
render_frame = ART.frame
_render_frame = render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
