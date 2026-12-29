"""Finch bill geometry and expression layer ownership."""
import pytest

from ambition_sprite2d_renderer.chargen import spec as S
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, with_viseme
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.headdraw import _mouth, _species_features, head_parts
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def finch(muzzle=1., depth=1., cap=0., patch=0.):
    return S.generate("average_male", 7, {"head": {
        "species": "finch", "muzzle": muzzle, "beak_depth": depth,
        "cap": cap, "face_patch": patch}})


@pytest.mark.parametrize("muzzle,depth,cap,patch", [(.6,.6,0.,0.),(1.,1.,.5,.5),(1.4,1.6,1.,1.)])
def test_finch_bill_is_a_single_expression_layer_in_each_view(muzzle,depth,cap,patch):
    fig = build(finch(muzzle,depth,cap,patch))
    for view in VIEWS:
        ctx = make_ctx(fig,view,Canvas(2.5,(160.,580.)))
        fixed, behind = ctx.new(), ctx.new()
        _species_features(ctx,fixed,behind)
        assert not fixed.els
        rest, opened = ctx.new(), ctx.new()
        _mouth(ctx,rest,with_viseme(EMOTIONS["neutral"],"rest"))
        _mouth(ctx,opened,with_viseme(EMOTIONS["neutral"],"a"))
        if view.c > -.05:
            assert not behind.els
            assert rest.els and opened.els and rest.els != opened.els
        else:
            assert behind.els
            assert not rest.els and not opened.els


def test_finch_head_uses_shared_size_controls_and_neck_socket():
    small, large = (build(finch(m,d)) for m,d in ((.6,.6),(1.4,1.6)))
    for key in ("beak", "beak_h", "beak_w"):
        assert large.face[key] > small.face[key]
    for fig in (small,large):
        r = fig.head.section(fig.neck_top.y)
        assert 0 < fig.neck_top.rx < r.rx
        assert fig.neck_top.cz + fig.neck_top.rzf < r.cz + r.rzf
        assert fig.neck_top.cz - fig.neck_top.rzb > r.cz - r.rzb
        for v in VIEWS:
            ctx = make_ctx(fig,v,Canvas(2.5,(160.,580.)))
            assert any(p.name == "head" and p.els for p in head_parts(ctx))


@pytest.mark.parametrize("eye_size,eye_spacing", [(.75,.85),(1.,1.),(1.2,1.15)])
def test_finch_spectacles_fit_and_share_attachments(eye_size, eye_spacing):
    from ambition_sprite2d_renderer.chargen.headdraw import (
        _eye_geometry, _finch_spectacle_geometry, _inside_head, glasses_parts)
    spec = finch()
    spec.face.eye_size = eye_size
    spec.face.eye_spacing = eye_spacing
    spec.outfit.accessories = ["glasses"]
    fig = build(spec)
    eyes = {sgn: _eye_geometry(fig, sgn, EMOTIONS["neutral"]) for sgn in (-1., 1.)}
    lenses, bridge = _finch_spectacle_geometry(fig, eyes)
    assert bridge[0] == lenses[-1.]["inner"]
    assert bridge[-1] == lenses[1.]["inner"]
    for sign, lens in lenses.items():
        assert lens["inner"] in lens["ring"]
        assert lens["outer"] in lens["ring"]
        assert lens["temple"][0] == lens["outer"]
        ring = lens["ring"]
        # The lens is flat: every point of the rim is in one plane.
        a, b, c = ring[0], ring[21], ring[42]
        u, w = ([m-n for m, n in zip(q, a)] for q in (b, c))
        n = (u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0])
        size = sum(k*k for k in n)**.5
        assert all(abs(sum(k*(m-o) for k, m, o in zip(n, q, a)))/size < 1e-6 for q in ring)
        # It is clear of the feathers, on its own side, and round its eye.
        assert not any(_inside_head(fig, q) for q in ring)
        assert all(sign*q[0] > 0 for q in ring)
        eye = [sign*fig.head.point(*eyes[sign][k], 0.)[0] for k in ("inner", "outer")]
        assert min(sign*q[0] for q in ring) < min(eye) and max(eye) < max(sign*q[0] for q in ring)
    for v in VIEWS:
        ctx = make_ctx(fig, v, Canvas(2.5, (160.,580.)))
        parts = glasses_parts(ctx)
        assert parts and all(p.feature == "acc:glasses" and p.bone == "head" and p.z > 55.9 for p in parts)
    spec.outfit.accessories = []
    ctx = make_ctx(build(spec), VIEWS[0], Canvas(2.5, (160.,580.)))
    assert not glasses_parts(ctx)


@pytest.mark.parametrize("view", VIEWS[:3])
def test_finch_cartoon_mouth_uses_expression_and_viseme(view):
    from ambition_sprite2d_renderer.chargen.face import Expression
    ctx = make_ctx(build(finch()), view, Canvas(2.5,(160.,580.)))
    def mouth(e):
        pt = ctx.new()
        _mouth(ctx, pt, e)
        return pt.els
    # Smiling, scowling, widening, rounding and asymmetry work even at
    # identical jaw openings. The old bill reacted only to jaw opening.
    shapes = [mouth(Expression(open=.25, **kw)) for kw in (
        {}, {"smile":1.}, {"smile":-.9}, {"wide":.35}, {"round":.8}, {"skew":.7})]
    assert all(a != b for i,a in enumerate(shapes) for b in shapes[i+1:])
    # A genuinely open cavity is drawn, rather than hidden by two hulls.
    assert any(el.fill == "#3e2527" for el in mouth(Expression(open=.75)))
    assert not any(el.fill == "#3e2527" for el in mouth(Expression()))
    for emo in EMOTIONS.values():
        for vis in ("rest","a","e","o","m"):
            assert mouth(with_viseme(emo,vis))


def test_finch_eyes_use_the_visible_arc_and_blink_respects_face_layers():
    from ambition_sprite2d_renderer.chargen.face import expression_palette
    from ambition_sprite2d_renderer.chargen.headdraw import _eye_geometry, _eye_shapes, face_parts
    spec = finch()
    spec.outfit.accessories = ['glasses']
    spec.face.expression_profile = 'dennis'
    fig = build(spec)
    palette = expression_palette('dennis')
    for view in VIEWS[:3]:
        ctx = make_ctx(fig, view, Canvas(2.5, (160., 580.)))
        for emotion in palette.values():
            for sign in (-1., 1.):
                shape = _eye_shapes(ctx, _eye_geometry(fig,sign,emotion))
                if shape is not None:
                    assert len(shape['top']) == len(shape['bottom']) >= 7
                    # Both lids are sampled along the same azimuth arc.
                    # The open area is finite even at grazing angles.
                    assert all(abs(x) < 100. and abs(y) < 1000. for x,y in shape['shape'])
        parts = {p.name:p for p in face_parts(ctx)}
        assert parts['face_eyes__neutral'].z < parts['face_blink'].z < parts['face_brows__neutral'].z
        assert parts['face_blink'].z < parts['face_mouth__neutral__rest'].z
    # A far eye is clipped to the visible inner portion at 3/4 yaw,
    # rather than disappearing as soon as the centre turns away.
    ctx = make_ctx(fig,VIEWS[1],Canvas(2.5,(160.,580.)))
    near = _eye_shapes(ctx,_eye_geometry(fig,-1.,palette['neutral']))
    far = _eye_shapes(ctx,_eye_geometry(fig,1.,palette['neutral']))
    assert near and far
    assert len(far['top']) < len(near['top'])


def test_finch_identity_controls_are_opt_in_and_round_trip():
    values = dict(crown_recession=.82, cheek_taper=.68,
                  eye_aperture=.68, feather_detail=.55)
    spec = S.generate('average_male', 7, {'head': {'species': 'finch', **values}})
    assert S.complete(spec.to_dict()).head == spec.head
    default = finch()
    assert (default.head.crown_recession, default.head.cheek_taper,
            default.head.eye_aperture, default.head.feather_detail) == (0., 0., 1., 1.)
    other = S.generate('average_male', 7, {'head': {'species': 'dog', **values}})
    assert all(key not in other.to_dict()['head'] for key in values)


@pytest.mark.parametrize('taper', [0., .68, 1.])
def test_finch_taper_fits_neck_and_preserves_facial_levels(taper):
    plain = build(finch())
    spec = finch()
    spec.head.cheek_taper = taper
    fig = build(spec)
    for key in ('eye_f', 'brow_f', 'mouth_f', 'nose_tip_f'):
        assert fig.face[key] == plain.face[key]
    assert fig.head.section(fig.fy(.36)).rx == plain.head.section(plain.fy(.36)).rx
    assert fig.head.section(fig.fy(.84)).rx <= plain.head.section(plain.fy(.84)).rx
    ring = fig.head.section(fig.neck_top.y)
    assert 0 < fig.neck_top.rx < ring.rx
    assert fig.neck_top.cz + fig.neck_top.rzf < ring.cz + ring.rzf
    assert fig.neck_top.cz - fig.neck_top.rzb > ring.cz - ring.rzb


def test_finch_receding_crown_uses_same_field_at_all_angles():
    from ambition_sprite2d_renderer.chargen.headdraw import _finch_fields
    spec = finch(cap=1.)
    spec.head.crown_recession = 1.
    b = make_ctx(build(spec), VIEWS[0], Canvas(2.5,(160.,580.)))
    a = make_ctx(build(finch(cap=1.)), VIEWS[0], Canvas(2.5,(160.,580.)))
    assert _finch_fields(a, 0., .20)[0] > 0.
    assert _finch_fields(b, 0., .20)[0] < 0.
    assert _finch_fields(a, 150., .20) == _finch_fields(b, 150., .20)
    assert _finch_fields(b, -50., .20) == _finch_fields(b, 50., .20)


@pytest.mark.parametrize('aperture', [.45, .68, 1.])
def test_finch_hooded_lids_keep_globe_and_expression_geometry(aperture):
    from ambition_sprite2d_renderer.chargen.headdraw import _eye_geometry, _eye_shapes, face_parts
    spec = finch()
    spec.head.eye_aperture = aperture
    fig = build(spec)
    neutral = EMOTIONS['neutral']
    for sign in (-1., 1.):
        globe = _eye_geometry(fig, sign, neutral, finch_globe=True)
        reference = _eye_geometry(build(finch()), sign, neutral)
        assert globe == reference
        lids = _eye_geometry(fig, sign, neutral)
        assert lids['top'][1] >= globe['top'][1]
        assert lids['bottom'][1] <= globe['bottom'][1]
        assert lids['inner'] == globe['inner'] and lids['outer'] == globe['outer']
    for view in VIEWS[:3]:
        ctx = make_ctx(fig, view, Canvas(2.5,(160.,580.)))
        for emotion in EMOTIONS.values():
            for sign in (-1., 1.):
                shape = _eye_shapes(ctx, _eye_geometry(fig, sign, emotion))
                if shape is not None:
                    assert len(shape['top']) == len(shape['bottom']) >= 7
        assert any(part.name == 'face_eyes__neutral' for part in face_parts(ctx))


def test_finch_feather_detail_changes_small_marks_not_head_geometry():
    from ambition_sprite2d_renderer.chargen.headdraw import _finch_plumage
    a, b = finch(cap=1.), finch(cap=1.)
    b.head.feather_detail = 0.
    figures = [build(a), build(b)]
    assert figures[0].head.keys == figures[1].head.keys
    counts = []
    for fig in figures:
        ctx = make_ctx(fig, VIEWS[1], Canvas(2.5,(160.,580.)))
        pt = ctx.new()
        _finch_plumage(ctx, pt)
        counts.append(len(pt.els))
    assert counts[0] > counts[1] > 0


def test_ken_sparrow_recipe_and_expression_parts():
    from ambition_sprite2d_renderer.targets.characters.townsfolk import SPECS, load, publication_rows
    from ambition_sprite2d_renderer.chargen.rig import draw_views
    spec, game = load(SPECS.parent / 'lineage_variants' / 'math_ken_sparrow_first.chargen.yaml')
    assert game['character_id'] == 'npc_math_ken_sparrow'
    assert spec.head.species == 'finch' and spec.head.eye_aperture < 1.
    assert {'idle', 'talk', 'walk', 'think', 'wave'} <= set(publication_rows(game))
    _, views = draw_views(spec, VIEWS)
    assert len(views) == 5
    for view in views[:3]:
        parts = {p.name for p in view.parts}
        assert {'head', 'face_eyes__neutral', 'face_brows__neutral',
                'face_mouth__neutral__rest', 'torso__suit_tie'} <= parts
