"""Geometry and motion contracts for the reusable motion VFX painters."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.fx_motion import Effect, particles
from ambition_sprite2d_renderer.authoring.motion_bursts import (
    funnel_geometry, magnetic_path, paint_digital_disintegration, raster_tiles,
)
from ambition_sprite2d_renderer.targets.props import generic_material_fx as fx


def test_vortex_has_fixed_vent_and_widening_crown():
    origin = fx._origin_for('tornado')
    for phase in np.linspace(0, math.tau, 9):
        vent, vent_r = funnel_geometry(origin, 88., 42., phase, 0.)
        crown, crown_r = funnel_geometry(origin, 88., 42., phase, 1.)
        assert vent == origin
        assert crown[1] == origin[1] - 88
        assert crown_r > 8 * vent_r
    count = dict((name,n) for name,n,_ in fx.ROWS)['tornado']
    early, developed, late = [np.asarray(fx._draw_frame('tornado', i, count).getchannel('A'))
                              for i in (1, 16, count-2)]
    assert developed[:40, :].max() > 90
    assert not early[:40, :].any()
    assert (developed >= 40).sum() > 5 * (early >= 40).sum()
    assert late.sum() < developed.sum() * .15


def test_magnetic_particles_approach_and_accelerate():
    origin = (64.,64.)
    for part in particles(919,26):
        values=[]
        for p in np.linspace(0, 1, 61):
            pos, _, _ = magnetic_path(origin, part, float(p))
            values.append(math.hypot(pos[0]-origin[0], (pos[1]-origin[1])/.84))
        assert values[0] >= 17
        assert values[-1] == pytest.approx(0)
        assert all(b <= a+1e-9 for a,b in zip(values, values[1:]))
        before, _, _ = magnetic_path(origin, part, .24)
        after, _, _ = magnetic_path(origin, part, .26)
        later_before, _, _ = magnetic_path(origin, part, .64)
        later_after, _, _ = magnetic_path(origin, part, .66)
        # Radial speed, not total tangential speed along the curved path.
        def r(p):
            return math.hypot(p[0]-origin[0], (p[1]-origin[1])/.84)
        assert r(later_before)-r(later_after) > r(before)-r(after)


@pytest.mark.parametrize('tile_size', [1, 4, 7])
def test_raster_tiles_partition_nontransparent_source_without_overlap(tile_size):
    rng=np.random.default_rng(12)
    rgba=rng.integers(0,256,(13,17,4),dtype=np.uint8)
    rgba[3:9,4:11]=0
    rgba[rgba[...,3]==0]=0
    source=Image.fromarray(rgba)
    rebuilt=Image.new('RGBA',source.size)
    coverage=np.zeros((source.height,source.width),dtype=np.uint8)
    for tile in raster_tiles(source,tile_size):
        rebuilt.paste(tile.image,(tile.x,tile.y))
        coverage[tile.y:tile.y+tile.image.height,tile.x:tile.x+tile.image.width]+=1
    assert np.array_equal(np.asarray(rebuilt),rgba)
    assert coverage.max() == 1
    assert np.all(coverage[rgba[...,3]>0]==1)


def test_source_sprite_is_preserved_at_start_and_not_mutated():
    # Odd dimensions and a noncentral opaque region exercise tile offsets.
    source=Image.new('RGBA',(17,13))
    source.paste((194,43,97,187),(1,2,16,11))
    source.paste((12,203,79,255),(4,5,8,9))
    original=source.tobytes()
    canvas=Effect((128,128),scale=3)
    origin=(64.,64.)
    paint_digital_disintegration(canvas,0.,origin,source=source)
    expected=Image.new('RGBA',canvas.image.size)
    enlarged=source.resize((51,39),Image.Resampling.NEAREST)
    pos=(round((64-17/2)*3),round((64-13/2)*3))
    expected.alpha_composite(enlarged,pos)
    assert np.array_equal(np.asarray(canvas.image),np.asarray(expected))
    later=Effect((128,128),scale=3)
    paint_digital_disintegration(later,.55,origin,source=source)
    assert source.tobytes()==original
    assert later.image.tobytes()!=canvas.image.tobytes()


def test_void_collapse_retains_a_dark_core_then_resolves():
    count=dict((name,n) for name,n,_ in fx.ROWS)['void_implosion']
    middle=np.asarray(fx._draw_frame('void_implosion',12,count))
    later=np.asarray(fx._draw_frame('void_implosion',25,count))
    def black_area(im):
        return ((im[...,3]>200)&(im[...,:3].max(axis=2)<24)).sum()
    assert middle[64,64,3]>240 and middle[64,64,:3].max()<24
    assert black_area(middle)>700
    assert black_area(later)<black_area(middle)*.25
    visible=middle[middle[...,3]>80,:3].astype(int)
    # Fia's Void material is achromatic, including its antialiased edges.
    assert (visible.max(axis=1)-visible.min(axis=1)).max()<15
