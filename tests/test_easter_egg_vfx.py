"""Regression tests for the easter-egg cast VFX polish pass.

These targets are visually small, so the tests focus on the contracts the game
actually depends on: the frames render, stay inside their logical box, and the
non-empty representative frames preserve the art direction that justified the
redo (distinct strike motifs and a directional pistol round).
"""

from __future__ import annotations

import pytest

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
    del name
    for animation, count, _ms in module.ROWS:
        non_empty = 0
        for frame_idx in range(count):
            frame = module.draw_frame(animation, frame_idx, count)
            assert clipped_frame_edges(frame) == [], (
                f"{module.TARGET_NAME} {animation}#{frame_idx} is CUT at "
                f"{clipped_frame_edges(frame)}. The swing overlay stretches on the"
                " hit volume, so anything drawn past the logical frame is lost."
            )
            if frame.getbbox() is not None:
                non_empty += 1
        assert non_empty >= count - 1, (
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
