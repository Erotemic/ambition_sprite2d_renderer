"""Publication history is not part of the active manifest working set."""
import json
from pathlib import Path

import pytest

from ambition_sprite2d_renderer import publication
from ambition_sprite2d_renderer.build_selection import BuildMode
from ambition_sprite2d_renderer.publication_store import Store
from ambition_sprite2d_renderer.publication_worker import _restore_sheet


def recipe(chain=None, **extra):
    return {"inputs": {}, "listings": {}, "toolchain": chain or {}, "quality": True, **extra}


def accept(store, tmp_path, name, value, rec, root="sprites/full"):
    source = tmp_path / "payload"
    source.write_bytes(value)
    return store.accept("target:" + name, {f"{root}/{name}.png": (source, "runtime", "full")}, rec)


def select(store, selected, mode=BuildMode.DEFAULT, names=("one",), chain=None):
    return publication.select_reusable(store, selected, names, {}, chain or {}, None, mode)


def test_current_and_force_never_scan_history(tmp_path, monkeypatch):
    store = Store(tmp_path / "store")
    key = accept(store, tmp_path, "one", b"current", recipe())
    selected = store.publish({"target:one": key}, None)
    monkeypatch.setattr(store, "historical_keys", lambda: pytest.fail("history scan"))
    reused, pending, _, stats = select(store, selected)
    assert reused == {"target:one": key} and pending == []
    assert stats["history_checked"] == 0
    reused, pending, _, stats = select(store, selected, BuildMode.FORCE)
    assert not reused and pending == ["one"] and stats["history_checked"] == 0


def test_portrait_edit_can_restore_an_accepted_sheet(tmp_path):
    root = tmp_path / "snapshot"
    root.mkdir()
    config = root / "one.yaml"
    config.write_text("visual: {portraits: {default: {frame: 1}}}")
    alternate = root / "alternate.yaml"
    alternate.write_text(config.read_text())
    paint = root / "paint.py"
    paint.write_text("original paint")
    files = {path.name: path for path in (config, alternate, paint)}
    inputs = {name: publication.digest(path) for name, path in files.items()}
    record = recipe(
        inputs=inputs, absent=["overlay.svg"],
        sheet={"job": "same sheet job", "config": "one.yaml", "members": {"one.png": "sprites/full/one.png"}},
    )
    spec = {"target": {"name": "one", "config_path": str(config)}, "root": str(root)}
    store = Store(tmp_path / "store")
    bundle = accept(store, tmp_path, "one", b"sheet pixels", record)

    config.write_text("visual: {portraits: {default: {frame: 2}}}")
    current = {**inputs, "one.yaml": publication.digest(config)}
    reuse = publication.reusable_sheet(store, bundle, spec, files, {}, current)
    rendered = tmp_path / "render"
    assert _restore_sheet(rendered, reuse)
    assert (rendered / "one.png").read_bytes() == b"sheet pixels"

    alternate_spec = {**spec, "target": {**spec["target"], "config_path": str(alternate)}}
    assert publication.reusable_sheet(store, bundle, alternate_spec, files, {}, current) is None
    overlay = root / "overlay.svg"
    overlay.write_text("<svg/>")
    assert publication.reusable_sheet(store, bundle, spec, {**files, "overlay.svg": overlay}, {}, current) is None
    paint.write_text("new paint")
    assert publication.reusable_sheet(store, bundle, spec, files, {}, current) is None

    Path(reuse["files"]["one.png"]["source"]).write_bytes(b"damaged")
    retry = tmp_path / "retry"
    assert not _restore_sheet(retry, reuse)
    assert not retry.exists()


def test_history_reuse_is_deterministic_and_checks_payloads(tmp_path):
    store = Store(tmp_path / "store")
    current = sorted([accept(store, tmp_path, "one", value, recipe()) for value in (b"a", b"b", b"c")])
    stale = accept(store, tmp_path, "one", b"stale", recipe({"python": "old"}))
    selected = store.publish({"target:one": stale}, None)
    # A damaged first candidate cannot hide another valid historical bundle.
    first = store.bundle(current[0])["files"]["sprites/full/one.png"]["path"]
    (store.root / "bundles" / current[0] / first).write_bytes(b"damaged")
    bad = store.root / "bundles" / ("0" * 64)
    bad.mkdir()
    (bad / "manifest.json").write_text("not json")
    reopened = Store(store.root)
    reused, pending, _, stats = select(reopened, selected)
    assert reused == {"target:one": current[1]} and not pending
    assert stats["history_reused"] == 1 and stats["history_invalid"] == 1
    assert set(reopened._bundles) == {stale}
    assert reopened.selected() == selected


def test_history_reads_other_layouts_and_skips_unrelated_units(tmp_path):
    store = Store(tmp_path / "store")
    match = accept(store, tmp_path, "one", b"current", recipe())
    unrelated = accept(store, tmp_path, "two", b"other", recipe())
    manifest = store.root / "bundles" / match / "manifest.json"
    manifest.write_text(json.dumps(json.loads(manifest.read_text())))
    assert store.history_unit_hint(match) is None
    assert store.history_unit_hint(unrelated) == "target:two"

    reused, pending, _, stats = select(Store(store.root), store.selected(), names=("one", "missing"))
    assert reused == {"target:one": match} and pending == ["missing"]
    assert stats["history_reused"] == 1 and stats["history_unrelated"] == 1


@pytest.mark.parametrize("mode", [BuildMode.DEFAULT, BuildMode.LOOSE])
def test_history_without_a_tier_directory_is_not_reused(tmp_path, mode):
    store = Store(tmp_path / "store")
    accept(store, tmp_path, "one", b"old", recipe(), root="sprites")
    reused, pending, _, _ = select(store, store.selected(), mode)
    assert not reused and pending == ["one"]


def test_loose_and_possibly_stale_modes(tmp_path):
    store = Store(tmp_path / "store")
    current = accept(store, tmp_path, "one", b"current", recipe())
    stale = accept(store, tmp_path, "one", b"stale", recipe({"python": "old"}))
    selected = store.publish({"target:one": stale}, None)
    reused, pending, loose, stats = select(store, selected, BuildMode.LOOSE)
    assert reused == {"target:one": stale} and not pending and loose == 1
    assert stats["history_checked"] == 0
    reused, pending, _, stats = select(store, selected, BuildMode.POSSIBLY_STALE)
    assert reused == {"target:one": current} and not pending
    assert stats["history_reused"] == 1


def test_cache_is_bounded_and_returns_independent_values(tmp_path):
    store = Store(tmp_path / "store", manifest_cache_bytes=2048)
    keys = [accept(store, tmp_path, "one", bytes([i]), recipe(extra="x" * 200)) for i in range(12)]
    for key in keys:
        assert store.bundle(key)["unit"] == "target:one"
        assert store._cache_bytes <= 2048
    assert len(store._bundles) < len(keys)
    store.bundle(keys[-1])["unit"] = "mutated"
    assert store.bundle(keys[-1])["unit"] == "target:one"
    before = tuple(store._bundles)
    store.bundle(keys[0], cache=False)
    assert tuple(store._bundles) == before
    uncached = Store(store.root, manifest_cache_bytes=1)
    uncached.bundle(keys[-1])
    assert not uncached._bundles


def test_first_change_does_not_hash_obviously_stale_inputs(tmp_path):
    path = tmp_path / "source"
    path.write_bytes(b"new")
    rec = recipe({"python": "old"}, inputs={"source": "old"})
    class Hashes:
        def file(self, path):
            pytest.fail("an incompatible toolchain cannot be current")
    state, reasons = publication.recipe_state(rec, {"source": path}, {}, Hashes(), first_change=True)
    assert state == "stale" and [r["code"] for r in reasons] == ["changed-toolchain"]
    state, reasons = publication.recipe_state(rec, {"source": path}, {})
    assert [r["code"] for r in reasons] == ["changed-toolchain", "changed-input"]


def test_repeated_package_metadata_does_not_make_a_receipt_stale():
    package = ["ambition-sprite2d-renderer", "0.3.0"]
    chain = {"python": "3.12", "packages": [package]}
    record = recipe({**chain, "packages": [package, package]})
    assert publication.recipe_state(record, {}, chain) == ("current", [])
    changed = {**chain, "packages": [["ambition-sprite2d-renderer", "0.4.0"]]}
    state, reasons = publication.recipe_state(record, {}, changed)
    assert state == "stale" and [reason["code"] for reason in reasons] == ["changed-toolchain"]


def test_source_snapshot_hashes_the_copied_bytes(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(b"source bytes")
    with publication.source_snapshot({"dir/file": source}) as (root, hashes):
        copied = root / "dir/file"
        assert copied.read_bytes() == source.read_bytes()
        assert hashes["dir/file"] == publication.digest(copied)


def test_new_recipe_separates_coordinator_evidence_but_not_worker_inputs(tmp_path, monkeypatch):
    from ambition_sprite2d_renderer import publication_worker
    monkeypatch.setattr(publication_worker, "target_policy", lambda name: {})
    monkeypatch.setattr(publication, "target_policy", lambda name: {})
    names = ["publication.py", "publication_worker.py", "publication_policy.py", "quality.py", "artist.py"]
    sources = {}
    for name in names:
        path = tmp_path / name
        path.write_text(name)
        sources["renderer/" + name] = path
    original = {name: publication.digest(path) for name, path in sources.items()}
    result = {"reads": ["renderer/artist.py"], "directories": []}
    rec = publication_worker.worker_recipe(result, original, {}, "one", {"tiers": ["full"]})
    assert rec["orchestration"] == {"renderer/publication.py": original["renderer/publication.py"]}
    assert "renderer/publication.py" not in rec["inputs"]
    sources["renderer/publication.py"].write_text("new scheduling")
    assert publication.recipe_state(rec, sources, {}, unit="target:one")[0] == "current"
    sources["renderer/artist.py"].write_text("new art")
    assert publication.recipe_state(rec, sources, {}, unit="target:one")[0] == "stale"
    sources["renderer/artist.py"].write_text("artist.py")
    sources["renderer/publication_worker.py"].write_text("new output algorithm")
    assert publication.recipe_state(rec, sources, {}, unit="target:one")[0] == "stale"
    # A real coordinator import is still a dependency; never filter observed reads.
    result["reads"].append("renderer/publication.py")
    rec = publication_worker.worker_recipe(result, original, {}, "one", {"tiers": ["full"]})
    assert "renderer/publication.py" in rec["inputs"] and not rec["orchestration"]


def test_performance_records_distinguish_process_and_stage(monkeypatch, capsys):
    import json
    import os
    import time
    from ambition_sprite2d_renderer import performance
    monkeypatch.delenv("AMBITION_ART_PERF", raising=False)
    performance.event("test", time.monotonic())
    assert not capsys.readouterr().err
    monkeypatch.setenv("AMBITION_ART_PERF", "1")
    performance.event("test", time.monotonic(), target="one")
    row = json.loads(capsys.readouterr().err.removeprefix("art-perf: "))
    assert row["pid"] == os.getpid() and row["stage"] == "test" and row["target"] == "one"
    assert row["seconds"] >= 0
