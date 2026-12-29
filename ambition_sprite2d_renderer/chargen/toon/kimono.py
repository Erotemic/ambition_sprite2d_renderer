"""A kimono, and what is worn with it: the obi, the geta, the wig with its
ornaments, and the paint of the face.

They are parts of the library as each garment is. Nagisa the Gatekeeper wears
all of them, and each fits another person too.
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import box, oval, path, poly
from ..drape import PANEL_BONES
from .figure import LENGTHS, _cloth, _hem, limb, trunk_outline
from .library import add, part
from .solid import both, outline, thin
from .stage import FAR, FINE, IN, INK, LIT, OUT, RIM, lerp, mix, rgb, shade_of, vivid

WHITE = (252, 248, 240)


def trim_of(st):
    o = st.spec.outfit
    return vivid(o.trim_color or o.accent_color, 1.1)


def blossom(p, x, y, r, tone, squash=1.0) -> None:
    for i in range(5):
        a = math.tau * i / 5 - math.pi / 2
        p.fill(oval(x + math.cos(a) * r * .62 * squash, y + math.sin(a) * r * .62, r * .50 * squash, r * .50), tone)
    p.fill(oval(x, y, r * .30 * squash, r * .30), (240, 190, 84))


def _spots(st, p, places, tone) -> None:
    for x, y, r, squash in places:
        blossom(p, x, y, r * st.k, tone, squash)


@part("outer", "kimono", sleeves=True, closed=True, full=True, hides_belt=True)
def _kimono(st, p, w, bottom):
    """The body of the robe, with the collar that crosses on the breast."""
    k, tone = st.k, w.outer
    p.shape(trunk_outline(st, bottom, 2.0 * k), tone, OUT, shade_of(26 * k), LIT)


def collar(st, w) -> None:
    """The collar that crosses on the breast. It is over the shoulders."""
    fig, k, trim = st.fig, st.k, trim_of(st)
    ease = 2.0 * k

    def draw(p):
        y0, y1 = fig.y_nb - 2.6 * k, lerp(fig.y_chest, fig.y_under, .95) + 1.0 * k
        if not st.front:
            # It stands off the nape.
            a, b = st.span(y0, 2.4 * k)
            line = path([(a, y0 + 1 * k), ((a + b) / 2, y0 + 5.0 * k), (b, y0 + 1 * k)])
            p.line(line, 5.6 * k + RIM)
            p.line(line, 5.6 * k, trim)
            return

        def side(top, foot):
            return [st.at(lerp(top, foot, t ** .8), lerp(y0, y1, t), ease + .4 * k) for t in (0, .2, .4, .6, .8, 1)]
        right, left = side(-72, 14), side(72, -16)
        # Cut by the robe, so the far band goes round the breast.
        body = trunk_outline(st, y1, ease)
        key = p._key()
        p.out.append(f'<clipPath id="{key}"><path d="{body}"/></clipPath><g clip-path="url(#{key})">')
        p.fill(path([*right[:4], *reversed(left[:4])], True), WHITE)
        for line, way in ((right, 1), (left, -1)):
            band = lambda a, b: path([*[(x + a * k * way, y) for x, y in line], *[(x + b * k * way, y) for x, y in reversed(line)]], True)
            p.shape(band(-4.6, 4.8), WHITE, IN, 0, 0)
            p.shape(band(-4.6, 2.2), trim, FINE, 0, 0)
        p.out.append("</g>")
        p.line(body, OUT)
    st.part("kimono_collar", "torso", 31.5, draw)


def skirt(st, w) -> None:
    """The long half of the robe: narrow, wrapped left over right, with its
    motif at the hem and the red of the under-robe at its edge."""
    fig, k, tone, trim = st.fig, st.k, w.outer, trim_of(st)
    leg = fig.sole_y - fig.y_hip
    start, end = fig.y_belt - 3 * k, fig.y_hip + leg * LENGTHS["ankle"] + 1.5 * k
    wide = (-90.0 - st.view.yaw, 90.0 - st.view.yaw)
    pivot = ("pelvis", (st.at(0, fig.y_belt)[0] * .3, fig.y_belt))
    left, right = _hem(st, start, end, *wide, 1.8 * k, 1.6 * k)
    motif = st.spec.outfit.motif != "none"

    def at(alpha, t):
        a, b = _hem(st, start, end, alpha, alpha + .5, 1.8 * k, 1.6 * k)
        i = min(3, int(t * 4))
        return lerp(a[i][0], a[i + 1][0], t * 4 - i), lerp(start, end, t)

    def marks(p):
        dark = mix(tone, INK, .32)
        if st.front:
            # The edge of the wrap goes down the right of the front.
            edge = [at(a, t) for a, t in ((-6, 0), (-10, .25), (-14, .5), (-18, .75), (-24, 1))]
            p.line(path(edge), 4.6 * k + RIM)
            p.line(path(edge), 4.6 * k, trim)
            red = [at(a, t) for a, t in ((-17, .72), (-22, .86), (-28, 1.0))]
            p.line(path(red), 3.0 * k, w.bottom)
        else:
            p.line(path([at(180, t) for t in (0, .5, 1)]), FINE, dark)
        a, b = left[-1], right[-1]
        p.line(f"M {a[0]},{a[1] - 1.6 * k} L {b[0]},{b[1] - 1.6 * k}", 4.4 * k, trim)
        if motif:
            spots = []
            for i, (a, t, r) in enumerate(((-62, .86, 4.6), (-44, .72, 3.6), (18, .88, 4.8), (40, .76, 4.0), (6, .66, 3.0), (66, .87, 4.4), (-70, .60, 2.8), (112, .82, 4.6), (140, .70, 3.6), (165, .87, 4.8), (196, .76, 4.0), (222, .88, 4.6), (246, .68, 3.4))):
                if st.sees(a):
                    x, y = at(a, t)
                    spots.append((x, y, r, max(.5, st.view.facing(a))))
            _spots(st, p, spots, trim)
        for u in (.32, .72) if st.turn > .1 else (.25, .78):
            x0, x1 = lerp(left[1][0], right[1][0], u), lerp(left[3][0], right[3][0], u)
            p.line(f"M {x0},{lerp(start, end, .24)} L {x1},{lerp(start, end, .58)}", FINE, dark)
    st.part("coat_front", PANEL_BONES[0], 24.0, lambda p: p.shape(_cloth(left, right, 1.0 * k, 2), tone, OUT, shade_of(30 * k), LIT, lambda: marks(p)), attachment=pivot)


def sleeves(st, w, z) -> None:
    """The wide sleeve that hangs from the forearm."""
    fig, k, tone, trim = st.fig, st.k, w.outer, trim_of(st)
    from ..draw import SIDES
    for depth, side, _ in SIDES:
        E, W = (st.joint(f"{side}_{n}") for n in ("elbow", "wrist"))
        cloth = tone if depth == "near" or st.turn < .5 else mix(tone, (84, 40, 104), FAR)
        dx, dy = W[0] - E[0], W[1] - E[1]
        n = max(1e-6, math.hypot(dx, dy))
        ux, uy = dx / n, dy / n
        # It hangs on the side of the arm that is to the back (or out).
        way = -1 if st.turn > .5 else (1 if side == "left" else -1) * (1 if st.front else -1)
        nx, ny = (-uy, ux) if (-uy) * way > 0 else (uy, -ux)
        q = lambda t, o: (E[0] + dx * t + nx * o * k, E[1] + dy * t + ny * o * k)
        long = 21.0

        def hang(p, q=q, cloth=cloth, side=side):
            d = f"M {q(.10, -2)[0]},{q(.10, -2)[1]} " + path([q(.10, -2), q(.16, long * .5), q(.30, long + 1)])[1:].split(" ", 2)[2] + " " + path([q(.30, long + 1), q(.42, long + 4), q(.70, long + 4.5), q(1.12, long + 3), q(1.20, long)])[1:].split(" ", 2)[2] + f" L {q(.98, -2)[0]},{q(.98, -2)[1]} Z"

            def marks():
                p.line(path([q(.97, -2), q(1.08, long * .5), q(1.18, long + 4)]), 4.4 * k, trim)
                if st.spec.outfit.motif != "none":
                    _spots(st, p, [(*q(.48, long * .85), 3.8, 1.0), (*q(.78, long * .48), 3.0, 1.0)], trim)
            p.shape(d, cloth, OUT, shade_of(16 * k), LIT, marks)
        # Under the forearm, so that the arm is on the cloth.
        st.part(f"{depth}_sleeve", f"{depth}_arm_l", z[f"{depth}_arm_l"] - .3, hang)


def _obi(st, p, w):
    fig, k = st.fig, st.k
    gold = vivid(st.spec.outfit.obi_color or st.spec.outfit.accent_color, 1.1)
    y0, y1 = lerp(fig.y_chest, fig.y_under, .95), fig.y_belt + 3.5 * k
    ys = [lerp(y0, y1, t) for t in (0, .5, 1)]
    spans = [st.span(y, 3.4 * k) for y in ys]
    d = path([(a, y) for y, (a, _b) in zip(ys, spans)][::-1]) + " L " + path([(b, y) for y, (_a, b) in zip(ys, spans)])[2:] + " Z"

    def marks():
        a, b = spans[1]
        for t, tone, wide in ((.12, vivid(w.o.accent_color), 2.6), (.52, vivid(w.o.accent_color), 3.0)):
            y = lerp(y0, y1, t)
            p.line(f"M {a},{y} Q {(a + b) / 2},{y + 2.0 * k} {b},{y}", wide * k + RIM)
            p.line(f"M {a},{y} Q {(a + b) / 2},{y + 2.0 * k} {b},{y}", wide * k - .4, tone)
        if st.sees(0):
            x, y = st.at(0, lerp(y0, y1, .52), 3.4 * k)
            p.shape(oval(x, y + 1.6 * k, 2.6 * k * max(.6, st.view.c), 2.6 * k), WHITE, FINE, 0, 0)
        for t in (.30, .76):
            y = lerp(y0, y1, t)
            for i in range(-80, 81, 32):
                if st.sees(i) and st.front:
                    x = st.at(i, y, 3.4 * k)[0]
                    p.line(f"M {x - 1.8 * k},{y} l {1.8 * k},{-1.8 * k} l {1.8 * k},{1.8 * k}", FINE, mix(gold, INK, .32))
    p.shape(d, gold, OUT, shade_of(24 * k), LIT, marks)


def knot(st, w, z) -> None:
    """The drum knot at the back of the obi."""
    fig, k = st.fig, st.k
    if st.front and st.turn < .1:
        return
    gold = vivid(st.spec.outfit.obi_color or st.spec.outfit.accent_color, 1.1)
    y0, y1 = fig.y_chest + 1 * k, fig.y_belt + 6 * k
    x, _ = st.at(180, (y0 + y1) / 2, 4 * k)
    half = lerp(11.0, 5.4, st.turn) * k
    x -= st.view.s * 3.2 * k if not st.turn < .1 else 0

    def draw(p):
        p.shape(box(x - half * .72, y1 - 5 * k, x + half * .72, y1 + 8 * k, 2 * k), mix(gold, INK, .14), OUT * .9, (-2, 0), 0)
        p.shape(path([(x - half * .92, y0), (x, y0 - 1.6 * k), (x + half * .92, y0), (x + half * 1.05, (y0 + y1) / 2), (x + half, y1), (x, y1 + 1.4 * k), (x - half, y1), (x - half * 1.05, (y0 + y1) / 2)], True), gold, OUT, (-3 * k, 0), LIT)
        y = lerp(y0, y1, .55)
        for wide, tone in ((3.0 * k + 1.6, None), (3.0 * k - .4, vivid(w.o.accent_color))):
            p.line(f"M {x - half + wide * .3},{y} H {x + half - wide * .3}", wide, tone)
    st.part("obi_knot", "torso", z["torso"] + .8 if st.back else 9.0, draw)


add("accessory", "obi", trunk=_obi, knot=True)


def geta(st, w, depth: str, side: str, z: float) -> None:
    """A white sock with a split toe, a red thong, and a sole on two teeth."""
    if st.spec.outfit.shoe_style == "chunky":
        from .tad import platform_boot

        return platform_boot(st, w, depth, side, z)
    k = st.k
    A = st.joint(f"{side}_ankle")
    toe = st.fig.joints[f"{side}_toe"]
    long = (toe[2] - st.fig.joints[f"{side}_ankle"][2]) * st.view.s
    drop = st.fig.sole_y - st.fig.joints[f"{side}_ankle"][1]
    half, ground = st.fig.leg_r[3] + 2.6 * k, A[1] + drop
    x0, x1 = A[0] - half * 1.05, A[0] + half * lerp(1.05, .8, st.turn) + long * .62
    high = st.spec.outfit.geta_height * .86
    wood = w.shoe if depth == "near" or st.turn < .5 else mix(w.shoe, (84, 40, 104), FAR)
    sock = WHITE if depth == "near" or st.turn < .5 else mix(WHITE, (84, 40, 104), FAR)
    red = vivid(w.o.accent_color)

    def draw(p):
        base = ground + high * .34
        wide = x1 - x0
        for t in ((.24, .74) if st.turn > .1 else (.5,)):
            c = lerp(x0, x1, t)
            r = 2.3 * k if st.turn > .1 else wide * .40
            p.shape(poly([(c - r, base - 1), (c + r, base - 1), (c + r * 1.12, ground + high), (c - r * 1.12, ground + high)]), mix(wood, INK, .18), OUT * .9, (-1.2, 0), 0)
        p.shape(box(x0 - 1.8 * k, ground - .6 * k, x1 + 2.0 * k, base + .6 * k, 1.6 * k), wood, OUT * .95, (-2.4, 0), LIT)
        top, nose = A[1] - 1.6 * k, min(drop * 1.15, 8.6 * k)
        p.shape(f"M {x0 + 1.2},{top} C {x0 - .6},{top + drop * .4} {x0 - .4},{ground - 2} {x0},{ground - .8} L {x1 - 1.4},{ground - .8} Q {x1 + .8},{ground - 1} {x1 + .4},{ground - nose * .45} C {x1},{ground - nose} {x1 - 4},{ground - nose} {lerp(x1 - 4, A[0] + half * .9, .55)},{ground - nose * 1.02} "
                f"C {A[0] + half * .9},{top + drop * .35} {A[0] + half * .8},{top + 1} {A[0] + half * .72},{top} Z", sock, OUT * .95, (-2.2, 0), 0)
        if st.front:
            a, b = (lerp(x0, x1, .80), ground - nose * .55), (lerp(x0, x1, .40), ground - 1.4)
            if st.turn < .1:
                a, b = ((x0 + x1) / 2, ground - nose * .8), (x0 + 1, ground - 1.4)
                p.line(f"M {a[0]},{a[1]} L {x1 - 1},{ground - 1.4}", 2.6 * k, red)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 2.6 * k, red)
            p.line(f"M {a[0]},{a[1]} l {1.2 * k},{nose * .42}", 1.8 * k, red)
    st.part(f"{depth}_foot", f"{depth}_leg_foot", z, draw)


add("shoes", "geta", foot=geta)


def _wig(st, h, tone) -> None:
    """A shimada: a wing at each side, a roll over the brow, a bag at the nape
    and a knot on the top, with a comb, pins and flowers in it."""
    hh, spec = h.hh, st.spec.hair
    roll = [(l, .13 - abs(l) * .5, .155 + abs(l) * .22, .095) for l in (-.24, -.16, -.08, 0, .08, .16, .24)]
    forms = [[(0, -.12, .20, .22)], both((.27, -.17, .36, .175))[:1], both((.27, -.17, .36, .175))[1:], both((.22, -.26, .52, .15))[:1], both((.22, -.26, .52, .15))[1:],
             [(0, -.40, .46, .19), (0, -.46, .62, .13)], both((.09, -.24, -.02, .125)), [(0, -.24, -.04, .13)]]
    # On the head of an animal the wig is where the top of the head is.
    back, down, size = getattr(h, "WIG", (0.0, 0.0, 1.0))
    to = lambda l, z, v: (l * size, z * size + back, .30 + (v - .30) * size + down)
    roll = [(*to(l, z, v), r * size) for l, z, v, r in roll]
    forms = [[(*to(l, z, v), r * size) for l, z, v, r in form] for form in forms]
    ink = mix(tone, (90, 84, 120), .16)
    seen = h.depth if hasattr(h, "depth") else lambda l, z: z * h.c - l * h.s
    side = st.turn > .9
    # A wig that is far back on a long head goes round its near side.
    least = -.14 if hasattr(h, "WIG") else .02

    def mass(name, z_, some):
        if not some:
            return
        discs = [[(h.turned(l, z), v, r) for l, z, v, r in form] for form in some]
        d = path([h.at(*q) for q in thin(outline(discs, .05), .05)], True)

        def gloss():
            for l, z, v, wide in ((-.24, -.10, .27, .15), (.24, -.10, .27, .15), (0, -.18, -.08, .14), (0, -.46, .40, .16), (0, .16, .13, .20)):
                l, z, v = to(l, z, v)
                if any(math.dist((l, z, v), q[:3]) < .17 for form in some for q in form) and seen(l, z + (.2 if st.front else 0)) > -.05:
                    x, y = h.at(h.turned(l, z), v)
                    p_.line(f"M {x - hh * wide * .6},{y + hh * .03} Q {x},{y - hh * .05} {x + hh * wide * .6},{y + hh * .03}", IN * 1.3, mix(ink, (200, 196, 230), .5))
        p_ = None

        def draw(p):
            nonlocal p_
            p_ = p
            p.shape(d, ink, OUT, (-hh * .06, 0), 0, gloss)
        st.part(name, "head", z_, draw)
    # The face is in front of the wig, and the wing of the near side and the
    # roll over the brow are in front of the face.
    near = lambda form: st.back or min(seen(q[0], q[1]) for q in form) > (-.05 if side else least)
    mass("wig_back", 49.2, [f for f in forms if not near(f)])
    front = [f for f in forms if near(f)]
    if st.front and st.turn < .9:
        mass("wig_side", 51.8, front)
        mass("wig_roll", 52.0, [roll])
    else:
        mass("wig", 52.0, front + ([roll] if side else []))
    red = vivid(spec.ornament_color or "#c8323c")
    gold, pink = (240, 190, 84), (250, 196, 206)
    many = spec.ornaments

    def pins(p):
        if many > 0 and st.front:
            # The comb in the front roll.
            a, b, c = (h.at(h.turned(to(l, .12, v)[0], to(l, .12, v)[1]), to(l, .12, v)[2]) for l, v in ((-.15, .10), (0, .045), (.15, .10)))
            p.line(path([a, b, c]), hh * .075 + RIM)
            p.line(path([a, b, c]), hh * .075, gold)
        for i, (l, z, v, kind) in enumerate(((-.32, -.12, .24, "flower"), (.32, -.12, .24, "ball"), (-.16, -.24, .02, "ball"), (.16, -.24, .02, "flower"), (0, -.44, .30, "ball"))[:max(0, many - 1)]):
            l, z, v = to(l, z, v)
            if seen(l, z) < (-.02 if st.turn < .1 or st.back else min(-.02, least)):
                continue
            x, y = h.at(h.turned(l, z), v)
            if kind == "ball":
                p.shape(oval(x, y, hh * .062), red, IN * .8, (-1.2, 0), LIT)
                continue
            if i == 0:
                # Strings of petals hang from the large flower.
                for dx, long in ((-.045, .30), (.03, .38)):
                    p.line(f"M {x + hh * dx},{y} v {hh * long}", FINE)
                    for t in (.45, .72, 1.0):
                        p.shape(oval(x + hh * dx, y + hh * long * t, hh * .030, hh * .038), pink if t < 1 else red, FINE * .7, 0, 0)
            for j in range(5):
                a = math.tau * j / 5 - math.pi / 2
                p.shape(oval(x + math.cos(a) * hh * .062, y + math.sin(a) * hh * .062, hh * .052), pink, FINE, 0, 0)
            p.shape(oval(x, y, hh * .034), gold, FINE * .8, 0, 0)
    if many:
        st.part("kanzashi", "head", 56.6, pins)


add("hair", "nihongami", wig=_wig)


def face_paint(st, h) -> None:
    """Red at the corner of the eye and in the middle of the lower lip."""
    if not st.front:
        return
    red = (206, 38, 56)

    def paint(p):
        from .head import _sockets
        for s, x, y, w, t in _sockets(h):
            if s == h.behind:
                continue
            p.fill(path([(x + s * w * .55, y - t * .75), (x + s * w * 1.75, y - t * 1.05), (x + s * w * 1.25, y + t * .10), (x + s * w * .75, y + t * .45)], True), red)
    st.part("eye_paint", "head", 54.1, paint)


__all__ = ["face_paint", "geta", "knot", "rgb", "skirt", "sleeves"]
