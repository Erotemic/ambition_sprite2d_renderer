"""Mallory in her waistcoat. Both outfits use the same motion and joints."""
from dataclasses import replace
from functools import lru_cache

from . import mallory_v2 as base
from ._cast.target import Actor

TARGET_NAME = "mallory_v2_waistcoat"


@lru_cache(maxsize=1)
def actor() -> Actor:
    dressed = base.actor()
    return replace(dressed, name=TARGET_NAME, look=lambda face: replace(dressed.look(face), coat=False))


def render(out_dir, *, rows=None, **opts):
    return actor().render(out_dir, rows)


def render_canonical(out_dir, **opts):
    return actor().render_canonical(out_dir)


def render_portraits(out_dir, **opts):
    return actor().render_portraits(out_dir)


ACTOR_METADATA = actor().actor()
