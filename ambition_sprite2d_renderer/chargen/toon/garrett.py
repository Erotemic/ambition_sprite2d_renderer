"""Garrett the finch, Scout's maker: the parts that only he has.

Jon, 2026-12-28: he is on the screen for five minutes and must not be wrong, so
he is a custom character on the shared body. The reference is his turnaround:
a crest that no comb can hold, gold glasses, a scarf that is wound two times,
and a long work coat with no lapels, with pale trim on each edge, turned cuffs,
patches on the elbows, a pencil in the breast pocket and a pouch on the belt.

The record asks for the coat with ``outfit.outer_cut: workwear``, for the head
with ``head.portrait: garrett`` and for the rest with ``game.gear``.
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import box, oval, path, poly
from ..draw import SIDES
from .details import GOLD, LEATHER, across, at_waist, cuff, detail, ends, on
from .figure import _belt, _hem, _sides, trunk_outline
from .library import add
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, mix, shade_of

#: The trim is this much paler than the coat, and this wide (cm).
PALE, TRIM = (196, 192, 236), 2.3
#: How far each front edge of the coat is from the middle, in degrees: at the
#: neck, at the belt and at the hem.
EDGE = (10.0, 7.0, 15.0)


def trim_of(w):
    return mix(w.outer, PALE, .52)


def _coat(st: Stage, p, w, bottom: float) -> None:
    """The upper half: two plain fronts with a gap between them, a yoke on the
    shoulders, and a flat collar behind."""
    fig, k, tone, trim = st.fig, st.k, w.outer, trim_of(w)
    ease = 2.2 * k
    seam = mix(tone, INK, .42)

    def front():
        ys = [fig.y_nb - 3 * k, fig.y_chest, fig.y_waist, bottom + 3]
        edge = lambda s: [st.at(s * a, y, ease) for a, y in zip((EDGE[0] + 6, EDGE[0], EDGE[1], EDGE[1]), ys)]
        left, right = edge(-1), edge(1)
        for side in (left, right):
            p.line(path(side), 2 * TRIM * k + IN, seam)
            p.line(path(side), 2 * TRIM * k, trim)
        p.shape(path(left) + " L " + path(right[::-1])[2:] + " Z", w.top, IN, (-1.6, 0), 0)
        for s in (-1, 1):
            if st.sees(s * 34):
                p.line(path([st.at(s * 34, y, ease) for y in (fig.y_under, bottom + 3)]), FINE * 1.2, trim)

    def back():
        p.line(path([(st.at(180, y)[0], y) for y in (fig.y_sh + 8 * k, fig.y_waist, bottom)]), FINE * 1.2, seam)
    p.shape(trunk_outline(st, bottom, ease, 1.2 * k), tone, OUT, shade_of(26 * k), LIT, front if st.front else back)
    if st.front:
        # The cloth of a shoulder stops at the edge of the coat.
        for s in (-1, 1):
            st.opening[s] = [st.at(s * a, y, ease) for a, y in ((EDGE[0] + 6, fig.y_nb - 3 * k), (EDGE[0], fig.y_chest), (EDGE[1], bottom + 3))]


def _band(p, left, right, t0: float, t1: float, sag: float, tone, seam) -> None:
    """A band round the cloth between ``t0`` and ``t1`` of its last quarter."""
    at = lambda q, t: (lerp(q[-2][0], q[-1][0], t), lerp(q[-2][1], q[-1][1], t))
    up, low = (at(left, t0), at(right, t0)), (at(left, t1), at(right, t1))
    mid = lambda e: ((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2 + sag)
    d = (f"M {up[0][0]},{up[0][1]} Q {mid(up)[0]},{mid(up)[1]} {up[1][0]},{up[1][1]} L {low[1][0]},{low[1][1]} "
         f"Q {mid(low)[0]},{mid(low)[1]} {low[0][0]},{low[0][1]} Z")
    p.fill(d, tone)
    for e in (up, low):
        p.line(f"M {e[0][0]},{e[0][1]} Q {mid(e)[0]},{mid(e)[1]} {e[1][0]},{e[1][1]}", FINE, seam)


def _panel(st: Stage, p, w, left, right, edge) -> None:
    """The trim on one front of the skirt of the coat: down its edge and round
    its hem. ``edge`` is the list, of the two, that is at the opening."""
    k, trim, seam = st.k, trim_of(w), mix(w.outer, INK, .42)
    # The far front, half turned, is too narrow for all of it.
    wide = min(1.0, (right[-1][0] - left[-1][0]) / (16 * k))
    if wide > .8:
        _band(p, left, right, .55, .76, 1.0 * k, trim, seam)
    p.line(path(edge), 2 * TRIM * k * wide + IN, seam)
    p.line(path(edge), 2 * TRIM * k * wide, trim)
    mid = [(lerp(a[0], b[0], .5), a[1]) for a, b in zip(left, right)]
    if right[-1][0] - left[-1][0] > 14 * k:
        p.line(path(mid[:4]), FINE * 1.2, trim)


def _skirt_back(st: Stage, p, w, left, right, start: float, end: float) -> None:
    """The back of the skirt: a seam, the band at the hem and the vent."""
    k, trim, seam = st.k, trim_of(w), mix(w.outer, INK, .42)
    _band(p, left, right, .55, .76, 1.0 * k, trim, seam)
    x, top, wide = st.at(180, st.fig.y_belt)[0], lerp(start, end, .52), 5.4 * k * max(.4, -st.view.c)
    p.line(f"M {x},{start} V {top}", FINE * 1.2, seam)
    a, b, c = (x - wide, end + 6 * k), (x, top), (x + wide, end + 6 * k)
    p.line(path([a, b]) + " " + path([b, c]), 2 * TRIM * k + IN, seam)
    p.line(path([a, b]) + " " + path([b, c]), 2 * TRIM * k, trim)
    p.shape(poly([a, b, c]), mix(w.outer, INK, .62), IN, 0, 0)


def _yoke(st: Stage, w) -> None:
    """Behind, the flat collar that lies on the shoulders. In front, its trim
    comes over each shoulder. It is over the covers of the arms."""
    fig, k, trim = st.fig, st.k, trim_of(w)
    ease, seam = 2.6 * k, mix(w.outer, INK, .42)
    low = fig.y_sh + 11.5 * k

    def collar(p):
        at = lambda a, y: st.at(a, y, ease)
        flap = [q for a, q in ((a, at(a, y)) for a, y in ((112, fig.y_nb + 1 * k), (118, fig.y_sh + 3.5 * k), (142, low), (218, low), (242, fig.y_sh + 3.5 * k), (248, fig.y_nb + 1 * k))) if st.sees(a)]
        if len(flap) > 3:
            d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in flap)
            p.within(d + " Z", lambda: (p.fill(d + " Z", w.outer), p.line(d, 2 * TRIM * 1.25 * k + IN, seam), p.line(d, 2 * TRIM * 1.25 * k, trim)))
            p.line(d, IN)

    def over(p):
        for s in (-1, 1):
            if st.turn < .9 and st.sees(s * 40) and (st.turn < .1 or s < 0):
                p.line(path([st.at(s * a, y, ease) for a, y in ((40, fig.y_nb + 5 * k), (60, fig.y_sh + 4 * k), (66, fig.y_chest - 2 * k))]), 1.8 * k, trim)
    st.part("yoke", "torso", 34.0, over if st.front else collar)


def _wound_scarf(st: Stage, w) -> None:
    """Two turns of a thick scarf, and its two ends on the left breast."""
    fig, k, tone = st.fig, st.k, w.accent
    y = fig.y_nb
    fold = mix(tone, INK, .42)
    _yoke(st, w)
    if st.front:
        def tails(p):
            side = st.turn > .9
            for a, long, wide, lean in ((15, 21.0, 3.3, 1.5), (-1, 28.0, 4.0, -1.0)):
                if side and a > 0 or not side and not st.sees(a):
                    continue
                # From the side the longer one hangs over the front of the chest.
                x, c = (st.span(y, 5.0 * k)[1] - 4.6 * k, .72) if side else (st.at(a, y + 6 * k, 4.2 * k)[0], max(.66, st.view.facing(a)))
                x1 = st.at(0, fig.y_chest, 3.4 * k)[0] if side else x + lean * k
                p.shape(poly([(x - wide * k * c * .8, y + 3 * k), (x + wide * k * c * .8, y + 3 * k), (x1 + wide * k * c, y + long * k), (x1 - wide * k * c, y + (long + .8) * k)]), tone, OUT * .85, (-1.8, 0), 0,
                        lambda x=x, x1=x1, c=c, long=long: p.line(f"M {x + 1.1 * k * c},{y + 9 * k} L {x1 + 1.2 * k * c},{y + (long - 4) * k}", FINE, fold))
        st.part("scarf_ends", "torso", 35.2, tails)

    def turns(p):
        # The lower turn is wider, and the upper one lies on it.
        for low, high, out in ((7.6, 5.0, 5.0), (1.6, 5.6, 3.6)):
            a, b = st.span(y, out * k)
            m, yy, h = (a + b) / 2, y + low * k - 2.6 * k, high * k
            d = path([(a + .8 * k, yy - h * .52), (m, yy - h * .28), (b - .8 * k, yy - h * .52), (b + .5 * k, yy), (b - 1.2 * k, yy + h * .52), (m, yy + h * .84), (a + 1.2 * k, yy + h * .52), (a - .5 * k, yy)], True)
            p.shape(d, tone, OUT * .9, (-2.4, 0), LIT, lambda a=a, b=b, m=m, yy=yy, h=h: p.line(f"M {lerp(a, b, .12)},{yy + h * .02} Q {m},{yy + h * .44} {lerp(a, b, .70)},{yy + h * .10}", FINE * 1.1, fold))
    # The throat goes into it, so it is over the head and under the near arm.
    st.part("scarf_turns", "torso", 50.6, turns)


add("outer", "inventor_coat", _coat, sleeves=True, tail=True, full=True, gap=EDGE[1], spread=EDGE[2] - EDGE[1], panel=_panel, back=_skirt_back, scarf=_wound_scarf, belt=LEATHER, own_cuffs=True, hem=.35)


@detail
def turned_cuffs(st, w):
    """Wide cuffs that are turned back, each with a gold button."""
    k, (_, _re, rw) = st.k, st.fig.arm_r
    tone = mix(w.outer, PALE, .34)
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, side=side):
            r = rw + 4.6 * k
            cuff(p, st, E, W, r * .97, r * 1.06, .62, 1.0, tone, OUT * .9)
            out = (-1 if side == "right" else 1) * (1 if st.front else -1) if st.turn < .1 else .1
            x, y = across(E, W, .81, 0)
            p.shape(oval(x + out * r * .52, y, 1.5 * k), GOLD, FINE, 0, 0)
        # Over the hand, so that the hand comes out of it.
        st.part(f"{depth}_turned_cuff", f"{depth}_arm_l", .6, draw, layer="joint_end")


@detail
def elbow_patches(st, w):
    """A leather oval on the outer side of each elbow."""
    k = st.k
    hide = mix(LEATHER, (206, 140, 88), .35)
    for depth, side, _ in SIDES:
        if depth == "far" and st.turn > .1:
            continue
        S, E, W = ends(st, side, "shoulder", "elbow", "wrist")
        r = st.fig.arm_r[1] + 1.5 * k
        out = 0.0 if st.turn > .1 else (-1 if side == "right" else 1) * (1 if st.front else -1)
        x, y = E[0] + out * r * .62, E[1]
        wide = 3.3 * k * (.62 if out else 1.0)

        def draw(p, x=x, y=y, wide=wide):
            p.shape(oval(x, y, wide, 5.0 * k), hide, IN, (-1.2, 0), 0)
        st.part(f"{depth}_elbow_patch", f"{depth}_arm_l", 1.0, draw, layer="joint")


@detail
def pencil_pocket(st, w):
    """A pocket with a flap on his right breast, and a pencil in it."""
    a = -33 if st.turn < .1 else -44 if st.turn < .9 else -70
    if not (st.front and st.sees(a)):
        return
    fig, k = st.fig, st.k
    x, y = st.at(a, fig.y_chest, 3.0 * k)
    y, c, pale = y + 3.0 * k, max(.62, st.view.facing(a)), mix(w.outer, PALE, .30)

    def draw(p):
        h = 1.35 * k * c
        p.shape(poly([(x - h, y), (x - h, y - 6.4 * k), (x, y - 9.4 * k), (x + h, y - 6.4 * k), (x + h, y)]), (250, 204, 84), IN * .85, 0, 0,
                lambda: p.fill(box(x - h, y - 10 * k, x + h, y - 7.2 * k, 0), (238, 150, 130)))
        half = 4.7 * k * c
        p.shape(box(x - half, y - .5 * k, x + half, y + 10 * k, 1.3 * k), w.outer, IN, (-1.2, 0), 0)
        p.shape(path([(x - half - .4 * k, y - 1.2 * k), (x + half + .4 * k, y - 1.2 * k)]) + f" L {x + half + .4 * k},{y + 2.6 * k} L {x},{y + 4.0 * k} L {x - half - .4 * k},{y + 2.6 * k} Z", pale, IN, 0, 0)
        p.shape(oval(x, y + 1.5 * k, 1.05 * k * c, 1.05 * k), GOLD, FINE, 0, 0)
    on(st, "torso", "pencil_pocket", draw, .24)


@detail
def belt_pouch(st, w):
    """One large pouch on his right hip."""
    k, y = st.k, st.fig.y_belt + 2.6 * st.k
    a = -133 if st.back else -40 if st.turn < .1 else -30
    if st.turn > .9:
        a = -76
    if not st.sees(a):
        return
    x, wide, tall = st.at(a, y, 4.4 * k)[0], 7.2 * k * max(.74, st.view.facing(a)), 15.0 * k

    def draw(p):
        p.shape(box(x - wide, y, x + wide, y + tall, 2.0 * k), LEATHER, OUT * .9, (-2.2, 0), LIT)
        p.shape(path([(x - wide, y)]) + f" L {x - wide},{y + tall * .30} L {x},{y + tall * .58} L {x + wide},{y + tall * .30} L {x + wide},{y} Z", mix(LEATHER, INK, .12), IN, 0, 0)
        p.shape(oval(x, y + tall * .46, 1.4 * k), GOLD, FINE, 0, 0)
    at_waist(st, "belt_pouch", draw, 24.9)
