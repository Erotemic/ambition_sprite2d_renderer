from __future__ import annotations

import numpy as np
from PIL import Image

from ambition_sprite2d_renderer.targets.projectiles import glider, pca_charge_shot
from ambition_sprite2d_renderer.targets.props import pca_vfx


def _bbox_area(im: Image.Image) -> int:
    box = im.getchannel("A").getbbox()
    assert box is not None
    return (box[2] - box[0]) * (box[3] - box[1])


def test_glider_keeps_true_four_phase_cycle_with_distinct_frames():
    frames = [glider.render_frame("fly", i, 4) for i in range(4)]
    assert len({f.tobytes() for f in frames}) == 4
    for frame in frames:
        assert frame.size == (glider.FRAME_W, glider.FRAME_H)
        assert frame.getchannel("A").getbbox() is not None


def test_pca_charge_shot_tiers_read_as_a_growth_ladder():
    areas = []
    for tier in range(1, 6):
        frame = pca_charge_shot.render_frame(f"travel_tier{tier}", tier % 4, 4 if tier < 4 else 6)
        areas.append(_bbox_area(frame))
    assert areas == sorted(areas)
    assert areas[-1] >= int(areas[0] * 2.4)


def test_pca_charge_shot_spawn_and_heavy_impact_are_visually_substantial():
    spawn = pca_charge_shot.render_frame("spawn", 2, 5)
    heavy = pca_charge_shot.render_frame("impact_heavy", 3, 9)
    for frame in (spawn, heavy):
        alpha = np.asarray(frame.getchannel("A"))
        assert np.count_nonzero(alpha >= 32) >= 280


def test_pca_vfx_catalog_has_expected_contract_and_pixels():
    assert [name for name, _, _ in pca_vfx.ROWS] == list(pca_vfx.DRAWERS)
    for name, frames, _ms in pca_vfx.ROWS:
        image = pca_vfx.publish_canonical  # smoke: module imported plumbing
        del image
        first = pca_vfx.publish_catalog  # smoke: module imported plumbing
        del first
        frame = pca_vfx.Canvas(pca_vfx.FRAME_SIZE)
        pca_vfx.DRAWERS[name](frame, 0.5 if frames > 1 else 0.0)
        out = frame.image.resize(pca_vfx.FRAME_SIZE, Image.Resampling.LANCZOS)
        assert out.getchannel("A").getbbox() is not None, name


def test_life_build_progresses_to_a_larger_pattern():
    canvas_small = pca_vfx.Canvas(pca_vfx.FRAME_SIZE)
    pca_vfx._life_build(canvas_small, 0.08)
    canvas_big = pca_vfx.Canvas(pca_vfx.FRAME_SIZE)
    pca_vfx._life_build(canvas_big, 0.92)
    a_small = _bbox_area(canvas_small.image.resize(pca_vfx.FRAME_SIZE, Image.Resampling.LANCZOS))
    a_big = _bbox_area(canvas_big.image.resize(pca_vfx.FRAME_SIZE, Image.Resampling.LANCZOS))
    assert a_big > a_small
