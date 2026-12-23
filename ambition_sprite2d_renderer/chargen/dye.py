"""Draw a character in neutral cloth and skin, with a colour for each part.

The game multiplies a part by a tint. Two characters can thus draw one grey
tunic in two colours, and the published pages hold it once
(``authoring/part_wardrobe.py``).

:class:`Dyer` draws the figure twice: in its own colours, and with each role
(skin, hair, top, ...) in a near white of its own. A colour of the second
drawing knows its roles (``svgout.Dye``). A part that holds two roles becomes
one layer for each. A part whose colours cannot be a tint keeps its own paint.
"""

from __future__ import annotations

import copy
from dataclasses import replace
from typing import Dict, List, Optional, Sequence, Tuple

from .draw import Part
from .rig import VIEWS, DrawnView, draw_views
from .svgout import Dye, El, luminance

#: The neutral of each role: near white, so that a white cloth stays white.
#: Each is a different value, because the colour helpers can cache by value.
NEUTRAL = {"skin": "#f4f4f4", "hair": "#f4f4f5", "top": "#f4f5f4", "outer": "#f5f4f4",
           "bottom": "#f4f5f5", "shoe": "#f5f4f5", "accent": "#f5f5f4"}
_OUTFIT = {role: f"{role}_color" for role in ("top", "outer", "bottom", "shoe", "accent")}
#: A constant darker than this is ink. It joins the layer below it.
INK_LUMINANCE = 0.2
#: Cloth lighter than this shows no light band, so it has no layer for one.
LIT_LUMINANCE = 0.7
#: Only the large pieces of cloth keep the light band as a layer: each layer
#: is one more draw in every frame.
LIT_BONES = ("torso", "pelvis", "outer_drape_front", "outer_drape_back")
#: More layers than this in one part: the part keeps its own paint.
MAX_LAYERS = 4
WHITE = (1.0, 1.0, 1.0)


def _tint(color: str, neutral: str) -> Tuple[float, float, float]:
    return tuple(round(min(1.0, int(color[i:i + 2], 16) / int(neutral[i:i + 2], 16)), 4) for i in (1, 3, 5))


def _role_of(part: Part) -> str:
    """The role that the layer with the plain name of the part has."""
    for mark, role in (("__outer", "outer"), ("__top", "top"), ("__legwear", "bottom"), ("__footwear", "shoe"), ("__bow_tie", "accent"),
                       ("__scarf", "accent"), ("__belt", "accent")):
        if mark in part.name:
            return role
    return "hair" if part.name.startswith("hair") else "skin"


class Dyer:
    """A drawing function for ``rig.write_character(draw=...)``. After the
    call, ``tints`` has the colour of each part that is not as painted."""

    def __init__(self) -> None:
        self.tints: Dict[str, Tuple[float, float, float]] = {}
        #: Parts that keep their own paint, in every view.
        self.painted: set = set()
        self._layered: set = set()

    def __call__(self, spec, views=VIEWS, *, keep_cells: bool = False):
        figure, real = draw_views(spec, views, keep_cells=keep_cells)
        colors = {"skin": spec.palette.skin, "hair": spec.palette.hair}
        colors |= {role: getattr(spec.outfit, name) for role, name in _OUTFIT.items()}
        neutral = copy.deepcopy(spec)
        for role in ("skin", "hair"):
            setattr(neutral.palette, role, Dye(NEUTRAL[role], (role,)))
        for role, name in _OUTFIT.items():
            setattr(neutral.outfit, name, Dye(NEUTRAL[role], (role,)))
        _figure, plain = draw_views(neutral, views, keep_cells=keep_cells)

        found: List[Dict[str, Optional[list]]] = []
        for own, grey in zip(real, plain, strict=True):
            twins = {part.name: part for part in grey.parts}
            found.append({part.name: self._layers(part, twins.get(part.name), colors) for part in own.parts})
        painted = {name for view in found for name, layers in view.items() if layers is None}
        if late := painted & self._layered:
            raise ValueError(f"{spec.name}: the mirrored figure needs its own paint for {sorted(late)}")
        self.painted |= painted

        drawn = []
        for own, view in zip(real, found):
            parts = []
            for part in own.parts:
                if part.name in self.painted:
                    parts.append(part)
                    continue
                self._layered.add(part.name)
                for index, (name, elements, tint) in enumerate(view[part.name]):
                    if self.tints.setdefault(name, tint) != tint:
                        raise ValueError(f"{spec.name}: `{name}` has two colours")
                    parts.append(replace(part, name=name, els=elements, z=part.z + index * 1e-4))
            drawn.append(DrawnView(own.view, parts, own.joints, own.cell_x))
        return figure, drawn

    @staticmethod
    def _layers(own: Part, grey: Optional[Part], colors: Dict[str, str], light_bands: bool = True) -> Optional[Sequence[tuple]]:
        """``(name, elements, tint)`` for each layer of a part, or None if it
        must keep its own paint. Cloth with many lit folds has its light as
        part of the cloth."""
        # An expression is small, and it has eyes, lips and skin together.
        if grey is None or own.name.startswith("face_"):
            return None
        same = {(el.d, el.fill, el.stroke) for el in own.els if isinstance(el, El)}
        layers: List[tuple] = []  # (role or "", lit, elements)
        for el in grey.els:
            if not isinstance(el, El):
                role, lit = "", False
            else:
                roles = {role for color in (el.fill, el.stroke) for role in getattr(color, "roles", ())}
                if len(roles) > 1:
                    return None
                lit = any(getattr(color, "lit", False) for color in (el.fill, el.stroke))
                role = next(iter(roles), "")
                if not role:
                    if (el.d, el.fill, el.stroke) not in same:
                        return None  # The colour lost its role on the way.
                    shown = [c for c in (el.fill, el.stroke) if c != "none"]
                    if layers and shown and max(map(luminance, shown)) < INK_LUMINANCE:
                        layers[-1][2].append(el)
                        continue
                    if shown and max(map(luminance, shown)) < INK_LUMINANCE:
                        role = None
                if lit and (not light_bands or own.bone not in LIT_BONES or luminance(colors[role]) > LIT_LUMINANCE):
                    lit = False
            if layers and layers[-1][0] is None:
                # The ink below the first cloth is the outline of that cloth.
                layers[-1] = (role, lit, [*layers[-1][2], el])
            elif layers and layers[-1][:2] == (role, lit):
                layers[-1][2].append(el)
            else:
                layers.append((role, lit, [el]))
        if len(layers) > MAX_LAYERS:
            return Dyer._layers(own, grey, colors, False) if light_bands else None
        plain, seen, out = _role_of(own), {}, []
        for role, lit, elements in layers:
            role = plain if role is None else role
            key = (role or "paint") + (".light" if lit else "")
            seen[key] = seen.get(key, 0) + 1
            name = own.name if key == plain and seen[key] == 1 else f"{own.name}.{key}" + (str(seen[key]) if seen[key] > 1 else "")
            tint = WHITE
            if lit:
                fill = next(c for el in elements for c in (el.fill, el.stroke) if getattr(c, "lit", False))
                tint = _tint(fill.relit(colors[role]), fill)
            elif role:
                tint = _tint(colors[role], NEUTRAL[role])
            out.append((name, elements, tint))
        return out


__all__ = ["Dyer", "NEUTRAL"]
