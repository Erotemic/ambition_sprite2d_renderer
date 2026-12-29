"""Distinctive finch crown and utility coat use shared multiview rig parts."""
from copy import deepcopy
from dataclasses import replace

from ambition_sprite2d_renderer.chargen import spec as S
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.headdraw import _finch_crown_feathers, head_parts
from ambition_sprite2d_renderer.chargen.rig import draw_views, one_sided
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.targets.characters.townsfolk import SPECS, load


def test_crown_is_opt_in_and_stays_on_head_in_every_view():
    spec = S.generate("average_male", 7, {"head": {"species": "finch"}})
    assert spec.head.crown_sweep == 0.
    regular = build(deepcopy(spec))
    spec.head.crown_sweep = 1.
    spec.head.crown_color = "#9a513b"
    spec.head.cap = .85
    swept = build(spec)
    assert S.CharacterSpec.from_json(spec.to_json()) == spec
    for view in VIEWS:
        a, b = [make_ctx(fig, view, Canvas(2.5, (160., 580.))) for fig in (regular, swept)]
        new_parts = []
        for foreground in (True, False):
            pa, pb = a.new(), b.new()
            _finch_crown_feathers(a,pa,foreground=foreground)
            _finch_crown_feathers(b,pb,foreground=foreground)
            assert not pa.els
            new_parts.extend(pb.els)
        assert new_parts
        assert _head(a) != _head(b)
    spec.head.species = "human"
    ctx = make_ctx(build(spec), VIEWS[1], Canvas(2.5, (160.,580.)))
    pt = ctx.new()
    _finch_crown_feathers(ctx,pt,foreground=True)
    assert not pt.els


def _head(ctx):
    return next(p.els for p in head_parts(ctx) if p.name == "head" and p.bone == "head")


def test_dennis_utility_details_follow_existing_parts_and_mirror():
    spec, game = load(SPECS.parent/"lineage_variants"/"dennis_finch_first.chargen.yaml")
    assert spec.head.crown_sweep > 0 and spec.head.crown_color
    assert spec.outfit.outer_finish == "utility" and "belt" in spec.outfit.accessories
    assert one_sided(spec)
    assert spec.body.height_cm == 180 and game["character_id"] == "npc_creator"
    assert game["grip"] == "tool" and game["action_set"] == "dennis_defender"
    # The pencil belongs to the torso garment and swaps anatomical sides
    # in the mirrored asset. The elbow patch is on the sleeve, not the torso.
    views = [VIEWS[0],replace(VIEWS[0],mirrored=True),VIEWS[2],VIEWS[3]]
    _, drawn = draw_views(spec,views)
    for v in drawn:
        parts = {p.name:p for p in v.parts}
        assert parts["torso__outer"].bone == "torso"
        assert parts["torso__belt"].bone == "torso"
        assert any(p.feature == "outer:coat" and "leg" in p.bone for p in parts.values())
        assert any(p.feature == "outer:coat" and "arm_u" in p.bone for p in parts.values())
    normal, mirrored = [{p.name:p for p in v.parts}["torso__outer"] for v in drawn[:2]]
    assert any(el.stroke == "#d4a350" for el in normal.els)
    assert any(el.stroke == "#d4a350" for el in mirrored.els)
    assert normal.els != mirrored.els
    assert any(el.fill == "#977658" for v in drawn[2:] for p in v.parts
               if p.feature == "outer:coat" and "arm_u" in p.bone for el in p.els)


def test_swept_crown_changes_upper_head_not_face_or_skeleton():
    spec, _ = load(SPECS.parent/"lineage_variants"/"dennis_finch_first.chargen.yaml")
    plain = deepcopy(spec)
    plain.head.crown_sweep = 0.
    a, b = build(plain), build(spec)
    assert b.head.top < a.head.top
    assert a.joints == b.joints
    assert a.face == b.face
    # Interpolation at the eye, beak and neck must not be affected by
    # the new crown volume. They are part of the existing face rig.
    for f in (.36, .405, .51, .65, .80, .92, 1.):
        assert a.head.ring(a.fy(f)) == b.head.ring(b.fy(f))


def test_utility_pockets_have_projected_face_and_overlap_shading():
    from ambition_sprite2d_renderer.chargen.garment import outer_shell
    from ambition_sprite2d_renderer.chargen.svgout import light, shade
    from ambition_sprite2d_renderer.chargen.wear import _utility_pocket
    spec, _ = load(SPECS.parent/"lineage_variants"/"dennis_finch_first.chargen.yaml")
    fig = build(spec)
    color = spec.outfit.outer_color
    y0, y1 = fig.y_under, fig.y_under + .15*fig.T
    for view in VIEWS[:2]:
        ctx = make_ctx(fig, view, Canvas(2.5,(160.,580.)))
        pt = ctx.new()
        _utility_pocket(ctx,pt,outer_shell(ctx),-47.,y0,y1,y0,y1,
                        13.5,.06*fig.T,None,color)
        fills = {el.fill for el in pt.els}
        face=light(color,.05)
        assert {shade(color,.35),face,shade(face,.24),
                shade(face,.27),light(color,.115)} <= fills
        hidden=ctx.new()
        _utility_pocket(ctx,hidden,outer_shell(ctx),-47.,y0,y1,y0,y1,
                        13.5,.06*fig.T,lambda a,y: -1.,color)
        assert not hidden.els
