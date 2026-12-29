"""Rival captains of Roo Badely: their hats and their marks.

Each of them comes one time, with a grudge that nobody explains
(`ambition_story`, arcs/voyage-of-the-beagle.md). Their hats are
solids as all hats are (``hats``), so a captain can be a person or an animal.
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import box, oval, path, poly
from ..draw import SIDES
from .details import GOLD, across, at_waist, cuff, detail, ends, on, round_, under_belt
from .hair import hat_of, on_band, seat
from .hats import Brim, corner, hat
from .stage import FINE, IN, INK, LIT, OUT, RIM, lerp, mix, shade_of

HEMP, WEED, SHELL, PALM = (222, 184, 120), (74, 122, 74), (232, 222, 198), (196, 172, 92)


def _flaps(a):
    """How high the brim stands at an angle: up between three corners, that
    are over the brow and behind each ear."""
    return .41 - .33 * corner(a, 3) ** 1.5


TRICORNE = ((0, .98), (.18, .96), (.32, .82), (.41, .56), (.44, .28))
hat("tricorne", TRICORNE, Brim(lambda a: .09 + .34 * corner(a, 3) ** 2.2, _flaps, braid=.036))


def _burnt(a):
    """The fire had the corner behind his right ear."""
    d = abs((a + 120 + 180) % 360 - 180)
    return max(0.0, 1 - d / 46)


def _ragged(a):
    return .05 * math.sin(math.radians(a * 17))


hat("burnt_tricorne", TRICORNE, Brim(lambda a: (.09 + .34 * corner(a, 3) ** 2.2) * (1 - .8 * _burnt(a)), lambda a: _flaps(a) * (1 - .3 * _burnt(a)) + (_ragged(a) if _burnt(a) > .1 else 0), braid=.036))


def _palm(p, f, tone, accent):
    for i in range(-150, 181, 24):
        if f.sees(i) > .1:
            p.line(path([f.on(i, up, f.width(up)) for up in (0, .2, .34)]), FINE * 1.1, mix(tone, INK, .34))


hat("palm_tricorne", TRICORNE, Brim(lambda a: .09 + .34 * corner(a, 3) ** 2.2 + .035 * math.sin(math.radians(a * 11)), lambda a: _flaps(a) + .03 * math.sin(math.radians(a * 15))), marks=_palm)


#: Fore and aft, as an admiral has it.
hat("bicorne", ((0, .98), (.22, .93), (.42, .66), (.55, .34), (.60, .12)), Brim(lambda a: -.24 + .28 * corner(a, 2) ** .5 + .38 * corner(a, 2) ** 2.5, lambda a: .60 - .52 * corner(a, 2) ** .9, braid=.036))


@detail
def eye_patch(st, w):
    """Black leather over the right eye, on a cord."""
    if not st.front:
        return
    from .head import _sockets
    h, hh, hide = st.head, st.head.hh, (44, 38, 48)
    spot = next(((x, y, a) for s, x, y, a, _t in _sockets(h) if s < 0), None)
    if spot is None:
        return
    x, y, _a = spot
    k = max(.62, h.seen(-25))

    def draw(p):
        a, b = h.at(h.edge(.33)[0] + .01, .40), h.at(h.edge(.26)[1] - .01, .275)
        p.line(f"M {a[0]},{a[1]} L {x},{y - hh * .06} L {b[0]},{b[1]}", hh * .026, hide)
        p.shape(path([(x - hh * .115 * k, y - hh * .085), (x + hh * .115 * k, y - hh * .095), (x + hh * .105 * k, y + hh * .040), (x, y + hh * .115), (x - hh * .105 * k, y + hh * .045)], True), hide, IN, 0, LIT)
    st.part("eye_patch", "head", 55.3, draw)


@detail
def rope_harness(st, w):
    """Ropes across the chest and round the waist, each knot perfect."""
    fig, k = st.fig, st.k

    def cord(p, line, wide=2.6):
        d = path(line)
        p.line(d, wide * k + RIM)
        p.line(d, wide * k, HEMP)
        for a, b in zip(line, line[1:]):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            p.line(f"M {m[0] - .8 * k},{m[1] - .9 * k} l {1.6 * k},{1.8 * k}", FINE, mix(HEMP, INK, .5))

    def draw(p):
        for s in (-1, 1):
            line = [st.at(s * lerp(-52, 58, t) + (0 if st.front else 180), lerp(fig.y_sh + 3 * k, fig.y_waist, t), 3.6 * k) for t in (0, .2, .4, .6, .8, 1)]
            cord(p, line)
        if st.front and st.sees(0):
            # A reef knot, where they cross.
            x, y = st.at(2, lerp(fig.y_sh + 3 * k, fig.y_waist, .5), 4.4 * k)
            for dx in (-2.6, 2.6):
                p.line(oval(x + dx * k, y, 3.4 * k, 2.5 * k), 2.0 * k + RIM)
                p.line(oval(x + dx * k, y, 3.4 * k, 2.5 * k), 2.0 * k, mix(HEMP, (255, 250, 234), .3))
    on(st, "torso", "rope_harness", draw, .20)


@detail
def tide_line(st, w):
    """The coat is wet up to a line, with shells and weed at the line."""
    fig, k = st.fig, st.k
    y = lerp(fig.y_sh, fig.y_waist, .42)

    def marks(p):
        line = [st.at(a, y + 1.3 * k * math.sin(math.radians(a * 5)), 3.0 * k) for a, _ in round_(st, 14)]
        p.line(path(line), 1.7 * k, mix(w.outer, (240, 250, 250), .62))
        for i, a in enumerate((-64, -30, 24, 62, 118, -124, 170)):
            if st.view.facing(a) < .3:
                continue
            x, yy = st.at(a, y + (6 + 5 * (i % 3)) * k, 3.2 * k)
            r = (2.5 - .5 * (i % 2)) * k
            p.shape(path([(x - r, yy + r * .7), (x - r * .55, yy - r * .8), (x + r * .55, yy - r * .8), (x + r, yy + r * .7)], True), SHELL, IN * .8, 0, 0)
            p.fill(oval(x, yy - r * .35, r * .36, r * .30), mix(SHELL, INK, .7))
    on(st, "torso", "tide_line", marks, .20)
    h, hh = st.head, st.head.hh
    if hat_of(st).band:
        q = on_band(h, seat(st, h, hat_of(st)))

        def weed(p):
            for u, long in ((-1.02, .30), (-.66, .20), (.98, .24)) if st.turn < .9 else ((-1.10, .32), (-.70, .22)):
                a, b, c = q(u, .02), q(u - .07, long * .55), q(u + .03, long)
                p.shape(path([(a[0] - hh * .036, a[1]), (b[0] - hh * .040, b[1]), c, (b[0] + hh * .034, b[1]), (a[0] + hh * .036, a[1])], True), WEED, IN * .8, 0, 0)
        st.part("hat_weed", "head", 57.9, weed)


@detail
def torn_cuffs(st, w):
    """What ten years do to a sleeve: it ends in rags."""
    k, (_, _re, rw) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W):
            r = rw + 2.6 * k
            teeth = []
            for i in range(9):
                teeth.append(across(E, W, .56 + (.20 if i % 2 else .02), r * (i / 4 - 1)))
            p.shape(poly([across(E, W, .30, -r), *teeth, across(E, W, .30, r)]), w.outer, OUT * .85, 0, 0)
        on(st, f"{depth}_arm_l", f"{depth}_torn_cuff", draw, .04)


@detail
def docking_fines(st, w):
    """Papers with a red stamp, that stand out of a pocket. All are paid."""
    k, y = st.k, st.fig.y_belt + 4 * st.k
    if not st.sees(-46):
        return
    x = st.at(-46, y, 4 * k)[0]

    def draw(p):
        for dx, tip, tone in ((3.4, -14, (236, 226, 200)), (-.4, -17, (252, 246, 228))):
            p.shape(poly([(x + (dx - 4.2) * k, y + tip * k), (x + (dx + 3.6) * k, y + (tip + 1.4) * k), (x + (dx + 3.0) * k, y + 2 * k), (x + (dx - 4.2) * k, y + 2 * k)]), tone, IN * .85, 0, 0)
        for i in range(3):
            p.line(f"M {x - 3 * k},{y + (-13 + 2.6 * i) * k} h {5.0 * k}", FINE, (120, 100, 92))
        p.line(oval(x + .6 * k, y - 4.4 * k, 2.3 * k), 1.1 * k, (200, 44, 48))
        p.shape(box(x - 6.4 * k, y - 1.4 * k, x + 7.4 * k, y + 9 * k, 1.4 * k), mix(w.outer, INK, .18), IN, 0, LIT)
    at_waist(st, "docking_fines", draw, 25.0)


__all__ = []
