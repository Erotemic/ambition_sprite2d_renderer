"""Round preview recipe for Erdish."""

from __future__ import annotations

import numpy as np

from types import SimpleNamespace

from .. import _person_rig as R
from .. import _person_round as O
from .. import _round_cast as C
from .. import _round_wear as W
from ..erdish import (
    ANKLE_UP, AT_CHIN, BEHIND, CARDIGAN, CARDIGAN_DARK, CHALK, CHALK_BLUE, CX, FAR_HIP,
    FAR_SHOULDER, FORE, FRAME, FRAME_SIZE, GROUND, HAIR, HAIR_LIGHT, HAIR_SHADE, HEAD_UP, HIP_UP,
    INK, K, LENS, List, MOUTH, NEAR_HIP, NEAR_SHOULDER, NECK, Point, ROWS, ROW_POSES, SANDAL,
    SANDAL_DARK, SHIN, SHIRT, SHIRT_DARK, SKIN, SKIN_DEEP, SKIN_SHADE, SOCK, SOCK_DARK, SOCK_FILL,
    THIGH, TROUSER, TROUSER_DARK, TWEED, TWEED_DARK, TWEED_LIGHT, Tuple, U, UPPER, WHITE, _bone,
    _brows, _collar, _eyes, _glasses, _hand, _head, _jacket, _mouth, _neck, _patch, _render_frame,
    _sandal, angle, lerp, math, mix, turned,
)


# ---- In the round (``_person_round``) -----------------------------------------
#
# His pieces placed in 3D, so he can be drawn from the views he has no art
# for. His own pieces draw him: his head, jacket and collar in his
# three-quarter view (and its mirror for the left), his sleeves, hands,
# trousers, socks and sandals in every view. A head and a jacket in 3D draw
# the other views. He has no front view, so how wide he is from the front is
# read from his build, not drawn. His rows do not use this.


#: As he rests (``idle``, its first frame): thinking, his chin on his near
#: hand, his far hand behind his back.
_REST = ROW_POSES["idle"](0, dict((n, k) for n, k, _ in ROWS)["idle"])
_LEAN = float(_REST["lean"])
_TILT = float(_REST["head"][2])
#: Half his width from the front at the shoulders, at the hips, and at the
#: feet (he is thin).
_SW, _HW = 7.8, 4.2
_FOOT = _HW + 2.2 * U


def _seen(p: Point, lean: float = _LEAN) -> Point:
    """A point of his trunk where his three-quarter view draws it (it leans)."""
    return turned(p, lean)


def _lifted(p: Point, l: float, lean: float = _LEAN) -> Tuple[float, float, float]:
    x, y = _seen(p, lean)
    return (l, y, O.lift(x, l))


_NECK3 = _lifted(NECK, 0.0)
_up = turned(HEAD_UP, _LEAN * 0.5 + _TILT * 0.3)
HEAD3 = (0.0, _seen(NECK)[1] + _up[1], O.lift(_seen(NECK)[0] + _up[0] + float(_REST["head"][0]) * U, 0.0))
SHOULDERS3 = {"r": _lifted(NEAR_SHOULDER, -_SW), "l": _lifted(FAR_SHOULDER, _SW)}
HIPS3 = {"r": (-_HW, 0.0, O.lift(NEAR_HIP[0], -_HW)), "l": (_HW, 0.0, O.lift(FAR_HIP[0], _HW))}
ANKLES3 = {"r": (-_FOOT, HIP_UP - ANKLE_UP, O.lift(float(_REST["nf"][0]) * U, -_FOOT)),
           "l": (_FOOT, HIP_UP - ANKLE_UP, O.lift(float(_REST["ff"][0]) * U, _FOOT))}
#: Where his three-quarter view puts his wrists at rest: his chin on his near
#: hand, his far hand behind his back.
_CHIN = (NEAR_SHOULDER[0] + AT_CHIN[0] * U, NEAR_SHOULDER[1] + AT_CHIN[1] * U)
_BACK = (FAR_SHOULDER[0] + BEHIND[0] * U, FAR_SHOULDER[1] + BEHIND[1] * U)
#: As he rests: his chin is in the middle; his far hand behind his back.
STANCE = C.Stance(hands={"r": C.Hand(l=-1.0, pole=(-0.4, 1.0, 0.1)), "l": C.Hand(l=3.0, pole=(1.0, 0.2, -0.4))})

#: His hair: the mass on top of his head, and what goes round behind his ears.
_HAIR_TOP = ((0.0, -8.8, -0.6), (7.8, 4.8, 8.4))
_HAIR_BACK = ((0.0, 1.0, -6.0), (7.0, 5.2, 3.6))


def _strands() -> List[object]:
    """The lines in his hair, as his three-quarter view draws them, all round
    his head: light strands over the top that curl back, dark ones down the
    back and the sides of what is behind his ears."""
    out = []
    for k, u in enumerate(range(-160, 180, 40)):
        u0 = float(u) + (7.0 if k % 2 else -5.0)
        pts = [O.on_ellipsoid(*_HAIR_TOP, u0 + 22.0 * t, -13.2 + 5.0 * t + 0.8 * math.sin(3.0 * t), 0.2)[0] for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        out.append(O.curve(pts, HAIR_LIGHT, 0.6))
    for u in (-150.0, -120.0, -95.0, 95.0, 120.0, 150.0, 180.0):
        pts = [O.on_ellipsoid(*_HAIR_BACK, u + 10.0 * t, -3.4 + 7.0 * t, 0.2)[0] for t in (0.0, 0.5, 1.0)]
        out.append(O.curve(pts, HAIR_SHADE, 0.6))
    for u in (-60.0, 60.0):
        pts = [O.on_ellipsoid(*_HAIR_TOP, u, -6.6 - 2.4 * t, 0.2)[0] for t in (0.0, 0.5, 1.0)]
        out.append(O.curve(pts, HAIR_SHADE, 0.6))
    return out


#: His head in 3D, from his three-quarter view: a long skull, a thin jaw well
#: forward of it, a long nose, large ears, grey hair on top that stands up,
#: high over the forehead and down behind the ears; large square black
#: glasses; no beard.
HEAD_3D = O.Head3D(
    skin=SKIN, shade=SKIN_SHADE, deep=SKIN_DEEP,
    skull=((0.0, -2.4, 0.0), (7.4, 9.0, 8.2)), jaw=((0.0, 4.2, 3.7), (5.0, 7.6, 3.8)), nose=((0.0, 1.4, 8.0), (0.9, 2.6, 1.9)), nose_tip=((0.0, 3.8, 9.4), (1.2, 1.3, 1.3)),
    ear=((-7.6, 1.2, 0.5), (1.8, 3.7, 2.5)), eye=(36.0, -0.1), eye_size=0.95, ink=INK, lid=SKIN_DEEP, brow=(HAIR_SHADE, None, -4.6, 1.1),
    hair=lambda u, v: (v < -8.4 + 2.4 * np.abs(u) / 180.0) | ((np.abs(u) > 80.0) & (v < 5.0)),
    hair_colour=HAIR, hair_shade=HAIR_SHADE,
    volumes=[_HAIR_TOP, _HAIR_BACK,
             ((-3.4, -13.0, 1.0), (2.2, 2.4, 2.2)), ((1.0, -13.8, -1.6), (2.2, 2.6, 2.2)), ((3.6, -12.8, 2.6), (2.0, 2.2, 2.0))],
    glasses=O.Glasses("square", (3.1, 2.9), FRAME, LENS, 0.9, top=0.5),
    lines=[O.curve([(-2.4, 8.0, 6.4), (0.0, 8.4, 7.0), (2.4, 8.0, 6.4)], MOUTH, 0.8),
           O.curve([(-3.4, 4.4, 8.0), (-3.8, 6.6, 7.0), (-3.6, 9.2, 6.0)], SKIN_DEEP, 0.6),
           O.curve([(3.4, 4.4, 8.0), (3.8, 6.6, 7.0), (3.6, 9.2, 6.0)], SKIN_DEEP, 0.6),
           O.curve([(-2.2, -6.6, 7.0), (0.0, -7.0, 7.4), (2.2, -6.6, 7.0)], mix(SKIN, SKIN_DEEP, 0.55), 0.45)] + _strands(),
)


#: His jacket: narrow, its back round (the rings go back at the shoulders),
#: open on his cardigan (four buttons) and his shirt (no tie, the collar open);
#: lapels; a pocket on his right chest with a stick of chalk and two pens in
#: it, a pocket low on each side, a seam down his back.
JACKET_3D = W.Trunk(
    rings=[O.Ring(-38.5, 0.0, 2.6, 4.0, 3.4), O.Ring(-35.0, 0.0, 1.4, 7.8, 6.4), O.Ring(-30.0, 0.0, 0.0, 8.6, 7.8), O.Ring(-24.0, 0.0, 0.0, 8.8, 7.4),
           O.Ring(-14.0, 0.0, 0.4, 8.4, 6.4), O.Ring(-4.0, 0.0, 0.4, 8.4, 6.2), O.Ring(0.0, 0.0, 0.2, 8.8, 6.4), O.Ring(8.0, 0.0, 0.2, 9.6, 7.0)],
    garment=W.Garment(TWEED, TWEED_DARK, radius=8.8, features=[
        W.Opening(30.0, CARDIGAN, top=-34.0), W.Buttons(0.0, -23.0, 2.0, 4, 0.9, CARDIGAN_DARK), W.Neckline(-39.0, -26.5, 24.0, SHIRT),
        W.Neckline(-39.0, -32.6, 12.0, SKIN_SHADE), W.Lapels(30.0, -38.0, -20.0, 12.0, TWEED_LIGHT, line=TWEED_DARK),
        W.Across(-62.0, -28.0, -21.4, TWEED_DARK), W.Patch(-58.0, -50.0, -25.0, -21.6, CHALK), W.Patch(-42.0, -38.0, -24.4, -21.6, CHALK_BLUE),
        W.Patch(-35.0, -31.0, -24.0, -21.4, CARDIGAN), W.Across(50.0, 85.0, -3.0, TWEED_DARK, both=True), W.Down(180.0, -26.0, 20.0, TWEED_DARK),
        W.Shade()]),
    shoulder=((-6.6, -30.4, 0.6), (4.6, 5.4, 4.6)),
    collar=([O.Ring(-40.0, 0.0, 3.0, 2.9, 2.7), O.Ring(-38.4, 0.0, 2.8, 3.6, 3.4), O.Ring(-36.6, 0.0, 3.0, 4.2, 4.0, droop=1.2)],
            W.Garment(SHIRT, SHIRT_DARK, features=[W.Opening(16.0, SKIN_SHADE)])),
)


def _front_sandal():
    """A foot in its sock and its sandal, seen from the toe: two straps over
    the sock."""

    def shape(d) -> None:
        K.oval(d, K.at(0.0, 1.4), 4.2, 3.2, WHITE)
        K.rrect(d, K.home[0] - 4.2, K.home[1] + 0.4, K.home[0] + 4.2, K.home[1] + ANKLE_UP + 0.4, 1.4, WHITE)

    def detail(d) -> None:
        K.rrect(d, K.home[0] - 6.0, K.home[1] + ANKLE_UP - 0.9, K.home[0] + 6.0, K.home[1] + ANKLE_UP + 2.0, 0.0, SANDAL_DARK)
        K.rrect(d, K.home[0] - 4.4, K.home[1] + 0.2, K.home[0] + 4.4, K.home[1] + 1.6, 0.4, SANDAL)

    return K.solid(("front_sandal",), shape, SOCK_FILL, detail, outline=1.2, rim=0.25, shade=0.3, shade_colour=SOCK_DARK)


def _back_sandal():
    """A foot in its sock and its sandal, seen from the heel: the strap round
    the back of the heel."""

    def shape(d) -> None:
        K.oval(d, K.at(0.0, 1.4), 3.8, 3.0, WHITE)
        K.rrect(d, K.home[0] - 3.8, K.home[1] + 0.4, K.home[0] + 3.8, K.home[1] + ANKLE_UP + 0.4, 1.4, WHITE)

    def detail(d) -> None:
        K.rrect(d, K.home[0] - 6.0, K.home[1] + ANKLE_UP - 0.9, K.home[0] + 6.0, K.home[1] + ANKLE_UP + 2.0, 0.0, SANDAL_DARK)
        K.rrect(d, K.home[0] - 3.8, K.home[1] + 0.8, K.home[0] + 3.8, K.home[1] + 2.2, 0.4, SANDAL)

    return K.solid(("back_sandal",), shape, SOCK_FILL, detail, outline=1.2, rim=0.25, shade=0.3, shade_colour=SOCK_DARK)


# His head from the front, drawn as the cast draws a head from the front
# (``_person_rig.make_front_head`` and the rest), in the numbers of his
# three-quarter view: a long thin face with hollow cheeks and deep lines from
# his nose to his mouth, large ears, iron-grey hair standing up on top and
# down in front of his ears, large square black glasses, small eyes, a long
# nose.


def _front_hair_shape(d) -> None:
    K.oval(d, K.at(0.0, -7.6), 8.6, 5.6, WHITE)
    K.poly(d, [K.at(-7.6, -9.0), K.at(-6.0, -13.6), K.at(-3.8, -12.2), K.at(-1.6, -15.0), K.at(0.8, -12.8), K.at(3.2, -15.2), K.at(5.0, -12.4),
               K.at(7.4, -13.4), K.at(7.8, -8.6)], WHITE)
    for sx in (-1.0, 1.0):
        K.poly(d, [K.at(6.4 * sx, -6.0), K.at(8.8 * sx, -4.0), K.at(8.6 * sx, 2.4), K.at(6.6 * sx, 3.0)], WHITE)


def _front_hair(d) -> None:
    K.poly(d, [K.at(-20.0, -26.0), K.at(20.0, -26.0), K.at(20.0, 4.0), K.at(7.0, 4.0), K.at(6.8, -2.4), K.at(6.2, -6.0), K.at(4.0, -8.0), K.at(0.0, -8.6),
               K.at(-4.0, -8.0), K.at(-6.2, -6.0), K.at(-6.8, -2.4), K.at(-7.0, 4.0), K.at(-20.0, 4.0)], HAIR)
    for strand in ([(-5.6, -9.4), (-2.6, -12.0), (0.6, -12.4)], [(0.8, -9.6), (3.6, -12.4), (6.2, -11.6)], [(-3.0, -9.0), (-0.6, -10.8)]):
        K.line(d, [K.at(x, y) for x, y in strand], HAIR_LIGHT, 0.6)
    for sx in (-1.0, 1.0):
        K.line(d, [K.at(7.2 * sx, -4.0), K.at(8.0 * sx, -0.6), K.at(7.6 * sx, 2.0)], HAIR_SHADE, 0.6)


def _front_face(d) -> None:
    for sx in (-1.0, 1.0):
        # His cheek is hollow, and the line from his nose to his mouth deep.
        K.oval(d, K.at(4.4 * sx, 6.0), 1.6, 2.6, mix(SKIN, SKIN_SHADE, 0.55))
        K.line(d, [K.at(2.4 * sx, 4.2), K.at(3.0 * sx, 6.8), K.at(2.8 * sx, 9.0)], SKIN_DEEP, 0.6)
    K.line(d, [K.at(-2.4, -6.6), K.at(0.0, -7.0), K.at(2.4, -6.6)], mix(SKIN, SKIN_DEEP, 0.55), 0.45)
    K.line(d, [K.at(-0.3, -0.4), K.at(-1.0, 3.8), K.at(0.0, 4.8), K.at(1.0, 3.8)], SKIN_DEEP, 0.7)
    for sx in (-1.0, 1.0):
        cx = 3.6 * sx
        K.rrect(d, K.home[0] + cx - 3.2, K.home[1] - 3.3, K.home[0] + cx + 3.2, K.home[1] + 2.5, 0.9, LENS, FRAME, 0.9)
        K.line(d, [K.at(cx - 3.2, -3.0), K.at(cx + 3.2, -3.0)], FRAME, 1.4)
        K.line(d, [K.at(6.8 * sx, -1.6), K.at(7.6 * sx, -1.2)], FRAME, 0.9)
    K.line(d, [K.at(-0.4, -1.8), K.at(0.4, -1.8)], FRAME, 1.0)


_FRONT_HEAD = R.front_face(
    R.make_front_head(K, ("erdish",), SKIN, SKIN_DEEP, wide=7.4, jaw=5.4, chin=4.4, ears=SKIN, shape=_front_hair_shape, hair=_front_hair, face=_front_face),
    R.make_front_eyes(K, ("erdish",), spread=3.6, y=-0.4, ink=INK, white=None, size=0.9),
    R.make_front_brows(K, ("erdish",), HAIR_SHADE, spread=3.6, y=-4.8, width=1.1),
    R.make_front_mouth(K, ("erdish",), y=8.4, colour=MOUTH, wide=0.8))


# His head from the side, drawn as the cast draws a head (``make_head``,
# ``make_eyes``, ``make_brows``, ``make_mouth``) in the numbers of a profile:
# his long nose, his large ear at the middle of his head, his grey hair that
# is not combed standing up over it, his hollow cheek, and one square black
# lens with the arm of his glasses back to his ear.


def _side_hair_shape(d) -> None:
    K.oval(d, K.at(-1.4, -8.4), 9.6, 5.0, WHITE)
    K.poly(d, [K.at(-7.6, -11.0), K.at(-6.6, -15.2), K.at(-4.4, -13.2), K.at(-2.4, -15.8), K.at(-0.2, -13.4), K.at(2.6, -15.4), K.at(4.8, -12.8),
               K.at(8.4, -12.6), K.at(8.6, -8.0), K.at(-7.0, -6.0)], WHITE)
    K.poly(d, [K.at(-8.0, -4.0), K.at(-11.0, -3.4), K.at(-9.0, -0.6), K.at(-10.6, 2.2), K.at(-8.0, 2.6), K.at(-8.4, 5.8), K.at(-5.6, 6.0)], WHITE)


def _side_hair(d) -> None:
    K.poly(d, [K.at(3.6, 4.6), K.at(5.0, 5.0), K.at(4.4, 9.4), K.at(1.6, 8.0)], mix(SKIN, SKIN_SHADE, 0.55))
    K.poly(d, [K.at(20.0, -8.4), K.at(8.8, -8.4), K.at(5.8, -9.2), K.at(2.8, -8.4), K.at(1.4, -6.6), K.at(1.0, -3.0), K.at(1.4, 1.0), K.at(-1.0, 1.4),
               K.at(-3.8, 3.4), K.at(-4.6, 7.4), K.at(-20.0, 7.4), K.at(-20.0, -26.0), K.at(20.0, -26.0)], HAIR)
    for strand in ([(7.4, -9.6), (3.4, -12.6), (0.0, -12.8)], [(3.4, -9.4), (-1.2, -11.6), (-4.8, -11.0)], [(-1.4, -7.6), (-5.2, -8.4), (-7.6, -6.6)],
                   [(-5.0, -13.6), (-4.4, -11.6)], [(1.0, -14.0), (0.4, -12.4)]):
        K.line(d, [K.at(x, y) for x, y in strand], HAIR_LIGHT, 0.6)
    for strand in ([(-5.2, -4.6), (-8.4, -3.4), (-9.6, -1.6)], [(-7.4, 2.4), (-8.4, 4.2)], [(8.2, -9.4), (8.4, -11.6)]):
        K.line(d, [K.at(x, y) for x, y in strand], HAIR_SHADE, 0.6)


def _side_face(d) -> None:
    crease = mix(SKIN, SKIN_DEEP, 0.55)
    K.line(d, [K.at(4.0, -6.6), K.at(6.4, -7.0), K.at(8.4, -6.6)], crease, 0.45)
    K.line(d, [K.at(7.0, 5.0), K.at(4.8, 6.8), K.at(4.4, 9.4)], SKIN_DEEP, 0.6)
    # One square lens seen from the side, the top of its frame heavy, and
    # the arm back to his ear.
    h = K.home
    K.rrect(d, h[0] + 7.2, h[1] - 3.4, h[0] + 9.2, h[1] + 2.4, 0.6, LENS, FRAME, 0.9)
    K.line(d, [K.at(7.2, -3.1), K.at(9.2, -3.1)], FRAME, 1.4)
    K.line(d, [K.at(7.2, -2.0), K.at(0.6, -1.4)], FRAME, 1.0)


_SIDE_HEAD = R.make_head(K, ("erdish_side",), SKIN, SKIN_SHADE, SKIN_DEEP, skull=(0.0, -2.4, 9.0, 9.0), jaw=(3.4, 4.2, 6.0, 7.6),
                         nose=((7.8, -1.0), (11.4, 3.2), (10.8, 4.8), (7.8, 5.4)), ear=(-1.6, 1.2, 2.5, 3.7), shape=_side_hair_shape, under=_side_hair,
                         over=_side_face, far_shade=False)
_SIDE_EYES = R.make_eyes(K, (6.4, -0.2), None, ink=INK, white=None, lid=SKIN_DEEP, size=0.9)
_SIDE_BROWS = R.make_brows(K, [(4.6, -4.4), (6.6, -5.0), (8.8, -4.4)], None, HAIR_SHADE, 1.1)
_SIDE_MOUTH = R.make_mouth(K, (7.8, 8.2), MOUTH, wide=0.5)


def _wrist(near, l):
    x, y = _seen(_CHIN if near else _BACK)
    return (l, y, O.lift(x, l))


def _arm_bones(pts, near):
    colour = TWEED if near else TWEED_DARK
    return [(pts[0], pts[1], lambda edge, n: _bone("upper", n, 7.0, 5.8, colour, TWEED_DARK, edge)),
            (pts[1], pts[2], lambda edge, n: _bone("fore", n, 5.8, 5.0, colour, TWEED_DARK, edge))]


def _leg_bones(pts, near):
    # His trousers stop above his ankle; his sock is under them.
    h, k, a = pts
    c = (lerp(k[0], a[0], 1.0 - SOCK / SHIN), lerp(k[1], a[1], 1.0 - SOCK / SHIN))
    colour = TROUSER if near else TROUSER_DARK
    sock = SOCK_FILL if near else mix(SOCK_FILL, SOCK_DARK, 0.7)
    return [(c, a, lambda edge, n: _bone("sock", n, 4.2, 4.0, sock, SOCK_DARK, edge)),
            (h, k, lambda edge, n: _bone("thigh", n, 7.4, 6.2, colour, TROUSER_DARK, edge)),
            (k, c, lambda edge, n: _bone("shin", n, 6.2, 6.4, colour, TROUSER_DARK, edge))]


def _elbow_patch(side, img, pts, near):
    if side == "r":
        K.place(img, _patch(), pts[1], "elbow_patch", angle(pts[1], pts[2]))


def _own(J):
    """His own head, jacket and collar in his three-quarter view, and his
    head from the front and from the side (``_FRONT_HEAD``, ``_SIDE_HEAD``). His jacket and collar are not
    mirrored: the pocket on his chest is on his right."""
    turn = _LEAN * 0.35 + _TILT
    layers = lambda: O.composed(K, [(_head(), "head"), (_eyes(str(_REST["eyes"])), "eyes"), (_glasses(), "glasses"),  # noqa: E731
                                    (_brows(1 if float(_REST["brows"]) > 0.5 else 0), "brows"), (_mouth(str(_REST["mouth"])), "mouth")], turn)
    front = dict(R.FRONT_REST, eyes=str(_REST["eyes"]), mouth=str(_REST["mouth"]), brows=float(_REST["brows"]))
    side = lambda: O.composed(K, [(_SIDE_HEAD(), "head"), (_SIDE_EYES(str(_REST["eyes"])), "eyes"),  # noqa: E731
                                  (_SIDE_BROWS(R.brow_mood(_REST)), "brows"), (_SIDE_MOUTH(str(_REST["mouth"])), "mouth")], turn)
    return {"trunk": C.own_art("own_jacket", (0.0, 0.0, 0.0), lambda: _jacket(0, 0), degrees=_LEAN, lead=0.4, mirror=False),
            "head": C.own_art("own_head", J.head, layers, lambda: O.composed(K, _FRONT_HEAD(front)), side=side, lead=9.0),
            "collar": C.own_art("own_collar", J.neck, _collar, degrees=_LEAN, lead=9.5, mirror=False)}


#: Erdish as a body (``_round_cast.RigBody``): his joints lifted from his
#: three-quarter view and his build, his own pieces drawn at them.
BODY = C.RigBody(
    K, FRAME_SIZE, CX, GROUND, HIP_UP, UPPER, FORE, THIGH, SHIN,
    rest_joints=SimpleNamespace(shoulders=SHOULDERS3, hips=HIPS3, ankles=ANKLES3, neck=_NECK3, head=HEAD3,
                                throat=tuple(np.asarray(HEAD3) + [0.0, 4.0, -0.6]), rest=_REST, wrist=_wrist),
    hand_modes=(str(_REST["nh"]), str(_REST["fh"])), arm_bones=_arm_bones, leg_bones=_leg_bones, hand=_hand, shoe=_sandal, front_shoe=_front_sandal,
    back_shoe=_back_sandal, own_pieces=_own, frames=lambda: {"front_3q": _render_frame("idle", 0, dict((n, k) for n, k, _ in ROWS)["idle"])},
    neck_piece=_neck, arm_extra=_elbow_patch)
ROUND = C.Round("Erdish", BODY, C.Look(HEAD_3D, JACKET_3D), STANCE)
