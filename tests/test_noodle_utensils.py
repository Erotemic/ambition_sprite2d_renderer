"""Perforated utensil art and the rigid-jaw publication contract."""
import math

import numpy as np
from PIL import Image
import pytest
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges
from ambition_sprite2d_renderer.targets.props import noodle_utensils as u
from ambition_sprite2d_renderer.yaml_io import safe_load


def test_discovery():
    assert {t.name for t in load_module_targets('props','noodle_utensils')} == set(u.UTENSILS)


def _same_pixels(a,b):
    a,b=np.asarray(a),np.asarray(b)
    assert np.array_equal(a[...,3],b[...,3])
    assert np.array_equal(a[a[...,3]>0],b[b[...,3]>0])


@pytest.mark.parametrize('name',u.UTENSILS)
def test_every_frame_publishes_exactly(name,tmp_path):
    spec=u.UTENSILS[name]
    u.render(name,tmp_path)
    meta=safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    atlas=Image.open(tmp_path/meta['image']).convert('RGBA')
    for row,(animation,n,ms) in zip(meta['rows'],spec.rows,strict=True):
        assert (row['animation'],len(row['rects']),row['duration_ms'])==(animation,n,ms)
        for i,rect in enumerate(row['rects']):
            source=spec.draw(animation,i,n)
            assert source.getbbox()
            assert not clipped_frame_edges(source)
            assert not np.asarray(source.getchannel('A'))[[0,-1],:].any()
            assert not np.asarray(source.getchannel('A'))[:,[0,-1]].any()
            assert rect['anchors']=={k:{'x':round(x,2),'y':round(y,2)}
                                   for k,(x,y) in spec.anchors(animation,i,n).items()}
            x,y,w,h=(rect[k] for k in ('x','y','w','h'))
            restored=Image.new('RGBA',spec.size)
            restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
            _same_pixels(restored,source)
    _same_pixels(Image.open(tmp_path/f'{name}_canonical_transparent.png').convert('RGBA'),spec.draw('idle',0,1))


def test_fork_has_four_connected_tines_with_three_open_slots():
    a=np.asarray(u.draw_fork().getchannel('A'))
    for x in (124,136,144):
        active=np.flatnonzero(np.diff(np.r_[False,a[:,x]>=128,False]))
        assert len(active)==8, (x,active)
    assert a[32,35]>200 and a[32,81]>200
    # Each tine joins the common neck, not an independently floating rod.
    for y in (16,26.7,37.3,48):
        assert a[round(y),111]>=128


@pytest.mark.parametrize('helmet',[False,True])
def test_colander_is_hollow_with_real_perforations_and_handle_openings(helmet):
    im=u.draw_colander(helmet)
    a=np.asarray(im.getchannel('A'))
    for x in (14,118):
        assert a[47,x]>=180  # the two grips sit on the steel handle
    for x in (25,107):
        assert a[46,x]<8  # open center of each handle
    # Count interior transparent pixels within a central strip that is
    # solid metal except for the modeled perforations.
    area=a[42:62,40:92] if not helmet else a[28:52,40:92]
    assert np.count_nonzero(area<20)>=5
    assert np.count_nonzero(area>200)>area.size*.65


def test_tongs_close_rigidly_and_reopen_without_morphing():
    spec=u.UTENSILS['noodle_pasta_tongs']
    frames=[spec.anchors('close',i,7) for i in range(7)]
    gaps=[]
    for anchors in frames:
        assert anchors['pivot']==u.TONG_PIVOT
        assert anchors['grip']==u.TONG_GRIP
        for key in ('jaw_upper','jaw_lower'):
            assert math.dist(anchors[key],u.TONG_PIVOT)==pytest.approx(math.hypot(127,6))
        gaps.append(anchors['jaw_lower'][1]-anchors['jaw_upper'][1])
    assert all(a>b for a,b in zip(gaps,gaps[1:]))
    for i in range(7):
        _same_pixels(spec.draw('close',i,7),spec.draw('open',6-i,7))
        im=np.asarray(spec.draw('close',i,7).getchannel('A'))
        for key in ('grip_upper','grip_lower','pivot'):
            x,y=frames[i][key]
            assert im[round(y),round(x)]>=180
    _same_pixels(spec.draw('idle',0,1),spec.draw('close',0,7))
    _same_pixels(spec.draw('closed',0,1),spec.draw('close',6,7))
    # At zero angle the two scalloped gripping edges meet at their peaks.
    a=np.asarray(u.draw_tongs(u.TONG_CLOSED).getchannel('A'))
    assert np.max(a[56,110:145])>=128
