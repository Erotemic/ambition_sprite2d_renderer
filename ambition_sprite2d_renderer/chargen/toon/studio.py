"""The things on the clothes and faces of the people of the Art dimension.

They are details, as those in ``details`` are, and they go in the same list.
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import box, oval, path, poly
from ..draw import SIDES
from .details import GOLD, LEATHER, LINEN, _on_breast, across, at_waist, cuff, detail, ends, far, on, ring_line
from .figure import LENGTHS, limb, trunk_outline
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, mix, vivid

ROSE, LEAF, PETAL = (232, 62, 74), (62, 142, 84), (255, 186, 84)
WHITE, NAVY = (250, 247, 240), (44, 56, 104)


def _flower(p, x, y, r, tone, wide=1.0, petals=6):
    """An open flower: petals round a gold middle."""
    for i in range(petals):
        t = i * math.tau / petals - math.pi / 2
        p.shape(oval(x + math.cos(t) * r * .56 * wide, y + math.sin(t) * r * .56, r * .50 * lerp(.75, 1, wide), r * .50), tone, FINE * .8, 0, 0)
    p.fill(oval(x, y, r * .52 * wide, r * .52), tone)
    p.shape(oval(x, y, r * .27 * wide, r * .27), GOLD, FINE, 0, 0)


def on_front(st: Stage) -> str:
    """What carries a thing that goes over the front and over both shoulders."""
    return "near_shoulder" if any(q.name == "near_shoulder" for q in st.parts) and st.front else "torso"


@detail
def flower_crown(st, w):
    """Large flowers over the front of the hair, with leaves between them."""
    h, hh = st.head, st.head.hh
    spots = []
    for a, tone, r in ((-92, PETAL, .115), (-58, ROSE, .140), (-20, vivid((214, 84, 160)), .150), (20, PETAL, .140), (58, ROSE, .140), (92, vivid((214, 84, 160)), .115)):
        see = math.cos(math.radians(a + h.yaw))
        if see > -.12:
            x, y = h.at(*h.ring(a, .115 + .055 * abs(a) / 92, 1.13))
            spots.append((see, x, y - hh * .035, r * hh, tone))
    if not spots:
        return

    def draw(p):
        for _see, x, y, r, _t in spots:
            for s in (-1, 1):
                p.shape(path([(x, y), (x + s * r * .95, y - r * .85), (x + s * r * 1.5, y - r * .30), (x + s * r * .8, y + r * .35)], True), LEAF, IN * .75, 0, 0)
        for see, x, y, r, tone in sorted(spots):
            _flower(p, x, y, r, tone, lerp(.55, 1.0, min(1.0, max(0.0, see) * 1.3)))
    st.part("flower_crown", "head", 57.6, draw)


@detail
def stone_beads(st, w):
    """A heavy string of green stones round the neck."""
    fig, k = st.fig, st.k
    if not st.front:
        return

    def draw(p):
        for a in range(-85, 86, 17):
            if st.sees(a):
                big = math.cos(math.radians(a))
                x, y = st.at(a, fig.y_nb + (3.4 + 6.4 * big ** 1.4) * k, 1.6 * k)
                r = (1.9 + 1.2 * big) * k
                p.shape(oval(x, y, r, r), (72, 168, 140), IN * .75, 0, .5)
    on(st, on_front(st), "stone_beads", draw, .32)


@detail
def yoke(st, w):
    """The square front of an embroidered blouse: a gold line round a panel of
    flowers."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return
    y0, y1 = fig.y_nb + 2 * k, fig.y_chest + 11 * k

    def draw(p):
        edge = lambda e: [st.at(-e, y0, 1.4 * k), st.at(-e, y1, 1.4 * k), *[(x, y) for x, y in (st.at(a, y1, 1.4 * k) for a in (-e / 2, 0, e / 2))], st.at(e, y1, 1.4 * k), st.at(e, y0, 1.4 * k)]
        p.fill(poly(edge(50)), mix(w.top, INK, .34))
        p.line(path(edge(50)[:2]) + " " + path(edge(50)[1:6]) + " " + path(edge(50)[5:]), 2.6 * k, w.accent)
        for a, y, tone in ((-34, y1 - 5 * k, PETAL), (0, y1 - 5.5 * k, WHITE), (34, y1 - 5 * k, PETAL)):
            if st.sees(a):
                x, _ = st.at(a, y, 1.4 * k)
                _flower(p, x, y, 3.7 * k, tone, max(.5, st.view.facing(a)), 5)
    on(st, "torso", "yoke", lambda p: p.within(trunk_outline(st, fig.y_belt + 3 * k, 1.0 * k), lambda: draw(p)), .20)


@detail
def brush_pocket(st, w):
    """A pocket with two paint brushes, and paint where the hand went."""
    k = st.k

    def draw(p, x, y, c):
        for dx, lean, tone in ((-2.4, -2.2, (96, 162, 214)), (2.2, 2.0, (250, 214, 96))):
            a, b = (x + dx * k * c, y + 2 * k), (x + (dx + lean) * k * c, y - 11 * k)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 2.3 * k + 2.0)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 2.3 * k - .4, (206, 150, 92))
            p.shape(path([(b[0] - 1.9 * k * c, b[1]), (b[0] - 2.2 * k * c, b[1] - 3.4 * k), (b[0] + lean * .4 * k * c, b[1] - 7.4 * k), (b[0] + 2.2 * k * c, b[1] - 3.4 * k), (b[0] + 1.9 * k * c, b[1])], True), tone, IN * .75, 0, 0)
        p.shape(path([(x - 6 * k * c, y), (x + 6 * k * c, y), (x + 5.6 * k * c, y + 9 * k), (x, y + 11.4 * k), (x - 5.6 * k * c, y + 9 * k)]) + " Z", mix(w.top, INK, .10), IN, 0, 0)
    _on_breast(st, w, "brush_pocket", -42 if st.turn < .9 else -56, draw, 6)


@detail
def paint_daubs(st, w):
    """Paint on the front of the shirt and on a sleeve."""
    fig, k = st.fig, st.k
    tones = ((82, 170, 110), (240, 120, 90), (250, 206, 84), (90, 150, 220))

    def daub(p, x, y, r, tone):
        p.fill(path([(x - r, y - r * .2), (x - r * .2, y - r * .9), (x + r * .9, y - r * .5), (x + r * .7, y + r * .5), (x - r * .1, y + r * .8)], True), tone)
        p.fill(oval(x + r * 1.4, y + r * .7, r * .28), tone)
    if st.front:
        def draw(p):
            p.within(trunk_outline(st, fig.y_belt + 3 * k, 1.0 * k), lambda: drops(p))

        def drops(p):
            for i, (a, y, r) in enumerate(((26, fig.y_under + 3 * k, 2.9), (44, fig.y_waist, 2.1), (-20, fig.y_waist + 3 * k, 2.4))):
                if st.sees(a):
                    daub(p, st.at(a, y, 1.6 * k)[0], y, r * k, tones[i])
        on(st, "torso", "paint_daubs", draw, .24)
    S, E = ends(st, "right", "shoulder", "elbow")
    on(st, "near_arm_u", "paint_sleeve", lambda p: daub(p, *across(S, E, .66, .6 * k), 2.3 * k, tones[3]), .01)


@detail
def ruff(st, w):
    """A great pleated collar, as wide as the head."""
    fig, k, h, hh = st.fig, st.k, st.head, st.head.hh
    y = fig.y_nb + (3.4 if st.turn < .1 else 1.0) * k
    mid = (h.at(h.turned(0, -.05), 0)[0] + sum(st.span(y, 0)) / 2) / 2
    wide, tall, n = hh * (.62 if st.turn < .1 else .56), hh * .165, 13

    def draw(p):
        # Two edges of loops, and the pleats go from the neck to them.
        rim = []
        for i in range(2 * n):
            t = math.tau * i / (2 * n)
            g = 1.0 if i % 2 else .86
            rim.append((mid + math.cos(t) * wide * g, y + math.sin(t) * tall * lerp(1, g, .6)))
        p.shape(path(rim, True), WHITE, OUT * .9, (0, 2.6), 0)
        dark = mix(WHITE, INK, .40)
        for i in range(n + 1):
            t = math.pi * i / n
            x1, x0 = mid + math.cos(t) * wide * .93, mid + math.cos(t) * wide * .44
            p.line(f"M {x0},{y + math.sin(t) * tall * .22 - tall * .18} Q {lerp(x0, x1, .5)},{y + math.sin(t) * tall * .75} {x1},{y + math.sin(t) * tall * .90}", FINE * 1.1, dark)
    st.part("ruff", "torso", 49.0 if st.front else 53.5, draw)
    if st.front:
        carrier = on_front(st)
        st.over["ruff"] = (carrier, .32)
        if st.turn > .1 and any(q.name == "facial_hair" for q in st.parts):
            # The beard lies on the ruff.
            st.over["facial_hair"] = (carrier, .34)


@detail
def doublet(st, w):
    """Gold braid down the front with a row of buttons, and sleeves that are
    slashed to show the linen."""
    fig, k, (rs, re, _rw) = st.fig, st.k, st.fig.arm_r

    def front(p):
        for a in (-13, 13):
            if st.sees(a):
                p.line(path([st.at(a, y, 2.8 * k) for y in (fig.y_nb + 3 * k, fig.y_chest, fig.y_under, fig.y_waist, fig.y_belt - 1 * k)]), 1.7 * k, GOLD)
        for i in range(5):
            y = lerp(fig.y_nb + 9 * k, fig.y_belt - 5 * k, i / 4)
            x = st.at(0, y, 3.0 * k)[0]
            p.shape(oval(x, y, 1.7 * k * max(.6, st.view.c), 1.7 * k), GOLD, IN * .75, 0, 0)
    if st.front and st.sees(0):
        on(st, "torso", "doublet", front, .22)
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def slashes(p, S=S, E=E, tone=far(st, depth, LINEN)):
            for t, off in ((.36, -.42), (.36, .42), (.66, 0)):
                a, b = across(S, E, t - .15, off * rs), across(S, E, t + .17, off * rs)
                c, d = across(S, E, t, (off - .25) * rs), across(S, E, t, (off + .25) * rs)
                p.shape(path([a, c, b, d], True), tone, IN * .7, 0, 0)
        on(st, f"{depth}_arm_u", f"{depth}_slashes", slashes, .01)


@detail
def earring(st, w):
    """A gold ring in the ear."""
    h, hh = st.head, st.head.hh
    if st.front and st.turn < .1:
        x, y = h.at(h.turned(-(h.section(.50)[0] + .012), -.075), .615)
    elif st.turn > .1:
        x, y = h.at(h.turned(-(h.section(.50)[0] + .012), -.075), .615)
    else:
        return
    st.part("earring", "head", 56.0, lambda p: (p.line(oval(x, y + hh * .032, hh * .036, hh * .044), IN * 2.0), p.line(oval(x, y + hh * .032, hh * .036, hh * .044), IN * .9, GOLD)))


def mime_paint(st, h) -> None:
    """The white face of a mime, with a black diamond through each eye. The
    ears and the neck stay bare."""
    if not st.front or st.spec.head.species != "human":
        return
    from .head import MIME, _sockets
    hh, black = h.hh, (40, 34, 48)
    skull = path(h.profile() if st.turn > .9 else h.outline(), True)

    def white(p):
        ring = lambda a, v: h.at(*h.ring(a, v))
        edge = lambda s: [ring(s * a, v) for a, v in ((80, .16), (84, .34), (86, .50), (84, .64), (78, .78), (62, .92))]
        low = [ring(a, h.low + .10) for a in (-30, 0, 30)]
        far_ = [h.at(1.3, 1.3), h.at(1.3, .05)] if st.turn > .1 else edge(1)[::-1]
        d = path([*edge(-1), *low, *far_], True)
        p.within(skull, lambda: (p.fill(d, MIME), p.line(path(edge(-1)), FINE * 1.2, (196, 160, 146)), st.turn < .1 and p.line(path(edge(1)), FINE * 1.2, (196, 160, 146))))
        # Over the outline, so it is drawn again.
        p.line(skull, OUT)
    st.part("face_paint", "head", 52.5, white)

    def eyes(p):
        for s, x, y, wide, tall in _sockets(h):
            if s != h.behind:
                for way, long in ((-1, 2.0), (1, 2.5)):
                    p.fill(path([(x - wide * .30, y + way * tall * .2), (x, y + way * tall * long), (x + wide * .30, y + way * tall * .2)]) + " Z", black)
    st.part("eye_diamonds", "head", 53.6, eyes)


def _geisha(st, h) -> None:
    from .kimono import face_paint
    face_paint(st, h)


#: What each ``face.makeup`` paints.
PAINTS = {"geisha": _geisha, "mime": mime_paint}


@detail
def hat_flower(st, w):
    """One red flower on the side of a hat."""
    from .hair import hat_of, on_band, seat
    h, hh = st.head, st.head.hh
    band = seat(st, h, hat_of(st))
    if band is None:
        return
    x, y = on_band(h, band)(.10 if st.turn > .1 else .62, -.17)
    if st.back and st.turn < .1:
        return

    def draw(p):
        p.line(f"M {x},{y} q {-hh * .05},{hh * .06} {-hh * .02},{hh * .12}", IN * 1.6, LEAF)
        _flower(p, x, y, hh * .115, ROSE)
    st.part("hat_flower", "head", 58.4, draw)


@detail
def breton(st, w):
    """The stripes of a sailor's shirt, on the body and the sleeves."""
    fig, k, (rs, re, rw) = st.fig, st.k, st.fig.arm_r
    e = 1.0 * k
    if w.coat.draw:
        return

    def body(p):
        y0, y1, n = fig.y_chest - 3 * k, fig.y_belt - 2 * k, 6
        p.within(trunk_outline(st, fig.y_belt + 3 * k, e), lambda: [
            p.line(path(ring_line(st, lerp(y0, y1, i / (n - 1)), e, 2.6 * k)), 2.5 * k, NAVY) for i in range(n)])
    on(st, "torso", "breton", body, .10)
    for depth, side, _ in SIDES:
        S, E, W = ends(st, side, "shoulder", "elbow", "wrist")
        tone = far(st, depth, NAVY)

        def bands(p, a, b, r0, r1, ts, tone=tone):
            for t in ts:
                r = lerp(r0, r1, t) + 1.2 * k
                c, d, m = across(a, b, t, -r), across(a, b, t, r), across(a, b, t + .05, 0)
                p.line(f"M {c[0]},{c[1]} Q {m[0]},{m[1]} {d[0]},{d[1]}", 2.5 * k, tone)
        on(st, f"{depth}_arm_u", f"{depth}_breton_u", lambda p, S=S, E=E, bands=bands: p.within(limb(st, S, E, (rs, lerp(rs, re, .5), re)), lambda: bands(p, S, E, rs, re, (.30, .52, .74))), .01)
        on(st, f"{depth}_arm_l", f"{depth}_breton_l", lambda p, E=E, W=W, bands=bands: p.within(limb(st, E, W, (re, lerp(re, rw, .5), rw)), lambda: bands(p, E, W, re, rw, (.26, .48, .70))), .01)


@detail
def cravat(st, w):
    """A tall white collar, and a black silk that is wound round it and tied
    in a loose bow with a silver pin."""
    fig, k = st.fig, st.k
    y = fig.y_nb
    silk = w.accent

    def draw(p):
        a, b = st.span(y, 1.2 * k)
        m = (a + b) / 2
        if st.front:
            x = st.at(0, y, 2 * k)[0]
            for s, end in ((-1, a), (1, b)):
                p.shape(poly([(end, y - 7.5 * k), (lerp(end, x, .74), y - 5 * k), (lerp(end, x, .45), y + 1 * k), (end, y + 1 * k)]), WHITE, IN, 0, 0)
        p.shape(path([(a - .8 * k, y - 3.6 * k), (m, y - 1.4 * k), (b + .8 * k, y - 3.6 * k), (b + 1.2 * k, y + 1.6 * k), (m, y + 4.6 * k), (a - 1.2 * k, y + 1.6 * k)], True), silk, OUT * .8, (-1.6, 0), 0)
        if st.front and st.sees(0):
            x, yy = st.at(0, y + 4.4 * k, 3 * k)
            c = max(.62, st.view.c)
            for s, long in ((-1, 12), (1, 10)):
                p.shape(path([(x, yy), (x + s * 5.4 * k * c, yy + long * .7 * k), (x + s * 4.0 * k * c, yy + long * k), (x + s * .4 * k * c, yy + long * .75 * k)], True), silk, IN, 0, 0)
                p.shape(path([(x, yy), (x + s * 4 * k * c, yy - 4.2 * k), (x + s * 8.4 * k * c, yy - 1.4 * k), (x + s * 7 * k * c, yy + 3.2 * k), (x + s * 2 * k * c, yy + 1.6 * k)], True), silk, IN, (-1.0, 0), 0)
            p.shape(oval(x, yy, 2.0 * k * c, 2.2 * k), (206, 214, 226), IN * .8, 0, 0)
    st.part("cravat", "torso", 35.6, draw)


def _sleeves(st, w, name, marks, over=.01):
    """Marks on the cloth of both sleeves: ``marks(p, a, b, r0, r1, depth)`` on
    each half of an arm, cut by its outline."""
    rs, re, rw = (r + (3.0 if w.over else 1.0) * st.k for r in st.fig.arm_r)
    for depth, side, _ in SIDES:
        S, E, W = ends(st, side, "shoulder", "elbow", "wrist")
        for end, a, b, r0, r1 in (("u", S, E, rs, re), ("l", E, W, re, rw)):
            on(st, f"{depth}_arm_{end}", f"{depth}_{name}_{end}", lambda p, a=a, b=b, r0=r0, r1=r1, depth=depth: p.within(
                limb(st, a, b, (r0, (r0 + r1) / 2, r1), end=.86 if a is E else 1.0), lambda: marks(p, a, b, r0, r1, depth)), over)


@detail
def tweed(st, w):
    """Lines of another wool across and down a jacket."""
    fig, k = st.fig, st.k
    dark, light = mix(w.outer, INK, .34), mix(w.outer, (255, 226, 170), .34)
    low = fig.y_belt + 4 * k

    def body(p):
        def lines():
            for i in range(6):
                p.line(path(ring_line(st, lerp(fig.y_sh + 5 * k, low, i / 5), 2.2 * k, 2.6 * k)), FINE * 1.5, light if i % 2 else dark)
            for a in range(-165, 180, 30):
                # The front of the jacket is open.
                if st.sees(a) and abs(a) > 30:
                    p.line(path([st.at(a, y, 2.2 * k) for y in (fig.y_sh, fig.y_chest, fig.y_under, fig.y_waist, low)]), FINE * 1.5, light if a % 60 else dark)
        p.within(trunk_outline(st, fig.y_belt + 3 * k, 1.6 * k), lines)
    on(st, "torso", "tweed", body, .015)

    def skirt(p):
        # Under the belt, to the edge of the jacket.
        y0, y1 = fig.y_belt + 5 * k, fig.y_hip + (fig.sole_y - fig.y_hip) * LENGTHS[w.o.outer_length] - 1.6 * k
        for a in range(-165, 180, 30):
            if st.view.facing(a) > .25 and abs(a) > 30:
                b, c = st.at(a, y0, 3.0 * k)[0], st.at(a, min(y1, fig.y_hipw), 4.4 * k)[0]
                p.line(f"M {b},{y0} L {c},{y1}", FINE * 1.5, light if a % 60 else dark)
    if w.o.outer_length == "hip":
        on(st, "coat_front" if st.front else "coat_lining", "tweed_low", skirt, .05)

    def sleeve(p, a, b, r0, r1, depth):
        for i, t in enumerate((.12, .36, .60, .84)):
            r = lerp(r0, r1, t)
            c, d, m = across(a, b, t, -r), across(a, b, t, r), across(a, b, t + .06, 0)
            p.line(f"M {c[0]},{c[1]} Q {m[0]},{m[1]} {d[0]},{d[1]}", FINE * 1.5, far(st, depth, light if i % 2 else dark))
        for off in (-.38, .38):
            c, d = across(a, b, 0, off * r0), across(a, b, 1, off * r1)
            p.line(f"M {c[0]},{c[1]} L {d[0]},{d[1]}", FINE * 1.5, far(st, depth, dark))
    _sleeves(st, w, "tweed", sleeve)


@detail
def pearls(st, w):
    """A string of pearls, over the collar."""
    fig, k = st.fig, st.k
    if not st.front:
        return

    def draw(p):
        for a in range(-80, 81, 16):
            if st.sees(a):
                big = math.cos(math.radians(a))
                x, y = st.at(a, fig.y_nb + (2.6 + 9.0 * big ** 1.4) * k, 2.0 * k)
                p.shape(oval(x, y, (1.9 + .7 * big) * k), (252, 246, 236), IN * .75, 0, 0)
    on(st, on_front(st), "pearls", draw, .32)


@detail
def manuscript(st, w):
    """A coat that is made of written pages: lines of ink on all of it."""
    fig, k, ink = st.fig, st.k, mix(w.outer, (70, 48, 84), .58)

    def rows(p, y0, y1, ease, spread=0.0, step=4.4):
        n = int((y1 - y0) / (step * k))
        for i in range(n):
            y = y0 + i * step * k
            # Each paragraph has a short last line, and then a gap.
            if i % 5 == 4:
                continue
            for col, (a0, a1) in enumerate(((-150, -104), (-82, -46), (46, 82), (104, 150), (162, 198))):
                a1 = a1 - (20 if i % 5 == 3 else 0)
                pts = [st.at(a, min(y, fig.y_hipw), ease + spread * i / max(1, n)) for a in (a0, (a0 + a1) / 2, a1) if st.view.facing(a) > .10]
                if len(pts) > 1:
                    p.line(path([(x, y + (col % 2) * .8 * k) for x, _ in pts]), FINE * 1.25, ink)
    on(st, "torso", "manuscript", lambda p: p.within(trunk_outline(st, fig.y_belt + 3 * k, 1.6 * k), lambda: rows(p, fig.y_sh + 9 * k, fig.y_belt + 2 * k, 2.0 * k)), .015)
    end = fig.y_hip + (fig.sole_y - fig.y_hip) * .78
    on(st, "coat_front" if st.front else "coat_lining", "manuscript_low", lambda p: rows(p, fig.y_belt + 9 * k, end, 3.0 * k, 3.0 * k), .05)

    def sleeve(p, a, b, r0, r1, depth):
        for i in range(7):
            if i % 5 == 4:
                continue
            t = .10 + i * .135
            r = lerp(r0, r1, t) * .74
            c, d = across(a, b, t, r), across(a, b, t, -r * (.1 if i % 5 == 3 else 1))
            p.line(f"M {c[0]},{c[1]} L {d[0]},{d[1]}", FINE * 1.25, far(st, depth, ink))
    _sleeves(st, w, "manuscript", sleeve)


@detail
def ear_quill(st, w):
    """A white quill behind the ear."""
    h, hh = st.head, st.head.hh
    a, m, b = (h.at(h.turned(-.44, z), v) for z, v in ((.10, .50), (-.22, .10), (-.50, -.26)))
    if st.turn < .1:
        a, m, b = (h.at(h.turned(-l, 0), v) for l, v in ((.41, .50), (.52, .08), (.72, -.24)))

    def draw(p):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = max(1e-6, math.hypot(dx, dy))
        nx, ny = -dy / n * hh, dx / n * hh
        at = lambda t, off: (lerp(a[0], b[0], t) + nx * off, lerp(a[1], b[1], t) + ny * off)
        p.shape(path([at(.22, 0), at(.40, .075), at(.72, .100), at(1.0, .0), at(.80, -.075), at(.45, -.060)], True), WHITE, IN, 0, 0)
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE * 1.3, mix(WHITE, INK, .55))
        c, d = at(.62, -.095), at(.70, -.02)
        p.line(f"M {c[0]},{c[1]} L {d[0]},{d[1]}", FINE * 1.2)
    st.part("ear_quill", "head", 56.2 if st.front else 55.6, draw)


@detail
def full_wig(st, w):
    """The curls of a great wig, from the temples to the shoulders."""
    h, hh = st.head, st.head.hh
    tone = vivid(st.spec.palette.hair, 1.15)
    spots = []
    for i in range(6):
        v = .30 + .145 * i
        for z in (-.02, -.24, -.44):
            for s in (-1, 1):
                l = s * (.47 + .015 * i) * (1 - max(0.0, -z - .2) * .9)
                if h.st.turn > .1 and s > 0:
                    continue
                x, y = h.at(h.turned(l, z), v + (.03 if z < -.1 else 0))
                spots.append((x, y, hh * (.120 + .012 * ((i + (z < -.1)) % 2))))
    # From the front the curls are behind the cheeks.
    st.part("full_wig", "head", 49.4 if st.turn < .1 and st.front else 55.6, lambda p: p.puffs(spots, tone, OUT * .5, FINE * 1.2, shine=.5))


@detail
def tile_vest(st, w):
    """A waistcoat of broken tiles, with white between them."""
    fig, k = st.fig, st.k
    tones = ((232, 84, 74), (246, 190, 70), (70, 170, 196), (250, 246, 236), (96, 178, 110), (244, 134, 60), (150, 100, 186))

    def tiles(p):
        y0, n = fig.y_sh + 6 * k, 6
        step = (fig.y_belt + 4 * k - y0) / n
        for i in range(n):
            for j in range(-7, 7):
                a = j * 26 + 13 * (i % 2)
                if not st.sees(a) or st.front and abs(a) < 26 - 2 * i:
                    continue
                q = i * 14 + j + 7
                x, y = st.at(a, y0 + (i + .5) * step, 1.8 * k)
                r, c = step * (.40 + .06 * (q % 3)), max(.38, st.view.facing(a))
                corners = 3 + q * 5 % 3
                pts = [(x + math.cos(t) * r * c, y + math.sin(t) * r) for t in (math.tau * (m + (q % 7) / 7) / corners for m in range(corners))]
                p.shape(poly(pts), tones[q * 3 % 7], FINE * .9, 0, 0)
    on(st, "torso", "tile_vest", lambda p: p.within(trunk_outline(st, fig.y_belt + 6 * k, 1.4 * k), lambda: tiles(p)), .06)


@detail
def lace_cuffs(st, w):
    """Lace that comes out of the sleeves, over the hands."""
    k, (_, _re, rw) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, tone=far(st, depth, WHITE)):
            r, n = rw + 4.4 * k, 5
            long = max(1e-6, math.dist(E, W))
            t0, t1 = 1 - 5.5 * k / long, 1 + 2.4 * k / long
            edge = [across(E, W, t1 + (.9 * k / long if i % 2 else -.7 * k / long), lerp(-r * 1.15, r * 1.15, i / (2 * n))) for i in range(2 * n + 1)]
            p.shape(path([across(E, W, t0, -r * .80), *edge, across(E, W, t0, r * .80)]) + " Z", tone, IN, 0, 0)
        on(st, f"{depth}_arm_l", f"{depth}_lace_cuff", draw, .05)


BLACK = (52, 48, 64)


@detail
def horn_rims(st, w):
    """Glasses with thick black frames."""
    from .hair import _bridge, _lenses
    if st.front:
        st.part("horn_rims", "head", 54.9, lambda p: _lenses(p, st, st.head, BLACK, 1.3))
        st.part("horn_rims_bridge", "head", 55.6, lambda p: _bridge(p, st, st.head, BLACK, 1.3))


@detail
def sleeve_guards(st, w):
    """The black sleeve protectors of a clerk, from the elbow to the wrist."""
    k, (_, re, rw) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, depth=depth):
            tone = far(st, depth, BLACK)
            r0, r1 = re + 3.4 * k, rw + 3.6 * k
            cuff(p, st, E, W, r0, r1, .14, .86, tone)
            for t in (.18, .82):
                r = lerp(r0, r1, t) * .80
                a, b = across(E, W, t, -r), across(E, W, t, r)
                p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE * 1.8, far(st, depth, (140, 138, 160)))
        on(st, f"{depth}_arm_l", f"{depth}_sleeve_guard", draw, .05)


@detail
def bolo_tie(st, w):
    """Two cords with silver tips, and a turquoise on the slide."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return

    def draw(p):
        c = max(.62, st.view.c)
        x, y = st.at(0, fig.y_chest - 2 * k, 3 * k)
        for s in (-1, 1):
            a, b = st.at(s * 24, fig.y_nb + 2 * k, 2.4 * k), (x + s * 2.6 * k * c, y + 19 * k + s * 1.4 * k)
            d = f"M {a[0]},{a[1]} L {x},{y} L {b[0]},{b[1]}"
            p.line(d, 1.9 * k + .8, INK)
            p.shape(box(b[0] - 1.2 * k, b[1] - 1 * k, b[0] + 1.2 * k, b[1] + 4 * k, .6 * k), (206, 214, 226), FINE, 0, 0)
        p.shape(oval(x, y, 4.2 * k * c, 5.2 * k), (206, 214, 226), IN, 0, 0)
        p.shape(oval(x, y, 2.6 * k * c, 3.4 * k), (62, 190, 186), FINE, 0, 0)
    on(st, "torso", "bolo_tie", draw, .24)


@detail
def cargo_vest(st, w):
    """The pockets of a vest for a film crew: two on the breast, two at the
    belt, and a roll of tape on a strap."""
    fig, k = st.fig, st.k
    tone = mix(w.outer, (255, 250, 234), .16)

    def pocket(p, a, y, wide, tall):
        if st.sees(a):
            x, see = st.at(a, y, 3 * k)[0], max(.5, st.view.facing(a))
            r = wide * k * see
            p.shape(box(x - r, y, x + r, y + tall * k, 1.2 * k), tone, IN * .9, 0, 0)
            p.shape(path([(x - r, y), (x + r, y), (x + r, y + tall * .30 * k), (x, y + tall * .46 * k), (x - r, y + tall * .30 * k)]) + " Z", mix(tone, INK, .14), IN * .8, 0, 0)
            p.fill(oval(x, y + tall * .30 * k, .9 * k), GOLD)

    def draw(p):
        for a in (-46, 46) if st.front else (-150, 150):
            pocket(p, a, fig.y_chest + 1 * k, 5.4, 9)
            pocket(p, a, fig.y_waist - 3 * k, 6.4, 11)
        if st.front and st.sees(-46):
            x, y = st.at(-50, fig.y_waist + 11 * k, 5 * k)
            p.shape(oval(x, y, 4.0 * k, 4.6 * k), (228, 92, 70), IN, 0, 0)
            p.shape(oval(x, y, 1.7 * k, 2.0 * k), mix(w.outer, INK, .5), FINE, 0, 0)
    on(st, "torso", "cargo_vest", draw, .20)


@detail
def viewfinder(st, w):
    """A director's viewfinder on a cord round the neck."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return

    def draw(p):
        c = max(.62, st.view.c)
        x, y = st.at(0, fig.y_under - 2 * k, 4 * k)
        for a in (-30, 30):
            q = st.at(a, fig.y_nb + 1 * k, 2 * k)
            p.line(f"M {q[0]},{q[1]} L {x},{y - 4 * k}", 1.3 * k + .6)
        p.shape(box(x - 4.4 * k * c, y - 5 * k, x + 4.4 * k * c, y + 8 * k, 1.4 * k), BLACK, OUT * .75, 0, LIT)
        p.shape(oval(x, y + 3.4 * k, 3.0 * k * c, 3.0 * k), (150, 206, 236), IN * .8, 0, 0)
        p.line(f"M {x - 4.2 * k * c},{y - 2 * k} h {8.4 * k * c}", FINE * 1.2, GOLD)
    on(st, "torso", "viewfinder", draw, .28)


@detail
def crew_pass(st, w):
    """A radio on the belt at the back, and a call sheet in the pocket."""
    k, y = st.k, st.fig.y_belt + 1 * st.k
    if st.sees(-74):
        x = st.at(-74, y, 5 * k)[0]
        at_waist(st, "crew_radio", lambda p: (p.line(f"M {x + 2 * k},{y} v {-9 * k}", IN * 1.6), p.shape(box(x - 3.6 * k, y - 1 * k, x + 3.6 * k, y + 11 * k, 1.2 * k), BLACK, IN, 0, LIT), p.shape(oval(x - 1 * k, y + 2.4 * k, 1.1 * k), (240, 92, 70), 0, 0, 0)), 25.0)
    if st.front and st.sees(-40):
        x1, y1 = st.at(-44, st.fig.y_chest + 5 * k, 3.6 * k)
        c = max(.6, st.view.facing(-44))
        on(st, "torso", "call_sheet", lambda p: (p.shape(poly([(x1 - 4 * k * c, y1 + 1 * k), (x1 - 4.6 * k * c, y1 - 8 * k), (x1 + 3.0 * k * c, y1 - 9 * k), (x1 + 3.8 * k * c, y1 + 1 * k)]), LINEN, IN * .8, 0, 0), p.line(f"M {x1 - 2.6 * k * c},{y1 - 5.6 * k} h {4 * k * c} M {x1 - 2.4 * k * c},{y1 - 3 * k} h {4 * k * c}", FINE), p.line(f"M {x1 - 5.4 * k * c},{y1 + 1 * k} h {10.4 * k * c}", IN)), .26)


__all__: list = []
