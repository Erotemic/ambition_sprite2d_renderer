"""Things that a character of the game holds: the laser sword of the valley's
knights, and the flashlight of its wizards.

They were painted on their people. As items (``held_item_art.ron``) the hand
that holds one can put it away, hold it low or swing it, and any character can
carry one. The drawings are ``chargen/toon/held.py``. The far end points to
the right, and the hand is at ``GRIP`` of the length.
"""

from __future__ import annotations

from ...authoring.toon_pen import Toon
from ...chargen.toon.held import THINGS
from ...chargen.toon.stage import COOL, INK, WARM
from .art_props import _publisher

#: Pixels for one centimetre.
SCALE = 2.5
#: Target: (the drawing, the label, the kind, the near end and the far end from
#: the fist, half the height), in cm. ``lasersword`` is another family of props.
ITEMS = {
    "valley_laser_sword": ("laser_sword", "Laser Sword", "Weapon", -15.0, 88.0, 10.0),
    "flashlight": ("flashlight", "Flashlight", "Pickup", -15.0, 28.0, 9.0),
    "mayor_top_hat_in_hand": ("top_hat", "The Mayor's Hat", "Pickup", -8.0, 36.0, 27.0),
    "magnifying_glass": ("magnifying_glass", "Magnifying Glass", "Pickup", -13.0, 33.0, 12.0),
    "robot_remote": ("robot_remote", "Robot Remote", "Pickup", -11.0, 59.0, 11.0),
    # The weapons of Roo's rivals.
    "castaway_spoon": ("castaway_spoon", "Spoon, or Spatula", "Weapon", -14.0, 64.0, 11.0),
    "cornet": ("cornet", "Cornet", "Weapon", -20.0, 49.0, 13.0),
    "long_match": ("long_match", "Very Long Match", "Weapon", -26.0, 79.0, 7.0),
    "monkey_fist": ("monkey_fist", "Monkey's Fist", "Weapon", -12.0, 54.0, 12.0),
    "mooring_post": ("mooring_post", "Mooring Post", "Weapon", -20.0, 65.0, 10.0),
    "cursed_cutlass": ("cursed_cutlass", "Cursed Cutlass", "Weapon", -16.0, 65.0, 26.0),
    "ear_trumpet": ("ear_trumpet", "Ear Trumpet", "Pickup", -18.0, 38.0, 17.0),
    "punched_roll": ("punched_roll", "Roll of Punched Paper", "Pickup", -12.0, 25.0, 41.0),
    "mirror_notebook": ("notebook", "Mirror Notebook", "Pickup", -5.0, 32.0, 23.0),
    "cathedral_model": ("cathedral_model", "Model of a Cathedral", "Pickup", -11.0, 33.0, 46.0),
    "toy_satellite": ("toy_satellite", "Model Satellite", "Pickup", -13.0, 40.0, 28.0),
    "shepherds_crook": ("shepherds_crook", "Shepherd's Crook", "Weapon", -89.0, 73.0, 23.0),
    "typed_page": ("typed_page", "The Three Laws, Typed", "Pickup", -6.0, 26.0, 34.0),
    "film_camera": ("film_camera", "Film Camera", "Pickup", -24.0, 41.0, 42.0),
    "gate_analyzer": ("gate_analyzer", "Gate Analyzer", "Pickup", -12.0, 38.0, 32.0),
    "manifest_folio": ("manifest_folio", "The Manifest", "Pickup", -7.0, 34.0, 33.0),
    "clapperboard": ("clapperboard", "Clapperboard", "Pickup", -1.0, 36.0, 52.0),
}
#: The hat on a head (``worn_gear.ron``): (half the width, over the brim, under it).
WORN_HAT = (27.0, 36.0, 8.0)
#: Where the hand holds each thing: a part of its length from the near end.
GRIP = {target: -x0 / (x1 - x0) for target, (*_, x0, x1, _h) in ITEMS.items()}


def _target(name: str) -> dict:
    thing, label, kind, x0, x1, half = ITEMS[name]
    size = round((x1 - x0) * SCALE), round(2 * half * SCALE)

    def draw(*_):
        pen = Toon(INK, COOL, WARM)
        THINGS[thing](pen, lambda s, w: (s, w), 1.0)
        return pen.image(x0, -half, x1 - x0, 2 * half, size)
    return _publisher(name, label, [("idle", 1, 1000)], size, draw, {"grip": (-x0 * SCALE, half * SCALE)}, kind, ["held"])


def _worn_hat() -> dict:
    half, over, under = WORN_HAT
    size = round(2 * half * SCALE), round((over + under) * SCALE)

    def draw(*_):
        pen = Toon(INK, COOL, WARM)
        THINGS["top_hat"](pen, lambda s, w: (w, -s), 1.0)
        return pen.image(-half, -over, 2 * half, over + under, size)
    return _publisher("mayor_top_hat", "The Mayor's Hat", [("idle", 1, 1000)], size, draw, {"brim": (half * SCALE, over * SCALE)}, "Pickup", ["worn"])


TARGETS = {**{name: _target(name) for name in ITEMS}, "mayor_top_hat": _worn_hat()}

__all__ = ["GRIP", "TARGETS"]
