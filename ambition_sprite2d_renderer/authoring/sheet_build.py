"""Generic spritesheet builder for tack-on targets.

The tack-on render pipeline that most procedural characters and props
use under ``targets/``: builds a labeled spritesheet PNG, a per-row
YAML manifest, and a sidecar RON manifest that the sandbox's
`SheetRegistry` consumes at runtime.

This module is the *generic* piece — math, drawing primitives, the
`build_sheet` entry point, the RON emitters. Character-specific
drawing helpers (palettes, body parts, animation poses) live next to
the characters that use them — see
``targets/characters/_pirate_common.py`` for the pirate-family
helpers.

A target's ``render()`` function typically composes:

    from ...authoring.sheet_build import build_sheet
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=lambda anim, idx, n: _draw_my_frame(anim, idx, n),
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        auto_crop=True,
    )

`build_sheet` returns a dict of paths (``spritesheet`` / ``yaml`` /
``ron`` / ``preview`` / ``canonical`` / ``canonical_transparent``)
which the target's ``render()`` flattens into a `list[Path]` for the
discovery API.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from functools import lru_cache
from contextvars import ContextVar
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, MutableMapping, Optional, Sequence, Tuple, TYPE_CHECKING

from PIL import Image, ImageDraw, ImageFont

from .actor_contract import write_actor_contract_for_tackon
from .. import performance
from ..profiling import profile, profile_checkpoint
from .frame_source import CallableFrameSource, FrameSource
from ..core.measure import measure_body_metrics, visible_bbox
from ..core.manifest_ron import record_to_ron, records_to_ron, ron_tuning
from .rig import rotate_point
import os
import time
from dataclasses import dataclass
from ambition_sprite2d_renderer.core.draw import blending_draw

if TYPE_CHECKING:
    from .part_flipbook import PartFlipbook, TweenRows

RGBA = Tuple[int, int, int, int]


def hurtbox_with_union(hurtbox: dict) -> dict:
    """An authored hurtbox, plus the ``bbox`` union of its parts.

    ⛔ **publishing parts without this DISABLES what authoring them was for.**
    Two consumers read one field. The damage consumer prefers ``parts`` and is
    happy; the BODY consumer (``BodyMetrics::pose_body_bbox``) reads ``bbox``
    and nothing else, so a parts-only row falls through to the sheet's single
    static rectangle — authoring a crouch's hurtbox made the crouch's BODY less
    specific rather than more, which is the opposite of the intent, and silently.

    The union is not a second authority. It is the authored parts, summarised
    for the consumer that can only read one rectangle.
    """
    parts = hurtbox.get("parts")
    if not isinstance(parts, list) or not parts or hurtbox.get("bbox"):
        return hurtbox
    x0 = min(int(part["x"]) for part in parts)
    y0 = min(int(part["y"]) for part in parts)
    x1 = max(int(part["x"]) + int(part["w"]) for part in parts)
    y1 = max(int(part["y"]) + int(part["h"]) for part in parts)
    return {
        **hurtbox,
        "bbox": {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0},
    }


def publish_character_notes(
    manifest: MutableMapping[str, Any],
    metadata: Mapping[str, Any] | None,
) -> None:
    """Copy portable, freeform character-writing notes into sheet YAML.

    These fields are intentionally not part of the runtime actor contract. They
    travel with the art so a game, dialogue tool, or future author can opt into
    the suggested characterization without treating it as a normalized identity
    database.
    """
    if not metadata:
        return
    for key in ("authoring_description", "gameplay_description"):
        value = metadata.get(key)
        # These notes are keyed mappings now (prose-era configs are lifted into
        # the same shape by the loader). Publish either form: dropping mappings
        # would silently strip the notes from every structured character.
        if isinstance(value, Mapping) and value:
            manifest[key] = deepcopy(dict(value))
        elif isinstance(value, str) and value.strip():
            manifest[key] = value.strip()
    hints = metadata.get("dialogue_hints")
    if isinstance(hints, Mapping):
        copied = deepcopy(dict(hints))
        barks = copied.get("barks")
        if isinstance(barks, (list, tuple)):
            copied["barks"] = [
                str(bark).strip() for bark in barks if str(bark).strip()
            ]
        if copied:
            manifest["dialogue_hints"] = copied


_CANONICAL_ONLY = ContextVar("ambition_sheet_build_canonical_only", default=False)


def rendering_canonical_only() -> bool:
    """Whether this render is inside :func:`canonical_render_only`: no sheet,
    so no product built on one (a part flipbook) either."""
    return _CANONICAL_ONLY.get()


_QUALITY_TIER = ContextVar("ambition_sheet_build_quality_tier", default=False)


def rendering_quality_tier() -> bool:
    """Whether this render is inside :func:`quality_tier_render`: a sheet for a
    quality tier, whose part flipbook is NOT recorded again but derived from the
    full-resolution one (a tier table must name the full flipbook's parts, and
    a shape recording at another scale merges differently)."""
    return _QUALITY_TIER.get()


@contextmanager
def quality_tier_render():
    """Render a quality tier's sheet without publishing a part flipbook."""
    token = _QUALITY_TIER.set(True)
    try:
        yield
    finally:
        _QUALITY_TIER.reset(token)


@contextmanager
def canonical_render_only():
    """Limit this procedural-sheet family to a freshly drawn canonical.

    The target's normal ``render`` function still runs, preserving its private
    authoring implementation, but :func:`render_sheet` skips frame enumeration,
    packing, and manifests. This is the efficient default-portrait adapter for
    modules built on ``sheet_build``; it is not a universal character model.
    """

    token = _CANONICAL_ONLY.set(True)
    try:
        yield
    finally:
        _CANONICAL_ONLY.reset(token)


def _normalize_frame_padding(frame_padding: Any) -> Tuple[int, int, int, int]:
    """Return ``(left, top, right, bottom)`` publish padding.

    The common shorthand ``N`` means the same transparent border on every side,
    and ``(x, y)`` means horizontal/vertical padding. The result is always
    non-negative integers so callers can safely add it to frame geometry.
    """

    if frame_padding is None:
        return (0, 0, 0, 0)
    if isinstance(frame_padding, (int, float)):
        n = max(0, int(frame_padding))
        return (n, n, n, n)
    values = tuple(int(v) for v in frame_padding)
    if len(values) == 2:
        x, y = values
        return (max(0, x), max(0, y), max(0, x), max(0, y))
    if len(values) == 4:
        left, top, right, bottom = values
        return tuple(max(0, v) for v in (left, top, right, bottom))
    raise ValueError(
        "frame_padding must be None, a single integer, a 2-tuple, or a 4-tuple"
    )


def _shift_xy_payload(payload: Any, dx: float, dy: float) -> Any:
    """Translate common point payloads by ``(dx, dy)``.

    This handles the coordinate containers the sprite pipeline already emits:
    ``{x, y}``, ``[x, y]`` / ``(x, y)``, and nested mappings/lists containing
    those shapes. Non-coordinate payloads pass through unchanged.
    """

    if isinstance(payload, Mapping):
        if "x" in payload and "y" in payload:
            shifted = dict(payload)
            shifted["x"] = round(float(payload["x"]) + dx, 3)
            shifted["y"] = round(float(payload["y"]) + dy, 3)
            return shifted
        return {k: _shift_xy_payload(v, dx, dy) for k, v in payload.items()}
    if isinstance(payload, tuple) and len(payload) == 2 and all(isinstance(v, (int, float)) for v in payload):
        return (round(float(payload[0]) + dx, 3), round(float(payload[1]) + dy, 3))
    if isinstance(payload, list) and len(payload) == 2 and all(isinstance(v, (int, float)) for v in payload):
        return [round(float(payload[0]) + dx, 3), round(float(payload[1]) + dy, 3)]
    if isinstance(payload, list):
        return [_shift_xy_payload(v, dx, dy) for v in payload]
    return payload


def _pad_rgba_frame(frame: Image.Image, frame_padding: Tuple[int, int, int, int]) -> Image.Image:
    left, top, right, bottom = frame_padding
    if left == top == right == bottom == 0:
        return frame
    padded = Image.new(
        "RGBA",
        (frame.width + left + right, frame.height + top + bottom),
        (0, 0, 0, 0),
    )
    padded.alpha_composite(frame, (left, top))
    return padded


#: How far inward to look for the taper that tells a tip from a truncation.
_CLIP_DEPTH = 6
#: Below this many opaque pixels an edge is a detail, not a severed shape.
_CLIP_MIN_RUN = 6
#: A cut edge is already at least this fraction of the width the shape reaches
#: just inside it — i.e. it never narrowed on its way out.
_CLIP_NO_TAPER = 0.5
_CLIP_OPAQUE = 200


@profile
def clipped_frame_edges(frame: Image.Image) -> List[str]:
    """Edges of `frame` where the drawing appears to have been CUT OFF.

    ⭐ **the drawing canvas IS the logical frame, so overflow is lost here and
    nowhere else.** Everything downstream sees only what survived: the packer
    trims each frame to its opaque bbox, and auto-crop then fits the sheet's
    frame to the union of those bboxes — a crop can only hug what was drawn. The
    packer's own losslessness assert compares trim geometry against the logical
    frame and therefore cannot see ink that was never there. That is why this
    check has to run on `render_fn`'s output, before padding, before trim.


    ⚠ **"touches the edge" is NOT the test, and using it would cry wolf on 74
    sheets** — with `auto_crop` the frame is fitted to the art, so touching the
    boundary is the normal case rather than a defect.

    ⛔ **and "a wide enough run along the edge" is not the test either, which
    cost a wrong number before this landed.** That phrasing hides a denominator:
    *wide relative to what?* Against the trimmed rect's width it flags
    `super_sanic`; against the logical frame's width it does not, and nothing
    justifies either choice. A criterion that changes its answer with an
    arbitrary denominator is not a criterion.

    ⭐ **so the test is the one thing that was actually measured: a truncated
    shape does not TAPER.** Compare the edge line against the widest the shape
    reaches within `_CLIP_DEPTH` lines inside it. A tip narrows on its way out; a
    cut arrives at the boundary already near full width. Denominator-free, and it
    matches every profile on the shipped roster:

        super_sanic idle   12 14 17 18 20 22 24 25   <- 12 vs 24 inward: CUT
        sanic       idle    0  0  0  0  3  6  8 11   <- empty edge: clean
        sanic       jump    0  0  0  0  0  0  0  0   <- touches, not cut
        v3          idle    0  7  9 11 11 13 13 13   <- empty edge: clean

    Returns the edge names, so a caller can say WHAT it saw rather than only that
    something was wrong.
    """
    if frame.width < 2 or frame.height < 2:
        return []
    alpha = frame.getchannel("A")
    width, height = frame.size
    depth = min(_CLIP_DEPTH, width // 2, height // 2)
    if depth < 1:
        return []

    def opaque_in_box(box: tuple[int, int, int, int]) -> int:
        # Pillow computes the strip histogram in C. The former getpixel loop
        # crossed the Python/Pillow boundary once per pixel and built point
        # lists for every depth on every frame; on a full SVG fighter sheet the
        # clipping guard alone consumed tens of seconds.
        histogram = alpha.crop(box).histogram()
        return sum(histogram[_CLIP_OPAQUE + 1 :])

    edges: List[str] = []
    for name, line_box in (
        ("top", lambda d: (0, d, width, d + 1)),
        ("bottom", lambda d: (0, height - 1 - d, width, height - d)),
        ("left", lambda d: (d, 0, d + 1, height)),
        ("right", lambda d: (width - 1 - d, 0, width - d, height)),
    ):
        # Most frames have no substantial ink on a boundary. Reject those from
        # the edge strip alone before measuring the six inward strips.
        at_edge = opaque_in_box(line_box(0))
        if at_edge < _CLIP_MIN_RUN:
            continue
        inward = max(
            (opaque_in_box(line_box(d)) for d in range(1, depth + 1)),
            default=0,
        )
        if at_edge >= max(_CLIP_MIN_RUN, _CLIP_NO_TAPER * inward):
            edges.append(name)
    return edges


def _translate_actor_metadata(actor_metadata: Any, dx: float, dy: float) -> Any:
    if not actor_metadata:
        return actor_metadata
    shifted = deepcopy(actor_metadata)
    sockets = shifted.get("sockets")
    if isinstance(sockets, Mapping):
        for socket in sockets.values():
            if isinstance(socket, MutableMapping) and "point" in socket:
                socket["point"] = _shift_xy_payload(socket["point"], dx, dy)
    return shifted


def _crop_rects(payload: Any, crop_x: int, crop_y: int) -> Any:
    """``payload`` with each pixel rect (``{x, y, w, h}``) in it moved by the
    auto-crop: the frame it was stated in lost ``crop_x`` columns on its left
    and ``crop_y`` rows on its top."""
    if isinstance(payload, Mapping):
        if all(k in payload for k in ("x", "y", "w", "h")):
            return {**payload, "x": int(payload["x"]) - crop_x, "y": int(payload["y"]) - crop_y}
        return {k: _crop_rects(v, crop_x, crop_y) for k, v in payload.items()}
    if isinstance(payload, list):
        return [_crop_rects(v, crop_x, crop_y) for v in payload]
    return payload


def _cropped_body_metrics(metrics: dict, crop_x: int, crop_y: int, fw: int, fh: int) -> dict:
    """An authored body (``body_metrics_fn``) in the frame the sheet publishes.

    ⛔ A target states its body in the frame it draws (padded), and the
    auto-crop then cuts that frame. Unmoved, the box kept the uncropped rows:
    the Officer's feet were drawn 29 px above the bottom of his box, which
    stood below the bottom of his 171 px frame. The feet anchor is restated
    against the cropped frame from the moved feet."""
    out = _crop_rects(metrics, crop_x, crop_y)
    feet = metrics.get("feet_pixel")
    if feet:
        fx, fy = float(feet["x"]) - crop_x, float(feet["y"]) - crop_y
        out["feet_pixel"] = {"x": round(fx, 3), "y": round(fy, 3)}
        out["feet_anchor_norm"] = {"x": round(fx / fw - 0.5, 6), "y": round(0.5 - fy / fh, 6)}
    return out


def _translate_attack_hitboxes(attack_hitboxes: Any, dx: float, dy: float) -> Any:
    if not attack_hitboxes:
        return attack_hitboxes
    return deepcopy(_shift_xy_payload(attack_hitboxes, dx, dy))


def _check_frame_crop(target: str, crop: Tuple[int, int, int, int], size: Tuple[int, int]) -> None:
    left, top, right, bottom = crop
    if not (0 <= left < right <= size[0] and 0 <= top < bottom <= size[1]):
        raise ValueError(f"{target}: crop {crop} is outside the padded frame {size}")


@profile
def _render_canonical_only(source: FrameSource, out_dir: Path) -> dict[str, Path]:
    target = source.target
    frame_crop = getattr(source, "frame_crop", None)
    image = _paint_canonical_frame(
        target, source.rows, source.render_fn, getattr(source, "frame_padding", None),
        int(source.crop_margin) if source.auto_crop and frame_crop is None else None,
    )
    if frame_crop is not None:
        _check_frame_crop(target, frame_crop, image.size)
        image = image.crop(frame_crop)
    out_dir.mkdir(parents=True, exist_ok=True)
    canonical = out_dir / f"{target}_canonical.png"
    transparent = out_dir / f"{target}_canonical_transparent.png"
    background = Image.new("RGBA", image.size, (43, 33, 40, 255))
    background.alpha_composite(image)
    background.save(canonical)
    image.save(transparent)
    return {
        "canonical": canonical,
        "canonical_transparent": transparent,
        "spritesheet": out_dir / f"{target}_spritesheet.png",
        "yaml": out_dir / f"{target}_spritesheet.yaml",
        "ron": out_dir / f"{target}_spritesheet.ron",
        "actor": out_dir / f"{target}_actor.ron",
        "preview": out_dir / f"{target}_preview_labeled.png",
    }


# Optional semantic frame-publication hook. Capture tooling assigns a
# callable(target, anim, frame_idx, frame_image) here for the duration of a
# capture run; production rendering leaves it None (zero overhead).
FRAME_CAPTURE_HOOK = None

SCALE = 4
BASE_FRAME = (128, 128)
LABEL_WIDTH = 100

ANIMATIONS = [
    ("idle", 6, 120),
    ("walk", 8, 90),
    ("slash", 6, 85),
    ("taunt", 6, 100),
    ("hurt", 4, 90),
    ("death", 8, 110),
]

# Mirror of the Rust `CharacterAnim::from_name` alias table at
# `crates/ambition_sprite_sheet/src/character/anim.rs`.
# Two sets so `is_character_sheet` can detect *any* CharacterAnim row
# while `IDLE_ALIASES` flags the missing-Idle case specifically.
IDLE_ALIASES = frozenset(("idle", "opening", "rest", "front_idle", "side_idle"))
CHARACTER_ANIM_NAMES = frozenset(
    (
        *IDLE_ALIASES,
        "walk",
        "stable",
        "spin",
        "side_walk",
        "run",
        "closing",
        "jump",
        "fall",
        "slash",
        "hit",
        "hurt",
        "death",
        "blink_out",
        "blink_in",
        "dash",
        "fly",
        "hover",
        "taunt",
        "ledge_grab",
        "ledge_climb",
        "ledge_getup",
        "wall_grab",
        "float_glide",
        "land_hard",
        "land_recovery",
        "dash_startup",
        "attack_side",
        "attack_up",
        "attack_down",
        "air_neutral",
        "air_forward",
        "air_back",
        "air_down",
        "air_up",
        "ledge_roll",
        "ledge_getup_attack",
    )
)


def diagnose_idle_coverage(target: str, anim_names: List[str]) -> Optional[str]:
    """Return a publish-time warning string when the sheet's row names
    look like a character sheet (≥1 row maps to `CharacterAnim`) but
    none of them is an Idle alias. Returns `None` if the sheet is
    either non-character (props/gates: zero CharacterAnim hits) or
    already has an Idle row.

    Mirroring the runtime's `try_load_spec_for_character_id` filter:
    a character sheet without an Idle row renders as a placeholder
    in-game. Surfacing this at publish time turns the silent failure
    into a visible warning for the renderer author.
    """
    has_character_row = any(n in CHARACTER_ANIM_NAMES for n in anim_names)
    has_idle = any(n in IDLE_ALIASES for n in anim_names)
    if has_character_row and not has_idle:
        return (
            f"[sheet_build] WARN: {target!r} sheet has character-anim rows "
            f"{[n for n in anim_names if n in CHARACTER_ANIM_NAMES]!r} but no Idle alias "
            f"(any of {sorted(IDLE_ALIASES)}). The runtime will render this character "
            f"as a colored-rectangle placeholder. Add or rename one row to an Idle alias."
        )
    return None


@lru_cache(maxsize=None)
def font(size: int = 14):
    """Return a cached label font.

    Sheet generation draws the same two label sizes for every animation row.
    Loading the TrueType file for each draw dominated labeled-grid layout in
    profiles, so keep one immutable Pillow font object per size.
    """

    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except Exception:
        return ImageFont.load_default()


def ease_in_out(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def oscillate(frame_idx: int, nframes: int, phase: float = 0.0) -> float:
    return math.sin((frame_idx / max(1, nframes)) * math.tau + phase)


def transform(pt, origin, deg=0.0, scale=1.0):
    x, y = pt
    x *= scale
    y *= scale
    x, y = rotate_point((x, y), deg)
    return (origin[0] + x, origin[1] + y)


def poly(draw: ImageDraw.ImageDraw, points, fill, outline=None, width=1):
    draw.polygon(points, fill=fill)
    if outline is not None:
        draw.line(points + [points[0]], fill=outline, width=width, joint="curve")


def rotated_rect_points(center, w, h, deg):
    hw, hh = w / 2.0, h / 2.0
    pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return [transform(p, center, deg=deg) for p in pts]


def rotated_rect(draw, center, w, h, deg, fill, outline=None, width=1):
    pts = rotated_rect_points(center, w, h, deg)
    poly(draw, pts, fill, outline, width)
    return pts


def circle(draw, center, r, fill, outline=None, width=1):
    x, y = center
    draw.ellipse((x - r, y - r, x + r, y + r), fill=fill, outline=outline, width=width)


def ellipse(draw, bbox, fill, outline=None, width=1):
    draw.ellipse(bbox, fill=fill, outline=outline, width=width)


def line(draw, points, fill, width=1):
    draw.line(points, fill=fill, width=width, joint="curve")


def downsample(img: Image.Image, final_size=BASE_FRAME, fit_out: Optional[dict] = None):
    """Fit the drawn extent of ``img`` into a ``final_size`` frame.

    Each frame is cropped to its own alpha box and scaled to fit, so the scale
    and the offset change from frame to frame. ``fit_out``, when given, is
    filled with that map: a point ``p`` of ``img`` lands at
    ``((p.x - x0) * sx + ox, (p.y - y0) * sy + oy)`` in the returned frame.
    The box ``(x0, y0, x1, y1)`` is resized to ``(nw, nh)`` and pasted at
    ``(ox, oy)``, so a layer of ``img`` can be fitted exactly as the frame was.
    """
    # Through rigdoc's seams, so a part flipbook records the frame: each
    # shape cut, resized by the frame's own scale and placed with it.
    from . import rigdoc

    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    if bbox is None:
        if fit_out is not None:
            fit_out.update(
                {"x0": 0, "y0": 0, "x1": img.width, "y1": img.height,
                 "sx": final_size[0] / img.width, "sy": final_size[1] / img.height,
                 "nw": final_size[0], "nh": final_size[1], "ox": 0, "oy": 0}
            )
        return rigdoc.downsampled_canvas(img, final_size, Image.Resampling.LANCZOS)
    x1, y1, x2, y2 = bbox
    crop = Image.new("RGBA", (x2 - x1, y2 - y1), (0, 0, 0, 0))
    rigdoc.composite_canvas(crop, img, (-x1, -y1))
    fw, fh = final_size
    target_w = fw * 0.78
    target_h = fh * 0.88
    scale = min(target_w / max(1, crop.width), target_h / max(1, crop.height))
    new_size = (max(1, int(crop.width * scale)), max(1, int(crop.height * scale)))
    crop = rigdoc.downsampled_canvas(crop, new_size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", final_size, (0, 0, 0, 0))
    ox = int((fw - new_size[0]) / 2)
    oy = int(fh - new_size[1] - fh * 0.12)
    rigdoc.composite_canvas(canvas, crop, (ox, oy))
    if fit_out is not None:
        fit_out.update(
            {"x0": x1, "y0": y1, "x1": x2, "y1": y2,
             "sx": new_size[0] / (x2 - x1), "sy": new_size[1] / (y2 - y1),
             "nw": new_size[0], "nh": new_size[1], "ox": ox, "oy": oy}
        )
    return canvas


def alpha_bbox_metrics(frame: Image.Image):
    # Canonical "measure by default" (core.measure): inclusive last-opaque-row
    # feet + all-channel bbox, shared with the adapter spine. Preserve this
    # path's output shape — rounded values, no frame_width/height, and a
    # degenerate fallback for a fully transparent frame.
    metrics = measure_body_metrics(frame)
    if metrics is None:
        return {
            "body_pixel_bbox": {"x": 0, "y": 0, "w": 0, "h": 0},
            "feet_pixel": {"x": frame.width / 2.0, "y": frame.height},
            "feet_anchor_norm": {"x": 0.0, "y": -0.5},
        }
    feet, anchor = metrics["feet_pixel"], metrics["feet_anchor_norm"]
    return {
        "body_pixel_bbox": metrics["body_pixel_bbox"],
        "feet_pixel": {"x": round(feet["x"], 3), "y": round(feet["y"], 3)},
        "feet_anchor_norm": {
            "x": round(anchor["x"], 6),
            "y": round(anchor["y"], 6),
        },
    }


@profile
def _fit_text(draw, text, font, max_px):
    """`text` shortened until it MEASURES no wider than `max_px`.

    A label column is a fixed pixel width and these fonts are proportional, so
    "how many characters fit" has no answer — only "how wide is this string"
    does. Returns the longest prefix plus an ellipsis that still fits.
    """
    if max_px <= 0:
        # No column was declared, so there is nothing to clip TO. Returning the
        # text unchanged preserves the existing behaviour exactly; returning ""
        # would erase a label instead of fitting it.
        return text
    if draw.textlength(text, font=font) <= max_px:
        return text
    ellipsis = "…"
    if draw.textlength(ellipsis, font=font) > max_px:
        return ""
    for cut in range(len(text) - 1, 0, -1):
        if draw.textlength(text[:cut] + ellipsis, font=font) <= max_px:
            return text[:cut] + ellipsis
    return ellipsis


def _grid_sheet_rows(target, rendered_rows, fw, fh, label_width, max_dim):
    """Legacy layout: one animation per labeled row, stacked vertically and
    split into page images only when the column would exceed ``max_dim``.
    Byte-identical to the pre-packer output. Returns
    ``(page_sheets, rows_meta, num_pages)``."""
    max_frames = max(n for _, n, _, _ in rendered_rows)
    page_w = label_width + fw * max_frames
    if page_w > max_dim:
        raise ValueError(
            f"spritesheet for {target!r} has a {page_w}px-wide frame row, exceeding the "
            f"{max_dim}px texture limit; reduce the frame size or frame count"
        )
    rows_per_page = max(1, max_dim // fh)
    num_pages = max(1, (len(rendered_rows) + rows_per_page - 1) // rows_per_page)
    from ..core.memory_budget import reserve_images

    sizes = [(page_w, fh * min(rows_per_page, len(rendered_rows) - p * rows_per_page)) for p in range(num_pages)]
    with reserve_images(sizes, f"sheet pages of {target!r}"):
        page_sheets = [Image.new("RGBA", size, (0, 0, 0, 0)) for size in sizes]
    page_draws = [blending_draw(img) for img in page_sheets]
    rows_meta = []
    title_font = font(14)
    detail_font = font(11)
    for row_idx, (anim, nframes, duration_ms, frames_data) in enumerate(rendered_rows):
        page = row_idx // rows_per_page
        y = (row_idx % rows_per_page) * fh
        draw_sheet, sheet = page_draws[page], page_sheets[page]
        draw_sheet.rectangle(
            (0, y, label_width - 1, y + fh - 1), fill=(18, 22, 30, 235)
        )
        # Clip labels to their declared column so text cannot show through
        # transparent frame art. A zero-width column means no clipping because
        # those sheets intentionally draw labels over frame 0.
        draw_sheet.text(
            (8, y + 10),
            _fit_text(draw_sheet, anim, title_font, label_width - 16),
            fill=(236, 240, 244, 255),
            font=title_font,
        )
        draw_sheet.text(
            (8, y + 30),
            _fit_text(
                draw_sheet,
                f"{nframes}f @ {duration_ms}ms",
                detail_font,
                label_width - 16,
            ),
            fill=(160, 170, 184, 255),
            font=detail_font,
        )
        rects = []
        for frame_idx, (frame, meta) in enumerate(frames_data):
            x = label_width + frame_idx * fw
            sheet.alpha_composite(frame, (x, y))
            rect = {"x": x, "y": y, "w": fw, "h": fh, "page": page}
            if meta:
                rect.update(meta)
            rects.append(rect)
        rows_meta.append(
            {
                "animation": anim,
                "row_index": row_idx,
                "frame_count": nframes,
                "duration_ms": duration_ms,
                "duration_secs": round(duration_ms / 1000.0, 6),
                "page": page,
                "rects": rects,
            }
        )
    return page_sheets, rows_meta, num_pages


@profile
def _packed_sheet_rows(target, rendered_rows, fw, fh, max_dim, page_size=4096):
    """Professional layout: alpha-trim every frame + shelf-pack ALL frames
    freely onto tight square pages (best fill). Frames of one animation may
    span pages, so each frame carries its own `page` (and `off` trim offset);
    the runtime addresses frames per-page. Returns ``(page_sheets, rows_meta,
    num_pages)``."""
    from .packer import FrameInput, pack_frames

    frames = [
        FrameInput(key=(row_idx, fi), image=img, logical_size=(fw, fh))
        for row_idx, (_anim, _n, _d, frames_data) in enumerate(rendered_rows)
        for fi, (img, _meta) in enumerate(frames_data)
    ]
    result = pack_frames(frames, max_dim=max_dim, page_size=page_size, padding=1, trim=True)
    rows_meta = []
    for row_idx, (anim, nframes, duration_ms, frames_data) in enumerate(rendered_rows):
        rects = []
        for frame_idx, (_img, meta) in enumerate(frames_data):
            pl = result.placements[(row_idx, frame_idx)]
            # Per-frame page (frames of a row may differ) + trim offset.
            rect = {"x": pl.x, "y": pl.y, "w": pl.w, "h": pl.h, "fpage": pl.page}
            if pl.off_x or pl.off_y:
                rect["off"] = (pl.off_x, pl.off_y)
            if meta:
                rect.update(meta)
            rects.append(rect)
        # SheetRow.page stays the page of frame 0 (a sensible default); the
        # runtime uses the per-frame `fpage` for trimmed sheets.
        row_page = result.placements[(row_idx, 0)].page if nframes else 0
        rows_meta.append(
            {
                "animation": anim,
                "row_index": row_idx,
                "frame_count": nframes,
                "duration_ms": duration_ms,
                "duration_secs": round(duration_ms / 1000.0, 6),
                "page": row_page,
                "rects": rects,
            }
        )
    return result.pages, rows_meta, len(result.pages)


@profile


@profile
def _trimmed_labeled_preview(rendered_rows, fw: int, fh: int, label_width: int) -> Image.Image:
    """Build the human-only labeled preview without full-canvas blend scratches.

    The preview background is opaque. Preblend the one translucent label-strip
    color once, then use ordinary Pillow drawing so each label touches only its
    own pixels. This matters for full fighter sheets whose preview can be
    hundreds of megapixels.
    """
    max_frames = max(nframes for _anim, nframes, _duration_ms, _frames_data in rendered_rows)
    preview_w = label_width + fw * max_frames
    preview = Image.new("RGBA", (preview_w, fh * len(rendered_rows)), (43, 33, 40, 255))
    draw_prev = ImageDraw.Draw(preview)  # raw-draw-ok: Paint the final review image.
    # (18, 22, 30, 235) composited over (43, 33, 40, 255).
    label_fill = (20, 23, 31, 255)
    title_font = font(14)
    detail_font = font(11)
    for row_idx, (anim, nframes, duration_ms, frames_data) in enumerate(rendered_rows):
        y_prev = row_idx * fh
        draw_prev.rectangle(
            (0, y_prev, label_width - 1, y_prev + fh - 1),
            fill=label_fill,
        )
        draw_prev.text(
            (8, y_prev + 10),
            anim,
            fill=(236, 240, 244, 255),
            font=title_font,
        )
        draw_prev.text(
            (8, y_prev + 30),
            f"{nframes}f @ {duration_ms}ms",
            fill=(160, 170, 184, 255),
            font=detail_font,
        )
        for frame_idx, (frame, _meta) in enumerate(frames_data):
            preview.alpha_composite(
                frame,
                (label_width + frame_idx * fw, y_prev),
            )
    return preview


def layout_sheet_rows(
    target,
    rendered_rows,
    fw,
    fh,
    *,
    label_width,
    trim,
    max_dim=16384,
    page_size=4096,
):
    """The ONE sheet-layout seam: turn rendered rows into GPU page images +
    normalized ``rows_meta`` (explicit rects, per-frame ``fpage``/``off``).

    ``rendered_rows`` is ``[(anim, nframes, duration_ms, [(frame_img, meta), …]), …]``.
    ``trim=True`` alpha-trims + shelf-packs onto tight pages; ``trim=False``
    keeps the legacy one-animation-per-labeled-row grid. Returns
    ``(page_sheets, rows_meta, num_pages)``. Shared by [`build_sheet`] and the
    bespoke boss generators so there is exactly one packer + grid code path."""
    if trim:
        return _packed_sheet_rows(target, rendered_rows, fw, fh, max_dim, page_size)
    return _grid_sheet_rows(target, rendered_rows, fw, fh, label_width, max_dim)


@profile
def build_sheet(
    target: str,
    rows: List[Tuple[str, int, int]],
    render_fn,
    out_dir: Path,
    frame_size=BASE_FRAME,
    label_width=LABEL_WIDTH,
    frame_meta_fn=None,
    auto_crop: bool = True,
    crop_margin: int = 2,
    frame_padding=None,
    actor_metadata=None,
    body_metrics_fn=None,
    sheet_tuning=None,
    animation_key_map=None,
    attack_hitboxes=None,
    hurtbox_parts=None,
    body_points=None,
    max_sheet_dimension: int = 16384,
    trim: Optional[bool] = None,
    body_inset=None,
    pose_bodies: str = "art",
    authored_faces_left: bool = False,
    mirror_of=None,
    frame_transform_out: Optional[dict] = None,
    column_tile: Optional[Tuple[float, float]] = None,
    fx: Optional[Dict[str, str]] = None,
    parts: bool = False,
    part_texel_scale: int = 1,
    render_clip: Optional[Callable[[str, int], Sequence[Image.Image]]] = None,
    sits_on_ground: bool = False,
    track_parents: Optional[Dict[str, str]] = None,
    tween_rows: TweenRows | None = None,
    geometry_tracks: Sequence[str] = (),
    silhouette: Optional["Silhouette"] = None,
    pose_tracks: Sequence[str] = (),
    frame_crop: Optional[Tuple[int, int, int, int]] = None,
    row_looping: Optional[Dict[str, bool]] = None,
):
    """Build one module target's sheet from a frame callable + rows.

    ``parts`` publishes the sheet part-first (``part_flipbook``,
    `docs/tools/sprite-publication.md`): its frames are recorded,
    not painted, the record states ``drawn_from_parts`` and no page is
    written. The returned ``flipbook`` holds the recording for
    ``publish_rig_flipbook``. If the cost check selects a baked sheet,
    the target paints the sheet and keeps the same part recording.
    ``part_texel_scale`` sets the raster density of the parts. The frame
    renderer accepts ``scale`` when this value is greater than one. Sheet
    metadata still uses the logical frame.
    The recorder uses the catalog height and the sheet body box to
    retain source samples. Include larger encounters in the library.
    ``render_clip`` is ``publish_rig_flipbook``'s, for a target that renders
    a clip at once; only a part-first sheet records through it.
    ``tween_rows`` are the clips a part-first flipbook tweens
    (``part_flipbook.resolve_tween_rows``: the publication policy's, else
    the locomotion loops). The recording optimizes its parts for them.
    ``silhouette`` puts a dark line round the figure of a part-first sheet
    (``authoring/silhouette.py``).
    ``geometry_tracks`` keeps the points and bounds of named parts when
    recording joins their artwork to meet the draw budget.
    ``pose_tracks`` lets a named track tween when its raster changes.
    ``frame_crop`` sets the publication rectangle in padded frame pixels.
    It takes precedence over auto-crop and must contain all painted pixels.
    ``sits_on_ground``: the sheet's sit rows rest the body on the ground (a dog
    on its haunches), so the game lets it sit wherever it stands; a sheet that
    does not say so has a seated pose, which the game does not take on a bare
    floor (`SheetRecord::sits_on_ground`).

    ``frame_transform_out``, when given, is filled with ``{"dx": .., "dy": ..}``:
    the translation from a frame as ``render_fn`` drew it to the frame as the
    sheet publishes it (padding added, auto-crop removed). A product placed in
    published frame pixels (a body rig, a part atlas) adds it to a point it
    measured in the drawn frame.

    ``mirror_of`` (``{row: source_row}``) declares rows drawn as the MIRROR
    IMAGE of another — the character seen from its other side, for a character
    whose two sides differ. Each is emitted with ``mirror_of`` so the runtime
    draws it instead of flipping ``source_row``. Both rows must have the same
    frame count; the rows themselves are ordinary entries of ``rows``.

    ``row_looping`` gives the sheet-clock rule for each named row. A mirror
    takes the rule of its source row.

    ``column_tile`` (``(first row, row after the last)``, in the rows
    ``render_fn`` draws) declares a column that tiles: the rows before the
    first are its cap, the rows from the last are its end, and the rows
    between are one tile that the game repeats to fill a box of any height.
    The art must join itself there: the row after the tile is the same as its
    first row. It is published as fractions of the frame height
    (``SheetRecord::column_tile``), so a reduced copy of the sheet needs no
    change.

    ``fx`` (``{"cue_family": .., "residency": "Core" | "OwnedByCharacter",
    "fade": "OverItsLife" | "InItsFrames"}``, and for an owned sheet
    optionally ``"owners"``: the characters it is decoded with) declares an
    effect sheet: each
    row is an effect, named by the row (``SheetRecord::fx``). The game finds
    its effect sheets by this, so a new one needs no Rust edit.

    Thin constructor: wraps the recipe in a :class:`CallableFrameSource` and
    hands it to the one :func:`render_sheet` core. Kept as the module-target
    entry point so the ~50 target modules that call it need no change.
    """
    source = CallableFrameSource(
        target=target,
        rows=rows,
        render_fn=render_fn,
        frame_size=frame_size,
        label_width=label_width,
        frame_meta_fn=frame_meta_fn,
        auto_crop=auto_crop,
        crop_margin=crop_margin,
        frame_padding=frame_padding,
        actor_metadata=actor_metadata,
        body_inset=body_inset,
        body_metrics_fn=body_metrics_fn,
        sheet_tuning=sheet_tuning,
        authored_faces_left=authored_faces_left,
        animation_key_map=animation_key_map,
        attack_hitboxes=attack_hitboxes,
        hurtbox_parts=hurtbox_parts,
        body_points=body_points,
        max_sheet_dimension=max_sheet_dimension,
        trim=trim,
        pose_bodies=pose_bodies,
        mirror_of=mirror_of,
        column_tile=column_tile,
        fx=fx,
    )
    source.parts = bool(parts)
    source.part_texel_scale = part_texel_scale
    source.track_parents = dict(track_parents or {})
    source.geometry_tracks = tuple(geometry_tracks)
    source.silhouette = silhouette
    source.pose_tracks = tuple(pose_tracks)
    source.render_clip = render_clip
    source.tween_rows = tween_rows
    source.sits_on_ground = bool(sits_on_ground)
    source.frame_crop = frame_crop
    source.row_looping = dict(row_looping or {})
    return render_sheet(source, out_dir, frame_transform_out=frame_transform_out)


FX_RESIDENCIES = ("Core", "OwnedByCharacter")
FX_FADES = ("OverItsLife", "InItsFrames")


def _checked_fx(fx, target: str) -> dict:
    """``fx`` as the record states it, or a ValueError that names the field."""
    fields = {"cue_family", "residency", "fade"}
    if not fields <= set(fx) <= fields | {"owners"}:
        raise ValueError(f"{target}: fx has {sorted(fx)}; it has {sorted(fields)} and may have `owners`")
    if not str(fx["cue_family"]).strip():
        raise ValueError(f"{target}: fx.cue_family is empty")
    if fx["residency"] not in FX_RESIDENCIES:
        raise ValueError(f"{target}: fx.residency is {fx['residency']!r}; it is one of {FX_RESIDENCIES}")
    if fx["fade"] not in FX_FADES:
        raise ValueError(f"{target}: fx.fade is {fx['fade']!r}; it is one of {FX_FADES}")
    owners = [str(owner) for owner in fx.get("owners", ())]
    if owners and fx["residency"] != "OwnedByCharacter":
        raise ValueError(f"{target}: fx.owners names characters, but a {fx['residency']} sheet is owned by none")
    checked = {"cue_family": str(fx["cue_family"]), "residency": fx["residency"], "fade": fx["fade"]}
    if owners:
        checked["owners"] = owners
    return checked


def _published_column_tile(declared, dy: float, frame_height: int, target: str):
    """``column_tile`` as the sheet publishes it: fractions of the frame height.

    ``declared`` is ``(first row, row after the last)`` in the rows the target
    drew, and ``dy`` moves a drawn row to its published row (padding added,
    auto-crop removed). ``None`` when the target declares no tile.
    """
    if declared is None:
        return None
    start, end = (float(declared[0]) + dy, float(declared[1]) + dy)
    if not 0.0 <= start < end <= float(frame_height):
        raise ValueError(
            f"{target}: column_tile rows {declared} are published as {start}..{end}, "
            f"which is not inside the frame height {frame_height}"
        )
    return {
        "start": round(start / frame_height, 6),
        "end": round(end / frame_height, 6),
    }


@profile
def render_sheet(
    source: FrameSource,
    out_dir: Path,
    frame_transform_out: Optional[dict] = None,
    *,
    _baked_flipbook: PartFlipbook | None = None,
):
    """Build a sheet from any frame source with a callable-style recipe.

    The one sheet-assembly core for module-authored targets: render every frame,
    auto-crop, lay out via :func:`layout_sheet_rows`, measure body metrics +
    per-animation hurt/hit geometry, and emit the page PNG(s), YAML, RON, and
    actor sidecar.

    ``frame_meta_fn`` is an optional callable ``(animation, frame_idx,
    nframes) -> dict``. When provided, the returned dict is merged
    into each frame's per-rect metadata, so callers can attach
    anchors, weapon-specific rig data, etc.

    ``auto_crop`` (default ``True``) computes the union alpha bbox
    across EVERY rendered frame and crops every frame (plus the
    canonical) to that bbox + ``crop_margin``. The resulting frame
    size hugs the actual art instead of relying on the caller to
    guess a tight ``frame_size``. Any positional anchors that
    ``frame_meta_fn`` reported under a top-level ``"anchors"`` key
    are automatically translated by the crop offset so the
    coordinates stay correct in the cropped frame.

    ``animation_key_map`` (optional) opts a sheet into publishing
    AUTHORITATIVE per-animation hurtboxes. Bosses look these up by a
    GENERIC gameplay key (``rest`` / ``side_sweep`` / ``floor_slam`` /
    ``spike_halo`` / ``dash_echo`` / ``eye_beam`` / ``hit`` / ``death``),
    NOT the sheet's own row names — so pass ``{row_name: gameplay_key}``.
    Each mapped row emits ``body_metrics.animations[gameplay_key].hurtbox``
    = the row's union alpha bbox (cropped-frame coords), so the player's
    attacks register on the per-pose body instead of the coarse idle bbox.
    Rows with no mapping are skipped. ``attack_hitboxes`` (optional,
    keyed by the same gameplay keys) supplies authored attack-damage
    rects, merged in as ``animations[key].hitbox`` — for boss attacks
    whose damage geometry the sprite author wants to pin.

    ``pose_bodies`` says WHERE this character's per-pose gameplay body comes
    from, and it exists because the two answers were sharing one field:

    ``"art"`` (default)
        each mapped row publishes its union alpha bbox, so the body follows the
        drawing pose by pose. Right for a silhouette that changes SHAPE — the
        snake that withdraws into a cardboard box is a long low serpent in
        ``walk`` and a small cube in ``boxed_idle`` because its art is.
    ``"authored"``
        publish no per-animation hurtbox at all; the one authored
        ``body_pixel_bbox`` is the body in every pose. Right for a rigid
        character whose limbs move but whose BODY does not — which is most of
        them.

    ⛔ **why this is a declaration and not a default.** The runtime's
    ``BodyMetrics::pose_body_bbox`` prefers a per-animation hurtbox and falls
    back to the static box, and its docstring calls that fallback *"the whole
    answer for the common characters whose silhouette barely moves"*. But the
    per-animation boxes are MEASURED — alpha unions, motion smear included —
    while the static one may be AUTHORED, and emitting the measured one
    unconditionally meant the authored box could never win. Player robot v3
    authors a ``57x91`` body and their measured rows include a ``128``-wide
    ``block`` and a ``143``-wide ``dash``; a body driven by those inflates every
    time they flourish. The fallback was unreachable, not unused.
    """
    if _CANONICAL_ONLY.get():
        return _render_canonical_only(source, Path(out_dir))
    crop_x = crop_y = 0

    target = source.target
    rows = source.rows
    render_fn = source.render_fn
    frame_size = source.frame_size
    label_width = source.label_width
    frame_meta_fn = source.frame_meta_fn
    auto_crop = source.auto_crop
    crop_margin = source.crop_margin
    frame_crop = getattr(source, "frame_crop", None)
    actor_metadata = source.actor_metadata()
    body_metrics_fn = source.body_metrics_fn
    sheet_tuning = source.sheet_tuning
    # A source that predates this field simply means "drawn facing +x", which is
    # what the game already assumes — so getattr, not a required attribute.
    authored_faces_left = bool(getattr(source, "authored_faces_left", False))
    animation_key_map = source.animation_key_map
    attack_hitboxes = source.attack_hitboxes(source.frame_size)
    hurtbox_parts = source.hurtbox_parts(source.frame_size)
    body_points = source.body_points(source.frame_size)
    frame_padding = _normalize_frame_padding(getattr(source, "frame_padding", None))
    pad_left, pad_top, pad_right, pad_bottom = frame_padding
    max_sheet_dimension = source.max_sheet_dimension
    trim = source.trim
    # `getattr`, because the recipe fields are optional on the FrameSource
    # protocol and a source predating this one means the old behaviour.
    pose_bodies = getattr(source, "pose_bodies", "art")
    if pose_bodies not in ("art", "authored"):
        raise ValueError(
            f"{target}: pose_bodies must be 'art' or 'authored', got {pose_bodies!r}"
        )

    fw, fh = frame_size
    if frame_crop is not None:
        _check_frame_crop(target, frame_crop, (fw + pad_left + pad_right, fh + pad_top + pad_bottom))

    # Packing / trim policy is data-driven (registry/pack_groups.py), keyed by
    # the target. A caller may still force `trim` explicitly (e.g. a rigged doc
    # honouring a per-frame opt-out); `None`  take the target's policy.
    from ..registry.pack_groups import policy_for

    policy = policy_for(target)
    if trim is None:
        trim = policy.trim

    # ---- Pass 1: render every frame + metadata into memory. -------------
    # We need all frames in hand before we can compute the union alpha
    # bbox for auto-crop.
    rendered_rows: List[Tuple[str, int, int, List[Tuple[Image.Image, dict]]]] = []
    # (animation, frame index, edges) for every frame whose drawing ran off the
    # logical frame. Reported once at the end rather than per frame: a clipped
    # pose is usually clipped in most of its frames, and 40 identical lines is
    # how a real warning gets scrolled past.
    clipped_frames: List[Tuple[str, int, str]] = []
    progress_value = os.environ.get("AMBITION_SPRITE_PROGRESS", "0").strip().lower()
    progress_enabled = progress_value not in {"", "0", "false", "no", "off"}
    slow_frame_seconds = float(os.environ.get("AMBITION_SPRITE_SLOW_FRAME_SECONDS", "1.0"))
    total_frames = sum(nframes for _anim, nframes, _duration in rows)
    sheet_started = time.perf_counter()
    row_durations: List[float] = []
    render_seconds = 0.0
    metadata_seconds = 0.0
    frames_completed = 0

    def progress(message: str) -> None:
        if progress_enabled:
            print(f"[sheet:{target}] {message}", flush=True)

    progress(
        f"start | {len(rows)} animations | {total_frames} frames | "
        f"frame={fw}x{fh} | trim={trim}"
    )
    progress("phase render: begin")

    parts_mode = _baked_flipbook is None and bool(getattr(source, "parts", False))
    if parts_mode and baked_pages_reason(target):
        # The game still reads this sheet's pages (`sprites.yaml` `baked_pages`).
        print(f"[sheet:{target}] baked pages kept: {baked_pages_reason(target)}", flush=True)
        parts_mode = False
    if parts_mode and os.environ.get(PAINT_REFERENCE_ENV):
        # A reference sheet (`sprites.sh --reference`): every frame painted, never published.
        parts_mode = False
    flipbook = _baked_flipbook
    if parts_mode:
        finish_parts = _part_first_rows(source, rendered_rows, clipped_frames, frame_padding, frame_meta_fn)
    for row_idx, (anim, nframes, duration_ms) in enumerate(rows if not parts_mode else ()):
        row_started = time.perf_counter()
        row_render_seconds = 0.0
        row_metadata_seconds = 0.0
        progress(
            f"animation {row_idx + 1}/{len(rows)}: {anim} | "
            f"{nframes} frames @ {duration_ms}ms"
        )
        frames_data: List[Tuple[Image.Image, dict]] = []
        for frame_idx in range(nframes):
            frame_started = time.perf_counter()
            render_started = frame_started
            frame = render_fn(anim, frame_idx, nframes)
            render_elapsed = time.perf_counter() - render_started
            render_seconds += render_elapsed
            row_render_seconds += render_elapsed
            if frame.mode != "RGBA":
                frame = frame.convert("RGBA")
            # BEFORE padding: this is the drawing canvas, and the only place a
            # clipped edge is still visible. See `clipped_frame_edges`.
            clipped = clipped_frame_edges(frame)
            if clipped:
                clipped_frames.append((anim, frame_idx, ",".join(clipped)))
            frame = _pad_rgba_frame(frame, frame_padding)
            meta = {}
            if frame_meta_fn is not None:
                metadata_started = time.perf_counter()
                extra = frame_meta_fn(anim, frame_idx, nframes)
                metadata_elapsed = time.perf_counter() - metadata_started
                metadata_seconds += metadata_elapsed
                row_metadata_seconds += metadata_elapsed
                if extra:
                    meta = dict(extra)
                    if pad_left or pad_top:
                        meta = _shift_xy_payload(meta, pad_left, pad_top)
            frames_data.append((frame, meta))
            frames_completed += 1
            frame_elapsed = time.perf_counter() - frame_started
            if progress_enabled and frame_elapsed >= slow_frame_seconds:
                progress(
                    f"  slow frame {anim} {frame_idx + 1}/{nframes}: "
                    f"{frame_elapsed:.2f}s "
                    f"(render {render_elapsed:.2f}s, meta "
                    f"{(metadata_elapsed if frame_meta_fn is not None else 0.0):.2f}s)"
                )
        rendered_rows.append((anim, nframes, duration_ms, frames_data))
        row_duration = time.perf_counter() - row_started
        row_durations.append(row_duration)
        remaining = len(rows) - row_idx - 1
        rolling = sum(row_durations[-5:]) / len(row_durations[-5:])
        elapsed = time.perf_counter() - sheet_started
        progress(
            f"  done {anim} in {row_duration:.2f}s | "
            f"render={row_render_seconds:.2f}s meta={row_metadata_seconds:.2f}s | "
            f"frames {frames_completed}/{total_frames} | elapsed {elapsed:.1f}s | "
            f"row-eta {rolling * remaining:.1f}s"
        )
        profile_checkpoint(f"{target}:{anim}")

    progress(
        f"phase render: done in {time.perf_counter() - sheet_started:.2f}s | "
        f"render calls={render_seconds:.2f}s | metadata calls={metadata_seconds:.2f}s"
    )
    if clipped_frames:
        # Always print clipping defects, even in quiet regeneration. Keep them as
        # warnings until the shipped roster is clean enough to make clipping fatal.
        by_edge: Dict[str, List[str]] = {}
        for anim, frame_idx, edges in clipped_frames:
            by_edge.setdefault(edges, []).append(f"{anim}#{frame_idx}")
        print(
            f"⚠ [sheet:{target}] DRAWING RUNS OFF THE LOGICAL FRAME "
            f"({fw}x{fh}) in {len(clipped_frames)} frame(s) — the art outside it "
            f"is gone, and nothing downstream can recover it:",
            flush=True,
        )
        for edges, where in sorted(by_edge.items()):
            shown = ", ".join(where[:6])
            more = f" (+{len(where) - 6} more)" if len(where) > 6 else ""
            print(f"    {edges:22s} {shown}{more}", flush=True)
        print(
            "    ⇒ either draw smaller or give the target a bigger frame_size; "
            "a flat run of opaque pixels along an edge is a cut, not a tip.",
            flush=True,
        )
    profile_checkpoint(f"{target}:render-pass", force=True)
    # Canonical pose: reuse the already-rendered first-row frame instead of
    # invoking the target renderer a second time. Most idle cycles start at a
    # neutral pose, so frame 1 has a touch more character; single-frame rows
    # fall back to frame 0. The copy keeps subsequent cropping independent.
    canon_index = min(1, rows[0][1] - 1)
    canonical_raw = rendered_rows[0][3][canon_index][0].copy()
    actor_metadata = _translate_actor_metadata(actor_metadata, pad_left, pad_top)
    attack_hitboxes = _translate_attack_hitboxes(attack_hitboxes, pad_left, pad_top)
    body_points = _translate_attack_hitboxes(body_points, pad_left, pad_top)
    fw += pad_left + pad_right
    fh += pad_top + pad_bottom

    # ---- Auto-crop pass (optional) --------------------------------------
    # Union alpha bbox across every frame in the sheet AND the canonical.
    # Cropping uniformly means each frame retains identical dimensions —
    # required for the spritesheet grid to tile correctly — and the
    # canonical also gets the same crop so still poses and animated
    # frames are visually consistent.
    crop_started = time.perf_counter()
    progress(f"phase crop: begin | enabled={auto_crop or frame_crop is not None}")
    crop = frame_crop
    if crop is None and auto_crop:
        union_bbox: Optional[List[int]] = None
        from itertools import chain
        for frame in chain((f for _, _, _, data in rendered_rows for f, _ in data), (canonical_raw,)):
            bbox = frame.alpha if isinstance(frame, _FrameBounds) else frame.getchannel("A").getbbox()
            if bbox is None:
                continue
            if union_bbox is None:
                union_bbox = list(bbox)
            else:
                union_bbox[0] = min(union_bbox[0], bbox[0])
                union_bbox[1] = min(union_bbox[1], bbox[1])
                union_bbox[2] = max(union_bbox[2], bbox[2])
                union_bbox[3] = max(union_bbox[3], bbox[3])

        if union_bbox is not None:
            crop = (
                max(0, union_bbox[0] - crop_margin), max(0, union_bbox[1] - crop_margin),
                min(fw, union_bbox[2] + crop_margin), min(fh, union_bbox[3] + crop_margin),
            )

    # A cut at the right or bottom changes the normalized anchor even
    # when the top left corner stays at the origin.
    resized = crop is not None and crop != (0, 0, fw, fh)
    if crop is not None:
        crop_x, crop_y, crop_x1, crop_y1 = crop
        cropped_rows: List[
            Tuple[str, int, int, List[Tuple[Image.Image, dict]]]
        ] = []
        for anim, nframes, duration_ms, frames_data in rendered_rows:
            new_data: List[Tuple[Image.Image, dict]] = []
            for index, (frame, meta) in enumerate(frames_data):
                measured = isinstance(frame, _FrameBounds)
                if frame_crop is not None:
                    box = frame.alpha if measured else frame.getchannel("A").getbbox()
                    if box and (box[0] < crop_x or box[1] < crop_y or box[2] > crop_x1 or box[3] > crop_y1):
                        raise ValueError(f"{target}: crop {crop} cuts paint in {anim}[{index}] at {box}")
                cropped = frame.translated(-crop_x, -crop_y) if measured else frame.crop(crop)
                # Translate any positional anchors in `meta.anchors`
                # by the crop offset so the metadata coordinates
                # match the cropped frame. Non-anchor fields
                # (`forward` unit vector, `blade_angle_deg`, …)
                # pass through unchanged.
                if meta and "anchors" in meta and isinstance(meta["anchors"], dict):
                    new_anchors = {}
                    for name, pos in meta["anchors"].items():
                        if isinstance(pos, dict) and "x" in pos and "y" in pos:
                            new_anchors[name] = {
                                "x": round(pos["x"] - crop_x, 2),
                                "y": round(pos["y"] - crop_y, 2),
                            }
                        else:
                            new_anchors[name] = pos
                    meta = {**meta, "anchors": new_anchors}
                new_data.append((cropped, meta))
            cropped_rows.append((anim, nframes, duration_ms, new_data))
        rendered_rows = cropped_rows
        canonical_raw = canonical_raw.crop(crop)
        # ⛔ the authored attack volumes move with the crop, exactly as the
        # anchors just did. They are translated for the frame PADDING above
        # and were never translated for this — which is only invisible while
        # a sheet's art happens to fill its frame and the crop takes nothing.
        attack_hitboxes = _translate_attack_hitboxes(
            attack_hitboxes, -crop_x, -crop_y
        )
        # So do the body's named points: they are where the art is.
        body_points = _translate_attack_hitboxes(body_points, -crop_x, -crop_y)
        # The authored bodies move with it too (`_cropped_body_metrics`).
        hurtbox_parts = _crop_rects(hurtbox_parts, crop_x, crop_y)
        fw, fh = crop_x1 - crop_x, crop_y1 - crop_y
    progress(f"phase crop: done in {time.perf_counter() - crop_started:.2f}s | frame={fw}x{fh}")
    if frame_transform_out is not None:
        frame_transform_out.update({"dx": pad_left - crop_x, "dy": pad_top - crop_y})
    column_tile = _published_column_tile(
        getattr(source, "column_tile", None), pad_top - crop_y, fh, target
    )

    # Semantic frame-publication seam: capture tooling (see
    # authoring/auto_capture.py) registers a hook here, AFTER the uniform
    # auto-crop, so a vector recording is associated with the EXACT frame
    # image being published — same coordinate system as the manifest, never
    # inferred from image creation order.
    capture_started = time.perf_counter()
    if FRAME_CAPTURE_HOOK is not None:
        progress("phase capture-hook: begin")
        for anim, nframes, _duration_ms, frames_data in rendered_rows:
            for frame_idx, (frame, _meta) in enumerate(frames_data):
                FRAME_CAPTURE_HOOK(target, anim, frame_idx, frame)
        progress(f"phase capture-hook: done in {time.perf_counter() - capture_started:.2f}s")

    # ---- Pass 2: assemble the spritesheet from the (cropped) frames. ----
    #
    # A combined LABELED PREVIEW (one tall grid image, human-only — never a GPU
    # texture, never installed) is always built so reviewers can see every row.
    # The actual GPU page images come from one of two layouts:
    #   - trim=True : alpha-trim every frame + shelf-pack the animations onto
    #     tight pages (the professional packer; reclaims the 84-97% transparent
    #     margins). Each animation stays on one page so the per-row page model
    #     holds; frames carry a trim `off` so the runtime repositions them.
    #   - trim=False: the legacy one-animation-per-row grid, split into page
    #     images only when it would exceed the GPU texture limit. Byte-identical
    #     to the pre-packer output for every existing (non-trimmed) target.
    first = rendered_rows[0][3][0][0].copy()

    metrics_started = time.perf_counter()
    progress("phase metadata: begin")
    body_metrics = alpha_bbox_metrics(first)
    if body_metrics_fn is not None:
        # Optional target-authored override for sheets whose visible alpha bbox
        # deliberately includes non-body adornments (for example a hat, halo, or
        # carried prop). The default remains alpha-bbox driven so existing
        # generators keep their current conventions; targets that pass this hook
        # can keep gameplay hurtboxes tight to the true character body while the
        # rendered frame still includes decorations.
        body_metrics = body_metrics_fn(fw, fh)
        if resized:
            body_metrics = _cropped_body_metrics(body_metrics, crop_x, crop_y, fw, fh)
        # Say which of the two rectangles this is. `body_pixel_bbox` means
        # "the alpha extent of the drawn art" by default and "the gameplay body"
        # when a target authors one, and a consumer could not tell them apart —
        # so a runtime that wanted the body had no way to ask for it, and one
        # that scaled by the art got a hat and a pair of outstretched arms. The
        # flag is only ever emitted TRUE; its absence is the measured default.
        body_metrics = {**body_metrics, "authored_body": True}

    # Authoritative per-animation hurtboxes (+ optional authored hitboxes), so a
    # boss can register hits on the per-pose body instead of the coarse idle
    # bbox. Keyed by GENERIC gameplay keys (see `animation_key_map` in the
    # docstring) because the boss combat looks animations up that way, not by the
    # sheet's row names. A row's hurtbox is the union of the VISIBLE boxes of
    # its frames (`visible_bbox`), in cropped-frame coords (same space as
    # `body_pixel_bbox`).
    if animation_key_map:
        anim_metrics = {}
        for anim, _nframes, _duration_ms, frames_data in rendered_rows:
            key = animation_key_map.get(anim)
            if key is None:
                continue
            union = None
            for frame, _meta in frames_data:
                bbox = frame.visible if isinstance(frame, _FrameBounds) else visible_bbox(frame)
                if bbox is None:
                    continue
                union = (
                    list(bbox)
                    if union is None
                    else [
                        min(union[0], bbox[0]),
                        min(union[1], bbox[1]),
                        max(union[2], bbox[2]),
                        max(union[3], bbox[3]),
                    ]
                )
            entry = anim_metrics.setdefault(key, {})
            # An `authored` body still wants its per-animation HITBOXES — those
            # are declared, not measured, and they are the reason a rigid
            # character maps its rows at all. It is only the measured hurtbox
            # that would outrank the authored body.
            if hurtbox_parts and key in hurtbox_parts:
                entry["hurtbox"] = hurtbox_with_union(hurtbox_parts[key])
            elif union is not None and pose_bodies == "art":
                entry["hurtbox"] = {
                    "bbox": {
                        "x": int(union[0]),
                        "y": int(union[1]),
                        "w": int(union[2] - union[0]),
                        "h": int(union[3] - union[1]),
                    }
                }
            if attack_hitboxes and key in attack_hitboxes:
                entry["hitbox"] = attack_hitboxes[key]
                if entry["hitbox"].get("frames"):
                    entry["frame_duration_secs"] = float(_duration_ms) / 1000.0
            # The body's named points, one per frame, sampled like the frames
            # of a hitbox.
            if body_points and key in body_points:
                entry["points"] = {
                    name: {"frames": [[float(x), float(y)] for x, y in frames]}
                    for name, frames in sorted(body_points[key].items())
                }
                entry["frame_duration_secs"] = float(_duration_ms) / 1000.0
        # Drop rows that produced no boxes (fully transparent + no hitbox).
        anim_metrics = {k: v for k, v in anim_metrics.items() if v}
        if anim_metrics:
            body_metrics = {**body_metrics, "animations": anim_metrics}

    progress(f"phase metadata: geometry done in {time.perf_counter() - metrics_started:.2f}s")

    layout_started = time.perf_counter()
    progress("phase layout/pack: begin")
    if parts_mode:
        flipbook = finish_parts(body_metrics)
        del finish_parts
        if getattr(source, "silhouette", None) is not None:
            from . import silhouette
            from .texel_density import body_height, catalog_height

            height = catalog_height(target)
            if not height:
                raise ValueError(f"{target}: a silhouette needs the height of a character that draws this sheet")
            silhouette.add(flipbook, source.silhouette, body_height(body_metrics) * flipbook.texel_scale / height)
            pose = flipbook.recompose(rows[0][0], canon_index)
            if flipbook.texel_scale != 1:
                pose = pose.resize(tuple(round(side / flipbook.texel_scale) for side in pose.size), Image.Resampling.LANCZOS)
            canonical_raw = pose.crop((crop_x, crop_y, crop_x + fw, crop_y + fh))
        realize, reason = _part_realization(flipbook, rendered_rows, fw, fh)
        if realize != "parts":
            if getattr(source, "silhouette", None) is not None:
                raise ValueError(f"{target}: a silhouette needs a sheet drawn from parts, refused: {reason}")
            print(f"[sheet:{target}] parts-first refused ({reason}): painting the sheet", flush=True)
            flipbook.realize = realize
            rendered_rows.clear()
            del first, canonical_raw
            with flipbook.spill_packed_rasters():
                return render_sheet(source, out_dir, frame_transform_out, _baked_flipbook=flipbook)
        page_sheets, rows_meta, num_pages = [], _frame_grid_rows(rendered_rows, fw, fh, label_width), 1
    else:
        page_sheets, rows_meta, num_pages = layout_sheet_rows(
            target,
            rendered_rows,
            fw,
            fh,
            label_width=label_width,
            trim=trim,
            max_dim=max_sheet_dimension,
            page_size=policy.page_size,
        )
    mirror_of = dict(getattr(source, "mirror_of", None) or {})
    if mirror_of:
        from .facing_rows import annotate_mirror_rows

        annotate_mirror_rows(rows_meta, mirror_of, target)
    row_looping = getattr(source, "row_looping", {})
    for row in rows_meta:
        original = row.get("mirror_of", row["animation"])
        if original in row_looping:
            row["looping"] = row_looping[original]
    if flipbook is not None:
        flipbook.row_looping = {row["animation"]: row["looping"] for row in rows_meta
                                if "looping" in row and row["animation"] in flipbook.clips}
    progress(
        f"phase layout/pack: done in {time.perf_counter() - layout_started:.2f}s | "
        f"pages={num_pages}"
    )
    profile_checkpoint(f"{target}:layout", force=True)

    # The untrimmed runtime pages already contain the complete labeled grid.
    # Build the human preview by flattening and vertically stitching those
    # pages rather than drawing every label and compositing every frame twice.
    # Trimmed pages use packed frame geometry, so they still need the explicit
    # logical-row preview path.
    preview_started = time.perf_counter()
    progress("phase preview: begin")
    if not os.environ.get(PAINT_REFERENCE_ENV):
        # A review image, drawn on request (`--reference`), not by a publish.
        preview = None
        preview_w = preview_h = 0
    elif not trim:
        preview_w = max(page.width for page in page_sheets)
        preview_h = sum(page.height for page in page_sheets)
        preview = Image.new("RGBA", (preview_w, preview_h), (43, 33, 40, 255))
        preview_y = 0
        for page in page_sheets:
            preview.alpha_composite(page, (0, preview_y))
            preview_y += page.height
    else:
        preview = _trimmed_labeled_preview(rendered_rows, fw, fh, label_width)
        preview_w, preview_h = preview.size
    progress(
        f"phase preview: done in {time.perf_counter() - preview_started:.2f}s | "
        f"preview={preview_w}x{preview_h}"
    )

    can = canonical_raw
    can_bg = Image.new("RGBA", (fw, fh), (43, 33, 40, 255))
    can_bg.alpha_composite(can, (0, 0))

    canonical_path = out_dir / f"{target}_canonical.png"
    canonical_transparent_path = out_dir / f"{target}_canonical_transparent.png"
    sheet_path = out_dir / f"{target}_spritesheet.png"
    yaml_path = out_dir / f"{target}_spritesheet.yaml"
    ron_path = out_dir / f"{target}_spritesheet.ron"
    preview_path = out_dir / f"{target}_preview_labeled.png"

    # Page 0 → `<target>_spritesheet.png`; extra pages → `.1.png`, `.2.png`, …
    image_write_started = time.perf_counter()
    progress("phase image-write: begin")
    page_image_names = [sheet_path.name]
    for k in range(1, num_pages):
        page_image_names.append(f"{target}_spritesheet.{k}.png")
    can_bg.save(canonical_path, compress_level=1)
    can.save(canonical_transparent_path)
    for img, name in zip(page_sheets, page_image_names):
        img.save(out_dir / name)
    if preview is not None:
        preview.save(preview_path, compress_level=1)
    progress(f"phase image-write: done in {time.perf_counter() - image_write_started:.2f}s")

    manifest = {
        "target": target,
        "image": sheet_path.name,
        "label_width": label_width,
        "frame_width": fw,
        "frame_height": fh,
        "rows": rows_meta,
        "body_metrics": body_metrics,
    }
    # Multi-page sheets carry the full page list; single-page sheets omit it so
    # their RON stays byte-identical to the pre-paging emitter.
    if num_pages > 1:
        manifest["images"] = page_image_names
    if parts_mode:
        # Drawn from its parts: the pages it names are not written
        # (`SheetRecord::drawn_from_parts`).
        manifest["drawn_from_parts"] = True
    publish_character_notes(manifest, actor_metadata)
    if getattr(source, "sits_on_ground", False):
        # Its sit rows rest the body on the ground (`SheetRecord::sits_on_ground`):
        # the game lets it sit anywhere. Written only when true.
        manifest["sits_on_ground"] = True
    if authored_faces_left:
        # WHICH WAY THE ART WAS DRAWN — see `SheetRecord::authored_faces_left`.
        # Written only when true so every +x-drawn sheet's YAML and RON stay
        # byte-identical to what they emitted before this key existed.
        manifest["authored_faces_left"] = True
    if column_tile:
        # Written only when the sheet declares it, as `authored_faces_left` is.
        manifest["column_tile"] = column_tile
    fx = getattr(source, "fx", None)
    if fx:
        # Written only for an effect sheet, as `column_tile` is.
        manifest["fx"] = _checked_fx(fx, target)
    if sheet_tuning:
        # Emitted to the RON `tuning` field (ron_tuning reads `sheet_tuning`);
        # the runtime SheetRegistry uses it for in-game display size /
        # sampling instead of the DEFAULT_TUNING fallback.
        manifest["sheet_tuning"] = dict(sheet_tuning)
    sidecar_started = time.perf_counter()
    progress("phase sidecars: begin")
    actor_path = _write_sidecars(manifest, out_dir, actor_metadata)["actor"]
    # Surface the most common silent-publish-failure mode (character
    # sheets that lack any Idle alias and would render as a
    # colored-rectangle placeholder in-game) as a stderr warning so
    # the renderer author sees it during `scripts/regen/sprites.sh`.
    warning = diagnose_idle_coverage(target, [name for name, _, _ in rows])
    if warning:
        import sys as _sys

        print(warning, file=_sys.stderr)
    progress(f"phase sidecars: done in {time.perf_counter() - sidecar_started:.2f}s")
    progress(f"complete in {time.perf_counter() - sheet_started:.2f}s")
    profile_checkpoint(f"{target}:complete", force=True)
    outputs = {
        "canonical": canonical_path,
        "canonical_transparent": canonical_transparent_path,
        "spritesheet": None if parts_mode else sheet_path,
        "yaml": yaml_path,
        "ron": ron_path,
        "actor": actor_path,
        "preview": None if preview is None else preview_path,
    }
    if flipbook is not None:
        feet = body_metrics["feet_pixel"]
        outputs["flipbook"] = _rebased_flipbook(flipbook, (fw, fh), (crop_x, crop_y), (feet["x"], feet["y"]))
    return outputs


def _write_sidecars(manifest: dict, out_dir: Path, actor_metadata) -> Dict[str, Path]:
    """Write the sheet record as YAML (for people) and RON (for the game),
    which encode the same data, and the optional actor contract. A target
    without ``actor_metadata`` gets a sparse contract with explicit gaps."""
    from ..yaml_io import safe_dump

    target = manifest["target"]
    yaml_path, ron_path = (out_dir / f"{target}_spritesheet.{kind}" for kind in ("yaml", "ron"))
    yaml_path.write_text(safe_dump(manifest, sort_keys=False, width=120))
    ron_path.write_text(_emit_sheet_ron(manifest))
    actor = write_actor_contract_for_tackon(
        target=target,
        image_out=out_dir / f"{target}_spritesheet.png",
        sheet_ron_out=ron_path,
        manifest=manifest,
        actor_metadata=actor_metadata,
    )
    return {"yaml": yaml_path, "ron": ron_path, "actor": actor}


def write_sheet_record(manifest: dict, out_dir: Path, actor_metadata) -> Dict[str, Path]:
    """Write a sheet record that another sheet measured, with the notes of
    ``actor_metadata`` in place of the notes in ``manifest``."""
    manifest = {key: value for key, value in manifest.items() if key != "authoring_description"}
    publish_character_notes(manifest, actor_metadata)
    return _write_sidecars(manifest, Path(out_dir), actor_metadata)


@dataclass(frozen=True)
class _FrameBounds:
    """Pixel measurements of a frame on a sheet without baked pages."""
    alpha: Optional[Tuple[int, int, int, int]]
    visible: Optional[Tuple[int, int, int, int]]

    @classmethod
    def measure(cls, frame):
        return cls(frame.getchannel("A").getbbox(), visible_bbox(frame))

    def translated(self, dx, dy):
        def shift(box):
            return None if box is None else (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
        return _FrameBounds(shift(self.alpha), shift(self.visible))


def _part_first_rows(source, rendered_rows, clipped_frames, frame_padding, frame_meta_fn) -> "object":
    """Pass 1 of a part-first sheet: the part flipbook of every frame,
    recorded and not painted (``build_rig_flipbook(paint=False)``), in the
    padded drawing frame with its origin at the frame's corner, and
    ``rendered_rows`` filled with the measurements of each accepted frame.
    Keep pixels only for the canonical frames or the explicit capture hook. The first row's
    first and canonical frames are painted: the body box is measured off
    them, and the canonical picture is published, as a painted sheet's are.
    Every other frame is the one the final replay check redrew and accepted
    (``build_rig_flipbook(accepted=...)``).
    Return a function that sizes the textures after body measurement."""
    from . import rigdoc
    from .part_flipbook import build_rig_flipbook, resolve_tween_modes

    tweened = resolve_tween_modes(source.target, [row for row, _count, _ms in source.rows], getattr(source, "tween_rows", None))
    pose_tracks = getattr(source, "pose_tracks", ())
    pad_left, pad_top, pad_right, pad_bottom = frame_padding
    fw, fh = source.frame_size
    logical_size = (fw + pad_left + pad_right, fh + pad_top + pad_bottom)
    density = getattr(source, "part_texel_scale", 1)
    size = tuple(side * density for side in logical_size)
    offset = (pad_left * density, pad_top * density)
    render_options = {} if density == 1 else {"scale": density}

    def padded(row, index, count):
        canvas = rigdoc.clear_canvas(size)
        rigdoc.composite_canvas(canvas, source.render_fn(row, index, count, **render_options), offset)
        return canvas

    clip = getattr(source, "render_clip", None)
    padded_clip = None
    if clip is not None:
        def padded_clip(row, count):
            frames = []
            for frame in clip(row, count, **render_options):
                canvas = Image.new("RGBA", size, (0, 0, 0, 0))
                rigdoc.composite_canvas(canvas, frame, offset)
                frames.append(canvas)
            return frames

    first_row, first_count = source.rows[0][0], int(source.rows[0][1])
    painted_indices = {0, min(1, first_count - 1)}
    # The frames the final replay check redraws, at the logical size: the
    # sheet measures them (the first row's first and canonical frames are
    # painted instead, below).
    replayed = {}
    clipped_by_frame = {}
    # A negative crop margin can cut visible art; retain the pixels for that case.
    retain_pixels = FRAME_CAPTURE_HOOK is not None or (source.auto_crop and source.crop_margin < 0)

    def accepted(row, index, image):
        if row == first_row and index in painted_indices:
            return
        frame = image if density == 1 else image.resize(logical_size, Image.Resampling.LANCZOS)
        key = (row, index)
        clipped_by_frame[key] = clipped_frame_edges(frame.crop((pad_left, pad_top, pad_left + fw, pad_top + fh)))
        replayed[key] = frame if retain_pixels else _FrameBounds.measure(frame)

    def record(detail, receive):
        def build(paint):
            return build_rig_flipbook(
                source.target, source.rows, padded, None, (0.0, 0.0), size, tweened,
                render_clip=padded_clip, paint=paint, track_parents=getattr(source, "track_parents", None),
                accepted=receive, geometry_tracks=getattr(source, "geometry_tracks", ()),
                pose_tracks=pose_tracks, part_detail=detail)
        try:
            book = build(False)
        except Exception as refused:
            # Some effects read the pixels of previous frames.
            # A publish hides a worker's output: the timing report names it.
            performance.event("parts.refused", time.monotonic(), target=source.target, error=str(refused)[:300])
            print(f"[sheet:{source.target}] recorded only, refused ({type(refused).__name__}: {str(refused)[:160]}): painting its frames", flush=True)
            replayed.clear()
            clipped_by_frame.clear()
            book = build(True)
        book.texel_scale = density
        if os.environ.get("AMBITION_PART_FIRST_AUDIT"):
            _audit_part_first(source.target, source.rows, book, padded, padded_clip)
        return book

    from .part_flipbook import PLACEMENT_CONTINUOUS, measured_only
    from .texel_density import catalog_height, part_density
    # The parts are drawn again when the body needs a higher density. The art of
    # one frame tells it before the recording: a wrong answer costs time only.
    height = catalog_height(source.target)
    drawn = source.render_fn(first_row, 0, first_count).convert("RGBA").getchannel("A").getbbox() if height else None
    token = measured_only.set(bool(drawn) and part_density((drawn[3] - drawn[1]) * density, height) > 1)
    try:
        logical = record(1, accepted)
        measured = measured_only.get() and logical.placement == PLACEMENT_CONTINUOUS
    finally:
        measured_only.reset(token)
    painted = {index: _pad_rgba_frame(source.render_fn(first_row, index, first_count).convert("RGBA"), frame_padding)
               for index in painted_indices}

    for anim, nframes, duration_ms in source.rows:
        frames_data = []
        for frame_idx in range(int(nframes)):
            frame = painted.get(frame_idx) if anim == first_row else None
            if frame is None:
                frame = replayed.pop((anim, frame_idx))
                clipped = clipped_by_frame.pop((anim, frame_idx))
            else:
                clipped = clipped_frame_edges(frame.crop((pad_left, pad_top, pad_left + fw, pad_top + fh)))
            if clipped:
                clipped_frames.append((anim, frame_idx, ",".join(clipped)))
            meta = {}
            if frame_meta_fn is not None:
                extra = frame_meta_fn(anim, frame_idx, nframes)
                if extra:
                    meta = dict(extra)
                    if pad_left or pad_top:
                        meta = _shift_xy_payload(meta, pad_left, pad_top)
            frames_data.append((frame, meta))
        rendered_rows.append((anim, nframes, duration_ms, frames_data))

    def finish(metrics):
        from .texel_density import body_height, catalog_height, size_parts
        height = catalog_height(source.target)
        pixels = body_height(metrics) * density
        if not height or not pixels:
            return record(1, None) if measured else logical
        return size_parts(logical, pixels, height, lambda detail: record(detail, None), again=measured,
                          frame_texels=sum(int(count) for _row, count, _ms in source.rows) * fw * fh)

    return finish


#: Set by `sprites.sh --reference`: a part-first sheet paints every frame to
#: its pages, for a person to look at. Never set in a publish.
PAINT_REFERENCE_ENV = "AMBITION_PAINT_REFERENCE"


def baked_pages_reason(sheet: str) -> Optional[str]:
    """Why the game still reads the baked pages of ``sheet`` (the publication
    policy's ``baked_pages``), or None. A renderer checked out alone has no
    policy, and every part-first sheet is page-less."""
    from ..publication_policy import policy

    try:
        return policy().get("baked_pages", {}).get(sheet)
    except (OSError, KeyError):
        return None


def declared_tween_rows(target: str) -> Optional[List[str]]:
    """The clips of ``target`` the publication policy declares tweened (its
    ``tween_rows``, each a clip an in-between oracle of the target's rig
    holds: `devtools/tween_oracle.py`), or None for the default. A renderer
    checked out alone has no policy."""
    from ..publication_policy import policy

    try:
        rows = policy().get("tween_rows", {}).get(target)
    except (OSError, KeyError):
        return None
    return None if rows is None else list(rows)


def _audit_part_first(target, rows, flipbook, padded, padded_clip) -> None:
    """``AMBITION_PART_FIRST_AUDIT``: every frame painted and the part-first
    flipbook's redraw held to the replay guard against it, as a painted
    publish holds every frame. A part-first publish checks a sample; this
    is the measurement that says the sample is enough."""
    from .part_flipbook import _replay_failures

    rendered = {}
    for row, count, _ms in rows:
        frames = padded_clip(row, int(count)) if padded_clip is not None else [padded(row, i, int(count)) for i in range(int(count))]
        rendered.update({(row, i): frame for i, frame in enumerate(frames)})
    failing = _replay_failures(flipbook, rendered)
    print(f"[part-first audit] {target}: {len(rendered) - len(failing)} of {len(rendered)} frames replay the paint", flush=True)
    assert not failing, f"{target}: the part-first flipbook does not replay the paint at {failing[:8]}"


def _rebased_flipbook(flipbook, frame_size, crop, feet):
    """``flipbook`` (drawn in the padded frame with its origin at the corner)
    in the published frame: cut to ``frame_size`` at ``crop`` and placed from
    ``feet``, as ``publish_rig_flipbook`` places a painted sheet's draws."""
    from dataclasses import replace

    density = flipbook.texel_scale
    dx, dy = ((offset + foot) * density for offset, foot in zip(crop, feet))
    flipbook.clips = {
        row: (duration, [[replace(d, at=(d.at[0] - dx, d.at[1] - dy)) for d in draws] for draws in frames])
        for row, (duration, frames) in flipbook.clips.items()
    }
    flipbook.track_geometry = {
        row: {track: [None if g is None else ((g[0][0] - dx, g[0][1] - dy), (g[1][0] - dx, g[1][1] - dy, g[1][2] - dx, g[1][3] - dy))
                      for g in frames] for track, frames in tracks.items()}
        for row, tracks in flipbook.track_geometry.items()
    }
    flipbook.frame_size = tuple(size * density for size in frame_size)
    flipbook.feet = tuple(foot * density for foot in feet)
    return flipbook


def _part_realization(flipbook, rendered_rows, fw, fh) -> Tuple[str, str]:
    """``part_flipbook.realization_by_cost`` for a sheet with no pages: the
    sheet's texels are its frames' (the grid it would be painted on)."""
    from .part_flipbook import REALIZE_MAX_DRAWS, draws_affordable

    flipbook.pack()
    sheet_texels = sum(int(n) for _a, n, _d, _f in rendered_rows) * fw * fh
    part_texels = flipbook.packed_texels()
    most = max((len(draws) for _d, frames in flipbook.clips.values() for draws in frames), default=0)
    if part_texels > sheet_texels:
        return "baked", f"part pages {part_texels} texels > frames {sheet_texels}"
    if not draws_affordable(most, part_texels, sheet_texels):
        return "baked", f"{most} draws in a frame > {REALIZE_MAX_DRAWS}, and the parts save too few texels"
    return "parts", f"part pages {part_texels} <= frames {sheet_texels}, at most {most} draws"


def _frame_grid_rows(rendered_rows, fw, fh, label_width):
    """``rows_meta`` of a sheet with no pages: each row's frames on a grid, as
    the unpacked layout places them (``_grid_sheet_rows``), on page 0. The
    rects are the frame algebra a body is built with; no image holds them."""
    rows_meta = []
    for row_idx, (anim, nframes, duration_ms, frames_data) in enumerate(rendered_rows):
        rects = []
        for frame_idx, (_frame, meta) in enumerate(frames_data):
            rect = {"x": label_width + frame_idx * fw, "y": row_idx * fh, "w": fw, "h": fh, "page": 0}
            if meta:
                rect.update(meta)
            rects.append(rect)
        rows_meta.append({
            "animation": anim, "row_index": row_idx, "frame_count": nframes, "duration_ms": duration_ms,
            "duration_secs": round(duration_ms / 1000.0, 6), "page": 0, "rects": rects,
        })
    return rows_meta


# RON manifest emission is unified in core.manifest_ron (one writer for both
# spines). These aliases keep the names callers/tests import.
_ron_sheet_record = record_to_ron
_ron_tuning = ron_tuning


def _emit_sheet_ron(manifest):
    """Serialize a manifest to the `Vec<SheetRecord>` RON the game reads."""
    return records_to_ron(manifest["target"], [manifest])


@profile
def write_canonical(
    target: str,
    rows: List[Tuple[str, int, int]],
    render_fn,
    out_dir: Path,
    *,
    frame_size: Tuple[int, int] = BASE_FRAME,
    crop_margin: int = 4,
    frame_padding=None,
    auto_crop: bool = True,
) -> Path:
    """Render ONLY the canonical frame for ``target`` and save it.

    Companion to [`build_sheet`] for callers that want just the
    canonical pose without paying for the full sheet build. Renders
    one frame (first row, frame index 1 — same pose `build_sheet` uses
    for its `*_canonical_transparent.png` side-output), auto-crops to
    the alpha bbox + ``crop_margin`` when ``auto_crop`` is true, and saves it as a transparent
    PNG to ``out_dir/{target}_canonical_transparent.png``.

    Returns the saved path. This is the function each tack-on target's
    ``render_canonical(out_dir, **opts)`` hook should call.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    img = _paint_canonical_frame(target, rows, render_fn, frame_padding, crop_margin if auto_crop else None)
    out = out_dir / f"{target}_canonical_transparent.png"
    img.save(out)
    return out


def _paint_canonical_frame(target, rows, render_fn, frame_padding, crop_margin):
    if not rows:
        raise ValueError(f"{target}: cannot render canonical with no rows")
    anim, nframes, _duration_ms = rows[0]
    frame_idx = min(1, nframes - 1)
    img = render_fn(anim, frame_idx, nframes)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img = _pad_rgba_frame(img, _normalize_frame_padding(frame_padding))
    bbox = img.getchannel("A").getbbox() if crop_margin is not None else None
    if bbox is not None:
        x1, y1, x2, y2 = bbox
        x1 = max(0, x1 - crop_margin)
        y1 = max(0, y1 - crop_margin)
        x2 = min(img.width, x2 + crop_margin)
        y2 = min(img.height, y2 + crop_margin)
        img = img.crop((x1, y1, x2, y2))
    return img
