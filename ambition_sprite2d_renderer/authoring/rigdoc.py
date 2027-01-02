"""Serializable rig documents — data-defined characters for the bone toolkit.

A rig document is plain JSON describing a complete character: bones,
drawable parts, palette, IK leg bindings, and animation clips whose
channels are keyframes, math expressions, or constants. This module turns
documents into rendered frames and spritesheets using the same
``skeleton`` + ``sheet_build`` machinery as the Python-coded targets.

Consumers:

- ``ambition_sprite2d_renderer.gui`` — the PySide6 character editor;
  documents are its file format.
- ``targets/characters/rigged.py`` — auto-registers every document under
  ``targets/characters/rigged/`` as a sheet target, so GUI-authored
  characters publish through ``./scripts/regen/sprites.sh --target <name>`` like
  everything else.

Document shape (all geometry in base-frame pixels, y down, facing +x)::

    {
      "name": "my_bot",
      "frame": {"width": 128, "height": 128, "supersample": 4,
                "ground_y": 101.0, "center_x": 64.0, "ankle_h": 2.6},
      "palette": {"shell": "#FDFDFB", ...},
      "bones": [{"name": "pelvis", "parent": null, "offset": [0, -20.5],
                 "length": 0.0, "rest_angle": 0.0}, ...],
      "parts": [
        {"name": "torso", "bone": "torso", "z": 40, "kind": "polygon",
         "points": [[-9.8, -13.5], ...], "radius": 3.6,
         "fill": "shell", "outline": "outline", "outline_w": 1.15},
        {"kind": "capsule", "a": [0, 0], "b": null, "radius": 2.3, ...},
        {"kind": "circle", "center": [8, 0], "radius": 3.2, ...},
        ... optional "opacity_channel": "slash_vis" on any part ...
        ... optional "feature": "hairpin" tags a part as an optional accessory ...
      ],
      "features": {"hairpin": false, "glasses": true},  # toggle optional parts
      "gameplay_geometry": {  # authoring-only; ignored by publication for now
        "version": 1, "space": "rig_frame_pixels",
        "collision": null, "hurtboxes": {"clips": {}},
        "hitboxes": {"clips": {}}
      },
      "animation_constraints": {
        "version": 2,
        "clips": {"idle": {"pins": [
          {"bone": "near_foot", "anchor_local": [0.0, 0.0],
           "target": [69.0, 96.9], "rotation": 0.0,
           "lock_rotation": true, "scope": "clip",
           "solver": {"upper": "near_leg_u", "lower": "near_leg_l",
                      "bend": 1.0}, "role": "foot"}
        ]}}
      },

      "ik_legs": [{"upper": "near_leg_u", "lower": "near_leg_l",
                   "foot": "near_foot", "channel_prefix": "near_foot",
                   "rest_x": 5.0, "bend": 1.0}],
      "ik_chains": [{"upper": "near_arm_u", "lower": "near_arm_l",
                     "end": "near_hand", "channel_prefix": "near_hand",
                     "rest_x": 18.0, "rest_y": -34.0, "bend": -1.0}],
      "clips": {
        "idle": {"loop": true, "frames": 8, "duration_ms": 120,
                 "channels": {
                   "torso": {"expr": "2.8*sin(tau*t)"},
                   "near_arm_u": {"keys": [[0, 8, "smooth"], [0.5, -4]]},
                   "near_foot_x": {"const": 5.0}}}}
    }

Channel conventions match the Python targets: names that are bones become
pose angles (degrees); ``bone.<name>.x`` / ``bone.<name>.y`` add a translation
to that bone's authored local attachment; ``root_x``/``root_y`` offset the root
from ``(center_x, ground_y)``; ``<prefix>_x`` / ``_lift`` / ``_pitch`` drive IK
feet (x is offset from ``center_x`` in WORLD space so planted feet stay
put); generic two-bone chains use ``<prefix>_x`` / ``_y`` / ``_pitch``.
Both IK forms may animate ``<prefix>_bend`` to choose the joint side per
pose instead of being locked to the document's static ``bend`` value.
Anything else is a free parameter (e.g. an ``opacity_channel``).

Colors are palette keys, ``#RRGGBB``, or ``#RRGGBBAA``. Translucent parts
are painted on a scratch layer and alpha-composited (the gnu_ton rule).
"""

from __future__ import annotations

from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass
import json
from contextvars import ContextVar
import math
from functools import lru_cache
import os
from pathlib import Path
from typing import Callable, Collection, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from PIL import Image, ImageDraw

from .animation_constraints import (
    constraints_root,
    pin_active,
    transform_pins,
)
from .canvas_detail import canvas_detail, detailed_size
from .common_draw import draw_capsule
from .rig import clamp, frame_phase, lerp, smoothstep
from .scalar_tracks import Channel
from .skeleton import (
    BoneWorld,
    Skeleton,
    draw_polygon,
    rounded_polygon,
    two_bone_ik,
)
from ambition_sprite2d_renderer.core.draw import (
    RESAMPLING,
    blending_draw,
    resize_transparent_sprite,
    rotate_transparent_sprite,
)

try:
    from line_profiler import profile
except ImportError:  # Optional developer dependency.
    from ..profiling import profile

Color = Tuple[int, int, int, int]
Point = Tuple[float, float]

RenderPadding = Union[int, Tuple[int, int], Tuple[int, int, int, int]]


# Only the texture pass can request more detail from scalable art.
part_supersample = ContextVar("part_supersample", default=1)


@dataclass
class PartSelection:
    """Paint only the named parts of a figure. The pose, and pixels that a
    caller measures (``raster_input``), are those of the whole figure.
    ``order`` is the whole figure's paint order in the last frame painted."""
    names: frozenset
    order: Tuple[str, ...] = ()


part_selection: ContextVar[Optional[PartSelection]] = ContextVar("part_selection", default=None)


def normalize_render_padding(value: Optional[RenderPadding]) -> Tuple[int, int, int, int]:
    """Normalize rig render overscan to ``(left, top, right, bottom)``.

    Rig animation coordinates stay in the original logical frame. Padding only
    enlarges the temporary/output raster and translates world-space painting,
    so rotations can leave the logical frame without losing pixels.
    """
    if value is None:
        return (0, 0, 0, 0)
    if isinstance(value, int):
        n = max(0, int(value))
        return (n, n, n, n)
    values = tuple(int(v) for v in value)
    if len(values) == 2:
        x, y = values
        return (max(0, x), max(0, y), max(0, x), max(0, y))
    if len(values) == 4:
        left, top, right, bottom = values
        return tuple(max(0, v) for v in (left, top, right, bottom))
    raise ValueError(
        "render padding must be an int, (x, y), or (left, top, right, bottom)"
    )


def translate_bone_worlds(
    world: Dict[str, BoneWorld], dx: float, dy: float
) -> Dict[str, BoneWorld]:
    """Translate solved bone origins without changing pose angles/lengths."""
    if dx == 0.0 and dy == 0.0:
        return world
    return {
        name: BoneWorld((bone.origin[0] + dx, bone.origin[1] + dy), bone.angle, bone.length)
        for name, bone in world.items()
    }


def reframe_document(data: dict, **frame_values) -> None:
    """Change a raw rig's canvas while carrying its frame-space annotations.

    Bone offsets and pose channels are relative to ``center_x/ground_y``;
    continuity annotations and authored gameplay shapes are in logical frame
    pixels. Translate those annotations by the change of origin. Canvas size
    and resolution do not rescale the rig or its local artwork. Accepting the
    raw document keeps generated-rig preparation independent of raster caches.
    """
    frame = data["frame"]
    before = (float(frame.get("center_x", frame["width"] / 2)),
              float(frame.get("ground_y", frame["height"] - 2)))
    changed = dict(frame, **frame_values)
    after = (float(changed.get("center_x", changed["width"] / 2)),
             float(changed.get("ground_y", changed["height"] - 2)))
    dx, dy = after[0] - before[0], after[1] - before[1]
    geometry = data.get("gameplay_geometry") or {}
    if (dx or dy) and geometry.get("space", "rig_frame_pixels") != "rig_frame_pixels":
        raise ValueError("cannot reframe gameplay geometry in an unknown coordinate space")
    if dx or dy:
        for item in data.get("continuity") or []:
            for block in (item["carried"], item["within"]):
                for key in ("points", "polygon"):
                    if key in block:
                        block[key] = [[x + dx, y + dy] for x, y in block[key]]
                if "polygons" in block:
                    block["polygons"] = [[[x + dx, y + dy] for x, y in polygon]
                                         for polygon in block["polygons"]]
        if geometry:
            from .gameplay_geometry import entry_shapes, translate_shape
            hurt = geometry.get("hurtboxes") or {}
            bindings = list((hurt.get("clips") or {}).values())
            entries = [geometry.get("collision"), *(hurt.get("profiles") or {}).values(),
                       *bindings, *(b.get("override") for b in bindings if b),
                       *(geometry.get("hitboxes", {}).get("clips") or {}).values()]
            seen = set()
            for entry in entries:
                for shape in entry_shapes(entry):
                    if id(shape) not in seen:
                        translate_shape(shape, dx, dy)
                        seen.add(id(shape))
    frame.update(frame_values)


PART_KINDS = ("polygon", "capsule", "circle", "sprite")
EASE_NAMES = ("linear", "smooth", "out", "in", "sine", "hold")
DEFAULT_SPRITE_TRANSFORM_CACHE_MB = 128
DEFAULT_SPRITE_TRANSFORM_WORKERS = min(4, max(1, os.cpu_count() or 1))


#: False while ``part_flipbook.recorded_paint(paint=False)`` records a frame
#: without painting it: a turned raster made only to be painted is skipped.
PAINTING = True


def _sprite_transform_cache_bytes() -> int:
    value = os.environ.get(
        "AMBITION_SPRITE_TRANSFORM_CACHE_MB",
        str(DEFAULT_SPRITE_TRANSFORM_CACHE_MB),
    )
    try:
        megabytes = int(value)
    except ValueError as ex:
        raise ValueError(
            "AMBITION_SPRITE_TRANSFORM_CACHE_MB must be an integer number of MiB"
        ) from ex
    return max(0, megabytes) * 1024 * 1024


def _sprite_transform_workers() -> int:
    value = os.environ.get(
        "AMBITION_SPRITE_ROTATE_WORKERS",
        str(DEFAULT_SPRITE_TRANSFORM_WORKERS),
    )
    try:
        workers = int(value)
    except ValueError as ex:
        raise ValueError(
            "AMBITION_SPRITE_ROTATE_WORKERS must be an integer"
        ) from ex
    return max(1, workers)

# Restricted namespace for local expression channels: math only, with no
# builtins.
_EXPR_GLOBALS = {
    "__builtins__": {},
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "atan2": math.atan2,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "floor": math.floor,
    "pi": math.pi,
    "tau": math.tau,
    "abs": abs,
    "min": min,
    "max": max,
    "clamp": clamp,
    "lerp": lerp,
    "smoothstep": smoothstep,
}
_EXPR_CACHE: Dict[str, object] = {}


def normalize_degrees(value: float) -> float:
    """Canonicalize equivalent rotations while preserving exact pose values."""
    angle = (float(value) + 180.0) % 360.0 - 180.0
    # Avoid separate cache entries for -0.0 and 0.0.
    return 0.0 if angle == 0.0 else angle


@dataclass(frozen=True)
class SpriteRaster:
    """One SVG part raster prepared for cheap repeated pose composition.

    ``image`` remains cropped for the zero-rotation fast path. ``padded`` keeps
    the historical all-angle representation for standalone compatibility.
    ``premultiplied`` is the immutable cropped source in Pillow's ``RGBa`` mode;
    the shared transform cache can place it directly into each tight rotation
    canvas instead of repeating RGBA -> RGBa conversion on every cache miss.
    ``cache_key`` identifies the source subset, pivot, and raster scale.
    """

    image: Image.Image
    pivot: Point
    padded: Image.Image
    radius: int
    cache_key: tuple
    # Effective source pixels per authored logical pixel. High-resolution rig
    # publication already provides its own antialiasing budget, so rotations at
    # >=3x can use Pillow's substantially cheaper bilinear kernel and still be
    # filtered again at the publication boundary.
    working_scale: float = 1.0
    premultiplied: Optional[Image.Image] = None


def rotation_resample(sprite: Optional[SpriteRaster]):
    """The filter a prepared part is turned with: bilinear from a working scale
    of 3 (the part is already supersampled, see ``_rotate_uncached``), bicubic
    below it and for an unprepared raster. The one rule: the part flipbook's
    recorder reads it too, so a replay turns a part as the render did."""
    if sprite is not None and sprite.working_scale >= 3.0:
        return RESAMPLING.BILINEAR
    return RESAMPLING.BICUBIC


class SpriteTransformCache:
    """Byte-bounded LRU of full-opacity rotated part rasters.

    Rig frames ask for many independent SVG-part transforms before any of those
    parts need to be composited. ``rotated_many`` resolves resident cache hits
    first, computes the remaining Pillow rotations concurrently, then admits
    results and composites later in authoritative SVG z-order. Rendering stays
    deterministic because only the independent transforms are parallel; paint
    order is unchanged.

    The cache budget defaults to 128 MiB and is configurable with
    ``AMBITION_SPRITE_TRANSFORM_CACHE_MB``. Rotation parallelism defaults to at
    most four workers and is configurable with ``AMBITION_SPRITE_ROTATE_WORKERS``.
    Set the latter to 1 for a strictly sequential diagnostic run.

    Once the byte budget is full, a one-off transform is not allowed to evict a
    useful resident immediately. It enters a small probation set instead; only
    a second observation earns admission. This keeps animation streams with many
    unique angles from turning the LRU into an eviction conveyor belt while
    preserving first-hit caching when there is still free capacity.
    """

    def __init__(
        self,
        max_bytes: Optional[int] = None,
        *,
        max_probation_keys: int = 8192,
        max_workers: Optional[int] = None,
    ) -> None:
        self.max_bytes = max(
            0,
            int(_sprite_transform_cache_bytes() if max_bytes is None else max_bytes),
        )
        self.max_probation_keys = max(0, int(max_probation_keys))
        self.max_workers = max(
            1,
            int(_sprite_transform_workers() if max_workers is None else max_workers),
        )
        self._items: OrderedDict[tuple, Image.Image] = OrderedDict()
        self._probation: OrderedDict[tuple, None] = OrderedDict()
        self._bytes = 0
        self._executor: Optional[ThreadPoolExecutor] = None

    def clear(self) -> None:
        self._items.clear()
        self._probation.clear()
        self._bytes = 0

    def _remember_probation(self, key: tuple) -> None:
        if self.max_probation_keys <= 0:
            return
        self._probation[key] = None
        self._probation.move_to_end(key)
        while len(self._probation) > self.max_probation_keys:
            self._probation.popitem(last=False)

    @staticmethod
    def _key(sprite: SpriteRaster, angle: float) -> tuple:
        return (id(sprite.image), sprite.cache_key, angle)

    @staticmethod
    @profile
    def _rotate_uncached(sprite: SpriteRaster, angle: float) -> Image.Image:
        # Bicubic is useful when a rig is rendered near its final pixel size.
        # At >=3 source pixels per logical pixel, however, the part is already
        # supersampled. Bilinear rotation is ~2-3x cheaper in Pillow and the
        # later whole-frame reduction (or native 3x publication) supplies the
        # final antialiasing pass. Keep the low-resolution/editor path bicubic.
        resample = rotation_resample(sprite)

        # Rotate the smallest pivot-centered canvas that can contain this angle
        # instead of the all-angles circumscribed square. Work directly in
        # premultiplied-alpha space: SVG source rasters are immutable, so the
        # RGBA -> RGBa conversion can be paid once in ``sprite_raster`` rather
        # than once per animation angle.
        pivot_x = int(round(sprite.pivot[0]))
        pivot_y = int(round(sprite.pivot[1]))
        base_half_w = max(pivot_x, sprite.image.width - pivot_x) + 2
        base_half_h = max(pivot_y, sprite.image.height - pivot_y) + 2
        radians = math.radians(angle)
        cos_a = abs(math.cos(radians))
        sin_a = abs(math.sin(radians))
        rotated_half_w = int(
            math.ceil(cos_a * base_half_w + sin_a * base_half_h)
        ) + 1
        rotated_half_h = int(
            math.ceil(sin_a * base_half_w + cos_a * base_half_h)
        ) + 1
        # The source is pasted *before* it is rotated.  A canvas sized only for
        # the post-rotation bounds can therefore be smaller than the unrotated
        # source in one axis (the classic case is a tall sword rotated ~90deg).
        # Pillow clips the paste silently; a separately bound child such as a
        # hand then survives while the forearm/weapon appears mysteriously cut.
        # The working canvas must contain BOTH the source-centered rectangle and
        # its rotated rectangle.  Keeping the pivot at the canvas center preserves
        # the existing blit contract and still avoids the old all-angle square.
        half_w = max(base_half_w, rotated_half_w)
        half_h = max(base_half_h, rotated_half_h)
        pad = Image.new("RGBa", (2 * half_w, 2 * half_h), (0, 0, 0, 0))
        premultiplied = sprite.premultiplied
        if premultiplied is None:
            premultiplied = sprite.image.convert("RGBa")
        pad.paste(
            premultiplied,
            (half_w - pivot_x, half_h - pivot_y),
        )
        rot = rotate_transparent_sprite(
            pad,
            -angle,
            center=(half_w, half_h),
            resample=resample,
        )
        return rot.convert("RGBA") if rot.mode != "RGBA" else rot

    def _admit(self, key: tuple, rot: Image.Image) -> Image.Image:
        """Apply the existing probation/LRU policy to one computed transform."""
        cached = self._items.get(key)
        if cached is not None:
            self._items.move_to_end(key)
            return cached

        size_bytes = rot.width * rot.height * 4
        if self.max_bytes <= 0 or size_bytes > self.max_bytes:
            return rot

        would_evict = self._bytes + size_bytes > self.max_bytes
        repeated = key in self._probation
        if would_evict and not repeated:
            self._remember_probation(key)
            return rot

        self._probation.pop(key, None)
        while self._items and self._bytes + size_bytes > self.max_bytes:
            _old_key, old = self._items.popitem(last=False)
            self._bytes -= old.width * old.height * 4
        self._items[key] = rot
        self._bytes += size_bytes
        return rot

    def _pool(self) -> ThreadPoolExecutor:
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=self.max_workers,
                thread_name_prefix="ambition-sprite-rotate",
            )
        return self._executor

    @profile
    def rotated(self, sprite: SpriteRaster, delta_deg: float) -> Image.Image:
        # Preserve exact render semantics. The normalized angle only aliases
        # equivalent full turns; it does not quantize animation values.
        angle = normalize_degrees(delta_deg)
        key = self._key(sprite, angle)
        cached = self._items.get(key)
        if cached is not None:
            self._items.move_to_end(key)
            return cached
        return self._admit(key, self._rotate_uncached(sprite, angle))

    @profile
    def rotated_many(
        self,
        requests: List[Tuple[SpriteRaster, float]],
    ) -> List[Image.Image]:
        """Resolve independent non-zero transforms while preserving cache semantics.

        Cache inspection/admission remains on the calling thread. Only expensive
        Pillow rotations run concurrently, and results are consumed in request
        order. The caller still composites those images sequentially in SVG z-order.
        """
        if not requests:
            return []

        normalized = [
            (sprite, normalize_degrees(angle)) for sprite, angle in requests
        ]
        missing: OrderedDict[tuple, Tuple[SpriteRaster, float]] = OrderedDict()
        for sprite, angle in normalized:
            key = self._key(sprite, angle)
            if key not in self._items and key not in missing:
                missing[key] = (sprite, angle)

        computed: Dict[tuple, Image.Image] = {}
        if missing:
            items = list(missing.items())
            if self.max_workers > 1 and len(items) > 1:
                rotations = self._pool().map(
                    lambda item: self._rotate_uncached(item[1][0], item[1][1]),
                    items,
                )
                computed = {
                    key: rotation for (key, _request), rotation in zip(items, rotations)
                }
            else:
                computed = {
                    key: self._rotate_uncached(sprite, angle)
                    for key, (sprite, angle) in items
                }

        results: List[Image.Image] = []
        for sprite, angle in normalized:
            key = self._key(sprite, angle)
            cached = self._items.get(key)
            if cached is not None:
                self._items.move_to_end(key)
                results.append(cached)
                continue
            rot = computed.get(key)
            # An initially resident transform can be evicted by an earlier
            # request in the same batch. Match sequential semantics by rebuilding
            # that rare case rather than changing the cache's admission policy.
            if rot is None:
                rot = self._rotate_uncached(sprite, angle)
            results.append(self._admit(key, rot))
        return results


def eval_expr(expr: str, t: float) -> float:
    code = _EXPR_CACHE.get(expr)
    if code is None:
        code = compile(expr, "<channel expr>", "eval")
        _EXPR_CACHE[expr] = code
    return float(eval(code, _EXPR_GLOBALS, {"t": t}))


def sample_channel_spec(spec: dict, t: float, loop: bool) -> float:
    """Sample one channel spec ({"const"} | {"expr"} | {"keys"}) at t."""
    if "const" in spec:
        return float(spec["const"])
    if "expr" in spec:
        return eval_expr(spec["expr"], t % 1.0 if loop else clamp(t, 0.0, 1.0))
    keys = spec.get("keys") or []
    if not keys:
        return 0.0
    ch = Channel(*[tuple(k) for k in keys])
    return ch.sample(t, loop)


def part_visible(part: dict, features: Dict[str, bool]) -> bool:
    """Whether a part renders under the document's ``features`` toggles.

    A part with no ``feature`` tag always renders. A part tagged
    ``"feature": "hairpin"`` renders unless ``features["hairpin"]`` is set
    false — so a character can carry optional accessories (hairpin, glasses,
    hat, …) and toggle each one on/off without editing the parts list. An
    unlisted feature defaults to visible, so existing rigs are unaffected.
    """
    feature = part.get("feature")
    if feature is None:
        return True
    return bool(features.get(feature, True))


def ordered_parts(parts: List[dict], params: Dict[str, float]) -> List[dict]:
    """`parts` in paint order for this frame.

    ``bone.<name>.z`` raises (or lowers) every part on that bone for the frame,
    on top of its authored ``z``. A limb on the far side of a body draws behind
    it until it swings round in front — a sword arm cutting across the chest —
    and a static z cannot say both. ``depth_group.<name>.z`` sets the base
    of an authored paint group, ordered internally by its authored z,
    independently of transform ownership. Split backings stay below it. Bone offsets remain additive overrides. Clips
    without either channel retain authored order; ties are stable.
    """
    if not any(key.endswith(".z") and key.startswith(("bone.", "depth_group.")) for key in params):
        return parts

    def effective_z(part):
        authored_z = float(part.get("z", 0.0))
        z = authored_z
        group = part.get("depth_group")
        active_group = group is not None and f"depth_group.{group}.z" in params
        if active_group:
            z = float(params[f"depth_group.{group}.z"])
        backing = part.get("depth_backing_group")
        if backing is not None:
            anchor = params.get(f"depth_group.{backing}.z")
            if anchor is not None:
                z = min(z, math.nextafter(float(anchor), -math.inf))
        return (z + float(params.get(f"bone.{part.get('bone')}.z", 0.0)), authored_z if active_group else 0.0)

    return sorted(parts, key=effective_z)


def visible_parts(parts: List[dict], features: Dict[str, bool]) -> List[dict]:
    """Parts to paint, back-to-front by ``z``, with disabled features dropped."""
    ordered = sorted(parts, key=lambda p: float(p.get("z", 0.0)))
    return [p for p in ordered if part_visible(p, features)]


def parse_color(value, palette: Dict[str, str], opacity: float = 1.0) -> Optional[Color]:
    """Resolve a palette key / #RRGGBB / #RRGGBBAA into RGBA ints."""
    if value is None:
        return None
    s = palette.get(value, value)
    s = str(s).lstrip("#")
    if len(s) == 8:
        r, g, b, a = (int(s[i : i + 2], 16) for i in (0, 2, 4, 6))
    else:
        r, g, b = (int(s[i : i + 2], 16) for i in (0, 2, 4))
        a = 255
    return (r, g, b, int(a * clamp(opacity, 0.0, 1.0)))


class RigDocument:
    """A mutable rig document: thin helpers over the plain ``data`` dict.

    The GUI edits ``data`` in place. Expensive immutable derivations are
    cached behind content signatures so repeated editor paints do not rebuild
    the same skeleton while direct dictionary mutation remains safe."""

    def __init__(self, data: dict, source_path=None) -> None:
        self.data = data
        # Where this document was loaded from. ``sprite`` parts resolve their
        # SVG relative to this, and the per-resolution sprite raster cache is
        # keyed per instance (so a sheet rasterizes each part once).
        self.source_path = Path(source_path) if source_path is not None else None
        self._sprite_cache: Dict[tuple, SpriteRaster] = {}
        self._sprite_transform_cache = SpriteTransformCache()
        self._svg_path_cache_key: Optional[tuple] = None
        self._svg_path_cache: Optional[Path] = None
        self._skeleton_cache_key: Optional[tuple] = None
        self._skeleton_cache: Optional[Skeleton] = None
        self._floor_geometry: Optional[tuple] = None
        self._floor_by_clip: Dict[str, Tuple[tuple, OrderedDict[tuple, int]]] = {}

    # ---- I/O -------------------------------------------------------------

    @classmethod
    def load(cls, path) -> "RigDocument":
        return cls(
            json.loads(Path(path).read_text(encoding="utf8")), source_path=path
        )

    def save(self, path) -> None:
        Path(path).write_text(
            json.dumps(self.data, indent=1) + "\n", encoding="utf8"
        )

    @classmethod
    def new_empty(cls, name: str = "new_character") -> "RigDocument":
        return cls(
            {
                "name": name,
                "frame": {
                    "width": 128,
                    "height": 128,
                    "supersample": 4,
                    "ground_y": 101.0,
                    "center_x": 64.0,
                    "ankle_h": 2.6,
                },
                "palette": {
                    "shell": "#FDFDFB",
                    "outline": "#17191F",
                    "glow": "#0CEBFF",
                    "accent": "#C58AFF",
                },
                "bones": [
                    {"name": "pelvis", "parent": None, "offset": [0.0, -20.5], "length": 0.0, "rest_angle": 0.0},
                    {"name": "torso", "parent": "pelvis", "offset": [0.0, -4.0], "length": 0.0, "rest_angle": 0.0},
                ],
                "parts": [
                    {"name": "torso", "bone": "torso", "z": 40, "kind": "polygon",
                     "points": [[-10, -14], [10, -14], [9, 2], [-9, 2]], "radius": 3.5,
                     "fill": "shell", "outline": "outline", "outline_w": 1.15},
                ],
                "ik_legs": [],
                "ik_chains": [],
                "clips": {
                    "idle": {"loop": True, "frames": 8, "duration_ms": 120, "channels": {}},
                },
            }
        )

    # ---- Accessors ---------------------------------------------------------

    @property
    def name(self) -> str:
        return str(self.data.get("name", "unnamed"))

    @property
    def frame(self) -> dict:
        return self.data["frame"]

    @property
    def palette(self) -> Dict[str, str]:
        return self.data.setdefault("palette", {})

    @property
    def bones(self) -> List[dict]:
        return self.data.setdefault("bones", [])

    @property
    def parts(self) -> List[dict]:
        return self.data.setdefault("parts", [])

    @property
    def clips(self) -> Dict[str, dict]:
        return self.data.setdefault("clips", {})

    @property
    def ik_legs(self) -> List[dict]:
        return self.data.setdefault("ik_legs", [])

    @property
    def ik_chains(self) -> List[dict]:
        """Generic two-bone IK chains (typically arms).

        A chain targets ``(center_x + <prefix>_x, ground_y + <prefix>_y)`` in
        frame/world space. ``rest_x`` / ``rest_y`` reproduce the authored rest
        pose when a clip does not drive the channels. ``end`` is optional; when
        present, ``<prefix>_pitch`` controls its world angle.
        """
        return self.data.setdefault("ik_chains", [])

    @property
    def features(self) -> Dict[str, bool]:
        """Optional-part toggles: ``{feature_name: enabled}``. A part tagged
        with a ``feature`` only renders when its entry here is truthy (or
        absent — features default to on)."""
        return self.data.setdefault("features", {})

    @property
    def authored_faces_left(self) -> bool:
        """**Which way this rig's art is DRAWN**, as the rig already declares it.

        ``features["facing"]`` is written by
        ``scripts/build_scientist_fighter_rigs.py`` from ``CharacterSpec.facing``
        (default ``"west"``; Noether overrides to ``"east"`` because her SVG view
        is drawn east-facing and her poses are mirrored to match). The value is
        accurate for every rig that carries it — it was simply never read by
        anything downstream, so the game kept assuming every sheet faces +x.

        This is the accessor that ends that: the sheet build publishes the answer
        into the manifest and the renderer XORs it into the facing flip.

        ``"east"`` and an absent key both mean "drawn facing +x", which is the
        engine's standing assumption, so a rig that says nothing is unaffected.
        """
        return str(self.features.get("facing", "east")).strip().lower() == "west"

    @property
    def svg_source(self) -> Dict[str, object]:
        """Optional source-SVG binding for ``sprite`` parts::

            {"path": "rel/to/this.rig.json/art.svg", "view": "VIEW-front-right",
             "ref_dpi": 96.0, "scale": 0.1845}

        ``sprite`` parts name SVG element ids and a ``pivot`` in *reference
        pixels* (the SVG rendered at ``ref_dpi``); ``scale`` is base-frame units
        per reference pixel, so the same art drives both the bone geometry and
        the rendered raster."""
        return self.data.setdefault("svg_source", {})

    @property
    def animation_constraints(self) -> dict:
        """Authoring constraints evaluated continuously by the rig solver.

        Transform pins keep arbitrary selected parts fixed in frame space and
        are stored separately from generated channel data so rebuild scripts
        can preserve them while replacing clips.
        """
        return constraints_root(self)

    @property
    def gameplay_geometry(self) -> dict:
        """Authoring-only collision/hurt/hit geometry and cue bindings.

        Sheet publication and game runtime intentionally ignore this block in
        the first authoring slice.  Accessing it creates the versioned container
        so editor mutations have one stable location.
        """
        from .gameplay_geometry import geometry_root

        return geometry_root(self)

    @property
    def sprite_tuning(self) -> Dict[str, float]:
        """Optional in-game sheet tuning, emitted to the RON's ``tuning`` field
        and read by the runtime ``SheetRegistry``:

        - ``collision_scale`` — the in-game display SIZE driver
          (height = collision * collision_scale). Raise it to make a character
          render bigger/taller without touching its gameplay collision box.
        - ``frame_sample_inset`` — pixels trimmed off each atlas cell edge.

        (Feet placement is NOT a tuning knob — it rides
        ``body_metrics.feet_anchor_norm`` in the emitted record.)

        Absent → the runtime's ``DEFAULT_TUNING`` (collision_scale 1.5). This is
        how a rig specifies its own defaults instead of inheriting the fallback."""
        return self.data.setdefault("sprite_tuning", {})

    def bone(self, name: str) -> Optional[dict]:
        for b in self.bones:
            if b["name"] == name:
                return b
        return None

    def rows(self) -> List[Tuple[str, int, int]]:
        return [
            (name, int(c.get("frames", 8)), int(c.get("duration_ms", 100)))
            for name, c in self.clips.items()
        ]

    def ik_bone_names(self) -> set:
        out = set()
        for leg in self.ik_legs:
            out.update({leg.get("upper"), leg.get("lower"), leg.get("foot")})
        for chain in self.ik_chains:
            out.update({chain.get("upper"), chain.get("lower"), chain.get("end")})
        out.discard(None)
        return out

    def foot_leg_for_bone(self, bone_name: str) -> Optional[dict]:
        for leg in self.ik_legs:
            if bone_name in (leg.get("foot"), leg.get("lower"), leg.get("upper")):
                return leg
        return None

    # ---- Evaluation ----------------------------------------------------------

    @profile
    def build_skeleton(self) -> Skeleton:
        key = tuple(
            (
                bone["name"],
                bone.get("parent"),
                tuple(bone.get("offset", (0.0, 0.0))),
                float(bone.get("length", 0.0)),
                float(bone.get("rest_angle", 0.0)),
            )
            for bone in self.bones
        )
        if key == self._skeleton_cache_key and self._skeleton_cache is not None:
            return self._skeleton_cache
        sk = Skeleton()
        for name, parent, offset, length, rest_angle in key:
            sk.bone(
                name,
                parent=parent,
                offset=offset,
                length=length,
                rest_angle=rest_angle,
            )
        self._skeleton_cache_key = key
        self._skeleton_cache = sk
        return sk

    @profile
    def sample(self, clip_name: str, t: float, *, channels: Collection[str] | None = None) -> Dict[str, float]:
        """Sample the clip. When specified, select only these channels."""
        clip = self.clips.get(clip_name) or {"channels": {}}
        loop = bool(clip.get("loop", True))
        specs = clip.get("channels", {})
        if channels is not None:
            specs = {name: spec for name, spec in specs.items() if name in channels}
        return {
            name: sample_channel_spec(spec, t, loop)
            for name, spec in specs.items()
        }

    @profile
    def solve(
        self,
        clip_name: str,
        t: float,
        *,
        channel_overrides: Optional[Mapping[str, float]] = None,
        sampled_channels: Optional[Mapping[str, float]] = None,
    ):
        """Solve the rig from one clip or an already-composed channel sample.

        A contact controller can supply foot targets after it probes the
        surface. Independent actions can supply one composed channel sample.
        """
        s = (dict(sampled_channels) if sampled_channels is not None
             else self.sample(clip_name, t))
        if channel_overrides:
            s.update({key: float(value) for key, value in channel_overrides.items()})
        fr = self.frame
        cx = float(fr.get("center_x", fr["width"] / 2))
        gy = float(fr.get("ground_y", fr["height"] - 2))
        ankle_h = float(fr.get("ankle_h", 0.0))
        root = (cx + s.get("root_x", 0.0), gy + s.get("root_y", 0.0))
        sk = self.build_skeleton()
        angles = {n: v for n, v in s.items() if n in sk.bones}
        bone_offsets = {
            name: (
                float(s.get(f"bone.{name}.x", 0.0)),
                float(s.get(f"bone.{name}.y", 0.0)),
            )
            for name in sk.bones
            if f"bone.{name}.x" in s or f"bone.{name}.y" in s
        }

        def world_for(sampled_angles):
            return sk.world(sampled_angles, root=root, offsets=bone_offsets)

        w0 = world_for(angles)
        def solve_chain(
            chain: dict,
            target: Point,
            *,
            end_name: Optional[str],
            pitch: Optional[float],
            bend: Optional[float] = None,
        ) -> None:
            up, lo = chain["upper"], chain["lower"]
            if up not in sk.bones or lo not in sk.bones:
                return
            origin = w0[up].origin
            upper_len = sk.bones[up].length
            lower_len = sk.bones[lo].length
            max_reach_ratio = chain.get("max_reach_ratio")
            if max_reach_ratio is not None:
                ratio = max(0.0, min(1.0, float(max_reach_ratio)))
                dx = target[0] - origin[0]
                dy = target[1] - origin[1]
                distance = math.hypot(dx, dy)
                max_distance = (upper_len + lower_len) * ratio
                if distance > max_distance and distance > 1e-9:
                    scale = max_distance / distance
                    target = (origin[0] + dx * scale, origin[1] + dy * scale)
            a1, a2 = two_bone_ik(
                origin,
                target,
                upper_len,
                lower_len,
                bend=float(chain.get("bend", 1.0) if bend is None else bend),
            )
            parent = sk.bones[up].parent
            parent_angle = w0[parent].angle if parent else 0.0
            angles[up] = a1 - parent_angle - sk.bones[up].rest_angle
            angles[lo] = a2 - a1 - sk.bones[lo].rest_angle
            if end_name and end_name in sk.bones and pitch is not None:
                angles[end_name] = pitch - a2 - sk.bones[end_name].rest_angle

        for leg in self.ik_legs:
            pre = leg.get("channel_prefix", "foot")
            # rest_x/rest_lift/rest_pitch default the foot to its drawn stance, so
            # a clip only needs to drive the channels it actually animates.
            x = s.get(f"{pre}_x", float(leg.get("rest_x", 0.0)))
            lift = s.get(f"{pre}_lift", float(leg.get("rest_lift", 0.0)))
            pitch = s.get(f"{pre}_pitch", float(leg.get("rest_pitch", 0.0)))
            bend = s.get(f"{pre}_bend", float(leg.get("bend", 1.0)))
            solve_chain(
                leg,
                (cx + x, gy - ankle_h - lift),
                end_name=leg.get("foot"),
                pitch=pitch,
                bend=bend,
            )

        for chain in self.ik_chains:
            pre = chain.get("channel_prefix", "target")
            x = s.get(f"{pre}_x", float(chain.get("rest_x", 0.0)))
            y = s.get(f"{pre}_y", float(chain.get("rest_y", 0.0)))
            end_name = chain.get("end")
            pitch = None
            if end_name:
                pitch_key = f"{pre}_pitch"
                pitch_mode = str(chain.get("pitch_mode", "world"))
                if pitch_key in s:
                    pitch = s[pitch_key]
                elif pitch_mode == "world":
                    pitch = float(chain.get("rest_pitch", 0.0))
                elif pitch_mode != "follow_lower":
                    raise ValueError(
                        f"unknown IK hand pitch_mode {pitch_mode!r} for {pre!r}"
                    )
            bend = s.get(f"{pre}_bend", float(chain.get("bend", 1.0)))
            solve_chain(
                chain,
                (cx + x, gy + y),
                end_name=end_name,
                pitch=pitch,
                bend=bend,
            )

        # Continuous transform pins are applied after ordinary FK/IK sampling.
        # They constrain an arbitrary local anchor on a selected bone and may
        # preserve its world rotation. Pinning a foot bone therefore holds the
        # complete boot/toe artwork rigidly while parent bob is absorbed by IK.
        clip = self.clips.get(clip_name) or {}
        for pin in transform_pins(self, clip_name, create=False):
            if not pin_active(clip, pin, t):
                continue
            bone_name = str(pin.get("bone") or "")
            solver = pin.get("solver") or {}
            upper = str(solver.get("upper") or "")
            lower = str(solver.get("lower") or "")
            if (
                not bone_name
                or bone_name not in sk.bones
                or upper not in sk.bones
                or lower not in sk.bones
            ):
                continue

            current_world = world_for(angles)
            sampled = current_world.get(bone_name)
            if sampled is None:
                continue
            raw_anchor = pin.get("anchor_local") or (0.0, 0.0)
            anchor_local = (float(raw_anchor[0]), float(raw_anchor[1]))
            sampled_anchor = sampled.to_world(anchor_local)
            raw_target = pin.get("target") or sampled_anchor
            anchor_target = (
                float(raw_target[0]) if pin.get("lock_x", True) else sampled_anchor[0],
                float(raw_target[1]) if pin.get("lock_y", True) else sampled_anchor[1],
            )
            mode = str(solver.get("mode", "endpoint_bone"))
            chain_root = current_world[upper].origin
            parent = sk.bones[upper].parent
            parent_angle = current_world[parent].angle if parent else 0.0

            if mode == "point_on_lower":
                # The visual endpoint is authored directly on the terminal
                # lower bone (for example a hand circle centered at arm_l's
                # tip), so there is no separate wrist/hand bone whose rotation
                # can absorb an orientation lock.  Solve the selected local
                # point exactly and let the lower-bone rotation follow IK.
                radius = math.hypot(anchor_local[0], anchor_local[1])
                if radius <= 1e-6:
                    continue
                anchor_angle = math.degrees(
                    math.atan2(anchor_local[1], anchor_local[0])
                )
                a1, anchor_world_angle = two_bone_ik(
                    chain_root,
                    anchor_target,
                    sk.bones[upper].length,
                    radius,
                    bend=float(solver.get("bend", 1.0)),
                )
                lower_world_angle = anchor_world_angle - anchor_angle
                angles[upper] = a1 - parent_angle - sk.bones[upper].rest_angle
                angles[lower] = (
                    lower_world_angle - a1 - sk.bones[lower].rest_angle
                )
                continue

            desired_angle = (
                float(pin.get("rotation", sampled.angle))
                if pin.get("lock_rotation", True)
                else sampled.angle
            )
            radians = math.radians(desired_angle)
            rotated_anchor = (
                anchor_local[0] * math.cos(radians)
                - anchor_local[1] * math.sin(radians),
                anchor_local[0] * math.sin(radians)
                + anchor_local[1] * math.cos(radians),
            )
            origin_target = (
                anchor_target[0] - rotated_anchor[0],
                anchor_target[1] - rotated_anchor[1],
            )

            a1, a2 = two_bone_ik(
                chain_root,
                origin_target,
                sk.bones[upper].length,
                sk.bones[lower].length,
                bend=float(solver.get("bend", 1.0)),
            )
            angles[upper] = a1 - parent_angle - sk.bones[upper].rest_angle
            angles[lower] = a2 - a1 - sk.bones[lower].rest_angle
            angles[bone_name] = desired_angle - a2 - sk.bones[bone_name].rest_angle
        return world_for(angles), s

    # ---- Sprite parts (rasterized SVG subsets) ------------------------------

    def _svg_path(self) -> Optional[Path]:
        src = self.svg_source.get("path")
        if not src:
            return None
        cache_key = (str(src), str(self.source_path) if self.source_path else None)
        if cache_key == self._svg_path_cache_key:
            return self._svg_path_cache
        p = Path(str(src))
        if not p.is_absolute() and self.source_path is not None:
            p = (self.source_path.parent / p).resolve()
        self._svg_path_cache_key = cache_key
        self._svg_path_cache = p
        return p

    @profile
    def sprite_image(self, part: dict, S: float) -> Optional[Tuple[Image.Image, Point]]:
        """Rasterize a ``sprite`` part's SVG subset at composite scale ``S``.

        Returns ``(cropped RGBA, pivot_in_crop_px)`` — the pivot is the part's
        joint (``pivot``, in reference px) located inside the cropped raster.
        Cached per ``(part, round(S))`` so a whole sheet rasterizes each part
        once. ``None`` if the SVG is unavailable or the subset renders empty."""
        sprite = self.sprite_raster(part, S)
        if sprite is None:
            return None
        return sprite.image, sprite.pivot

    @profile
    def sprite_raster(self, part: dict, S: float) -> Optional[SpriteRaster]:
        """Return a cached SVG part plus its reusable pivot-centered raster."""
        src = self.svg_source
        # Key on everything the cached value derives from (subset + pivot +
        # source + scale): two sprite parts with the same (or absent) name but
        # a different SVG include-list, pivot, source, or scale must not share
        # a raster. Build and check this key before touching the filesystem;
        # cache hits are the overwhelmingly common editor path.
        key = (
            str(src.get("path", "")),
            self.source_path,
            str(src.get("view", "")),
            float(src.get("ref_dpi", 96.0)),
            float(src.get("scale", 1.0)),
            tuple(src.get("origin") or ()),
            part.get("name", ""),
            tuple(part.get("include") or ()),
            tuple(part.get("pivot", (0.0, 0.0))),
            int(round(S * 256)),
        )
        cached = self._sprite_cache.get(key)
        if cached is not None:
            return cached

        svg_path = self._svg_path()
        if svg_path is None or not svg_path.exists():
            return None
        from .svg_parts import rasterize_subset

        ref_dpi = float(src.get("ref_dpi", 96.0))
        scale = float(src.get("scale", 1.0))  # base-frame units per reference px
        view = str(src.get("view", ""))
        # 1 ref-px -> scale*S composite px, so render the SVG at this dpi.
        dpi = ref_dpi * scale * S
        # A view with its own pixel grid (`svg_source.origin`): the pivots and
        # the offset are both from it.
        origin = src.get("origin")
        img, (off_x, off_y), _ppu = rasterize_subset(
            svg_path, view, list(part.get("include", [])), dpi, tuple(origin) if origin else None
        )
        if img is None:
            return None
        px, py = part.get("pivot", (0.0, 0.0))
        pivot = (px * scale * S - off_x, py * scale * S - off_y)
        radius = int(math.ceil(max(
            math.hypot(cx - pivot[0], cy - pivot[1])
            for cx in (0, img.width)
            for cy in (0, img.height)
        ))) + 2
        padded = Image.new("RGBA", (2 * radius, 2 * radius), (0, 0, 0, 0))
        padded.alpha_composite(
            img,
            (
                radius - int(round(pivot[0])),
                radius - int(round(pivot[1])),
            ),
        )
        prepared = SpriteRaster(
            image=img,
            pivot=pivot,
            padded=padded,
            radius=radius,
            cache_key=key,
            working_scale=float(S),
            premultiplied=img.convert("RGBa"),
        )
        self._sprite_cache[key] = prepared
        return prepared

    # ---- Painting -----------------------------------------------------------

    @profile
    def render_at(
        self,
        clip_name: str,
        t: float,
        supersample: Optional[int] = None,
        scale: Optional[int] = None,
        solved=None,
        padding: Optional[RenderPadding] = None,
        *,
        raster_input: bool = False,
    ) -> Image.Image:
        """Render one frame at normalized time ``t`` (continuous — the GUI
        scrubs with this). Output size is ``(width*scale, height*scale)``;
        ``scale`` defaults to the document's ``frame.render_scale`` (1), so
        a doc can publish at 2x/4x resolution while geometry stays authored
        in base-frame units. ``solved`` may provide a previously computed
        ``(world, params)`` pair so the editor can share one solve between the
        sprite render, bone overlay, and hit testing. ``padding`` adds
        transparent render overscan around the logical frame *before* parts are
        painted; unlike padding a finished frame, this preserves pixels from
        rotations that would otherwise be clipped at the logical-frame edge.
        Set ``raster_input`` when the caller reads these pixels during part
        recording.
        """
        fr = self.frame
        w, h = int(fr["width"]), int(fr["height"])
        pad_left, pad_top, pad_right, pad_bottom = normalize_render_padding(padding)
        out_w = w + pad_left + pad_right
        out_h = h + pad_top + pad_bottom
        rs = int(scale if scale is not None else fr.get("render_scale", 1))
        rs = max(1, rs)
        ss = max(1, int(supersample if supersample is not None else fr.get("supersample", 4)))
        if supersample is None and not raster_input:
            ss = max(ss, part_supersample.get(), canvas_detail.get())
        S = float(rs * ss)
        canvas_size = int(out_w * S), int(out_h * S)
        img = raster_input_canvas(canvas_size) if raster_input else Image.new("RGBA", canvas_size)
        draw = blending_draw(img)
        world, params = solved if solved is not None else self.solve(clip_name, t)
        world = translate_bone_worlds(world, float(pad_left), float(pad_top))

        # Raster preparation and z-order remain deterministic on the caller
        # thread. Independent non-zero SVG transforms can then run concurrently;
        # composition below still happens strictly in authoritative part order.
        paint_items: List[Tuple[dict, Optional[SpriteRaster]]] = []
        rotation_slots: List[int] = []
        rotation_requests: List[Tuple[SpriteRaster, float]] = []
        ordered = ordered_parts(visible_parts(self.parts, self.features), params)
        selection = part_selection.get()
        if selection is not None and not raster_input:
            selection.order = tuple(part["name"] for part in ordered)
            ordered = [part for part in ordered if part["name"] in selection.names]
        for part in ordered:
            sprite = self.sprite_raster(part, S) if part.get("kind") == "sprite" else None
            slot = len(paint_items)
            paint_items.append((part, sprite))
            if sprite is None:
                continue
            bone_name = part.get("bone")
            if bone_name not in world:
                continue
            delta = normalize_degrees(
                world[bone_name].angle - float(part.get("rest_angle", 0.0))
            )
            if delta != 0.0:
                rotation_slots.append(slot)
                rotation_requests.append((sprite, delta))

        prepared_rotations: Dict[int, Image.Image] = {}
        # Prepare rotated rasters when the caller needs painted pixels.
        if rotation_requests and (PAINTING or raster_input):
            prepared_rotations = dict(
                zip(
                    rotation_slots,
                    self._sprite_transform_cache.rotated_many(rotation_requests),
                )
            )

        # Record the bone group before the painter combines the parts.
        head_bones = {"head"}
        while True:
            children = {bone["name"] for bone in self.bones if bone.get("parent") in head_bones}
            if children <= head_bones:
                break
            head_bones.update(children)
        for slot, (part, sprite) in enumerate(paint_items):
            paint_part(
                img,
                draw,
                part,
                world,
                S,
                params,
                self.palette,
                sprite=sprite,
                transform_cache=self._sprite_transform_cache,
                rotated_sprite=prepared_rotations.get(slot),
                on_head=part.get("bone") in head_bones,
            )
        if ss == 1:
            return img
        # SVG parts are already antialiased at the supersample resolution.
        # Lanczos adds negative-lobe ringing around high-contrast white shells,
        # which survives as isolated pale pixels around the transparent sprite.
        return downsampled_canvas(img, (out_w * rs, out_h * rs))

    def measure_render_padding(
        self,
        samples,
        *,
        margin: int = 2,
        probe_padding: Optional[RenderPadding] = None,
    ) -> Tuple[int, int, int, int]:
        """Measure the overscan needed to preserve the supplied rendered poses.

        ``render_at`` intentionally paints into a fixed logical canvas unless a
        caller supplies ``padding``.  That is appropriate for an editor viewport,
        but sprite publication must not silently sever a hand, weapon, or rotated
        limb just because an authored pose leaves the nominal frame.

        This helper performs a cheap 1x/1-supersample probe for the exact clip
        times that a caller plans to publish, measures their alpha bounds in a
        generously padded canvas, and returns the smallest logical-pixel
        ``(left, top, right, bottom)`` overscan that contains them plus ``margin``.
        The final render can then use that padding at its normal resolution.

        The probe is deliberately separate from sprite sampling: callers pass the
        times they actually intend to render, whether those are legacy publication
        samples, an adaptive bake plan, or a hand-picked review sequence.
        """
        fr = self.frame
        width = int(fr["width"])
        height = int(fr["height"])
        margin = max(0, int(margin))
        if probe_padding is None:
            # A full nominal-frame radius on every side is generous enough for a
            # limb/weapon orbit without making the sequential 1x probe expensive.
            probe_padding = max(width, height)
        probe_left, probe_top, probe_right, probe_bottom = normalize_render_padding(
            probe_padding
        )
        required = [0, 0, 0, 0]
        saw_sample = False
        for clip_name, t in samples:
            saw_sample = True
            image = self.render_at(
                str(clip_name),
                float(t),
                supersample=1,
                scale=1,
                padding=(probe_left, probe_top, probe_right, probe_bottom),
            )
            bbox = image.getchannel("A").getbbox()
            if bbox is None:
                continue
            if (
                bbox[0] <= 0
                or bbox[1] <= 0
                or bbox[2] >= image.width
                or bbox[3] >= image.height
            ):
                raise ValueError(
                    f"render-padding probe for {clip_name!r} reached the probe canvas edge; "
                    "increase probe_padding instead of accepting clipped bounds"
                )
            logical_left = probe_left
            logical_top = probe_top
            logical_right = probe_left + width
            logical_bottom = probe_top + height
            required[0] = max(required[0], logical_left - bbox[0])
            required[1] = max(required[1], logical_top - bbox[1])
            required[2] = max(required[2], bbox[2] - logical_right)
            required[3] = max(required[3], bbox[3] - logical_bottom)
        if not saw_sample:
            return (0, 0, 0, 0)
        return tuple(max(0, int(math.ceil(value)) + margin) for value in required)

    def frame_time(self, clip_name: str, frame_idx: int | float, nframes: Optional[int] = None) -> float:
        """Normalized time for a frame index under the loop conventions:
        loops sample i/n (no duplicated end frame), one-shots i/(n-1)."""
        clip = self.clips.get(clip_name) or {}
        n = int(nframes or clip.get("frames", 8))
        return frame_phase(frame_idx, n, bool(clip.get("loop", True)))

    def frame_sample(
        self,
        clip_name: str,
        frame_idx: int | float,
        nframes: int,
        *,
        padding: Optional[RenderPadding] = None,
        phase_at_frame: Callable[[int | float], float] | None = None,
    ) -> Tuple[float, float]:
        """Get the phase and the floor offset in base-frame units.

        Use the supplied frame clock for the pose and for row planting.
        """
        clock = phase_at_frame or (lambda index: self.frame_time(clip_name, index, nframes))
        index = frame_idx if isinstance(frame_idx, float) else range(nframes)[frame_idx]
        time = clock(index)
        mode = (self.frame.get("plant") or {}).get(clip_name)
        times = (
            [clock(k) for k in range(nframes)]
            if mode == "row" and nframes > 0
            else [time]
        )
        return time, self.plant_offsets(clip_name, times, padding=padding)[0]

    def render_frame(
        self,
        clip_name: str,
        frame_idx: int | float,
        nframes: int,
        *,
        padding: Optional[RenderPadding] = None,
        phase_at_frame: Callable[[int | float], float] | None = None,
        raster_input: bool = False,
    ) -> Image.Image:
        """Render a keyframe or evaluate a pose between keyframes."""
        time, lift = self.frame_sample(
            clip_name, frame_idx, nframes, padding=padding, phase_at_frame=phase_at_frame
        )
        return self.render_planted(clip_name, time, lift, padding=padding, raster_input=raster_input)

    def render_planted(
        self, clip_name: str, t: float, lift: float, *,
        padding: Optional[RenderPadding] = None,
        scale: Optional[int] = None,
        supersample: Optional[int] = None,
        sampled_channels: Mapping[str, float] | None = None,
        raster_input: bool = False,
    ) -> Image.Image:
        """``render_at`` with the whole figure ``lift`` base-frame units lower
        (``plant_offsets``): the root, and each IK target with it, so a foot
        that rides an IK target moves with the body instead of bending it.
        Supply sampled channels to use the composed pose for this shift."""
        solved = None
        if lift or sampled_channels is not None:
            sample = self.sample(clip_name, t) if sampled_channels is None else sampled_channels
            overrides = self.lowered(clip_name, t, lift, sampled_channels=sample) if lift else None
            solved = self.solve(clip_name, t, channel_overrides=overrides, sampled_channels=sample)
        return self.render_at(clip_name, t, solved=solved, padding=padding, scale=scale, supersample=supersample, raster_input=raster_input)

    def lowered(
        self, clip_name: str, t: float, lift: float, *, sampled_channels: Mapping[str, float] | None = None,
    ) -> Dict[str, float]:
        """The channel overrides that move the whole figure of ``clip_name``
        at ``t`` ``lift`` base-frame units lower, for ``solve``."""
        s = self.sample(clip_name, t) if sampled_channels is None else sampled_channels
        moved = {"root_y": s.get("root_y", 0.0) + lift}
        for leg in self.ik_legs:
            key = f"{leg.get('channel_prefix', 'foot')}_lift"
            moved[key] = s.get(key, float(leg.get("rest_lift", 0.0))) - lift
        for chain in self.ik_chains:
            key = f"{chain.get('channel_prefix', 'target')}_y"
            moved[key] = s.get(key, float(chain.get("rest_y", 0.0))) + lift
        return moved

    def _floor_cache_for(self, clip_name: str) -> OrderedDict[tuple, int]:
        # Editor changes can modify nested rig data in place.
        geometry = (
            self.source_path, self.frame, self.bones, self.ik_legs, self.ik_chains,
            self.parts, self.features, self.palette, self.svg_source,
        )
        if geometry != self._floor_geometry:
            self._floor_geometry = deepcopy(geometry)
            self._floor_by_clip.clear()
        motion = self.clips.get(clip_name), transform_pins(self, clip_name, create=False)
        cached = self._floor_by_clip.get(clip_name)
        if cached is None or cached[0] != motion:
            cached = deepcopy(motion), OrderedDict()
            self._floor_by_clip[clip_name] = cached
        return cached[1]

    def _measure_floor(
        self,
        clip_name: str,
        times: tuple[float, ...],
        padding: Tuple[int, int, int, int],
        cache: OrderedDict[tuple, int],
    ) -> int:
        from ..core.measure import visible_bbox

        key = times, padding
        if key not in cache:
            bottom = 0
            for time in times:
                box = visible_bbox(self.render_at(clip_name, time, padding=padding, raster_input=True))
                if box is not None:
                    bottom = max(bottom, box[3])
            cache[key] = bottom
            # Subframe scrubbing can request an unlimited number of phases.
            if len(cache) > 128:
                cache.popitem(last=False)
        cache.move_to_end(key)
        return cache[key]

    def standing_floor(self, *, padding: Optional[RenderPadding] = None) -> float:
        """Get the lowest visible edge of the idle frames in base-frame units.

        Measure from the top of the canvas, including any padding.
        """
        idle = int((self.clips.get("idle") or {}).get("frames", 8))
        times = tuple(self.frame_time("idle", k, idle) for k in range(idle))
        bottom = self._measure_floor(
            "idle", times, normalize_render_padding(padding), self._floor_cache_for("idle")
        )
        return bottom / max(1, int(self.frame.get("render_scale", 1)))

    def plant_offsets(self, clip_name: str, times: Sequence[float], *, padding: Optional[RenderPadding] = None) -> List[float]:
        """How far down (base-frame units) ``frame.plant`` moves the root of
        each frame of ``clip_name`` (sampled at ``times``) so that its feet are
        on the ground the body stands on: the lowest visible row of the
        ``idle`` frames.

        ``frame.plant`` maps a clip to ``"each"`` (every frame touches the
        ground: a walk has a foot down in each) or ``"row"`` (the row's lowest
        frame touches it: a run leaves the ground between strides). A clip it
        does not name is drawn as authored. The game draws every row of a
        sheet on the standing body, so a walk whose legs swing lower than they
        stand drew its feet in the floor, and one whose hip rides higher drew
        them over it."""
        mode = (self.frame.get("plant") or {}).get(clip_name)
        if len(times) == 0 or mode not in ("each", "row") or clip_name == "idle":
            return [0.0] * len(times)
        floor = self.standing_floor(padding=padding)
        pad = normalize_render_padding(padding)
        cache = self._floor_cache_for(clip_name)
        scale = max(1, int(self.frame.get("render_scale", 1)))
        if mode == "row":
            bottom = self._measure_floor(clip_name, tuple(times), pad, cache)
            return [floor - bottom / scale] * len(times)
        return [
            floor - self._measure_floor(clip_name, (time,), pad, cache) / scale
            for time in times
        ]


# ---- Part painting -----------------------------------------------------------
# Module-level so generated Python targets (rigdoc_codegen) can paint the
# same part vocabulary without carrying a RigDocument around.


# -- compositing seams ------------------------------------------------------------
#
# A character that composes more than its rig — effect layers behind or in front
# of the body, a body painted on one canvas and laid onto another — does it
# through these two functions instead of ``Image.alpha_composite``. Unrecorded
# they are exactly ``alpha_composite``. Under ``part_flipbook.recorded_paint``
# they tell the flipbook what the frame is made of, in paint order: an effect
# layer becomes an overlay draw, and a composited body brings its part draws
# with it. Call them through the module (``rigdoc.composite_layer``) so the
# recorder can see the call.


@lru_cache(maxsize=4)
def _clear(size: Tuple[int, int]) -> Image.Image:
    return Image.new("RGBA", size, (0, 0, 0, 0))


def clear_canvas(size: Tuple[int, int]) -> Image.Image:
    """A new transparent canvas. All of one size share their pixels, and the
    first paint gives a canvas its own (Pillow copies a read-only image before
    it writes). A recording paints none of its canvases, and to clear 20 MB
    for each was a tenth of its time."""
    shared = _clear((int(size[0]), int(size[1])))
    canvas = shared._new(shared.im)
    canvas.readonly = 1
    return canvas


def raster_input_canvas(size: Tuple[int, int]) -> Image.Image:
    """Make a transparent canvas for an effect that reads its pixels."""
    return Image.new("RGBA", size, (0, 0, 0, 0))


def composite_layer(
    canvas: Image.Image, layer: Image.Image, dest: Tuple[int, int] = (0, 0), *, name: str = "overlay"
) -> None:
    """Composite a frame-local raster (an effect layer) onto ``canvas``."""
    canvas.alpha_composite(layer, dest)


def composite_canvas(canvas: Image.Image, frame: Image.Image, dest: Tuple[int, int] = (0, 0)) -> None:
    """Composite a frame painted by ``blit_rotated`` (and these seams) onto
    ``canvas`` with its top left at ``dest``. A negative ``dest`` cuts the
    frame (a crop)."""
    dx, dy = int(dest[0]), int(dest[1])
    canvas.alpha_composite(frame, (max(0, dx), max(0, dy)), (max(0, -dx), max(0, -dy)))


def composite_scaled_layer(
    canvas: Image.Image, layer: Image.Image, factor: int, dest: Tuple[int, int] = (0, 0), *, name: str = "overlay"
) -> None:
    """Composite ``layer`` enlarged ``factor`` times (premultiplied bicubic) onto
    ``canvas`` with its top left at ``dest``, cut to the canvas.

    For an effect too soft to need its full resolution (a wide glow): painted
    small, it is published small and drawn scaled: ``factor`` squared fewer texels."""
    big = resize_transparent_sprite(layer, (layer.width * factor, layer.height * factor))
    canvas.alpha_composite(big.crop((0, 0, canvas.width - dest[0], canvas.height - dest[1])), dest)


# Three more seams return a NEW frame made from a painted one. Under the
# recorder the new frame brings the old one's draws, transformed: what the
# frame is made of survives a supersample reduction, a mirror and a fade.


def downsampled_canvas(frame: Image.Image, size: Tuple[int, int], resample=None) -> Image.Image:
    """A supersampled frame reduced to ``size`` (``render_at``'s last step):
    premultiplied bicubic, or ``frame.resize(size, resample)`` for a painter
    that reduces with its own filter.

    Recorded, each part keeps its own raster, reduced by the same filter, at
    its exact (fractional) place: a supersampled rig is drawn at whole frame
    pixels by no part, so its flipbook places parts continuously."""
    size = detailed_size(frame.size, size)
    if resample is not None:
        return frame.resize(size, resample)
    step = frame.width // size[0]
    if frame.mode == "RGBA" and 1 < step < 6 and frame.size == (size[0] * step, size[1] * step):
        # Most of a frame is empty: reduce the drawn box alone. Its edges are
        # on whole pixels of the result, past the reach of the filter.
        box = frame.getbbox()
        if box is None:
            return Image.new("RGBA", size)
        left, top = (max(0, n // step - 3) for n in box[:2])
        right, bottom = (min(side, -(-n // step) + 3) for n, side in zip(box[2:], size))
        drawn = frame.crop((left * step, top * step, right * step, bottom * step))
        reduced = Image.new("RGBA", size)
        reduced.paste(resize_transparent_sprite(drawn, (right - left, bottom - top), reducing_gap=3.0), (left, top))
        return reduced
    return resize_transparent_sprite(frame, size, reducing_gap=3.0)


def mirrored_canvas(frame: Image.Image) -> Image.Image:
    """``frame`` mirrored left to right about its centre."""
    return frame.transpose(Image.FLIP_LEFT_RIGHT)


def faded_canvas(frame: Image.Image, opacity: float) -> Image.Image:
    """``frame`` faded AS ONE PICTURE: its alpha scaled by ``opacity``.

    Not the same as fading each part: overlapping parts do not show through
    each other. Recorded, it is the frame's opacity, not each draw's."""
    faded = frame.copy()
    faded.putalpha(frame.getchannel("A").point(lambda value: int(value * opacity)))
    return faded


@profile
def squashed_sprite(sprite: Image.Image, pivot: Point, scale_y: float) -> Tuple[Image.Image, Point]:
    """``sprite`` scaled by ``scale_y`` vertically about its whole-pixel pivot
    row, and its pivot there (on the same whole row of the result).

    The squash a part flipbook's draw carries is this transform exactly: a
    continuous scale about the pivot (LANCZOS over a fractional box). Resized to a whole number of rows instead (LANCZOS, the
    rule until 2026-10-04), the squash came out up to half a pixel taller or
    shorter than its draw scale and robot v3's squashed torso failed the replay
    (a blob of 7 on `jab`[0])."""
    w, h = sprite.size
    py = float(round(pivot[1]))
    # Rows of the result, in the source's own coordinates: the content spans
    # py - py*s .. py + (h - py)*s, plus the filter's reach.
    top = math.floor(py - py * scale_y) - 3
    bottom = math.ceil(py + (h - py) * scale_y) + 3
    # The source rows those map back to, inside a transparent margin (a resize
    # box may not leave its image).
    margin = int(math.ceil(4.0 / scale_y)) + 2
    padded = Image.new("RGBA", (w, h + 2 * margin), (0, 0, 0, 0))
    padded.paste(sprite, (0, margin))
    y0 = py + (top - py) / scale_y + margin
    y1 = py + (bottom - py) / scale_y + margin
    squashed = padded.resize((w, bottom - top), Image.Resampling.LANCZOS, box=(0.0, y0, float(w), y1))
    return squashed, (pivot[0], py - top)


def scaled_sprite(sprite: Image.Image, pivot: Point, scale_x: float, scale_y: float) -> Tuple[Image.Image, Point]:
    """Scale each axis about the same pivot."""
    if scale_x != 1.0 and scale_x > 0.0:
        transposed, anchor = squashed_sprite(sprite.transpose(Image.Transpose.TRANSPOSE), pivot[::-1], scale_x)
        sprite, pivot = transposed.transpose(Image.Transpose.TRANSPOSE), anchor[::-1]
    if scale_y != 1.0 and scale_y > 0.0:
        sprite, pivot = squashed_sprite(sprite, pivot, scale_y)
    return sprite, pivot


@profile
def _rotate_bounded(sprite: Image.Image, pivot: Point, angle: float,
                    resample) -> Tuple[Image.Image, Point]:
    """Rotate only the raster and its filter margin. Return image and pivot.

    Match the old rotation about the rounded pivot on a transparent square.
    A pivot outside the raster is valid; do not allocate pixels to reach it.
    The inverse affine map uses the same coefficients as Pillow.rotate.
    """
    w, h = sprite.size
    px, py = pivot
    ix, iy = round(px), round(py)
    radius = math.ceil(max(math.hypot(x - px, y - py)
                           for x in (0, w) for y in (0, h))) + 2
    # Keep the old path for filters with different coordinate rounding.
    if sprite.mode != "RGBA" or resample not in (RESAMPLING.BILINEAR, RESAMPLING.BICUBIC):
        pad = Image.new("RGBA", (2 * radius, 2 * radius), (0, 0, 0, 0))
        pad.alpha_composite(sprite, (radius - ix, radius - iy))
        return (rotate_transparent_sprite(pad, -angle, center=(radius, radius),
                                          resample=resample), (radius, radius))

    # Two transparent pixels cover the bicubic filter. They also prevent
    # Pillow from extending the edge texels of the source raster.
    margin = 2
    radians = -math.radians((-angle) % 360.0)
    c, s = round(math.cos(radians), 15), round(math.sin(radians), 15)
    corners = [(c * x - s * y, s * x + c * y)
               for x in (-ix - margin, w - ix + margin)
               for y in (-iy - margin, h - iy + margin)]
    # Bound the result by the old square as well as the rotated rectangle.
    left = max(-radius, math.floor(min(x for x, _ in corners)))
    top = max(-radius, math.floor(min(y for _, y in corners)))
    right = min(radius, math.ceil(max(x for x, _ in corners)))
    bottom = min(radius, math.ceil(max(y for _, y in corners)))

    box = sprite.getbbox()
    if box is None:
        return Image.new("RGBA", (1, 1)), (0, 0)
    if box != (0, 0, w, h):
        # Keep the transform origin so Pillow samples the same coordinates.
        x0, y0, x1, y1 = box
        ink = [(c * x - s * y, s * x + c * y)
               for x in (x0 - ix - margin, x1 - ix + margin)
               for y in (y0 - iy - margin, y1 - iy + margin)]
        right = min(right, math.ceil(max(x for x, _ in ink)))
        bottom = min(bottom, math.ceil(max(y for _, y in ink)))
        if (x1, y1) != (w, h):
            sprite = sprite.crop((0, 0, x1, y1))
            w, h = sprite.size

    source = Image.new("RGBa", (w + 2 * margin, h + 2 * margin), (0, 0, 0, 0))
    source.paste(sprite.convert("RGBa"), (margin, margin))
    matrix = (c, s, c * left + s * top + ix + margin,
              -s, c, -s * left + c * top + iy + margin)
    result = source.transform((right - left, bottom - top), Image.Transform.AFFINE,
                              matrix, resample=resample)
    return result.convert("RGBA"), (-left, -top)


def blit_rotated(
    canvas: Image.Image,
    sprite: Image.Image,
    pivot: Point,
    world_px: Point,
    delta_deg: float,
    opacity: float = 1.0,
    *,
    prepared: Optional[SpriteRaster] = None,
    transform_cache: Optional[SpriteTransformCache] = None,
    rotated_sprite: Optional[Image.Image] = None,
    part_name: Optional[str] = None,
    on_head: bool = False,
    resample=None,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    part_parent: Optional[str] = None,
    resample_local: bool = False,
    paint=None,
    family: frozenset = frozenset(),
) -> None:
    """Rotate ``sprite`` about its ``pivot`` by ``delta_deg`` and composite it so
    the pivot lands at ``world_px``.

    The scales stretch the sprite about its pivot first (``scaled_sprite``),
    in its own frame: a part flipbook records the unsquashed raster with the
    squash on its draw.

    ``resample`` turns an unprepared raster with that filter (bicubic when
    ``None``); a prepared one is turned by ``rotation_resample``.

    ``part_name`` paints nothing; it names the draw for a recording flipbook
    (its track). Supply ``part_parent`` to keep the track's identity and
    record its parent. Use ``None`` for a bound root.
    Use ``resample_local`` to keep one reduced raster at all placements.
    ``paint`` and ``family`` paint nothing: they tell a recording which colours
    of the sprite a look can change (``recolour.Amounts``).

    Rig documents pass a prepared pivot-centered raster and a bounded transform
    cache. Standalone callers retain the original behavior through the public
    ``sprite`` / ``pivot`` arguments.
    """
    if (scale_x != 1.0 and scale_x > 0.0) or (scale_y != 1.0 and scale_y > 0.0):
        sprite, pivot = scaled_sprite(sprite, pivot, scale_x, scale_y)
        prepared = None
        rotated_sprite = None
    angle = normalize_degrees(delta_deg)
    px, py = pivot

    # Most rigid torso/head pieces and every part at its rest pose need no
    # rotation. Composite the cropped source directly instead of allocating a
    # padded square and asking PIL to resample an unchanged image.
    if angle == 0.0:
        source = sprite
        if opacity < 1.0:
            source = sprite.copy()
            source.putalpha(
                source.getchannel("A").point(lambda value: int(value * opacity))
            )
        canvas.alpha_composite(
            source,
            (
                int(round(world_px[0])) - int(round(px)),
                int(round(world_px[1])) - int(round(py)),
            ),
        )
        return

    if prepared is not None:
        if rotated_sprite is not None:
            rot = rotated_sprite
            anchor_x = rot.width // 2
            anchor_y = rot.height // 2
        elif transform_cache is not None:
            rot = transform_cache.rotated(prepared, angle)
            anchor_x = rot.width // 2
            anchor_y = rot.height // 2
        else:
            R = prepared.radius
            rot = rotate_transparent_sprite(
                prepared.padded,
                -angle,
                center=(R, R),
            )
            anchor_x = R
            anchor_y = R
    else:
        rot, (anchor_x, anchor_y) = _rotate_bounded(
            sprite, pivot, angle, RESAMPLING.BICUBIC if resample is None else resample,
        )
    if opacity < 1.0:
        # Cached rotations stay full-opacity and immutable; fade a throwaway copy.
        rot = rot.copy()
        rot.putalpha(rot.getchannel("A").point(lambda v: int(v * opacity)))
    canvas.alpha_composite(
        rot,
        (
            int(round(world_px[0])) - anchor_x,
            int(round(world_px[1])) - anchor_y,
        ),
    )


def part_channel_opacity(part: dict, params: Dict[str, float]) -> float:
    """The opacity a part's ``opacity_channel`` gives it in a pose, in [0, 1].

    Default 0: a part bound to an opacity channel is HIDDEN in clips that do
    not drive that channel (a blade only shows in clips that animate
    slash_vis).

    `opacity_default` inverts that for the member of a SWAP SET that is the
    normal one. A torso needs alternates it can cut to, and the default-hidden
    rule cannot express "this one unless told otherwise": binding the base
    torso to a channel would erase it from every clip that never mentions the
    swap, which is most of them.

    Every consumer that decides whether a part shows must read it here, or a
    default-visible part (the robot's antenna) vanishes from that consumer.
    """
    oc = part.get("opacity_channel")
    if not oc:
        return 1.0
    return clamp(params.get(oc, float(part.get("opacity_default", 0.0))), 0.0, 1.0)


@profile
def paint_part(
    img: Image.Image,
    draw: ImageDraw.ImageDraw,
    part: dict,
    world: Dict[str, BoneWorld],
    S: float,
    params: Dict[str, float],
    palette: Dict[str, str],
    sprite: Optional[Union[SpriteRaster, Tuple[Image.Image, Point]]] = None,
    transform_cache: Optional[SpriteTransformCache] = None,
    rotated_sprite: Optional[Image.Image] = None,
    on_head: bool = False,
) -> None:
    bone_name = part.get("bone")
    if bone_name not in world:
        return
    opacity = part_channel_opacity(part, params)
    if opacity <= 0.01:
        return
    # Global body fade (default 1.0) — a clip can phase the WHOLE character in/out
    # (e.g. a blink dematerialize) by driving ``body_opacity`` without tagging every
    # part with its own channel. No clip setting it leaves rendering unchanged.
    opacity *= clamp(params.get("body_opacity", 1.0), 0.0, 1.0)
    if part.get("kind") == "sprite":
        if sprite is None:
            return
        bw = world[bone_name]
        if isinstance(sprite, SpriteRaster):
            spr_img, pivot = sprite.image, sprite.pivot
            prepared = sprite
        else:
            spr_img, pivot = sprite
            prepared = None
        delta = bw.angle - float(part.get("rest_angle", 0.0))
        #  `bone.<name>.flip_x` mirrors a part about its own pivot. A clip
        # that never sets it renders exactly as before, so this is additive. The
        # mirror is applied in the part's LOCAL frame and the bone transform then
        # applies as usual, which is what an author means by "face the other way":
        # the head turns, it does not orbit.  a mirrored raster cannot come from
        # the rotation cache (that cache is keyed by angle alone), so the prepared
        # and pre-rotated fast paths are declined for this part only.
        if params.get(f"bone.{bone_name}.flip_x", 0.0) >= 0.5:
            spr_img = spr_img.transpose(Image.FLIP_LEFT_RIGHT)
            pivot = (spr_img.width - pivot[0], pivot[1])
            prepared = None
            rotated_sprite = None
        #  `bone.<name>.scale_y` squashes a part about its own pivot. Absent
        # or 1.0 renders exactly as before. Anchoring at the PIVOT is the whole
        # point: a squashed torso keeps its hip where the hips are, and shortens
        # upward, so whatever hangs off it moves by a knowable amount.
        #  The squash is ``blit_rotated``'s to apply (``scale_y``): a part
        # flipbook then records ONE raster drawn squashed, not a raster per
        # squash (robot v3 stored 13 heads and 30 torsos, 2026-10-04).
        # Quantized as a part flipbook's table stores a draw's squash (4
        # places), so the frame and its replay squash by the same amount.
        sy = round(float(params.get(f"bone.{bone_name}.scale_y", 1.0)), 4)
        if sy != 1.0 and sy > 0.0:
            prepared = None
            rotated_sprite = None
        else:
            sy = 1.0
        blit_rotated(
            img,
            spr_img,
            pivot,
            (bw.origin[0] * S, bw.origin[1] * S),
            delta,
            opacity,
            prepared=prepared,
            transform_cache=transform_cache,
            rotated_sprite=rotated_sprite,
            part_name=str(part.get("name") or bone_name),
            on_head=on_head,
            scale_y=sy,
        )
        return
    fill = parse_color(part.get("fill", "#FFFFFF"), palette, opacity)
    outline = parse_color(part.get("outline"), palette, opacity)
    ow = float(part.get("outline_w", 0.0)) * S
    translucent = (fill is not None and fill[3] < 255) or (
        outline is not None and outline[3] < 255
    )
    if translucent:
        # gnu_ton rule: translucent shapes composite via a scratch layer;
        # drawing them directly would replace destination alpha.
        target = Image.new("RGBA", img.size, (0, 0, 0, 0))
        tdraw = blending_draw(target)
    else:
        target, tdraw = img, draw
    bw = world[bone_name]
    kind = part.get("kind", "polygon")
    if kind == "polygon":
        pts = [
            (p[0] * S, p[1] * S)
            for p in (bw.to_world(tuple(q)) for q in part.get("points", []))
        ]
        if len(pts) >= 3:
            radius = float(part.get("radius", 0.0)) * S
            poly = rounded_polygon(pts, radius) if radius > 0 else pts
            draw_polygon(tdraw, poly, fill, outline, ow)
    elif kind == "capsule":
        a_local = tuple(part.get("a", (0.0, 0.0)))
        b_local = part.get("b")
        if b_local is None:
            b_local = (bw.length, 0.0)
        a = bw.to_world(a_local)
        b = bw.to_world(tuple(b_local))
        r = float(part.get("radius", 2.0)) * S
        draw_capsule(
            tdraw,
            (a[0] * S, a[1] * S),
            (b[0] * S, b[1] * S),
            r,
            fill,
            outline if outline is not None else fill,
            ow * 0.5,
        )
    elif kind == "circle":
        # Optional "ry" stretches the circle into an ellipse (eyes).
        c = bw.to_world(tuple(part.get("center", (0.0, 0.0))))
        rx = float(part.get("radius", 2.0)) * S
        ry = float(part.get("ry", part.get("radius", 2.0))) * S
        box = (c[0] * S - rx, c[1] * S - ry, c[0] * S + rx, c[1] * S + ry)
        if outline is not None and ow > 0:
            tdraw.ellipse(box, fill=fill, outline=outline, width=max(1, int(ow)))
        else:
            tdraw.ellipse(box, fill=fill)
    if translucent:
        img.alpha_composite(target)


# ---- Sheet / GIF export ----------------------------------------------------


def render_sheet_for_doc(doc: RigDocument, out_dir: Path, **sheet_options) -> List[Path]:
    """Render a rig document with the shared sheet builder.

    Pass sheet options to override the document's defaults. Set `parts=True`
    to publish part products with the same rows and placements as the sheet.
    """
    from .sheet_build import build_sheet, rendering_canonical_only

    fr = doc.frame
    rs = max(1, int(fr.get("render_scale", 1)))
    # Rigged docs live under targets/characters/rigged/ and render through the
    # trim-aware CharacterAnimator path, so they pack by the target's default
    # pack-group policy (registry/pack_groups.py). A doc may still opt out per
    # frame via `frame.trim: false`; absent that, `None` defers to the policy.
    options = dict(
        frame_size=(int(fr["width"]) * rs, int(fr["height"]) * rs),
        sheet_tuning=doc.sprite_tuning or None,
        authored_faces_left=doc.authored_faces_left,
        actor_metadata=doc.data.get("actor_metadata"),
        trim=fr.get("trim"),
    )
    options.update(sheet_options)
    parts = options.get("parts", False)
    if parts:
        options.setdefault("frame_transform_out", {})
    rows = doc.rows()
    draw = doc.render_frame
    out_dir = Path(out_dir)
    outputs = build_sheet(target=doc.name, rows=rows, render_fn=draw, out_dir=out_dir, **options)
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    paths = [Path(outputs[k]) for k in keys if outputs.get(k)]
    if parts and not rendering_canonical_only():
        from .part_flipbook import publish_rig_flipbook

        part_options = {key: options[key] for key in ("tween_rows", "render_clip", "track_parents") if key in options}
        paths.extend(publish_rig_flipbook(
            doc.name, rows, draw, outputs, options["frame_transform_out"], out_dir, **part_options,
        ).values())
    return paths


def render_gifs_for_doc(doc: RigDocument, out_dir: Path, scale: int = 2) -> List[Path]:
    """One looping GIF per clip, rendered at ``scale``x base size."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fr = doc.frame
    w, h = int(fr["width"]) * scale, int(fr["height"]) * scale
    paths: List[Path] = []
    for name, frames, duration_ms in doc.rows():
        imgs = []
        for i in range(frames):
            frame = doc.render_frame(name, i, frames)
            bg = Image.new("RGBA", frame.size, (43, 33, 40, 255))
            bg.alpha_composite(frame)
            imgs.append(bg.convert("P").resize((w, h), Image.Resampling.NEAREST))
        path = out_dir / f"{doc.name}_{name}.gif"
        imgs[0].save(
            path, save_all=True, append_images=imgs[1:],
            duration=duration_ms, loop=0, disposal=2,
        )
        paths.append(path)
    return paths
