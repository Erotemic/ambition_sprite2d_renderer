"""A recolored look is made from the accepted products of its base."""
from types import SimpleNamespace

import pytest
from PIL import Image

from ambition_sprite2d_renderer.publication_store import Store
from ambition_sprite2d_renderer.publication_worker import _use_base, base_products
from ambition_sprite2d_renderer.targets.characters import recolored_looks as looks


def test_a_look_does_not_draw_its_base_again(tmp_path, monkeypatch):
    monkeypatch.setattr(looks, "_ACCEPTED", {})
    products = {"sprites/full/hero_parts.png": None, "sprites/full/hero_parts.ron": 'page: "hero_parts.png"',
                "sprites/full/hero_portraits.png": None, "sprites/half/hero_parts.ron": "half", "review/rig/hero.rig.json": "{}"}
    files = {}
    for index, (logical, text) in enumerate(products.items()):
        path = tmp_path / f"in{index}"
        if text is None:
            Image.new("RGBA", (2, 2), (200, 20, 20, 255)).save(path, "PNG")
        else:
            path.write_text(text)
        role = "review" if logical.startswith("review/") else "runtime"
        files[logical] = (path, role, "half" if "half" in logical else "full")
    store = Store(tmp_path / "store")
    recipe = {"inputs": {}, "listings": {}, "toolchain": {}, "quality": True}
    key = store.accept("target:hero", files, recipe)
    base = base_products(store, key, "hero")
    assert set(base["files"]) == {"hero_parts.png", "hero_parts.ron", "hero_portraits.png", "rig/hero.rig.json"}
    _use_base(base, tmp_path, tmp_path / "work")

    module = SimpleNamespace(TARGET_NAME="hero", render=lambda *_: pytest.fail("the base is drawn again"),
                             render_portraits=lambda *_: pytest.fail("the base is drawn again"))
    sheet = looks._recolour(module, "hero_blue", "sheet", 240.0, 1.0, 1.0, tmp_path / "out", {})
    assert sorted(path.name for path in sheet) == [
        "hero_blue.rig.json", "hero_blue_parts.png", "hero_blue_parts.ron"]
    assert (tmp_path / "out/hero_blue_parts.ron").read_text() == 'page: "hero_blue_parts.png"'
    red, _green, blue, _alpha = Image.open(tmp_path / "out/hero_blue_parts.png").getpixel((0, 0))
    assert blue > red
    portraits = looks._recolour(module, "hero_blue", "portraits", 240.0, 1.0, 1.0, tmp_path / "out", {})
    assert [path.name for path in portraits] == ["hero_blue_portraits.png"]
