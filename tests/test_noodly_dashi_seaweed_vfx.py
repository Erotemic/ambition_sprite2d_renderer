"""The dashi and seaweed effects publish a shared fixed-size, anchored FX vocabulary."""
from PIL import Image
import pytest

from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.props import noodly_dashi_seaweed_vfx as fx
from ambition_sprite2d_renderer.yaml_io import safe_load


@pytest.fixture(scope="module")
def published(tmp_path_factory):
    root = tmp_path_factory.mktemp("noodly_fx")
    outputs = fx.render(root)
    return root, outputs


def test_catalog_discovery_and_runtime_collection(regen_roster):
    report = discover_all_targets()
    assert fx.TARGET_NAME in report.targets
    assert fx.TARGET_NAME in regen_roster
    assert {name for name, _, _ in fx.ROWS} == set(fx.SPECS) == set(fx.DRAWERS) == set(fx.ORIGINS)
    assert all(name.startswith("noodly_") for name in fx.SPECS)


def test_published_effect_facts_and_fixed_frames(published):
    root, outputs = published
    assert len(outputs) == 8
    assert all(p.stat().st_size > 0 for p in outputs)
    manifest = safe_load((root / f"{fx.TARGET_NAME}_spritesheet.yaml").read_text())
    notes = safe_load((root / f"{fx.TARGET_NAME}_authoring.yaml").read_text())
    assert manifest["fx"] == fx.FX
    assert (manifest["frame_width"], manifest["frame_height"]) == fx.FRAME_SIZE
    assert [(row["animation"], row["frame_count"], row["duration_ms"]) for row in manifest["rows"]] == fx.ROWS
    page = Image.open(root / manifest["image"]).convert("RGBA")
    for row in manifest["rows"]:
        name = row["animation"]
        loop = fx.SPECS[name]["loop"]
        assert notes["animations"][name]["loop"] is loop
        frames = []
        areas = []
        for rect in row["rects"]:
            assert (rect["w"], rect["h"]) == fx.FRAME_SIZE
            origin = dict(zip(("x", "y"), fx.ORIGINS[name]))
            assert rect["anchors"]["origin"] == origin
            assert rect["anchors"][fx.SPECS[name]["extra_anchor"]] == origin
            x, y, w, h = (rect[k] for k in ("x", "y", "w", "h"))
            image = page.crop((x, y, x+w, y+h))
            alpha = image.getchannel("A")
            areas.append(sum(alpha.histogram()[32:]))
            bounds = alpha.point(lambda a: 255 if a >= 16 else 0).getbbox()
            if bounds:
                x0, y0, x1, y1 = bounds
                assert 0 < x0 < x1 < w and 0 < y0 < y1 < h, (name, bounds)
            frames.append(image.tobytes())
        assert max(areas) > 160, name
        assert len(set(frames)) >= len(frames) - 1, name
        if loop:
            assert min(areas) > 0, name
            assert not row["rects"][-1]["effect"]["clear_frame"]
        else:
            assert areas[-1] == 0, name
            assert row["rects"][-1]["effect"]["clear_frame"]


def test_publication_is_deterministic(published, tmp_path):
    _, outputs = published
    repeated = fx.render(tmp_path)
    assert {p.name: p.read_bytes() for p in outputs} == {p.name: p.read_bytes() for p in repeated}
