"""The bare foot (``chargen/bare_foot.py``): each view, on the canvas, one body."""

from __future__ import annotations

import pytest

from ambition_sprite2d_renderer.chargen import spec as specs
from ambition_sprite2d_renderer.chargen.bare_foot import TOES, foot_els
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, VIEWS
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def drawn(base, view, side, hanging):
    ctx = make_ctx(build(specs.generate(base, 3)), view, Canvas(1.0, (0.0, 0.0)))
    return ctx, foot_els(ctx, side, hanging=hanging)


def points(els):
    import re

    return [(float(x), float(y)) for el in els for x, y in re.findall(r"(-?[\d.]+),(-?[\d.]+)", el.d)]


@pytest.mark.parametrize("hanging", [False, True])
@pytest.mark.parametrize("view", VIEWS, ids=lambda v: v.key)
@pytest.mark.parametrize("base", ["slim_female", "heavy_male"])
def test_a_foot_is_drawn_from_its_ankle_and_stays_on_the_canvas(base, view, hanging):
    for side in ("right", "left"):
        ctx, els = drawn(base, view, side, hanging)
        ys = [y for _, y in points(els)]
        ankle = ctx.p(ctx.fig.joints[f"{side}_ankle"])[1]
        assert ys and min(ys) > ankle - 1.0
        # A view has 8 cm of canvas under the floor.
        assert max(ys) < 7.0


def test_the_big_toe_is_on_the_inner_side():
    assert TOES[0] == max(TOES)
    for side, inner in (("right", 1), ("left", -1)):
        ctx, els = drawn("average_female", VIEW_BY_KEY["front"], side, False)
        x = ctx.p(ctx.fig.joints[f"{side}_ankle"])[0]
        assert x * inner < 0
        xs = [px - x for px, _ in points(els)]
        # The foot goes further out on the side of its small toes.
        assert max(-inner * v for v in xs) > max(inner * v for v in xs) - 1.5
