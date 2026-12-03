"""Contracts for shared aquatic geometry and materials."""
from dataclasses import replace
import random

import numpy as np
import pytest

from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds._scenery_canvas import SceneryCanvas
from ambition_sprite2d_renderer.backgrounds import aquatic_landscape as aq
from ambition_sprite2d_renderer.backgrounds import aquatic_cards as cards


def test_rock_material_does_not_change_silhouette():
    a,b=SceneryCanvas(Art(128,'rock')),SceneryCanvas(Art(128,'rock'))
    style=replace(cards.REEF,body=(114,118,98),light=(155,153,125))
    p=aq.reef_rock(a,random.Random(8),.5,.70,.35,.22,cards.REEF)
    q=aq.reef_rock(b,random.Random(8),.5,.70,.35,.22,style)
    x,y=a.layer(),b.layer()
    assert p==q
    assert np.array_equal(x[:,:,3],y[:,:,3])
    assert not np.array_equal(x,y)
    assert min(v for u,v in p)<.57


@pytest.mark.parametrize('form', ['grass','ribbon','pondweed'])
def test_plant_density_and_material_are_independent(form):
    art=Art(192,'plants',form)
    plant=cards.KELP
    a=aq.meadow(art,cards.REEF,plant,clusters=((.48,.17,4,.22),),form=form)
    b=aq.meadow(art,cards.REEF,replace(plant,blade=(103,114,75)),
                clusters=((.48,.17,4,.22),),form=form)
    c=aq.meadow(art,cards.REEF,plant,clusters=((.48,.17,8,.22),),form=form)
    assert np.array_equal(a[:,:,3],b[:,:,3])
    assert not np.array_equal(a,b)
    assert not np.array_equal(a[:,:,3],c[:,:,3])
    assert a[:,:,3].min()==0 and a[:,:,3].max()==1


def test_water_light_is_opaque_and_reach_is_configurable():
    art=Art(128,'light')
    a=aq.water_column(art,cards.SHALLOW)
    b=aq.water_column(art,replace(cards.SHALLOW,shaft_strength=0,caustic_strength=0))
    assert np.all(a[:,:,3]==1) and np.all(b[:,:,3]==1)
    assert np.allclose(a[:,0],b[:,0],atol=2e-5)
    assert np.any(a[art.n//3:art.n//2,:,0]>b[art.n//3:art.n//2,:,0])
    assert np.allclose(a[-1],b[-1],atol=2e-5)


def test_periodic_bank_profile():
    for phase in (0.,.9,2.1,3.9):
        edge=aq.bank_profile(.65,.03,phase)
        assert edge[0][1]==edge[-1][1]
        assert abs(edge[1][1]-edge[0][1])<.001
        assert abs(edge[-2][1]-edge[-1][1])<.001


def test_coral_forms_share_palette_but_not_geometry():
    a,b=SceneryCanvas(Art(192,'coral')),SceneryCanvas(Art(192,'coral'))
    aq.plate_coral(a,random.Random(8),.5,.65,.19,cards.CORAL[0])
    aq.massive_coral(b,random.Random(8),.5,.65,.23,.19,cards.CORAL[0])
    x,y=a.layer(),b.layer()
    assert np.any(x[:,:,3]!=y[:,:,3])
    for im in (x,y):
        assert im[:,:,3].min()==0 and im[:,:,3].max()==1
        assert np.any(im[int(.64*im.shape[0]):int(.67*im.shape[0]),:,3])
