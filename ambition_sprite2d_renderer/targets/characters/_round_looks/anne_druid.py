"""Round preview recipe for Anne Druid."""

from __future__ import annotations

import numpy as np

from .. import _person_round as O
from .. import _round_cast as C
from .. import _round_wear as W
from ..anne_druid import (
    ANTLER, ANTLER_DARK, BOOT, BOOT_DARK, BUILD, CLOAK, CLOAK_DARK, COAT, COAT_DARK, COAT_LIGHT,
    DISPLAY_NAME, FRONT_HEM, GOLD, GOLD_DARK, HAIR, HAIR_LIGHT, INK, K, LEAF, LEAF_DARK, R, SCARF,
    SKIN, SKIN_DEEP, SKIN_SHADE, TOP, WHITE, X, _staff, mix,
)


# ---- In the round (``_person_round``, ``_round_wear``) ------------------------
#
# Her pieces placed in 3D. Her own art draws her where she has it: her head
# and robe in her three-quarter view (and its mirror; her hair is parted at
# the side, so the left one shows the part on the other side) and in her front
# view, her cloak, hair and staff in her three-quarter view; her sleeves,
# hands, boots and neck in every view. What 3D draws is data: a head, a robe,
# a cloak, the circlet and the antlers. Her rows do not use this.


#: As she rests: her near hand flat at her belt, her far hand at her side.
STANCE = C.Stance(hands={"r": C.Hand(l=-4.4, pole=(-1.0, 0.3, -0.6)), "l": C.Hand(l=8.6, pole=(1.0, 0.0, -0.2))}, stagger=2.0)

HEAD_3D = O.Head3D(
    skin=SKIN, shade=SKIN_SHADE, deep=SKIN_DEEP,
    skull=((0.0, -2.2, 0.0), (7.8, 8.6, 7.8)), jaw=((0.0, 3.6, 3.1), (6.4, 6.8, 3.6)), nose=((0.0, 2.0, 8.0), (1.0, 2.2, 2.2)), ear=None,
    eye=(24.0, -0.3), eye_size=0.95, ink=INK, lid=INK, brow=(HAIR, None, -4.2, 0.9),
    # Her hair: all of her head but her face, long down her back and to her
    # shoulders each side of her face.
    hair=lambda u, v: (v < -8.2 + 1.4 * (u / 60.0) ** 2) | (np.abs(u) > 56.0),
    hair_colour=HAIR, hair_shade=mix(HAIR, INK, 0.4), volumes=[((0.0, 3.0, -2.6), (9.0, 12.0, 8.4)), ((0.0, -6.4, -0.8), (8.6, 5.6, 8.4))],
    lines=[O.curve([(-2.4, 7.4, 6.0), (0.0, 7.9, 6.3), (2.4, 7.4, 6.0)], (196, 96, 100, 255), 1.2),
           O.curve([(-2.4, 7.4, 6.1), (0.0, 7.7, 6.4), (2.4, 7.4, 6.1)], (128, 54, 62, 255), 0.6),
           O.curve([(0.0, -12.6, 2.4), (0.0, -9.0, 5.4)], (30, 26, 34, 255), 0.5)]
    # Her gold earrings, at her jaw each side, in front of her hair.
    + [O.circle((6.4 * sx, 5.6, 4.6), (sx, 0.0, 0.5), 0.9, None, fill=GOLD, slack=1.2) for sx in (-1.0, 1.0)]
    + [O.curve([O.on_ellipsoid((0.0, 3.0, -2.6), (9.0, 12.0, 8.4), u + 6.0 * t, -2.0 + 12.0 * t, 0.2)[0] for t in (0.0, 0.5, 1.0)], HAIR_LIGHT, 0.7)
       for u in (-150.0, -110.0, -80.0, 80.0, 110.0, 150.0)],
)

#: Her robe: to her ankles, open at the neck, light on her bust and in shade
#: under it, belted with the record for its buckle, folds down the skirt, and
#: its hem cut like leaves.
ROBE = W.Trunk(
    rings=[O.Ring(TOP, 0.0, 0.6, 3.6, 3.2), O.Ring(-33.4, 0.0, 0.6, 7.6, 6.1), O.Ring(-24.5, 0.0, 1.4, 9.0, 8.0), O.Ring(-13.0, 0.0, 0.2, 6.4, 6.0),
           O.Ring(0.0, 0.0, 0.0, 8.6, 7.6), O.Ring(20.0, 0.0, 0.0, 10.4, 9.0), O.Ring(FRONT_HEM, 0.0, 0.0, 12.4, 10.3)],
    garment=W.Garment(COAT, COAT_DARK, radius=8.6, features=[
        W.Neckline(TOP - 1.0, TOP + 7.0, 24.0, SKIN_SHADE),
        W.Glow(28.0, TOP + 12.7, 2.6, 2.0, mix(COAT, COAT_LIGHT, 0.45), both=True),
        W.Across(-70.0, 70.0, TOP + 18.2, COAT_DARK, width=1.2),
        W.Band(-14.4, -11.2, SCARF), W.Dot(0.0, -12.8, 2.6, GOLD, ring=GOLD_DARK), W.Strip(0.0, -10.4, 2.0, 1.0, SCARF),
        W.Down(20.0, -9.0, FRONT_HEM - 7.0, COAT_DARK, spread=8.0), W.Down(-20.0, -9.0, FRONT_HEM - 7.0, COAT_DARK, spread=8.0),
        W.Down(55.0, -9.0, FRONT_HEM - 7.0, COAT_DARK, spread=10.0), W.Down(-55.0, -9.0, FRONT_HEM - 7.0, COAT_DARK, spread=10.0),
        W.PointedHem(FRONT_HEM - 7.0, FRONT_HEM - 0.6, 3.4, COAT_LIGHT, under=COAT_DARK), W.Shade()]),
    shoulder=((-6.0, -30.2, 0.4), (3.8, 4.2, 3.8)),
)
#: Her cloak, from her shoulders to her calves, round her back only, its hem
#: cut like leaves.
CLOAK_3D = W.Cloak(
    rings=[O.Ring(-36.0, 0.0, -0.6, 6.8, 5.8), O.Ring(-31.0, 0.0, -1.0, 10.4, 8.4), O.Ring(-12.0, 0.0, -1.4, 10.8, 8.6), O.Ring(10.0, 0.0, -1.8, 11.6, 9.4),
           O.Ring(30.0, 0.0, -2.2, 12.6, 10.2)],
    garment=W.Garment(CLOAK, CLOAK_DARK, radius=10.0, features=[W.PointedHem(24.0, 30.0, 4.0, CLOAK_DARK), W.Down(160.0, -28.0, 24.0, CLOAK_DARK)]),
    turns=(115.0, 245.0),
)
#: The circlet of leaves round her head, a gold leaf in front; her antlers.
CIRCLET = W.Hat(crown=[O.Ring(-8.6, 0.0, 0.0, 8.5, 8.5), O.Ring(-6.2, 0.0, 0.0, 8.7, 8.7)], brim=None, under=LEAF_DARK,
                garment=W.Garment(LEAF_DARK, LEAF_DARK, radius=8.6, features=[W.Glow(float(u), -7.4, 1.9, 1.3, LEAF) for u in range(-165, 180, 30)]
                                  + [W.Dot(0.0, -7.3, 1.1, GOLD)]))
#: Each antler is her front view's (across and up); its beam sweeps back and
#: its tines go forward, so it branches from the side as well.
ANTLERS = [[(s * 3.4, -8.0, 2.0), (s * 4.6, -13.6, 0.8), (s * 7.0, -18.0, -1.6)] for s in (-1.0, 1.0)] + \
          [[(s * 4.6, -13.6, 0.8), (s * 1.6, -16.6, 3.6)] for s in (-1.0, 1.0)] + [[(s * 5.8, -15.8, -0.2), (s * 9.4, -15.4, 1.6)] for s in (-1.0, 1.0)]
#: Her hair down her back, from the back of her head: a lock from the side,
#: broad from behind.
MANE = W.Mane([(0.0, -1.0, -7.4), (0.0, 5.0, -9.2), (0.0, 11.0, -10.2), (0.0, 17.0, -10.8), (0.0, 23.0, -11.2), (0.0, 28.0, -11.4)], 5.4, HAIR, HAIR_LIGHT,
              back_width=12.0)
#: Her staff across her back, from behind her right hip to over her left
#: shoulder, out past her cloak.
STAFF = W.Prop("staff", (-7.4, 14.0, -12.0), (11.0, -44.0, -10.0), _staff)


# Her head from the side, drawn as the cast draws a head in the numbers of a
# profile: her hair parted and down past her jaw, its silver, her gold
# earring under it, the band of leaves round her head and her near antler.


def _side_hair_shape(d) -> None:
    K.oval(d, K.at(-1.6, -4.4), 10.0, 8.8, WHITE)
    K.poly(d, [K.at(-10.0, -4.0), K.at(-11.2, 4.0), K.at(-9.4, 10.4), K.at(-3.0, 10.4), K.at(-0.6, 1.0)], WHITE)


def _side_hair(d) -> None:
    K.poly(d, [K.at(20.0, -8.6), K.at(9.4, -8.6), K.at(6.6, -7.4), K.at(3.6, -5.6), K.at(1.6, -3.6), K.at(0.8, 0.6), K.at(0.4, 5.0), K.at(0.0, 10.4),
               K.at(-20.0, 10.4), K.at(-20.0, -26.0), K.at(20.0, -26.0)], HAIR)
    for strand in ([(6.4, -9.6), (1.4, -8.0), (-1.8, -3.0), (-3.0, 4.0)], [(2.0, -11.0), (-4.4, -8.0), (-8.4, -1.0), (-8.8, 6.0)]):
        K.line(d, [K.at(x, y) for x, y in strand], HAIR_LIGHT, 0.8)


def _side_face(d) -> None:
    K.line(d, [K.at(5.6, 4.4), K.at(4.2, 6.0)], mix(SKIN, SKIN_DEEP, 0.4), 0.45)
    K.oval(d, K.at(1.4, 5.8), 0.9, 1.1, GOLD)


def _side_circlet():
    def shape(d) -> None:
        K.poly(d, [K.at(-10.0, -7.6), K.at(9.6, -8.8), K.at(9.6, -6.2), K.at(-10.0, -5.0)], WHITE)
        # The near antler hides the far one.
        K.stroke(d, [K.at(0.6, -7.6), K.at(-0.2, -12.8), K.at(-2.4, -17.6)], WHITE, 1.9)
        K.stroke(d, [K.at(-0.2, -12.8), K.at(3.4, -16.0)], WHITE, 1.6)
        K.stroke(d, [K.at(-1.2, -15.0), K.at(-5.4, -15.0)], WHITE, 1.5)
        for x in (-7.4, -0.4, 6.6):
            K.oval(d, K.at(x, -7.0 - 0.1 * x), 2.6, 1.6, WHITE)

    def detail(d) -> None:
        K.poly(d, [K.at(-20.0, -7.0), K.at(20.0, -12.6), K.at(20.0, 0.0), K.at(-20.0, 0.0)], LEAF_DARK)
        for x in (-7.4, -0.4, 6.6):
            K.oval(d, K.at(x, -7.0 - 0.1 * x), 2.6, 1.6, LEAF)
        K.oval(d, K.at(7.8, -7.6), 1.2, 1.2, GOLD)

    return K.solid(("circlet_side",), shape, ANTLER, detail, outline=1.1, rim=0.3, shade=0.35, shade_colour=ANTLER_DARK)


_side_head = R.make_head(K, ("anne_side",), SKIN, SKIN_SHADE, SKIN_DEEP, skull=(0.0, -2.2, 8.8, 8.6), jaw=(3.0, 3.6, 6.2, 6.8),
                         nose=((8.0, 0.6), (9.8, 3.0), (9.4, 4.0), (8.0, 4.2)), ear=None, shape=_side_hair_shape, under=_side_hair, over=_side_face,
                         far_shade=False)
_side_eyes = R.make_eyes(K, (6.4, -0.2), None, ink=INK, white=None, lid=INK, size=0.95)
_side_brows = R.make_brows(K, [(4.0, -3.8), (6.2, -4.6), (8.4, -4.2)], None, HAIR, 0.9)
_side_mouth = R.make_mouth(K, (7.8, 7.0), (128, 54, 62, 255), wide=0.6, lips=(196, 96, 100, 255))


def _side_layers(pose):
    return [(_side_head(), "head"), (_side_eyes(str(pose["eyes"])), "eyes"), (_side_brows(R.brow_mood(pose)), "brows"),
            (_side_mouth(str(pose["mouth"])), "mouth"), (_side_circlet(), "circlet")]


ROUND = C.Round(DISPLAY_NAME, C.PersonBody(X, R.make_back_shoe(K, BOOT, BOOT_DARK, BUILD.ankle_up, wide=0.9), back_layers=("back",),
                                           heads={"side": _side_layers}),
                C.Look(HEAD_3D, ROBE, head_pieces=[CIRCLET, W.Antlers(ANTLERS, 1.8, ANTLER, ANTLER_DARK)], back_pieces=[CLOAK_3D, MANE, STAFF]), STANCE)
