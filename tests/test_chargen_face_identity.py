"""Identity controls must change shared geometry, not just one portrait."""
from dataclasses import replace
import itertools
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.face import Expression, EMOTIONS
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, polygon_area
from ambition_sprite2d_renderer.chargen.headdraw import (
    _eye_geometry, _eye_shapes, _human_lid_curve, _smooth_mouth_landmarks,
)
from ambition_sprite2d_renderer.chargen.spec import BOUNDS, CharacterSpec, generate, validate
from ambition_sprite2d_renderer.chargen.species import _midface_height
from ambition_sprite2d_renderer.chargen.svgout import Canvas

FIELDS = ('head_width', 'facial_length', 'forehead_slope', 'cheekbones',
          'orbit_depth', 'chin_projection')
NEUTRAL = dict(zip(FIELDS, (1.,1.,0.,0.,1.,0.)))


def test_identity_controls_are_seeded_and_explicit_neutral_values_roundtrip(tmp_path):
    a = generate('average_female', 19)
    b = generate('average_female', 20)
    assert a == generate('average_female', 19)
    assert tuple(getattr(a.face,k) for k in FIELDS) != tuple(getattr(b.face,k) for k in FIELDS)
    n = generate('average_female', 19, {'face': NEUTRAL})
    assert all(n.to_dict()['face'][k] == v for k,v in NEUTRAL.items())
    assert CharacterSpec.load(n.save(tmp_path/'neutral.yaml')) == n
    assert CharacterSpec.from_json(n.to_json()) == n
    # The old seed draws are unchanged by replacing just the new identity.
    assert a.body == n.body and a.hair == n.hair and a.palette == n.palette and a.outfit == n.outfit
    for field in FIELDS:
        assert any('face.'+field in err for err in validate(replace(n,face=replace(n.face,**{field: 9.}))))


def test_midface_warp_monotone_and_anchors_fixed():
    for length in (.88,1.,1.12):
        ys = [_midface_height(i/1000,length) for i in range(1001)]
        assert ys[0] == 0. and ys[-1] == 1.
        assert all(a<b for a,b in zip(ys,ys[1:]))
    short = build(generate('average_female', 19, {'face': {**NEUTRAL,'facial_length':.88}}))
    long = build(generate('average_female', 19, {'face': {**NEUTRAL,'facial_length':1.12}}))
    assert short.joints == long.joints
    assert short.head.top == long.head.top and short.head.bottom == long.head.bottom
    assert long.face['mouth_f']-long.face['eye_f'] > short.face['mouth_f']-short.face['eye_f']
    assert long.face['ear_f'] < short.face['ear_f']


@pytest.mark.parametrize('field', FIELDS)
def test_each_control_affects_distinct_geometry_and_preserves_joints(field):
    spec = generate('average_male', 6, {'face': NEUTRAL})
    lo, hi = BOUNDS['face.'+field]
    a = build(replace(spec,face=replace(spec.face,**{field:lo})))
    b = build(replace(spec,face=replace(spec.face,**{field:hi})))
    assert a.joints == b.joints
    if field == 'head_width':
        assert b.skull.section(b.fy(.4)).rx > a.skull.section(a.fy(.4)).rx
    elif field == 'facial_length':
        assert b.face['eye_f'] < a.face['eye_f']
    elif field == 'forehead_slope':
        assert b.head.point(0,b.fy(.25))[2] < a.head.point(0,a.fy(.25))[2]
    elif field == 'cheekbones':
        assert b.skull.section(b.fy(.55)).rx > a.skull.section(a.fy(.55)).rx
        assert b.skull.section(b.fy(.76)).rx < a.skull.section(a.fy(.76)).rx
    elif field == 'orbit_depth':
        assert b.head.bumps[-1](b.face['eye_alpha'],b.fy(b.face['eye_f'])) < a.head.bumps[-1](a.face['eye_alpha'],a.fy(a.face['eye_f']))
    else:
        assert b.head.point(0,b.fy(.96))[2] > a.head.point(0,a.fy(.96))[2]
    # Fia and other older face constructions may carry these fields but
    # must never acquire their geometry or move any joints as a result.
    for mode in ('classic','anatomical'):
        a0 = build(replace(a.spec,face=replace(a.spec.face,construction=mode)))
        b0 = build(replace(b.spec,face=replace(b.spec.face,construction=mode)))
        assert a0.skull.keys == b0.skull.keys and a0.head.keys == b0.head.keys
        for f in (.25,.45,.63,.9):
            assert a0.head.point(20.,a0.fy(f)) == b0.head.point(20.,b0.fy(f))


def test_all_identity_corner_combinations_have_ordered_landmarks_and_buried_necks():
    # 64 combinations of the six independent min/max controls, with a
    # heavy body and pointed chin: a demanding case for the neck overlap.
    spec = generate('heavy_male', 6, {'face': {'jaw':'pointed','jaw_width':.85}})
    for vals in itertools.product(*(BOUNDS['face.'+field] for field in FIELDS)):
        fig = build(replace(spec,face=replace(spec.face,**dict(zip(FIELDS,vals)))))
        assert fig.face['brow_f'] < fig.face['eye_f'] < fig.face['nose_tip_f'] < fig.face['mouth_f']
        assert all(k.rx>=0 and k.rzf>=0 and k.rzb>=0 for k in fig.head.keys)
        y = fig.neck.top
        head = [p for _,p in fig.head.ring(y,72)]
        neck = [p for _,p in fig.neck.ring(y,72)]
        for i in range(24):
            ang=math.tau*i/24
            def support(points):
                return max(p[0]*math.sin(ang)+p[2]*math.cos(ang) for p in points)
            assert support(neck)<support(head), (vals,i)


def test_extreme_faces_project_lids_and_visemes():
    # Test compound extremes across turnarounds, not just isolated knobs.
    for high in (False,True):
        fs={field: BOUNDS['face.'+field][high] for field in FIELDS}
        fs.update(eye_size=1.2, eye_spacing=.85, mouth_width=1.2)
        fig=build(generate('average_female', 2, {'face':fs}))
        for e in (Expression(),EMOTIONS['happy'],EMOTIONS['surprised']):
            up,lo=_smooth_mouth_landmarks(fig,e)
            assert up[0]==lo[0] and up[-1]==lo[-1]
            for sign in (-1.,1.):
                g=_eye_geometry(fig,sign,e)
                a,b=_human_lid_curve(g,True),_human_lid_curve(g,False)
                assert a[0]==b[-1] and a[-1]==b[0]
                assert all(y<=z+1e-6 for (_,y),(_,z) in zip(a,reversed(b)))
                for key in ('front','front_3q','side','back'):
                    ctx=make_ctx(fig,VIEW_BY_KEY[key],Canvas(2.5,(160,580)))
                    sh=_eye_shapes(ctx,g)
                    if key=='front': assert sh and polygon_area(sh['shape'])>0
                    if key=='back': assert sh is None
