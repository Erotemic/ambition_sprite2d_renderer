"""Check the staple ingredient art and sheet contract."""
from pathlib import Path

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_ingredients, noodle_proteins, noodle_staples as props


def test_staple_registry():
    registered = load_module_targets('props', 'noodle_staples')
    assert {target.name for target in registered} == set(props.ART)
    assert set(props.ART).isdisjoint(noodle_ingredients.ART | noodle_proteins.ART)
    catalog = Path(__file__).resolve().parents[3] / 'game/ambition_content/assets/data/prop_sheets/noodle.ron'
    if catalog.is_file():
        text = catalog.read_text()
        for name in (*noodle_ingredients.ART, *noodle_proteins.ART, *props.ART):
            assert text.count(f'"{name}"') == 1


@pytest.mark.parametrize('name', sorted(props.ART))
def test_staple_publication(name, tmp_path):
    spec = props.ART[name]
    first = spec.assemble()
    source = np.asarray(first)
    assert first.size == spec.size
    assert np.array_equal(source, np.asarray(spec.assemble()))
    alpha = source[..., 3]
    assert np.any(alpha >= 128)
    assert not alpha[[0, -1], :].any()
    assert not alpha[:, [0, -1]].any()
    assert first.getbbox()[3] == spec.size[1] - 4
    props.TARGETS[name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'], meta['frame_height']) == spec.size
    assert [r['animation'] for r in meta['rows']] == ['idle']
    rect, = meta['rows'][0]['rects']
    x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
    with Image.open(tmp_path / meta['image']) as atlas:
        restored = Image.new('RGBA', spec.size)
        restored.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get('off', (0, 0))))
    actual = np.asarray(restored)
    mask = alpha >= 128
    assert np.array_equal(actual[..., 3] >= 128, mask)
    assert np.array_equal(actual[mask], source[mask])


def test_dough_states():
    def alpha(name):
        im=props.ART['noodle_ingredient_dough_'+name].assemble()
        return im.getbbox()
    heights={name: alpha(name)[3]-alpha(name)[1] for name in ('lump','flattened','risen')}
    assert heights['flattened'] < heights['lump'] < heights['risen']


def test_burger_variants():
    burger=props.ART['noodle_ingredient_hamburger'].assemble()
    cheeseburger=props.ART['noodle_ingredient_cheeseburger'].assemble()
    assert burger.size == cheeseburger.size
    assert burger.tobytes() != cheeseburger.tobytes()
