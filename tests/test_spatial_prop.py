"""Geometry and material contracts for camera-independent scenery."""
import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.spatial_prop import Surface, SpatialProp, beam, cuboid
from ambition_sprite2d_renderer.authoring.spatial_noodle import MODELS, build


def material(face, corners):
    return Image.new('RGBA', (2, 2), 'white')


def test_cuboid_outward_normals():
    faces = cuboid('box', (-1,-2,-3), (1,2,3), material)
    expected = {'front': (0,0,1), 'back': (0,0,-1), 'left': (-1,0,0),
                'right': (1,0,0), 'top': (0,1,0), 'bottom': (0,-1,0)}
    for face in faces:
        np.testing.assert_allclose(face.normal, expected[face.name.split('/')[-1]])
    assert SpatialProp('box', faces).bounds == ((-1,-2,-3),(1,2,3))


def test_invalid_surface_rejected():
    im = material(None, None)
    with pytest.raises(ValueError, match='parallelogram'):
        Surface('bad', ((0,0,0),(1,0,0),(1,1,1),(0,1,0)), im)
    with pytest.raises(ValueError, match='degenerate'):
        Surface('bad', ((0,0,0),)*4, im)


def test_beam_normals_follow_actual_axis():
    start, end = np.array((1.,2.,3.)), np.array((8.,5.,9.))
    axis = (end-start)/np.linalg.norm(end-start)
    faces = beam('noodle', start, end, 2, material, sides=8)
    assert len(faces) == 8
    for face in faces:
        center = np.asarray(face.corners).mean(axis=0)
        radial = center-start-np.dot(center-start,axis)*axis
        assert np.dot(radial,face.normal)>0
        assert abs(np.dot(axis,face.normal))<1e-8


@pytest.mark.parametrize('name', MODELS)
def test_texture_density_does_not_change_geometry(name):
    low, high = build(name, 1), build(name, 2)
    assert low.bounds == high.bounds
    assert len(low.surfaces) == len(high.surfaces)
    for a,b in zip(low.surfaces, high.surfaces):
        assert a.name == b.name and a.corners == b.corners
        assert b.texture.width >= a.texture.width and b.texture.height >= a.texture.height
        assert b.texture.getextrema()[3] == (255,255)


def test_bridge_and_landing_walk_surfaces():
    bridge, landing = build('spaghetti_bridge',1), build('lasagna_landing',1)
    top = next(f for f in bridge.surfaces if f.name == 'deck/top')
    assert all(p[1] == 0 for p in top.corners)
    assert {p[0] for p in top.corners} == {-280,280}
    assert {p[2] for p in top.corners} == {-52,52}
    assert landing.bounds == ((-180,-270,-108),(180,0,108))
    front = [f for f in bridge.surfaces if f.name.startswith('rail-49-')]
    rear = [f for f in bridge.surfaces if f.name.startswith('rail--49-')]
    assert front and rear
    assert max(p[1] for f in front for p in f.corners) < max(p[1] for f in rear for p in f.corners)


def test_staircase_has_exposed_risers_and_real_treads():
    model = build('lasagna_staircase',1)
    treads = [f for f in model.surfaces if f.name.endswith('/top')]
    risers = [f for f in model.surfaces if f.name.endswith('/riser')]
    assert len(treads) == 3 and len(risers) == 2
    assert [f.corners[0][1] for f in treads] == [0,30,60]
    for face in treads:
        np.testing.assert_allclose(face.normal, (0,1,0))
    for face in risers:
        np.testing.assert_allclose(face.normal, (-1,0,0))
        assert max(p[1] for p in face.corners)-min(p[1] for p in face.corners)==30
    assert 'step-0/right' not in {f.name for f in model.surfaces}
    assert 'step-1/left' not in {f.name for f in model.surfaces}
