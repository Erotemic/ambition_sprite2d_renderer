"""Publication and geometry contracts for the natural Noodle Temple kit."""

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_temple_terrain as props
from ambition_sprite2d_renderer.targets.props.noodle_foodworks import raw


def test_registry():
    assert {t.name for t in load_module_targets('props', 'noodle_temple_terrain')} == set(props.ART)
    assert len(props.ART) == 37
    assert all(name.startswith('noodle_terrain_') for name in props.ART)


@pytest.mark.parametrize('name', props.ART)
def test_sprite_sheet(name, tmp_path):
    spec = props.ART[name]
    image = spec.assemble()
    pixels = np.asarray(image)
    alpha = pixels[...,3]
    assert image.size == spec.size
    assert alpha.max() == 255
    assert not alpha[[0,-1],:].any()
    assert not alpha[:,[0,-1]].any()
    assert image.getbbox()[3] <= spec.size[1]-4
    assert image.tobytes() == spec.assemble().tobytes()
    props.TARGETS[name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height']) == spec.size
    row, = meta['rows']
    assert row['animation'] == 'idle'
    rect, = row['rects']
    x,y,w,h = (rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        restored = Image.new('RGBA',spec.size)
        restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual = np.asarray(restored)
    mask = alpha >= 128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],pixels[mask])


@pytest.mark.parametrize('base,other', [('soda_pool_quiet','soda_pool_fizzy'),
    ('soda_vent_quiet','soda_vent_fizzing')])
def test_spring_registration(base,other):
    a,b = [np.asarray(props.ART['noodle_terrain_'+n].assemble()) for n in (base,other)]
    assert a.shape == b.shape
    assert not np.array_equal(a,b)
    # State changes do not move the underlying mineral pedestal.
    assert np.array_equal(a[-12:],b[-12:])


def test_tunnel_and_arch_openings():
    tube = raw(props.tube_cavern)
    assert tube.getpixel((99,151))[3] == 0
    assert tube.getpixel((95,98))[3] >= 128
    for kind in ('macaroni','shell','cheese'):
        from functools import partial
        arch = raw(partial(props.natural_arch,kind=kind))
        assert arch.getpixel((144,180))[3] == 0
        assert arch.getpixel((50,185))[3] >= 128


def test_fizz_is_translucent():
    a=np.asarray(props.ART['noodle_terrain_soda_vent_fizzing'].assemble())[...,3]
    assert np.count_nonzero((a>40)&(a<220)) > 100


def test_uncached_repeat():
    for name in ('tangled_noodle_roots','soda_spring_terraces','sugar_geode','white_lasagna_cliff'):
        spec=props.ART['noodle_terrain_'+name]
        first=spec.assemble().tobytes()
        raw.cache_clear()
        assert spec.assemble().tobytes() == first
