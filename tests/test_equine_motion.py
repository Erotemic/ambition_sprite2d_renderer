import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.authoring.rig import add, rotate_point
from ambition_sprite2d_renderer.targets.characters import horse, kelpie, unicorn


def recorded_parts(target, row, frame, count, **options):
    with recorded_paint(paint=False) as record:
        image = target.render_frame(row, frame, count, **options)
    return {op.name: op for op in record.ops_for(image)}


def placement(op):
    return op.world, op.degrees, op.scale_x, op.scale_y, op.pivot, op.parent


@pytest.mark.parametrize('target', [horse, kelpie, unicorn])
def test_equine_fire_uses_its_own_phase_and_keeps_its_mounts(target):
    first = recorded_parts(target, 'ignited_walk', 4, 12, fire_phase=.12)
    later = recorded_parts(target, 'ignited_walk', 4, 12, fire_phase=.32)
    order = list(first)
    assert order == list(later)
    flame_names = {name for name in first if name.startswith('fire_')}
    assert 'fire_near_fore_hoof' in flame_names
    assert ('fire_horn' in flame_names) == (target is unicorn)
    for index, (name, op) in enumerate(first.items()):
        other = later[name]
        if name in flame_names:
            assert (op.world, op.degrees, op.parent) == (other.world, other.degrees, other.parent)
            assert order[index + 1] == op.parent
        else:
            assert placement(op) == placement(other)
            assert op.sprite.tobytes() == other.sprite.tobytes()
    assert any(first[name].sprite.tobytes() != later[name].sprite.tobytes() for name in flame_names)
    hoof = first['near_fore_hoof']
    flame = first['fire_near_fore_hoof']
    assert flame.world == pytest.approx(add(hoof.world, rotate_point((0, 1), hoof.degrees)), abs=.18)
    assert hoof.parent == 'near_fore_cannon'
    assert first['tail_tip'].parent == ('tail_mid' if target is kelpie else 'tail_root')
    assert first['mane_1'].parent == 'neck'


def test_ignition_at_a_held_body_frame():
    before = recorded_parts(kelpie, 'ignite', 5, 12, fire_phase=0.)
    lit = recorded_parts(kelpie, 'ignite', 5, 12, fire_phase=1.)
    before_again = recorded_parts(kelpie, 'ignite', 5, 12, fire_phase=0.)
    assert 'fire_tail_fluke' in lit and 'fire_tail_fluke' not in before
    assert lit['fire_tail_fluke'].parent == 'tail_fluke'
    assert lit['tail_fluke'].parent == 'tail_tip'
    assert list(before) == list(before_again)
    for name, op in before.items():
        assert placement(op) == placement(lit[name]) == placement(before_again[name])
        assert op.sprite.tobytes() == lit[name].sprite.tobytes() == before_again[name].sprite.tobytes()
