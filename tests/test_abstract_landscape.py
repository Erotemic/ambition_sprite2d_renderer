"""Geometry invariants independent of the published abstract source presets."""
from dataclasses import replace
import math

import numpy as np
import pytest

from ambition_sprite2d_renderer.backgrounds._scenery_canvas import SceneryCanvas
from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds import abstract_cards as cards
from ambition_sprite2d_renderer.backgrounds.abstract_landscape import (
    arcade_fragment, gasket, gasket_triangles, geodesic, mobius_band,
    mobius_point, transform,
)


def test_upper_half_plane_geodesic():
    left,right,boundary=.12,.84,.81
    pts=np.asarray(geodesic(left,right,boundary))
    np.testing.assert_allclose(pts[[0,-1]],[(left,boundary),(right,boundary)])
    center=np.array(((left+right)/2,boundary))
    np.testing.assert_allclose(np.linalg.norm(pts-center,axis=1),(right-left)/2)
    assert (pts[:,1]<=boundary).all()


def test_gasket_recursion():
    vertices=((-1.,1.),(0.,-1.),(1.,1.))
    def area(tri):
        a,b,c=tri
        return abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
    for depth in range(5):
        tris=gasket_triangles(vertices,depth)
        assert len(tris)==3**depth
        assert sum(map(area,tris))==pytest.approx(area(vertices)*(.75**depth))
    c=SceneryCanvas(Art(128,'gasket'))
    gasket(c,.5,.5,.6,0,cards.TEAL,depth=3)
    assert c.layer()[c.pt(.5,.5)[1],c.pt(.5,.5)[0],3]==0


def test_mobius_half_twist():
    for s in (-.04,0,.04):
        for theta in (0.,.6,1.8,4.0):
            np.testing.assert_allclose(mobius_point(theta+math.tau,s,.18),
                                       mobius_point(theta,-s,.18),atol=1e-12)
            np.testing.assert_allclose(mobius_point(theta+2*math.tau,s,.18),
                                       mobius_point(theta,s,.18),atol=1e-12)


def test_material_change_preserves_band_geometry():
    a=Art(160,'strip');c=SceneryCanvas(a);d=SceneryCanvas(a)
    mobius_band(c,.5,.5,.18,.04,cards.TEAL,turn=20)
    mobius_band(d,.5,.5,.18,.04,cards.ROSE,turn=20)
    lhs,rhs=c.layer(),d.layer()
    np.testing.assert_array_equal(lhs[:,:,3],rhs[:,:,3])
    assert not np.array_equal(lhs[:,:,:3],rhs[:,:,:3])


def test_transform_preserves_local_structure():
    a,b,c=transform([(0.,0.),(1.,0.),(0.,1.)],.4,.6,.25,123)
    np.testing.assert_allclose(a,(.4,.6))
    assert math.dist(a,b)==pytest.approx(.25)
    assert math.dist(a,c)==pytest.approx(.25)
    assert math.dist(b,c)==pytest.approx(.25*math.sqrt(2))


def test_rotated_arcade_opening_does_not_erase_underlying_shape():
    art=Art(160,'arcade');c=SceneryCanvas(art)
    # A marker inside an arch survives the structure's painting.
    center=(.5,.5+.5*.12)
    c.oval(*center,.006,.006,(255,0,0))
    arcade_fragment(c,art.rand('arcade'),.5,.5,.5,0,cards.STONE,bays=3)
    px,py=c.pt(*center)
    assert tuple(c.layer()[py,px,:3])==(255,0,0)
    px,py=c.pt(.5,.5+.5*.175)
    assert c.layer()[py,px,3]==0


@pytest.mark.parametrize('paint',[cards.abstract_monochrome_field,cards.abstract_void_fragments,
                                  cards.abstract_void_arcades,cards.abstract_void_folds])
def test_void_palette_achromatic(paint):
    a=paint(Art(128,'void'))
    np.testing.assert_array_equal(a[:,:,0],a[:,:,1])
    np.testing.assert_array_equal(a[:,:,1],a[:,:,2])
