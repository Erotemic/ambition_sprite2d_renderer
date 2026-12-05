"""Regression tests for the easter-egg cast VFX polish pass.

These targets are visually small, so the tests focus on the contracts the game
actually depends on: the frames render, stay inside their logical box, and the
non-empty representative frames preserve the art direction that justified the
redo (distinct strike motifs and a directional pistol round).
"""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.publication import names_in
from ambition_sprite2d_renderer.yaml_io import safe_load

from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges
from ambition_sprite2d_renderer.targets.projectiles import pistol_round
from ambition_sprite2d_renderer.targets.props import (
    director_strike_fx,
    medic_strike_fx,
    officer_strike_fx,
    performer_strike_fx,
)


STRIKES = [
    ("director", director_strike_fx),
    ("officer", officer_strike_fx),
    ("medic", medic_strike_fx),
    ("performer", performer_strike_fx),
]


@pytest.mark.parametrize("name,module", STRIKES, ids=lambda pair: pair[0] if isinstance(pair, tuple) else str(pair))
def test_every_easter_egg_strike_frame_stays_inside_its_logical_frame(name, module):
    assert module.ROWS == [(row, 6, 24) for row in ("side", "up", "down", "poke", "rise", "fall")]
    for animation, count, _ms in module.ROWS:
        frames = []
        non_empty = 0
        for frame_idx in range(count):
            frame = module.draw_frame(animation, frame_idx, count)
            frames.append(frame)
            alpha = np.asarray(frame.getchannel("A"))
            assert frame.size == (192, 96)
            assert not alpha[[0, -1], :].any() and not alpha[:, [0, -1]].any()
            assert clipped_frame_edges(frame) == [], (
                f"{module.TARGET_NAME} {animation}#{frame_idx} is CUT at "
                f"{clipped_frame_edges(frame)}. The swing overlay stretches on the"
                " hit volume, so anything drawn past the logical frame is lost."
            )
            if frame.getbbox() is not None:
                non_empty += 1
        assert frames[0].getchannel("A").getbbox() is not None
        assert frames[-1].getchannel("A").getbbox() is None
        assert len({frame.tobytes() for frame in frames}) == count
        assert non_empty == count - 1, (
            f"{module.TARGET_NAME} {animation} went empty too early: "
            f"{non_empty}/{count} non-empty frames"
        )


def _alpha_thirds(frame):
    alpha = frame.getchannel("A")
    third = alpha.size[0] // 3
    left = sum(alpha.getpixel((x, y)) for y in range(alpha.size[1]) for x in range(third))
    middle = sum(alpha.getpixel((x, y)) for y in range(alpha.size[1]) for x in range(third, 2 * third))
    right = sum(alpha.getpixel((x, y)) for y in range(alpha.size[1]) for x in range(2 * third, alpha.size[0]))
    return left, middle, right


def test_pistol_round_travel_points_forward_and_stays_inside_frame():
    rows = {name: n for name, n, _ms in pistol_round.ROWS}
    first = pistol_round.render_frame("travel", 0, rows["travel"])
    last = pistol_round.render_frame("travel", rows["travel"] - 1, rows["travel"])
    for idx, frame in enumerate((first, last)):
        assert clipped_frame_edges(frame) == [], (
            f"pistol_round travel sample {idx} is CUT at {clipped_frame_edges(frame)}"
        )
        bbox = frame.getchannel("A").getbbox()
        assert bbox is not None and bbox[2] >= frame.size[0] - 8, (
            "the bullet nose should stay near the authored +x side"
        )
        left, middle, right = _alpha_thirds(frame)
        assert right > left, (
            "the wake must stay BEHIND the slug: the nose-end should hold more visible mass "
            f"than the tail-end (left={left}, right={right})"
        )
        assert middle > right > 0


@pytest.mark.parametrize("frame_idx", range(5))
def test_pistol_round_impact_reads_as_an_authored_hit(frame_idx):
    frame = pistol_round.render_frame("impact", frame_idx, 5)
    assert clipped_frame_edges(frame) == []
    if frame_idx < 4:
        assert frame.getbbox() is not None, "impact should stay visible until the clear frame"


def test_registered_easter_egg_targets_publish(tmp_path):
    """Exercise the same discovery and render path as art publication."""
    expected = [module.TARGET_NAME for _, module in STRIKES] + [pistol_round.TARGET_NAME]
    selected, report = names_in("all", expected)
    assert set(expected) <= set(selected)
    for name in expected:
        target = report.targets[name]
        out = tmp_path / name
        paths = target.render_sheet(out)
        assert paths and all(path.is_file() for path in paths)
        assert all((out / path).is_file() for path in target.sheet_files)
        manifest = safe_load((out / f"{name}_spritesheet.yaml").read_text())
        module = next((m for _, m in STRIKES if m.TARGET_NAME == name), None)
        if module is None:
            assert [(row["animation"],row["frame_count"],row["duration_ms"]) for row in manifest["rows"]] == pistol_round.ROWS
            continue
        assert (manifest["frame_width"], manifest["frame_height"]) == (192,96)
        atlas = Image.open(out / manifest["image"]).convert("RGBA")
        for row, (animation,count,ms) in zip(manifest["rows"],module.ROWS,strict=True):
            assert (row["animation"],row["frame_count"],row["duration_ms"]) == (animation,count,ms)
            for i,rect in enumerate(row["rects"]):
                assert rect["anchors"] == {"origin":{"x":0.0,"y":48.0},"tip":{"x":192.0,"y":48.0}}
                x,y,w,h=(rect[k] for k in ("x","y","w","h"))
                assert (w,h)==(192,96)
                actual = np.asarray(atlas.crop((x,y,x+w,y+h)))
                expected_frame = np.asarray(module.draw_frame(animation,i,count))
                alpha = expected_frame[...,3]
                # Publication may normalize invisible RGB to zero.
                assert np.array_equal(actual[...,3], alpha), (name, animation, i)
                assert np.array_equal(actual[alpha > 0], expected_frame[alpha > 0]), (name, animation, i)
