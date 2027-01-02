"""Publication keeps accepted bytes, refuses incomplete bundles, and merges
concurrent publications instead of refusing them."""
import json
from pathlib import Path
import pytest
from ambition_sprite2d_renderer.publication_store import Store, write_json


def bundle(store, tmp_path, name, contents=b"pixels", parents=None):
    source = tmp_path / (name + ".png")
    source.write_bytes(contents)
    return store.accept(name, {f"sprites/{name}.png": (source, "runtime", "full")}, {"source": "fixture"}, parents=parents)


def test_a_variant_built_during_source_replacement_cannot_replace_current_bytes(tmp_path):
    store = Store(tmp_path / "store")
    source = tmp_path / "source.png"
    variant = tmp_path / "variant.png"
    logical = "backgrounds/parallax_layers/full/sky.png"
    reduced = "backgrounds/parallax_layers/half/sky.png"
    source.write_bytes(b"original sky")
    original = store.accept("original", {logical: (source, "runtime", "full")}, {})
    base = store.publish({"original": original}, None)
    variant.write_bytes(b"original reduction")
    old = store.accept("derived", {reduced: (variant, "runtime", "half")}, {},
                       member_parents={logical: base["files"][logical]["sha256"]})

    source.write_bytes(b"changed sky")
    replacement = store.accept("replacement", {logical: (source, "runtime", "full")}, {})
    moved = store.publish({"replacement": replacement}, base, replace=True)
    variant.write_bytes(b"current reduction")
    current = store.accept("derived", {reduced: (variant, "runtime", "half")}, {},
                           member_parents={logical: moved["files"][logical]["sha256"]})
    selected = store.publish({"derived": current}, moved)

    with pytest.raises(ValueError, match="Cannot select derived: source member .*sky.png changed"):
        store.publish({"derived": old}, base)
    assert store.selected() == selected
    assert store.paths()[reduced].read_bytes() == b"current reduction"


@pytest.mark.parametrize(
    "path",
    [
        "", "/one.png", "//one.png", "sprites//one.png", "sprites/./one.png",
        "sprites/../one.png", "sprites\\one.png", "sprites/one.png/",
    ],
)
def test_selection_rejects_noncanonical_paths(tmp_path, path):
    store = Store(tmp_path / "store")
    selected = store.publish({"one": bundle(store, tmp_path, "one")}, None)
    record = selected["files"]["sprites/one.png"]
    manifest = store.root / "published.json"

    write_json(manifest, {**selected, "files": {path: record}})
    with pytest.raises(ValueError, match="Invalid artifact path"):
        store.selected(verify_identity=False)

    write_json(manifest, {**selected, "files": {"sprites/one.png": {**record, "path": path}}})
    with pytest.raises(ValueError, match="Invalid artifact path"):
        store.selected(verify_identity=False)


def test_a_failed_accept_keeps_the_selected_generation(tmp_path):
    store = Store(tmp_path / "store")
    first = bundle(store, tmp_path, "one")
    selected = store.publish({"one": first}, None)
    with pytest.raises(ValueError, match="Missing bundle member"):
        store.accept("broken", {"sprites/broken.png": (tmp_path / "absent", "runtime", "full")}, {})
    assert store.selected() == selected


def test_two_agents_that_planned_on_one_selection_both_publish(tmp_path):
    """Agents do not wait on each other: the second publication is merged onto
    the first, unit by unit, and is not refused."""
    store = Store(tmp_path / "store")
    base = store.publish({"one": bundle(store, tmp_path, "one"), "gone": bundle(store, tmp_path, "gone")}, None)
    # Both agents plan against `base`.
    alice = store.publish(base["bundles"] | {"two": bundle(store, tmp_path, "two")}, base, replace=True)
    bob_bundles = {unit: key for unit, key in base["bundles"].items() if unit != "gone"}
    bob_bundles["three"] = bundle(store, tmp_path, "three")
    bob_bundles["one"] = bundle(store, tmp_path, "one", b"bob")
    merged = store.publish(bob_bundles, base, replace=True)
    assert merged["generation"] != alice["generation"]
    assert set(merged["bundles"]) == {"one", "two", "three"}, "Alice's unit stays; Bob's removal and changes apply"
    assert store.paths()["sprites/one.png"].read_bytes() == b"bob"
    # With only a generation, the changes are the replacements.
    four = store.publish({"four": bundle(store, tmp_path, "four")}, base["generation"])
    assert set(four["bundles"]) == {"one", "two", "three", "four"}


def test_every_member_is_checked_and_old_bundles_keep_their_bytes(tmp_path):
    store = Store(tmp_path / "store")
    first = bundle(store, tmp_path, "one", b"old")
    selected = store.publish({"one": first}, None)
    original = store.paths()["sprites/one.png"]
    second = bundle(store, tmp_path, "one", b"new")
    store.publish({"one": second}, selected["generation"])
    assert original.read_bytes() == b"old"
    assert store.paths()["sprites/one.png"].read_bytes() == b"new"
    store.paths()["sprites/one.png"].write_bytes(b"damaged")
    assert not store.integrity(second), "a selection does not read the pictures again"
    assert store.integrity(second, deep=True) == [{"code": "changed-output", "path": "sprites/one.png"}]


@pytest.mark.parametrize("missing", [False, True])
def test_accept_restores_a_damaged_member_at_its_selected_path(tmp_path, missing):
    store = Store(tmp_path / "store")
    key = bundle(store, tmp_path, "one")
    selected = store.publish({"one": key}, None)
    member = store.paths()["sprites/one.png"]
    if missing:
        member.unlink()
    else:
        member.write_bytes(b"damage")

    assert bundle(store, tmp_path, "one") == key
    assert store.selected() == selected
    assert member.read_bytes() == b"pixels"
    assert store.audit() == {}


def test_a_focused_publication_does_not_read_old_payloads_and_audit_does(tmp_path, monkeypatch):
    """Selecting one new unit reads accepted manifests, not the selected bytes:
    a damaged member of an old bundle does not stop it, and the explicit
    audit is what finds the damage."""
    import ambition_sprite2d_renderer.publication_store as module
    store = Store(tmp_path / "store")
    selected = store.publish({"one": bundle(store, tmp_path, "one", b"old bytes")}, None)
    store.paths()["sprites/one.png"].write_bytes(b"damaged!!")
    two = bundle(store, tmp_path, "two")
    read = []
    real = module.digest
    monkeypatch.setattr(module, "digest", lambda path: read.append(path) or real(path))
    after = Store(store.root).publish({"two": two}, selected)
    assert set(after["bundles"]) == {"one", "two"}
    assert read == [], f"a focused publication read payloads: {read}"
    assert Store(store.root).audit() == {"one": [{"code": "changed-output", "path": "sprites/one.png"}]}


def test_a_newly_selected_bundle_must_have_its_members(tmp_path):
    store = Store(tmp_path / "store")
    selected = store.publish({"one": bundle(store, tmp_path, "one")}, None)
    two = bundle(store, tmp_path, "two")
    next(iter((store.root / "bundles" / two).rglob("*.png"))).unlink()
    with pytest.raises(ValueError, match="Incomplete bundle: two"):
        store.publish({"two": two}, selected)
    assert store.selected() == selected, "the previous selection stays usable"


def test_accept_records_the_digest_of_the_bytes_it_copied(tmp_path):
    import hashlib
    store = Store(tmp_path / "store")
    key = bundle(store, tmp_path, "one", b"exact bytes")
    row = store.bundle(key)["files"]["sprites/one.png"]
    held = (store.root / "bundles" / key / row["path"]).read_bytes()
    assert held == b"exact bytes"
    assert (row["sha256"], row["bytes"]) == (hashlib.sha256(held).hexdigest(), len(held))
    assert bundle(store, tmp_path, "one", b"exact bytes") == key, "the same bytes are the same bundle"


def test_two_bundles_share_an_image_and_accept_restores_both_links(tmp_path):
    store = Store(tmp_path / "store")
    first = bundle(store, tmp_path, "one")
    second = bundle(store, tmp_path, "two")
    selected = store.publish({"one": first, "two": second}, None)
    one, two = store.paths().values()
    assert one != two and first != second
    assert one.is_symlink() and two.is_symlink()
    assert one.resolve() == two.resolve()
    one.write_bytes(b"damage")
    assert bundle(store, tmp_path, "one") == first
    assert two.read_bytes() == b"pixels"
    assert store.selected() == selected
    assert store.audit() == {}


def test_existing_selected_images_share_bytes_without_changing_the_lineage(tmp_path):
    store = Store(tmp_path / "store")
    first = bundle(store, tmp_path, "one")
    second = bundle(store, tmp_path, "two", parents={"one": first})
    store.publish({"one": first, "two": second}, None)
    selection = (store.root / "published.json").read_bytes()
    old_paths = store.paths()
    payload = next(iter(old_paths.values())).resolve()
    for path in old_paths.values():
        path.unlink()
        path.write_bytes(b"pixels")
    payload.unlink()

    assert store.share_selected_pngs() == {"linked": 2}
    assert store.share_selected_pngs() == {"linked": 0}
    assert (store.root / "published.json").read_bytes() == selection
    assert store.bundle(second)["parents"] == {"one": first}
    assert store.paths() == old_paths
    assert all(path.resolve() == payload for path in old_paths.values())
    assert store.audit() == {}


def test_a_trial_does_not_replace_links_in_its_source_store(tmp_path):
    original = Store(tmp_path / "original")
    first = bundle(original, tmp_path, "one")
    second = bundle(original, tmp_path, "two")
    original.publish({"one": first, "two": second}, None)
    trial = Store(tmp_path / "trial")
    (trial.root / "bundles").mkdir(parents=True)
    for key in (first, second):
        (trial.root / "bundles" / key).symlink_to(original.root / "bundles" / key)
    (trial.root / "published.json").write_bytes((original.root / "published.json").read_bytes())

    for path in original.paths().values():
        path.unlink()
        path.write_bytes(b"pixels")

    assert trial.share_selected_pngs() == {"linked": 0}
    assert bundle(trial, tmp_path, "one") == first
    assert all(not path.is_symlink() for path in original.paths().values())
    assert trial.audit() == {}


def test_a_changed_parent_leaves_its_derived_bundle_selected_and_stale(tmp_path):
    store = Store(tmp_path / "store")
    parent = bundle(store, tmp_path, "one")
    derived = bundle(store, tmp_path, "atlas", parents={"one": parent})
    selected = store.publish({"one": parent, "atlas": derived}, None)
    assert "stale" not in selected
    changed = bundle(store, tmp_path, "one", b"changed")
    published = store.publish({"one": changed}, selected["generation"])
    assert published["bundles"] == {"one": changed, "atlas": derived}
    assert list(published["stale"]) == ["atlas"], "the atlas is reported, not refused"
    assert store.selected() == published


def test_a_full_sprite_replacement_retires_sprites_and_keeps_other_media(tmp_path):
    from ambition_sprite2d_renderer.publication import publish_sprites
    store = Store(tmp_path / "store")
    source = tmp_path / "media"
    source.write_bytes(b"accepted")
    def accept(unit, logical):
        return store.accept(unit, {logical: (source, "runtime", "full")}, {})
    first = {"target:old": accept("target:old", "sprites/old.png"),
             "producer:fonts": accept("producer:fonts", "fonts/face.ttf"),
             "producer:music": accept("producer:music", "audio/music/track.ogg")}
    selected = store.publish(first, None)
    next_key = accept("target:new", "sprites/new.png")
    publish_sprites(store, {"target:new": next_key}, selected, replace=True)
    assert set(store.paths()) == {"sprites/new.png", "fonts/face.ttf", "audio/music/track.ogg"}


def test_shared_forms_replace_the_old_companion_and_keep_a_concurrent_publish(tmp_path):
    from ambition_sprite2d_renderer.publication import publish_sprites

    store = Store(tmp_path / "store")
    source = tmp_path / "pixels"
    source.write_bytes(b"pixels")
    primary = "target:rail"
    companion = "target:robot"
    rail = "sprites/rail.png"
    robot = "sprites/robot.png"

    def accept(unit, *paths):
        return store.accept(unit, {path: (source, "runtime", "full") for path in paths}, {})

    base = store.publish({primary: accept(primary, rail), companion: accept(companion, robot)}, None)
    combined = accept(primary, rail, robot, "sprites/shared_parts.png")
    other = "target:other"
    store.publish({other: accept(other, "sprites/other.png")}, base)

    selected = publish_sprites(store, {primary: combined}, base, replace=False, retired={companion})

    assert set(selected["bundles"]) == {primary, other}
    assert selected["files"][robot]["bundle"] == combined
    assert (store.root / base["files"][robot]["path"]).read_bytes() == b"pixels"


def test_a_target_check_does_not_require_library_atlases(tmp_path, monkeypatch, capsys):
    """A complete target is usable without unrelated shared atlas products."""
    import json
    from types import SimpleNamespace
    from ambition_sprite2d_renderer import publication as publication

    store = Store(tmp_path / "store")
    source = tmp_path / "one.png"
    source.write_bytes(b"pixels")
    key = store.accept("target:one", {"sprites/one.png": (source, "runtime", "full")}, {"inputs": {}})
    store.publish({"target:one": key}, None)
    target = SimpleNamespace(name="one", category="props", _actor_metadata={}, _inspection={})
    monkeypatch.setattr(publication, "RENDERER", tmp_path)
    monkeypatch.setattr(publication, "store_root", lambda: store.root)
    monkeypatch.setattr(publication, "discover", lambda: SimpleNamespace(targets={"one": target}, failures=[], warnings=[]))
    monkeypatch.setattr(publication, "pack_parents", lambda report: {"sprites/one.png": "target:one"})
    monkeypatch.setattr(publication, "library", lambda: {"producers": {"sprites": {"collection": "runtime"}}})
    monkeypatch.setattr(publication, "policy", lambda: {"collections": {"runtime": ["one"]}})
    monkeypatch.setattr(publication, "source_files", lambda: {})
    monkeypatch.setattr(publication, "toolchain", lambda: {})
    monkeypatch.setattr(publication, "recipe_state", lambda recipe, *args, **kwargs: ("current" if recipe else "missing", []))
    monkeypatch.setattr(publication, "definition", lambda target: {
        "id": "target:one", "target": "one", "root": "sprites", "required": ["sprites/one.png"],
        "tiers": [], "repair": "publish one",
    })

    assert publication.main(["--check", "--target", "one", "--json"]) == 0
    scoped = json.loads(capsys.readouterr().out)
    assert set(scoped["units"]) == {"target:one"}
    assert scoped["units"]["target:one"]["status"]["state"] == "current"

    assert publication.main(["--check", "--json"]) == 1
    complete = json.loads(capsys.readouterr().out)
    assert complete["units"]["atlas:full"]["status"]["state"] == "missing"


@pytest.mark.parametrize('owner', ['target:one', 'producer:sprites'])
def test_missing_only_keeps_accepted_bytes_and_unrelated_products(tmp_path, monkeypatch, capsys, owner):
    """An explicit missing-only build must keep an accepted stale target."""
    from types import SimpleNamespace
    from ambition_sprite2d_renderer import publication

    store = Store(tmp_path / 'store')
    source = tmp_path / 'one.png'
    source.write_bytes(b'accepted bytes')
    key = store.accept(owner, {'sprites/one.png': (source, 'runtime', 'full')}, {})
    other = store.accept('producer:music', {'audio/music/one.ogg': (source, 'runtime', 'full')}, {})
    selected = store.publish({owner: key, 'producer:music': other}, None)
    monkeypatch.setattr(publication, 'store_root', lambda: store.root)
    monkeypatch.setattr(publication, 'source_files', lambda: {})
    monkeypatch.setattr(publication, 'toolchain', lambda: {})
    monkeypatch.setattr(publication, 'discover', lambda: SimpleNamespace(targets={
        'one': SimpleNamespace(name='one', category='props', _actor_metadata={}, _inspection={})}, failures=[], warnings=[]))
    monkeypatch.setattr(publication, 'definition', lambda target: {
        'id': 'target:one', 'target': 'one', 'root': 'sprites', 'required': ['sprites/one.png'],
        'tiers': [], 'repair': 'publish one'})
    monkeypatch.setattr(publication, 'pack_parents', lambda report: {'sprites/unrelated.yaml': 'target:unrelated'})
    selection = store.root / 'published.json'
    before = selection.stat()
    with monkeypatch.context() as context:
        def unavailable_inputs():
            raise OSError('Source inventory unavailable')

        context.setattr(publication, 'source_files', unavailable_inputs)
        assert publication.main(['--target', 'one', '--missing-only', '--json']) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt['units']['target:one']['outcome'] == ('reused' if owner == 'target:one' else 'skipped')
    assert receipt['units']['target:one']['accepted_bundle'] is None
    assert receipt['selection'] == {'cut': 'publish', 'before': selected['generation'], 'after': selected['generation']}
    result = store.selected()
    assert result['generation'] == selected['generation']
    after = selection.stat()
    assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
    assert store.paths()['sprites/one.png'].read_bytes() == b'accepted bytes'
    assert result['bundles'] == {owner: key, 'producer:music': other}
    if owner == 'producer:sprites':
        report = publication.inventory(requested={'one'}, include_atlases=False)
        assert report['units']['target:one']['status']['state'] == 'partial'


def test_missing_only_publication_keeps_a_concurrent_publish(tmp_path):
    from ambition_sprite2d_renderer.publication_receipt import BuildReceipt

    store = Store(tmp_path / 'store')
    source = tmp_path / 'pixels'
    source.write_bytes(b'planned')
    planned = store.accept('target:one', {'sprites/one.png': (source, 'runtime', 'full')}, {})
    base = store.selected()
    source.write_bytes(b'published elsewhere')
    current = store.accept('target:one', {'sprites/one.png': (source, 'runtime', 'full')}, {})
    accepted = store.publish({'target:one': current}, base)
    receipt = BuildReceipt('sprites', ['target:one'], 'only-missing')
    receipt.store = store
    receipt.record('target:one', 'built', bundle=planned)
    result = store.publish({'target:one': planned}, base, only_missing=True, observe=receipt.selected)
    assert result['generation'] == accepted['generation']
    assert store.paths()['sprites/one.png'].read_bytes() == b'published elsewhere'
    later = store.publish({'target:one': planned}, result)
    assert later['generation'] != accepted['generation']
    observed = receipt.describe(None)
    assert observed['selection'] == {'cut': 'publish', 'before': accepted['generation'], 'after': accepted['generation']}
    assert observed['units']['target:one'] == {
        'outcome': 'built', 'accepted_bundle': planned, 'selected_before': current, 'selected_after': current}


def test_missing_only_publication_keeps_files_owned_by_a_collection(tmp_path):
    store = Store(tmp_path / 'store')
    source = tmp_path / 'pixels'
    source.write_bytes(b'pixels')
    collection = store.accept('producer:backgrounds', {'room_dressing/paint.png': (source, 'runtime', 'full')}, {}, roots=['room_dressing'])
    accepted = store.publish({'producer:backgrounds': collection}, None)
    scoped = store.accept('skin:paint', {'room_dressing/paint.png': (source, 'runtime', 'full')}, {}, roots=['room_dressing'])
    assert store.publish({'skin:paint': scoped}, accepted, only_missing=True)['generation'] == accepted['generation']


def test_target_flag_accepts_space_separated_and_repeated_names(monkeypatch):
    """--target takes one or more names: space-separated in one flag, or
    repeated. Both forms flatten to a flat list of names."""
    import ambition_sprite2d_renderer.publication as publication

    captured = {}

    def fake_plan(scope, requested):
        captured["requested"] = list(requested)
        return {"schema": "ambition.art_plan.v1", "scope": scope, "complete": True,
                "warnings": [], "failures": [], "units": {}, "exact": False, "unresolved": []}

    monkeypatch.setattr(publication, "plan", fake_plan)

    assert publication.main(["--plan", "--target", "one", "two"]) == 0
    assert captured["requested"] == ["one", "two"]

    assert publication.main(["--plan", "--target", "one", "--target", "two"]) == 0
    assert captured["requested"] == ["one", "two"]

    assert publication.main(["--plan", "--target", "one"]) == 0
    assert captured["requested"] == ["one"]


def test_offline_collection_preserves_rollback_pins_parents_and_shared_pngs(tmp_path):
    from ambition_sprite2d_renderer.publication_gc import collect

    store = Store(tmp_path / "store")
    rollback = store.publish({"a": bundle(store, tmp_path, "a", b"first")}, None)
    write_json(store.root / ".sync-selections" / (rollback["generation"] + ".json"), rollback)
    parent = bundle(store, tmp_path, "base", b"base")
    pin = bundle(store, tmp_path, "look", b"costume", parents={"base": parent})
    write_json(store.root / "pins.json", {"lineage": [pin]})
    shared = bundle(store, tmp_path, "discard", b"base")
    unused = bundle(store, tmp_path, "old", b"old")
    unlinked = store._png_payload(store.bundle(unused)["files"]["sprites/old.png"]["sha256"])
    alternate = bundle(store, tmp_path, "a", b"second")
    current = bundle(store, tmp_path, "a", b"third")
    store.publish({"a": current}, rollback)

    assert "unused" not in collect(store)["summary"]["bundles"]["counts"]
    report = collect(store, days=0)
    assert {key for key, row in report["bundles"].items() if row["reason"] == "unused"} == {shared, unused}
    assert unlinked.exists()
    collect(store, days=0, apply=True)
    assert not unlinked.exists()
    assert set(store.historical_keys()) == {current, alternate, parent, pin, rollback["bundles"]["a"]}
    assert all(not store.integrity(key) for key in store.historical_keys())

    collect(store, days=0, apply=True, history=False)
    assert set(store.historical_keys()) == {current, parent, pin}
    # A later collection does not look for the bundles of a saved selection.
    assert "unused" not in collect(store, days=0)["summary"]["bundles"]["counts"]


def test_invalid_pin_stops_collection_before_deletion(tmp_path):
    from ambition_sprite2d_renderer.publication_gc import collect

    store = Store(tmp_path / "store")
    store.publish({"a": bundle(store, tmp_path, "a")}, None)
    unused = bundle(store, tmp_path, "other")
    write_json(store.root / "pins.json", {"missing": ["0" * 64]})
    with pytest.raises(ValueError, match="Missing"):
        collect(store, days=0, apply=True)
    assert unused in store.historical_keys()
