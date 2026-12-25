"""The cartoon pen (`authoring.toon_pen`) for the pieces of `_district_props`.

`toon(draw)` makes a `Piece.draw` from `draw(pen[, t])`. The pen works in the
piece's own coordinates (world units, y down). A piece drawn with it has its
own ink: give the `Piece` no `ink`.
"""

from __future__ import annotations

import numpy as np

from ...authoring.toon_pen import RGB, Toon, arch, blend, box, oval, path, poly, spiral
from ._town_kit import S


def toon(draw, ink: RGB, cool: RGB, warm: RGB):
    """A `Piece.draw` that paints `draw(pen[, t])` on the canvas."""
    def run(c, _k, *t):
        pen = Toon(ink, cool, warm)
        draw(pen, *t)
        # The rasterizer has clean edges at the size of the sheet. The canvas
        # is `S` times that, and averages it back.
        size = (c.W // S, c.H // S)
        image = pen.image(c.o[0], c.o[1], size[0] * S / c.k, size[1] * S / c.k, size)
        data = np.asarray(image, np.float32).repeat(S, 0).repeat(S, 1)
        data = np.pad(data, ((0, c.H - data.shape[0]), (0, c.W - data.shape[1]), (0, 0)))
        c.paint(data[..., 3] / 255.0, data[..., :3])
    return run


__all__ = ["Toon", "toon", "blend", "spiral", "path", "poly", "box", "oval", "arch"]
