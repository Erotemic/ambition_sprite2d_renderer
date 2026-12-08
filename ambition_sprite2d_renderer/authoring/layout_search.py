"""Optional offline search for less costly rectangle layouts.

No raster operations occur during the search. The cache key identifies an
ordered rectangle problem, not image bytes. All candidates keep orientation
and fit within the original page cap. The fast layout is the first candidate.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
import time
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .rectangle_layout import (
    Placement, _align_up, _pack_near_square, layout_cost, pack_shelves,
    validate_layout,
)

# Change in the algorithm or trial order invalidates earlier checkpoints.
# Hash both modules so an edited kernel cannot silently reuse old results.
def _algorithm_key() -> str:
    digest = hashlib.sha256()
    for name in ("rectangle_layout.py", "layout_search.py"):
        digest.update(Path(__file__).with_name(name).read_bytes())
    return digest.hexdigest()


def _candidates(sizes, cap):
    """A finite, deterministic schedule, in increasing search effort.

    Yield (width, height, transpose). Transpose the problem and transform the
    solution back, never rotate the output image. None selects the existing
    near-square heuristic. Try the full cap even for a multi-page workload.
    """
    yield None, None, True
    area = sum(w * h for w, h in sizes)
    widest = max(w for w, h in sizes)
    tallest = max(h for w, h in sizes)
    seen = set()
    for fill in (0.95, 0.85, 0.78, 0.68, 0.58, 0.45, 0.35):
        side = min(cap, max(widest, tallest, _align_up(math.ceil(math.sqrt(area / fill)), 64)))
        for aspect in ((1, 1), (2, 1), (1, 2), (3, 2), (2, 3)):
            w = min(cap, max(widest, _align_up(math.ceil(side * math.sqrt(aspect[0] / aspect[1])), 64)))
            h = min(cap, max(tallest, _align_up(math.ceil(side * math.sqrt(aspect[1] / aspect[0])), 64)))
            for transpose in (False, True):
                trial = (w, h, transpose)
                if trial in seen or (w * h < area and area <= cap * cap):
                    continue
                seen.add(trial)
                yield trial
    for transpose in (False, True):
        trial = (cap, cap, transpose)
        if trial not in seen:
            yield trial


def _run_candidate(sizes, cap, trial, max_pages):
    width, height, transpose = trial
    dims = [(h, w) for w, h in sizes] if transpose else sizes
    if width is None:
        _, rects = _pack_near_square(dims, page_cap=cap)
    else:
        if transpose:
            width, height = height, width
        rects = pack_shelves(dims, width=width, height=height, bin_count=max_pages)
    if transpose:
        rects = [(p, y, x, h, w, rid) for p, x, y, w, h, rid in rects]
    return rects


@dataclass(frozen=True)
class SearchReport:
    rectangles: int
    padded_texels: int
    baseline: tuple[int, int]
    best: tuple[int, int]
    cache_hit: bool
    trials_run: int
    trials_done: int
    trials_available: int
    seconds: float

    def summary(self) -> str:
        saved = self.baseline[0] - self.best[0]
        return (f"{self.rectangles} rectangles: {self.baseline[0]:,} -> {self.best[0]:,} texels "
                f"({saved * 4 / 1048576:.2f} MiB RGBA saved), "
                f"{self.baseline[1]} -> {self.best[1]} pages; "
                f"padded area {self.padded_texels:,}; "
                f"{self.trials_run} new trials, {self.trials_done}/{self.trials_available} done, "
                f"cache {'hit' if self.cache_hit else 'miss'}, {self.seconds:.3f} s")


class LayoutSearch:
    """Reuse the best cached layout and optionally extend the trial budget.

    ``trials`` is the total number of candidate evaluations per pool, not a
    time limit. Zero reuses a checkpoint without running more trials; a miss
    stores the fast layout as a seed. A smaller budget never discards a better checkpoint.
    Use one writer per cache directory. Checkpoints are atomic; an interruption
    can repeat rejected trials, but preserves every saved improvement.
    """

    def __init__(self, cache_dir: Path, *, trials: int = 0):
        if trials < 0:
            raise ValueError("layout trials must be nonnegative")
        self.cache_dir = Path(cache_dir)
        self.trials = trials
        self.algorithm_key = _algorithm_key()
        self.reports: list[SearchReport] = []

    def _cache_path(self, sizes, cap):
        key = hashlib.sha256(json.dumps([self.algorithm_key, cap, sizes], separators=(",", ":")).encode()).hexdigest()
        return self.cache_dir / f"{key}.json"

    @staticmethod
    def _save(path, sizes, page_cap, baseline, best, done):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=".layout-", delete=False) as file:
                tmp = Path(file.name)
                json.dump({"key": path.stem, "sizes": sizes, "page_cap": page_cap,
                           "baseline": baseline, "rects": best, "done": done}, file,
                          separators=(",", ":"))
            os.replace(tmp, path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)

    def solve(self, sizes: Sequence[tuple[int, int]], *, page_cap: int) -> list[Placement]:
        if not sizes:
            return []
        if page_cap <= 0 or any(not (0 < w <= page_cap and 0 < h <= page_cap) for w, h in sizes):
            raise ValueError("rectangle dimensions must fit within the positive page cap")
        started = time.perf_counter()
        path = self._cache_path(sizes, page_cap)
        schedule = list(_candidates(sizes, page_cap))
        area = sum(w * h for w, h in sizes)
        page_lower_bound = (area + page_cap * page_cap - 1) // (page_cap * page_cap)
        cache_hit = False
        try:
            record = json.loads(path.read_text())
            if (record["key"] != path.stem or record["page_cap"] != page_cap
                    or record["sizes"] != [list(size) for size in sizes]):
                raise ValueError("layout key mismatch")
            best = [tuple(r) for r in record["rects"]]
            validate_layout(sizes, best, page_cap=page_cap)
            baseline = tuple(record["baseline"])
            done = record["done"]
            cost = layout_cost(best)
            if (len(baseline) != 2 or any(type(v) is not int for v in baseline)
                    or baseline[0] < cost[0] or baseline[1] < cost[1]
                    or type(done) is not int or not 0 <= done <= len(schedule)):
                raise ValueError("invalid layout checkpoint metrics")
            cache_hit = True
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
            warnings.warn(f"Ignoring invalid layout cache {path}: {ex}", RuntimeWarning)
        if not cache_hit:
            _, best = _pack_near_square(sizes, page_cap=page_cap)
            baseline = cost = layout_cost(best)
            done = 0
            self._save(path, sizes, page_cap, baseline, best, done)
        initial_done = done
        limit = min(self.trials, len(schedule))
        # Do not search a pool that is optimal in both objectives. The sum of
        # padded rectangle areas and the area-based page bound are rigorous
        # lower bounds, not estimates of achievable density.
        while done < limit and cost != (area, page_lower_bound):
            candidate = _run_candidate(sizes, page_cap, schedule[done], cost[1])
            done += 1
            if len(candidate) != len(sizes):
                continue
            next_cost = layout_cost(candidate)
            # No increase in either allocated texels or page count. Keep the
            # existing layout on ties to avoid unnecessary changes to assets.
            if next_cost[0] <= cost[0] and next_cost[1] <= cost[1] and next_cost != cost:
                best, cost = candidate, next_cost
                self._save(path, sizes, page_cap, baseline, best, done)
        if done != initial_done:
            self._save(path, sizes, page_cap, baseline, best, done)
        self.reports.append(SearchReport(len(sizes), area, baseline, cost, cache_hit,
                                         done - initial_done, done, len(schedule), time.perf_counter() - started))
        return best


def main(argv=None) -> int:
    """Extend stored searches without decoding images or publishing atlases."""
    import argparse

    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--trials", type=int, required=True, help="total trial budget per pool")
    parser.add_argument("--max-pools", type=int, help="limit the number of pools to extend")
    args = parser.parse_args(argv)
    if args.trials < 0 or (args.max_pools is not None and args.max_pools < 0):
        parser.error("budgets must be nonnegative")
    search = LayoutSearch(args.cache_dir, trials=args.trials)
    pools = []
    skipped = 0
    for path in sorted(args.cache_dir.glob("*.json")):
        try:
            record = json.loads(path.read_text())
            sizes = record["sizes"]
            cap = record["page_cap"]
            if search._cache_path(sizes, cap) != path:
                # An old version of the algorithm. A new pack can seed it again.
                skipped += 1
                continue
            rects = record["rects"]
            validate_layout(sizes, rects, page_cap=cap)
            area = sum(w * h for w, h in sizes)
            cost = layout_cost(rects)
            remaining = cost[0] - area
            done = record["done"]
            if done >= min(args.trials, len(list(_candidates(sizes, cap)))):
                continue
            if cost == (area, (area + cap * cap - 1) // (cap * cap)):
                continue
            pools.append((-remaining, path.name, sizes, cap))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ZeroDivisionError) as ex:
            warnings.warn(f"Skipping invalid layout checkpoint {path}: {ex}", RuntimeWarning)
    # Spend compute first where the absolute remaining texel bound is largest.
    # The bound does not promise that any improvement is possible.
    pools.sort(key=lambda item: (item[0], item[1]))
    selected = pools if args.max_pools is None else pools[:args.max_pools]
    for _, name, sizes, cap in selected:
        search.solve(sizes, page_cap=cap)
        print(f"{name[:12]}: {search.reports[-1].summary()}")
    print(f"Extended {len(selected)} of {len(pools)} eligible pools; {skipped} old checkpoint(s) skipped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
