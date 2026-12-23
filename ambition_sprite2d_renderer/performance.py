"""Opt-in timing and process memory measurements for asset generation.

    AMBITION_ART_PERF=1 scripts/regen/sprites.sh 2>&1 | tee regen.log
    python3 tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/performance.py regen.log

The second command reports the slowest targets, their slowest stages, and the
totals for each category. It needs no renderer environment."""
from __future__ import annotations

import json
import os
import sys
import time


def enabled():
    return os.environ.get("AMBITION_ART_PERF") == "1"


def event(stage, started, **fields):
    """Write one record to stderr. RSS is for this process, not its children."""
    if not enabled():
        return
    peak_bytes = None
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Linux reports KiB; macOS reports bytes.
        peak_bytes = peak if sys.platform == "darwin" else peak * 1024
    except ImportError:
        pass
    current = None
    try:
        with open("/proc/self/status", encoding="ascii") as status:
            for line in status:
                if line.startswith("VmRSS:"):
                    current = int(line.split()[1]) * 1024
                    break
    except (OSError, ValueError, IndexError):
        pass
    print("art-perf: " + json.dumps({"stage": stage, "pid": os.getpid(),
          "seconds": round(time.monotonic() - started, 6),
          "peak_rss_bytes": peak_bytes, "rss_bytes": current, **fields}, sort_keys=True),
          file=sys.stderr, flush=True)


def relay(stderr):
    if enabled():
        for line in stderr.splitlines():
            if line.startswith("art-perf: "):
                print(line, file=sys.stderr, flush=True)


def unwrapped(lines):
    """``lines`` with each record on one line. A log saved from a terminal's
    scrollback has its long lines cut at the terminal's width."""
    held = None
    for line in lines:
        line = line.rstrip()
        if held is not None and not line.startswith(("art-perf: ", "art: ")):
            held += line
        else:
            if held is not None:
                yield held
            held = line if line.startswith("art-perf: ") else None
            if held is None:
                yield line
        if held is not None and held.endswith("}"):
            yield held
            held = None
    if held is not None:
        yield held


def summarize(lines) -> dict:
    """The targets of one or more build logs, with the seconds of each stage.

    `parts.*` stages run inside `worker.sheet`, and all worker stages inside
    `worker.total`: do not add the levels together."""
    targets, failed = {}, []
    for line in unwrapped(lines):
        if line.startswith("art-perf: "):
            try:
                row = json.loads(line[len("art-perf: "):])
            except ValueError:
                continue
            stage, name = row["stage"], row.get("target")
            if not name or not stage.startswith(("worker.", "parts.")):
                continue
            target = targets.setdefault(name, {"seconds": None, "category": "?", "peak": 0, "stages": {}})
            target["peak"] = max(target["peak"], row.get("peak_rss_bytes") or 0)
            if stage == "worker.total":
                target["seconds"], target["category"] = row["seconds"], row.get("category", "?")
            else:
                stage += f":{row['tier']}" if "tier" in row else f":{row['step']}" if "step" in row else ""
                target["stages"][stage] = target["stages"].get(stage, 0) + row["seconds"]
        elif line.startswith("art: [") and "] FAILED " in line:
            failed.append(line.split("] FAILED ", 1)[1].split(":", 1)[0])
    done = {name: row for name, row in targets.items() if row["seconds"] is not None}
    return {"targets": done, "failed": sorted(set(failed) - done.keys())}


def report(summary, count=25) -> str:
    targets, out = summary["targets"], []
    slow = sorted(targets.items(), key=lambda item: -item[1]["seconds"])
    whole = sum(row["seconds"] for row in targets.values()) or 1
    out.append(f"{len(targets)} targets, {whole / 3600:.2f} worker hours, {len(summary['failed'])} failed")
    groups: dict = {}
    for row in targets.values():
        groups.setdefault(row["category"], []).append(row["seconds"])
    for name, values in sorted(groups.items(), key=lambda item: -sum(item[1])):
        values.sort()
        out.append(f"  {name:12} {len(values):5} targets  {sum(values) / 3600:7.2f} h  mean {sum(values) / len(values):7.1f} s"
                   f"  median {values[len(values) // 2]:7.1f} s  max {values[-1]:7.1f} s")
    head = sum(row["seconds"] for _, row in slow[:max(1, len(slow) // 20)])
    out.append(f"The slowest 5% of the targets take {100 * head / whole:.0f}% of the time.")
    stages: dict = {}
    for row in targets.values():
        for stage, seconds in row["stages"].items():
            stages[stage] = stages.get(stage, 0) + seconds
    out.append("Stages (parts.* is inside worker.sheet):")
    out += [f"  {100 * seconds / whole:5.1f}%  {seconds:9.0f} s  {stage}"
            for stage, seconds in sorted(stages.items(), key=lambda item: -item[1])[:14]]
    out.append("Slowest targets:")
    for name, row in slow[:count]:
        top = sorted(row["stages"].items(), key=lambda item: -item[1])
        top = ", ".join(f"{stage} {seconds:.0f}" for stage, seconds in top if stage != "worker.sheet")[:110]
        out.append(f"  {row['seconds']:8.1f} s  {row['peak'] / 1e9:4.1f} GB  {name}  ({top})")
    if summary["failed"]:
        out.append("Failed: " + ", ".join(summary["failed"]))
    return "\n".join(out)


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Report the slowest targets and stages of a sprite build log.")
    parser.add_argument("logs", nargs="+")
    parser.add_argument("--count", type=int, default=25, help="how many slow targets to list")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    lines = []
    for log in args.logs:
        with open(log, encoding="utf-8", errors="replace") as stream:
            lines += stream
    summary = summarize(lines)
    print(json.dumps(summary, indent=1, sort_keys=True) if args.json else report(summary, args.count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
