"""Check the static publication contract and actual openwork silhouettes."""
import numpy as np
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_temple_sanctuary as kit


def test_registration():
    assert {t.name for t in load_module_targets('props','noodle_temple_sanctuary')}==set(kit.ART)==set(kit.ROLES)


@pytest.mark.parametrize('name', sorted(kit.ART))
def test_static_publication(name,tmp_path):
    art=kit.ART[name];im=art.assemble();a=np.asarray(im)
    assert im.size==art.size and a[...,3].max()==255
    assert not a[[0,-1],:,3].any() and not a[:,[0,-1],3].any()
    assert im.tobytes()==art.assemble().tobytes()
    dense=art.preview_frame(2);da=np.asarray(dense)
    assert dense.size==tuple(2*n for n in art.size)
    assert not da[[0,-1],:,3].any() and not da[:,[0,-1],3].any()
    kit.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==art.size
    row,=meta['rows'];r,=row['rects'];x,y,w,h=(r[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        rebuilt=Image.new('RGBA',art.size)
        rebuilt.paste(atlas.crop((x,y,x+w,y+h)),tuple(r.get('off',(0,0))))
    actual=np.asarray(rebuilt);mask=a[...,3]>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],a[mask])


def test_openwork():
    a=np.asarray(kit.ART['noodle_sanctuary_monumental_arch'].assemble())[...,3]
    assert a[320:490,190:530].max()==0
    assert a[45,360]>200
    assert a[470,50]>200 and a[470,670]>200
    a=np.asarray(kit.ART['noodle_sanctuary_colander_window'].assemble())[...,3]
    assert a[104,104]==0
    assert a[104,119]>200
    assert a[104,180]>200
