"""Shared architecture parameters are independent of dimension and material."""
from dataclasses import replace
import numpy as np
import pytest
from ambition_sprite2d_renderer.backgrounds import architectural_landscape as arch
from ambition_sprite2d_renderer.backgrounds import architecture_cards as cards
from ambition_sprite2d_renderer.backgrounds.artkit import Art


@pytest.mark.parametrize('style', ['round', 'pointed'])
def test_arch_curve_has_symmetric_springings(style):
    points = np.asarray(arch.arch_curve(.5, .5, .08, style=style))
    np.testing.assert_allclose(points[0], [.42, .5])
    np.testing.assert_allclose(points[-1], [.58, .5])
    np.testing.assert_allclose(points[:, 0], 1-points[::-1, 0])
    np.testing.assert_allclose(points[:, 1], points[::-1, 1])


def test_arcade_openings_are_transparent():
    art=Art(256,'shared arch')
    for style in ('round','pointed'):
        a=arch.arcade(art,cards.LIMESTONE,style=style,bays=5)
        # A point inside the middle bay is transparent; a pier is solid.
        assert a[int(.6*(art.n-1)),int(.5*(art.n-1)),3] == 0
        assert a[int(.6*(art.n-1)),int(.4*(art.n-1)),3] == 1


def test_material_rebind_preserves_geometry():
    art=Art(192,'rebind')
    a=arch.arcade(art,cards.LIMESTONE)
    b=arch.arcade(art,replace(cards.LIMESTONE,body=(133,142,153),light=(174,183,191)))
    assert np.array_equal(a[:,:,3],b[:,:,3])
    assert not np.array_equal(a[:,:,:3],b[:,:,:3])


def test_roof_profile_rebind_changes_geometry():
    art=Art(192,'roof rebind')
    a=arch.rooftop_district(art,cards.LIMESTONE,forms=('gable',))
    b=arch.rooftop_district(art,cards.LIMESTONE,forms=('dome',))
    assert not np.array_equal(a[:,:,3],b[:,:,3])
