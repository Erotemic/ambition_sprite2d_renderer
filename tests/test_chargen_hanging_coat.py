"""Continuous hanging garments are optional and use the final posed legs."""
import math

import pytest

from ambition_sprite2d_renderer.chargen import spec as S
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drape import PANEL_BONES, cloth_channels, hanging_loft
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.motion import _solve_frames, build_library
from ambition_sprite2d_renderer.chargen.pose3d import ViewSolver
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM, draw_views, view_document
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.wear import skirt_loft


def make_spec(base='average_male', **changes):
    outfit = dict(top='shirt', outer='coat', outer_length='ankle',
                  outer_open=False, outer_vent=0., outer_drape='hanging',
                  bottom='trousers', accessories=[], wardrobe=[])
    outfit.update(changes)
    return S.generate(base, 17, {'outfit': outfit})


@pytest.mark.parametrize('change', [{'outer_open':True}, {'outer_vent':.4},
                                     {'outer_length':'hip'}, {'outer':'jacket'}])
def test_incompatible_hanging_cuts_are_reported(change):
    with pytest.raises(ValueError, match='outer_drape'):
        make_spec(**change)


@pytest.mark.parametrize('base', ['slim_male', 'heavy_male', 'average_female'])
def test_hanging_profile_preserves_waist_and_releases_hem(base):
    s = make_spec(base)
    assert S.validate(s) == []
    assert S.CharacterSpec.from_json(s.to_json()) == s
    fig = build(s)
    ctx = make_ctx(fig, VIEWS[2], Canvas(1., (0.,0.)))
    shell = skirt_loft(fig, fig.y_belt, ctx.plan['outer_hem'], .55*fig.k, 1.2,
                       base=outer_shell(ctx))
    hanging = hanging_loft(fig, shell)
    assert hanging.section(shell.top) == shell.section(shell.top)
    for name in ('rx','rzf','rzb'):
        assert getattr(hanging.section(shell.bottom),name) > getattr(shell.section(shell.bottom),name)


@pytest.fixture(scope='module')
def rig(tmp_path_factory):
    path = tmp_path_factory.mktemp('coat')
    s = make_spec('heavy_male')
    fig, views = draw_views(s, (VIEWS[2],))
    dv = views[0]
    raw = view_document(s,fig,dv,path/'coat.svg',path)
    return fig, dv, raw


def test_final_leg_pose_drives_independent_cloth(rig):
    fig, dv, raw = rig
    solver = ViewSolver(fig,dv.view,raw,PX_PER_CM)
    assert solver.depth_sorter.has_shell
    neutral = cloth_channels(solver.rest_world, solver.rest_world,dv.view,px_per_cm=PX_PER_CM)
    for bone in PANEL_BONES:
        assert neutral[bone] == pytest.approx(0.)
        assert neutral[f'bone.{bone}.scale_y'] == 1.
    lib = build_library(fig)
    for name in ('walk','run','crouch','jump'):
        frames = _solve_frames(lib[name],solver)
        assert all(math.isfinite(f[bone]) and abs(f[bone]) <= 29. for f in frames for bone in PANEL_BONES)
        assert all(.58 <= f[f'bone.{bone}.scale_y'] <= 1. for f in frames for bone in PANEL_BONES)
        for f in frames:
            world, _ = solver._probe.solve('rest',0.,sampled_channels=f)
            expected = cloth_channels(world,solver.rest_world,dv.view,px_per_cm=PX_PER_CM)
            assert {k:f[k] for k in expected} == pytest.approx(expected)
        if name in ('walk','run'):
            assert any(abs(f[PANEL_BONES[0]]-f[PANEL_BONES[1]]) > 1. for f in frames)
        if name == 'crouch':
            assert any(f[f'bone.{PANEL_BONES[0]}.scale_y'] < .99 for f in frames)


def test_legacy_coat_keeps_legged_construction(tmp_path):
    s = make_spec(outer_drape='legged')
    fig, views = draw_views(s,(VIEWS[2],))
    dv = views[0]
    raw = view_document(s,fig,dv,tmp_path/'coat.svg',tmp_path)
    assert not any(b['name'] in PANEL_BONES for b in raw['bones'])
    assert any(p['name']=='near_skirt__outer' for p in raw['parts'])
    solver = ViewSolver(fig,dv.view,raw,PX_PER_CM)
    f = _solve_frames(build_library(fig)['walk'],solver)[0]
    assert not any('outer_drape' in k for k in f)
