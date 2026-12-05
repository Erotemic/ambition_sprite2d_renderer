"""Check the named projectile flipbooks and their publication contract."""
from __future__ import annotations

import numpy as np
import pytest

from ambition_sprite2d_renderer.targets.projectiles import (
    polygon_charge_shot as normal,
    regime_shots as regime,
    void_polygon_charge_shot as void,
)
from ambition_sprite2d_renderer.yaml_io import safe_load


CHARGE_ROWS = [
    ("travel_tier1", 4, 70), ("travel_tier2", 6, 66),
    ("travel_tier3", 6, 62), ("travel_tier4", 8, 58),
    ("travel_tier5", 8, 54), ("spawn", 5, 38),
    ("impact_light", 6, 44), ("impact_heavy", 9, 46),
]


def premultiplied(frame):
    pixels = np.asarray(frame, dtype=np.float32) / 255
    pixels[..., :3] *= pixels[..., 3:4]
    return pixels


def check_frames(frames, size):
    for frame in frames:
        assert frame.mode == "RGBA" and frame.size == size
        alpha = np.asarray(frame.getchannel("A"))
        assert not (alpha[0].any() or alpha[-1].any() or alpha[:, 0].any() or alpha[:, -1].any())
    assert len({frame.tobytes() for frame in frames}) == len(frames)


def check_loop(frames, next_cycle):
    assert frames[0].tobytes() == next_cycle.tobytes()
    p = [premultiplied(f) for f in frames + [next_cycle]]
    steps = [np.abs(b - a).mean() for a, b in zip(p, p[1:])]
    assert min(steps) > 0
    assert steps[-1] <= 1.35 * max(steps[:-1])


@pytest.mark.parametrize("module", [normal, void], ids=["normal", "void"])
@pytest.mark.parametrize("name,count,ms", CHARGE_ROWS)
def test_charge_frames(module, name, count, ms):
    assert (name, count, ms) in module.ROWS
    frames = [module.render_frame(name, i, count) for i in range(count)]
    check_frames(frames, (96, 96))
    mid = count // 2
    assert frames[mid].tobytes() == module.render_frame(name, mid, count).tobytes()
    if name.startswith("travel"):
        check_loop(frames, module.render_frame(name, count, count))
        # The packed frame's logical center is the projectile body position.
        # Both materials have an opaque core at that position.
        assert all(frame.getpixel((48, 48))[3] > 240 for frame in frames)
    elif name.startswith("impact"):
        assert frames[-1].getchannel("A").getbbox() is None
        assert all(frame.getchannel("A").getbbox() for frame in frames[:-1])


@pytest.mark.parametrize("module", [normal, void], ids=["normal", "void"])
def test_charge_tiers_increase_visible_area(module):
    areas = []
    for name, count, _ in CHARGE_ROWS[:5]:
        frames = [module.render_frame(name, i, count) for i in range(count)]
        areas.append(np.mean([np.count_nonzero(np.asarray(f.getchannel("A")) > 100) for f in frames]))
    assert all(a * 1.25 < b for a, b in zip(areas, areas[1:]))


def test_void_core_is_black_not_tinted_plasma():
    # Compare a small interior patch away from the pinprick and white rim.
    a = np.asarray(normal.render_frame("travel_tier5", 0, 8))[42:47, 42:47, :3]
    b = np.asarray(void.render_frame("travel_tier5", 0, 8))[42:47, 42:47, :3]
    assert a.mean() > 100
    assert b.mean() < 30


@pytest.mark.parametrize("draw,size", [(regime._bolt,(48,24)), (regime._shell,(28,44))])
def test_regime_travel(draw, size):
    frames = [draw(i, 6) for i in range(6)]
    check_frames(frames, size)
    check_loop(frames, draw(6, 6))


def test_shell_body_axis_stays_fixed():
    frames = [np.asarray(regime._shell(i,6)) for i in range(6)]
    # The rotating fin assembly must not move the nose or central casing.
    assert all(np.array_equal(f[26:, :, :], frames[0][26:, :, :]) for f in frames)


@pytest.mark.parametrize("name,render,rows,size", [
    ("supreme_leader_bolt",regime.TARGETS["supreme_leader_bolt"]["render"],[("travel",6,60)],(48,24)),
    ("supreme_leader_shell",regime.TARGETS["supreme_leader_shell"]["render"],[("travel",6,70)],(28,44)),
    (normal.TARGET_NAME,normal.render,CHARGE_ROWS,(96,96)),
    (void.TARGET_NAME,void.render,CHARGE_ROWS,(96,96)),
])
def test_published_rows_keep_original_contract(tmp_path,name,render,rows,size):
    outputs = render(tmp_path / name)
    names = {p.name for p in outputs}
    assert f"{name}_spritesheet.png" in names
    manifest = safe_load((tmp_path/name/f"{name}_spritesheet.yaml").read_text())
    assert (manifest["frame_width"],manifest["frame_height"]) == size
    assert [(r["animation"],r["frame_count"],r["duration_ms"]) for r in manifest["rows"]] == rows
    # The atlas may trim individual frames, but it retains the offsets in the
    # original logical canvas. This preserves the runtime center.
    for row in manifest["rows"]:
        for rect in row["rects"]:
            x,y = rect.get("off", (0, 0))
            assert 0 <= x <= size[0]-rect["w"]
            assert 0 <= y <= size[1]-rect["h"]
