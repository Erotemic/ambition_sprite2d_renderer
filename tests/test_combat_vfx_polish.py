"""Rendering and publication regressions for the combat VFX pass."""
from __future__ import annotations

import importlib
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.targets.props import (
    _strike_fx_common as strike,
    bubble_shield as shield,
    gnu_ton_blow_fx as giant,
    ninja_shadow_oni_leader_vfx as oni,
)
from ambition_sprite2d_renderer.yaml_io import safe_load

PAL = strike.Palette((255, 255, 250), (175, 215, 250), (35, 58, 110), (220, 245, 255))


def _alpha(image):
    return np.asarray(image.getchannel("A"))


def _assert_clip(frames, size):
    assert all(frame.mode == "RGBA" and frame.size == size for frame in frames)
    assert all(not _alpha(frame)[[0, -1], :].any() and not _alpha(frame)[:, [0, -1]].any()
               for frame in frames)
    assert frames[-1].getchannel("A").getbbox() is None
    assert len({frame.tobytes() for frame in frames}) >= 3
    assert max(np.count_nonzero(_alpha(frame) > 32) for frame in frames) > 15


@pytest.mark.parametrize("style", sorted(strike.STYLES))
@pytest.mark.parametrize("row,count,ms", strike.ROWS)
def test_every_strike_style_and_direction(style, row, count, ms):
    frames = [strike.draw_frame(style, PAL, "dot", row, i, count) for i in range(count)]
    _assert_clip(frames, strike.FRAME_SIZE)
    assert frames[0].getchannel("A").getbbox() is not None
    assert frames[2].tobytes() == strike.draw_frame(style, PAL, "dot", row, 2, count).tobytes()
    assert strike._frame_meta(row, 0, count)["anchors"] == {
        "origin": {"x": 0.0, "y": 48.0}, "tip": {"x": 192.0, "y": 48.0}}


@pytest.mark.parametrize("mote", ["cell", "star", "chalk"])
def test_energy_particle_materials(mote):
    frame = strike.draw_frame("energy", PAL, mote, "side", 3, 6)
    assert frame.tobytes() != strike.draw_frame("energy", PAL, "dot", "side", 3, 6).tobytes()


@pytest.mark.parametrize("row,count,ms", giant.ROWS)
def test_giant_motion(row, count, ms):
    frames = [giant.render_row(row, i / (count - 1)) for i in range(count)]
    _assert_clip(frames, giant.FRAME_SIZE)
    assert frames[2].tobytes() == giant.render_row(row, 2 / (count - 1)).tobytes()


@pytest.mark.parametrize("name", ["shadow_answer_slash", "iaijutsu_glint", "counter_ring", "missed_answer_cut"])
def test_oni_combat_motion(name):
    count = next(n for row, n, _ in oni.ROWS if row == name)
    def frame(i):
        canvas = oni.Canvas(oni.FRAME_SIZE, 4)
        oni.DRAWERS[name](canvas, i / (count - 1))
        return canvas.finish()
    frames = [frame(i) for i in range(count)]
    _assert_clip(frames, oni.FRAME_SIZE)
    assert frames[2].tobytes() == frame(2).tobytes()


def test_shield_preserves_texture_contract():
    field = np.asarray(shield.render_frame("field", 0, 1))
    assert field.shape == (256, 256, 4)
    assert np.all(field[..., :3] == 255)
    a = field[..., 3]
    assert a[128, 128] < 40
    assert a.max() > 220
    assert not a[[0, -1], :].any() and not a[:, [0, -1]].any()
    cracks = np.asarray(shield.render_frame("cracks", 0, 1))
    assert cracks.shape == field.shape
    assert np.all(cracks[..., 1:3] == 255)
    strong = cracks[..., 3] > 120
    # Red encodes arrival time, not an RGB color. The fracture must progressively reveal.
    red = cracks[..., 0]
    counts = [np.count_nonzero(strong & (red <= t)) for t in (32, 96, 160, 224, 255)]
    assert all(a < b for a, b in zip(counts, counts[1:]))
    assert counts[0] > 0


def _publish(module, tmp_path):
    out = tmp_path / module.TARGET_NAME
    out.mkdir()
    paths = module.render(out)
    assert all(Path(p).exists() for p in paths)
    manifest = safe_load((out / f"{module.TARGET_NAME}_spritesheet.yaml").read_text())
    assert len(manifest["rows"]) > 0
    assert (out / f"{module.TARGET_NAME}_spritesheet.png").is_file()
    return manifest


@pytest.mark.parametrize("target", ["alice_strike_fx", "pointed_polygon_strike_fx", "pirate_admiral_strike_fx", "director_strike_fx", "perfect_cellular_automaton_strike_fx"])
def test_representative_strike_publish(target, tmp_path):
    module = importlib.import_module(f"ambition_sprite2d_renderer.targets.props.{target}")
    manifest = _publish(module, tmp_path)
    assert (manifest["frame_width"], manifest["frame_height"]) == strike.FRAME_SIZE
    assert [row["animation"] for row in manifest["rows"]] == [r[0] for r in strike.ROWS]


def test_oni_publish(tmp_path):
    manifest = _publish(oni, tmp_path)
    assert [row["animation"] for row in manifest["rows"]] == [r[0] for r in oni.ROWS]


def test_shield_publish(tmp_path):
    manifest = _publish(shield, tmp_path)
    assert (manifest["frame_width"], manifest["frame_height"]) == (256, 256)
    for name in shield.PICTURES:
        assert Image.open(tmp_path / shield.TARGET_NAME / f"bubble_shield_{name}.png").size == (256, 256)


def test_giant_publish(tmp_path):
    manifest = _publish(giant, tmp_path)
    assert (manifest["frame_width"], manifest["frame_height"]) == giant.FRAME_SIZE
    for row, (name, count, ms) in zip(manifest["rows"], giant.ROWS, strict=True):
        assert row["animation"] == name
        assert row["frame_count"] == count
        assert row["duration_ms"] == ms
        for rect in row["rects"]:
            assert (rect["w"], rect["h"]) == giant.FRAME_SIZE
            assert rect["anchors"]["origin"] == {"x": 128.0, "y": 128.0}
        assert row["rects"][-1]["effect"]["clear_frame"]


def test_giant_quake_stays_close_to_floor():
    # The fist must remain legible. Both outward jets stay near the authored
    # floor line, unlike the tall liftoff exhaust.
    for phase in (.20, .40, .65):
        frame = giant.render_row("gnu_hammer_quake", phase)
        y, x = np.where(_alpha(frame) > 32)
        assert x.min() < 100 and x.max() > 156
        assert y.min() >= giant.QUAKE_FLOOR - 60
        assert y.max() <= giant.QUAKE_FLOOR + 20
