#!/usr/bin/env python3
"""Measure publication history selection in fresh processes.

Use --legacy-pythonpath to select the original renderer checkout for the
legacy eager loop. Use --store to check an accepted archive for a unit it
does not contain. Neither mode renders art or changes the selected bundles.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace


def prepare(root, count, inputs):
    from ambition_sprite2d_renderer.publication_store import Store, BUNDLE_SCHEMA, identity, write_json
    store = Store(root)
    shared = {f"tools/renderer/source/{i:04d}.py": "a" * 64 for i in range(inputs)}
    for index in range(count):
        manifest = {"schema": BUNDLE_SCHEMA, "unit": "target:one", "parents": {}, "files": {},
                    "recipe": {"quality": True, "inputs": shared, "listings": {},
                               "toolchain": {"revision": index}}}
        key = identity(manifest)
        write_json(root / "bundles" / key / "manifest.json", manifest)
    source = root / "payload"
    source.write_bytes(b"pixels")
    key = store.accept("target:one", {"sprites/one.png": (source, "runtime", "full")},
                       {"quality": True, "inputs": {}, "listings": {}, "toolchain": {}})
    store.publish({"target:one": key}, None)


def legacy_select(store, selected, force, chain):
    from ambition_sprite2d_renderer.publication import recipe_state, readers
    accepted = {}
    for path in sorted((store.root / "bundles").iterdir()):
        try:
            manifest = store.bundle(path.name)
            if manifest["recipe"] is not None:
                accepted.setdefault(manifest["unit"], []).append((path.name, manifest))
        except (ValueError, OSError):
            continue
    count = readers(store.bundle(key)["recipe"] for unit, key in selected["bundles"].items()
                    if unit.startswith("target:"))
    candidates = accepted.get("target:one", [])
    candidates.sort(key=lambda row: row[0] != selected["bundles"].get("target:one"))
    return next((key for key, manifest in candidates if not force and manifest["recipe"].get("quality") is True
                 and recipe_state(manifest["recipe"], {}, chain, unit="target:one", count=count)[0] == "current"
                 and not store.integrity(key)), None), sum(len(v) for v in accepted.values())


def measure(root, case, legacy):
    from ambition_sprite2d_renderer import publication
    from ambition_sprite2d_renderer.publication_store import Store
    from ambition_sprite2d_renderer.build_selection import BuildMode
    store = Store(root)
    selected = store.selected()
    chain = {"revision": "missing"} if case == "miss" else {}
    name = "benchmark_no_such_target" if case == "unowned" else "one"
    started = time.monotonic()
    if legacy:
        key, checked = legacy_select(store, selected, case == "force", chain)
    else:
        reused, _, _, stats = publication.select_reusable(
            store, selected, [name], SimpleNamespace(targets={}), {}, chain, None,
            BuildMode.FORCE if case == "force" else BuildMode.DEFAULT)
        key, checked = reused.get("target:" + name), stats["history_checked"]
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({"seconds": time.monotonic() - started, "peak_rss_bytes": peak if sys.platform == "darwin" else peak * 1024,
                      "history_checked": checked, "reused": key is not None}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, nargs="+", default=[100, 1000])
    parser.add_argument("--inputs", type=int, default=1000)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--case", nargs="+", choices=["current", "force", "miss", "unowned"])
    parser.add_argument("--legacy-pythonpath", type=Path, required=False, help="Path to original renderer checkout")
    parser.add_argument("--store", type=Path, help="Read an existing store (case: unowned)")
    parser.add_argument("--measure", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--legacy", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be at least one")
    if args.measure:
        measure(args.measure, (args.case or ["current"])[0], args.legacy)
        return
    if args.legacy_pythonpath and args.case and "unowned" in args.case:
        parser.error("The legacy comparison does not support the unowned case")
    here = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(here))
    if args.store:
        if args.legacy_pythonpath or args.case not in (None, ["unowned"]):
            parser.error("--store supports only the unowned case with the current renderer")
        if not (args.store / "bundles").is_dir():
            parser.error("The store has no bundle directory")
        command = [sys.executable, __file__, "--measure", str(args.store), "--case", "unowned"]
        env = dict(os.environ, PYTHONPATH=str(here))
        samples = [json.loads(subprocess.check_output(command, env=env, text=True)) for _ in range(args.repeat)]
        assert all(not sample["reused"] and sample["history_checked"] > 0 for sample in samples)
        print(json.dumps({"store": str(args.store), "case": "unowned",
                          "median_seconds": statistics.median(sample["seconds"] for sample in samples),
                          "median_peak_rss_bytes": statistics.median(sample["peak_rss_bytes"] for sample in samples),
                          "samples": samples}), flush=True)
        return
    for count in args.count:
        with tempfile.TemporaryDirectory(prefix="ambition-history-bench-") as temporary:
            root = Path(temporary)
            prepare(root, count, args.inputs)
            total_bytes = sum(p.stat().st_size for p in root.glob("bundles/*/manifest.json"))
            for case in args.case or ["current", "force", "miss"]:
                for legacy in ([True, False] if args.legacy_pythonpath else [False]):
                    samples = []
                    env = dict(os.environ, PYTHONPATH=str(args.legacy_pythonpath) if legacy else str(here))
                    for _ in range(args.repeat):
                        command = [sys.executable, __file__, "--measure", str(root), "--case", case]
                        if legacy:
                            command.append("--legacy")
                        samples.append(json.loads(subprocess.check_output(command, env=env, text=True)))
                    assert all(s["reused"] == (case == "current") for s in samples)
                    print(json.dumps({"history": count, "manifest_bytes": total_bytes, "case": case,
                                      "implementation": "legacy" if legacy else "bounded",
                                      "median_seconds": statistics.median(s["seconds"] for s in samples),
                                      "median_peak_rss_bytes": statistics.median(s["peak_rss_bytes"] for s in samples),
                                      "samples": samples}), flush=True)


if __name__ == "__main__":
    main()
