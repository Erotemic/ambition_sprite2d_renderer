"""Static settlement art and publication contracts."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_civilization as props
from ambition_sprite2d_renderer.targets.props.noodle_foodworks import raw


def test_registry():
    assert {t.name for t in load_module_targets('props', 'noodle_civilization')} == set(props.ART)
    assert len(props.ART) == 47
    assert all(name.startswith('noodle_civilization_') for name in props.ART)


@pytest.mark.parametrize('name', props.ART)
def test_sprite_sheet(name, tmp_path):
    spec = props.ART[name]
    image = spec.assemble()
    pixels = np.asarray(image)
    alpha = pixels[..., 3]
    assert image.size == spec.size
    assert alpha.max() == 255
    assert not alpha[[0, -1], :].any()
    assert not alpha[:, [0, -1]].any()
    assert image.getbbox()[3] <= spec.size[1] - 4
    props.TARGETS[name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'], meta['frame_height']) == spec.size
    row, = meta['rows']
    assert row['animation'] == 'idle'
    rect, = row['rects']
    x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
    with Image.open(tmp_path / meta['image']) as atlas:
        restored = Image.new('RGBA', spec.size)
        restored.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get('off', (0, 0))))
    actual = np.asarray(restored)
    mask = alpha >= 128
    assert np.array_equal(actual[..., 3] >= 128, mask)
    assert np.array_equal(actual[mask], pixels[mask])


@pytest.mark.parametrize('pair', [('civic_fountain_quiet', 'civic_fountain_fizzing'),
    ('macaroni_aqueduct_dry', 'macaroni_aqueduct_filled'),
    ('spaghetti_gate_closed', 'spaghetti_gate_open'),
    ('wheat_windmill', 'wheat_windmill_quarter_turn'),
    ('farm_cart_empty', 'farm_cart_grain')])
def test_state_registration(pair):
    a,b = [np.asarray(props.ART['noodle_civilization_'+n].assemble()) for n in pair]
    assert a.shape == b.shape
    assert np.array_equal(a[-7:], b[-7:])
    assert not np.array_equal(a,b)


def test_aqueduct_openings():
    im = raw(props.aqueduct)
    for x in (-41,41):
        a,b = props.p(x, 0, 35)
        assert im.getpixel((round(a),round(b)))[3] == 0


def test_gate_opening():
    from functools import partial
    a,b = props.p(0,0,37)
    xy = round(a),round(b)
    assert raw(partial(props.fence,gate=True)).getpixel(xy)[3] >= 128
    assert raw(partial(props.fence,gate=True,opened=True)).getpixel(xy)[3] == 0


@pytest.mark.parametrize('name', ['bread_loaf_cottage','teapot_house','stacked_bowl_tower','civic_fountain_fizzing','wheat_windmill','buttercup_window_planter'])
def test_uncached_determinism(name):
    spec = props.ART['noodle_civilization_'+name]
    before = spec.assemble().tobytes()
    raw.cache_clear()
    assert spec.assemble().tobytes() == before
