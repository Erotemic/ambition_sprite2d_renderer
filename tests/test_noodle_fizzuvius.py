"""Landmark publication and geometry invariants."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.authoring.common_draw import Canvas
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_fizzuvius as props
from ambition_sprite2d_renderer.targets.props.noodle_foodworks import raw


def test_registry():
    assert {t.name for t in load_module_targets('props','noodle_fizzuvius')} == set(props.ART)
    assert len(props.ART) == 9


@pytest.mark.parametrize('name', props.ART)
def test_sheet(name,tmp_path):
    spec=props.ART[name]; image=spec.assemble(); pixels=np.asarray(image); alpha=pixels[...,3]
    assert image.size==spec.size and alpha.max()==255
    assert not alpha[[0,-1],:].any() and not alpha[:,[0,-1]].any()
    assert image.getbbox()[3]==spec.size[1]-4
    props.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    row,=meta['rows']; assert row['animation']=='idle'
    rect,=row['rects']; x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        out=Image.new('RGBA',spec.size)
        out.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual=np.asarray(out); mask=alpha>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],pixels[mask])


@pytest.mark.parametrize('pair',[g[2] for g in props.GROUPS if len(g[2])==2])
def test_state_registration(pair):
    (na,fa),(nb,fb)=pair
    a,b=[props.ART['noodle_fizzuvius_'+n].assemble() for n in (na,nb)]
    assert a.size==b.size and a.tobytes()!=b.tobytes()
    ra,rb=raw(fa),raw(fb); ba,bb=ra.getbbox(),rb.getbbox()
    bounds=(min(ba[0],bb[0]),min(ba[1],bb[1]),max(ba[2],bb[2]),max(ba[3],bb[3]))
    w,h=a.size
    for actual,source in ((a,ra),(b,rb)):
        expected=Image.new('RGBA',(w,h)); crop=source.crop(bounds)
        expected.alpha_composite(crop,((w-crop.width)//2,h-4-crop.height))
        assert actual.tobytes()==expected.tobytes()


def test_open_gateway_and_bridge():
    for draw,xyz in ((props.shell_gateway,(0,10,40)),(props.ribbon_bridge,(0,10,10))):
        im=raw(draw); x,y=props.p(*xyz)
        assert im.getpixel((round(x),round(y)))[3]==0


def test_translucent_bubble_does_not_punch_hole():
    c=Canvas((40,40),super_scale=3)
    c.poly([(2,2),(38,2),(38,38),(2,38)],'#b2f0ec',None)
    props.bubble(c,20,20,6)
    assert c.finish().getpixel((20,20))[3]==255
    empty=Canvas((40,40),super_scale=3)
    props.bubble(empty,20,20,6)
    assert 0<empty.finish().getpixel((20,20))[3]<255


@pytest.mark.parametrize('name',props.ART)
def test_determinism(name):
    spec=props.ART[name]; first=spec.assemble().tobytes()
    raw.cache_clear(); assert first==spec.assemble().tobytes()
