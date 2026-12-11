"""Keep the dog collars wrapped around the neck, not just under the jaw."""
import re
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.targets.characters import _house_dog, evil_attack_hound, evil_spectral_wolf

DATA = Path(_house_dog.__file__).resolve().parents[2] / 'data' / 'characters'
SVG = '{http://www.w3.org/2000/svg}'


def neck(target, suffix='side'):
    root = ET.parse(DATA / target / f'{target}_{suffix}.svg').getroot()
    return next(group for group in root.iter(SVG + 'g') if group.get('id') == 'neck')


@pytest.mark.parametrize('target,leather', [
    ('dog_bezoar', '#905d37'),
    ('companion_dog', '#38787a'),
    ('dog_roadie', '#81583c'),
    ('evil_attack_hound', '#151416'),
    ('evil_spectral_wolf', '#151416'),
])
def test_collar_spans_dorsal_neck_to_throat(target, leather):
    part = neck(target)
    assert part.get('data-rig-part') == 'neck'
    band = next(p for p in part.iter(SVG + 'path') if p.get('fill') == leather)
    d = band.get('d')
    assert d.rstrip().endswith('Z')
    coordinates = [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?', d)]
    ys = coordinates[1::2]
    assert min(ys) <= 221
    assert max(ys) >= 275
    assert max(ys) - min(ys) >= 65


@pytest.mark.parametrize('target', ['companion_dog', 'dog_roadie', 'dog_bezoar', 'dog_honey',
                                    'evil_attack_hound', 'evil_spectral_wolf'])
@pytest.mark.parametrize('row', ['idle', 'run', 'voice'])
def test_collar_renders_with_neck_pose(target, row):
    hounds = {'evil_attack_hound': evil_attack_hound, 'evil_spectral_wolf': evil_spectral_wolf}
    if target in hounds:
        doc = hounds[target]._doc()
        row = 'taunt' if row == 'voice' else row
    else:
        doc = _house_dog.doc(target)
        row = 'bark' if row == 'voice' else row
    im = doc.render_at(row, .5, scale=2)
    assert im.getchannel('A').getbbox() is not None
