"""The parts that characters are assembled from.

A part has a slot (``hat``), a name (``beret``), a drawing and some facts. A
record names its parts; no part knows the character that wears it. A part gets
its size from the body that it is put on (``Stage.at``, ``Head.at``,
``hair.seat``) and its colours from the record. So each part fits each person,
and a new part is one registration::

    @part("hat", "beret", band=(.275, .165))
    def _beret(p, st, h, tone, accent): ...

Two parts that differ in facts share one drawing: a jacket and a field jacket
are ``_coat``. ``tests/test_chargen_toon.py`` puts each part of the library on
each build.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Callable, Dict, Optional, Tuple


@dataclass(frozen=True)
class Piece:
    slot: str
    name: str
    draw: Optional[Callable] = None
    facts: Dict[str, Any] = field(default_factory=dict)

    def __getattr__(self, fact: str):
        # A fact that a part does not state is None.
        if fact.startswith("__"):
            raise AttributeError(fact)
        return self.facts.get(fact)


_PARTS: Dict[str, Dict[str, Piece]] = {}


def add(slot: str, name: str, draw: Optional[Callable] = None, **facts) -> Piece:
    shelf = _PARTS.setdefault(slot, {})
    if name in shelf:
        raise ValueError(f"the toon look has two parts {slot}:{name}")
    shelf[name] = Piece(slot, name, draw, facts)
    return shelf[name]


def part(slot: str, name: str, **facts):
    """Put a drawing function in the library."""
    def keep(draw):
        add(slot, name, draw, **facts)
        return draw
    return keep


def _shelf(slot: str) -> Dict[str, Piece]:
    # The modules that have the parts fill the library when they load.
    from . import figure, hair, kimono, uniform  # noqa: F401

    return _PARTS[slot]


def names(slot: str) -> Tuple[str, ...]:
    return tuple(_shelf(slot))


def get(slot: str, name: str, who: str = "") -> Piece:
    found = _shelf(slot).get(name)
    if found is None:
        raise ValueError(f"{who or 'a character'}: the toon look has no {slot} {name!r}; it has {', '.join(names(slot))}")
    return found


#: The settings of a record that this look reads. A setting that is not here
#: can have the value that the seed gives it. Another value is an author's
#: wish that would be lost, so it is an error.
READS = {
    "body": {"height_cm", "head", "shoulders", "chest", "waist", "hips", "belly", "bust", "legs", "arms", "neck", "limbs", "age", "rest_hand_style",
             "rest_arm_splay", "rest_head_pitch", "hold_trunk", "bust_profile", "bust_height", "bust_width", "bust_lift", "neck_profile", "trapezius"},
    "face": {"eye_size", "eye_shape", "iris_scale", "eye_spacing", "brow", "brow_weight", "brow_height", "nose", "nose_size", "nose_length_scale", "nose_width_scale", "nose_projection_scale",
             "makeup", "cheek_color", "mouth", "mouth_width", "lips", "jaw", "jaw_width", "chin", "ears"},
    "hair": {"style", "facial", "volume", "length", "beard_length", "beard_width", "ornaments", "ornament_color"},
    "head": {"species", "muzzle", "ears", "ear_length", "ear_size", "ear_lop", "marking", "cheek_fluff", "stripes", "face_length", "face_mark", "portrait", "horn_style", "horns",
             "flews", "cere", "sheen", "snout_width", "scute_rows"},
    "palette": {"skin", "hair", "eyes"},
    "outfit": {"top", "sleeves", "sleeve_band_side", "sleeve_band_color", "sleeve_band_mark", "neckline", "top_color", "outer", "outer_length", "outer_color", "outer_open", "bottom", "bottom_color", "shoes", "shoe_color",
               "hat", "hat_color", "accessories", "accent_color", "trim_color", "motif", "geta_height", "obi_color", "obi_knot", "gloves", "glove_color",
               # The cut and the fit of the cloth. This look has one of each, so
               # it takes these and draws its own.
               "tucked", "top_fit", "fit", "shoe_style", "outer_flare", "outer_finish",
               # The work coat of Garrett and the laboratory coat of Tad Small.
               "outer_cut"},
}


def check_settings(spec) -> None:
    """Refuse a record that asks for what this look does not draw."""
    from .beast import BEASTS
    from .portraits import PORTRAITS

    if spec.head.species not in ("human", *BEASTS):
        raise ValueError(f"{spec.name}: the toon look draws no {spec.head.species}")
    if spec.head.portrait and spec.head.portrait not in PORTRAITS:
        raise ValueError(f"{spec.name}: there is no portrait {spec.head.portrait!r}, only {sorted(PORTRAITS)}")
    if spec.outfit.wardrobe:
        raise ValueError(f"{spec.name}: the toon look has no wardrobe alternates")
    seeded = _seeded(spec.base, spec.seed, spec.head.species)
    lost = sorted(f"{section}.{k}" for section, read in READS.items() for k, v in vars(getattr(spec, section)).items()
                  if k not in read and v not in (getattr(getattr(seeded, section), k), getattr(type(getattr(spec, section))(), k)))
    if lost:
        raise ValueError(f"{spec.name}: the toon look does not read {', '.join(lost)}")


@lru_cache(maxsize=64)
def _seeded(base: str, seed: int, species: str = "human"):
    """The character that the seed gives, with nothing from an author."""
    from ..spec import generate

    return generate(base, seed) if species == "human" else generate(base, seed, {"head": {"species": species}})


__all__ = ["Piece", "READS", "add", "check_settings", "get", "names", "part"]
