"""Regression contracts for the mesh-head/chargen garment bridge."""
import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.chargen import face, flat_art, mantle, rig
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.experiments.mallory_mesh import eve_chargen as eve


def test_flat_art_keeps_holes_and_corner_touching_islands():
    mask = np.ones((5, 5), bool)
    mask[1:4, 1:4] = False
    mask[2, 2] = True
    rings = list(flat_art.contours(mask))
    assert len(rings) == 3
    def area(r):
        return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(r,r[1:]+r[:1]))/2
    assert sum(map(area, rings)) == mask.sum()
    assert len(list(flat_art.contours(np.eye(2, dtype=bool)))) == 2


def test_flat_art_requires_binary_alpha():
    with pytest.raises(ValueError, match='binary alpha'):
        flat_art.fragment(Image.new('RGBA', (2, 2), (0, 0, 0, 128)))


def test_mantle_surface_has_shoulder_clearance_and_front_gather():
    p = dict(neck_y=0.,hem_y=10.,collar_x=3.,collar_z=2.,shoulder_x=12.,
             shoulder_z=6.,back_drop=3.)
    assert mantle.drape_point(np.pi/2, 1., **p)[0] == pytest.approx(12.)
    assert mantle.drape_point(0., 0., **p)[2] == pytest.approx(2.)
    assert mantle.drape_point(0., 1., **p)[1] < mantle.drape_point(np.pi, 1., **p)[1]
    with pytest.raises(ValueError):
        mantle.Mantle(clearance=.8)


def test_eyes_and_visemes_are_independent_art():
    e = face.expression_palette(eve.character_spec().face.expression_profile)['neutral']
    eyes, _ = eve.facial_art(e, 'eyes', size=128)
    rest, a = eve.facial_art(face.with_viseme(e,'rest'), 'mouth', size=128)
    opened, b = eve.facial_art(face.with_viseme(e,'a'), 'mouth', size=128)
    assert np.any(eyes[:,:,3])
    assert not np.array_equal(rest, opened) or a != b
    assert not np.any(eyes[80:,:,3])


def test_custom_art_binds_to_native_head_and_upper_arms(tmp_path):
    spec = eve.character_spec()
    view = next(v for v in VIEWS if v.key == 'front_3q')
    with eve.using_art():
        fig, drawn = rig.draw_views(spec, [view])
    dv = drawn[0]
    parts = {p.name:p for p in dv.parts}
    assert len(parts) == len(dv.parts)
    assert parts['head'].bone == 'head'
    assert parts[face.eyes_part('neutral')].opacity_default == 1
    assert parts[face.mouth_part('neutral','rest')].opacity_default == 1
    assert parts['mantle_body'].bone == 'torso'
    for depth in ('near','far'):
        flap = parts[f'{depth}_mantle_flap']
        assert flap.bone == f'{depth}_arm_u'
        assert flap.feature == 'mantle:short'
    svg = tmp_path / 'eve.svg'
    svg.write_text(rig.character_svg(spec,[view],drawn=(fig,drawn)))
    doc = rig.view_document(spec,fig,dv,svg,tmp_path)
    bound = {p['name']:p for p in doc['parts']}
    for depth in ('near','far'):
        assert bound[f'{depth}_mantle_flap']['depth_group'] == f'{depth}_arm_u'
    assert '<image' not in svg.read_text()


def test_eve_natural_open_hand_roll_preserves_wrist_and_chirality():
    from dataclasses import replace
    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.chargen.draw import _hand_frame
    from ambition_sprite2d_renderer.chargen.geometry import cross3
    from ambition_sprite2d_renderer.chargen.hand import orient_open_frame

    fig = build(eve.character_spec())
    changed = 0
    for side in ('right', 'left'):
        frame = _hand_frame(fig, side)
        for view in (*VIEWS, *(replace(v, mirrored=True) for v in VIEWS)):
            w, u, v, n, length = orient_open_frame(view, frame, side, natural=True)
            assert (w, u, length) == (frame[0], frame[1], frame[4])
            assert np.dot(v, frame[2]) >= -1e-8
            assert np.dot(cross3(u, v), n) == pytest.approx(1. if side == 'right' else -1.)
            assert np.dot(u, v) == pytest.approx(0., abs=1e-9)
            assert np.dot(u, n) == pytest.approx(0., abs=1e-9)
            old = orient_open_frame(view, frame, side)
            changed += np.dot(v, old[2]) < -.99
    assert changed


def test_hanging_skirt_opt_in_and_legacy_serialization():
    from ambition_sprite2d_renderer.chargen import spec as S

    s = eve.character_spec()
    assert S.validate(s) == []
    assert S.CharacterSpec.from_json(s.to_json()) == s
    old = S.generate('average_female', 17)
    assert 'bottom_drape' not in old.to_dict()['outfit']
    assert 'open_hand_roll' not in old.to_dict()['body']
    with pytest.raises(ValueError, match='bottom_drape'):
        S.generate('average_female', 17, {'outfit': {'bottom': 'trousers', 'bottom_drape': 'hanging'}})


def test_hanging_skirt_channels_and_independent_coat(tmp_path):
    from ambition_sprite2d_renderer.chargen import spec as S
    from ambition_sprite2d_renderer.chargen.drape import PANEL_BONES, SKIRT_PANEL_BONES, cloth_channels
    from ambition_sprite2d_renderer.chargen.motion import _solve_frames, build_library
    from ambition_sprite2d_renderer.chargen.pose3d import ViewSolver

    # A generic skirt and a coat can coexist, with separate named bones.
    s = S.generate('average_female', 17, {'outfit': dict(
        bottom='long_skirt', bottom_drape='hanging', bottom_hem_band=.065,
        outer='coat', outer_length='ankle', outer_open=False,
        outer_drape='hanging', outer_vent=0., wardrobe=[], accessories=[])})
    view = next(v for v in VIEWS if v.key == 'side')
    fig, drawn = rig.draw_views(s, [view])
    dv = drawn[0]
    raw = rig.view_document(s, fig, dv, tmp_path/'dress.svg', tmp_path)
    names = {p.name: p for p in dv.parts}
    for b in SKIRT_PANEL_BONES:
        p = names[b+'__legwear']
        assert p.bone == b and p.depth_layer == 'fixed'
        assert p.attachment[0] == 'pelvis'
    assert names[SKIRT_PANEL_BONES[0]+'__legwear'].attachment == names[SKIRT_PANEL_BONES[1]+'__legwear'].attachment
    assert not any('_skirt__legwear' in n or '_skirt_lower__legwear' in n or n.endswith('__legwear_drape') for n in names)
    assert set(PANEL_BONES+SKIRT_PANEL_BONES) <= {b['name'] for b in raw['bones']}
    solver = ViewSolver(fig, view, raw, rig.PX_PER_CM)
    assert solver.depth_sorter.has_shell
    for clip in ('walk', 'crouch'):
        frames = _solve_frames(build_library(fig)[clip], solver)
        for f in frames:
            world, _ = solver._probe.solve('rest', 0., sampled_channels=f)
            for pair in (PANEL_BONES, SKIRT_PANEL_BONES):
                expected = cloth_channels(world, solver.rest_world, view, px_per_cm=rig.PX_PER_CM, panel_bones=pair)
                assert {k:f[k] for k in expected} == pytest.approx(expected)
        if clip == 'walk':
            assert any(abs(f[SKIRT_PANEL_BONES[0]]-f[SKIRT_PANEL_BONES[1]]) > 1. for f in frames)
        else:
            assert any(f[f'bone.{SKIRT_PANEL_BONES[0]}.scale_y'] < .99 for f in frames)
