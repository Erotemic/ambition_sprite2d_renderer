"""Independent pasta geology elevations: source, publication and silhouettes."""
import numpy as np
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_pasta_karst as kit


def test_registration():
    assert {t.name for t in load_module_targets('props','noodle_pasta_karst')} == set(kit.ART) == set(kit.ROLES)
    assert len(kit.ART)==12
    assert kit.ROLES['noodle_karst_near_vault']=='foreground'
    assert kit.ROLES['noodle_karst_ribbon_vault']=='backdrop'


@pytest.mark.parametrize('name', sorted(kit.ART))
def test_static_source_and_publication(name,tmp_path):
    a=kit.ART[name];im=a.assemble();pixels=np.asarray(im);alpha=pixels[...,3]
    assert im.size==a.size and alpha.max()==255
    assert not alpha[[0,-1],:].any() and not alpha[:,[0,-1]].any()
    assert im.tobytes()==a.assemble().tobytes()
    dense=a.preview_frame(2);da=np.asarray(dense)[...,3]
    assert dense.size==tuple(2*n for n in a.size)
    assert not da[[0,-1],:].any() and not da[:,[0,-1]].any()
    kit.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==a.size
    row,=meta['rows'];r,=row['rects'];x,y,w,h=(r[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        rebuilt=Image.new('RGBA',a.size)
        rebuilt.paste(atlas.crop((x,y,x+w,y+h)),tuple(r.get('off',(0,0))))
    mask=alpha>=128;actual=np.asarray(rebuilt)
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],pixels[mask])


def test_clear_vault_apertures_and_distinct_silhouettes():
    for name in ('ribbon_vault','near_vault'):
        a=np.asarray(kit.ART['noodle_karst_'+name].assemble())[...,3];h,w=a.shape
        assert a[int(.6*h):,int(.42*w):int(.60*w)].max()==0
        assert a[int(.06*h),w//2]==255
        assert .15<np.mean(a>=128)<.68
    p=kit.ART['noodle_karst_sheet_shelf'].assemble().getchannel('A')
    q=kit.ART['noodle_karst_sheet_overhang'].assemble().getchannel('A')
    assert np.mean(np.asarray(p)>=128)!=0
    assert np.mean((np.asarray(p)>=128)!=(np.asarray(q)>=128))>.10


def test_rotelle_holes_and_curtain_openings():
    a=np.asarray(kit.ART['noodle_temple_rotelle_medallion'].assemble())[...,3]
    assert a[62,62]==255
    assert a[48,34]==0
    assert .15<np.mean(a>=128)<.65
    for name in ('fettuccine_falls','vermicelli_falls'):
        a=np.asarray(kit.ART['noodle_karst_'+name].assemble())[...,3];h,w=a.shape
        assert np.mean(a[int(.4*h):int(.65*h)]==0)>.40
        assert np.mean(a>=128)>.03
