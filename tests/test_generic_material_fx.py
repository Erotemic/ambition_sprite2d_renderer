"""Material FX use the common effect-sheet and trimmed-atlas contract."""
from pathlib import Path

import numpy as np
from PIL import Image

from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges
from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.props import generic_material_fx as fx
from ambition_sprite2d_renderer.yaml_io import safe_load


def test_generic_material_fx_discovery_and_regen(regen_roster: frozenset[str]):
    target = discover_all_targets().targets[fx.TARGET_NAME]
    assert target.category == "props"
    assert target.kind == "module"
    assert fx.TARGET_NAME in regen_roster
    assert fx.AUTHORING_FILE in target.claimed_install_names()


def _visible_pixels(image):
    """Ignore RGB underneath fully transparent pixels, not visible colors."""
    pixels = np.array(image.convert("RGBA"))
    pixels[pixels[..., 3] == 0] = 0
    return pixels


def test_material_fx_publishes_and_reconstructs_logical_frames(tmp_path: Path):
    assert {name for name, _, _ in fx.ROWS} == set(fx.EFFECT_SPECS) == set(fx.DRAWERS)
    outputs = fx.render(tmp_path)
    assert all(path.is_file() and path.stat().st_size for path in outputs)
    manifest = safe_load((tmp_path / f"{fx.TARGET_NAME}_spritesheet.yaml").read_text())
    authoring = safe_load((tmp_path / fx.AUTHORING_FILE).read_text())
    ron = (tmp_path / f"{fx.TARGET_NAME}_spritesheet.ron").read_text()
    assert 'cue_family: "generic_material"' in ron
    assert 'residency: Core' in ron
    assert 'fade: InItsFrames' in ron
    assert (manifest["frame_width"], manifest["frame_height"]) == fx.FRAME_SIZE
    assert set(authoring["animations"]) == set(fx.DRAWERS)
    rows = {row["animation"]: row for row in manifest["rows"]}
    atlas = Image.open(tmp_path / manifest["image"]).convert("RGBA")
    for name, count, ms in fx.ROWS:
        row = rows[name]
        assert row["duration_ms"] == ms
        assert len(row["rects"]) == count
        origin = dict(zip(("x", "y"), fx._origin_for(name)))
        unique = set()
        for i, rect in enumerate(row["rects"]):
            frame = fx._draw_frame(name, i, count)
            assert not clipped_frame_edges(frame), (name, i)
            assert rect["anchors"]["origin"] == origin
            if fx.EFFECT_SPECS[name]["placement"] == "contact_point":
                assert rect["anchors"]["contact"] == origin
            x, y, w, h = (rect[key] for key in ("x", "y", "w", "h"))
            restored = Image.new("RGBA", fx.FRAME_SIZE)
            restored.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get("off", (0, 0))))
            assert np.array_equal(_visible_pixels(frame), _visible_pixels(restored)), (name, i)
            clear = name not in fx.LOOPS and i == count-1
            assert rect["effect"]["clear_frame"] == clear
            if clear:
                assert not frame.getbbox()
            else:
                assert frame.getbbox(), (name, i)
                unique.add(_visible_pixels(frame).tobytes())
        # Duplicate consecutive frames are not forbidden, but the catalog
        # should not accidentally publish a single static image as a burst.
        assert len(unique) > 2


def test_liquid_splashes_rise_break_and_settle():
    for name in ('ink_splash', 'paint_splash'):
        count = next(n for row, n, _ in fx.ROWS if row == name)
        frames = [np.array(fx._draw_frame(name, i, count).getchannel('A')) >= 96
                  for i in (0, 3, 8, 13)]
        # The first contact is compact. The rising sheet has a tall, broad
        # opaque silhouette, before the free spray and thin pool remain.
        initial, crest, spray, settle = frames
        assert crest[:32].any() and crest.sum() > initial.sum() * 3
        assert crest.sum() > spray.sum() > settle.sum()
        assert spray[:56].any()
        assert settle[85:94].any()
        for mask in frames:
            assert not mask[99:].any()
