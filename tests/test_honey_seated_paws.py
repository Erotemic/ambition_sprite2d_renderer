"""Honey's seated hock correction must not introduce a paw-angle pop."""
import pytest
from ambition_sprite2d_renderer.targets.characters import _house_dog

@pytest.mark.parametrize('left_side', [False, True])
def test_honey_seated_paws(left_side):
    doc = _house_dog.doc('dog_honey', left_side)
    for row in ('sit_down', 'sit_idle', 'stand_up'):
        for i in range(25):
            world, _ = doc.solve(row, i / 24)
            for side in ('near', 'far'):
                assert world[f'{side}_hind_paw'].angle == pytest.approx(0., abs=1e-5)
    for source, t, dest, u in [('sit_down', 1., 'sit_idle', 0.), ('sit_idle', 0., 'stand_up', 0.)]:
        a, _ = doc.solve(source, t)
        b, _ = doc.solve(dest, u)
        for side in ('near', 'far'):
            for part in ('hind_lower', 'hind_paw'):
                name = f'{side}_{part}'
                assert a[name].origin == pytest.approx(b[name].origin, abs=1e-5)
                assert a[name].angle == pytest.approx(b[name].angle, abs=1e-5)
