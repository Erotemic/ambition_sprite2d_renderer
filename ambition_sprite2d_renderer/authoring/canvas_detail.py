"""How many times larger than its published size a whole picture is painted.

A head is a few dozen pixels of a gameplay frame, too few for a portrait, and
the art is scalable. Set the detail only around one still, from a target whose
painter honours it: a painter that lays out a finished canvas in frame pixels
does not expect a larger one.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache, wraps
from typing import Callable

canvas_detail: ContextVar[int] = ContextVar("canvas_detail", default=1)


@contextmanager
def detailed_canvas(detail: int):
    """Paint whole pictures ``detail`` times larger while this is open."""
    token = canvas_detail.set(max(1, int(detail)))
    try:
        yield
    finally:
        canvas_detail.reset(token)


def detailed_size(raster: tuple[int, int], size: tuple[int, int]) -> tuple[int, int]:
    """The size a supersampled ``raster`` is reduced to: ``size``, times the
    detail as far as the raster holds it."""
    detail = canvas_detail.get()
    if detail == 1:
        return size
    held = min(float(detail), raster[0] / size[0], raster[1] / size[1])
    return round(size[0] * held), round(size[1] * held)


def cached_frames(render: Callable) -> Callable:
    """Cache a clip's frames, for each detail apart. A plain cache gives a
    portrait the frames the sheet was built from, at the sheet's size."""

    @lru_cache(maxsize=None)
    def at_detail(_detail: int, *args):
        return render(*args)

    @wraps(render)
    def frames(*args):
        return at_detail(canvas_detail.get(), *args)

    return frames
