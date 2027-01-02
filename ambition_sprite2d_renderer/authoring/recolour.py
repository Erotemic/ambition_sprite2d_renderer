"""The colours of a drawing that another look can change, kept as masks.

A character of the cast is drawn from named colours. Its looks in other colours
are the same drawing, so they are not drawn. The drawing is made once, with a
MARK in the place of each colour that a look changes (``marked``). Each picture
then has, for each such colour, an 8-bit picture of how much of it a pixel has.
That picture goes through the same steps as the art (``Amounts``).

A look is then only a table (``write``): the masks, and how far each colour is
from the one in the art:

    art' = art + mask.r * (new - old) + mask.g * ... + mask.b * ...

in premultiplied sRGB values. The character itself does not read the masks.
Nothing is searched or fitted here: the drawing says what each colour is.
"""
from __future__ import annotations

import re
from contextvars import ContextVar
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, Mapping, Optional, Sequence, Tuple

from PIL import Image, ImageChops

SCHEMA = 13
#: The colours that one mask holds, and the masks that one part can have.
SLOTS, MASKS = 3, 2
#: The folder beside a sheet with the tables of its looks and their masks.
LOOKS = "looks"
#: The sheet that a look is made from, when one worker publishes both.
sheet_of_the_base: ContextVar[Optional[Path]] = ContextVar("sheet_of_the_base", default=None)

#: How much of each named colour a pixel has, premultiplied. Made when a part
#: is published, and not for each of its draws.
Amounts = Callable[[], Dict[str, Image.Image]]

_MARK = re.compile(r"#01f0([0-9a-f]{2})")
#: A colour, and not the target of a ``url(#...)``.
_COLOUR = re.compile(r"(?<!\()#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_NAMED = re.compile(r'(?:fill|stroke|stop-color)="(?!none|url|#)')


def is_mark(colour: str) -> bool:
    return _MARK.fullmatch(colour) is not None


class Marks:
    """The marks of the colours ``old`` (name -> hex) that one of ``looks`` can change.

    Names that have one colour in the character and in each look are one mark, with the first name."""

    def __init__(self, old: Mapping[str, str], looks: Mapping[str, Mapping[str, str]]) -> None:
        first: Dict[tuple, str] = {}
        same = {name: first.setdefault((old[name], *(look.get(name, old[name]) for look in looks.values())), name) for name in sorted(old)}
        self.names = list(first.values())
        self.old = {name: old[name] for name in self.names}
        if len(self.names) > 256:
            raise ValueError("a character can change 256 colours")
        self.colours = {name: f"#01f0{self.names.index(shown):02x}" for name, shown in same.items()}
        self.real = lru_cache(maxsize=4096)(self._real)
        self.in_art = lru_cache(maxsize=4096)(self._in_art)

    def _real(self, svg: str) -> str:
        """``svg`` in the colours of the character."""
        return _MARK.sub(lambda mark: self.old[self.names[int(mark[1], 16)]], svg)

    def _in_art(self, svg: str) -> Tuple[str, ...]:
        return tuple(sorted({self.names[int(index, 16)] for index in _MARK.findall(svg)}))

    def family(self, svg: str) -> frozenset:
        """What a picture is made of. Only pictures of one family can be one picture."""
        return frozenset(name.removesuffix("_far") for name in self.in_art(svg))

    def amounts(self, svg: str, raster: Callable[..., Image.Image], box: Tuple[int, int, int, int], share: float = 1.0) -> Dict[str, Image.Image]:
        """How much of each marked colour ``raster(svg, box=box)`` has."""
        if _NAMED.search(svg):
            raise ValueError("a recoloured drawing uses a colour by its CSS name")
        out = {}
        names = self.in_art(svg)
        for at in range(0, len(names), SLOTS):
            channel = {self.colours[name]: pure for name, pure in zip(names[at:at + SLOTS], ("#ff0000", "#00ff00", "#0000ff"))}
            bands = raster(_COLOUR.sub(lambda found: channel.get(found[0], "#000000"), svg), box=box).split()
            for name, band in zip(names[at:at + SLOTS], bands):
                amount = ImageChops.multiply(band, bands[3])
                out[name] = amount if share == 1.0 else amount.point(lambda value: round(value * share))
        return out


def reduced(amounts: Amounts, size, offset, small, reduce, trim) -> Amounts:
    """``part_flipbook._reduce_part`` for the amounts of a part."""
    def made():
        out = {}
        for name, amount in amounts().items():
            padded = Image.new("L", size, 0)
            padded.paste(amount, offset)
            opaque = Image.merge("RGBA", (padded, padded, padded, Image.new("L", size, 255)))
            out[name] = reduce(opaque, small).getchannel("R").crop(trim)
        return out
    return made


def stacked(under: Optional[Amounts], over: Optional[Amounts], over_image: Image.Image, size, under_at, over_at) -> Amounts:
    """The amounts of one picture pasted over another."""
    def made():
        cover = Image.new("L", size, 0)
        cover.paste(over_image.getchannel("A"), over_at)
        below, above = under() if under else {}, over() if over else {}
        out = {}
        for name in sorted(below.keys() | above.keys()):
            total = Image.new("L", size, 0)
            if name in below:
                total.paste(below[name], under_at)
                total = ImageChops.multiply(total, ImageChops.invert(cover))
            if name in above:
                added = Image.new("L", size, 0)
                added.paste(above[name], over_at)
                total = ImageChops.add(total, added)
            out[name] = total
        return out
    return made


def resized(amounts: Amounts, size) -> Amounts:
    return lambda: {name: amount.resize(size, Image.Resampling.LANCZOS) for name, amount in amounts().items()}


def cut(amounts: Amounts, whole: Image.Image, part: Image.Image) -> Amounts:
    """The amounts of ``part``, a corner of ``whole`` whose alpha can be lower."""
    def made():
        box = (0, 0, *part.size)
        import numpy as np

        before = np.asarray(whole.getchannel("A").crop(box), np.float32)
        share = np.divide(np.asarray(part.getchannel("A"), np.float32), before, out=np.zeros_like(before), where=before > 0)
        return {name: Image.fromarray(np.round(np.asarray(amount.crop(box), np.float32) * share).astype(np.uint8))
                for name, amount in amounts().items()}
    return made


def _rgb(colour: str):
    return tuple(int(colour[at:at + 2], 16) for at in (1, 3, 5))


def write(book, marks: Marks, looks: Mapping[str, Mapping[str, str]], out_dir: Path) -> Dict[str, Path]:
    """Write the table of each look of ``book`` (look -> its colours), and the
    pages of masks that all of them read."""
    from .packer import FrameInput, pack_frames

    inputs, rows = [], []
    for index, part in enumerate(book.parts):
        if part.paint is None:
            continue
        amounts = {name: amount for name, amount in part.paint().items() if amount.getextrema()[1] > 0}
        names = list(amounts)
        if len(names) > SLOTS * MASKS:
            raise ValueError(f"{book.target}: {part.name} has {len(names)} colours that a look can change; the game paints {SLOTS * MASKS}")
        for at in range(0, len(names), SLOTS):
            held = names[at:at + SLOTS]
            bands = [amounts[name] for name in held]
            if any(band.size != part.image.size for band in bands):
                raise ValueError(f"{book.target}: the mask of {part.name} does not have its size")
            bands += [Image.new("L", part.image.size, 0)] * (SLOTS - len(bands))
            inputs.append(FrameInput(key=len(rows), image=Image.merge("RGBA", (*bands, Image.new("L", part.image.size, 255))),
                                     logical_size=part.image.size))
            rows.append((index, part, held))
    packed = pack_frames(inputs, trim=False)
    stem = f"{book.target}_masks"
    pages = [f"{stem}.png" if at == 0 else f"{stem}_{at}.png" for at in range(len(packed.pages))]
    written = {}
    for page, name in zip(packed.pages, pages):
        page.convert("RGB").save(out_dir / name)
        written[name] = out_dir / name
    # Number 0 is no change, for a slot that has no colour.
    number = {name: at + 1 for at, name in enumerate(marks.names)}
    parts, of = [], []
    for key, (index, part, held) in enumerate(rows):
        place = packed.placements[key]
        parts.append(f'        (name: "{part.name}", page: {place.page}, rect: ({place.x}, {place.y}, {place.w}, {place.h}), pivot: (0.0, 0.0)),')
        slots = [number[name] for name in held] + [0] * (SLOTS - len(held))
        of.append(f"({index}, ({', '.join(map(str, slots))}))")
    scale = book.texel_scale
    for look, colours in looks.items():
        change = ["(0.0, 0.0, 0.0)"]
        for name in marks.names:
            new, old = _rgb(colours.get(name, marks.old[name])), _rgb(marks.old[name])
            change.append("(" + ", ".join(f"{(n - o) / 255:.4f}" for n, o in zip(new, old)) + ")")
        text = "\n".join([
            "(",
            f"    schema_version: {SCHEMA},",
            f'    target: "{look}",',
            "    pages: [" + ", ".join(f'"{name}"' for name in pages) + "],",
            *([f"    texel_scale: {scale:g},"] if scale != 1 else []),
            f"    frame_size: ({int(book.frame_size[0] // scale)}, {int(book.frame_size[1] // scale)}),",
            f"    feet_pixel: ({book.feet[0] / scale:.4f}, {book.feet[1] / scale:.4f}),",
            f"    placement: {book.placement.capitalize()},",
            "    parts: [", *parts, "    ],",
            f'    recolour: (base: "{book.target}", change: [{", ".join(change)}], of: [{", ".join(of)}]),',
            "    clips: {},",
            ")", ""])
        path = out_dir / f"{look}_parts.ron"
        path.write_text(text)
        written[path.name] = path
    return written


def painted(book, table: Mapping, page_path: Callable[[str], Path]):
    """``book``, the table of the character, in the colours of the look ``table``.
    The game does the same on the GPU (``part_paint.wgsl``)."""
    import numpy as np

    pages = []
    for name in table["pages"]:
        with Image.open(page_path(name)) as page:
            pages.append(page.convert("RGB"))
    change = np.array(table["recolour"]["change"], np.float32)
    added: Dict[int, np.ndarray] = {}
    for mask, (index, slots) in zip(table["parts"], table["recolour"]["of"], strict=True):
        x, y, w, h = mask["rect"]
        amounts = np.asarray(pages[mask["page"]].crop((x, y, x + w, y + h)), np.float32) / 255
        added[index] = added.get(index, 0) + amounts @ change[list(slots)]
    parts = list(book.parts)
    for index, paint in added.items():
        art = np.asarray(parts[index].image.convert("RGBA"), np.float32) / 255
        alpha = art[..., 3:]
        shown = art[..., :3] + np.divide(paint, alpha, out=np.zeros_like(paint), where=alpha > 0)
        image = np.concatenate([np.clip(shown, 0, 1), alpha], -1)
        parts[index] = replace(parts[index], image=Image.fromarray(np.round(image * 255).astype(np.uint8)))
    # The pages have the art in the colours of the character.
    return replace(book, target=table["target"], parts=parts, rects=[], pages=[])


def copied_sheet(base: str, look: str, source: Path, out_dir: Path) -> Dict[str, Path]:
    """The files that describe the sheet of ``base``, under the name of ``look``,
    with the table and the masks that ``write`` left beside them."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    name = re.compile(rf"\b{re.escape(base)}(?=\b|_(?:spritesheet|parts|portraits|canonical|actor))")
    for suffix in ("spritesheet.ron", "spritesheet.yaml", "actor.ron"):
        path = out_dir / f"{look}_{suffix}"
        path.write_text(name.sub(look, (source / f"{base}_{suffix}").read_text()))
        written[path.name] = path
    for path in [source / LOOKS / f"{look}_parts.ron", *sorted((source / LOOKS).glob(f"{base}_masks*.png"))]:
        written[path.name] = Path(out_dir / path.name)
        written[path.name].write_bytes(path.read_bytes())
    return written
