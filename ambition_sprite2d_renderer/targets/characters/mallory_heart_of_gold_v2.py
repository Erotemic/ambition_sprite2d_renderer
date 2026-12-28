"""Heart of Gold, her last powered form: gold in her hair, a heart of light, a split skirt.

She is ``mallory_v2`` in the ``gold`` outfit of ``_mallory_v2/forms.py``. The game draws the live field round her (``power_fields``).
"""
from __future__ import annotations

from functools import lru_cache

from . import mallory_v2 as base
from . import mallory_heart_of_gold as V1
from ._cast.target import Actor

TARGET_NAME = "mallory_heart_of_gold_v2"


@lru_cache(maxsize=1)
def actor() -> Actor: return base.make(TARGET_NAME, "gold", V1, streams={"idle": (3, 5), "fight_idle": (3, 5), "talk": (3, 5), "transform": (14, 12), "heart_invocation": (16, 10)})


def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)
def render_frame(row, index, count): return actor().frame_of(row, index, count)


ROWS = [(r, c, ms) for r, c, ms in actor().rows]
ACTOR_METADATA = actor().actor()
__all__ = ["ACTOR_METADATA", "ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
