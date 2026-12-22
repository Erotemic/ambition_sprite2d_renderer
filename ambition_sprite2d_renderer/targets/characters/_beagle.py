"""Draw Charlie's coat and face on the CharacterGen rig."""

from functools import partial

from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.garment import fitted_top
from ...chargen.wear import LAYER
from ...chargen.svgout import SvgFragment

INK = "#302126"
TAN = "#d88a41"
WHITE = "#fff9e9"
BLACK = "#302b33"


def band(ctx, zmap):
    _, shirt = fitted_top(ctx)
    pt = ctx.new()
    top = ctx.fig.y_nb
    height = min(ctx.plan["top_hem"], ctx.fig.y_crotch) - top

    # Wrap two rows of chevrons around the same surface as the shirt.
    def edge(offset):
        points = []
        for i in range(-90, 91, 2):
            angle = i - ctx.view.yaw
            wave = abs((angle + 30) % 60 - 30) / 30
            points.append(
                ctx.p(shirt.point(angle, top + height * (offset + 0.16 * wave)))
            )
        return points

    for offset, width in ((0.46, 0.115), (0.62, 0.036)):
        pt.flat([edge(offset) + edge(offset + width)[::-1]], BLACK)
    if ctx.view.key in ("front", "front_3q", "side"):
        binoculars(ctx, pt, shirt, top, height)
    return [
        Part(
            "field_band",
            "torso",
            zmap["torso"] + LAYER["top"] + 0.01,
            pt.els,
            "Shirt band",
        )
    ]


def binoculars(ctx, pt, shirt, top, height):
    def on_shirt(a, t, out=0):
        return ctx.p(shirt.point(a, top + t * height, out))

    for sign in (-1, 1):
        strap = [ctx.p((sign * 0.14 * ctx.fig.hh, top - 0.24 * ctx.fig.hh, 0))] + [
            on_shirt(sign * (38 - 25 * i / 12), 0.025 + 0.29 * i / 12)
            for i in range(13)
        ]
        pt.line(strap, "#593927", 1.25)
    pt.line([on_shirt(a, 0.34, 3) for a in (-12, 12)], INK, 2.6)
    for angle in (12, -12):

        def barrel(y0, y1, width, color):
            pt.line(
                [on_shirt(angle, y0, 2), on_shirt(angle, y1, 3)],
                color,
                width,
                fixed=True,
            )

        barrel(0.265, 0.422, 5.6, INK)
        barrel(0.29, 0.413, 4.6, "#425958")
        barrel(0.395, 0.42, 4.7, BLACK)
        barrel(0.407, 0.425, 3.4, "#7bb3af")
        barrel(0.28, 0.30, 3.3, "#65736a")
        barrel(0.375, 0.39, 4.4, "#263334")
        barrel(0.416, 0.425, 2.0, "#def4db")


def path(d, fill, stroke=INK, w=3):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def oval(x, y, a, b, fill, stroke="none", w=2):
    return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>'


def ear(x, y, sign):
    art = path(
        "M0 0 C-14 8 -7 29 -9 48 S-5 83 10 82 C30 80 29 51 24 29 Q19 -6 0 0Z", BLACK
    )
    art += path("M-5 51 Q3 65 22 51 Q24 77 10 79 Q-4 80 -5 51Z", "#884833", "none")
    art += path("M2 7 Q14 4 18 30 Q10 15 0 21Z", "#53414a", "none")
    return f'<g transform="translate({x} {y}) scale({sign} 1)">{art}</g>'


def front_ears():
    # The fold turns the broad face of each ear away from the viewer.
    ear = path(
        "M35 18 Q44 11 52 22 C62 36 66 77 58 91 Q53 102 44 97 "
        "C35 92 39 80 39 67 Q41 37 35 26 Q33 21 35 18Z",
        BLACK,
    )
    ear += path(
        "M41 71 Q49 79 60 67 C60 89 53 99 45 94 Q39 90 41 71Z", "#884833", "none"
    )
    ear += path("M37 20 Q49 14 54 42 Q47 31 42 36 Q41 25 37 20Z", "#53414a", "none")
    return ear + f'<g transform="scale(-1 1)">{ear}</g>'


def skull(view):
    front = view == "front"
    side = view == "side"
    art = "" if front or side else ear(30, 19, 1)
    art += path(
        "M-42 52 C-47 13 -24 -2 1 0 Q41 0 43 42 Q44 69 31 80 L-26 85 Q-44 74 -42 52Z",
        TAN,
    )
    if view.startswith("back"):
        return art + oval(0, 40, 39, 39, BLACK) + ear(-34, 18, -1)
    if side:
        art += path(
            "M43 90 L36 106 L30 100 L17 113 L14 105 L0 108 L-18 80 Q3 63 24 59 Q43 55 23 6 Q40 15 43 42 Q47 47 66 50 Q74 54 73 63 Q73 71 69 75",
            WHITE,
        )
    else:
        art += path(
            "M-40 55 Q-22 65 -10 53 C-3 41 -13 15 -6 2 Q0 1 6 2 C13 15 3 41 10 53 Q22 65 40 55 L40 73 L34 87 L27 84 L21 102 L14 97 L4 112 L-1 105 L-14 109 L-18 98 L-27 101 L-39 78Z"
            if front
            else "M-36 62 Q-9 68 12 53 C23 41 7 19 6 2 L16 4 Q27 15 26 41 Q27 51 50 54 Q72 74 46 86 L39 99 L33 96 L24 110 L19 104 L5 113 L2 105 L-10 108 L-13 98 L-23 98Z",
            WHITE,
        )
    art += path(
        "M-30 60 Q0 47 30 60 L30 76 L0 93 L-30 76Z"
        if front
        else "M-29 61 Q-11 60 0 52 Q24 66 34 58 L35 76 L18 95 L-15 90Z",
        WHITE,
        "none",
    )
    art += path(
        "M-28 62 Q-15 80 4 82 L-3 83 L11 98 L-4 93 L-8 98 L-26 84Z", "#dfd6c5", "none"
    )
    if front:
        return art + front_ears()
    return art + ear(-14 if side else -27, 17, -1)


def eye(x, y, s, e, blink=False):
    if blink:
        art = oval(0, 0, 11, 14, TAN) + path("M-8 0 Q0 5 8 0", "none")
    else:
        h = 10 - 4 * e.lid - 3 * e.squint
        u = 1 + 3 * e.gaze[0]
        v = 1 - 4 * e.gaze[1]
        art = oval(0, 0, 8.6, h, WHITE, INK, 2.5)
        art += oval(u, v, 6 * e.pupil, min(h - 1, 7 * e.pupil), "#91471f", INK, 1.4)
        art += oval(u + 0.6, v, 3.8 * e.pupil, min(h - 2, 4.9 * e.pupil), INK) + oval(
            u - 1.7, v - 2, 1.9, 2.1, "white"
        )
    return f'<g transform="translate({x} {y}) scale({s} 1)">{art}</g>'


def brow(x, y, s, e):
    tilt = 13 + 22 * e.brow_inner - 10 * e.brow_outer
    art = path(
        "M-12 3 Q-9 -6 -2 -5 L-3 -8 Q12 -6 12 2 Q9 5 2 2 L-5 5 L-4 2Z", WHITE, INK, 2
    )
    return f'<g transform="translate({x} {y - 16 - 7 * e.brow_raise}) scale({s} 1) rotate({-tilt})">{art}</g>'


def front_muzzle():
    art = path(
        "M0 75 C-11 81 -28 77 -28 70 Q-28 56 0 52 Q28 56 28 70 C28 77 11 81 0 75Z",
        WHITE,
        "#774738",
        1.8,
    )
    for sign in (-1, 1):
        for x, y in ((20, 66), (14, 69), (18, 72)):
            art += oval(sign * x, y, 1.25, 1.25, "#a26b53")
    art += path("M-14 54 C-14 45 14 45 14 54 Q12 65 0 68 Q-12 65 -14 54Z", "#221e25")
    art += oval(-3, 52, 6, 2.4, "#736777")
    return art + path("M0 68 V75", "none")


def oblique_muzzle():
    art = path(
        "M-31 12 Q-33 -1 -12 -6 Q-2 -12 10 -7 Q28 -6 27 10 Q23 20 3 15 Q-18 22 -31 12",
        WHITE,
        "#774738",
        1.8,
    )
    for a, b in ((-22, 6), (-16, 9), (-20, 12), (15, 7), (19, 10)):
        art += oval(a, b, 1.25, 1.25, "#a26b53")
    art += path("M-13 -6 C-13 -15 15 -16 15 -6 Q14 5 2 8 Q-9 6 -13 -6Z", "#221e25")
    art += oval(-3, -8, 6, 2.4, "#736777") + path("M2 8 V15", "none")
    return f'<g transform="translate(26 60)">{art}</g>'


def profile_muzzle():
    # Only the near whisker pad is visible in profile.
    art = path(
        "M32 70 Q31 57 59 53",
        "none",
        "#774738",
        1.8,
    )
    for x, y in ((43, 65), (50, 68), (45, 70)):
        art += oval(x, y, 1.25, 1.25, "#a26b53")
    art += path("M57 54 C57 46 79 43 81 51 Q83 60 71 67 Q60 65 57 54Z", "#221e25")
    art += oval(67, 51, 5.5, 2.4, "#736777")
    art += path("M72 65 Q73 71 69 75", "none")
    return art


def profile_mouth(e):
    corner = 41 - 5 * e.wide + 12 * e.round
    y = 76 - 4 * e.smile
    pad = path(f"M32 70 Q32 {y} {corner} {y}", "none", "#774738", 1.8)
    lip = f"M{corner} {y} Q55 81 69 75"
    chin = path(f"M69 75 Q67 {88 + 12 * e.open} 43 90", WHITE)
    if e.open <= 0.13:
        return chin + pad + path(lip, "none", INK, 2.6)
    depth = 18 * e.open
    opening = path(lip + f" Q55 {81 + depth} {corner} {y}Z", "#571f2b", INK, 2.4)
    # Both lip curves have the same horizontal coordinates.
    tongue = ""
    if depth > 7:
        tongue = oval(
            (corner + 2 * 55 + 69) / 4,
            (y + 2 * 81 + 75) / 4 + 0.30 * depth,
            (69 - corner) * 0.18,
            0.11 * depth,
            "#ed8276",
        )
    return chin + pad + opening + tongue


def mouth(x, e):
    width = 17 + 5 * e.wide - 9 * e.round
    y = 2 - 5 * e.smile
    d = f"M{-width} {y} Q-8 5 0 0 Q7 4 {width} {y}"
    if e.open > 0.13:
        d += f" Q0 {7 + 34 * e.open} {-width} {y}Z"
        art = path(d, "#571f2b", INK, 2.4) + oval(
            0, 3 + 11 * e.open, width * 0.43, 4 * e.open, "#ed8276"
        )
    else:
        art = path(d, "none", INK, 2.6)
    return f'<g transform="translate({x} 75)">{art}</g>'


def head_parts(ctx, parts, joints):
    view = ctx.view.key
    x, y = ctx.cv.xy(joints["neck"])
    scale = ctx.fig.hh * ctx.cv.unit / 100
    tf = f"translate({x} {y}) scale({scale}) translate(0 -94)"
    out = [p for p in parts if p.bone != "head" or p.name == "neck_upper"]

    def add(name, z, xml, active=None):
        channel = name + "_vis" if active is not None else None
        out.append(Part(name, "head", z, [SvgFragment(xml, tf)], name, channel, active))

    add("head", 50, skull(view))
    if view.startswith("back"):
        return out
    eyes = {
        "front": [(-17, 43, 1), (17, 43, -1)],
        "front_3q": [(-3, 43, 1), (33, 42, -0.79)],
        "side": [(21, 43, 1)],
    }[view]
    if view == "side":
        add("muzzle", 54.5, profile_muzzle())
        draw_mouth = profile_mouth
    else:
        front = view == "front"
        add("muzzle", 54.5, front_muzzle() if front else oblique_muzzle())
        draw_mouth = partial(mouth, 0 if front else 26)
    for name, e in face.FACES.items():
        add(
            face.eyes_part(name),
            54.2,
            "".join(eye(*p, e) for p in eyes),
            int(name == "neutral"),
        )
        add(
            face.brows_part(name),
            54.3,
            "".join(brow(*p, e) for p in eyes),
            int(name == "neutral"),
        )
    for name in face.TALKING:
        for vis in face.VISEMES:
            e = face.with_viseme(face.FACES[name], vis)
            add(
                face.mouth_part(name, vis),
                54.6,
                draw_mouth(e),
                int((name, vis) == ("neutral", "rest")),
            )
    add("face_blink", 54.4, "".join(eye(*p, None, True) for p in eyes), 0)
    return out
