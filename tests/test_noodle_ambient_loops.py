"""Animated ambient kit: stable logical geometry, loops, seams and publication."""
import numpy as np
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_ambient_loops as art
from ambition_sprite2d_renderer.targets.props import noodle_liquid_loops as liquid


def test_registry_and_budget():
    assert {t.name for t in load_module_targets('props','noodle_ambient_loops')}==set(art.SPECS)
    assert len(art.SPECS)==25 and art.FRAMES==8
    assert len(art.STATIC_COMPAT)==8
    assert sum(s.size[0]*s.size[1]*s.frame_count*4 for s in art.SPECS.values())<10*2**20
    assert {s.frame_ms for s in art.SPECS.values()}=={120,240}
    assert {name for name,s in art.SPECS.items() if s.frame_count==1}==set(art.STATIC_COMPAT)


@pytest.mark.parametrize('mat',('broth','butter','oil','lava','water'))
@pytest.mark.parametrize('density',(1,2))
def test_seam_and_periodic_waterline(mat,density):
    p=art.PALETTES[mat]
    for i in range(8):
        cap=np.array(art.SPECS[f'noodle_{mat}_wave_cap'].painter(i,density))
        body=np.array(art.body(i,density,material=mat))
        assert np.array_equal(cap[-1],body[0]) and np.array_equal(body[0],body[-1])
        assert not cap[0,:,3].any() and (body[...,3]==255).all()
        x=np.arange(128*density)/density
        assert np.allclose(liquid.waterline(x,liquid._phase(i),p),liquid.waterline(x+128,liquid._phase(i),p))


@pytest.mark.parametrize('name',sorted(set(art.SPECS)-set(art.STATIC_COMPAT)))
def test_frames_and_cycle(name):
    s=art.SPECS[name]
    frames=[art.source_frame(name,'idle',i)[0] for i in range(8)]
    assert all(im.size==s.size and im.mode=='RGBA' and im.getbbox() for im in frames)
    assert len({im.tobytes() for im in frames})==8
    assert s.painter(8).tobytes()==frames[0].tobytes()
    assert s.painter(-1).tobytes()==frames[-1].tobytes()
    high,logical=art.source_frame(name,'idle',3,2)
    assert high.size==tuple(2*n for n in s.size) and logical==s.size
    a=[np.asarray(im,dtype=float) for im in frames]
    diffs=[np.mean(abs(a[i]-a[(i+1)%8])) for i in range(8)]
    assert 0<diffs[-1]<=2.5*np.median(diffs)
    with pytest.raises(ValueError):art.source_frame(name,'idle',8)
    with pytest.raises(ValueError):art.source_frame(name,'other',0)


@pytest.mark.parametrize('name',('noodle_broth_wave_cap','noodle_butter_body','noodle_lava_body','noodle_waterfall_sheet','noodle_soda_terraces_animated','noodle_soda_fountain_animated'))
def test_published_loop_roundtrip(name,tmp_path):
    s=art.SPECS[name];art.TARGETS[name]['render'](tmp_path)
    data=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (data['frame_width'],data['frame_height'])==s.size
    row,=data['rows'];assert row['looping'] and row['animation']=='idle'
    assert row['frame_count']==8 and row['duration_ms']==s.frame_ms
    with Image.open(tmp_path/data['image']) as atlas:
        for i,r in enumerate(row['rects']):
            x,y,w,h=(r[k] for k in ('x','y','w','h'))
            a=np.asarray(art.source_frame(name,'idle',i)[0]);b=np.asarray(atlas.crop((x,y,x+w,y+h)).convert('RGBA'))
            assert (w,h)==s.size and np.array_equal(a[...,3],b[...,3])
            assert np.array_equal(a[a[...,3]>0],b[a[...,3]>0])


@pytest.mark.parametrize('name', sorted(art.STATIC_COMPAT))
def test_legacy_sway_is_static_and_publishes_one_frame(name,tmp_path):
    module, base, role, anchor = art.STATIC_COMPAT[name]
    spec = art.SPECS[name]
    original = module.ART[base]
    assert spec.size == original.size and spec.role == role and spec.anchor == anchor
    assert spec.frame_count == 1
    expected = original.assemble()
    for i in range(8):
        im, size = art.source_frame(name,'idle',i)
        assert size == spec.size and im.tobytes() == expected.tobytes()
    dense, size = art.source_frame(name,'idle',7,2)
    assert size == spec.size and dense.tobytes() == original.preview_frame(2).tobytes()
    art.TARGETS[name]['render'](tmp_path)
    data = yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    row, = data['rows']
    assert row['animation'] == 'idle' and row['frame_count'] == 1
    assert not row['looping']
    assert (data['frame_width'],data['frame_height']) == spec.size
    with Image.open(tmp_path/data['image']) as atlas:
        r, = row['rects']; x,y,w,h = (r[k] for k in ('x','y','w','h'))
        a = np.asarray(expected); b = np.asarray(atlas.crop((x,y,x+w,y+h)).convert('RGBA'))
        assert np.array_equal(a[...,3],b[...,3])
        assert np.array_equal(a[a[...,3]>0],b[a[...,3]>0])
