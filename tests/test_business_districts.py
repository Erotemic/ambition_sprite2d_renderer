"""The scenery of Capital's districts, and the cast that is not from chargen."""
from functools import lru_cache
import importlib

import numpy as np
import pytest

from ambition_sprite2d_renderer.targets.props import _district_props as D

MODULES = ('business_props', 'business_supply_props', 'business_slop_props', 'business_exchange_props', 'business_write_off_props', 'business_floor_props')
#: These change by a step, as a number, a slide or a bad light does.
STEPS = {'business_floor_board', 'business_pawn_sign', 'business_patent_queue', 'business_summit_slide'}


def moving():
    for name in MODULES:
        module = importlib.import_module(f'ambition_sprite2d_renderer.targets.props.{name}')
        for piece, spec in module.PIECES.items():
            if spec.frames > 1:
                yield pytest.param(module, piece, id=piece)


@pytest.mark.parametrize('module,piece', moving())
def test_a_moving_piece_moves_and_its_loop_has_no_jump(module, piece):
    spec = module.PIECES[piece]
    draw = lru_cache(None)(lambda i: np.asarray(D.draw(piece, spec, module.PAL, -1.0, i % spec.frames).convert('RGBA')).astype(np.int16))
    n = spec.frames
    # The step over the end of the loop, against steps in each part of it.
    at = range(n - 1) if piece in STEPS else (n // 4, 7 * n // 12)
    steps = [float(np.abs(draw(i) - draw(i + 1)).mean()) for i in at if i < n - 1]
    assert max(steps) > 0
    if piece not in STEPS:
        assert float(np.abs(draw(n - 1) - draw(0)).mean()) <= 1.6 * max(steps)


@pytest.mark.parametrize('name', ('the_footnote', 'something_bad', 'sasquatch', 'iomal_underfoot', 'vig', 'hostile_takeover'))
def test_the_feet_stay_on_the_floor(name):
    module = importlib.import_module(f'ambition_sprite2d_renderer.targets.characters.{name}')
    rows = {row: n for row, n, _ in module.ROWS}

    def foot(row, i):
        alpha = np.asarray(module.render_frame(row, i, rows[row]).convert('RGBA'))[..., 3]
        return int(np.nonzero(alpha.max(1) > 128)[0].max())
    rest = foot('idle', 0)
    for row in ('idle', *(r for r in ('talk',) if r in rows)):
        for i in (rows[row] // 3,):
            assert abs(foot(row, i) - rest) <= 5, (row, i)


def test_no_track_has_the_name_none():
    from ambition_sprite2d_renderer.targets.characters import sasquatch
    assert None not in sasquatch.PUPPET.parents.values()
