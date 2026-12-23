"""The report of a sprite build log."""
import json

from ambition_sprite2d_renderer.performance import report, summarize


def perf(stage, seconds, target, **more):
    return "art-perf: " + json.dumps({"stage": stage, "seconds": seconds, "target": target, "peak_rss_bytes": 2e9, **more}) + "\n"


def test_a_log_names_the_slow_targets_and_their_stages():
    log = [
        "art: 3 targets, 3 builds, 0 current\n",
        perf("coordinator.target", 99, "hero"),
        perf("parts.final_replay", 60, "hero"), perf("worker.sheet", 80, "hero"),
        perf("worker.quality", 5, "hero", tier="half"), perf("worker.total", 90, "hero", category="characters"),
        perf("worker.total", 1, "stool", category="props"),
        "art: [3/3] FAILED ghost: ghost: Traceback\n", "art-perf: {broken\n",
    ]
    summary = summarize(log)
    assert summary["failed"] == ["ghost"]
    assert summary["targets"]["hero"]["stages"] == {"parts.final_replay": 60, "worker.sheet": 80, "worker.quality:half": 5}
    text = report(summary)
    assert text.index("hero") < text.index("stool")
    assert "characters" in text and "Failed: ghost" in text
    assert report(summarize([]))


def test_a_log_cut_at_the_terminal_width_reads_the_same():
    log = [perf("parts.record", 60, "hero"), "art: [1/1] hero 90 s\n", perf("worker.total", 90, "hero", category="characters")]
    cut = [line[at:at + 40] + "\n" for line in log for at in range(0, len(line.rstrip()), 40)]
    assert summarize(cut) == summarize(log)
