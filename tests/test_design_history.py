"""The design-history viewer is walled off from the renderer, and its inputs parse.

These tests need no history store: they read `design_history/lineages.yaml` and
the package's own sources. What they protect is the wall (nothing in the
renderer imports the viewer, the viewer is not packaged) and the shape of the
curated eras, so a typo cannot silently become an empty sheet.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml
import pytest

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / "design_history"


def _lineages() -> dict:
    return yaml.safe_load((HISTORY / "lineages.yaml").read_text())["lineages"]


def test_every_lineage_names_ids_and_every_era_is_one_commit_and_a_label():
    for name, spec in _lineages().items():
        assert spec.get("ids"), f"{name} names no target ids"
        for era in spec.get("eras") or []:
            assert re.fullmatch(r"[0-9a-f]{7,40}", str(era["commit"])), (name, era)
            assert era.get("label"), (name, era)


def test_no_lineage_lists_one_commit_twice_for_the_same_id():
    # An abbreviation and the full id are the same commit, so compare by prefix.
    for name, spec in _lineages().items():
        seen: list[tuple[str, object]] = []
        for era in spec.get("eras") or []:
            commit, ident = str(era["commit"]), era.get("id")
            for other, other_id in seen:
                assert not (
                    ident == other_id and (commit.startswith(other) or other.startswith(commit))
                ), f"{name} repeats {commit} ({other})"
            seen.append((commit, ident))


def test_the_renderer_does_not_import_the_viewer_and_the_package_does_not_ship_it():
    for source in (ROOT / "ambition_sprite2d_renderer").rglob("*.py"):
        assert "design_history" not in source.read_text(), source
    assert "design_history" not in (ROOT / "pyproject.toml").read_text()


def test_skin_cost_uses_selected_runtime_tiers(tmp_path, monkeypatch):
    from ambition_sprite2d_renderer.publication_store import Store
    from design_history.census import published_runtime, skin_cost

    store = Store(tmp_path / 'art')
    monkeypatch.setenv('AMBITION_ART_STORE', str(store.root))
    art = tmp_path / 'art.bin'
    art.write_bytes(b'pixels')
    target = store.accept('target:duelist', {
        'sprites/full/duelist.png': (art, 'runtime', 'full'),
        'sprites/half/duelist.png': (art, 'runtime', 'half'),
        'review/duelist.png': (art, 'review', 'full'),
    }, {})
    pack = store.accept('atlas:shared', {'sprite_packs/shared.png': (art, 'runtime', 'full')}, {})
    selected = store.publish({'target:duelist': target, 'atlas:shared': pack}, None)
    lineages = {'ninja': {'ids': ['duelist', 'missing']}}

    report = skin_cost(lineages, {'duelist', 'missing'}, published_runtime())

    assert report['publication'] == selected['generation']
    assert report['targets_measured'] == 1
    assert report['targets_eligible'] == 2
    assert report['per_target'] == {'duelist': {'sprites/full': 6, 'sprites/half': 6, 'sprites/quarter': 0, 'sprites/potato': 0}}
    assert report['bytes_all_tiers']['sum'] == 12


def test_a_trailer_outranks_a_mention_and_a_human_author_names_no_model():
    import importlib

    attribution = importlib.import_module("design_history.attribution")
    store = importlib.import_module("design_history.store")
    make = lambda author, subject, body="": store.Commit("a" * 40, "R1", "2026-01-01T00:00:00+00:00", author, subject, body)

    declared = attribution.attribute(
        make("agent", "GPT-5.5 plan", "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"), {}
    )
    assert (declared.basis, declared.models) == ("declared", ("Claude Opus 5.5",))
    mentioned = attribution.attribute(make("agent", "Big GPT 5.6 Alice improvement"), {})
    assert mentioned.basis == "message"
    # Jon's rule: no model signed it, so GPT.
    human = attribution.attribute(make("joncrall", "tune a hurtbox"), {})
    assert (human.basis, human.models) == ("unsigned", ("GPT",))
    unsigned = attribution.attribute(make("agent (main)", "Add rigged companion dog"), {})
    assert (unsigned.basis, unsigned.models) == ("unsigned", ("GPT",))
    measured = attribution.attribute(make("agent", "x"), {"a" * 40: [{"m": ["claude-opus-5-5"]}]})
    assert (measured.basis, measured.models) == ("measured", ("Claude Opus 5.5",))


def _modules():
    import importlib

    return (
        importlib.import_module("design_history.attribution"),
        importlib.import_module("design_history.store"),
    )


def _commit(store, author, subject, body="", date="2026-01-01T00:00:00+00:00"):
    return store.Commit("a" * 40, "R1", date, author, subject, body)


def test_a_message_naming_a_model_outranks_a_human_author():
    """The ORDER, not just the presence: Jon's account committed a redraw whose
    subject names GPT-5.6, and that is a model mention, not "no model named"."""
    attribution, store = _modules()
    got = attribution.attribute(_commit(store, "joncrall", "Big GPT 5.6 Alice improvement"), {})
    assert got.basis == "message", got
    assert got.models and "GPT" in got.models[0].upper()


def test_an_epoch_import_does_not_credit_the_copy_as_original_art():
    attribution, store = _modules()
    commit = _commit(store, "joncrall", "Start git epoch 1", f"Git-Epoch-Predecessor: {'a' * 40}")
    got = attribution.attribute(commit, {})
    assert (got.basis, got.models) == ("unknown", ())


def test_the_ledger_outranks_a_trailer_and_a_trailer_outranks_the_ledgers_absence():
    attribution, store = _modules()
    trailer = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
    ledger = {"a" * 40: [{"m": ["gpt-5.5"]}]}
    got = attribution.attribute(_commit(store, "agent", "x", trailer), ledger)
    assert (got.basis, got.models) == ("measured", ("GPT-5.5",)), got
    got = attribution.attribute(_commit(store, "agent", "x", trailer), {})
    assert (got.basis, got.models) == ("declared", ("Claude Opus 5.5",)), got


def test_trailers_are_read_the_way_git_writes_them():
    attribution, store = _modules()
    body = "\n".join([
        "Co-Authored-By: Claude Opus 5.5",                       # no email
        "co-authored-by: claude opus 5.5 <a@b>",                 # case: the same model
        "Co-Authored-By: Claude Opus 4.8 [1M] <a@b>",            # window is not a model
        "Co-Authored-By: Claude Sonnet 4.6 (1M context) <a@b>",
        "Co-Authored-By: Jane Doe <jane@example.com>",           # a human is no model
    ])
    got = attribution.attribute(_commit(store, "agent", "x", body), {})
    assert got.basis == "declared"
    assert got.models == ("Claude Opus 5.5", "Claude Opus 4.8", "Claude Sonnet 4.6"), got.models
    only_human = attribution.attribute(
        _commit(store, "agent", "x", "Co-Authored-By: Jane Doe <jane@example.com>"), {}
    )
    assert only_human.basis == "unsigned", only_human
    stranger = attribution.attribute(_commit(store, "someone", "x"), {})
    assert stranger.basis == "unknown", stranger


def test_commits_sort_by_their_instant_not_by_their_date_text():
    """`%aI` carries the author's own offset: 20:00-04:00 is midnight UTC, AFTER
    23:00+00:00 on the same calendar day, though its text sorts before."""
    _, store = _modules()
    earlier = _commit(store, "agent", "x", date="2026-01-01T23:00:00+00:00")
    later = _commit(store, "agent", "y", date="2026-01-01T20:00:00-04:00")
    assert later.date < earlier.date, "the premise: the strings sort the wrong way round"
    assert sorted([later, earlier], key=lambda c: c.instant) == [earlier, later]
    # And the survey sorts by it: a sort key of the raw text is how 15 of 343
    # positions in the renderer's history came out of order.
    survey = (HISTORY / "survey.py").read_text()
    assert "key=lambda row: row[0].instant" in survey and "key=lambda c: c.commit.instant" in survey
    assert not re.search(r"key=lambda [^:]+:\s*[^,)]*\.date\b", survey)


def test_the_scratch_root_is_found_however_deep_the_png_sits():
    import importlib
    import tempfile

    stills = importlib.import_module("design_history.stills")
    root = Path(tempfile.mkdtemp(prefix="dh-pick-"))
    try:
        nested = root / "a" / "b" / "x.png"
        nested.parent.mkdir(parents=True)
        nested.write_bytes(b"")
        assert stills.scratch_root(nested) == root
        assert stills.scratch_root(root / "flat.png") == root
    finally:
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def test_archive_config_previews_the_first_authored_row_when_idle_is_absent(tmp_path):
    import sys
    from PIL import Image
    from design_history.stills import _rung_config

    package = tmp_path / "proc2d_character_lab"
    configs = package / "configs"
    configs.mkdir(parents=True)
    (configs / "boss.yaml").write_text("animations: [rest, hit]\n")
    (package / "__main__.py").write_text(
        "import sys\n"
        "from PIL import Image\n"
        "args = sys.argv[1:]\n"
        "if args[0] != 'single' or args[3:] != ['--animation', 'rest', '--frame-index', '0']:\n"
        "    sys.exit(1)\n"
        "Image.new('RGBA', (4, 5), (90, 4, 21, 255)).save(args[2])\n"
    )
    out = tmp_path / "preview"
    out.mkdir()

    assert _rung_config(sys.executable, tmp_path, "boss", out) == ""
    with Image.open(out / "boss.png") as preview:
        assert preview.size == (4, 5)


def test_frame_pick_replays_parts_and_reports_missing_animation(tmp_path, monkeypatch):
    import sys
    from PIL import Image
    from ambition_sprite2d_renderer.authoring.part_flipbook import PartDraw, PartFlipbook, PartRaster
    from design_history import stills
    from shutil import rmtree

    root = tmp_path / "history"
    package = root / "ambition_sprite2d_renderer"
    package.mkdir(parents=True)
    (package / "__init__.py").touch()
    (package / "probe.py").touch()

    def outputs(_python, _root, _target, out):
        (out / "probe_spritesheet.ron").write_text('''(
            frame_width: 10, frame_height: 8, drawn_from_parts: true,
            rows: [(animation: "attack", frame_count: 1, duration_ms: 100)],
        )''')
        part = PartRaster("marker", Image.new("RGBA", (3, 2), "red"), (0., 0.))
        PartFlipbook("probe", (10, 8), (4., 7.), [part],
                     {"attack": (.1, [[PartDraw(0, (0., -2.))]])}).write(out)
        Image.new("RGBA", (10, 8), "blue").save(out / "probe_canonical.png")
        return ""

    def canonical(_python, _root, _target, _out):
        pytest.fail("An explicit frame pick used the canonical renderer")

    monkeypatch.setattr(stills, "_outputs_of", outputs)
    monkeypatch.setattr(stills, "RUNGS", (canonical,))
    png, target, failure = stills.render_still(sys.executable, root, ["probe"], "frame:attack")
    try:
        assert png and target == "probe" and not failure
        with Image.open(png) as frame:
            assert frame.getbbox() == (4, 5, 7, 7)
            assert frame.getpixel((4, 5)) == (255, 0, 0, 255)
    finally:
        if png:
            rmtree(stills.scratch_root(png))
    assert stills.render_still(sys.executable, root, ["probe"], "frame:idle") == (
        None, None, "probe/frame:idle: No animation named idle in probe",
    )


def test_frame_pick_uses_the_packed_page_and_logical_offset(tmp_path):
    from PIL import Image
    from design_history.stills import _first_frame

    Image.new("RGBA", (8, 8), "blue").save(tmp_path / "probe_spritesheet.png")
    Image.new("RGBA", (8, 8), "red").save(tmp_path / "probe_spritesheet.1.png")
    (tmp_path / "probe_spritesheet.ron").write_text('''(
        frame_width: 10, frame_height: 9,
        rows: [(animation: "attack", frame_count: 1, duration_ms: 100,
            rects: [(x: 1, y: 2, w: 3, h: 4, off: (2, 3), page: 1)])],
    )''')
    png, failure = _first_frame(tmp_path, "probe", "attack")
    assert png and not failure
    with Image.open(png) as frame:
        assert frame.size == (10, 9)
        assert frame.getbbox() == (2, 3, 5, 7)
        assert frame.getpixel((2, 3)) == (255, 0, 0, 255)

    duplicate = tmp_path / "other"
    duplicate.mkdir()
    manifest = tmp_path / "probe_spritesheet.ron"
    (duplicate / manifest.name).write_text(manifest.read_text())
    assert _first_frame(tmp_path, "probe", "attack") == (
        None, "Cannot read sheet probe: multiple sheet records for probe",
    )


def test_frame_prepare_ignores_legacy_cache_and_preview_labels_it(tmp_path):
    from design_history.stills import cached_reference, cached_still, still_key

    sha = "abcdef123456" * 3
    pick = "frame:idle@probe"
    directory = tmp_path / "stills"
    directory.mkdir()
    legacy = directory / "abcdef123456-probe-frame_idle_at_probe.png"
    legacy.touch()
    assert cached_still(tmp_path, sha, ["probe"], pick) is None
    assert cached_reference(tmp_path, sha, ["probe"], pick) == (legacy, {"state": "legacy-frame"})
    exact = directory / (still_key(sha, ["probe"], pick) + ".png")
    exact.touch()
    assert cached_reference(tmp_path, sha, ["probe"], pick) == (exact, {"state": "cached"})


def test_frame_pick_reads_the_legacy_boss_grid(tmp_path):
    from PIL import Image
    from design_history.stills import _first_frame

    grid = Image.new("RGBA", (4, 6), "blue")
    grid.paste("red", (0, 3, 4, 6))
    grid.save(tmp_path / "probe_spritesheet.png")
    (tmp_path / "probe_spritesheet_manifest.json").write_text(json.dumps({
        "frame_size": [4, 3],
        "rows": [
            {"name": "rest", "row": 0, "frames": 1, "duration_ms": 120},
            {"name": "attack", "row": 1, "frames": 1, "duration_ms": 100},
        ],
    }))
    png, failure = _first_frame(tmp_path, "probe", "attack")
    assert png and not failure
    with Image.open(png) as frame:
        assert frame.size == (4, 3)
        assert frame.getpixel((0, 0)) == (255, 0, 0, 255)


def test_frame_pick_reads_the_legacy_yaml_frame_rectangle(tmp_path):
    from PIL import Image
    from design_history.stills import _first_frame

    sheet = Image.new("RGBA", (9, 6), "blue")
    sheet.paste("red", (5, 1, 9, 4))
    sheet.save(tmp_path / "probe_spritesheet.png")
    (tmp_path / "probe_spritesheet.yaml").write_text("""
frame_width: 4
frame_height: 3
animation_order: [idle]
animations:
  idle:
    duration_ms: 120
    frames: [{x: 5, y: 1, w: 4, h: 3}]
""")
    png, failure = _first_frame(tmp_path, "probe", "idle")
    assert png and not failure
    with Image.open(png) as frame:
        assert frame.size == (4, 3)
        assert frame.getextrema() == ((255, 255), (0, 0), (0, 0), (255, 255))


# ---- trailers: one spelling per model ------------------------------------------------


def test_trailer_spellings_name_one_model_each():
    attribution, store = _modules()
    body = "\n".join([
        "Co-authored-by: OpenAI GPT-5.6 Thinking <noreply@openai.com>",
        "Co-authored-by: GPT-5.6 Thinking [noreply@openai.com](mailto:noreply@openai.com)",
        "Co-Authored-By: Claude Opus 5 (claude-opus-5)",
        "Co-authored-by: qwen3.8-27b (LiteLLM) <noreply@litellm.ai>",
    ])
    got = attribution.attribute(_commit(store, "agent", "x", body), {})
    assert got.models == ("GPT-5.6 Thinking", "Claude Opus 5", "qwen3.8-27b (LiteLLM)"), got.models
    mentioned = attribution.attribute(_commit(store, "joncrall", "Big GPT 5.6 Alice improvement"), {})
    assert mentioned.models == ("GPT-5.6",), mentioned.models
    # The ledger's placeholder is not a model.
    ledger = {"a" * 40: [{"m": ["<synthetic>", "claude-opus-5"]}]}
    assert attribution.attribute(_commit(store, "agent", "x"), ledger).models == ("Claude Opus 5",)


def test_client_trailers_keep_the_declared_model_and_configuration():
    from design_history import models

    attribution, store = _modules()
    manticore = _commit(store, "joncrall", "Add articulated manticore",
                        "Co-authored-by: ChatGPT (GPT-6.2) <noreply@openai.com>")
    timeline = models.measure([manticore], {})
    got = attribution.attribute(manticore, {}, timeline)
    assert (got.basis, got.models, got.note) == ("declared", ("GPT-6.2",), "")
    assert timeline.resolve("GPT", manticore.date) == ("GPT-6.2", True)

    body = "\n".join([
        "Co-authored-by: ChatGPT (GPT-6.2 Sol) <noreply@openai.com>",
        "Co-authored-by: Codex (gpt-6.2-sol) <noreply@openai.com>",
        "Co-authored-by: ChatGPT (GPT-6.1-Sol high) <chatgpt@openai.com>",
        "Co-authored-by: OpenAI Codex (GPT-6; exact variant undetermined) <codex@openai.com>",
    ])
    got = attribution.attribute(_commit(store, "agent", "x", body), {}, timeline)
    assert got.basis == "declared"
    assert got.models == ("GPT-6.2 Sol", "GPT-6.1 Sol high", "GPT-6; exact variant undetermined")
    assert got.note == ""


# ---- generator authorship across the two imports ---------------------------------------


def _git(repo, *args, env=None):
    import os
    import subprocess

    full = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null", **(env or {}))
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=full).stdout.strip()


def _commit_files(repo, files: dict, author: str, message: str, date: str, *, orphan: str | None = None) -> str:
    import shutil

    if orphan:
        _git(repo, "checkout", "-q", "--orphan", orphan)
        _git(repo, "rm", "-rq", "--cached", "--ignore-unmatch", ".")
        for child in repo.iterdir():
            if child.name != ".git":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    _git(repo, "add", "-A")
    env = {"GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": "a@b", "GIT_COMMITTER_NAME": author,
           "GIT_COMMITTER_EMAIL": "a@b", "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
    _git(repo, "commit", "-q", "-m", message, env=env)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture(scope="module")
def history_store(tmp_path_factory):
    """Three stretches as in the real history: the renderer as a subdirectory
    of the main repository (A0), its own repository (R0, whose first commit is
    a copy), and the active repository (R1, whose first commit is a copy)."""
    repo = tmp_path_factory.mktemp("store")
    _git(repo, "init", "-q", "-b", "a0")
    foo = "ambition_sprite2d_renderer/targets/characters/foo.py"
    a0 = "tools/ambition_sprite2d_renderer/"
    _commit_files(repo, {a0 + foo: "one\ntwo\n"}, "agent", "Foo\n\nCo-Authored-By: Claude Opus 4.7 <x@y>", "2026-05-01T00:00:00+00:00")
    _git(repo, "update-ref", "refs/epochs/ambition/000/heads/main", "HEAD")
    # R0 starts with the repository host's LICENSE commit; the import is the next one.
    _commit_files(repo, {"LICENSE": "license\n"}, "Jon Crall", "Initial commit", "2026-06-25T00:00:00+00:00", orphan="r0")
    _commit_files(repo, {foo: "one\ntwo\n"}, "joncrall", "Initial commit", "2026-06-25T01:00:00+00:00")
    predecessor = _commit_files(repo, {foo: "one\ntwo\nthree\n"}, "agent", "Three\n\nCo-authored-by: GPT-6 <x@y>", "2026-07-01T00:00:00+00:00")
    _commit_files(repo, {foo: "one\ntwo\n"}, "agent", "Remove line", "2026-07-02T00:00:00+00:00")
    _commit_files(repo, {foo: "one\ntwo\nthree\n"}, "agent", "Restore line\n\nCo-authored-by: Claude Opus 5.5 <x@y>", "2026-07-03T00:00:00+00:00")
    _git(repo, "update-ref", "refs/epochs/ambition_sprite2d_renderer/000/heads/main", "HEAD")
    # The import adds a line that no earlier commit has: its author is unknown.
    _commit_files(repo, {foo: "one\ntwo\nthree\nimported\n"}, "joncrall",
                  f"Start git epoch 1\n\nGit-Epoch-Predecessor: {predecessor}",
                  "2026-09-06T00:00:00+00:00", orphan="r1")
    files = {
        foo: "one\ntwo\nthree\nimported\nfour\n",
        "ambition_sprite2d_renderer/data/characters/foo/foo.svg": "<svg>\n</svg>\n",
        "ambition_sprite2d_renderer/targets/characters/foo_v2.py": "v2\n",
        "ambition_sprite2d_renderer/targets/characters/_foo_v2_gear.py": "gear\n",
        "ambition_sprite2d_renderer/targets/characters/foo_family.py": "family\n",
        "ambition_sprite2d_renderer/targets/characters/_duo.py": "shared\n",
        "tests/test_foo.py": "test\n",
    }
    head = _commit_files(repo, files, "agent", "Four\n\nCo-Authored-By: Claude Opus 5.5 <x@y>", "2026-10-01T00:00:00+00:00")
    _git(repo, "update-ref", "refs/active/ambition_sprite2d_renderer/main", "HEAD")
    return repo, head


def test_a_line_is_followed_through_both_imports_to_the_commit_that_wrote_it(history_store, tmp_path):
    import importlib

    authorship = importlib.import_module("design_history.authorship")
    repo, head = history_store
    blamer = authorship.Blamer(repo, tmp_path)
    who = blamer.authorship(head, ["ambition_sprite2d_renderer/targets/characters/foo.py"])
    got = {s.who: s.lines for s in who.shares}
    assert got == {"Claude Opus 4.7": 2, "GPT-6": 1, "unknown": 1, "Claude Opus 5.5": 1}, got
    assert who.parts["art"] == [] and who.lines == 5
    # A second Blamer reads the cache and agrees.
    again = authorship.Blamer(repo, tmp_path).authorship(head, ["ambition_sprite2d_renderer/targets/characters/foo.py"])
    assert {s.who: s.lines for s in again.shares} == got


def test_the_files_of_a_target_are_found_by_name_not_by_a_longer_target(history_store):
    import importlib

    authorship = importlib.import_module("design_history.authorship")
    repo, head = history_store
    files, how = authorship.generator_files(repo, head, "", "foo", aliases=[], others={"foo", "foo_v2", "foo_family"}, patterns=["_duo"])
    assert how == "named"
    assert sorted(files) == [
        "ambition_sprite2d_renderer/data/characters/foo/foo.svg",
        "ambition_sprite2d_renderer/targets/characters/_duo.py",
        "ambition_sprite2d_renderer/targets/characters/foo.py",
    ], files
    v2, _ = authorship.generator_files(repo, head, "", "foo_v2", aliases=[], others={"foo", "foo_v2"})
    assert sorted(v2) == ["ambition_sprite2d_renderer/targets/characters/_foo_v2_gear.py",
                          "ambition_sprite2d_renderer/targets/characters/foo_v2.py"], v2
    # A variant takes its family's module as a helper; a generation does not.
    variant, how = authorship.generator_files(repo, head, "", "foo_family_red", aliases=[], others={"foo_family"}, patterns=["foo_family"])
    assert (variant, how) == (["ambition_sprite2d_renderer/targets/characters/foo_family.py"], "helper")
    v3, how = authorship.generator_files(repo, head, "", "foo_v3", aliases=[], others={"foo"}, patterns=["foo"])
    assert "ambition_sprite2d_renderer/targets/characters/foo.py" not in v3


def test_first_sprite_credit_is_separate_from_a_later_era(history_store):
    import importlib

    view = importlib.import_module("design_history.view")
    repo, head = history_store
    original = _git(repo, "rev-parse", "refs/epochs/ambition/000/heads/main")
    spec = {"art_origin": original, "eras": [{"commit": head, "label": "Redraw"}]}
    lineage = view.lineage_view("foo", spec, store=repo, cache=None, blamer=None,
                                current=set(), include_attribution=False)
    assert lineage["art_origin"]["date"] == "2026-05-01T00:00:00+00:00"
    assert lineage["art_origin"]["pin"]["label"] == "Claude Opus 4.7 (declared)"
    assert lineage["eras"][0]["date"] == "2026-10-01T00:00:00+00:00"
    assert "pin" not in lineage["eras"][0]


# ---- from a character to its lineage ------------------------------------------------


def test_a_catalog_row_a_look_and_a_boss_key_each_find_their_lineage(tmp_path):
    import importlib

    characters = importlib.import_module("design_history.characters")
    data = tmp_path / "game" / "demo" / "assets" / "data"
    data.mkdir(parents=True)
    (data / "character_catalog.ron").write_text("""(
    brain_presets: {
        "idle": (
            manifest: "sprites/not_a_row_spritesheet.ron",
        ),
    },
    characters: {
        "npc_foo": (
            sprite: Some((manifest: "sprites/foo_v2_spritesheet.ron")),
        ),
        "npc_foo_armored": (
            form_of: Some("npc_foo"),
        ),
    },
)
""")
    (tmp_path / "game" / "ambition_content" / "assets" / "data").mkdir(parents=True)
    (tmp_path / "game" / "ambition_content" / "assets" / "data" / "boss_art_keys.ron").write_text(
        '(\n    sprite_filenames: {\n        "big_foo": "foo_v2_spritesheet.png",\n    },\n)\n'
    )
    # The base target is the lineage's `ids`; its v2 is named by the era that is its look.
    lineages = {"foo": {"ids": ["foo"], "eras": [{"commit": "aaaaaaa", "label": "x", "id": "foo_v2"}]}}
    join = characters.join(lineages, tmp_path)
    assert [lineage for lineage, _ in join.find("foo_v2")] == ["foo"]
    assert set(join.rows) == {"npc_foo", "npc_foo_armored", "boss:big_foo"}
    assert [lineage for lineage, _ in join.find("npc_foo")] == ["foo"]
    assert [lineage for lineage, _ in join.find("npc_foo_armored")] == ["foo"]
    assert [lineage for lineage, _ in join.find("boss:big_foo")] == ["foo"]
    assert [lineage for lineage, _ in join.find("foo")] == ["foo"]
    assert join.find("npc_bar") == []
    assert characters.versioned_pairs({"foo", "foo_v2", "foo_v3", "bar_v2"}) == [("foo_v2", "foo"), ("foo_v3", "foo_v2")]


# ---- the census guard ------------------------------------------------------------------


def test_every_committed_versioned_target_is_in_one_lineage_with_the_target_it_redraws():
    """A `<base>_vN` target published beside `<base>` is a generation of the
    same character, so one lineage names both. A target that is still
    untracked (being drawn) is reported by the census and not held here."""
    import importlib
    import sys

    census = importlib.import_module("design_history.census")
    characters = importlib.import_module("design_history.characters")
    targets = census.registry(sys.executable)
    cov = census.coverage(_lineages(), targets, characters.repo_root())
    gaps = [g for g in cov["versioned_gaps"] if not g["in_progress"]]
    assert gaps == [], gaps


def test_a_model_named_without_its_version_takes_the_newest_on_its_date():
    """Jon's rule: the version is the newest of the family on the commit's
    date. A version is known once a ledger row or a trailer signs with it; a
    mention dates it earlier but never makes one up (a typo "GPT56")."""
    import importlib

    attribution, store = _modules()
    models = importlib.import_module("design_history.models")
    sign = lambda date, body, subject="x", author="agent": store.Commit("b" * 40, "", date, author, subject, body)
    timeline = models.measure([
        sign("2026-05-19T00:00:00+00:00", "", "plan the GPT-5.5 port"),
        sign("2026-08-03T00:00:00+00:00", "Co-Authored-By: GPT-5.5 <x@y>"),
        sign("2026-07-10T00:00:00+00:00", "Co-Authored-By: GPT-5.6 Thinking <x@y>"),
        sign("2026-07-19T00:00:00+00:00", "", "GPT56 notes"),
        sign("2026-07-24T00:00:00+00:00", "Co-Authored-By: Claude Opus 5 <x@y>"),
    ], {})
    assert timeline.resolve("GPT", "2026-05-25") == ("GPT-5.5", True)
    assert timeline.resolve("GPT", "2026-10-01") == ("GPT-5.6", True)
    assert timeline.resolve("Codex", "2026-07-12") == ("GPT-5.6", True)
    assert timeline.resolve("GPT", "2026-05-01") == ("GPT before 5.5", True)
    assert timeline.resolve("Claude Code", "2026-09-01") == ("Claude Opus 5", True)
    assert timeline.resolve("GPT-6 Astra", "2026-09-05") == ("GPT-6 Astra", False)
    assert timeline.resolve("Jane Doe", "2026-09-05") == ("Jane Doe", False)
    unsigned = attribution.attribute(_commit(store, "joncrall", "tune", date="2026-07-12T00:00:00+00:00"), {}, timeline)
    assert (unsigned.models, unsigned.basis) == (("GPT-5.6",), "unsigned"), unsigned
    assert "2026-07-12" in unsigned.note


def test_a_curated_author_outranks_the_commit_for_its_files_only(history_store, tmp_path, monkeypatch):
    """`authors.yaml` says who drew a file's lines at a commit (Jon's drawing
    committed by an agent session). It covers the files it names, nothing else."""
    import importlib

    attribution = importlib.import_module("design_history.attribution")
    authorship = importlib.import_module("design_history.authorship")
    repo, head = history_store
    foo = "ambition_sprite2d_renderer/targets/characters/foo.py"
    gpt = _git(repo, "log", "--format=%H", "--grep=^Three", "refs/epochs/ambition_sprite2d_renderer/000/heads/main")
    authors = tmp_path / "authors.yaml"
    authors.write_text(f"authors:\n  - commit: {gpt}\n    paths: [{foo}]\n    who: A Person\n    note: they said so\n")
    monkeypatch.setattr(attribution, "AUTHORS", authors)
    blamer = authorship.Blamer(repo, tmp_path / "cache")
    got = {s.who: (s.lines, s.kind) for s in blamer.authorship(head, [foo]).shares}
    assert got["A Person"] == (1, "curated") and "GPT-6" not in got, got
    svg = "ambition_sprite2d_renderer/data/characters/foo/foo.svg"
    assert "A Person" not in {s.who for s in blamer.authorship(head, [svg]).shares}


def test_a_holistic_look_ends_a_burst_and_a_later_redraw_of_it_keeps_its_author(tmp_path):
    """Patches within hours are one burst: its last variation is the look. A
    look that the next commit redraws completely is a look too (Alice's white
    coat). A later burst that draws almost the same look (a refactor) is not."""
    import importlib

    from PIL import Image, ImageDraw

    variations = importlib.import_module("design_history.variations")

    def still(name, color, nub=False):
        image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((16, 8, 48, 60), fill=color)
        if nub:
            draw.point((17, 9), fill=(0, 0, 0, 255))
        path = tmp_path / f"{name}.png"
        image.save(path)
        return path

    def v(name, date, path):
        return variations.Variation(name, date, "R1", "foo", name, path)

    found = [
        v("a1", "2026-05-21T00:00:00+00:00", still("a1", (200, 30, 30, 255))),
        v("a2", "2026-05-21T02:00:00+00:00", still("a2", (210, 30, 30, 255))),   # same burst: a patch
        v("b", "2026-07-12T00:00:00+00:00", still("b", (30, 30, 200, 255))),     # a new look
        v("w", "2026-09-05T13:48:00+00:00", still("w", (240, 240, 240, 255))),   # a look redrawn ten minutes later
        v("t", "2026-09-05T13:58:00+00:00", still("t", (30, 160, 160, 255))),
        v("t2", "2026-10-03T00:00:00+00:00", still("t2", (30, 160, 160, 255), nub=True)),  # a refactor of it
    ]
    variations.classify(found)
    assert [x.commit for x in found if x.burst_end] == ["a2", "b", "t", "t2"]
    assert [x.commit for x in found if x.holistic] == ["a2", "b", "w", "t"]
    assert found[5].change is not None and found[5].change < variations.SAME_LOOK


def test_a_config_brings_the_generator_it_runs_but_not_other_characters(tmp_path):
    """`configs/review/alice.yaml` says `target: toon`: the toon rig drew her,
    so its modules count, but another character's preset does not."""
    import importlib

    authorship = importlib.import_module("design_history.authorship")
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    pkg = "ambition_sprite2d_renderer/"
    sha = _commit_files(repo, {
        pkg + "configs/review/foo.yaml": "target: toon\nname: Foo\n",
        pkg + "targets/toon_side.py": "rig\n",
        pkg + "targets/_toon_presets/bar.py": "bar\n",
        pkg + "targets/robot.py": "robot\n",
    }, "agent", "x", "2026-05-21T00:00:00+00:00")
    files, how = authorship.generator_files(repo, sha, "", "foo", aliases=[], others={"foo", "bar", "robot"})
    assert how == "named"
    assert sorted(files) == [pkg + "configs/review/foo.yaml", pkg + "targets/toon_side.py"], files


def test_a_curated_file_is_the_persons_whole_whoever_rewrote_its_lines(history_store, tmp_path, monkeypatch):
    """`commit: "*"`: every line of the file is the person's (a session that
    rigs or reformats a drawing changes its lines, not who drew it)."""
    import importlib

    attribution = importlib.import_module("design_history.attribution")
    authorship = importlib.import_module("design_history.authorship")
    repo, head = history_store
    foo = "ambition_sprite2d_renderer/targets/characters/foo.py"
    authors = tmp_path / "authors.yaml"
    authors.write_text(f'authors:\n  - commit: "*"\n    paths: [{foo}]\n    who: A Person\n')
    monkeypatch.setattr(attribution, "AUTHORS", authors)
    got = {s.who: s.lines for s in authorship.Blamer(repo, tmp_path / "cache").authorship(head, [foo]).shares}
    assert got == {"A Person": 5}, got
