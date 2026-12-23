"""Art drawn on one machine is used on another."""
import json
import subprocess
import sys
from pathlib import Path

from ambition_sprite2d_renderer import publication
from ambition_sprite2d_renderer.authoring import texel_density
from ambition_sprite2d_renderer.build_selection import BuildMode
from ambition_sprite2d_renderer.publication_store import Store

ROOT = Path(__file__).resolve().parents[1]


def imported(tmp_path, own_change=()):
    """A store with one unselected bundle for each of eight characters. All read
    `packer.py`, which changed since; `own_change` names those whose own file did."""
    store, keys = Store(tmp_path / "store"), {}
    (tmp_path / "packer.py").write_text("new")
    sources = {"packer.py": tmp_path / "packer.py"}
    names = [f"hero{n}x" for n in range(8)]
    for name in names:
        own = tmp_path / f"{name}.yaml"
        own.write_text(name)
        sources[own.name] = own
        sha = publication.digest(own)
        if name in own_change:
            own.write_text("edited")
        payload = tmp_path / "payload"
        payload.write_text(name)
        keys["target:" + name] = store.accept("target:" + name, {f"sprites/{name}.png": (payload, "runtime", "full")}, {
            "inputs": {own.name: sha, "packer.py": "0" * 64}, "listings": {}, "toolchain": {}, "quality": True})
    return store, names, keys, sources


def choose(store, names, sources, mode):
    return publication.select_reusable(store, store.selected(), names, sources, {}, None, mode)


def test_loose_uses_imported_art_when_nothing_is_selected(tmp_path):
    store, names, keys, sources = imported(tmp_path, own_change=("hero3x",))
    reused, pending, loose, stats = choose(store, names, sources, BuildMode.LOOSE)
    assert pending == ["hero3x"], "its own file changed"
    assert reused == {unit: key for unit, key in keys.items() if unit != "target:hero3x"}
    assert loose == stats["history_reused"] == 7
    assert not choose(store, names, sources, BuildMode.DEFAULT)[0], "a strict build draws them again"


def test_only_the_fonts_that_a_render_used_count():
    chain = {"python": "3", "fonts": {"/usr/a/Used.ttf": "u1", "/usr/a/Other.ttf": "o1"}}
    recipe = {"toolchain": chain, "fonts": {"Used.ttf": "u1", "Missing.ttf": None}}
    there = {"python": "3", "fonts": {"/opt/b/Used.ttf": "u1", "/opt/b/More.ttf": "m1"}}
    assert not publication.toolchain_changed(recipe, there)
    assert publication.toolchain_changed({"toolchain": chain}, there), "an older recipe does not say"
    for fonts in ({"/x/Used.ttf": "u2"}, {}, {"/x/Used.ttf": "u1", "/x/Missing.ttf": "m"}):
        assert publication.toolchain_changed(recipe, {**there, "fonts": fonts})
    assert publication.toolchain_changed(recipe, {**there, "python": "4"})


def test_a_recipe_keeps_the_height_and_not_the_catalog(monkeypatch):
    recipe = {"toolchain": {}, "listings": {}, "inputs": {}, "facts": {texel_density.HEIGHT_FACT + "hero": 48.0}}
    monkeypatch.setattr(texel_density, "catalog_heights", lambda: {"hero": 48.0, "other": 9})
    assert publication.recipe_state(recipe, {}, {}) == ("current", [])
    monkeypatch.setattr(texel_density, "catalog_heights", lambda: {"hero": 50.0})
    state, reasons = publication.recipe_state(recipe, {}, {})
    assert state == "stale" and publication.stale_scope(reasons) == "direct"


def observe(tmp_path, body):
    code = f"""
import json, sys
from pathlib import Path
from ambition_sprite2d_renderer import read_record
root = Path({str(tmp_path)!r})
read_record.start(root, [])
{body}
print(json.dumps([read_record.fonts(), read_record.facts(), [Path(p).name for p in read_record.recorded()]]))
"""
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(done.stdout.splitlines()[-1])


def test_a_worker_records_fonts_and_facts(tmp_path):
    (tmp_path / "catalog.ron").write_text("48")
    fonts, facts, files = observe(tmp_path, """
from PIL import ImageFont
try: ImageFont.truetype("NoSuchFont.ttf", 9)
except OSError: pass
import resvg_py
resvg_py.svg_to_bytes(svg_string='<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"/>')
read_record.fact("height", lambda: (root / "catalog.ron").read_text())
""")
    assert fonts == {"NoSuchFont.ttf": None}
    assert facts == {"height": "48"} and files == []


def test_the_recorded_renderer_still_draws_svg_parts(tmp_path):
    fonts, *_ = observe(tmp_path, """
from ambition_sprite2d_renderer.authoring.svg_parts import _svg_to_png_bytes
assert _svg_to_png_bytes('<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"/>', 96)
""")
    assert fonts == {}


def test_text_in_an_svg_can_use_any_font(tmp_path):
    fonts, *_ = observe(tmp_path, """
import resvg_py
resvg_py.svg_to_bytes(svg_string='<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"><text>a</text></svg>')
""")
    assert fonts is None
