"""Periodic geometry and publication contracts for environmental VFX."""
import math

import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.ambient_cycles import (
    JETS, drifters, drift_state, fireflies, firefly_state, jet_point,
)
from ambition_sprite2d_renderer.authoring.fx_motion import Effect
from ambition_sprite2d_renderer.targets.props import generic_material_fx as fx


NEW_ROWS = {"water_fountain": (48, 50), "falling_leaves": (48, 80),
            "snow_flurries": (48, 90), "firefly_swarm": (48, 90)}


def test_periodic_catalog_contract():
    assert fx.LOOPS == set(NEW_ROWS)
    for name, timing in NEW_ROWS.items():
        assert next((n,ms) for row,n,ms in fx.ROWS if row==name) == timing
        n,_=timing
        assert fx._frame_progress(name,n-1,n) == (n-1)/n
        assert not fx._frame_meta(name,n-1,n)["effect"]["clear_frame"]
        assert fx._authoring_document()["animations"][name]["completion_hint"] == "loop_until_cancelled"


def test_fountain_has_fixed_vent_fixed_landings_and_ballistic_arches():
    origin=fx._origin_for("water_fountain")
    for jet in JETS:
        a,b=jet_point(origin,jet,0.,0.),jet_point(origin,jet,1.,0.)
        assert a[1]==b[1]==origin[1]
        assert abs(a[0]-origin[0])<=3
        for p in np.linspace(0.,1.,19):
            assert jet_point(origin,jet,0.,p)==a
            assert jet_point(origin,jet,1.,p)==b
            assert jet_point(origin,jet,.5,p)[1]<origin[1]-jet.height+1
            assert all(jet_point(origin,jet,u,p)[1]<=origin[1] for u in np.linspace(0.,1.,51))


@pytest.mark.parametrize("snow", [True, False])
def test_drifters_recycle_only_while_invisible_and_vary_in_speed(snow):
    origin=(64.,64.)
    parts=drifters(721 if snow else 720,46 if snow else 18,snow=snow)
    passes={2 if part.size>1.13 else 1 for part in parts}
    assert passes=={1,2}
    for part in parts:
        n=2 if part.size>1.13 else 1
        wrap=(1-part.offset)/n
        left,u,a=drift_state(origin,part,wrap-1e-6,snow=snow)
        right,v,b=drift_state(origin,part,wrap+1e-6,snow=snow)
        assert u>.99 and v<.01 and a<1e-8 and b<1e-8
        assert left[1]-right[1]>84
        for p in np.linspace(0.,1.,21):
            pos,_,alpha=drift_state(origin,part,p,snow=snow)
            assert 8<pos[0]<120 and 12<pos[1]<116 and 0<=alpha<=1


def test_firefly_paths_are_periodic_and_flash_independently():
    flies=fireflies()
    for fly in flies:
        a,_,l=firefly_state((64.,64.),fly,0.)
        b,_,m=firefly_state((64.,64.),fly,1.)
        assert a==pytest.approx(b) and l==pytest.approx(m)
        for p in np.linspace(0,1,49):
            pos,_,light=firefly_state((64.,64.),fly,p)
            assert all(7<x<121 for x in pos) and 0<=light<=1
    assert np.std([firefly_state((64.,64.),f,.4)[2] for f in flies])>.2


def _visible(image):
    pixels=np.asarray(image,dtype=np.float32)/255
    pixels[...,:3]*=pixels[...,3:4]
    return pixels


@pytest.mark.parametrize("name", list(NEW_ROWS))
def test_loop_frames_are_periodic_and_have_no_wrap_jump(name):
    n,_=NEW_ROWS[name]
    start=fx._draw_frame(name,0,n)
    canvas=Effect(fx.FRAME_SIZE,scale=3)
    fx.DRAWERS[name](canvas,1.,fx._origin_for(name))
    assert start.tobytes()==canvas.finish().tobytes()
    frames=[_visible(fx._draw_frame(name,i,n)) for i in range(n)]
    changes=np.array([np.mean(np.abs(b-a)) for a,b in zip(frames,frames[1:])])
    wrap=np.mean(np.abs(frames[0]-frames[-1]))
    assert changes.min()>0
    assert wrap<=1.25*changes.max()+.00001
    assert all((f[...,3]>.3).sum()>=30 for f in frames)
