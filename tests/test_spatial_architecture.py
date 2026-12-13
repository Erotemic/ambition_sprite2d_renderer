"""Contracts for camera-independent arch, column and basin construction."""
from collections import Counter

import numpy as np
from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.spatial_architecture import extrude_profile, revolve_profile
from ambition_sprite2d_renderer.authoring.spatial_noodle_architecture import arch_ring, build, MODELS


def material(face, corners):
    return Image.new('RGBA',(4,4),'white')


def edges(faces):
    return Counter(tuple(sorted((tuple(a),tuple(b)))) for f in faces
                   for a,b in zip(f.corners,f.corners[1:]+f.corners[:1]))


def test_extruded_profile_is_closed_and_has_outward_normals():
    p=((-3,-2),(4,-2),(5,2),(-3,3))
    faces=extrude_profile('profile',p,-2,6,material)
    assert set(edges(faces).values())=={2}
    for f in faces:
        if '/front-' in f.name:
            np.testing.assert_allclose(f.normal,(0,0,1))
        elif '/back-' in f.name:
            np.testing.assert_allclose(f.normal,(0,0,-1))
        else:
            i=int(f.name.split('-')[-1]); a,b=np.asarray(p[i]),np.asarray(p[(i+1)%len(p)])
            d=b-a
            assert np.dot(f.normal,(d[1],-d[0],0))>0


@pytest.mark.parametrize('profile', [((0,0),(0,3),(3,0)),((0,0),(4,0),(1,1),(4,4),(0,4)),((0,0),(2,0),(2,0),(0,2))])
def test_extrusion_rejects_invalid_profiles(profile):
    with pytest.raises(ValueError,match='convex'):
        extrude_profile('bad',profile,-1,1,material)


def test_revolved_vessel_is_closed_and_open_at_the_lip():
    profile=((0,0),(10,0),(10,20),(8,20),(8,15),(0,15))
    faces=revolve_profile('vessel',profile,material(None,None),sides=16)
    assert set(edges(faces).values())=={2}
    for f in faces:
        if '/span-0-' in f.name: np.testing.assert_allclose(f.normal,(0,-1,0))
        if '/span-2-' in f.name: np.testing.assert_allclose(f.normal,(0,1,0))
        if '/span-3-' in f.name:
            q=np.mean(f.corners,axis=0); assert f.normal@np.array((q[0],0,q[2]))<0
    # No cap fills the bowl at its lip; its interior bottom is lower.
    assert not any(any(p==(0,20,0) for p in f.corners) for f in faces)
    assert any(any(p==(0,15,0) for p in f.corners) for f in faces)


def test_arch_ring_has_closed_shell_without_hidden_radial_walls():
    faces=arch_ring('arch',40,60,29,44,10,8,lambda i:material,segments=12)
    assert set(edges(faces).values())=={2}
    assert len([f for f in faces if '/edge-1' in f.name])==1
    assert len([f for f in faces if '/edge-3' in f.name])==1
    # Every front and back triangle is outside the central opening.
    for f in faces:
        if '/front-' in f.name or '/back-' in f.name:
            x,y,_=np.mean(f.corners,axis=0)
            assert (x/29)**2+((y-10)/44)**2>.95


@pytest.mark.parametrize('name', MODELS)
def test_model_geometry_independent_of_texture_density(name):
    a,b=build(name,1),build(name,2)
    assert a.bounds==b.bounds
    assert len(a.surfaces)==len(b.surfaces)
    for x,y in zip(a.surfaces,b.surfaces):
        assert (x.name,x.corners)==(y.name,y.corners)
        assert x.texture.width<=y.texture.width and x.texture.height<=y.texture.height
        assert x.texture.mode==y.texture.mode=='RGBA'
        if len(x.corners)==3:
            assert x.uv==y.uv
            assert x.normals==y.normals


def test_ground_and_arch_contacts():
    for name in ('temple_column','temple_column_lit','grand_gateway','soda_spring_terraces','soda_cascade','arch_pedestal'):
        assert build(name,1).bounds[0][1]==pytest.approx(0)
    gateway=build('grand_gateway',1)
    for i in (0,1):
        top=max(p[1] for f in gateway.surfaces if f.name.startswith(f'pier-{i}/') for p in f.corners)
        assert top==pytest.approx(212*.66)
    bottom=min(p[1] for f in gateway.surfaces if f.name.startswith('gateway/') for p in f.corners)
    assert bottom==pytest.approx(212*.66)


def test_soda_pool_surfaces_are_horizontal_and_inside_rims():
    model=build('soda_spring_terraces',1)
    for i,h in enumerate((18,48,81)):
        top=[f for f in model.surfaces if f.name.startswith(f'water-{i}/span-2-')]
        assert top
        assert all(all(p[1]==pytest.approx(h-3.6) for p in f.corners) for f in top)
        assert all(f.normal[1]>.999 for f in top)
    for f in model.surfaces:
        if f.name.startswith('cascade-'):
            assert f.two_sided and f.texture.getextrema()[3][1]<255
