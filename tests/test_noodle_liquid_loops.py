"""Fixed-canvas tile seams, periodic motion, and real sheet publication."""
import numpy as np
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_liquid_loops as art


def test_registered_targets_and_fixed_budget():
    assert {t.name for t in load_module_targets('props','noodle_liquid_loops')} == set(art.SPECS)
    assert art.FRAMES==8 and art.FRAME_MS==120
    # No atlas cost scales with the lake's world extent or number of repeats.
    assert sum(w*h*art.FRAMES for (w,h),_ in art.SPECS.values())==428032


@pytest.mark.parametrize('density',(1,2))
def test_tile_seams_and_waterline(density):
    for i in range(art.FRAMES):
        a=np.asarray(art.wave_cap(i,density));b=np.asarray(art.liquid_body(i,density))
        assert a.shape==(art.CAP_HEIGHT*density,art.PERIOD*density,4)
        assert np.array_equal(a[-1],b[0]) and np.array_equal(b[-1],b[0])
        assert np.all(b[...,3]==255) and not a[0,:,3].any()
        assert np.all(a[-1,:,3]==255)
        # A periodic analytic waterline has no jump at a tile boundary.
        x=np.arange(art.PERIOD*density)/density;p=art._phase(i)
        assert np.allclose(art.waterline(x,p),art.waterline(x+art.PERIOD,p))
        # Foam overlaps the crest and has no ink at the body seam.
        f=np.asarray(art.foam_strip(i,density));assert f[...,3].max()>100
        assert not f[-1,:,3].any()


@pytest.mark.parametrize('name',sorted(art.SPECS))
def test_loop_motion_and_publication(name,tmp_path):
    size,painter=art.SPECS[name]
    frames=[art.source_frame(name,'idle',i)[0] for i in range(art.FRAMES)]
    assert len({im.tobytes() for im in frames})==art.FRAMES
    assert painter(art.FRAMES).tobytes()==frames[0].tobytes()
    assert painter(-1).tobytes()==frames[-1].tobytes()
    high,logical=art.source_frame(name,'idle',3,2)
    assert logical==size and high.size==tuple(2*n for n in size)
    with pytest.raises(ValueError): art.source_frame(name,'idle',art.FRAMES)
    with pytest.raises(ValueError): art.source_frame(name,'other',0)
    # Adjacent frames and wraparound have comparable changes, not an abrupt
    # restart or a duplicated final frame.
    arrays=[np.asarray(im,dtype=float) for im in frames]
    diffs=[np.mean(abs(arrays[i]-arrays[(i+1)%art.FRAMES])) for i in range(art.FRAMES)]
    assert 0<diffs[-1]<=2.5*np.median(diffs)
    art.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==size
    row,=meta['rows'];assert row['animation']=='idle' and row['looping']
    assert row['frame_count']==art.FRAMES and row['duration_ms']==art.FRAME_MS
    with Image.open(tmp_path/meta['image']) as atlas:
        for rect,frame in zip(row['rects'],frames):
            x,y,w,h=(rect[k] for k in ('x','y','w','h'))
            assert (w,h)==size
            b=np.asarray(atlas.crop((x,y,x+w,y+h)).convert('RGBA'));a=np.asarray(frame)
            # Transparent RGB can be sanitized by publication. Visible pixels
            # and exact edge alpha must round-trip.
            assert np.array_equal(a[...,3],b[...,3])
            assert np.array_equal(a[a[...,3]>0],b[a[...,3]>0])
    if name.endswith(('wave_cap','foam_strip')):
        assert all(r['anchors']['surface']['y']==art.WATERLINE for r in row['rects'])
