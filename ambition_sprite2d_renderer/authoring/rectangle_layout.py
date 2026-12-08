"""Deterministic rectangle placement with no dependency on raster images.

A placement is (page, x, y, width, height, input_index). Input dimensions
include any gutter required by the caller. Rotation is not supported. The fast
shelf search is the default. The optional search works only on dimensions.
"""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

from ..profiling import profile

Placement = Tuple[int, int, int, int, int, int]


@profile
def pack_shelves(
    sizes: Sequence[Tuple[int, int]],
    *,
    width: int,
    height: int,
    bin_count: int | float,
) -> List[Tuple[int, int, int, int, int, int]]:
    """Pack rectangles with deterministic first-fit-decreasing shelves.

    Runtime sprite publication needs stable, lossless placement much more than
    a globally near-optimal bin solution. The previous MaxRects search consumed
    minutes of a full regeneration. This O(n * shelves) packer sorts by height
    once, fills existing shelves by best remaining width, and opens a new shelf
    or page only when necessary. It performs no rotations.

    The return shape matches ``rectpack.rect_list()``:
    ``(page, x, y, w, h, input_index)``. With ``bin_count=1`` a failed one-page
    trial returns the placements completed before the first overflow so the
    near-square caller can cheaply grow the candidate side and retry.
    """
    if width <= 0 or height <= 0:
        raise ValueError("page dimensions must be positive")
    if not sizes:
        return []

    max_bins = None if isinstance(bin_count, float) and math.isinf(bin_count) else max(0, int(bin_count))
    if max_bins == 0:
        return []

    order = sorted(
        range(len(sizes)),
        key=lambda rid: (-sizes[rid][1], -sizes[rid][0], -(sizes[rid][0] * sizes[rid][1]), rid),
    )
    # Each page is ``[used_height, shelves]``; each shelf is mutable
    # ``[y, height, used_width]``. Height-sorted input guarantees that a later
    # rectangle never needs to make an existing shelf taller.
    pages: List[list] = []
    out: List[Tuple[int, int, int, int, int, int]] = []

    for rid in order:
        w, h = sizes[rid]
        if w > width or h > height:
            continue

        placed = False
        for page_idx, page in enumerate(pages):
            used_height, shelves = page
            best_shelf = None
            best_remaining = None
            for shelf_idx, shelf in enumerate(shelves):
                sy, sh, sx = shelf
                if h <= sh and sx + w <= width:
                    remaining = width - (sx + w)
                    if best_remaining is None or remaining < best_remaining:
                        best_remaining = remaining
                        best_shelf = shelf_idx
            if best_shelf is not None:
                shelf = shelves[best_shelf]
                x, y = shelf[2], shelf[0]
                shelf[2] += w
                out.append((page_idx, x, y, w, h, rid))
                placed = True
                break

            if used_height + h <= height:
                y = used_height
                shelves.append([y, h, w])
                page[0] = used_height + h
                out.append((page_idx, 0, y, w, h, rid))
                placed = True
                break

        if placed:
            continue

        if max_bins is not None and len(pages) >= max_bins:
            break
        page_idx = len(pages)
        pages.append([h, [[0, h, w]]])
        out.append((page_idx, 0, 0, w, h, rid))

    return out


def _pack_rects_once(sizes, *, side, bin_count):
    return pack_shelves(sizes, width=side, height=side, bin_count=bin_count)


def _align_up(value: int, quantum: int) -> int:
    return ((int(value) + quantum - 1) // quantum) * quantum


@profile
def _pack_near_square(
    sizes: Sequence[Tuple[int, int]],
    *,
    page_cap: int,
    target_fill: float = 0.78,
    alignment: int = 64,
) -> Tuple[int, List[Tuple[int, int, int, int, int, int]]]:
    """Pack rectangles with a bounded near-square search.

    The area lower bound estimates a compact one-page square. The deterministic
    shelf heuristic gets roughly 22 percent slack by default, which is usually
    enough for irregular sprite rectangles. If the estimate fails, the side
    grows by 25 percent.
    The first successful trial is returned directly. If one page is impossible
    even at ``page_cap``, one final unbounded-page pass uses that cap.

    This intentionally optimizes for regeneration latency rather than the exact
    mathematically smallest side. Occupied page extents are cropped after
    packing, so a conservative candidate does not force full-size output PNGs.
    """
    if not sizes:
        return max(1, min(page_cap, alignment)), []
    if page_cap <= 0:
        raise ValueError(f"page_cap must be positive, got {page_cap!r}")

    largest = max(max(w, h) for (w, h) in sizes)
    total_area = sum(w * h for (w, h) in sizes)
    if largest > page_cap:
        raise ValueError(
            f"rectangle dimension {largest} exceeds the {page_cap}px page cap"
        )

    # If area alone proves a single page impossible, skip a doomed trial.
    if total_area > page_cap * page_cap:
        rects = _pack_rects_once(sizes, side=page_cap, bin_count=float("inf"))
        return page_cap, rects

    fill = min(0.95, max(0.25, float(target_fill)))
    estimated = max(largest, math.ceil(math.sqrt(total_area / fill)))
    candidate = min(page_cap, _align_up(estimated, max(1, alignment)))

    while True:
        rects = _pack_rects_once(sizes, side=candidate, bin_count=1)
        if len(rects) == len(sizes):
            return candidate, rects
        if candidate >= page_cap:
            break
        grown = max(candidate + alignment, math.ceil(candidate * 1.25))
        candidate = min(page_cap, _align_up(grown, max(1, alignment)))

    rects = _pack_rects_once(sizes, side=page_cap, bin_count=float("inf"))
    return page_cap, rects


def page_extents(rects: Sequence[Placement]) -> list[tuple[int, int]]:
    """Return the occupied dimensions of each page, in page order."""
    extents = [(0, 0)] * (max((r[0] for r in rects), default=-1) + 1)
    for page, x, y, w, h, _ in rects:
        ew, eh = extents[page]
        extents[page] = max(ew, x + w), max(eh, y + h)
    return extents


def layout_cost(rects: Sequence[Placement]) -> tuple[int, int]:
    """Return (allocated cropped texels, page count). Include gutters."""
    extents = page_extents(rects)
    return sum(w * h for w, h in extents), len(extents)


def validate_layout(sizes: Sequence[tuple[int, int]], rects: Sequence[Placement], *, page_cap: int) -> None:
    """Check externally stored layouts before use. Not on the fast path."""
    if len(rects) != len(sizes):
        raise ValueError("layout rectangle count differs from input")
    seen = set()
    by_page: dict[int, list[tuple[int, int, int, int]]] = {}
    for rect in rects:
        if len(rect) != 6 or any(type(v) is not int for v in rect):
            raise ValueError("invalid rectangle placement")
        page, x, y, w, h, rid = rect
        if not (0 <= rid < len(sizes)) or rid in seen or (w, h) != tuple(sizes[rid]):
            raise ValueError("invalid rectangle index or dimensions")
        if not (0 <= page < len(sizes) and 0 <= x and 0 <= y and 0 < w and 0 < h
                and x + w <= page_cap and y + h <= page_cap):
            raise ValueError("rectangle is outside page bounds")
        seen.add(rid)
        by_page.setdefault(page, []).append((x, y, w, h))
    if set(by_page) != set(range(len(by_page))):
        raise ValueError("layout page indices are not contiguous")
    # Sweep along x. This check runs only for explicit offline cache reads.
    for boxes in by_page.values():
        active: list[tuple[int, int, int]] = []
        for x, y, w, h in sorted(boxes):
            active = [(right, top, bottom) for right, top, bottom in active if right > x]
            if any(y < bottom and top < y + h for _, top, bottom in active):
                raise ValueError("overlapping rectangles in layout")
            active.append((x + w, y, y + h))
