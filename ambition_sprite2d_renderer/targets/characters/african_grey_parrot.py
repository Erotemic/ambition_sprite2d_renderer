"""Articulated african grey parrot with reusable flight parts."""
from __future__ import annotations

import sys
from . import _art_cast_kit as K
from . import _history_americas_kit as A
from ._flight_bird_family import ROWS, LOOPS, TWEENS
from ._flight_bird_variants import ParrotBird, PARROT as SPEC

TARGET_NAME = 'african_grey_parrot'
FRAME_SIZE = SPEC.frame
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "African Grey Parrot", "kongo", "Avian", "Small", "Light", "Float", ["bird", "parrot", "floating", "swoop"],
    "A grey parrot of the Congo forests in the History dimension's kingdom of Kongo: grey, with pale scalloped feathers, a white "
    "face, a black hooked bill and a bright red tail. It hovers, pulls up with its wings high, then swoops at you and pecks.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}
ART = ParrotBird(sys.modules[__name__], SPEC)
render_frame = ART.frame
_render_frame = render_frame
render = ART.render
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
