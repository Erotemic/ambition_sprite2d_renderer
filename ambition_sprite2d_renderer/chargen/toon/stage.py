"""The pen of a part, and where a point of the body is in a view."""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Tuple

from ...authoring.toon_pen import Toon, blend
from ..drawkit import Part
from ..svgout import SvgFragment

Point = Tuple[float, float]
#: The contour, and what a shade and a light lean to: those of the people.
INK, COOL, WARM = (42, 20, 40), (84, 40, 104), (255, 250, 234)
#: How much darker a far arm or leg is: not at all. Jon, three times: "far limbs
#: same colour as near ones". The ink keeps them apart.
FAR = 0.0
#: Widths of a line, in cm: a contour, a line inside it and a detail. The
#: contour is that of the main cast (``_cast``, ``_alice_v3``): the ink on
#: their drawings is 1.2 to 1.4 cm wide on a body of their height.
OUT, IN, FINE = 1.45, 1.08, .78
#: How much wider the ink under a strip is than the strip: both of its edges.
RIM = 1.25


def rgb(colour) -> Tuple[int, int, int]:
    if isinstance(colour, str):
        return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(colour)


def vivid(colour, k: float = 1.18) -> Tuple[int, int, int]:
    """A little more colour, and more light in a dark one: a small figure must
    not go grey, and its cloth must not go into its contour."""
    c = rgb(colour)
    c = blend(c, WARM, max(0.0, .20 * (1 - sum(c) / 3 / 95)))
    mean = sum(c) / 3
    return tuple(int(max(0, min(255, mean + (v - mean) * k))) for v in c)


def mix(a, b, t: float) -> Tuple[int, int, int]:
    return blend(rgb(a), rgb(b), t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class Stage:
    """One view of one figure. ``turn`` is 0 from the front or the back and 1
    from the side; ``front`` is whether the face shows."""

    def __init__(self, fig, view, canvas):
        self.fig, self.view, self.cv = fig, view, canvas
        self.spec, self.k = fig.spec, fig.k
        self.turn = abs(view.s)
        self.front, self.back = view.c > -0.1, view.c < -0.1
        self.parts: List[Part] = []
        #: A detail and its carrier, with how far it is over it (``details``).
        self.over: dict = {}
        #: The parts on the bone of the hand, not of the grip. They are sorted
        #: with the grip, and then go to their bone (``draw_view``).
        self.on_hand: set = set()
        #: By side (-1 is the right): the edge of the opening of a coat, and
        #: what draws its lapel over the cloth of the shoulder.
        self.opening: dict = {}
        self.lapels: dict = {}

    def part(self, name: str, bone: str, z: float, draw: Callable[[Toon], None], *, channel: str = "", shown: int = 1,
             layer: Optional[str] = None, attachment=None) -> None:
        pen = Toon(INK, COOL, WARM, name=f"{self.view.key}-{name}-".replace("_", "-"))
        draw(pen)
        if not pen.out:
            return
        place = f"translate({self.cv.ox:.3f} {self.cv.oy:.3f}) scale({self.cv.unit})"
        self.parts.append(Part(name, bone, z, [SvgFragment("".join(pen.out), place)], name.replace("_", " ").title(),
                               opacity=channel or None, opacity_default=shown if channel else None, depth_layer=layer, attachment=attachment))

    def p(self, v) -> Point:
        return self.view.project(v)

    def joint(self, name: str) -> Point:
        return self.p(self.fig.joints[name])

    # The surface of the trunk.

    def bust(self, y: float) -> float:
        """How far a woman's chest is in front of the ribs at ``y``. It is a
        part of the surface, so each garment over it and each view has it."""
        fig, size = self.fig, self.spec.body.bust if self.fig.female else 0.0
        if not fig.female:
            # The chest of a man: broad, and highest over the ribs.
            t = (y - fig.y_sh) / max(1e-6, fig.y_waist - fig.y_sh)
            return 2.2 * self.k * min(1.2, self.spec.body.chest) * math.sin(math.pi * t) ** 1.2 if 0 < t < 1 else 0.0
        top, low = fig.y_sh + .25 * (fig.y_chest - fig.y_sh), fig.y_under + .25 * (fig.y_waist - fig.y_under)
        if not size or not top < y < low:
            return 0.0
        t, peak = (y - top) / (low - top), .60
        form = math.sin(math.pi / 2 * t / peak) ** 1.3 if t < peak else math.cos(math.pi / 2 * (t - peak) / (1 - peak))
        return (1.4 + 3.8 * size) * self.k * form

    def span(self, y: float, ease: float = 0.0) -> Point:
        """The left and right ends of the trunk at ``y``, on the screen."""
        r, c, s = self.fig.torso.section(y), self.view.c, self.view.s
        mid = r.cl * c + r.cz * s
        return (mid - math.hypot((r.rx + ease) * c, (r.rzb + ease) * s), mid + math.hypot((r.rx + ease) * c, (r.rzf + ease) * s) + self.bust(y) * max(0.0, s))

    def at(self, alpha: float, y: float, ease: float = 0.0, ring=None) -> Point:
        """The point of the trunk at the angle ``alpha`` (0 is forward, 90 the
        character's left). An angle that is out of sight is put on the edge."""
        yaw = self.view.yaw
        turned = (alpha + yaw + 180.0) % 360.0 - 180.0
        a = math.radians(max(-88.0, min(88.0, turned)) - yaw)
        r = ring or self.fig.torso.section(y)
        depth = (r.rzf if math.cos(a) >= 0 else r.rzb) + ease
        l, z = (r.rx + ease) * math.sin(a), r.cz + depth * math.cos(a)
        if ring is None and math.cos(a) > 0:
            z += self.bust(y) * math.cos(a) ** .5
        return (l * self.view.c + z * self.view.s, y)

    def sees(self, alpha: float) -> bool:
        return self.view.facing(alpha) > 0.12


def shade_of(width: float) -> Tuple[float, float]:
    """The shade of a form ``width`` wide: at its back."""
    return (-min(6.5, width * 0.24), 0.0)


#: The light on a form: a narrow edge at its front.
LIT = (-1.5, 0.9)

__all__ = ["FINE", "IN", "INK", "LIT", "OUT", "Stage", "lerp", "mix", "rgb", "shade_of", "vivid"]
