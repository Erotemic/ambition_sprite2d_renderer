"""Check the finished dish and pasta art and sheet contract."""
from pathlib import Path

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_ingredients, noodle_proteins, noodle_staples, noodle_dishes as props


def test_dish_registry():
    registered = load_module_targets('props', 'noodle_dishes')
    assert {target.name for target in registered} == set(props.ART)
    assert set(props.ART).isdisjoint(noodle_ingredients.ART | noodle_proteins.ART | noodle_staples.ART)
    catalog = Path(__file__).resolve().parents[3] / 'game/ambition_content/assets/data/prop_sheets/noodle.ron'
    if catalog.is_file():
        text = catalog.read_text()
        for name in (*noodle_ingredients.ART, *noodle_proteins.ART, *noodle_staples.ART, *props.ART):
            assert text.count(f'"{name}"') == 1


@pytest.mark.parametrize('name', sorted(props.ART))
def test_dish_publication(name, tmp_path):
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



def test_distinct_preparation_states():
    for a, b in (('noodle_ingredient_gyoza', 'noodle_ingredient_gyoza_fried'),
                 ('noodle_ingredient_bao', 'noodle_ingredient_soup_dumpling'),
                 ('noodle_dish_yakisoba', 'noodle_dish_chow_mein'),
                 ('noodle_dish_shoyu_ramen', 'noodle_dish_tonkotsu_ramen')):
        assert props.ART[a].assemble().tobytes() != props.ART[b].assemble().tobytes()


def test_tortellini_aperture():
    from PIL import ImageDraw
    alpha = props.ART['noodle_ingredient_tortellini'].assemble().getchannel('A')
    binary = alpha.point(lambda v: 255 if v >= 128 else 0)
    ImageDraw.floodfill(binary, (0, 0), 128)
    assert np.count_nonzero(np.asarray(binary) == 0) > 30
