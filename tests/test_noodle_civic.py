"""Publication, registration and artwork invariants for the civic prop kit."""
from functools import partial

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_civic as props
from ambition_sprite2d_renderer.targets.props.noodle_foodworks import raw


def test_registry():
    assert {t.name for t in load_module_targets('props', 'noodle_civic')} == set(props.ART)
    assert len(props.ART) == 33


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
    assert image.getbbox()[3] == spec.size[1] - 4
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


@pytest.mark.parametrize('pair', [group[2] for group in props.GROUPS if len(group[2]) == 2])
def test_state_registration(pair):
    (name_a, fn_a), (name_b, fn_b) = pair
    a, b = [np.asarray(props.ART['noodle_civic_'+n].assemble()) for n in (name_a, name_b)]
    assert a.shape == b.shape
    assert not np.array_equal(a,b)
    # Same union crop and ground position for all peers, including decorations
    # that may extend past the underlying architecture.
    ra, rb = raw(fn_a), raw(fn_b)
    ba, bb = ra.getbbox(), rb.getbbox()
    bounds = (min(ba[0],bb[0]),min(ba[1],bb[1]),max(ba[2],bb[2]),max(ba[3],bb[3]))
    h,w = a.shape[:2]
    for actual, source in ((a,ra),(b,rb)):
        expected = Image.new('RGBA',(w,h))
        crop = source.crop(bounds)
        expected.alpha_composite(crop,((w-crop.width)//2,h-4-crop.height))
        assert np.array_equal(actual, np.asarray(expected))


def test_bridge_opening():
    im = raw(props.arch_bridge)
    x,y = props.p(0,0,15)
    assert im.getpixel((round(x),round(y)))[3] == 0


def test_garland_opening():
    im = raw(props.garland_arch)
    x,y = props.p(0,0,30)
    assert im.getpixel((round(x),round(y)))[3] == 0


def test_bell_tower_opening_and_bell():
    x,y = props.p(0,17,129)
    xy = round(x),round(y)
    assert raw(props.bell_tower).getpixel(xy)[3] >= 128
    assert raw(partial(props.bell_tower,with_bell=False)).getpixel(xy)[3] == 0


def test_umbrella_has_solid_canopy():
    # Regression against a self-intersecting panel path that left bare ribs.
    from ambition_sprite2d_renderer.authoring.common_draw import Canvas
    c=Canvas((312,268),super_scale=3)
    props.umbrella(c,0,30,40)
    im=c.finish()
    x,y=props.p(0,30,122)
    for dx in (-11,-5,5,11):
        assert im.getpixel((round(x+dx),round(y+3)))[3] >= 128


@pytest.mark.parametrize('name', ['plaza_fountain_fizzing','noodle_hero_statue','market_awning_stall','soda_garden_trellis','music_gazebo'])
def test_uncached_determinism(name):
    spec=props.ART['noodle_civic_'+name]
    before=spec.assemble().tobytes()
    raw.cache_clear()
    assert before == spec.assemble().tobytes()
