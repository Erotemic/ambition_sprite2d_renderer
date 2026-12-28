"""Oiler at full power, v2: ``_oiler_buff_v2/drawing.py`` on the brawler moves of v1."""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache

from . import oiler_buff as V1
from . import oiler_v2
from ._cast.motion import Kept
from ._cast.target import Actor
from ._oiler_buff_v2 import drawing, parts
from ._oiler_v2 import change

TARGET_NAME = "oiler_buff_v2"


def metadata():
    m = {k: v for k, v in deepcopy(V1.ACTOR_METADATA).items() if k != "sockets"}
    m["authoring_description"] = "Oiler at full power: his own head, head wrap and pixel shades on an enormous bare body, with a wide belt and ragged trousers."
    return dict(m, visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_oiler_buff_v2/drawing.py"})


@lru_cache(maxsize=1)
def actor() -> Actor:
    return Actor(name=TARGET_NAME, figure=parts.figure, look=lambda f: drawing.OilerBuff(face=drawing.Face(**drawing.FACES[f])), motion=Kept(TARGET_NAME, parts.Placed.HIPS, 688, lie=45),
                 rows=V1.BASE_ROWS, metadata=metadata(), faces=oiler_v2.FACES, special={"transform": change.to_buff(oiler_v2.actor, actor)}, body=(-150, 150, 850), face_box=(-10, -70, 200, 220), frame=(440, 280), ground=250.0, portraits=oiler_v2.PORTRAITS)


ROWS = V1.BASE_ROWS


def render_frame(row, index, count): return actor().frame_of(row, index, count)
def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)


__all__ = ["ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
