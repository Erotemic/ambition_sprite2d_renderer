"""The crew of Commodore Thermidor: a lobster and his prawns, on the CharGen body.

They got out of a kitchen, and they took it with them. The captain fights with
an anchor and a crusher claw. The prawns wear pots and pans, and carry carving
forks. Two things tell whose crew they are: a hot shell, and red and white
gingham. ``rival_captain`` and ``rival_deckhand`` publish them.

Head art is in local units: the neck is at (0, 94), the crown is near 0, and
+x is forward. Grip art has +x along the palm (``ability_parts.grip_part``).
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...chargen import face
from ...chargen.ability_parts import grip_part
from ...chargen.drawkit import Part, all_of, shaded_region
from ...chargen.geometry import Loft, RingKey, loft_region
from ...chargen.svgout import FINE, SvgFragment, light, mix, shade
from ...chargen.wear import outer_shell
from ...core.curves import catmull_rom_path

INK = "#2a1626"
CREAM, CHECK = "#fbf3e2", "#d8392f"
GOLD, GOLD_D = "#f0b83c", "#a96f1f"
IRON, IRON_L, IRON_D = "#59617a", "#8d97b0", "#363b52"
COPPER, COPPER_D, STEEL, STEEL_D = "#d9803f", "#8f4a2a", "#c3cbd6", "#7d8798"
WHITE, BEAD = "#fffaf0", "#20141f"


@dataclass(frozen=True)
class Shell:
    """The colours of one skin. ``stripe`` is for a tiger prawn."""
    base: str
    pale: str
    stripe: str = ""

    @property
    def dark(self):
        return shade(self.base, .34)


# ---- small SVG painters ------------------------------------------------------------


def path(d, fill, stroke=INK, w=3.):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def oval(x, y, a, b, fill, stroke="none", w=2., turn=0.):
    spin = f' transform="rotate({turn} {x} {y})"' if turn else ""
    return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"{spin}/>'


def soft(points, closed=True, steps=6):
    pts = catmull_rom_path(points, closed=closed, steps=steps)
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + ("Z" if closed else "")


def whisker(points, root, tip, fill, ink=INK, rim=2.2):
    """A long feeler: thick at its root, a point at its tip."""
    line = catmull_rom_path(points, closed=False, steps=7)
    n = len(line) - 1
    one, two = [], []
    for i, (x, y) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(n, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1.
        r = (root + (tip - root) * (i / n) ** .8) / 2
        one.append((x - dy / m * r, y + dx / m * r))
        two.append((x + dy / m * r, y - dx / m * r))
    ring = one + two[::-1]
    return path("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in ring) + "Z", fill, ink, rim)


# ---- heads --------------------------------------------------------------------------


def eye(x, y, r, e, size=1., blink=False):
    """A round eye on the end of a stalk. The lid is a part of the shell."""
    if blink:
        return oval(x, y, r, r, e, INK, 3.) + path(f"M{x - r * .7} {y + 1} Q{x} {y + r * .5} {x + r * .7} {y + 1}", "none", INK, 2.6)
    art = oval(x, y, r, r, WHITE, INK, 3.)
    px, py = x + r * (.28 + .3 * e.gaze[0]), y + r * (.06 - .3 * e.gaze[1])
    art += oval(px, py, r * .56 * e.pupil * size, r * .62 * e.pupil * size, BEAD)
    return art + oval(px + r * .18, py - r * .26, r * .17, r * .17, WHITE)


def lid(x, y, r, e, colour):
    """The upper lid and the brow together: they give the look of the eye."""
    drop = max(0., .22 + .75 * e.lid + .5 * e.squint - .22 * e.brow_raise)
    tilt = -24. * e.brow_inner - 6.
    if drop <= .03:
        return ""
    cut = r * (-1. + 1.15 * min(1., drop))
    half = math.sqrt(max(.05, r * r - cut * cut))
    d = f"M{-half:.1f} {cut:.1f} A{r} {r} 0 0 1 {half:.1f} {cut:.1f}Z"
    return f'<g transform="translate({x} {y}) rotate({tilt:.1f})">{path(d, colour, INK, 3.4)}</g>'


def mouth(x, y, e, w=13.):
    if e.open < .1:
        return path(f"M{x - w} {y - 3 * e.smile} Q{x} {y + 3 + 4 * e.smile} {x + w * .7} {y - 4 * e.smile}", "none", INK, 3.)
    h = 6 + 20 * e.open
    half = w * (1 + .3 * e.wide - .35 * e.round)
    return path(f"M{x - half} {y} Q{x} {y - 3} {x + half} {y} Q{x + half * .6} {y + h} {x} {y + h} Q{x - half * .6} {y + h} {x - half} {y}Z", "#5a1226", INK, 3.) + \
        oval(x, y + h * .72, half * .5, h * .22, "#ef7f6d")


def face_layers(add, eyes, blinked, lips, lid_colour):
    for name, e in face.FACES.items():
        on = int(name == "neutral")
        add(face.eyes_part(name), 54.2, "".join(eye(x, y, r, e) for x, y, r in eyes), on)
        add(face.brows_part(name), 54.3, "".join(lid(x, y, r, e, lid_colour) for x, y, r in eyes), on)
    for name in face.TALKING:
        for vis in face.VISEMES:
            e = face.with_viseme(face.FACES[name], vis)
            add(face.mouth_part(name, vis), 54.5, mouth(lips[0], lips[1], e, lips[2]), int((name, vis) == ("neutral", "rest")))
    add("face_blink", 54.4, blinked, 0)


def _head(ctx, parts, joints, back, front, eyes, lips, over, lid_colour, size=1.):
    """Put a drawn head in place of the generated one."""
    x, y = ctx.cv.xy(joints["neck"])
    scale = size * ctx.fig.hh * ctx.cv.unit / 100
    tf = f"translate({x} {y}) scale({scale}) translate(0 -94)"
    out = [p for p in parts if p.bone != "head"]

    def add(name, z, xml, on=None):
        out.append(Part(name, "head", z, [SvgFragment(xml, tf)], name, name + "_vis" if on is not None else None, on))
    add("head_back", 28., back)
    add("head", 50., front)
    face_layers(add, eyes, "".join(eye(x, y, r, lid_colour, blink=True) for x, y, r in eyes), lips, lid_colour)
    add("head_over", 58., over)
    return out


def lobster_head(shell, ctx, parts, joints):
    """A blunt shield of shell with a spike of a nose, eyes on stalks, a grand
    moustache made of mouth parts, two feelers that sweep back, and a bicorne."""
    s, tq = shell, ctx.view.key == "front_3q"
    back = whisker([(34, 34), (56, 2), (30, -46), (-46, -62), (-112, -34)], 8, 2, s.dark)
    if tq:
        back = whisker([(40, 34), (74, 6), (96, -34), (84, -78)], 8, 2, s.dark)
    # The far stalk is behind the shell.
    far = (57, 25, 11.) if tq else (50, 25, 10.)
    near = (25, 22, 13.) if not tq else (20, 24, 13.)
    back += whisker([(far[0] - 14, 52), far[:2]], 11, 9, s.base)
    body = path(soft([(-40, 98), (-46, 62), (-36, 24), (-6, 4), (24, 16), (40, 34), (72, 44), (46, 54), (47, 76), (30, 98), (-6, 106)]), s.base, INK, 3.6)
    body += path(soft([(-38, 94), (-43, 62), (-34, 30), (-24, 22), (-26, 60), (-16, 100)]), s.dark, "none")
    body += path(soft([(-2, 14), (18, 20), (34, 36), (18, 34)]), mix(s.base, "#ffd9a8", .38), "none")
    # The seam of the shield, and three spikes behind the nose.
    body += path("M-20 26 Q-4 56 -14 96", "none", s.dark, 3.) + "".join(path(f"M{x} {y} l7 -9 l5 11Z", s.base, INK, 2.4) for x, y in ((36, 36), (48, 40)))
    body += whisker([(near[0] - 8, 50), (near[0] - 2, 38), near[:2]], 14, 12, s.base)
    feeler = whisker([(38, 50), (66, 14), (44, -40), (-30, -78), (-108, -70)], 9, 2.4, s.pale) if not tq else \
        whisker([(14, 56), (-34, 36), (-78, -6), (-92, -62)], 9, 2.4, s.pale)
    # The moustache hangs from under the nose and turns up at its ends.
    tash = path(soft([(38, 60), (62, 62), (78, 78), (92, 72), (86, 92), (66, 94), (48, 80)]), s.pale, INK, 3.) + \
        path(soft([(42, 60), (22, 62), (6, 84), (-12, 80), (-4, 102), (22, 102), (40, 82)]), s.pale, INK, 3.)
    if tq:
        tash = path(soft([(26, 60), (52, 62), (68, 80), (84, 74), (78, 94), (56, 96), (36, 80)]), s.pale, INK, 3.) + \
            path(soft([(30, 60), (8, 62), (-8, 82), (-26, 76), (-18, 98), (8, 102), (28, 82)]), s.pale, INK, 3.)
    hat = path(soft([(-68, 8), (-44, -22), (-10, -48), (26, -34), (54, -8), (62, 10), (30, 2), (-6, -2), (-40, 6)]), "#33294a", INK, 3.6)
    hat += path("M-64 8 Q-40 -14 -6 -14 Q30 -12 58 9", "none", GOLD, 5.) + path(soft([(-30, -14), (-10, -38), (4, -42), (-14, -14)]), "#4c4068", "none")
    # The badge is a small pot lid.
    hat += oval(12, -20, 11, 11, COPPER, INK, 2.6) + oval(12, -20, 6.5, 6.5, light(COPPER, .3), COPPER_D, 1.6) + oval(12, -20, 2.4, 2.4, INK)
    lips = (40, 86, 11) if not tq else (28, 88, 11)
    return _head(ctx, parts, joints, back, body, [far, near], lips, tash + feeler + hat, s.base, 1.34)


HATS = ("saucepan", "frying_pan", "colander")


def pot(kind, tq):
    """The kitchen on a prawn's head."""
    if kind == "frying_pan":
        art = path("M-34 -10 L-104 -28 Q-112 -28 -110 -20 L-36 2Z", INK, INK, 2.) + path("M-44 -8 L-100 -23", "none", IRON_L, 4.)
        return art + path(soft([(-50, 8), (-52, -8), (-34, -20), (6, -24), (42, -18), (52, -4), (48, 10), (4, 4)]), IRON, INK, 3.6) + \
            path(soft([(-40, -6), (-26, -15), (4, -18), (22, -14), (-6, -9)]), IRON_L, "none") + path("M-49 7 Q2 -2 48 9", "none", IRON_D, 4.)
    metal, dark = (COPPER, COPPER_D) if kind == "saucepan" else (STEEL, STEEL_D)
    if kind == "saucepan":
        art = path("M-38 -14 L-96 -4 Q-104 0 -98 7 L-38 -2Z", "#7a4a34", INK, 3.)
        art += path("M-42 10 L-40 -44 Q2 -54 42 -44 L46 10 Q2 0 -42 10Z", metal, INK, 3.6) + path("M-42 10 L-40 -44 Q-32 -47 -24 -48 L-26 5Z", dark, "none")
        return art + path("M16 -44 Q24 -43 28 -42 L30 -4 L18 -6Z", light(metal, .42), "none") + path("M-46 9 Q2 -3 50 9", "none", dark, 6.)
    art = path(soft([(-48, 8), (-46, -16), (-28, -38), (2, -45), (32, -38), (48, -16), (50, 8), (2, 0)]), metal, INK, 3.6)
    art += path(soft([(-46, 4), (-42, -18), (-28, -34), (-18, -36), (-30, -14), (-32, 2)]), dark, "none")
    for x, y in ((-14, -26), (6, -30), (26, -24), (-20, -10), (0, -13), (20, -12), (38, -9)):
        art += oval(x, y, 3.4, 3.4, INK)
    return art + path("M-53 8 Q2 -4 55 8", "none", dark, 7.) + path("M-53 8 Q2 -4 55 8", "none", light(metal, .3), 2.6)


def prawn_head(shell, hat, ctx, parts, joints):
    """A long narrow face, a saw of a nose, big eyes, and feelers that trail."""
    s, tq = shell, ctx.view.key == "front_3q"
    dx = -10 if tq else 0
    far, near = (48 + dx, 27, 12.), (18 + dx, 27, 15.)
    back = whisker([(46 + dx, 54), (92 + dx, 44), (104 + dx, 4), (84 + dx, -34)], 6, 1.8, s.dark)
    body = path(soft([(-32, 98), (-40, 64), (-32, 26), (-6, 6), (24, 10), (44 + dx, 26), (92 + dx, 28), (58 + dx, 42), (52 + dx, 62), (36, 88), (8, 104)]), s.base, INK, 3.4)
    body += path(soft([(-30, 94), (-37, 64), (-29, 32), (-20, 22), (-22, 60), (-12, 98)]), s.dark, "none")
    if s.stripe:
        body += path("M-28 40 Q-12 36 -2 46", "none", s.stripe, 7.) + path("M-32 66 Q-14 60 0 72", "none", s.stripe, 7.) + path("M58 34 L72 32", "none", s.stripe, 6.)
    else:
        body += path(soft([(20, 60), (42 + dx, 56), (36, 76), (14, 84)]), mix(s.base, s.pale, .55), "none")
    # The saw on the nose.
    body += "".join(path(f"M{x + dx} {y} l5 -9 l6 8Z", s.base, INK, 2.2) for x, y in ((52, 27), (66, 27)))
    over = whisker([(48 + dx, 58), (86 + dx, 66), (112 + dx, 40), (104 + dx, 2)], 6.5, 2., s.pale)
    over += whisker([(40 + dx, 76), (54 + dx, 90), (50 + dx, 106)], 6, 2.4, s.pale) + whisker([(28 + dx, 82), (36 + dx, 98), (28 + dx, 110)], 6, 2.4, s.pale)
    return _head(ctx, parts, joints, back, body, [far, near], (36 + dx, 70, 10), over + pot(hat, tq), s.base, 1.22)


# ---- shell on the body ----------------------------------------------------------------


def shell_tail(shell, ctx, zmap, *, size=1., curl=1.):
    """A tail in rings, from under the coat, with a fan at its end."""
    fig = ctx.fig
    H, sec = fig.H * size, fig.torso.section(fig.y_hip)
    root = (0., fig.y_hip - .035 * fig.H, sec.cz - sec.rzb * .55)
    way = [(0., 0.), (-.09, .04), (-.165, .10), (-.215, .165), (-.26 - .02 * curl, .205)]
    pts = catmull_rom_path([ctx.p((0., root[1] + dy * H, root[2] + dz * H)) for dz, dy in way], closed=False, steps=4)
    pt = ctx.new()
    n = len(pts) - 1

    def ring(i, wide):
        a, b = pts[max(0, i - 1)], pts[min(n, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1.
        ux, uy = (dx / m, dy / m) if m > .4 else (0., 1.)
        return pts[i], (ux, uy), (-uy * wide, ux * wide)
    # The fan first, then the rings from the end up, so each covers the next.
    (cx, cy), (ux, uy), (nx, ny) = ring(n, 1.)
    for turn, c in ((-52, shell.dark), (52, shell.dark), (-26, shell.base), (26, shell.base), (0, light(shell.base, .16))):
        a = math.radians(turn)
        vx, vy = ux * math.cos(a) - uy * math.sin(a), ux * math.sin(a) + uy * math.cos(a)
        L, W = .115 * H, .036 * H
        at = lambda t, s, vx=vx, vy=vy: (cx + vx * L * t - vy * W * s, cy + vy * L * t + vx * W * s)
        pt.region([[at(-.1, -.3), at(.45, -.9), at(.9, -.9), at(1.08, 0), at(.9, .9), at(.45, .9), at(-.1, .3)]], c, smooth=True, outline=FINE * 1.3)
    k = 6
    for j in range(k, -1, -1):
        i = round(j * n / k)
        wide = H * (.066 - .032 * j / k)
        (x, y), (ux, uy), (nx, ny) = ring(i, wide)
        L = H * .036
        colour = shell.stripe if shell.stripe and j % 2 else shell.base
        pt.region([[(x - ux * L + nx, y - uy * L + ny), (x + ux * L + nx * 1.06, y + uy * L + ny * 1.06), (x + ux * L * 1.5, y + uy * L * 1.5), (x + ux * L - nx * 1.06, y + uy * L - ny * 1.06),
                     (x - ux * L - nx, y - uy * L - ny)]], colour, outline=FINE * 1.2)
        pt.flat([[(x - ux * L * .7 - nx * .8, y - uy * L * .7 - ny * .8), (x + ux * L * .8 - nx * .84, y + uy * L * .8 - ny * .84), (x + ux * L * .8 - nx * .3, y + uy * L * .8 - ny * .3),
                  (x - ux * L * .7 - nx * .3, y - uy * L * .7 - ny * .3)]], light(colour, .24))
    return [Part("shell_tail", "pelvis", 1.2 if ctx.view.c > -.2 else 39., pt.els, "Tail")]


def gingham(ctx, pt, loft, y0, y1, margin=None, *, step=20., rows=3):
    """Red and white check on a surface: big squares, so that they read small."""
    pt.region(loft_region(ctx.view, loft, y0, y1, margin), CREAM, outline=FINE * 1.3)
    shell, h = loft.shell(.06), (y1 - y0) / rows
    for r in range(rows):
        cell = lambda a, y, r=r: .15 * (step / 2 - abs((a + (step if r % 2 else 0.)) % (2 * step) - step))
        pt.flat(loft_region(ctx.view, shell, y0 + r * h, y0 + (r + 1) * h, all_of(cell, margin) if margin else cell), CHECK)


def neckerchief(ctx, zmap, size=1.):
    """The crew's colours at the neck, with the knot in front."""
    fig = ctx.fig
    hh, y = fig.hh, fig.y_nb
    n = fig.neck.section(y)
    r = .12 * hh * size
    ring = Loft([RingKey(y - .10 * hh, n.rx + r * .7, n.rzf + r * .8, n.rzb + r * .5, n.cl, n.cz), RingKey(y + .04 * hh, n.rx + r * 2., n.rzf + r * 2.2, n.rzb + r * 1.5, n.cl, n.cz),
                 RingKey(y + .20 * hh, n.rx + r * 2.6, n.rzf + r * 2.5, n.rzb + r * 1.9, n.cl, n.cz)])
    pt = ctx.new()
    gingham(ctx, pt, ring, ring.top, ring.bottom, step=22., rows=2)
    c = ring.point(8., y + .16 * hh, .5)
    P = lambda dx, dy: ctx.p((c[0] + dx * hh, c[1] + dy * hh, c[2]))
    for a, colour in ((((0, -.02), (.16, .10), (.12, .28), (.02, .14)), CREAM), (((0, 0), (-.12, .12), (-.06, .26), (.03, .12)), CHECK)):
        pt.region([[P(*q) for q in a]], colour, outline=FINE * 1.2)
    return [Part("neckerchief", "torso", 37., pt.els, "Neckerchief")]


# ---- what they hold -------------------------------------------------------------------


def rgba(c, a=255):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (a,)


def curve(points, closed=True, steps=5):
    return catmull_rom_path(points, closed=closed, steps=steps)


def crusher(shell, opened):
    """The great claw. +x is out of the sleeve. The thumb is above."""
    base, dark, pale = (rgba(c) for c in (shell.base, shell.dark, mix(shell.base, "#ffd9a8", .45)))

    def turn(p, deg, at=(24., -9.)):
        a = math.radians(deg)
        x, y = p[0] - at[0], p[1] - at[1]
        return at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a)

    def paint(k):
        palm = curve([(-3, -6), (8, -15), (24, -17), (34, -10), (44, 0), (60, 1), (66, 6), (58, 16), (40, 22), (18, 20), (2, 10)])
        thumb = [turn(p, -34. if opened else -4.) for p in curve([(16, -12), (24, -24), (40, -28), (56, -22), (66, -8), (62, -5), (50, -9), (36, -8), (28, -5)])]
        teeth = lambda d: [k.oval(d, (x, y), 2.6, 2.6, rgba(CREAM)) for x, y in ((42, 1), (49, 3), (56, 4))]

        def marks(d):
            k.poly(d, curve([(8, -8), (22, -11), (32, -4), (18, -2)]), pale)
            for x, y in ((14, 8), (26, 11), (38, 12)):
                k.oval(d, (x, y), 2.4, 2.4, dark)
        cuff = lambda d: k.oval(d, (-2., 1.), 7.5, 10.5, rgba(shell.pale), k.ink, 1.6)
        return k.piece(("cuff",), cuff) + k.solid(("thumb",), lambda d: k.poly(d, thumb, base), base, outline=1.7, rim=.25, shade=.3) + \
            k.piece(("teeth",), teeth) + k.solid(("palm",), lambda d: k.poly(d, palm, base), base, marks, outline=1.7, rim=.25, shade=.34)
    return paint


def small_claw(shell):
    """The pincer round the haft."""
    base = rgba(shell.base)

    def paint(k):
        palm = lambda d: (k.oval(d, (3., 0.), 6.6, 6.2, base), k.poly(d, curve([(3, -6), (12, -8), (18, -3), (12, -2.4), (8, 0)]), base), k.poly(d, curve([(3, 6), (12, 8), (18, 3), (12, 2.4), (8, 0)]), base))
        return k.solid(("pincer",), palm, base, outline=1.4, rim=.3, shade=.3)
    return paint


ANCHOR_REACH = 70.


def anchor(k):
    """+x is the business end. The grip is on the shank, near the stock."""
    iron, lit, dark = rgba(IRON), rgba(IRON_L), rgba(IRON_D)
    X = ANCHOR_REACH

    def rope(d):
        k.stroke(d, curve([(-26, 0), (-36, 8), (-32, 22), (-40, 32)], False), k.ink, 4.6)
        k.stroke(d, curve([(-26, 0), (-36, 8), (-32, 22), (-40, 32)], False), rgba("#d8b67c"), 2.4)

    def ring(d):
        k.oval(d, (-26, 0), 7.4, 7.4, k.ink)
        k.oval(d, (-26, 0), 5.8, 5.8, lit)
        k.oval(d, (-26, 0), 3.4, 3.4, k.ink)

    def body(d):
        k.poly(d, [(-20, -2.7), (X - 6, -3.6), (X - 6, 3.6), (-20, 2.7)], iron)
        k.poly(d, [(-15, -13), (-9, -13), (-9, 13), (-15, 13)], iron)
        # The arms: one thick bow with a fluke at each end.
        out = curve([(X - 26, -39), (X - 8, -28), (X + 3, -12), (X + 6, 0), (X + 3, 12), (X - 8, 28), (X - 26, 39)], False)
        ins = curve([(X - 25, 33), (X - 14, 23), (X - 7, 11), (X - 5, 0), (X - 7, -11), (X - 14, -23), (X - 25, -33)], False)
        k.poly(d, out + ins, iron)
        for s in (-1, 1):
            k.poly(d, [(X - 40, s * 41), (X - 14, s * 40), (X - 12, s * 26), (X - 24, s * 22)], iron)

    def marks(d):
        k.stroke(d, [(-8, -1.4), (X - 10, -1.6)], lit, 1.6)
        k.oval(d, (X, 0), 3., 3., dark)
        for x in (4, 9, 14, 19):
            k.stroke(d, [(x, -4), (x + 2, 4)], rgba("#d8b67c"), 2.6)
    return k.piece(("rope",), rope) + k.piece(("ring",), ring) + k.solid(("anchor",), body, iron, marks, outline=1.7, rim=.35, shade=.3, light=(1.6, -2.2), dark=(-1.6, 2.4))


FORK_REACH = 70.


def fork(k):
    """A carving fork as long as a prawn. +x is the end with the points."""
    steel, X = rgba(STEEL), FORK_REACH

    def body(d):
        k.poly(d, [(-2, -1.9), (X - 30, -1.9), (X - 30, 1.9), (-2, 1.9)], steel)
        for s in (-1, 1):
            k.poly(d, [(X - 33, 0), (X - 28, s * 8.4), (X - 22, s * 9.2), (X, s * 6.6), (X - 22, s * 4.6), (X - 27, s * 3.)], steel)
        k.poly(d, [(X - 34, -4), (X - 25, -7), (X - 25, 7), (X - 34, 4)], steel)

    def haft(d):
        k.rrect(d, -30., -3.6, 0., 3.6, 3., rgba("#8a4b2c"), k.ink, 1.5)
        for x in (-23, -8):
            k.oval(d, (x, 0), 1.3, 1.3, rgba(GOLD))
    return k.solid(("fork",), body, steel, outline=1.4, rim=.4, shade=.3, light=(1., -1.4), dark=(-1., 1.6)) + k.piece(("haft",), haft)


#: How far a held thing is turned from the palm, so that ``item=`` aims it.
HAFT = -90.


def always(part):
    return replace(part, opacity=None, opacity_default=None)


def bare_hands(ctx, parts):
    """Take away the generated hands: these people have claws."""
    return [p for p in parts if "_hand" not in p.name]


def epaulettes(ctx, zmap):
    fig, out = ctx.fig, []
    for depth, side in (("near", "right"), ("far", "left")):
        x, y, z = fig.joints[f"{side}_shoulder"]
        r = fig.arm_r[0]
        s = -1. if side == "right" else 1.
        c = ctx.p((x + s * r * .5, y - r * .62, z))
        u = r * 1.05
        pt = ctx.new()
        for i in range(-3, 4):
            pt.line([(c[0] + i * u * .3, c[1] + u * .1), (c[0] + i * u * .36, c[1] + u * .95)], INK, FINE * 3.4, fixed=True)
            pt.line([(c[0] + i * u * .3, c[1] + u * .1), (c[0] + i * u * .36, c[1] + u * .9)], GOLD, FINE * 2., fixed=True)
        pt.region([[(c[0] + u * 1.28 * math.cos(t), c[1] + u * .56 * math.sin(t)) for t in (math.tau * i / 20 for i in range(20))]], GOLD, outline=FINE * 1.4)
        pt.flat([[(c[0] - u * .2 + u * .7 * math.cos(t), c[1] - u * .14 + u * .2 * math.sin(t)) for t in (math.tau * i / 16 for i in range(16))]], light(GOLD, .5))
        out.append(Part(f"{depth}_epaulette", f"{depth}_arm_u", zmap[f"{depth}_arm_u"] + .3, pt.els, "Epaulette"))
    return out


def bib(ctx, zmap):
    """A lobster bib, worn as other men wear a medal."""
    fig = ctx.fig
    if ctx.view.c < -.3:
        return []
    shell, T = outer_shell(ctx).shell(1.), fig.T
    y0, y1 = fig.y_nb + .05 * T, fig.y_sh + .50 * T
    pt = ctx.new()
    edge = lambda inset: lambda a, y: .12 * (52. - inset * 7. - abs(a) - 46. * max(0., (y - (y1 - .16 * T)) / (.16 * T)) ** 2)
    pt.region(loft_region(ctx.view, shell, y0, y1, edge(0.)), CREAM, outline=FINE * 1.4)
    pt.flat(loft_region(ctx.view, shell.shell(.05), y1 - .11 * T, y1 - .05 * T, edge(1.4)), CHECK)
    c = shell.point(0., fig.y_sh + .22 * T, .3)
    P = lambda dx, dy: ctx.p((c[0] + dx * T, c[1] + dy * T, c[2]))
    # A small red pot: it is crossed out.
    pt.region([[P(-.08, -.05), P(.08, -.05), P(.07, .07), P(-.07, .07)]], CHECK, outline=FINE)
    pt.line([P(-.11, .10), P(.11, -.09)], INK, FINE * 2.2)
    return [Part("bib", "torso", 36., pt.els, "Bib")]


def claws(shell, haft, ctx, zmap, *, great=0.):
    """The haft in the right claw. ``great`` gives the left arm the crusher."""
    held = grip_part(ctx, zmap, "haft", haft, side="right", angle=HAFT, behind=True)
    # ``slung``: over the shoulder it is in front of the coat and behind the head.
    slung = replace(grip_part(ctx, zmap, "slung", haft, side="right", angle=HAFT, behind=True), z=40., depth_layer="fixed")
    out = [replace(held, opacity_default=1), slung,
           always(grip_part(ctx, zmap, "pincer", small_claw(shell), side="right", offset=(-5., 0.), size=1.1, behind=False))]
    if great:
        shut = grip_part(ctx, zmap, "claw_shut", crusher(shell, False), side="left", offset=(-9., 0.), size=great, behind=False)
        wide = grip_part(ctx, zmap, "claw_open", crusher(shell, True), side="left", offset=(-9., 0.), size=great, behind=False)
        return [*out, replace(shut, opacity_default=1), wide]
    return [*out, always(grip_part(ctx, zmap, "off_pincer", small_claw(shell), side="left", offset=(-5., 0.), size=1.1, behind=False))]


def actor_metadata(character_id, display_name, traits, mass, art, play, bindings, *, brain="patrol_peaceful"):
    return {
        "actor": {"character_id": character_id, "display_name": display_name},
        "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": mass, "traits": traits, "locomotion_hint": "Walk"},
        "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}}, "tags": traits,
        "capabilities": {"interactions": {"talk": True}}, "brain": {"default_preset": brain},
        "authoring_description": art, "gameplay_description": play,
        "animation_bindings": {**{key: {"animation": row, "events": []} for key, row in (
            ("default", "idle"), ("locomotion.walk", "walk"), ("locomotion.run", "run"), ("combat.notice", "notice"), ("combat.hurt", "hurt"), ("combat.death", "death"), ("interaction.talk", "talk"))}, **bindings},
    }


def fall_forward(k, clips, item, back=.02):
    """Down on the face, so that the tail has room: it flops over last.
    ``item`` is the angle at which the weapon comes to rest."""
    hand = k.hand
    reel = k.pose(root=(-.04, -.05, 0.), lean=-20., head=(-18., 0.), rh=hand("right", .50, .20, .3, item=60.), lh=hand("left", .30, .10, .5), rf=k.foot("right", .16), lf=k.foot("left", -.14), face="pained", vis="a")
    fold = k.pose(root=(.04, -.20, 0.), lean=48., head=(20., 0.), rh=hand("right", .62, .30, .2, item=20.), lh=hand("left", .30, .70, .3), rf=k.foot("right", .10), lf=k.foot("left", -.20), face="pained")
    down = k.lying(face_up=False, root=(back, -.4, 0.), rh=hand("right", .10, -.86, .22, item=88. + item), lh=hand("left", .05, -.60, .4), head=(-10., 0.), face="pained", blink=1.)
    clips["death"] = replace(clips["death"], frames=12, ms=85, turn=(), view="side", keys=[(0., reel), (.18, replace(reel, lean=-24.)), (.40, fold), (.58, down), (.68, replace(down, head=(-22., 0.))), (.78, down), (1., down)])
    clips["death_idle"] = replace(clips["death_idle"], turn=(), view="side", keys=[(0., down), (1., down)])
    clips["prone_face_down"] = replace(clips["prone_face_down"], turn=(), view="side", keys=[(0., down), (1., down)])
    clips["prone_face_up"] = replace(clips["prone_face_down"], name="prone_face_up")
    crouch = k.crouch(.2, rh=hand("right", .60, .40, .2, item=40.), face="pained")
    clips["getup"] = replace(clips["getup"], turn=(), view="side", keys=[(0., down), (.5, crouch), (1., k.guard())])
