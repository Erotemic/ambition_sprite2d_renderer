"""Oiler, v2: the clean cartoon of ``_oiler_v2/drawing.py`` on the moves of v1.

The game places his magic by itself (``props/oiler_*_fx.py``), so this sheet has only his body. He is the same from both sides, so
the game mirrors him.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache

from . import oiler as V1
from ._cast.motion import Kept
from ._cast.target import Actor
from ._oiler_v2 import change, drawing, parts

TARGET_NAME = "oiler_v2"
FACES = dict(knowing="calm", pleased="happy", delighted="happy", surprised="surprised", thinking="thinking", stern="determined", worried="worried", hurt="pained")
PORTRAITS = {"default": ("idle", "front", "calm", None, 150), "portrait": ("idle", "quarter", "calm", 0.0, 0), "talking": ("talk", "front", None, None, 100), "inspecting": ("idle", "quarter", "thinking", 0.0, 0),
             **{old: ("idle", "quarter", new, 0.0, 0) for old, new in FACES.items()}}


def _buff():
    from .oiler_buff_v2 import actor
    return actor()


def metadata():
    m = {k: v for k, v in deepcopy(V1.ACTOR_METADATA).items() if k != "sockets"}
    return dict(m, visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_oiler_v2/drawing.py"})


@lru_cache(maxsize=1)
def actor() -> Actor:
    return Actor(name=TARGET_NAME, figure=parts.figure, look=lambda f: drawing.Oiler(face=drawing.Face(**drawing.FACES[f])), motion=Kept(TARGET_NAME, parts.Placed.HIPS, 693),
                 rows=V1.BASE_ROWS, metadata=metadata(), faces=FACES, special={"transform": change.to_thin(actor, _buff)}, body=(-95, 95, 860), face_box=(0, -70, 200, 220), portraits=PORTRAITS)


ROWS = V1.BASE_ROWS


def render_frame(row, index, count): return actor().frame_of(row, index, count)
def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)


__all__ = ["ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
