"""Round preview recipe for Davy Hylbert."""

from __future__ import annotations

import numpy as np

from .. import _person_round as O
from .. import _round_cast as C
from .. import _round_wear as W
from ..davy_hylbert import (
    BAND, BEARD, BEARD_DARK, BUILD, CHAIN, CHAIN_DARK, DISPLAY_NAME, FRAME, HAT, HAT_DARK, INK, K,
    LENS, R, SHIRT, SHOE, SHOE_DARK, SKIN, SKIN_DEEP, SKIN_SHADE, SUIT, SUIT_DARK, SUIT_LIGHT, TIE,
    TOP, VEST, WHITE, X, _hat, mix,
)


# ---- In the round (``_round_cast``) --------------------------------------------
#
# Davy Hylbert in the round: his own art where he has it (his head and trunk
# in his three-quarter view, its mirror and his front view; his sleeves,
# hands, neck, trousers and shoes in every view), placed by 3D; and what 3D
# draws for the other views, as data (a head, his suit, his hat). Body space
# is frame pixels from the middle of his hips: ``l`` to his left, ``y`` down,
# ``z`` forward. His rows do not use this.


#: How he stands at rest (``set_rest``): his near (right) thumb in his
#: waistcoat pocket, 5 to his right of the middle; his far (left) hand behind
#: his back; his feet staggered, so a side view shows both.
STANCE = C.Stance(hands={"r": C.Hand(l=-5.0, pole=(-0.6, 0.3, -1.0)), "l": C.Hand(at=(2.0, -4.0, -7.6), pole=(0.5, 0.3, -1.0))}, stagger=3.0)
#: As his front rows stand (``front_arms``, clasped): the two hands meet low
#: in front.
_CLASP = (X.front_span[0] - (X.front_span[0] - 5.0) * X.U, BUILD.far_shoulder[1] + 0.56 * (BUILD.upper + BUILD.fore) * X.U)
FRONT_STANCE = C.Stance(hands={"r": C.Hand(at=(-_CLASP[0], _CLASP[1], 7.4), pole=(-1.0, 0.0, -0.2), mode="flat"),
                               "l": C.Hand(at=(_CLASP[0], _CLASP[1], 7.4), pole=(1.0, 0.0, -0.2), mode="flat")}, stagger=3.0)

#: His head in 3D, for the views he has no head drawn for: from his two views
#: (front: the skull 7.8 and the jaw 6.4 wide, the eyes 3.4 from the middle;
#: three quarters: the jaw 2.6 forward of the skull, the nose out to 10.2),
#: bald on top under the hat, white hair round the back and over the ears,
#: the short white beard to a point, the wide moustache, round glasses.
HEAD_3D = O.Head3D(
    skin=SKIN, shade=SKIN_SHADE, deep=SKIN_DEEP,
    skull=((0.0, -2.0, 0.0), (7.8, 9.2, 7.8)), jaw=((0.0, 3.9, 3.8), (6.2, 7.4, 4.2)), nose=((0.0, 2.0, 10.0), (1.1, 2.4, 3.4)),
    ear=((-8.2, 1.0, -0.6), (1.6, 3.0, 2.0)), eye=(26.0, -0.5), ink=INK, lid=SKIN_DEEP, brow=(BEARD, BEARD_DARK, -4.6, 1.0),
    hair=lambda u, v: ((np.abs(u) > 96.0) & (v > -7.5) & (v < 6.5)) | ((np.abs(u) > 55.0) & (v > -6.5) & (v < 2.5)),
    hair_colour=BEARD, hair_shade=BEARD_DARK, volumes=[((0.0, 1.2, -5.4), (6.8, 6.0, 4.4))],
    beard=[O.Ring(2.4, 0.0, 3.8, 7.2, 4.7), O.Ring(4.6, 0.0, 4.2, 7.0, 4.7), O.Ring(8.0, 0.0, 4.8, 6.4, 4.0), O.Ring(12.0, 0.0, 5.0, 5.0, 3.4),
           O.Ring(14.6, 0.0, 4.8, 3.0, 2.4), O.Ring(16.8, 0.0, 4.5, 0.5, 0.5)],
    moustache=((0.0, 5.9, 8.8), (5.2, 1.5, 2.1)), mouth=(8.8, 9.0, 2.0, (140, 80, 84, 255)),
    glasses=O.Glasses("round", (2.9, 2.9), FRAME, LENS, 0.8),
    lines=[O.curve([(-4.0, 6.6, 9.6), (0.0, 7.0, 10.0), (4.0, 6.6, 9.6)], BEARD_DARK, 0.6),
           O.curve([(-2.0, 9.6, 8.0), (-1.8, 13.0, 6.8)], BEARD_DARK, 0.5), O.curve([(2.0, 9.6, 8.0), (1.8, 13.0, 6.8)], BEARD_DARK, 0.5)],
)


#: His suit: the jacket open on the waistcoat, lapels, the shirt and the tie
#: under the wing collar, three buttons, the watch chain from pocket to
#: pocket, a seam down the back, a pocket each side.
SUIT_3D = W.Trunk(
    rings=[O.Ring(TOP - 0.5, 0.0, 0.3, 4.4, 3.6), O.Ring(-35.0, 0.0, 0.4, 9.0, 6.0), O.Ring(-31.0, 0.0, 0.5, 9.6, 6.6), O.Ring(-24.0, 0.0, 0.6, 9.8, 6.8),
           O.Ring(-14.0, 0.0, 0.5, 9.6, 6.4), O.Ring(-6.0, 0.0, 0.3, 9.6, 6.2), O.Ring(0.0, 0.0, 0.0, 9.8, 6.4), O.Ring(9.5, 0.0, 0.0, 10.3, 6.8)],
    garment=W.Garment(SUIT, SUIT_DARK, radius=9.6, features=[
        W.Opening(34.0, VEST, top=TOP + 1.0), W.Lapels(34.0, TOP, -20.0, 14.0, SUIT_LIGHT, line=SUIT_DARK), W.Neckline(TOP, -27.0, 20.0, SHIRT),
        W.Buttons(0.0, -18.0, -6.0, 3, 0.8, SUIT_DARK), W.Swag(-25.0, 28.0, -7.6, (2.4, 2.0), CHAIN, CHAIN_DARK),
        W.Strip(0.0, TOP, -23.6, 1.0, TIE, flare=0.2), W.Strip(0.0, TOP - 4.0, TOP + 2.2, 1.2, mix(TIE, INK, 0.3)),
        W.Down(180.0, -24.0, 20.0, SUIT_DARK), W.Across(45.0, 75.0, -3.2, SUIT_DARK, both=True), W.Shade()]),
    shoulder=((-7.0, -31.2, 0.4), (4.8, 5.2, 4.8)),
    collar=([O.Ring(TOP - 2.6, 0.0, 0.6, 2.9, 2.7), O.Ring(TOP - 0.2, 0.0, 0.5, 3.4, 3.2), O.Ring(TOP + 1.2, 0.0, 0.8, 3.6, 3.6, droop=0.8)],
            W.Garment(SHIRT, (214, 214, 220, 255), features=[W.Shade(-0.4)])),
)
#: His summer hat: a crown pinched from front to back with a dark band, a
#: brim that comes down a little in front, and the crease along its top.
HAT_3D = W.Hat(
    crown=[O.Ring(-7.0, 0.0, 0.4, 8.2, 8.0), O.Ring(-11.8, 0.0, 0.4, 8.0, 7.8), O.Ring(-15.4, 0.0, 0.3, 7.4, 7.2), O.Ring(-16.4, 0.0, 0.2, 6.6, 6.0, lift=1.2),
           O.Ring(-15.4, 0.0, 0.2, 0.0, 0.0)],
    brim=[O.Ring(-7.4, 0.0, 0.4, 8.0, 7.8, v=0.0), O.Ring(-7.2, 0.0, 0.8, 12.8, 13.0, droop=1.0, v=1.0), O.Ring(-6.4, 0.0, 0.8, 12.8, 13.0, droop=1.0, v=2.0),
          O.Ring(-6.6, 0.0, 0.4, 8.0, 7.8, v=3.0)],
    garment=W.Garment(HAT, HAT_DARK, features=[W.Band(-11.4, -8.6, BAND), W.Shade(-0.4)]), under=HAT_DARK,
    lines=[O.curve([(0.0, -16.3, 5.6), (0.0, -15.6, 2.0), (0.0, -15.6, -1.6), (0.0, -16.3, -5.4)], HAT_DARK, 0.7)],
)



# His head from the side, drawn as the cast draws a head in the numbers of a
# profile: his beard to its point well forward, his moustache, one round
# lens and the arm of his glasses back to his ear, the white hair at the back
# of his head under his hat.


def _side_shape(d) -> None:
    K.poly(d, [K.at(0.4, 5.0), K.at(10.0, 5.6), K.at(9.6, 10.0), K.at(7.0, 14.6), K.at(5.4, 16.6), K.at(3.0, 13.0), K.at(0.6, 9.0)], WHITE)
    K.oval(d, K.at(-6.6, 1.0), 3.8, 5.0, WHITE)


def _side_under(d) -> None:
    K.poly(d, [K.at(0.2, -8.0), K.at(0.0, -1.6), K.at(-2.8, -1.6), K.at(-3.6, 3.6), K.at(-2.0, 4.8), K.at(-1.6, 6.6), K.at(-20.0, 6.6), K.at(-20.0, -8.0)], BEARD)
    K.line(d, [K.at(-6.6, -4.0), K.at(-9.0, 0.0), K.at(-8.6, 4.0)], BEARD_DARK, 0.6)


def _side_over(d) -> None:
    K.oval(d, K.at(6.4, -0.4), 2.6, 2.6, LENS)
    K.poly(d, [K.at(0.2, 4.8), K.at(4.0, 6.6), K.at(10.4, 5.6), K.at(10.0, 10.0), K.at(7.0, 14.6), K.at(5.4, 17.0), K.at(3.0, 13.0), K.at(0.4, 9.0)], BEARD)
    K.poly(d, [K.at(3.6, 5.4), K.at(7.0, 4.4), K.at(10.8, 5.2), K.at(11.4, 7.0), K.at(7.6, 6.6), K.at(3.4, 7.4)], BEARD)
    K.line(d, [K.at(3.6, 7.4), K.at(7.6, 6.8), K.at(11.0, 7.0)], BEARD_DARK, 0.6)
    for x0, y0, x1, y1 in ((3.6, 9.6, 4.6, 14.0), (6.6, 9.6, 6.2, 14.6)):
        K.line(d, [K.at(x0, y0), K.at(x1, y1)], BEARD_DARK, 0.5)
    K.line(d, [K.at(6.6, 8.6), K.at(8.2, 9.2), K.at(9.6, 8.8)], (140, 80, 84, 255), 0.7)


def _side_glasses():
    def paint(d) -> None:
        K.oval(d, K.at(6.4, -0.4), 2.6, 2.6, None, FRAME, 0.6)  # type: ignore[arg-type]
        K.line(d, [K.at(3.8, -0.8), K.at(-0.8, -0.2)], FRAME, 0.6)

    return K.piece(("hylbert_side_glasses",), paint)


_side_head = R.make_head(K, ("hylbert_side",), SKIN, SKIN_SHADE, SKIN_DEEP, skull=(0.0, -2.4, 8.8, 8.8), jaw=(3.4, 4.0, 6.0, 7.2),
                         nose=((8.0, -0.8), (11.0, 3.0), (10.4, 4.6), (8.0, 5.0)), ear=(-1.6, 1.0, 2.0, 3.0), shape=_side_shape, under=_side_under,
                         over=_side_over, far_shade=False)
_side_eyes = R.make_eyes(K, (6.6, -0.2), None, ink=INK, white=None, lid=SKIN_DEEP, size=0.9)
_side_brows = R.make_brows(K, [(4.0, -4.4), (6.2, -5.0), (8.4, -4.4)], None, BEARD, 1.2, under=BEARD_DARK)


def _side_layers(pose):
    return [(_side_head(), "head"), (_side_eyes(str(pose["eyes"])), "eyes"), (_side_glasses(), "glasses"), (_side_brows(R.brow_mood(pose)), "brows")] + (
        [] if float(pose["hat"]) < 0.5 else [(_hat(), "hat")])


ROUND = C.Round(DISPLAY_NAME, C.PersonBody(X, R.make_back_shoe(K, SHOE, SHOE_DARK, BUILD.ankle_up), heads={"side": _side_layers}),
                C.Look(HEAD_3D, SUIT_3D, head_pieces=[HAT_3D]), STANCE)
