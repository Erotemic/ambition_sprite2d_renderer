"""Publish another look of a character as the parts it changes.

A look (a hood, a hat) has the body and the motion of its base sheet. Its part
table holds only the parts that the look adds, the base tracks that it does
not draw, and the place of each added draw in the base paint order. The game
joins the two tables when it loads them (`Published::over`), so a look costs
its headwear, not a second body.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Tuple

from . import rigdoc
from .part_flipbook import LookOver, PartFlipbook, build_rig_flipbook

#: Fields of a rig part that state its paint order. The recorded order of each
#: frame replaces them.
ORDER_FIELDS = ("z", "svg_source_order")


@dataclass(frozen=True)
class PublishedSheet:
    """A sheet drawn from parts, as its publisher left it."""
    target: str
    rigs: Dict[str, Path]
    directory: Path
    #: From the drawn frame to the published frame (``frame_transform_out``).
    transform: Dict[str, int]
    rows: Sequence[Tuple[str, int, int]]
    tweens: Dict[str, str]

    def table(self) -> PartFlipbook:
        return PartFlipbook.from_published(self.directory / f"{self.target}_parts.ron")


def _art(svg: Path) -> Dict[str, bytes]:
    """Each element of a drawing by its id, with the definitions it uses."""
    elements = {e.get("id"): e for e in ET.parse(svg).iter() if e.get("id")}
    text: Dict[str, bytes] = {}

    def of(name: str, above: Tuple[str, ...] = ()) -> bytes:
        if name not in text:
            own = ET.tostring(elements[name])
            used = sorted(set(re.findall(rb"url\(#([^)]+)\)|href=\"#([^\"]+)\"", own)))
            names = [(a or b).decode() for a, b in used]
            text[name] = own + b"".join(of(n, (*above, name)) for n in names if n in elements and n not in above)
        return text[name]

    return {name: of(name) for name in elements}


def changed_parts(base: Dict[str, Path], look: Dict[str, Path]) -> Tuple[set, set]:
    """``(added, without)``: the parts that ``look`` draws and the parts of
    ``base`` that it does not. A part with other art or another place is in
    both. Refuse a look with another frame, skeleton or motion."""
    if base.keys() != look.keys():
        raise ValueError(f"The look has the views {sorted(look)}, not {sorted(base)}")
    added, without, art = set(), set(), {}
    for view in base:
        docs = [json.loads(Path(rigs[view]).read_text(encoding="utf8")) for rigs in (base, look)]
        for key in ("frame", "bones", "clips", "ik_legs", "ik_chains", "features"):
            if docs[0].get(key) != docs[1].get(key):
                raise ValueError(f"The look and its base have different {key} in the view {view}")
        drawn = []
        for rigs, doc in zip((base, look), docs):
            svg = Path(rigs[view]).parent / doc["svg_source"]["path"]
            if svg not in art:
                art[svg] = _art(svg)
            drawn.append({part["name"]: (
                {k: v for k, v in part.items() if k not in ORDER_FIELDS},
                [art[svg].get(name) for name in part.get("include", ())],
            ) for part in doc["parts"]})
        old, new = drawn
        added |= {name for name, part in new.items() if old.get(name) != part}
        without |= {name for name, part in old.items() if new.get(name) != part}
    return added, without


def _part(track: str) -> str:
    """The part that a track draws. The halves of a symmetric part are the
    tracks ``part`` and ``part~mirror``."""
    return track.split("~", 1)[0]


def _anchors(order: Sequence[str], added: set, drawn: Dict[str, str]) -> Dict[str, str | None]:
    """For each added part, the last track of the last base part painted
    before it. ``drawn``: the last track of each base part in the frame."""
    found, last = {}, None
    for name in order:
        if name in added:
            found[name] = last
        elif name in drawn:
            last = drawn[name]
    return found


def joined(look: PartFlipbook, base: PartFlipbook) -> PartFlipbook:
    """The full table of ``look``, as the game joins it (`Published::over`)."""
    first = len(base.parts)
    without = set(look.over.without)
    clips = {}
    for row, (duration, frames) in base.clips.items():
        merged = []
        for frame, draws, after in zip(frames, look.clips[row][1], look.over.after[row], strict=True):
            following: Dict[str | None, list] = {}
            for draw, anchor in zip(draws, after, strict=True):
                following.setdefault(anchor, []).append(replace(draw, part=draw.part + first))
            kept = [draw for draw in frame if draw.track not in without]
            last = {draw.track: at for at, draw in enumerate(kept)}
            out = following.pop(None, [])
            for at, draw in enumerate(kept):
                out.append(draw)
                if last[draw.track] == at:
                    out += following.pop(draw.track, [])
            if following:
                raise ValueError(f"{row}: the base does not draw {sorted(following)}")
            merged.append(out)
        clips[row] = (duration, merged)
    return replace(base, target=look.target, parts=base.parts + look.parts, clips=clips,
                   head_tracks=(base.head_tracks - without) | look.head_tracks, rects=[], pages=[], over=None)


def build_look(target: str, base: PublishedSheet, look_rigs: Dict[str, Path],
               render: Callable[[str, int, int], object], frame_size: Tuple[int, int],
               metrics: dict) -> PartFlipbook:
    """The table of the look ``target``: record the added parts in each frame
    of ``base``, at the texture detail and in the frame of the base sheet.
    ``render`` draws the whole look; ``metrics`` are the base body metrics."""
    from .texel_density import body_height, catalog_height, size_parts

    table = base.table()
    added, without = changed_parts(base.rigs, look_rigs)
    tracks = {draw.track for _duration, frames in table.clips.values() for frame in frames for draw in frame}
    if joint := sorted(name for name in tracks if name and "+" in name):
        raise ValueError(f"{base.target} joins parts that a look can change: {joint}")

    # The paint order of each frame, from a pass that paints nothing.
    orders: Dict[str, List[Tuple[str, ...]]] = {}
    selection = rigdoc.PartSelection(frozenset())
    token = rigdoc.part_selection.set(selection)
    try:
        for row, count, _duration in base.rows:
            orders[row] = []
            for index in range(count):
                render(row, index, count)
                orders[row].append(selection.order)
    finally:
        rigdoc.part_selection.reset(token)

    def record(detail: int) -> PartFlipbook:
        token = rigdoc.part_selection.set(rigdoc.PartSelection(frozenset(added)))
        try:
            return build_rig_flipbook(target, base.rows, render, None, (0.0, 0.0), frame_size, base.tweens,
                                      paint=False, part_detail=detail, rigid_merge=False)
        finally:
            rigdoc.part_selection.reset(token)

    book = record(1)
    height, pixels = catalog_height(base.target), body_height(metrics)
    if height and pixels:
        book = size_parts(book, pixels, height, record)
    dx, dy = (base.transform.get(axis, 0) - foot for axis, foot in zip(("dx", "dy"), table.feet))
    after: Dict[str, List[List[str | None]]] = {}
    for row, (_duration, frames) in book.clips.items():
        after[row] = []
        for order, draws, base_draws in zip(orders[row], frames, table.clips[row][1], strict=True):
            anchors = _anchors(order, added, {_part(d.track): d.track for d in base_draws if d.track and _part(d.track) not in without})
            after[row].append([anchors[_part(draw.track)] for draw in draws])
    book.clips = {row: (duration, [[replace(d, at=(d.at[0] + dx, d.at[1] + dy)) for d in draws] for draws in frames])
                  for row, (duration, frames) in book.clips.items()}
    book.frame_size, book.feet, book.placement = table.frame_size, table.feet, table.placement
    # The motion data and the measured points are those of the base.
    book.track_geometry, book.pose_tracks, book.gait_cycle_px = {}, frozenset(), {}
    book.over = LookOver(base.target, sorted(name for name in tracks if name and _part(name) in without), after)
    _check_joined(book, table, base, render, orders)
    return book


def _check_joined(book: PartFlipbook, table: PartFlipbook, base: PublishedSheet, render, orders) -> None:
    """Compare the joined table with the painted look, in one frame of each
    paint order that the sheet has."""
    from PIL import Image

    from .part_flipbook import _replay_mismatch

    whole, seen = joined(book, table), set()
    for row, count, _duration in base.rows:
        index = count // 2
        order = orders[row][index]
        if order in seen:
            continue
        seen.add(order)
        painted = Image.new("RGBA", table.frame_size, (0, 0, 0, 0))
        rigdoc.composite_canvas(painted, render(row, index, count), (base.transform.get("dx", 0), base.transform.get("dy", 0)))
        if mismatch := _replay_mismatch(whole, (row, index), painted):
            raise ValueError(f"{book.target}: `{row}` frame {index} joined with {base.target} is not the look: {mismatch}")


__all__ = ["PublishedSheet", "build_look", "changed_parts", "joined"]
