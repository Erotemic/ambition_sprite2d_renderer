"""Geometry and motion invariants for the solid/liquid butter material."""
from collections import Counter
import math

import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.butter_effects import (
    _pat_faces, cascade_center, melt_dimensions, melt_state,
)
from ambition_sprite2d_renderer.targets.props import noodle_vfx as fx
from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges


def test_pat_mesh_is_closed_and_has_shared_edges():
    faces=list(_pat_faces((18.,10.,12.),1.3))
    assert len(faces)==26
    edges=Counter()
    for pts,normal in faces:
        assert np.linalg.norm(normal)==pytest.approx(1.)
        assert np.ptp(pts@normal)==pytest.approx(0.)
        for a,b in zip(pts,np.roll(pts,-1,axis=0)):
            edges[tuple(sorted((tuple(a),tuple(b))))]+=1
    assert set(edges.values())=={2}


def test_melt_conserves_nominal_mass_and_diminishes_continuously():
    phases=np.linspace(0,1,101)
    states=[melt_state(float(p)) for p in phases]
    assert states[0].solid==1 and states[-1].pool==1
    for state in states:
        assert state.solid+state.pool==pytest.approx(1.)
        assert math.prod(melt_dimensions(state))==pytest.approx(18*10*12*state.solid)
    assert np.all(np.diff([s.solid for s in states])<=0)
    assert max(melt_dimensions(melt_state(.759999)))<.2
    assert melt_dimensions(states[-1])==(0.,0.,0.)


def test_cascade_anchors_and_periodic_centerline():
    origin=fx._origin_for('butter_cascade')
    for p in np.linspace(0,1,17):
        assert cascade_center(origin,0,p)==pytest.approx((origin[0],origin[1]-81))
        assert cascade_center(origin,1,p)==pytest.approx(origin)
        for u in np.linspace(0,1,13):
            assert cascade_center(origin,u,p)==pytest.approx(cascade_center(origin,u,p+1))


@pytest.mark.parametrize('name,count,ms', [row for row in fx.ROWS if row[0].startswith('butter_')])
def test_butter_frames_are_deterministic_and_unclipped(name,count,ms):
    frames=[fx._draw_frame(name,i,count) for i in range(count)]
    # The melting pat intentionally holds its initial solid pose briefly.
    if name=='butter_melt':
        assert len({f.tobytes() for f in frames})>=count-3
    else:
        assert len({f.tobytes() for f in frames})==count
    for i,frame in enumerate(frames):
        assert not clipped_frame_edges(frame),(name,i)
        assert bool(frame.getbbox())==(name in fx.LOOPS or i<count-1)
    assert frames[count//2].tobytes()==fx._draw_frame(name,count//2,count).tobytes()
    assert max(np.count_nonzero(np.asarray(f.getchannel('A'))>=128) for f in frames)>180
