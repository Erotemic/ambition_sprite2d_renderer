"""Geometry invariants for the physical white-lasagna strata."""
from collections import Counter, defaultdict
import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.spatial_noodle_lasagna import build, MODELS


def edges(model):
    return Counter(tuple(sorted((a,b))) for f in model.surfaces
                   for a,b in zip(f.corners,f.corners[1:]+f.corners[:1]))


@pytest.mark.parametrize('name', MODELS)
def test_closed_outward_surface(name):
    model=build(name,1)
    assert model.name==name
    assert set(edges(model).values())=={2}
    for face in model.surfaces:
        if face.name.startswith('tread-'):
            np.testing.assert_allclose(face.normal,(0,1,0))
        elif face.name.startswith('bottom/'):
            np.testing.assert_allclose(face.normal,(0,-1,0))
        else:
            side=face.name.split('/')[1]
            axis={'front':(0,0,1),'back':(0,0,-1),'left':(-1,0,0),'right':(1,0,0)}[side]
            assert np.dot(face.normal,axis)>0
    # Consistent directed winding on every shared edge, including treads.
    directed=Counter((a,b) for f in model.surfaces
                     for a,b in zip(f.corners,f.corners[1:]+f.corners[:1]))
    assert all(n==directed[b,a]==1 for (a,b),n in directed.items())


@pytest.mark.parametrize('name', ['lasagna_landing','lasagna_staircase','lasagna_platform','white_lasagna_ledge'])
def test_texture_density_independent_of_geometry(name):
    a,b=build(name,1),build(name,2)
    assert a.bounds==b.bounds
    assert len(a.surfaces)==len(b.surfaces)
    for x,y in zip(a.surfaces,b.surfaces):
        assert (x.name,x.corners,x.uv)==(y.name,y.corners,y.uv)
        assert x.texture.width<=y.texture.width and x.texture.height<=y.texture.height
        assert x.texture.getextrema()[3]==y.texture.getextrema()[3]==(255,255)


def test_layer_relief_and_distinct_materials():
    model=build('lasagna_landing',1)
    # A filling surface must not just be a different colored patch of the
    # same flat wall. Actual local Z coordinates distinguish sheet and filling.
    pasta=[f for f in model.surfaces if '/front/pasta/' in f.name]
    filling=[f for f in model.surfaces if '/front/ricotta/' in f.name]
    assert min(p[2] for f in filling for p in f.corners)<100
    assert max(p[2] for f in pasta for p in f.corners)==108
    assert np.std([p[2] for f in pasta for p in f.corners])>1
    assert pasta[0].texture is not filling[0].texture
    assert set(f.name.split('/')[2] for f in model.surfaces if f.name.startswith('tier-'))=={'pasta','ricotta','spinach','cheese'}


def test_treads_and_bridge_envelope():
    landing=build('lasagna_landing',1)
    assert landing.bounds==((-180,-270,-108),(180,0,108))
    top=[f for f in landing.surfaces if f.name.startswith('tread-')]
    assert all(p[1]==0 for f in top for p in f.corners)
    assert {p[0] for f in top for p in f.corners}>={-180,180}
    stairs=build('lasagna_staircase',1)
    for i in range(3):
        pts=np.asarray([p for f in stairs.surfaces if f.name.startswith(f'tread-{i}/') for p in f.corners])
        assert set(pts[:,1])=={i*30}
        assert pts[:,0].min()==-108+i*72
        assert pts[:,0].max()==-36+i*72
        assert pts[:,2].min()==-58 and pts[:,2].max()==58


def test_layer_boundaries_do_not_cross():
    # Each segment has the same two endpoint labels across all rings.
    # UV V stores its actual vertical position, allowing us to check every
    # triangle's ordered upper/lower ring even with reversed winding.
    for name in ('lasagna_landing','lasagna_staircase'):
        model=build(name,1)
        strips=defaultdict(list)
        for f in model.surfaces:
            if not f.name.startswith('tier-'): continue
            tier,side,key,ids=f.name.split('/')
            k,i,_=map(int,ids.split('-'))
            strips[tier,side,i,k].extend(zip(f.corners,f.uv))
        for items in strips.values():
            ends=defaultdict(set)
            for p,uv in items: ends[uv[0]].add(p[1])
            assert len(ends)==2
            assert all(len(ys)==2 and max(ys)-min(ys)>.2 for ys in ends.values())
