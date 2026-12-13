"""Representative static foodworks sheet and state-registration contracts."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_foodworks as props


def test_discovery():
    assert {target.name for target in load_module_targets('props','noodle_foodworks')} == set(props.ART)


@pytest.mark.parametrize('suffix', ('ravioli_crimper_lowered','belt_incline','catwalk_open','inspection_hatch_open'))
def test_sheet_roundtrip(suffix,tmp_path):
    name='noodle_foodworks_'+suffix
    spec=props.ART[name]
    source=spec.assemble(); pixels=np.asarray(source)
    assert source.tobytes()==spec.assemble().tobytes()
    assert not pixels[[0,-1],:,3].any()
    assert not pixels[:,[0,-1],3].any()
    props.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    row,=meta['rows']; assert row['animation']=='idle'
    rect,=row['rects']; x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        reconstructed=Image.new('RGBA',spec.size)
        reconstructed.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual=np.asarray(reconstructed); mask=pixels[...,3]>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],pixels[mask])


@pytest.mark.parametrize('a,b', (('ravioli_crimper_raised','ravioli_crimper_lowered'),('feed_hopper_empty','feed_hopper_grain'),('grain_silo_empty','grain_silo_full'),('belt_straight','belt_loaded_nests'),('dough_sheeter','dough_sheeter_loaded')))
def test_ground_registration(a,b):
    a,b=(props.ART['noodle_foodworks_'+name].assemble() for name in (a,b))
    assert a.size==b.size
    assert a.tobytes()!=b.tobytes()
    assert np.array_equal(np.asarray(a)[-12:],np.asarray(b)[-12:])
