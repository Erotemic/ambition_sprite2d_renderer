"""A cartoon pen: one bold contour round each shape, flat colour, a hard-edged
shade away from the light and a hard lit edge toward it.

    shape      a form: contour, colour, shade, light, and marks inside it
    puffs      one mass of round tufts (blossom, leaves, cloud, foam)
    line       a stroke

It draws SVG in the units of the caller, y down. The light comes from the
upper left. No drop shadows. Props use it through `targets.props._toon_pen`,
and the ground and the sky of a biome use it directly.
"""

from __future__ import annotations

import math
import re
from typing import Callable, Iterable, Sequence, Tuple

from PIL import Image

from .draw_recorder import rasterize_svg

RGB = Tuple[int, int, int]
Point = Tuple[float, float]
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Q": 4, "A": 7, "Z": 0}


def _around(d: str, pad: float = 40.0) -> str:
    """A rectangle round all that `d` can cover. It is close to the shape: a
    very large one makes the rasterizer slow."""
    words = re.findall(r"[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?", d)
    x = y = 0.0
    xs, ys, i, op = [], [], 0, "M"
    while i < len(words):
        if words[i].isalpha():
            op, i = words[i], i + 1
        n = _ARGS[op.upper()]
        v, i = [float(w) for w in words[i:i + n]], i + n
        if not n:
            continue
        ox, oy = (x, y) if op.islower() else (0.0, 0.0)
        if op in "Hh":
            x = v[0] + ox
        elif op in "Vv":
            y = v[0] + oy
        elif op in "Aa":
            x, y = v[5] + ox, v[6] + oy
            xs += [x - 2 * v[0], x + 2 * v[0]]
            ys += [y - 2 * v[1], y + 2 * v[1]]
        else:
            xs += [a + ox for a in v[::2]]
            ys += [b + oy for b in v[1::2]]
            x, y = v[-2] + ox, v[-1] + oy
        xs.append(x)
        ys.append(y)
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    return f"M {x0:.1f},{y0:.1f} H {x1:.1f} V {y1:.1f} H {x0:.1f} Z "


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


def blend(a: RGB, b: RGB, t: float) -> RGB:
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _css(colour) -> str:
    return colour if isinstance(colour, str) else "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in colour[:3])


def spiral(x: float, y: float, r: float, turns: float = 1.6, side: int = 1, start: float = -math.pi / 2) -> str:
    """A scroll that closes on `x`, `y`."""
    n = int(turns * 14)
    pts = [(x + side * math.cos(start + i / n * turns * math.tau) * r * (1 - i / n * .85),
            y + math.sin(start + i / n * turns * math.tau) * r * (1 - i / n * .85)) for i in range(n + 1)]
    return "M " + " L ".join(f"{a:.2f},{b:.2f}" for a, b in pts)


def path(points: Iterable, close: bool = False) -> str:
    """A smooth curve through `points`."""
    p = [tuple(q) for q in points]
    n = len(p)
    at = (lambda i: p[i % n]) if close else (lambda i: p[max(0, min(n - 1, i))])
    out = [f"M {p[0][0]:.2f},{p[0][1]:.2f}"]
    for i in range(n if close else n - 1):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        out.append(f"C {b[0] + (c[0] - a[0]) / 6:.2f},{b[1] + (c[1] - a[1]) / 6:.2f} "
                   f"{c[0] - (d[0] - b[0]) / 6:.2f},{c[1] - (d[1] - b[1]) / 6:.2f} {c[0]:.2f},{c[1]:.2f}")
    return " ".join(out) + (" Z" if close else "")


class Toon:
    """The pen. `ink` is the colour of its contour, `cool` the colour a shade
    leans to and `warm` the colour a light leans to."""

    def __init__(self, ink: RGB, cool: RGB, warm: RGB, name: str = "t"):
        self.ink, self.cool, self.warm = ink, cool, warm
        #: The start of each ID, for a drawing that goes in a larger SVG.
        self.name = name
        self.out: list[str] = []
        self._n = 0

    def _key(self) -> str:
        self._n += 1
        return f"{self.name}{self._n}"

    def fall(self, *stops, across: bool = False) -> str:
        key = self._key()
        turn = 'x2="1" y2="0"' if across else 'x2="0" y2="1"'
        rows = "".join(f'<stop offset="{i / (len(stops) - 1):.3f}" stop-color="{_css(s)}"/>' for i, s in enumerate(stops))
        self.out.append(f'<linearGradient id="{key}" x1="0" y1="0" {turn}>{rows}</linearGradient>')
        return f"url(#{key})"

    def fill(self, d: str, colour, a: float = 1.0, turn: str = "") -> None:
        self.out.append(f'<path d="{d}" fill="{_css(colour)}" fill-opacity="{a}"{turn}/>')

    def line(self, d: str, width: float = 1.4, colour=None, a: float = 1.0) -> None:
        self.out.append(f'<path d="{d}" fill="none" stroke="{_css(colour or self.ink)}" stroke-width="{width}" stroke-opacity="{a}" '
                        'stroke-linejoin="round" stroke-linecap="round"/>')

    def beam(self, x: float, y: float, half: float, x1: float, y1: float, half1: float, colour, a: float = .2) -> None:
        """Light from a lamp, with a hard edge and a paler middle."""
        for k, s in ((1.0, a), (.6, a * .8)):
            self.fill(poly([(x - half * k, y), (x + half * k, y), (x1 + half1 * k, y1), (x1 - half1 * k, y1)]), colour, s)

    def cut(self, d: str) -> None:
        """Take away what is drawn already in `d`. What comes after it is drawn
        over the hole. The glass of a window that looks out is cut."""
        key, far = self._key(), 'x="-9999" y="-9999" width="19998" height="19998"'
        self.out = [f'<defs><mask id="{key}" maskUnits="userSpaceOnUse" {far}><rect {far} fill="#fff"/><path d="{d}" fill="#000"/></mask></defs>'
                    f'<g mask="url(#{key})">', *self.out, "</g>"]

    def within(self, d: str, marks: Callable[[], None]) -> None:
        """What ``marks`` draws, cut by `d`."""
        key = self._key()
        self.out.append(f'<clipPath id="{key}"><path d="{d}"/></clipPath><g clip-path="url(#{key})">')
        marks()
        self.out.append("</g>")

    def shape(self, d: str, colour, ink: float = 2.4, shade=5.0, lit=2.0,
              marks: Callable[[], None] | None = None, dark=None, light=None, form: str | None = None) -> None:
        """`shade` and `lit` are the widths of the dark and the light side.
        Each can be (across, down); a negative ``across`` puts it on the other
        side. ``form`` is the form that is shaded, when `d` is only a piece of
        it: the ends of a piece then have no shade."""
        key = self._key()
        form = form or d
        around = _around(form)
        self.out.append(f'<clipPath id="{key}"><path d="{d}"/></clipPath><g clip-path="url(#{key})">')
        self.fill(d, colour)
        flat = isinstance(colour, str)
        if marks:
            marks()
        if shade:
            tone = dark or (self.cool if flat else blend(colour, self.cool, .42))
            dx, dy = shade if isinstance(shade, tuple) else (shade, shade * .8)
            self.out.append(f'<path d="{around}{form}" fill-rule="evenodd" fill="{_css(tone)}" fill-opacity="{.30 if flat and not dark else (.62 if marks else 1)}" '
                            f'transform="translate({-dx},{-dy})"/>')
        if lit:
            lx, ly = lit if isinstance(lit, tuple) else (lit, lit)
            tone = light or (self.warm if flat else blend(colour, self.warm, .62))
            self.out.append(f'<path d="{around}{form}" fill-rule="evenodd" fill="{_css(tone)}" fill-opacity="{.6 if flat else 1}" transform="translate({lx},{ly})"/>')
        self.out.append("</g>")
        if ink:
            self.line(d, ink)

    def puffs(self, spots: Sequence, colour, ink: float = 2.4, curls: float = 1.5, shine: float = .6) -> None:
        """One mass of tufts, each (x, y, r), with a curl on the large ones.
        ``shine`` is how light the top of a tuft is."""
        dark, light = blend(colour, self.cool, .42), blend(colour, self.warm, shine)
        for grow, tone, dx, dy, k in ((ink, self.ink, 0, 0, 1), (0, dark, 0, 0, 1), (0, colour, -.10, -.16, .86), (0, light, -.30, -.42, .40)):
            self.fill(" ".join(oval(x + r * dx, y + r * dy, r * k + grow) for x, y, r in spots), tone, turn=' fill-rule="nonzero"')
        if curls:
            for i, (x, y, r) in enumerate(spots):
                if i % 2 == 0 and r > 6:
                    self.line(f"M {x + r * .62:.2f},{y - r * .12:.2f} A {r * .62:.2f},{r * .62:.2f} 0 0 1 {x - r * .06:.2f},{y + r * .56:.2f}", curls, dark if r < 14 else blend(dark, self.ink, .35))

    def svg(self, x0: float, y0: float, w: float, h: float, size) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="{x0} {y0} {w} {h}" '
                f'preserveAspectRatio="none">{"".join(self.out)}</svg>')

    def image(self, x0: float, y0: float, w: float, h: float, size) -> Image.Image:
        """The window `w` by `h` at `x0`, `y0`, in `size` pixels."""
        return rasterize_svg(self.svg(x0, y0, w, h, size), size).convert("RGBA")


__all__ = ["Toon", "blend", "spiral", "path", "poly", "box", "oval", "arch"]
