"""Opt-in sculpted human faces preserve the shared skull and animation rig."""
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.headdraw import _human_face_planes, _human_nose
from ambition_sprite2d_renderer.chargen.spec import generate, validate, CharacterSpec
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.targets.characters.fia import load_spec


def test_face_relief_is_opt_in_and_serializable():
    spec = generate('average_female', 13)
    assert spec.face.relief == 0
    assert 'relief' not in spec.to_dict()['face']
    spec.face.relief = .75
    assert CharacterSpec.from_json(spec.to_json()) == spec
    spec.face.relief = 1.01
    assert any('face.relief' in err for err in validate(spec))


def test_relief_preserves_skull_and_joints_but_projects_nose_forward():
    spec = load_spec('fia')
    sculpted = build(spec)
    classic = build(replace(spec, face=replace(spec.face, relief=0, nose_size=1.04)))
    assert sculpted.skull.keys == classic.skull.keys
    assert sculpted.joints == classic.joints
    y = sculpted.fy(sculpted.face['nose_tip_f'])
    a = classic.head.point(0, y)
    b = sculpted.head.point(0, y)
    assert b[2] > a[2] + .02 * sculpted.hh
    for key in ('front_3q', 'side'):
        view = VIEW_BY_KEY[key]
        assert view.project(b)[0] > view.project(a)[0]
    for look in ('fia_touched', 'fia_void'):
        other = build(load_spec(look))
        assert other.joints == sculpted.joints
        for f in (.4, .475, .57, .63, .68, .9):
            for angle in (-65, -25, 0, 25, 65):
                assert other.head.point(angle, other.fy(f)) == pytest.approx(sculpted.head.point(angle, sculpted.fy(f)))


def test_face_planes_are_fixed_art_and_not_visible_from_behind():
    fig = build(load_spec('fia'))
    for key in ('front', 'front_3q', 'side', 'back_3q', 'back'):
        ctx = make_ctx(fig, VIEW_BY_KEY[key], Canvas(2.5, (160, 580)))
        planes, nose = ctx.new(), ctx.new()
        _human_face_planes(ctx, planes)
        _human_nose(ctx, nose)
        assert bool(planes.els) == (not key.startswith('back'))
        assert bool(nose.els) == (not key.startswith('back'))
    classic = build(generate('average_female', 13, {"face": {"construction": "classic"}}))
    ctx = make_ctx(classic, VIEW_BY_KEY['front_3q'], Canvas(2.5, (160, 580)))
    pt = ctx.new()
    _human_face_planes(ctx, pt)
    assert not pt.els


def test_jaw_roundness_is_opt_in_and_preserves_upper_head():
    spec = generate('average_female', 13, {'face': {'construction': 'classic'}})
    assert spec.face.jaw_roundness == 0
    assert 'jaw_roundness' not in spec.to_dict()['face']
    base = build(spec)
    spec.face.jaw_roundness = .8
    assert CharacterSpec.from_json(spec.to_json()) == spec
    rounded = build(spec)
    assert base.joints == rounded.joints
    for f in (.1, .4, .6):
        for a in (0, 45, 90, 180):
            assert rounded.skull.point(a, rounded.fy(f)) == pytest.approx(base.skull.point(a, base.fy(f)))
    # Back of the chin ring is pulled forward; the bottom section is shallower.
    y = base.fy(1)
    assert rounded.skull.point(180, y)[2] > base.skull.point(180, y)[2]
    assert rounded.skull.section(y).rzb < base.skull.section(y).rzb
    spec.face.jaw_roundness = 1.01
    assert any('face.jaw_roundness' in err for err in validate(spec))


def test_anatomical_construction_is_opt_in():
    spec = generate('average_female', 13, {'face': {'construction': 'classic'}})
    assert spec.face.construction == 'classic'
    assert spec.to_dict()['face']['construction'] == 'classic'
    classic = build(spec)
    spec.face.construction = 'anatomical'
    assert CharacterSpec.from_json(spec.to_json()) == spec
    anatomical = build(spec)
    assert anatomical.skull.keys == classic.skull.keys
    assert anatomical.joints == classic.joints
    spec.face.construction = 'invalid'
    assert any('face.construction' in err for err in validate(spec))


def test_anatomical_eye_aperture_foreshortens_and_occludes():
    from ambition_sprite2d_renderer.chargen.face import Expression
    from ambition_sprite2d_renderer.chargen.headdraw import _eye_geometry, _eye_shapes

    fig = build(load_spec('fia'))
    def widths(key):
        ctx = make_ctx(fig, VIEW_BY_KEY[key], Canvas(2.5, (160, 580)))
        result = []
        for sign in (-1, 1):
            sh = _eye_shapes(ctx, _eye_geometry(fig, sign, Expression()))
            xs = [x for x, y in sh['shape']] if sh else [0.]
            result.append(max(xs) - min(xs))
        return sorted(result)
    front = widths('front')
    assert front[0] == pytest.approx(front[1])
    far, near = widths('front_3q')
    assert .35 * near < far < near < front[0]
    assert widths('side')[0] == 0
    assert widths('back') == [0, 0]


def test_anatomical_orbit_does_not_expand_the_temple_silhouette():
    """A visible eye is not a reason to grow a bump on the head's outline."""
    from ambition_sprite2d_renderer.chargen.geometry import View

    spec = generate('average_female', 13)
    spec.face.construction = 'anatomical'
    spec.face.relief = .83
    fig = build(spec)
    for yaw in (30, 45, 60):
        view = View('orbit_test', yaw, 'Orbit test')
        for f in (.40, .43, .46, .475, .50):
            y = fig.fy(f)
            skull_x = [view.project(p)[0] for _, p in fig.skull.ring(y, 144)]
            face_x = [view.project(p)[0] for _, p in fig.head.ring(y, 144)]
            # Broad facial planes may differ slightly from the skull; do
            # not permit the old 8.2%-of-head-height localized orbital bump.
            assert max(face_x) - max(skull_x) < .04 * fig.hh
            assert min(skull_x) - min(face_x) < .04 * fig.hh


def test_smooth_is_the_standard_human_default_only():
    from ambition_sprite2d_renderer.chargen.family import face_construction
    spec = generate("average_female", 13)
    assert spec.face.construction == "auto"
    assert "construction" not in spec.to_dict()["face"]
    assert face_construction(spec) == "smooth"
    smooth = build(spec)
    assert smooth.head.shape_preserving and smooth.skull.shape_preserving
    for family in ("crew", "cast", "void", "gnome"):
        other = generate("average_female", 13, {"family": family})
        assert face_construction(other) == "classic"
    for mode in ("classic", "anatomical", "smooth"):
        other = replace(spec, face=replace(spec.face, construction=mode))
        assert CharacterSpec.from_json(other.to_json()) == other
        assert build(other).joints == smooth.joints
    assert face_construction(load_spec("fia")) == "anatomical"


@pytest.mark.parametrize("base", ["average_female", "average_male"])
def test_smooth_jaw_variants_affect_the_whole_lower_head(base):
    spec = generate(base, 13, {"face": {"jaw_width": 1.0, "jaw_roundness": 0.0}})
    shapes = {jaw: build(replace(spec, face=replace(spec.face, jaw=jaw)))
              for jaw in ("square", "pointed")}
    for f in (.74, .84, .91, .96):
        assert shapes["square"].skull.section(shapes["square"].fy(f)).rx > shapes["pointed"].skull.section(shapes["pointed"].fy(f)).rx
    assert shapes["square"].joints == shapes["pointed"].joints


def test_smooth_nose_styles_use_distinct_continuous_relief():
    from ambition_sprite2d_renderer.chargen.spec import NOSES

    spec = generate('average_female', 13, {'face': {'nose_size': 1., 'relief': 0.}})
    profiles = {}
    for nose in NOSES:
        fig = build(replace(spec, face=replace(spec.face, nose=nose)))
        bump = fig.head.forward_bumps[0]
        profiles[nose] = tuple(bump(0., fig.fy(f / 1000)) / fig.hh
                               for f in range(400, 751, 5))
        assert max(profiles[nose]) > .04
        for f in (.47, .53, .60, .66, .71):
            for angle in (0., 7., 15., 30., 45.):
                assert bump(angle, fig.fy(f)) == pytest.approx(bump(-angle, fig.fy(f)))
        assert max(abs(a-b) for a,b in zip(profiles[nose], profiles[nose][1:])) < .02
        assert bump(180., fig.fy(.60)) == 0.
    assert len(set(profiles.values())) == len(NOSES)
    assert max(profiles['long']) > max(profiles['button'])
    assert profiles['hooked'] != profiles['straight']


@pytest.mark.parametrize('base', ['slim_female', 'average_female', 'heavy_female',
                                 'slim_male', 'average_male', 'heavy_male'])
def test_smooth_neck_socket_is_buried_without_moving_joints(base):
    import math
    spec = generate(base, 13)
    fig = build(spec)
    classic = build(replace(spec, face=replace(spec.face, construction='classic')))
    assert fig.joints == classic.joints
    y = fig.neck.top
    assert y == pytest.approx(fig.fy(.60))
    head = [p for _, p in fig.head.ring(y, 144)]
    neck = [p for _, p in fig.neck.ring(y, 144)]
    # Compare support functions in every horizontal direction, not just
    # the front and side projections: the top rim must be wholly buried.
    for angle in range(0, 360, 5):
        a = math.radians(angle)
        def support(points):
            return max(p[0]*math.sin(a)+p[2]*math.cos(a) for p in points)
        assert support(neck) < support(head)


def test_smooth_face_planes_and_nostrils_follow_visible_views():
    fig = build(generate('average_female', 13, {'face': {'nose': 'hooked'}}))
    for key, view in VIEW_BY_KEY.items():
        ctx = make_ctx(fig, view, Canvas(2.5, (160, 580)))
        planes, nose = ctx.new(), ctx.new()
        _human_face_planes(ctx, planes)
        _human_nose(ctx, nose)
        assert bool(planes.els) == (not key.startswith('back'))
        assert bool(nose.els) == (not key.startswith('back'))
