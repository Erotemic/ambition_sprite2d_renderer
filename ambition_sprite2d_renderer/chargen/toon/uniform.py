"""The uniforms of the Gate Administration, in the cartoon look.

A duty has a kit, and a kit is made of the same few pieces: a plate on the
chest, caps on the shoulders, guards on the arms and the legs, and what the
duty carries on its back or its belt. The rank is on the sleeves, and it does
not change the kit. The names are those of the gear in the other look, so a
record needs only ``family: toon``.
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import box, oval, path, poly
from ..draw import SIDES
from .details import GOLD, Cuirass, across, cuff, detail, ends, far, ga_mark, on, on_shoulder, ring_line, shoulder_pad, under_belt
from .figure import limb
from .hair import _closed, _peaked_cap, bow, hat_of, on_band, seat
from .library import part
from .stage import FINE, IN, INK, LIT, OUT, RIM, lerp, mix, shade_of, vivid

#: The plates, a deep colour for what is under them, and the glass of a visor.
PLATE, DEEP, CLEAR, AMBER = (104, 134, 184), (38, 44, 70), (190, 222, 240), (255, 190, 74)
WHITE = (246, 244, 236)


# Helmets.

LOW = ((0, .255), (38, .262), (60, .31), (72, .56), (84, .655), (112, .665), (140, .70), (180, .735))


def _dome(p, st, h, tone, accent, stripe=True):
    """A helmet over the ears, with a stripe over its crown, a disc at the ear
    and a strap under the chin."""
    from .hair import Shell
    hh = h.hh
    shell = Shell(h, LOW, .17)
    (top, low), = shell.edges()

    def marks():
        # The stripe goes over the crown, from the brow to the nape.
        for mid, v0 in ((0, .24), (180, .70)):
            see = math.cos(math.radians(mid + h.yaw))
            if stripe and see > .2:
                vs = [v0 * t for t in (1.0, .7, .45, .25, .10, .0)]
                side = lambda da: [h.at(*shell.at(mid + da * (1 + 1.6 * (1 - v / v0)), v)) for v in vs]
                p.fill(path(side(-9)) + " L " + path(side(9)[::-1])[2:] + " Z", accent)
    if st.front:
        for s in (-1, 1):
            if s < 0 or st.turn < .1:
                a, b = h.at(*h.ring(s * 84, .62, 1.04)), h.at(*h.ring(s * 34, h.low - .015, 1.0))
                p.line(f"M {a[0]},{a[1]} Q {a[0]},{lerp(a[1], b[1], .72)} {b[0]},{b[1]}", IN * 1.7)
    p.shape(_closed(h, top, low), tone, OUT, (-hh * .12, 0), LIT, marks)
    line = path([h.at(*q) for q in low])
    p.line(line, hh * .040 + RIM)
    p.line(line, hh * .040, mix(tone, INK, .38))
    if st.turn > .1:
        x, y = h.at(h.turned(-.50, -.075), .50)
        r = hh * .105
        p.shape(oval(x, y, r * lerp(.70, 1, st.turn), r), mix(tone, WHITE, .22), IN, 0, 0)
        ga_mark(p, x, y, r * .74, lerp(.70, 1, st.turn), accent)


def _band_of_glass(st, h, name, v0, v1, tone, strength, z, grow=1.10, wide=74):
    """Glass in front of the face, from the height ``v0`` to ``v1``."""
    if not st.front:
        return
    angles = [a for a in range(-wide, wide + 1, 8) if math.cos(math.radians(a + h.yaw)) > -.05]
    up, down = [h.at(*h.ring(a, v0, grow)) for a in angles], [h.at(*h.ring(a, v1, grow)) for a in angles]
    d = path(up) + " L " + path(down[::-1])[2:] + " Z"

    def draw(p):
        p.fill(d, tone, strength)
        p.line(d, IN * .9)
        a, b = lerp(up[1][0], up[-1][0], .16), lerp(up[1][0], up[-1][0], .30)
        p.line(f"M {a},{lerp(up[1][1], down[1][1], .80)} L {b},{lerp(up[1][1], down[1][1], .22)}", IN * 1.3, (255, 255, 255), .8)
    st.part(name, "head", z, draw)


@part("hat", "authority_patrol_helmet", band=(.300, .245), hides_hair=True)
def _patrol_helmet(p, st, h, tone, accent):
    _dome(p, st, h, mix(tone, PLATE, .30), accent)


@part("hat", "authority_enforcement_helmet", band=(.300, .245), hides_hair=True)
def _enforcement_helmet(p, st, h, tone, accent):
    _dome(p, st, h, mix(tone, PLATE, .18), accent)


@part("hat", "authority_ops_helmet", band=(.300, .245), hides_hair=True)
def _ops_helmet(p, st, h, tone, accent):
    _dome(p, st, h, mix(tone, PLATE, .40), accent)


@part("hat", "authority_suppression_helmet", band=(.300, .245), hides_hair=True)
def _suppression_helmet(p, st, h, tone, accent):
    _dome(p, st, h, mix(tone, INK, .18), accent)


@part("hat", "authority_command_cap", band=(.235, .205))
def _command_cap(p, st, h, tone, accent):
    _peaked_cap(p, st, h, tone, tone)
    q, hh = on_band(h, seat(st, h, hat_of(st))), h.hh
    a, b = q(-1, -.028), q(1, -.028)
    p.line(bow((a[0] + 1, a[1]), (b[0] - 1, b[1]), hh * (.05 if st.front else .02)), IN * 1.4, accent)
    if st.front and st.turn < .9:
        x, y = lerp(q(0, 0)[0], q(1, 0)[0], h.t * 1.28), q(0, -.215)[1]
        p.shape(oval(x, y, hh * .092 * max(.6, st.view.c), hh * .098), mix(tone, INK, .45), IN * .9, 0, 0)
        ga_mark(p, x, y, hh * .078, max(.6, st.view.c), accent)


def _visor(st, w) -> None:
    """What a helmet has in front of the face."""
    h, hat = st.head, w.o.hat
    if hat == "authority_enforcement_helmet":
        _band_of_glass(st, h, "visor", .315, .575, CLEAR, .17, 56.2)
    elif hat == "authority_ops_helmet":
        _band_of_glass(st, h, "visor", .315, .575, AMBER, .34, 56.2)
    elif hat == "authority_suppression_helmet" and st.front:
        _face_guard(st, h)


def _face_guard(st, h) -> None:
    """A closed visor: no face shows, only a slit that has a light in it."""
    hh, tone = h.hh, (52, 58, 86)
    angles = [a for a in range(-112, 113, 7) if math.cos(math.radians(a + h.yaw)) > -.05]

    def spot(a, v):
        """On the guard. It has a ridge in front, with room for the nose."""
        ridge = max(0.0, math.cos(math.radians(a))) ** 6
        x, y = h.ring(a, min(v, .88), 1.08)
        return h.at(x + h.turned(0, .115 * ridge * (1 - .55 * abs(v - .66) / .4)), v)
    line = lambda v: [spot(a, v) for a in angles]
    up, low = line(.27), line(h.low + .015)
    mids = [spot(angles[-1], v) for v in (.42, .55, .66, .80)]
    back = [spot(angles[0], v) for v in (.80, .66, .55, .42)]
    d = path([*up, *mids, *low[::-1], *back]) + " Z"

    def draw(p):
        def marks():
            slit = [spot(a, .445) for a in angles if abs(a) <= 56]
            p.line(path(slit), hh * .100 + RIM)
            p.line(path(slit), hh * .100, AMBER)
            p.line(path(slit), hh * .030, (255, 244, 200))
            # Two vents and the edge of the jaw.
            for a in (-26, 26):
                if math.cos(math.radians(a + h.yaw)) > .3:
                    for v in (.70, .78, .86):
                        x, y = spot(a, v)
                        p.line(f"M {x - hh * .045},{y - hh * .012 * (1 if a < 0 else -1)} L {x + hh * .045},{y + hh * .012 * (1 if a < 0 else -1)}", IN, mix(tone, INK, .55))
            p.line(path(line(.61)), IN, mix(tone, INK, .55))
        p.shape(d, tone, OUT, (-hh * .10, 0), LIT, marks)
    st.part("face_guard", "head", 56.2, draw)


# The pieces of the armour.

def _on_plate(st, name, draw) -> None:
    """On a chest plate, and over its straps, which are over the shoulders."""
    straps = any(p.name == "near_shoulder" for p in st.parts)
    on(st, "near_shoulder" if straps else "torso", name, draw, .06 if straps else .28)


def _chest(st, w, low, e=3.0, full=3.6, tone=PLATE, mark=True) -> Cuirass:
    fig, k = st.fig, st.k
    form = Cuirass(st, low, e, full)

    def plate(p):
        def marks():
            p.line(path(form.level(low - 4.6 * k)), IN * .9, mix(tone, INK, .40))
            if st.front:
                g = [form.at(a, y) for a, y in ((-44, fig.y_chest - 2 * k), (-34, fig.y_chest - 3 * k), (-31, fig.y_chest + 3 * k), (-42, fig.y_chest + 6 * k))]
                p.fill(path(g, True), (255, 255, 255), .65)
        p.shape(form.path(), tone, OUT, shade_of(26 * k), LIT, marks)
    on(st, "torso", "duty_plate", plate, .20)

    a = 0 if st.front else 180
    if mark and st.view.facing(a) > .2:
        x, y = form.at(a, lerp(fig.y_chest, min(low, fig.y_under), .42))
        c = max(.5, st.view.facing(a))
        _on_plate(st, "plate_mark", lambda p: (p.shape(oval(x, y, 7.4 * k * c, 7.4 * k), DEEP, IN, 0, 0), ga_mark(p, x, y, 6.2 * k, c, GOLD)))
    # The straps of the plate go over the cloth that covers the shoulders.
    strap = 4.6 * k
    x0, x1 = form.ring[0][0] - strap, form.ring[-1][0] + strap
    on(st, "near_shoulder", "plate_straps", lambda p: p.within(box(x0, fig.y_nb - 10 * k, x1, fig.y_chest + 3 * k), lambda: p.shape(form.path(), tone, OUT, shade_of(26 * k), LIT)), .05)
    return form


def _bands(st, y0, y1, n, tone=PLATE, e=2.6) -> None:
    """Plates round the waist, one over the next."""
    k = st.k

    def draw(p):
        step = (y1 - y0) / n
        for i in reversed(range(n)):
            up, low = ring_line(st, y0 + i * step - .8 * k, e * k, 3.4 * k), ring_line(st, y0 + (i + 1) * step, e * k, 3.4 * k)
            p.shape(path(up) + " L " + path(low[::-1])[2:] + " Z", mix(tone, INK, .10 + .06 * i), IN * 1.1, (-2, 0), LIT)
    on(st, "torso", "waist_plates", draw, .18)


def _caps(st, size=1.36, tone=PLATE, edge=GOLD) -> None:
    rs, k = st.fig.arm_r[0], st.k
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def cap(p, S=S, E=E, side=side, depth=depth):
            r = rs * size + 1.4 * k
            p.shape(shoulder_pad(st, side, S, E, (r * .84, r * 1.04, r * 1.02), -.12, .30), far(st, depth, tone), OUT * .9, shade_of(r * 2), LIT)
            a, b = across(S, E, .285, -r * (.98 if st.turn > .1 or (side == "right") != st.front else .82)), across(S, E, .285, r * (.98 if st.turn > .1 or (side == "right") == st.front else .82))
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", IN * 1.5, far(st, depth, edge))
        on(st, on_shoulder(st, depth), f"{depth}_duty_cap", cap, .10)


def _arm_guards(st, tone=PLATE, more=0.0) -> None:
    k, (_, re, rw) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, depth=depth):
            r0, r1 = re + (2.8 + more) * k, rw + (3.4 + more) * k
            cuff(p, st, E, W, r0, r1, .36, .86, far(st, depth, tone))
            a, b = across(E, W, .46, -r0 * .30), across(E, W, .72, -r1 * .30)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", IN * 1.2, far(st, depth, mix(tone, WHITE, .42)))
        on(st, f"{depth}_arm_l", f"{depth}_arm_guard", draw, .05)


def _knees(st, tone=PLATE) -> None:
    k, rk = st.k, st.fig.leg_r[1]
    for depth, side, _ in SIDES:
        K, A = ends(st, side, "knee", "ankle")
        ahead = 1.6 * k * st.view.s

        def draw(p, K=K, tone=far(st, depth, tone)):
            x, y = K[0] + ahead, K[1]
            r = rk * 1.02
            p.shape(path([(x - r * .80, y - r * .95), (x + r * .80, y - r * .95), (x + r, y + r * .1), (x + r * .55, y + r * 1.10), (x - r * .55, y + r * 1.10), (x - r, y + r * .1)], True), tone, OUT * .85, (-2, 0), LIT)
            p.line(f"M {x - r * .6},{y - r * .1} Q {x},{y + r * .25} {x + r * .6},{y - r * .1}", IN * .8, mix(tone, INK, .4))
        if st.front or st.turn > .5:
            st.part(f"{depth}_knee_guard", f"{depth}_leg_l", 1.0, draw, layer="joint")


def _boot_trim(st, tone=GOLD) -> None:
    """The gold line at the top of an issued boot."""
    k, rc = st.k, st.fig.leg_r[2]
    for depth, side, _ in SIDES:
        K, A = ends(st, side, "knee", "ankle")
        on(st, f"{depth}_leg_l", f"{depth}_boot_trim", lambda p, K=K, A=A, depth=depth: cuff(p, st, K, A, rc + 2.8 * k, rc + 2.8 * k, .34, .41, far(st, depth, tone), IN), .05)


def _leg_plates(st, tone=PLATE) -> None:
    """Plates on the thighs and the shins of a heavy trooper."""
    k, (rt, rk, rc, ra) = st.k, st.fig.leg_r
    for depth, side, _ in SIDES:
        H, K, A = ends(st, side, "hip", "knee", "ankle")
        dim = far(st, depth, tone)
        on(st, f"{depth}_leg_u", f"{depth}_thigh_plate", lambda p, H=H, K=K, dim=dim: cuff(p, st, H, K, lerp(rt, rk, .35) + 3.0 * k, rk + 3.4 * k, .22, .64, dim), .05)
        on(st, f"{depth}_leg_l", f"{depth}_shin_plate", lambda p, K=K, A=A, dim=dim: (cuff(p, st, K, A, rc + 3.4 * k, ra + 4.0 * k, .32, .90, dim), cuff(p, st, K, A, ra + 4.4 * k, ra + 4.4 * k, .84, .90, far(st, "near", GOLD), IN * .8)), .06)


def _belt_kit(st, w) -> None:
    """Three pouches on the duty belt."""
    k, y = st.k, st.fig.y_belt + 1.6 * st.k

    def draw(p):
        for a, size in ((-64, 1.0), (-34, .80), (40, .80), (70, 1.0), (-140, .9), (150, .9)):
            if st.sees(a):
                x = st.at(a, y, 4.4 * k)[0]
                wide, tall = 5.2 * k * size * max(.62, st.view.facing(a)), 13.5 * k * size
                p.shape(box(x - wide, y, x + wide, y + tall, 1.6 * k), mix(DEEP, PLATE, .52), IN * 1.2, (-1.6, 0), LIT)
                p.line(f"M {x - wide},{y + tall * .40} H {x + wide}", IN * .8)
                p.fill(oval(x, y + tall * .40, 1.0 * k), GOLD)
    on(st, under_belt(st), "duty_pouches", draw, .08)


def _pack(st) -> None:
    """The gate instrument on the back: two gold cells in a frame, and an
    aerial."""
    fig, k = st.fig, st.k
    back = st.at(180, fig.y_chest, 0)[0]
    x = back - 8.5 * k * st.view.s
    wide = lerp(16.0, 8.0, st.turn) * k
    y0, y1 = fig.y_sh - 2 * k, fig.y_waist + 4 * k

    def draw(p):
        p.line(f"M {x - wide * .5},{y0} L {x - wide * .75},{y0 - 24 * k}", IN * 1.7)
        p.shape(oval(x - wide * .75, y0 - 25 * k, 1.9 * k), GOLD, IN * .8, 0, 0)
        p.shape(box(x - wide, y0, x + wide, y1, 3 * k), mix(DEEP, PLATE, .35), OUT, (-3, 0), LIT)
        n = 2 if st.turn < .5 else 1
        for i in range(n):
            u = x if n == 1 else x + (i - .5) * wide * .95
            r = wide * (.42 if n == 1 else .30)
            p.shape(box(u - r, y0 + 5 * k, u + r, y1 - 5 * k, r * .9), GOLD, IN, (-1.6, 0), LIT)
            for t in (.30, .62):
                y = lerp(y0 + 5 * k, y1 - 5 * k, t)
                p.line(f"M {u - r},{y} H {u + r}", IN)
    st.part("gate_pack", "torso", 1.5 if st.front else 36.0, draw)


def _instruments(st) -> None:
    """Two small sensors on the shoulder straps, with their lamps."""
    fig, k = st.fig, st.k

    def draw(p):
        for a, tone in ((-50, (110, 226, 255)), (50, AMBER)):
            if st.front and st.sees(a):
                x, y = st.at(a, fig.y_chest - 4 * k, 6.4 * k)
                c = max(.55, st.view.facing(a))
                p.shape(box(x - 3.4 * k * c, y - 4 * k, x + 3.4 * k * c, y + 5 * k, 1.2 * k), DEEP, IN, 0, 0)
                p.fill(oval(x, y - .6 * k, 1.8 * k * c, 1.8 * k), tone)
                p.line(f"M {x - 2 * k * c},{y + 2.8 * k} h {4 * k * c}", FINE, WHITE)
    _on_plate(st, "sensors", draw)


# The kits.

def _duty(st, w, low=None) -> None:
    fig, k = st.fig, st.k
    _visor(st, w)
    _chest(st, w, low or fig.y_under + 6 * k)
    _caps(st)
    _boot_trim(st)


@detail
def authority_cadet_kit(st, w):
    """A cadet has a plate and shoulder caps, and no guards yet."""
    _duty(st, w, st.fig.y_under + 1 * st.k)


@detail
def authority_patrol_kit(st, w):
    _duty(st, w)
    _arm_guards(st)
    _belt_kit(st, w)


@detail
def authority_field_kit(st, w):
    """The kit of an enforcement trooper."""
    fig, k = st.fig, st.k
    _duty(st, w)
    _bands(st, fig.y_under + 8 * k, fig.y_belt - 2 * k, 2)
    _arm_guards(st)
    _belt_kit(st, w)
    _knees(st)


@detail
def authority_ops_kit(st, w):
    """The kit of a gate specialist: the instrument on the back."""
    authority_field_kit(st, w)
    _instruments(st)
    _pack(st)


@detail
def authority_diagnostics_kit(st, w):
    """The instruments, with no pack."""
    authority_field_kit(st, w)
    _instruments(st)


@detail
def authority_heavy_kit(st, w):
    """A suppression trooper: thick plates from the neck to the boots."""
    fig, k = st.fig, st.k
    tone = mix(PLATE, INK, .14)
    _visor(st, w)
    _chest(st, w, fig.y_under + 9 * k, 5.4, 6.4, tone)
    _bands(st, fig.y_under + 11 * k, fig.y_belt, 2, tone, 4.4)
    _caps(st, 1.74, tone)
    _arm_guards(st, tone, 1.6)
    _belt_kit(st, w)
    _leg_plates(st, tone)
    _knees(st, tone)

    def collar(p):
        a, b = st.span(fig.y_nb, 5.0 * k)
        y, m = fig.y_nb - 5.5 * k, (a + b) / 2
        p.shape(f"M {a - 1.5 * k},{y + 9 * k} Q {m},{y + 16 * k} {b + 1.5 * k},{y + 9 * k} L {b + .5 * k},{y} Q {m},{y + 4 * k} {a - .5 * k},{y} Z", mix(tone, INK, .18), OUT * .9, (-3, 0), LIT)
    st.part("neck_guard", "torso", 35.4, collar)


def _braid(st, w, low) -> None:
    """Gold lines down the two edges of a dress coat, and the clasp."""
    fig, k = st.fig, st.k

    def draw(p):
        for s in (-1, 1):
            pts = [(s * 40, fig.y_sh + 3 * k), (s * 27, fig.y_chest), (s * 17, fig.y_under), (s * 14, fig.y_waist), (s * 15, low)]
            seen = [st.at(a, y, 3.0 * k) for a, y in pts if st.sees(a)]
            if len(seen) > 2:
                p.line(path(seen), 2.5 * k + RIM)
                p.line(path(seen), 2.5 * k - .4, GOLD)
        if st.sees(0):
            x, y = st.at(0, fig.y_chest + 4 * k, 4.0 * k)
            c = max(.55, st.view.c)
            p.shape(oval(x, y, 5.6 * k * c, 5.6 * k), DEEP, IN, 0, 0)
            p.line(oval(x, y, 5.0 * k * c, 5.0 * k), IN * .8, GOLD)
            ga_mark(p, x, y, 4.2 * k, c, GOLD)
    if st.front:
        on(st, "torso", "gold_braid", draw, .22)


def _cuffs(st, n=2) -> None:
    k, rw = st.k, st.fig.arm_r[2]
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, tone=far(st, depth, GOLD)):
            wide = max(.055, 2.6 * k / max(1e-6, math.dist(E, W)))
            for i in range(n):
                t = .84 - i * wide * 1.9
                cuff(p, st, E, W, rw + 3.2 * k, rw + 3.2 * k, t - wide, t, tone, IN * .8)
        on(st, f"{depth}_arm_l", f"{depth}_gold_cuff", draw, .05)


def _boards(st, sides=("near", "far")) -> None:
    """Gold boards on the shoulders."""
    rs, k = st.fig.arm_r[0], st.k
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")
        if depth in sides:
            on(st, on_shoulder(st, depth), f"{depth}_gold_board", lambda p, S=S, E=E, side=side, depth=depth: p.shape(
                shoulder_pad(st, side, S, E, (rs * 1.0, rs * 1.24 + 1 * k), -.12, .14), far(st, depth, GOLD), OUT * .85, shade_of(rs * 2), LIT), .10)


@detail
def authority_officer_kit(st, w):
    """The dress coat of a field commander."""
    fig, k = st.fig, st.k
    _braid(st, w, fig.y_belt - 1 * k)
    _boards(st)
    _cuffs(st, 3)
    _boot_trim(st)

    def cord(p):
        # From the right shoulder to the clasp.
        a, b = st.at(-58, fig.y_sh + 3 * k, 4 * k), st.at(-8, fig.y_chest + 6 * k, 4 * k)
        for sag in (9, 15):
            d = f"M {a[0]},{a[1]} Q {lerp(a[0], b[0], .4)},{b[1] + sag * k} {b[0]},{b[1]}"
            p.line(d, 1.9 * k + RIM)
            p.line(d, 1.9 * k - .5, GOLD)
    if st.front and st.sees(-40):
        on(st, "torso", "dress_cord", cord, .24)


@detail
def authority_field_officer_kit(st, w):
    """The duty coat of a captain."""
    _braid(st, w, st.fig.y_belt - 1 * st.k)
    _boards(st, ("near",))
    _cuffs(st, 2)
    _boot_trim(st)


# The rank, on both sleeves.

def _rank(st, w, chevrons=0, pips=0) -> None:
    rs, k = st.fig.arm_r[0], st.k
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def draw(p, S=S, E=E, tone=far(st, depth, GOLD)):
            r = rs * .62
            for i in range(chevrons):
                t = .50 - .075 * (chevrons - 1) + i * .105
                a, m, b = across(S, E, t, -r), across(S, E, t + .10, 0), across(S, E, t, r)
                d = f"M {a[0]},{a[1]} L {m[0]},{m[1]} L {b[0]},{b[1]}"
                p.line(d, 2.5 * k + RIM)
                p.line(d, 2.5 * k - .6, tone)
            for i in range(pips):
                t = .54 - .065 * (pips - 1) + i * .13
                u = 2.5 * k
                x, y = across(S, E, t, 0)
                p.shape(poly([(x, y - u), (x + u, y), (x, y + u), (x - u, y)]), tone, IN * .8, 0, 0)
        on(st, f"{depth}_arm_u", f"{depth}_rank", draw, .015)


def _rank_of(name: str, **how) -> None:
    def gear(st, w):
        _rank(st, w, **how)
    gear.__name__ = f"authority_rank_{name}"
    gear.__doc__ = f"The rank of a {name.replace('_', ' ')} on both sleeves."
    detail(gear)


for _name, _how in {"cadet": dict(pips=1), "trooper": dict(chevrons=1), "senior_trooper": dict(chevrons=2), "sergeant": dict(chevrons=3),
                    "lieutenant": dict(pips=1), "captain": dict(pips=2), "commander": dict(pips=3)}.items():
    _rank_of(_name, **_how)


# The dress of the leaders.

SILVER = (176, 184, 204)


def _yoke(st, tone, edge, low=0.0, e=2.8) -> None:
    """A short cape over the shoulders, with an edge of cord."""
    fig, k = st.fig, st.k
    form = Cuirass(st, fig.y_chest + (7 + low) * k, e, 2.4)

    def draw(p):
        p.shape(form.path(), tone, OUT, shade_of(26 * k), LIT)
        line = path(form.level(form.low - 2.4 * k))
        p.line(line, 1.9 * k, edge)
    on(st, "torso", "yoke", draw, .19)
    strap = 4.6 * k
    x0, x1 = form.ring[0][0] - strap, form.ring[-1][0] + strap
    on(st, "near_shoulder", "yoke_top", lambda p: p.within(box(x0, fig.y_nb - 10 * k, x1, fig.y_chest + 1 * k), lambda: p.shape(form.path(), tone, OUT, shade_of(26 * k), LIT)), .05)
    rs = fig.arm_r[0]
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def cap(p, S=S, E=E, side=side, depth=depth):
            r = rs * 1.26 + 1.4 * k
            p.shape(shoulder_pad(st, side, S, E, (r * .84, r * 1.03, r * 1.02), -.12, .34), far(st, depth, tone), OUT * .9, shade_of(r * 2), LIT)
            a, b = across(S, E, .315, -r * .86), across(S, E, .315, r * .86)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", IN * 1.4, far(st, depth, edge))
        on(st, on_shoulder(st, depth), f"{depth}_yoke_cap", cap, .10)


def _seal(st, y, r=5.4) -> None:
    """The mark of the office, on a dark round."""
    k = st.k
    if st.front and st.sees(0):
        x, yy = st.at(0, y, 5.0 * k)
        c = max(.55, st.view.c)
        _on_plate(st, "office_mark", lambda p: (p.shape(oval(x, yy, r * k * c, r * k), DEEP, IN, 0, 0), ga_mark(p, x, yy, r * .82 * k, c, GOLD)))


def _middle(st, tone, y0, y1, wide=1.8) -> None:
    """A cord down the middle of a closed coat."""
    k = st.k
    if st.front and st.sees(0):
        d = path([st.at(0, lerp(y0, y1, t), 3.2 * k) for t in (0, .35, .7, 1)])
        on(st, "torso", "middle_cord", lambda p: (p.line(d, wide * k + RIM), p.line(d, wide * k - .3, tone)), .17)


def _coat_hem(st, w, tone, marks=GOLD, stripes=True) -> None:
    """A band round the hem of a long coat with a row of triangles, and strips
    of the same cloth down its skirt."""
    from .figure import LENGTHS, _hem
    fig, k = st.fig, st.k
    end = fig.y_hip + (fig.sole_y - fig.y_hip) * LENGTHS[w.o.outer_length]
    left, right = _hem(st, fig.y_belt - 2 * k, end, -90.0 - st.view.yaw, 90.0 - st.view.yaw, 7.0 * k, 2.0 * k)
    carrier = "coat_front" if st.front else "coat_lining"

    def edge(q, t):
        return lerp(q[-2][0], q[-1][0], t), lerp(q[-2][1], q[-1][1], t)

    def draw(p):
        if stripes:
            for u in (.26, .74) if st.turn < .9 else (.5,):
                a, b = lerp(left[1][0], right[1][0], u), lerp(left[-1][0], right[-1][0], .5 + (u - .5) * 1.12)
                p.shape(poly([(a - 2.0 * k, fig.y_belt + 3 * k), (a + 2.0 * k, fig.y_belt + 3 * k), (b + 3.6 * k, end - 2 * k), (b - 3.6 * k, end - 2 * k)]), tone, FINE, 0, 0)
        a, b, c, d = edge(left, .72), edge(right, .72), edge(right, 1.0), edge(left, 1.0)
        m = (a[0] + b[0]) / 2
        p.shape(f"M {a[0]},{a[1]} Q {m},{a[1] + 4 * k} {b[0]},{b[1]} L {c[0]},{c[1] - 1} Q {m},{c[1] + 4 * k} {d[0]},{d[1] - 1} Z", tone, IN * 1.2, (-3, 0), LIT)
        n = 7
        for i in range(n):
            u = (i + .5) / n
            x, y = lerp(lerp(a[0], d[0], .5), lerp(b[0], c[0], .5), u), lerp(a[1], d[1], .5) + 1.6 * k * (1 - (2 * u - 1) ** 2) - .8 * k
            r = 2.3 * k
            p.fill(poly([(x, y - r), (x + r, y + r * .8), (x - r, y + r * .8)]), marks)
    on(st, carrier, "coat_band", draw, .06)


def _wide_cuffs(st, tone, edge=GOLD) -> None:
    k, rw = st.k, st.fig.arm_r[2]
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, depth=depth):
            cuff(p, st, E, W, rw + 3.8 * k, rw + 5.0 * k, .62, .92, far(st, depth, tone))
            a, b = across(E, W, .67, -(rw + 3.4 * k)), across(E, W, .67, rw + 3.4 * k)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", IN * 1.3, far(st, depth, edge))
        on(st, f"{depth}_arm_l", f"{depth}_wide_cuff", draw, .05)


def _state_dress(st, w) -> None:
    fig, k, trim = st.fig, st.k, vivid(w.o.trim_color or w.o.accent_color)
    _middle(st, GOLD, fig.y_chest, fig.y_belt + 2 * k)
    _yoke(st, trim, GOLD)
    _seal(st, fig.y_chest + 9 * k, 6.0)
    _coat_hem(st, w, trim)
    _wide_cuffs(st, trim)


@detail
def authority_state_regalia(st, w):
    """The state dress of the elephant: navy with its trim cloth and gold."""
    _state_dress(st, w)


@detail
def authority_council_regalia(st, w):
    """The state dress of the council."""
    _state_dress(st, w)


@detail
def authority_elder_regalia(st, w):
    """The state dress of the elder."""
    _state_dress(st, w)


@detail
def authority_state_cap(st, w):
    """A folded cap between the ears, with a peak in front and the mark."""
    h, hh = st.head, st.head.hh
    q = on_band(h, ((h.edge(.17)[0] * .80, .13), (h.edge(.17)[1] * .84, .08)))
    tone, trim = vivid(w.o.outer_color), vivid(w.o.trim_color or w.o.accent_color)

    def draw(p):
        crown = [q(u, v) for u, v in ((-1.0, .02), (-1.12, -.16), (-.70, -.30), (.05, -.40), (.78, -.30), (1.14, -.14), (1.0, .02))]
        p.shape(path(crown) + " Z", tone, OUT, (-hh * .09, 0), LIT)
        a, b = q(-1.02, .0), q(1.02, .0)
        line = bow(a, b, hh * (.05 if st.front else .02))
        p.line(line, hh * .085 + RIM)
        p.line(line, hh * .085, trim)
        p.line(line, hh * .024, GOLD)
        if st.front:
            x, y = q(lerp(0, .42, h.t), -.18)
            ga_mark(p, x, y, hh * .115, max(.6, st.view.c), GOLD)
    st.part("state_cap", "head", 57.4, draw)


@detail
def authority_commissioner_mantle(st, w):
    """The coat of the First Commissioner: one tone, a yoke and gold cord."""
    fig, k = st.fig, st.k
    _middle(st, GOLD, fig.y_chest, fig.y_belt + 2 * k)
    _yoke(st, mix(vivid(w.o.outer_color), PLATE, .34), GOLD)
    _seal(st, fig.y_chest + 9 * k, 6.2)
    _coat_hem(st, w, mix(vivid(w.o.outer_color), PLATE, .34), GOLD, stripes=False)
    _cuffs(st, 2)


@detail
def authority_inspector_dress(st, w):
    """The greatcoat of the Inspector General: grey, with a high collar."""
    fig, k = st.fig, st.k
    tone = mix(vivid(w.o.outer_color), SILVER, .20)
    _middle(st, SILVER, fig.y_chest, fig.y_belt + 2 * k, 1.4)
    _yoke(st, tone, SILVER)
    _seal(st, fig.y_chest + 9 * k, 4.8)

    def collar(p):
        a, b = st.span(fig.y_nb, 1.8 * k)
        y, m = fig.y_nb - 6.5 * k, (a + b) / 2
        p.shape(f"M {a - 1 * k},{y + 9 * k} Q {m},{y + 14 * k} {b + 1 * k},{y + 9 * k} L {b + .4 * k},{y} Q {m},{y + (6 if st.front else 2) * k} {a - .4 * k},{y} Z", tone, OUT * .9, (-3, 0), LIT)
    st.part("high_collar", "torso", 35.5, collar)


@detail
def authority_registrar_dress(st, w):
    """The coat of the High Registrar: two pale facings and the mark."""
    fig, k = st.fig, st.k
    pale = mix(vivid(w.o.trim_color or w.o.accent_color), SILVER, .55)
    _middle(st, GOLD, fig.y_under, fig.y_belt + 2 * k, 1.4)

    def facings(p):
        for s in (-1, 1):
            pts = [(s * 40, fig.y_sh + 3 * k), (s * 30, fig.y_chest), (s * 24, fig.y_under), (s * 21, fig.y_belt)]
            seen = [st.at(a, y, 2.8 * k) for a, y in pts if st.sees(a)]
            if len(seen) > 2:
                p.line(path(seen), 4.4 * k + RIM)
                p.line(path(seen), 4.4 * k - .4, pale)
                p.line(path(seen), 1.0 * k, GOLD)
    if st.front:
        on(st, "torso", "facings", facings, .18)
    _seal(st, fig.y_chest + 7 * k, 5.0)
    _cuffs(st, 2)


@detail
def authority_diplomatic_stole(st, w):
    """A woven stole: over the shoulders, and two panels down the front."""
    fig, k, trim = st.fig, st.k, vivid(w.o.trim_color or w.o.accent_color)

    def panels(p):
        for s in (-1, 1):
            if st.sees(s * 30):
                top, low = st.at(s * 32, fig.y_chest, 3.6 * k), st.at(s * 24, fig.y_belt + 1 * k, 4.0 * k)
                r = 5.4 * k * max(.6, st.view.facing(s * 28))

                def weave(top=top, low=low, r=r):
                    for i in range(4):
                        x, y = lerp(top[0], low[0], (i + 1) / 5), lerp(top[1], low[1], (i + 1) / 5)
                        p.line(f"M {x - r * .7},{y + 1.6 * k} L {x},{y - 1.6 * k} L {x + r * .7},{y + 1.6 * k}", IN * 1.2, GOLD)
                p.shape(poly([(top[0] - r, top[1]), (top[0] + r, top[1]), (low[0] + r, low[1]), (low[0], low[1] + 5 * k), (low[0] - r, low[1])]), trim, IN * 1.2, 0, 0, weave)
    if st.front:
        on(st, "torso", "stole", panels, .18)
    _yoke(st, trim, GOLD, -2)
    _seal(st, fig.y_chest + 5 * k, 4.8)
    _coat_hem(st, w, trim, stripes=False)


@detail
def authority_woven_headband(st, w):
    """A band of the same cloth, round the hair."""
    h, hh, trim = st.head, st.head.hh, vivid(w.o.trim_color or w.o.accent_color)
    q = on_band(h, ((h.edge(.250)[0] - .10, .235), (h.edge(.200)[1] + .06, .185)))
    line = bow(q(-1, 0), q(1, 0), hh * (.05 if st.front else .02))
    st.part("woven_headband", "head", 57.0, lambda p: (p.line(line, hh * .125 + RIM), p.line(line, hh * .125, trim), p.line(line, hh * .030, GOLD)))


@detail
def authority_delta_earrings(st, w):
    """Gold triangles in the ears."""
    h, hh = st.head, st.head.hh
    if st.back and st.turn < .1:
        return
    for s in (-1, 1) if st.turn < .1 else (-1,):
        x, y = h.at(h.turned(s * (h.section(.50)[0] + .012), -.075), .635)
        r = hh * .075
        st.part(f"earring_{'near' if s < 0 else 'far'}", "head", 56.0, lambda p, x=x, y=y: (p.line(f"M {x},{y - r * .8} V {y}", IN), p.line(poly([(x, y), (x + r * .8, y + r * 1.4), (x - r * .8, y + r * 1.4)]), IN * 2.4), p.line(poly([(x, y), (x + r * .8, y + r * 1.4), (x - r * .8, y + r * 1.4)]), IN * 1.1, GOLD)))


@detail
def authority_engineering_harness(st, w):
    """The webbing of a gatewright: two straps, a chest plate with the mark and
    tool pouches."""
    fig, k, hide = st.fig, st.k, (204, 142, 72)

    def straps(p):
        for a in (-34, 34) if st.front else (-150, 150):
            if st.sees(a):
                d = path([st.at(a, y, 3.2 * k) for y in (fig.y_sh - .5 * k, fig.y_chest, fig.y_under, fig.y_belt)])
                p.line(d, 4.8 * k + RIM)
                p.line(d, 4.8 * k - .4, hide)
    on(st, "torso", "webbing", straps, .20)
    _seal(st, fig.y_chest + 7 * k, 5.4)

    def pouches(p):
        y = fig.y_belt + 1 * k
        for a, size in ((-62, 1.1), (-30, .8), (62, 1.1), (-150, 1.0), (150, 1.0)):
            if st.sees(a):
                x = st.at(a, y, 4.6 * k)[0]
                wide, tall = 5.4 * k * size * max(.62, st.view.facing(a)), 13 * k * size
                p.shape(box(x - wide, y, x + wide, y + tall, 1.8 * k), hide, IN * 1.2, (-1.8, 0), LIT)
                p.line(f"M {x - wide},{y + tall * .38} H {x + wide}", IN)
                p.fill(oval(x, y + tall * .38, 1.2 * k), GOLD)
    st.part("tool_pouches", "pelvis", 25.0, pouches)


__all__: list = []
