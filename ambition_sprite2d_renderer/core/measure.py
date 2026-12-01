"""Measure-by-default: derive body geometry from a rendered frame's pixels.

The heart of the metadata model — the renderer measures what it can from the
art instead of hand-authoring it. This is the one canonical body/feet
measurement; the two spines (``sheet.py``, ``sheet_build.py``) had divergent
copies (one used an inclusive last-opaque row for the feet, the other one-past).
We standardise on the **inclusive last opaque row**, the same "lowest opaque
pixel" rule the grounded-door fix uses, so feet planting is consistent.

Bevy anchor convention: ``(0, 0)`` = sprite centre, ``+0.5`` y = top edge. The
runtime uses ``feet_anchor_norm.y`` directly as ``feet_anchor_y`` so it never
hand-tunes feet per target.

A body is what is VISIBLE (:data:`VISIBLE_ALPHA`), not every pixel with a
non-zero alpha: the frames are resampled down from a larger canvas, and the
resampling kernel leaves a fringe of near-transparent pixels round every edge.
A box that counts the fringe stands the body on it, and the drawn feet then
float above the floor by the width of the fringe.

Pillow and the standard library are sufficient to measure a frame.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple

#: The least alpha a pixel has to be part of a measured body. The LANCZOS
#: fringe of a frame downsampled 4x reaches ~15 (measured on Sanic's soles);
#: an eighth of full opacity is above it and below any paint that is meant to
#: be seen.
VISIBLE_ALPHA = 32


def _visible_mask(frame):
    return frame.getchannel("A").point(lambda a: 255 if a >= VISIBLE_ALPHA else 0)


def visible_bbox(frame) -> Optional[Tuple[int, int, int, int]]:
    """The box ``(x0, y0, x1, y1)`` (high side open) of the pixels of ``frame``
    with an alpha of at least :data:`VISIBLE_ALPHA`; ``None`` when it has none.

    The one rule for "where the drawn body is". Use the plain alpha box only to
    crop, where a faint pixel must not be cut.
    """
    if "A" not in frame.getbands():
        return frame.getbbox()
    return _visible_mask(frame).getbbox()


def transformed_visible_bottom(frame, pivot, degrees, scale_y=1.0) -> float | None:
    """Find the lowest visible pixel after scaling and turning about the pivot.

    Use clockwise degrees in screen coordinates. Return the y offset from
    the pivot of that pixel. Return None for an empty visible mask.
    """
    mask = _visible_mask(frame)
    bounds = mask.getbbox()
    if bounds is None:
        return None
    left, top, right, bottom = bounds
    angle = math.radians(degrees)
    sine, cosine = math.sin(angle), math.cos(angle)
    if sine == 0:
        row = bottom - 1 if scale_y * cosine >= 0 else top
        return (row - pivot[1]) * scale_y * cosine

    extent = -math.inf
    for row in range(top, bottom):
        span = mask.crop((left, row, right, row + 1)).getbbox()
        if span is not None:
            column = left + (span[2] - 1 if sine > 0 else span[0])
            offset = (column - pivot[0]) * sine + (row - pivot[1]) * scale_y * cosine
            extent = max(extent, offset)
    return extent


def union_visible_bbox(frames) -> Optional[Tuple[int, int, int, int]]:
    """The union of the :func:`visible_bbox` of each of ``frames``; ``None``
    when none has a visible pixel."""
    boxes = [box for box in (visible_bbox(frame) for frame in frames) if box is not None]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def body_metrics_for_box(box: Tuple[int, int, int, int], fw: int, fh: int) -> Dict[str, Any]:
    """``body_metrics_fn``-shaped metrics of the body box ``(x0, y0, x1, y1)``
    (high side open), its feet on its bottom row, in a ``fw`` x ``fh`` frame."""
    x0, y0, x1, y1 = box
    feet_x, feet_y = (x0 + x1 - 1) / 2.0, float(y1 - 1)
    return {
        "body_pixel_bbox": {"x": int(x0), "y": int(y0), "w": int(x1 - x0), "h": int(y1 - y0)},
        "feet_pixel": {"x": round(feet_x, 3), "y": round(feet_y, 3)},
        "feet_anchor_norm": {"x": round(feet_x / fw - 0.5, 6), "y": round(0.5 - feet_y / fh, 6)},
    }


def measure_body_metrics(frame) -> Optional[Dict[str, Any]]:
    """Body bbox + feet anchor from ``frame``'s visible pixels (:func:`visible_bbox`).

    Returns ``None`` for a frame with no visible pixel (callers decide the
    degenerate fallback).
    """
    bbox = visible_bbox(frame)
    if bbox is None:
        return None
    fw, fh = frame.size
    x_min, y_min, x_max, y_max = bbox
    # `getbbox` is half-open on the high side; subtract 1 for the inclusive
    # last opaque row so the feet anchor sits on the last drawn pixel.
    feet_y = y_max - 1
    feet_x = (x_min + x_max - 1) / 2.0
    return {
        "frame_width": fw,
        "frame_height": fh,
        "body_pixel_bbox": {
            "x": int(x_min),
            "y": int(y_min),
            "w": int(x_max - x_min),
            "h": int(y_max - y_min),
        },
        "feet_pixel": {"x": float(feet_x), "y": float(feet_y)},
        # Image-y grows downward; image_y=feet_y → anchor_y = 0.5 - feet_y/fh.
        "feet_anchor_norm": {
            "x": float(feet_x / fw - 0.5),
            "y": float(0.5 - feet_y / fh),
        },
    }
