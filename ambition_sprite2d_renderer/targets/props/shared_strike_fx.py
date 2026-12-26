"""The strike effects of the shared kits: what a blow is, and not whose it is.

A kit that many characters have (`action_set_presets` in the character
catalog) names one of these as its `attack_vfx`; a character that names its own
sheet keeps it. Drawn by `_strike_fx_common` in its swing space, in colours
that belong to nobody:

- ``fist``: a bare hand or a foot: a short streak of air and a thump.
- ``claw``: three rakes side by side, which tear from the hand to the tip.
- ``bite``: two rows of teeth that are open at contact and snap shut.
- ``peck``: a beak, which shuts to a point.
- ``blade``: a thin edge of bright steel.
- ``servo``: a machine's shove: a hard thump and hot sparks.
- ``spirit``: a pale light that has no edge.
"""

from __future__ import annotations

import math

from ...authoring.fx_motion import fade, sparks
from ...authoring.rig import smoothstep_between as smooth
from ._strike_fx_common import AXIS_Y, HALF, REACH, Palette, renderer, sheet_files, swing_normal, swing_point


def _shut(p: float) -> float:
    """How far two jaws are closed: open on the first frame, shut by the third."""
    return smooth(0.0, 0.34, p)


def _snap(c, pal, p, at):
    """The light where they meet."""
    snap = fade(p, 0.42, 0.8) * smooth(0.12, 0.34, p)
    if snap > 0.0:
        c.glint(at, 24.0 * snap, pal.core, snap, angle=0.2, aspect=0.7, arms=4)
        sparks(c, at, p, seed=23, count=7, speed=44.0, gravity=10.0, colors=(pal.accent, pal.core), alpha=snap, length=8.0, size=1.3)


def _bite(c, path, pal, p):
    """Two rows of teeth about the axis, which pass between each other."""
    teeth = 5
    a = fade(p, 0.4, 1.0)
    back, tip = REACH * 0.2, REACH * 0.95
    gape = HALF * 0.62 * (1.0 - _shut(p)) + HALF * 0.05
    for side in (-1.0, 1.0):
        def lip(t):
            # The jaw turns about its back: the tip opens widest.
            y = gape * (0.55 + 0.55 * t) + HALF * 0.3 * math.sin(math.pi * t) ** 0.8
            return back + (tip - back) * t, AXIS_Y + side * y

        points = [lip(i / 24) for i in range(25)]
        widths = [0.4 + 9.0 * math.sin(math.pi * (0.03 + 0.94 * i / 24)) ** 0.7 * (1.0 - 0.5 * p) for i in range(25)]
        c.ribbon(points, [w * 1.5 for w in widths], pal.edge, 0.6 * a)
        c.ribbon(points, widths, pal.body, 0.9 * a, core=pal.core, core_ratio=0.42)
        for n in range(teeth):
            x, y = lip(0.16 + 0.8 * (n + 0.5) / teeth - 0.03 * side)
            long = HALF * (0.6 if n == teeth - 1 else 0.42) * (1.0 - 0.3 * p)
            half = REACH * 0.3 / teeth
            point = (x + half * 0.3, y - side * long)
            c.poly([(x - half - 2, y), (x + half + 2, y), (point[0], point[1] - side * 3)], pal.edge, 0.7 * a)
            c.poly([(x - half, y), (x + half, y), point], pal.core, a)
            c.poly([(x + half, y), point, (x + half * 0.2, y)], pal.body, a)
    _snap(c, pal, p, (REACH * 0.8, AXIS_Y))


def _peck(c, path, pal, p):
    """A beak: two halves that come to one point, the upper one hooked."""
    a = fade(p, 0.4, 1.0)
    open_ = (1.0 - _shut(p)) * 0.34
    back = REACH * (0.3 + 0.16 * p)
    long = REACH * 0.97 - back
    for side, deep, reach in ((-1.0, 0.5, 1.0), (1.0, 0.34, 0.9)):
        cos, sin = math.cos(open_), math.sin(open_) * side

        def at(u, v):
            # Turned about the back of the beak, and flattened with the row.
            x, y = long * u * reach, HALF * v * side
            return back + x * cos - y * sin * 0.4, AXIS_Y + y * cos + x * sin * 0.62

        ridge = [(i / 16, deep * (1.0 - (i / 16) ** 1.7)) for i in range(17)]
        hook = 0.12 if side < 0 else 0.0
        outline = [at(u, v) for u, v in ridge] + [at(0.98, -hook)] + [at(0.8, 0.015), at(0.0, 0.03)]
        rim = [at(u * 1.015 - 0.01, v + 0.06) for u, v in ridge] + [at(0.99, -hook - 0.07)] + [at(0.8, -0.03), at(-0.02, -0.02)]
        c.poly(rim, pal.edge, 0.7 * a)
        c.poly(outline, pal.body, a)
        c.poly([at(u, v * 0.86) for u, v in ridge[1:14]] + [at(u, v * 0.42) for u, v in ridge[1:14]][::-1], pal.core, 0.9 * a)
    _snap(c, pal, p, (REACH * 0.94, AXIS_Y))


def _claw(c, path, pal, p):
    """Three rakes: the middle one leads, and each closes from the hand."""
    a = fade(p, 0.4, 1.0)
    for rake, (off, lead, wide) in enumerate(((-0.42, 0.9, 0.8), (0.0, 1.0, 1.0), (0.42, 0.86, 0.72))):
        tail = 0.86 * smooth(0.04 + 0.05 * rake, 0.96, p)
        head = lead
        if head - tail < 0.04:
            continue
        points, widths = [], []
        for i in range(41):
            u = i / 40
            t = tail + (head - tail) * u
            x, y = swing_point(path, t)
            nx, ny = swing_normal(path, t)
            # They spread from the paw, as fingers do.
            gap = HALF * off * (0.45 + 0.55 * t) * (1.0 if path.centred else 0.9) + HALF * 0.12
            points.append((x + nx * gap, min(HALF * 2 - 3, max(3, y + ny * gap))))
            widths.append(0.1 + 9.5 * wide * math.sin(math.pi * min(1.0, u ** 1.7)) ** 0.8 * (1.0 - 0.62 * p))
        c.ribbon(points, [w * 1.6 + 1 for w in widths], pal.edge, 0.62 * a)
        c.ribbon(points, widths, pal.body, 0.95 * a, core=pal.core, core_ratio=0.5)


BONE = Palette(core=(255, 254, 244), body=(232, 220, 196), edge=(74, 52, 48), accent=(206, 178, 140))

SHARED = {
    "fist": ("Fist", dict(style="impact", palette=Palette((255, 252, 238), (240, 214, 168), (112, 78, 58), (214, 184, 142)), mote="chalk")),
    "claw": ("Claw", dict(style="blade", palette=Palette((255, 255, 250), (226, 226, 218), (66, 52, 62), (214, 206, 196)), detail=_claw, surface=False)),
    "bite": ("Bite", dict(style="blade", palette=BONE, detail=_bite, surface=False)),
    "peck": ("Peck", dict(style="blade", palette=Palette((255, 250, 226), (240, 204, 122), (92, 62, 38), (226, 214, 190)), detail=_peck, surface=False)),
    "blade": ("Blade", dict(style="blade", palette=Palette((255, 255, 255), (198, 214, 230), (62, 74, 104), (232, 238, 246)))),
    "servo": ("Servo", dict(style="impact", palette=Palette((250, 254, 255), (164, 206, 224), (44, 66, 88), (255, 186, 84)))),
    "spirit": ("Spirit", dict(style="energy", palette=Palette((250, 255, 255), (170, 226, 236), (72, 78, 148), (204, 190, 250)), mote="star")),
}


def _target(name: str, title: str, look: dict) -> tuple[str, dict]:
    target = f"{name}_strike_fx"
    render, metadata = renderer(target, display_name=f"{title} Strike", **look)
    return target, {"render": render, "sheet_files": sheet_files(target), "actor_metadata": metadata}


TARGETS = dict(_target(name, *look) for name, look in SHARED.items())
