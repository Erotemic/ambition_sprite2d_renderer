"""The step that a sheet publishes is the step that the planted foot draws."""

import math

import pytest

from ambition_sprite2d_renderer.authoring.motion_review import _planted_travel
from ambition_sprite2d_renderer.targets.characters import townsfolk


def step(lift, stride=40.0, count=12):
    """One foot: planted and going back for a half cycle, then forward in the air."""
    half = count // 2
    back = [(stride / 2 - stride * i / half, 100.0) for i in range(half + 1)]
    swing = [(-stride / 2 + stride * i / half, 100.0 - lift * math.sin(math.pi * i / half)) for i in range(1, half)]
    return back + swing


@pytest.mark.parametrize("lift", [1.0, 2.0, 6.0, 20.0])
def test_a_low_step_measures_the_same_as_a_high_step(lift):
    assert _planted_travel(step(lift)) == pytest.approx(80.0)


def test_a_foot_that_stays_down_has_no_step():
    assert _planted_travel([(0.0, 100.0)] * 8) is None


def test_each_resident_that_runs_can_sprint():
    slow = []
    for path in sorted(townsfolk.SPECS.glob("*.chargen.yaml")):
        spec, game = townsfolk.load(path)
        rows = list(townsfolk.publication_rows(game))
        assert len(rows) == len(set(rows)), path.name
        if spec.family == "toon" and "run" in rows and "sprint" not in rows:
            slow.append(path.name)
    assert not slow
