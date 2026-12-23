"""Looks that are another character's art in other colours.

A recoloured look (a Smash costume, a variant) is published as art of its own:
the base target's products (its sheet, its part pages, its body rig, its
portraits) rendered once, every image's hue turned and its saturation and
value scaled, and every product renamed to the look. The game then reads the
look like any other character: its match body, its part-drawn or baked
frames and its select-screen portrait are all the recoloured art, on every
renderer and quality tier.

The turn is the engine's (`CharacterColorShift`): HSV in the art's own sRGB
space, so grey stays grey (white highlights, black outlines) and only what
has a hue changes.

A look here is a catalog row of its character (`form_of`, `generation`)
whose `manifest` and `portrait` name the look's own products.
"""
from __future__ import annotations

import re
import shutil
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable, Dict, List

import numpy as np
from PIL import Image

from . import player_robot_v3

#: Each look: (its base target's module, display name, hue turn in degrees,
#: saturation multiplier, value multiplier).
LOOKS = {
    "player_robot_v3_ember": (player_robot_v3, "Scout (Ember)", 120.0, 1.0, 1.0),
    "player_robot_v3_verdant": (player_robot_v3, "Scout (Verdant)", 210.0, 0.9, 1.0),
}

TEXT_SUFFIXES = {".ron", ".yaml", ".yml", ".json", ".txt"}


def shift_colours(image: Image.Image, hue_degrees: float, saturation: float = 1.0, value: float = 1.0) -> Image.Image:
    """`image` with its hue turned and its saturation and value scaled; alpha
    unchanged."""
    rgba = np.asarray(image.convert("RGBA"), dtype=np.float32) / 255.0
    rgb = rgba[..., :3]
    high = rgb.max(axis=-1)
    low = rgb.min(axis=-1)
    delta = high - low
    hue = np.zeros_like(high)
    nonzero = delta > 1e-6
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    red = nonzero & (high == r)
    green = nonzero & (high == g) & ~red
    blue = nonzero & ~red & ~green
    hue[red] = ((g - b)[red] / delta[red]) % 6.0
    hue[green] = (b - r)[green] / delta[green] + 2.0
    hue[blue] = (r - g)[blue] / delta[blue] + 4.0
    sat = np.where(high > 1e-6, delta / np.maximum(high, 1e-6), 0.0)
    hue = (hue + hue_degrees / 60.0) % 6.0
    sat = np.clip(sat * saturation, 0.0, 1.0)
    val = np.clip(high * value, 0.0, 1.0)
    chroma = val * sat
    x = chroma * (1.0 - np.abs(hue % 2.0 - 1.0))
    zero = np.zeros_like(chroma)
    sector = np.floor(hue).astype(np.int32) % 6
    pick = [
        (chroma, x, zero), (x, chroma, zero), (zero, chroma, x),
        (zero, x, chroma), (x, zero, chroma), (chroma, zero, x),
    ]
    out = np.zeros_like(rgb)
    for index, (cr, cg, cb) in enumerate(pick):
        mask = sector == index
        out[..., 0][mask] = cr[mask]
        out[..., 1][mask] = cg[mask]
        out[..., 2][mask] = cb[mask]
    out += (val - chroma)[..., None]
    rgba[..., :3] = np.clip(out, 0.0, 1.0)
    return Image.fromarray((rgba * 255.0 + 0.5).astype(np.uint8), "RGBA")


#: The accepted products of the base target, when the publisher has them.
_ACCEPTED: Dict[str, Path] = {}


def use_accepted(base: str, directory: Path) -> None:
    """Take the products of ``base`` from ``directory``, and do not draw them."""
    _ACCEPTED[base] = directory


#: The base products rendered in this process, by (base target, product kind).
_RENDERED: Dict[tuple, Path] = {}
_KEEP: List[TemporaryDirectory] = []


def _base_products(base, kind: str, opts: dict) -> List[Path]:
    if accepted := _ACCEPTED.get(base.TARGET_NAME):
        portraits = f"{base.TARGET_NAME}_portraits."
        return sorted(path for path in accepted.rglob("*") if path.is_file()
                      and path.name.startswith(portraits) == (kind == "portraits"))
    key = (base.TARGET_NAME, kind)
    if key not in _RENDERED:
        temp = TemporaryDirectory(prefix=f"{base.TARGET_NAME}-{kind}-")
        _KEEP.append(temp)
        render = base.render if kind == "sheet" else base.render_portraits
        render(temp.name, **opts)
        _RENDERED[key] = Path(temp.name)
    return sorted(path for path in _RENDERED[key].rglob("*") if path.is_file())


def renamed(text: str, base: str, look: str) -> str:
    """``text`` (a file name or a product's text) with the base target's name
    replaced by the look's."""
    return re.sub(rf"\b{re.escape(base)}(?=[_.\"'/]|$)", look, text)


def _recolour(base, look: str, kind: str, hue: float, sat: float, val: float, out_dir, opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for path in _base_products(base, kind, opts):
        target = out_dir / renamed(path.name, base.TARGET_NAME, look)
        if path.suffix == ".png":
            shift_colours(Image.open(path), hue, sat, val).save(target)
        elif path.suffix in TEXT_SUFFIXES:
            target.write_text(renamed(path.read_text(), base.TARGET_NAME, look))
        else:
            shutil.copyfile(path, target)
        written.append(target)
    return written


def _entry(look: str, base, display: str, hue: float, sat: float, val: float) -> dict:
    metadata = deepcopy(base.ACTOR_METADATA)
    metadata.setdefault("actor", {})
    metadata["actor"]["character_id"] = look
    metadata["actor"]["display_name"] = display
    metadata["authoring_description"] = (
        f"{display}: {base.TARGET_NAME}'s art with its hue turned {hue:g} degrees "
        f"(saturation x{sat:g}, value x{val:g})."
    )

    def render(out_dir, **opts):
        return _recolour(base, look, "sheet", hue, sat, val, out_dir, opts)

    def render_portraits(out_dir, **opts):
        return _recolour(base, look, "portraits", hue, sat, val, out_dir, opts)

    return {"recolor_of": base.TARGET_NAME, "render": render, "render_portraits": render_portraits, "actor_metadata": metadata}


TARGETS: Dict[str, Dict[str, Callable]] = {
    look: _entry(look, base, display, hue, sat, val) for look, (base, display, hue, sat, val) in LOOKS.items()
}
