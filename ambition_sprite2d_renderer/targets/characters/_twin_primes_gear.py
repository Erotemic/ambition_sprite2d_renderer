"""What The Twin Primes wear and play: the band in room 8675309 of Hylbert's
Hotel (``docs/planning/game/hylberts-hotel.md``).

The recipes are ``data/townsfolk/twin_*.chargen.yaml``. The brothers have one
face and one build; their jackets, their instruments and two centimetres tell
them apart.

Units are the figure's: centimetres, ``x`` to the body's left, ``y`` down,
``z`` forward.
"""

from __future__ import annotations

import math
from typing import Dict, List

from ...chargen.drawkit import Ctx, Part, surface_line, visible
from ...chargen.svgout import FINE
from ._band_instruments import BASS_BODY, GUITAR_BODY, Strap, _strap_line, _strung, _z, strap

TEAL, CORAL, CREAM = "#2fa89f", "#e2685a", "#f6efdc"


def draw_twin_guitar(ctx: Ctx, pt, s: Strap, k: float) -> None:
    """A teal guitar with a cream guard."""
    _strung(ctx, pt, s, k, body=GUITAR_BODY, body_color=TEAL, neck_to=62.0, head_len=16.0, strings=6, scale_from=-14.0, guard=CREAM)


def draw_twin_bass(ctx: Ctx, pt, s: Strap, k: float) -> None:
    """A coral bass with the same guard."""
    _strung(ctx, pt, s, k, body=BASS_BODY, body_color=CORAL, neck_to=78.0, head_len=18.0, strings=4, scale_from=-17.0, guard=CREAM)


def _worn(ctx: Ctx, draw, name: str, label: str, channel: str, rise: float, drop: float) -> List[Part]:
    fig = ctx.fig
    s = strap(fig, rise=rise, drop=drop)
    pt = ctx.new()
    draw(ctx, pt, s, fig.k)
    _strap_line(ctx, pt, fig, s)
    return [Part(name, "torso", _z(ctx), pt.els, label, opacity=channel, opacity_default=0)]


def twin_guitar(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    return _worn(ctx, draw_twin_guitar, "twin_guitar", "Teal guitar (on its strap)", "prop.guitar", 28.0, 0.0)


def twin_bass(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    return _worn(ctx, draw_twin_bass, "twin_bass", "Coral bass (on its strap)", "prop.bass", 22.0, 3.0)


def skinny_tie(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A narrow black tie down the shirt, with its knot at the collar."""
    fig, k = ctx.fig, ctx.fig.k
    shell = fig.torso.shell(0.9 * k)
    pt = ctx.new()
    T = fig.y_belt - fig.y_sh
    path = [(0.0, fig.y_sh + (0.03 + 0.8 * i / 12.0) * T) for i in range(13)]
    for run in surface_line(ctx, shell, path, out=0.2, thresh=0.05):
        pt.line(run, "#17151c", 3.2 * k, smooth=False, fixed=True, cap="butt")
        pt.line(run[:2], "#17151c", 4.6 * k, smooth=False, fixed=True, cap="butt")
        pt.line([(x - 0.7 * k, y) for x, y in run[1:]], "#3b3746", 0.6 * k, smooth=False, fixed=True)
    return [Part("twin_skinny_tie", "torso", 33.2, pt.els, "Skinny tie")] if pt.els else []


def factor_badges(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """Four round badges on the waistcoat, one for each of the drummer's other
    bands. Each has as many dots as its number: 2, 3, 4 and 6."""
    fig, k = ctx.fig, ctx.fig.k
    shell = fig.torso.shell(2.2 * k)
    pt = ctx.new()
    T = fig.y_belt - fig.y_sh
    for a, f, dots, color in ((44.0, 0.36, 2, CORAL), (56.0, 0.52, 3, "#5fc7e8"), (-44.0, 0.38, 4, "#f4f1ea"), (-56.0, 0.55, 6, "#7ccf74")):
        if not visible(ctx, a, 0.25):
            continue
        x, y = ctx.p(shell.point(a, fig.y_sh + f * T, 0.3))
        ring = lambda r, n: [(x + r * k * math.cos(i * math.tau / n - math.pi / 2), y + r * k * math.sin(i * math.tau / n - math.pi / 2)) for i in range(n)]
        pt.region([ring(2.5, 16)], color, outline=FINE * 0.7)
        for cx, cy in ring(1.3, dots):
            pt.flat([[(cx + 0.45 * k * math.cos(t), cy + 0.45 * k * math.sin(t)) for t in (i * math.tau / 8 for i in range(8))]], "#24222c")
    return [Part("twin_factor_badges", "torso", 35.2, pt.els, "Badges of four other bands")] if pt.els else []


#: Gear names, for ``game.gear``.
GEAR = {"twin_guitar": twin_guitar, "twin_bass": twin_bass, "skinny_tie": skinny_tie, "factor_badges": factor_badges}

__all__ = ["GEAR"]
