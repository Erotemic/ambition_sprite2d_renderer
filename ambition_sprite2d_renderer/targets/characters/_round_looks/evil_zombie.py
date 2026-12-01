"""Round preview recipe for Evil Zombie."""

from __future__ import annotations

import numpy as np

from .. import _person_round as O
from .. import _round_cast as C
from .. import _round_wear as W
from ..evil_zombie import (
    BELT, BRUISE, COLLAR, DISPLAY_NAME, F, FAR_EYE, GLOW, GRIME, GUM, HELMET, HELMET_DARK,
    HELMET_LIGHT, K, METAL, MOUTH, NEAR_EYE, OUTLINE, R, RUST, SKIN, SKIN_DEEP, SKIN_SHADE, SOCKET,
    STAIN, STRAP, TOOTH, TOP, UNIFORM, UNIFORM_DARK, UNIFORM_LIGHT, WHITE, X, _eyes, _head,
    _helmet, _jaw, _rag, _strap, _upper_mouth, mix,
)


# ---- In the round (``_round_cast``) --------------------------------------------
#
# He stoops at rest (``lean`` 14, his hips down a little), so in the round
# his trunk, neck and head lean forward about his hips as his rows lean
# them (``LeaningBody``). His tunic in 3D is written from the numbers of his
# own ``_torso`` (it keeps none); his head from the side and from the front
# is drawn with his own makers and the cast's, in the numbers of those
# views. His near cheek is gone, so his head is not the same on both sides.
# His rows do not use this.


#: A person who rests leaned forward, as a body in the round
#: (``_round_cast.LeaningBody``; the Failed Prototype uses it too).
LeaningBody = C.LeaningBody


# His head from the side, drawn with his own makers (the jaw, the mouth, the
# strap, the helmet) and the cast's (``make_head``) in the numbers of a
# profile: the sunk socket and its glow, the bruise, and from the right the
# hole in his cheek with his teeth in it.


def _side_face(hole: bool):
    def paint(d) -> None:
        K.oval(d, K.at(0.0, 3.4), 3.0, 2.4, mix(SKIN, BRUISE, 0.55))
        K.line(d, [K.at(6.4, 1.6), K.at(5.2, 5.0), K.at(6.2, 7.4)], SKIN_DEEP, 0.55)
        K.line(d, [K.at(-2.0, 5.0), K.at(0.4, 9.8), K.at(3.8, 11.4)], mix(SKIN, SKIN_DEEP, 0.6), 0.6)
        K.oval(d, K.at(6.6, -1.0), 2.6, 2.7, SOCKET)
        K.line(d, [K.at(4.0, -3.6), K.at(6.6, -4.4), K.at(9.0, -3.2)], SKIN_DEEP, 0.7)
        if hole:
            pts = [K.at(1.0, 4.6), K.at(4.6, 4.0), K.at(6.0, 5.6), K.at(4.8, 8.2), K.at(1.4, 7.6)]
            K.poly(d, pts, MOUTH)
            K.line(d, [K.at(1.2, 5.4), K.at(5.6, 5.0)], GUM, 0.6)
            for x in (2.0, 3.2, 4.4):
                K.rrect(d, K.at(x, 0.0)[0] - 0.45, K.at(0.0, 5.2)[1], K.at(x, 0.0)[0] + 0.45, K.at(0.0, 6.6)[1], 0.2, TOOTH)
            K.line(d, pts + [pts[0]], SKIN_DEEP, 0.45)

    return paint


_SIDE_HEADS = {hole: R.make_head(K, ("zombie_side", hole), SKIN, SKIN_SHADE, SKIN_DEEP, skull=(0.0, -2.6, 8.8, 9.0), jaw=(2.8, 4.8, 6.6, 6.8),
                                 nose=((7.8, -1.6), (10.4, 2.8), (9.6, 4.0), (7.8, 4.4)), ear=(-1.6, 1.4, 2.0, 3.0), over=_side_face(hole), far_shade=False)
               for hole in (True, False)}


def _side_eyes(mode: str):
    """The glow in his one socket seen from the side."""

    def paint(d) -> None:
        if mode in ("closed", "dead"):
            return
        c = K.at(6.8, -0.8)
        K.oval(d, c, 1.6, 1.8, mix(SOCKET, GLOW, 0.4))
        K.oval(d, c, 0.9, 1.0, GLOW)

    return K.piece(("side_eyes", mode), paint)


def _side_layers(hole: bool):
    return lambda pose: [(_strap(3.0), "strap"), (_jaw(str(pose["mouth"]), 1.6), "jaw"), (_SIDE_HEADS[hole](), "head"), (_upper_mouth(1.6), "upper_mouth"),
                         (_side_eyes(str(pose["eyes"])), "eyes"), (_helmet((0.4, -1.8)), "helmet")]


# His left three-quarter view: his head as it is, but the cheek whole (the
# hole is in his right cheek). It is drawn facing right and mirrored.
_WHOLE = R.make_head(K, ("zombie_whole",), SKIN, SKIN_SHADE, SKIN_DEEP, skull=(0.0, -2.6, 7.8, 9.0), jaw=(2.0, 4.8, 6.0, 6.8),
                     nose=((7.0, -1.6), (9.6, 2.8), (8.8, 4.0), (7.0, 4.4)), ear=(-4.8, 1.4, 2.0, 3.0),
                     over=lambda d: (K.oval(d, K.at(-1.6, 3.4), 3.0, 2.4, mix(SKIN, BRUISE, 0.55)),
                                     K.line(d, [K.at(4.8, 1.6), K.at(3.6, 5.0), K.at(4.6, 7.4)], SKIN_DEEP, 0.55),
                                     K.line(d, [K.at(-3.6, 5.0), K.at(-1.2, 9.8), K.at(2.2, 11.4)], mix(SKIN, SKIN_DEEP, 0.6), 0.6),
                                     K.oval(d, K.at(*NEAR_EYE), 3.0, 2.7, SOCKET), K.oval(d, K.at(FAR_EYE[0] + 0.2, FAR_EYE[1]), 2.2, 2.4, SOCKET),
                                     K.line(d, [K.at(-0.2, -3.4), K.at(2.6, -4.2), K.at(5.2, -3.0)], SKIN_DEEP, 0.7)))


def _left_layers(pose):
    return [(_strap(), "strap"), (_jaw(str(pose["mouth"])), "jaw"), (_WHOLE(), "head"), (_upper_mouth(), "upper_mouth"), (_eyes(str(pose["eyes"])), "eyes"),
            (_helmet(), "helmet")]


# His head from the front, drawn with the cast's front makers: the sockets
# and their glow, the jaw hanging open, the hole in his right cheek (on the
# left as we look at him), and his crooked helmet.


def _front_face(d) -> None:
    K.oval(d, K.at(3.6, 3.6), 2.6, 2.0, mix(SKIN, BRUISE, 0.55))
    for sx, r in ((-1.0, 2.8), (1.0, 2.5)):
        K.oval(d, K.at(3.4 * sx, -0.8), r, r * 0.95, SOCKET)
    K.line(d, [K.at(-0.3, 0.6), K.at(-1.2, 3.6), K.at(0.0, 4.4), K.at(1.2, 3.6)], SKIN_DEEP, 0.6)
    # The mouth hangs open; the lower teeth.
    K.poly(d, [K.at(-2.4, 6.2), K.at(2.6, 6.0), K.at(2.2, 9.6), K.at(-2.0, 9.8)], MOUTH)
    for x in (-1.2, 0.0, 1.2):
        K.poly(d, [K.at(x - 0.45, 6.2), K.at(x, 7.4), K.at(x + 0.45, 6.2)], TOOTH)
    # The hole in his right cheek, and his teeth in it.
    hole = [K.at(-6.2, 3.8), K.at(-3.4, 4.2), K.at(-2.6, 6.2), K.at(-3.6, 8.0), K.at(-6.0, 7.0)]
    K.poly(d, hole, MOUTH)
    for x in (-5.2, -4.2):
        K.rrect(d, K.at(x, 0.0)[0] - 0.4, K.at(0.0, 5.0)[1], K.at(x, 0.0)[0] + 0.4, K.at(0.0, 6.4)[1], 0.2, TOOTH)
    K.line(d, hole + [hole[0]], SKIN_DEEP, 0.45)


def _front_helmet():
    """His helmet from the front: the dome back on his head and crooked, the
    skirt out over each ear, the short brim, a dent."""

    def shape(d) -> None:
        K.poly(d, [K.at(-11.6, -1.6), K.at(-10.4, -10.4), K.at(-4.0, -15.6), K.at(4.4, -15.0), K.at(10.4, -9.2), K.at(12.0, -0.6), K.at(9.0, -3.4),
                   K.at(-8.6, -4.6)], WHITE)

    def detail(d) -> None:
        K.line(d, [K.at(-11.4, -1.8), K.at(-8.6, -4.6), K.at(0.0, -4.2), K.at(9.0, -3.4), K.at(11.8, -0.8)], HELMET_DARK, 0.9)
        K.line(d, [K.at(-6.6, -11.6), K.at(-1.6, -14.0), K.at(3.6, -13.6)], HELMET_LIGHT, 0.8)
        K.line(d, [K.at(4.0, -12.0), K.at(6.0, -9.6), K.at(5.8, -7.2)], HELMET_DARK, 0.8)
        K.oval(d, K.at(-7.4, -6.6), 1.4, 1.0, mix(HELMET, RUST, 0.6))

    return K.solid(("helmet_front",), shape, HELMET, detail, outline=1.2, rim=0.3, shade=0.35, shade_colour=HELMET_DARK)


def _front_eyes(mode: str):
    def paint(d) -> None:
        if mode in ("closed", "dead"):
            return
        for sx, r in ((-1.0, 1.0), (1.0, 0.9)):
            c = K.at(3.4 * sx + 0.2, -0.6)
            K.oval(d, c, 1.9 * r, 1.9 * r, mix(SOCKET, GLOW, 0.4))
            K.oval(d, c, 1.15 * r, 1.15 * r, GLOW)

    return K.piece(("front_eyes", mode), paint)


_FRONT_HEAD = R.front_face(R.make_front_head(K, ("zombie",), SKIN, SKIN_DEEP, wide=7.6, jaw=6.0, chin=4.6, ears=SKIN, face=_front_face), _front_eyes,
                           extra=[(_front_helmet, "helmet")])

# Neither his head nor his tunic is the same on both sides (the hole in his
# cheek, the pocket and the rip on his right): his left views are their own.
BODY = LeaningBody(X, heads={"front": _FRONT_HEAD, "left": _left_layers, "side": _side_layers(True), "side_left": _side_layers(False)}, mirror=())

#: His stance in the round: his near arm out in front of him, his far arm
#: hanging, as he rests.
STANCE = C.Stance(hands={"r": C.Hand(l=-5.0, pole=(-0.4, 0.4, -1.0)), "l": C.Hand(l=7.0, pole=(0.4, 0.0, -1.0))}, stagger=2.4)


def _band_at(pose):
    return pose.arms["r"].upper_point(0.36)

#: His tunic, from the numbers of his own ``_torso``: level rings from his
#: neck to his torn hem, leaned as he leans.
TUNIC_3D = W.Trunk(
    rings=BODY.leaned_rings([O.Ring(TOP - 0.5, 0.0, 0.2, 5.0, 4.4), O.Ring(TOP + 4.0, 0.0, 0.0, 10.2, 8.4), O.Ring(-27.0, 0.0, 0.0, 10.6, 8.8),
                             O.Ring(-16.0, 0.0, 0.0, 10.4, 8.6), O.Ring(-4.0, 0.0, 0.0, 10.0, 8.4), O.Ring(12.0, 0.0, 0.0, 10.8, 9.0)]),
    garment=W.Garment(UNIFORM, UNIFORM_DARK, radius=10.0, features=[
        # The placket and its two buttons left, the pocket with its flap
        # hanging, the rip over his ribs, the slack belt and its buckle,
        # stains, the seam down his back.
        W.Down(25.0, TOP + 3.0, 11.0, UNIFORM_DARK, width=0.5), W.Dot(25.0, -26.0, 0.75, METAL, OUTLINE), W.Dot(25.0, -12.0, 0.75, METAL, OUTLINE),
        W.Patch(-12.0, 12.0, -29.0, -21.6, UNIFORM_DARK), W.Across(-12.0, 12.0, -27.0, UNIFORM_LIGHT, width=0.6),
        W.Patch(-40.0, -10.0, -20.0, -13.0, SKIN_SHADE), W.Across(-38.0, -12.0, -17.0, SKIN_DEEP, width=0.3),
        W.Band(-8.4, -3.8, BELT), W.Dot(25.0, -5.6, 1.6, METAL, OUTLINE),
        W.Glow(10.0, -1.2, 2.6, 1.8, STAIN), W.Glow(-30.0, 6.0, 3.6, 2.4, mix(UNIFORM, STAIN, 0.45)), W.Glow(-110.0, -28.0, 2.6, 3.4, mix(UNIFORM, GRIME, 0.6)),
        W.Down(180.0, TOP + 4.0, 10.0, UNIFORM_DARK, width=0.5), W.Shade()]),
    shoulder=(tuple(np.asarray(BODY.tilt((-4.6, -33.4, 0.0), float(X.full(X.rest)["lean"]))) + (0.0, BODY.drop(), 0.0)), (6.0, 6.2, 5.6)),
    collar=(BODY.leaned_rings([O.Ring(TOP - 3.0, 0.0, 0.4, 5.6, 5.0), O.Ring(TOP + 0.6, 0.0, 0.2, 6.6, 6.0)]),
            W.Garment(UNIFORM, UNIFORM_DARK, [W.Patch(-30.0, 30.0, TOP - 4.0, TOP + 2.0, COLLAR), W.Shade()])))

#: His helmet in 3D for the views from behind: the deep dome back on his
#: head, the skirt out over his ears and his neck, the loose strap.
HELMET_3D = W.Hat(
    crown=[O.Ring(-6.4, 0.0, -1.6, 9.6, 9.4), O.Ring(-10.6, 0.0, -1.6, 9.0, 8.8), O.Ring(-13.6, 0.0, -1.6, 6.6, 6.4), O.Ring(-15.0, 0.0, -1.6, 3.0, 3.0),
           O.Ring(-15.4, 0.0, -1.6, 0.0, 0.0)],
    brim=[O.Ring(-6.6, 0.0, -1.6, 9.6, 9.4, v=0.0), O.Ring(-1.4, 0.0, -2.4, 12.0, 11.4, droop=-4.6, v=1.0),
          O.Ring(-0.8, 0.0, -2.4, 12.0, 11.4, droop=-4.6, v=2.0), O.Ring(-6.0, 0.0, -1.6, 9.4, 9.2, v=3.0)],
    garment=W.Garment(HELMET, HELMET_DARK, [W.Glow(-60.0, -10.0, 1.8, 1.2, mix(HELMET, RUST, 0.6)), W.Shade(-0.4)]), under=HELMET_DARK,
    lines=[O.curve([(-9.6, -1.0, 0.0), (-8.6, 4.4, 1.0), (-5.6, 8.6, 2.6)], STRAP, 0.7)])

ROUND = C.Round(
    DISPLAY_NAME, BODY,
    C.Look(
        # His dead head under the helmet: grey skin, a short crop under the
        # helmet's skirt behind.
        C.auto_head(X, _head, None, hair=lambda u, v: (np.abs(u) > 100.0) & (v < 2.0), hair_colour=SKIN_DEEP, hair_shade=SOCKET,
                    eye_white=None, ink=GLOW),
        TUNIC_3D, head_pieces=[HELMET_3D],
        back_pieces=[
            # The regime's band on his near arm and the torn end of its
            # sleeve at the elbow.
            W.Prop("armband", _band_at, lambda pose: pose.arms["r"].joint, lambda n: F.band(K, 9.0), lead=5.0),
            W.Pinned("armband_emblem", _band_at, lambda: F.emblem(K, 2.3), lead=6.0),
            W.Prop("torn_sleeve", lambda pose: pose.arms["r"].joint, lambda pose: pose.hand_goals["r"],
                   lambda n: _rag(), lead=5.0),
        ]),
    STANCE)
