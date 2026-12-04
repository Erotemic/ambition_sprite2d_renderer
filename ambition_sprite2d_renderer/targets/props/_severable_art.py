"""Ordered source-local layer painters for severable scenery.

Use the district publisher's sever_parts row; no second sheet format.
Anchors are in authoring world units, converted to logical pixels by the
publisher. They describe source geometry, not the runtime support policy.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ._town_kit import Canvas

Point = tuple[float, float]


@dataclass(frozen=True)
class ArtLayer:
    name: str
    draw: Callable[[Canvas], None]
    anchors: tuple[tuple[str, Point], ...]


def draw_layers(c, factory, part=None):
    """Paint all layers or one complete layer at its original coordinates."""
    layers = factory(c)
    if part is None:
        for layer in layers:
            layer.draw(c)
    else:
        layers[part].draw(c)


def layer_anchors(factory):
    """Return a district Piece metadata callback for this same geometry."""
    def anchors(c):
        return tuple(dict(layer.anchors) for layer in factory(c))
    return anchors
