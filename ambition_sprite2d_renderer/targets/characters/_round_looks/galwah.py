"""Round preview recipe for Galwah."""

from __future__ import annotations

import numpy as np

from .. import _person_round as O
from .. import _round_cast as C
from .. import _round_wear as W
from ..galwah import (
    COAT_DARK, COAT_LIGHT, CRAVAT, DISPLAY_NAME, GOLD, HAIR, HAIR_LIGHT, SHIRT, TOP, TROUSER, VEST,
    X, _eyes, _head,
)


# ---- In the round (``_round_cast``) --------------------------------------------
#
# His trunk and head in 3D come from the numbers of his own makers
# (``auto_trunk``, ``auto_head``); what they do not say is here, as data.
# His rows do not use this.


#: A great deal of hair, and none of it lies down (his three-quarter view:
#: a mass wider than his skull, spikes standing out of it all round the
#: crown, a tuft at his nape).
_CROP = ((0.0, -6.0, -1.6), (9.8, 7.8, 9.4))
_MIDDLE = np.array([0.0, -5.0, -1.0])


def _tuft(u: float, rise: float, out: float = 13.2) -> tuple:
    """A spike of his hair at the turn ``u``, ``rise`` degrees above level."""
    a, e = np.radians(u), np.radians(rise)
    way = np.array([np.sin(a) * np.cos(e), -np.sin(e), np.cos(a) * np.cos(e)])
    return (tuple(_MIDDLE + 7.6 * way), tuple(_MIDDLE + out * way), 2.4)


_TUFTS = [_tuft(u, r) for u, r in ((-160.0, 40.0), (-110.0, 55.0), (-60.0, 62.0), (0.0, 68.0), (60.0, 62.0), (110.0, 55.0), (160.0, 40.0),
                                    (20.0, 38.0), (-20.0, 38.0), (90.0, 20.0), (-90.0, 20.0))] + [_tuft(u, -10.0, 11.8) for u in (-150.0, 150.0, 180.0)]

ROUND = C.Round(
    DISPLAY_NAME, C.PersonBody(X, anim="rest"),
    C.Look(
        # Dark hair he has had his hands in, short at the back.
        C.auto_head(X, _head, _eyes,
                    hair=lambda u, v: (v < -6.6 + 2.0 * np.clip(np.abs(u) / 60.0, 0.0, 1.0)) | ((np.abs(u) > 70.0) & (v < 0.0))
                    | ((np.abs(u) > 100.0) & (v < 6.6)),
                    hair_colour=HAIR, hair_shade=HAIR_LIGHT, volumes=[_CROP], tufts=_TUFTS,
                    lines=[O.curve([O.on_ellipsoid(*_CROP, u - 25.0 * t, -10.0 - 2.0 * t, 0.2)[0] for t in (0.0, 0.5, 1.0)], HAIR_LIGHT, 0.6)
                           for u in (-140.0, -70.0, 20.0, 90.0)]),
        # His frock coat shut high: the black cravat and the shirt at his
        # throat, the lapels, two rows of gold buttons, the pale waistcoat
        # where it is cut away at his waist, and below that his trousers.
        C.auto_trunk(X, [W.Strip(0.0, TOP - 1.0, TOP + 7.0, 3.4, CRAVAT), W.Strip(0.0, TOP - 1.0, TOP + 2.4, 2.0, SHIRT),
                         W.Lapels(18.0, TOP, TOP + 12.0, 10.0, COAT_LIGHT), W.Buttons(-14.0, -22.0, -10.0, 3, 0.9, GOLD), W.Buttons(14.0, -22.0, -10.0, 3, 0.9, GOLD),
                         W.Opening(28.0, VEST, top=-6.0, bottom=3.0), W.Opening(30.0, TROUSER, top=3.0),
                         W.Down(28.0, -6.0, 20.0, COAT_DARK), W.Down(-28.0, -6.0, 20.0, COAT_DARK)])),
    # He leans forward, his arms at his sides: he is in a hurry.
    C.Stance(hands={"r": C.Hand(l=-9.0, pole=(-0.4, 0.0, -1.0)), "l": C.Hand(l=9.0, pole=(0.4, 0.0, -1.0))}, stagger=2.6))
