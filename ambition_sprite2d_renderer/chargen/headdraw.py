"""The head: skull and ears, hair, facial hair, hats, and the face's parts.

The face is not one drawing. Each expression (``face.FACES``) draws its own
eyes and brows, each talking emotion its own mouth per viseme, all as parts on
the head bone switched by opacity channels (``face.face_channels``); the
neutral face shows by default. The eyes, brows and mouth are drawn from an
:class:`~.face.Expression` on the head model's layout (``species``), so a
horse frowns with the same parameters as a person, in every view.

The blink (``face_blink``) is its own part, shown by no row: it is for the
engine to lay over whatever row the body is drawing (Jon, 2026-10-09: an
effect of the body, not a row of the sheet).

The spec's family (``family.FaceStyle``) sets the eyes' size and opening,
the pupil (a coloured iris or a dark dot) and the brows' weight.
"""

from __future__ import annotations

from dataclasses import replace
import math
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .body import Figure
from .drawkit import SIDES, Ctx, Part, all_of, dark_of, insignia, shaded_open_loft, shaded_region, surface_line, visible
from .face import EMOTIONS, TALKING, VISEMES, Expression, brows_part, eyes_part, expression_palette, mouth_part, with_viseme
from .geometry import Loft, Point, RingKey, Run, Vec3, add3, capsule, capsule_band, clip_convex, column_bands, cross3, ellipse3, gauss, hull, interp_knots, lerp, loft_region, norm3, scale3, smoothstep, sub3, runs_to_polygons, View, wrap180
from .family import face_construction, family_of
from .nasal import CartoonNose, NasalForm, tip_roundness
from .spec import EYEWEAR, FACIAL_HAIR_VARIANTS, HELMET_VARIANTS
from .svgout import FINE, INK, Paint, light, luminance, mix, shade, style, simplify

def _anatomical(fig: Figure) -> bool:
    return fig.species == "human" and face_construction(fig.spec) in ("anatomical", "smooth")


# ---- skull and ears ---------------------------------------------------------------------------


def _human_ear(fig: Figure, sgn: float) -> Tuple[List[Vec3], List[Vec3]]:
    s = fig.spec.face
    hh = fig.hh
    smooth = face_construction(fig.spec) == "smooth"
    y = fig.fy(0.535 if not smooth else 0.525)
    p = math.radians((6.0 + 26.0 * s.ear_angle) if not smooth else (2.0 + 20.0 * s.ear_angle))
    base_angle = sgn * (98.0 if not smooth else 103.0)
    base = fig.skull.point(base_angle, y, -0.02 * hh if not smooth else -0.006 * hh)
    u = (sgn * math.sin(p), 0.0, -math.cos(p))
    h = (0.29 if not smooth else 0.255) * hh * s.ears
    w = (0.15 if not smooth else 0.132) * hh * s.ears
    c = add3(base, scale3(u, w * (0.45 if not smooth else 0.30)))
    outer = ellipse3(c, (0.0, 1.0, 0.0), u, h / 2.0, w / 2.0, 16)
    root = [add3(base, (0.0, d, 0.0)) for d in (-h * 0.35, 0.0, h * 0.35)]
    inner = [add3(c, add3(scale3((0.0, 1.0, 0.0), h / 2 * 0.55 * math.cos(t)), scale3(u, w / 2 * 0.5 * math.sin(t))))
             for t in (math.radians(a) for a in range(-110, 120, 25))]
    if _anatomical(fig):
        # A narrower helix, tapered lobule, and C-shaped inner ridge. The
        # ear sits on the same skull attachment instead of a separate oval.
        contour = ((-.34,-.44),(.12,-.53),(.43,-.35),(.46,-.05),
                   (.26,.27),(.03,.48),(-.25,.44),(-.39,.15),(-.43,-.18))
        def ear_point(a, b):
            return add3(c, add3(scale3(u, a*w), (0.0,b*h,0.0)))
        outer = [ear_point(a,b) for a,b in contour]
        inner = [ear_point(a,b) for a,b in ((-.20,-.28),(.13,-.33),(.27,-.18),(.16,.02),(-.06,.14),(.06,.28))]
    point = family_of(fig.spec).face.ear_point
    if point > 0:
        # A tapered outer helix that grows from the real skull attachment.
        # Keep the ear's root and inner ridge in the same 3D plane.
        axis = norm3((sgn * (0.52 + .30 * point), -.22, -.38))
        width = hh * .21 * s.ears
        length = hh * (.13 + .16 * point) * s.ears
        across = norm3((sgn * .14, .96, -.10))
        def ep(t, v):
            return add3(base, add3(scale3(axis, length*t), scale3(across, width*v)))
        outer = [ep(0,-.38),ep(.26,-.53),ep(.68,-.43),ep(1,-.24),
                 ep(.82,.11),ep(.46,.50),ep(.12,.40)]
        inner = [ep(.16,-.19),ep(.48,-.25),ep(.77,-.22),ep(.44,.12),ep(.22,.19)]
    return outer + root, inner



def _smooth_human_ear(fig: Figure, sgn: float) -> Dict[str, List[Vec3]]:
    """Pinna fitted to the skull, with a raised posterior rim and attached lobe.

    The coordinates are posterior and down in the ear's own frame. Size and
    flare remain independent authoring controls. Preserve the tragus notch
    rather than convex-hulling the outline.
    """
    hh, face = fig.hh, fig.spec.face
    height = .265 * hh * face.ears
    center = fig.fy(fig.face.get("ear_f", .525))
    def point(u, v, raised=0.):
        y = center + height * v
        a = sgn * (96. + 26. * u * face.ears)
        offset = hh * (-.012 + (.031 + .042 * face.ear_angle) * smoothstep(-.46, .42, u)
                       + raised * .015)
        return fig.head.point(a, y, offset)
    def path(coords, raised=0.):
        return [point(u, v, raised) for u, v in coords]
    return {
        'outer': path([(-.44,-.28),(-.31,-.43),(-.07,-.50),(.22,-.45),(.42,-.30),
                       (.48,-.09),(.41,.13),(.23,.31),(.05,.46),(-.16,.45),
                       (-.32,.31),(-.32,.18),(-.44,.08),(-.36,-.04),(-.47,-.17)]),
        'concha': path([(-.26,-.15),(-.10,-.33),(.15,-.34),(.30,-.20),(.27,.02),
                        (.10,.19),(-.04,.27),(-.20,.18),(-.13,.04),(-.28,-.01)], -.35),
        'helix': path([(-.30,-.27),(-.13,-.41),(.12,-.40),(.32,-.26),(.36,-.07),
                       (.25,.11),(.13,.22)], .3),
        'antihelix': path([(-.04,.23),(.04,.04),(.14,-.09),(.10,-.21),(-.02,-.29)], .1),
        'fork': path([(.14,-.09),(.23,-.19)], .1),
        'tragus': path([(-.37,-.09),(-.21,-.03),(-.28,.11)], .3),
        'canal': path([(-.18,-.035),(-.05,-.025),(-.06,.065),(-.18,.095)], -.2),
    }


def _paint_smooth_ear(ctx: Ctx, pt: Paint, ear: Dict[str, List[Vec3]], skin: str, near: bool) -> None:
    def p(key):
        return [ctx.p(q) for q in ear[key]]
    outer = p('outer')
    if not near:
        pt.region([outer], shade(skin,.10), outline=.24, smooth=True)
        return
    # Leave the anterior attachment uninked; the rim and lobe, not the
    # buried root, receive a contour.
    pt.flat([outer], skin, smooth=True)
    pt.line(outer[:12], shade(skin,.58), .31, fixed=True)
    pt.flat([p('concha')], mix(shade(skin,.22), '#a86655', .12), smooth=True)
    pt.line(p('helix'), light(skin,.18), .23, fixed=True)
    pt.line(p('antihelix'), mix(skin,shade(skin,.42),.62), .25, fixed=True)
    pt.line(p('fork'), shade(skin,.24), .16, fixed=True)
    pt.flat([p('canal')], shade(skin,.48), smooth=True)
    pt.line(p('tragus'), light(skin,.15), .25, fixed=True)


def _leaf(base: Vec3, axis: Vec3, across: Vec3, length: float, width: float, n: int = 9, droop: Vec3 = (0.0, 0.0, 0.0)) -> List[Vec3]:
    """A leaf (an animal's ear) from ``base`` along ``axis``, ``width`` across
    in the direction ``across``; ``droop`` bends the tip."""
    pts = []
    for side in (1.0, -1.0):
        for i in range(n + 1):
            s = i / n if side > 0 else 1.0 - i / n
            w = width * 0.5 * math.sin(math.pi * min(1.0, s * 1.08)) ** 0.75 * (1.0 - 0.35 * s)
            c = add3(add3(base, scale3(axis, length * s)), scale3(droop, s * s))
            pts.append(add3(c, scale3(across, side * w)))
    return pts


def _triangle(base: Vec3, axis: Vec3, across: Vec3, length: float, width: float, n: int = 5) -> List[Vec3]:
    """A pointed ear, widest at its root, with sides that bow out a little."""
    pts = []
    for side in (1.0, -1.0):
        for i in range(n + 1):
            s = i / n if side > 0 else 1.0 - i / n
            w = width * 0.5 * ((1.0 - s) + 0.35 * s * (1.0 - s))
            pts.append(add3(add3(base, scale3(axis, length * s)), scale3(across, side * w)))
    return pts


def _brow_of_coat(coat: str) -> str:
    """An animal's brow: darker than a light coat, lighter than a dark one,
    so it reads against the head either way."""
    h = coat.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return shade(coat, 0.5) if lum > 110 else mix(coat, "#f0e2cc", 0.5)


def _cupped(leaf: List[Vec3], normal: Vec3, depth: float) -> List[Vec3]:
    """A leaf with the back of its cup: the same outline pushed back along
    ``normal`` (drawn as one hull, so the ear has body in every view)."""
    back = scale3(norm3(normal), -depth)
    return list(leaf) + [add3(q, back) for q in leaf[1:-1]]


def _animal_ears(fig: Figure, kind: str, sgn: float) -> Tuple[List[Vec3], List[Vec3], float]:
    """Outer and inner ear points, and the angle the ear faces (to decide
    whether it is in front of the skull)."""
    hh = fig.hh
    sk = fig.skull
    if kind == "horse":
        base = sk.point(sgn * 32.0, fig.fy(0.07), -0.01 * hh)
        axis = norm3((sgn * 0.22, -1.0, 0.08))
        # The ear's cup opens forward and out, so it reads in every view
        # (a flat ear facing the front is a line from the side).
        across = norm3((1.0, 0.18 * sgn, -sgn * 0.62))
        outer = _cupped(_leaf(base, axis, across, 0.34 * hh, 0.15 * hh), (sgn * 0.53, 0.0, 0.85), 0.07 * hh)
        inner = _leaf(add3(base, (sgn * 0.012 * hh, -0.03 * hh, 0.014 * hh)), axis, across, 0.26 * hh, 0.08 * hh)
        return outer, inner, sgn * 40.0
    if kind in ("dog_floppy", "dog_pointed"):
        h = fig.spec.head
        ln, fold, st = h.ear_length, h.ear_fold, h.ear_set - 0.5
    if kind == "dog_floppy":
        # A leather flap from the top of the skull, folded over and hanging
        # past the cheek; its front edge turned out so it reads from the front.
        # Folded (a button ear), the flap turns forward over the ear's
        # opening and its tip drops, so it is shorter and sits higher.
        base = sk.point(sgn * (70.0 + 24.0 * st), fig.fy(0.11 + 0.1 * st), 0.0)
        axis = norm3((sgn * 0.4, 1.0 - 0.45 * fold, -0.12 + 0.85 * fold))
        across = norm3((sgn * (0.45 - 1.01 * fold), -0.28 * fold, 1.0 - 0.49 * fold))
        droop = (-sgn * 0.1 * hh * ln, 0.12 * hh * fold, -0.03 * hh)
        outer = _cupped(_leaf(base, axis, across, 0.56 * hh * ln * (1.0 - 0.4 * fold), 0.3 * hh * (0.75 + 0.25 * ln), droop=droop),
                        (sgn * 1.0, -0.2, -0.45), 0.05 * hh)
        return outer, [], sgn * 90.0
    if kind == "dog_pointed":
        # Set low, the ears spread to the sides; folded, the tip tips over
        # forward and down (a collie's), so a pointed ear need not read as a fox's.
        base = sk.point(sgn * (42.0 + 24.0 * st), fig.fy(0.08 + 0.06 * st), 0.0)
        axis = norm3((sgn * (0.45 + 0.5 * st), -1.0, 0.05))
        across = norm3((1.0, 0.3 * sgn, -sgn * 0.5))
        droop = (0.0, 0.17 * hh * fold * ln, 0.13 * hh * fold * ln)
        w = 0.2 * hh * (0.6 + 0.4 * ln)
        outer = _cupped(_leaf(base, axis, across, 0.32 * hh * ln, w, droop=droop), (sgn * 0.45, 0.0, 0.9), 0.07 * hh)
        # The inner ear is the lower two thirds of the leaf: it bends by that part of the droop.
        inner = _leaf(add3(base, (0.0, -0.02 * hh, 0.012 * hh)), axis, across, 0.22 * hh * ln, 0.5 * w, droop=scale3(droop, 0.47))
        return outer, inner, sgn * 40.0
    if kind == "cat":
        size = fig.spec.head.ear_size
        base = sk.point(sgn * 56.0, fig.fy(0.14), 0.0)
        axis = norm3((sgn * 0.36, -1.0, 0.06))
        across = norm3((1.0, 0.42 * sgn, -sgn * 0.55))
        base = add3(base, scale3(axis, -0.07 * hh))
        outer = _cupped(_triangle(base, axis, across, 0.45 * hh * size, 0.34 * hh * size), (sgn * 0.45, 0.0, 0.9), 0.07 * hh * size)
        inner = _triangle(add3(base, scale3(axis, 0.07 * hh * size)), axis, across, 0.3 * hh * size, 0.18 * hh * size)
        return outer, inner, sgn * 40.0
    if kind in ("rabbit", "rabbit_lop"):
        # Long ears from the crown: upright, a little apart and raked back;
        # lopped, they turn out and hang down beside the face.
        h = fig.spec.head
        ln, lop = h.ear_length, h.ear_lop
        # Under the half, the lop only leans the ears apart.
        if lop < 0.5:
            lop *= 0.3
        base = sk.point(sgn * (36.0 + 30.0 * lop), fig.fy(0.05 + 0.07 * lop), 0.0)
        axis = norm3(add3(scale3((sgn * 0.16, -1.0, -0.14), 1.0 - lop), scale3((sgn * 0.42, 1.0, 0.12), lop)))
        across = norm3((1.0, 0.2 * sgn, -sgn * 0.5)) if lop < 0.5 else norm3((sgn * 0.2, 0.0, 1.0))
        droop = (0.0, 0.0, -0.05 * hh * (1.0 - lop))
        w = 0.27 * hh * (0.8 + 0.2 * ln)
        cup = (sgn * 0.42, 0.0, 0.9) if lop < 0.5 else (sgn * 1.0, 0.0, 0.1)
        outer = _cupped(_leaf(base, axis, across, 0.82 * hh * ln, w, droop=droop), cup, 0.06 * hh)
        inner = _leaf(add3(base, scale3(axis, 0.04 * hh)), axis, across, 0.66 * hh * ln, 0.5 * w, droop=scale3(droop, 0.6))
        return outer, inner, sgn * (40.0 + 50.0 * lop)
    if kind == "round":
        # A bear's: small and round, high at the corners of the skull.
        size = fig.spec.head.ear_size
        base = sk.point(sgn * 46.0, fig.fy(0.1), -0.02 * hh)
        axis = norm3((sgn * 0.55, -1.0, 0.0))
        across = norm3((1.0, 0.4 * sgn, -sgn * 0.3))
        outer = _cupped(_leaf(base, axis, across, 0.15 * hh * size, 0.2 * hh * size, n=6), (sgn * 0.3, 0.0, 0.95), 0.05 * hh * size)
        inner = _leaf(add3(base, (0.0, -0.01 * hh, 0.012 * hh)), axis, across, 0.09 * hh * size, 0.1 * hh * size, n=6)
        return outer, inner, sgn * 40.0
    if kind == "ram":
        # Held out sideways from under the horns, a little down, their flat
        # faces forward.
        base = sk.point(sgn * 86.0, fig.fy(0.3), 0.0)
        axis = norm3((sgn * 1.0, 0.3, -0.1))
        across = norm3((0.0, 1.0, 0.3))
        outer = _cupped(_leaf(base, axis, across, 0.28 * hh, 0.13 * hh, n=7), (0.0, -0.3, 1.0), 0.03 * hh)
        inner = _leaf(add3(base, scale3(axis, 0.03 * hh)), axis, across, 0.2 * hh, 0.06 * hh, n=7)
        return outer, inner, sgn * 70.0
    if kind == "tufts":
        # An owl's feather tufts: narrow points up and out from the brow.
        t = fig.spec.head.ear_tufts
        base = sk.point(sgn * 44.0, fig.fy(0.13), 0.0)
        axis = norm3((sgn * 0.75, -1.0, -0.05))
        across = norm3((1.0, 0.75 * sgn, -sgn * 0.5))
        base = add3(base, scale3(axis, -0.06 * hh))
        outer = _cupped(_triangle(base, axis, across, 0.36 * hh * t, 0.22 * hh), (sgn * 0.3, 0.0, 0.95), 0.04 * hh)
        inner = _triangle(add3(base, scale3(axis, 0.06 * hh)), axis, across, 0.26 * hh * t, 0.11 * hh)
        return outer, inner, sgn * 30.0
    if kind == "flap":
        # A small rolled flap low behind the eye, laid back along the head.
        base = sk.point(sgn * 102.0, fig.fy(0.4), 0.0)
        axis = norm3((sgn * 0.3, 0.3, -1.0))
        across = norm3((0.0, 1.0, 0.3))
        outer = _cupped(_leaf(base, axis, across, 0.13 * hh, 0.07 * hh, n=6), (sgn * 1.0, 0.0, 0.0), 0.025 * hh)
        return outer, [], sgn * 100.0
    return [], [], 0.0


def coat_colors(ctx: Ctx) -> Tuple[str, str]:
    """The head's skin and its muzzle's colour."""
    sp = ctx.fig.species
    skin = ctx.skin
    if sp == "horse":
        return skin, mix(skin, "#241a18", 0.35)
    if sp in ("dog", "cat"):
        return skin, mix(skin, "#f4eadb", 0.45)
    if sp == "sea_lion":
        return skin, mix(skin, "#e2d4bc", 0.2)
    if sp == "walrus":
        return skin, skin
    if sp == "alligator":
        # A pale cream underside of the jaw and the throat.
        return skin, mix(skin, "#ece2bf", 0.82)
    if sp == "rabbit":
        return skin, mix(skin, "#f6f0e6", 0.5)
    if sp == "bear":
        return skin, mix(skin, "#d6b48a", 0.45)
    if sp == "ram":
        return skin, mix(skin, "#f2e8da", 0.25)
    return skin, skin


def sheen_colors(coat: str, strength: float = 1.0) -> Tuple[str, str]:
    """A pigeon's neck: iridescent green over purple, on its coat."""
    return mix(coat, "#3f9a6a", min(0.85, 0.4 * strength)), mix(coat, "#8a4f9a", min(0.8, 0.36 * strength))


#: A white blaze, and the bare skin of a pigeon's eye ring.
BLAZE = "#f6f2ea"
EYE_RING = "#d9c6bc"


def marking_color(ctx: Ctx) -> str:
    """A dog's marking colour: its hair colour, or, when the two are too alike
    to tell apart, a dark shade of a light coat or a light tone of a dark one."""
    skin, hair = ctx.skin, ctx.hair
    if abs(luminance(hair) - luminance(skin)) >= 0.2:
        return hair
    return shade(skin, 0.55) if luminance(skin) > 0.3 else mix(skin, "#e8dcc6", 0.6)


def _marking(ctx: Ctx, pt: Paint, mark: str) -> None:
    """A dog's coat marking (``spec.MARKINGS``) on the head; the saddle's
    run down the back of the neck is drawn with the neck."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    lay = fig.face
    model = fig.model
    kind = fig.spec.head.marking

    def f_of(y: float) -> float:
        return (y - fig.crown) / hh

    if kind == "mask":
        mf, ef, ea = model.muzzle_f, lay["eye_f"], lay["eye_alpha"]

        def m(a: float, y: float) -> float:
            f, al = f_of(y), wrap180(a)
            muzzle = min(f - mf, (model.muzzle_alpha - abs(al)) * 0.01)
            eyes = max(1.0 - ((al - s * ea) / 24.0) ** 2 - ((f - ef - 0.01) / 0.09) ** 2 for s in (-1.0, 1.0)) * 0.08
            return max(muzzle, eyes)

        # A little of the coat in it, so the dark nose and the mouth still read on it.
        pt.flat(loft_region(ctx.view, hd.shell(0.02), fig.fy(lay["brow_f"]), hd.bottom, m), mix(mark, ctx.skin, 0.3))
    elif kind == "blaze":

        def m(a: float, y: float) -> float:
            f = f_of(y)
            w = 5.0 + 7.0 * smoothstep(0.14, 0.42, f) + 22.0 * smoothstep(0.44, 0.6, f)
            return min(f - 0.14, lay["mouth_f"] + 0.03 - f, (w - abs(wrap180(a))) * 0.01)

        pt.flat(loft_region(ctx.view, hd.shell(0.02), fig.fy(0.14), hd.bottom, m), BLAZE)
    elif kind == "saddle":

        def m(a: float, y: float) -> float:
            # A cap at the crown that widens to the whole back of the head.
            f = f_of(y)
            return (abs(wrap180(a)) - (20.0 + 85.0 * smoothstep(0.0, 0.32, f))) * 0.01

        pt.flat(loft_region(ctx.view, hd.shell(0.02), hd.top, hd.bottom, m), mark)


def _face_mark(ctx: Ctx, pt: Paint) -> None:
    """A horse's white face marking (``spec.FACE_MARKS``) down the front of
    the face. The same on both sides."""
    fig = ctx.fig
    kind = fig.spec.head.face_mark
    if kind == "none" or fig.species != "horse":
        return
    hd, hh, lay = fig.head, fig.hh, fig.face
    brow, eye, tip, mouth = lay["brow_f"], lay["eye_f"], lay["nose_tip_f"], lay["mouth_f"]

    def f_of(y: float) -> float:
        return (y - fig.crown) / hh

    if kind == "star":
        # A diamond on the forehead, level with the eyes' tops.
        c = (brow + eye) / 2.0

        def m(a: float, y: float) -> float:
            return 1.0 - abs(wrap180(a)) / 9.0 - abs(f_of(y) - c) / 0.05

        top, bottom = c - 0.05, c + 0.05
    elif kind == "strip":
        # A narrow band from between the eyes down to above the nostrils.

        def m(a: float, y: float) -> float:
            f = f_of(y)
            return min((4.0 - abs(wrap180(a))) * 0.01, f - eye, tip - 0.06 - f)

        top, bottom = eye, tip - 0.06
    elif kind == "blaze":
        # Broad over the forehead, narrowing down the face, widening over the nose.

        def m(a: float, y: float) -> float:
            f = f_of(y)
            w = 11.0 - 5.0 * smoothstep(brow, (brow + tip) / 2.0, f) + 10.0 * smoothstep(tip - 0.1, tip, f)
            return min((w - abs(wrap180(a))) * 0.01, f - (brow - 0.06), mouth - 0.02 - f)

        top, bottom = brow - 0.06, mouth - 0.02
    else:  # snip
        # A small patch between the nostrils.

        def m(a: float, y: float) -> float:
            return 1.0 - abs(wrap180(a)) / 8.0 - abs(f_of(y) - tip - 0.02) / 0.035

        top, bottom = tip - 0.015, tip + 0.055
    pt.flat(loft_region(ctx.view, hd.shell(0.02), fig.fy(top), fig.fy(bottom), m), BLAZE)


def _tabby_stripes(ctx: Ctx, pt: Paint) -> None:
    """A tabby cat's stripes: the M on the brow (three bars up from the brow)
    and two bars on each cheek, in a dark shade of the coat, as strong as
    ``head.stripes``. The same on both sides."""
    fig = ctx.fig
    strength = fig.spec.head.stripes
    if not strength or fig.species != "cat":
        return
    hd, hh, lay = fig.head, fig.hh, fig.face
    color = mix(ctx.skin, shade(ctx.skin, 0.45), 0.35 + 0.65 * strength)
    brow = lay["brow_f"]

    def f_of(y: float) -> float:
        return (y - fig.crown) / hh

    def brow_m(a: float, y: float) -> float:
        f, al = f_of(y), wrap180(a)
        bars = max(2.4 - abs(al - c) for c in (-12.0, 0.0, 12.0)) * 0.01
        return min(bars, f - 0.08, brow - 0.03 - f)

    def cheek_m(a: float, y: float) -> float:
        f, al = f_of(y), abs(wrap180(a))
        bars = max(0.018 - abs(f - c - 0.03 * (al - 50.0) / 50.0) for c in (0.56, 0.64))
        return min(bars, (al - 44.0) * 0.01, (104.0 - al) * 0.01)

    pt.flat(loft_region(ctx.view, hd.shell(0.02), fig.fy(0.08), fig.fy(brow), brow_m), color)
    pt.flat(loft_region(ctx.view, hd.shell(0.02), fig.fy(0.52), fig.fy(0.72), cheek_m), color)


#: Feather colors are mixed with the selected coat, not an opaque face mask.
FINCH_CAP = "#40332e"
FINCH_RED = "#a34742"


def _finch_fields(ctx: Ctx, a: float, f: float) -> Tuple[float, float, float]:
    a = abs(wrap180(a))
    # A scalloped, swept nape; avoid the old straight hairline.
    cap_edge = .24 + .18 * smoothstep(35., 150., a) + .018 * math.cos(math.radians(a*9))
    # Retreat mainly at the forehead; the temporal and nape pigment remains.
    recession = ctx.fig.spec.head.crown_recession
    cap_edge -= .16 * recession * (1. - smoothstep(12.,100.,a))
    crown = (cap_edge-f) * 4.
    # Scarlet forehead and bib separated by pale auricular feathers.
    forehead = 1. - ((a / 69.)**2 + ((f-.17)/.36)**2)
    bib = 1. - ((a / 68.)**2 + ((f-.68)/.30)**2)
    red = max(forehead, bib) + .035*math.cos(math.radians(a*13 + f*460))
    # Sweep the cheek toward the nape rather than a circular spot.
    cheek = 1. - (((a-86.-37.*(f-.59))/57.)**2 + ((f-.60)/.205)**2)
    cheek += .07*math.sin(math.radians(a*11.+f*620.))
    return crown, red, cheek


def _finch_coat_at(ctx: Ctx, a: float, f: float) -> str:
    """Pigment of the local plumage, including eyelid cover colors."""
    c, r, k = _finch_fields(ctx, a, f)
    cap = ctx.fig.face.get("cap", 0.0)
    patch = ctx.fig.face.get("face_patch", 0.0)
    skin = ctx.skin
    crown_color = ctx.fig.spec.head.crown_color or FINCH_CAP
    base = mix(skin, crown_color, .67*cap) if c > 0 else skin
    if patch > 0. and r > -.05:
        base = mix(skin, FINCH_RED, (.83 if r > .27 else .43)*patch)
    if c > 0 and ctx.fig.spec.head.crown_color:
        base = mix(skin, crown_color, .90*cap)
    if k > -.20:
        base = light(skin, .21 if k > .58 else .15 if k > .18 else .075)
    return base


def _finch_plumage(ctx: Ctx, pt: Paint) -> None:
    """Project feather fields on the same skull in every view.

    The crown, lores, auricular coverts and throat have separate feather
    flows. The color controls tint the fields, without changing their shape
    or imposing markings on unmarked finches.
    """
    fig = ctx.fig
    if fig.species != "finch":
        return
    hd, hh, lay = fig.head, fig.hh, fig.face
    cap, patch = lay.get("cap", 0.0), lay.get("face_patch", 0.0)
    skin = ctx.skin
    shell = hd.shell(0.018)

    def paint_region(index, color, level=0.):
        def margin(a, y):
            return _finch_fields(ctx, a, (y-fig.crown)/hh)[index]-level
        pt.flat(loft_region(ctx.view, shell, hd.top, hd.bottom, margin), color)

    if cap > 0. and not fig.spec.head.crown_color:
        paint_region(0, mix(skin, FINCH_CAP, .67*cap))
    if patch > 0.:
        paint_region(1, mix(skin, FINCH_RED, .43*patch), -.05)
        paint_region(1, mix(skin, FINCH_RED, .83*patch), .27)
    if fig.spec.head.crown_color and cap > 0.:
        # Blend the chosen crown over the forehead pigment, not a second
        # opaque hair cap. A single soft crown tone connects the swept feathers.
        crown_color = mix(skin, fig.spec.head.crown_color, .90*cap)
        paint_region(0, crown_color)
        if fig.spec.head.crown_sweep > 0.:
            # Pigment must follow the volume of the upper skull. The usual
            # base-head cel bands would otherwise be painted over by the cap.
            def cap_margin(a,y):
                return _finch_fields(ctx,a,(y-fig.crown)/hh)[0]
            pt.flat(column_bands(ctx.view,shell,hd.top,fig.fy(.44),cap_margin,
                                 side="left",frac=.24,cap=.22*hh),shade(crown_color,.21))
            pt.flat(column_bands(ctx.view,shell,hd.top,fig.fy(.40),cap_margin,
                                 side="right",frac=.16,cap=.11*hh,y_to=.84),light(crown_color,.11))
    paint_region(2, light(skin, .075), -.20)
    paint_region(2, light(skin, .15), .18)
    paint_region(2, light(skin, .21), .58)

    detail = fig.spec.head.feather_detail
    if detail <= 0.:
        return
    # Short, tapered coverts following the growth direction. Use the same
    # angular locations at every yaw, with a staggered deterministic pattern.
    for row, f in enumerate((.105,.195,.285,.40,.52,.65,.78,.89)):
        for a in range(9+(row%2)*9, 174, 19):
            # Paired locations give a symmetric animal; slight changes of
            # length and angle avoid a mechanically tiled texture.
            noise = math.sin(math.radians(13*a+97*row))
            ff = f+.018*noise
            aa = a+4.*math.cos(math.radians(17*a+37*row))
            if abs(aa-lay["eye_alpha"]) < 21 and .29 < ff < .51:
                continue
            if aa < 25 and .36 < ff < .68:
                continue
            length = (.073 if ff < .44 else .12) * (1.+.18*noise)
            drift = min(178.-aa, (16. if ff < .44 else 21. if ff < .76 else 7.) * (1.-.72*smoothstep(125.,175.,aa)))
            for sign in (-1.,1.):
                points = [(sign*aa,fig.fy(ff)),
                          (sign*(aa+drift*.42),fig.fy(ff+length*.37)),
                          (sign*(aa+drift),fig.fy(min(.985,ff+length)))]
                c = _finch_coat_at(ctx,aa,ff)
                for run in surface_line(ctx, hd, points, out=.035, thresh=.23):
                    _tapered_contour(pt, run, shade(c,.11*detail), .017*hh, root=.05, tip=.02)
                if ctx.view.facing(sign*aa) > .43:
                    # A short adjoining lighter edge suggests an overlapping
                    # feather rather than a random scratch in the plumage.
                    q = [(a+sign*4.5,y-.012*hh) for a,y in points]
                    for run in surface_line(ctx,hd,q,out=.04,thresh=.25):
                        _tapered_contour(pt,run,light(c,.085*detail),.019*hh,root=.02,tip=.02)


def _finch_feather(ctx: Ctx, pt: Paint, sections: Sequence[Tuple[Vec3, Vec3, Vec3]],
                   color: str) -> None:
    """Curved contour feather: the embedded root blends into the crown,
    the raised rachis divides the rounded vanes, and the tip lifts free.
    """
    upper, ridge, lower = [[ctx.p(q[i]) for q in sections] for i in range(3)]
    shape = upper + lower[-2:0:-1]
    pt.region([shape],color,smooth=True,outline=FINE*.92)
    # Match the existing cel lighting. A broad occlusion shade tapers
    # toward the root, and a small, softer highlight follows the ridge.
    dx=lower[2][0]-upper[2][0]
    dy=lower[2][1]-upper[2][1]
    dark,lit=(lower,upper) if dy-.45*dx>=0. else (upper,lower)
    def band(edge,amount):
        return [(lerp(x,u,amount),lerp(y,v,amount)) for (x,y),(u,v) in zip(edge,ridge)]
    shade_edge=band(dark,.48)
    pt.flat([shade_edge+dark[-2:0:-1]],shade(color,.20),smooth=True)
    shine=band(lit,.48)
    inset=band(lit,.82)
    pt.flat([shine+inset[-2:0:-1]],light(color,.13),smooth=True)
    for i in (1,2):
        # Small oblique vane marks, tapered into the neighboring plumage.
        u,v=ridge[i],lit[i+1]
        _tapered_contour(pt,[u,(lerp(u[0],v[0],.40),lerp(u[1],v[1],.54)),v],
                         light(color,.105),.012*ctx.fig.hh,root=.04,tip=.02)


def _finch_crown_feathers(ctx: Ctx, pt: Paint, *, foreground: bool) -> None:
    """The swept crown has free silhouette tips and surface coverts.

    Do not paint the free feathers as plates over the skull. Their roots
    are buried under the head, and the visible vanes are a continuous
    feather field on its curved upper surface. This also keeps the rear
    view from acquiring long, floating horizontal "brows".
    """
    fig = ctx.fig
    strength = fig.spec.head.crown_sweep
    if fig.species != "finch" or strength <= 0.:
        return
    hh,hd=fig.hh,fig.head
    crown=fig.spec.head.crown_color or mix(ctx.skin,FINCH_CAP,.42*fig.spec.head.cap)
    crown=mix(ctx.skin,crown,.90*max(fig.spec.head.cap,.65))
    if not foreground:
        blades=[]
        # The free tips of three layered coverts, with their broad roots
        # hidden in the skull. Longer upper feather, shorter nape tips.
        for sign in (-1.,1.):
            for i,(f,a,ext) in enumerate(((.270,119.,.095),(.154,94.,.143),(.045,71.,.174))):
                def at(angle,frac,out=0.):
                    return hd.point(sign*angle,fig.fy(max(-.045*strength,frac)),out*hh)
                root=at(a-48.,f+.070,-.018)
                u1=at(a-23.,f-.028,.002)
                d1=at(a-25.,f+.082,.005)
                u2=at(a+14.,f-.035,.018)
                d2=at(a+10.,f+.080,.026)
                # Keep the longest tips near the back of the sagittal crown.
                # Lateral, upward tips project like ears in front view.
                tip_base=at(min(176.,a+96.),f-.006,.009)
                tip=add3(tip_base,(0.,-.038*hh*strength,-ext*hh*strength))
                u3=add3(at(min(166.,a+43.),f-.036,.018),(0.,-.030*hh*strength,-.07*hh*strength))
                d3=add3(at(min(166.,a+40.),f+.043,.022),(0.,-.015*hh*strength,-.06*hh*strength))
                sections=[(root,root,root)]
                for u,d,r in ((u1,d1,.016),(u2,d2,.031),(u3,d3,.022)):
                    mid=scale3(add3(u,d),.5)
                    mid=add3(mid,(sign*.64*r*hh,-.65*r*hh,-.36*r*hh))
                    sections.append((u,mid,d))
                sections.append((tip,tip,tip))
                sections=[tuple((x*.72,y,z) for x,y,z in section) for section in sections]
                col=shade(crown,.06*(2-i))
                blades.append((ctx.view.depth(sections[2][1]),sections,col))
        for _,sections,col in sorted(blades,key=lambda item:item[0]):
            _finch_feather(ctx,pt,sections,col)
        return

    shell=hd.shell(.002*hh)
    # Render tapered, overlapping coverts that follow the crown and nape
    # rather than a series of horizontal strips. In surface coordinates
    # the feather grows down and sweeps posteriorly. The rear fields meet
    # naturally at the nape. Broad soft shading follows each feather.
    patches=[
        # low nape / temporal coverts, mostly below the upper row
        (57.,103.,.151,.331,19.),(87.,130.,.161,.367,22.),
        (120.,155.,.172,.414,23.),(154.,177.,.155,.433,19.),
        # Sweeping upper crown, rooted over the brow. Alternate slightly
        # wider and narrower coverts rather than identical rounded scales.
        (11.,39.,-.021,.212,20.),(35.,69.,-.025,.257,24.),
        (67.,108.,-.026,.300,24.),(104.,145.,-.023,.340,25.),
        (144.,175.,-.019,.375,21.),
    ]
    for i,(start,end,f0,f1,width) in enumerate(patches):
        for sign in (-1.,1.):
            def vane(a,y,*,inner=0.):
                f=(y-fig.crown)/hh
                t=(f-f0)/(f1-f0)
                if not 0.<=t<=1.:
                    return -1.
                center=sign*lerp(start,end,t*(2.-t))
                # Rounded broad root and long pointed end, rather than
                # a symmetric ellipse around the center of the vane.
                envelope=math.sin(math.pi*t)**.64*(1.42-.82*t)
                w=max(.05,width*envelope-inner)
                return min((w-abs(wrap180(a-center)))*.022,
                           _finch_fields(ctx,a,f)[0], t,1.-t)
            top,bottom=fig.fy(f0),fig.fy(f1)
            # A very restrained tonal separation at the edge, consistent
            # with the existing head outline and the cheek feather marks.
            base=shade(crown,.11 if i<4 else .045)
            if ctx.p(hd.point(sign*(start+end)*.5,fig.fy((f0+f1)*.5)))[0]<ctx.p((0.,fig.crown,0.))[0]:
                base=shade(base,.06)
            pt.flat(loft_region(ctx.view,shell,top,bottom,vane,step=.26*fig.k),base)
            def inner(a,y):
                return vane(a,y,inner=4.2)
            pt.flat(loft_region(ctx.view,shell,top,bottom,inner,step=.26*fig.k),light(base,.075))
            # A short tapered crest highlight follows the feather's
            # growth direction, while leaving its root and tip quiet.
            points=[]
            for j in range(9):
                t=lerp(.24,.77,j/8)
                angle=sign*lerp(start,end,t*(2.-t))
                f=lerp(f0,f1,t)
                if _finch_fields(ctx,angle,f)[0] > 0. or fig.spec.head.crown_recession == 0.:
                    points.append((angle,fig.fy(f)))
            if len(points) < 2:
                continue
            for run in surface_line(ctx,shell,points,out=.03,thresh=.22):
                _tapered_contour(pt,run,light(base,.19),.021*hh,root=.04,tip=.02)


def _eye_rings(ctx: Ctx, pt: Paint) -> None:
    """A pigeon's eye ring: bare skin round each eye, under the eye."""
    fig = ctx.fig
    r = fig.face.get("eye_ring", 0.0)
    if r <= 0.0:
        return
    col = mix(EYE_RING, ctx.skin, 0.2)
    for _n, _s, sgn in SIDES:
        g = _eye_geometry(fig, sgn, EMOTIONS["neutral"])
        if not _eye_shown(ctx, g, 0.18):
            continue
        half = abs(g["inner"][0] - g["outer"][0]) / 2.0
        ra = half * (1.3 + 0.7 * r)
        ry = 0.51 * g["eh"] * (1.3 + 0.7 * r)
        ac, ye = g["alpha"], g["y"]
        ring = [ctx.p(fig.head.point(ac + ra * math.cos(t), ye + ry * math.sin(t), 0.03 * fig.hh))
                for t in (2 * math.pi * i / 18 for i in range(18))]
        pt.region([ring], col, smooth=True, outline=0.3)


def sheen_patch(reach: float) -> Callable[[float, float], float]:
    """The iridescent patch's margin: round the neck's sides and front, not
    its back."""
    return lambda a, y: (reach - abs(abs(wrap180(a)) - 60.0)) * 0.02


#: Face paint (``face.makeup``): white oshiroi, and the red of the lips and
#: the corners of the eyes.
PAINT = "#f6f1e8"
PAINT_RED = "#c3202b"


def painted(ctx: Ctx) -> bool:
    """Whether the face is painted white: face paint on any face but a
    white hide (an albino alligator's), on which it adds only the red."""
    fig = ctx.fig
    return fig.spec.face.makeup == "geisha" and (fig.species == "human" or luminance(ctx.skin) < 0.75)


def face_skin(ctx: Ctx) -> str:
    """The colour of the face round the eyes: the skin, or the face paint."""
    return PAINT if painted(ctx) else ctx.skin


def _head_light_direction(view: View) -> Vec3:
    """A soft, upper-right portrait key expressed in head coordinates.

    Keep lighting in the same screen hemisphere through a turnaround, as
    the rest of the flat-graphic renderer does. Geometry stays head-local.
    """
    x, y, z = norm3((.49, -.38, .78))
    return (x * view.c - z * view.s, y, x * view.s + z * view.c)


def _head_illumination(fig: Figure, view: View, *, samples: int = 72):
    """Sample the head's diffuse illumination at the loft's ring vertices.

    Central differences over a broad vertical span smooth tiny skin folds;
    the actual underlying surface (including the cheek and nose relief)
    still determines the lighting. One cached row supplies every cel band.
    Only the two degenerate endpoints need an explicit pole normal.
    """
    hd, hh = fig.head, fig.hh
    key = _head_light_direction(view)
    rows = {}
    intervals = 100

    def row(index):
        y = lerp(hd.top, hd.bottom, index / intervals)
        if index not in rows:
            dy = .037 * hh
            # A wide normal estimate avoids hard bands from tiny wrinkles
            # or knots in the loft. Blend with the unsculpted cranial
            # surface to keep the cel palette calm across the forehead.
            lo, hi = max(hd.top, y-dy), min(hd.bottom, y+dy)
            above, below, here = hd.ring(lo, samples), hd.ring(hi, samples), hd.ring(y, samples)
            skull = fig.skull
            sa, sb, sc = skull.ring(lo, samples), skull.ring(hi, samples), skull.ring(y, samples)
            values = []
            f = (y-fig.crown)/hh
            for i, (a, _) in enumerate(here):
                def diffuse(before, after, center):
                    across = sub3(center[(i+2)%samples][1], center[(i-2)%samples][1])
                    down = sub3(after[i][1], before[i][1])
                    n = norm3(cross3(across, down))
                    if math.hypot(*n) < 1e-9:
                        n = (0., -1., 0.) if y <= hd.top else (0., 1., 0.)
                    return sum(u*v for u,v in zip(n,key))
                sculpted = diffuse(above, below, here)
                broad = diffuse(sa, sb, sc)
                # Keep the broad head lighting dominant. A strongly weighted
                # cheek normal creates a second, sharp shadow in the midface
                # that makes even a modest ridge look over-sculpted. Retain
                # local nasal definition and the shared skin-tone sampler.
                angle = abs(wrap180(a))
                malar = gauss(angle, 43., 26.) * gauss(f, fig.face['eye_f']+.14, .14)
                nasal = gauss(angle, 0., 19.) * gauss(f, fig.face['nose_tip_f']-.045, .09)
                weight = .34 - .13*malar + .20*nasal + .44*fig.spec.face.cheek_plane*malar
                detail = max(-.30, min(.30, sculpted-broad))
                values.append(broad + weight*detail)
            rows[index] = values
        return rows[index]

    def sample(alpha, y):
        t = (alpha % 360.) * samples / 360.
        i = int(t) % samples
        h = max(0., min(intervals, (y-hd.top)/(hd.bottom-hd.top)*intervals))
        j = min(intervals-1, int(h))
        v0, v1 = row(j), row(j+1)
        return lerp(lerp(v0[i], v0[(i+1)%samples], t-int(t)),
                    lerp(v1[i], v1[(i+1)%samples], t-int(t)), h-j)

    return sample


# Nested diffuse cel bands, from light to dark. Use this palette for both
# the static head and moving skin parts (lids, blink mask and lips).
_HEAD_SHADES = ((.63, .030), (.37, .063), (.065, .112))


def _smooth_illumination(ctx: Ctx) -> Callable[[float, float], float]:
    if 'head_illumination' not in ctx.extra:
        ctx.extra['head_illumination'] = _head_illumination(ctx.fig, ctx.view)
    return ctx.extra['head_illumination']


def _head_light_color(skin: str) -> str:
    # Preserve a little reflectance contrast on darker skin without a
    # separate, floating forehead highlight.
    return light(skin, .023) if luminance(skin)<.35 else skin


def _smooth_skin_tone(ctx: Ctx, a: float, y: float) -> str:
    """The local cel tone beneath a face feature, independent of expression."""
    skin = face_skin(ctx)
    if painted(ctx):
        return skin
    value = _smooth_illumination(ctx)(a,y)
    color = _head_light_color(skin)
    for limit, amount in _HEAD_SHADES:
        if value < limit:
            color = shade(skin, amount)
    return color


def _smooth_head_surface(ctx: Ctx, pt: Paint, skin: str) -> None:
    """Flat graphic cel tones derived from the actual head surface.

    Previously each shadow was an angular strip wrapped around the skull,
    independent of its relief. Project a few normal-based iso-contours on
    the visible loft instead. The tones are intentionally low contrast;
    do not outline or bevel every anatomical feature.
    """
    fig, view = ctx.fig, ctx.view
    hd, hh = fig.head, fig.hh
    step = hh / 100
    polys = loft_region(view, hd, hd.top, hd.bottom, step=step)
    pt.region([simplify(poly, tol=.018) for poly in polys], _head_light_color(skin),
              outline=style().outline*.88/style().fine, smooth=True)
    illum = _smooth_illumination(ctx)
    # The same light field is used for all nested regions. No new contour
    # strokes, and no detached cheek circles or highlights on the outline.
    # Use a broad soft fill on deep skin rather than whitening the skin.
    for limit, amount in _HEAD_SHADES:
        region = loft_region(view, hd, hd.top, hd.bottom,
                             lambda a,y: limit-illum(a,y), step=step)
        # Intersections of bands can make small connector polygons. Do not
        # spline across those connectors: cubic overshoot can cross the ink.
        pt.flat([simplify(poly,tol=.035) for poly in region], shade(skin,amount))


def _nasal_form(fig: Figure) -> NasalForm:
    if fig.spec.face.surface_model == "calibrated_v2" and hasattr(fig.head, "nasal_relief"):
        from .calibrated_face import CalibratedNasal
        return CalibratedNasal(fig)
    return NasalForm(fig.spec.face.nose, fig.face['brow_f'],
                     fig.face['nose_tip_f'], fig.face['nose_width'],
                     fig.face['nose_projection'], tip_roundness(fig.spec.face))


def _nasal_region(ctx: Ctx, margin, f0: float, f1: float) -> List[List[Point]]:
    """Project a small nasal patch on the visible head, with depth clipping.

    The default five-degree head ring is too coarse for a nostril. Sample
    the actual loft at one-degree intervals around the nose, and compare
    depth against the whole ring. In oblique views the bridge/tip can
    hide the far alar rim even when its azimuth nominally faces the camera.
    """
    fig, view, hd = ctx.fig, ctx.view, ctx.fig.head
    if view.c < -.05:
        return []
    count = max(3, math.ceil((f1-f0)*400)+1)
    rings = []
    cache = ctx.extra.setdefault('nasal_rings', {})
    for i in range(count):
        f = lerp(f0,f1,i/(count-1)); y = fig.fy(f)
        if y not in cache:
            cache[y] = [(view.project(p)[0],view.depth(p)) for _,p in hd.ring(y,360)]
        ring = cache[y]
        # Only this small front arc can belong to a nasal patch.
        current = []
        runs = []
        for j in range(-72,73):
            a = j*.5
            if margin(a,f) < 0.:
                if current:
                    runs.append(Run(current)); current=[]
                continue
            p = hd.point(a,y); x = view.project(p)[0]
            depth = view.depth(p)
            front = -math.inf
            for (x0,d0),(x1,d1) in zip(ring,ring[1:]+ring[:1]):
                if min(x0,x1)<=x<=max(x0,x1) and abs(x1-x0)>1e-8:
                    front=max(front,lerp(d0,d1,(x-x0)/(x1-x0)))
            # Reject points hidden by the opposite wall or nose tip.
            if depth < front-.018:
                if current:
                    runs.append(Run(current)); current=[]
                continue
            current.append(view.project(p))
        if current:
            runs.append(Run(current))
        for run in runs:
            run.pts.sort(key=lambda p:p[0])
        rings.append(runs)
    return runs_to_polygons(rings)


def _smooth_face_planes(ctx: Ctx, pt: Paint) -> None:
    """A rounded underside and restrained alar contact shading.

    The shared normal field describes the dorsum and cheek. Shade the
    underside following the actual nasal form, not an angular bridge strip.
    """
    fig = ctx.fig
    if family_of(fig.spec).face.nose_style == 'bulb':
        return
    nasal = _nasal_form(fig)
    a0,f0,rx,ry = nasal.opening
    view = ctx.view
    skin=face_skin(ctx)
    # Define the bridge using a single tapered shadow on the visible side.
    # Begin below the eye line and stop at the tip; don't color the socket.
    if abs(view.s)<.94:
        side=-1. if view.s>=0. else 1.
        start=max(nasal.root+.095,fig.face['eye_f']+.025)
        end=nasal.tip+.012
        def sidewall(a,f):
            t=max(0.,min(1.,(f-start)/max(.001,end-start)))
            centre=lerp(4.1,7.1*nasal.width,smoothstep(.10,1.,t))
            spread=(1.1+1.7*t)*math.sin(math.pi*t)**.65
            return min(spread-abs(side*a-centre),(f-start)*150.,(end-f)*150.)
        if end>start and not family_of(fig.spec).face.cartoon: pt.flat(_nasal_region(ctx,sidewall,start,end),shade(skin,.145))
    # Localize the warm pigment on the rounded lobule. The narrower
    # footprint and small highlight make the tip legible in front view,
    # while depth clipping prevents the patch passing over the silhouette.
    warmth=fig.spec.face.nose_blush
    if warmth:
        def warm(a,f): return 1.-(wrap180(a)/(9.8*nasal.width))**2-((f-nasal.tip+.006)/.053)**2
        tone=mix(skin,'#c96148',.26*warmth)
        pt.flat(_nasal_region(ctx,warm,nasal.tip-.064,nasal.tip+.05),tone)
        light_a=-2.4 if view.s>=0. else 2.4
        def highlight(a,f):
            return 1.-((a-light_a)/(5.4*nasal.width))**2-((f-nasal.tip+.027)/.021)**2
        pt.flat(_nasal_region(ctx,highlight,nasal.tip-.052,nasal.tip-.004),light(tone,.26))
    # A broad, low-contrast malar plane under each mature eye makes the
    # socket and cheek read as distinct structures. It lives on the face,
    # rather than adding a separate cheek oval or another hard wrinkle.
    mature=smoothstep(.55,.96,fig.spec.body.age)*fig.spec.face.contour_detail
    if mature>.04 and view.c>-.05:
        for sign in (-1.,1.):
            if view.facing(sign*43.)<.15: continue
            ef=fig.face['eye_f']
            def malar(a,y):
                f=(y-fig.crown)/fig.hh
                u=(sign*a-38.)/18.
                mid=ef+.115-.028*u
                return 1.-u*u-((f-mid)/.025)**2
            pt.flat(loft_region(view,fig.head,fig.fy(ef+.062),fig.fy(ef+.17),malar,step=fig.hh/100),shade(skin,.085*mature))
    # Paired under-tip shadows leave a light centre column. The aperture
    # painter places the actual darker nostrils over these skin planes.
    for sign in (-1.,1.):
        def under(a,f):
            u=(sign*a-a0*.73)/(a0*.63+rx*.24)
            centre=f0+.003-.004*u
            return 1.-u*u-((f-centre)/(.014+ry*.27))**2
        col=shade(_smooth_skin_tone(ctx,sign*a0*.75,fig.fy(f0)),.13)
        pt.flat(_nasal_region(ctx,under,f0-.022,f0+.026),col)


def _smooth_nose(ctx: Ctx, pt: Paint) -> None:
    """Paired recessed entrances, skin rims and tapered alar grooves.

    Each is drawn on the real nose in head space; no front-facing ellipse
    is pasted onto profile artwork. The larger skin-toned rim separates
    the opening from the underside shade, while the shallow relief and
    normal-based shading supply the volume.
    """
    fig=ctx.fig
    nasal=_nasal_form(fig)
    a0,f0,rx,ry=nasal.opening
    for sign in (-1.,1.):
        if sign*ctx.view.s>.97:
            continue
        skin=_smooth_skin_tone(ctx,sign*a0,fig.fy(f0))
        fmin,fmax=f0-ry*1.8-.006,f0+ry*1.8+.006
        def region(radius):
            return _nasal_region(ctx,lambda a,f: radius**2-nasal.aperture_distance(a,f,sign),fmin,fmax)
        rim=region(1.24)
        cavity=region(.94)
        pt.flat(rim,shade(skin,.17))
        pt.flat(cavity,shade(face_skin(ctx),.59))
        # A narrow lower rim belongs to the alar skin rather than the hole.
        def edge(a,f):
            d=nasal.aperture_distance(a,f,sign)
            u=(sign*a-a0)/rx
            return min(1.24**2-d,d-.91**2,(f-f0+.008*u)*90.)
        if cavity:
            pt.flat(_nasal_region(ctx,edge,fmin,fmax),shade(skin,.045))
        # The ala is an independent rounded wing. Its shallow outside fold
        # follows the surface and stops before the nasolabial region.
        def crease(a,f):
            t=(f-f0)/(.025+ry)
            aa=sign*a/nasal.width
            centre=(a0+rx)/nasal.width+2.7-1.35*t*t
            return min(1.-abs(t),.88*(1.-abs(t))-abs(aa-centre))
        pt.flat(_nasal_region(ctx,crease,f0-.034,f0+.027),shade(skin,.21))

    _nasal_contour_ink(ctx,pt,nasal)


def _nasal_silhouette(ctx: Ctx, side: float, top: float, bottom: float) -> List[Point]:
    """The far edge of the nose on the screen, from height ``top`` down.

    At each height it is the surface point that covers the far cheek: the
    outermost point before the surface turns back behind the nose. The line
    starts at the first height from which the nose covers the cheek all the
    way to the tip.
    """
    fig, view = ctx.fig, ctx.view
    points = []
    steps = 26
    for i in range(steps + 1):
        f = lerp(top, bottom, i / steps)
        y = fig.fy(f)
        best = None
        for k in range(29):
            x, py = view.project(fig.head.point(side * k, y))
            reach = side * x if view.s >= 0. else -side * x
            if best is None or reach > best[0]:
                best = (reach, (x, py))
            elif reach < best[0] - .0015 * fig.hh:
                break
        else:
            # No turn back: the cheek continues the nose here.
            if i < steps * .7:
                points.clear()
            continue
        points.append(best[1])
    return points


def _eased(points: Sequence[Point], passes: int = 14) -> List[Point]:
    """Round the corners of a polyline and keep its ends."""
    out = list(points)
    for _ in range(passes):
        out = [out[0], *(((a[0] + 2 * b[0] + c[0]) / 4, (a[1] + 2 * b[1] + c[1]) / 4) for a, b, c in zip(out, out[1:], out[2:])), out[-1]]
    return out


def _nasal_contour_ink(ctx: Ctx, pt: Paint, nasal: NasalForm) -> None:
    """One drawn line for the nose, from the modelled surface.

    Turned heads: the bridge fades in, the line rounds the tip where the nose
    covers the far cheek, passes under the nostrils and ends in the near
    wing. A front view has no far edge, so only the underside is drawn, wing
    to wing. In profile the head's own outline is the nose.
    """
    fig, view = ctx.fig, ctx.view
    face = fig.spec.face
    strength = face.nose_contour
    if strength <= 0. or view.c < .24:
        return
    weight = face.nose_ink_weight
    ink = mix(style().ink, "#141017", .35 * min(1., max(0., weight - 1.)))
    width = 1.05 * FINE * style().fine * (.37 + .60 * strength) * weight
    a0, f0, rx, ry = nasal.opening
    wing = a0 + rx + 1.9 * fig.face['nose_width']
    at = lambda a, f: view.project(fig.head.point(a, fig.fy(f)))

    def near_wing(sign):
        return [at(sign * a, f) for a, f in ((a0 + .3 * rx, f0 + 1.25 * ry), (a0 + rx, f0 + .9 * ry), (wing, f0 - .1 * ry), (wing + .4, f0 - .016), (wing - .9, f0 - .028))]

    if abs(view.s) < .20:
        under = [at(a, f) for a, f in ((-.55 * a0, f0 + 1.3 * ry), (0., f0 + 1.3 * ry + .010), (.55 * a0, f0 + 1.3 * ry))]
        line = near_wing(-1.)[::-1] + under + near_wing(1.)
        _tapered_contour(pt, _eased(_dense(line)), ink, .46 * width, root=.3, tip=.3)
        return
    side = 1. if view.s >= 0. else -1.
    # The line starts below the eye, so it never crosses the far one.
    low_eye = fig.face['eye_f'] + .034
    tip = fig.face['nose_tip_f']
    top = max(low_eye, lerp(tip - .012, fig.face['brow_f'], face.nose_bridge_ink))
    edge = _nasal_silhouette(ctx, side, top, tip + .020)
    under = [at(side * a, f) for a, f in ((.62 * a0, f0 + 1.1 * ry), (0., f0 + 1.3 * ry + .007))]
    near = [at(-side * .55 * a0, f0 + 1.3 * ry)]
    _tapered_contour(pt, _eased(_dense(edge + under + near)), ink, width, root=.45, tip=.16)
    # The near wing is a softer line of its own: it is a fold, not an edge.
    if view.facing(-side * wing) > .1:
        _tapered_contour(pt, _eased(_dense(near_wing(-side)[1:])), ink, .62 * width, root=.35, tip=.35)


def _dense(points: Sequence[Point], step: int = 6) -> List[Point]:
    """Each span of a polyline cut into ``step`` equal parts."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        out += [(lerp(a[0], b[0], i / step), lerp(a[1], b[1], i / step)) for i in range(1, step + 1)]
    return out


def _human_face_planes(ctx: Ctx, pt: Paint) -> None:
    """Small cel planes projected from the sculpted human head, below the
    animated eyes/mouth and face marks. No second silhouette or view-specific
    artwork: each landmark lives on the shared facial surface.
    """
    fig, view = ctx.fig, ctx.view
    if fig.species == "human" and face_construction(fig.spec) == "smooth":
        _smooth_face_planes(ctx, pt)
        return
    strength = fig.spec.face.relief
    if fig.species != "human" or not strength or view.c < -0.05:
        return
    hd = fig.head
    skin = face_skin(ctx)
    void = style().key == "void"
    shadow = mix(skin, "#606060" if void else shade(skin, 0.33), 0.23 * strength if void else 0.53 * strength)
    cheek_shadow = mix(skin, "#4a4a4a" if void else shade(skin, 0.20), 0.12 * strength if void else 0.40 * strength)
    lit = mix(skin, "#b0b0b0" if void else "#fff1d9", 0.15 * strength if void else 0.20 * strength)

    def patch(landmarks, color):
        # Landmarks are angular coordinates and crown-to-chin fractions.
        # Only draw a plane when the whole patch lies on the visible face.
        if all(view.facing(a) >= -1e-8 for a, _ in landmarks):
            pt.flat([[ctx.p(hd.point(a, fig.fy(f))) for a, f in landmarks]], color, smooth=True)

    # The lower cheek's shadow is a region of the head surface, reaching
    # the outer contour and jaw, rather than a detached oval. The same
    # angular coverage follows the face around a turn.
    def jaw_plane(alpha, y):
        f = (y - fig.crown) / fig.hh
        edge = interp_knots(f, ((.58, 110), (.68, 75), (.82, 57), (1.0, 37)))
        return abs(wrap180(alpha)) - edge

    if not _anatomical(fig):
        pt.flat(loft_region(view, hd, fig.fy(.58), hd.bottom, jaw_plane),
                cheek_shadow, opacity=.55)
    else:
        # A single low-contrast jaw plane joined to the side of the head.
        pt.flat(loft_region(view, hd, fig.fy(.65), hd.bottom, jaw_plane),
                cheek_shadow, opacity=.27)

    tip = fig.face["nose_tip_f"]
    bridge = fig.face["brow_f"] + .035
    width = fig.face["nose_width"]
    side = -1.0 if view.s >= 0 else 1.0
    # The near side of the nose descends from the bridge to the wing; the
    # underside wraps back under the tip. Draw before the fixed nostril line.
    if _anatomical(fig):
        # The nasal volume is already modeled. Keep only the underside
        # plane and a narrow bridge-side plane, without a painted L.
        patch([(side * a * width, f) for a, f in (
            (0, tip+.008), (6, tip+.015), (12, tip+.018),
            (8, tip+.040), (2, tip+.037))], shadow)
        return
    patch([(side * a * width, f) for a, f in (
        (2, bridge + .025), (8, bridge + .064), (11, tip - .034),
        (15, tip + .012), (8, tip + .04), (0, tip + .012),
        (2, tip - .025), (1, tip - .09))], shadow)
    patch([(side * a * width, f) for a, f in (
        (0, bridge + .051), (3, tip - .082), (4, tip - .026),
        (1, tip - .003), (0, tip - .038))], lit)


def _articulated_face(ctx: Ctx) -> bool:
    s=ctx.fig.spec
    return (ctx.fig.species == "human" and face_construction(s) == "smooth"
            and (s.face.jaw_acting > 0 or s.face.cheek_deformation > 0)
            and s.hair.facial == "none" and not painted(ctx)
            and ctx.view.c >= -.25)


def head_parts(ctx: Ctx) -> List[Part]:
    fig = ctx.fig
    model = fig.model
    pt = ctx.new()
    if fig.species == "tortoise":
        from .tortoise import head_parts as tortoise_head_parts
        return tortoise_head_parts(ctx)
    if fig.species == "cephalopod":
        from .cephalopod import head_parts as cephalopod_head_parts
        return cephalopod_head_parts(ctx)
    if fig.species == "elephant":
        from .elephant import head_parts as elephant_head_parts

        return elephant_head_parts(ctx)
    if fig.species == "nautilus":
        from .nautilus import shell_paint

        shell_paint(ctx, pt)
        return [Part("head", "head", 50.0, pt.els, "Nautilus shell and face")]
    top_ears = ctx.new()
    hh = fig.hh
    skin, muzzle = coat_colors(ctx)
    ears = []
    smooth_ears = []
    if model.ears == "human" and face_construction(fig.spec) == "smooth":
        for _n, _side, sgn in SIDES:
            smooth_ears.append((ctx.view.facing(sgn * 90.) > .18, _smooth_human_ear(fig, sgn)))
    elif model.ears == "human":
        for _n, _side, sgn in SIDES:
            outer, inner = _human_ear(fig, sgn)
            ears.append((ctx.view.facing(sgn * 90.0) > 0.22, outer, inner, False))
    elif model.ears != "none":
        for _n, _side, sgn in SIDES:
            outer, inner, face_a = _animal_ears(fig, model.ears, sgn)
            # A hanging flap is outside the head: over it unless it is on the far side.
            front = ctx.view.facing(face_a) > (-0.3 if model.ears in ("dog_floppy", "rabbit_lop", "ram") else 0.15)
            ears.append((front, outer, inner, model.ears in ("horse", "dog_pointed", "cat", "rabbit", "round", "tufts")))
    inner_col = mix(skin, "#e8a7a0", 0.45) if fig.species != "human" else ctx.skin_sh
    # A dog's hanging ears are its markings: the hair colour on the coat. A
    # dark mask or saddle darkens every ear (a light one on a dark coat does not).
    mark = marking_color(ctx) if fig.species == "dog" else skin
    dark = fig.species == "dog" and fig.spec.head.marking in ("mask", "saddle") and luminance(mark) < luminance(skin)
    ear_col = mark if dark else mix(skin, ctx.hair, 0.7) if model.ears == "dog_floppy" else skin
    up_col = mark if dark else shade(skin, 0.25) if model.ears == "tufts" else skin
    horns = _horns(ctx) if fig.species == "ram" else []
    for near, polys in horns:
        if not near:
            _draw_horn(ctx, pt, polys)
    for front, outer, inner, upright in ears:
        if not front and not upright:
            pt.region([hull(ctx.p(q) for q in outer)], ear_col, smooth=True)
    for near, ear in smooth_ears:
        if not near:
            _paint_smooth_ear(ctx, pt, ear, skin, False)
    hd = fig.head
    _cheek_tufts(ctx, pt)
    _finch_crown_feathers(ctx, pt, foreground=False)
    if fig.species == "human" and face_construction(fig.spec) == "smooth":
        _smooth_head_surface(ctx, pt, skin)
    elif fig.species == "goose":
        shaded_open_loft(ctx, pt, hd, hd.top, hd.bottom, skin, shade_frac=.20, shade_cap=2.5)
    else:
        shaded_region(ctx, pt, hd, hd.top, hd.bottom, skin,
                      shade_frac=0.13 if _anatomical(fig) else 0.17, shade_cap=0.12 * hh)
    _human_face_planes(ctx, pt)
    if model.muzzle_f:
        mf = model.muzzle_f

        def muzzle_m(a: float, y: float) -> float:
            f = (y - fig.crown) / hh
            al = abs(wrap180(a))
            if fig.species in ("cat", "rabbit"):
                # Two pads that meet under the nose, and the chin.
                pads = 1.0 - ((al - 13.0) / 25.0) ** 2 - ((f - mf - 0.09) / 0.13) ** 2
                chin = 1.0 - (al / 34.0) ** 2 - ((f - 0.9) / 0.16) ** 2
                return max(pads, chin) * 0.1
            return min(f - mf, (model.muzzle_alpha - al) * 0.01)

        pt.flat(loft_region(ctx.view, hd.shell(0.02), fig.fy(mf), hd.bottom, muzzle_m), muzzle)
    if model.sheen:
        side = sheen_patch(45.0)
        sf = model.sheen

        def sheen_m(a: float, y: float) -> float:
            # Its top edge curves: highest at the sides, lower toward the throat.
            top = sf + 0.1 * math.cos(math.radians(wrap180(a)))
            return min(side(a, y), ((y - fig.crown) / hh - top) * 4.0)

        pt.flat(loft_region(ctx.view, hd.shell(0.02), fig.fy(sf), hd.bottom, sheen_m), sheen_colors(skin, model.sheen_strength)[0])
    if fig.species == "dog":
        _marking(ctx, pt, mark)
    _tabby_stripes(ctx, pt)
    _face_mark(ctx, pt)
    _finch_plumage(ctx, pt)
    _finch_crown_feathers(ctx, pt, foreground=True)
    _plumage_marks(ctx, pt)
    _owl_disc(ctx, pt)
    _eye_rings(ctx, pt)
    if painted(ctx):
        _face_paint(ctx, pt)
    for near, ear in smooth_ears:
        if near:
            _paint_smooth_ear(ctx, pt, ear, skin, True)
    for front, outer, inner, upright in ears:
        if front and not upright:
            pt.region([hull(ctx.p(q) for q in outer)], ear_col, smooth=True)
            if inner:
                if _anatomical(fig):
                    pt.flat([[ctx.p(q) for q in inner]], mix(skin, inner_col, .62), smooth=True)
                    pt.line([ctx.p(q) for q in inner[:-1]], ctx.skin_dk, FINE * .66)
                    if face_construction(fig.spec) == "smooth" and len(inner) >= 4:
                        pt.line([ctx.p(inner[1]), ctx.p(inner[3])], shade(ctx.skin_dk, 0.08), FINE * .46)
                else:
                    pt.flat([hull(ctx.p(q) for q in inner)], inner_col, smooth=True)
            if model.ears == "human" and not _anatomical(fig):
                pt.line([ctx.p(q) for q in inner[1:-1]], ctx.skin_dk, FINE * 0.8)
    # Upright animal ears stand above the skull (and above a hat).
    for front, outer, inner, upright in sorted(ears, key=lambda e: e[0]):
        if upright:
            top_ears.region([hull(ctx.p(q) for q in outer)], up_col, smooth=True)
            if inner and front:
                top_ears.flat([hull(ctx.p(q) for q in inner)], mix(up_col, "#f4ece0", 0.3) if model.ears == "tufts" else inner_col, smooth=True)
    # The near horn is over the head and a hat; the far one is behind.
    for near, polys in horns:
        if near:
            _draw_horn(ctx, top_ears, polys)
    behind = ctx.new()
    _species_features(ctx, pt, behind)
    if _articulated_face(ctx) and not ctx.extra.get("articulated_head_variant"):
        out = [Part("head", "head", 50.0, pt.els, "Head", mouth_part("neutral")+"_vis", 1)]
        ctx.extra["neutral_head_elements"] = pt.els
    else:
        out = [Part("head", "head", 50.0, pt.els, "Head")]
    if behind.els:
        out.append(Part("head_behind", "head", 49.5, behind.els, "Beak (behind the head)"))
    if top_ears.els:
        out.append(Part("head_ears", "head", 58.5, top_ears.els, "Ears"))
    if fig.species == "walrus":
        from .walrus import muzzle_parts, calyx_part
        out += muzzle_parts(ctx)
        out += calyx_part(ctx)
    return out


def _species_features(ctx: Ctx, pt: Paint, behind: Paint) -> None:
    """The fixed features of an animal's face: nostrils, a nose pad, a beak
    (into ``behind``, drawn under the head, in a view from behind)."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    lay = fig.face
    kind = lay["nose"]
    if kind == "horse":
        for sgn in (-1.0, 1.0):
            a = sgn * 17.0
            if visible(ctx, a, 0.05):
                c = hd.point(a, fig.fy(0.9), 0.0)
                pts = [ctx.p(add3(c, (0.028 * hh * math.cos(t) * 0.7, 0.04 * hh * math.sin(t), 0.0))) for t in (2 * math.pi * i / 10 for i in range(10))]
                pt.flat([pts], "#2a1d1a", smooth=True)
    elif kind == "dog":
        # A big nose on the tip of the muzzle, wider at the top; its size is
        # the face's nose size, stretched so it reads at sprite scale.
        k = 1.0 + 1.6 * (fig.spec.face.nose_size - 1.0)
        c = hd.point(0.0, fig.fy(lay["nose_tip_f"]), 0.025 * hh)
        blob = [add3(c, (0.12 * k * hh * math.cos(t) * math.cos(u) * (1.0 - 0.25 * math.sin(u)), k * (0.07 * hh * math.sin(u) - 0.01 * hh),
                         0.06 * k * hh * math.sin(t) * math.cos(u)))
                for t in (2 * math.pi * i / 12 for i in range(12)) for u in (math.radians(d) for d in (-70, -30, 0, 30, 70))]
        if ctx.view.depth(c) > -0.05 * hh or abs(ctx.view.s) > 0.5:
            pt.region([hull(ctx.p(q) for q in blob)], "#2a2224", smooth=True)
            hl = ctx.p(add3(c, scale3((0.03 * hh, -0.04 * hh, 0.05 * hh), k)))
            pt.dot(hl, 0.016 * hh * 2.0 * k, "#6a5e62")
        # The line down from the nose to the mouth.
        for run in surface_line(ctx, hd, [(0.0, fig.fy(lay["nose_tip_f"] + 0.05)), (0.0, fig.fy(lay["mouth_f"] - 0.01))], out=0.1, thresh=0.25):
            pt.line(run, shade(ctx.skin, 0.45), FINE)
    elif kind == "cat":
        c = hd.point(0.0, fig.fy(lay["nose_tip_f"]), 0.01 * hh)
        tri = [add3(c, d) for d in ((-0.06 * hh, -0.03 * hh, 0.0), (0.06 * hh, -0.03 * hh, 0.0), (0.0, 0.035 * hh, 0.01 * hh))]
        if visible(ctx, 0.0, 0.05):
            pt.region([[ctx.p(q) for q in tri]], "#d98a8a", outline=FINE * 0.6)
        for sgn in (-1.0, 1.0):
            for k, df in ((0, -0.01), (1, 0.02)):
                a0 = sgn * 18.0
                if visible(ctx, a0, 0.1):
                    p0 = hd.point(a0, fig.fy(lay["nose_tip_f"] + 0.06 + df), 0.05)
                    p1 = add3(p0, (sgn * 0.32 * hh, (-0.03 + 0.05 * k) * hh, 0.02 * hh))
                    pt.line([ctx.p(p0), ctx.p(p1)], shade(ctx.skin, 0.5), FINE * 0.6, smooth=False)
        for run in surface_line(ctx, hd, [(0.0, fig.fy(lay["nose_tip_f"] + 0.03)), (0.0, fig.fy(lay["mouth_f"] - 0.005))], out=0.1, thresh=0.25):
            pt.line(run, shade(ctx.skin, 0.45), FINE)
    elif kind in ("finch", "goose"):
        # The visible bill belongs only to the expression/viseme part;
        # a second closed bill would remain underneath an open one.
        if ctx.view.c <= -0.05:
            _beak(ctx, behind, open_=0.0)
    elif kind in ("bird", "pigeon", "owl"):
        _beak(ctx, pt if ctx.view.c > -0.05 else behind, open_=0.0)
    elif kind == "rabbit":
        _rabbit_nose(ctx, pt)
    elif kind == "ram":
        _ram_nose(ctx, pt, behind)
    elif kind == "sea_lion":
        _sea_lion_nose(ctx, pt)
    elif kind == "alligator":
        _alligator_features(ctx, pt, behind)


def _rabbit_nose(ctx: Ctx, pt: Paint) -> None:
    """A small pink nose, the split lip down from it (a Y), two buck teeth
    under the lip, and long whiskers from the pads."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    lay = fig.face
    tip = lay["nose_tip_f"]
    c = hd.point(0.0, fig.fy(tip), 0.015 * hh)
    tri = [add3(c, d) for d in ((-0.055 * hh, -0.028 * hh, 0.0), (0.055 * hh, -0.028 * hh, 0.0), (0.0, 0.032 * hh, 0.008 * hh))]
    if visible(ctx, 0.0, 0.05):
        pt.region([[ctx.p(q) for q in tri]], "#d98a94", outline=FINE * 0.6)
    line = shade(ctx.skin, 0.45)
    for run in surface_line(ctx, hd, [(0.0, fig.fy(tip + 0.025)), (0.0, fig.fy(tip + 0.07))], out=0.1, thresh=0.25):
        pt.line(run, line, FINE)
    # The split lip: from the Y's foot out and down to each side.
    for sgn in (-1.0, 1.0):
        pts = [(0.0, fig.fy(tip + 0.07)), (sgn * 6.0, fig.fy(tip + 0.09)), (sgn * 11.0, fig.fy(tip + 0.085))]
        for run in surface_line(ctx, hd, pts, out=0.1, thresh=0.25):
            pt.line(run, line, FINE)
    # The buck teeth, under the lip.
    if visible(ctx, 0.0, 0.15):
        for sgn in (-1.0, 1.0):
            a0, a1 = sgn * 0.4, sgn * 5.0
            top = fig.fy(tip + 0.088)
            q = [ctx.p(hd.point(a0, top, 0.08)), ctx.p(hd.point(a1, top, 0.08)), ctx.p(hd.point(a1, top + 0.06 * hh, 0.04)),
                 ctx.p(hd.point(a0, top + 0.062 * hh, 0.04))]
            pt.region([q], "#f6f2ea", outline=FINE * 0.55)
    wcol = "#f2ece2" if luminance(ctx.skin) < 0.5 else shade(ctx.skin, 0.55)
    for sgn in (-1.0, 1.0):
        a0 = sgn * 15.0
        if not visible(ctx, a0, 0.1):
            continue
        for k, dy in enumerate((-0.04, 0.0, 0.05)):
            p0 = hd.point(a0, fig.fy(tip + 0.05 + 0.015 * k), 0.05)
            p1 = add3(p0, (sgn * 0.34 * hh, dy * hh, -0.05 * hh))
            pt.line([ctx.p(p0), ctx.p(p1)], wcol, FINE * 0.6, smooth=False)


def _ram_nose(ctx: Ctx, pt: Paint, behind: Paint) -> None:
    """Two slanted nostrils on the end of the muzzle, the groove down to the
    mouth; a goat's beard under the chin (``head.beard``)."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    lay = fig.face
    tip = lay["nose_tip_f"]
    dark = shade(ctx.skin, 0.6) if luminance(ctx.skin) > 0.3 else "#14100e"
    for sgn in (-1.0, 1.0):
        a = sgn * 11.0
        if visible(ctx, a, 0.05):
            p0 = ctx.p(hd.point(sgn * 4.0, fig.fy(tip + 0.005), 0.02))
            p1 = ctx.p(hd.point(sgn * 15.0, fig.fy(tip - 0.03), 0.02))
            pt.line([p0, p1], dark, FINE * 1.4, smooth=False)
    for run in surface_line(ctx, hd, [(0.0, fig.fy(tip + 0.03)), (0.0, fig.fy(lay["mouth_f"] - 0.005))], out=0.1, thresh=0.25):
        pt.line(run, shade(ctx.skin, 0.45), FINE)
    beard = fig.spec.head.beard
    if beard > 0.0 and ctx.view.c > -0.5:
        # A tapering wedge, as deep as it is wide, so it reads in profile too.
        base = hd.point(0.0, fig.fy(0.985), 0.0)
        axis, droop = norm3((0.0, 1.0, 0.2)), (0.0, 0.0, -0.06 * hh)
        wedge = [q for across in ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
                 for q in _leaf(base, axis, across, 0.32 * hh * beard, 0.1 * hh, n=7, droop=droop)]
        col = mix(ctx.skin, ctx.hair, 0.6)
        (pt if ctx.view.c > -0.3 else behind).region([hull(ctx.p(q) for q in wedge)], col, smooth=True)


#: A horn's colour: pale keratin.
HORN = "#d9c9a4"


def _horns(ctx: Ctx) -> List[Tuple[bool, List[Tuple[List[Point], Point, Point]]]]:
    """A ram's two horns as ``(near, segments)``; each segment is its outline
    (a capsule) and the two ends of a ridge across it. A ``curl`` goes back
    from the poll, down behind the ear and forward round it, turning out; a
    ``swept`` goat's horn rises and sweeps back in an arc."""
    fig = ctx.fig
    h = fig.spec.head
    size = h.horns
    if size <= 0.0:
        return []
    hh = fig.hh
    sk = fig.skull
    cam = _toward_camera(ctx.view)
    out = []
    n = 22
    for _n, _side, sgn in SIDES:
        if h.horn_style == "curl":
            # Far enough back that the curl frames the eye and does not cover it.
            root = sk.point(sgn * 84.0, fig.fy(0.1), 0.0)
            r0 = 0.19 * hh * size
            up, back = (0.0, -1.0, 0.0), (0.0, 0.0, -1.0)
            centre = add3(root, scale3(up, -r0))
            path = []
            for i in range(n + 1):
                t = i / n
                psi = 1.75 * math.pi * t
                r = r0 * (1.0 - 0.45 * t)
                q = add3(centre, add3(scale3(up, r * math.cos(psi)), scale3(back, r * math.sin(psi))))
                path.append(add3(q, (sgn * (0.02 + 0.2 * t) * hh * size, 0.0, 0.0)))
            radii = [0.075 * hh * size * (1.0 - 0.8 * (i / n)) + 0.008 * hh for i in range(n + 1)]
        else:
            root = sk.point(sgn * 34.0, fig.fy(0.08), 0.02 * fig.hh)
            path = [add3(root, scale3((sgn * 0.08 * t, -0.42 * t + 0.08 * t * t, -0.08 * t - 0.36 * t * t), hh * size))
                    for t in (i / n for i in range(n + 1))]
            radii = [0.05 * hh * size * (1.0 - 0.85 * (i / n)) + 0.006 * hh for i in range(n + 1)]
        segs = []
        for i in range(n):
            a, b = path[i], path[i + 1]
            d = norm3(sub3(b, a))
            w = cross3(d, cam)
            w = norm3(w) if math.sqrt(sum(x * x for x in w)) > 1e-6 else (1.0, 0.0, 0.0)
            pa, pb = ctx.p(a), ctx.p(b)
            ra = math.dist(pa, ctx.p(add3(a, scale3(w, radii[i]))))
            rb = math.dist(pb, ctx.p(add3(b, scale3(w, radii[i + 1]))))
            ridge = (ctx.p(add3(a, scale3(w, radii[i] * 0.9))), ctx.p(add3(a, scale3(w, -radii[i] * 0.9))))
            segs.append((capsule(pa, pb, ra, rb, 8), ridge[0], ridge[1]))
        near = ctx.view.facing(sgn * 80.0) > -0.25
        out.append((near, segs))
    return out


def _draw_horn(ctx: Ctx, pt: Paint, segs) -> None:
    """A horn: its segments root to tip, ridged across."""
    ridge = shade(HORN, 0.32)
    for i, (poly, r0, r1) in enumerate(segs):
        pt.region([poly], HORN if i % 2 == 0 else shade(HORN, 0.06), outline=FINE * 0.7)
    for i, (_poly, r0, r1) in enumerate(segs):
        if i % 2 == 1:
            pt.line([r0, r1], ridge, FINE * 0.7, smooth=False)


def _owl_disc(ctx: Ctx, pt: Paint) -> None:
    """An owl's facial disc: two round dishes of pale feathers round its
    eyes, rimmed dark (``head.disc``), meeting over the beak."""
    fig = ctx.fig
    if fig.species != "owl":
        return
    hh = fig.hh
    lay = fig.face
    ef, ea = lay["eye_f"], lay["eye_alpha"]
    rim = 0.18 * lay.get("disc", 1.0)

    def dish(scale: float) -> Callable[[float, float], float]:
        def m(a: float, y: float) -> float:
            f = (y - fig.crown) / hh
            al = wrap180(a)
            return max(1.0 - ((al - s_ * ea) / (36.0 * scale)) ** 2 - ((f - ef - 0.04) / (0.29 * scale)) ** 2 for s_ in (-1.0, 1.0))
        return m

    shell = fig.head.shell(0.02)
    lo, hi = fig.fy(max(0.02, ef - 0.4)), fig.fy(min(1.0, ef + 0.46))
    if rim > 0.0:
        pt.flat(loft_region(ctx.view, shell, lo, hi, dish(1.0 + rim)), shade(ctx.skin, 0.4))
    pt.flat(loft_region(ctx.view, shell, lo, hi, dish(1.0)), mix(ctx.skin, "#f4ece0", 0.55))


def _plumage_marks(ctx: Ctx, pt: Paint) -> None:
    """The feathers of an owl and a pigeon: rows of short curved marks, each
    row between those of the row above. None is on the face."""
    fig = ctx.fig
    if fig.species not in ("owl", "pigeon"):
        return
    owl = fig.species == "owl"
    lay = fig.face
    col = mix(ctx.skin, shade(ctx.skin, 0.5), 0.75)
    first, last, step = (0.12, 0.92, 0.135) if owl else (0.62, 0.98, 0.11)
    for row in range(int((last - first) / step) + 1):
        f = first + row * step
        n = 8 if f < 0.2 else 12
        for k in range(n):
            a = wrap180((k + 0.5 * (row % 2)) * 360.0 / n)
            if owl and abs(a) < 72.0 and lay["eye_f"] - 0.4 < f < lay["eye_f"] + 0.42:
                continue
            w = 7.0 if f < 0.2 else 6.0
            pts = [(a - w, fig.fy(f - 0.02)), (a - 0.6 * w, fig.fy(f + 0.012)), (a, fig.fy(f + 0.026)),
                   (a + 0.6 * w, fig.fy(f + 0.012)), (a + w, fig.fy(f - 0.02))]
            for run in surface_line(ctx, fig.head, pts, out=0.03, thresh=0.3):
                if len(run) > 3:
                    pt.line(run, col, FINE * 1.1)


def _cheek_tufts(ctx: Ctx, pt: Paint) -> None:
    """The fur at the corners of a cat's jaw: two points a side, under the head."""
    fig = ctx.fig
    if fig.species != "cat":
        return
    hh = fig.hh
    k = 0.75 + 0.5 * fig.spec.head.cheek_fluff
    for _n, _s, sgn in SIDES:
        for f, length, down in ((0.6, 0.2, 0.35), (0.72, 0.2, 0.75)):
            axis = norm3((sgn, down, -0.25))
            across = norm3((-down * sgn, 1.0, 0.1))
            base = add3(fig.head.point(sgn * 78.0, fig.fy(f), 0.0), scale3(axis, -0.08 * hh))
            pt.region([hull(ctx.p(q) for q in _triangle(base, axis, across, length * hh * k, 0.19 * hh))], ctx.skin)


def _face_paint(ctx: Ctx, pt: Paint) -> None:
    """White face paint over the front of the face, from under the hairline
    (on an animal, from over the brows) down to the chin; the ears and the
    back of the head stay bare. On a snout (``layout["eye_alpha"]`` of an
    alligator) only the face is painted: the top and the tip of the snout
    down to the jaw line, and round each eye; the hide shows at the edges."""
    fig = ctx.fig
    hh = fig.hh
    human = fig.species == "human"
    lay = fig.face
    if lay["nose"] == "alligator":
        ef, ea, tf, mf = lay["eye_f"], lay["eye_alpha"], lay["nose_tip_f"], lay["mouth_f"]

        def snout(a: float, y: float) -> float:
            f = (y - fig.crown) / hh
            al = wrap180(a)
            top = min(f - 0.3, mf + 0.005 - f, ((44.0 if f < tf + 0.02 else 28.0) - abs(al)) * 0.01)
            eyes = max(1.0 - ((al - s_ * ea) / 21.0) ** 2 - ((f - ef - 0.01) / 0.085) ** 2 for s_ in (-1.0, 1.0)) * 0.05
            return max(top, eyes)

        pt.flat(loft_region(ctx.view, fig.head.shell(0.03), fig.fy(ef - 0.1), fig.fy(mf + 0.01), snout), PAINT)
        return
    f0 = 0.17 if human else lay["brow_f"] - 0.07
    reach = 80.0 if human else 96.0
    # On an animal the paint stops at the jaw line: the pale underside of
    # the jaw stays its own colour.
    f1 = 1.0 if human else (fig.model.muzzle_f or 1.0)

    def m(a: float, y: float) -> float:
        f = (y - fig.crown) / hh
        return min(f - f0, f1 - f, (reach - abs(wrap180(a))) * 0.01)

    pt.flat(loft_region(ctx.view, fig.head.shell(0.03), fig.fy(f0), fig.fy(f1), m), PAINT)


def _raised(ctx: Ctx, pt: Paint, loft: Loft, alpha: float, y: float, ru: float, rv: float, height: float, color: str,
            outline: Optional[float] = None) -> None:
    """A small raised bump on a loft (a scute, a scale): an oval on the
    surface and its top pushed out, as one hull."""
    c = loft.point(alpha, y, 0.0)
    ra = math.radians(alpha)
    n = (math.sin(ra), 0.0, math.cos(ra))
    t = (math.cos(ra), 0.0, -math.sin(ra))
    base = ellipse3(c, t, (0.0, 1.0, 0.0), ru, rv, 10)
    top = ellipse3(add3(c, scale3(n, height)), t, (0.0, 1.0, 0.0), 0.55 * ru, 0.55 * rv, 8)
    if outline is None:
        pt.flat([hull(ctx.p(q) for q in base + top)], color, smooth=True)
    else:
        pt.region([hull(ctx.p(q) for q in base + top)], color, outline=outline, smooth=True)


def _pale(ctx: Ctx) -> bool:
    return luminance(ctx.skin) > 0.75


def _dome(ctx: Ctx, pt: Paint, behind: Paint, c: Vec3, r: Vec3, color: str, *, far: Optional[bool] = None) -> None:
    """A dome of the head that rises above its outline (an eye bump, the
    nostril knob): an ellipsoid half sunk in the head, drawn as the part
    that rises out of it (its sunk half has no outline). When it is on the
    far side of the head, it goes under the head, so only what rises above
    shows (``far`` overrides the test)."""
    fig = ctx.fig
    centre = (0.0, fig.fy(0.4), 0.0)
    pts = [add3(c, (r[0] * math.cos(a) * math.cos(b), r[1] * math.sin(b), r[2] * math.sin(a) * math.cos(b)))
           for a in (2 * math.pi * i / 14 for i in range(14)) for b in (math.radians(d) for d in (-80, -50, -25, 0, 17))]
    if far is None:
        far = ctx.view.depth(sub3(c, centre)) < -0.12 * fig.hh
    p = behind if far else pt
    poly = hull(ctx.p(q) for q in pts)
    p.region([poly], color, smooth=True)
    top = [add3(c, (0.55 * r[0] * math.cos(a), -0.8 * r[1], 0.55 * r[2] * math.sin(a))) for a in (2 * math.pi * i / 10 for i in range(10))]
    p.flat([hull(ctx.p(q) for q in top)], mix(color, "#fffaf0", 0.18), smooth=True)


def _raised(ctx: Ctx, pt: Paint, loft: Loft, alpha: float, y: float, ru: float, rv: float, height: float, color: str,
            outline: Optional[float] = None, square: bool = False) -> None:
    """A small raised bump on a loft (a scale), or with ``square`` a raised
    square plate (a scute): its outline on the surface and its top pushed
    out, as one hull."""
    c = loft.point(alpha, y, 0.0)
    ra = math.radians(alpha)
    n = (math.sin(ra), 0.0, math.cos(ra))
    t = (math.cos(ra), 0.0, -math.sin(ra))
    if square:
        ring = [(math.copysign(abs(math.cos(a)) ** 0.4, math.cos(a)), math.copysign(abs(math.sin(a)) ** 0.4, math.sin(a)))
                for a in (2 * math.pi * i / 16 for i in range(16))]
        base = [add3(c, add3(scale3(t, ru * x), (0.0, rv * y_, 0.0))) for x, y_ in ring]
        top = [add3(add3(c, scale3(n, height)), add3(scale3(t, 0.7 * ru * x), (0.0, 0.7 * rv * y_, 0.0))) for x, y_ in ring]
    else:
        base = ellipse3(c, t, (0.0, 1.0, 0.0), ru, rv, 10)
        top = ellipse3(add3(c, scale3(n, height)), t, (0.0, 1.0, 0.0), 0.55 * ru, 0.55 * rv, 8)
    if outline is None:
        pt.flat([hull(ctx.p(q) for q in base + top)], color, smooth=True)
    else:
        pt.region([hull(ctx.p(q) for q in base + top)], color, outline=outline, smooth=True)


def _alligator_features(ctx: Ctx, pt: Paint, behind: Paint) -> None:
    """The fixed marks of an alligator's head, drawn over its paint:

    * the eye bumps: a dome over each eye that rises above the flat top of
      the head (the eye and its lid ridge are drawn on it by the face);
    * the nostril knob on the tip of the snout, with two nostrils;
    * the edges of the snout's top and the outline of its tip, and a sparse
      pattern of raised scales on its top;
    * an ear slit behind each eye and a row of pits along the upper jaw;
    * square scute plates in rows on the back of the head and the neck,
      which stand out of the outline in a side view."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    lay = fig.face
    pale = _pale(ctx)
    paint = painted(ctx)
    dark = shade(ctx.skin, 0.55)
    edge = mix(style().ink, dark, 0.35)
    ef, ea, tf = lay["eye_f"], lay["eye_alpha"], lay["nose_tip_f"]

    def line(pts, color, width, thresh=0.1) -> None:
        for run in surface_line(ctx, hd, pts, out=0.04, thresh=thresh):
            pt.line(run, color, width, smooth=True)

    # The snout: its top's edges, its tip's outline, sparse scales on its top.
    for sgn in (-1.0, 1.0):
        line([(sgn * lerp(54.0, 50.0, i / 6.0), fig.fy(lerp(0.1, tf + 0.02, i / 6.0))) for i in range(7)], edge, FINE * 0.9)
    line([(a, fig.fy(tf + 0.03 + 0.012 * (abs(a) / 50.0) ** 2)) for a in range(-50, 51, 5)], edge, FINE)
    scale_col = shade(PAINT, 0.12) if paint else shade(ctx.skin, 0.12 if pale else 0.2)
    for r, f in enumerate((0.1, 0.16, 0.22)):
        for a in (-27.0, -9.0, 9.0, 27.0) if r % 2 == 0 else (-18.0, 0.0, 18.0):
            if visible(ctx, a, 0.25):
                _raised(ctx, pt, hd, a, fig.fy(f), 0.03 * hh, 0.024 * hh, 0.012 * hh, scale_col)
    # The nostril knob on the tip, and its nostrils.
    if ctx.view.c > -0.8:
        k0 = add3(hd.point(0.0, fig.fy(tf - 0.04), 0.0), (0.0, -0.02 * hh, -0.2 * hh))
        _dome(ctx, pt, behind, k0, (0.12 * hh, 0.06 * hh, 0.09 * hh), ctx.skin)
        nostril = "#b8707a" if pale else "#141210"
        if ctx.view.c > -0.3:
            for sgn in (-1.0, 1.0):
                c = add3(k0, (sgn * 0.045 * hh, -0.045 * hh, 0.02 * hh))
                q = [ctx.p(add3(c, (0.028 * hh * math.cos(t), 0.0, 0.012 * hh * math.sin(t)))) for t in (2 * math.pi * i / 10 for i in range(10))]
                pt.flat([hull(q)], nostril, smooth=True)
    # The eye bumps, the far one first.
    for sgn in sorted((-1.0, 1.0), key=lambda s: ctx.view.depth(_gator_bump(fig, s))):
        _dome(ctx, pt, behind, _gator_bump(fig, sgn), scale3(GATOR_BUMP, hh), ctx.skin, far=gator_far(ctx, sgn))
    for sgn in (-1.0, 1.0):
        a0 = sgn * (ea + 34.0)
        line([(a0, fig.fy(ef + 0.06)), (a0 + sgn * 5.0, fig.fy(ef + 0.09)), (a0 + sgn * 12.0, fig.fy(ef + 0.1))], dark, FINE * 1.1, thresh=0.15)
    pit = shade(ctx.skin, 0.25 if pale else 0.35)
    for sgn in (-1.0, 1.0):
        for a in (16.0, 30.0, 44.0, 60.0, 74.0):
            if visible(ctx, sgn * a, 0.2):
                pt.dot(ctx.p(hd.point(sgn * a, fig.fy(lay["mouth_f"] - 0.09), 0.04)), 0.012 * hh, pit)
    # Square scute plates in rows on the back of the head and the neck.
    scute = shade(ctx.skin, 0.1)
    rows = {"two": (-162.0, 162.0), "four": (-170.0, -152.0, 152.0, 170.0), "none": ()}[fig.spec.head.scute_rows]
    for al in rows:
        if ctx.view.facing(al) < -0.35:
            continue
        for f in (0.22, 0.42, 0.62, 0.82):
            _raised(ctx, pt, hd, al, fig.fy(f), 0.05 * hh, 0.06 * hh, 0.03 * hh, scute, FINE * 0.55, square=True)
        _raised(ctx, pt, fig.neck, al, fig.chin + 0.12 * hh, 0.045 * hh, 0.055 * hh, 0.025 * hh, scute, FINE * 0.55, square=True)


def _sea_lion_nose(ctx: Ctx, pt: Paint) -> None:
    """A small dark nose pad at the muzzle's tip with two slit nostrils, the
    split down to the mouth, and long whiskers fanned back from the pads."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    lay = fig.face
    tip = lay["nose_tip_f"]
    c = hd.point(0.0, fig.fy(tip + 0.03), 0.01 * hh)
    pad = [add3(c, (0.06 * hh * math.cos(t) * math.cos(u), 0.04 * hh * math.sin(u), 0.035 * hh * math.sin(t) * math.cos(u)))
           for t in (2 * math.pi * i / 10 for i in range(10)) for u in (math.radians(d) for d in (-70, -30, 0, 30, 70))]
    if ctx.view.depth(c) > -0.05 * hh or abs(ctx.view.s) > 0.5:
        pt.region([hull(ctx.p(q) for q in pad)], "#2c2422", smooth=True)
        for sgn in (-1.0, 1.0):
            if ctx.view.facing(sgn * 12.0) > 0.0:
                a = add3(c, (sgn * 0.014 * hh, -0.006 * hh, 0.036 * hh))
                b = add3(c, (sgn * 0.042 * hh, 0.012 * hh, 0.026 * hh))
                pt.line([ctx.p(a), ctx.p(b)], "#0e0a0a", FINE * 1.1, smooth=False)
    dark = shade(ctx.skin, 0.45)
    for run in surface_line(ctx, hd, [(0.0, fig.fy(tip + 0.08)), (0.0, fig.fy(lay["mouth_f"] - 0.01))], out=0.1, thresh=0.25):
        pt.line(run, dark, FINE)
    # Whiskers: pale on a dark coat, dark on a pale one.
    wcol = "#efe7d8" if luminance(ctx.skin) < 0.5 else shade(ctx.skin, 0.5)
    for sgn in (-1.0, 1.0):
        a0 = sgn * 20.0
        reach = fig.spec.head.whiskers
        if not visible(ctx, a0, 0.1):
            continue
        for k, (df, dy) in enumerate(((0.0, -0.03), (0.035, 0.03), (0.07, 0.09), (0.1, 0.15))):
            p0 = hd.point(a0 + sgn * 4.0 * k, fig.fy(tip + 0.08 + df), 0.04)
            mid = add3(p0, scale3((sgn * 0.17 * hh, dy * 0.5 * hh, -0.03 * hh), reach))
            p1 = add3(p0, scale3((sgn * 0.3 * hh, (dy + 0.04) * hh, -0.09 * hh), reach))
            pt.line([ctx.p(p0), ctx.p(mid), ctx.p(p1)], wcol, FINE * 0.7)


def _shaped_bill(ctx: Ctx, pt: Paint, open_: float, *, expression: Optional[Expression] = None) -> None:
    """Draw both mandibles from the same seam in head space."""
    fig, view = ctx.fig, ctx.view
    hh, lay = fig.hh, fig.face
    e = expression or Expression(open=open_)
    y = fig.fy(lay["mouth_f"])
    z = fig.head.point(0., y, 0.)[2] - .073*hh
    length = hh*(lay["beak"]+.073)*(1.-.17*e.round+.035*e.wide)
    # The root stays attached while the soft gape broadens in a grin and
    # contracts into an O. Upper and lower lips share the same seam.
    w = lay["beak_w"]*(1.+.26*e.wide-.13*e.round+.055*max(0.,e.smile))
    h = lay["beak_h"]
    stations = lay.get("bill_sections", ((0.,.180,.143,.088,-.012),(.12,.178,.150,.100,-.010),
                        (.26,.167,.146,.094,-.005),(.43,.143,.127,.073,.003),
                        (.60,.109,.100,.052,.012),(.76,.072,.069,.032,.023),
                        (.90,.035,.035,.016,.032),(.97,.013,.016,.008,.037),
                        (1.,0.,0.,0.,.039)))
    angle = math.radians(40.*max(0., min(1.,open_*(1.+.10*max(0.,e.smile)))))

    def point(st, a, lower=False):
        t, width, up, down, seam = st
        lateral = math.cos(a)
        x = width*w*hh*lateral
        # A smile lifts the soft corners of the gape, not the whole bill.
        # A frown lowers them. Asymmetry is in the character's own frame.
        corner = -(.105*e.smile + .053*e.skew*lateral)*(1.-t)**1.65*abs(lateral)**1.5
        # Only the soft lip is pulled by the cheek. Preserve the upper
        # bill's arched crown when the smiling commissures rise.
        corner *= 1.-.68*math.sin(a)
        # A smiling bill does not turn into a pointed teardrop: the tip
        # moves only slightly, while the lips and cheeks do the acting.
        tip_bend = (.016*e.round + .009*e.smile)*t*t
        dy = hh*(seam + corner + tip_bend + (down if lower else -up)*h*math.sin(a))
        dz = length*t
        if lower:
            # Keep the soft gape corners pinned: opening grows from the
            # root toward the tip, with a small lower-jaw squash.
            dy, dz = (dy + dz*math.sin(angle), dz*math.cos(angle))
        return (x,y+dy,z+dz)

    def poly(sts, angles, lower=False):
        return hull(ctx.p(point(st,a,lower)) for st in sts for a in angles)

    arcs = [math.pi*i/20. for i in range(21)]
    upper, lower = poly(stations,arcs),poly(stations,arcs,True)
    pt.region([lower],light(lay["beak_col"],.28),outline=.32,smooth=True)
    side = 1. if view.s <= 0. else -1.
    near = (0.,.25*math.pi) if side>0 else (.75*math.pi,math.pi)
    p = clip_convex(poly(stations[:5],near,True),lower)
    if len(p)>=3:
        pt.flat([p],shade(light(lay["beak_col"],.28),.13),smooth=True)
    pt.region([upper],lay["beak_col"],outline=.34,smooth=True)
    p = clip_convex(poly(stations[1:-1],(.31*math.pi,.41*math.pi,.5*math.pi,.59*math.pi,.69*math.pi)),upper)
    if len(p)>=3:
        pt.flat([p],light(lay["beak_col"],.15),smooth=True)
    p = clip_convex(poly(stations,near),upper)
    if len(p)>=3:
        pt.flat([p],shade(lay["beak_col"],.065),smooth=True)
    # A muted highlight on the upper horn, following its rounded crown.
    # Its endpoints stop short of the seam and tip instead of bisecting
    # the front of the beak into flat triangular panels.
    arc = (.40*math.pi,.50*math.pi,.60*math.pi)
    p = clip_convex(poly(stations[1:5],arc),upper)
    if len(p)>=3:
        pt.flat([p],light(lay["beak_col"],.21),smooth=True)
    # The opening is a ruled surface between the two commissures. Paint
    # only the camera-facing portion of that surface, after the hulls, so
    # it stays visible from the front as well as in profile.
    if open_ > .015:
        for sign in (-1.,1.):
            if view.facing(sign*48.) <= .10:
                continue
            a=0. if sign>0 else math.pi
            up=[ctx.p(point(st,a)) for st in stations]
            down=[ctx.p(point(st,a,True)) for st in stations]
            gap=up+down[::-1]
            pt.flat([gap],"#3e2527",smooth=True)
            if open_ > .27:
                # A small tongue in the lower third of the aperture. Its
                # positions are interpolated between the same seam curves.
                tongue=[tuple(lerp(x,y,.69) for x,y in zip(up[k],down[k])) for k in (3,4,5,6)]
                tongue += [tuple(lerp(x,y,.92) for x,y in zip(up[k],down[k])) for k in (6,5,4,3)]
                pt.flat([tongue],"#aa6765",smooth=True)
            pt.line(down,"#59484a",.22)
    # Trace the actual gape on the visible side(s). The beak silhouette
    # is a convex envelope, so an explicit commissure preserves the smile
    # curve instead of losing it to that envelope.
    for sign in (-1.,1.):
        a = 0. if sign>0 else math.pi
        if view.facing(sign*48.) > .10:
            seam = [ctx.p(point(st,a)) for st in stations]
            pt.line(seam,"#59484a",.28,smooth=True)
            # The gape begins at the cheek. A short tapered fold extends
            # it over the feathered corner for an intentional cartoon smile.
            if abs(e.smile) > .14 or abs(e.skew) > .18:
                q = point(stations[0],a)
                emotion = e.smile + sign*.5*e.skew
                end = fig.head.point(sign*34.,q[1]-.043*hh*emotion,.026*hh)
                mid = add3(scale3(add3(q,end),.5),(0.,-.015*hh*emotion,.010*hh))
                # Use the actual cheek tone, so the commissure works on
                # both pale and dark plumage rather than drawing a red line.
                coat = _finch_coat_at(ctx,sign*34.,lay["mouth_f"]) if fig.species == "finch" else ctx.skin
                _tapered_contour(pt,[ctx.p(end),ctx.p(mid),ctx.p(q)],shade(coat,.48),.020*hh,root=.02,tip=.80)
        a = .28*math.pi if sign>0 else .72*math.pi
        if view.facing(sign*49.) > .22:
            n = ctx.p(point(stations[2],a))
            tip = ctx.p(point(stations[3],a))
            q = (lerp(n[0],tip[0],.21),lerp(n[1],tip[1],.21))
            pt.line([n,q],"#55494a",.010*hh,fixed=True)


def _beak(ctx: Ctx, pt: Paint, open_: float) -> None:
    """A beak on the front of the head at ``mouth_f``: ``beak`` long,
    ``beak_w`` as wide and ``beak_h`` as deep as a songbird's, in ``beak_col``, its tip turned down
    by ``beak_droop``; a ``cere`` (a pigeon's) is the white puff over its
    base."""
    fig = ctx.fig
    if fig.species in ("finch", "goose"):
        _shaped_bill(ctx, pt, open_)
        return
    hd = fig.head
    hh = fig.hh
    lay = fig.face
    yb = fig.fy(lay["mouth_f"])
    ln = lay.get("beak", 0.34) * hh
    w = lay.get("beak_w", 1.0)
    bh = lay.get("beak_h", 1.0) * w
    col = lay.get("beak_col", "#e0a23a")
    base = [hd.point(a * w, yb + dy * bh * hh, -0.01 * hh) for a in (-22, -11, 0, 11, 22) for dy in (-0.07, 0.07)]
    tip = add3(hd.point(0.0, yb, 0.0), (0.0, (0.02 + lay.get("beak_droop", 0.0)) * hh, ln))
    upper = base + [add3(tip, (0.0, -0.01 * hh, 0.0))]
    upper = [q for q in upper if q[1] <= yb + 0.01 * hh] + [tip]
    lower = [q for q in base if q[1] >= yb] + [tip]
    if open_ > 0.0:
        lower = [add3(q, (0.0, open_ * 0.12 * hh * (1.0 if q is not tip else 1.6), -open_ * 0.02 * hh)) for q in lower]
        gap = hull([ctx.p(q) for q in lower] + [ctx.p(q) for q in base if q[1] >= yb])
        pt.flat([gap], "#5a2a26", smooth=True)
    pt.region([hull(ctx.p(q) for q in lower)], shade(col, 0.15) if luminance(col) > 0.3 else light(col, 0.12), smooth=True, outline=0.45)
    pt.region([hull(ctx.p(q) for q in upper)], col, smooth=True, outline=0.45)
    k = lay.get("cere", 0.0)
    if k > 0.0:
        c = add3(hd.point(0.0, yb - 0.065 * bh * hh, 0.0), (0.0, 0.0, 0.16 * ln))
        puff = _ellipsoid(c, 0.05 * w * hh * k, 0.026 * hh * k, 0.07 * hh * k)
        pt.region([hull(ctx.p(q) for q in puff)], "#e4e0d8", smooth=True, outline=0.3)


# ---- hair ----------------------------------------------------------------------------------------

_SHORT = [(0, 0.19), (28, 0.2), (52, 0.27), (66, 0.56), (78, 0.55), (87, 0.41), (104, 0.43), (124, 0.71), (180, 0.82)]
_TIGHT = [(0, 0.19), (30, 0.2), (55, 0.27), (68, 0.5), (82, 0.42), (106, 0.44), (124, 0.69), (180, 0.79)]
_HAIRLINES: Dict[str, list] = {
    "buzz": [(0, 0.2), (28, 0.21), (52, 0.28), (66, 0.52), (78, 0.5), (87, 0.41), (104, 0.43), (124, 0.68), (180, 0.8)],
    "short": _SHORT,
    "side_part": _SHORT,
    "curly": [(0, 0.2), (28, 0.21), (52, 0.28), (66, 0.55), (78, 0.53), (87, 0.42), (104, 0.44), (124, 0.72), (180, 0.84)],
    "afro": [(0, 0.17), (40, 0.2), (58, 0.3), (70, 0.58), (90, 0.52), (115, 0.58), (140, 0.8), (180, 0.86)],
    "pixie": [(0, 0.31), (22, 0.3), (48, 0.33), (64, 0.58), (78, 0.56), (88, 0.43), (104, 0.45), (124, 0.73), (180, 0.84)],
    "bob": [(0, 0.34), (30, 0.35), (50, 0.4), (60, 0.87), (180, 0.91)],
    "long": [(0, 0.2), (22, 0.21), (46, 0.3), (60, 1.04), (180, 1.04)],
    "ponytail": _TIGHT,
    "bun": _TIGHT,
    "braid": _TIGHT,
    "balding": _SHORT,
    # Highest at the part and lower to each temple (two curtains), the hair
    # over the top of the ear, short at the nape.
    "center_part": [(0, 0.13), (8, 0.155), (20, 0.19), (36, 0.23), (54, 0.31), (64, 0.54), (78, 0.5), (87, 0.4), (104, 0.42),
                    (124, 0.64), (180, 0.74)],
}


def hair_thickness(fig: Figure, style: Optional[str] = None) -> float:
    st, v, hh = style or fig.spec.hair.style, fig.spec.hair.volume, fig.hh
    if st == "nihongami":
        # A wig: as thick on any head.
        return 0.05 * hh
    if fig.species != "human":
        return {"horse": 0.04, "dog": 0.0, "cat": 0.04, "bird": 0.05, "pigeon": 0.0, "goose": 0.0, "sea_lion": 0.0, "alligator": 0.0,
                "finch": 0.0, "rabbit": 0.03, "bear": 0.035, "ram": 0.06, "owl": 0.0, "nautilus": 0.0, "elephant": 0.0, "cephalopod": 0.0, "tortoise": 0.0, "walrus": 0.0}[fig.species] * hh
    if face_construction(fig.spec) == "smooth":
        if st in ("bun", "ponytail", "braid") and fig.spec.hair.crown_volume:
            return (.025 + .085*fig.spec.hair.crown_volume)*hh
        redesigned = {
            "short": .039 + .048*v, "side_part": .046 + .060*v,
            "pixie": .045 + .055*v, "curly": .066 + .085*v,
            "afro": .18 + .14*v,
            "pompadour": .085 + .085*v, "undercut": .065 + .065*v,
            "slicked_back": .024 + .031*v, "swept_waves": .075 + .084*v, "bangs": .044 + .043*v,
            "twin_braids": .025 + .018*v,
        }
        if st in redesigned:
            return redesigned[st] * hh
    from .hairdesign import LEGACY_CUT
    st = LEGACY_CUT.get(st,st)
    return {
        "buzz": 0.012, "short": 0.03 + 0.03 * v, "side_part": 0.035 + 0.035 * v, "curly": 0.05 + 0.06 * v, "afro": 0.16 + 0.12 * v,
        "pixie": 0.035 + 0.025 * v, "bob": 0.045 + 0.04 * v, "long": 0.035 + 0.04 * v, "ponytail": 0.025, "bun": 0.025, "braid": 0.025,
        "balding": 0.022, "bald": 0.0, "center_part": 0.024 + 0.024 * v,
    }.get(st, 0.03) * hh


def _hair_loft(fig: Figure, st: str) -> Loft:
    t = hair_thickness(fig, st)
    sk = fig.skull
    if st not in ("bob", "long"):
        loft = sk.shell(t, cap_top=True)
    else:
        keys = []
        mx = max(kk.rx for kk in sk.keys)
        mzb = max(kk.rzb for kk in sk.keys)
        for kk in sk.keys:
            f = (kk.y - fig.crown) / fig.hh
            if f < 0.45:
                keys.append(RingKey(kk.y, kk.rx + t, kk.rzf + t, kk.rzb + t, kk.cl, kk.cz, kk.sq))
            else:
                hold = smoothstep(0.45, 0.7, f)
                keys.append(RingKey(kk.y, lerp(kk.rx, mx, hold) + t, kk.rzf + t, lerp(kk.rzb, mzb * 0.9, hold) + t, kk.cl, kk.cz, kk.sq))
        if st == "long":
            keys.append(RingKey(fig.fy(1.08), mx + t * 1.1, fig.hh * 0.2, mzb * 0.88 + t, 0.0, -0.08 * fig.hh, 2.0))
        else:
            keys.append(RingKey(fig.fy(0.95), mx + t * 1.05, fig.hh * 0.24, mzb * 0.86 + t, 0.0, -0.05 * fig.hh, 2.0))
        k0 = sk.keys[0]
        keys[0] = RingKey(k0.y - t, 0.0, 0.0, 0.0, k0.cl, k0.cz, k0.sq)
        loft = Loft(keys)
    if st in ("curly", "afro"):
        amp = t * (0.28 if st == "curly" else 0.18)
        n = 9 if st == "curly" else 11

        def scallop(alpha: float, y: float, _amp=amp, _n=n, _hh=fig.hh) -> float:
            return _amp * (0.5 + 0.5 * math.sin(math.radians(alpha * _n) + y / _hh * 18.0))

        loft.bumps.append(scallop)
    if st == "center_part":
        # Each half of the hair swells a little where it turns back from the
        # part, so the front of the head shows the parting as a notch.
        amp = (0.025 + 0.02 * fig.spec.hair.volume) * fig.hh

        def wings(alpha: float, y: float, _amp=amp, _fig=fig) -> float:
            f = (y - _fig.crown) / _fig.hh
            return _amp * gauss(abs(wrap180(alpha)), 24.0, 16.0) * smoothstep(-0.02, 0.06, f) * (1.0 - smoothstep(0.16, 0.3, f))

        loft.bumps.append(wings)
    return loft


def _hair_margin(fig: Figure, st: str) -> Callable[[float, float], float]:
    if fig.species == "horse":
        def m(alpha: float, y: float) -> float:
            al = abs(wrap180(alpha))
            f = (y - fig.crown) / fig.hh
            forelock = min((26.0 - al) * 0.01, 0.31 - f)
            ridge = min(0.2 - abs(math.sin(math.radians(al))), 0.42 - f if al < 90 else 0.62 - f)
            return max(forelock, ridge)

        return m
    if fig.species == "ram":
        # The wool of the poll: a cap over the crown, between the horns.
        return lambda alpha, y: 0.2 - (y - fig.crown) / fig.hh - 0.06 * (abs(wrap180(alpha)) / 180.0) + 0.02 * math.cos(math.radians(alpha * 9.0))
    if fig.species in ("dog", "cat", "rabbit", "bear"):
        return lambda alpha, y: 0.1 - (y - fig.crown) / fig.hh + 0.02 * math.cos(math.radians(alpha * 7.0))
    knots = _HAIRLINES.get(st, _SHORT)
    if fig.spec.body.age > 0.6 and st not in ("bob", "long", "pixie"):
        rec = 0.08 * (fig.spec.body.age - 0.6) / 0.4
        knots = [(a, f - rec * max(0.0, 1.0 - a / 70.0)) for a, f in knots]

    def m(alpha: float, y: float) -> float:
        al = abs(wrap180(alpha))
        f = (y - fig.crown) / fig.hh
        v = interp_knots(al, knots) - f
        if st == "balding":
            v = min(v, (al - 66.0) * 0.004, f - interp_knots(al, [(66, 0.4), (100, 0.3), (180, 0.24)]))
        return v

    return m


def hair_parts(ctx: Ctx, style: str, feature: str) -> List[Part]:
    """The hair of ``style`` (on an animal: its mane, tuft or crest)."""
    fig = ctx.fig
    out = []
    if fig.species == "horse":
        # A horse's mane is part of its neck, whatever style the spec names.
        return _mane_parts(ctx, feature)
    if style == "nihongami":
        return _nihongami_parts(ctx, feature)
    if style == "bald" or fig.model.hair == "none":
        return out
    pt = ctx.new()
    col = ctx.hair
    from . import hairdesign
    if not hairdesign.supported(fig,style):
        style = hairdesign.LEGACY_CUT.get(style,style)
    far = ctx.new()
    if hairdesign.supported(fig, style):
        if style == "buzz":
            col = mix(ctx.hair, ctx.skin, 0.4)
        hairdesign.paint(ctx, pt, style, hair_thickness(fig, style), col, far=far)
    elif fig.species == "bird":
        _crest(ctx, pt, col)
    else:
        loft = _hair_loft(fig, style)
        m = _hair_margin(fig, style)
        if style == "buzz" and fig.species == "human":
            col = mix(ctx.hair, ctx.skin, 0.4)
        elif fig.species in ("rabbit", "bear"):
            # A crown tuft of the coat itself, only tinged by the hair
            # colour: a contrasting cap on fur reads as a toupee.
            col = mix(ctx.skin, ctx.hair, 0.25)
        elif fig.species == "ram":
            # The wool of the poll, pale whatever the face.
            col = mix("#ece3cf", ctx.hair, 0.2)
        polys = loft_region(ctx.view, loft, loft.top, loft.bottom, m, step=0.4)
        if polys:
            pt.region(polys, col)
            pt.flat(column_bands(ctx.view, loft, loft.top, loft.bottom, m, side="left", frac=0.22, cap=0.1 * fig.hh, step=0.4), shade(col, 0.24))
            if style not in ("buzz", "balding"):
                pt.flat(column_bands(ctx.view, loft, loft.top, loft.bottom, m, side="right", frac=0.1, cap=0.05 * fig.hh, step=0.4, y_from=0.02,
                                     y_to=0.4), light(col, 0.22))
            if fig.species == "human" and style == "center_part":
                _center_part_lines(ctx, pt, loft, m, col)
            elif fig.species == "human" and style not in ("buzz", "balding", "afro"):
                sh = shade(col, 0.32)
                for a0 in (-150, -110, -70, -35, 0, 35, 70, 110, 150, 180):
                    pts = []
                    for i in range(9):
                        f = lerp(0.06, 1.1, i / 8.0)
                        y = fig.fy(f)
                        if y > loft.bottom or m(a0 + 6 * math.sin(i), y) < 0.02:
                            break
                        pts.append((a0 + 8.0 * math.sin(i * 0.7), y))
                    for run in surface_line(ctx, loft, pts, out=0.05, thresh=0.2):
                        if len(run) >= 3:
                            pt.line(run, sh, FINE * 0.9)
            if style == "side_part" and visible(ctx, 32.0, 0.15):
                for run in surface_line(ctx, loft, [(32.0, fig.fy(f)) for f in (0.02, 0.07, 0.12, 0.18)], out=0.05):
                    pt.line(run, shade(col, 0.4), FINE)
    if pt.els:
        out.append(Part("hair", "head", 52.0, pt.els, "Hair", feature=feature))
    if far.els:
        out.append(Part("hair_far", "head", 36.0, far.els, "Hair - Far Curtain",
                        feature=feature, backing_for="hair"))
    if style == "twin_braids" and hairdesign.supported(fig,style):
        # The braid roots sit under the scalp and the tails have their own
        # depth layers. Both are replaceable, head-bound tracks.
        masses=hairdesign.twin_braids(fig,hair_thickness(fig,style))
        order=sorted(masses,key=lambda m: ctx.view.depth(m.loft.point(0.,m.bands[0][1])))
        for i,mass in enumerate(order):
            braid=ctx.new()
            hairdesign.paint_gathered_mass(ctx,braid,'braid',mass,col)
            # The ties sit below the hair and the tail lies over the chest.
            # On a turn the far tail goes under the torso; behind, the
            # front-draped ends are hidden by the body, not painted on it.
            z=(1. if ctx.view.c<-.20 or (abs(ctx.view.s)>.65 and i==0)
               else 46.+.1*i)
            if braid.els:
                out.append(Part("hair_braid_far" if i==0 else "hair_braid_near",
                                "head",z,braid.els,"Hair - Braid",feature=feature,backing_for="hair"))
        return out
    if style == "long" and hairdesign.supported(fig, style):
        back = ctx.new()
        hairdesign.paint_long_back(ctx, back, hair_thickness(fig, style), col)
    elif style in hairdesign.GATHERED and hairdesign.supported(fig, style):
        back = ctx.new()
        hairdesign.paint_gathered(ctx, back, style, hair_thickness(fig, style), col)
    else:
        back = hair_back(ctx, style)
    if back.els:
        gathered = style in hairdesign.GATHERED and hairdesign.supported(fig, style)
        # When looking at the back of the head, the tie and gathered mass
        # are nearer than the scalp. In front/profile they remain behind it.
        z = 53. if gathered and ctx.view.c < -.20 else (1. if ctx.view.c > .3 else 36.)
        out.append(Part("hair_back", "head", z, back.els, "Hair - Back", feature=feature))
    return out


def _center_part_lines(ctx: Ctx, pt: Paint, loft: Loft, m: Callable[[float, float], float], col: str) -> None:
    """The part down the middle of the head, and the combed lines that leave
    it and curve back over each side."""
    fig = ctx.fig
    sh = shade(col, 0.32)
    for k, a0 in enumerate((5.0, 14.0, 26.0, 40.0)):
        for sgn in (-1.0, 1.0):
            pts = []
            for i in range(9):
                u = i / 8.0
                a, y = sgn * (a0 + 95.0 * u), fig.fy(0.05 + 0.03 * k + 0.3 * u * u)
                if m(a, y) < 0.02:
                    break
                pts.append((a, y))
            for run in surface_line(ctx, loft, pts, out=0.05, thresh=0.2):
                if len(run) >= 3:
                    pt.line(run, sh, FINE * 0.9)
    if visible(ctx, 0.0, 0.15):
        for run in surface_line(ctx, loft, [(0.0, fig.fy(f)) for f in (0.0, 0.05, 0.1, 0.15, 0.19)], out=0.05):
            pt.line(run, shade(col, 0.5), FINE * 1.3)


def _ellipsoid(c: Vec3, rx: float, ry: float, rz: float) -> List[Vec3]:
    return [add3(c, (rx * math.cos(a) * math.cos(b), ry * math.sin(b), rz * math.sin(a) * math.cos(b)))
            for a in (2 * math.pi * i / 14 for i in range(14)) for b in (math.radians(d) for d in (-75, -45, -15, 15, 45, 75))]


def _nihongami_parts(ctx: Ctx, feature: str) -> List[Part]:
    """The geisha's up-do (nihongami, a shimada), worn like a wig on any
    head: smooth lacquered hair swept up from a front puff (maegami), swelling
    out over the temples (bin) and at the nape (tabo), to a topknot of two
    lobes tied in the middle (mage) with a band (tegara). On it, the
    ornaments (kanzashi) ``hair.ornaments`` asks for, in order: a comb in
    front of the knot, a bar through it, a cluster of blossoms on the left,
    a ball pin on the right, silver strips hanging on the right, a ball pin
    on the left. The ornaments are not symmetric: the mirrored figure
    (``View.mirrored``) wears them on the other side, so a left view made
    from it keeps them where they are.

    On a head whose eyes sit high (an animal's), the hairline in front goes
    up with the brows, so the wig never covers the eyes."""
    fig = ctx.fig
    hh = fig.hh
    sk = fig.skull
    col = ctx.hair
    hs = fig.spec.hair
    orn = hs.ornament_color or fig.spec.outfit.accent_color
    t = hair_thickness(fig, "nihongami")
    d = min(0.0, fig.face["brow_f"] - 0.395)
    knots = [(0, 0.2), (35, 0.22), (60, 0.36), (85, 0.5), (110, 0.56), (140, 0.74), (180, 0.8)]
    knots = [(a, max(0.03, f + d * (1.0 - smoothstep(90.0, 150.0, a)))) for a, f in knots]
    f_front, f_side = knots[0][1], interp_knots(85.0, knots)

    def f_of(y: float) -> float:
        return (y - fig.crown) / hh

    def puffs(alpha: float, y: float) -> float:
        f = f_of(y)
        al = wrap180(alpha)
        v = 0.09 * gauss(f, f_front + 0.03, 0.06) * gauss(al, 0.0, 32.0)
        v += 0.13 * gauss(f, f_side - 0.08, 0.11) * (gauss(al, 82.0, 26.0) + gauss(al, -82.0, 26.0))
        v += 0.19 * gauss(f, 0.64, 0.1) * gauss(wrap180(al - 180.0), 0.0, 34.0)
        return hh * v

    wig = sk.shell(t, cap_top=True)
    wig.bumps.append(puffs)

    def m(alpha: float, y: float) -> float:
        return interp_knots(abs(wrap180(alpha)), knots) - f_of(y)

    top = sk.top - t
    cz = sk.section(fig.fy(0.05)).cz
    view = ctx.view
    centre = (0.0, fig.fy(0.4), cz)
    # (depth toward the camera, painter); the far ones go under the wig.
    items: List[Tuple[float, Callable[[Paint], None]]] = []

    def lobe(c: Vec3, rx: float, ry: float, rz: float, color: str) -> None:
        pts = _ellipsoid(c, rx, ry, rz)

        def paint(p: Paint, _pts=pts, _c=c, _ry=ry) -> None:
            p.region([hull(ctx.p(q) for q in _pts)], color, smooth=True)
            if color == col:
                cx, cy = ctx.p(add3(_c, (0.0, -0.45 * _ry, 0.0)))
                p.dot((cx + 0.15 * rx, cy), 0.28 * min(rx, _ry), light(col, 0.28))

        items.append((view.depth(c), paint))

    lobe((0.0, top - 0.085 * hh, cz + 0.03 * hh), 0.17 * hh, 0.1 * hh, 0.13 * hh, col)
    lobe((0.0, top - 0.06 * hh, cz - 0.24 * hh), 0.16 * hh, 0.11 * hh, 0.14 * hh, col)
    lobe((0.0, top - 0.07 * hh, cz - 0.1 * hh), 0.12 * hh, 0.085 * hh, 0.04 * hh, orn)
    lacquer, gold, silver = "#241815", "#d4b04a", "#c9ccc8"

    def comb(p: Paint) -> None:
        c = (0.0, top - 0.005 * hh, cz + 0.17 * hh)
        arc = [add3(c, (0.2 * hh * math.cos(a), -0.085 * hh * math.sin(a), dz)) for a in (math.pi * i / 12 for i in range(13))
               for dz in (-0.012 * hh, 0.012 * hh)]
        p.region([hull(ctx.p(q) for q in arc)], lacquer, outline=FINE)
        p.line([ctx.p(add3(c, (0.17 * hh * math.cos(a), -0.068 * hh * math.sin(a), 0.014 * hh))) for a in (math.pi * i / 10 for i in range(11))],
               gold, FINE * 1.2)

    def kogai(p: Paint) -> None:
        a, b = (-0.3 * hh, top - 0.07 * hh, cz - 0.1 * hh), (0.3 * hh, top - 0.07 * hh, cz - 0.1 * hh)
        p.region([capsule(ctx.p(a), ctx.p(b), 0.02 * hh, 0.02 * hh)], lacquer, outline=FINE)
        for q in (a, b):
            p.dot(ctx.p(q), 0.025 * hh, gold)

    # The ornaments' x on this view's figure (the other side on the mirror).
    X = view.lateral

    def hana(p: Paint) -> None:
        base = (X * 0.2 * hh, top + 0.03 * hh, cz + 0.06 * hh)
        for dx, dy, dz in ((0.0, 0.0, 0.0), (0.05, 0.05, -0.03), (-0.02, 0.07, 0.04), (0.06, -0.03, 0.05), (0.03, 0.1, 0.0)):
            c = add3(base, (X * dx * hh, dy * hh, dz * hh))
            for i in range(5):
                a = math.pi / 2 + i * 2 * math.pi / 5
                p.dot(ctx.p(add3(c, (0.03 * hh * math.cos(a), 0.03 * hh * math.sin(a), 0.0))), 0.024 * hh, orn)
            p.dot(ctx.p(c), 0.012 * hh, gold)
        for dz in (-0.02, 0.03):
            a = add3(base, (X * 0.06 * hh, 0.12 * hh, dz * hh))
            b = add3(a, (X * 0.01 * hh, 0.16 * hh, 0.0))
            p.line([ctx.p(a), ctx.p(b)], gold, FINE * 0.7, smooth=False)
            p.dot(ctx.p(b), 0.018 * hh, orn)

    def tama(sx: float) -> Callable[[Paint], None]:
        def paint(p: Paint) -> None:
            ball = (sx * 0.17 * hh, top - 0.13 * hh, cz - 0.27 * hh)
            stick = add3(ball, (-sx * 0.12 * hh, 0.1 * hh, 0.04 * hh))
            p.line([ctx.p(ball), ctx.p(stick)], gold, FINE * 1.1, smooth=False)
            p.region([[ctx.p(q) for q in ellipse3(ball, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 0.04 * hh, 0.04 * hh, 12)]], orn, outline=FINE)
            p.dot(ctx.p(add3(ball, (0.012 * hh, -0.014 * hh, 0.03 * hh))), 0.01 * hh, "#f8f4ec")
        return paint

    def bira(p: Paint) -> None:
        base = (-X * 0.21 * hh, top + 0.02 * hh, cz + 0.02 * hh)
        p.dot(ctx.p(base), 0.03 * hh, silver)
        for i in range(5):
            end = add3(base, (X * (-0.04 + 0.02 * i) * hh, 0.17 * hh, (0.04 - 0.02 * i) * hh))
            p.line([ctx.p(base), ctx.p(end)], silver, FINE * 0.8, smooth=False)

    placed = [((0.0, top, cz + 0.17 * hh), comb), ((0.0, top - 0.07 * hh, cz - 0.1 * hh), kogai), ((X * 0.2 * hh, top, cz + 0.06 * hh), hana),
              ((-X * 0.17 * hh, top - 0.13 * hh, cz - 0.27 * hh), tama(-X)), ((-X * 0.21 * hh, top, cz + 0.02 * hh), bira),
              ((X * 0.17 * hh, top - 0.13 * hh, cz - 0.27 * hh), tama(X))]
    behind: List[Callable[[Paint], None]] = []
    for anchor, fn in placed[:max(0, min(6, hs.ornaments))]:
        dd = view.depth(sub3(anchor, centre))
        if dd < -0.3 * hh and anchor[1] > top - 0.02 * hh:
            behind.append(fn)
        else:
            items.append((view.depth(anchor), fn))
    pt = ctx.new()
    for fn in behind:
        fn(pt)
    polys = loft_region(view, wig, wig.top, wig.bottom, m, step=0.4)
    if polys:
        pt.region(polys, col)
        pt.flat(column_bands(view, wig, wig.top, wig.bottom, m, side="left", frac=0.2, cap=0.08 * hh, step=0.4), shade(col, 0.3))
        pt.flat(column_bands(view, wig, wig.top, wig.bottom, m, side="right", frac=0.12, cap=0.05 * hh, step=0.4, y_from=0.1, y_to=0.6),
                light(col, 0.22))
    for _d, fn in sorted(items, key=lambda it: it[0]):
        fn(pt)
    return [Part("hair", "head", 52.0, pt.els, "Hair", feature=feature)] if pt.els else []


def _crest(ctx: Ctx, pt: Paint, col: str) -> None:
    """A bird's crest (``spec.CRESTS``), its feathers ``head.crest_size`` long."""
    fig = ctx.fig
    hh = fig.hh
    sk = fig.skull
    kind, size = fig.spec.head.crest, fig.spec.head.crest_size
    if kind == "none":
        return
    w = 0.025 * hh  # a feather's half width side to side, so it reads from the front
    if kind == "fan":
        # Five feathers standing up from the crown and opening from the brow
        # back to the nape, broad in profile and narrow from the front.
        for i, ang in enumerate((-8.0, 18.0, 44.0, 70.0, 96.0)):
            ln = (0.34 - 0.03 * abs(i - 1)) * size
            base = sk.point(0.0, fig.fy(0.05 + 0.025 * i), 0.0)
            r = math.radians(ang)
            tip = add3(base, (0.0, -ln * hh * math.cos(r), -ln * hh * math.sin(r)))
            quad = [add3(base, (-w, 0.0, 0.0)), add3(base, (w, 0.0, 0.0)), add3(base, (0.0, 0.0, -0.08 * hh)), tip]
            pt.region([hull(ctx.p(q) for q in quad)], shade(col, 0.05 * abs(i - 1)), smooth=True)
        return
    if kind == "swept":
        # One long point raked back off the crown, a shorter one under it.
        for i, ln in enumerate((0.46, 0.3)):
            ln *= size
            base = sk.point(0.0, fig.fy(0.05 + 0.07 * i), 0.0)
            tip = add3(base, (0.0, -ln * hh * 0.55, -ln * hh * 0.95))
            quad = [add3(base, (-w, 0.0, 0.0)), add3(base, (w, 0.0, 0.0)), add3(base, (0.0, 0.04 * hh, -0.14 * hh)), tip]
            pt.region([hull(ctx.p(q) for q in quad)], col if i == 0 else shade(col, 0.12), smooth=True)
        return
    for i, (a_off, ln) in enumerate(((0.0, 0.3), (-12.0, 0.24), (12.0, 0.24))):
        if size != 1.0:
            ln *= size
        base = sk.point(a_off, fig.fy(0.06 + 0.05 * i), 0.0)
        tip = add3(base, (0.0, -ln * hh * 0.7, -ln * hh * 0.75))
        side = add3(base, (0.0, 0.0, -0.1 * hh))
        tri = [base, add3(base, (0.03 * hh, 0.0, 0.03 * hh)), tip, side]
        pt.region([hull(ctx.p(q) for q in tri)], col if i == 0 else shade(col, 0.12), smooth=True)


def _mane_parts(ctx: Ctx, feature: str) -> List[Part]:
    """A horse's mane: a ridge of hair along the back of the neck, from
    behind the ears to the shoulders. The part above the head's carried
    neck (``draw.NECK_SLEEVE``) turns with the head; the part below stays
    with the body; the two overlap, so a turn of the head leaves no gap."""
    from .draw import NECK_SLEEVE, NECK_UPPER_Z

    fig = ctx.fig
    hh = fig.hh
    nk = fig.neck
    sk = fig.skull
    col = ctx.hair

    def ring(y: float, width: float, out_: float) -> RingKey:
        src = nk.section(y) if y >= nk.top else sk.section(y)
        back = src.cz - src.rzb
        return RingKey(y, width * hh, 0.05 * hh, out_ * hh, 0.0, back + 0.02 * hh, 2.0)

    y0 = fig.fy(0.12)
    y_s = nk.top + (nk.bottom - nk.top) * NECK_SLEEVE
    ys = [lerp(y0, nk.bottom - 0.02 * hh, i / 9.0) for i in range(10)]
    keys = [ring(y, 0.075 - 0.02 * (i / 9.0), 0.09 - 0.03 * (i / 9.0)) for i, y in enumerate(ys)]
    lf = Loft(keys)
    front = ctx.view.c > 0.3
    out = []
    for name, bone, a, b, z in (("hair_mane", "head", lf.top, y_s + 0.06 * hh, 1.0 if front else NECK_UPPER_Z + 0.1),
                                ("hair_mane_low", "torso", y_s - 0.06 * hh, lf.bottom, 1.0 if front else 26.5)):
        pt = ctx.new()
        shaded_region(ctx, pt, lf, a, b, col, shade_frac=0.3, shade_cap=0.04 * hh)
        if pt.els:
            out.append(Part(name, bone, z, pt.els, "Mane" + (" (turns with the head)" if bone == "head" else ""), feature=feature))
    return out


def hair_back(ctx: Ctx, style: str) -> Paint:
    fig = ctx.fig
    pt = ctx.new()
    st = style
    col = ctx.hair
    hh = fig.hh
    t = hair_thickness(fig, style)
    sk = fig.skull
    if fig.species != "human":
        return pt
    if st == "long":
        mx = max(kk.rx for kk in sk.keys)
        back = fig.torso.section(fig.y_sh).rzb
        end = fig.chin + (0.7 + 1.9 * fig.spec.hair.length) * hh
        cz_back = -(back + 1.4)
        keys = [
            RingKey(fig.fy(0.45), mx + t, 0.18 * hh, 0.2 * hh, 0.0, -0.28 * hh, 2.0),
            RingKey(fig.chin, mx + t + 0.03 * hh, 0.12 * hh, 0.16 * hh, 0.0, -0.36 * hh, 2.0),
            RingKey(fig.y_sh, mx + t + 0.12 * hh, 1.6, 1.8, 0.0, cz_back, 2.0),
            RingKey(end - 0.15 * hh, mx + t + 0.08 * hh, 1.4, 1.6, 0.0, cz_back - 0.4, 2.0),
            RingKey(end, (mx + t) * 0.72, 1.2, 1.4, 0.0, cz_back - 0.4, 2.0),
        ]
        lf = Loft(keys)
        shaded_region(ctx, pt, lf, lf.top, lf.bottom, col, shade_frac=0.24, shade_cap=0.12 * hh)
        sh = shade(col, 0.32)
        for a0 in (-60, -30, 0, 30, 60, 150, 180, -150):
            pts = [(a0 + 6 * math.sin(i), lerp(fig.chin, end - 0.2 * hh, i / 6.0)) for i in range(7)]
            for run in surface_line(ctx, lf, pts, out=0.05, thresh=0.2):
                pt.line(run, sh, FINE * 0.9)
        return pt
    if st in ("ponytail", "braid"):
        tie = sk.point(180.0, fig.fy(0.36), t + 0.2)
        mid = add3(tie, (0.0, 0.25 * hh, -0.09 * hh))
        end = add3(mid, (0.0, (0.3 + 0.7 * fig.spec.hair.length) * hh, 0.03 * hh))
        if st == "ponytail":
            pt.region([capsule(ctx.p(tie), ctx.p(mid), 0.075 * hh, 0.095 * hh), capsule(ctx.p(mid), ctx.p(end), 0.095 * hh, 0.035 * hh)], col)
            pt.flat([capsule_band(ctx.p(mid), ctx.p(end), 0.095 * hh, 0.035 * hh, 0.035 * hh)], shade(col, 0.24))
        else:
            n = 6
            for i in range(n):
                c = add3(mid, scale3(sub3(end, mid), i / (n - 1)))
                r = 0.1 * hh * (1.0 - 0.45 * i / n)
                pt.region([capsule(ctx.p(add3(c, (0, -r * 0.8, 0))), ctx.p(add3(c, (0, r * 0.8, 0))), r, r * 0.9)], col if i % 2 == 0 else shade(col, 0.12))
            pt.region([capsule(ctx.p(tie), ctx.p(mid), 0.1 * hh, 0.1 * hh)], col)
        pt.region([capsule(ctx.p(add3(tie, (0, -0.02 * hh, 0))), ctx.p(add3(tie, (0, 0.03 * hh, -0.015 * hh))), 0.06 * hh, 0.06 * hh)],
                  fig.spec.outfit.accent_color, outline=FINE)
        return pt
    if st == "bun":
        c = add3(sk.point(180.0, fig.fy(0.2), t + 0.12 * hh), (0.0, -0.04 * hh, 0.0))
        r = (0.15 + 0.04 * fig.spec.hair.volume) * hh
        sphere = [add3(c, (r * math.cos(a) * math.cos(b), r * math.sin(b), r * math.sin(a) * math.cos(b)))
                  for a in (2 * math.pi * i / 12 for i in range(12)) for b in (math.radians(d) for d in (-80, -40, 0, 40, 80))]
        pt.region([hull(ctx.p(q) for q in sphere)], col, smooth=True)
        cx, cy = ctx.p(c)
        pt.line([(cx + r * 0.6 * math.cos(a), cy + r * 0.6 * math.sin(a)) for a in (math.radians(d) for d in range(150, 300, 30))],
                shade(col, 0.32), FINE)
    return pt


# ---- facial hair --------------------------------------------------------------------------------


def facial_hair_parts(ctx: Ctx) -> List[Part]:
    fig = ctx.fig
    kind = fig.spec.hair.facial
    if kind == "none" or fig.species != "human":
        return []
    if face_construction(fig.spec) == "smooth" or kind in FACIAL_HAIR_VARIANTS:
        from .facial_details import paint_beard
        return paint_beard(ctx)
    pt = ctx.new()
    hd = fig.head
    hh = fig.hh
    mf = fig.face["mouth_f"]
    tip = fig.face["nose_tip_f"]
    mw = fig.face["mouth_alpha"]

    def f_of(y: float) -> float:
        return (y - fig.crown) / hh

    def lips_out(a: float, y: float) -> float:
        f = f_of(y)
        if kind == "full_beard" and fig.spec.hair.beard_length > 0:
            return (wrap180(a)/(mw*1.13))**2 + ((f-mf-.024)/.068)**2 - 1.0
        return max(abs(wrap180(a)) - mw * 1.05, (f - (mf + 0.05)), (mf - 0.022) - f) * 3.0

    def beard(a: float, y: float) -> float:
        al = abs(wrap180(a))
        f = f_of(y)
        cheek = interp_knots(al, [(0, 0.69), (22, 0.71), (42, 0.68), (62, 0.6), (78, 0.53), (96, 0.53)])
        return min((cheek - f) * -1.0, (100.0 - al) * 0.01)

    def mustache(a: float, y: float) -> float:
        al = abs(wrap180(a))
        f = f_of(y)
        u = al / (mw * 1.15)
        if kind == "full_beard" and fig.spec.hair.beard_length > 0:
            u = al / (mw * 1.45)
            return min((1-u)*.065, f-(mf-.090+.037*u*u),
                       mf+.012+.032*u*u-f)
        return min((1.0 - u) * 0.05, f - (mf - 0.052 + 0.03 * u * u), (mf - 0.008 + 0.025 * u * u) - f)

    def goatee(a: float, y: float) -> float:
        return min((21.0 - abs(wrap180(a))) * 0.01, f_of(y) - (mf + 0.035))

    def chops(a: float, y: float) -> float:
        al = abs(wrap180(a))
        f = f_of(y)
        return min((al - 52.0) * 0.01, (98.0 - al) * 0.01, f - 0.46, 0.86 - f)

    col = ctx.hair
    beard_loft = Loft(list(hd.keys) + [RingKey(fig.fy(1.07), 0.08 * hh, 0.26 * hh, 0.0, 0.0, 0.05 * hh, 2.0)], list(hd.bumps), shape_preserving=hd.shape_preserving)
    if kind == "full_beard" and fig.spec.hair.beard_length > 0:
        length = fig.spec.hair.beard_length
        # Keep the cheek and mouth surface. Extend the chin as one beard,
        # with a tapered cross-section, instead of adding a second piece.
        top = fig.fy(0.83)
        root = hd.section(top)
        end = 1.04 + 0.70 * length
        beard_loft = Loft([k for k in hd.keys if k.y < top] + [
            RingKey(top, root.rx, root.rzf, root.rzb, root.cl, root.cz, root.sq),
            RingKey(fig.fy(0.99), 0.32 * hh, 0.38 * hh, 0.14 * hh, 0, 0.04 * hh, 2),
            RingKey(fig.fy(1.0 + (end - 1.0) * 0.53), 0.24 * hh, 0.31 * hh, 0.075 * hh, 0, 0.07 * hh, 2),
            RingKey(fig.fy(end), 0.023 * hh, 0.06 * hh, 0.015 * hh, 0, 0.19 * hh, 2),
        ], list(hd.bumps), shape_preserving=True)
    if kind == "stubble":
        pt.flat(loft_region(ctx.view, beard_loft.shell(0.12), fig.fy(0.5), fig.fy(1.0), all_of(beard, lips_out)), mix(ctx.skin, dark_of(ctx.hair), 0.18))
    if kind == "full_beard":
        sh = beard_loft.shell(0.35 + 0.02 * hh)
        shaded_region(ctx, pt, sh, fig.fy(0.5), sh.bottom, col, all_of(beard, lips_out), shade_frac=0.25, shade_cap=0.08 * hh)
        if fig.spec.hair.beard_length > 0:
            for a in (-78, -47, -17, 19, 49, 76):
                start = fig.fy(0.93)
                span = beard_loft.bottom - start
                strand = [(a, start), (a * 0.86, start + 0.36 * span),
                          (a * 0.72 + 4, start + 0.72 * span), (a * 0.55 + 10, start + 0.9 * span)]
                for run in surface_line(ctx, sh, strand, out=0.035, thresh=0.24):
                    pt.line(run, shade(col, 0.22), FINE * 0.65, smooth=True)
    if kind == "goatee":
        sh = beard_loft.shell(0.3)
        shaded_region(ctx, pt, sh, fig.fy(mf), sh.bottom, col, goatee, shade_frac=0.25, shade_cap=0.05 * hh)
    if kind == "chops":
        shaded_region(ctx, pt, hd.shell(0.3), fig.fy(0.44), fig.fy(0.88), col, chops, shade_frac=0.2, shade_cap=0.05 * hh)
    if kind in ("mustache", "goatee", "full_beard"):
        extended = kind == "full_beard" and fig.spec.hair.beard_length > 0
        if extended:
            surface = hd.shell(.60)
            # Two moustache lobes, rooted immediately below the nose.
            # Their pointed outer ends blend into the cheek beard. The
            # small mouth expression remains independently animated.
            for sgn in (-1.,1.):
                landmarks = [(0,mf-.070),(9,mf-.091),(20,mf-.073),
                             (30,mf-.038),(39,mf+.027),(31,mf+.057),
                             (17,mf+.035),(5,mf+.004),(0,mf-.015)]
                poly = [ctx.p(surface.point(sgn*a,fig.fy(f),.12))
                        for a,f in landmarks if ctx.view.facing(sgn*a) > .025]
                if len(poly) >= 4:
                    pt.region([poly],col,outline=FINE*.63,smooth=True)
                for run in surface_line(ctx,surface,[(sgn*a,fig.fy(f)) for a,f in
                        [(4,mf-.045),(13,mf-.054),(24,mf-.018),(33,mf+.024)]],out=.15,thresh=.13):
                    pt.line(run,shade(col,.21),FINE*.58,smooth=True)
        else:
            shaded_region(ctx, pt, hd.shell(0.45), fig.fy(tip + 0.03), fig.fy(mf), col, mustache, shade_frac=0.2, shade_cap=0.04 * hh)
    if not pt.els:
        return []
    # Facial hair lies over the mouth's corners but under its open shapes.
    return [Part("face_beard", "head", 54.5, pt.els, "Facial Hair", feature=f"facial_hair:{kind}")]


#: An alligator's eye bump: its radii (parts of ``hh``), and the direction
#: its eye looks (forward, out to the side and up).
GATOR_BUMP = (0.12, 0.1, 0.14)
GATOR_LOOK = (0.5, -0.45, 0.75)


def _toward_camera(view: View) -> Vec3:
    """The unit direction from the figure to the camera (with its pitch)."""
    cp = math.sqrt(max(0.0, 1.0 - view.sp * view.sp))
    return (-view.s * cp, -view.sp, view.c * cp)


def _gator_bump(fig: Figure, sgn: float) -> Vec3:
    """The centre of the alligator's eye bump on side ``sgn``."""
    hh, lay = fig.hh, fig.face
    e = fig.head.point(sgn * lay["eye_alpha"], fig.fy(lay["eye_f"]), 0.0)
    return add3(e, (-sgn * 0.02 * hh, -0.03 * hh, -0.05 * hh))


def gator_far(ctx: Ctx, sgn: float) -> bool:
    """Whether the alligator's eye bump on side ``sgn`` is on the far side of
    the head's midline: it and its eye then go under the head, and only
    what rises above the head's outline shows."""
    return ctx.fig.species == "alligator" and -_gator_bump(ctx.fig, sgn)[0] * ctx.view.s < -0.03 * ctx.fig.hh


def _eye_frame(fig: Figure, g: Dict[str, object]):
    """An alligator's eye is on the outer face of its eye bump, not on the
    head's ring (that ring goes round the long snout and would pull the eye
    along it). Returns the eye's centre, its forward and down directions on
    the bump, its normal, and the length of one degree of ``alpha``."""
    sgn = 1.0 if g["alpha"] > 0 else -1.0
    hh = fig.hh
    n = norm3((sgn * GATOR_LOOK[0], GATOR_LOOK[1], GATOR_LOOK[2]))
    r = scale3(GATOR_BUMP, hh)
    s = 1.0 / math.sqrt(sum((n[i] / r[i]) ** 2 for i in range(3)))
    centre = add3(_gator_bump(fig, sgn), scale3(n, s))
    fwd = norm3((-sgn * n[2], 0.0, sgn * n[0]))
    down = norm3(cross3(n, fwd))
    if down[1] < 0.0:
        down = scale3(down, -1.0)
    half = abs(g["inner"][0] - g["outer"][0]) / 2.0
    return centre, fwd, down, n, (g["ew"] / 2.0) / max(1e-6, half)


def _facial_surface_angle(fig: Figure, a: float, y: float) -> float:
    """Transfer a frontal landmark's transverse location to the face ring.

    A ring's superellipse exponent shapes its surface but should not change
    the spacing of the artist's eyes and brows. Use the unsculpted skull's
    transverse coordinate, and invert the face ring's transverse equation.
    Small radial relief is applied afterwards by Loft.point.
    """
    x = fig.skull.point(a, y)[0]
    if hasattr(fig.head, "alpha_for_x"):
        return fig.head.alpha_for_x(x, y)
    ring = fig.head.section(y)
    u = max(-1.0, min(1.0, (x - ring.cl) / max(1e-6, ring.rx)))
    return math.degrees(math.asin(math.copysign(abs(u) ** (ring.sq / 2.0), u)))


def _eye_point(fig: Figure, g: Dict[str, object], a: float, y: float, out: float = 0.0) -> Vec3:
    """The point of eye ``g`` at (``a``, ``y``) pushed ``out`` along its
    normal: on the head's surface, or on an alligator's eye bump."""
    if fig.species != "alligator":
        if _anatomical(fig):
            a = _facial_surface_angle(fig, a, y)
        return fig.head.point(a, y, out)
    centre, fwd, down, n, k = _eye_frame(fig, g)
    sgn = 1.0 if g["alpha"] > 0 else -1.0
    c = _gator_bump(fig, sgn)
    r = scale3(GATOR_BUMP, fig.hh)
    reach = math.sqrt(sum((centre[i] - c[i]) ** 2 for i in range(3)))
    d = norm3(add3(add3(n, scale3(fwd, -sgn * (a - g["alpha"]) * k / reach)), scale3(down, (y - g["y"]) / reach)))
    return add3(c, scale3(d, 1.0 / math.sqrt(sum((d[i] / r[i]) ** 2 for i in range(3))) + out))


def _ocular_frame(fig: Figure, g: Dict[str, object]):
    """The eye's horizontal canthus chord and outward normal, in head space.

    Cache on the temporary eye geometry. The frame does not move with gaze,
    expression or viewing angle.
    """
    if 'ocular_frame' not in g:
        p = _eye_point(fig, g, g['inner'][0], g['y'])
        q = _eye_point(fig, g, g['outer'][0], g['y'])
        tangent = norm3(sub3(q, p))
        normal = (tangent[2], 0., -tangent[0])
        if normal[2] < 0.:
            normal = scale3(normal, -1.)
        g['ocular_frame'] = (scale3(add3(p, q), .5), tangent, normal,
                             .5 * math.dist(p, q))
    return g['ocular_frame']


def _ocular_point(fig: Figure, g: Dict[str, object], a: float, y: float,
                  out: float = 0.0) -> Vec3:
    """A shallow spherical cap blended into the existing facial surface.

    Fit the cap to the canthus chord, and move the facial point toward it
    along the chord normal. Both corners stay attached. The exposed dome
    is bounded; no new protrusion is added to the skull loft. The aperture,
    iris and lid edges share this patch, but brows and skin folds do not.
    """
    skin = _eye_point(fig, g, a, y, out)
    start, end = g['inner'][0], g['outer'][0]
    t = (a-start)/(end-start)
    if not 0. < t < 1.:
        return skin
    c, tangent, normal, half = _ocular_frame(fig, g)
    if half < 1e-6:
        return skin
    d = sub3(skin, c)
    u = sum(x*z for x,z in zip(d, tangent))
    depth = sum(x*z for x,z in zip(d, normal))
    radius = 2.35 * half
    radicand = radius**2-u*u-d[1]**2
    if radicand <= 0.:
        return skin
    cap = math.sqrt(radicand)-math.sqrt(radius**2-half**2)
    blend = smoothstep(0., .18, t) * (1.-smoothstep(.82, 1., t))
    delta = max(0., min(.17*half, cap-depth)) * blend
    return add3(skin, scale3(normal, delta))


def _ocular_iris_frame(fig: Figure, g: Dict[str, object], e: Expression):
    """Corneal direction is mostly forward, not the oblique facial plane.

    Both eyes use the same head-space gaze vector. Retain a little of the
    canthus normal to keep stylized eyes readable at small sprite sizes.
    The resulting foreshortening is geometric, not a per-view scale knob.
    """
    _, _, normal, _ = _ocular_frame(fig, g)
    gx, gy = e.gaze
    n = norm3((.52*normal[0]+.45*gx, -.34*gy, .48+.52*normal[2]))
    u = norm3((n[2],0.,-n[0]))
    v = cross3(n,u)
    c = _ocular_point(fig,g,*g['center'],.035)
    return c,u,v,n


def _ocular_iris_disk(ctx: Ctx, frame, radius: float, scale: float = 1.,
                      offset: Point = (0.,0.), samples: int = 28) -> List[Point]:
    """Project a gently curved iris disk, clipping its own grazing rim.

    The iris is a small corneal cap centred on the embedded ocular patch.
    It faces the gaze direction, not the surface normal of the skull.
    Do not draw its backside when the character looks away from a view.
    """
    c,u,v,n = frame
    curvature = 3.2*radius
    camera = _toward_camera(ctx.view)

    def sample(q):
        x,y = q
        z = math.sqrt(max(0.,curvature**2-x*x-y*y))
        radial = add3(add3(scale3(u,x),scale3(v,y)),scale3(n,z))
        p = add3(c,sub3(radial,scale3(n,curvature)))
        facing = sum(a*b for a,b in zip(radial,camera))
        return p,facing

    points = [(radius*(offset[0]+scale*math.cos(math.tau*i/samples)),
               radius*(offset[1]+scale*math.sin(math.tau*i/samples)))
              for i in range(samples)]
    out = []
    for a,b in zip(points[-1:]+points[:-1],points):
        pa,fa = sample(a)
        pb,fb = sample(b)
        if (fa >= 0.) != (fb >= 0.):
            # Refine the facing boundary in the disk's own coordinates.
            lo,hi = a,b
            for _ in range(10):
                mid = ((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5)
                _,fm = sample(mid)
                if (fm >= 0.) == (fa >= 0.):
                    lo = mid
                else:
                    hi = mid
            out.append(ctx.p(sample(((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5))[0]))
        if fb >= 0.:
            out.append(ctx.p(pb))
    return hull(out)


def _curved_eyes(ctx: Ctx) -> bool:
    return (ctx.fig.species == 'human' and
            face_construction(ctx.fig.spec) == 'smooth' and not painted(ctx))


def _wrapped(ctx: Ctx, g: Dict[str, object], q: Vec3) -> Vec3:
    """``q`` on an alligator's eye bump, moved onto the bump's rim (as the
    camera sees it) when it is on the side turned away: the eye wraps round
    the bump and is cut by its outline."""
    if ctx.fig.species != "alligator":
        return q
    sgn = 1.0 if g["alpha"] > 0 else -1.0
    c = _gator_bump(ctx.fig, sgn)
    r = scale3(GATOR_BUMP, ctx.fig.hh)
    d = sub3(q, c)
    w = _toward_camera(ctx.view)
    toward = sum(d[i] * w[i] for i in range(3))
    if toward >= 0.0:
        return q
    d = norm3(sub3(d, scale3(w, toward)))
    return add3(c, scale3(d, 1.0 / math.sqrt(sum((d[i] / r[i]) ** 2 for i in range(3)))))


def _eye_shown(ctx: Ctx, g: Dict[str, object], thresh: float) -> bool:
    """Whether eye ``g`` faces the camera enough to draw. An alligator's eye
    is on a bump and shows a sliver until it is well past the bump's rim."""
    if ctx.fig.species != "alligator":
        return visible(ctx, _facial_surface_angle(ctx.fig, g["alpha"], g["y"]) if _anatomical(ctx.fig) else g["alpha"], thresh)
    n = _eye_frame(ctx.fig, g)[3]
    return sum(n[i] * w for i, w in enumerate(_toward_camera(ctx.view))) > 0.0


def _eye_normal(fig: Figure, g: Dict[str, object]) -> Vec3:
    return (0.0, 0.0, 1.0) if fig.species != "alligator" else _eye_frame(fig, g)[3]


def _eye_runs(ctx: Ctx, g: Dict[str, object], pts: Sequence[Tuple[float, float]], out: float, thresh: float) -> List[List[Point]]:
    """``surface_line`` for marks at the eye (brows, lid paint): an
    alligator's go on its eye bump."""
    if ctx.fig.species != "alligator":
        if _anatomical(ctx.fig):
            pts = [(_facial_surface_angle(ctx.fig, a, y), y) for a,y in pts]
        return surface_line(ctx, ctx.fig.head, pts, out=out, thresh=thresh)
    if not _eye_shown(ctx, g, thresh):
        return []
    return [[ctx.p(_wrapped(ctx, g, _eye_point(ctx.fig, g, a, y, out))) for a, y in pts]]


# ---- the face's parts --------------------------------------------------------------------------


def _eye_geometry(fig: Figure, sgn: float, e: Expression, *, finch_globe: bool = False) -> Dict[str, object]:
    s = fig.spec.face
    hh = fig.hh
    lay = fig.face
    shape = s.eye_shape if fig.species == "human" else {"horse": "almond", "dog": "round", "cat": "almond", "bird": "round", "pigeon": "round", "goose": "hooded",
                                                                "sea_lion": "round", "alligator": "almond", "finch": "round", "rabbit": "round",
                                                                "bear": "round", "ram": "almond", "owl": "round", "nautilus": "round", "elephant": "almond", "cephalopod": "almond", "tortoise": "almond", "walrus": "round"}[fig.species]
    ratio = {"almond": 0.42, "round": 0.56, "narrow": 0.3, "hooded": 0.36, "downturned": 0.42, "upturned": 0.42}[shape]
    if fig.species == "human":
        ratio *= family_of(fig.spec).face.eye_open * s.eye_opening
    ew = lay["eye_w"] * hh * (1.04 if shape == "almond" else 1.0)
    if fig.species == "finch":
        ratio = .88
    if fig.species == "walrus":
        ratio = .72
    ratio = lay.get("eye_open", ratio)
    eh = ew * ratio
    ac = sgn * lay["eye_alpha"]
    ye = fig.fy(lay["eye_f"])
    r = fig.skull.section(ye).rx
    d = math.degrees((ew / 2.0) / max(1e-6, r))
    inward = -sgn
    if fig.species == "finch":
        d = min(d, abs(ac)*.65)
        ew = 2.*r*math.radians(d)
    tilt = {"downturned": 0.22, "upturned": -0.22}.get(shape, -0.04) * eh
    if fig.species in ("cat", "alligator"):
        tilt = -0.25 * eh
    top_lift = eh * (0.5 if shape != "round" else 0.52)
    bot = eh * (0.42 if shape != "round" else 0.5)
    if _anatomical(fig):
        tilt = -.17 * eh if shape not in ("downturned", "upturned") else tilt
        top_lift *= 1.08
        bot *= .79
    if fig.species == 'human' and face_construction(fig.spec) == 'smooth':
        # Limit the inner corner by the spacing knob. A large-eye/narrow-set
        # combination must not cross the nasal bridge.
        requested_d = d
        d = min(d, abs(ac)*.78)
        if family_of(fig.spec).face.cartoon:
            # The limit applies to most cartoon eyes. A size below 1 must
            # still make them smaller.
            d *= min(1., s.eye_size)
        # The width limit must also bound aperture height. Previously the
        # height retained the oversized requested width, producing a tall
        # circular eye squeezed into a narrow orbital opening.
        fitted_ratio = d/max(1e-6,requested_d)
        height_fit = .40 + .60*fitted_ratio
        eh *= height_fit
        top_lift *= height_fit
        bot *= height_fit
        if shape not in ("downturned", "upturned"):
            tilt = eh * {"almond": -.075, "round": -.025, "hooded": -.04,
                         "narrow": -.055}.get(shape, -.04)
        if shape == 'round':
            # Keep rounded eyes distinct without a tall circular opening
            # that reads as a vertical oval when seen from the side.
            eh *= .91
            top_lift *= .91
            bot *= .91
        eh *= 1.11
        # Round eyes are more open than almonds, but should not become
        # oversized vertical ovals when the head turns into profile.
        top_lift *= {"hooded": 1.08, "narrow": 1.13, "round": 1.12}.get(shape, 1.24)
        bot *= {"hooded": 1.26, "narrow": 1.20, "round": 1.14}.get(shape, 1.31)
        if family_of(fig.spec).face.cartoon:
            # A cartoon eye is a large, open shape. It stays calm because the
            # iris is large and the upper lid rests on it.
            top_lift *= {"round": 1.12, "narrow": .92, "hooded": .96}.get(shape, 1.06)
            bot *= {"round": 1.10, "narrow": .92}.get(shape, 1.04)
        # Actual width after the inner-corner limit; the iris must use this
        # rather than the requested (possibly clamped) aperture width.
        ew = 2.*r*math.radians(d)
    # The lids: a lowered upper lid comes down, a wide eye opens up, a
    # squint brings the lower lid up.
    top = top_lift * (1.0 - 0.95 * max(0.0, e.lid)) + eh * 0.3 * max(0.0, -e.lid)
    bot = bot * (1.0 - 0.55 * e.squint)
    if fig.species == "finch":
        aperture = 1. if finch_globe else fig.spec.head.eye_aperture
        top *= aperture
        # Raised cheeks actually occlude the globe in a smile. The lower
        # lid can curve up through the canthus line, rather than just
        # shrinking a circular pupil. Preserve a positive aperture.
        bot = eh * max(-.04, .46 - .48*e.squint - .14*max(0.,e.smile)) * (.55 + .45*aperture)
        top = max(-bot+.12*eh, top*(1.+.18*max(0.,-e.lid)))
        # Angry inner corners and worried outer corners tilt oppositely.
        tilt += .34*eh*e.brow_inner
    if fig.species == 'human' and face_construction(fig.spec) == 'smooth':
        # A smiling cheek lifts the lower lid without moving the canthi.
        bot *= 1.0 - .13 * max(0., e.smile)
        # Raised cheek can occlude the globe above the canthus line.
        # Keep the two curves separated, including at maximal squint.
        c = s.cheek_acting * e.cheek_raise
        local_lid = max(-.6,min(1.,e.lid + .55*sgn*e.lid_skew))
        top = top_lift * (1.0 - .95*max(0.,local_lid)) + eh*.3*max(0.,-local_lid)
        bot = max(-.48*top + .018*eh,bot - eh*.39*c)
    else:
        local_lid = e.lid
    gx, gy = e.gaze
    centre_bias = .085 if fig.species == "human" and face_construction(fig.spec) == "smooth" else .10
    return {
        "inner": (ac + inward * d, ye),
        "outer": (ac - inward * d, ye + tilt),
        "top": (ac + inward * 0.12 * d, ye - top),
        "bottom": (ac + inward * 0.05 * d, ye + bot),
        "center": (ac + inward * centre_bias * d + gx * 0.45 * d, ye - gy * eh * 0.28 - (eh * (0.07 if family_of(fig.spec).face.cartoon else 0.05) if centre_bias < .10 else 0.)),
        "cartoon": fig.species == "human" and family_of(fig.spec).face.cartoon,
        "alpha": ac, "eh": eh, "ew": ew, "y": ye, "shape": shape, "lid": local_lid, "squint": e.squint,
    }


def _quad_curve(a: Point, m: Point, b: Point, n: int = 8) -> List[Point]:
    """Points from ``a`` to ``b`` on the parabola through ``m`` (at the middle)."""
    c = (2 * m[0] - (a[0] + b[0]) / 2, 2 * m[1] - (a[1] + b[1]) / 2)
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]))
    return out


def _human_lid_curve(g: Dict[str, object], upper: bool) -> List[Point]:
    """A tapered, asymmetric eyelid in the shared azimuth/height domain.

    The upper lid rises sooner near the inner canthus; the lower lid is
    fullest toward the outer half. Preserve corners and expression height,
    so the iris, fold, and occlusion all use the same aperture.
    """
    a, b = (g['inner'], g['outer']) if upper else (g['outer'], g['inner'])
    m = g['top'] if upper else g['bottom']
    # A single smooth warp (instead of two different half-sines) gives a
    # softer upper arc and a rounded lower lid without a kink at its peak.
    skew = .26 if upper else .18
    exponent = {'round': .88, 'narrow': 1.18, 'hooded': 1.04}.get(g['shape'], 1.0)
    if g.get('cartoon'):
        # One clean arc for each lid, as a pen draws it. The skew of a real
        # lid bends a large eye out of shape.
        skew = .08 if upper else 0.
        exponent = {'round': .62, 'narrow': .92, 'hooded': .80}.get(g['shape'], .74)
    peak = (2.*.5)/(1.+skew+math.sqrt((1.+skew)**2-2.*skew))
    dy = m[1] - lerp(a[1],b[1],peak)
    result = []
    for i in range(17):
        t = i/16
        q = t + skew*t*(1.-t)
        envelope = 0. if i in (0,16) else math.sin(math.pi*q)**exponent
        result.append((lerp(a[0],b[0],t), lerp(a[1],b[1],t)+dy*envelope))
    # The two lids share the very same canthi, including at floating-point
    # precision. Avoid a subpixel gap from lerp(a, b, 1).
    result[0], result[-1] = a, b
    return result


def _slice_curve(points: Sequence[Point], start: float, end: float) -> List[Point]:
    """Slice a uniformly sampled parametric curve, retaining endpoints."""
    n = len(points)-1
    def at(t):
        k = min(n-1, int(t*n))
        f = t*n-k
        return tuple(lerp(a,b,f) for a,b in zip(points[k],points[k+1]))
    return [at(start)] + [p for i,p in enumerate(points) if start < i/n < end] + [at(end)]


def _visible_eye_span(ctx: Ctx, g: Dict[str, object]) -> Tuple[float,float]:
    """Visible interval of the opening on the head's socket envelope.

    Use projected ring intersections, not a fixed azimuth cutoff: nasal
    relief can actually hide a far eyelid. Cache by aperture geometry for
    all expressions and blink. Pitch does not affect the horizontal ray.
    """
    key = (g["alpha"],g["inner"][0],g["outer"][0],g["y"])
    cache = ctx.extra.setdefault("visible_eye_spans", {})
    if key in cache:
        return cache[key]
    hd, view = ctx.fig.head, ctx.view
    y = g["y"]
    curved = _curved_eyes(ctx)
    # On the far side, a visible mid-ring alone is not sufficient: the
    # nose may hide the bottom of the opening while the centre is visible.
    # Sample three heights of the socket envelope, shared by expressions.
    heights = [y]
    far_eye = curved and g['alpha']*view.s > 1e-6
    if far_eye:
        heights += [y-.28*g['eh'],y+.28*g['eh']]
        from .face_visibility import visibility_for
        occ=visibility_for(ctx)
    rings = []
    for height in heights:
        ring = [(view.project(p)[0],view.depth(p)) for _,p in hd.ring(height,144)]
        rings.append((height,ring,min(x for x,_ in ring),max(x for x,_ in ring)))

    def is_visible(t):
        a = lerp(g["inner"][0],g["outer"][0],t)
        for height,ring,left_edge,right_edge in rings:
            p = _eye_point(ctx.fig,g,a,height,.04)
            x = view.project(p)[0]
            # Leave room for the lid ink at the silhouette. Test the
            # socket, not the raised cornea, to hide the far eye correctly.
            if not left_edge + .22 <= x <= right_edge - .22:
                return False
            if far_eye:
                # The far socket and eyewear see the same pitched head
                # surface, not just the unpitched horizontal eye ring.
                q=occ.projected(p)
                if q[2]<occ.depth(q[0],q[1])-.005*ctx.fig.hh:
                    return False
                continue
            front = -math.inf
            for (x0,d0),(x1,d1) in zip(ring,ring[1:]+ring[:1]):
                if min(x0,x1) <= x <= max(x0,x1) and abs(x1-x0)>1e-8:
                    front = max(front,lerp(d0,d1,(x-x0)/(x1-x0)))
            if view.depth(p) < front-(.035 if curved else .06):
                return False
        return True
    # Choose the largest connected visible interval; refine the boundary
    # rather than quantizing it to the initial angular sampling.
    samples = [i/32 for i in range(33)]
    visible_runs = []
    start = None
    for i,t in enumerate(samples):
        shown = is_visible(t)
        if shown and start is None:
            start = t
            if i:
                a,b=samples[i-1],t
                for _ in range(6):
                    m=(a+b)/2
                    if is_visible(m): b=m
                    else: a=m
                start=b
        if start is not None and (not shown or i==32):
            end=t
            if not shown:
                a,b=samples[i-1],t
                for _ in range(6):
                    m=(a+b)/2
                    if is_visible(m): a=m
                    else: b=m
                end=a
            visible_runs.append((start,end)); start=None
    result=max(visible_runs,key=lambda v:v[1]-v[0],default=(0.,0.))
    cache[key]=result
    return result


def _eye_shapes(ctx: Ctx, g: Dict[str, object]) -> Optional[Dict[str, List[Point]]]:
    hd = ctx.fig.head
    # Finch eyes wrap around the head: the inner corner may still be
    # visible even when the centre of the far eye is past the grazing edge.
    if ctx.fig.species != "finch" and not _eye_shown(ctx, g, 0.18):
        return None
    if ctx.fig.species == "finch":
        # Both lid margins follow the skull and meet at the same canthi.
        # Squinting raises the cheek without shrinking the underlying globe.
        a0,y0 = g["inner"]
        a1,y1 = g["outer"]
        mid = (y0+y1)*.5
        upper = max(.02*g["eh"],mid-g["top"][1])
        lower = max(g["bottom"][1]-mid,-upper+.09*g["eh"])
        rows = []
        for i in range(25):
            u=i/24
            a=lerp(a0,a1,u)
            if ctx.view.facing(a) <= .10:
                continue
            y=lerp(y0,y1,u)
            bell=math.sin(math.pi*u)**.83
            rows.append((ctx.p(hd.point(a,y-upper*bell,.028)),
                         ctx.p(hd.point(a,y+lower*bell,.028))))
        if len(rows)<7:
            return None
        # A near-tangent sliver should not become a detached, fully round
        # eye. It is the same aperture clipped by the head's facing arc.
        top=[r[0] for r in rows]
        bot=[r[1] for r in reversed(rows)]
        return {"top":top,"bottom":bot,"shape":top+bot}
    if _anatomical(ctx.fig):
        # Curve the lids in the anatomical (azimuth, height) domain first,
        # then project every point. In the old method only four points were
        # projected and a screen-space parabola connected them. In oblique
        # views that could form a vertical eye independent of the orbit.
        # Use the shared eye surface for both lids and the iris.
        if face_construction(ctx.fig.spec) == "smooth":
            top3 = _human_lid_curve(g, True)
            bot3 = _human_lid_curve(g, False)
        else:
            top3 = _quad_curve(g["inner"], g["top"], g["outer"], n=12)
            bot3 = _quad_curve(g["outer"], g["bottom"], g["inner"], n=12)
        # At a grazing view, trim the aperture against the head's visible
        # angular arc. Both lids share the same interval; no independent
        # clamping of their landmarks. The rest is hidden by the head.
        lo, hi = _visible_eye_span(ctx, g)
        if hi-lo < .10:
            return None
        top3 = _slice_curve(top3, lo, hi)
        bot3 = _slice_curve(bot3, 1-hi, 1-lo)
        point = _ocular_point if _curved_eyes(ctx) else _eye_point
        top = [ctx.p(point(ctx.fig,g,a,y,.025)) for a,y in top3]
        bot = [ctx.p(point(ctx.fig,g,a,y,.025)) for a,y in bot3]
        return {"top": top, "bottom": bot,
                "shape": top + bot[1 if hi == 1 else 0 : -1 if lo == 0 else None]}
    if ctx.fig.species == "human" and family_of(ctx.fig.spec).face.eye_style == "outlined":
        # A large outlined far eye is pressed inside the head's outline.
        lim = 78.0
        g = dict(g, **{k: (max(-lim, min(lim, wrap180(g[k][0] + ctx.view.yaw))) - ctx.view.yaw, g[k][1]) for k in ("inner", "outer", "top", "bottom")})
    P = {k: ctx.p(_wrapped(ctx, g, _eye_point(ctx.fig, g, *g[k], 0.06))) for k in ("inner", "outer", "top", "bottom")}
    if "eye_open" in ctx.fig.face and g["shape"] == "round":
        # An open round eye is an oval through the four points, not a lozenge.
        def lid(a: Point, m: Point, b: Point) -> List[Point]:
            mid = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
            q = [math.pi * i / 12.0 for i in range(13)]
            return [(mid[0] + (a[0] - mid[0]) * math.cos(t) + (m[0] - mid[0]) * math.sin(t),
                     mid[1] + (a[1] - mid[1]) * math.cos(t) + (m[1] - mid[1]) * math.sin(t)) for t in q]

        top, bot = lid(P["inner"], P["top"], P["outer"]), lid(P["outer"], P["bottom"], P["inner"])
        return {"top": top, "bottom": bot, "shape": top + bot[1:-1]}
    top = _quad_curve(P["inner"], P["top"], P["outer"])
    bot = _quad_curve(P["outer"], P["bottom"], P["inner"])
    return {"top": top, "bottom": bot, "shape": top + bot[1:-1]}



def _tapered_contour(pt: Paint, points: Sequence[Point], color: str, width: float,
                     *, root: float = .20, tip: float = .10) -> None:
    """A filled, variable-width contour with tapered ends."""
    if len(points) < 3:
        pt.line(points, color, width * .55, fixed=True)
        return
    left, right = [], []
    for i, (x, y) in enumerate(points):
        a, b = points[max(0,i-1)], points[min(len(points)-1,i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        n = math.hypot(dx,dy) or 1.
        t = i/(len(points)-1)
        envelope = lerp(root, tip, t) + (1.-lerp(root,tip,t))*math.sin(math.pi*t)**.65
        r = width * .5 * envelope
        left.append((x-dy/n*r,y+dx/n*r))
        right.append((x+dy/n*r,y-dx/n*r))
    pt.flat([left+right[::-1]], color, smooth=True)


def _animated_malar_plane(ctx: Ctx, pt: Paint, g: Dict[str, object], e: Expression) -> None:
    """Animated cel plane on the existing head, not a new head silhouette."""
    fig, view = ctx.fig, ctx.view
    c = fig.spec.face.cheek_acting * e.cheek_raise
    if c < .045 or view.c < .10:
        return
    sign = 1. if g['alpha'] > 0 else -1.
    a0 = abs(_facial_surface_angle(fig,g['alpha'],g['y'])) + 9.
    if view.facing(sign*a0) < .23:
        return
    centre = fig.face['eye_f'] + .096 - .024*c
    def field(a,y):
        u = (sign*a-a0)/(14.+5.*c)
        f = (y-fig.crown)/fig.hh
        mid = centre - .035*u + .009*u*u
        return 1.-u*u-((f-mid)/(.018+.010*c))**2
    skin = _smooth_skin_tone(ctx,sign*a0,fig.fy(centre))
    polys = loft_region(view,fig.head,fig.fy(centre-.073),fig.fy(centre+.073),field,step=fig.hh/110.)
    pt.flat([simplify(p,tol=.025) for p in polys],shade(skin,.07+.10*c))


def _cartoon_eye(ctx: Ctx, pt: Paint, g: Dict[str, object], e: Expression, sh, clipped, upper, heavy: float, dark: str) -> None:
    """The eye of a hand-drawn cartoon: a flat white, a flat iris with a large
    pupil and one highlight, and an ink line that is heavy on the upper lid.

    The upper lid rests on the iris. Only fear and surprise lift it clear."""
    fig = ctx.fig
    skin = face_skin(ctx)
    eh, eye = g['eh'], sh['shape']
    white = mix('#fbf3e8', skin, .10 + .14*(1.-min(1., luminance(skin)/.75)))
    pt.flat([eye], white)
    # One flat shadow of the lid on the white.
    under = [(a, y + eh*.17*math.sin(math.pi*i/(len(upper)-1))) for i, (a, y) in enumerate(upper)]
    clipped(upper + under[::-1], mix(white, dark, .24))
    ry = min(.36*g['ew'], eh * fig.face['iris'] * {'round': 1.34, 'narrow': 1.30}.get(g['shape'], 1.42))
    frame = _ocular_iris_frame(fig, g, e)

    def disk(scale, color, offset=(0., 0.), samples=28):
        cut = clip_convex(eye, _ocular_iris_disk(ctx, frame, ry, scale, offset, samples))
        if len(cut) >= 3:
            pt.flat([cut], color)

    iris = fig.spec.palette.eyes
    # A very dark iris is one shape with its pupil, as an animator inks it.
    # Solid ink looks larger than a coloured iris, so it is drawn smaller.
    plain = luminance(iris) <= .16
    disk(.93 if plain else 1., dark)
    if not plain:
        disk(.88, light(iris, .10))
        disk(.50*e.pupil, dark)
    else:
        # A warm crescent below the pupil keeps a dark eye from being a hole.
        disk(.80, mix(iris, '#8a5230', .55))
        disk(.74, dark, (0., -.15))
    disk(.25, '#fffdf6', (-.27, -.32), 16)
    lash = family_of(fig.spec).face.lash * (1.18 if fig.female else 1.)
    _tapered_contour(pt, sh['top'], dark, .62*lash*heavy, root=.30, tip=.62)
    _tapered_contour(pt, sh['bottom'], dark, .17*heavy, root=.10, tip=.45)


def _smooth_eye_paint(ctx: Ctx, pt: Paint, g: Dict[str, object], e: Expression, sh) -> None:
    """Paint the exposed globe, lid margins and the surrounding skin.

    Lids follow the embedded globe. The iris is a gaze-oriented corneal
    cap on it, clipped to the actual projected aperture. The lid shadow
    and medial canthus are authored and clipped in the local eye domain.
    """
    fig = ctx.fig
    skin = face_skin(ctx)
    lid_skin = _smooth_skin_tone(ctx,g["alpha"],g["y"])
    look = family_of(fig.spec)
    # The lash line is ink, as heavy as the ink of the figure around it.
    heavy = max(1., look.style.outline) * fig.spec.face.eye_ink_weight
    dark = mix(shade(skin,.66),look.style.ink,.72)
    top, bottom = sh['top'], sh['bottom']
    _animated_malar_plane(ctx,pt,g,e)
    if g['lid'] > .85:
        _tapered_contour(pt, top, dark, .39*heavy)
        return
    eye = sh['shape']
    clip = hull(eye)
    if len(clip) < 3:
        return
    lo, hi = _visible_eye_span(ctx,g)
    upper = _slice_curve(_human_lid_curve(g, True), lo, hi)
    lower = _slice_curve(_human_lid_curve(g, False), 1.-hi, 1.-lo)
    local_clip = hull(upper + lower)
    eh = g['eh']

    def ocular(a, y):
        return ctx.p(_ocular_point(fig, g, a, y, .025))

    def skin_point(a, y):
        return ctx.p(_eye_point(fig, g, a, y, .025))

    def clipped(poly, color):
        cut = clip_convex(poly, local_clip)
        if len(cut) >= 3:
            cut = clip_convex([ocular(a,y) for a,y in cut], clip)
            if len(cut) >= 3:
                pt.flat([cut], color)

    if look.face.cartoon:
        _cartoon_eye(ctx, pt, g, e, sh, clipped, upper, heavy, dark)
        return

    # Thin lid volumes join the globe to the surrounding skin, tapering
    # at both canthi and at any view-clipped edge of the far eye.
    def lid_rim(domain, edge, upper_lid, extent, color):
        n = len(domain)-1
        if n < 2:
            return
        margin = []
        for i,(a,y) in enumerate(domain):
            t = lerp(lo,hi,i/n) if upper_lid else lerp(1.-hi,1.-lo,i/n)
            full = max(0., math.sin(math.pi*t))**.8
            full *= smoothstep(0., .18, i/n)*(1.-smoothstep(.82,1.,i/n))
            width = extent*eh*full
            margin.append(skin_point(a,y-width if upper_lid else y+width))
        pt.flat([edge+margin[::-1]],color)

    lid_rim(upper,top,True,.32,shade(lid_skin,.055))
    lid_rim(upper,top,True,.16,shade(lid_skin,.12))
    lid_rim(lower,bottom,False,.21,light(lid_skin,.035))
    lid_rim(lower,bottom,False,.085,mix(lid_skin,'#f0c5ae',.10))
    # The white of an eye is in the shade of the brow. Pure white on dark skin
    # is the brightest thing on the figure and reads as a stare.
    r_, g_, b_ = (int(skin.lstrip('#')[i:i+2],16) for i in (0,2,4))
    depth = 1.-min(1.,(.299*r_+.587*g_+.114*b_)/190.)
    sclera = mix('#fbf3e8', skin, .10+.16*depth)
    pt.flat([eye], sclera)
    # Shadow follows the upper lid in the local domain, not a translated
    # screen-space curve. The iris remains over the shadow.
    shade_edge = [(a,y+eh*.19*math.sin(math.pi*i/(len(upper)-1)))
                  for i,(a,y) in enumerate(upper)]
    clipped(upper+shade_edge[::-1],mix(sclera, shade(skin,.25), .42))
    # At rest both lids cut the iris, so no white shows above or below it.
    # A wide-open eye (surprise, fear) then differs from a calm one.
    scale = {'round': 1.17, 'narrow': 1.34}.get(g['shape'], 1.38)
    ry = min(.37*g['ew'], eh * fig.face['iris'] * scale)
    frame = _ocular_iris_frame(fig,g,e)

    def disk(scale=1., offset=(0.,0.), samples=28, color='#fff8ee'):
        projected = _ocular_iris_disk(ctx,frame,ry,scale,offset,samples)
        # Clip the actual aperture to the convex projected disk, rather
        # than expanding the aperture to its convex hull. A far eye can
        # be concave after projection: do not paint over its eyelids.
        cut = clip_convex(eye,projected)
        if len(cut) >= 3:
            pt.flat([cut],color)

    iris = fig.spec.palette.eyes
    disk(color=shade(iris,.55))
    disk(.84,color=iris)
    # Light enters from above and lights the lower part of the iris.
    disk(.58,(0.,.24),color=light(iris,.20))
    disk(.50*e.pupil,color='#17110f')
    disk(.19,(-.26,-.32),16)
    # Rounded medial canthus: use the actual inner segments of both lids
    # rather than an independent painted triangle.
    if lo < .025 and hi > .16:
        t = min(.105, .28*(hi-lo))
        u = _slice_curve(_human_lid_curve(g, True), lo, t)
        l = _slice_curve(_human_lid_curve(g, False), 1.-t, 1.-lo)
        clipped(u+l, mix(skin,'#bc7768',.43))
    lash = family_of(fig.spec).face.lash if fig.female else 1.
    _tapered_contour(pt, top, dark, .50*lash*heavy, root=.22, tip=.42)
    _tapered_contour(pt, bottom, mix(shade(skin,.34),dark,.30), .15*heavy, root=.06, tip=.30)
    if len(top) >= 5:
        path = _slice_curve(_human_lid_curve(g, True),lo+.10*(hi-lo),hi-.10*(hi-lo))
        fold_gap = (.12 if g['shape']=='hooded' else .27) * (.88+.12*fig.spec.face.orbit_depth)
        fold = [(a,y-eh*fold_gap*max(0.,math.sin(math.pi*i/(len(path)-1)))**.8)
                for i,(a,y) in enumerate(path)]
        for run in _eye_runs(ctx,g,fold,.025,.18):
            _tapered_contour(pt,run,shade(lid_skin,.20),.15,root=.02,tip=.01)
    # A raised cheek lifts the lid; do not add a detached heavy wrinkle.
    cheek_act = fig.spec.face.cheek_acting*e.cheek_raise
    if (e.squint > .25 or cheek_act > .18) and len(bottom) >= 5:
        path = _slice_curve(_human_lid_curve(g, False),1-hi+.12*(hi-lo),1-lo-.20*(hi-lo))
        cheek = [(a,y+eh*(.19+.12*e.squint+.12*cheek_act)*math.sin(math.pi*i/(len(path)-1)))
                 for i,(a,y) in enumerate(path)]
        for run in _eye_runs(ctx,g,cheek,.025,.18):
            _tapered_contour(pt,run,shade(lid_skin,.15+.20*cheek_act),.15+.36*cheek_act,root=.02,tip=.02)


def gaze_x(ctx: Ctx, e: Expression) -> float:
    """A look to the character's left, on the screen of this view."""
    return e.gaze[0] * ctx.view.c


def _draw_eye(ctx: Ctx, pt: Paint, g: Dict[str, object], e: Expression) -> None:
    fig = ctx.fig
    outlined = fig.species == "human" and family_of(fig.spec).face.eye_style == "outlined"
    sh = _eye_shapes(ctx, g)
    if sh is None:
        return
    if fig.species == "human" and face_construction(fig.spec) == "smooth" and not painted(ctx):
        _smooth_eye_paint(ctx, pt, g, e, sh)
        return
    eye = sh["shape"]
    shut = g["lid"] > 0.85
    if fig.species == "finch":
        # Keep the iris on the neutral globe: a squint covers it rather
        # than scaling the whole eye into a tiny oval. A widened eye exposes
        # more of the cream sclera; the pupil and catchlights share its gaze.
        lid_ink = shade(_finch_coat_at(ctx,g["alpha"],fig.face["eye_f"]),.65)
        if shut:
            _tapered_contour(pt,sh["top"],lid_ink,.48,root=.25,tip=.12)
            return
        rest = _eye_shapes(ctx,_eye_geometry(fig,1. if g["alpha"]>0 else -1.,Expression(),finch_globe=True)) or sh
        shell = rest["shape"]
        x0,x1 = min(x for x,y in shell),max(x for x,y in shell)
        y0,y1 = min(y for x,y in shell),max(y for x,y in shell)
        rx,ry = (x1-x0)*.5,(y1-y0)*.5
        cx,cy = (x0+x1)*.5 + rx*.42*e.gaze[0], (y0+y1)*.5 - ry*.38*e.gaze[1]
        if ctx.view.facing(g["alpha"]) < .24:
            # The far lens reveals the inner portion of the globe. Keep
            # the iris toward its physical centre, behind the outer rim.
            centre = ctx.p(fig.head.point(g["alpha"],g["y"],.028))
            cx = lerp(cx,centre[0],.60)
        # Paint within the actual convex lid aperture; a narrow crescent
        # must not leak iris pixels over the surrounding feathers.
        clip = hull(eye)
        pt.region([eye],"#f6ead9",outline=.23,smooth=True)
        def disk(x,y,r1,r2,col):
            points=[(x+r1*math.cos(i*math.tau/32),y+r2*math.sin(i*math.tau/32)) for i in range(32)]
            cut=clip_convex(points,clip)
            if len(cut)>=3:
                pt.flat([cut],col)
        iris = mix("#9d7247",fig.spec.palette.eyes,.43)
        disk(cx,cy,rx*.93,ry*.96,shade(iris,.42))
        disk(cx,cy,rx*.84,ry*.88,iris)
        disk(cx,cy+ry*.07,rx*.72,ry*.75,shade(iris,.08))
        disk(cx,cy,rx*.59*e.pupil,ry*.64*e.pupil,"#211a1b")
        r=min(rx,ry)
        disk(cx-rx*.25,cy-ry*.31,r*.17,r*.17,"#f7f1e5")
        disk(cx+rx*.32,cy+ry*.25,r*.060,r*.060,"#dfc7a6")
        _tapered_contour(pt,sh["top"],lid_ink,.42,root=.20,tip=.30)
        _tapered_contour(pt,sh["bottom"],shade(lid_ink,.08),.22,root=.28,tip=.18)
        if e.squint > .42:
            # A short, rising crease suggests cheek compression. Draw it
            # on the head surface instead of outside the silhouette.
            a0,a1=g["inner"][0],g["outer"][0]
            crease=[(lerp(a0,a1,u),g["y"]+g["eh"]*(.42-.18*math.sin(math.pi*u)))
                    for u in (.30,.42,.54,.66,.78,.90)]
            for run in _eye_runs(ctx,g,crease,.025,.2):
                _tapered_contour(pt,run,shade(_finch_coat_at(ctx,g["alpha"],fig.face["eye_f"]),.34),.24,root=.03,tip=.08)
        return
    if not shut:
        pt.flat([eye], "#f4f4f4" if fig.spec.family == "void" else "#f4efe6")
        eh = g["eh"]
        c3 = add3(_eye_point(fig, g, *g["center"], 0.06),
                  scale3(_eye_normal(fig, g), 0.035 * eh if _anatomical(fig) else 0.3 * eh + 0.15))
        cx, cy = ctx.p(c3)
        iris_frac = fig.face["iris"]
        ry = eh * (iris_frac if g["shape"] != "narrow" else min(0.62, iris_frac + 0.12))
        turn = ctx.view.c if fig.species != "alligator" else ctx.view.facing(g["alpha"])
        rx = ry * max(0.38, abs(turn) ** 0.8)
        if _anatomical(fig):
            # Measure the iris on the same frontal landmark surface as the lids.
            # In a grazing view this avoids a round iris filling a tiny aperture.
            a, y = g["center"]
            da = abs(g["outer"][0] - g["inner"][0]) * ry / g["ew"]
            left = ctx.p(_eye_point(fig, g, a-da, y))
            right = ctx.p(_eye_point(fig, g, a+da, y))
            rx = max(.08, abs(right[0]-left[0])*.5)
        if "eye_open" in fig.face:
            # A large animal eye: the iris fills the open eye as the view
            # shows it, and a lid covers it; it does not shrink it.
            rest = _eye_shapes(ctx, _eye_geometry(fig, 1.0 if g["alpha"] > 0 else -1.0, Expression())) or sh
            xs, ys = zip(*rest["shape"])
            hx, hy = (max(xs) - min(xs)) / 2.0, (max(ys) - min(ys)) / 2.0
            rx, ry = hx * iris_frac, hy * iris_frac
            cx = (max(xs) + min(xs)) / 2.0 + 0.5 * hx * gaze_x(ctx, e)
            cy = (max(ys) + min(ys)) / 2.0 - 0.4 * hy * e.gaze[1]
        iris = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))]
        clip = hull(eye)
        cut = clip_convex(iris, clip)
        if len(cut) >= 3:
            eye_col = fig.spec.palette.eyes if fig.species == "human" else {"horse": "#3a261c", "dog": "#4a2e1e", "cat": "#9aa83a",
                                                                             "bird": "#2a2020", "pigeon": "#d8681f", "goose": "#302821", "sea_lion": "#1e1612",
                                                                             "finch": "#1a1312", "rabbit": "#2a1a14", "bear": "#2e1e14",
                                                                             "ram": "#c8962c", "owl": "#f0a81e", "nautilus": "#533b2b", "elephant": "#9c723d", "cephalopod": "#d2a24e", "tortoise": "#bd964e", "walrus": "#262439",
                                                                             "alligator": "#c4405a" if luminance(ctx.skin) > 0.75 else
                                                                             "#b39a3c"}[fig.species]
            if fig.species == "human" and family_of(fig.spec).face.pupil == "dot":
                # A dark pupil with the iris' colour in it, and a catch-light.
                pt.flat([cut], mix(eye_col, "#1a1412", 0.6))
                pt.dot((cx - rx * 0.3, cy - ry * 0.35), max(0.12, ry * 0.3), "#f8f4ec")
            else:
                pt.flat([cut], eye_col)
                pr = 0.5 * e.pupil
                if outlined and not _anatomical(fig):
                    pupil = [(cx + rx * 0.36 * e.pupil * math.cos(a), cy + ry * 0.7 * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
                elif fig.face.get("pupil") == "slit":
                    pupil = [(cx + rx * 0.16 * e.pupil * math.cos(a), cy + ry * 0.95 * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
                elif fig.face.get("pupil") == "bar":
                    # A goat's: a wide horizontal bar.
                    pupil = [(cx + rx * 0.82 * math.cos(a), cy + ry * 0.24 * e.pupil * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
                else:
                    pupil = [(cx + rx * pr * math.cos(a), cy + ry * pr * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
                pc = clip_convex(pupil, clip)
                if len(pc) >= 3:
                    pt.flat([pc], "#161616" if fig.spec.family == "void" else "#1a1412")
            if fig.species == "walrus":
                # Do not let a far-eye catchlight float beyond the lid.
                r = max(.12, ry*.18)
                glint = [(cx + rx*.3 + r*math.cos(t), cy - ry*.35 + r*math.sin(t))
                         for t in (math.tau*i/16 for i in range(16))]
                clipped = clip_convex(glint, clip)
                if len(clipped) >= 3:
                    pt.flat([clipped], "#f8f4ec")
            elif fig.species != "human":
                pt.dot((cx + rx * 0.3, cy - ry * 0.35), max(0.12, ry * 0.18), "#f8f4ec")
    lash = family_of(fig.spec).face.lash if fig.female else 1.0
    if _anatomical(fig):
        # Heavier upper lid, delicate lower lid: avoid the dark closed ring
        # and vertical pupil that made the older face look pasted on.
        lid_col = "#d4d4d4" if fig.spec.family == "void" else "#382820"
        lower_col = "#929292" if fig.spec.family == "void" else shade(ctx.skin,.38)
        pt.line(sh["top"], lid_col, .49 * lash, fixed=True)
        if not shut:
            pt.line(sh["bottom"], lower_col, .17, fixed=True)
        return
    if outlined and not shut:
        pt.line(eye + eye[:1], INK, 0.36 * lash)
        return
    if "eye_open" in fig.face and not shut:
        # A large animal eye is a whole shape: its contour goes all round.
        pt.line(eye + eye[:1], INK, 0.3)
        pt.line(sh["top"], INK, 0.5)
        return
    pt.line(sh["top"], INK, (0.44 if not fig.female else 0.5) * lash)
    if fig.female and fig.species == "human" and not shut:
        o, p = sh["top"][-1], sh["top"][-2]
        pt.line([o, (o[0] + (o[0] - p[0]) * 0.9 * lash, o[1] - abs(o[0] - p[0]) * 0.5 * lash)], INK, 0.3 * lash)
    if not shut:
        pt.line(sh["bottom"][2:-2], ctx.skin_dk, FINE * (0.55 + 0.6 * g["squint"]))
    if g["shape"] == "hooded" or g["lid"] > 0.3:
        crease = [(q[0], q[1] - 0.22 * g["eh"]) for q in sh["top"][1:-1]]
        pt.line(crease, ctx.skin_dk, FINE * 0.7)


def _smooth_brow_landmarks(fig: Figure, g: Dict[str, object], sgn: float,
                           e: Expression, lateral: float = 1.) -> List[Point]:
    """Brows are hair following the forehead, not a protruding bone ridge.

    Anchor the neutral brow above the upper lid (including large round
    eyes), then apply the expression's independent inner/outer movement.
    """
    hh = fig.hh
    inward = -sgn
    span = abs(g['inner'][0]-g['outer'][0])
    start = g['inner'][0] + inward*.055*span
    end = g['outer'][0] - inward*.13*span
    center=(start+end)*.5
    start=lerp(center,start,fig.spec.face.brow_span)
    end=lerp(center,end,fig.spec.face.brow_span)
    neutral = _eye_geometry(fig,sgn,Expression())
    base = min(fig.fy(fig.face['brow_f']), neutral['top'][1]-.036*hh)-fig.spec.face.brow_height*hh
    base -= sgn*lateral*fig.spec.face.brow_asymmetry*hh*.035
    kind = fig.spec.face.brow
    result = []
    for i in range(17):
        u = i/16.
        a = lerp(start,end,u)
        # The tail curves down after the arch. Even a straight brow has
        # curvature, and a heavy brow differs in weight rather than length.
        if kind == 'arched':
            dy = -.029*gauss(u,.66,.33) + .012*smoothstep(.74,1.,u)
        elif kind == 'angled':
            dy = .008*(1.-u) - (.020+.022*fig.spec.face.contour_detail)*gauss(u,.68,.27) + .010*smoothstep(.78,1.,u)
        elif kind == 'soft':
            dy = -.015*math.sin(math.pi*u) + .010*smoothstep(.70,1.,u)
        else:
            dy = -.009*math.sin(math.pi*u) + .008*smoothstep(.72,1.,u)
        # A wedge-like arch has a substantial inner end and a tapered tail.
        arch = fig.spec.face.brow_arch
        dy += arch * (.014*(1.-u) - .032*gauss(u,.39,.22) + .016*smoothstep(.64,1.,u))
        dy -= .047*fig.spec.face.brow_acting*(e.brow_raise + e.brow_inner*(1.-u) + e.brow_outer*u + .65*sgn*e.brow_skew)
        a += inward * max(0.,-e.brow_inner) * 1.45 * (1.-u)**2
        result.append((a,base+hh*dy))
    if fig.spec.face.brow_gap > 0.:
        # Reserve a strip of skin at the glabella in material coordinates.
        gap = .5*fig.spec.face.brow_gap*hh
        def min_angle(y):
            l,r=0.,90.
            for _ in range(14):
                m=(l+r)*.5
                if sgn*fig.skull.point(sgn*m,y)[0]<gap:l=m
                else:r=m
            return r
        required=max(min_angle(result[0][1]+hh*d) for d in (-.045,0.,.045))
        shift=max(0.,required-sgn*result[0][0])
        result=[(sgn*max(min_angle(y),sgn*a+shift*(1.-i/(len(result)-1))**1.25),y)
                for i,(a,y) in enumerate(result)]
    return result


def _smooth_brow_ribbons(ctx: Ctx, g: Dict[str, object], landmarks: Sequence[Point],
                         width: float) -> List[List[Point]]:
    """A tapered hair ribbon on the head, with both edges projected in 3D.

    Expanding a projected centerline perpendicular to the screen made a
    thick eyebrow look like a solid lump in profile, and could extend it
    outside the forehead. Taper at the grazing edge of the face as well as
    at the natural inner and outer ends of the brow.
    """
    fig = ctx.fig
    top: List[Point] = []
    bottom: List[Point] = []
    polys = []
    upper_lid = _human_lid_curve(g, True)
    a0, a1 = upper_lid[0][0], upper_lid[-1][0]
    for i,(a,y) in enumerate(landmarks):
        u = i/(len(landmarks)-1)
        facing = ctx.view.facing(_facial_surface_angle(fig,a,y))
        if facing <= .12:
            if len(top)>=2:
                polys.append(top+bottom[::-1])
            top,bottom=[],[]
            continue
        envelope = (lerp(.34,.02,u) + (1.-lerp(.34,.02,u))*math.sin(math.pi*u)**.86)
        mass = fig.spec.face.brow_inner_mass
        # Broad medial wedge, sharp outer taper. Zero preserves the old ribbon.
        envelope = lerp(envelope, (.76+.36*gauss(u,.22,.20))*(1.-smoothstep(.38,1.,u))+.025, mass)
        # Rounded inner cap grows into the existing wedge.
        root=fig.spec.face.brow_root_taper
        envelope*=lerp(1.,math.sqrt(max(0.,1.-(1.-min(1.,u/.19))**2)),root)
        h = width*.5*envelope*smoothstep(.12,.38,facing)
        top_y, bottom_y = y-h, y+h
        # Keep the actual lower ribbon edge above the animated aperture.
        # Compress a heavy brow before shifting it, preserving its angle.
        t_eye = (a-a0)/(a1-a0) if abs(a1-a0)>1e-8 else -1.
        if 0. <= t_eye <= 1.:
            sample = t_eye*(len(upper_lid)-1)
            j = min(int(sample),len(upper_lid)-2)
            lid_y = lerp(upper_lid[j][1],upper_lid[j+1][1],sample-j)
            bottom_y = min(bottom_y,lid_y-.012*fig.hh)
            top_y = min(top_y,bottom_y-(.85+.45*mass)*h)
        top.append(ctx.p(_eye_point(fig,g,a,top_y,.025)))
        bottom.append(ctx.p(_eye_point(fig,g,a,bottom_y,.025)))
    if len(top)>=2:
        polys.append(top+bottom[::-1])
    return polys


def _brow(ctx: Ctx, pt: Paint, g: Dict[str, object], sgn: float, e: Expression) -> None:
    fig = ctx.fig
    s = fig.spec.face
    hh = fig.hh
    inward = -sgn
    span = abs(g["inner"][0] - g["outer"][0])
    a_in = g["inner"][0] + inward * 0.12 * span
    a_out = g["outer"][0] - inward * 0.22 * span
    yb = fig.fy(fig.face["brow_f"])
    kind = s.brow if fig.species in ("human", "walrus") else "soft"
    unit = 0.05 * hh
    pts = []
    for i in range(7):
        t = i / 6.0
        a = lerp(a_in, a_out, t)
        if kind == "arched":
            dy = -0.022 * hh * math.sin(math.pi * min(1.0, t * 1.25))
        elif kind == "angled":
            dy = lerp(0.012, -0.016, t) * hh
        elif kind == "soft":
            dy = -0.01 * hh * math.sin(math.pi * t)
        else:
            dy = -0.006 * hh * math.sin(math.pi * t)
        dy -= unit * (e.brow_raise + e.brow_inner * (1.0 - t) + e.brow_outer * t)
        # Knit: the inner ends come in when they come down.
        a += inward * min(0.0, e.brow_inner) * -2.0 * (1.0 - t)
        pts.append((a, yb + dy))
    w = 0.033 * hh * s.brow_weight * {"heavy": 1.4, "soft": 0.75}.get(kind, 1.0) * (1.12 if not fig.female else 0.9) * family_of(fig.spec).face.brow
    col = dark_of(fig.spec.palette.hair) if fig.species == "human" else _brow_of_coat(ctx.skin)
    if fig.species == "walrus":
        col = shade(ctx.skin, .60)
    if fig.species == "finch":
        w *= 1.68
        col = shade(_finch_coat_at(ctx,g["alpha"],fig.face["brow_f"]), .44)
        # Lift the neutral feather ridge above the spectacles. Let the
        # inner tips lead concern/anger while the outer tips follow.
        pts = [(a,y-hh*(.008+.022*(e.brow_raise+e.brow_inner*(1.-i/6.))+ .009*e.brow_outer*i/6.))
               for i,(a,y) in enumerate(pts)]
        coat = _finch_coat_at(ctx,g["alpha"],fig.face["brow_f"])
        ridge = [(a,y-.019*hh) for a,y in pts]
        for run in _eye_runs(ctx,g,ridge,.070,.14):
            _tapered_contour(pt,run,light(coat,.13),w*1.23,root=.08,tip=.04)
    if fig.species == "human" and family_of(fig.spec).face.brow_color == "hair":
        col = ctx.hair if luminance(ctx.hair) > .48 else dark_of(ctx.hair)
    smooth = fig.species == 'human' and face_construction(fig.spec) == 'smooth'
    if smooth:
        pts = _smooth_brow_landmarks(fig,g,sgn,e,ctx.view.lateral)
        col = mix(fig.spec.palette.hair, shade(fig.spec.palette.hair,.46), .47+.25*fig.spec.face.contour_detail)
        w *= .79*(1.+.12*fig.spec.face.brow_inner_mass)
    if painted(ctx):
        # Painted brows: a soft charcoal on the white.
        col = "#3a2a2a"
    dark_skin = fig.species == "human" and luminance(ctx.skin) < 0.3
    if smooth:
        if dark_skin:
            col = mix(col, light(ctx.skin,.07), .10)
        ribbons = _smooth_brow_ribbons(ctx,g,pts,w)
        if ribbons:
            pt.flat(ribbons,col,smooth=True)
        folds = s.expression_folds * max(0., -e.brow_inner)
        if folds > .06:
            a,y=pts[0]
            marks=[(a+inward*1.1,y-.006*hh),(a+inward*2.4,y-.031*hh),
                   (a+inward*2.1,y-.057*hh),(a+inward*1.1,y-.073*hh)]
            for run in _eye_runs(ctx,g,marks,.025,.26):
                _tapered_contour(pt,run,mix(shade(ctx.skin,.38),INK,.15),.46*folds,root=.06,tip=.02)
        return
    for run in _eye_runs(ctx, g, pts, 0.08, 0.12):
        if fig.species == "finch" and math.dist(run[0], run[-1]) < .09 * hh:
            # The tip of the far brow alone is a stray dot at the edge.
            continue
        left, right = [], []
        for i, q in enumerate(run):
            a = run[max(0, i - 1)]
            b = run[min(len(run) - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            n = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / n, dx / n
            frac = i / max(1, len(run) - 1)
            if family_of(fig.spec).face.brow_color == "hair" or fig.species == "finch":
                ww = w * (.27 + .73 * math.sin(math.pi * frac)**.65) * (1-.24*frac) / 2
            else:
                ww = w * (1.0 - 0.45 * frac) / 2.0
            left.append((q[0] + nx * ww, q[1] + ny * ww))
            right.append((q[0] - nx * ww, q[1] - ny * ww))
        if dark_skin:
            # On dark skin a dark brow needs a catch-light on the brow ridge
            # under it, or the expression does not read at sprite size.
            lift = w * 0.55
            glow = [(x, y + lift) for x, y in left] + [(x, y + lift * 1.9) for x, y in reversed(right)]
            pt.flat([glow], light(ctx.skin, 0.32), smooth=True)
        shape = left + list(reversed(right))
        if family_of(fig.spec).face.brow_color == "hair" and luminance(ctx.hair) > .48:
            pt.region([shape], col, outline=FINE*.48, smooth=True)
        else:
            pt.flat([shape], col, smooth=True)


def _line_nose(ctx: Ctx, pt: Paint) -> None:
    """A family's ``line`` nose: one line down the nose's shadow side, then a
    short foot under its tip."""
    fig = ctx.fig
    hd = fig.head
    tip = fig.face["nose_tip_f"]
    w = fig.face.get("nose_width", 1.0)
    sgn = -1.0 if ctx.view.project(hd.point(-10.0, fig.fy(tip), 0))[0] < ctx.view.project(hd.point(10.0, fig.fy(tip), 0))[0] else 1.0
    pts = [(sgn * lerp(3.0, 6.5 * w, t), fig.fy(lerp(tip - 0.1, tip + 0.025, t))) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
    pts.append((-sgn * 2.0 * w, fig.fy(tip + 0.04)))
    for run in surface_line(ctx, hd, pts, out=0.05, thresh=0.1):
        pt.line(run, ctx.skin_dk, FINE * 1.1, smooth=False)


def _sculpted_nose(ctx: Ctx, pt: Paint) -> None:
    """A short bridge contour and nostril, on the actual 3D nose. The
    silhouette does the rest in profile; never trace a second entire nose."""
    fig, view = ctx.fig, ctx.view
    hd = fig.head
    if view.c < -0.05:
        return
    tip = fig.face["nose_tip_f"]
    w = fig.face["nose_width"]
    side = -1.0 if view.s >= 0 else 1.0
    skin = face_skin(ctx)
    col = "#929292" if style().key == "void" else shade(skin, .42)
    def stroke(landmarks, weight):
        pts = [(side * a * w, fig.fy(f)) for a, f in landmarks]
        for run in surface_line(ctx, hd, pts, out=.035, thresh=-.015):
            pt.line(run, col, weight, smooth=True, fixed=True)
    # The relief establishes the silhouette. Only mark the lower crease
    # and the turn into the nearer nostril, not a long angular L.
    if _anatomical(fig):
        stroke([(4,tip+.029),(7,tip+.038),(10,tip+.030)], .23)
        if abs(view.s)<.8:
            # One restrained contour from the bridge into the wing. The
            # outline and underside still supply the projection in profile.
            start = tip - (.055 + .05 * abs(view.s) / .7071)
            stroke([(5,start),(6,lerp(start,tip,.36)),(8,tip-.035),(9,tip-.003)], .16)
        return
    stroke([(2, tip+.022), (6, tip+.035), (10, tip+.036), (12, tip+.023)], .28)
    if abs(view.s) < .93:
        stroke([(7, tip-.083), (8, tip-.052), (10, tip-.018)], .21)


def _cartoon_nose(ctx: Ctx, pt: Paint) -> None:
    """The ball of a cartoon nose: a shade under it, one bold line round its
    far side and under it to the near wing, and a light on it. In profile the
    head's own outline is the nose, so only the near wing is drawn."""
    fig, view = ctx.fig, ctx.view
    if view.c < -.1:
        return
    nose = CartoonNose(fig.spec.face.nose, fig.face["brow_f"], fig.face["nose_tip_f"], .5 + .5 * fig.face["nose_width"], fig.face["nose_projection"])
    middle, r, half = nose.ball
    at = lambda a, f: view.project(fig.head.point(a, fig.fy(f), .05))
    ink = shade(ctx.skin, .58)
    width = FINE * 1.05
    # Round the ball: ``u`` runs from one wing (-1) under the tip to the other (1).
    rim = lambda u, d=.80: (1.25 * half * u, middle + r * d * math.cos(u * math.pi / 2.) ** .6)
    seen = [u for u in (i / 12 for i in range(-12, 13)) if view.facing(rim(u)[0]) > .04]
    pt.flat([[at(*rim(u, .90)) for u in seen] + [at(*rim(u, .34)) for u in reversed(seen)]], shade(ctx.skin, .20), smooth=True)
    near = -1. if view.s >= 0. else 1.
    wing = [at(near * half * a, middle + r * d) for a, d in ((1.05, .62), (1.50, .50), (1.72, .08), (1.46, -.34))]
    if abs(view.s) < .2:
        far = [at(-near * half * a, middle + r * d) for a, d in ((1.46, -.34), (1.72, .08), (1.50, .50), (1.05, .62))]
        pt.line(far + [at(*rim(u)) for u in (.45, .2, 0., -.2, -.45)][::int(-near)] + wing, ink, width)
    elif view.c > .2:
        side = -near
        edge = _nasal_silhouette(ctx, side, max(middle - 1.5 * r, fig.face["eye_f"] + .05), middle + .55 * r)
        pt.line(edge[::3] + [at(*rim(side * u)) for u in (.12, -.15, -.42)], ink, width)
        pt.line(wing, ink, width)
    else:
        pt.line(wing[1:], ink, width)
    glow = near * -.22 * half
    if view.facing(glow) > .3:
        x, y = at(glow, middle - .34 * r)
        pt.flat([[(x + .030 * fig.hh * math.cos(i * math.pi / 6), y + .019 * fig.hh * math.sin(i * math.pi / 6)) for i in range(12)]], light(ctx.skin, .42), smooth=True)


def _human_nose(ctx: Ctx, pt: Paint) -> None:
    fig = ctx.fig
    hd = fig.head
    if family_of(fig.spec).face.nose_style == "bulb":
        if ctx.view.c < -.06:
            return
        hh = fig.hh
        tip = fig.face["nose_tip_f"]
        y = fig.fy(tip + .007)
        z = fig.skull.point(0., y, 0.)[2] + .063*hh
        size = fig.spec.face.nose_size
        rx = hh * (.106 if fig.spec.face.nose == "button" else .127) * size
        ry = hh * .076 * size
        rz = hh * .095 * size
        def ell(cx, cy, cz, sx, sy, sz):
            pts = []
            for i in range(32):
                a = math.tau*i/32
                for j in range(13):
                    b = math.pi*j/12 - math.pi/2
                    pts.append(ctx.p((cx+sx*math.cos(a)*math.cos(b),
                                     cy+sy*math.sin(b),cz+sz*math.sin(a)*math.cos(b))))
            return hull(pts)
        skin = mix(ctx.skin, "#c78060", .22)
        pt.region([ell(0,y,z,rx,ry,rz)],skin,outline=FINE*.82,smooth=True)
        # A shaded underside and small broad highlight rather than a
        # second full outline. Their ellipsoids are inset into the tip.
        pt.flat([ell(0,y+.027*hh,z+.003*hh,rx*.88,ry*.50,rz*.83)],shade(skin,.17),smooth=True)
        pt.flat([ell(-.026*hh,y-.024*hh,z+.028*hh,rx*.42,ry*.30,rz*.46)],light(skin,.23),smooth=True)
        return
    if face_construction(fig.spec) == "smooth":
        _smooth_nose(ctx,pt)
        return
    if family_of(fig.spec).face.cartoon and not _anatomical(fig):
        _cartoon_nose(ctx, pt)
        return
    if fig.spec.face.relief:
        _sculpted_nose(ctx, pt)
        return
    if family_of(fig.spec).face.nose_style == "line":
        _line_nose(ctx, pt)
        return
    tip = fig.face["nose_tip_f"]
    width = fig.face.get("nose_width", 1.0)
    y_under = fig.fy(tip + 0.035)
    pts = [(a, y_under + 0.006 * fig.hh * (abs(a) / (8.0 * width)) ** 2) for a in [x * width for x in range(-8, 9, 2)]]
    for run in surface_line(ctx, hd, pts, out=0.05, thresh=0.05):
        pt.line(run, ctx.skin_dk, FINE * 1.05)
    sgn = -1.0 if ctx.view.project(hd.point(-10.0, fig.fy(tip), 0))[0] < ctx.view.project(hd.point(10.0, fig.fy(tip), 0))[0] else 1.0
    side = [(sgn * lerp(6.0, 9.5 * width, (i / 5.0) ** 2), fig.fy(lerp(tip - 0.1, tip + 0.012, i / 5.0))) for i in range(6)]
    if abs(ctx.view.s) < 0.9:
        for run in surface_line(ctx, hd, side, out=0.05, thresh=0.2):
            pt.line(run, ctx.skin_dk, FINE * 0.9)
    for ws in (-1.0, 1.0):
        wing = [(ws * a * width, fig.fy(tip + df)) for a, df in ((8.0, 0.005), (12.5, 0.02), (11.0, 0.038))]
        for run in surface_line(ctx, hd, wing, out=0.12, thresh=0.25):
            pt.line(run, ctx.skin_dk, FINE)


def _age_lines(ctx: Ctx, pt: Paint, eyes: Dict[float, Dict[str, object]]) -> None:
    fig = ctx.fig
    if fig.species != "human":
        return
    age = fig.spec.body.age
    hd = fig.head
    col = ctx.skin_dk
    if face_construction(fig.spec) == 'smooth':
        # Short tapered nasolabial folds. Avoid the old long straight lines
        # meeting the nose and mouth, which read as a rectangular muzzle.
        if age > .50:
            strength = smoothstep(.50, .95, age)
            tip = fig.face['nose_tip_f']
            mf = fig.face['mouth_f']
            for sign in (-1.,1.):
                # The crease starts outside the ala and curves into the
                # cheek, stopping before the mouth corner. Its endpoints
                # depend on the current nasal width, not a hardcoded nose.
                detail=fig.spec.face.contour_detail
                ala=_nasal_form(fig).opening[0]+_nasal_form(fig).opening[2]
                first=tip+.047; last=mf-.045
                if last<=first+.013: continue
                pts=[(sign*(ala+4.0+7.0*t),fig.fy(lerp(first,last,t))) for t in (0.,.15,.33,.58,.80,1.)]
                for run in surface_line(ctx,hd,pts,out=.04,thresh=.24):
                    _tapered_contour(pt,run,shade(ctx.skin,.15+.09*strength+.09*detail),.15+.10*strength+.14*detail,root=.02,tip=.01)
        if age > .76:
            # Lower eyelid creases are cheek contours, not pupil decoration.
            mature=smoothstep(.76,1.,age)*fig.spec.face.contour_detail
            if mature>.02:
                for sign,g in eyes.items():
                    a,y=g['outer']; inside=g['inner'][0]
                    pts=[(lerp(inside,a,t),y+fig.hh*(.060+.024*math.sin(math.pi*t)))
                         for t in (.17,.31,.46,.61,.76,.88)]
                    for run in _eye_runs(ctx,g,pts,.025,.25):
                        _tapered_contour(pt,run,shade(ctx.skin,.25+.17*mature),.22+.19*mature,root=.03,tip=.02)
                for sign in (-1.,1.):
                    pts=[(sign*a,fig.fy(f)) for a,f in ((5.,.305),(6.5,.326),(7.2,.346))]
                    for run in surface_line(ctx,hd,pts,out=.035,thresh=.32):
                        _tapered_contour(pt,run,shade(ctx.skin,.27+.14*mature),.21+.11*mature,root=.035,tip=.04)
            for sign,g in eyes.items():
                a,y = g['outer']
                pts=[(a+sign*d,y+fig.hh*f) for d,f in ((1.,.012),(3.5,.025),(5.,.035))]
                for run in _eye_runs(ctx,g,pts,.04,.18):
                    _tapered_contour(pt,run,shade(ctx.skin,.27),.19,root=.22,tip=.02)
        return
    if age > 0.55:
        for sgn in (-1.0, 1.0):
            pts = [(sgn * lerp(14.0, 20.0, t), fig.fy(lerp(fig.face["nose_tip_f"] + 0.035, fig.face["mouth_f"] - 0.01, t))) for t in (0, 0.5, 1.0)]
            for run in surface_line(ctx, hd, pts, out=0.05, thresh=0.25):
                pt.line(run, col, FINE * 0.75)
    if age > 0.8:
        for sgn, g in eyes.items():
            o = g["outer"]
            pts = [(o[0] + sgn * 2.5, o[1] + 0.004 * fig.hh), (o[0] + sgn * 6.0, o[1] + 0.012 * fig.hh)]
            for run in surface_line(ctx, hd, pts, out=0.05, thresh=0.15):
                pt.line(run, col, FINE * 0.7, smooth=False)


def _mouth_points(fig: Figure, e: Expression, lower: bool, *, lateral: float = 1.0) -> List[Tuple[float, float]]:
    """The upper (or, with ``lower``, the lower) lip line, as (alpha, y)."""
    lay = fig.face
    mw = lay["mouth_alpha"] * (1.0 + e.wide - 0.45 * e.round)
    ym = fig.fy(lay["mouth_f"])
    hh = fig.hh
    out = []
    for i in range(11):
        t = lerp(-1.0, 1.0, i / 10.0)
        corner = t * t
        lift = -0.018 * e.smile * corner - 0.016 * e.skew * max(0.0, t * lateral) ** 2
        y = ym + lift * hh
        if lower:
            open_ = 0.085 * e.open * hh * (1.0 - corner ** (1.0 + 2.0 * (1.0 - e.round)))
            # A round mouth is as deep at the sides as in the middle.
            if e.round:
                open_ = 0.085 * e.open * hh * math.sqrt(max(0.0, 1.0 - corner))
            y += open_
        out.append((t * mw, y))
    return out



def _open_laugh(fig: Figure, e: Expression) -> float:
    from .facial_actuation import laugh_weight
    return laugh_weight(fig.spec.face,e)


def _smooth_mouth_landmarks(fig: Figure, e: Expression, lateral: float = 1.) -> Tuple[list, list]:
    """Upper and lower seams with closed corners and an authored rest shape."""
    hh = fig.hh
    mw = fig.face['mouth_alpha'] * max(.34,1.+e.wide-.45*e.round)
    ym = fig.fy(fig.face['mouth_f'])
    laugh = _open_laugh(fig,e)
    mw *= 1.-.065*laugh
    rigid=fig.spec.face.dental_rigidity*laugh
    rest = {'smile': .32, 'frown': -.30, 'smirk': .10}.get(fig.spec.face.mouth,0.)
    skew = e.skew + (.38 if fig.spec.face.mouth=='smirk' else 0.)
    square = fig.spec.face.grin_square * smoothstep(.50,.90,e.teeth) * smoothstep(.45,.90,e.smile) * (1.-smoothstep(.12,.48,e.round)) * smoothstep(.08,.24,e.open)
    up, lo = [], []
    for i in range(25):
        t = -1.+2.*i/24
        u = abs(t)
        taper = max(0.,1.-u*u)**(.65 if e.round>.4 else 1.05)
        taper=lerp(taper,max(0.,1.-u**6)**.52,square)
        taper=lerp(taper,max(0.,1.-u**2)**.64,laugh*.85)
        # Broad smiles retain height across the dental arcade, and rise
        # toward the corners. This still shares the same facial landmarks.
        center = ym - hh*fig.spec.face.mouth_acting*(.050*(e.smile+rest)*lerp(u*u,u**3,square) + .024*skew*max(0.,t*lateral)**2)
        center -= .010*hh*square
        center += .023*hh*laugh*(1.-.42*u*u)
        # The centre seam has a slight Cupid's bow. Rounded vowels are
        # taller in the centre and taper continuously into closed corners.
        center += hh*.006*gauss(u,0.,.19)*taper*(1.-e.round)
        gap = e.dental_gap*square
        asym = smoothstep(.15,.75,e.smile)*(1.-smoothstep(.10,.55,e.round))
        side = t*lateral
        a = mw*t*(1.+.30*e.grin_width_skew*side*asym)
        aperture = 1.+.60*e.grin_open_skew*side*asym
        aperture=lerp(aperture,1.+.27*e.grin_open_skew*side*asym,rigid)
        upper=center-(.028+.020*square+.010*gap-.022*laugh)*hh*e.open*taper*fig.spec.face.mouth_acting*aperture
        upper=lerp(upper,ym+hh*(.002-.040*u*u-.012*skew*max(0.,side)**2),rigid*.72)
        up.append((a,upper))
        # With a moving mandible, avoid applying the entire jaw drop a
        # second time in the rest-surface lip coordinates. Keep the lower
        # lip above the chin cap and let the hinge provide the rest.
        material_open=1.-.45*fig.spec.face.jaw_acting*fig.spec.face.mouth_depth
        low = center+(.086-.020*square+.024*gap+.010*laugh)*hh*e.open*taper*fig.spec.face.mouth_acting*aperture*material_open
        if rigid>0.:
            low=lerp(low,upper+hh*.098*e.open*fig.spec.face.mouth_acting*max(0.,1.-u*u)**.69*aperture,rigid*.7)
            if i in (0,24):low=upper
        lo.append((a,min(low,fig.head.bottom-.045*hh) if gap else low))
    return up,lo


def _smooth_mouth(ctx: Ctx, pt: Paint, e: Expression) -> None:
    fig, view = ctx.fig, ctx.view
    if view.c < -.05:
        return
    hh = fig.hh
    skin = _smooth_skin_tone(ctx,0.,fig.fy(fig.face["mouth_f"]))
    up,lo = _smooth_mouth_landmarks(fig,e,view.lateral)
    # The far half disappears behind the head. Both seams use the same
    # visible interval so the lips and cavity have matching corners.
    inds = [i for i,(a,y) in enumerate(up)
            if view.facing(_facial_surface_angle(fig,a,y)) > .055
            and view.facing(_facial_surface_angle(fig,*lo[i])) > .055]
    laugh = _open_laugh(fig,e)
    deep = hasattr(fig.head,"dental_point") and fig.spec.face.mouth_depth>0. and e.open>.16
    if deep and view.c < .18:
        # Include the midsagittal lip tips in the profile aperture.
        inds = list(range(13)) if view.s>0 else list(range(12,25))
    if len(inds)<3:
        return
    def mouth_u(a):
        # Each half of the dental arcade has its own length. Tooth inset
        # and lip taper must reach zero at BOTH asymmetric corners.
        half = abs(up[0][0] if a < 0 else up[-1][0])
        return min(1.,abs(a)/max(1e-6,half))
    def project(a,y,out=.035):
        return ctx.p(fig.head.point(_facial_surface_angle(fig,a,y),y,out))
    def dental(a,y,lower=False,anchor=None):
        if not deep:return project(a,y)
        ang=_facial_surface_angle(fig,a,y if anchor is None else anchor)
        x,yy,z=fig.head.dental_point(ang,y,hinge_y=anchor)
        inset=fig.hh*(.019+.014*mouth_u(a)**2)
        return ctx.p((x*.965,yy,z-inset))
    def points(src):
        if deep:
            return [ctx.p(fig.head.dental_point(_facial_surface_angle(fig,*src[i]),src[i][1],.035)) for i in inds]
        return [project(*src[i]) for i in inds]
    top,bot = points(up),points(lo)
    lips = fig.spec.face.lips
    ink_weight = fig.spec.face.mouth_ink_weight
    stylized = max(0., min(1., ink_weight-1.))
    def edge(src,lower):
        out=[]
        for a,y in src:
            u = mouth_u(a)
            taper=max(0.,1.-u*u)**.82
            bow=(.58+.42*gauss(u,.30,.18)) if not lower else (.82+.18*gauss(u,0.,.40))
            thick = (.026 if lower else -.021)*hh*lips*taper*bow*(1.-.22*e.wide)
            out.append((a,y+thick))
        return points(out)
    upper = edge(up,False)
    lower = edge(lo,True)
    lip = mix(shade(skin,.17),'#99534a',.14)
    lowlip = mix(skin,'#cb8573',.18)
    # Less painted lip color when the seam is a deliberate cartoon line.
    lip=mix(lip,skin,.45*stylized)
    lowlip=mix(lowlip,skin,.35*stylized)
    pt.flat([upper+top[::-1]],lip, smooth=True)
    pt.flat([bot+lower[::-1]],lowlip, smooth=True)
    square = fig.spec.face.grin_square * smoothstep(.50,.90,e.teeth) * smoothstep(.45,.90,e.smile) * (1.-smoothstep(.12,.48,e.round)) * smoothstep(.08,.24,e.open)
    if e.open > .065:
        if deep and view.c < .18:
            # Follow the actual projected oral recess. The loft's near
            # cheek can occlude the recessed midsagittal surface, so the
            # visible rim is the silhouette, not the centerline alone.
            polys=loft_region(view,fig.head,fig.head.top,fig.head.bottom,step=hh/100)
            def crossings(polys,y):
                xs=[]
                for poly in polys:
                    for p,q in zip(poly,poly[1:]+poly[:1]):
                        if min(p[1],q[1])<=y<max(p[1],q[1]):
                            xs.append(lerp(p[0],q[0],(y-p[1])/(q[1]-p[1])))
                return xs
            u=top[-1] if view.s>0 else top[0]
            b=bot[-1] if view.s>0 else bot[0]
            front_edge=[]
            for k in range(1,24):
                yy=lerp(u[1],b[1],k/24);xs=crossings(polys,yy)
                if xs:front_edge.append(((max(xs) if view.s>0 else min(xs)),yy))
            contour=top+front_edge+bot[::-1] if view.s>0 else top+bot[::-1]+front_edge[::-1]
            pt.flat([contour], '#462827')
            # In exact profile use a projected section of the inset dental
            # arcade clipped to the cavity. These short bands represent the
            # front teeth, not the entire frontal row flattened sideways.
            def interior_band(f0,f1,front,back,color,divisions=False):
                rows=[]
                for k in range(9):
                    f=lerp(f0,f1,k/8);yy=lerp(u[1],b[1],f);xs=crossings([contour],yy)
                    if len(xs)<2:continue
                    xa,xb=min(xs),max(xs)
                    if xb-xa<.045*hh:continue
                    t0,t1=(back,front) if view.s>0 else (1-front,1-back)
                    rows.append(((lerp(xa,xb,t0),yy),(lerp(xa,xb,t1),yy)))
                if len(rows)<2:return
                pt.flat([[r[0] for r in rows]+[r[1] for r in rows[::-1]]],color)
                if divisions and len(rows)>3:
                    pt.line([(lerp(a[0],b[0],.60),lerp(a[1],b[1],.60)) for a,b in rows], '#a58d80',.13,fixed=True)
            if e.teeth>.05:
                gap=e.dental_gap if square>.16 else 1.
                interior_band(.025,.16+.16*(1-gap)*e.teeth+.12*laugh,.96,.28,'#fff5e4',True)
                if square>.16:
                    interior_band(.84-.10*(1-gap)+.045*laugh,.98,.94,.34,'#e9dfd0')
            if e.open>.42 and (square<.16 or e.dental_gap>.5):
                interior_band(.67,.84,.70,.12,'#99524c')
        else:
            pt.flat([top+bot[::-1]], '#462827')
        if deep and view.c < .18:
            pass
        elif square > .16:
            # The teeth are an inset dental arcade bounded by the animated
            # upper and lower mouth edges. Subdivisions share the same
            # projection and visibility interval; no independent tooth sprites.
            upper_teeth,lower_teeth,mid_teeth=[],[],[]
            rows=[]
            for i in inds:
                a,y=up[i]; _,z=lo[i]; u=mouth_u(a)
                if u>.91:continue
                hi=lerp(y,z,.06+.06*u*u); low=lerp(y,z,.92-.08*u*u)
                mid=lerp(hi,low,.59)
                gap = (.64+.08*fig.spec.face.mouth_depth)*e.dental_gap*(low-hi)*max(0.,1.-u*u)**.65
                upper_end=mid-gap*.60; lower_start=mid+gap*.40
                # Upper incisors remain substantial in an open laugh.
                upper_end=lerp(upper_end,lerp(hi,low,.34-.06*u*u),laugh)
                lower_start=lerp(lower_start,lerp(hi,low,.84+.055*u*u),laugh)
                # Crown height is measured in head units rather than aperture fractions.
                rigidity=fig.spec.face.dental_rigidity*laugh
                upper_end=lerp(upper_end,min(low,hi+hh*.041*(1.-.24*u*u)),rigidity)
                lower_start=lerp(lower_start,max(upper_end,low-hh*.017*(1.-.45*u*u)),rigidity)
                if lower_start<upper_end:lower_start=upper_end
                ua=hi if rigidity>.05 else None
                la=low if rigidity>.05 else None
                upper_teeth.append(dental(a,hi,anchor=ua));lower_teeth.append(dental(a,low,True,anchor=la));mid_teeth.append((dental(a,upper_end,anchor=ua),dental(a,lower_start,True,anchor=la)))
                rows.append((i,a,hi,upper_end,lower_start,low))
            if len(rows)>=3:
                upper_ends=[p[0] for p in mid_teeth]
                lower_starts=[p[1] for p in mid_teeth]
                pt.flat([upper_teeth+upper_ends[::-1]],'#fff7e7')
                if laugh>.05:
                    tongue_top=[dental(a,lerp(ls,low,.10)-.12*(low-hi)*max(0.,1.-mouth_u(a)**2)) for _,a,hi,ue,ls,low in rows]
                    tongue_bottom=[dental(a,ls) for _,a,hi,ue,ls,low in rows]
                    pt.flat([tongue_top+tongue_bottom[::-1]],mix('#462827','#a65a54',.48*laugh))
                pt.flat([lower_starts+lower_teeth[::-1]],'#ece2d4')
                if e.dental_gap < .12:
                    pt.line(upper_ends,'#775d55',.27+.10*square,fixed=True)
                for i,a,hi,upper_end,lower_start,low in rows:
                    if (i%3==0 and .04<mouth_u(a)<.88) or i==12:
                        ua=hi if fig.spec.face.dental_rigidity*laugh>.05 else None
                        pt.line([dental(a,hi,anchor=ua),dental(a,upper_end,anchor=ua)],'#8e7770',.22+.07*square,fixed=True)
                    if i%3==1 and mouth_u(a)<.85:
                        la=low if fig.spec.face.dental_rigidity*laugh>.05 else None
                        pt.line([dental(a,lower_start,True,anchor=la),dental(a,low,True,anchor=la)],'#a18a81',.19+.06*square,fixed=True)
        elif e.teeth > .05:
            # Teeth form an interior ribbon rather than a protruding stroke.
            tooth_top,tooth_bottom=[],[]
            for i in inds:
                u=mouth_u(up[i][0])
                if u>.87: continue
                a,y=up[i]; _,z=lo[i]
                grin = fig.spec.face.grin_definition * smoothstep(.20,.85,e.teeth) * smoothstep(.15,.70,e.smile)
                clenched=grin*(1.-smoothstep(.56,.94,e.open))
                frac=min(.91,.13+.32*e.teeth+.40*clenched)
                tooth_top.append(dental(a,lerp(y,z,.035)))
                tooth_bottom.append(dental(a,lerp(y,z,frac*(1.-.30*u*u))))
            if len(tooth_top)>=3:
                pt.flat([tooth_top+tooth_bottom[::-1]],'#efe8dd')
                # Clenched cartoon smiles show a joined lower row, with a
                # restrained seam and a few divisions instead of a white crescent.
                if clenched>.10:
                    teeth_seam=[]
                    for i in inds:
                        a,y=up[i]; _,z=lo[i]
                        u=mouth_u(a)
                        if u>.84: continue
                        teeth_seam.append(dental(a,lerp(y,z,.40)))
                        if i % 4 == 0 and u<.75:
                            pt.line([dental(a,lerp(y,z,.09)),dental(a,lerp(y,z,.71))],
                                    '#a5988f',hh*.007*clenched,fixed=True)
                    if len(teeth_seam)>2:
                        pt.line(teeth_seam,'#76655e',hh*.010*clenched,fixed=True)
        if not (deep and view.c<.18) and e.open>.42 and square<=.16 and not (fig.spec.face.grin_definition>.5 and e.teeth>.8 and e.smile>.7):
            tongue_top,tongue_bottom=[],[]
            for i in inds:
                a,y=up[i]; _,z=lo[i]
                u=mouth_u(a)
                if u>.67:continue
                tongue_top.append(project(a,lerp(y,z,.70+.15*u*u)))
                tongue_bottom.append(project(a,lerp(y,z,.96)))
            if len(tongue_top)>=3:
                pt.flat([tongue_top+tongue_bottom[::-1]],'#a65a54')
        if stylized>0.:
            seam=mix('#462827',INK,.75*stylized)
            for rim in (top,bot):
                _tapered_contour(pt,rim,seam,.24*ink_weight*stylized,root=.14,tip=.14)
    else:
        seam=mix(mix(shade(skin,.51),'#673c34',.28),INK,.75*stylized)
        _tapered_contour(pt,top,seam,.34*ink_weight,root=.10+.16*stylized,tip=.10+.16*stylized)
    highlight=[]
    for i in inds:
        a,y=lo[i]; u=mouth_u(a)
        if u<.48:
            highlight.append(project(a,y+.012*hh*lips*(1-u*u)))
    if len(highlight)>=3:
        _tapered_contour(pt,highlight,light(lowlip,.13),.18*(1.-.55*stylized),root=.03,tip=.03)
    # A tiny recessed crease below the central lower lip gives the chin a
    # distinct upper plane. It follows the open-mouth pose, not the rest art.
    if e.open < .65:
        crease=[]
        for i in inds:
            a,y=lo[i]; u=mouth_u(a)
            if u<.50:
                crease.append(project(a,y+hh*(.036+.005*lips)*(1.-.30*u*u)))
        if len(crease)>=3:
            _tapered_contour(pt,crease,shade(skin,.12),.20*(1.-.40*stylized),root=.02,tip=.02)
    # A broad smile pulls the corner and buccal fold up together. Keep the
    # stroke short and low contrast so it does not form a painted muzzle.
    if e.smile > .42:
        for i,sgn in ((0,-1.),(-1,1.)):
            if (i == 0 and inds[0] != 0) or (i == -1 and inds[-1] != len(up)-1):
                continue
            a,y=up[i]
            fold=fig.spec.face.expression_folds*smoothstep(.38,1.,e.smile)
            fold*=1.+.28*sgn*view.lateral*e.grin_width_skew
            fold*=1.-.30*laugh
            pts=[(a,y),(a+sgn*(1.6+1.6*fold),y-(.006+.013*fold)*hh),
                 (a+sgn*(2.7+2.1*fold),y-(.018+.025*fold)*hh),
                 (a+sgn*(3.1+2.7*fold),y-(.028+.043*fold)*hh)]
            for run in surface_line(ctx,fig.head, [(_facial_surface_angle(fig,a,y),y) for a,y in pts], out=.03,thresh=.20):
                if laugh>.05 and len(run)>1:
                    run=[project(a,y)]+list(run[1:])
                _tapered_contour(pt,run,mix(shade(skin,.20+.28*fold),INK,.30*fold),.22+.52*fold,root=.20+.20*fold,tip=.02)


def _mouth(ctx: Ctx, pt: Paint, e: Expression) -> None:
    fig = ctx.fig
    hd = fig.head
    kind = fig.face["nose"]
    if kind in ("bird", "pigeon", "finch", "owl", "goose"):
        # From behind, the beak is the fixed one drawn under the head.
        if ctx.view.c > -0.05:
            if kind in ("finch", "goose"):
                _shaped_bill(ctx, pt, e.open, expression=e)
            else:
                _beak(ctx, pt, e.open)
        return
    if kind == "walrus":
        from .walrus import mouth_paint
        mouth_paint(ctx, pt, e)
        return
    if kind == "elephant":
        from .elephant import mouth_paint

        mouth_paint(ctx, pt, e)
        return
    if kind == "nautilus":
        from .nautilus import mouth_paint

        mouth_paint(ctx, pt, e)
        return
    if kind == "alligator":
        _alligator_mouth(ctx, pt, e)
        return
    lips = fig.spec.face.makeup == "geisha" and fig.species == "human"
    if fig.species == 'human' and face_construction(fig.spec) == 'smooth' and not lips:
        _smooth_mouth(ctx,pt,e)
        return
    if lips:
        _painted_lips(ctx, pt, e)
    lip = mix(ctx.skin, "#9c3c3c", 0.32) if fig.species == "human" else shade(ctx.skin, 0.5)
    tint = family_of(fig.spec).face.lip_color if fig.species == "human" and not lips else None
    lateral = ctx.view.lateral if fig.spec.face.expression_profile else 1.0
    up = [q for q in _mouth_points(fig, e, False, lateral=lateral) if ctx.view.facing(q[0]) > 0.04]
    lo = [q for q in _mouth_points(fig, e, True, lateral=lateral) if ctx.view.facing(q[0]) > 0.04]
    if len(up) < 2:
        return
    out = 0.05 if fig.species == "human" else 0.12
    if _anatomical(fig) and not lips:
        _anatomical_lips(ctx, pt, e, up, lo)
    if e.open > 0.06:
        poly = [ctx.p(hd.point(a, y, out)) for a, y in up] + [ctx.p(hd.point(a, y, out * 0.4)) for a, y in reversed(lo)]
        cavity = "#232323" if fig.spec.family == "void" else "#5a2a26"
        pt.region([poly], cavity, outline=0.22, smooth=True)
        if e.teeth > 0.05:
            teeth = [ctx.p(hd.point(a, y + 0.012 * fig.hh * e.teeth, out)) for a, y in up[1:-1]]
            if len(teeth) >= 2:
                pt.line(teeth, "#f2f2f2" if fig.spec.family == "void" else "#f2ece2", 0.014 * fig.hh * (1.0 + e.teeth), smooth=True, fixed=True)
        tongue = [ctx.p(hd.point(a * 0.5, y - 0.012 * fig.hh, out * 0.5)) for a, y in lo[2:-2]]
        if len(tongue) >= 2 and e.open > 0.4:
            pt.line(tongue, "#929292" if fig.spec.family == "void" else "#b04a48", 0.012 * fig.hh * 2.0, smooth=True, fixed=True)
    else:
        line = [ctx.p(hd.point(a, y, out)) for a, y in up]
        if e.teeth > 0.3 and fig.species == "human":
            lo2 = [ctx.p(hd.point(a, y + 0.02 * fig.hh, out)) for a, y in up]
            pt.region([line + list(reversed(lo2))], "#f2f2f2" if fig.spec.family == "void" else "#f2ece2", outline=0.2, smooth=True)
        if _anatomical(fig) and not lips:
            pt.line(line, "#b8b8b8" if fig.spec.family == "void" else mix(shade(ctx.skin,.58),"#703c37",.45), .36, fixed=True)
        else:
            pt.line(line, tint or mix(style().ink, lip, 0.3), 0.38 * (family_of(fig.spec).face.lip if fig.species == "human" else 1.0))
    if fig.species == "human" and not lips and not _anatomical(fig):
        ym = fig.fy(fig.face["mouth_f"])
        lower = [(a * 0.55, ym + 0.04 * fig.hh + 0.004 * fig.hh * (a / 9.0) ** 2 + 0.085 * e.open * fig.hh) for a in range(-9, 10, 3)]
        for run in surface_line(ctx, hd, lower, out=0.05, thresh=0.1):
            pt.line(run, light(ctx.skin, 0.55) if tint else mix(ctx.skin_sh, lip, 0.4), 0.26 + 0.12 * fig.spec.face.lips)


def _anatomical_lips(ctx: Ctx, pt: Paint, e: Expression, up, lo) -> None:
    """Subtle upper/lower lip planes following the mouth's actual seam.

    They change with the same expression and viseme as the mouth opening,
    with no disconnected highlight dash. Void retains grayscale only.
    """
    fig=ctx.fig
    hh=fig.hh
    mw=fig.face["mouth_alpha"]*(1+e.wide-.45*e.round)
    if len(up)<3 or mw<=0:
        return
    def edge(points, lower):
        result=[]
        for a,y in points:
            u=abs(a)/mw
            taper=max(0,1-u*u)**.8
            if lower:
                offset=.024*hh*fig.spec.face.lips*taper
            else:
                cupid=.75+.25*gauss(u,.30,.18)
                offset=-.018*hh*fig.spec.face.lips*taper*cupid
            result.append((a,y+offset))
        return result
    def plane(a,b,color):
        pt.flat([[ctx.p(fig.head.point(t,y,.055)) for t,y in a+b[::-1]]],color,smooth=True)
    skin=face_skin(ctx)
    void=fig.spec.family=="void"
    upper=mix(skin,"#858585" if void else "#9a5147",.18 if void else .25)
    lower=mix(skin,"#909090" if void else "#ecb29a",.20 if void else .38)
    plane(edge(up,False),up,upper)
    plane(lo,edge(lo,True),lower)


def _painted_lips(ctx: Ctx, pt: Paint, e: Expression) -> None:
    """A geisha's painted lips: red, smaller than the mouth (a bud in the
    middle of it), on the upper and the lower lip."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    up = [(a * 0.55, y) for a, y in _mouth_points(fig, e, False)]
    lo = [(a * 0.55, y) for a, y in _mouth_points(fig, e, True)]
    top = [(a, y - 0.022 * hh * (1.0 - (i / 5.0 - 1.0) ** 2) - 0.004 * hh) for i, (a, y) in enumerate(up)]
    bot = [(a, y + 0.03 * hh * (1.0 - (i / 5.0 - 1.0) ** 2) + 0.004 * hh) for i, (a, y) in enumerate(lo)]
    poly = [ctx.p(hd.point(a, y, 0.06)) for a, y in top if ctx.view.facing(a) > 0.04]
    poly += [ctx.p(hd.point(a, y, 0.06)) for a, y in reversed(bot) if ctx.view.facing(a) > 0.04]
    if len(poly) >= 4:
        pt.flat([poly], PAINT_RED, smooth=True)


def _jaw_line(fig: Figure, e: Expression, lower: bool) -> List[Tuple[float, float]]:
    """An alligator's jaw line along the snout (or, with ``lower``, the lower
    jaw's edge when the mouth is open), as (alpha, y): it runs back from the
    tip along each side, waves a little, and turns up at the corner behind
    (a smile turns it up more). The jaw opens on a hinge at the back, so an
    open mouth is widest at the tip."""
    lay = fig.face
    hh = fig.hh
    mw = lay["mouth_alpha"] * (1.0 + 0.4 * e.wide)
    ym = fig.fy(lay["mouth_f"])
    wave = lay.get("mouth_wave", 0.0)
    out = []
    for i in range(49):
        t = lerp(-1.0, 1.0, i / 48.0)
        u = abs(t)
        # Down over the big front teeth, up, down again, then up at the back
        # into the corner of the mouth.
        y = ym + wave * hh * (gauss(u, 0.2, 0.09) - 0.8 * gauss(u, 0.4, 0.08) + 0.7 * gauss(u, 0.6, 0.1))
        # The smile: the line curls up behind and under the eye.
        y -= (0.22 + 0.05 * e.smile) * hh * smoothstep(0.7, 1.0, u) ** 1.4
        y -= 0.02 * e.skew * hh * smoothstep(0.6, 1.0, max(0.0, t))
        if lower:
            y += 0.12 * e.open * hh * (1.0 - u) ** 0.85
        out.append((t * mw, y))
    return out


def _alligator_mouth(ctx: Ctx, pt: Paint, e: Expression) -> None:
    """The jaw line and the teeth. Shut, the upper teeth show along the jaw
    line (the lower ones fit inside the upper jaw); open, the mouth is a
    wedge from the hinge with teeth on both edges. Face paint puts red on the
    front of the jaw line."""
    fig = ctx.fig
    hd = fig.head
    hh = fig.hh
    full_up, full_lo = _jaw_line(fig, e, False), _jaw_line(fig, e, True)
    up = [q for q in full_up if ctx.view.facing(q[0]) > 0.04]
    lo = [q for q in full_lo if ctx.view.facing(q[0]) > 0.04]
    if len(up) < 2:
        return
    # Seen from behind, only the corners show: draw each visible stretch
    # on its own, never a line across the back of the head.
    runs: List[List[Tuple[float, float]]] = [[]]
    for q in full_up:
        if ctx.view.facing(q[0]) > 0.04:
            runs[-1].append(q)
        elif runs[-1]:
            runs.append([])
    runs = [r for r in runs if len(r) >= 2]
    out = 0.06
    tooth = "#efe8d2"
    is_open = e.open > 0.06

    def teeth(line: List[Tuple[float, float]], down: float) -> None:
        # Small cones along the line, every other sample, pointing ``down``
        # (+1) or up (-1); none in the corners.
        for i in range(1, len(line) - 1, 1):
            a, y = line[i]
            if i % 2 or abs(a) > 0.72 * fig.face["mouth_alpha"] or not visible(ctx, a, 0.12):
                continue
            ln = (0.13 if i % 4 == 2 else 0.1) * hh * (1.0 - 0.3 * abs(a) / fig.face["mouth_alpha"])
            da = 2.8
            tri = [ctx.p(hd.point(a - da, y, out)), ctx.p(hd.point(a + da, y, out)), ctx.p(hd.point(a, y + down * ln, out + 0.004 * hh))]
            pt.region([tri], tooth, outline=FINE * 0.45)

    if is_open and len(runs) == 1:
        poly = [ctx.p(hd.point(a, y, out)) for a, y in up] + [ctx.p(hd.point(a, y, out * 0.5)) for a, y in reversed(lo)]
        pt.region([poly], "#c46a72" if _pale(ctx) else "#4a2422", outline=0.22, smooth=True)
        tongue = [ctx.p(hd.point(a * 0.7, y - 0.018 * hh, out * 0.5)) for a, y in lo if abs(a) < 0.6 * fig.face["mouth_alpha"]]
        if len(tongue) >= 2 and e.open > 0.3:
            pt.line(tongue, "#b8746a", 0.03 * hh, smooth=True, fixed=True)
        teeth(lo, -1.0)
    # The dark line of the closed jaw, wide enough that the white teeth
    # read against it at game scale (on a white hide too).
    gum = mix(style().ink, shade(ctx.skin, 0.5), 0.2)
    for r in runs:
        pt.line([ctx.p(hd.point(a, y, out)) for a, y in r], gum, max(0.6, 0.07 * hh))
    teeth(up, 1.0)
    if fig.spec.face.makeup == "geisha":
        # Red on the front of the jaw line, like painted lips.
        for edge in ((up, lo) if is_open else (up,)):
            front = [ctx.p(hd.point(a, y, out + 0.01)) for a, y in edge if abs(a) < 0.3 * fig.face["mouth_alpha"]]
            if len(front) >= 2:
                pt.line(front, PAINT_RED, 0.022 * hh, smooth=True)


def _eye_corners(ctx: Ctx, pt: Paint, eyes: Dict[float, Dict[str, object]]) -> None:
    """Face paint's red at the outer corner of each eye (mejiri)."""
    fig = ctx.fig
    for sgn, g in eyes.items():
        if gator_far(ctx, sgn):
            continue
        o = g["outer"]
        pts = [(o[0] - sgn * 1.5, o[1] - 0.2 * g["eh"]), (o[0] + sgn * 3.0, o[1] - 0.45 * g["eh"]), (o[0] + sgn * 7.0, o[1] - 0.5 * g["eh"])]
        for run in _eye_runs(ctx, g, pts, 0.07, 0.2):
            pt.line(run, PAINT_RED, 0.32 * g["eh"], smooth=True)


def face_parts(ctx: Ctx) -> List[Part]:
    """Every expression's eyes, brows and mouths, the blink, and the fixed
    face lines (the nose, age), as parts on the head bone."""
    fig = ctx.fig
    out: List[Part] = []
    expressions = expression_palette(fig.spec.face.expression_profile)
    if ctx.view.mirrored and fig.species == "finch":
        expressions = {name: replace(e, gaze=(-e.gaze[0], e.gaze[1]), skew=-e.skew) for name, e in expressions.items()}
    elif fig.spec.face.expression_profile and ctx.view.mirrored:
        expressions = {name: replace(e, gaze=(-e.gaze[0], e.gaze[1]), lid_skew=-e.lid_skew, brow_skew=-e.brow_skew) for name, e in expressions.items()}
    if fig.species == "tortoise":
        from .tortoise import face_parts as tortoise_face_parts
        return tortoise_face_parts(ctx, expressions)
    if fig.species == "cephalopod":
        from .cephalopod import face_parts as cephalopod_face_parts
        return cephalopod_face_parts(ctx, expressions)
    if fig.species == "nautilus":
        from .nautilus import face_parts as nautilus_face_parts
        return nautilus_face_parts(ctx, expressions)
    fixed = ctx.new()
    neutral_eyes = {sgn: _eye_geometry(fig, sgn, expressions["neutral"]) for _n, _s, sgn in SIDES}
    _age_lines(ctx, fixed, neutral_eyes)
    if fig.face["nose"] == "human":
        if fig.spec.face.freckles > 0:
            count = round(7*fig.spec.face.freckles)
            for sgn in (-1.,1.):
                for a,f,r in [(24,.586,.010),(31,.56,.012),(39,.59,.010),
                              (45,.568,.008),(32,.62,.008),(50,.603,.009),
                              (20,.625,.007)][:count]:
                    if ctx.view.facing(sgn*a) > .22:
                        fixed.dot(ctx.p(fig.head.point(sgn*a,fig.fy(f),.05)),
                                  fig.hh*r, mix(ctx.skin,"#825036",.52))
        _human_nose(ctx, fixed)
    if fig.spec.face.makeup == "geisha":
        _eye_corners(ctx, fixed, neutral_eyes)
    if fixed.els:
        out.append(Part("face_lines", "head", 54.0, fixed.els, "Face Lines"))
    for name, e in expressions.items():
        eyes, brows = ctx.new(), ctx.new()
        # An eye on the far side of an alligator's head is under the head
        # (with its bump); it shares the expression's channel.
        eyes_far, brows_far = ctx.new(), ctx.new()
        for _n, _s, sgn in SIDES:
            g = _eye_geometry(fig, sgn, e)
            far = gator_far(ctx, sgn)
            _draw_eye(ctx, eyes_far if far else eyes, g, e)
            _brow(ctx, brows_far if far else brows, g, sgn, e)
        default = 1 if name == "neutral" else 0
        if eyes.els:
            out.append(Part(eyes_part(name), "head", 54.2, eyes.els, f"Eyes - {name}", eyes_part(name) + "_vis", default))
        if brows.els:
            out.append(Part(brows_part(name), "head", 54.3, brows.els, f"Brows - {name}", brows_part(name) + "_vis", default))
        if eyes_far.els:
            out.append(Part(eyes_part(name) + "_far", "head", 49.6, eyes_far.els, f"Eyes - {name} (far)", eyes_part(name) + "_vis", default))
        if brows_far.els:
            out.append(Part(brows_part(name) + "_far", "head", 49.7, brows_far.els, f"Brows - {name} (far)", brows_part(name) + "_vis",
                            default))
    articulated = _articulated_face(ctx) and "neutral_head_elements" in ctx.extra
    variants = {}
    for name in TALKING:
        for vis in VISEMES:
            mouth = ctx.new()
            expression = with_viseme(expressions[name], vis)
            mctx = ctx
            if articulated and (name,vis) != ("neutral","rest"):
                from .facial_actuation import JawSurface, deformation_key
                key = deformation_key(fig,expression,ctx.view.lateral)
                edges = (_smooth_mouth_landmarks(fig,expression,ctx.view.lateral)
                         if fig.spec.face.mouth_depth>0. and expression.open>.16 else None)
                cache_key = (key, tuple(tuple(row) for row in edges) if edges else None)
                if cache_key not in variants:
                    if not any(key) and edges is None:
                        variants[cache_key] = (ctx,ctx.extra["neutral_head_elements"])
                    else:
                        hd = JawSurface(fig,key,edges)
                        mctx = replace(ctx,fig=replace(fig,head=hd),
                                       extra={**ctx.extra,"articulated_head_variant":True})
                        # These caches depend on the surface, not the recipe.
                        for cache in ("head_illumination","projected_face_visibility"):
                            mctx.extra.pop(cache,None)
                        els = next(p.els for p in head_parts(mctx) if p.name == "head")
                        variants[cache_key] = (mctx,els)
                mctx,els = variants[cache_key]
                out.append(Part("head__"+name+"__"+vis,"head",50.0,els,
                                f"Head - {name} {vis}",mouth_part(name,vis)+"_vis",0))
            _mouth(mctx, mouth, expression)
            if mouth.els:
                default = 1 if (name, vis) == ("neutral", "rest") else 0
                z = (27.0 if fig.species == "elephant" and ctx.view.c < -.15 else
                     49.4 if fig.species == "nautilus" and ctx.view.c < -.25 else 54.6)
                out.append(Part(mouth_part(name, vis), "head", z, mouth.els, f"Mouth - {name} {vis}", mouth_part(name, vis) + "_vis", default))
    blink, blink_far, crossed = ctx.new(), ctx.new(), ctx.new()
    for _n, _s, sgn in SIDES:
        g = _eye_geometry(fig, sgn, expressions["neutral"])
        sh = _eye_shapes(ctx, g)
        if sh is None:
            continue
        b = blink_far if gator_far(ctx, sgn) else blink
        lid = [(x, y - 0.06 * g["eh"]) for x, y in sh["top"]] + [(x, y + 0.06 * g["eh"]) for x, y in sh["bottom"][1:-1]]
        if fig.species == "finch":
            # Runtime blinks can overlay any emotion, including surprise.
            # Cover the union of their apertures, but stay underneath the
            # brows, beak and glasses. No open-eye fragments remain.
            apertures = [_eye_shapes(ctx,_eye_geometry(fig,sgn,e)) for e in expressions.values()]
            mask = hull([q for aperture in apertures if aperture for q in aperture["shape"]])
            cx = sum(x for x,_ in mask)/len(mask)
            cy = sum(y for _,y in mask)/len(mask)
            color = _finch_coat_at(ctx,g["alpha"],fig.face["eye_f"])
            b.flat([[(cx+1.15*(x-cx),cy+1.19*(y-cy)) for x,y in mask]],color)
            crossed.flat([[(cx+1.15*(x-cx),cy+1.19*(y-cy)) for x,y in mask]],color)
            radius = .52*g["eh"]
            for slope in (-1, 1):
                ends = [(cx-radius,cy-slope*radius),(cx+radius,cy+slope*radius)]
                _tapered_contour(crossed,_quad_curve(ends[0],(cx,cy),ends[1]),shade(color,.25),.75,root=.42,tip=.42)
            a,z = sh["top"][0],sh["top"][-1]
            middle = ((a[0]+z[0])*.5,(a[1]+z[1])*.5+.12*g["eh"])
            _tapered_contour(b,_quad_curve(a,middle,z),shade(color,.65),.43,root=.17,tip=.22)
            continue
        if fig.spec.face.expression_profile or (fig.species == "human" and face_construction(fig.spec) == "smooth"):
            # The authored blink is an eyelid, not another outlined eye.
            # Cover the open-eye ink before drawing a single closed line.
            cx = sum(x for x, _ in lid) / len(lid)
            cy = sum(y for _, y in lid) / len(lid)
            smooth = fig.species == 'human' and face_construction(fig.spec) == 'smooth'
            # Cover the aperture and lash, but retain the orbital crease
            # and the brow above it. Large eyes need a close-fitting mask.
            mask = [(cx + (1.20 if smooth else 1.12) * (x - cx), cy + (1.30 if smooth else 1.34) * (y - cy)) for x, y in lid]
            color = _smooth_skin_tone(ctx,g['alpha'],g['y']) if smooth else face_skin(ctx)
            if fig.species == "finch" and not painted(ctx):
                color = _finch_coat_at(ctx,g["alpha"],fig.face["eye_f"])
            b.flat([mask], color)
            a, z = sh["top"][0], sh["top"][-1]
            middle = ((a[0] + z[0]) / 2, (a[1] + z[1]) / 2 + 0.13 * g["eh"])
            b.line(_quad_curve(a, middle, z), "#e9e9e9" if fig.spec.family == "void" else INK, 0.40)
        else:
            b.region([lid], face_skin(ctx), outline=0.12)
            b.line([(x, y + 0.22 * g["eh"]) for x, y in sh["top"]], INK, 0.34)
    if crossed.els:
        out.append(Part("death_eyes", "head", 54.3, crossed.els, "Closed eyes", "death_eye_vis", 0))
    if blink.els:
        out.append(Part("face_blink", "head", 54.25 if fig.species == "finch" else 55.9, blink.els, "Blink", "face_blink_vis", 0))
    if blink_far.els:
        out.append(Part("face_blink_far", "head", 49.8, blink_far.els, "Blink (far)", "face_blink_vis", 0))
    return out


#: How far a finch's lenses turn out from straight ahead (degrees).
LENS_TURN = 32.0


def _finch_spectacle_geometry(fig: Figure, eyes):
    """Rigid spectacles in head space (centimetres).

    Each lens is a flat circle that stands clear of the feathers before its
    eye. It is never wrapped on the head, so a turn of the head only makes it
    narrower. The bridge and the temples start exactly on the rims.
    """
    hh, hd = fig.hh, fig.head
    lenses = {}
    for sign, g in eyes.items():
        y = g["y"] - .010 * hh
        r = max(.135 * hh, .60 * g["ew"])
        q = math.radians(LENS_TURN)
        across, normal = (sign * math.cos(q), 0., -math.sin(q)), (sign * math.sin(q), 0., math.cos(q))
        eye = hd.point(g["alpha"], y, 0.)
        # Out along the normal until no part of the rim is in the head.
        def clear(d):
            return all(not _inside_head(fig, add3(add3(eye, scale3(normal, d)), (across[0] * r * math.cos(t), r * math.sin(t), across[2] * r * math.cos(t))))
                       for t in (i * math.tau / 24 for i in range(24)))
        d = .03 * hh
        while d < .16 * hh and not clear(d):
            d += .005 * hh
        # The two rims leave room between them for the bridge.
        c = add3(eye, scale3(normal, d))
        c = (sign * max(abs(c[0]), abs(across[0]) * r + .035 * hh), y, c[2])

        def rim(t, c=c, across=across, r=r):
            return add3(c, (across[0] * r * math.cos(t), r * math.sin(t), across[2] * r * math.cos(t)))

        nasal_t, temporal_t = math.pi + .45, math.tau - .30
        ring = [rim(t) for t in sorted({i * math.tau / 64 for i in range(64)} | {nasal_t, temporal_t})]
        inner, outer = rim(nasal_t), rim(temporal_t)
        # A straight arm to over the ear, held off the feathers.
        end = hd.point(sign * 108., y - .03 * hh, .01 * hh)
        temple = [outer]
        for k in range(1, 13):
            u = k / 12.
            a = tuple(lerp(m, n, u) for m, n in zip(outer, end))
            while _inside_head(fig, a):
                a = (a[0] + sign * .01 * hh, a[1], a[2])
            temple.append(a)
        lenses[sign] = dict(ring=ring, inner=inner, outer=outer, temple=temple)
    left, right = (lenses[k]["inner"] for k in (-1., 1.))
    # The bridge arches over the root of the beak.
    top = min(left[1], right[1]) - .030 * hh
    front = max(max(left[2], right[2]) + .02 * hh, hd.point(0., top, .03 * hh)[2])
    bridge = [left]
    for k in range(1, 12):
        u = k / 12.
        bell = math.sin(math.pi * u)
        bridge.append((lerp(left[0], right[0], u), lerp(left[1], right[1], u) + (top - left[1]) * bell,
                       lerp(left[2], right[2], u) + (front - left[2]) * bell))
    return lenses, bridge + [right]


def _inside_head(fig: Figure, q: Vec3) -> bool:
    if not fig.head.top < q[1] < fig.head.bottom:
        return False
    s = fig.head.section(q[1])
    z = q[2] - s.cz
    return (q[0] / max(1e-6, s.rx)) ** 2 + (z / max(1e-6, s.rzf if z > 0. else s.rzb)) ** 2 < 1.


def _behind_finch_head(ctx: Ctx, q: Vec3) -> bool:
    """Whether the head or the closed beak is between ``q`` and the camera."""
    fig, hh = ctx.fig, ctx.fig.hh
    cam = (-ctx.view.s, 0., ctx.view.c)
    lay = fig.face
    yb = fig.fy(lay["mouth_f"])
    root = fig.head.point(0., yb, 0.)[2]
    length = lay["beak"] * hh
    for k in range(1, 56):
        a = add3(q, scale3(cam, .02 * hh * k))
        if _inside_head(fig, a):
            return True
        u = (a[2] - root) / length
        if 0. <= u < 1.:
            w, h = .20 * hh * lay["beak_w"] * (1. - u), .13 * hh * lay["beak_h"] * (1. - u)
            if (a[0] / w) ** 2 + ((a[1] - yb) / h) ** 2 < 1.:
                return True
    return False


def _finch_spectacles(ctx: Ctx, eyes) -> List[Part]:
    fig, view = ctx.fig, ctx.view
    hh = fig.hh
    pt = ctx.new()
    lenses, bridge = _finch_spectacle_geometry(fig, eyes)
    dark, metal, glint = "#382b2c", "#a38360", "#e9d2a8"

    def wire(points, width, closed=False):
        """The runs of a wire that the head and the beak do not hide."""
        shown = [not _behind_finch_head(ctx, q) for q in points]
        if closed and all(shown):
            runs = [list(points) + [points[0]]]
        else:
            if closed:
                k = shown.index(False)
                points, shown = points[k:] + points[:k], shown[k:] + shown[:k]
            runs, run = [], []
            for q, on in zip(points, shown):
                if on:
                    run.append(q)
                elif run:
                    runs.append(run)
                    run = []
            runs.append(run)
        for run in runs:
            if len(run) > 1:
                path = [ctx.p(q) for q in run]
                pt.line(path, dark, width, smooth=False, fixed=True)
                pt.line(path, metal, width * .42, smooth=False, fixed=True)

    # Temples first. Their back ends stop in the feathers.
    for g in lenses.values():
        wire(g["temple"], .36)
    for g in lenses.values():
        ring = g["ring"]
        if not any(_behind_finch_head(ctx, q) for q in ring):
            # Almost clear glass: preserve the avian pupil and eyelid acting.
            pt.flat([[ctx.p(q) for q in ring]], "#d8ebeb", opacity=.035)
            upper = [q for q in ring if q[1] < min(p[1] for p in ring) + .024 * hh]
            pt.line([ctx.p(q) for q in upper], glint, .17, smooth=False, fixed=True)
        wire(ring, .66, closed=True)
        if not _behind_finch_head(ctx, g["outer"]):
            pt.dot(ctx.p(g["outer"]), .013 * hh, metal)
            pt.dot(ctx.p(g["outer"]), .0055 * hh, glint)
    wire(bridge, .58)
    return [Part("face_glasses", "head", 56.5, pt.els, "Glasses", feature="acc:glasses")] if pt.els else []


def glasses_parts(ctx: Ctx) -> List[Part]:
    fig = ctx.fig
    kind = next((item for item in EYEWEAR if item in fig.spec.outfit.accessories), None)
    if kind is None:
        return []
    # New styles explicitly support human heads; retain the established
    # generic spectacles on animals rather than force a human fit onto them.
    if kind != "glasses" and fig.species != "human":
        return []
    pt = ctx.new()
    hd = fig.head
    frame = "#2b2420"
    eyes = {sgn: _eye_geometry(fig, sgn, EMOTIONS["neutral"]) for _n, _s, sgn in SIDES}
    if fig.species == "finch":
        return _finch_spectacles(ctx, eyes)
    if fig.species == "human" and (face_construction(fig.spec) == "smooth" or kind != "glasses"):
        from .facial_details import paint_spectacles
        return paint_spectacles(ctx, eyes, _eye_point, kind)
    for sgn, g in eyes.items():
        c = add3(_eye_point(fig, g, *g["center"], 0.0), scale3(_eye_normal(fig, g), 0.9))
        r = g["ew"] * 0.62
        if ctx.view.facing(g["alpha"]) > 0.1:
            rim = [ctx.p(add3(c, (r * math.cos(t), 0.85 * r * math.sin(t), 0.0))) for t in (2 * math.pi * i / 18 for i in range(18))]
            pt.flat([rim], "#dfe8ea", opacity=0.12 if "eye_open" in fig.face else 0.35)
            pt.line(rim + [rim[0]], frame, 0.32)
        a0 = g["alpha"] - (-sgn) * 18.0
        pts = [(lerp(a0, sgn * 92.0, t), g["y"] - 0.01 * fig.hh) for t in (0.0, 0.3, 0.6, 1.0)]
        for run in surface_line(ctx, hd, pts, out=0.4, thresh=0.25):
            pt.line(run, frame, 0.3)
    if visible(ctx, 0.0, 0.2):
        gr, gl = eyes.get(-1.0), eyes.get(1.0)
        a = add3(hd.point(*gr["inner"], 0.0), (0.0, -0.3, 0.9))
        b = add3(hd.point(*gl["inner"], 0.0), (0.0, -0.3, 0.9))
        pt.line([ctx.p(a), ctx.p(add3(scale3(add3(a, b), 0.5), (0.0, -0.4, 0.5))), ctx.p(b)], frame, 0.32)
    return [Part("face_glasses", "head", 56.5, pt.els, "Glasses", feature="acc:glasses")] if pt.els else []


# ---- hats -----------------------------------------------------------------------------------------

_BANDS = {"cap": (0.25, 0.36), "flat_cap": (0.26, 0.33), "beanie": (0.27, 0.34), "headscarf": (0.24, 0.5), "top_hat": (0.24, 0.3),
          "bowler": (0.24, 0.3), "brimmed": (0.23, 0.29), "campaign": (0.23, 0.29), "helmet": (0.22, 0.46), "beret": (0.2, 0.3),
          "garrison_cap": (0.17, 0.24), "peaked_cap": (0.24, 0.28),
          "authority_command_cap": (0.24, 0.28), "toque": (0.24, 0.24)}
_BANDS.update({kind: _BANDS["helmet"] for kind in HELMET_VARIANTS})
#: The military hats: drawn by ``_military_hat``.
_MILITARY = ("helmet", "beret", "garrison_cap", "peaked_cap", "authority_command_cap")


def _toque(ctx: Ctx, pt: Paint, col: str, sit: float) -> None:
    """A cook's hat: brimless linen, a folded band and a pleated crown.
    ``sit`` is the height of its lower edge."""
    fig = ctx.fig
    hh = fig.hh
    base = fig.skull.section(sit)
    padding = 0.065 * hh
    rx, front, back = base.rx + padding, base.rzf + padding, base.rzb + padding

    def ring(height: float, width: float, rake: float = 0.0) -> RingKey:
        return RingKey(sit - height * hh, rx * width, front * width, back * width, base.cl, base.cz - rake * hh)

    def pleat(angle: float, y: float) -> float:
        strength = min(1.0, max(0.0, (sit - y - 0.13 * hh) / (0.28 * hh)))
        return 0.055 * hh * strength * (0.5 + 0.5 * math.cos(math.radians(8 * angle))) ** 2

    crown = Loft([ring(0.81, 0.20, 0.05), ring(0.77, 0.68, 0.05), ring(0.66, 1.10, 0.05),
                  ring(0.37, 1.08, 0.025), ring(0.14, 0.98), ring(0.0, 1.0)], [pleat])
    shaded_region(ctx, pt, crown, crown.top, crown.bottom, col, lit=True)
    for angle in range(-158, 180, 45):
        fold = [(angle, sit - height * hh) for height in (0.21, 0.35, 0.50, 0.62)]
        for run in surface_line(ctx, crown, fold, out=0.05, thresh=0.24):
            pt.line(run, shade(col, 0.28), FINE * 0.85, smooth=True)
    band = Loft([ring(0.16, 1.018), ring(0.03, 1.025), ring(-0.01, 0.993)])
    shaded_region(ctx, pt, band, band.top, band.bottom, shade(col, 0.09), lit=True)
    for run in surface_line(ctx, band, [(a, sit - 0.045 * hh) for a in range(-180, 181, 10)], out=0.05):
        pt.line(run, light(col, 0.2), FINE * 0.75, smooth=True)


def hat_parts(ctx: Ctx, hat: str, color: str, feature: str) -> List[Part]:
    fig = ctx.fig
    pt = ctx.new()
    if hat == "none":
        return []
    hh = fig.hh
    col = color
    front, back = _BANDS[hat]
    # The band sits as far above the brows as on a human head, so a hat
    # never hides an animal's higher-set eyes.
    face = fig.face
    brow = face["eye_f"] - 0.5 * face["eye_w"] * face["eye_open"] if "eye_open" in face else face["brow_f"]
    if hat == "cap" and "eye_open" in face:
        # The peak of a cap dips in front of its band.
        brow -= 0.035
    lift = max(0.0, front - (brow - 0.145))
    # A head whose eyes sit on bumps at its very top (an alligator's) wears
    # the band level with the tops of the bumps, behind them, so that no
    # brim comes down over the eyes.
    if fig.species == "alligator":
        lift = front - (fig.face["eye_f"] - 0.15)
    else:
        lift = min(lift, max(0.0, front - 0.05))
    front, back = front - lift, back - lift

    def band(a: float) -> float:
        return lerp(back, front, 0.5 + 0.5 * math.cos(math.radians(a)))

    # A hat sits over the fullest authored hair choice, including wardrobe
    # alternates that may be enabled after the hat part has been generated.
    hair_choices = (fig.spec.hair.style, *(item.partition(":")[2]
                    for item in fig.spec.outfit.wardrobe if item.startswith("hair:")))
    t_hair = max(hair_thickness(fig, "short"), *(hair_thickness(fig, cut)
                 for cut in hair_choices))
    sk = fig.skull
    t = t_hair + 0.45

    def under_band(a: float, y: float) -> float:
        return band(a) - (y - fig.crown) / hh

    from . import headwear, helmetdesign
    if hat in helmetdesign.VARIANTS:
        if headwear.supports(fig, hair_choices):
            helmetdesign.paint(ctx, pt, hat, col, hair_choices)
        else:
            # Keep the existing nonhuman/nihongami fit; only the feature
            # name changes so wardrobe swaps still select the authored hat.
            _military_hat(ctx, pt, "helmet", col, t, band, lift)
    elif hat in ("beanie", "helmet") and headwear.supports(fig, hair_choices):
        headwear.paint(ctx, pt, hat, col, hair_choices)
    elif hat == "toque":
        _toque(ctx, pt, col, fig.fy(front))
    elif hat in ("cap", "flat_cap", "beanie"):
        shell = sk.shell(t + (0.04 * hh if hat == "beanie" else 0.0))
        if hat == "flat_cap":
            # The crown is flattened (less on a head that wears its band on the crown).
            flat = fig.face.get("hat_flat", 0.1) * hh
            shell = Loft([RingKey(kk.y + flat * max(0.0, 1 - (kk.y - fig.crown) / (0.3 * hh)), kk.rx * 1.05, kk.rzf * 1.18, kk.rzb * 0.98,
                                  kk.cl, kk.cz + 0.05 * hh, kk.sq) for kk in shell.keys])
        from .hairdesign import fitted_cap_crown
        shell = fitted_cap_crown(fig, shell, hair_choices)
        brim_poly = None
        brim_front = True
        if hat in ("cap", "flat_cap"):
            yb = fig.fy(band(0.0))
            ln = (0.3 if hat == "cap" else 0.16) * hh
            pts3 = [shell.point(a, fig.fy(band(a)), 0.0) for a in range(-70, 71, 10)]
            # An alligator wears its peak tipped up, clear of its eyes.
            dip = (0.1 if hat == "cap" else 0.05) * (-0.6 if fig.species == "alligator" else 1.0)
            tip3 = [shell.point(a, yb + dip * hh * math.cos(math.radians(a)), ln * math.cos(math.radians(a)) ** 0.7) for a in range(-60, 61, 10)]
            brim_poly = hull(ctx.p(q) for q in pts3 + tip3)
            brim_front = ctx.view.c > -0.2
        if brim_poly and not brim_front:
            pt.region([brim_poly], shade(col, 0.12), smooth=True)
        shaded_region(ctx, pt, shell, shell.top, fig.fy(0.45), col, under_band, lit=True, shade_cap=0.1 * hh)
        if hat == "beanie":
            pt.region(loft_region(ctx.view, shell.shell(0.2), fig.fy(0.2), fig.fy(0.42),
                                  all_of(lambda a, y: band(a) - (y - fig.crown) / hh, lambda a, y: (y - fig.crown) / hh - (band(a) - 0.08))),
                      shade(col, 0.12), outline=FINE)
        if hat == "cap":
            pt.dot(ctx.p(shell.point(0.0, shell.top + 0.01, 0.0)), 0.5, INK)
        if brim_poly and brim_front:
            pt.region([brim_poly], shade(col, 0.08), smooth=True)
    elif hat in _MILITARY:
        _military_hat(ctx, pt, hat, col, t, band, lift)
    elif hat == "headscarf":
        shell = sk.shell(t + 0.3)
        knots = [(0, 0.22), (40, 0.25), (58, 0.4), (70, 0.95), (180, 1.0)]
        if fig.species == "alligator":
            # Over the back of the head only: its front edge is behind the
            # eye bumps.
            knots = [(0, 0.04), (90, 0.06), (118, 0.9), (180, 1.0)]
        elif fig.species != "human":
            # An animal's eyes are further round the head: the scarf's front
            # edge goes back with them.
            push = 1.3 * max(0.0, fig.face["eye_alpha"] - 23.5)
            knots = [(0, 0.22)] + [(min(175.0, a + push), f) for a, f in knots[1:-1]] + [(180, 1.0)]
        hang = Loft(list(shell.keys) + [RingKey(fig.fy(1.12), shell.section(fig.fy(0.5)).rx * 0.9, 0.15 * hh, 0.4 * hh, 0.0, -0.15 * hh, 2.0)])
        shaded_region(ctx, pt, hang, hang.top, hang.bottom, col, lambda a, y: interp_knots(abs(wrap180(a)), knots) - (y - fig.crown) / hh,
                      lit=True, shade_cap=0.12 * hh)
        if visible(ctx, 180.0, 0.0):
            kn = sk.point(180.0, fig.fy(0.62), t + 0.8)
            pt.region([capsule(ctx.p(kn), ctx.p(add3(kn, (0.0, 0.25 * hh, -0.08 * hh))), 0.08 * hh, 0.05 * hh)], col)
    else:
        yb = fig.fy(band(0.0) + 0.02)
        sec = sk.section(yb)
        rx, rzf, rzb = sec.rx + t + 0.4, sec.rzf + t + 0.4, sec.rzb + t + 0.4
        brim_w = {"brimmed": 0.34, "top_hat": 0.14, "bowler": 0.1, "campaign": 0.4}[hat] * hh
        rim = []
        for i in range(24):
            a = 2 * math.pi * i / 24
            rz = (rzf if math.cos(a) >= 0 else rzb) + brim_w
            rim.append(((rx + brim_w) * math.sin(a), yb, sec.cz + rz * math.cos(a)))
            rim.append(((rx + brim_w) * math.sin(a), yb - 0.35, sec.cz + rz * math.cos(a)))
        brim_poly = hull(ctx.p(q) for q in rim)
        # A head that rises above the crown (a sea lion's crest) raises the crown of the hat.
        height = {"brimmed": 0.36, "top_hat": 0.62, "bowler": 0.36, "campaign": 0.44}[hat] * hh * fig.spec.outfit.hat_crown_scale + max(0.0, fig.crown - sk.top)
        bumps = []
        if hat == "campaign":
            # The crown rises to a peak with four dents (a pinch) round it.
            keys = [RingKey(yb, rx, rzf, rzb, 0.0, sec.cz, 2.0), RingKey(yb - height * 0.55, rx * 0.97, rzf * 0.97, rzb * 0.97, 0.0, sec.cz, 2.0),
                    RingKey(yb - height * 0.88, rx * 0.62, rzf * 0.62, rzb * 0.62, 0.0, sec.cz, 2.0),
                    RingKey(yb - height, 0.0, 0.0, 0.0, 0.0, sec.cz, 2.0)]

            def pinch(a: float, y: float, _y0=yb - 0.35 * height, _y1=yb - 0.9 * height, _d=0.075 * hh) -> float:
                return -_d * smoothstep(_y0, _y1, y) * (0.5 + 0.5 * math.cos(math.radians(4.0 * (a - 45.0)))) ** 2

            bumps.append(pinch)
        elif hat == "top_hat":
            keys = [RingKey(yb, rx, rzf, rzb, 0.0, sec.cz, 2.2), RingKey(yb - height, rx * 1.05, rzf * 1.05, rzb * 1.05, 0.0, sec.cz, 2.2),
                    RingKey(yb - height - 0.01, 0.0, 0.0, 0.0, 0.0, sec.cz, 2.2)]
        else:
            keys = [RingKey(yb, rx, rzf, rzb, 0.0, sec.cz, 2.0), RingKey(yb - height * 0.6, rx * 0.96, rzf * 0.96, rzb * 0.96, 0.0, sec.cz, 2.0),
                    RingKey(yb - height * 0.9, rx * 0.72, rzf * 0.72, rzb * 0.72, 0.0, sec.cz, 2.0), RingKey(yb - height, 0.0, 0.0, 0.0, 0.0, sec.cz, 2.0)]
        crown = Loft(keys, bumps)
        pt.region([brim_poly], col, smooth=True)
        pt.flat([brim_poly], shade(col, 0.08), smooth=True)
        shaded_region(ctx, pt, crown, crown.top, crown.bottom, col, lit=True, shade_cap=0.12 * hh)
        ribbon = fig.spec.outfit.hat_band_color or {"top_hat": shade(col, 0.4), "campaign": shade(col, 0.45)}.get(hat, fig.spec.outfit.accent_color)
        pt.flat(loft_region(ctx.view, crown, yb - 0.11 * hh, yb - 0.01), ribbon)
        if hat == "campaign":
            # The pinch's four dents: a crease down the middle of each.
            for a0 in (45.0, 135.0, -45.0, -135.0):
                for run in surface_line(ctx, crown, [(a0, lerp(yb - 0.5 * height, yb - 0.86 * height, i / 4.0)) for i in range(5)], out=-0.03 * hh,
                                        thresh=0.2):
                    pt.line(run, shade(col, 0.3), FINE)
    return [Part(f"hat_{hat}", "head", 58.0, pt.els, f"Hat - {hat}", feature=feature)] if pt.els else []


def _cover(sk: Loft, y: float, t: float, rx: float, rzf: float, rzb: float, cl: float, cz: float, sq: float) -> RingKey:
    """A ring of a hat at ``y``: the given one, made at least as large as the
    skull there plus ``t`` all round, so the hat never cuts into the head."""
    if y < sk.top:
        return RingKey(y, rx, rzf, rzb, cl, cz, sq)
    sec = sk.section(y)
    return RingKey(y, max(rx, sec.rx + t + abs(cl)), max(rzf, sec.rzf + t + max(0.0, sec.cz - cz)), max(rzb, sec.rzb + t + max(0.0, cz - sec.cz)),
                   cl, cz, sq)


def _military_hat(ctx: Ctx, pt: Paint, hat: str, col: str, t: float, band: Callable[[float], float], lift: float) -> None:
    """A helmet, a beret, a garrison cap or a peaked cap, drawn from the
    skull loft (``t``: the hat's distance from the skull, over the hair). On a
    head that rises above the crown (a sea lion's crest) the top of the hat
    goes up with it."""
    from .spec import UNIFORM

    fig = ctx.fig
    hh = fig.hh
    sk = fig.skull
    rise = max(0.0, fig.crown - sk.top)
    # The widest ring of the skull above the jaw (above a long snout).
    widest = max(sk.keys, key=lambda kk: kk.rx if kk.y < fig.fy(fig.face.get("crown_f", 0.7)) else -1.0)

    def f_of(y: float) -> float:
        return (y - fig.crown) / hh

    if hat == "helmet":
        # A round steel shell: the skull, rounded out to a dome over its
        # top (a crest stays under a dome, not a ridge), and a little lip
        # all round its rim. The rim is low at the sides and back, over the
        # tops of the ears.
        tt = t + 0.075 * hh
        knots = [(0, 0.22 - lift), (50, 0.27 - lift), (95, 0.43 - lift), (140, 0.47 - lift), (180, 0.46 - lift)]
        if fig.species == "alligator":
            # Its eyes look out to the sides: the rim stays up until it is
            # behind them.
            knots = [(0, 0.22 - lift), (110, 0.24 - lift), (140, 0.47 - lift), (180, 0.46 - lift)]

        def rim(a: float) -> float:
            return interp_knots(abs(wrap180(a)), knots)

        y_top = sk.top - tt
        y_mid = widest.y
        keys = [RingKey(y_top, 0.0, 0.0, 0.0, 0.0, widest.cz, 2.0)]
        for i in range(1, 9):
            y = lerp(y_top, y_mid, i / 8.0)
            u = (y_mid - y) / max(1e-6, y_mid - y_top)
            d = math.sqrt(max(0.0, 1.0 - u * u))
            keys.append(_cover(sk, y, tt, (widest.rx + tt) * d, (widest.rzf + tt) * d, (widest.rzb + tt) * d, 0.0, widest.cz, 2.0))
        for f in (0.55, 0.62):
            sec = sk.section(fig.fy(f))
            keys.append(RingKey(fig.fy(f), max(sec.rx, widest.rx) + tt, max(sec.rzf, widest.rzf) + tt, max(sec.rzb, widest.rzb) + tt, 0.0,
                                widest.cz, 2.0))
        shell = Loft(keys)
        cover = lambda a, y: rim(a) - f_of(y)  # noqa: E731
        shaded_region(ctx, pt, shell, shell.top, shell.bottom, col, cover, lit=True, shade_frac=0.26, shade_cap=0.12 * hh)
        lip = shell.shell(0.035 * hh)
        pt.region(loft_region(ctx.view, lip, lip.top, lip.bottom, all_of(cover, lambda a, y: f_of(y) - (rim(a) - 0.045))), shade(col, 0.12),
                  outline=FINE)
        # The chinstrap: from the rim at each side down the cheek and under the chin.
        hd = fig.head
        for sgn in (-1.0, 1.0):
            pts = [(sgn * 84.0, fig.fy(rim(84.0) - 0.01)), (sgn * 74.0, fig.fy(0.62)), (sgn * 58.0, fig.fy(0.82)), (sgn * 36.0, fig.fy(0.95)),
                   (sgn * 12.0, fig.fy(1.0)), (0.0, fig.fy(1.0))]
            if fig.species == "alligator":
                # Down behind the eye bumps and the jaw's hinge, and under the throat.
                pts = [(sgn * 118.0, fig.fy(rim(118.0) - 0.01)), (sgn * 114.0, fig.fy(0.5)), (sgn * 104.0, fig.fy(0.85)), (sgn * 70.0, fig.fy(1.0)),
                       (sgn * 20.0, fig.fy(1.0)), (0.0, fig.fy(1.0))]
            dense = [(lerp(a0, a1, i / 4.0), lerp(y0, y1, i / 4.0)) for (a0, y0), (a1, y1) in zip(pts, pts[1:]) for i in range(4)] + [pts[-1]]
            for run in surface_line(ctx, hd, dense, out=0.25, thresh=0.05):
                pt.line(run, INK, 0.75)
                pt.line(run, "#4a4630", 0.42)
    elif hat == "beret":
        # A soft crown that flares out over a narrow band and is pulled down
        # over the right ear: the right side swells out and hangs lower. The
        # badge sits over the left eye.
        def edge(a: float) -> float:
            return band(a) + 0.09 * max(0.0, -math.sin(math.radians(a))) ** 1.5

        f_band = band(0.0)
        y_puff = fig.fy(f_band - 0.06) - rise * 0.5
        keys = [_cover(sk, fig.fy(0.5), t + 0.25, 0.0, 0.0, 0.0, 0.0, widest.cz, 2.0),
                _cover(sk, fig.fy(f_band + 0.02), t + 0.3, 0.0, 0.0, 0.0, 0.0, widest.cz, 2.0)]
        for y, k in ((y_puff, 1.2), (fig.fy(f_band - 0.13) - rise, 1.1), (fig.fy(f_band - 0.17) - rise, 0.72)):
            keys.append(_cover(sk, y, t + 0.4, widest.rx * k, widest.rzf * k * 0.98, widest.rzb * k * 0.95, 0.0, widest.cz, 2.2))
        y_top = min(keys[-1].y, sk.top - t) - 0.012 * hh
        keys.append(RingKey(y_top, 0.0, 0.0, 0.0, 0.0, widest.cz, 2.2))

        def droop(a: float, y: float, _y0=fig.fy(f_band + 0.12), _y1=y_puff, _hh=hh) -> float:
            return 0.1 * _hh * max(0.0, -math.sin(math.radians(a))) ** 1.5 * smoothstep(_y0, _y1, y)

        body = Loft(keys, [droop])
        cover = lambda a, y: edge(a) - f_of(y)  # noqa: E731
        shaded_region(ctx, pt, body, body.top, body.bottom, col, cover, lit=True, shade_frac=0.3, shade_cap=0.1 * hh)
        # The leather trim of the band.
        pt.flat(loft_region(ctx.view, body.shell(0.05), body.top, body.bottom, all_of(cover, lambda a, y: f_of(y) - (edge(a) - 0.03))),
                shade(col, 0.45))
        c = body.point(30.0, fig.fy(band(30.0) - 0.07), 0.15)
        insignia(ctx, pt, c, (math.sin(math.radians(30.0)), -0.2, math.cos(math.radians(30.0))), 0.075 * hh)
    elif hat == "garrison_cap":
        # A folded side cap: a narrow wedge on top of the head, long from
        # front to back, its two sides meeting in a ridge, worn a little
        # down on the right. The turned-up curtain round its lower part is a
        # darker band under a fold line.
        def edge(a: float) -> float:
            return band(a) + 0.035 * max(0.0, -math.sin(math.radians(a)))

        y0 = fig.fy(max(band(0.0), band(180.0)) + 0.06)
        sec = sk.section(fig.fy(band(0.0)))
        y_top = min(fig.fy(band(0.0) - 0.15), sk.top - 0.04 * hh) - 0.02 * hh
        keys = []
        for i in range(6):
            u = i / 5.0
            y = lerp(y0, y_top, u)
            ring = RingKey(y, (sec.rx + t) * lerp(1.0, 0.14, u ** 1.2), (sec.rzf + t) * lerp(1.0, 1.06, u), (sec.rzb + t) * lerp(1.0, 1.06, u),
                           -0.02 * hh * u, sec.cz, 2.6)
            if rise > 0.0 and y < fig.fy(0.1):
                # Over a crest the cap must still cover it.
                ring = _cover(sk, y, t * 0.5, ring.rx, ring.rzf, ring.rzb, ring.cl, ring.cz, ring.sq)
            keys.append(ring)
        cap = Loft(keys)
        cover = lambda a, y: edge(a) - f_of(y)  # noqa: E731
        shaded_region(ctx, pt, cap, cap.top, cap.bottom, col, cover, lit=True, shade_frac=0.3, shade_cap=0.08 * hh)
        y_fold = lerp(fig.fy(band(0.0)), y_top, 0.45)
        fold = lambda a, y: y - (y_fold + 0.025 * hh * math.sin(math.radians(abs(wrap180(a)))))  # noqa: E731
        pt.flat(loft_region(ctx.view, cap.shell(0.04), cap.top, cap.bottom, all_of(cover, fold)), shade(col, 0.14))
        line = [(a, y_fold + 0.025 * hh * math.sin(math.radians(abs(a)))) for a in range(-180, 181, 10)]
        for run in surface_line(ctx, cap, line, out=0.06, thresh=0.05):
            pt.line(run, shade(col, 0.5), FINE * 1.2)
    else:
        # An officer's service cap: a stiff band, a wide flat crown over it
        # that stands out at the front, a short black visor, a brass chin
        # cord and the badge on the crown's front.
        yb = fig.fy(band(0.0))
        sec = sk.section(yb)
        rx, rzf, rzb = sec.rx + t + 0.3, sec.rzf + t + 0.3, sec.rzb + t + 0.3
        y_bt = yb - 0.13 * hh - rise
        band_loft = Loft([RingKey(yb + 0.04 * hh, rx, rzf, rzb, 0.0, sec.cz, 2.1), RingKey(y_bt, rx * 1.01, rzf * 1.01, rzb * 1.01, 0.0, sec.cz, 2.1)])
        command=hat=="authority_command_cap"
        if command:
            height=.095*hh
            crown = Loft([RingKey(y_bt + 0.01 * hh, rx * 1.01, rzf * 1.01, rzb * 1.01, 0.0, sec.cz, 2.1),
                          RingKey(y_bt - 0.04 * hh - height*.32, rx * 1.24, rzf * 1.37, rzb * 1.10, 0.0, sec.cz + 0.02 * hh, 2.15),
                          RingKey(y_bt - 0.072 * hh - height*.78, rx * 1.26, rzf * 1.34, rzb * 1.08, 0.0, sec.cz + 0.00 * hh, 2.0),
                          RingKey(y_bt - 0.082 * hh - height, rx * .76, rzf * .78, rzb * .68, 0.0, sec.cz + -0.02 * hh, 1.8),
                          RingKey(y_bt - 0.088 * hh - height, 0.0, 0.0, 0.0, 0.0, sec.cz + -0.02 * hh, 1.8)])
        else:
            crown = Loft([RingKey(y_bt + 0.01 * hh, rx * 1.01, rzf * 1.01, rzb * 1.01, 0.0, sec.cz, 2.1),
                          RingKey(y_bt - 0.05 * hh, rx * 1.14, rzf * 1.3, rzb * 1.08, 0.0, sec.cz + 0.04 * hh, 2.3),
                          RingKey(y_bt - 0.085 * hh, rx * 1.1, rzf * 1.26, rzb * 1.05, 0.0, sec.cz + 0.04 * hh, 2.4),
                          RingKey(y_bt - 0.09 * hh, 0.0, 0.0, 0.0, 0.0, sec.cz + 0.04 * hh, 2.4)])
        visor_col = "#2a2622"
        pts3 = [band_loft.point(a, yb + 0.03 * hh, 0.0) for a in range(-75, 76, 10)]
        tip3 = [band_loft.point(a, yb + 0.03 * hh + 0.11 * hh * math.cos(math.radians(a)), 0.2 * hh * math.cos(math.radians(a)) ** 0.8)
                for a in range(-70, 71, 10)]
        visor = hull(ctx.p(q) for q in pts3 + tip3)
        visor_front = ctx.view.c > -0.2
        if not visor_front:
            pt.region([visor], visor_col, smooth=True)
        cover = lambda a, y: band(a) + 0.04 - f_of(y)  # noqa: E731
        shaded_region(ctx, pt, band_loft, band_loft.top, band_loft.bottom, shade(col, 0.3), cover, shade_frac=0.25, shade_cap=0.06 * hh)
        for run in surface_line(ctx, band_loft, [(a, yb - 0.035 * hh) for a in range(-80, 81, 10)], out=0.12, thresh=0.05):
            pt.line(run, INK, 0.7)
            pt.line(run, UNIFORM["brass"], 0.4)
        shaded_region(ctx, pt, crown, crown.top, crown.bottom, col, lit=True, shade_frac=0.22, shade_cap=0.08 * hh)
        if command:
            from .helmetdesign import _surface_disc
            gold='#d6b363'
            for run in surface_line(ctx,crown,[(a,y_bt-.028*hh-height*.30-.014*hh*math.cos(math.radians(a))) for a in range(-180,181,5)],out=.12,thresh=.08):
                pt.line(run,gold,.024*hh,fixed=True)
            cy=(y_bt-.047*hh-height*.46-fig.crown)/hh
            _surface_disc(ctx,pt,crown,0.,cy,13.,.037,gold)
            _surface_disc(ctx,pt,crown,0.,cy,8.5,.022,shade(col,.35))
            if ctx.view.facing(0.)>.16:
                pt.line([ctx.p(crown.point(0.,fig.fy(cy+f),.10)) for f in (-.043,.043)],gold,.020*hh,fixed=True)
            if visor_front:
                run=[ctx.p(crown.point(a, y_bt-.022*hh-height*.18-.012*hh*math.cos(math.radians(a)), .06)) for a in range(-58,59,6)]
                pt.line(run, gold, .013*hh, fixed=True, smooth=True)
        else:
            insignia(ctx, pt, crown.point(0.0, y_bt - 0.035 * hh, 0.1), (0.0, -0.25, 1.0), 0.08 * hh)
        if visor_front:
            pt.region([visor], visor_col, smooth=True)
            pt.flat([hull(ctx.p(q) for q in pts3[3:-3] + tip3[3:-3])], light(visor_col, 0.12), smooth=True)


__all__ = ["coat_colors", "face_parts", "facial_hair_parts", "glasses_parts", "hair_parts", "hair_thickness", "hat_parts", "head_parts"]
