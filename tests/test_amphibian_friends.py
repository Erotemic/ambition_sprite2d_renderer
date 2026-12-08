"""Contact and face placement checks for the amphibian humanoid family."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.targets.characters import civilian_frog, civilian_toad


@pytest.mark.parametrize('module', [civilian_frog, civilian_toad])
@pytest.mark.parametrize('row', ['idle', 'walk', 'run'])
def test_amphibian_ground_contact(module, row):
    person = module.X
    # Evaluate many phases rather than only the authored frames. Check ankle
    # contact, not individual toe pixels (the webbed foot rotates on toe-off).
    previous = {}
    for i in range(128):
        ctx = person.frame_context(row, i, 128)
        for leg, key in zip(ctx.frame.legs, ('nf', 'ff')):
            root, knee, ankle, _ = leg
            assert math.dist(root, knee) == pytest.approx(person.b.thigh, abs=.03)
            assert math.dist(knee, ankle) == pytest.approx(person.b.shin, abs=.03)
            x, y, _ = ctx.pose[key]
            if abs(y) < 1e-8:
                assert ankle[1] == pytest.approx(person.ground-person.b.ankle_up, abs=1.)
                if row != 'idle' and key in previous:
                    assert x <= previous[key] + .01
                previous[key] = x
            else:
                previous.pop(key, None)


@pytest.mark.parametrize('module', [civilian_frog, civilian_toad])
@pytest.mark.parametrize('row', ['idle', 'talk', 'jump', 'swim', 'front', 'front_talk'])
def test_face_layers_follow_head(module, row):
    n = next(count for name, count, _ in module.ROWS if name == row)
    prefix = 'front_' if row.startswith('front') else ''
    for i in (0, n//2, n-1):
        with recorded_paint(paint=False) as record:
            image = module._render_frame(row, i, n)
        draws = {draw.name: draw for draw in record.ops_for(image)}
        head = draws[prefix+'head']
        for name in ('eyes', 'mouth'):
            draw = draws[prefix+name]
            assert draw.world == pytest.approx(head.world)
            assert draw.degrees == pytest.approx(head.degrees)
