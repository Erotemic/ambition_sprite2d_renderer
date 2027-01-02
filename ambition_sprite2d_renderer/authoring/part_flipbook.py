"""The part flipbook: a character's frames as reusable part rasters plus
per-frame ordered draws, recorded while the target paints its sheet.

``recorded_paint`` watches the paint seams every target goes through:
``rigdoc``'s (a turned part, a layer, a canvas composited, reduced, mirrored
or faded) and ``core.draw.blending_draw``'s ink ops (a procedural painter's
shapes). ``build_rig_flipbook`` records each frame the target returns, and
the draws that made it become the frame's draws, in paint order; identical
rasters are one part.

Placement is the frame's own. A rig painted at frame resolution is SNAPPED to
whole pixels as ``blit_rotated`` placed it; a supersampled frame is reduced
part by part where the frame's reduction samples it (on the frame's grid, or
by a fitted scale through PIL's ``box``) and its parts are CONTINUOUS. Where
two rasters reduced apart would stack wrongly, they are merged into one.

Coordinates are the ones the published sheet uses (``publish_rig_flipbook``),
relative to the published ``feet_pixel``.

``recompose`` draws a frame back from the published atlas and draws; the
replay guard diffs every frame against the frame the target painted, and the
build fails beyond D6 (1% of pixels, a blob of 6).

A flipbook can leave rows to the baked sheet (a hybrid): ``baked_clips`` names
them, and the runtime draws them from the sheet. Each row of the sheet must be
a clip or a baked clip; the runtime refuses a flipbook that leaves a row out.
"""

from __future__ import annotations

import hashlib
import math
import os
import tempfile
import time
import zlib
from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Collection, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from PIL import Image

from .. import performance
from . import recolour
from .facing_rows import FacingRows
from .rig import smoothstep

#: Version of the published ``<target>_parts.ron`` schema. 2 added the track
#: table (each draw's identity across frames) and the per-clip tween policy. 3
#: added the placement rule, a draw's opacity and a frame's opacity.
PART_FLIPBOOK_SCHEMA_VERSION = 12

#: The tracks whose recorded geometry the game reads: `LANDMARK_TRACKS` and
#: `BOX_TRACKS` of `ambition_sprite_sheet::character::landmarks_published`.
#: A table is published with the geometry of these tracks only.
GAME_GEOMETRY_TRACKS = frozenset({
    "near_hand", "front_hand", "right_hand", "far_hand", "back_hand", "left_hand", "head",
    "near_foot", "front_foot", "far_foot", "back_foot", "shield", "visor_fill",
})

#: How a flipbook's draws land (``PartFlipbook.placement``).
PLACEMENT_SNAPPED = "snapped"
PLACEMENT_CONTINUOUS = "continuous"

#: The roads a published character is drawn by (``PartFlipbook.realize``).
REALIZE_PARTS = "parts"
REALIZE_BAKED = "baked"

TWEEN_STEP = "step"
TWEEN_LINEAR = "linear"
TWEEN_SMOOTH_POSE = "smooth_pose"
TWEEN_RON = {TWEEN_LINEAR: "Linear", TWEEN_SMOOTH_POSE: "SmoothPose"}
TweenRows = Sequence[str] | Mapping[str, str]


@dataclass
class LookOver:
    """How a look changes the table of its base (`Published::over`)."""
    base: str
    #: The base tracks that the look does not draw.
    without: List[str]
    #: row -> per frame, per draw: the base track that the draw is painted
    #: directly after, or None behind all the base draws.
    after: Dict[str, List[List[Optional[str]]]]


@dataclass
class PartRaster:
    name: str
    image: Image.Image
    #: The part's origin inside ``image``, in its pixels.
    pivot: Tuple[float, float]
    #: How much of each paint slot a pixel has (`part_paint`), for a part whose
    #: character gives it colours.
    mask: Optional[Image.Image] = None
    #: The colours that a look can change (`recolour`), and what the picture is
    #: made of: pictures of two families look alike in one look only.
    paint: Optional[Callable] = None
    family: frozenset = frozenset()


@dataclass
class PartDraw:
    part: int
    #: Where the part's pivot lands: published pixels from the feet.
    at: Tuple[float, float]
    #: Radians, clockwise positive (+y is down).
    rotation: float = 0.0
    scale: Tuple[float, float] = (1.0, 1.0)
    #: The draw's identity across frames (a rig part's name, or
    #: ``overlay:<layer>``): what an in-between pairs. ``None`` when unknown.
    track: Optional[str] = None
    #: The part's own opacity (its alpha scaled), in [0, 1].
    opacity: float = 1.0
    #: A multiply on the part's stored colour, per channel (a back limb drawn
    #: as its front limb, darker): the game's sprite colour, free. (1, 1, 1)
    #: draws the part as painted.
    tint: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    #: Parent track for a mount that changes between poses.
    parent: Optional[str] = None


@dataclass
class PartFlipbook:
    target: str
    frame_size: Tuple[int, int]
    feet: Tuple[float, float]
    parts: List[PartRaster]
    #: row -> (frame duration in seconds, frames of ordered draws)
    clips: Dict[str, Tuple[float, List[List[PartDraw]]]]
    #: Rows left to the baked sheet: they have no draws here.
    baked_clips: List[str] = field(default_factory=list)
    #: Filled by ``pack``: per part (page, x, y, w, h).
    rects: List[Tuple[int, int, int, int, int]] = field(default_factory=list)
    pages: List[Image.Image] = field(default_factory=list)
    #: Row to tween mode for a clip whose draws interpolate. Every other
    #: clip steps.
    tweens: Dict[str, str] = field(default_factory=dict)
    #: ``"snapped"``: every pivot and point is a whole pixel and a part turns the
    #: way ``rigdoc.blit_rotated`` turns it (a rig flipbook painted at frame
    #: resolution, see ``build_rig_flipbook``). ``"continuous"``: a part lands
    #: at its exact place, between pixels, resampled (a supersampled rig; the
    #: pirates' fitted placements).
    placement: str = PLACEMENT_CONTINUOUS
    #: A snapped flipbook's parts turn bilinear: its rig paints at a working
    #: scale of 3 or more (``rigdoc.rotation_resample``). Bicubic otherwise.
    bilinear: bool = False
    #: row -> each frame's opacity, for a clip whose frames fade AS ONE PICTURE
    #: (``rigdoc.faded_canvas``): the frame's draws are composited, then the
    #: result's alpha is scaled. A clip absent here is opaque.
    frame_opacity: Dict[str, List[float]] = field(default_factory=dict)
    #: The road the game draws this character by: ``"parts"``, or ``"baked"``
    #: when the parts measured costlier than the sheet
    #: (``realization_by_cost``). The flipbook is published either way.
    realize: str = REALIZE_PARTS
    #: Named points per row and frame, in full-resolution pixels from the feet.
    landmarks: Dict[str, List[Dict[str, Tuple[float, float]]]] = field(default_factory=dict)
    #: Convert frame positions to logical pixels on export. Keep atlas rectangles in texels.
    texel_scale: float = 1
    #: Child track to parent track. Empty for independent draws.
    track_parents: Dict[str, str] = field(default_factory=dict)
    #: row -> track -> per frame ``((x, y), (min_x, min_y, max_x, max_y))``
    #: or None: the place and bounds, as recorded before the visual
    #: optimization, of each track that optimization changed. The game reads
    #: these tracks' geometry from here and every other track's from the draws
    #: (`Published::track_geometry`). Flipbook pixels from the feet.
    track_geometry: Dict[str, Dict[str, List[Optional[tuple]]]] = field(default_factory=dict)
    #: Travel per cycle in full-resolution sheet pixels.
    gait_cycle_px: Dict[str, float] = field(default_factory=dict)
    #: Tracks whose pose can tween across a raster change.
    pose_tracks: frozenset[str] = frozenset()
    head_tracks: frozenset[str] = frozenset()
    #: The sheet-clock rule of each clip that declares one.
    row_looping: Dict[str, bool] = field(default_factory=dict)
    #: Set for a look: how its few parts change the base table (`part_look`).
    over: Optional["LookOver"] = None
    #: Set for a character that draws from a shared table (`part_wardrobe`).
    worn: Optional["Worn"] = None
    #: The colours of each track whose parts have a mask (`part_paint.Paint`).
    paints: Dict[str, tuple] = field(default_factory=dict)
    #: Filled by ``pack``: (page, x, y, w, h) of the mask of a part, by part.
    mask_rects: Dict[int, Tuple[int, int, int, int, int]] = field(default_factory=dict)

    def hierarchy_tracks(self):
        from .part_hierarchy import mounted_tracks

        return set(self.track_parents) | set(self.track_parents.values()) | mounted_tracks(self.clips)

    def tint_tracks(self, tints: Mapping[str, Tuple[float, float, float]]) -> None:
        """Multiply the colour of each track's draws by ``tints``. The tracks
        ``part`` and ``part~mirror`` are one part."""
        for _duration, frames in self.clips.values():
            for frame in frames:
                for draw in frame:
                    tint = tints.get(draw.track.split("~", 1)[0])
                    if tint is not None:
                        draw.tint = tuple(round(a * b, 4) for a, b in zip(draw.tint, tint))

    def tweened_pose_parts(self):
        if not self.pose_tracks:
            return set()
        return {draw.part for row in self.tweens for frame in self.clips[row][1]
                for draw in frame if draw.track in self.pose_tracks}

    # -- measurement -----------------------------------------------------------
    def tight_texels(self) -> int:
        return sum(p.image.width * p.image.height * (1 if p.mask is None else 2) for p in self.parts)

    def packed_texels(self) -> int:
        return sum(page.width * page.height for page in self.pages)

    def draw_count(self) -> int:
        return sum(len(frame) for _d, frames in self.clips.values() for frame in frames)

    def frame_count(self) -> int:
        return sum(len(frames) for _d, frames in self.clips.values())

    # -- publishing ------------------------------------------------------------
    def pack(self) -> None:
        from .packer import FrameInput, pack_frames

        started = time.monotonic()
        result = pack_frames(
            [
                FrameInput(key=index, image=part.image, logical_size=part.image.size)
                for index, part in enumerate(self.parts)
            ] + [
                FrameInput(key=("mask", index), image=part.mask.convert("RGBA"), logical_size=part.image.size)
                for index, part in enumerate(self.parts) if part.mask is not None
            ],
            trim=False,
        )
        self.pages = result.pages
        performance.event("parts.pack", started, target=self.target, parts=len(self.parts), pages=len(self.pages))
        self.rects = [
            (p.page, p.x, p.y, p.w, p.h)
            for p in (result.placements[index] for index in range(len(self.parts)))
        ]
        masks = {index: result.placements["mask", index] for index, part in enumerate(self.parts) if part.mask is not None}
        self.mask_rects = {index: (p.page, p.x, p.y, p.w, p.h) for index, p in masks.items()}

    def page_names(self) -> List[str]:
        return [
            f"{self.target}_parts.png" if index == 0 else f"{self.target}_parts_{index}.png"
            for index in range(len(self.pages))
        ]

    @contextmanager
    def spill_packed_rasters(self):
        """Release the raster buffers while the baked sheet paints."""
        with tempfile.TemporaryDirectory(prefix="sprite-part-pages-") as directory:
            paths = [Path(directory) / f"{index}.png" for index in range(len(self.pages))]
            for index, path in enumerate(paths):
                self.pages[index].save(path, compress_level=0)
            part_info = [(part.name, part.pivot) for part in self.parts]
            self.pages.clear()
            self.parts.clear()
            try:
                yield
            finally:
                for path in paths:
                    with Image.open(path) as image:
                        self.pages.append(image.convert("RGBA"))
                for (name, pivot), (page, x, y, w, h) in zip(part_info, self.rects):
                    self.parts.append(PartRaster(name, self.pages[page].crop((x, y, x + w, y + h)), pivot))

    def to_ron(self) -> str:
        assert self.rects or not self.parts, "pack() before to_ron()"
        texel_scale = self.texel_scale

        def num(value: float) -> str:
            text = f"{float(value):.4f}".rstrip("0")
            return text + "0" if text.endswith(".") else text

        def pair(values) -> str:
            return f"({num(values[0])}, {num(values[1])})"

        def logical(values) -> str:
            return pair(tuple(value / texel_scale for value in values))

        assert texel_scale >= 1 and all(side % texel_scale == 0 for side in self.frame_size)
        tracks: List[str] = []
        for _duration, frames in self.clips.values():
            for frame in frames:
                for d in frame:
                    if d.track is not None and d.track not in tracks:
                        tracks.append(d.track)
        track_index = {name: index for index, name in enumerate(tracks)}
        from .part_hierarchy import mounted_tracks, validate_hierarchy
        if self.worn is None:
            validate_hierarchy(self.track_parents, self.clips)
            validate_pose_tracks(self.pose_tracks, self.clips, tracks)
        schema = 6 if self.pose_tracks else (5 if self.track_parents else 4)
        if TWEEN_SMOOTH_POSE in self.tweens.values():
            schema = 7
        if mounted_tracks(self.clips):
            schema = 8
        if self.over is not None:
            schema = 9
        if self.worn is not None:
            schema = 10
            tracks += [entry.track for entry in self.worn.tracks if entry.track not in tracks]
            track_index = {name: index for index, name in enumerate(tracks)}
        if self.paints or self.mask_rects:
            schema = 11
        head_tracks = [t for t in tracks if t.removesuffix("~mirror") in self.head_tracks or t in self.head_tracks]
        if head_tracks:
            schema = 12
        lines = [
            "(",
            f"    schema_version: {schema},",
            f'    target: "{self.target}",',
            "    pages: [" + ", ".join(f'"{name}"' for name in self.page_names()) + "],",
            *([f"    texel_scale: {num(texel_scale)},"] if texel_scale != 1 else []),
            f"    frame_size: ({int(self.frame_size[0] // texel_scale)}, {int(self.frame_size[1] // texel_scale)}),",
            f"    feet_pixel: {logical(self.feet)},",
            f"    placement: {self.placement.capitalize()},",
            *(["    rotation_filter: Bilinear,"] if self.bilinear else []),
            *([f"    realize: {self.realize},"] if self.realize != REALIZE_PARTS else []),
            "    parts: [",
        ]
        for number, (part, (page, x, y, w, h)) in enumerate(zip(self.parts, self.rects)):
            mask = self.mask_rects.get(number)
            masked = "" if mask is None else f", mask: ({mask[0]}, ({', '.join(map(str, mask[1:]))}))"
            lines.append(
                f'        (name: "{part.name}", page: {page}, rect: ({x}, {y}, {w}, {h}), '
                f"pivot: {pair(part.pivot)}{masked}),"
            )
        lines.append("    ],")
        if tracks:
            lines.append("    tracks: [" + ", ".join(f'"{name}"' for name in tracks) + "],")
        if head_tracks:
            lines.append("    head_tracks: [" + ", ".join(f'"{name}"' for name in head_tracks) + "],")
        if self.paints:
            colour = lambda slot: "(" + ", ".join(num(value) for value in slot) + ")"
            entries = ", ".join(f"({track_index[track]}, ({', '.join(map(colour, paint))}))" for track, paint in self.paints.items())
            lines.append("    paints: [" + entries + "],")
        if self.track_parents:
            entries = ", ".join(f'"{child}": "{parent}"' for child, parent in sorted(self.track_parents.items()))
            lines.append("    track_parents: {" + entries + "},")
        if self.pose_tracks:
            lines.append("    pose_tracks: [" + ", ".join(f'"{name}"' for name in sorted(self.pose_tracks)) + "],")
        if self.over is not None:
            anchors = sorted({a for frames in self.over.after.values() for frame in frames for a in frame if a is not None})
            index = {name: at for at, name in enumerate(anchors)}
            listed = lambda names: "[" + ", ".join(f'"{name}"' for name in names) + "]"
            rows = ", ".join(
                f'"{row}": [' + ", ".join("[" + ", ".join("None" if a is None else str(index[a]) for a in frame) + "]"
                                          for frame in frames) + "]"
                for row, frames in self.over.after.items())
            lines.append(f'    over: (base: "{self.over.base}", without: {listed(self.over.without)}, '
                         f"anchors: {listed(anchors)}, after: {{{rows}}}),")
        if self.worn is not None:
            from .part_wardrobe import worn_ron
            lines.append(worn_ron(self.worn, track_index, num, logical))
        geometry = {row: read for row, tracks in self.track_geometry.items()
                    if (read := {track: tracks[track] for track in tracks if track in GAME_GEOMETRY_TRACKS})}
        if geometry:
            rows = []
            for row, tracks in geometry.items():
                entries = []
                for track, frames in tracks.items():
                    values = ["None" if g is None else
                              f"Some(({logical(g[0])}, ({', '.join(num(v / texel_scale) for v in g[1])})))" for g in frames]
                    entries.append(f'"{track}": [' + ", ".join(values) + "]")
                rows.append(f'"{row}": {{' + ", ".join(entries) + "}")
            lines.append("    track_geometry: {" + ", ".join(rows) + "},")
        if self.landmarks:
            rows = []
            for row, frames in self.landmarks.items():
                points = ["{" + ", ".join(f'"{name}": {logical(at)}' for name, at in frame.items()) + "}" for frame in frames]
                rows.append(f'"{row}": [' + ", ".join(points) + "]")
            lines.append("    landmarks: {" + ", ".join(rows) + "},")
        if self.gait_cycle_px:
            entries = ", ".join(f'"{row}": {num(distance)}' for row, distance in sorted(self.gait_cycle_px.items()))
            lines.append("    gait_cycle_px: {" + entries + "},")
        lines.append("    clips: {")
        for row, (duration, frames) in self.clips.items():
            mode = self.tweens.get(row, TWEEN_STEP)
            tween = "" if mode == TWEEN_STEP else f", tween: {TWEEN_RON[mode]}"
            faded = self.frame_opacity.get(row)
            fade = (
                ", frame_opacity: [" + ", ".join(num(v) for v in faded) + "]"
                if faded and any(v < 1.0 for v in faded)
                else ""
            )
            looping = self.row_looping.get(row)
            loop_field = f", looping: Some({str(looping).lower()})" if looping is not None else ""
            lines.append(f'        "{row}": (frame_duration_s: {num(duration)}{loop_field}{tween}{fade}, frames: [')
            for frame in frames:
                lines.append("            [")
                for d in frame:
                    track = f", track: {track_index[d.track]}" if d.track is not None else ""
                    parent = f", parent: {track_index[d.parent]}" if d.parent is not None else ""
                    opacity = f", opacity: {num(d.opacity)}" if d.opacity < 1.0 else ""
                    tint = (
                        f", tint: ({num(d.tint[0])}, {num(d.tint[1])}, {num(d.tint[2])})"
                        if tuple(d.tint) != (1.0, 1.0, 1.0) else ""
                    )
                    lines.append(
                        f"                (part: {d.part}, at: {logical(d.at)}, "
                        f"rotation: {num(d.rotation)}, scale: {pair(d.scale)}{track}{opacity}{tint}{parent}),"
                    )
                lines.append("            ],")
            lines.append("        ]),")
        lines.append("    },")
        # Only when there are some, so a flipbook of parts alone publishes the
        # same file as before hybrids existed.
        if self.baked_clips:
            lines.append("    baked_clips: [" + ", ".join(f'"{row}"' for row in self.baked_clips) + "],")
        lines += [")", ""]
        return "\n".join(lines)

    def write(self, out_dir: Path) -> Dict[str, Path]:
        """Write the atlas pages and ``<target>_parts.ron``."""
        if not self.pages:
            self.pack()
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        written: Dict[str, Path] = {}
        for page, name in zip(self.pages, self.page_names()):
            path = out_dir / name
            page.save(path)
            written[name] = path
        ron = out_dir / f"{self.target}_parts.ron"
        ron.write_text(self.to_ron())
        written["ron"] = ron
        return written

    @classmethod
    def from_published(cls, ron_path: Path, placement: Optional[str] = None, *,
                       resolve_page: Callable[[str], Path] | None = None) -> "PartFlipbook":
        """Read the published table and its atlas pages.

        Older tables use snapped placement unless the caller specifies one.
        A publication can resolve a page from a different bundle.
        """
        from ..core.equivalence import parse_ron
        from .part_hierarchy import validate_hierarchy

        ron_path = Path(ron_path)
        table = parse_ron(ron_path.read_text())
        if not isinstance(table, dict):
            raise ValueError(f"{ron_path} needs a part table struct")
        if (changed := table.get("recolour")) is not None:
            base = ron_path.with_name(f"{changed['base']}_parts.ron")
            if not base.exists() and resolve_page is not None:
                base = resolve_page(base.name)
            book = cls.from_published(base, placement, resolve_page=resolve_page)
            return recolour.painted(book, table, lambda name: resolve_page(name) if resolve_page else ron_path.parent / name)
        published = table.get("placement")
        if published is not None:
            published = published.lower()
            if placement is not None and placement != published:
                raise ValueError(f"{ron_path} uses {published}, not {placement}")
            placement = published
        elif placement is None:
            placement = PLACEMENT_SNAPPED
        if placement not in (PLACEMENT_SNAPPED, PLACEMENT_CONTINUOUS):
            raise ValueError(f"{ron_path} needs a valid placement")

        texel_scale = table.get("texel_scale", 1)
        if not math.isfinite(texel_scale) or texel_scale <= 0:
            raise ValueError(f"{ron_path} has invalid texel scale {texel_scale}")

        def in_texels(point):
            return tuple(value * texel_scale for value in point)

        realize = table.get("realize", REALIZE_PARTS)
        if realize not in (REALIZE_PARTS, REALIZE_BAKED):
            raise ValueError(f"{ron_path} has invalid realization {realize}")
        pages: List[Image.Image] = []
        for name in table["pages"]:
            page_path = resolve_page(name) if resolve_page is not None else ron_path.parent / name
            with Image.open(page_path) as image:
                pages.append(image.convert("RGBA"))
        parts: List[PartRaster] = []
        rects: List[Tuple[int, int, int, int, int]] = []
        for part in table["parts"]:
            page = part["page"]
            x, y, w, h = part["rect"]
            if not 0 <= page < len(pages):
                raise ValueError(f"{part['name']} has invalid atlas page {page}")
            image = pages[page]
            if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > image.width or y + h > image.height:
                raise ValueError(f"{part['name']} is outside atlas page {page}")
            rects.append((page, x, y, w, h))
            mask = None
            if part.get("mask") is not None:
                mask_page, (left, top, wide, high) = part["mask"]
                mask = pages[mask_page].crop((left, top, left + wide, top + high)).convert("RGB")
            parts.append(PartRaster(part["name"], image.crop((x, y, x + w, y + h)), tuple(part["pivot"]), mask))

        tracks = table.get("tracks", [])
        tweens: Dict[str, str] = {}
        tween_modes = {name: mode for mode, name in TWEEN_RON.items()}
        frame_opacity: Dict[str, List[float]] = {}
        clips: Dict[str, Tuple[float, List[List[PartDraw]]]] = {}
        for row, clip in table.get("clips", {}).items():
            mode = clip.get("tween", "Step")
            if mode != "Step":
                if mode not in tween_modes:
                    raise ValueError(f"{row} has unknown tween mode {mode}")
                if mode == "SmoothPose" and table.get("schema_version", 0) < 7:
                    raise ValueError(f"{row} uses SmoothPose, which requires part schema 7")
                tweens[row] = tween_modes[mode]
            if "frame_opacity" in clip:
                frame_opacity[row] = clip["frame_opacity"]
            frames = []
            for frame in clip["frames"]:
                draws = []
                for draw in frame:
                    part, track = draw["part"], draw.get("track")
                    parent = draw.get("parent")
                    # The draws of a worn table number the joined parts.
                    if part < 0 or (part >= len(parts) and table.get("worn") is None):
                        raise ValueError(f"{row} has invalid part index {part}")
                    if track is not None and not 0 <= track < len(tracks):
                        raise ValueError(f"{row} has invalid track index {track}")
                    if parent is not None:
                        if table.get("schema_version", 0) < 8:
                            raise ValueError("a draw parent requires part schema 8")
                        if not 0 <= parent < len(tracks):
                            raise ValueError(f"{row} has invalid parent index {parent}")
                    scale = tuple(draw["scale"])
                    if len(scale) != 2 or any(not math.isfinite(x) or x == 0 for x in scale):
                        raise ValueError(f"{row} has an invalid draw scale {scale}")
                    if placement == PLACEMENT_SNAPPED and scale != (1., 1.):
                        raise ValueError(f"{row} has a scaled snapped draw")
                    draws.append(PartDraw(part, in_texels(draw["at"]), draw["rotation"], scale,
                                          tracks[track] if track is not None else None, draw.get("opacity", 1.),
                                          tuple(draw.get("tint") or (1., 1., 1.)),
                                          tracks[parent] if parent is not None else None))
                frames.append(draws)
            clips[row] = (clip["frame_duration_s"], frames)
        track_parents = table.get("track_parents", {})
        names = table.get("pose_tracks", [])
        if names and table.get("schema_version", 0) < 6:
            raise ValueError("pose_tracks requires part schema 6")
        worn = table.get("worn")
        if worn is None:
            validate_hierarchy(track_parents, clips)
            validate_pose_tracks(names, clips, tracks)
        else:
            from .part_wardrobe import read_worn
            worn = read_worn(worn, tracks, texel_scale)
        over = table.get("over")
        if over is not None:
            anchors = over.get("anchors", [])
            over = LookOver(over["base"], list(over.get("without", [])), {
                row: [[None if a is None else anchors[a] for a in frame] for frame in frames]
                for row, frames in over.get("after", {}).items()})
        return cls(
            over=over,
            worn=worn,
            target=table["target"],
            frame_size=tuple(round(side) for side in in_texels(table["frame_size"])),
            feet=in_texels(table["feet_pixel"]),
            parts=parts,
            clips=clips,
            baked_clips=table.get("baked_clips", []),
            rects=rects,
            mask_rects={index: (part["mask"][0], *part["mask"][1]) for index, part in enumerate(table["parts"]) if part.get("mask") is not None},
            paints={tracks[int(track)]: tuple(map(tuple, paint)) for track, paint in table.get("paints", [])},
            pages=pages,
            tweens=tweens,
            placement=placement,
            bilinear=table.get("rotation_filter") == "Bilinear",
            frame_opacity=frame_opacity,
            row_looping={row: clip["looping"] for row, clip in table.get("clips", {}).items()
                         if clip.get("looping") is not None},
            realize=realize,
            landmarks={row: [{name: in_texels(at) for name, at in frame.items()} for frame in frames]
                       for row, frames in table.get("landmarks", {}).items()},
            texel_scale=texel_scale,
            track_parents=track_parents,
            gait_cycle_px=table.get("gait_cycle_px", {}),
            pose_tracks=frozenset(names),
            head_tracks=frozenset(table.get("head_tracks", [])),
            track_geometry={
                row: {track: [None if g is None else (in_texels(g[0]), in_texels(g[1])) for g in frames]
                      for track, frames in row_tracks.items()}
                for row, row_tracks in table.get("track_geometry", {}).items()
            },
        )

    def draw_frame(
        self,
        canvas: Image.Image,
        row: str,
        index: int,
        feet_at: Tuple[float, float],
        flip: bool = False,
        draws: Optional[Sequence[PartDraw]] = None,
        mirror_x: Optional[float] = None,
    ) -> None:
        """Draw frame ``index`` of ``row`` onto ``canvas`` with the feet at
        ``feet_at`` (canvas pixels), unclipped by the frame. ``flip`` mirrors
        the body about the column ``mirror_x`` (a pixel edge; the feet when
        ``None``), as the runtime mirrors about the root's origin — the feet for
        an NPC, the quad's centre for a centre-anchored player."""
        layer = canvas if not flip else Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        # Mirroring about the column `m` (a pixel EDGE) sends pixel `i` to
        # `2 m - 1 - i`; drawn unflipped at `fx` then transposed, the feet land
        # at `width - fx`, so `fx = width - (2 m - feet)`.
        axis = feet_at[0] if mirror_x is None else mirror_x
        fx = feet_at[0] if not flip else canvas.width - (2.0 * axis - feet_at[0])
        self._paint_draws(
            layer,
            self.clips[row][1][index] if draws is None else draws,
            (fx, feet_at[1]),
            self.opacity_of(row, index),
        )
        if flip:
            canvas.alpha_composite(layer.transpose(Image.FLIP_LEFT_RIGHT))

    def opacity_of(self, row: str, index: int) -> float:
        """Frame ``index`` of ``row``'s opacity (``frame_opacity``)."""
        faded = self.frame_opacity.get(row)
        return 1.0 if not faded else faded[min(index, len(faded) - 1)]

    # -- recomposition -----------------------------------------------------------
    def part_image(self, index: int) -> Image.Image:
        """Part ``index`` as the published atlas holds it."""
        if not self.rects:
            return self.parts[index].image
        page, x, y, w, h = self.rects[index]
        return self.pages[page].crop((x, y, x + w, y + h))

    def recompose(self, row: str, index: int) -> Image.Image:
        """Frame ``index`` of ``row`` drawn from the published parts, at the
        published frame size."""
        canvas = Image.new("RGBA", self.frame_size, (0, 0, 0, 0))
        self._paint_draws(canvas, self.clips[row][1][index], self.feet, self.opacity_of(row, index))
        return canvas

    def _paint_draws(self, canvas: Image.Image, draws: Sequence[PartDraw], feet_at, opacity: float = 1.0) -> None:
        """``draws`` painted in order with the feet at ``feet_at``; a frame
        ``opacity`` below 1 fades their composite as one picture, the way
        ``rigdoc.faded_canvas`` does."""
        layer = canvas if opacity >= 1.0 else Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        for d in draws:
            self._paint_draw(layer, d, (d.at[0] + feet_at[0], d.at[1] + feet_at[1]))
        if layer is not canvas:
            layer.putalpha(layer.getchannel("A").point(lambda value: int(value * opacity)))
            canvas.alpha_composite(layer)

    def _paint_draw(self, canvas: Image.Image, d: PartDraw, at: Tuple[float, float]) -> None:
        image = _tinted(self.part_image(d.part), d.tint)
        pivot = self.parts[d.part].pivot
        if self.placement == PLACEMENT_SNAPPED:
            assert d.scale == (1.0, 1.0), "a snapped draw is never scaled"
            _snapped_blit(canvas, image, pivot, at, math.degrees(d.rotation), d.opacity, self.bilinear)
            return
        px, py = at
        if d.rotation == 0.0 and d.scale == (1.0, 1.0):
            ox, oy = px - pivot[0], py - pivot[1]
            if abs(ox - round(ox)) < 1e-6 and abs(oy - round(oy)) < 1e-6:
                canvas.alpha_composite(_faded(image, d.opacity), (round(ox), round(oy)))
                return
        # A part pixel p lands at at + R S (p - pivot), R turning clockwise
        # (+y down). PIL asks the inverse, in continuous coordinates:
        # p = pivot + S^-1 R^T (q - at). Resampled premultiplied, so the
        # colour under a transparent texel cannot bleed into the edge.
        c, s = math.cos(d.rotation), math.sin(d.rotation)
        kx, ky = 1.0 / d.scale[0], 1.0 / d.scale[1]
        a, b = kx * c, kx * s
        e, f = -ky * s, ky * c
        # Only the part's own box of the canvas is resampled: the same sample
        # points as a whole-canvas transform (the box is a whole-pixel shift
        # of the output), at a fraction of the cost. Measured against the
        # whole-canvas transform on 56 frames of three characters: 53 the same
        # bytes, 3 with three channel values one level apart (float rounding
        # of the shifted offsets).
        corners = [
            (px + d.scale[0] * (c * (x - pivot[0])) - d.scale[1] * (s * (y - pivot[1])),
             py + d.scale[0] * (s * (x - pivot[0])) + d.scale[1] * (c * (y - pivot[1])))
            for x in (0, image.width) for y in (0, image.height)
        ]
        # The bicubic kernel reaches 2 texels past the raster: 2 x scale pixels.
        reach = 3 + 2 * math.ceil(max(abs(d.scale[0]), abs(d.scale[1])))
        x0 = max(0, math.floor(min(x for x, _ in corners)) - reach)
        y0 = max(0, math.floor(min(y for _, y in corners)) - reach)
        x1 = min(canvas.width, math.ceil(max(x for x, _ in corners)) + reach)
        y1 = min(canvas.height, math.ceil(max(y for _, y in corners)) + reach)
        if x1 <= x0 or y1 <= y0:
            return
        # An affine transform takes one sample per output pixel. Filter the
        # dense raster after rotation so that thin lines survive the reduction.
        samples = min(4, max(1, int(round(min(abs(kx), abs(ky))))))
        size = (x1 - x0, y1 - y0)
        layer = image.convert("RGBa").transform(
            (size[0] * samples, size[1] * samples),
            Image.Transform.AFFINE,
            (a / samples, b / samples, pivot[0] - a * (px - x0) - b * (py - y0),
             e / samples, f / samples, pivot[1] - e * (px - x0) - f * (py - y0)),
            resample=Image.Resampling.BICUBIC,
        )
        if samples > 1:
            layer = layer.resize(size, Image.Resampling.BICUBIC)
        canvas.alpha_composite(_faded(layer.convert("RGBA"), d.opacity), (x0, y0))


def _tinted(image: Image.Image, tint) -> Image.Image:
    """``image`` with its colour multiplied by ``tint`` per channel, as the
    game's sprite colour multiplies a raw (sRGB) part page."""
    if tuple(tint) == (1.0, 1.0, 1.0):
        return image
    r, g, b, a = image.split()
    channels = [c.point(lambda v, k=k: min(255, int(round(v * k)))) for c, k in zip((r, g, b), tint)]
    return Image.merge("RGBA", (*channels, a))


def _faded(image: Image.Image, opacity: float) -> Image.Image:
    """``image`` with its alpha scaled by ``opacity``, as ``blit_rotated`` fades."""
    if opacity >= 1.0:
        return image
    faded = image.copy()
    faded.putalpha(image.getchannel("A").point(lambda value: int(value * opacity)))
    return faded


def wrong_pixels(
    reference: Image.Image, candidate: Image.Image, threshold: int = 64, radius: int = 1, edge: int = 0
):
    """Boolean mask of the frame's drawn pixels (drawn in either image) that the
    other image does not reproduce: no pixel within ``radius`` of it differs by
    ``threshold`` or less in every premultiplied RGBA channel. Both directions
    are counted.

    The radius is there because a part is resampled on its own, not with the
    whole frame, so an anti-aliased edge can fall one pixel over. A misplaced
    or missing part moves more than one pixel and is still counted.
    """
    import numpy as np

    def premultiplied(image: Image.Image):
        # uint16 holds 255 * 255; the quotient fits int16, which the
        # differences below need.
        array = np.asarray(image if image.mode == "RGBA" else image.convert("RGBA"))
        alpha = array[..., 3:4].astype(np.uint16)
        out = np.empty(array.shape, dtype=np.int16)
        out[..., :3] = array[..., :3].astype(np.uint16) * alpha // 255
        out[..., 3] = array[..., 3]
        return out

    def unmatched(a, b, center_wrong):
        """Pixels of ``a`` with no close match in ``b`` within the radius.

        The center comparison already matches most pixels of a valid replay.
        Look at neighbours only for the remaining pixels. A dense mismatch
        uses windows instead of large coordinate arrays.
        """
        h, w = a.shape[:2]
        count = int(center_wrong.sum())
        if not count:
            return center_wrong
        pad = np.pad(b, ((radius, radius), (radius, radius), (0, 0)))
        offsets = [(oy, ox) for oy in range(2 * radius + 1) for ox in range(2 * radius + 1)
                   if (oy, ox) != (radius, radius)]
        if count * 4 <= h * w:
            ys, xs = center_wrong.nonzero()
            values = a[ys, xs]
            for oy, ox in offsets:
                if not len(ys):
                    break
                keep = np.abs(values - pad[ys + oy, xs + ox]).max(axis=-1) > threshold
                ys, xs, values = ys[keep], xs[keep], values[keep]
            wrong = np.zeros((h, w), dtype=bool)
            wrong[ys, xs] = True
            return wrong
        wrong = center_wrong.copy()
        for oy, ox in offsets:
            window = pad[oy : oy + h, ox : ox + w]
            wrong &= np.abs(a - window).max(axis=-1) > threshold
            if not wrong.any():
                break
        return wrong

    # Measured over the box of what either image draws, grown by the radius:
    # outside it both are transparent (premultiplied to nothing), exactly as
    # the padding of the whole frame is. A body fills a small part of a large
    # frame, and the whole frame took most of a publish (Wolfenstein's 924 px
    # frames, 2026-10-19).
    w, h = reference.size
    wrong = np.zeros((h, w), dtype=bool)
    drawn = np.zeros((h, w), dtype=bool)
    boxes = [b for b in (reference.getchannel("A").getbbox(), candidate.getchannel("A").getbbox()) if b is not None]
    if boxes:
        x0 = max(0, min(b[0] for b in boxes) - radius)
        y0 = max(0, min(b[1] for b in boxes) - radius)
        x1 = min(w, max(b[2] for b in boxes) + radius)
        y1 = min(h, max(b[3] for b in boxes) + radius)
        ref, cand = premultiplied(reference.crop((x0, y0, x1, y1))), premultiplied(candidate.crop((x0, y0, x1, y1)))
        drawn[y0:y1, x0:x1] = (ref[..., 3] > 0) | (cand[..., 3] > 0)
        center_wrong = np.abs(ref - cand).max(axis=-1) > threshold
        if radius == 0 or not center_wrong.any():
            wrong[y0:y1, x0:x1] = center_wrong
        else:
            wrong[y0:y1, x0:x1] = unmatched(ref, cand, center_wrong) | unmatched(cand, ref, center_wrong)
    if edge:
        # A band at the frame's border is not measured (`EDGE_BAND`).
        inner = np.zeros(drawn.shape, dtype=bool)
        inner[edge:-edge, edge:-edge] = True
        drawn &= inner
    return wrong & drawn, drawn


def parity(
    reference: Image.Image, candidate: Image.Image, threshold: int = 64, radius: int = 1, edge: int = 0
) -> float:
    """Fraction of the frame's drawn pixels that are ``wrong_pixels``."""
    wrong, drawn = wrong_pixels(reference, candidate, threshold, radius, edge)
    return float(wrong.sum()) / max(1, int(drawn.sum()))


def largest_wrong_blob(
    reference: Image.Image, candidate: Image.Image, threshold: int = 64, radius: int = 1, edge: int = 0
) -> int:
    """Pixels in the largest 8-connected run of ``wrong_pixels``.

    ⛔ ``parity`` ALONE PASSES A MISSING EFFECT. Dropping one whole effect layer
    from a Mary-O transition frame moved ``parity`` by 1.43% on the median frame
    (measured 2026-10-02), under the old 2.5% bound and beside the anti-aliasing
    noise it is meant to forgive. Noise is scattered single pixels along edges;
    a missing star, orb or limb is one connected blob. This sees the blob.
    """
    wrong, _drawn = wrong_pixels(reference, candidate, threshold, radius, edge)
    return _largest_blob(wrong)


def replay_measure(
    reference: Image.Image, candidate: Image.Image, threshold: int = 64, radius: int = 1, edge: int = 0
) -> Tuple[float, int]:
    """``(parity, largest_wrong_blob)`` of one comparison, from one mask."""
    wrong, drawn = wrong_pixels(reference, candidate, threshold, radius, edge)
    return float(wrong.sum()) / max(1, int(drawn.sum())), _largest_blob(wrong)


def _largest_blob(wrong) -> int:
    """Pixels in the largest 8-connected run of the mask ``wrong``."""
    h, w = wrong.shape
    seen = set()
    largest = 0
    for y, x in zip(*wrong.nonzero()):
        if (y, x) in seen:
            continue
        size, stack = 0, [(int(y), int(x))]
        seen.add((int(y), int(x)))
        while stack:
            cy, cx = stack.pop()
            size += 1
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < h and 0 <= nx < w and wrong[ny, nx] and (ny, nx) not in seen:
                        seen.add((ny, nx))
                        stack.append((ny, nx))
        largest = max(largest, size)
    return largest


# -- rig documents ---------------------------------------------------------------
#
# A character drawn by a ``RigDocument`` (``rigdoc``) already paints its frames
# as rigid parts: every sprite part is ONE raster, placed by ``blit_rotated`` at
# its bone's origin, turned by the bone's angle. So its flipbook is that call,
# recorded during the real render: the same raster, the same pivot, the same
# place, the same angle. Nothing is reconstructed.
#
# What a character composes AROUND its rig (effect layers, a body laid onto
# another canvas) goes through ``rigdoc.composite_layer`` and
# ``rigdoc.composite_canvas``, and is recorded the same way: an effect layer is
# an overlay draw, in paint order with the parts.
#
# ⭐ ONE PLACEMENT RULE. ``blit_rotated`` lands a raster on whole pixels: it
# rounds the pivot inside the raster and the world point it lands on, and turns
# the raster about that whole-pixel pivot. A flipbook published with the
# fractional pivot and point drew every frame up to 2.6% off the baked one
# (measured on Mary-O, 2026-10-02). So a rig flipbook publishes the ROUNDED
# pivot and point (``placement == "snapped"``), and recomposition turns a part
# the way ``blit_rotated`` does. The baked frame and the recomposed frame are
# then the same picture, and ``build_rig_flipbook`` refuses one that is not.
#
# ⭐ A SUPERSAMPLED RIG IS CONTINUOUS. It paints at 4x and reduces the frame
# once (``rigdoc.downsampled_canvas``), so its parts land between frame pixels.
# The reduction is a seam: each part is reduced on its own and placed exactly
# (``placement == "continuous"``). The replay then differs from the render by
# resampling alone, a few levels on an edge, and is held to that
# (``CONTINUOUS_REPLAY_TOLERANCE``). A mirrored frame (``rigdoc.mirrored_canvas``)
# and a frame faded as one picture (``rigdoc.faded_canvas``) are seams too.


@dataclass
class PaintedPart:
    sprite: Image.Image
    pivot: Tuple[float, float]
    world: Tuple[float, float]
    degrees: float
    opacity: float
    name: str
    #: -1 when the part is drawn mirrored about its pivot (a mirrored frame).
    scale_x: float = 1.0
    #: A squash about its pivot (``blit_rotated(scale_y=)``): the sprite is
    #: stored unsquashed and the draw carries it.
    scale_y: float = 1.0
    #: Placed by ``blit_rotated``'s whole-pixel rule on the frame it returns.
    #: ``False`` once reduced from a supersampled canvas: its place is exact
    #: and fractional.
    exact: bool = True
    #: The opacity of the frame it is part of (``rigdoc.faded_canvas``).
    group: float = 1.0
    #: The filter it was turned with (``rigdoc.rotation_resample``).
    bilinear: bool = False
    #: A raster the painter put on the canvas grid as it is (a procedural
    #: shape, an effect layer): never turned, its top left at a whole canvas
    #: pixel. A supersampled canvas reduces it on the frame's own grid.
    grid: bool = False
    bound: bool = False
    parent: Optional[str] = None
    on_head: bool = False
    joined: bool = False
    resample_local: bool = False
    paint: Optional[Callable] = None
    family: frozenset = frozenset()


@dataclass
class PaintedOverlay:
    image: Image.Image
    dest: Tuple[int, int]
    name: str
    group: float = 1.0
    #: Drawn enlarged this many times (``rigdoc.composite_scaled_layer``).
    scale: int = 1


class PaintRecord:
    """Paint operations per canvas, in paint order. A canvas composited onto
    another brings its operations with it, so the frame a render returns holds
    the whole frame."""

    def __init__(self) -> None:
        self._ops: Dict[int, Tuple[Image.Image, list]] = {}
        #: Shapes recorded from a procedural painter, numbering their tracks.
        self.shapes = 0
        #: Rigid runs composited (``_rigid_runs``), by the rasters they join.
        self._joined: Dict[tuple, Tuple[Image.Image, Image.Image, Image.Image, Tuple[float, float]]] = {}

    def _list(self, canvas: Image.Image) -> list:
        entry = self._ops.get(id(canvas))
        if entry is None or entry[0] is not canvas:
            entry = (canvas, [])
            self._ops[id(canvas)] = entry
        return entry[1]

    def ops_for(self, frame: Image.Image) -> Optional[list]:
        entry = self._ops.get(id(frame))
        if entry is None or entry[0] is not frame:
            return None
        return list(entry[1])

    def joined(self, a: "PaintedPart", b: "PaintedPart") -> Tuple[Image.Image, Tuple[float, float]]:
        """``b`` pasted over ``a`` with their whole-pixel pivots on one point:
        one raster and its pivot."""
        pa = (round(a.pivot[0]), round(a.pivot[1]))
        pb = (round(b.pivot[0]), round(b.pivot[1]))
        key = (id(a.sprite), id(b.sprite), pa, pb)
        entry = self._joined.get(key)
        if entry is None or entry[0] is not a.sprite or entry[1] is not b.sprite:
            bx, by = pa[0] - pb[0], pa[1] - pb[1]
            x0, y0 = min(0, bx), min(0, by)
            x1 = max(a.sprite.width, bx + b.sprite.width)
            y1 = max(a.sprite.height, by + b.sprite.height)
            image = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
            image.alpha_composite(a.sprite.convert("RGBA"), (-x0, -y0))
            image.alpha_composite(b.sprite.convert("RGBA"), (bx - x0, by - y0))
            entry = (a.sprite, b.sprite, image, (float(pa[0] - x0), float(pa[1] - y0)))
            self._joined[key] = entry
        return entry[2], entry[3]


def _bound_tracks(ops):
    tracks = set()
    for op in ops:
        if isinstance(op, PaintedPart) and op.bound:
            tracks.add(op.name)
            if op.parent is not None:
                tracks.add(op.parent)
    return tracks


def _joined_paint(a, b, image: Image.Image) -> dict:
    """The paint of ``b`` pasted over ``a`` (``PaintRecord.joined``)."""
    if a.paint is None and b.paint is None:
        return {}
    bx, by = (round(p) - round(q) for p, q in zip(a.pivot, b.pivot))
    x0, y0 = min(0, bx), min(0, by)
    return {"paint": recolour.stacked(a.paint, b.paint, b.sprite, image.size, (-x0, -y0), (bx - x0, by - y0)),
            "family": a.family | b.family}


def _rigid_runs(ops: list, record: "PaintRecord", pose_tracks: frozenset[str]) -> list:
    """``ops`` of a supersampled canvas with each run of consecutive parts
    placed alike (the same whole-pixel point, turn, squash and frame opacity,
    opaque) joined into one part.

    Pieces a rig paints on one bone (a coat, its trim, its overlay) land on one
    point at one angle. On the supersampled canvas their pivots are whole
    pixels, so pasted together there they are one raster turned once, and
    reduced once, as the frame itself is. After the reduction the same pieces
    sit at half texels of each other and cannot be pasted exactly
    (Fukuzawa, 2026-11-18)."""

    bound = _bound_tracks(ops)

    def key(op):
        if (not isinstance(op, PaintedPart) or op.name in bound or op.grid
                or not op.exact or op.scale_x != 1.0 or op.opacity != 1.0):
            return None
        return (round(op.world[0]), round(op.world[1]), op.degrees, op.scale_y, op.group, op.bilinear, op.resample_local, op.on_head)

    out: list = []
    last_key = None
    for op in ops:
        k = key(op)
        if k is not None and k == last_key:
            last = out[-1]
            if last.name not in pose_tracks or op.name not in pose_tracks:
                sprite, pivot = record.joined(last, op)
                name = f"{last.name}+{op.name}"
                if last.name in pose_tracks:
                    name = last.name
                elif op.name in pose_tracks:
                    name = op.name
                out[-1] = replace(last, sprite=sprite, pivot=pivot, name=name, joined=True, **_joined_paint(last, op, sprite))
                continue
        out.append(op)
        last_key = k
    return out


class _PartReductions:
    """Reuse reduced raster pixels during one flipbook recording."""

    _payload_limit = 2 * 1024 * 1024
    _unchanging_limit = 1024

    def __init__(self, detail=1) -> None:
        self.detail = detail
        self._entries = OrderedDict()
        #: The reductions of pictures that their painter never changes (``unchanging``).
        self._unchanging = OrderedDict()
        self._payload_bytes = 0
        self.requests = 0
        self.hits = 0

    def raster(self, sprite, factor, reduce, resample, phase):
        self.requests += 1
        if getattr(sprite, "unchanging", False):
            # Known by its identity: no need to read its pixels.
            key = (id(sprite), factor, resample, phase)
            if key not in self._unchanging:
                reduced = _reduce_part(sprite, factor, reduce, phase, min(factor, self.detail))
                reduced[0].unchanging = True
                # An ID is unique only while its image is alive.
                self._unchanging[key] = (sprite, reduced)
                if len(self._unchanging) > self._unchanging_limit:
                    self._unchanging.popitem(last=False)
            else:
                self.hits += 1
                self._unchanging.move_to_end(key)
            return self._unchanging[key][1]
        pixels = sprite.tobytes()
        key = (sprite.mode, sprite.size, factor, resample, phase, hash(pixels))
        entry = self._entries.get(key)
        if entry is not None and zlib.decompress(entry[0]) == pixels:
            self.hits += 1
            self._entries.move_to_end(key)
            return entry[1]

        reduced = _reduce_part(sprite, factor, reduce, phase, min(factor, self.detail))
        source = zlib.compress(pixels, level=1)
        image, _ = reduced
        size = len(source) + image.width * image.height * 4
        if size <= self._payload_limit and entry is None:
            while self._payload_bytes + size > self._payload_limit:
                self._payload_bytes -= self._entries.popitem(last=False)[1][2]
            self._entries[key] = (source, reduced, size)
            self._payload_bytes += size
        return reduced


def _reduce_part(sprite: Image.Image, factor: int, reduce: Callable, phase: Tuple[int, int], detail: int = 1):
    """A supersampled part raster reduced by ``factor`` with ``reduce``, as the
    frame it is painted on is reduced: padded by the filter's reach first, so
    its edge is not cut, then trimmed to what it covers plus ``PART_BORDER``.

    ⛔ A RASTER IS REDUCED IN ITS OWN ORIENTATION. Reducing a mirrored raster as
    the mirror of its twin's reduction (2026-10-04, reverted the same day) moved
    the 4x sampling phase: Jeff Hinter's thin translucent armour strands came out
    70 alpha levels denser than the frame and the publish refused it. Raster
    dedup must prove equivalence under replay; this could not.

    ⛔ THE BORDER IS NOT WASTE. A continuous draw lands between pixels and is
    resampled, and a resampler reads past the last texel: PIL repeats the edge,
    the GPU reads the atlas neighbour. Trimmed to its alpha box, a part's
    half-covered edge row was smeared outward — the robot's sole drawn at
    alpha 82 where the render has 10 (a blob of 11, 2026-10-03)."""
    reach = 3 * factor
    w = math.ceil((sprite.width + phase[0]) / factor) * factor + 2 * reach
    h = math.ceil((sprite.height + phase[1]) / factor) * factor + 2 * reach
    padded = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    padded.alpha_composite(sprite, (reach + phase[0], reach + phase[1]))
    small = reduce(padded, (w // factor * detail, h // factor * detail))
    x0, y0, x1, y1 = small.getchannel("A").getbbox() or (0, 0, 1, 1)
    trim = (max(0, x0 - PART_BORDER), max(0, y0 - PART_BORDER), min(small.width, x1 + PART_BORDER), min(small.height, y1 + PART_BORDER))
    return small.crop(trim), trim[:2]


#: The most a premultiplied channel may move where a part's reduced edge is
#: stacked on another's (``_on_frame_grid``): half the replay tolerance.
STACKED_EDGE_LEVELS = 32


def _on_frame_grid(ops: list, factor: int, reduce: Callable) -> list:
    """The ops of a supersampled canvas, each ``grid`` raster padded so its top
    left is a whole frame pixel, and every run of grid rasters whose reduced
    edges would stack wrongly merged into one.

    Aligned, a raster reduces on the frame's own grid and lands on whole frame
    pixels: alone, it is the frame's own reduction, not a resample of one.

    ⛔ TWO EDGES REDUCED APART DO NOT STACK AS ONE. A boot and its sole share
    a bottom edge; each reduced alone is half covered there, and one half over
    another is three quarters: vera_ruin's sole drawn at alpha 200 where the
    render has 65 (a blob of 10, 2026-10-03). So each raster is checked where
    it lands: the canvas reduced with it, against the reduced rasters stacked.
    Where they differ by more than ``STACKED_EDGE_LEVELS``, it is merged with
    the rasters before it, nearest first, one paint-order run at a time, until
    they agree."""
    import numpy as np

    reach = 3 * factor

    def aligned(op):
        if isinstance(op, PaintedOverlay):
            # An effect layer on the supersampled canvas is a raster at its
            # corner: checked and reduced as one.
            assert op.scale == 1, "a scaled layer on a supersampled canvas"
            op = PaintedPart(
                op.image, (0.0, 0.0), (float(op.dest[0]), float(op.dest[1])), 0.0, 1.0, op.name, group=op.group, grid=True
            )
        if not (isinstance(op, PaintedPart) and op.grid):
            return op
        x, y = int(op.world[0]), int(op.world[1])
        ax, ay = x % factor, y % factor
        if not (ax or ay):
            return op
        sprite = Image.new("RGBA", (op.sprite.width + ax, op.sprite.height + ay), (0, 0, 0, 0))
        sprite.paste(op.sprite, (ax, ay))
        return replace(op, sprite=sprite, world=(float(x - ax), float(y - ay)))

    def box(op):
        x, y = int(op.world[0]), int(op.world[1])
        return (x, y, x + op.sprite.width, y + op.sprite.height)

    def meets(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    def premultiplied(image):
        array = np.asarray(image, dtype=np.int32)
        return np.concatenate([array[..., :3] * array[..., 3:4] // 255, array[..., 3:4]], axis=-1)

    reductions: Dict[int, Tuple[Any, Image.Image, Tuple[int, int]]] = {}

    def reduced_alone(op):
        """``op`` reduced on its own on the frame grid, and the frame pixel of
        its top left. Inside the reach a reduction sees only its own texels,
        so a cut of this is the op reduced inside any region."""
        entry = reductions.get(id(op))
        if entry is None or entry[0] is not op:
            x, y = int(op.world[0]), int(op.world[1])
            padded = Image.new(
                "RGBA",
                (-(-op.sprite.width // factor) * factor + 2 * reach, -(-op.sprite.height // factor) * factor + 2 * reach),
                (0, 0, 0, 0),
            )
            padded.alpha_composite(op.sprite, (reach, reach))
            small = reduce(padded, (padded.width // factor, padded.height // factor))
            entry = (op, small, ((x - reach) // factor, (y - reach) // factor))
            reductions[id(op)] = entry
        return entry[1], entry[2]

    def stack(canvas, image, dest):
        """``image`` composited with its top left at ``dest``, cut to ``canvas``."""
        dx, dy = dest
        canvas.alpha_composite(image, (max(0, dx), max(0, dy)), (max(0, -dx), max(0, -dy)))

    def disagreement(run):
        """Most a channel moves, inside the last raster's box, between the
        canvas reduced whole and its rasters reduced apart and stacked."""
        last = box(run[-1])
        x0 = last[0] // factor * factor - reach
        y0 = last[1] // factor * factor - reach
        x1 = -(-last[2] // factor) * factor + reach
        y1 = -(-last[3] // factor) * factor + reach
        region = (x0, y0, x1, y1)
        if not any(meets(box(op), region) for op in run[:-1]):
            # Alone where it lands: it reduces as the frame does there.
            return 0
        small = ((x1 - x0) // factor, (y1 - y0) // factor)
        whole = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        apart = Image.new("RGBA", small, (0, 0, 0, 0))
        for op in run:
            if not meets(box(op), region):
                continue
            stack(whole, op.sprite, (int(op.world[0]) - x0, int(op.world[1]) - y0))
            image, (sx, sy) = reduced_alone(op)
            stack(apart, image, (sx - x0 // factor, sy - y0 // factor))
        inner = (slice(3, small[1] - 3), slice(3, small[0] - 3))
        return int(np.abs(premultiplied(reduce(whole, small))[inner] - premultiplied(apart)[inner]).max(initial=0))

    def merged(run):
        x0 = min(box(op)[0] for op in run)
        y0 = min(box(op)[1] for op in run)
        canvas = Image.new("RGBA", (max(box(op)[2] for op in run) - x0, max(box(op)[3] for op in run) - y0), (0, 0, 0, 0))
        for op in run:
            alone = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            alone.paste(op.sprite, (int(op.world[0]) - x0, int(op.world[1]) - y0))
            canvas.alpha_composite(alone)
        return replace(run[0], sprite=canvas, world=(float(x0), float(y0)))

    out: list = []
    for op in ops:
        op = aligned(op)
        out.append(op)
        if not (isinstance(op, PaintedPart) and op.grid):
            continue
        # The grid rasters painted just before it, back to the first that is not.
        start = len(out) - 1
        while start > 0 and isinstance(out[start - 1], PaintedPart) and out[start - 1].grid:
            start -= 1
        while len(out) - 1 > start and disagreement(out[start:]) > STACKED_EDGE_LEVELS:
            # Within the filter's reach, not only overlapping: abutting strips
            # (a teleport's slices) share an edge too.
            b = box(out[-1])
            here = (b[0] - reach, b[1] - reach, b[2] + reach, b[3] + reach)
            under = [i for i in range(start, len(out) - 1) if meets(box(out[i]), here)]
            if not under:
                break
            out[under[-1] :] = [merged(out[under[-1] :])]
    return out


def _sampled_as_the_frame(ops: list, frame_size: Tuple[int, int], size: Tuple[int, int], resample) -> list:
    """The grid rasters of a canvas resized to ``size`` by a factor that is
    not whole (flying_spaghetti_monster_boss: 3440 to 748, 4.6x; or an
    enlargement).

    No raster can be padded onto a grid the frame repeats, so each is reduced
    over the frame pixels it reaches, sampled where the frame's own reduction
    samples them (PIL's ``box``): alone, it is that region of the frame's
    reduction, and it lands on whole frame pixels. Stacked edges are checked
    and merged as on a whole factor (``_on_frame_grid``)."""
    import numpy as np

    rx, ry = frame_size[0] / size[0], frame_size[1] / size[1]
    # The filter's reach in frame pixels: 3 when reducing; enlarging, 3
    # canvas pixels are 3 / scale frame pixels (a painter may fit a reduced
    # frame up to 1.32x).
    reach_x, reach_y = math.ceil(3 / min(1.0, rx)), math.ceil(3 / min(1.0, ry))

    def as_part(op):
        if isinstance(op, PaintedOverlay):
            assert op.scale == 1, "a scaled layer on a supersampled canvas"
            op = PaintedPart(
                op.image, (0.0, 0.0), (float(op.dest[0]), float(op.dest[1])), 0.0, 1.0, op.name, group=op.group, grid=True
            )
        assert op.grid and op.degrees == 0.0, "a turned part on a canvas resized by a factor that is not whole"
        # As an unmirrored raster at its top left: a part reduced or mirrored
        # before (a frame fitted after its reduction) carries a pivot, and a
        # mirrored one is flipped about it.
        assert abs(op.scale_x) == op.scale_y == 1.0, "a scaled part is drawn at its own scale"
        sprite = op.sprite if op.scale_x > 0 else op.sprite.transpose(Image.FLIP_LEFT_RIGHT)
        x = op.world[0] - (op.pivot[0] if op.scale_x > 0 else op.sprite.width - op.pivot[0])
        y = op.world[1] - op.pivot[1]
        assert abs(x - round(x)) < 1e-6 and abs(y - round(y)) < 1e-6, f"a grid raster off the grid at {(x, y)}"
        return replace(op, sprite=sprite, pivot=(0.0, 0.0), world=(float(round(x)), float(round(y))), scale_x=1.0)

    def box(op):
        x, y = int(op.world[0]), int(op.world[1])
        return (x, y, x + op.sprite.width, y + op.sprite.height)

    def rect(b):
        return (
            max(0, math.floor(b[0] / rx) - reach_x),
            max(0, math.floor(b[1] / ry) - reach_y),
            min(size[0], math.ceil(b[2] / rx) + reach_x),
            min(size[1], math.ceil(b[3] / ry) + reach_y),
        )

    def sample(image, origin, r):
        """``image`` (its top left at canvas pixel ``origin``) reduced over the
        frame pixels ``r``."""
        bx0, by0 = r[0] * rx - origin[0], r[1] * ry - origin[1]
        bx1, by1 = r[2] * rx - origin[0], r[3] * ry - origin[1]
        left, top = max(0, math.ceil(-bx0)), max(0, math.ceil(-by0))
        right, bottom = max(0, math.ceil(bx1 - image.width)), max(0, math.ceil(by1 - image.height))
        if left or top or right or bottom:
            padded = Image.new("RGBA", (image.width + left + right, image.height + top + bottom), (0, 0, 0, 0))
            padded.paste(image, (left, top))
            image = padded
        return image.resize((r[2] - r[0], r[3] - r[1]), resample, box=(bx0 + left, by0 + top, bx1 + left, by1 + top))

    reductions: Dict[int, Tuple[Any, Image.Image, Tuple[int, int]]] = {}

    def reduced_alone(op):
        entry = reductions.get(id(op))
        if entry is None or entry[0] is not op:
            r = rect(box(op))
            entry = (op, sample(op.sprite, box(op)[:2], r), r[:2])
            reductions[id(op)] = entry
        return entry[1], entry[2]

    def meets(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    def premultiplied(image):
        array = np.asarray(image, dtype=np.int32)
        return np.concatenate([array[..., :3] * array[..., 3:4] // 255, array[..., 3:4]], axis=-1)

    def stack(canvas, image, dest):
        dx, dy = dest
        canvas.alpha_composite(image, (max(0, dx), max(0, dy)), (max(0, -dx), max(0, -dy)))

    def disagreement(run):
        r = rect(box(run[-1]))
        x0, y0 = math.floor(r[0] * rx), math.floor(r[1] * ry)
        region = (x0, y0, math.ceil(r[2] * rx), math.ceil(r[3] * ry))
        if not any(meets(box(op), region) for op in run[:-1]):
            return 0
        whole = Image.new("RGBA", (region[2] - x0, region[3] - y0), (0, 0, 0, 0))
        apart = Image.new("RGBA", (r[2] - r[0], r[3] - r[1]), (0, 0, 0, 0))
        for op in run:
            if not meets(box(op), region):
                continue
            stack(whole, op.sprite, (int(op.world[0]) - x0, int(op.world[1]) - y0))
            image, (sx, sy) = reduced_alone(op)
            stack(apart, image, (sx - r[0], sy - r[1]))
        inner = (slice(reach_y, apart.height - reach_y), slice(reach_x, apart.width - reach_x))
        joint = premultiplied(sample(whole, (x0, y0), r))
        return int(np.abs(joint[inner] - premultiplied(apart)[inner]).max(initial=0))

    def merged(run):
        x0, y0 = min(box(op)[0] for op in run), min(box(op)[1] for op in run)
        canvas = Image.new("RGBA", (max(box(op)[2] for op in run) - x0, max(box(op)[3] for op in run) - y0), (0, 0, 0, 0))
        for op in run:
            stack(canvas, op.sprite, (int(op.world[0]) - x0, int(op.world[1]) - y0))
        return replace(run[0], sprite=canvas, world=(float(x0), float(y0)))

    out: list = []
    for op in ops:
        out.append(as_part(op))
        while len(out) > 1 and disagreement(out) > STACKED_EDGE_LEVELS:
            b = box(out[-1])
            here = (b[0] - math.ceil(reach_x * rx), b[1] - math.ceil(reach_y * ry), b[2] + math.ceil(reach_x * rx), b[3] + math.ceil(reach_y * ry))
            under = [i for i in range(len(out) - 1) if meets(box(out[i]), here)]
            if not under:
                break
            out[under[-1] :] = [merged(out[under[-1] :])]
    parts = []
    for op in out:
        small, (sx, sy) = reduced_alone(op)
        x0, y0, x1, y1 = small.getchannel("A").getbbox() or (0, 0, 1, 1)
        trim = (max(0, x0 - PART_BORDER), max(0, y0 - PART_BORDER), min(small.width, x1 + PART_BORDER), min(small.height, y1 + PART_BORDER))
        parts.append(
            replace(op, sprite=small.crop(trim), pivot=(0.0, 0.0), world=(float(sx + trim[0]), float(sy + trim[1])), exact=False)
        )
    return parts


def _bordered(sprite: Image.Image) -> Image.Image:
    """``sprite`` inside ``PART_BORDER`` transparent texels on every side."""
    out = Image.new("RGBA", (sprite.width + 2 * PART_BORDER, sprite.height + 2 * PART_BORDER), (0, 0, 0, 0))
    out.paste(sprite, (PART_BORDER, PART_BORDER))
    return out


#: Transparent texels kept around a continuously placed part: the reach of the
#: offline bicubic resampler (2) covers the GPU's bilinear (1).
PART_BORDER = 2


@contextmanager
def recorded_paint(paint: bool = True, rigid_runs: bool = False, *, reductions: _PartReductions | None = None,
                   pose_tracks: frozenset[str] = frozenset()):
    """Record every paint made through ``rigdoc``'s seams inside the block.
    Yields a ``PaintRecord``.

    With ``rigid_runs`` a supersampled canvas's runs of parts placed alike are
    recorded as one part each (``_rigid_runs``): fewer draws a frame, for a
    clip over ``REALIZE_MAX_DRAWS``.

    With ``paint`` (the default) the calls still paint. Without it the seams
    only record (part-first publication): a part is not turned onto a canvas,
    a canvas is not composited, and a reduced, mirrored or faded frame is a
    blank image of its size that carries its record. Part rasters are still
    reduced, and a procedural painter's shapes still
    paint where they are drawn: they are cheap, and its text ops read them."""
    from dataclasses import replace

    from . import rigdoc

    record = PaintRecord()
    if reductions is None:
        reductions = _PartReductions()
    names = (
        "raster_input_canvas",
        "blit_rotated",
        "composite_layer",
        "composite_scaled_layer",
        "composite_canvas",
        "downsampled_canvas",
        "mirrored_canvas",
        "faded_canvas",
    )
    originals = {name: getattr(rigdoc, name) for name in names}
    raster_inputs: Dict[int, Image.Image] = {}

    def raster_input_canvas(size):
        canvas = originals["raster_input_canvas"](size)
        raster_inputs[id(canvas)] = canvas
        return canvas

    def recording_blit(canvas, sprite, pivot, world_px, delta_deg, opacity=1.0, **kwargs):
        if id(canvas) in raster_inputs:
            return originals["blit_rotated"](canvas, sprite, pivot, world_px, delta_deg, opacity, **kwargs)
        prepared = kwargs.get("prepared")
        record._list(canvas).append(
            PaintedPart(
                sprite,
                (float(pivot[0]), float(pivot[1])),
                (float(world_px[0]), float(world_px[1])),
                float(delta_deg),
                float(opacity),
                str(kwargs.get("part_name") or "part"),
                bilinear=prepared is not None and rigdoc.rotation_resample(prepared) == Image.Resampling.BILINEAR,
                # As the published table writes it (4 places), so the table
                # reads back as recorded.
                scale_x=round(float(kwargs.get("scale_x", 1.0)), 4),
                scale_y=round(float(kwargs.get("scale_y", 1.0)), 4),
                on_head=kwargs.get("on_head", False),
                bound="part_parent" in kwargs,
                parent=kwargs.get("part_parent"),
                resample_local=kwargs.get("resample_local", False),
                paint=kwargs.get("paint"),
                family=kwargs.get("family", frozenset()),
            )
        )
        if paint:
            return originals["blit_rotated"](canvas, sprite, pivot, world_px, delta_deg, opacity, **kwargs)
        return None

    def unique(target, op, bound=()):
        """``op`` named apart from every draw already on ``target``: a track
        is named once a frame, so a second "composited" is "composited2"."""
        names = {draw.name for draw in target}
        if op.name not in names:
            return op
        if op.name in bound or op.name in _bound_tracks(target):
            raise ValueError(f"compositing repeats hierarchy track {op.name!r}")
        count = 2
        while f"{op.name}{count}" in names:
            count += 1
        return replace(op, name=f"{op.name}{count}")

    def recording_layer(canvas, layer, dest=(0, 0), *, name="overlay"):
        if id(canvas) in raster_inputs:
            return originals["composite_layer"](canvas, layer, dest, name=name)
        target = record._list(canvas)
        target.append(unique(target, PaintedOverlay(layer, (int(dest[0]), int(dest[1])), str(name))))
        return originals["composite_layer"](canvas, layer, dest, name=name) if paint else None

    def recording_scaled_layer(canvas, layer, factor, dest=(0, 0), *, name="overlay"):
        if id(canvas) in raster_inputs:
            return originals["composite_scaled_layer"](canvas, layer, factor, dest, name=name)
        target = record._list(canvas)
        target.append(unique(target, PaintedOverlay(layer, (int(dest[0]), int(dest[1])), str(name), scale=int(factor))))
        return originals["composite_scaled_layer"](canvas, layer, factor, dest, name=name) if paint else None

    def recording_canvas(canvas, frame, dest=(0, 0)):
        if id(canvas) in raster_inputs:
            return originals["composite_canvas"](canvas, frame, dest)
        dx, dy = int(dest[0]), int(dest[1])
        ops = record.ops_for(frame)
        target = record._list(canvas)
        if ops is None:
            # Painted by something this record did not see: it is still a
            # picture of the frame, so it rides as one overlay (unless it is
            # blank: a layer nothing painted this frame).
            if frame.getchannel("A").getbbox() is not None:
                target.append(unique(target, PaintedOverlay(frame, (dx, dy), "composited")))
        else:
            bound = _bound_tracks(ops)
            for op in ops:
                if isinstance(op, PaintedPart):
                    target.append(unique(target, replace(op, world=(op.world[0] + dx, op.world[1] + dy)), bound))
                else:
                    target.append(unique(target, replace(op, dest=(op.dest[0] + dx, op.dest[1] + dy))))
        return originals["composite_canvas"](canvas, frame, dest) if paint else None

    def blank(size):
        return rigdoc.clear_canvas(size)

    def recording_downsample(frame, size, resample=None):
        ops = record.ops_for(frame)
        if not paint and ops is None:
            # Nothing on this canvas went through the seams: it was painted
            # directly, so it is reduced as it is.
            return originals["downsampled_canvas"](frame, size, resample)
        out = originals["downsampled_canvas"](frame, size, resample) if paint else blank(size)
        if ops is None:
            return out

        def reduce(image, small):
            return originals["downsampled_canvas"](image, small, resample)

        factor = frame.width // size[0]
        target = record._list(out)
        whole = frame.width == size[0] * factor and frame.height == size[1] * factor
        # A frame resized again (a quality tier of a reduced frame) holds
        # rasters already reduced: they are sampled where this resize samples.
        reduced_before = any(isinstance(op, PaintedPart) and not op.exact for op in ops)
        if not whole or reduced_before:
            assert resample is not None, f"a {frame.size} frame reduced to {size} is not a whole supersample of its parts"
            target.extend(_sampled_as_the_frame(ops, frame.size, size, resample))
            return out
        if rigid_runs:
            ops = _rigid_runs(ops, record, pose_tracks)
        for op in _on_frame_grid(ops, factor, reduce):
            if isinstance(op, PaintedOverlay):
                # An effect layer on the supersampled canvas is reduced as a
                # part placed at its corner.
                assert op.scale == 1, "a scaled layer on a supersampled canvas"
                op = PaintedPart(
                    op.image, (0.0, 0.0), (float(op.dest[0]), float(op.dest[1])), 0.0, 1.0, op.name, group=op.group, grid=True
                )
            assert op.scale_x > 0.0 and op.exact, "a supersampled canvas is reduced once, unmirrored"
            # Where `blit_rotated` put it on the supersampled canvas: the
            # whole-pixel pivot on the whole-pixel point. Unrounded, an edge
            # lands up to a quarter of a frame pixel off at 4x (a blob of 7 on
            # robot v3's `dash_attack~mirrored`[1], 2026-10-03).
            snapped = (float(round(op.pivot[0])), float(round(op.pivot[1])))
            phase = (0, 0)
            if not (op.grid or op.resample_local) and op.degrees == 0.0 and op.scale_x == op.scale_y == 1.0:
                # Keep the rig pivot and sample the raster on the frame grid.
                phase = (
                    int(round(op.world[0]) - snapped[0]) % factor,
                    int(round(op.world[1]) - snapped[1]) % factor,
                )
            sprite, trim = reductions.raster(op.sprite, factor, reduce, resample, phase)
            # Keep samples from the source raster. The pivot is in texels.
            # The draw still uses the original logical frame coordinates.
            detail = min(factor, reductions.detail)
            pivot = tuple((at + 3 * factor + offset) * detail / factor - cut
                          for at, offset, cut in zip(snapped, phase, trim))
            paint_mask = op.paint
            if paint_mask is not None:
                reach = 3 * factor
                wide, high = (math.ceil((side + at) / factor) * factor + 2 * reach for side, at in zip(op.sprite.size, phase))
                paint_mask = recolour.reduced(
                    paint_mask, (wide, high), (reach + phase[0], reach + phase[1]),
                    (wide // factor * detail, high // factor * detail), reduce,
                    (*trim, trim[0] + sprite.width, trim[1] + sprite.height))
            target.append(
                replace(
                    op,
                    sprite=sprite,
                    paint=paint_mask,
                    pivot=pivot,
                    scale_x=op.scale_x / detail,
                    scale_y=op.scale_y / detail,
                    world=(round(op.world[0]) / factor, round(op.world[1]) / factor),
                    exact=False,
                )
            )
        return out

    def recording_mirror(frame):
        ops = record.ops_for(frame)
        out = originals["mirrored_canvas"](frame) if paint or ops is None else blank(frame.size)
        if ops is None:
            return out
        width = frame.width
        target = record._list(out)
        for op in ops:
            if isinstance(op, PaintedPart):
                # Mirrored about the frame's centre: the pivot lands at
                # `width - x` (pixel edges), the part turns the other way,
                # mirrored about its own pivot.
                assert not op.exact, "a whole-pixel part is not mirrored (no rig needs it yet)"
                target.append(
                    replace(op, world=(width - op.world[0], op.world[1]), degrees=-op.degrees, scale_x=-op.scale_x)
                )
            else:
                image = op.image.transpose(Image.FLIP_LEFT_RIGHT)
                target.append(replace(op, image=image, dest=(width - op.dest[0] - image.width * op.scale, op.dest[1])))
        return out

    def recording_fade(frame, opacity):
        ops = record.ops_for(frame)
        out = originals["faded_canvas"](frame, opacity) if paint or ops is None else blank(frame.size)
        if ops is None:
            return out
        target = record._list(out)
        for op in ops:
            target.append(replace(op, group=op.group * float(opacity)))
        return out

    from ..core import draw as core_draw

    def cut_out(ops, image, hole):
        """``hole`` (an L mask of ``image``) cut out of every shape on it."""
        cut_ops = []
        for index, op in enumerate(ops):
            if isinstance(op, PaintedOverlay):
                # A layer composited as it is (a turned card) is cut the same way.
                assert op.scale == 1, "an eraser over an enlarged layer"
                raster, (x0, y0) = op.image, (int(op.dest[0]), int(op.dest[1]))
            else:
                raster = op.sprite
                x0, y0 = int(op.world[0] - op.pivot[0]), int(op.world[1] - op.pivot[1])
            cut = hole.crop((x0, y0, x0 + raster.width, y0 + raster.height))
            if cut.getbbox() is None:
                continue
            assert isinstance(op, PaintedOverlay) or (op.exact and op.degrees == 0.0 and op.scale_x == 1.0), (
                "an eraser over a turned part"
            )
            raster = raster.copy()
            raster.putalpha(Image.composite(Image.new("L", raster.size, 0), raster.getchannel("A"), cut))
            ops[index] = replace(op, image=raster) if isinstance(op, PaintedOverlay) else replace(op, sprite=raster)
            cut_ops.append(index)
        if len(cut_ops) > 1:
            # ⛔ The shapes a hole cuts now share its edge. Reduced one by
            # one and stacked, that edge's partial alpha compounds (two
            # 50% edges make 75%): the hole fills in. Measured on
            # hypatia_prime's phone, a 14-pixel blob. They become one
            # shape, every op from the first cut to the last, in order.
            first, last = cut_ops[0], cut_ops[-1]
            run = ops[first : last + 1]
            if any(not isinstance(op, PaintedOverlay) and not (op.exact and op.degrees == 0.0) for op in run):
                # A turned part between them keeps its own place; the conflict
                # check after the reduction still sees their edges.
                return
            merged = Image.new("RGBA", image.size, (0, 0, 0, 0))
            for op in run:
                if isinstance(op, PaintedOverlay):
                    raster, place = op.image, (int(op.dest[0]), int(op.dest[1]))
                else:
                    raster, place = op.sprite, (int(op.world[0] - op.pivot[0]), int(op.world[1] - op.pivot[1]))
                layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
                layer.paste(raster, place)
                merged.alpha_composite(layer)
            box = merged.getbbox()
            assert len({op.group for op in run}) == 1, "merging draws of different frame opacities"
            ops[first : last + 1] = (
                []
                if box is None
                else [
                    PaintedPart(
                        merged.crop(box), (0.0, 0.0), (float(box[0]), float(box[1])), 0.0, 1.0, run[0].name,
                        group=run[0].group, grid=True,
                    )
                ]
            )

    def recording_shape(image, name, args, kwargs, erases, painted=None, before=None):
        """One ink op of a procedural painter (``blending_draw``): the shape it
        painted, as a part at its box on the supersampled canvas. An op that
        ERASES (an alpha-0 ink drawn directly) cuts its coverage out of every
        shape already on the canvas, which is exactly what it did to them.

        An op drawn straight through (``text``) REPLACES what it covers, at
        any alpha: its stroke may be clear, its fill translucent. Given the
        canvas ``before`` it, the pixels it changed are cut out of every shape
        and are the new shape, as they now are."""
        # What is painted on a piece's canvas is cut out as one raster, and
        # recorded where that raster is placed.
        if id(image) in raster_inputs or getattr(image, "is_piece_canvas", False):
            return
        ops = record._list(image)
        core_draw.SHAPE_RECORDER = None
        try:
            if before is not None:
                import numpy as np

                changed = (np.asarray(before) != np.asarray(image)).any(axis=-1)
                hole = Image.fromarray(changed.astype(np.uint8) * 255)
                cut_out(ops, image, hole)
                painted = Image.new("RGBA", image.size, (0, 0, 0, 0))
                painted.paste(image, (0, 0), hole)
            elif erases:
                def clear(ink):
                    return isinstance(ink, (tuple, list)) and len(ink) >= 4 and int(ink[3]) == 0

                def as_mask(ink):
                    return (255, 255, 255, 255) if clear(ink) else (0, 0, 0, 0)

                masked_args = list(args)
                if len(masked_args) > 1 and name in core_draw._BlendingDraw._POS_FILL:
                    masked_args[1] = as_mask(masked_args[1])
                masked_kwargs = {k: (as_mask(v) if k in ("fill", "outline") else v) for k, v in kwargs.items()}
                coverage = Image.new("RGBA", image.size, (0, 0, 0, 0))
                getattr(core_draw._BlendingDraw(coverage), name)(*masked_args, **masked_kwargs)
                cut_out(ops, image, coverage.getchannel("A"))
            if painted is None:
                painted = Image.new("RGBA", image.size, (0, 0, 0, 0))
                getattr(core_draw._BlendingDraw(painted), name)(*args, **kwargs)
        finally:
            core_draw.SHAPE_RECORDER = recording_shape
        box = painted.getbbox()
        if box is not None:
            record.shapes += 1
            ops.append(
                PaintedPart(
                    painted.crop(box), (0.0, 0.0), (float(box[0]), float(box[1])), 0.0, 1.0, f"shape{record.shapes}", grid=True
                )
            )

    recorders = {
        "raster_input_canvas": raster_input_canvas,
        "blit_rotated": recording_blit,
        "composite_layer": recording_layer,
        "composite_scaled_layer": recording_scaled_layer,
        "composite_canvas": recording_canvas,
        "downsampled_canvas": recording_downsample,
        "mirrored_canvas": recording_mirror,
        "faded_canvas": recording_fade,
    }
    # A target that imported a seam by name (`from .rigdoc import
    # faded_canvas`) calls it through its own binding, which must be the
    # recorder too: painted, the frame it returned rode as one whole-frame
    # overlay (the spectral wolf's and the pirates' mirrored rows); recorded
    # only, it came back blank.
    bindings = _seam_bindings(originals)
    for name, fn in recorders.items():
        setattr(rigdoc, name, fn)
    for module, name in bindings:
        setattr(module, name, recorders[name])
    core_draw.SHAPE_RECORDER = recording_shape
    was_painting = rigdoc.PAINTING
    rigdoc.PAINTING = paint
    try:
        yield record
    finally:
        rigdoc.PAINTING = was_painting
        core_draw.SHAPE_RECORDER = None
        for name, fn in originals.items():
            setattr(rigdoc, name, fn)
        for module, name in bindings:
            setattr(module, name, originals[name])


_SEAM_BINDINGS: Dict[str, object] = {"modules": -1, "bindings": []}


def _seam_bindings(originals: Dict[str, Callable]) -> List[Tuple[object, str]]:
    """Every renderer module (but ``rigdoc``) holding a rigdoc seam under its
    own name, rescanned when a module has been imported since."""
    import sys

    if _SEAM_BINDINGS["modules"] != len(sys.modules):
        found = []
        for module_name, module in list(sys.modules.items()):
            if module is None or not module_name.startswith("ambition_sprite2d_renderer") or module_name.endswith(".rigdoc"):
                continue
            for name, original in originals.items():
                if getattr(module, name, None) is original:
                    found.append((module, name))
        _SEAM_BINDINGS.update(modules=len(sys.modules), bindings=found)
    return list(_SEAM_BINDINGS["bindings"])


@contextmanager
def recorded_blits():
    """Record every ``rigdoc.blit_rotated`` call made inside the block, in
    paint order, as ``(sprite, pivot, world_px, delta_deg, opacity)``, whatever
    canvas it painted. The calls still paint. (The measurement scripts read
    this; a flipbook reads ``recorded_paint``.)"""
    from . import rigdoc

    calls: List[Tuple[Image.Image, Tuple[float, float], Tuple[float, float], float, float]] = []
    original = rigdoc.blit_rotated

    def recording(canvas, sprite, pivot, world_px, delta_deg, opacity=1.0, **kwargs):
        calls.append((sprite, (float(pivot[0]), float(pivot[1])), (float(world_px[0]), float(world_px[1])), float(delta_deg), float(opacity)))
        return original(canvas, sprite, pivot, world_px, delta_deg, opacity, **kwargs)

    rigdoc.blit_rotated = recording
    try:
        yield calls
    finally:
        rigdoc.blit_rotated = original


def _same_picture_redrawn(flipbook: "PartFlipbook", a: PartDraw, b: PartDraw) -> bool:
    """Two parts within a pixel of one size, drawn at one angle and one scale,
    a step apart no longer than the picture: one picture rasterized again as
    it moves (the giant's hoof as it lifts). A part change that turns or flips
    is another picture; a longer step is a cut (a swim bubble that starts
    again below). The runtime's ``same_picture_redrawn`` states it the same
    way."""
    ia, ib = flipbook.parts[a.part].image, flipbook.parts[b.part].image
    turn = (b.rotation - a.rotation + math.pi) % (2.0 * math.pi) - math.pi
    step = math.hypot(b.at[0] - a.at[0], b.at[1] - a.at[1])
    return (
        abs(ia.width - ib.width) <= 1
        and abs(ia.height - ib.height) <= 1
        and abs(turn) <= 1e-4
        and all(abs(x - y) <= 1e-4 for x, y in zip(a.scale, b.scale))
        and step <= max(ia.width * abs(a.scale[0]), ia.height * abs(a.scale[1]))
    )


def validate_pose_tracks(names, clips, tracks):
    selected = set(names)
    if not selected:
        return
    if len(selected) != len(names) or any(tracks.count(name) != 1 for name in selected):
        raise ValueError("duplicate or unknown pose track")
    for row, (_, frames) in clips.items():
        for index, frame in enumerate(frames):
            seen = set()
            for draw in frame:
                if draw.track not in selected:
                    continue
                if draw.track in seen:
                    raise ValueError(f"{row}:{index} draws pose track {draw.track!r} twice")
                if (not all(math.isfinite(value) for value in (*draw.at, draw.rotation, *draw.scale))
                        or any(value == 0 for value in draw.scale)):
                    raise ValueError(f"{row}:{index} has an invalid pose transform")
                seen.add(draw.track)


def tween_draws(flipbook: "PartFlipbook", row: str, index: int, t: float) -> List[PartDraw]:
    """Interpolate draws from this frame to the next. Loop at the last frame.

    Keep this frame's rasters and paint order. A track with the same part
    or an equivalent redraw can move if its scale signs agree. A pose track
    can move through a raster change. A hierarchy interpolates rigid
    transforms in parent coordinates. SmoothPose applies cubic easing to
    the transform phase. Draw opacity and tint use linear time. Frame
    opacity holds.
    """
    _duration, frames = flipbook.clips[row]
    current = frames[index]
    mode = flipbook.tweens.get(row, TWEEN_STEP)
    if mode == TWEEN_STEP or t <= 0.0:
        return list(current)
    t = min(t, 1.0)
    pose_t = smoothstep(t) if mode == TWEEN_SMOOTH_POSE else t
    following = {d.track: d for d in frames[(index + 1) % len(frames)] if d.track is not None}
    out: List[PartDraw] = []
    for d in current:
        target = following.get(d.track)
        flipped = target is not None and any(x * y <= 0.0 for x, y in zip(d.scale, target.scale))
        if d.track is None or target is None or flipped:
            out.append(d)
            continue
        if target.part != d.part and d.track not in flipbook.pose_tracks and not _same_picture_redrawn(flipbook, d, target):
            out.append(d)
            continue
        turn = (target.rotation - d.rotation + math.pi) % (2.0 * math.pi) - math.pi
        out.append(
            PartDraw(
                d.part,
                (d.at[0] + (target.at[0] - d.at[0]) * pose_t, d.at[1] + (target.at[1] - d.at[1]) * pose_t),
                d.rotation + turn * pose_t,
                (d.scale[0] + (target.scale[0] - d.scale[0]) * pose_t, d.scale[1] + (target.scale[1] - d.scale[1]) * pose_t),
                d.track,
                d.opacity + (target.opacity - d.opacity) * t,
                tuple(a + (b - a) * t for a, b in zip(d.tint, target.tint)),
                d.parent,
            )
        )
    if flipbook.track_parents or any(d.parent is not None for d in current) or any(
        d.parent is not None for d in following.values()
    ):
        from .part_hierarchy import articulate
        articulate(flipbook.track_parents, current, frames[(index + 1) % len(frames)], pose_t, out)
    return out


def _snapped_blit(
    canvas: Image.Image, image: Image.Image, pivot, at_px, degrees: float, opacity: float = 1.0, bilinear: bool = False
) -> None:
    """``blit_rotated`` at a whole-pixel pivot and point: the baked road.

    A published point is already whole. A TWEENED point is not, and is rounded
    half UP here: ``blit_rotated``'s ``round`` rounds halves to even, so two
    parts half-way between the same two places would round apart (12.5 -> 12,
    13.5 -> 14) and open a one-pixel seam between a limb and the body it hangs
    from (measured: an 11-pixel blob at t = 0.5 of Mary-O's walk)."""
    from . import rigdoc

    at_px = (math.floor(at_px[0] + 0.5), math.floor(at_px[1] + 0.5))
    resample = Image.Resampling.BILINEAR if bilinear else None
    rigdoc.blit_rotated(canvas, image, pivot, at_px, degrees, opacity, resample=resample)


#: The rows a character's flipbook tweens when its target does not say:
#: locomotion loops (decision D3 of the game's
#: `docs/systems/rigged-sprites.md`). Every other clip steps.
LOCOMOTION_LOOPS = ("walk", "item_walk", "run", "crouch_walk", "climb", "swim")


def resolve_tween_rows(target: str, names: Iterable[str] | FacingRows,
                       tween_rows: Optional[Sequence[str]] = None) -> List[str]:
    """The rows of ``names`` that the flipbook of ``target`` tweens:
    ``tween_rows`` when given, else the rows the publication policy declares
    (``declared_tween_rows``), else ``LOCOMOTION_LOOPS``.

    With a ``FacingRows`` plan, apply the selected source policy to both
    sides. A supplied ``tween_rows`` list selects exact row names.

    ⛔ Resolve it BEFORE the flipbook is built. Sharing reads it: two frames
    of a tweened track that drew different rasters stay two sources
    (``_drawn_from_sources``), or the in-between turns one raster through a
    pose neither frame drew. A policy set after optimization tweens parts
    that were shared on the assumption that they step."""
    from .sheet_build import declared_tween_rows

    if tween_rows is None:
        declared = declared_tween_rows(target)
        tween_rows = LOCOMOTION_LOOPS if declared is None else declared
        if isinstance(names, FacingRows):
            return names.tween_rows(tween_rows)
    available = names.animations if isinstance(names, FacingRows) else set(names)
    return [row for row in tween_rows if row in available]


def _tween_modes(rows: TweenRows) -> dict[str, str]:
    modes = dict(rows) if isinstance(rows, Mapping) else dict.fromkeys(rows, TWEEN_LINEAR)
    for row, mode in modes.items():
        if mode not in TWEEN_RON:
            raise ValueError(f"{row} has unknown tween mode {mode}")
    return modes


def resolve_tween_modes(target: str, names: Iterable[str] | FacingRows,
                        tween_rows: TweenRows | None = None) -> dict[str, str]:
    """Get the modes for selected rows. A sequence selects linear modes."""
    if tween_rows is None:
        return _tween_modes(resolve_tween_rows(target, names))
    modes = _tween_modes(tween_rows)
    return {row: modes[row] for row in resolve_tween_rows(target, names, tuple(modes))}


def _check_recorded_tweens(flipbook: "PartFlipbook", tweened: Mapping[str, str]) -> None:
    """Refuse to publish a recorded flipbook under a tween policy other than
    the one its parts were optimized for (``resolve_tween_rows``)."""
    if flipbook.tweens != tweened:
        raise AssertionError(
            f"{flipbook.target}: recorded tween modes {flipbook.tweens} differ from publication {tweened}. "
            "Pass the same modes to build_sheet and publish_rig_flipbook."
        )


def fixed_pose_landmark(flipbook, row, name, point, transform):
    """Put a source-frame point in each frame of a pose that holds it."""
    if row not in flipbook.clips:
        return {}
    density = flipbook.texel_scale
    x, y = point
    at = ((x + transform.get("dx", 0)) * density - flipbook.feet[0],
          (y + transform.get("dy", 0)) * density - flipbook.feet[1])
    return {row: [{name: at} for _ in flipbook.clips[row][1]]}


_PARTS_APART: ContextVar[bool] = ContextVar("parts_apart", default=False)


@contextmanager
def parts_apart():
    """Record each rig part as its own track. Parts that move together are not
    joined into one picture, so each can have a tint, and another character can
    draw it. The draw budget is then ``REALIZE_CEILING_DRAWS``."""
    token = _PARTS_APART.set(True)
    try:
        yield
    finally:
        _PARTS_APART.reset(token)


def _measure_gaits(book: PartFlipbook, sheet: Mapping[str, Any] | Path) -> None:
    """Use the planted part of a step when the author gives no distance."""
    import re
    import sys
    from statistics import fmean
    from .motion_review import _planted_travel
    from .texel_density import body_height

    for row in ("walk", "run", "sprint", "item_walk", "item_run", "item_sprint"):
        if row in book.gait_cycle_px or row not in book.clips or not book.row_looping.get(row, True):
            continue
        _, frames = book.clips[row]
        if not frames:
            continue
        feet = {draw.track for draw in frames[0] if draw.track and
                re.search(r"(?<![a-z])(foot|feet|boot|shoe|paw|hoof|toe)(?![a-z])", draw.track.lower())}
        if not feet:
            continue
        # The pivots include the render scale. Remove only the extra texels
        # of a high density part to get the distance in sheet pixels.
        tracks = [{draw.track: draw.at for draw in frame if draw.track in feet} for frame in frames]
        travel = [distance / book.texel_scale for foot in sorted(feet)
                  if all(foot in track for track in tracks)
                  if (distance := _planted_travel([track[foot] for track in tracks])) is not None]
        if not travel:
            continue
        if isinstance(sheet, Path):
            import yaml
            sheet = yaml.safe_load(sheet.read_text())
        height = body_height(sheet.get("body_metrics", {}))
        if min(travel) < 0.15 * height or max(travel) > 1.25 * min(travel):
            print(f"{book.target}.{row}: check foot travel {travel} for body height {height}", file=sys.stderr)
            continue
        book.gait_cycle_px[row] = fmean(travel)


def publish_rig_flipbook(
    target: str,
    rows: Sequence[Tuple[str, int, int]],
    render: Callable[[str, int, int], Image.Image],
    outputs: Mapping[str, Any],
    frame_transform: Mapping[str, int],
    out_dir: Path,
    tween_rows: TweenRows | None = None,
    render_clip: Optional[Callable[[str, int], Sequence[Image.Image]]] = None,
    track_parents: Optional[Mapping[str, str]] = None,
    *,
    part_rows: Optional[Sequence[str]] = None,
    require_parts: bool = False,
    landmarks: Optional[Callable[[PartFlipbook], Dict[str, list]]] = None,
    gait_cycle_px: Optional[Mapping[str, float]] = None,
) -> Dict[str, Path]:
    """Build and write the part flipbook of a rig-document target that
    ``build_sheet`` just published, and return its files.

    ``render`` is the target's ``render_fn``; ``outputs`` is what
    ``build_sheet`` returned, and ``frame_transform`` what it filled
    (``frame_transform_out``): the translation from a drawn frame to the
    published one (padding added, auto-crop removed). Each frame is drawn onto
    a canvas of the published frame through ``rigdoc.composite_canvas``, so
    the flipbook's frame, feet and draws are the sheet's. ``tween_rows``
    defaults to the rows the publication policy declares for the target
    (``tween_rows``, chosen by `devtools/tween_oracle.py`), else to the rows
    of ``LOCOMOTION_LOOPS`` the target has.
    ``render_clip`` is for a target that renders a clip at once (a swing
    trail is drawn from the frames before it): see ``build_rig_flipbook``.
    Use ``part_rows`` to keep the other rows on the baked sheet.
    Use ``require_parts`` when a runtime consumer needs the named tracks.
    Supply ``landmarks`` to publish points relative to the feet of the flipbook.
    Supply ``gait_cycle_px`` for loops that follow ground travel.
    """
    from .sheet_build import rendering_canonical_only, rendering_quality_tier

    # A canonical-only render (a portrait) publishes no sheet to draw, nor
    # does a build that published no sheet. A quality tier's flipbook is
    # derived from this one (`generate_visual_quality_variants.py`).
    if rendering_canonical_only() or rendering_quality_tier() or "yaml" not in outputs:
        return {}
    selected = {row for row, _, _ in rows} if part_rows is None else set(part_rows)
    tweened = resolve_tween_modes(target, selected, tween_rows)
    distances = {row: distance for row, distance in (gait_cycle_px or {}).items() if row in selected}
    flipbook = outputs.get("flipbook")
    if flipbook is not None:
        flipbook.gait_cycle_px.update(distances)
        _measure_gaits(flipbook, Path(outputs["yaml"]))
    if flipbook is not None and outputs.get("spritesheet") is None:
        if part_rows is not None and selected != flipbook.clips.keys():
            raise ValueError(f"{target}: published rows differ from the recorded part rows")
        _check_recorded_tweens(flipbook, tweened)
        return write_part_first(outputs, out_dir, landmarks)
    if flipbook is not None and selected == flipbook.clips.keys() and flipbook.tweens == tweened:
        if landmarks is not None:
            flipbook.landmarks.update(landmarks(flipbook))
        if require_parts:
            flipbook.realize = REALIZE_PARTS
            return flipbook.write(Path(out_dir))
        return write_with_realization(flipbook, Path(outputs["yaml"]), Path(out_dir))

    import yaml

    from . import rigdoc

    sheet = yaml.safe_load(Path(outputs["yaml"]).read_text())
    size = (int(sheet["frame_width"]), int(sheet["frame_height"]))
    feet = sheet_feet(Path(outputs["yaml"]))
    dx, dy = int(frame_transform.get("dx", 0)), int(frame_transform.get("dy", 0))

    def place(frame: Image.Image) -> Image.Image:
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        rigdoc.composite_canvas(canvas, frame, (dx, dy))
        return canvas

    def published(row: str, index: int, count: int) -> Image.Image:
        return place(render(row, index, count))

    published_clip = None if render_clip is None else (lambda row, count: [place(f) for f in render_clip(row, count)])
    flipbook = build_rig_flipbook(target, rows, published, part_rows, feet, size, tweened,
                                   render_clip=published_clip, track_parents=track_parents)
    flipbook.gait_cycle_px.update(distances)
    flipbook.row_looping = {row["animation"]: row["looping"] for row in sheet["rows"]
                            if "looping" in row and row["animation"] in flipbook.clips}
    _measure_gaits(flipbook, sheet)
    if landmarks is not None:
        flipbook.landmarks.update(landmarks(flipbook))
    if require_parts:
        return flipbook.write(Path(out_dir))
    return write_with_realization(flipbook, Path(outputs["yaml"]), Path(out_dir))


def write_part_first(
    outputs: Mapping[str, Any], out_dir: Path,
    landmarks: Optional[Callable[["PartFlipbook"], Dict[str, list]]] = None,
) -> Optional[Dict[str, Path]]:
    """Write the recorded flipbook as parts and add the requested landmarks.

    Return None when the sheet did not record parts.
    """
    flipbook = outputs.get("flipbook")
    if flipbook is None:
        return None
    flipbook.realize = REALIZE_PARTS
    if landmarks is not None:
        flipbook.landmarks.update(landmarks(flipbook))
    print(f"[part flipbook] {flipbook.target}: realize parts (part-first)", flush=True)
    return flipbook.write(Path(out_dir))


def write_with_realization(flipbook: "PartFlipbook", sheet_yaml: Path, out_dir: Path) -> Dict[str, Path]:
    """Write ``flipbook`` with its road decided by ``realization_by_cost``."""
    if not flipbook.pages:
        flipbook.pack()
    flipbook.realize, reason = realization_by_cost(flipbook, sheet_yaml)
    print(f"[part flipbook] {flipbook.target}: realize {flipbook.realize} ({reason})", flush=True)
    return flipbook.write(out_dir)


#: The most draws a frame drawn from parts may take: a body's draws are
#: composited every frame it is visible, and the hall shows dozens at once. The
#: rigs measured 16 to 35 (2026-10-03); a procedural painter recorded shape by
#: shape reached 140.
REALIZE_MAX_DRAWS = 64
#: Over that budget a frame still draws from parts, up to this many draws,
#: when its part pages hold at most 1/`REALIZE_OVER_BUDGET_SAVING` of the
#: texels they replace. A budget is a guess about what a draw costs; texels
#: are what a baked body costs. GNU2 at 67 draws was baked onto a 194 MP page
#: in place of a 2.4 MP part atlas (2026-11-18). The ceiling stays below the
#: 140-shape painter.
REALIZE_CEILING_DRAWS = 96
REALIZE_OVER_BUDGET_SAVING = 16


def draws_affordable(most: int, part_texels: int, baked_texels: int) -> bool:
    """Whether a frame of ``most`` draws may draw from parts whose pages hold
    ``part_texels`` against the ``baked_texels`` they replace."""
    if most <= REALIZE_MAX_DRAWS:
        return True
    return most <= REALIZE_CEILING_DRAWS and part_texels * REALIZE_OVER_BUDGET_SAVING <= baked_texels


def realization_by_cost(flipbook: "PartFlipbook", sheet_yaml: Path) -> Tuple[str, str]:
    """``(road, reason)``: parts unless they measure costlier than the baked
    sheet: more texels on their pages than the sheet's pages, or a frame over
    ``REALIZE_MAX_DRAWS`` draws. ``pack`` first."""
    import yaml

    sheet = yaml.safe_load(Path(sheet_yaml).read_text())
    names = sheet.get("images") or [sheet.get("image", Path(sheet_yaml).name.replace(".yaml", ".png"))]
    sheet_texels = 0
    for name in names:
        with Image.open(Path(sheet_yaml).parent / name) as image:
            sheet_texels += image.width * image.height
    part_texels = flipbook.packed_texels()
    most = max((len(draws) for _d, frames in flipbook.clips.values() for draws in frames), default=0)
    if part_texels > sheet_texels:
        return REALIZE_BAKED, f"part pages {part_texels} texels > sheet {sheet_texels}"
    if not draws_affordable(most, part_texels, sheet_texels):
        return REALIZE_BAKED, f"{most} draws in a frame > {REALIZE_MAX_DRAWS}, and the parts save too few texels"
    return REALIZE_PARTS, f"part pages {part_texels} <= sheet {sheet_texels}, at most {most} draws"


def sheet_feet(sheet_yaml: Path) -> Tuple[float, float]:
    """The feet pixel a published sheet states (``body_metrics.feet_pixel``):
    the flipbook's origin is the sheet's own, read from what was just written
    rather than worked out a second time."""
    import yaml

    feet = yaml.safe_load(Path(sheet_yaml).read_text())["body_metrics"]["feet_pixel"]
    return (float(feet["x"]), float(feet["y"]))


#: The checks of the build in progress (`_Passed`).
_PASSED: ContextVar["_Passed | None"] = ContextVar("_PASSED", default=None)

#: Set for a recording that is measured and then drawn again at the texture
#: density: its parts are not published, so no search shares them. A snapped
#: flipbook is not drawn again, and ignores it.
measured_only: ContextVar[bool] = ContextVar("measured_only", default=False)


def build_rig_flipbook(
    target: str,
    rows: Sequence[Tuple[str, int, int]],
    render: Callable[[str, int, int], Image.Image],
    part_rows: Optional[Sequence[str]],
    feet: Tuple[float, float],
    frame_size: Tuple[int, int],
    tween_rows: TweenRows = (),
    render_clip: Optional[Callable[[str, int], Sequence[Image.Image]]] = None,
    paint: bool = True,
    track_parents: Optional[Mapping[str, str]] = None,
    accepted: Optional[Callable[[str, int, Image.Image], None]] = None,
    geometry_tracks: Collection[str] = (),
    pose_tracks: Collection[str] = (),
    part_detail: int = 1,
    rigid_merge: bool = True,
) -> PartFlipbook:
    """The flipbook of a rig-document character: ``part_rows`` from parts (every
    row when ``None``), and any other row of ``rows`` left to the baked sheet.
    Pass row names for linear tweens or a map from row names to tween modes.
    Omitted rows step.

    A recorded part can give its parent with ``blit_rotated``. Use
    ``track_parents`` for sources that give the graph separately.
    Use ``geometry_tracks`` to keep named points and bounds when recording
    joins their artwork to meet the draw budget.
    Use ``pose_tracks`` when a tween follows the authored pose through a
    raster change. The pose track keeps its name when rasters join.
    Without ``rigid_merge`` each track stays on its own: a look needs that,
    because base parts can be painted between two of its parts.

    ``render(row, index, count)`` renders one sheet frame through the
    character's ``RigDocument`` and ``rigdoc``'s seams. The canvas it returns
    must BE the published frame, so a draw's place is a frame pixel; a frame of
    another size is refused. ``feet`` is the sheet's feet pixel.

    ``render_clip(row, count)``, when given, renders a whole clip in one call
    instead, and is recorded as one pass. ⛔ For a target that composes a clip
    at once and CACHES it (a swing trail is drawn from the frames before it):
    a frame handed back from a cache filled outside the recording carries no
    record, and pass the UNCACHED function (``lru_cache``'s ``__wrapped__``).

    ``accepted(row, index, image)``, when given, receives each frame as the
    finished flipbook redraws it for the final replay check (every frame, the
    flipbook as returned): a caller that needs the redrawn frames keeps them
    instead of drawing them again. A frame the check refuses raises after
    it is handed over.

    A rig painted at frame resolution is SNAPPED (whole-pixel places, see
    ``PartFlipbook.placement``); a supersampled rig, reduced through
    ``rigdoc.downsampled_canvas``, is CONTINUOUS. A flipbook of both is refused.

    ⛔ Each frame is drawn back from what was published and compared with the
    render: exactly for a snapped flipbook (``REPLAY_ROUNDING``), within the
    resampling bounds for a continuous one (``CONTINUOUS_REPLAY_PARITY``,
    ``CONTINUOUS_REPLAY_BLOB``). A frame that differs had something painted
    outside the seams — a post-process over the whole frame, a direct
    ``ImageDraw`` — that no draw carries, and the flipbook is refused rather
    than published without it.

    Without ``paint`` (part-first publication) each frame is only recorded
    (``recorded_paint(paint=False)``). A sample of each clip is painted
    (``replay_sample``: a frame that draws what no painted frame drew) and every other frame's
    reference is the unshared flipbook's own redraw: the record is the
    paint. The sample measures the record against the paint, and a few frames
    of each part that a sharing step changed measure that step
    (``CHECKED_FRAMES``).
    """
    token = _PASSED.set(None)
    try:
        with _FrameReferences() as references:
            return _build_rig_flipbook(target, rows, render, part_rows, feet, frame_size,
                                       _tween_modes(tween_rows), render_clip, paint, track_parents, accepted, references,
                                       frozenset(geometry_tracks), frozenset(pose_tracks), part_detail, rigid_merge)
    finally:
        _PASSED.reset(token)


def _build_rig_flipbook(target, rows, render, part_rows, feet, frame_size,
                        tween_rows, render_clip, paint, track_parents, accepted, rendered,
                        geometry_tracks, pose_tracks, part_detail, rigid_merge):
    started = time.monotonic()
    known = {row for row, _count, _ms in rows}
    selected = known if part_rows is None else set(part_rows)
    unknown = sorted(selected - known)
    assert not unknown, f"part rows {unknown} are not rows of {target}"
    parts: List[PartRaster] = []
    part_index: Dict[tuple, List[int]] = {}
    known_parts: Dict[tuple, tuple] = {}
    clips: Dict[str, Tuple[float, List[List[PartDraw]]]] = {}
    frame_opacity: Dict[str, List[float]] = {}
    observed_parents: Dict[str, set[Optional[str]]] = {}
    unbound = set()
    head_tracks = set()
    joined_geometry = {}
    supplied_parents = track_parents or {}
    placements = set()
    filters = set()
    reductions = _PartReductions(part_detail)

    def intern(name: str, image: Image.Image, pivot: Tuple[float, float], paint=None, family=frozenset()) -> int:
        unchanging = (id(image), pivot, family) if getattr(image, "unchanging", False) else None
        if unchanging in known_parts:
            return known_parts[unchanging][1]
        index = interned(name, image, pivot, paint, family)
        if unchanging:
            known_parts[unchanging] = image, index      # an ID is unique only while its image is alive
        return index

    def interned(name, image, pivot, paint, family) -> int:
        # Store a small digest, not a second copy of every raster. Equality
        # still checks bytes: a digest collision must never merge two parts.
        raw = image.tobytes()
        key = (image.mode, image.size, pivot, family, hashlib.sha256(raw).digest())
        bucket = part_index.setdefault(key, [])
        for index in bucket:
            if parts[index].image.tobytes() == raw:
                return index
        index = len(parts)
        bucket.append(index)
        parts.append(PartRaster(f"{name}{index}", image.copy(), pivot, paint=paint, family=family))
        return index

    painted_sample = set()
    checked_draws = set()
    for row, count, duration_ms in rows:
        if row not in selected:
            continue
        frames: List[List[PartDraw]] = []
        opacities: List[float] = []

        def recorded_row(rigid_runs: bool) -> List[Tuple[Image.Image, list]]:
            """Each frame of ``row`` and its ops, in paint order."""
            if render_clip is not None:
                with recorded_paint(paint, rigid_runs, reductions=reductions, pose_tracks=pose_tracks) as clip_record:
                    clip = list(render_clip(row, int(count)))
                assert len(clip) == int(count), f"{target} {row}: {len(clip)} frames rendered for {count}"
            out = []
            for index in range(int(count)):
                if render_clip is not None:
                    frame, record = clip[index], clip_record
                else:
                    with recorded_paint(paint, rigid_runs, reductions=reductions, pose_tracks=pose_tracks) as record:
                        frame = render(row, index, int(count))
                assert frame.size == tuple(frame_size), (
                    f"{target} {row}:{index} renders {frame.size}, not the {tuple(frame_size)} frame"
                )
                ops = record.ops_for(frame)
                assert ops is not None, (
                    f"{target} {row}:{index}: the returned frame was not painted through rigdoc's seams"
                )
                # An effect layer that paints nothing is no draw.
                ops = [op for op in ops if isinstance(op, PaintedPart) or op.image.getchannel("A").getbbox() is not None]
                out.append((frame, ops))
            return out

        recorded = recorded_row(False)
        most = max((len(ops) for _frame, ops in recorded), default=0)
        if _PARTS_APART.get():
            if most > REALIZE_CEILING_DRAWS:
                raise ValueError(f"{target} {row}: {most} draws in a frame > {REALIZE_CEILING_DRAWS}, and its parts must stay apart")
        elif most > REALIZE_MAX_DRAWS:
            original_geometry = []
            if geometry_tracks and "~" not in row:
                original_geometry = [_recorded_part_geometry(ops, feet, geometry_tracks) for _, ops in recorded]
            del recorded
            # Over the draw budget: the clip is recorded again with each
            # bone's pieces joined (`_rigid_runs`). Only such a clip spends the
            # texels its composites add.
            recorded = recorded_row(True)
            joined_tracks = set()
            for original, (_, ops) in zip(original_geometry, recorded):
                joined_tracks.update(original.keys() - {op.name for op in ops if isinstance(op, PaintedPart) and not op.joined})
            if joined_tracks:
                joined_geometry[row] = {
                    track: [sample.get(track) for sample in original_geometry] for track in sorted(joined_tracks)
                }
            del original_geometry
        for index, (frame, ops) in enumerate(recorded):
            if paint:
                rendered.put((row, index), frame)
            # A frame fades as ONE picture or not at all: a frame opacity
            # cannot fade some draws and leave others.
            groups = {round(op.group, 6) for op in ops}
            assert len(groups) <= 1, f"{target} {row}:{index} fades its draws by {sorted(groups)}"
            opacities.append(groups.pop() if groups else 1.0)
            draws: List[PartDraw] = []
            # Draws composited at the supersample, before the frame is reduced.
            supersampled = set()
            for op in ops:
                if isinstance(op, PaintedPart):
                    if op.on_head:
                        head_tracks.add(op.name)
                    observed_parents.setdefault(op.name, set()).add(op.parent)
                    if not op.bound:
                        unbound.add(op.name)
                    if op.bound and supplied_parents.get(op.name, op.parent) != op.parent:
                        raise ValueError(f"{target} {row}:{index} has conflicting parents for {op.name!r}")
                    sprite = op.sprite
                    if op.exact and ((op.scale_x != 1.0 and op.scale_x > 0.0) or op.scale_y != 1.0):
                        # A snapped draw is never scaled: its squash is baked
                        # into the raster as `blit_rotated` painted it.
                        from .rigdoc import scaled_sprite

                        sprite, pivot = scaled_sprite(sprite, op.pivot, op.scale_x, op.scale_y)
                        op = replace(op, sprite=sprite, pivot=pivot, scale_x=1.0 if op.scale_x > 0.0 else op.scale_x, scale_y=1.0)
                    if op.exact:
                        placements.add(PLACEMENT_SNAPPED)
                        if op.degrees % 360.0 != 0.0:
                            filters.add(op.bilinear)
                        # A turned part's edge fades a pixel outward. The GPU
                        # draws a part only inside its rect, so the raster
                        # carries the transparent border that fade lands on
                        # (`PART_BORDER`): without it PCA's turned outlines lost
                        # a one-pixel edge in game (blobs of 8). The pivot stays
                        # whole, so the replay is the same picture.
                        sprite = _bordered(sprite)
                        pivot = (float(round(op.pivot[0])) + PART_BORDER, float(round(op.pivot[1])) + PART_BORDER)
                        at = (float(round(op.world[0])), float(round(op.world[1])))
                    else:
                        placements.add(PLACEMENT_CONTINUOUS)
                        pivot, at = op.pivot, op.world
                        supersampled.add(len(draws))
                    draws.append(
                        PartDraw(
                            intern("part", sprite, pivot, op.paint, op.family),
                            (at[0] - feet[0], at[1] - feet[1]),
                            math.radians(op.degrees),
                            (op.scale_x, op.scale_y),
                            track=op.name,
                            opacity=op.opacity,
                            parent=op.parent,
                        )
                    )
                else:
                    bbox = op.image.getchannel("A").getbbox()
                    if bbox is None:
                        continue
                    if op.scale != 1:
                        # Enlarged, so resampled: it keeps a transparent border
                        # as a reduced part does (`PART_BORDER`).
                        placements.add(PLACEMENT_CONTINUOUS)
                        bbox = (
                            max(0, bbox[0] - PART_BORDER),
                            max(0, bbox[1] - PART_BORDER),
                            min(op.image.width, bbox[2] + PART_BORDER),
                            min(op.image.height, bbox[3] + PART_BORDER),
                        )
                    left, top = op.dest[0] + bbox[0] * op.scale, op.dest[1] + bbox[1] * op.scale
                    draws.append(
                        PartDraw(
                            intern(f"{op.name}:", op.image.crop(bbox), (0.0, 0.0)),
                            (left - feet[0], top - feet[1]),
                            scale=(float(op.scale), float(op.scale)),
                            track=f"overlay:{op.name}",
                        )
                    )
            draws = _without_hidden_repeats(draws, supersampled, supplied_parents)
            tracks = [d.track for d in draws]
            assert len(set(tracks)) == len(tracks), f"{target} {row}:{index} names a track twice: {tracks}"
            frames.append(draws)
        clips[row] = (float(duration_ms) / 1000.0, frames)
        if any(value < 1.0 for value in opacities):
            frame_opacity[row] = opacities
        if not paint:
            # A denser recording follows one at detail 1, whose sample passed.
            sample = replay_sample(frames, [frame.getbbox() is not None for frame, _ops in recorded], checked_draws) if part_detail == 1 else []
            painted = list(render_clip(row, int(count))) if render_clip is not None else None
            for index in sample:
                key = (row, index)
                frame = painted[index] if painted is not None else render(row, index, int(count))
                rendered.put(key, frame)
                painted_sample.add(key)
                # A recording that lost a paint fails here, and not after the
                # searches for shared parts of the whole sheet.
                trial = PartFlipbook(target, tuple(frame_size), tuple(feet), parts, clips, [],
                                     placement=next(iter(placements), PLACEMENT_SNAPPED),
                                     bilinear=next(iter(filters), False), frame_opacity=frame_opacity)
                if len(placements) <= 1 and len(filters) <= 1 and _replay_mismatch(trial, key, frame):
                    raise AssertionError(f"{target} {row}:{index}: the recorded draws do not reproduce the render: "
                                         "something painted the frame outside rigdoc's seams")
            del painted
        # Do not keep the preceding clip's images during the next recording.
        del recorded
        if count:
            del frame, ops
    # The index is only needed during recording, not sharing or replay.
    part_index.clear()
    reduction_requests, reduction_hits = reductions.requests, reductions.hits
    del reductions
    assert len(placements) <= 1, f"{target} draws some parts at whole pixels and some between them"
    assert len(filters) <= 1, f"{target} turns some parts bilinear and some bicubic"
    baked = [row for row, _count, _ms in rows if row not in selected]
    untweenable = sorted(set(tween_rows) - set(clips))
    assert not untweenable, f"tween rows {untweenable} are not part clips of {target}"
    flipbook = PartFlipbook(
        target,
        tuple(frame_size),
        tuple(feet),
        parts,
        clips,
        baked,
        tweens=tween_rows,
        placement=placements.pop() if placements else PLACEMENT_SNAPPED,
        bilinear=filters.pop() if filters else False,
        frame_opacity=frame_opacity,
    )
    # Do not remove optional tracks from the author's graph when they draw in
    # these clips. A partial build can omit a child that it never draws.
    present = {d.track for _, frames in clips.values() for frame in frames for d in frame}
    parents = {child: parent for child, parent in supplied_parents.items() if child in present}
    varying = {child for child, mounts in observed_parents.items() if len(mounts) > 1}
    if varying & unbound:
        raise ValueError(f"{target}: use an explicit placement at every pose of {sorted(varying & unbound)}")
    for child, mounts in observed_parents.items():
        if len(mounts) == 1:
            parent = next(iter(mounts))
            if parent is not None:
                parents[child] = parent
    for _, frames in clips.values():
        for frame in frames:
            for draw in frame:
                if draw.track not in varying:
                    draw.parent = None
    flipbook.head_tracks = frozenset(head_tracks & present)
    flipbook.pose_tracks = (pose_tracks | varying) & present
    flipbook.track_parents = parents
    from .part_hierarchy import validate_hierarchy
    validate_hierarchy(flipbook.track_parents, flipbook.clips)
    # What a reader of track geometry would read of the recording, before
    # any optimization renames or splits a track (`changed_tracks`).
    recorded_geometry = track_geometry(flipbook)
    recorded_drawn = track_geometry(flipbook, drawn=True)
    if not paint:
        # Keep the original flipbook as the reference for frames without paint.
        # Generate these references only as validation asks for them.
        original = flipbook
        rendered.set_factory(((row, index) for row, (_duration, frames) in clips.items()
                              for index in range(len(frames))),
                             lambda key: original.recompose(*key))
    unshared = measured_only.get() and flipbook.placement == PLACEMENT_CONTINUOUS
    performance.event("parts.record", started, target=target, frames=flipbook.frame_count(),
                      parts=len(parts), raster_bytes=flipbook.tight_texels() * 4,
                      reduction_requests=reduction_requests, reduction_hits=reduction_hits)
    painted_frames = set(rendered) if paint else set(painted_sample)
    passed = _Passed(flipbook, painted_frames)
    _PASSED.set(passed)
    # Lossless sharing FIRST, then the rigid merge, then sharing again (a
    # composite can be another's mirror). Merged first, two mirrored quarters
    # of a slash ring fused into a new half-ring raster and the robot's pages
    # GREW (166k -> 176k texels, 2026-10-04).
    for step, name in ((_share_transformed_parts, "transform sharing"), (_merge_rigid_neighbours, "rigid merge"),
                       (_share_transformed_parts, "transform sharing")):
        if unshared or step is _merge_rigid_neighbours and (not rigid_merge or _PARTS_APART.get()):
            continue
        started = time.monotonic()
        changed = step(flipbook)
        if changed is not flipbook:
            altered = [key for key in rendered if not passed(changed, key)]
            failing = _replay_failures(changed, _FrameSubset(rendered, _frames_to_check(changed, altered)))
            if failing:
                print(f"[part flipbook] {target}: {name} refused, {len(failing)} frame(s) would change ({failing[0]})", flush=True)
            else:
                flipbook = changed
        performance.event("parts.lossless", started, target=target, step=name,
                          parts=len(flipbook.parts), reference_bytes=rendered.memory_bytes)
    # Near twins (a texel over, a shade darker), each kept only where every
    # frame still replays (`_share_near_parts`).
    distinct = frozenset(DISTINCT_TRACKS.get(target, ())) | flipbook.hierarchy_tracks()
    # These two are lossy by design, so recorded only they are judged against
    # the PAINT of each frame a candidate is drawn in (painted when asked):
    # judged against the unshared redraw, a near twin spent the replay's
    # bounds a second time and 246 part-first sheets failed a full paint
    # audit (2026-11-18).
    lossy = rendered if paint else _PaintOnDemand(rendered, counts_of(rows, selected), render, render_clip, painted_frames)
    started = time.monotonic()
    flipbook = flipbook if unshared else _share_near_parts(flipbook, lossy, distinct)
    performance.event("parts.near_sharing", started, target=target, parts=len(flipbook.parts),
                      reference_bytes=rendered.memory_bytes, retained_paint_bytes=rendered.retained_paint_bytes,
                      spilled_frames=len(rendered._disk))
    # Then each part that is its own mirror, stored as half (`_split_symmetric_parts`).
    started = time.monotonic()
    flipbook = flipbook if unshared else _split_symmetric_parts(flipbook, lossy, distinct | flipbook.pose_tracks)
    performance.event("parts.symmetric_sharing", started, target=target, parts=len(flipbook.parts),
                      reference_bytes=rendered.memory_bytes, retained_paint_bytes=rendered.retained_paint_bytes,
                      spilled_frames=len(rendered._disk))
    started = time.monotonic()
    for row, index in rendered:
        if accepted is None and (passed(flipbook, (row, index)) or (row, index) not in painted_sample and not paint):
            continue
        replayed = flipbook.recompose(row, index)
        if accepted is not None:
            accepted(row, index, replayed)
        if not paint and (row, index) not in painted_sample:
            continue
        frame = rendered[row, index]
        if flipbook.placement == PLACEMENT_SNAPPED:
            worst = _max_channel_difference(replayed, frame)
            if worst > REPLAY_ROUNDING:
                raise AssertionError(
                    f"{target} {row}:{index}: the draws do not reproduce the render (a channel "
                    f"differs by {worst}) — something painted the frame outside rigdoc's seams"
                )
            continue
        wrong, blob = replay_measure(frame, replayed, **CONTINUOUS_REPLAY_TOLERANCE)
        if wrong > CONTINUOUS_REPLAY_PARITY or blob > CONTINUOUS_REPLAY_BLOB:
            raise AssertionError(
                f"{target} {row}:{index}: the draws do not reproduce the render ({wrong:.2%} of its "
                f"pixels wrong, a blob of {blob}) — something painted the frame outside rigdoc's seams"
            )
    performance.event("parts.final_replay", started, target=target, frames=len(rendered),
                      reference_bytes=rendered.memory_bytes, retained_paint_bytes=rendered.retained_paint_bytes,
                      spilled_frames=len(rendered._disk))
    changed = changed_tracks(recorded_drawn, track_geometry(flipbook, drawn=True))
    merged_joints = {parents[child] for child in parents.keys() - flipbook.track_parents.keys()}
    for row, tracks in recorded_geometry.items():
        retained = merged_joints & tracks.keys()
        if retained:
            changed.setdefault(row, set()).update(retained)
    if changed:
        flipbook.track_geometry = {row: {track: recorded_geometry[row][track] for track in sorted(tracks)}
                                   for row, tracks in changed.items()}
    for row, tracks in joined_geometry.items():
        flipbook.track_geometry.setdefault(row, {}).update(tracks)
    return flipbook


def _quad_bounds(box, pivot, at, rotation, scale) -> Tuple[float, float, float, float]:
    """Get the bounds of a scaled and rotated raster from the feet."""
    x0, y0, x1, y1 = box
    c, s = math.cos(rotation), math.sin(rotation)
    xs, ys = [], []
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        lx, ly = (x - pivot[0]) * scale[0], (y - pivot[1]) * scale[1]
        xs.append(at[0] + c * lx - s * ly)
        ys.append(at[1] + s * lx + c * ly)
    return min(xs), min(ys), max(xs), max(ys)


def _recorded_part_geometry(ops, feet, tracks):
    """Get the named geometry of parts that can join during reduction."""
    geometry = {}
    for op in ops:
        if not isinstance(op, PaintedPart) or op.exact or op.grid or op.name not in tracks:
            continue
        at = (op.world[0] - feet[0], op.world[1] - feet[1])
        bounds = _quad_bounds((0, 0, op.sprite.width, op.sprite.height), op.pivot, at,
                              math.radians(op.degrees), (op.scale_x, op.scale_y))
        geometry[op.name] = (at, bounds)
    return geometry


def track_geometry(flipbook: "PartFlipbook", *, drawn: bool = False) -> Dict[str, Dict[str, List[Optional[tuple]]]]:
    """Each clip's tracks, per frame: the track's place (its first draw's
    ``at``) and the bounds of its draws' quads (each part's raster turned and
    scaled about its pivot), from the feet; None where the frame draws no
    such track. What the game's landmark projection reads of a track
    (`sprite_tree::landmarks_of`). With ``drawn``, the bounds of the pixels
    each draw paints instead of its raster: what the track looks like,
    whatever padding its raster has. A mirror row (``~``) is not read there."""
    boxes: Dict[int, Optional[tuple]] = {}

    def box_of(index: int):
        if index not in boxes:
            image = flipbook.parts[index].image
            boxes[index] = image.getchannel("A").getbbox() if drawn else (0, 0, image.width, image.height)
        return boxes[index]

    out: Dict[str, Dict[str, List[Optional[tuple]]]] = {}
    for row, (_duration, frames) in flipbook.clips.items():
        if "~" in row:
            continue
        tracks: Dict[str, List[Optional[tuple]]] = {}
        for index, draws in enumerate(frames):
            for d in draws:
                if d.track is None:
                    continue
                per = tracks.setdefault(d.track, [None] * len(frames))
                box = box_of(d.part)
                bounds = None if box is None else _quad_bounds(box, flipbook.parts[d.part].pivot,
                                                                  d.at, d.rotation, d.scale)
                if per[index] is None:
                    per[index] = (tuple(d.at), bounds)
                elif bounds is not None:
                    at, old = per[index]
                    per[index] = (at, bounds if old is None else
                                  (min(old[0], bounds[0]), min(old[1], bounds[1]), max(old[2], bounds[2]), max(old[3], bounds[3])))
        out[row] = tracks
    return out


def changed_tracks(before: Dict[str, Dict[str, list]], after: Dict[str, Dict[str, list]],
                   tolerance: float = 1.0) -> Dict[str, set]:
    """Per clip, the tracks of ``before`` (``track_geometry(drawn=True)`` of
    the recording) that ``after`` (of the optimized flipbook) does not keep:
    gone from a frame that drew them, moved, or drawing pixels whose bounds
    moved by more than ``tolerance`` (a rigid merge takes a track's name; a
    symmetric split leaves half of it under the name). Lossless sharing keeps
    a track's pixels and its tracked pivot, so it changes none. No naming
    rule of any optimizer."""
    def same(a, b) -> bool:
        if a is None or b is None:
            return a is b
        if any(abs(u - v) > tolerance for u, v in zip(a[0], b[0])):
            return False
        if a[1] is None or b[1] is None:
            return a[1] is b[1]
        return all(abs(u - v) <= tolerance for u, v in zip(a[1], b[1]))

    out: Dict[str, set] = {}
    for row, tracks in before.items():
        for track, frames in tracks.items():
            kept = after.get(row, {}).get(track) or [None] * len(frames)
            if not all(same(a, b) for a, b in zip(frames, kept)):
                out.setdefault(row, set()).add(track)
    return out


def counts_of(rows, selected) -> Dict[str, int]:
    return {row: int(count) for row, count, _ms in rows if row in selected}


# Keep only a bounded cache of full frames. Recompose an evicted derived
# reference on demand. Only actual paint must survive eviction unchanged.
class _FrameReferences(Mapping):
    def __init__(self, max_bytes=None, spill=None):
        self.max_bytes = max(0, int(float(os.environ.get("AMBITION_ART_REFERENCE_CACHE_MB", "128")) * (1 << 20))
                             if max_bytes is None else max_bytes)
        self.spill = os.environ.get("AMBITION_ART_REFERENCE_SPILL") == "1" if spill is None else spill
        self.memory_bytes = 0
        self.retained_paint_bytes = 0
        self._keys = {}
        self._memory = OrderedDict()
        self._painted = set()
        self._encoded = {}
        self._disk = {}
        self._temporary = None
        self._factory = None
        self._next_file = 0

    @staticmethod
    def _bytes(image):
        # Pillow stores RGB and RGBA in four bytes per pixel.
        return image.width * image.height * 4

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._memory.clear()
        self._encoded.clear()
        self._painted.clear()
        self.memory_bytes = self.retained_paint_bytes = 0
        if self._temporary is not None:
            self._temporary.cleanup()
        self._disk.clear()
        self._factory = None

    def set_factory(self, keys, factory):
        self._keys = dict.fromkeys(keys)
        self._factory = factory

    def _preserve(self, key, image):
        # Derived references are reproducible. Never encode or spill them.
        if key not in self._painted or key in self._disk or key in self._encoded:
            return
        raw = image.tobytes()
        data = zlib.compress(raw, level=1)
        if self.spill:
            if self._temporary is None:
                self._temporary = tempfile.TemporaryDirectory(prefix="ambition-replay-")
            path = Path(self._temporary.name) / f"{self._next_file}.rgba-zlib"
            self._next_file += 1
            path.write_bytes(data)
            self._disk[key] = (image.mode, image.size, path)
        else:
            self._encoded[key] = (image.mode, image.size, data)
            self.retained_paint_bytes += len(data)

    def _remember(self, key, image):
        size = self._bytes(image)
        if size > self.max_bytes:
            self._preserve(key, image)
            return
        while self._memory and self.memory_bytes + size > self.max_bytes:
            old_key, old_image = self._memory.popitem(last=False)
            self.memory_bytes -= self._bytes(old_image)
            self._preserve(old_key, old_image)
        self._memory[key] = image
        self.memory_bytes += size

    def put(self, key, image):
        """Keep actual paint, replacing a derived reference if present."""
        self._keys[key] = None
        self._painted.add(key)
        old = self._memory.pop(key, None)
        if old is not None:
            self.memory_bytes -= self._bytes(old)
        encoded = self._encoded.pop(key, None)
        if encoded is not None:
            self.retained_paint_bytes -= len(encoded[2])
        disk = self._disk.pop(key, None)
        if disk is not None:
            disk[2].unlink()
        self._remember(key, image)

    def __getitem__(self, key):
        if key not in self._keys:
            raise KeyError(key)
        if key in self._memory:
            self._memory.move_to_end(key)
            return self._memory[key]
        if key in self._disk:
            mode, size, path = self._disk[key]
            frame = Image.frombytes(mode, size, zlib.decompress(path.read_bytes()))
        elif key in self._encoded:
            mode, size, data = self._encoded[key]
            frame = Image.frombytes(mode, size, zlib.decompress(data))
        elif self._factory is not None:
            frame = self._factory(key)
        else:
            raise KeyError(key)
        self._remember(key, frame)
        return frame

    def __iter__(self):
        return iter(self._keys)

    def __len__(self):
        return len(self._keys)


class _FrameSubset(Mapping):
    """A view that obtains reference images one at a time."""
    def __init__(self, source, keys):
        self.source = source
        self.keys_in_order = tuple(keys)
        self.key_set = set(self.keys_in_order)

    def __getitem__(self, key):
        if key not in self.key_set:
            raise KeyError(key)
        return self.source[key]

    def __iter__(self):
        return iter(self.keys_in_order)

    def __len__(self):
        return len(self.keys_in_order)


class _PaintOnDemand(Mapping):
    """Replace a reference with actual paint when a lossy check asks for it.

    A clip rendered in one call supplies all its frames. Keep painted frames
    in the shared, bounded reference store for the final replay check.
    """

    def __init__(self, references, counts, render, render_clip, painted):
        self.references = references
        self._counts = counts
        self._render = render
        self._render_clip = render_clip
        self.painted = painted
        self._measure = performance.enabled()
        self.paint_seconds = 0.0

    def __getitem__(self, key):
        if key not in self.painted:
            started = time.monotonic() if self._measure else None
            row, index = key
            if self._render_clip is not None:
                for i, frame in enumerate(self._render_clip(row, self._counts[row])):
                    member = (row, i)
                    if member not in self.painted:
                        self.references.put(member, frame)
                        self.painted.add(member)
            else:
                self.references.put(key, self._render(row, index, self._counts[row]))
                self.painted.add(key)
            if started is not None:
                self.paint_seconds += time.monotonic() - started
        return self.references[key]

    def __iter__(self):
        return iter(self.references)

    def __len__(self):
        return len(self.references)


def _without_hidden_repeats(draws: List[PartDraw], supersampled: Collection[int],
                            parents: Mapping[str, str]) -> List[PartDraw]:
    """``draws`` without each ``supersampled`` draw that a later, opaque one of
    the same raster at the same transform paints over.

    The paint composites at its supersample and shows only the repeat; the
    replay composites reduced rasters and drew a resampled edge twice (85
    over 85 is 142). Head-on, the car's rear wheels sit exactly behind its
    front ones: a column of 11 at the tire's edge failed the replay
    (``math_show_car`` ``turnaround``:6, 2026-12-09). Such a repeat is kept
    while a draw that stays is mounted on its track (``validate_hierarchy``).
    A snapped draw is composited at frame pixels in the paint too: its repeat
    is painted twice there, and replayed twice.
    """
    def placed(d):
        return (d.part, d.at, d.rotation, d.scale, d.tint)

    hidden = {index for index, d in enumerate(draws) if index in supersampled
              and any(later in supersampled and draws[later].opacity >= 1.0 and placed(draws[later]) == placed(d)
                      for later in range(index + 1, len(draws)))}
    while hidden:
        kept = {d.track for index, d in enumerate(draws) if index not in hidden}
        needed = {d.parent if d.parent is not None else parents.get(d.track)
                  for index, d in enumerate(draws) if index not in hidden}
        restored = {index for index in hidden if draws[index].track in needed - kept}
        if not restored:
            break
        hidden -= restored
    return [d for index, d in enumerate(draws) if index not in hidden]


def replay_sample(frames: Sequence[Sequence["PartDraw"]], inked: Sequence[bool], seen: set) -> List[int]:
    """The frames of a recorded clip that a part-first publish paints to check
    its record against its paint: the middle one, where a clip's effect is
    usually under way, and the first, each only where it draws a track that no
    painted frame drew yet (``seen``, which this adds to), or draws one
    mirrored or faded for the first time. A frame
    that is only recorded comes back blank, so the first with ink on it
    (``inked``) is painted too. A paint outside the seams in one of them sends
    the sheet back to painting (`sheet_build._part_first_rows`)."""
    if not frames:
        return []

    def drawn(index):
        return {(d.track, d.scale[0] < 0.0, d.scale[1] < 0.0, d.opacity < 1.0) for d in frames[index]}

    chosen = set()
    for index in (len(frames) // 2, 0):
        if not drawn(index) <= seen:
            chosen.add(index)
            seen |= drawn(index)
    if any(inked):
        chosen.add(list(inked).index(True))
    return sorted(chosen)


#: How many frames of each changed part the replay check redraws. The change of a
#: part is the same in every frame that draws it, so the first, middle and last
#: of them tell; all 2,538 frames of Scout cost more time than his art did.
CHECKED_FRAMES = 3


def _frames_to_check(flipbook: "PartFlipbook", keys, parts=None) -> List[Tuple[str, int]]:
    """A few of ``keys`` for each of ``parts`` (each part, when None) that they draw."""
    drawn: Dict[int, List[Tuple[str, int]]] = {}
    for row, index in keys:
        for part in {d.part for d in flipbook.clips[row][1][index]}:
            if parts is None or part in parts:
                drawn.setdefault(part, []).append((row, index))
    chosen = {frames[at * (len(frames) - 1) // max(1, CHECKED_FRAMES - 1)]
              for frames in drawn.values() for at in range(CHECKED_FRAMES)}
    return sorted(chosen)


class _Passed:
    """The frames that passed the replay check, by the draws that passed.

    The same draws against the same reference give the same answer. A frame
    that is painted after its check has another reference."""

    def __init__(self, original: PartFlipbook, painted: Collection):
        self.painted = painted
        self.kept: Dict[Tuple[str, int], tuple] = {}
        self.images: Dict[int, Image.Image] = {}
        self.original = original

    def signature(self, flipbook: PartFlipbook, key) -> tuple:
        row, index = key
        parts = flipbook.parts
        return (key in self.painted, flipbook.placement, flipbook.bilinear, flipbook.opacity_of(row, index),
                tuple((id(parts[d.part].image), parts[d.part].pivot, d.at, d.rotation, d.scale, d.opacity, d.tint)
                      for d in flipbook.clips[row][1][index]))

    def add(self, flipbook: PartFlipbook, key) -> None:
        for d in flipbook.clips[key[0]][1][key[1]]:
            image = flipbook.parts[d.part].image
            self.images[id(image)] = image  # An ID is unique only while its image is alive.
        self.kept[key] = self.signature(flipbook, key)

    def __call__(self, flipbook: PartFlipbook, key) -> bool:
        now = self.signature(flipbook, key)
        # A frame without paint is its own recording drawn again.
        return self.kept.get(key) == now or not now[0] and self.signature(self.original, key) == now


def _replay_failures(flipbook: "PartFlipbook", rendered: Mapping[Tuple[str, int], Image.Image]) -> List[str]:
    """The frames ``flipbook`` does not redraw within the replay guard's bounds."""
    passed = _PASSED.get()
    failing = []
    for key in rendered:
        if passed is not None and not flipbook.rects and passed(flipbook, key):
            continue
        if _replay_mismatch(flipbook, key, rendered[key]):
            failing.append(f"{key[0]}:{key[1]}")
        elif passed is not None:
            passed.add(flipbook, key)
    return failing


def _replay_mismatch(flipbook: PartFlipbook, key: Tuple[str, int], frame: Image.Image) -> bool:
    replayed = flipbook.recompose(*key)
    if flipbook.placement == PLACEMENT_SNAPPED:
        return _max_channel_difference(replayed, frame) > REPLAY_ROUNDING
    wrong, blob = replay_measure(frame, replayed, **CONTINUOUS_REPLAY_TOLERANCE)
    return wrong > CONTINUOUS_REPLAY_PARITY or blob > CONTINUOUS_REPLAY_BLOB


#: A withdrawal looks at this many failing frames, so a search for them ends there.
FAILURES_READ = 6


class _NearReplayChecks:
    """Reuse checks within one near-part search and its fixed paint references."""

    def __init__(self, flipbook: PartFlipbook, references):
        self.references = references
        self.images = {id(part.image): part.image for part in flipbook.parts}
        self.answers = OrderedDict()
        self.compared = self.reused = 0

    def failures(self, flipbook: PartFlipbook, keys) -> List[str]:
        if flipbook.rects:
            return _replay_failures(flipbook, _FrameSubset(self.references, keys))
        rasters = [(id(part.image), part.pivot) for part in flipbook.parts]
        settings = (flipbook.frame_size, flipbook.feet, flipbook.placement, flipbook.bilinear)
        failing = []
        for key in keys:
            row, index = key
            draws = flipbook.clips[row][1][index]
            signature = (
                key, settings, flipbook.opacity_of(row, index), flipbook.tweens.get(row),
                tuple((rasters[d.part], d.at, d.rotation, d.scale, d.opacity, d.tint, d.track) for d in draws),
            )
            if signature in self.answers:
                self.reused += 1
                mismatch = self.answers[signature]
                self.answers.move_to_end(signature)
            else:
                self.compared += 1
                mismatch = _replay_mismatch(flipbook, key, self.references[key])
                # Near sharing uses the same rasters. Keep a result only
                # while each raster's identity is held by this search.
                if all(rasters[d.part][0] in self.images for d in draws):
                    self.answers[signature] = mismatch
                    if len(self.answers) > 1024:
                        self.answers.popitem(last=False)
            if mismatch:
                failing.append(f"{row}:{index}")
                if len(failing) == FAILURES_READ:
                    break
            elif passed := _PASSED.get():
                passed.add(flipbook, key)
        return failing


def _merge_rigid_neighbours(flipbook: "PartFlipbook") -> "PartFlipbook":
    """``flipbook`` with every always-rigid pair of neighbouring draws made one
    draw of one composited part, or ``flipbook`` itself when there is none.

    A pair is the draw of track A and the draw right after it, of track B, when
    in EVERY frame that draws A: B follows it, nothing else is painted between
    them (they are consecutive), and B sits at the same place in A's frame —
    the same turn, scale and opacity, at the same offset. Carl Stargan's hair
    rides his head like that. Composited once offline, the pair is one draw a
    frame instead of two (Jon, 2026-10-03: "parts that are always rigid don't
    need to be composed").

    Kept exact: the two rasters are composited at a whole texel of each other
    (no resample), and a snapped flipbook merges only pairs that never turn
    (a snapped part is turned on its own at frame resolution). Merging repeats,
    so a chain of rigid pieces becomes one part. The caller replays every
    frame and keeps the unmerged flipbook if any frame changes.

    A child at the same pivot and angle can merge into its direct parent.
    The parent keeps its track and takes the child's descendants. Both
    draws must have full opacity, unit scale, and white tint in every pose.
    Keep the parent in the hierarchy so its transform can tween across
    raster changes.
    """
    from dataclasses import replace as _replace

    def relation(a: PartDraw, b: PartDraw):
        c, s_ = math.cos(-a.rotation), math.sin(-a.rotation)
        dx, dy = b.at[0] - a.at[0], b.at[1] - a.at[1]
        return (
            round(b.rotation - a.rotation, 6),
            round(c * dx - s_ * dy, 3),
            round(s_ * dx + c * dy, 3),
            a.scale,
            b.scale,
            round(a.opacity, 4),
            round(b.opacity, 4),
        )

    parts = list(flipbook.parts)
    index = {(p.image.size, p.pivot, p.image.tobytes(), p.family): i for i, p in enumerate(parts)}
    composites: Dict[Tuple[int, int, Tuple[float, float]], Optional[int]] = {}

    def composite(a_part: int, b_part: int, offset: Tuple[float, float]) -> Optional[int]:
        """Part ``b`` drawn at ``offset`` (pivot to pivot, in ``a``'s frame,
        unturned) over part ``a``, as one part with ``a``'s pivot; ``None``
        when ``b`` lands between texels."""
        key = (a_part, b_part, offset)
        if key in composites:
            return composites[key]
        a, b = parts[a_part], parts[b_part]
        bx = a.pivot[0] + offset[0] - b.pivot[0]
        by = a.pivot[1] + offset[1] - b.pivot[1]
        if abs(bx - round(bx)) > 1e-3 or abs(by - round(by)) > 1e-3:
            composites[key] = None
            return None
        bx, by = int(round(bx)), int(round(by))
        x0, y0 = min(0, bx), min(0, by)
        x1, y1 = max(a.image.width, bx + b.image.width), max(a.image.height, by + b.image.height)
        image = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        image.alpha_composite(a.image, (-x0, -y0))
        image.alpha_composite(b.image, (bx - x0, by - y0))
        pivot = (a.pivot[0] - x0, a.pivot[1] - y0)
        made = {"family": a.family | b.family}
        if a.paint or b.paint:
            made["paint"] = recolour.stacked(a.paint, b.paint, b.image, image.size, (-x0, -y0), (bx - x0, by - y0))
        key_of = (image.size, pivot, image.tobytes(), made["family"])
        found = index.get(key_of)
        if found is None:
            found = len(parts)
            parts.append(PartRaster(f"{a.name}+{b.name}", image, pivot, **made))
            index[key_of] = found
        composites[key] = found
        return found

    from .part_hierarchy import mounted_tracks

    pose_bindings = mounted_tracks(flipbook.clips)
    head_tracks = set(flipbook.head_tracks)
    parents = dict(flipbook.track_parents)

    def candidates(clips) -> Dict[str, Tuple[str, tuple]]:
        protected = set(parents) | set(parents.values()) | flipbook.pose_tracks | pose_bindings

        def can_merge(a, b):
            if (a in head_tracks) != (b in head_tracks):
                return False
            if b in flipbook.pose_tracks or a in pose_bindings or b in pose_bindings:
                return False
            if parents.get(b) != a:
                return a not in protected and b not in protected
            return a in parents or any(child != b and owner in (a, b) for child, owner in parents.items())

        follows: Dict[Optional[str], set] = {}
        for _duration, frames in clips.values():
            for draws in frames:
                for i, d in enumerate(draws):
                    nxt = draws[i + 1] if i + 1 < len(draws) else None
                    follows.setdefault(d.track, set()).add(None if nxt is None else (nxt.track, relation(d, nxt)))
        # ⛔ The SAME turn, not a constant difference: `composite` pastes the
        # second raster unturned, so a pair turned apart (Sanic's quills) would
        # replay wrong and the guard would refuse every merge with it.
        rigid = {
            a: next(iter(after))
            for a, after in follows.items()
            if a is not None
            and len(after) == 1
            and None not in after
            and next(iter(after))[0] not in (None, a)
            and can_merge(a, next(iter(after))[0])
            and next(iter(after))[1][0] == 0.0
            # ⛔ Unscaled, both: `composite` pastes rasters as stored, so a
            # mirrored draw (lossless sharing) would be pasted unmirrored.
            and next(iter(after))[1][3] == (1.0, 1.0)
            and next(iter(after))[1][4] == (1.0, 1.0)
        }
        if flipbook.placement == PLACEMENT_SNAPPED:
            turning = {d.track for _d, frames in clips.values() for draws in frames for d in draws if d.rotation != 0.0}
            rigid = {a: rb for a, rb in rigid.items() if a not in turning and rb[0] not in turning}
        return rigid

    def merged_pair(clips, a: str, b: str, rel: tuple, retain_parent: bool):
        out_clips = {}
        progress = False
        for row, (duration, frames) in clips.items():
            new_frames = []
            for draws in frames:
                out: List[PartDraw] = []
                i = 0
                while i < len(draws):
                    d = draws[i]
                    if d.track == a and i + 1 < len(draws) and draws[i + 1].track == b:
                        child = draws[i + 1]
                        # The same frame lets descendants use A as their parent.
                        if retain_parent and (d.at != child.at or d.rotation != child.rotation
                                              or d.opacity != 1.0 or child.opacity != 1.0
                                              or d.tint != (1., 1., 1.) or child.tint != (1., 1., 1.)):
                            return None
                        joined = composite(d.part, child.part, (rel[1], rel[2]))
                        if retain_parent and joined is None:
                            return None
                        if joined is not None:
                            out.append(_replace(d, part=joined, track=a if retain_parent else f"{a}+{b}"))
                            i += 2
                            progress = True
                            continue
                    out.append(d)
                    i += 1
                new_frames.append(out)
            out_clips[row] = (duration, new_frames)
        return out_clips if progress else None

    def texels(clips) -> int:
        used = {d.part for _d, frames in clips.values() for draws in frames for d in draws}
        return sum(parts[i].image.width * parts[i].image.height for i in used)

    # ⛔ A COMPOSITE DUPLICATES PIXELS when its pieces are still drawn apart
    # elsewhere (Mary-O's part pages grew past their ceiling, 2026-10-03). A
    # pair is merged only when the parts it leaves drawn hold no more texels
    # than before (none: slack compounds over many pairs): fewer draws, never
    # more memory.
    clips = {row: (duration, [list(draws) for draws in frames]) for row, (duration, frames) in flipbook.clips.items()}
    changed = False
    while True:
        progress = False
        for a, (b, rel) in candidates(clips).items():
            retain_parent = parents.get(b) == a
            trial = merged_pair(clips, a, b, rel, retain_parent)
            if trial is not None and texels(trial) <= texels(clips):
                clips, progress, changed = trial, True, True
                if a in head_tracks and not retain_parent:
                    head_tracks.add(f"{a}+{b}")
                if retain_parent:
                    del parents[b]
                    parents = {child: a if parent == b else parent for child, parent in parents.items()}
        if not progress:
            break
    if not changed:
        return flipbook
    used = sorted({d.part for _d, frames in clips.values() for draws in frames for d in draws})
    remap = {old: new for new, old in enumerate(used)}
    clips = {
        row: (duration, [[_replace(d, part=remap[d.part]) for d in draws] for draws in frames])
        for row, (duration, frames) in clips.items()
    }
    return _replace(flipbook, parts=[parts[i] for i in used], clips=clips, track_parents=parents,
                    head_tracks=frozenset(head_tracks), rects=[], pages=[])


#: The lossless transforms of a raster (PIL transpose ops): the linear part
#: ``L`` of the map of a continuous point of the source onto the transposed
#: raster, ``q = L p + t`` (+y down). ``t`` is ``_lossless_map``'s.
_LOSSLESS = {
    Image.Transpose.FLIP_LEFT_RIGHT: (-1, 0, 0, 1),
    Image.Transpose.FLIP_TOP_BOTTOM: (1, 0, 0, -1),
    Image.Transpose.ROTATE_180: (-1, 0, 0, -1),
    Image.Transpose.ROTATE_90: (0, 1, -1, 0),
    Image.Transpose.ROTATE_270: (0, -1, 1, 0),
    Image.Transpose.TRANSPOSE: (0, 1, 1, 0),
    Image.Transpose.TRANSVERSE: (0, -1, -1, 0),
}


def _lossless_map(op, size: Tuple[int, int]):
    """``(L, t)`` of ``op`` on a raster of ``size``: a continuous source point
    ``p`` lands at ``L p + t`` in the transposed raster. ``t`` moves the
    transformed box back onto the origin. ``None`` is the identity (the same
    pixels at another pivot)."""
    if op is None:
        return (1, 0, 0, 1), (0.0, 0.0)
    a, b, c, d = _LOSSLESS[op]
    w, h = size
    corners = [(a * x + b * y, c * x + d * y) for x in (0, w) for y in (0, h)]
    return (a, b, c, d), (-min(x for x, _ in corners), -min(y for _, y in corners))


def _share_transformed_parts(flipbook: "PartFlipbook") -> "PartFlipbook":
    """``flipbook`` with every part whose pixels are another part's mirrored or
    turned a quarter (a lossless transform) drawn as that part with the
    transform on its draw; ``flipbook`` itself when there is none.

    Jon, 2026-10-04: anything a zero-cost flip or quarter turn reproduces with
    no visual loss is ONE source with a transform on top. A raster equal to a
    transpose of an earlier one is dropped; each draw of it draws the earlier
    raster with ``M = R S L`` (its own turn and scale, then the transform),
    split back into a turn and a signed scale. Compared trimmed to the drawn
    extent, so padding and pivot do not hide a match. A snapped flipbook is
    left alone (its draws are never scaled).

    ⛔ In a tweened clip, two frames of a track that drew DIFFERENT parts held
    still between them; sharing could make them one part and start an
    interpolation through a flip (scale -1 to 1 squashes through zero). Such a
    part is not shared.
    """
    if flipbook.placement == PLACEMENT_SNAPPED:
        return flipbook
    parts = list(flipbook.parts)
    tracked = {d.part for _duration, frames in flipbook.clips.values() for draws in frames for d in draws if d.track is not None}
    protected = flipbook.hierarchy_tracks()
    pinned = {d.part for _, frames in flipbook.clips.values() for frame in frames for d in frame if d.track in protected}
    pose_parts = flipbook.tweened_pose_parts()
    seen: Dict[Tuple[Tuple[int, int], bytes], List[int]] = {}
    source_of: Dict[int, tuple] = {}

    def source(i, key, op):
        """The first part seen with pixels ``key`` that part i can be drawn
        from under ``op`` (keeping a tracked part's pivot: `_pivot_kept`)."""
        for match in seen.get(key, ()):
            if parts[i].family != parts[match].family:
                continue
            # A raster turn changes the angle used by the pose tween.
            if i in pose_parts and op is not None:
                continue
            # The parent frame is a joint. A rotated atlas source or shifted
            # pivot would change that frame, even if its pixels are identical.
            if i in pinned:
                if op is not None or parts[i].pivot != parts[match].pivot or parts[i].image.size != parts[match].image.size:
                    continue
                if parts[i].image.tobytes() != parts[match].image.tobytes():
                    continue
            if i not in tracked or _pivot_kept(parts[i], parts[match], op, (0, 0)):
                return match
        return None

    for i, part in enumerate(parts):
        crop, _box = _trimmed(part.image)
        key = (crop.size, crop.tobytes())
        # The same pixels at another pivot or padding: the recorder keys a part
        # by its pivot too, so these slip past it (18% of the player robot's
        # texels after its effects became pieces, 2026-10-04).
        match = source(i, key, None)
        if match is not None:
            source_of[i] = (match, None, (0, 0), (1.0, 1.0, 1.0))
            continue
        for op in _LOSSLESS:
            turned = crop.transpose(op)
            # op(part i) is a seen part, so part i is the INVERSE of op applied
            # to it (only the quarter turns differ).
            inverse = {Image.Transpose.ROTATE_90: Image.Transpose.ROTATE_270,
                       Image.Transpose.ROTATE_270: Image.Transpose.ROTATE_90}.get(op, op)
            match = source(i, (turned.size, turned.tobytes()), inverse)
            if match is not None:
                source_of[i] = (match, inverse, (0, 0), (1.0, 1.0, 1.0))
                break
        else:
            seen.setdefault(key, []).append(i)
    return _drawn_from_sources(flipbook, source_of)


def _trimmed(image: Image.Image):
    """``image`` cut to its drawn extent, and that box."""
    box = image.getchannel("A").getbbox() or (0, 0, 1, 1)
    return image.crop(box), box


def _drawn_from_sources(flipbook: "PartFlipbook", source_of: Dict[int, tuple]) -> "PartFlipbook":
    """``flipbook`` with each part ``r`` in ``source_of`` drawn from its source
    instead: ``source_of[r] = (src, op, (dx, dy), tint)`` says r's drawn extent
    is ``op`` applied to src's (``None``: as is), lying ``(dx, dy)`` texels into
    it, in src's colours multiplied by ``tint``. ``flipbook`` itself when none
    survives the tween guard.

    Each draw of r draws src with ``M = R S L`` (its own turn and scale, then
    the transform), split back into a turn and a signed scale, and its tint
    multiplied by the source's.

    ⛔ In a tweened clip, two frames of a track that drew DIFFERENT parts held
    still between them; sharing could make them one part and start an
    interpolation through a flip (scale -1 to 1 squashes through zero). Such a
    part is not shared.
    """
    from dataclasses import replace as _replace

    parts = list(flipbook.parts)
    source_of = dict(source_of)

    def redraw(d: PartDraw) -> PartDraw:
        src, op, offset, tint = source_of[d.part]
        return _redrawn(d, parts[d.part], parts[src], src, op, offset, tint)

    def shared_clips(sources):
        return {
            row: (duration, [[redraw(d) if d.part in sources else d for d in draws] for draws in frames])
            for row, (duration, frames) in flipbook.clips.items()
        }

    clips = flipbook.clips
    while source_of:
        clips = shared_clips(source_of)
        refused = set()
        for row, (_duration, frames) in flipbook.clips.items():
            if row not in flipbook.tweens:
                continue
            new_frames = clips[row][1]
            for index, draws in enumerate(frames):
                nxt = (index + 1) % len(frames)
                before = {d.track: d.part for d in frames[nxt] if d.track is not None}
                after = {d.track: d.part for d in new_frames[nxt] if d.track is not None}
                for old, new in zip(draws, new_frames[index]):
                    if old.track in before and before[old.track] != old.part and after[old.track] == new.part:
                        refused.update(p for p in (old.part, before[old.track]) if p in source_of)
        if not refused:
            break
        for part in refused:
            source_of.pop(part)
    if not source_of:
        return flipbook
    used = sorted({d.part for _d, frames in clips.values() for draws in frames for d in draws})
    remap = {old: new for new, old in enumerate(used)}
    clips = {
        row: (duration, [[d if remap[d.part] == d.part else _replace(d, part=remap[d.part]) for d in draws] for draws in frames])
        for row, (duration, frames) in clips.items()
    }
    return _replace(flipbook, parts=[parts[i] for i in used], clips=clips, rects=[], pages=[])


def _pivot_in_source(r_img: PartRaster, p_img: PartRaster, op, offset) -> Tuple[float, float]:
    """The point of ``p_img`` (its own pixels) that is ``r_img``'s pivot, when
    r's drawn extent is ``op`` applied to p's lying ``offset`` texels into it
    (``_redrawn``)."""
    ox, oy = offset
    p_crop, p_box = _trimmed(p_img.image)
    _r_crop, r_box = _trimmed(r_img.image)
    (la, lb, lc, ld), (tx, ty) = _lossless_map(op, p_crop.size)
    # A point of P (its own pixels) in R's pixels:
    #   q = L (p - p_box0) + t + offset + r_box0.
    # R's pivot r comes from P's point p_r = L^-1 (r - r_box0 - offset - t) + p_box0.
    rx, ry = r_img.pivot[0] - r_box[0] - ox - tx, r_img.pivot[1] - r_box[1] - oy - ty
    det = la * ld - lb * lc
    return (ld * rx - lb * ry) / det + p_box[0], (-lc * rx + la * ry) / det + p_box[1]


#: How far (texels) a source's own pivot may land from the pivot of a TRACKED
#: part drawn from it. A track's draw is placed at its part's pivot, and the
#: runtime poses it there: a limb part's pivot is its joint (Scout's arms turn
#: about their shoulders in a hold, a swing, a blend). Scout's far upper arm,
#: drawn as its near twin turned a half, hung its pivot on the elbow, and every
#: pose turned the arm about the wrong end while every frame still replayed.
SHARED_PIVOT_TOLERANCE = 0.5


def _pivot_kept(r_img: PartRaster, p_img: PartRaster, op, offset) -> bool:
    """Whether ``p_img`` drawn as ``r_img`` (``_redrawn``) keeps r's pivot:
    p's own pivot lands on it (`SHARED_PIVOT_TOLERANCE`)."""
    ix, iy = _pivot_in_source(r_img, p_img, op, offset)
    return math.hypot(p_img.pivot[0] - ix, p_img.pivot[1] - iy) <= SHARED_PIVOT_TOLERANCE


def _redrawn(d: PartDraw, r_img: PartRaster, p_img: PartRaster, src: int, op, offset, tint) -> PartDraw:
    """Draw ``d`` (of the part ``r_img``) as the part ``src`` (``p_img``): r's
    drawn extent is ``op`` applied to p's, lying ``offset`` texels into r's, in
    p's colours times ``tint`` (``_drawn_from_sources``)."""
    from dataclasses import replace as _replace

    (la, lb, lc, ld), _t = _lossless_map(op, _trimmed(p_img.image)[0].size)
    ix, iy = _pivot_in_source(r_img, p_img, op, offset)
    c, s = math.cos(d.rotation), math.sin(d.rotation)
    # M = R S L.
    rs = (c * d.scale[0], -s * d.scale[1], s * d.scale[0], c * d.scale[1])
    m = (
        rs[0] * la + rs[1] * lc, rs[0] * lb + rs[1] * ld,
        rs[2] * la + rs[3] * lc, rs[2] * lb + rs[3] * ld,
    )
    # P's own pivot lands where R's draw put the point ix, iy.
    dx, dy = p_img.pivot[0] - ix, p_img.pivot[1] - iy
    at = (d.at[0] + m[0] * dx + m[1] * dy, d.at[1] + m[2] * dx + m[3] * dy)
    tinted = tuple(round(a * b, 4) for a, b in zip(d.tint, tint))
    if op is None:
        # The same pixels at another place: only the draw's place (and
        # colour) moves (recomposed, its turn and scale would come back a
        # float off).
        return _replace(d, part=src, at=at, tint=tinted)
    # Split M = R(theta) diag(sx, sy): the first column is sx times the
    # turn's first column.
    sx = math.hypot(m[0], m[2])
    theta = math.atan2(m[2], m[0])
    ct, st = math.cos(theta), math.sin(theta)
    sy = -st * m[1] + ct * m[3]
    assert abs(ct * m[1] + st * m[3]) < 1e-6, "a lossless transform keeps the axes square"
    # A lossless transform of a draw scaled by +-1 is scaled by exactly +-1
    # (the published table writes what it is given; a 0.9999999 would not
    # read back as written).
    sx, sy = (round(v) if abs(abs(v) - 1.0) < 1e-9 else v for v in (sx, sy))
    return _replace(d, part=src, at=at, rotation=theta, scale=(sx, sy), tint=tinted)


#: A near twin's covered pixels whose alpha may differ by more than 48 levels
#: (an anti-aliased edge one texel over), as a share. These gates only NOMINATE
#: a twin; the replay guard decides (`_withdrawn_until_replayed`). Sybil's limbs,
#: painted a fraction of a pixel off centre, are their own mirrors to 2.3% and
#: an RMS of 6.7 and were never nominated at 2% and 6 (2026-10-04).
NEAR_ALPHA_MISMATCH = 0.04
#: A near twin's colour residual after its tint, RMS over pixels both draw
#: opaque, in levels; and the 99th percentile, so a missing eye or seam (a
#: local difference) is not averaged away.
NEAR_RMS = 10.0
NEAR_P99 = 32.0
#: A tint brighter than this is not a tint: the source is the brighter twin.
NEAR_MAX_TINT = 1.02
#: Pixels that are looked at before a large pair is compared whole.
NEAR_SAMPLE = 2048

#: target -> track names whose parts are never drawn from a near twin: the
#: author's way to keep two parts apart that the tolerance would join (a left
#: glove a shade off on purpose). Art that diverges beyond the tolerance is
#: kept apart without asking. ``keep_distinct`` registers.
DISTINCT_TRACKS: Dict[str, set] = {}


def keep_distinct(target: str, *tracks: str) -> None:
    """Keep the parts of ``tracks`` of ``target`` their own rasters: never drawn
    from a near twin (mirror, quarter turn, shade), however close they come.
    Call at the character module's import."""
    DISTINCT_TRACKS.setdefault(target, set()).update(tracks)


def _axes_of(op) -> Tuple[bool, bool, bool]:
    """Whether ``op`` swaps rows with columns, and whether the result's rows and
    its columns then run backwards. Read off a marked image, not a table."""
    marked = Image.new("L", (2, 3))
    marked.putdata([0, 1, 2, 3, 4, 5])
    out = marked.transpose(op)
    turned = out.size == (3, 2)
    first = out.getpixel((0, 0))
    row, col = divmod(first, 2)
    return (turned, col == 1, row == 2) if turned else (turned, row == 2, col == 1)


_AXES_OF = {op: _axes_of(op) for op in _LOSSLESS}


def _near_sources(flipbook: "PartFlipbook", distinct=frozenset()) -> Dict[int, tuple]:
    """Each part that is, within the tolerance, a lossless transform of a
    brighter part shifted at most a texel, in that part's colours times a tint:
    ``{part: (src, op, (dx, dy), tint)}``. Parts drawn by a ``distinct`` track
    are never drawn from another."""
    import numpy as np

    parts = flipbook.parts
    pose_parts = flipbook.tweened_pose_parts()
    tracks_of: Dict[int, set] = {}
    for _duration, frames in flipbook.clips.values():
        for draws in frames:
            for d in draws:
                tracks_of.setdefault(d.part, set()).add(d.track)
    crops = [_trimmed(p.image)[0] for p in parts]

    def tracked(i):
        return any(t is not None for t in tracks_of.get(i, ()))

    def brightness(i):
        a = np.asarray(crops[i], dtype=np.float32)
        w = a[..., 3]
        return float((a[..., :3].mean(-1) * w).sum() / max(1.0, w.sum()))

    def profile(i):
        """Per row and per column: pixels of alpha 249 up, and of alpha above
        200; and the covered count."""
        a = np.asarray(crops[i])[..., 3]
        solid, firm = a >= 249, a > 200
        return ((solid.sum(1), firm.sum(1)), (solid.sum(0), firm.sum(0)), int((a > 0).sum()))

    profiles = [profile(i) for i in range(len(parts))]

    def may_match(i, j, op):
        """False only where no alignment `compare` tries can pass its alpha gate.

        A pixel of alpha 249 up over one of 200 or less differs by more than
        48. So a row with more solid pixels in one part than firm ones in the
        other has at least that many mismatches, whatever the columns do."""
        rows, cols, covered = profiles[i]
        r_rows, r_cols, r_covered = profiles[j]
        if op is not None:
            # Where a lone row and column of the transposed source come from.
            turned, flip_rows, flip_cols = _AXES_OF[op]
            if turned:
                rows, cols = cols, rows
            if flip_rows:
                rows = (rows[0][::-1], rows[1][::-1])
            if flip_cols:
                cols = (cols[0][::-1], cols[1][::-1])
        limit = NEAR_ALPHA_MISMATCH * (covered + r_covered)
        for (ps, pf), (rs, rf) in ((rows, r_rows), (cols, r_cols)):
            n = max(len(ps), len(rs)) + 2
            r_solid, r_firm = np.zeros(n, int), np.zeros(n, int)
            r_solid[1:1 + len(rs)], r_firm[1:1 + len(rf)] = rs, rf
            fits = False
            for at in (0, 1, 2):
                if at + len(ps) > n:
                    continue
                p_solid, p_firm = np.zeros(n, int), np.zeros(n, int)
                p_solid[at:at + len(ps)], p_firm[at:at + len(pf)] = ps, pf
                least = np.maximum(p_solid - r_firm, 0).sum() + np.maximum(r_solid - p_firm, 0).sum()
                if least <= limit:
                    fits = True
                    break
            if not fits:
                return False
        return True

    order = sorted(range(len(parts)), key=lambda i: (-brightness(i), i))
    kept: List[int] = []
    by_size: Dict[Tuple[int, int], List[int]] = {}
    found: Dict[int, tuple] = {}

    def compare(src: int, op, ra):
        """(dx, dy, tint, score) of the best alignment, or None.

        Alpha decides nearly every alignment, so it is compared alone, in
        bytes. The colours are laid out only for an alignment that passes."""
        p = crops[src] if op is None else crops[src].transpose(op)
        pa8 = np.asarray(p)
        (ph, pw), (rh, rw) = pa8.shape[:2], ra.shape[:2]
        h, w = max(ph, rh) + 2, max(pw, rw) + 2
        r_alpha, p_alpha = np.zeros((h, w), np.int16), np.zeros((h, w), np.int16)
        r_alpha[1:1 + rh, 1:1 + rw] = ra[..., 3]
        r_solid = r_alpha > 0
        # A few pixels show that most alignments are hopeless. A match has at
        # most `NEAR_ALPHA_MISMATCH` of its pixels wrong, and a colour error of
        # `NEAR_RMS`; one refused here is over six deviations past them.
        sampled = h * w > 4 * NEAR_SAMPLE
        if sampled:
            spots = np.random.default_rng(h * 65536 + w).integers(0, h * w, NEAR_SAMPLE)
            ys_s, xs_s = np.divmod(spots, w)
            r_near = r_alpha[ys_s, xs_s]
            p_padded = np.zeros((h + 2, w + 2, 4), np.uint8)
            p_padded[2:2 + ph, 2:2 + pw] = pa8

        def hopeless(dy, dx):
            near = p_padded[ys_s + 1 + dy, xs_s + 1 + dx]
            alpha = near[:, 3].astype(np.int16)
            count = int(np.count_nonzero((alpha > 0) | (r_near > 0)))
            likely = NEAR_ALPHA_MISMATCH * count
            if np.count_nonzero(np.abs(alpha - r_near) > 48) > likely + 6.0 * likely ** 0.5 + 6.0:
                return True
            both = (alpha > 200) & (r_near > 200)
            n = int(both.sum())
            if n < 256:
                return False
            s = near[both, :3].astype(np.float32)
            t_ = ra[ys_s[both] - 1, xs_s[both] - 1, :3]
            # The tint that fits these pixels best errs least on them.
            k = (s * t_).sum(0) / np.maximum((s * s).sum(0), 1e-6)
            square = float(((t_ - s * k) ** 2).mean())
            return square > NEAR_RMS ** 2 + 6.0 * (NEAR_RMS ** 2 * 255.0 ** 2 / n) ** 0.5

        best = None
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                y0, x0 = 1 - dy, 1 - dx
                if y0 + ph > h or x0 + pw > w:
                    continue
                if sampled and hopeless(dy, dx):
                    continue
                p_alpha.fill(0)
                p_alpha[y0:y0 + ph, x0:x0 + pw] = pa8[..., 3]
                count = int(np.count_nonzero((p_alpha > 0) | r_solid))
                if count < 16:
                    continue
                # A pixel that differs by more than 48 is covered by one of them.
                mismatch = int(np.count_nonzero(np.abs(p_alpha - r_alpha) > 48)) / count
                if mismatch > NEAR_ALPHA_MISMATCH:
                    continue
                both = (p_alpha > 200) & (r_alpha > 200)
                if both.sum() < 8:
                    continue
                ys, xs = np.nonzero(both)
                s = pa8[ys - y0, xs - x0, :3].astype(np.float32)
                t_ = ra[ys - 1, xs - 1, :3]
                ident = np.abs(t_ - s)
                if np.sqrt((ident ** 2).mean()) <= NEAR_RMS and np.percentile(ident, 99) <= NEAR_P99:
                    tint = (1.0, 1.0, 1.0)
                    resid = ident
                else:
                    k = (s * t_).sum(0) / np.maximum((s * s).sum(0), 1e-6)
                    if (k > NEAR_MAX_TINT).any():
                        continue
                    tint = tuple(float(min(1.0, round(v, 3))) for v in k)
                    resid = np.abs(t_ - s * np.array(tint, np.float32))
                    if np.sqrt((resid ** 2).mean()) > NEAR_RMS or np.percentile(resid, 99) > NEAR_P99:
                        continue
                score = (mismatch, float(np.sqrt((resid ** 2).mean())))
                if best is None or score < best[3]:
                    # R's crop pixel (u, v) is P's transposed pixel (u + dx, v + dy)
                    # shifted back: P sits (-dx, -dy) into R's crop.
                    best = (-dx, -dy, tint, score)
        return best

    for j in order:
        if tracks_of.get(j, set()) & distinct:
            kept.append(j)
            by_size.setdefault(tuple(sorted(crops[j].size)), []).append(j)
            continue
        size = tuple(sorted(crops[j].size))
        candidates = [i for dw in (-1, 0, 1) for dh in (-1, 0, 1)
                      for i in by_size.get((size[0] + dw, size[1] + dh), ()) if parts[i].family == parts[j].family]
        best = None
        ra = np.asarray(crops[j], dtype=np.float32) if candidates else None
        for i in candidates:
            for op in [None] if j in pose_parts else [None, *_LOSSLESS]:
                if not may_match(i, j, op):
                    continue
                hit = compare(i, op, ra)
                if hit and tracked(j) and not _pivot_kept(parts[j], parts[i], op, hit[:2]):
                    continue
                if hit and (best is None or hit[3] < best[1][3]):
                    best = ((i, op), hit)
        if best:
            (i, op), (dx, dy, tint, _score) = best
            found[j] = (i, op, (dx, dy), tint)
        else:
            kept.append(j)
            by_size.setdefault(size, []).append(j)
    return found


#: Draws a frame may reach when symmetric parts are split into halves (each
#: split adds a draw wherever the part is drawn). Below `REALIZE_MAX_DRAWS`:
#: a draw is a sprite per body in the game.
SPLIT_DRAW_BUDGET = 40

#: Texels each half of a split part reaches past its axis. A half drawn
#: turned or between pixels is resampled, and at a bare cut the filter reads
#: the transparent texel beyond it: the two halves met along a faint seam (a
#: blob of 8, 10% of a turned capsule's pixels, 2026-10-04). Overlapping by
#: the filter's reach, each half's edge falls under the other's interior.
SPLIT_OVERLAP = 2


def _split_symmetric_parts(flipbook: "PartFlipbook", rendered, distinct=frozenset()) -> "PartFlipbook":
    """``flipbook`` with each part that is (within the near tolerance) its own
    left-right or top-bottom mirror stored as ONE HALF, drawn twice: as is, and
    mirrored onto the other half. Largest saving first, while every frame stays
    within ``SPLIT_DRAW_BUDGET`` draws; kept only where every frame still
    replays (a split's frames are withdrawn as ``_share_near_parts`` does).

    Jon, 2026-10-04: capsule limbs, bodies, visors and rings are their own
    mirrors (a third of a mite's and Sybil's texels). An odd width shares its
    centre column, drawn by both halves; the replay guard judges what that
    does to its anti-aliased ends. A part drawn by a ``distinct`` track is
    left whole, and art that stops being symmetric stops being split.
    """
    import numpy as np
    from dataclasses import replace as _replace

    if flipbook.placement == PLACEMENT_SNAPPED:
        return flipbook
    parts = list(flipbook.parts)
    uses: Dict[int, List[Tuple[str, int]]] = {}
    tracks_of: Dict[int, set] = {}
    counts: Dict[Tuple[str, int], int] = {}
    for row, (_duration, frames) in flipbook.clips.items():
        for index, draws in enumerate(frames):
            counts[(row, index)] = len(draws)
            for d in draws:
                uses.setdefault(d.part, []).append((row, index))
                tracks_of.setdefault(d.part, set()).add(d.track)
    candidates = []
    for i, part in enumerate(parts):
        if i not in uses or tracks_of.get(i, set()) & distinct:
            continue
        crop, _box = _trimmed(part.image)
        if min(crop.size) < 8:
            continue
        a = np.asarray(crop, dtype=np.float32)
        for op, axis in ((Image.Transpose.FLIP_LEFT_RIGHT, 0), (Image.Transpose.FLIP_TOP_BOTTOM, 1)):
            b = np.asarray(crop.transpose(op), dtype=np.float32)
            covered = (a[..., 3] > 0) | (b[..., 3] > 0)
            if float((np.abs(a[..., 3] - b[..., 3]) > 48)[covered].mean()) > NEAR_ALPHA_MISMATCH:
                continue
            both = (a[..., 3] > 200) & (b[..., 3] > 200)
            diff = np.abs(a[..., :3] - b[..., :3])[both]
            if both.sum() < 8 or np.sqrt((diff ** 2).mean()) > NEAR_RMS or np.percentile(diff, 99) > NEAR_P99:
                continue
            size = crop.size[axis]
            half = min(size, (size + 1) // 2 + SPLIT_OVERLAP)
            saving = (size - half) * crop.size[1 - axis]
            if saving <= 0:
                break
            candidates.append((saving, i, op, axis))
            break
    candidates.sort(key=lambda c: -c[0])
    chosen: Dict[int, tuple] = {}
    over_budget = []
    for saving, i, op, axis in candidates:
        frames = uses[i]
        added: Dict[Tuple[str, int], int] = {}
        for key in frames:
            added[key] = added.get(key, 0) + 1
        if all(counts[key] + n <= SPLIT_DRAW_BUDGET for key, n in added.items()):
            for key, n in added.items():
                counts[key] += n
            chosen[i] = (op, axis)
        else:
            over_budget.append(parts[i].name)
    if over_budget:
        print(f"[part flipbook] {flipbook.target}: symmetric halves over the {SPLIT_DRAW_BUDGET}-draw budget: {over_budget[:8]}", flush=True)

    def split(chosen_now):
        new_parts = list(parts)
        halves: Dict[int, int] = {}
        for i, (op, axis) in chosen_now.items():
            crop, box = _trimmed(parts[i].image)
            size = crop.size[axis]
            half = min(size, (size + 1) // 2 + SPLIT_OVERLAP)
            # Cut from the padded raster, so the half keeps the part's border
            # (the resampling filter's falloff) on every side but the axis.
            image = parts[i].image
            cut = image.crop((0, 0, box[0] + half, image.height) if axis == 0 else (0, 0, image.width, box[1] + half))
            # ⛔ The columns both halves draw (the overlap) are composited twice:
            # a translucent texel (a visor's glass) came out denser and the
            # replay guard withdrew robot's visor, scanlines and body
            # (2026-10-04). Stored at alpha b = 1 - sqrt(1 - a), two copies
            # over each other are exactly a (b + b(1 - b) = a); opaque texels
            # are untouched, and the half stays its own mirror's source.
            import numpy as np

            pixels = np.asarray(cut, dtype=np.float64).copy()
            lo, hi = (box[axis] + size - half, box[axis] + half)
            band = pixels[:, lo:hi] if axis == 0 else pixels[lo:hi, :]
            a = band[..., 3] / 255.0
            band[..., 3] = np.round(255.0 * (1.0 - np.sqrt(np.clip(1.0 - a, 0.0, 1.0))))
            cut = Image.fromarray(pixels.round().astype(np.uint8), "RGBA")
            # ⛔ AND THE CUT SIDE GETS THE BORDER TOO (`PART_BORDER`). Cut flush,
            # the half ended in opaque texels at its rect's edge, and the GPU's
            # filter read the atlas neighbour there: Hunny Horror drew a seam down
            # its body, head and jaw (2026-10-04). The offline replay reads
            # transparent past a raster and never saw it.
            bordered = Image.new("RGBA", (cut.width + PART_BORDER, cut.height) if axis == 0 else (cut.width, cut.height + PART_BORDER), (0, 0, 0, 0))
            bordered.paste(cut, (0, 0))
            cut = bordered
            halves[i] = len(new_parts)
            paint = parts[i].paint and recolour.cut(parts[i].paint, parts[i].image, cut)
            new_parts.append(PartRaster(f"{parts[i].name}/half", cut, parts[i].pivot, paint=paint, family=parts[i].family))
        clips = {}
        for row, (duration, frames) in flipbook.clips.items():
            out_frames = []
            for draws in frames:
                out = []
                for d in draws:
                    if d.part not in chosen_now:
                        out.append(d)
                        continue
                    op, axis = chosen_now[d.part]
                    h = halves[d.part]
                    crop, _box = _trimmed(parts[d.part].image)
                    half_raster = new_parts[h]
                    size = crop.size[axis]
                    half = min(size, (size + 1) // 2 + SPLIT_OVERLAP)
                    out.append(_redrawn(d, parts[d.part], half_raster, h, None, (0, 0), (1.0, 1.0, 1.0)))
                    # (Placed by its drawn extent: the border on the cut side is
                    # transparent and moves nothing.)
                    mirror_offset = (size - half, 0) if axis == 0 else (0, size - half)
                    out.append(
                        _replace(
                            _redrawn(d, parts[d.part], half_raster, h, op, mirror_offset, (1.0, 1.0, 1.0)),
                            track=None if d.track is None else f"{d.track}~mirror",
                        )
                    )
                out_frames.append(out)
            clips[row] = (duration, out_frames)
        used = sorted({d.part for _d, fr in clips.values() for draws in fr for d in draws})
        remap = {old: new for new, old in enumerate(used)}
        clips = {
            row: (duration, [[_replace(d, part=remap[d.part]) for d in draws] for draws in fr])
            for row, (duration, fr) in clips.items()
        }
        return _replace(flipbook, parts=[new_parts[k] for k in used], clips=clips, rects=[], pages=[])

    return _withdrawn_until_replayed(flipbook, rendered, chosen, split, "symmetric halves")


def _withdrawn_until_replayed(flipbook, rendered, chosen: dict, build, label: str = "", *, check=None) -> "PartFlipbook":
    """``build(chosen)`` with the candidates in ``chosen`` (part -> change)
    that keep every frame replaying, or ``flipbook`` when none do.

    A failing frame names its culprits: each candidate drawn in it is tried
    ALONE on the failing frames and withdrawn if it fails there alone; when
    none fails alone (two changes that only fail together), every candidate
    drawn in those frames is withdrawn. Coarse withdrawal (all of a frame's
    candidates at once) dropped every limb split of a character with one bad
    split, since limbs are drawn in every frame.
    """
    chosen = dict(chosen)
    nominated = len(chosen)
    withdrawn = []
    if check is None:
        def check(candidate, keys):
            return _replay_failures(candidate, _FrameSubset(rendered, keys))

    def drawing(parts):
        # Only a frame that draws a changed part can change. Do not retain
        # the images of all these frames in a dictionary.
        return _frames_to_check(flipbook, rendered, parts)

    for _attempt in range(8):
        if not chosen:
            break
        result = build(chosen)
        failing = check(result, drawing(chosen))
        if not failing:
            if label:
                print(f"[part flipbook] {flipbook.target}: {label}: {len(chosen)} of {nominated} kept"
                      + (f"; replay withdrew {[flipbook.parts[p].name for p in withdrawn][:8]}" if withdrawn else ""), flush=True)
            return result
        sample = [(row, int(index)) for row, index in (name.rsplit(":", 1) for name in failing[:FAILURES_READ])]
        suspects = {d.part for row, index in sample for d in flipbook.clips[row][1][index]}
        suspects &= set(chosen)
        culprits = {part for part in suspects if check(build({part: chosen[part]}), sample)}
        for part in culprits or suspects:
            chosen.pop(part, None)
            withdrawn.append(part)
    if label and nominated:
        print(f"[part flipbook] {flipbook.target}: {label}: none of {nominated} kept (replay)", flush=True)
    return flipbook


def _share_near_parts(flipbook: "PartFlipbook", rendered, distinct=frozenset()) -> "PartFlipbook":
    """``flipbook`` with every part that is a NEAR twin of another (mirror,
    quarter turn or the same, a texel over, in a tint: ``_near_sources``) drawn
    from that twin, kept only where every frame still replays its render.

    Jon, 2026-10-04: limbs painted separately are the same shape a pixel apart,
    and a back limb is its front limb darker. Exact sharing never sees them; a
    tolerance does, and the replay guard is the arbiter: a frame that no
    longer replays withdraws the near shares drawn in it, and the rest are
    tried again.
    """
    if flipbook.placement == PLACEMENT_SNAPPED:
        return flipbook
    started = time.monotonic()
    sources = _near_sources(flipbook, distinct)
    performance.event("parts.near_nomination", started, target=flipbook.target, candidates=len(sources))
    if not sources:
        return flipbook
    started = time.monotonic()
    checks = _NearReplayChecks(flipbook, rendered)
    paint_before = getattr(rendered, "paint_seconds", 0.0)
    result = _withdrawn_until_replayed(flipbook, rendered, sources,
                                       lambda chosen: _drawn_from_sources(flipbook, chosen),
                                       "near twins", check=checks.failures)
    performance.event("parts.near_withdrawal", started, target=flipbook.target,
                      compared=checks.compared, reused=checks.reused,
                      paint_seconds=round(getattr(rendered, "paint_seconds", 0.0) - paint_before, 6))
    return result


#: How far a replayed frame may differ from its render, per 8-bit channel.
#: ``alpha_composite`` rounds each step, so it is associative only to within a
#: level a step: a body composited onto its own canvas and then over an effect
#: layer lands a level off the same parts composited straight over the layer
#: (measured: 4 pixels by 1 on Mary-O's fire `transform`; ONE pixel by 2 on
#: PCA's `special`[2] and `final_smash`[5], two translucent layers deep,
#: 2026-10-03). Anything a seam did not carry differs by far more.
REPLAY_ROUNDING = 2

#: How far a CONTINUOUS replay may differ from its render. A supersampled rig
#: composites its parts at the supersample and reduces the frame; the replay
#: reduces each part and composites them between pixels. Those differ by
#: resampling alone, a few levels on an edge, so the tolerance is in LEVELS
#: and NOT in place: ``parity``'s usual pixel of slack forgives exactly a
#: part drawn one pixel off (robot v3's head moved a pixel passed it).
#: Measured on robot v3, 2026-10-03: honest frames make blobs of at most 2; a
#: visible part one pixel off makes 15 to 174.
#: 96 levels, not 64 (2026-11-19): the townsfolk's reaction rows put two
#: resampling differences past 64 on 19 of 240 sheets, blobs of 7 to 14: two
#: parts' anti-aliased edges meeting on one line (the soles of feet side by
#: side), covered twice by parts reduced one by one and once by the frame
#: reduced whole (alpha 195 against 128), and a part rotated after its
#: reduction (tumble, launch_up, getup), its edge a third of a pixel over (up
#: to 86 levels). Every poison of the replay tests still fails at 96 (a part a
#: pixel off on robot v3 and Noether, a dropped part, an opacity, a stroke);
#: half a pixel of PLACE slack did not (it passed Noether's head a pixel off).
#: ⚠ The band at a frame's border a continuous replay is not measured over (the
#: ``edge`` of ``CONTINUOUS_REPLAY_TOLERANCE``): the reach of the reduction
#: filter. Art that runs past the frame is cut by the supersampled canvas
#: BEFORE the reduction, while a part is reduced whole and drawn unclipped (as
#: the game draws it, past the baked frame, like Mary-O's feet), so in this
#: band the two legitimately differ: paradox_barber's death on the ground
#: made blobs to 121 along the frame's bottom (2026-10-03). Anything missing
#: away from the border is still measured.
EDGE_BAND = 3
CONTINUOUS_REPLAY_TOLERANCE = {"threshold": 96, "radius": 0, "edge": EDGE_BAND}

CONTINUOUS_REPLAY_PARITY = 0.01
CONTINUOUS_REPLAY_BLOB = 6


def _max_channel_difference(a: Image.Image, b: Image.Image) -> int:
    from PIL import ImageChops

    extrema = ImageChops.difference(a.convert("RGBA"), b.convert("RGBA")).getextrema()
    return max(high for _low, high in extrema)
