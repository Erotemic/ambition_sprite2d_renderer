"""Rotelle wheels have real openings and can be rotated about their axle."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.props import noodly_rotelle_mechanics as m
from ambition_sprite2d_renderer.targets.props import noodly_rotelle_wheel as w
from ambition_sprite2d_renderer.yaml_io import safe_load


def _alpha_at(image, center, radius, angle):
    x,y=center
    return image.getpixel((round(x+radius*math.cos(angle)),round(y+radius*math.sin(angle))))[3]


@pytest.mark.parametrize("phase", [0., 1/36, 5/36, 17/36])
def test_wagon_wheel_geometry(phase):
    # Inspect the actual alpha, not painted black recesses. Verify six
    # open windows, six spokes, the central bore, and the circular rim.
    c=m.Canvas(m.FRAME_SIZE)
    radius=38.
    theta=math.tau*phase
    m.draw_rotelle(c,m.CENTER,radius,theta)
    image=c.finish()
    assert image.getpixel((88,88))[3]==0
    for j in range(6):
        a=theta+j*math.tau/6
        assert _alpha_at(image,m.CENTER,.53*radius,a)>240
        assert _alpha_at(image,m.CENTER,.53*radius,a+math.pi/6)==0
    for j in range(72):
        a=j*math.tau/72
        assert _alpha_at(image,m.CENTER,.90*radius,a)>240
        assert _alpha_at(image,m.CENTER,1.05*radius,a)==0
    # At a native 32 px diameter the cutouts must still be visible.
    small=image.crop((48,48,128,128)).resize((34,34),Image.Resampling.BOX)
    for j in range(6):
        a=theta+(j+.5)*math.tau/6
        assert _alpha_at(small,(17,17),.53*16,a)<32


def test_targets_discovered(regen_roster):
    names=discover_all_targets().targets
    for name in (m.TARGET_NAME,w.TARGET_NAME):
        assert name in names
        assert name in regen_roster


def test_standalone_prop(tmp_path):
    paths=w.render(tmp_path/'wheel')
    assert len(paths)==7
    manifest=safe_load((tmp_path/'wheel'/f'{w.TARGET_NAME}_spritesheet.yaml').read_text())
    assert 'fx' not in manifest
    row=manifest['rows'][0]
    assert row['animation']=='idle' and row['frame_count']==1
    rect=row['rects'][0]
    assert (rect['w'],rect['h'])==w.FRAME_SIZE
    assert rect['anchors']['axle']=={'x':64.,'y':64.}
    assert rect['anchors']['origin']==rect['anchors']['axle']
    assert w.frame().getpixel((64,64))[3]==0
    assert Image.open(w.render_canonical(tmp_path/'canonical')).size==w.FRAME_SIZE


def test_catalog_publication(tmp_path):
    paths=m.render(tmp_path/'a')
    assert len(paths)==8
    manifest=safe_load((tmp_path/'a'/f'{m.TARGET_NAME}_spritesheet.yaml').read_text())
    assert manifest['fx']==m.FX
    page=Image.open(tmp_path/'a'/manifest['image']).convert('RGBA')
    for row in manifest['rows']:
        assert row['frame_count']==36
        for rect in row['rects']:
            assert (rect['w'],rect['h'])==m.FRAME_SIZE
            assert rect['anchors']['origin']=={'x':88.,'y':88.}
            assert not rect['effect']['clear_frame']
            x,y,width,height=(rect[k] for k in ('x','y','w','h'))
            alpha=page.crop((x,y,x+width,y+height)).getchannel('A')
            l,t,r,b=alpha.getbbox()
            assert 0<l<r<width and 0<t<b<height
    repeated=m.render(tmp_path/'b')
    assert {p.name:p.read_bytes() for p in paths}=={p.name:p.read_bytes() for p in repeated}
