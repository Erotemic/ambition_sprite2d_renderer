"""Find the paint of characters that are one body in different colours.

Such characters have pictures of the same shape in other paint. :func:`painted`
compares the finished pictures and replaces them with one NEUTRAL picture (ink,
metal, glass and light, in their own colours) and one MASK. The red, green and
blue of the mask are three paint slots: how much of each paint a pixel has. A
character then keeps only a colour for each slot:

    art = neutral + mask.r * A + mask.g * B + mask.b * C

in premultiplied sRGB values. Nothing here knows how a character was drawn. A
picture that does not come back within the bounds below keeps its own paint.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from typing import Dict, List, Mapping, Tuple

import numpy as np
from PIL import Image

from .part_flipbook import PartFlipbook
from .part_wardrobe import _tracks

SLOTS = 3
#: Two pictures have one shape when their alpha agrees within this.
SAME_ALPHA = 0.02
#: A channel this far from the painted art is visibly another colour, and a
#: picture may have this share of such pixels. A badge that differs between
#: the characters is over it; paint in many shades is under it.
VISIBLE_ERROR = 48 / 255
VISIBLE_SHARE = 0.004
#: The mean error over a patch is what an eye sees as another colour. No patch
#: of this many pixels square can be off by more than this.
PATCH = 12
PATCH_ERROR = 20 / 255
#: Pictures that differ less than this between the characters have no paint.
NO_PAINT = 4 / 255
_SAMPLE = 2500

Paint = Tuple[Tuple[float, float, float], ...]


def _solve(art, colours, rounds):
    """The neutral and the slot amounts of ``art`` (pixel, character, rgb) for
    ``colours`` (character, slot, rgb), each in 0..1."""
    amount = np.zeros((len(art), SLOTS), np.float32)
    neutral = art.min(1)
    for _ in range(rounds):
        for slot in range(SLOTS):
            colour = colours[:, slot]
            rest = art - neutral[:, None] - np.einsum("ps,nsc->pnc", amount, colours) + amount[:, slot, None, None] * colour
            amount[:, slot] = np.clip((rest * colour).sum((1, 2)) / max(float((colour ** 2).sum()), 1e-9), 0, 1)
        neutral = np.clip((art - np.einsum("ps,nsc->pnc", amount, colours)).mean(1), 0, 1)
    return neutral, amount


def _level(colours):
    """Colours with the brightest channel of each slot at 1."""
    return (colours / np.maximum(colours.max((0, 2), keepdims=True), 1e-6)).astype(np.float32)


def _colours(art):
    """The colours of the slots. They start as the pixels that differ most
    between the characters, each the most unlike those before it."""
    pick = np.random.default_rng(0).choice(len(art), min(len(art), _SAMPLE), replace=False)
    art = art[np.sort(pick)]
    rest = (art - art.min(1, keepdims=True)).reshape(len(art), -1)
    chosen = []
    for _ in range(SLOTS):
        at = int((rest ** 2).sum(1).argmax())
        chosen.append(art[at])
        axis = rest[at] / max(float(np.linalg.norm(rest[at])), 1e-6)
        rest = rest - np.outer(rest @ axis, axis)
    colours = _level(np.stack(chosen, 1))
    for _ in range(12):
        neutral, amount = _solve(art, colours, 6)
        weight = amount.T @ amount + 1e-4 * np.eye(SLOTS)
        found = np.linalg.solve(weight, np.einsum("ps,pnc->snc", amount, art - neutral[:, None]).reshape(SLOTS, -1))
        colours = _level(np.clip(found.reshape(SLOTS, len(art[0]), 3).transpose(1, 0, 2), 0, None))
    return colours


def _pixels(image):
    return np.asarray(image.convert("RGBA"), np.float32) / 255


def _picture(values, inside, alpha=None):
    out = np.zeros((*inside.shape, 4), np.uint8)
    out[inside, :3] = np.round(np.clip(values, 0, 1) * 255)
    out[..., 3] = 255 if alpha is None else np.round(alpha * 255)
    return Image.fromarray(out)


def _worst_patch(off):
    """The largest mean of ``off`` (character, y, x, rgb) over one patch."""
    high, wide = (max(side // PATCH, 1) for side in off.shape[1:3])
    tall, broad = (min(side, PATCH) for side in off.shape[1:3])
    patches = off[:, :high * tall, :wide * broad].reshape(len(off), high, tall, wide, broad, 3)
    return float(np.abs(patches.mean((2, 4))).max())


def repainted(neutral: Image.Image, mask: Image.Image, paint: Paint) -> Image.Image:
    """The art, as the game's shader makes it: what a painted part looks like."""
    base, amount = _pixels(neutral), _pixels(mask)[..., :3]
    alpha = base[..., 3:]
    colour = base[..., :3] * alpha + np.einsum("yxs,sc->yxc", amount, np.asarray(paint, np.float32))
    straight = np.divide(colour, alpha, out=np.zeros_like(colour), where=alpha > 0)
    return Image.fromarray(np.round(np.clip(np.concatenate([straight, alpha], -1), 0, 1) * 255).astype(np.uint8))


def painted(tables: Mapping[str, PartFlipbook]) -> Tuple[Dict[str, PartFlipbook], Dict[str, Dict[str, Paint]]]:
    """``(tables, paints)``: the tables with each picture that is one shape in
    several paints made neutral with a mask, and per character the paint of
    each track. The tracks that draw one picture have one paint."""
    names = sorted(tables)
    tracks = {who: _tracks(tables[who], (0.0, 0.0)) for who in names}
    first = tracks[names[0]]
    # The pictures that the characters draw at the same moment of one track.
    twins: Dict[int, Tuple[int, ...]] = {}
    clash, users = set(), defaultdict(set)
    for track, own in first.items():
        others = [tracks[who].get(track) for who in names]
        same = all(other is not None and own is not None and len(other.slots) == len(own.slots) for other in others)
        for at, part in enumerate(own.slots if own is not None else ()):
            users[part].add(track)
            row = tuple(other.slots[at] for other in others) if same else None
            if row is None or twins.setdefault(part, row) != row:
                clash.add(part)

    # A track has one paint, so all pictures of it are fitted together.
    groups: List[Tuple[set, set]] = []
    for part, drawn in users.items():
        joined_tracks, joined_parts = set(drawn), {part}
        apart = []
        for group in groups:
            if group[0] & joined_tracks:
                joined_tracks |= group[0]
                joined_parts |= group[1]
            else:
                apart.append(group)
        groups = [*apart, (joined_tracks, joined_parts)]

    parts = {who: list(tables[who].parts) for who in names}
    paints: Dict[str, Dict[str, Paint]] = {who: {} for who in names}
    for group_tracks, group_parts in groups:
        order, arts = sorted(group_parts), {}
        for part in order:
            if part in clash:
                break
            own = [tables[who].parts[at] for who, at in zip(names, twins[part])]
            if len({(raster.image.size, raster.pivot) for raster in own}) != 1:
                break
            values = np.stack([_pixels(raster.image) for raster in own])
            if np.abs(values[..., 3] - values[0, ..., 3]).max() > SAME_ALPHA:
                break
            inside = values[0, ..., 3] > 0
            arts[part] = inside, values[0, ..., 3], (values[..., :3] * values[..., 3:])[:, inside].transpose(1, 0, 2)
        if len(arts) != len(order):
            continue
        whole = np.concatenate([art for _inside, _alpha, art in arts.values()])
        if not len(whole) or np.abs(whole - whole.mean(1, keepdims=True)).max() <= NO_PAINT:
            continue
        colours = np.round(_colours(whole), 4)
        made = {}
        for part, (inside, alpha, art) in arts.items():
            neutral, amount = _solve(art, colours, 14)
            straight = neutral / alpha[inside][:, None]
            pictures = _picture(straight, inside, alpha), _picture(amount, inside)
            back = np.stack([_pixels(repainted(*pictures, colours[at])) for at in range(len(names))])
            off = np.zeros(back.shape[:3] + (3,), np.float32)
            off[:, inside] = back[:, inside, :3] * back[:, inside, 3:] - art.transpose(1, 0, 2)
            if (np.abs(off[:, inside]).max((0, 2)) > VISIBLE_ERROR).mean() > VISIBLE_SHARE or _worst_patch(off) > PATCH_ERROR:
                break
            made[part] = pictures
        if len(made) != len(order):
            continue
        for part, (neutral, mask) in made.items():
            for who, at in zip(names, twins[part]):
                parts[who][at] = replace(parts[who][at], image=neutral, mask=mask)
        for at, who in enumerate(names):
            for track in group_tracks:
                paints[who][track] = tuple(tuple(float(v) for v in slot) for slot in colours[at])
    return {who: replace(tables[who], parts=parts[who], rects=[], pages=[]) for who in names}, paints


__all__ = ["Paint", "SLOTS", "painted", "repainted"]
