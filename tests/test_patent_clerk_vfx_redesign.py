"""Geometry, timing and atlas checks for Patent Clerk's redesigned detached VFX."""
from __future__ import annotations

import numpy as np
import pytest
import yaml
from PIL import Image

from ambition_sprite2d_renderer.image_io import settle_edge_colours
from ambition_sprite2d_renderer.targets.props import patent_clerk_vfx as p

EXPECTED = [
    ("stamp_mass", 8, 48),
    ("stamp_energy", 8, 48),
    ("stamp_moving", 8, 48),
    ("stamp_at_rest", 8, 48),
    ("reference_frame_grid", 12, 70),
    ("relative_velocity_arrows", 10, 56),
    ("clock_sync", 10, 62),
    ("clock_desync", 10, 62),
    ("proper_time_tick", 12, 66),
    ("mass_energy_exchange", 11, 58),
    ("light_cone", 9, 52),
    ("simultaneity_slice", 12, 62),
    ("elevator_frame", 10, 60),
    ("known_result_stamp", 9, 54),
]
LOOPS = {"reference_frame_grid", "proper_time_tick", "simultaneity_slice"}


def draw(name, phase):
    c = p.Canvas(p.FRAME_SIZE, 4)
    p.DRAWERS[name](c, phase)
    return c.finish()


def premultiplied(image):
    a = np.asarray(image, dtype=np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    return a


def test_timing_and_fade_contract():
    assert p.ROWS == EXPECTED
    assert {name for name, spec in p.SPECS.items() if spec["loop"]} == LOOPS
    assert p.FX == {"cue_family": "patent_clerk", "residency": "OwnedByCharacter", "fade": "OverItsLife"}
    assert all(point == p.CENTER for point in p.ORIGINS.values())


@pytest.mark.parametrize("name,count,ms", EXPECTED)
def test_frames_are_distinct_readable_and_unclipped(name, count, ms):
    frames = [draw(name, i / (count if name in LOOPS else count - 1)) for i in range(count)]
    assert len(set(frame.tobytes() for frame in frames)) == count
    for image in frames:
        assert image.mode == "RGBA" and image.size == p.FRAME_SIZE
        alpha = np.asarray(image.getchannel("A"))
        assert not alpha[[0, -1], :].any()
        assert not alpha[:, [0, -1]].any()
    assert max(np.count_nonzero(np.asarray(f.getchannel("A")) >= 128) for f in frames) >= 240
    assert frames[count // 2].tobytes() == draw(name, (count // 2) / (count if name in LOOPS else count - 1)).tobytes()
    if name not in LOOPS:
        assert not frames[-1].getbbox()


@pytest.mark.parametrize("name,count,ms", [row for row in EXPECTED if row[0] in LOOPS])
def test_loop_has_no_discontinuous_wrap(name, count, ms):
    start = draw(name, 0.0)
    assert start.tobytes() == draw(name, 1.0).tobytes()
    frames = [premultiplied(draw(name, i / count)) for i in range(count)]
    steps = np.array([np.mean(np.abs(b - a)) for a, b in zip(frames, frames[1:])])
    wrap = np.mean(np.abs(frames[-1] - frames[0]))
    assert wrap <= 1.35 * steps.max() + 0.0001


def test_semantic_curves_and_lorentz_geometry():
    phases = np.linspace(0, 1, 101)
    sync = [p._sync_gap(float(u)) for u in phases]
    desync = [p._desync_gap(float(u)) for u in phases]
    exch = [p._exchange_amount(float(u)) for u in phases]
    assert sync[0] > 0 and sync[-1] == 0
    assert desync[0] == 0 and desync[-1] > 0
    assert np.all(np.diff(sync) <= 0)
    assert np.all(np.diff(desync) >= 0)
    assert exch[0] == 0 and exch[-1] == 1
    assert np.all(np.diff(exch) >= 0)
    for phase in phases:
        phase = float(phase)
        beta = p._beta(phase)
        assert abs(beta) <= .60 + 1e-12
        # Invariant Minkowski interval, including both null directions.
        for x, t in [(13, 7), (12, 12), (12, -12), (0, 19)]:
            bx, bt = p._boost(x, t, beta)
            assert bt*bt - bx*bx == pytest.approx(t*t - x*x, abs=1e-10)
            assert p._boost(bx, bt, -beta) == pytest.approx((x, t))
        for x in (-48., -24., 0., 24., 48.):
            px, py = p._simultaneity_event(x, phase)
            assert px == 72 + x
            _, t_prime = p._boost(px - 72, 72 - py, -beta)
            assert t_prime == pytest.approx(0., abs=1e-10)
        assert sum(p._velocity_lengths(phase)) == pytest.approx(80.)
    assert p._beta(0) == p._beta(1) == 0
    assert p._elevator_offset(0) == 0 and p._elevator_offset(1) == -19
    assert np.all(np.diff([p._elevator_offset(float(u)) for u in phases], n=2) < 0)
    assert p._stamp_contact(2/7) > p._stamp_contact(0)
    assert p._stamp_contact(2/7) > p._stamp_contact(.8)


def test_publish_preserves_every_pixel_and_centered_anchor(tmp_path):
    paths = p.render(tmp_path)
    assert len(paths) == 8
    assert all(path.is_file() and path.stat().st_size for path in paths)
    meta = yaml.safe_load((tmp_path / "patent_clerk_vfx_spritesheet.yaml").read_text())
    assert (meta["frame_width"], meta["frame_height"]) == p.FRAME_SIZE
    assert meta["fx"] == p.FX
    atlas = Image.open(tmp_path / meta["image"]).convert("RGBA")
    assert len(meta["rows"]) == len(EXPECTED)
    for row, (name, count, ms) in zip(meta["rows"], EXPECTED, strict=True):
        assert (row["animation"], len(row["rects"]), row["duration_ms"]) == (name, count, ms)
        for i, rect in enumerate(row["rects"]):
            origin = rect["anchors"]["origin"]
            assert origin == {"x": 72., "y": 72.}
            anchor = p.SPECS[name].get("extra_anchor")
            if anchor:
                assert rect["anchors"][anchor] == origin
            x, y, w, h = (rect[k] for k in ("x", "y", "w", "h"))
            assert 0 <= x < x+w <= atlas.width and 0 <= y < y+h <= atlas.height
            restored = Image.new("RGBA", p.FRAME_SIZE)
            restored.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get("off", (0, 0))))
            expected = draw(name, i / (count if name in LOOPS else count - 1))
            assert np.array_equal(premultiplied(restored), premultiplied(settle_edge_colours(expected))), (name, i)
            assert rect["effect"]["clear_frame"] == (name not in LOOPS and i == count - 1)
