"""An ink pen for props that are drawn by hand as SVG: flat colour, a shaded
side, a lit edge and one dark contour, as the cast has.

One unit is one world unit, ``y`` goes down, and the origin is the top left
of the picture. No drop shadow: the game draws it.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Dict, Iterable, List, Sequence, Tuple

from PIL import ImageChops

from ...authoring.draw_recorder import rasterize_svg
from .art_props import _publisher

Point = Tuple[float, float]
INK = "#2b1a17"


def poly(points: Iterable[Point]) -> str:
    return "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in points) + " Z"


def box(x0: float, y0: float, x1: float, y1: float, r: float = 0.0) -> str:
    if not r:
        return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    return (f"M {x0 + r},{y0} L {x1 - r},{y0} Q {x1},{y0} {x1},{y0 + r} L {x1},{y1 - r} Q {x1},{y1} {x1 - r},{y1} "
            f"L {x0 + r},{y1} Q {x0},{y1} {x0},{y1 - r} L {x0},{y0 + r} Q {x0},{y0} {x0 + r},{y0} Z")


def oval(x: float, y: float, rx: float, ry: float | None = None) -> str:
    ry = rx if ry is None else ry
    return f"M {x - rx},{y} A {rx},{ry} 0 1 1 {x + rx},{y} A {rx},{ry} 0 1 1 {x - rx},{y} Z"


def arch(x0: float, x1: float, spring: float, bottom: float, rise: float) -> str:
    """An opening with a round top: its sides start to curve at ``spring``."""
    mid = (x0 + x1) / 2
    return (f"M {x0},{bottom} L {x0},{spring} C {x0},{spring - rise * .75} {mid - (mid - x0) * .55},{spring - rise} {mid},{spring - rise} "
            f"C {mid + (x1 - mid) * .55},{spring - rise} {x1},{spring - rise * .75} {x1},{spring} L {x1},{bottom} Z")


class InkPen:
    def __init__(self, width: float, height: float, scale: float = 3.0) -> None:
        self.size, self.scale = (width, height), scale
        self.out: List[str] = []
        self._defs = 0
        self._openings: List[str] = []

    def _key(self) -> str:
        self._defs += 1
        return f"d{self._defs}"

    def fall(self, top: str, bottom: str, *, across: bool = False, middle: str = "") -> str:
        """A gradient from ``top`` to ``bottom`` (or left to right)."""
        key = self._key()
        turn = 'x2="1" y2="0"' if across else 'x2="0" y2="1"'
        mid = f'<stop offset="0.5" stop-color="{middle}"/>' if middle else ""
        self.out.append(f'<linearGradient id="{key}" x1="0" y1="0" {turn}><stop offset="0" stop-color="{top}"/>{mid}'
                        f'<stop offset="1" stop-color="{bottom}"/></linearGradient>')
        return f"url(#{key})"

    def glow(self, x: float, y: float, r: float, color: str, strength: float = 0.6, ry: float | None = None) -> None:
        key = self._key()
        self.out.append(f'<radialGradient id="{key}"><stop offset="0" stop-color="{color}" stop-opacity="{strength}"/>'
                        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
        self.out.append(f'<path d="{oval(x, y, r, ry)}" fill="url(#{key})"/>')

    def fill(self, path: str, color: str, ink: float = 0.0, opacity: float = 1.0) -> None:
        line = f'stroke="{INK}" stroke-width="{ink}"' if ink else 'stroke="none"'
        self.out.append(f'<path d="{path}" fill="{color}" {line} opacity="{opacity}" stroke-linejoin="round" stroke-linecap="round"/>')

    def ring(self, outer: str, inner: str, color: str, ink: float = 0.0) -> None:
        """What is between two outlines: a frame round an opening."""
        line = f'stroke="{INK}" stroke-width="{ink}"' if ink else 'stroke="none"'
        self.out.append(f'<path d="{outer} {inner}" fill="{color}" fill-rule="evenodd" {line} stroke-linejoin="round"/>')

    def opening(self, path: str) -> None:
        """Cut ``path`` out of the whole picture: what is behind it shows."""
        self._openings.append(path)

    def line(self, path: str, color: str = INK, width: float = 0.9, opacity: float = 1.0) -> None:
        self.fill_none(path, color, width, opacity)

    def fill_none(self, path: str, color: str, width: float, opacity: float = 1.0) -> None:
        self.out.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}" opacity="{opacity}" '
                        'stroke-linejoin="round" stroke-linecap="round"/>')

    @contextmanager
    def inside(self, path: str, ink: float = 0.0):
        """Marks kept inside ``path``, and then its contour over them."""
        key = self._key()
        self.out.append(f'<clipPath id="{key}"><path d="{path}"/></clipPath><g clip-path="url(#{key})">')
        yield self
        self.out.append("</g>")
        if ink:
            self.line(path, INK, ink)

    def _raster(self, body: str):
        (w, h), k = self.size, self.scale
        size = round(w * k), round(h * k)
        return rasterize_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="0 0 {w} {h}">{body}</svg>', size)

    def image(self):
        image = self._raster("".join(self.out))
        if self._openings:
            holes = self._raster("".join(f'<path d="{path}" fill="#fff"/>' for path in self._openings)).getchannel("A")
            image.putalpha(ImageChops.subtract(image.getchannel("A"), holes))
        return image


def ink_targets(pieces: Dict[str, tuple], tags: Sequence[str] = ("prop", "scenery")) -> Dict[str, dict]:
    """``pieces``: name -> (display name, width, height, draw(pen)[, scale[, contacts]]).
    ``contacts`` are the places a body uses (a bed's pillow), in world units."""
    def one(name, display, w, h, draw, scale=3.0, contacts=()):
        def render(*_):
            pen = InkPen(w, h, scale)
            draw(pen)
            return pen.image()
        frame = (round(w * scale), round(h * scale))
        return _publisher(name, display, [("idle", 1, 1000)], frame, render, {"foot": (frame[0] / 2.0, float(frame[1])), **{key: (x * scale, y * scale) for key, (x, y) in contacts}},
                          "Scenery", list(tags))
    return {name: one(name, *row) for name, row in pieces.items()}


__all__ = ["InkPen", "INK", "poly", "box", "oval", "arch", "ink_targets"]
