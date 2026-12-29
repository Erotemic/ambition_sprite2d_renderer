"""Dr. Tad Small: the parts of a tiny, cranky maker of giant robots.

The story (`ambition_story`, characters/tad-small.md) asks for small stature
and a fussy scientist's outline, in a design of our own: a bald dome with two
horns of hair that he waxes, a laboratory coat that is buttoned at the side up
to his chin, rubber gloves that are too large, and boots with very thick soles.
Nobody is to speak of the soles.

The record asks for the coat with ``outfit.outer_cut: howie``, for the soles
with ``outfit.shoes: geta`` and ``shoe_style: chunky`` (what raises a figure is
the height of its geta), for the hair with ``hair.style: tufts`` and for the
rest with ``game.gear``.
"""

from __future__ import annotations

from ...authoring.toon_pen import box, oval, path, poly
from ..draw import SIDES
from .details import GOLD, across, cuff, detail, ends
from .figure import _chest, st_neck, trunk_outline
from .library import add
from .solid import outline, thin
from .stage import FINE, IN, INK, LIT, OUT, RIM, Stage, lerp, mix, shade_of

#: Where the coat closes, in degrees round him: on his left breast.
CLOSE = 30.0
#: Levels of the jaw, in parts of the height to the chin.
JAW = (.68, .76, .84, .895, .935, .96)
#: The yellow of his collar and his buttons.
YELLOW = (242, 196, 44)


def _coat(st: Stage, p, w, bottom: float) -> None:
    """One plain front from side to side, closed by a row of buttons."""
    fig, k, tone = st.fig, st.k, w.outer
    ease, seam = 2.4 * k, mix(w.outer, INK, .42)

    def marks():
        if not st.front:
            p.line(path([(st.at(180, y)[0], y) for y in (fig.y_sh + 6 * k, fig.y_waist, bottom)]), FINE, seam)
            # A half belt behind.
            y, (a, b) = fig.y_waist + 1 * k, st.span(fig.y_waist, ease)
            m, h = (a + b) / 2, (b - a) * .30
            p.shape(box(m - h, y - 1.8 * k, m + h, y + 1.8 * k, 1.2 * k), tone, IN, 0, 0)
            for s in (-1, 1):
                p.shape(oval(m + s * h * .76, y, 1.0 * k), GOLD, FINE, 0, 0)
            return
        _chest(st, p, tone, ease)
        if not st.sees(CLOSE):
            return
        edge = [st.at(a, y, ease) for a, y in ((CLOSE - 14, fig.y_nb), (CLOSE, fig.y_sh + 5 * k), (CLOSE, fig.y_waist), (CLOSE, bottom + 3))]
        p.line(path(edge), IN, seam)
        for i in range(3):
            y = lerp(fig.y_sh + 9 * k, fig.y_belt - 4.4 * k, i / 2)
            x = st.at(CLOSE - 9, y, ease)[0]
            p.shape(oval(x, y, 1.8 * k * max(.6, st.view.facing(CLOSE - 9)), 1.8 * k), GOLD, FINE * 1.1, 0, 0)
    p.shape(trunk_outline(st, bottom, ease, 1.6 * k), tone, OUT, shade_of(26 * k), LIT, marks)


add("outer", "howie_coat", _coat, sleeves=True, tail=True, full=True, closed=True, closes_at=CLOSE, own_cuffs=True)


def _over_the_sleeve(st: Stage, name: str, over: float) -> None:
    """Over the cloth of the shoulders, which would cut it from the side."""
    if st.turn > .1 and any(p.name == "near_shoulder" for p in st.parts):
        st.over[name] = ("near_shoulder", over)


@detail
def stand_collar(st, w, tone=None):
    """A stiff collar that goes up to his ears, wider at its top."""
    fig, k, tone = st.fig, st.k, tone or mix(w.outer, (255, 252, 240), .35)
    n0, n1 = st_neck(st, fig.y_nb)
    wide, high = (n1 - n0), 11.5 * k
    m = (n0 + n1) / 2 + (.8 * k if st.turn > .1 else 0)
    low, top = wide * .62 + 1.4 * k, wide * .82 + 4.2 * k
    y0, y1 = fig.y_nb + 2.4 * k, fig.y_nb + 2.4 * k - high

    def back(p):
        p.shape(path([(m - top, y1), (m, y1 - 1.4 * k), (m + top, y1)]) + f" L {m + low},{y0} L {m - low},{y0} Z", mix(tone, INK, .30), OUT * .9, 0, 0)

    def front(p):
        if st.back:
            p.shape(path([(m - top, y1), (m, y1 - 1.2 * k), (m + top, y1)]) + f" L {m + low},{y0} Q {m},{y0 + 2 * k} {m - low},{y0} Z", tone, OUT * .9, (-2.0, 0), LIT)
            return
        # Two points with a small gap, where the chin goes.
        gap = m + (wide * .10 if st.turn < .1 else wide * .34)
        for s, x0, x1 in ((-1, m - top, gap - .5 * k), (1, gap + .5 * k, m + top)):
            foot0, foot1 = (m - low, gap) if s < 0 else (gap, m + low)
            if x1 - x0 < 1.0 * k:
                continue
            y_in = y1 + 3.6 * k
            a, b = ((x0, y1), (x1, y_in)) if s < 0 else ((x0, y_in), (x1, y1))
            p.shape(poly([a, b, (foot1, y0 + 1.2 * k if s < 0 else y0), (foot0, y0 if s < 0 else y0 + 1.2 * k)]), tone, OUT * .85, (-1.4, 0), 0)
        p.shape(oval(gap, y0 - .2 * k, 1.3 * k), GOLD, FINE, 0, 0)
    if not st.back:
        st.part("stand_collar_back", "torso", 3.0 if st.turn > .9 else 20.0, back)
    st.part("stand_collar", "torso", 35.6, front)
    if st.front and st.turn > .1:
        # The cloth of the shoulder is over the head, and the collar is under
        # it. The part behind the jaw is drawn one more time over that cloth.
        h, x = st.head, -400
        chin = max(q[1] for q in h.points)
        jaw = [(h.at(h.edge(v)[0], v)[0] - OUT * .5, h.at(0, v)[1]) for v in (chin * t for t in JAW)]
        free = [(x, jaw[0][1]), *jaw, (jaw[-1][0], y0 + 6 * k), (x, y0 + 6 * k)]
        st.part("stand_collar_near", "torso", 35.6, lambda p: p.within(poly(free), lambda: front(p)))
        _over_the_sleeve(st, "stand_collar_near", .30)


@detail
def gold_collar(st, w):
    """The stiff collar, in yellow."""
    stand_collar(st, w, YELLOW)


@detail
def open_breast(st, w):
    """The top of the coat is open on his shirt, and its flap is turned down."""
    if not st.front:
        return
    fig, k = st.fig, st.k
    low = lerp(fig.y_sh, fig.y_waist, .66)

    def draw(p):
        e = 2.6 * k
        # Under the chin, which is lower than the neck from the side.
        top = fig.y_nb + (3.4 if st.turn > .1 else 1.0) * k
        a, b, c = st.at(-40, top, e), st.at(CLOSE, top, e), st.at(CLOSE - 12, low, e)
        p.shape(poly([a, b, c]), w.top, IN, 0, 0)
        # The flap, turned down on his breast: its lining is yellow.
        f = st.at(-60, lerp(fig.y_sh, low, .50), e + 1)
        p.shape(poly([a, f, c]), YELLOW, IN, 0, 0)
    st.part("open_breast", "torso", 35.2, draw)
    _over_the_sleeve(st, "open_breast", .28)


@detail
def power_bands(st, w):
    """The wide rolled ends of his gloves, each with three yellow buttons."""
    k, (_, _re, rw) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W):
            r = rw + 3.4 * k
            cuff(p, st, E, W, r * 1.12, r * .90, .22, 1.04, w.hand, OUT * .9)
            a, b = across(E, W, .25, -r * 1.16), across(E, W, .25, r * 1.16)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 2.6 * k + RIM)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 2.6 * k, mix(w.hand, (255, 236, 226), .28))
            for t in (.44, .64, .84):
                p.shape(oval(*across(E, W, t, 0), 1.9 * k), YELLOW, IN * .7, 0, 0)
        st.part(f"{depth}_rubber_cuff", f"{depth}_arm_l", .6, draw, layer="joint_end")


def platform_boot(st, w, depth: str, side: str, z: float) -> None:
    """A round boot on a sole that is much too thick, with a tread in it."""
    k = st.k
    A = st.joint(f"{side}_ankle")
    long = (st.fig.joints[f"{side}_toe"][2] - st.fig.joints[f"{side}_ankle"][2]) * st.view.s
    drop = st.fig.sole_y - st.fig.joints[f"{side}_ankle"][1]
    half, ground = st.fig.leg_r[3] + 3.0 * k, A[1] + drop
    x0, x1 = A[0] - half * 1.05, A[0] + half * lerp(1.08, .8, st.turn) + long * .72
    high = st.spec.outfit.geta_height * .86
    tone, sole = w.shoe, mix(w.shoe, INK, .62)

    def draw(p):
        p.shape(box(x0 - 1.4 * k, ground - 1.4 * k, x1 + 1.6 * k, ground + high, 1.8 * k), sole, OUT * .95, (-2.0, 0), LIT)
        for t in (.36, .68):
            y = ground + high * t
            p.line(f"M {x0 - .4 * k},{y} H {x1 + .6 * k}", FINE * 1.3, mix(sole, (255, 255, 255), .28))
        top, nose = A[1] - 7.5 * k, min(drop * 1.3, 9.6 * k)
        if st.turn < .1:
            # From the front or from behind: a round toe or a round heel.
            m = (x0 + x1) / 2
            p.shape(path([(A[0] - half * .88, top), (x0 + .4, ground - nose * .7), (x0, ground)]) + f" L {x1},{ground} " + path([(x1, ground), (x1 - .4, ground - nose * .7), (A[0] + half * .88, top)])[2:].replace(f"{x1:.2f},{ground:.2f}", "", 1) + " Z", tone, OUT * .95, (-2.2, 0), LIT,
                    (lambda: p.line(f"M {x0 + 1.4 * k},{ground - nose * .52} Q {m},{ground - nose * 1.15} {x1 - 1.4 * k},{ground - nose * .52}", FINE * 1.3, mix(tone, INK, .45))) if st.front else None)
        else:
            p.shape(f"M {x0 + .6},{top} C {x0 - .6},{top + drop * .5} {x0 - .4},{ground - 2} {x0},{ground} L {x1},{ground} C {x1 + 1.0},{ground - nose * .5} {x1 - .5},{ground - nose} {x1 - 4},{ground - nose} "
                f"L {A[0] + half * .95},{ground - nose * 1.05} C {A[0] + half * .9},{top + drop * .5} {A[0] + half * .9},{top + 2} {A[0] + half * .88},{top} Z", tone, OUT * .95, (-2.2, 0), LIT)
        p.shape(box(x0 - .3 * k, top - 1.4 * k, A[0] + half * 1.02, top + 2.0 * k, 1.2 * k), mix(tone, (255, 236, 226), .20), IN, 0, 0)
    st.part(f"{depth}_foot", f"{depth}_leg_foot", z, draw)


def tufts(st, h, tone, hat):
    """Two horns of hair over the ears, waxed to a point."""
    hh = h.hh
    for s in (-1, 1):
        if st.turn > .9 and s > 0:
            continue
        run = []
        for i in range(27):
            u = i / 26
            # Out from the ear, then up, and the tip comes back in.
            l = s * (.40 + .30 * u ** .8 - .16 * u ** 3)
            run.append((l, -.10 - .10 * u, .34 - .10 * u - .52 * u * u, max(.003, .125 * (1 - u ** 1.25))))
        if st.turn > .9:
            # From the side it sweeps back and up.
            run = [(l, -.08 - .42 * (i / 26), v, r) for i, (l, _z, v, r) in enumerate(run)]
        form = [(h.turned(l, z), v, r) for l, z, v, r in run]
        d = path([h.at(*q) for q in thin(outline([form], 0), .02)], True)
        rib = [h.at(h.turned(l, z), v) for l, z, v, _r in run[4:21:4]]
        far = st.turn > .1 and (s > 0)

        def draw(p, d=d, rib=rib):
            p.shape(d, tone, OUT, (-hh * .05, 0), LIT, lambda: p.line(path(rib), FINE * 1.3, mix(tone, (170, 176, 210), .5)))
        st.part(f"tuft_{'l' if s > 0 else 'r'}", "head", 49.0 if far else 55.6, draw)


__all__ = ["platform_boot", "tufts"]
