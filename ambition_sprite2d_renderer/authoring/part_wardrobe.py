"""Store what several characters draw alike once.

Characters with the same skeleton and the same clips move alike, and many of
them wear the same clothes. :func:`share` compares their finished part tables.
It moves each picture and each movement that two or more of them have into one
shared table, the wardrobe. The table of each character then holds its own
pictures and movements, and says how it draws the shared ones.

A movement is what one track does in all clips: when it is drawn, and where.
It does not include the picture, so a coat and a shirt on the same bone can
have one movement. The colour of a track is a tint of the character.

Nothing here knows how a character was drawn. A track that agrees with no
other stays in the table of its character, so a character with another
skeleton shares less and is still correct. :func:`joined` makes the full table
again, as the game does (`Published::dressed`), and `share` compares it with
the table that it was given.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from typing import Dict, List, Mapping, Optional, Tuple

from .part_flipbook import PartDraw, PartFlipbook, PartRaster

WHITE = (1.0, 1.0, 1.0)


@dataclass
class WornTrack:
    """One track of a character that moves as a track of the wardrobe does."""
    track: str
    #: The track of the wardrobe.
    motion: str
    tint: Tuple[float, float, float] = WHITE
    #: Pictures to draw in place of those of the wardrobe track, as pairs of
    #: part numbers. The second number is in the joined table: the parts of
    #: the wardrobe come first, then those of the character.
    swap: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class Worn:
    """How a character draws from a wardrobe (`parts::Worn`)."""
    base: str
    #: Added to the place of each shared draw.
    shift: Tuple[float, float]
    tracks: List[WornTrack]
    #: The distinct paint orders of the frames, each as track names.
    orders: List[Tuple[str, ...]]
    #: row -> the paint order of each frame.
    paint: Dict[str, List[int]]


def _picture(part: PartRaster) -> str:
    text = repr((part.image.size, tuple(round(v, 4) for v in part.pivot)))
    mask = b"" if part.mask is None else part.mask.convert("RGB").tobytes()
    return hashlib.sha256(part.image.convert("RGBA").tobytes() + mask + text.encode()).hexdigest()


def _rounded(values) -> Tuple[float, ...]:
    """As the published text states them (`PartFlipbook.to_ron`)."""
    return tuple(round(float(value), 4) + 0.0 for value in values)


@dataclass
class _Track:
    #: The movement: (row, frame, picture slot, place, turn, scale, opacity).
    motion: tuple
    #: The part number of each picture slot.
    slots: List[int]
    tint: Tuple[float, float, float]


def _tracks(table: PartFlipbook, shift: Tuple[float, float]) -> Dict[str, Optional[_Track]]:
    """The movement of each track of ``table`` less ``shift``. None for a track
    that cannot be shared: its colour changes, or a pose mounts it."""
    found: Dict[str, dict] = {}
    for row, (_duration, frames) in table.clips.items():
        for index, frame in enumerate(frames):
            for draw in frame:
                if draw.track is None:
                    raise ValueError(f"{table.target}: `{row}` frame {index} has a draw without a track")
                own = found.setdefault(draw.track, {"slots": {}, "motion": [], "tints": set(), "mounted": False})
                slot = own["slots"].setdefault(draw.part, len(own["slots"]))
                own["motion"].append((row, index, slot, _rounded((draw.at[0] - shift[0], draw.at[1] - shift[1])),
                                      round(draw.rotation, 4) + 0.0, _rounded(draw.scale), draw.opacity))
                own["tints"].add(tuple(draw.tint))
                own["mounted"] |= draw.parent is not None
    return {name: None if own["mounted"] or len(own["tints"]) != 1 else
            _Track(tuple(own["motion"]), list(own["slots"]), next(iter(own["tints"])))
            for name, own in found.items()}


def _shift(table: PartFlipbook, reference: PartFlipbook) -> Tuple[float, float]:
    """The place of ``table`` relative to ``reference``: the offset that most
    of their draws of the same track agree on."""
    votes: Counter = Counter()
    for row in table.clips.keys() & reference.clips.keys():
        for frame, other in zip(table.clips[row][1], reference.clips[row][1]):
            places = {draw.track: draw for draw in other}
            for draw in frame:
                twin = places.get(draw.track)
                if twin is not None:
                    votes[_rounded((draw.at[0] - twin.at[0], draw.at[1] - twin.at[1]))] += 1
    return votes.most_common(1)[0][0] if votes else (0.0, 0.0)


def share(name: str, tables: Mapping[str, PartFlipbook]) -> Tuple[PartFlipbook, Dict[str, PartFlipbook]]:
    """``(wardrobe, characters)``: the shared table ``name``, and each table of
    ``tables`` without what it draws from there. A table keeps its frame, its
    feet and its landmarks."""
    if len(tables) < 2:
        raise ValueError(f"{name}: a wardrobe needs two or more characters")
    names = sorted(tables)
    first = tables[names[0]]
    for who in names:
        table = tables[who]
        if table.over is not None or table.worn is not None:
            raise ValueError(f"{who} is not a full table")
        for key in ("placement", "bilinear", "texel_scale"):
            if getattr(table, key) != getattr(first, key):
                raise ValueError(f"{name}: {who} and {first.target} have different {key}")
        if table.baked_clips:
            raise ValueError(f"{who} has clips that are not drawn from parts")

    pictures = {who: [_picture(part) for part in tables[who].parts] for who in names}
    shifts = {who: _shift(tables[who], first) for who in names}
    tracks = {who: _tracks(tables[who], shifts[who]) for who in names}

    motion_users: Dict[tuple, List[Tuple[str, str]]] = defaultdict(list)
    for who in names:
        for track, own in tracks[who].items():
            if own is not None:
                motion_users[own.motion].append((who, track))
    shared_motions = {motion: users for motion, users in motion_users.items() if len(users) > 1}

    # A picture goes to the wardrobe if two characters draw it, or if it is
    # the picture that a shared movement is published with.
    owners: Dict[str, set] = defaultdict(set)
    for who in names:
        for picture in pictures[who]:
            owners[picture].add(who)
    raster = {picture: part for who in names for picture, part in zip(pictures[who], tables[who].parts)}
    label = {picture: part.name for picture, part in raster.items()}
    published: Dict[tuple, List[str]] = {}
    for motion, users in shared_motions.items():
        looks = Counter(tuple(pictures[who][part] for part in tracks[who][track].slots) for who, track in users)
        published[motion] = list(min(looks, key=lambda look: (-looks[look], look)))
    kept = {picture for picture, users in owners.items() if len(users) > 1}
    kept |= {picture for look in published.values() for picture in look}
    order = sorted(kept, key=lambda picture: (label[picture], picture))
    number = {picture: index for index, picture in enumerate(order)}

    # Two slots of one movement can have one picture. The game swaps by part
    # number, so such a movement cannot be swapped by picture.
    motion_name: Dict[tuple, str] = {}
    used: Counter = Counter()
    clips = {row: (duration, [[] for _ in frames]) for row, (duration, frames) in first.clips.items()}
    for who in names:
        for row, (duration, frames) in tables[who].clips.items():
            if row not in clips:
                clips[row] = (duration, [[] for _ in frames])
            elif len(clips[row][1]) != len(frames):
                raise ValueError(f"{name}: {who} has another frame count in `{row}`")
    for motion, users in sorted(shared_motions.items(), key=lambda item: item[1][0]):
        if len(set(published[motion])) != len(published[motion]):
            continue
        plain = users[0][1]
        used[plain] += 1
        motion_name[motion] = plain if used[plain] == 1 else f"{plain}#{used[plain]}"
        for row, index, slot, at, rotation, scale, opacity in motion:
            clips[row][1][index].append(PartDraw(number[published[motion][slot]], at, rotation, scale, motion_name[motion], opacity))
    wardrobe = PartFlipbook(name, first.frame_size, first.feet, [raster[picture] for picture in order], clips,
                            placement=first.placement, bilinear=first.bilinear, texel_scale=first.texel_scale)

    people = {}
    for who in names:
        people[who] = _dress(tables[who], pictures[who], shifts[who], tracks[who], name, number, published, motion_name)
        _check_same(joined(people[who], wardrobe), tables[who])
    return wardrobe, people


def _dress(table, pictures, shift, tracks, base, number, published, motion_name) -> PartFlipbook:
    own_number: Dict[str, int] = {}
    own_parts: List[PartRaster] = []

    def of(part: int) -> int:
        picture = pictures[part]
        if picture in number:
            return number[picture]
        if picture not in own_number:
            own_number[picture] = len(own_parts)
            own_parts.append(table.parts[part])
        return len(number) + own_number[picture]

    worn = []
    for track, own in tracks.items():
        if own is None or own.motion not in motion_name:
            continue
        drawn = [number[picture] for picture in published[own.motion]]
        swap = [(old, new) for old, new in zip(drawn, map(of, own.slots)) if old != new]
        worn.append(WornTrack(track, motion_name[own.motion], own.tint, swap))
    shared = {entry.track for entry in worn}
    orders: Dict[Tuple[str, ...], int] = {}
    paint: Dict[str, List[int]] = {}
    clips = {}
    for row, (duration, frames) in table.clips.items():
        paint[row] = [orders.setdefault(tuple(draw.track for draw in frame), len(orders)) for frame in frames]
        clips[row] = (duration, [[replace(draw, part=of(draw.part)) for draw in frame if draw.track not in shared] for frame in frames])
    return replace(table, parts=own_parts, clips=clips, rects=[], pages=[], worn=Worn(base, shift, worn, list(orders), paint))


def joined(person: PartFlipbook, wardrobe: PartFlipbook) -> PartFlipbook:
    """The full table of ``person``, as the game joins it."""
    worn = person.worn
    source = {entry.track: entry for entry in worn.tracks}
    swaps = {entry.track: dict(entry.swap) for entry in worn.tracks}
    clips = {}
    for row, (duration, frames) in person.clips.items():
        merged = []
        for index, own in enumerate(frames):
            queues: Dict[str, List[PartDraw]] = defaultdict(list)
            for draw in own:
                queues[draw.track].append(draw)
            shared: Dict[str, List[PartDraw]] = defaultdict(list)
            for draw in wardrobe.clips[row][1][index]:
                shared[draw.track].append(draw)
            taken: Counter = Counter()
            out = []
            for track in worn.orders[worn.paint[row][index]]:
                at = taken[track]
                taken[track] += 1
                if entry := source.get(track):
                    draw = shared[entry.motion][at]
                    out.append(replace(draw, part=swaps[track].get(draw.part, draw.part), track=track, tint=entry.tint,
                                       at=(draw.at[0] + worn.shift[0], draw.at[1] + worn.shift[1])))
                else:
                    out.append(queues[track][at])
            merged.append(out)
        clips[row] = (duration, merged)
    return replace(person, parts=wardrobe.parts + person.parts, clips=clips, rects=[], pages=[], worn=None)


def _check_same(whole: PartFlipbook, table: PartFlipbook) -> None:
    """Refuse a join that does not draw exactly what ``table`` draws."""
    pictures = [_picture(part) for part in whole.parts], [_picture(part) for part in table.parts]

    def drawn(book, digests, row, index):
        return [(digests[d.part], _rounded(d.at), round(d.rotation, 4) + 0.0, _rounded(d.scale), d.track, d.opacity, tuple(d.tint), d.parent)
                for d in book.clips[row][1][index]]

    for row, (_duration, frames) in table.clips.items():
        for index in range(len(frames)):
            if drawn(whole, pictures[0], row, index) != drawn(table, pictures[1], row, index):
                raise ValueError(f"{table.target}: `{row}` frame {index} does not come back from the wardrobe")


def worn_ron(worn: Worn, track_index: Mapping[str, int], num, logical) -> str:
    """The ``worn`` field of a published table (`parts::Worn`)."""
    entries = []
    for entry in worn.tracks:
        tint = "" if tuple(entry.tint) == WHITE else ", tint: (" + ", ".join(num(v) for v in entry.tint) + ")"
        swap = "" if not entry.swap else ", swap: [" + ", ".join(f"({old}, {new})" for old, new in entry.swap) + "]"
        entries.append(f'(track: {track_index[entry.track]}, motion: "{entry.motion}"{tint}{swap})')
    orders = ", ".join("[" + ", ".join(str(track_index[name]) for name in order) + "]" for order in worn.orders)
    paint = ", ".join(f'"{row}": [' + ", ".join(map(str, frames)) + "]" for row, frames in worn.paint.items())
    return (f'    worn: (base: "{worn.base}", shift: {logical(worn.shift)}, tracks: [{", ".join(entries)}], '
            f"orders: [{orders}], paint: {{{paint}}}),")


def read_worn(record: Mapping, tracks: List[str], texel_scale: float) -> Worn:
    """The ``worn`` field of a published table that ``parse_ron`` read."""
    return Worn(
        record["base"], tuple(v * texel_scale for v in record["shift"]),
        [WornTrack(tracks[entry["track"]], entry["motion"], tuple(entry.get("tint") or WHITE), [tuple(pair) for pair in entry.get("swap", [])])
         for entry in record["tracks"]],
        [tuple(tracks[index] for index in order) for order in record["orders"]],
        {row: list(frames) for row, frames in record["paint"].items()})


__all__ = ["Worn", "WornTrack", "joined", "read_worn", "share", "worn_ron"]
