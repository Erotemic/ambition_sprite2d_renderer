"""Neck/girdle continuity and shared anatomy contracts."""
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import LoftSpan
from ambition_sprite2d_renderer.chargen.spec import BASES, CharacterSpec, generate
from ambition_sprite2d_renderer.chargen.wear import neckline


@pytest.mark.parametrize('base', sorted(BASES))
@pytest.mark.parametrize('family', ['standard', 'crew', 'cast', 'void'])
def test_human_neck_is_a_continuous_surface_with_stable_sockets(base, family):
    spec = generate(base, 13, {'family': family})
    fig = build(spec)
    old = build(replace(spec, body=replace(spec.body, neck_profile='classic')))
    assert isinstance(fig.neck, LoftSpan) and isinstance(fig.torso, LoftSpan)
    assert fig.neck.source is fig.torso.source
    assert fig.joints == old.joints
    assert fig.neck_top == old.neck_top
    assert fig.torso.top == old.torso.top
    assert fig.neck.bottom == old.neck.bottom
    y = fig.torso.top
    for alpha in range(0, 360, 30):
        for t in (0., .6):
            a, b = fig.neck.shell(t), fig.torso.shell(t)
            assert a.point(alpha, y) == pytest.approx(b.point(alpha, y))
            assert a.point(alpha, y+.1) == pytest.approx(b.point(alpha, y+.1))
        # Compare tangents on either side of the anatomical join, rather
        # than only matching the exact endpoint of two separate splines.
        eps = 1e-4
        center = fig.neck.point(alpha, y)
        left = fig.neck.point(alpha, y-eps)
        right = fig.torso.point(alpha, y+eps)
        assert [(c-l)/eps for c,l in zip(center,left)] == pytest.approx(
            [(r-c)/eps for r,c in zip(right,center)], abs=.003)


@pytest.mark.parametrize('base', ['slim_female', 'heavy_male'])
def test_trapezius_fullness_does_not_move_bust_or_skeleton(base):
    spec = generate(base, 13, {'body': {'bust_profile':'natural','bust':.55}})
    a = build(replace(spec, body=replace(spec.body, trapezius=0.)))
    b = build(replace(spec, body=replace(spec.body, trapezius=1.5)))
    assert a.joints == b.joints
    assert a.torso.forward_bumps == b.torso.forward_bumps
    y = a.torso.top
    assert b.torso.section(y).rx > a.torso.section(y).rx
    assert b.torso.point(180.,y)[2] < a.torso.point(180.,y)[2]
    assert a.torso.point(0.,y) == pytest.approx(b.torso.point(0.,y))
    assert a.torso.section(a.y_chest) == b.torso.section(b.y_chest)


def test_neck_schema_and_collar():
    s = generate('average_male', 13, {'body': {'neck_profile':'anatomical','trapezius':.6}})
    assert CharacterSpec.from_json(s.to_json()).body.trapezius == .6
    assert 'neck_profile' not in s.to_dict()['body']
    assert 'trapezius' not in generate('average_male',13).to_dict()['body']
    f = build(s)
    edge = neckline(f, 'crew')
    assert edge(180.,f.y_nb) > edge(90.,f.y_nb) > edge(0.,f.y_nb)
    old = replace(s, body=replace(s.body, neck_profile='classic'))
    assert CharacterSpec.from_json(old.to_json()).body.neck_profile == 'classic'
    assert not build(old).anatomical_neck


def test_nonhuman_neck_unchanged():
    s = generate('average_male', 13, {'head': {'species':'horse'}})
    a = build(s)
    b = build(replace(s, body=replace(s.body, neck_profile='classic')))
    assert a.neck.keys == b.neck.keys and a.torso.keys == b.torso.keys
    assert a.joints == b.joints


@pytest.mark.parametrize('view_key', ['front', 'front_3q', 'side', 'back'])
def test_neck_attachment_audit(view_key, tmp_path):
    from ambition_sprite2d_renderer.authoring.pose_audit import audit_document
    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document

    spec = generate('average_female', 13, {'body': {'bust_profile':'natural','bust':.55},
                    'outfit': {'top':'tshirt', 'outer':'none','hat':'none','accessories':[]}})
    fig, (dv,) = draw_views(spec, [VIEW_BY_KEY[view_key]])
    data = view_document(spec, fig, dv, tmp_path/'probe.svg', tmp_path)
    def gaps(channels):
        probe = dict(data, clips={'probe': {'loop': False, 'frames': 1, 'duration_ms': 100,
                                  'channels': {k: {'const':v} for k,v in channels.items()}}})
        return [finding for frame in audit_document(RigDocument(probe)).frames
                for finding in frame.findings if finding.code == 'part_continuity_gap']
    assert not gaps({})
    assert gaps({'bone.head.y': -12.})
