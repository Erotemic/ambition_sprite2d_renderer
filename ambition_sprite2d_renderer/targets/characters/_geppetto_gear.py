"""The Court Emissary. The mask and hair have a separate drawing for each view."""

from ...chargen import face
from ...chargen.draw import ITEM_REST_ANGLE, grip_point
from ...chargen.drawkit import Part
from ...chargen.svgout import SvgFragment
from ._band_agents_gear import _circle
from ._clause_gear import _strip

INK = "#18142c"
PLUM = "#382952"
LILAC = "#695184"
PINK = "#ff459a"
BERRY = "#98265f"
ICE = "#42f9ff"
IVORY = "#fff0d7"
SILVER = "#fcf6ff"
SHADE = "#bdaed1"


def path(d, fill="none", stroke=INK, width=1.15):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'


def oval(x, y, w, h, fill, stroke=INK, width=0.85):
    return f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def group(transform, art):
    return f'<g transform="{transform}">{art}</g>'


def part(ctx, anchor, name, bone, z, art, channel=None, default=None):
    x, y = ctx.cv.xy(anchor)
    transform = f"translate({x} {y}) scale({ctx.cv.unit})"
    return Part(
        name,
        bone,
        z,
        [SvgFragment(art, transform)],
        name.replace("_", " "),
        channel,
        default,
    )


def hat():
    crown = path(
        "M-26 -30 Q-23 -36 0 -36 Q24 -36 26 -30 Q24 -24 0 -24 Q-24 -24 -26 -30Z", INK
    )
    crown += oval(0, -30, 24.7, 4.5, BERRY)
    crown += path(
        "M-12 -32 Q-12 -48 -16 -55 Q-15 -59 0 -59 Q15 -59 16 -55 Q12 -47 12 -32 Q0 -29 -12 -32Z",
        PLUM,
    )
    crown += path("M-14 -54 Q-10 -55 -5 -54 L-5 -43 L-11 -43Z", LILAC, "none")
    crown += oval(0, -55, 16, 3.3, "#52466a")
    crown += path("M-14 -56 Q-6 -59 9 -57", "none", SHADE, 0.9)
    crown += path("M-12 -32 L-13 -44 Q-4 -47 13 -42 L12 -33 Q3 -30 -12 -32Z", PINK)
    crown += path(
        "M-12 -40 Q-2 -44 12 -36 M-11 -35 Q-2 -41 12 -39 M-11 -37 L9 -33",
        "none",
        BERRY,
        1.1,
    )
    crown += path("M-12 -42 Q-6 -45 7 -42", "none", "#ffb6db", 0.9)
    crown += path(
        "M-26 -30 Q-23 -35 0 -33 Q21 -34 26 -30 L17 -28 Q0 -30 -17 -28Z", PLUM
    )
    crown += path("M-25 -30 Q0 -34 25 -30", "none", PINK, 1.15)
    # The front arc crosses the spool. Only the crown hides the rear arc.
    def thread(arc, beads):
        line = path(arc, "none", INK, 1.65) + path(arc, "none", ICE, 0.82)
        return line + "".join(oval(x, y, 1.7, 1.7, ICE) for x, y in beads)

    rear = thread("M-34 -41 C-34 -50 34 -50 34 -41", ((-28, -44.8), (24, -45.8)))
    front = thread("M-34 -41 C-34 -32 34 -32 34 -41", ((-23, -35.9), (18, -35.2), (34, -41)))
    return group("rotate(-5 0 -29)", group("translate(0 -3)", rear) + crown + group("translate(0 -3)", front))


def hair(view):
    if view in ("front", "back"):
        locks = path(
            "M0 -33 Q-16 -36 -17 -20 Q-18 -13 -24 -16 Q-22 -9 -15 -10 Q-16 -5 -23 -5 Q-16 2 -9 -4 Q-10 0 -13 2 Q-4 3 0 -5Z",
            SILVER,
        )
        locks += path("M-22 -5 Q-14 -4 -9 -13 L-7 -6 Q-16 0 -22 -5Z", SHADE, "none")
        art = locks + group("scale(-1 1)", locks)
        if view == "back":
            art += path(
                "M-16 -26 Q-21 -12 -10 -6 L-12 -2 Q-4 -3 1 -7 L-1 -2 Q16 -6 16 -26Z",
                SILVER,
            )
            art += path(
                "M-14 -20 Q-14 -11 -6 -10 L-8 -6 Q0 -7 6 -16 L3 -8 Q12 -12 15 -22 Q15 -10 1 -4 L3 -9 Q-2 -6 -10 -4 L-8 -7Z",
                SHADE,
                "none",
            )
        return art
    sweep = path(
        "M14 -27 Q-5 -39 -17 -25 Q-23 -17 -28 -22 Q-26 -14 -18 -15 Q-23 -9 -30 -12 Q-24 -3 -15 -7 Q-18 -2 -23 -2 Q-13 5 -6 -3 L-9 2 Q7 2 13 -12Z",
        SILVER,
    )
    sweep += path(
        "M-26 -10 Q-18 -6 -10 -17 Q-14 -5 -26 -10 M-19 -2 Q-12 0 -5 -9 L-4 -3 Q-11 4 -19 -2",
        SHADE,
        "none",
    )
    if view == "back_3q":
        return group(
            "scale(-1 1)",
            sweep
            + path(
                "M12 -25 Q16 -12 5 -7 L7 -3 Q-1 -4 -4 -9 L-2 -5 Q-11 -6 -15 -15", SILVER
            )
            + path("M10 -20 Q10 -10 0 -9 Q8 -9 10 -13", SHADE, "none"),
        )
    return sweep


def mask(view):
    if view == "front":
        d = "M0 -32 Q-15 -32 -15 -18 Q-15 -7 0 2 Q15 -7 15 -18 Q15 -32 0 -32Z"
        seam = "M0 -31 L0 1"
        shadow = "M-14 -18 Q-12 -6 0 1 L-6 -8Z M14 -18 Q12 -6 0 1 L6 -8Z"
    elif view == "front_3q":
        d = "M-10 -16 Q-10 -32 6 -32 Q20 -32 20 -18 Q21 -9 11 2 Q0 -1 -10 -16Z"
        seam = "M7 -31 Q13 -23 11 1"
        shadow = "M-9 -15 L1 -9 L10 1 Q-3 -5 -9 -15 M19 -18 Q18 -7 12 0 L15 -10Z"
    else:
        d = "M0 -17 Q0 -31 13 -31 Q22 -28 22 -16 L20 1 Q5 -3 0 -17Z"
        seam = "M18 -27 Q22 -19 20 0"
        shadow = "M1 -16 L12 -9 L19 0 Q5 -5 1 -16Z"
    art = (
        path(d, IVORY)
        + path(shadow, "#d9bba7", "none")
        + path(seam, "none", "#765666", 0.62)
    )
    if view != "front":
        x = -10 if view == "front_3q" else 0
        art += group(
            f"translate({x} 0)",
            path(
                "M11 -32 C-3 -31 0 -10 -16 -16 Q-10 -17 -8 -25 Q-5 -34 11 -32Z", SILVER
            ),
        )
        art += oval(x + 1, -12, 2.1, 2.1, PINK)
    else:
        for sign in (-1, 1):
            art += oval(14 * sign, -12, 1.8, 1.8, PINK)
    return art


def eyes(view, mood):
    locations = {
        "front": ((-7.4, -15, 1), (7.4, -15, -1)),
        "front_3q": ((3, -15, 1), (16, -16, -0.65)),
        "side": ((14, -15, 0.75),),
    }
    art = ""
    e = face.FACES.get(mood, face.NEUTRAL)
    for x, y, s in locations[view]:
        socket = path("M-6 -5 Q6 -5 5 4 Q-5 6 -6 -5Z", INK)
        if mood in ("happy", "smug"):
            light = path("M-4 1 Q0 -5 4 1 Q0 -1 -4 1Z", ICE, ICE, 0.65)
        elif mood in ("angry", "determined"):
            light = path("M-4 -2 L4 1 Q-1 5 -4 -2Z", ICE, "none")
        elif mood in ("blink", "pained", "sad"):
            light = path("M-3 -1 Q0 2 3 1", "none", ICE, 1.35)
        elif mood in ("surprised", "afraid"):
            socket = oval(0, 0, 5, 6, INK)
            light = oval(0, 0, 2.6, 4.3, ICE, "none")
        else:
            light = group("rotate(21)", oval(0, 0, 3.75, 2.55, ICE, "none")) + oval(
                -1, -1, 1.35, 0.85, "#eaffff", "none"
            )
        light = group(f"translate({e.gaze[0] * s} {-e.gaze[1]})", light)
        art += group(f"translate({x} {y}) scale({s} 1)", socket + light)
    return art


def head_parts(ctx, parts, joints):
    view = ctx.view.key
    anchor = joints["neck"]

    def add(name, z, art, active=None):
        channel = name + "_vis" if active is not None else None
        parts.append(part(ctx, anchor, name, "head", z, art, channel, active))

    add("head", 50, hair(view))
    if not view.startswith("back"):
        add("ivory_mask", 51, mask(view))
        for name in face.FACES:
            add(face.eyes_part(name), 52, eyes(view, name), int(name == "neutral"))
        add("face_blink", 53, eyes(view, "blink"), 0)
    add("thread_hat", 54, hat())
    return parts


def coat(view):
    # The lining is visible between the legs and the open skirts.
    if view == "side":
        outline = "M-8 11 L10 11 L12 55 Q9 80 -27 119 L-25 95 L-37 104 Q-17 67 -13 47Z"
        edge = "M11 54 Q9 79 -27 119 L-25 95 L-37 104"
    elif view in ("front_3q", "back_3q"):
        outline = (
            "M-14 9 L13 9 Q11 62 19 105 L8 94 L-7 119 L-12 98 L-35 114 Q-15 57 -14 9Z"
        )
        edge = "M19 105 L8 94 L-7 119 L-12 98 L-35 114"
    else:
        outline = (
            "M-17 10 H17 Q12 60 32 113 L14 98 L0 119 L-14 98 L-32 113 Q-12 60 -17 10Z"
        )
        edge = "M32 113 L14 98 L0 119 L-14 98 L-32 113"
    back = view.startswith("back")
    art = path(outline, PLUM if back else "#632455") + path(edge, "none", PINK, 1.7)
    if view == "front_3q":
        # The far flap and its trim pass behind both legs.
        art += path("M16 12 L19 54 L23 104 L12 55Z", PLUM)
        art += path("M16 13 L13 54 L22 102", "none", PINK, 1.6)
    if back:
        art += path("M-14 13 L0 49 L14 13 L0 18Z", LILAC)
        art += path(
            "M-16 60 Q-10 77 0 54 Q10 77 16 60 M-16 65 Q-9 84 0 54 Q9 84 16 65",
            "none",
            ICE,
            0.75,
        )
        art += group("translate(0 52) scale(.72)", spool())
        for sign in (-1, 1):
            art += oval(sign * 16, 60, 1.4, 1.4, ICE) + oval(
                sign * 16, 65, 1.4, 1.4, ICE
            )
    return group("scale(-1 1)", art) if view == "back_3q" else art


def jacket(view):
    if view.startswith("back"):
        return path("M-14 11 L-20 -1 Q0 -5 20 -1 L14 11 Q0 6 -14 11Z", PLUM) + path(
            "M-19 0 Q0 -4 19 0", "none", PINK, 1.5
        )
    front = view == "front"
    side = view == "side"
    x = 0 if front else 15 if side else 10
    art = path(f"M-16 13 Q0 -1 16 13 L15 52 L{x} 66 L-13 52Z", LILAC)
    panel = path("M-18 11 L-8 8 L-6 46 L-3 56 L-30 110 Q-23 81 -14 51Z", PLUM)
    panel += path(
        "M-8 10 L-6 46 L-3 56 L-30 110 L-25 90 L-6 55 L-9 46 L-10 10Z", PINK, "none"
    )
    panel += path("M-15 13 L-9 50 L-21 78 L-13 51Z", "#514072", "none")
    panel += oval(-16, 76, 2, 2, PINK)
    if front:
        art += panel + group("scale(-1 1)", panel)
    elif side:
        art += path("M-10 10 L14 9 Q20 38 12 58 L-31 111 Q-17 75 -11 48Z", PLUM)
        art += path("M14 12 Q20 38 12 58 L-30 109", "none", PINK, 1.7)
    else:
        art += path("M-16 12 L3 8 L6 53 L-34 112 Q-19 66 -15 47Z", PLUM)
        art += path("M3 11 L6 53 L-33 110", "none", PINK, 1.6)
        art += path("M-14 20 L-7 49 L-20 78 L-11 49Z", "#514072", "none")
        art += oval(-15, 75, 2.2, 2.2, PINK)
    tip = "21 4" if side else "18 0"
    collar = path(f"M{x} 24 L-18 0 Q-9 0 {x} 9 Q{x + 6} 1 {tip} L{x + 3} 24Z", INK)
    collar += path(f"M-18 0 L{x - 4} 9 L{x} 24 L{x + 3} 9 L{tip}", "none", PINK, 1.4)
    art += path("M-8 -4 L3 -1 L8 -4 L10 13 L-6 13Z", INK, "none")
    art += collar
    if not side:
        art += path(f"M{x - 4} 55 L{x} 59 L{x + 4} 55 L{x} 63Z", IVORY, "none")
        for y in (37, 45, 53):
            art += oval(x, y, 1.65, 1.65, IVORY)
    return art + group(f"translate({x} 25) scale({0.74 if side else 1} 1)", spool())


def spool():
    art = path("M-4 -5 H4 V5 H-4Z", PINK)
    art += path("M-4 -2 L4 0 L-4 2 L4 4", "none", BERRY, 0.9)
    for y in (-5, 5):
        art += oval(0, y, 5.5, 1.6, IVORY)
    return art


def geppetto_parts(ctx, zmap):
    fig = ctx.fig
    v = ctx.view.key
    anchor = ctx.p(fig.joints["neck"])
    out = [
        part(ctx, anchor, "tails", "torso", 34 if v.startswith("back") else 1, coat(v)),
        part(ctx, anchor, "lapels", "torso", 35, jacket(v)),
    ]
    for depth, side in (("near", "right"), ("far", "left")):
        for joint, bone in (("shoulder", "arm_u"), ("knee", "leg_u")):
            x, y = ctx.p(fig.joints[f"{side}_{joint}"])
            key = f"{depth}_{bone}"
            pt = ctx.new()
            radius = 6 if joint == "shoulder" else 4
            pt.region([_circle(x, y, radius)], PLUM)
            pt.region([_circle(x, y, radius * 0.56)], PINK)
            pt.flat([_circle(x - 0.6, y - 0.9, 0.9)], IVORY)
            knee = joint == "knee"
            out.append(
                Part(
                    "pivot_" + key,
                    f"{depth}_leg_l" if knee else key,
                    zmap[key] + 0.45,
                    pt.els,
                    joint,
                    depth_layer="joint" if knee else None,
                )
            )
        for limb, joint, key in (
            ("elbow", "wrist", "arm_l"),
            ("knee", "ankle", "leg_l"),
        ):
            a = ctx.p(fig.joints[f"{side}_{limb}"])
            b = ctx.p(fig.joints[f"{side}_{joint}"])
            pt = ctx.new()
            start = tuple(0.42 * u + 0.58 * w for u, w in zip(a, b))
            edge = tuple(0.35 * u + 0.65 * w for u, w in zip(a, b))
            pt.region([_strip(start, b, 5.2, 5.8)], PLUM)
            pt.flat([_strip(start, edge, 5.1, 5.2)], PINK)
            for t in (0.35, 0.74):
                x, y = (u * (1 - t) + w * t for u, w in zip(start, b))
                pt.region([_circle(x, y, 1.2)], IVORY)
            bone = f"{depth}_{key}"
            out.append(Part("cuff_" + bone, bone, zmap[bone] + 0.5, pt.els, "Cuff"))
        if not v.startswith("back"):
            foot = f"{depth}_leg_foot"
            ankle = fig.joints[f"{side}_ankle"]
            toe = fig.joints[f"{side}_toe"]
            x, y = ctx.p(tuple(a * 0.56 + b * 0.44 for a, b in zip(ankle, toe)))
            pt = ctx.new()
            pt.line([(x - 4.2, y + 1.5), (x, y - 0.4), (x + 4.2, y + 1.5)], PINK, 1.7)
            out.append(
                Part("piping_" + foot, foot, zmap[foot] + 0.4, pt.els, "Boot piping")
            )
    baton = path("M-7 -1.4 L46 -1 L46 1 L-7 1.4Z", PLUM)
    baton += oval(46, 0, 1.8, 1.8, ICE)
    baton += group("translate(10 0) rotate(90) scale(.76)", spool())
    out.append(
        part(
            ctx,
            ctx.p(grip_point(fig, "right")),
            "baton",
            "near_grip",
            zmap["near_arm_hand"] - 0.2,
            group(f"rotate({-ITEM_REST_ANGLE})", baton),
            "prop.baton",
            1,
        )
    )
    return out
