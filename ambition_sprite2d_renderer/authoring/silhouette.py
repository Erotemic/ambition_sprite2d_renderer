"""A dark line round the whole figure, and only round it.

The drawing inside stays as it is. Each part of the body gets a larger copy of
its shape in ink. All the copies of a frame are behind all the parts of the
body, so the line shows round the figure and not where two parts overlap.

``build_sheet(silhouette=Silhouette(...))`` adds it after the frames are
recorded and measured. The body boxes and named points do not include it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from fnmatch import fnmatchcase
from typing import Dict, List, Tuple

from PIL import Image, ImageChops

INK = (24, 24, 28, 255)
#: The alpha at which art counts as solid. A glow or a smear has no edge.
SOLID = 128
#: An edge raster of a continuous flipbook has 1/COARSE of the samples on each
#: side: it is one flat colour, and only its outline shows.
COARSE = 2


@dataclass(frozen=True)
class Silhouette:
    #: How far the ink goes past the art, in world units. The line that the art
    #: already has is not included. The cast has a total line of about 1.25.
    units: float
    #: Tracks (``fnmatch`` patterns) that are not body: effects, dust, stars.
    bare: Tuple[str, ...] = ()
    ink: Tuple[int, int, int, int] = INK

    def edges(self, track: str | None) -> bool:
        return not any(fnmatchcase(track or "", pattern) for pattern in self.bare)


def grown(alpha: Image.Image, width: float) -> Tuple[Image.Image, int]:
    """``alpha`` larger by ``width`` pixels all round, and the padding added on
    each side. A disk makes a line of one width on every slope."""
    pad = int(math.ceil(width)) + 1
    wide = Image.new("L", (alpha.width + 2 * pad, alpha.height + 2 * pad), 0)
    wide.paste(alpha, (pad, pad))
    out = wide
    # The rim of the disk is enough: the art covers what is inside the line.
    # The copies move by parts of a pixel, so that a slope has no steps.
    steps = max(12, int(math.ceil(2 * math.pi * width)))
    for step in range(steps):
        turn = 2 * math.pi * step / steps
        out = ImageChops.lighter(out, wide.transform(
            wide.size, Image.Transform.AFFINE,
            (1, 0, -width * math.cos(turn), 0, 1, -width * math.sin(turn)), Image.Resampling.BILINEAR))
    return out, pad


def ink_copy(image: Image.Image, width: float, ink=INK) -> Tuple[Image.Image, int]:
    """The ink shape behind ``image``, and its padding."""
    solid = image.getchannel("A").point(lambda a: 0 if a <= SOLID else round((a - SOLID) * 255 / (255 - SOLID)))
    alpha, pad = grown(solid, width)
    out = Image.new("RGBA", alpha.size, ink[:3] + (0,))
    out.putalpha(alpha if ink[3] == 255 else alpha.point(lambda a: a * ink[3] // 255))
    return out, pad


def add(book, style: Silhouette, texels_per_unit: float) -> None:
    """Add the line to each frame of ``book``, which is not packed yet."""
    from .part_flipbook import PLACEMENT_SNAPPED, PartRaster

    if book.pages:
        raise ValueError(f"{book.target}: add the silhouette before the parts are packed")
    width = style.units * texels_per_unit
    if _baked_in(book, style, width):
        return
    coarse = 1 if book.placement == PLACEMENT_SNAPPED else COARSE
    made: Dict[Tuple[int, float], int | None] = {}

    def raster(draw) -> int | None:
        size = max(abs(draw.scale[0]), abs(draw.scale[1]))
        key = (draw.part, round(size, 2))
        if key not in made:
            part = book.parts[draw.part]
            sides = tuple(math.ceil(side / coarse) * coarse for side in part.image.size)
            image = Image.new("RGBA", sides, (0, 0, 0, 0))
            image.paste(part.image, (0, 0))
            if coarse > 1:
                image = image.reduce(coarse)
            if image.getchannel("A").getextrema()[1] <= SOLID:
                made[key] = None
            else:
                ink, pad = ink_copy(image, width / size / coarse, style.ink)
                pivot = tuple(p / coarse + pad for p in part.pivot)
                made[key] = len(book.parts)
                book.parts.append(PartRaster(f"{part.name}_edge{len(book.parts)}", ink, pivot))
        return made[key]

    tracks = set()
    for _duration, frames in book.clips.values():
        for frame in frames:
            body = [index for index, draw in enumerate(frame) if draw.opacity >= 1.0 and style.edges(draw.track)]
            edges: List = []
            for index in body:
                draw = frame[index]
                part = raster(draw)
                if part is None:
                    continue
                edges.append(replace(
                    draw, part=part, scale=tuple(s * coarse for s in draw.scale), tint=(1.0, 1.0, 1.0),
                    track=None if draw.track is None else draw.track + "_edge"))
                tracks.add(draw.track)
            if edges:
                frame[body[0]:body[0]] = edges
    # An edge moves as its part does: it has the same parent and tween.
    for track in tracks - {None}:
        if track in book.track_parents:
            book.track_parents[track + "_edge"] = book.track_parents[track]
    book.head_tracks |= frozenset(t + "_edge" for t in tracks if t in book.head_tracks)
    book.pose_tracks = frozenset(book.pose_tracks | {t + "_edge" for t in tracks if t in book.pose_tracks})


def _baked_in(book, style: Silhouette, width: float) -> bool:
    """Put the line in the picture itself when each frame is one picture: it
    then costs no draw. Return False for a figure of several parts."""
    frames = [frame for _duration, frames in book.clips.values() for frame in frames]
    if any(len(frame) > 1 for frame in frames) or any(d.scale[0] != d.scale[1] for f in frames for d in f):
        return False
    scales: Dict[int, set] = {}
    for frame in frames:
        for draw in frame:
            scales.setdefault(draw.part, set()).add(round(abs(draw.scale[0]), 4))
    if any(len(sizes) > 1 for sizes in scales.values()):
        return False
    for index, (size,) in scales.items():
        part = book.parts[index]
        picture, pad = ink_copy(part.image, width / size, style.ink)
        picture.alpha_composite(part.image, (pad, pad))
        book.parts[index] = replace(part, image=picture, pivot=(part.pivot[0] + pad, part.pivot[1] + pad))
    return True
