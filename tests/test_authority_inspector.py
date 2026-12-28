"""The inspector's dress is fitted shared chargen art, not view-specific sprites."""
import pytest

from ambition_sprite2d_renderer.chargen import extras
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import validate, generate
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx, half_of, outfit_plan
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.wear import coat_vent_margin, coat_vent_start, garment_lobe_half, drape_color
from ambition_sprite2d_renderer.chargen.face import expression_palette
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


@pytest.fixture(scope='module')
def character():
    spec,game=townsfolk.load(townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_inspector_general.chargen.yaml')
    with extras.using(*gear_parts(game['gear'])):
        fig,drawn=draw_views(spec)
    return spec,game,fig,drawn


def test_registered_recipe_and_expression(character):
    spec,game,_,_=character
    assert not validate(spec)
    assert game['character_id']=='npc_authority_inspector_general'
    assert spec.outfit.outer_finish=='tailored'
    assert expression_palette(spec.face.expression_profile)['neutral'].smile<0
    assert 'authority_inspector_general' in townsfolk.TARGETS


def test_garment_uses_shared_bones(character,tmp_path):
    spec,_,fig,drawn=character
    assert [d.view.key for d in drawn]==[v.key for v in VIEWS]
    for dv in drawn:
        by_name={p.name:p for p in dv.parts}
        for part in ('inspector_yoke','inspector_belt','inspector_raised_collar'):
            assert by_name[part].bone=='torso'
            assert by_name[part].els
        assert (by_name['inspector_raised_collar'].z>by_name['head'].z)==(dv.view.c<-.45)
        doc=view_document(spec,fig,dv,tmp_path/'inspector.svg',tmp_path)
        bindings={p['name']:p for p in doc['parts']}
        for depth in ('near','far'):
            for seg in ('u','l'):
                name=f'{depth}_arm_{seg}_inspector_trim'
                assert by_name[name].bone==f'{depth}_arm_{seg}'
                assert bindings[name]['depth_group']==by_name[name].bone
            assert bindings[f'{depth}_skirt__outer']['depth_group']==f'{depth}_leg_u:skirt_outer'
            assert f'{depth}_skirt_lower__outer' not in bindings


def test_streak_is_optional_on_sculpted_hair(character):
    spec,game,_,drawn=character
    from copy import deepcopy
    unmarked=deepcopy(spec)
    unmarked.hair.streak_color=''
    with extras.using(*gear_parts(game['gear'])):
        _,plain=draw_views(unmarked,[VIEWS[1]])
    original=next(p for p in drawn[1].parts if p.name=='hair')
    uncolored=next(p for p in plain[0].parts if p.name=='hair')
    assert original.bone==uncolored.bone=='head'
    assert original.els!=uncolored.els


def test_vent_is_optional_and_never_bridged_by_own_lobe():
    spec = generate('average_male', 9, {'outfit': {'outer': 'coat', 'outer_length': 'knee', 'outer_open': False}})
    fig = build(spec)
    hem = outfit_plan(fig)['outer_hem']
    ctx = make_ctx(fig, VIEWS[0], Canvas(1., (0.,0.)))
    assert 'outer_vent' not in spec.to_dict()['outfit']
    assert coat_vent_margin(fig, hem)(0., hem) > 0.
    assert garment_lobe_half(ctx, 'outer', 'right', hem)(5., hem) == half_of('right')(5., hem)
    spec.outfit.outer_vent = .72
    assert not validate(spec)
    fig = build(spec)
    ctx = make_ctx(fig, VIEWS[0], Canvas(1., (0.,0.)))
    hem = outfit_plan(fig)['outer_hem']
    start = coat_vent_start(fig, hem)
    assert fig.y_belt < start < hem
    cut = coat_vent_margin(fig, hem)
    for a in (0.,180.,-180.):
        assert cut(a,start) > 0. and cut(a,hem) < 0.
    assert cut(-90.,hem)>0. and cut(90.,hem)>0.
    assert garment_lobe_half(ctx,'outer','right',hem)(5.,hem)<0.
    assert garment_lobe_half(ctx,'outer','left',hem)(-5.,hem)<0.
    assert drape_color(ctx,'outer') is None
    # A long unvented coat must retain its original drape fallback.
    spec.outfit.outer_length = 'ankle'
    spec.outfit.outer_vent = 0.
    fig=build(spec)
    ctx=make_ctx(fig,VIEWS[0],Canvas(1.,(0.,0.)))
    assert drape_color(ctx,'outer') is not None
