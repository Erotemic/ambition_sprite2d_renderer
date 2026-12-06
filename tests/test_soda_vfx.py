"""Contracts and motion of the two reusable carbonated-liquid effects."""
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.targets.props import generic_action_fx as fx
from ambition_sprite2d_renderer.yaml_io import safe_load

ROWS = (("soda_burst", 26, 50), ("soda_geyser", 48, 50))


@pytest.fixture(scope="module")
def frames():
    return {name: [fx._draw_frame(name, i, count) for i in range(count)]
            for name, count, _ in ROWS}


def test_soda_rows_and_semantics():
    assert all(row in fx.ROWS for row in ROWS)
    assert fx.FX["fade"] == "InItsFrames"
    for name, _, _ in ROWS:
        spec = fx.EFFECT_SPECS[name]
        assert not spec["loop"] and spec["blend_mode_hint"] == "alpha"
    assert fx.EFFECT_SPECS["soda_geyser"]["placement"] == "surface_contact"
    assert fx._origin_for("soda_burst") == (64., 64.)
    assert fx._origin_for("soda_geyser") == (64., 110.)


@pytest.mark.parametrize("name,count,ms", ROWS)
def test_motion_is_deterministic_unclipped_and_ends_clear(frames, name, count, ms):
    images = frames[name]
    assert len(images) == count
    assert len({im.tobytes() for im in images[:-2]}) == count - 2
    assert images[0].getbbox() is not None
    assert images[-1].getbbox() is None
    for im in images:
        a = np.asarray(im.getchannel("A"))
        assert im.size == fx.FRAME_SIZE
        # Preserve the previous catalog-wide crop, including its 5px margin.
        assert not a[:7].any() and not a[123:].any()
        assert not a[:, :4].any() and not a[:, 123:].any()
    for i in (0, count // 2, count - 1):
        assert fx._draw_frame(name, i, count).tobytes() == images[i].tobytes()


def test_burst_spreads_radially_then_dissipates(frames):
    a = np.asarray([im.getchannel("A") for im in frames["soda_burst"]], dtype=float)
    yy, xx = np.mgrid[:128, :128]
    mass = a.sum(axis=(1, 2))
    spread = (a[:25] * ((xx-64)**2 + (yy-64)**2)).sum(axis=(1, 2))/mass[:25]
    assert spread[10] > 2*spread[0]
    assert mass[6] > 1.5*mass[0]
    assert mass[-3] < .04*mass.max()
    for xs, ys in ((slice(None,64), slice(None,64)),
                   (slice(64,None), slice(None,64)),
                   (slice(None,64), slice(64,None)),
                   (slice(64,None), slice(64,None))):
        assert np.count_nonzero(a[6, ys, xs] > 100) > 40


def test_geyser_rises_from_fixed_vent_then_falls(frames):
    a = np.asarray([im.getchannel("A") for im in frames["soda_geyser"]], dtype=float)
    assert np.count_nonzero(a[0, 105:115, 54:74] > 100) > 20
    assert np.count_nonzero(a[0, :70] > 100) == 0
    assert np.count_nonzero(a[17, :45] > 100) > 100
    assert np.count_nonzero(a[17, 100:112, 58:70] > 100) > 30
    # The shutoff propagates up the jet; later spray is no longer fed by a
    # connected column. The highest remaining droplets then descend.
    assert a[27, 85:110, 58:70].sum() < .40*a[17, 85:110, 58:70].sum()
    assert a[37, :65].sum() < .10*a[17, :65].sum()
    assert a[37, 65:117].sum() > 0
    assert a[-2].sum() == 0


def test_published_soda_frames_and_anchors(tmp_path: Path, frames):
    fx.render(tmp_path)
    manifest = safe_load((tmp_path / "generic_action_fx_spritesheet.yaml").read_text())
    sidecar = safe_load((tmp_path / fx.AUTHORING_FILE).read_text())
    assert (manifest["frame_width"], manifest["frame_height"]) == (128, 126)
    atlas = Image.open(tmp_path / manifest["image"]).convert("RGBA")
    for name, count, ms in ROWS:
        row = next(row for row in manifest["rows"] if row["animation"] == name)
        assert row["duration_ms"] == ms and len(row["rects"]) == count
        assert sidecar["animations"][name]["total_duration_ms"] == count*ms
        for i, (rect, im) in enumerate(zip(row["rects"], frames[name], strict=True)):
            origin = {"x": 64., "y": 108. if name == "soda_geyser" else 62.}
            assert rect["anchors"]["origin"] == origin
            if name == "soda_geyser":
                assert rect["anchors"]["contact"] == origin
            assert rect["effect"]["clear_frame"] == (i == count-1)
            x,y,w,h = (rect[k] for k in ("x","y","w","h"))
            restored = Image.new("RGBA", (128,126))
            restored.paste(atlas.crop((x,y,x+w,y+h)), tuple(rect.get("off", (0,0))))
            a,b = np.asarray(restored), np.asarray(im.crop((0,2,128,128)))
            assert np.array_equal(a[...,3], b[...,3]), (name,i)
            assert np.array_equal(a[a[...,3] > 0], b[b[...,3] > 0]), (name,i)
