"""The instruments of Quine and of The Twin Primes off their players: what lies
on the stage at QED-TV, and in room 8675309 of Hylbert's Hotel.

Each is the instrument its player's row draws (``targets/characters/_quine_gear.py``,
``_twin_primes_gear.py`` and ``quine_freddy.py``), so a hand that puts it down leaves the same thing on
the floor. The drums are the kit of ``band_drum_kit.py``.
"""

from __future__ import annotations

from ...chargen.drawkit import Ctx
from ...chargen.geometry import VIEW_BY_KEY
from ...chargen.svgout import Canvas, Paint
from ..characters._band_instruments import Strap, draw_bass
from ..characters._quine_gear import BEACON_BASS, draw_fireplace_guitar
from ..characters._twin_primes_gear import draw_twin_bass, draw_twin_guitar
from ..characters.quine_freddy import draw_loose_microphone
from .art_props import _publisher
from .band_drum_kit import BASS_FRAME, GUITAR_FRAME, _paint_to_image

MIC_FRAME = (180, 40)


def _loose(draw, origin, size):
    canvas = Canvas(2, origin)
    ctx = Ctx(fig=None, view=VIEW_BY_KEY["front"], cv=canvas)
    paint = Paint(canvas)
    draw(ctx, paint, Strap((0, 0, 0), (1, 0, 0), (0, 1, 0), (0.55, -0.35, 1)))
    return _paint_to_image(paint, size)


def _guitar():
    return _loose(lambda ctx, paint, strap: draw_fireplace_guitar(ctx, paint, strap, 1.0), (48, 38), GUITAR_FRAME)


def _bass():
    return _loose(lambda ctx, paint, strap: draw_bass(ctx, paint, strap, 1.0, BEACON_BASS), (56, 42), BASS_FRAME)


def _twin_guitar():
    return _loose(lambda ctx, paint, strap: draw_twin_guitar(ctx, paint, strap, 1.0), (48, 38), GUITAR_FRAME)


def _twin_bass():
    return _loose(lambda ctx, paint, strap: draw_twin_bass(ctx, paint, strap, 1.0), (56, 42), BASS_FRAME)


TARGETS = {
    "twin_guitar": _publisher("twin_guitar", "Teal Guitar", [("idle", 1, 1000)], GUITAR_FRAME,
                              lambda *_: _twin_guitar(), {}, "Pickup", ["instrument"]),
    "twin_bass": _publisher("twin_bass", "Coral Bass", [("idle", 1, 1000)], BASS_FRAME,
                            lambda *_: _twin_bass(), {}, "Pickup", ["instrument"]),
    "quine_guitar": _publisher("quine_guitar", "Fireplace Guitar", [("idle", 1, 1000)], GUITAR_FRAME,
                               lambda *_: _guitar(), {}, "Pickup", ["instrument"]),
    "quine_bass": _publisher("quine_bass", "Beacon's Bass", [("idle", 1, 1000)], BASS_FRAME,
                             lambda *_: _bass(), {}, "Pickup", ["instrument"]),
    "quine_microphone": _publisher("quine_microphone", "Half a Microphone Stand", [("idle", 1, 1000)], MIC_FRAME,
                                   lambda *_: draw_loose_microphone(MIC_FRAME), {}, "Pickup", ["instrument"]),
}

__all__ = ["TARGETS"]
