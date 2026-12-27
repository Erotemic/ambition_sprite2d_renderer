"""The opening of a door that is a prop: its row `door_open`.

The row has the closed picture first and the open door last, as the strip of a
door skin has. The game holds it at the frame that the passage asks for
(`DOOR_OPEN_ROW` in `ambition_render`), so its times are never played.

A door states where its leaves are (`DoorLeaf`), in the units of its picture.
The leaf is cut from the closed picture and swings into the dark behind it
(`terrain.door_swing`), so a door is drawn once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw

from ...terrain.door_swing import OPENING_FRAMES, SLIDE, SWING, Leaf, Room, opening_frames

ROW = "door_open"


@dataclass(frozen=True)
class DoorLeaf:
    """A leaf: its box (x0, y0, x1, y1), how round its top is, the side of its
    hinge, and if it slides to that side and does not swing."""

    box: tuple[float, float, float, float]
    round_top: float = 0.0
    hinge: str = "left"
    slides: bool = False
    #: The left and the right of the arch over a pair of leaves; `round_top` is
    #: then of the arch, and not of one leaf.
    arch: tuple[float, float] | None = None
    #: The colour of the room behind, and of the light on its floor.
    dark: tuple[int, int, int] = (44, 30, 40)
    glow: tuple[int, int, int] = (226, 170, 104)


def _mask(size, leaf: DoorLeaf, unit: float, origin) -> np.ndarray:
    """The leaf as a coverage of the picture, drawn at four times its size."""
    k = 4
    (x0, y0, x1, y1), (ox, oy) = leaf.box, origin
    a, b, c, d = ((x0 - ox) * unit * k, (y0 - oy) * unit * k, (x1 - ox) * unit * k, (y1 - oy) * unit * k)
    image = Image.new("L", (size[0] * k, size[1] * k), 0)
    pen = ImageDraw.Draw(image)  # raw-draw-ok: an L mask has no alpha to composite
    left, right = a, c
    if leaf.arch:
        a, c = ((x - ox) * unit * k for x in leaf.arch)
    r = min(leaf.round_top * unit * k, c - a, (d - b))
    if r > 0:
        rx = min(r, (c - a) / 2)
        pen.rectangle((a, b + r, c - 1, d - 1), fill=255)
        pen.rectangle((a + rx, b, c - rx, b + r), fill=255)
        pen.ellipse((a, b, a + 2 * rx, b + 2 * r), fill=255)
        pen.ellipse((c - 2 * rx, b, c - 1, b + 2 * r), fill=255)
    else:
        pen.rectangle((a, b, c - 1, d - 1), fill=255)
    if leaf.arch:  # one leaf of the pair
        pen.rectangle((-1, -1, left - 1, image.height), fill=0)
        pen.rectangle((right, -1, image.width, image.height), fill=0)
    return np.asarray(image.resize(size, Image.BOX), dtype=np.float32) / 255.0


def opening(closed: Image.Image, leaves: Sequence[DoorLeaf], unit: float, origin=(0.0, 0.0)) -> list[Image.Image]:
    """The frames of the row. `unit` is the pixels of one unit of the picture,
    and `origin` is the unit at its top left."""
    masks = [_mask(closed.size, leaf, unit, origin) for leaf in leaves]
    hole = np.clip(sum(masks), 0.0, 1.0)
    parts = []
    for leaf, mask in zip(leaves, masks):
        x0, x1 = ((x - origin[0]) * unit for x in (leaf.box[0], leaf.box[2]))
        hinge, free = (x0, x1) if leaf.hinge == "left" else (x1, x0)
        parts.append(Leaf(mask, hinge, free, SLIDE if leaf.slides else SWING))
    top, bottom = ((y - origin[1]) * unit for y in (min(leaf.box[1] for leaf in leaves), max(leaf.box[3] for leaf in leaves)))
    data = np.asarray(closed.convert("RGBA"), dtype=np.float32)
    frames = opening_frames(data[..., :3], data[..., 3] / 255.0, hole, parts, Room(leaves[0].dark, leaves[0].glow, top=top, bottom=bottom))
    return [Image.fromarray(np.rint(np.dstack([rgb, alpha * 255.0])).astype(np.uint8), "RGBA") for rgb, alpha in frames]


def doorway(wall: Image.Image, leaves: Sequence[DoorLeaf], unit: float, origin=(0.0, 0.0)) -> Image.Image:
    """The wall with the dark of the room where each leaf is: the last frame of
    an opening, with no leaf in it."""
    hole = np.clip(sum(_mask(wall.size, leaf, unit, origin) for leaf in leaves), 0.0, 1.0)[..., None]
    data = np.asarray(wall.convert("RGBA"), dtype=np.float32)
    dark = np.array([*(v * 0.3 for v in leaves[0].dark), 255.0], dtype=np.float32)
    return Image.fromarray(np.rint(data + (dark - data) * hole).astype(np.uint8), "RGBA")


__all__ = ["DoorLeaf", "OPENING_FRAMES", "ROW", "doorway", "opening"]
