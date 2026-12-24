"""Check the static ingredient art and its sheet contract."""
from pathlib import Path

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_ingredients as props


def test_ingredient_registry():
    registered = load_module_targets('props', 'noodle_ingredients')
    assert {target.name for target in registered} == set(props.ART)
    catalog = Path(__file__).resolve().parents[3] / 'game/ambition_content/assets/data/prop_sheets/noodle.ron'
    if catalog.is_file():
        text = catalog.read_text()
        for name in props.ART:
            assert text.count(f'"{name}"') == 1


@pytest.mark.parametrize('name', sorted(props.ART))
def test_ingredient_publication(name, tmp_path):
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


def test_pepper_ring_has_open_center():
    im = props.ART['noodle_ingredient_pepper_ring'].assemble()
    x0,y0,x1,y1 = im.getbbox()
    assert im.getpixel(((x0+x1)//2,(y0+y1)//2))[3] == 0
