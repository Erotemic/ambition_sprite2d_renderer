"""Paint supersampled shapes on a transparent layer."""

from typing import Sequence

from PIL import Image

from ..core.draw import Box, Color, Point, overlay_draw


class OverlayPainter:
    """Round logical coordinates and composite each complete shape.

    Paint a fill and its outline on the same layer. Lines use Pillow's
    curved joins and native endpoints.
    """

    def __init__(self, scale: int):
        self.scale = scale

    def _pixel(self, value: float) -> int:
        return round(value * self.scale)

    def _line(self, draw, points, fill: Color, width: float) -> None:
        draw.line(points, fill=fill, width=max(1, self._pixel(width)), joint="curve")

    def line(self, image: Image.Image, points: Sequence[Point], *,
             fill: Color, width: float = 1.0) -> None:
        layer, draw = overlay_draw(image)
        pixels = [(self._pixel(x), self._pixel(y)) for x, y in points]
        self._line(draw, pixels, fill, width)
        image.alpha_composite(layer)

    def polygon(self, image: Image.Image, points: Sequence[Point], *,
                fill: Color | None = None, outline: Color | None = None,
                width: float = 1.0) -> None:
        layer, draw = overlay_draw(image)
        pixels = [(self._pixel(x), self._pixel(y)) for x, y in points]
        draw.polygon(pixels, fill=fill)
        if outline and len(pixels) > 1:
            self._line(draw, pixels + [pixels[0]], outline, width)
        image.alpha_composite(layer)

    def ellipse(self, image: Image.Image, box: Box, *,
                fill: Color | None = None, outline: Color | None = None,
                width: float = 1.0) -> None:
        layer, draw = overlay_draw(image)
        draw.ellipse(tuple(self._pixel(value) for value in box), fill=fill,
                     outline=outline, width=max(1, self._pixel(width)))
        image.alpha_composite(layer)

    def arc(self, image: Image.Image, box: Box, start: float, end: float, *,
            fill: Color, width: float = 1.0) -> None:
        layer, draw = overlay_draw(image)
        draw.arc(tuple(self._pixel(value) for value in box), start=start, end=end,
                 fill=fill, width=max(1, self._pixel(width)))
        image.alpha_composite(layer)
