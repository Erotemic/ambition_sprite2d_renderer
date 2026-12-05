"""The generic paper effect is deterministic and has a stable logical pivot."""
from pathlib import Path

import numpy as np
from PIL import Image

from ambition_sprite2d_renderer.targets.props import generic_action_fx as fx
from ambition_sprite2d_renderer.yaml_io import safe_load

NAME = "confetti_burst"
COUNT, MS = 20, 50


def _frames():
    return [fx._draw_frame(NAME, i, COUNT) for i in range(COUNT)]


def test_confetti_is_a_one_shot_with_authored_opacity():
    assert (NAME, COUNT, MS) in fx.ROWS
    assert fx.FX["fade"] == "InItsFrames"
    spec = fx.EFFECT_SPECS[NAME]
    assert not spec["loop"] and spec["blend_mode_hint"] == "alpha"
    frames = _frames()
    assert len({im.tobytes() for im in frames}) == COUNT
    assert all(im.getbbox() for im in frames[:-1])
    assert frames[-1].getbbox() is None
    for im in frames:
        # Stay within the existing shared sheet crop (including its 5 px margin).
        alpha = np.asarray(im.getchannel("A"))
        assert not alpha[:7].any()
        assert not alpha[123:].any()
        assert not alpha[:, :4].any()
        assert not alpha[:, 123:].any()
    assert fx._draw_frame(NAME, 5, COUNT).tobytes() == frames[5].tobytes()
    assert fx._draw_frame(NAME, 1, COUNT).tobytes() == frames[1].tobytes()


def test_confetti_spreads_then_falls_and_fades():
    frames = _frames()
    alpha = np.asarray([im.getchannel("A") for im in frames], dtype=float)
    yy, xx = np.mgrid[:alpha.shape[1], :alpha.shape[2]]
    weight = alpha.sum(axis=(1, 2))[:-1]
    mean_y = (alpha[:-1]*yy).sum(axis=(1, 2))/weight
    spread = (alpha[:-1]*((xx-64)**2+(yy-64)**2)).sum(axis=(1, 2))/weight
    # Most outward motion happens early. Gravity moves the remaining paper down.
    assert spread[5] > 2*spread[0]
    assert mean_y[15] > mean_y[6]+5
    assert weight[-1] < .15*max(weight)
    pixels = np.asarray(frames[7])
    visible = pixels[..., :3][pixels[..., 3] > 180]
    assert len(visible) > 100
    assert np.any(visible[:, 0].astype(int)-visible[:, 1] > 40)
    assert np.any(visible[:, 1].astype(int)-visible[:, 0] > 40)
    assert np.any(visible[:, 2].astype(int)-visible[:, 0] > 40)


def test_confetti_publication_matches_logical_frames(tmp_path: Path):
    fx.render(tmp_path)
    manifest = safe_load((tmp_path / f"{fx.TARGET_NAME}_spritesheet.yaml").read_text())
    authoring = safe_load((tmp_path / fx.AUTHORING_FILE).read_text())
    row = next(row for row in manifest["rows"] if row["animation"] == NAME)
    assert row["duration_ms"] == MS and len(row["rects"]) == COUNT
    assert authoring["animations"][NAME]["total_duration_ms"] == COUNT*MS
    atlas = Image.open(tmp_path / manifest["image"]).convert("RGBA")
    logical_size = (manifest["frame_width"], manifest["frame_height"])
    assert logical_size == (128, 126)  # unchanged from the existing catalog
    for i, (rect, expected) in enumerate(zip(row["rects"], _frames(), strict=True)):
        assert rect["anchors"]["origin"] == {"x": 64.0, "y": 62.0}
        assert rect["effect"]["clear_frame"] == (i == COUNT-1)
        x, y, w, h = (rect[k] for k in ("x", "y", "w", "h"))
        restored = Image.new("RGBA", logical_size)
        restored.paste(atlas.crop((x,y,x+w,y+h)), tuple(rect.get("off", (0,0))))
        expected = expected.crop((0,2,128,128))
        a, b = np.array(restored), np.array(expected)
        assert np.array_equal(a[..., 3], b[..., 3]), i
        assert np.array_equal(a[a[..., 3] > 0], b[b[..., 3] > 0]), i
