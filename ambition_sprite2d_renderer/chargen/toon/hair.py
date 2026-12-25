"""Haircuts, beards, glasses and hats.

A haircut is a cap (what is on the skull, with its hairline) and, for some,
a mass behind the head. A cap has a front, a side and a back outline of the
same points; the views between are between them. Points are in head heights,
as the head's are (``head``).
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import oval, path
from .head import Head
from .library import add, get, part
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, mix, vivid

# The outer edge from the front of the face over the crown to the other side,
# and then the hairline back to the start.
#            face side      temple        crown                                          other side      | hairline
SHORT = {
    "front": ((.43, .46), (.475, .26), (.36, .05), (.02, -.055), (-.34, .04), (-.475, .26), (-.43, .46), (-.36, .30), (-.20, .20), (.10, .165), (.33, .27)),
    "side": ((.33, .20), (.36, .10), (.20, -.03), (-.04, -.055), (-.34, .03), (-.53, .30), (-.40, .66), (-.24, .68), (-.13, .50), (.02, .54), (.10, .28)),
    "back": ((.43, .52), (.475, .26), (.36, .05), (.02, -.055), (-.34, .04), (-.475, .26), (-.43, .52), (-.33, .74), (-.10, .79), (.10, .79), (.33, .74)),
}
#: Pulled back from the face.
SWEPT = {
    "front": ((.43, .40), (.455, .24), (.34, .03), (.0, -.05), (-.34, .03), (-.455, .24), (-.43, .40), (-.37, .24), (-.19, .125), (.19, .125), (.37, .24)),
    "side": ((.30, .13), (.27, .05), (.12, -.03), (-.08, -.05), (-.34, .03), (-.52, .28), (-.42, .60), (-.28, .66), (-.16, .50), (-.02, .44), (.13, .22)),
    "back": SHORT["back"],
}
#: To the jaw, with a straight fringe.
BOB = {
    "front": ((.50, .86), (.58, .42), (.42, .03), (.0, -.085), (-.42, .03), (-.58, .42), (-.50, .86), (-.36, .84), (-.345, .33), (.05, .285), (.345, .33)),
    "side": ((.385, .30), (.40, .10), (.20, -.055), (-.06, -.085), (-.42, .03), (-.64, .42), (-.55, .88), (-.20, .92), (.05, .86), (.10, .55), (.16, .34)),
    "back": ((.50, .86), (.58, .42), (.42, .03), (.0, -.085), (-.42, .03), (-.58, .42), (-.50, .86), (-.30, .93), (-.08, .90), (.08, .90), (.30, .93)),
}
#: Round the back only.
FRINGE = {
    "front": ((.47, .58), (.50, .46), (.46, .32), (.42, .30), (.42, .32), (.42, .46), (.43, .58), (.44, .60), (.45, .60), (.46, .60), (.465, .60)),
    "front_3q": ((-.20, .56), (-.20, .42), (-.28, .33), (-.36, .27), (-.44, .28), (-.50, .40), (-.44, .64), (-.37, .68), (-.32, .60), (-.30, .52), (-.24, .56)),
    "side": ((.04, .54), (.04, .40), (-.08, .30), (-.24, .24), (-.40, .20), (-.52, .34), (-.42, .68), (-.26, .72), (-.15, .62), (-.12, .50), (-.03, .56)),
    "back": ((.46, .62), (.485, .34), (.38, .33), (.0, .43), (-.38, .33), (-.485, .34), (-.46, .62), (-.37, .80), (-.12, .87), (.12, .87), (.37, .80)),
}
for _name, _facts in {
    "bald": {}, "short": dict(cut=SHORT), "side_part": dict(cut=SHORT, wave=True), "buzz": dict(cut=SHORT, close=.955), "curly": dict(cut=SHORT, curls=True),
    "bun": dict(cut=SWEPT, tail="bun"), "ponytail": dict(cut=SWEPT, tail="ponytail"), "bob": dict(cut=BOB, fringe=True, behind=True),
    "balding": dict(cut=FRINGE, tufts=True),
}.items():
    add("hair", _name, **_facts)
for _name, _facts in {"none": {}, "stubble": {}, "mustache": dict(lip=True), "goatee": dict(lip=True, chin=True), "full_beard": dict(lip=True, jaw=True)}.items():
    add("beard", _name, **_facts)
add("hat", "none")


def _outline(st: Stage, h: Head, cut) -> list:
    """The points of a cut in this view, with the record's ``volume`` (how far
    the hair stands off the skull). A cut whose front and side do not match
    has its own three-quarter outline."""
    if st.front and .1 < st.turn < .9 and "front_3q" in cut:
        points = [(x * h.wide, y) for x, y in cut["front_3q"]]
    else:
        a, b, t = (cut["front"], cut["side"], h.t) if st.front else (cut["back"], cut["side"], h.t)
        points = [(lerp(p[0], q[0], t) * h.wide, lerp(p[1], q[1], t)) for p, q in zip(a, b)]
    full = 1 + .13 * (st.spec.hair.volume - .5)
    return [(x * full, .45 + (y - .45) * full) if 0 < i < 6 else (x, y) for i, (x, y) in enumerate(points)]


def _cap_path(h: Head, points) -> str:
    outer, line = [h.at(*q) for q in points[:7]], [h.at(*q) for q in points[6:]] + [h.at(*points[0])]
    return path(outer) + " L " + path(line)[2:] + " Z"


def seat(st: Stage, h: Head, hat: str):
    """The two ends of the lower edge of a hat, in head heights, or None. They
    are on the outline of this head, so a hat fits each head in each view."""
    band = get("hat", hat).band
    if band is None:
        return None
    back, front = band
    if st.turn < .1:
        # From the front the tilt goes to one side, and from the back to the other.
        mid, tilt = (back + front) / 2, (back - front) * .25 * (-1 if st.back else 1)
        back, front = mid + tilt, mid - tilt
    return (h.edge(back)[0] - .022, back), (h.edge(front)[1] + .022, front)


def _strands(p, h: Head, points, tone, n=4):
    """Lines from the crown to the edge: which way the hair is combed."""
    d = mix(tone, INK, .40)
    x0, y0 = h.at(points[3][0] * .4 + .02, .03)
    for i in range(n):
        q = points[1 + i] if i < 2 else points[3 + i]
        a, b = h.at(lerp(points[3][0], q[0], .45), lerp(.03, q[1], .30)), h.at(q[0] * .84, lerp(.05, q[1], .92))
        p.line(f"M {a[0]},{a[1]} Q {lerp(a[0], b[0], .8)},{lerp(a[1], b[1], .35)} {b[0]},{b[1]}", FINE, d)
    del x0, y0


def draw(st: Stage) -> None:
    h, spec = st.head, st.spec
    style, beard = get("hair", spec.hair.style, spec.name), get("beard", spec.hair.facial, spec.name)
    hat = get("hat", spec.outfit.hat, spec.name)
    tone = vivid(spec.palette.hair, 1.15)
    if style.cut and not hat.hides_hair:
        _haircut(st, h, style, tone)
    if style.tail:
        _TAILS[style.tail](st, h, tone, hat)
    if st.front and beard.facts:
        _beard(st, h, beard, tone)
    if hat.draw:
        st.part("hat", "head", 57.0, lambda p: hat.draw(p, st, h, vivid(spec.outfit.hat_color), vivid(spec.outfit.accent_color)))


def _haircut(st, h, style, tone):
    points = _outline(st, h, style.cut)
    if style.close:
        points = [(x * style.close, .45 + (y - .45) * style.close) for x, y in points[:7]] + points[7:]
    if style.fringe:
        # The record's ``length``: from the ear to under the jaw.
        drop = .22 * (st.spec.hair.length - .5)
        points = [(x, y + drop * max(0.0, (y - .5) / .4)) for x, y in points]
    band = seat(st, h, st.spec.outfit.hat)

    def under(x, y):
        """Whether a place is below the band of the hat, or there is no hat."""
        if band is None:
            return True
        (x0, y0), (x1, y1) = band
        return y > y0 + (y1 - y0) * (x - x0) / (x1 - x0)

    if band is not None:
        # The band holds the hair in: what would be over it goes under the hat.
        (x0, y0), (x1, y1) = band
        points = [(x, y) if under(x, y) else (max(x0 + .035, min(x1 - .035, x)), lerp(y0, y1, max(0.0, min(1.0, (x - x0) / (x1 - x0)))) - .05) for x, y in points[:7]] + points[7:]

    def cap(p):
        if style.tufts and st.turn < .1 and st.front:
            for s in (-1, 1):
                p.shape(path([h.at(s * x * h.wide, y) for x, y in ((.40, .30), (.47, .30), (.52, .44), (.49, .60), (.42, .62), (.415, .46))], True), tone, OUT * .85, 0, 0)
            return
        if style.curls:
            rng = [(.0, 0), (.02, -.02), (-.02, .01), (.01, .02), (-.01, -.015)]
            ring = points[:7]
            dense = [((a[0] * (1 - t) + b[0] * t), (a[1] * (1 - t) + b[1] * t)) for a, b in zip(ring, ring[1:]) for t in (0, .5)] + [ring[-1]]
            spots = [(*h.at(x * .95 + rng[i % 5][0], y * .97 + rng[i % 5][1]), h.hh * (.105 + .012 * (i % 3))) for i, (x, y) in enumerate(dense)]
            inner = [(*h.at(lerp(points[3][0], x, .55), lerp(.10, y, .55)), h.hh * .12) for x, y in ring[1:6]]
            # A tuft keeps its size, so it must be its own radius under the band.
            inner = [t for t in inner if band is None or t[1] - t[2] > h.at(0, band[0][1] - .10)[1]]
            spots = [t for t in spots if band is None or t[1] - t[2] > h.at(0, min(band[0][1], band[1][1]) - .06)[1]]
            if st.back:
                # The back of the head is all curls.
                n, first = 5, .22 if band is None else .10 + max(band[0][1], band[1][1])
                inner += [(*h.at(lerp(-.40, .40 - .30 * h.t, i / (n - 1)) * h.wide, first + .13 * j + .06 * (i % 2)), h.hh * .125) for j in range(4) for i in range(n)]
            p.puffs(spots + inner, tone, OUT * .5, FINE, shine=.22)
            return
        def combed():
            _strands(p, h, points, tone)
            if style.fringe and st.front:
                # The fringe is cut straight, in locks.
                d = mix(tone, INK, .40)
                for i in range(1, 6):
                    a, b = points[8], points[10]
                    x, y = lerp(a[0], b[0], i / 6), lerp(a[1], b[1], i / 6)
                    q, w = h.at(x, y - .01), h.at(x * .92, y - (.17 if i % 2 else .10))
                    p.line(f"M {q[0]},{q[1]} L {w[0]},{w[1]}", FINE, d)
        p.shape(_cap_path(h, points), tone, OUT, (-h.hh * .10, 0), LIT, combed)
        if style.wave and st.front and st.turn < .9:
            # A wave over the brow, from the part.
            a, b, c = h.on(24, .155, .03), h.on(-14, .07, .06), h.on(-58, .27, .05)
            p.shape(path([a, (lerp(a[0], b[0], .5), b[1] - h.hh * .05), b, c, h.on(-38, .285, .02), h.on(-4, .235, .02)], True), tone, IN, 0, LIT)
    st.part("hair", "head", 52.0, cap)
    if style.behind and st.front:
        # The far side of a bob is behind the face.
        back = [(x * 1.02, y) for x, y in _outline(st, h, {"front": BOB["back"], "side": BOB["side"], "back": BOB["back"]})]
        st.part("hair_back", "head", 28.0, lambda p: p.shape(_cap_path(h, back), mix(tone, INK, .35), OUT, 0, 0))


def _bun(st, h, tone, hat):
    worn = hat.draw is not None
    x, y = lerp(0, -.56, h.t), lerp(-.10, .20, h.t)
    if st.back:
        y = .42 if worn else .24
    if worn and st.front and st.turn < .1:
        return
    r = h.hh * (.14 if worn else .17) * (1 + .3 * (st.spec.hair.volume - .5))
    a, b = h.at(x * h.wide, y + (.10 if worn else 0))
    st.part("hair_bun", "head", 60.0 if st.back else 49.0, lambda p: (
        p.shape(oval(a, b, r, r * .94), tone, OUT, (-r * .35, 0), LIT),
        p.line(f"M {a - r * .5},{b - r * .2} q {r * .5},{-r * .6} {r},{r * .1} M {a - r * .4},{b + r * .4} q {r * .5},{r * .2} {r * .8},{-r * .2}", FINE, mix(tone, INK, .4))))


def _ponytail(st, h, tone, hat):
    """Tied high at the back; ``length`` is how far it hangs."""
    if st.front and st.turn < .1:
        return
    hh = h.hh
    x, y = h.at(lerp(0, -.46, h.t) * h.wide, .30 if hat.draw is None else .40)
    long, fat = hh * (.55 + .75 * st.spec.hair.length), hh * (.13 + .06 * st.spec.hair.volume)
    out = -hh * .30 * h.t

    def draw_(p):
        p.shape(path([(x, y - fat * .5), (x + out * .8 - fat * .5, y - fat * .1), (x + out - fat * .9, y + long * .45), (x + out * .8, y + long), (x + out * .75 + fat * .9, y + long * .5), (x + fat * .5, y + fat * .8)], True),
                tone, OUT, (-fat * .55, 0), LIT, lambda: p.line(f"M {x + out * .5},{y + fat * .2} Q {x + out},{y + long * .4} {x + out * .82},{y + long * .82}", FINE, mix(tone, INK, .4)))
        p.shape(oval(x + out * .10, y + fat * .15, fat * .42, fat * .62), vivid(st.spec.outfit.accent_color), IN, 0, 0)
    st.part("hair_tail", "head", 60.0 if st.back else 28.0, draw_)


_TAILS = {"bun": _bun, "ponytail": _ponytail}


def _beard(st, h, kind, tone):
    hh, hair = h.hh, st.spec.hair
    full, side = hair.beard_width, st.turn > .9
    tip = min(86 - st.view.yaw, 40)

    def draw_(p):
        if kind.jaw:
            pts = [h.on(-88, .50), h.on(-62, .66), h.on(-26, .725), h.on(0, .735), h.on(min(26, tip), .725)]
            if st.turn < .9:
                pts += [h.on(62, .66), h.on(88, .50)]
            low = [h.outline(.045 * full)[i] for i in ((5, 6, 7, 8, 9) if st.turn < .9 else (5, 6, 7, 8))]
            if side:
                # In front of the chin from the side, and up to the ear.
                pts = [h.at(-.10, .50), h.at(-.02, .60), h.at(.12, .70), h.at(.30, .715), h.at(.385 * h.wide, .73)]
                low = [h.at(.44 * h.wide, .86), h.at(.36 * h.wide, 1.03), h.at(.12, 1.04), h.at(-.12, .86)]
            # ``beard_length`` pulls the middle of it down.
            low = [(x, y + hh * (.03 + .55 * hair.beard_length * (1 if 0 < i < len(low) - 1 else .25))) for i, (x, y) in enumerate(low)]
            p.shape(path(pts) + " L " + path(low)[2:] + " Z", tone, OUT * .9, (-hh * .08, 0), LIT)
        if kind.chin:
            # On the chin, which is in front of the face from the side.
            x, half = lerp(0, .335, h.t) * h.wide, lerp(.10, .075, h.t)
            p.shape(path([h.at(x + dx * half, y) for dx, y in ((-1, .885), (0, .868), (1, .885), (.62, 1.0), (.1, 1.085), (-.62, 1.0))], True), tone, IN, (-1.6, 0), LIT)
        if not kind.lip:
            return
        if side:
            # One half, from under the nose to the corner of the mouth.
            p.shape(path([h.at(.375 * h.wide, .690), h.at(.405 * h.wide, .735), h.at(.30 * h.wide, .765), h.at(.17 * h.wide, .785), h.at(.24 * h.wide, .715)], True), tone, IN, 0, LIT)
            return
        # A moustache of two halves that sweep out and down.
        m = h.on(0, .715, .02)
        for s in (-1, 1):
            end = h.on(s * 36 if s < 0 else min(36, tip), .765, .015)
            if abs(end[0] - m[0]) < hh * .05:
                continue
            p.shape(path([(m[0], m[1] - hh * .022), (lerp(m[0], end[0], .5), m[1] - hh * .030), end, (lerp(m[0], end[0], .5), m[1] + hh * .062), (m[0], m[1] + hh * .036)], True), tone, IN, 0, LIT)
    st.part("facial_hair", "head", 54.6, draw_)


def _glasses(st, w):
    if st.front:
        st.part("glasses", "head", 55.6, lambda p: _lenses(p, st, st.head))


for _name in ("glasses", "round_glasses"):
    add("accessory", _name, _glasses)


def _lenses(p, st, h):
    from .head import _sockets
    ends = []
    for s, x, y, w, t in _sockets(h):
        r = h.hh * .138
        rx = r * lerp(.62, 1.0, h.seen(s * 25))
        p.line(oval(x, y, rx, r), OUT)
        p.line(oval(x, y, rx, r), FINE, (240, 190, 84))
        p.line(f"M {x - rx * .62},{y + r * .1} L {x - rx * .1},{y - r * .62}", FINE, (255, 255, 255), .75)
        ends.append((x - rx, x + rx, y))
    ends.sort()
    if len(ends) == 2:
        p.line(f"M {ends[0][1]},{ends[0][2]} q {(ends[1][0] - ends[0][1]) / 2},{-h.hh * .04} {ends[1][0] - ends[0][1]},0", IN)
    ear = h.on(-88, .455)
    p.line(f"M {ends[0][0]},{ends[0][2]} L {ear[0] + (0 if st.turn > .1 else 2)},{ear[1]}", IN)


# Hats. A hat is drawn from its seat: ``u`` goes from -1 at the back end of the
# band to 1 at its front end, and ``v`` up from the band in head heights.

def _on_seat(h: Head, band):
    (x0, y0), (x1, y1) = band
    return lambda u, v: h.at(lerp(x0, x1, (u + 1) / 2), lerp(y0, y1, (u + 1) / 2) + v)


def _bow(a, b, sag) -> str:
    """A line round the head from ``a`` to ``b``."""
    return f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{(a[1] + b[1]) / 2 + sag} {b[0]},{b[1]}"


@part("hat", "peaked_cap", band=(.235, .205))
def _peaked_cap(p, st, h, tone, accent):
    """An officer's cap: a crown that is too large, a band and a peak."""
    hh, dark, q = h.hh, mix(tone, INK, .50), _on_seat(h, seat(st, h, "peaked_cap"))
    sag = hh * (.05 if st.front else .02)
    crown = [q(u, v) for u, v in ((-1.0, -.11), (-1.34, -.19), (-1.12, -.35), (-.40, -.43), (.44, -.455), (1.16, -.37), (1.40, -.20), (1.0, -.11))]
    p.shape(path(crown) + " Z", tone, OUT, (-hh * .11, 0), LIT, lambda: p.line(path([q(u, v) for u, v in ((-1.18, -.19), (0, -.25), (1.22, -.195))]), FINE, dark))
    a, b, c, d = q(-1, -.12), q(1, -.12), q(1, 0), q(-1, 0)
    p.shape(_bow(a, b, sag * .8) + f" L {c[0]},{c[1]} Q {(c[0] + d[0]) / 2},{(c[1] + d[1]) / 2 + sag} {d[0]},{d[1]} Z", dark, IN, 0, 0)
    e, f = q(-1, -.028), q(1, -.028)
    if st.front:
        if st.turn < .1:
            peak = [q(u, v) for u, v in ((-.90, .0), (0, .035), (.90, .0), (.78, .095), (0, .135), (-.78, .095))]
        else:
            u0, reach = lerp(-.50, .20, h.t), lerp(1.30, 1.72, h.t)
            peak = [q(u, v) for u, v in ((u0, .02), (lerp(u0, 1, .6), .012), (1.02, -.025), (reach, .055), (reach - .16, .10), (lerp(u0, 1, .55), .095))]
        p.shape(path(peak, True), (46, 30, 44), OUT * .9, 0, (-1.0, 1.2))
        if st.turn < .9:
            x, y = lerp(q(0, 0)[0], q(1, 0)[0], h.t * 1.28), q(0, -.205)[1]
            p.shape(oval(x, y, hh * .062 * max(.6, st.view.c), hh * .068), accent, IN * .9, 0, 0)
    p.line(_bow((e[0] + 1, e[1]), (f[0] - 1, f[1]), sag), IN, accent)


@part("hat", "beret", band=(.275, .165))
def _beret(p, st, h, tone, accent):
    """Pulled over to one side, and larger than it needs to be."""
    hh, q, k = h.hh, _on_seat(h, seat(st, h, "beret")), -1 if st.back and st.turn < .1 else 1
    soft = [(-1.0, .0), (-1.52, -.10), (-1.44, -.31), (-.60, -.445), (.36, -.43), (1.02, -.28), (1.10, -.09), (1.0, .0)]
    points = [q(u * k, v) for u, v in soft]
    p.shape(path(points) + " Z", tone, OUT, (-hh * .13, 0), LIT, lambda: p.line(path([q(u * k, v) for u, v in ((-1.26, -.14), (-1.0, -.24), (-.42, -.30))]), FINE, mix(tone, INK, .4)))
    line = _bow(q(-1, 0), q(1, 0), hh * (.05 if st.front else .02))
    p.line(line, hh * .062 + 2.2)
    p.line(line, hh * .062, mix(tone, INK, .42))
    x, y = q(-.12 * k, -.44)
    p.line(f"M {x},{y} q {-hh * .02},{-hh * .06} {hh * .03},{-hh * .09}", IN * 1.6)


@part("hat", "headscarf", hides_hair=True)
def _headscarf(p, st, h, tone, accent):
    """Tied behind, with the ends of the knot in the air."""
    hh = h.hh
    points = _outline(st, h, {"front": ((.445, .37), (.49, .22), (.36, .0), (.0, -.09), (-.36, .0), (-.49, .22), (-.445, .37), (-.38, .29), (-.18, .225), (.18, .225), (.38, .29)),
                              "side": ((.375, .22), (.37, .08), (.18, -.06), (-.06, -.09), (-.37, .0), (-.55, .28), (-.46, .56), (-.36, .56), (-.18, .40), (.03, .315), (.22, .26)),
                              "back": ((.445, .44), (.49, .22), (.36, .0), (.0, -.09), (-.36, .0), (-.49, .22), (-.445, .44), (-.30, .60), (-.09, .66), (.09, .66), (.30, .60))})
    if st.turn > .1 or st.back:
        x, y = h.at(lerp(0, -.52, h.t) * h.wide, .52)
        for dx, dy in ((-.20, .10), (-.13, .26)):
            p.shape(path([(x, y - hh * .03), (x + hh * dx * .6, y + hh * (dy * .3 - .05)), (x + hh * dx * 1.25, y + hh * dy), (x + hh * dx * .5, y + hh * (dy + .03)), (x + hh * .02, y + hh * .05)], True), tone, IN * 1.1, 0, 0)

    def dots():
        for i, (u, v) in enumerate(((-.36, .16), (-.18, .02), (.02, .13), (.17, -.01), (.30, .16), (-.08, .27), (-.30, .36), (.12, .36))):
            x, y = h.at(u * h.wide - .04 * h.t, v)
            p.fill(oval(x, y, hh * .032), mix(tone, (255, 250, 234), .72))
    p.shape(_cap_path(h, points), tone, OUT, (-hh * .12, 0), LIT, dots)
    line = [h.at(*q) for q in points[6:]] + [h.at(*points[0])]
    p.line(path(line), hh * .03 + 2.0)
    p.line(path(line), hh * .03, mix(tone, INK, .22))
    if st.turn > .1 or st.back:
        x, y = h.at(lerp(0, -.52, h.t) * h.wide, .52)
        p.shape(oval(x, y, hh * .06), tone, IN, 0, 0)


__all__ = ["draw", "seat"]
