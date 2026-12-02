#!/usr/bin/env python3
"""Compare the files that a registered target writes to its sheet directory.

Capture the baseline before a change. Check it from the same renderer directory.

    python3 parity_harness.py capture --targets item_icons
    python3 parity_harness.py check --strict --targets item_icons

The baseline lives in `.parity-baseline/`. Review changes in
`<repo>/tmp/sprite-drift/`. Use `--strict` to require a complete match.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PKG_DIR = Path(__file__).resolve().parent
REPO_ROOT = PKG_DIR.parents[1]
BASELINE_DIR = PKG_DIR / ".parity-baseline"
DRIFT_DIR = REPO_ROOT / "tmp" / "sprite-drift"


def _discover():
    from ambition_sprite2d_renderer.registry import discover_all_targets

    report = discover_all_targets()
    for failure in report.failures:
        print(f"!! discovery: {failure}", file=sys.stderr)
    return report


IMAGE_SUFFIXES = {".png", ".webp", ".jpg", ".jpeg"}
TEXT_SUFFIXES = {".json", ".md", ".ron", ".svg", ".txt", ".yaml", ".yml"}


def render_target_files(target) -> Dict[str, bytes]:
    """Render one target's sheet(s) to a temp dir; return {relpath: bytes}.

    Keyed by path relative to the render dir so multi-file targets (bosses)
    compare file-by-file. Raises on render failure (caller records it).
    """
    with tempfile.TemporaryDirectory(prefix="parity_") as temporary:
        out = Path(temporary)
        target.render_sheet(out)
        files = {
            path.relative_to(out).as_posix(): path.read_bytes()
            for path in sorted(out.rglob("*"))
            if path.is_file()
        }
        if not files:
            raise ValueError("the render produced no files")
        return files


def _target_names(value: str) -> List[str]:
    names = list(dict.fromkeys(name.strip() for name in value.split(",") if name.strip()))
    if not names:
        raise argparse.ArgumentTypeError("supply at least one target name")
    return names


def cmd_capture(args) -> int:
    report = _discover()
    targets = report.targets
    names = args.targets if args.targets is not None else sorted(targets)
    unknown = sorted(set(names) - targets.keys())
    if unknown:
        print(f"!! unknown targets: {', '.join(unknown)}", file=sys.stderr)
        return 2
    if not names or (args.targets is None and report.failures):
        print("!! cannot capture a complete baseline", file=sys.stderr)
        return 2
    if BASELINE_DIR.exists() and args.targets is None:
        shutil.rmtree(BASELINE_DIR)
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    ok = err = 0
    t0 = time.time()
    for i, name in enumerate(names, 1):
        tdir = BASELINE_DIR / name
        tdir.mkdir(parents=True, exist_ok=True)
        hashes_path = tdir / "hashes.json"
        error_path = tdir / "render_error.txt"
        hashes_path.unlink(missing_ok=True)
        try:
            files = render_target_files(targets[name])
        except Exception:
            err += 1
            print(f"[{i}/{len(names)}] ERROR {name}")
            error_path.write_text(traceback.format_exc())
            continue
        hashes = {}
        for rel, data in files.items():
            dest = tdir / "files" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            hashes[rel] = hashlib.sha256(data).hexdigest()
        hashes_path.write_text(json.dumps({"files": hashes}, indent=2, sort_keys=True))
        error_path.unlink(missing_ok=True)
        ok += 1
        if i % 20 == 0 or i == len(names):
            print(f"[{i}/{len(names)}] captured… ({time.time()-t0:.0f}s)")
    print(f"\ncaptured {ok} targets, {err} render errors → {BASELINE_DIR}")
    return int(err > 0)


def _side_by_side(before: Optional[Path], after: Optional[Path], dest: Path) -> None:
    """Write a before|after(|diff) comparison image for quick eyeballing."""
    try:
        from PIL import Image, ImageChops, ImageDraw
    except Exception:
        return
    pad, label_h, bg = 8, 16, (32, 34, 40, 255)
    imgs: List[Tuple[str, Optional[Image.Image]]] = []
    b = Image.open(before).convert("RGBA") if before and before.exists() else None
    a = Image.open(after).convert("RGBA") if after and after.exists() else None
    imgs.append(("before", b))
    imgs.append(("after", a))
    if b is not None and a is not None and b.size == a.size:
        red, green, blue, alpha = ImageChops.difference(b, a).split()
        diff = Image.merge("RGB", tuple(ImageChops.lighter(channel, alpha) for channel in (red, green, blue)))
        imgs.append(("diff", diff.convert("RGBA")))
    h = max([im.height for _, im in imgs if im is not None] + [1])
    w = sum((im.width if im is not None else 32) + pad for _, im in imgs) + pad
    canvas = Image.new("RGBA", (w, h + label_h + pad), bg)
    d = ImageDraw.Draw(canvas)
    x = pad
    for label, im in imgs:
        d.text((x, 2), label, fill=(220, 224, 235, 255))
        if im is not None:
            canvas.alpha_composite(im, (x, label_h))
            x += im.width + pad
        else:
            d.text((x, label_h), "(none)", fill=(230, 120, 120, 255))
            x += 32 + pad
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGBA").save(dest)


def _dump_drift(
    name: str, rel: str, before_path: Optional[Path], after_bytes: Optional[bytes]
) -> None:
    """Write before/after artifacts for one drifted file into tmp/sprite-drift.

    Raster files get a comparison image. Text files get a unified diff.
    """
    dest_dir = DRIFT_DIR / name
    dest_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(rel).suffix.lower()
    flat = rel.replace("/", "__")
    before_dest = after_dest = None
    if before_path is not None and before_path.exists():
        before_dest = dest_dir / (flat + ".before" + ext)
        shutil.copyfile(before_path, before_dest)
    if after_bytes is not None:
        after_dest = dest_dir / (flat + ".after" + ext)
        after_dest.write_bytes(after_bytes)
    if ext in IMAGE_SUFFIXES:
        _side_by_side(before_dest, after_dest, dest_dir / (flat + ".compare.png"))
        return
    if ext not in TEXT_SUFFIXES:
        return
    before_text = (
        before_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if before_path is not None and before_path.exists()
        else []
    )
    after_text = (
        after_bytes.decode("utf-8", "replace").splitlines()
        if after_bytes is not None
        else []
    )
    diff = difflib.unified_diff(
        before_text, after_text, fromfile=f"before/{rel}", tofile=f"after/{rel}", lineterm=""
    )
    details = "\n".join(diff) or "The captured files have different bytes and the same displayed lines.\n"
    (dest_dir / (flat + ".diff")).write_text(details)


def cmd_check(args) -> int:
    if not BASELINE_DIR.exists():
        print("no baseline — run `capture` first", file=sys.stderr)
        return 2
    report = _discover()
    targets = report.targets
    if args.targets is None:
        requested = targets.keys() | {path.parent.name for path in BASELINE_DIR.glob("*/hashes.json")}
    else:
        requested = set(args.targets)
    names = sorted(requested & targets.keys())
    unknown = sorted(requested - targets.keys())
    if args.targets is None and DRIFT_DIR.exists():
        shutil.rmtree(DRIFT_DIR)
    drifted: List[str] = []
    errored: List[str] = []
    missing_baseline: List[str] = []
    clean = 0
    for name in names:
        bdir = BASELINE_DIR / name
        hashes_path = bdir / "hashes.json"
        if not hashes_path.is_file():
            missing_baseline.append(name)
            continue
        try:
            error_path = bdir / "render_error.txt"
            if error_path.is_file() and error_path.stat().st_mtime_ns >= hashes_path.stat().st_mtime_ns:
                raise ValueError("the last baseline capture failed")
            baseline = json.loads(hashes_path.read_text())
            base_files = bdir
            base_hashes = baseline
            if isinstance(baseline.get("files"), dict):
                base_files = bdir / "files"
                base_hashes = baseline["files"]
            if not base_hashes:
                raise ValueError("the baseline has no files")
            cur = render_target_files(targets[name])
        except Exception as ex:  # noqa: BLE001 - record + continue
            print(f"!! {name}: comparison failed ({type(ex).__name__}: {ex})", file=sys.stderr)
            errored.append(name)
            continue
        cur_hashes = {rel: hashlib.sha256(d).hexdigest() for rel, d in cur.items()}
        if cur_hashes == base_hashes:
            clean += 1
            continue
        drifted.append(name)
        rels = sorted(set(base_hashes) | set(cur_hashes))
        for rel in rels:
            if base_hashes.get(rel) == cur_hashes.get(rel):
                continue
            _dump_drift(name, rel, base_files / rel if rel in base_hashes else None, cur.get(rel))

    print(f"\nparity check: {clean} clean, {len(drifted)} drifted, "
          f"{len(errored)} errors, {len(missing_baseline)} missing-baseline, "
          f"{len(unknown)} unknown")
    if drifted:
        print("  drifted: " + ", ".join(drifted))
        print(f"  → before/after/compare written to {DRIFT_DIR}")
    if errored:
        print("  errors:  " + ", ".join(errored))
    if missing_baseline and args.targets:
        print("  no baseline for: " + ", ".join(missing_baseline))
    if unknown:
        # A selected target that discovery no longer finds was not checked:
        # its module may no longer import.
        print("  unknown: " + ", ".join(unknown))
    discovery_failed = args.targets is None and report.failures
    incomplete = not requested or missing_baseline or unknown or discovery_failed
    return int(bool(args.strict and (drifted or errored or incomplete)))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("capture", help="snapshot generated files as the baseline")
    pc.add_argument("--targets", type=_target_names, help="comma-separated subset (default: all)")
    pc.set_defaults(func=cmd_capture)
    pk = sub.add_parser("check", help="compare to baseline; dump drift to tmp/")
    pk.add_argument("--targets", type=_target_names, help="comma-separated subset (default: all)")
    pk.add_argument("--strict", action="store_true", help="fail if any requested comparison is incomplete or different")
    pk.set_defaults(func=cmd_check)
    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
