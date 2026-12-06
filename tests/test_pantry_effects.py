"""Pantry material geometry, placement, and animation contracts."""
import math

import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.pantry_effects import CUT, drizzle_center, snap_seams
from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges
from ambition_sprite2d_renderer.targets.props import noodle_vfx as fx

NEW_ROWS = ('butter_sizzle','butter_skid','breadstick_snap','breadstick_burst',
            'garlic_burst','garlic_peel','olive_oil_splash','olive_oil_drizzle')


def test_matching_fracture_contours_separate_without_stretching():
    origin=(64.,64.)
    a,b=snap_seams(origin,0.)
    assert a==b
    expected=[math.dist(a,b) for a,b in zip(CUT,CUT[1:])]
    for p in np.linspace(0,1,51):
        left,right=snap_seams(origin,float(p))
        for seam in (left,right):
            assert [math.dist(a,b) for a,b in zip(seam,seam[1:])]==pytest.approx(np.array(expected)*5.2)
        if p>.1:
            assert max(x for x,y in left)<min(x for x,y in right)


def test_oil_stream_is_continuous_and_anchored():
    origin=fx._origin_for('olive_oil_drizzle')
    for p in np.linspace(0,1,21):
        assert drizzle_center(origin,0,p)==pytest.approx((origin[0]-12,origin[1]-83))
        assert drizzle_center(origin,1,p)==pytest.approx(origin)
        for u in np.linspace(0,1,13):
            assert drizzle_center(origin,u,p)==pytest.approx(drizzle_center(origin,u,p+1))
    assert fx.EFFECT_SPECS['olive_oil_drizzle']['loop']


def test_skid_trails_behind_mirrorable_forward_contact():
    spec=fx.EFFECT_SPECS['butter_skid']
    assert spec['mirror_x'] and spec['orientation']=='positive_x_is_forward'
    n=next(n for name,n,_ in fx.ROWS if name=='butter_skid')
    frame=fx._draw_frame('butter_skid',n//3,n)
    alpha=np.asarray(frame.getchannel('A'))
    x=int(spec['authored_origin']['x'])
    assert alpha[:,:x-10].sum()>10*alpha[:,x+4:].sum()
    assert np.count_nonzero(alpha[:,:x-30]>128)>100


@pytest.mark.parametrize('name,n,ms',[row for row in fx.ROWS if row[0] in NEW_ROWS])
def test_pantry_frames_distinct_nonempty_deterministic_and_unclipped(name,n,ms):
    frames=[fx._draw_frame(name,i,n) for i in range(n)]
    assert len({frame.tobytes() for frame in frames})==n
    assert frames[n//2].tobytes()==fx._draw_frame(name,n//2,n).tobytes()
    for i,frame in enumerate(frames):
        assert not clipped_frame_edges(frame),(name,i,clipped_frame_edges(frame))
        assert bool(frame.getbbox())==(name in fx.LOOPS or i<n-1),(name,i)
    assert max(np.count_nonzero(np.asarray(f.getchannel('A'))>=128) for f in frames)>120
