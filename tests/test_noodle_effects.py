"""Reusable food-material geometry and runtime effect-sheet contracts."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.fx_motion import Effect
from ambition_sprite2d_renderer.authoring.noodle_effects import (
    bubble_state, bubble_streams, noodle_curve,
)
from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges, _checked_fx
from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.props import noodle_vfx as fx
from ambition_sprite2d_renderer.yaml_io import safe_load


@pytest.mark.parametrize('phase',[0.,.7,2.3,4.8,8.7])
def test_noodles_bend_without_stretching_or_sliding_their_particle_center(phase):
    center=(64.,64.)
    points=noodle_curve(center,35.,.8,phase,1.4)
    assert points[len(points)//2] == pytest.approx(center)
    assert sum(math.dist(a,b) for a,b in zip(points,points[1:])) == pytest.approx(35.)


def test_carbonation_recycles_only_when_invisible():
    for stream in bubble_streams():
        wrap=(1-stream.offset)/stream.passes
        _,_,left,u=bubble_state((64.,105.),stream,wrap-1e-6)
        _,_,right,v=bubble_state((64.,105.),stream,wrap+1e-6)
        assert left<1e-8 and right<1e-8 and u>.99 and v<.01
        assert bubble_state((64.,105.),stream,0.)[0] == pytest.approx(bubble_state((64.,105.),stream,1.)[0])


def _visible(image):
    pixels=np.array(image.convert('RGBA'))
    pixels[pixels[...,3]==0]=0
    return pixels


def _premult(image):
    pixels=np.array(image,dtype=np.float32)/255
    pixels[...,:3]*=pixels[...,3:4]
    return pixels


def test_effect_discovery_and_regeneration(regen_roster):
    target=discover_all_targets().targets[fx.TARGET_NAME]
    assert fx.TARGET_NAME in regen_roster
    assert target.kind=='module' and target.category=='props'
    assert fx.AUTHORING_FILE in target.claimed_install_names()
    assert _checked_fx(fx.FX,fx.TARGET_NAME)==fx.FX


@pytest.mark.parametrize('name', sorted(fx.LOOPS))
def test_periodic_motion_has_a_continuous_seam(name):
    n=next(n for row,n,_ in fx.ROWS if row==name)
    canvas=Effect(fx.FRAME_SIZE,scale=3)
    fx.DRAWERS[name](canvas,1.,fx._origin_for(name))
    assert np.array_equal(_visible(canvas.finish()),_visible(fx._draw_frame(name,0,n)))
    frames=[_premult(fx._draw_frame(name,i,n)) for i in range(n)]
    diffs=[np.mean(np.abs(a-b)) for a,b in zip(frames,frames[1:])]
    seam=np.mean(np.abs(frames[-1]-frames[0]))
    assert min(diffs)>0
    assert seam<=max(diffs)*1.25+1e-5


def test_sheet_preserves_authored_origins_and_pixels(tmp_path):
    paths=fx.render(tmp_path)
    assert all(p.is_file() and p.stat().st_size for p in paths)
    manifest=safe_load((tmp_path/f'{fx.TARGET_NAME}_spritesheet.yaml').read_text())
    authoring=safe_load((tmp_path/fx.AUTHORING_FILE).read_text())
    ron=(tmp_path/f'{fx.TARGET_NAME}_spritesheet.ron').read_text()
    assert 'cue_family: "noodle"' in ron and 'fade: InItsFrames' in ron
    assert (manifest['frame_width'],manifest['frame_height'])==fx.FRAME_SIZE
    assert set(authoring['animations'])==set(fx.DRAWERS)==set(fx.EFFECT_SPECS)
    atlas=Image.open(tmp_path/manifest['image']).convert('RGBA')
    for row,(name,n,ms) in zip(manifest['rows'],fx.ROWS,strict=True):
        assert (row['animation'],len(row['rects']),row['duration_ms'])==(name,n,ms)
        for i,rect in enumerate(row['rects']):
            expected=fx._draw_frame(name,i,n)
            assert not clipped_frame_edges(expected),(name,i)
            assert rect['anchors']['origin']==fx.EFFECT_SPECS[name]['authored_origin']
            if fx.EFFECT_SPECS[name]['placement']=='contact_point':
                assert rect['anchors']['contact']==rect['anchors']['origin']
            x,y,w,h=(rect[k] for k in ('x','y','w','h'))
            actual=Image.new('RGBA',fx.FRAME_SIZE)
            actual.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
            assert np.array_equal(_visible(actual),_visible(expected)),(name,i)
            clear=name not in fx.LOOPS and i==n-1
            assert rect['effect']['clear_frame']==clear
            assert bool(expected.getbbox())!=clear,(name,i)
