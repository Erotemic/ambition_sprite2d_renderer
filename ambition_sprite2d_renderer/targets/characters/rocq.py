"""Rocq: the outlaw who robs the coal train, a coal-black cyborg rooster.

He is the marshal's build and moves (`marshal_gallus.draw_marshal`) in
colours and trimmings of his own: coal feathers with a blue shine, a
charcoal duster, an ash poncho with an ember band, an ember lens, and a
miner's lamp on his hat. He carries no star.

He publishes only the rows that his fight and his scenes use.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import List

from . import marshal_gallus as marshal
from ._marshal_gallus_equipment import publish_look

TARGET_NAME = "rocq"
FRAME_SIZE = marshal.FRAME_SIZE
_ROWS = ("idle", "walk", "quickdraw", "spur_kick", "lasso", "reload", "enrage", "turn", "hurt", "death")
ROWS = [row for row in marshal.ROWS if row[0] in _ROWS]

_DYES = {
    "FEATHER": (52, 54, 64),
    "FEATHER_SHADE": (92, 100, 122),
    "SICKLE": (30, 32, 40),
    "SICKLE_SHEEN": (96, 108, 134),
    "COMB": (178, 38, 34),
    "COMB_DARK": (116, 22, 26),
    "BEAK": (206, 160, 70),
    "BEAK_DARK": (146, 104, 40),
    "LEG": (120, 112, 104),
    "LEG_DARK": (82, 76, 72),
    "HAT": (62, 58, 60),
    "HAT_DARK": (38, 36, 40),
    "HAT_LIGHT": (98, 92, 92),
    "COAT": (78, 74, 78),
    "COAT_DARK": (50, 48, 54),
    "VEST": (118, 58, 40),
    "TROUSERS": (92, 82, 70),
    "TROUSERS_DARK": (66, 58, 52),
    "PONCHO": (150, 144, 136),
    "PONCHO_DARK": (104, 98, 94),
    "PONCHO_BAND": (224, 104, 44),
    "LENS_GOLD": (255, 118, 44),
}
DYES = tuple((getattr(marshal, name)[:3], color) for name, color in _DYES.items())

_render_frame = partial(marshal.render_frame, dyes=DYES, badge="lamp")

ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Rocq"},
    "body": {
        "body_plan": "AvianBiped",
        "body_kind": "Robot",
        "mass_class": "Heavy",
        "traits": ["boss", "rooster", "cyborg", "frontier", "western", "outlaw"],
        "locomotion_hint": "Walk",
    },
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["frontier", "boss", "rooster", "cyborg", "western", "outlaw"],
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
}


def render(out_dir: str | Path, **opts) -> List[Path]:
    return publish_look(out_dir, target=TARGET_NAME, rows=ROWS, render_frame=_render_frame,
                        part_frame=partial(_render_frame, parts=True), frame_size=opts.get("frame_size", FRAME_SIZE),
                        actor_metadata=ACTOR_METADATA)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
