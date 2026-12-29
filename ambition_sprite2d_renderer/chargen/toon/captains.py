"""Rival captains of Roo Badely: their hats and their marks.

Each of them comes one time, with a grudge that nobody explains
(`ambition_story`, arcs/voyage-of-the-beagle.md). A hat has the seat that all
hats have (``hair.seat``), so a captain can be a person or an animal.
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import box, oval, path, poly
from ..draw import SIDES
from .details import GOLD, across, at_waist, cuff, detail, ends, on, round_, under_belt
from .hair import hat_of, on_band, seat
from .library import part
from .stage import FINE, IN, INK, LIT, OUT, RIM, lerp, mix, shade_of

HEMP, WEED, SHELL, PALM = (222, 184, 120), (74, 122, 74), (232, 222, 198), (196, 172, 92)


def _cocked(p, st, h, tone, trim, weave=None, burnt=None):
    """A hat with its brim turned up on three sides. From the front it has two
    high wings and a dip; from the side it is a boat, high at the stern, with
    its bow over the brow. The crown shows only in the dip."""
    hh, q = h.hh, on_band(h, seat(st, h, hat_of(st)))
    if st.turn < .1:
        edge = [(-1.62, -.40), (-1.12, -.43), (-.56, -.335), (0, -.270), (.56, -.335), (1.12, -.43), (1.62, -.40)]
        low = [(1.20, -.10), (.86, .055), (0, .100), (-.86, .055), (-1.20, -.10)]
        crown = [(-.72, -.20), (-.62, -.42), (0, -.49), (.62, -.42), (.72, -.20)]
    else:
        t = h.t
        back, bow = lerp(-1.42, -1.58, t), lerp(1.62, 1.86, t)
        edge = [(back, -.44), (-.92, -.455), (-.20, -.41), (.62, -.300), (1.18, -.205), (bow, -.125)]
        low = [(lerp(1.26, 1.36, t), .015), (.72, .080), (-.20, .092), (-.94, .040), (lerp(-1.16, -1.24, t), -.16)]
        crown = [(-.52, -.30), (-.40, -.49), (.14, -.50), (.60, -.40), (.76, -.20)]
    char = []
    if burnt:
        # The corner on the left of the picture is gone.
        char = burnt[0 if st.turn < .1 else 1]
        edge, low = [*char, *edge[2:]], low[:-1]
    if st.spec.head.species != "cephalopod":
        # A head that goes up through the hat is its crown.
        p.shape(path([q(*c) for c in crown]) + " Z", mix(tone, INK, .20), OUT, 0, 0)
    top = poly([q(*c) for c in char]).removesuffix("Z").rstrip() + " L " + path([q(*c) for c in edge[len(char):]])[2:] if char else path([q(*c) for c in edge])
    p.shape(top + " L " + path([q(*c) for c in low])[2:] + " Z", tone, OUT, (-hh * .10, 0), LIT, (lambda: weave(p, q)) if weave else None)
    if trim:
        line = path([q(u * .955, v + .030) for u, v in edge[max(0, len(char) - 1):]])
        p.line(line, hh * .038 + RIM * .8)
        p.line(line, hh * .038, trim)
    return q


@part("hat", "tricorne", band=(.250, .205))
def _tricorne(p, st, h, tone, accent):
    """A captain's hat of three corners, with an edge of braid."""
    _cocked(p, st, h, tone, accent)


#: What the fire left of one corner, from the front and from the side.
CHAR = (((-1.10, -.02), (-1.16, -.20), (-1.00, -.14), (-.90, -.31), (-.76, -.22), (-.62, -.36)),
        ((-1.08, -.02), (-1.16, -.22), (-1.00, -.15), (-.84, -.36), (-.68, -.26), (-.50, -.43)))


@part("hat", "burnt_tricorne", band=(.250, .205))
def _burnt(p, st, h, tone, accent):
    """The same hat, and a fire had one of its corners. It is almost out."""
    q, hh = _cocked(p, st, h, tone, accent, burnt=CHAR), h.hh
    edge = CHAR[0 if st.turn < .1 else 1]
    p.shape(poly([*[q(*c) for c in edge], *[q(u + .20, v + .10) for u, v in reversed(edge)]]), (40, 30, 38), IN * .8, 0, 0)
    for u, v in edge[1::2]:
        x, y = q(u + .06, v + .045)
        p.fill(oval(x, y, hh * .022), (255, 132, 44))


@part("hat", "palm_tricorne", band=(.250, .205))
def _palm(p, st, h, tone, accent):
    """A captain's hat that a man wove from palm leaves, on an island."""
    dark = mix(tone, INK, .34)

    def weave(p, q):
        for i in range(-8, 9):
            a, b = q(i * .22 - .14, -.46), q(i * .22 + .14, .11)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE * 1.1, dark)
            a, b = q(i * .22 + .16, -.46), q(i * .22 - .12, .11)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE * .8, dark, .7)
    q = _cocked(p, st, h, tone, None, weave=weave)
    # The ends of the leaves stand off the corners.
    for u, v, du, dv in ((-1.54, -.39, -.30, -.10), (-1.48, -.31, -.38, .00), (1.54, -.38, .30, -.09), (1.46, -.30, .38, .01)) if st.turn < .1 else ((-1.36, -.42, -.28, -.12), (-1.34, -.33, -.38, -.02)):
        a, b, c = q(u, v), q(u + du, v + dv), q(u, v + .05)
        p.shape(poly([a, b, c]), tone, IN, 0, 0)


@part("hat", "bicorne", band=(.235, .195))
def _bicorne(p, st, h, tone, accent):
    """An admiral's hat, far too tall, across the head, with a cockade."""
    hh, q = h.hh, on_band(h, seat(st, h, hat_of(st)))
    if st.turn < .1:
        d = [(-1.72, .02), (-1.42, -.17), (-.86, -.43), (0, -.56), (.86, -.43), (1.42, -.17), (1.72, .02), (.86, .062), (0, .085), (-.86, .062)]
    else:
        w = lerp(1.26, 1.04, h.t)
        d = [(-w, .02), (-w * .92, -.30), (-w * .42, -.53), (.12, -.56), (w * .66, -.42), (w * 1.02, -.16), (w * 1.05, .02), (.40, .075), (-.40, .075)]
    p.shape(path([q(*c) for c in d], True), tone, OUT, (-hh * .12, 0), LIT)
    ridge = path([q(u * .93, v + .040) for u, v in (d[1:6] if st.turn < .1 else d[1:6])])
    p.line(ridge, hh * .036 + RIM * .8)
    p.line(ridge, hh * .036, accent)
    if st.front:
        x, y = q(.0 if st.turn < .1 else .34, -.25)
        for r, c in ((.105, (244, 236, 214)), (.070, (196, 44, 52)), (.034, accent)):
            p.shape(oval(x, y, hh * r * (1 if st.turn < .1 else .86), hh * r), c, IN * .8, 0, 0)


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
