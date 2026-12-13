"""Art and publication contracts for the Spaghetti Temple architecture kit."""
from functools import partial

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_temple_architecture as props
from ambition_sprite2d_renderer.targets.props.noodle_foodworks import p, raw


def test_registry():
    assert {target.name for target in load_module_targets('props', 'noodle_temple_architecture')} == set(props.ART)
    assert len(props.ART) == 35


@pytest.mark.parametrize('name', sorted(props.ART))
def test_sprite_contract(name):
    spec=props.ART[name]
    im=spec.assemble()
    alpha=np.asarray(im)[...,3]
    assert im.size==spec.size
    assert alpha.max()>=128
    assert not alpha[[0,-1],:].any()
    assert not alpha[:,[0,-1]].any()
    # Ground-aligned union bounds, including all sibling states.
    assert im.getbbox()[3]<=spec.size[1]-4
    assert spec.assemble().tobytes()==im.tobytes()


@pytest.mark.parametrize('names', [
    ('ravioli_stepping_stone','ravioli_stepping_stone_cracked'),
    ('fork_gate_closed','fork_gate_open'),
    ('soda_fountain_dry','soda_fountain_fizzing'),
    ('noodle_curtain_frame','noodle_curtain_loaded'),
])
def test_state_registration(names):
    a,b=(np.asarray(props.ART['noodle_temple_'+n].assemble()) for n in names)
    assert a.shape==b.shape
    assert not np.array_equal(a,b)
    assert np.array_equal(a[-12:],b[-12:])


def test_perforated_wall_and_fizz():
    cheese=np.asarray(props.ART['noodle_temple_perforated_cheese_wall'].assemble())[...,3]
    # Interior openings are genuinely transparent.
    assert np.count_nonzero(cheese[30:155,35:110]==0)>500
    fizz=np.asarray(props.ART['noodle_temple_soda_fizz_column'].assemble())[...,3]
    assert np.count_nonzero((fizz>32)&(fizz<240))>100


def test_uncached_repeat():
    name='noodle_temple_spaghetti_bridge'
    first=props.ART[name].assemble().tobytes()
    raw.cache_clear()
    assert props.ART[name].assemble().tobytes()==first


def test_sheet_roundtrip(tmp_path):
    name='noodle_temple_soda_fountain_fizzing'
    spec=props.ART[name]; pixels=np.asarray(spec.assemble())
    props.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    row,=meta['rows']; assert row['animation']=='idle'
    rect,=row['rects']; x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        restored=Image.new('RGBA',spec.size)
        restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual=np.asarray(restored); mask=pixels[...,3]>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],pixels[mask])


def test_lasagna_staircase_occlusion():
    # The base top and the lower steps' internal right faces overlap the
    # projected front of the food. These pixels must belong to the food.
    staircase = raw(partial(props.lasagna, steps=True))
    for i in range(3):
        x0 = -86 + 57 * i
        block = raw(partial(props.lasagna_block, x0=x0, x1=x0 + 57,
                            h0=8, h1=43 + 37 * i, d=43))
        for dx in (8, 23, 40):
            for h in (15, 23, 34):
                xy = tuple(map(round, p(x0 + dx, 0, h)))
                assert staircase.getpixel(xy) == block.getpixel(xy), (i, dx, h)
