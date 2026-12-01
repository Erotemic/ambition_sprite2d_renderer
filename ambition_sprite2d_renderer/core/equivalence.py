"""Published-asset equivalence comparator (Pillow + stdlib only).

Two rendered sprite targets are *equivalent* when a game that consumes them
cannot tell them apart. The published contract — not a character's internal
drawing code — is what matters, so this module compares two **rendered output
directories** across the dimensions the runtime actually reads:

  * layout      — frame dimensions and tuning;
  * animations  — animation names, frame counts, durations, facing pairs;
  * geometry    — body_metrics bbox, feet anchor, collision/hurtbox boxes;
  * metadata    — sockets, capabilities, animation bindings, tags;
  * pixels      — decoded RGBA of each animation frame in its logical canvas;
  * portraits   — portrait products and their named clips.

The comparator is **authority-agnostic**: it does not care whether a reference
render came from a legacy Pillow path, a second render authority, or a blessed
baseline of the same SVG target. That is deliberate. The SVG migration
(docs/planning/engine/svg-component-character-migration.md) is *not* a
faithful-pixel port for every character — a redesign like Oiler will never
match dead legacy pixels and is not meant to. So a pixel mismatch is **not** a
failure by itself: the report separates the pixel dimension (quantified, so a
port can watch the numbers converge) from the structure/metadata dimensions
(where a redesign is still expected to publish a valid, stable contract).

Overall verdicts, best → worst:

  * ``exact-pixels``          — every decoded RGBA frame is byte-identical;
  * ``raster-equivalent``     — pixels differ only within a small antialiased
                                edge tolerance; all structure/metadata match;
  * ``contract-match``        — pixels differ materially, but layout,
                                animations, geometry and metadata all match
                                (the normal "redesign, valid contract" result);
  * ``differs``               — a structural/geometry/metadata dimension differs.

Only Pillow + stdlib here (guarded by ``test_core_minimal_deps``): rendering
targets to compare is the caller's job (see ``equivalence_harness.py``).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Tolerant RON reader
# ---------------------------------------------------------------------------
#
# The manifests we parse are *emitted* by this package's own RON writer, so we
# only need the subset it produces: structs ``(k: v, ...)``, tuples ``(v, v)``,
# lists ``[...]``, maps ``{ "k": v, ... }``, ``Some(x)`` / ``None``, strings,
# numbers, and bools. Anything the parser cannot handle raises ``RonError`` so
# the caller can fall back to a textual comparison rather than silently
# mis-reporting a match.


class RonError(ValueError):
    """The RON text is outside the emitted subset this reader supports."""


class _RonReader:
    def __init__(self, text: str) -> None:
        self.s = self._strip_comments(text)
        self.i = 0
        self.n = len(self.s)

    @staticmethod
    def _strip_comments(text: str) -> str:
        out: List[str] = []
        for line in text.splitlines():
            # `//` only starts a comment outside a string. The emitted manifests
            # never put `//` inside a string, but guard anyway.
            in_str = False
            cut = len(line)
            k = 0
            while k < len(line) - 1:
                c = line[k]
                if c == '"' and (k == 0 or line[k - 1] != "\\"):
                    in_str = not in_str
                elif not in_str and c == "/" and line[k + 1] == "/":
                    cut = k
                    break
                k += 1
            out.append(line[:cut])
        return "\n".join(out)

    def parse(self) -> Any:
        self._ws()
        val = self._value()
        self._ws()
        if self.i != self.n:
            raise RonError(f"trailing content at offset {self.i}: {self.s[self.i:self.i+40]!r}")
        return val

    # -- scanning helpers --
    def _ws(self) -> None:
        while self.i < self.n and self.s[self.i] in " \t\r\n":
            self.i += 1

    def _peek(self) -> str:
        return self.s[self.i] if self.i < self.n else ""

    def _expect(self, ch: str) -> None:
        if self._peek() != ch:
            raise RonError(f"expected {ch!r} at offset {self.i}, got {self._peek()!r}")
        self.i += 1

    # -- grammar --
    def _value(self) -> Any:
        self._ws()
        c = self._peek()
        if c == '"':
            return self._string()
        if c == "(":
            return self._paren()
        if c == "[":
            return self._seq("[", "]")
        if c == "{":
            return self._map()
        if c == "-" or c.isdigit():
            return self._number()
        if c.isalpha() or c == "_":
            return self._ident_value()
        raise RonError(f"unexpected char {c!r} at offset {self.i}")

    def _string(self) -> str:
        self._expect('"')
        out: List[str] = []
        while self.i < self.n:
            c = self.s[self.i]
            self.i += 1
            if c == "\\":
                nxt = self.s[self.i] if self.i < self.n else ""
                self.i += 1
                out.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
            elif c == '"':
                return "".join(out)
            else:
                out.append(c)
        raise RonError("unterminated string")

    def _number(self) -> Any:
        start = self.i
        if self._peek() == "-":
            self.i += 1
        seen_dot = False
        while self.i < self.n and (self.s[self.i].isdigit() or self.s[self.i] in ".eE+-"):
            if self.s[self.i] == ".":
                seen_dot = True
            self.i += 1
        tok = self.s[start:self.i]
        try:
            return float(tok) if (seen_dot or "e" in tok or "E" in tok) else int(tok)
        except ValueError as exc:  # pragma: no cover - defensive
            raise RonError(f"bad number {tok!r}") from exc

    def _ident(self) -> str:
        start = self.i
        while self.i < self.n and (self.s[self.i].isalnum() or self.s[self.i] == "_"):
            self.i += 1
        if self.i == start:
            raise RonError(f"expected identifier at offset {self.i}")
        return self.s[start:self.i]

    def _ident_value(self) -> Any:
        name = self._ident()
        if name == "None":
            return None
        if name == "true":
            return True
        if name == "false":
            return False
        self._ws()
        if self._peek() == "(":
            if name == "Some":
                # ``Some(X)`` wraps exactly one value — unwrap to X directly so
                # ``Some((x: 1))`` reads as the struct ``{x: 1}``, not ``[{x:1}]``.
                self._expect("(")
                inner = self._value()
                self._ws()
                self._expect(")")
                return inner
            # A tagged enum variant carrying data — keep the tag so a diff can
            # see it, but this is rare in the emitted manifests.
            return {"__variant__": name, "__data__": self._paren()}
        # A bare enum variant with no data.
        return name

    def _paren(self) -> Any:
        """``(k: v, ...)`` -> dict (struct); ``(v, v, ...)`` -> list (tuple)."""
        self._expect("(")
        self._ws()
        if self._peek() == ")":
            self.i += 1
            return {}
        # Decide struct vs tuple by looking for ``ident :`` on the first field.
        save = self.i
        is_struct = False
        if self._peek().isalpha() or self._peek() == "_":
            self._ident()
            self._ws()
            is_struct = self._peek() == ":"
        self.i = save
        if is_struct:
            return self._struct_body()
        return self._seq_body(")")

    def _struct_body(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        while True:
            self._ws()
            if self._peek() == ")":
                self.i += 1
                return out
            key = self._string() if self._peek() == '"' else self._ident()
            self._ws()
            self._expect(":")
            out[key] = self._value()
            self._ws()
            if self._peek() == ",":
                self.i += 1
            elif self._peek() == ")":
                self.i += 1
                return out
            else:
                raise RonError(f"expected ',' or ')' at offset {self.i}")

    def _seq(self, open_ch: str, close_ch: str) -> List[Any]:
        self._expect(open_ch)
        return self._seq_body(close_ch)

    def _seq_body(self, close_ch: str) -> List[Any]:
        out: List[Any] = []
        while True:
            self._ws()
            if self._peek() == close_ch:
                self.i += 1
                return out
            out.append(self._value())
            self._ws()
            if self._peek() == ",":
                self.i += 1
            elif self._peek() == close_ch:
                self.i += 1
                return out
            else:
                raise RonError(f"expected ',' or {close_ch!r} at offset {self.i}")

    def _map(self) -> Dict[Any, Any]:
        self._expect("{")
        out: Dict[Any, Any] = {}
        while True:
            self._ws()
            if self._peek() == "}":
                self.i += 1
                return out
            key = self._string() if self._peek() == '"' else self._ident()
            self._ws()
            self._expect(":")
            out[key] = self._value()
            self._ws()
            if self._peek() == ",":
                self.i += 1
            elif self._peek() == "}":
                self.i += 1
                return out
            else:
                raise RonError(f"expected ',' or '}}' at offset {self.i}")


def parse_ron(text: str) -> Any:
    """Parse the emitted-RON subset into nested dict/list/scalar values."""
    return _RonReader(text).parse()


# ---------------------------------------------------------------------------
# Loading a rendered target directory
# ---------------------------------------------------------------------------


@dataclass
class SheetView:
    """A sheet manifest and a reader for its logical frames."""

    sheet: Dict[str, Any]
    frame_at: Callable[[str, int], Any]


@dataclass
class RenderOutput:
    """Everything a target published into one directory."""

    root: Path
    sheets: Dict[str, SheetView] = field(default_factory=dict)
    actors: Dict[str, Any] = field(default_factory=dict)
    portrait_manifests: Dict[str, Any] = field(default_factory=dict)
    files: Dict[str, int] = field(default_factory=dict)  # relpath -> size
    parse_errors: Dict[str, str] = field(default_factory=dict)


class FrameReadError(ValueError):
    """A published frame has no usable visual data."""


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

EXACT = "exact-pixels"
RASTER = "raster-equivalent"
CONTRACT = "contract-match"
DIFFERS = "differs"
_ORDER = {EXACT: 0, RASTER: 1, CONTRACT: 2, DIFFERS: 3}


@dataclass
class DimensionResult:
    name: str
    ok: bool
    detail: str
    diffs: List[str] = field(default_factory=list)


@dataclass
class PixelStat:
    animation: str
    frame: int
    status: str            # exact | raster-equivalent | differs | size-mismatch
    max_channel_delta: int
    frac_changed: float
    note: str = ""


@dataclass
class EquivalenceReport:
    verdict: str
    dimensions: List[DimensionResult] = field(default_factory=list)
    pixels: List[PixelStat] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    @property
    def structural_ok(self) -> bool:
        """True when every non-pixel dimension matches (a valid contract)."""
        return all(d.ok for d in self.dimensions if d.name != "pixels")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "verdict": self.verdict,
            "structural_ok": self.structural_ok,
            "dimensions": [
                {"name": d.name, "ok": d.ok, "detail": d.detail, "diffs": d.diffs}
                for d in self.dimensions
            ],
            "pixels": [
                {
                    "animation": p.animation,
                    "frame": p.frame,
                    "status": p.status,
                    "max_channel_delta": p.max_channel_delta,
                    "frac_changed": round(p.frac_changed, 6),
                    "note": p.note,
                }
                for p in self.pixels
            ],
            "notes": self.notes,
        }


def _rows_by_anim(sheet: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {row.get("animation"): row for row in sheet.get("rows", [])}


def _deep_diffs(ref: Any, cand: Any, path: str, out: List[str], *, float_tol: float = 0.0) -> None:
    if isinstance(ref, dict) and isinstance(cand, dict):
        for k in sorted(set(ref) | set(cand)):
            if k not in ref:
                out.append(f"{path}.{k}: added ({cand[k]!r})")
            elif k not in cand:
                out.append(f"{path}.{k}: removed (was {ref[k]!r})")
            else:
                _deep_diffs(ref[k], cand[k], f"{path}.{k}", out, float_tol=float_tol)
    elif isinstance(ref, list) and isinstance(cand, list):
        if len(ref) != len(cand):
            out.append(f"{path}: length {len(ref)} -> {len(cand)}")
        for idx, (a, b) in enumerate(zip(ref, cand)):
            _deep_diffs(a, b, f"{path}[{idx}]", out, float_tol=float_tol)
    elif isinstance(ref, (int, float)) and isinstance(cand, (int, float)):
        if abs(float(ref) - float(cand)) > float_tol:
            out.append(f"{path}: {ref!r} -> {cand!r}")
    else:
        if ref != cand:
            out.append(f"{path}: {ref!r} -> {cand!r}")


def _compare_layout(ref: Dict[str, Any], cand: Dict[str, Any]) -> DimensionResult:
    diffs: List[str] = []
    for k, default in (("frame_width", None), ("frame_height", None), ("tuning", None),
                       ("authored_faces_left", False)):
        _deep_diffs(ref.get(k, default), cand.get(k, default), k, diffs)
    return DimensionResult("layout", not diffs, "sheet frame geometry + tuning", diffs)


def _compare_animations(ref: Dict[str, Any], cand: Dict[str, Any]) -> DimensionResult:
    ra, ca = _rows_by_anim(ref), _rows_by_anim(cand)
    diffs: List[str] = []
    if set(ra) != set(ca):
        only_ref = sorted(set(ra) - set(ca))
        only_cand = sorted(set(ca) - set(ra))
        if only_ref:
            diffs.append(f"animations only in reference: {only_ref}")
        if only_cand:
            diffs.append(f"animations only in candidate: {only_cand}")
    for name in sorted(set(ra) & set(ca)):
        for k in ("frame_count", "duration_ms", "row_index", "mirror_of"):
            if ra[name].get(k) != ca[name].get(k):
                diffs.append(f"{name}.{k}: {ra[name].get(k)} -> {ca[name].get(k)}")
    return DimensionResult("animations", not diffs, "names, frame counts, durations, facing pairs", diffs)


def _compare_geometry(ref: RenderOutput, cand: RenderOutput, stem: str,
                      *, geom_tol: float) -> DimensionResult:
    # Body bbox / feet / collision are *measured from rendered pixels*, so a
    # different rasterizer's antialiasing legitimately shifts them by up to a
    # pixel. Tolerate that; authored metadata stays exact (see _compare_metadata).
    diffs: List[str] = []
    rs = ref.sheets[stem].sheet
    cs = cand.sheets[stem].sheet
    _deep_diffs(rs.get("body_metrics"), cs.get("body_metrics"), "body_metrics",
                diffs, float_tol=geom_tol)
    ref_rows, cand_rows = _rows_by_anim(rs), _rows_by_anim(cs)
    for name in sorted(ref_rows.keys() & cand_rows.keys()):
        anchors = [{str(i): r["anchors"] for i, r in enumerate(row.get("rects", [])) if r.get("anchors")}
                   for row in (ref_rows[name], cand_rows[name])]
        _deep_diffs(*anchors, f"{name}.anchors", diffs, float_tol=geom_tol)
    ra = ref.actors.get(stem, {})
    ca = cand.actors.get(stem, {})
    _deep_diffs(_get(ra, "body"), _get(ca, "body"), "actor.body", diffs, float_tol=geom_tol)
    # Sockets are measured/derived pixel points -> rasterizer-sensitive too.
    _deep_diffs(_get(ra, "sockets"), _get(ca, "sockets"), "actor.sockets", diffs, float_tol=geom_tol)
    return DimensionResult("geometry", not diffs,
                           f"body bbox, feet, collision/hurtbox, anchors and sockets (±{geom_tol}px)", diffs)


def _get(obj: Any, key: str) -> Any:
    return obj.get(key) if isinstance(obj, dict) else None


def _compare_metadata(ref: RenderOutput, cand: RenderOutput, stem: str) -> DimensionResult:
    diffs: List[str] = []
    ra = ref.actors.get(stem, {})
    ca = cand.actors.get(stem, {})
    # Authored (not pixel-measured) fields — these must match exactly.
    for k in ("character_id", "capabilities", "animation_bindings", "tags", "brain", "actions"):
        _deep_diffs(_get(ra, k), _get(ca, k), f"actor.{k}", diffs, float_tol=0.0)
    return DimensionResult("metadata", not diffs,
                           "identity, capabilities, bindings, tags, brain, actions", diffs)


def _compare_portraits(ref: RenderOutput, cand: RenderOutput) -> DimensionResult:
    diffs: List[str] = []
    if set(ref.portrait_manifests) != set(cand.portrait_manifests):
        diffs.append(
            f"portrait manifests: {sorted(ref.portrait_manifests)} -> "
            f"{sorted(cand.portrait_manifests)}"
        )
    for stem in sorted(set(ref.portrait_manifests) & set(cand.portrait_manifests)):
        rc = _clip_names(ref.portrait_manifests[stem])
        cc = _clip_names(cand.portrait_manifests[stem])
        if rc != cc:
            diffs.append(f"{stem} portrait clips: {sorted(rc)} -> {sorted(cc)}")
    return DimensionResult("portraits", not diffs, "portrait products + named clips", diffs)


def _clip_names(manifest: Any) -> set:
    """Best-effort extraction of portrait clip names from a portrait manifest."""
    names: set = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            clips = node.get("clips")
            if isinstance(clips, dict):
                names.update(clips.keys())
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(manifest)
    return names


def compare_frame(name: str, index: int, before, after, *, edge_tol: int,
                  area_tol: float, size_tol: int) -> PixelStat:
    """Compare two RGBA frames in their canvas coordinates."""
    if before.size != after.size:
        return PixelStat(name, index, "size-mismatch", 255, 1.0,
                         f"logical size {before.size} -> {after.size}")
    if before.tobytes() == after.tobytes():
        return PixelStat(name, index, "exact", 0, 0.0)
    boxes = [im.getchannel("A").getbbox() or (0, 0, 0, 0) for im in (before, after)]
    a, b = boxes
    size_delta = max(abs((a[2] - a[0]) - (b[2] - b[0])), abs((a[3] - a[1]) - (b[3] - b[1])))
    visible = [box for box in boxes if box[2] > box[0]]
    if visible:
        # Use one box at the published coordinates for both frames.
        region = (min(box[0] for box in visible), min(box[1] for box in visible),
                  max(box[2] for box in visible), max(box[3] for box in visible))
        before, after = before.crop(region), after.crop(region)
    max_delta, frac = _pixel_delta(before, after, edge_tol)
    if size_delta > size_tol:
        status = "size-mismatch"
    else:
        status = "raster-equivalent" if frac <= area_tol else "differs"
    note = "" if size_delta == 0 else f"Δsilhouette={size_delta}px"
    return PixelStat(name, index, status, max_delta, frac, note)


def _compare_pixels(
    ref: RenderOutput,
    cand: RenderOutput,
    stem: str,
    *,
    edge_tol: int,
    area_tol: float,
    size_tol: int,
) -> Tuple[DimensionResult, List[PixelStat], List[str]]:
    stats: List[PixelStat] = []
    errors: List[str] = []
    rs = ref.sheets[stem]
    cs = cand.sheets[stem]
    ra = _rows_by_anim(rs.sheet)
    ca = _rows_by_anim(cs.sheet)
    for name in sorted(set(ra) & set(ca)):
        for idx in range(min(ra[name]["frame_count"], ca[name]["frame_count"])):
            frames = []
            for label, view in (("reference", rs), ("candidate", cs)):
                try:
                    frames.append(view.frame_at(name, idx))
                except FrameReadError as exc:
                    errors.append(f"{label} {stem}/{name}[{idx}]: {exc}")
            if len(frames) == 2:
                stats.append(compare_frame(name, idx, *frames, edge_tol=edge_tol,
                                            area_tol=area_tol, size_tol=size_tol))

    if not stats:
        return DimensionResult("pixels", not errors, "no comparable frames", []), stats, errors
    worst = max((_pixel_rank(p.status) for p in stats), default=0)
    n_diff = sum(1 for p in stats if p.status in ("differs", "size-mismatch"))
    n_raster = sum(1 for p in stats if p.status == "raster-equivalent")
    detail = f"{len(stats)} frames: {len(stats)-n_diff-n_raster} exact, " \
             f"{n_raster} raster-equiv, {n_diff} differ"
    return DimensionResult("pixels", worst == 0 and not errors, detail, []), stats, errors


def _pixel_rank(status: str) -> int:
    return {"exact": 0, "raster-equivalent": 1, "differs": 2, "size-mismatch": 2}.get(status, 2)


def _pixel_delta(a, b, thresh: int = 0) -> Tuple[int, float]:
    """Return (max per-channel delta, fraction of pixels differing by > thresh).

    The fraction is over-threshold, not any-change: downsampled sprite art is
    mostly soft antialiased edges that differ a level or two between rasterizers,
    so "any change" over-counts wildly. Counting only pixels whose worst channel
    exceeds ``thresh`` isolates *material* differences from AA shimmer.

    Works band-by-band on purpose: ``Image.getbbox()`` defaults to
    ``alpha_only=True`` on RGBA and would ignore pure colour changes, and an
    ``L`` conversion drops the alpha band — so a translucency- or colour-only
    change must be caught by inspecting every band directly.
    """
    from PIL import ImageChops

    diff = ImageChops.difference(a, b)
    bands = diff.split()
    max_delta = max((band.getextrema()[1] for band in bands), default=0)
    if max_delta <= thresh:
        return int(max_delta), 0.0
    # Per-pixel max across all bands, so the worst channel marks the pixel.
    merged = bands[0]
    for band in bands[1:]:
        merged = ImageChops.lighter(merged, band)
    over = sum(merged.histogram()[thresh + 1:])
    total = a.size[0] * a.size[1]
    return int(max_delta), (over / total if total else 0.0)


def compare_renders(
    ref: RenderOutput,
    cand: RenderOutput,
    *,
    edge_tol: int = 6,
    area_tol: float = 0.02,
    geom_tol: float = 1.5,
    size_tol: int = 1,
) -> EquivalenceReport:
    """Compare two loaded renders across every published dimension.

    ``edge_tol`` is the max per-channel RGBA delta still considered an
    antialiasing edge difference. ``area_tol`` is the fraction of pixels
    within the combined visible bounds allowed to change.
    ``geom_tol`` is the pixel slack on *measured* geometry (body bbox, feet,
    sockets), which is inherently rasterizer-dependent. ``size_tol`` is the
    per-frame silhouette size slack (px) before a frame is a size-mismatch.
    """
    report = EquivalenceReport(verdict=DIFFERS)

    ref_stems = set(ref.sheets)
    cand_stems = set(cand.sheets)
    if ref.parse_errors or cand.parse_errors:
        errors = [f"{side} {src}: {err}" for side, output in (("reference", ref), ("candidate", cand))
                  for src, err in output.parse_errors.items()]
        report.dimensions.append(DimensionResult("products", False, "cannot read published products", errors))
        return report
    if ref_stems != cand_stems:
        report.dimensions.append(DimensionResult(
            "targets", False, "sheet set differs",
            [f"reference sheets {sorted(ref_stems)} != candidate {sorted(cand_stems)}"]))
        report.verdict = DIFFERS
        return report

    if not ref_stems:
        report.dimensions.append(DimensionResult("targets", False, "no *_spritesheet.ron found"))
        return report

    # Compare the primary sheet (single-target case) and fold any extra sheets
    # into the same dimension buckets.
    all_pixels: List[PixelStat] = []
    dims_by_name: Dict[str, DimensionResult] = {}

    def merge(dim: DimensionResult) -> None:
        existing = dims_by_name.get(dim.name)
        if existing is None:
            dims_by_name[dim.name] = dim
        else:
            existing.ok = existing.ok and dim.ok
            existing.diffs.extend(dim.diffs)

    for stem in sorted(ref_stems):
        rs = ref.sheets[stem].sheet
        cs = cand.sheets[stem].sheet
        merge(_compare_layout(rs, cs))
        merge(_compare_animations(rs, cs))
        merge(_compare_geometry(ref, cand, stem, geom_tol=geom_tol))
        merge(_compare_metadata(ref, cand, stem))
        pix_dim, stats, errors = _compare_pixels(ref, cand, stem, edge_tol=edge_tol,
                                                area_tol=area_tol, size_tol=size_tol)
        if errors:
            merge(DimensionResult("products", False, "cannot read published frames", errors))
        merge(pix_dim)
        all_pixels.extend(stats)

    merge(_compare_portraits(ref, cand))

    report.dimensions = [dims_by_name[k] for k in
                         ("products", "layout", "animations", "geometry", "metadata", "portraits", "pixels")
                         if k in dims_by_name]
    report.pixels = all_pixels
    report.verdict = _verdict(report, all_pixels)
    return report


def _verdict(report: EquivalenceReport, pixels: List[PixelStat]) -> str:
    if not report.structural_ok:
        return DIFFERS
    if pixels and all(p.status == "exact" for p in pixels):
        return EXACT
    if pixels and all(p.status in ("exact", "raster-equivalent") for p in pixels):
        return RASTER
    # Structure/metadata/geometry all match; pixels differ materially. This is
    # the expected outcome for a redesign that still honours the contract.
    return CONTRACT


# ---------------------------------------------------------------------------
# Human-readable formatting
# ---------------------------------------------------------------------------

def format_report(report: EquivalenceReport, *, ref_label: str, cand_label: str) -> str:
    lines: List[str] = []
    lines.append(f"equivalence: {ref_label}  ->  {cand_label}")
    lines.append(f"  VERDICT: {report.verdict}"
                 f"   (contract {'OK' if report.structural_ok else 'BROKEN'})")
    for d in report.dimensions:
        mark = "ok " if d.ok else "XX "
        lines.append(f"  [{mark}] {d.name:<11} {d.detail}")
        for diff in d.diffs[:20]:
            lines.append(f"           - {diff}")
        if len(d.diffs) > 20:
            lines.append(f"           … +{len(d.diffs) - 20} more")
    if report.pixels:
        worst = [p for p in report.pixels if p.status in ("differs", "size-mismatch")]
        worst.sort(key=lambda p: (-p.max_channel_delta, -p.frac_changed))
        for p in worst[:12]:
            lines.append(f"    pixel {p.animation}#{p.frame}: {p.status} "
                         f"(Δmax={p.max_channel_delta}, changed={p.frac_changed:.1%}) {p.note}")
    for note in report.notes:
        lines.append(f"  note: {note}")
    return "\n".join(lines)


def write_report(report: EquivalenceReport, dest_dir: Path, *,
                 ref_label: str, cand_label: str) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "equivalence.json").write_text(
        json.dumps(report.to_dict(), indent=2, sort_keys=True))
    (dest_dir / "equivalence.txt").write_text(
        format_report(report, ref_label=ref_label, cand_label=cand_label))
