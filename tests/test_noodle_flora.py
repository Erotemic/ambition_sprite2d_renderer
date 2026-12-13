"""Static scenery publication contracts for edible Noodle woodland flora."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_flora as props
from ambition_sprite2d_renderer.targets.props.noodle_foodworks import raw


def test_registry():
    assert {target.name for target in load_module_targets('props', 'noodle_flora')} == set(props.ART)
    assert all(name.startswith('noodle_flora_') for name in props.ART)


@pytest.mark.parametrize('name', props.ART)
def test_static_sheet(name, tmp_path):
    spec = props.ART[name]
    source = spec.assemble()
    rgba = np.asarray(source)
    alpha = rgba[..., 3]
    assert source.size == spec.size
    assert alpha.max() == 255
    assert not alpha[[0, -1], :].any()
    assert not alpha[:, [0, -1]].any()
    assert source.getbbox()[3] <= spec.size[1]-4
    props.TARGETS[name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height']) == spec.size
    row, = meta['rows']
    assert row['animation'] == 'idle'
    rect, = row['rects']
    x,y,w,h = (rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        restored=Image.new('RGBA',spec.size)
        restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual=np.asarray(restored)
    mask=alpha>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],rgba[mask])


@pytest.mark.parametrize('name', ['giant_wheat_grove','basil_tree','broccoli_tree',
    'shiitake_canopy','hanging_bean_vines','spaghetti_willow','fizz_lilies','buttercup_meadow','giant_buttercup'])
def test_uncached_determinism(name):
    spec=props.ART['noodle_flora_'+name]
    before=spec.assemble().tobytes()
    raw.cache_clear()
    assert spec.assemble().tobytes()==before


def test_basil_variants_share_geometry():
    a,b=[np.asarray(props.ART['noodle_flora_'+name].assemble()) for name in ('basil_shrub','purple_basil_shrub')]
    assert np.array_equal(a[...,3],b[...,3])
    assert not np.array_equal(a,b)


def test_vine_arch_open_and_fizz_translucent():
    image=props.ART['noodle_flora_pea_vine_arch'].assemble()
    w,h=image.size
    assert image.getpixel((w//2,h-25))[3]==0
    alpha=np.asarray(props.ART['noodle_flora_soda_bubble_reeds'].assemble())[...,3]
    assert np.count_nonzero((alpha>45)&(alpha<210))>80


def test_buttercup_family_present():
    names = ('buttercup', 'buttercup_patch', 'buttercup_meadow', 'butter_pat_flower', 'giant_buttercup')
    frames = [props.ART['noodle_flora_'+name].assemble() for name in names]
    assert len({im.tobytes() for im in frames}) == len(names)
    for im in frames:
        rgba = np.asarray(im)
        gold = (rgba[...,0] > 205) & (rgba[...,1] > 145) & (rgba[...,2] < 160) & (rgba[...,3] > 220)
        assert gold.sum() > 30
