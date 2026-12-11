"""Continuous flared cloth: no hip plateau or hard waist/crotch kink."""
from dataclasses import replace
import numpy as np
import pytest

from ambition_sprite2d_renderer.chargen import drape, spec, wear
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import outfit_plan
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen import character_spec


def shapes(s):
    f = build(s)
    hem = outfit_plan(f)['bottom_hem']
    flare = (1.12 if s.outfit.bottom == 'skirt' else 1.28) + .55*s.outfit.bottom_flare
    fitted = wear.skirt_loft(f, f.y_belt, hem, .5, flare)
    return f, fitted, list(drape.skirt_shapes(f, fitted))


def test_soft_cut_opt_in_and_spec_roundtrip():
    s = character_spec()
    assert spec.validate(s) == []
    assert s.outfit.bottom_cut == 'soft_flared'
    assert spec.CharacterSpec.from_json(s.to_json()) == s
    assert 'bottom_cut' not in spec.generate('average_female', 11).to_dict()['outfit']
    assert any('bottom_cut' in e for e in spec.validate(replace(s, outfit=replace(s.outfit, bottom_drape='legged'))))


@pytest.mark.parametrize('hips,waist,belly', [(1.24,1.23,.25), (1.5,.85,.05), (1.15,1.45,.75)])
def test_smooth_skirt_supports_fitted_upper_body(hips,waist,belly):
    s = character_spec()
    s = replace(s,body=replace(s.body,hips=hips,waist=waist,belly=belly))
    f, fitted, variants = shapes(s)
    base = variants[0]
    old = drape.hanging_loft(f,fitted,skirt=True)
    assert base.top == old.top and base.bottom == old.bottom
    assert len(variants) == len(drape.SKIRT_VIS)
    for axis in ('rx','rzf','rzb'):
        # Root and intended hem are preserved (or widened if necessary).
        assert getattr(base.section(base.top),axis) == pytest.approx(getattr(old.section(old.top),axis))
        assert getattr(base.section(base.bottom),axis) >= getattr(old.section(old.bottom),axis)-1e-8
        values = np.array([getattr(base.section(y),axis) for y in np.linspace(base.top,base.bottom,201)])
        assert np.min(np.diff(values)) >= -1e-8
        # No slope reversal or sharp hip corner; the derivative changes
        # smoothly rather than following the sharpest anatomical ring.
        assert np.max(np.abs(np.diff(values,n=2))) < .08*f.k
    for y in np.linspace(base.top,min(base.bottom,f.y_crotch),129):
        r,q = fitted.section(y),base.section(y)
        assert q.rx+0.04*f.k >= r.rx+abs(r.cl-q.cl)
        assert q.rzf+q.cz+0.04*f.k >= r.rzf+r.cz
        assert q.rzb-q.cz+0.04*f.k >= r.rzb-r.cz
    for v in variants:
        assert v.section(base.top) == base.section(base.top)
        assert v.section(base.top+.01*(base.bottom-base.top)) == base.section(base.top+.01*(base.bottom-base.top))


def test_skirt_fit_and_paint_use_same_profiles():
    f, _, variants = shapes(character_spec())
    for view in VIEWS:
        profiles=drape.skirt_fit(f,view)
        for shape, profile in zip(variants, profiles):
            root=shape.section(shape.top)
            pivot=view.project((root.cl,shape.top,root.cz))
            assert drape._outline_rows(view,shape,pivot,solid=False) == profile


def test_classic_cut_is_unchanged():
    s=character_spec()
    f, fitted, variants=shapes(replace(s,outfit=replace(s.outfit,bottom_cut='classic')))
    original=drape.hanging_loft(f,fitted,skirt=True)
    assert [variants[0].section(y) for y in np.linspace(original.top,original.bottom,101)] == [original.section(y) for y in np.linspace(original.top,original.bottom,101)]


def test_curved_hem_releases_without_moving_waist():
    f,_,variants=shapes(character_spec())
    base,front,rear=variants[:3]
    for a in range(-180,181,10):
        for u in (0.,.01,.4):
            y=base.top+u*(base.bottom-base.top)
            assert base.point(a,y)[1]==pytest.approx(y)
        assert front.point(a,base.top)==pytest.approx(base.point(a,base.top))
    assert front.point(0,base.bottom)[1]<base.point(0,base.bottom)[1]
    assert rear.point(180,base.bottom)[1]<base.point(180,base.bottom)[1]
    assert front.point(180,base.bottom)[1]==pytest.approx(base.point(180,base.bottom)[1])
    assert max(base.point(a,base.bottom)[1] for a in range(-180,181))-min(base.point(a,base.bottom)[1] for a in range(-180,181))>.5*f.k
