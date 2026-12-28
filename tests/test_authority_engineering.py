"""Shared hair authoring and analyzer artwork contracts."""
import math

from ambition_sprite2d_renderer.chargen.spec import CharacterSpec, generate, validate
from ambition_sprite2d_renderer.targets import _gate_analyzer_art as art
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.props import authority_gate_analyzer as prop


def test_optional_bun_puff_round_trip():
    data = generate('average_female', 13).to_dict()
    assert 'bun_puff' not in data['hair']
    data['hair'].update(style='bun', bun_puff=.75)
    spec = CharacterSpec.from_dict(data)
    assert not validate(spec)
    assert spec.to_dict()['hair']['bun_puff'] == .75


def test_analyzer_geometry_fits_shared_prop_frame():
    for rear in (False, True):
        points=[]
        def poly(poly,color,outline=None): points.extend(poly)
        def stroke(poly,color,width): points.extend(poly)
        art.draw(poly,stroke,rear=rear)
        assert points
        for p in [*points,art.GRIP,art.TIP,art.BUTT]:
            x,y=prop.at(*p)
            assert math.isfinite(x) and math.isfinite(y)
            assert 0 < x < prop.FRAME_SIZE[0] and 0 < y < prop.FRAME_SIZE[1]
    assert prop.ANCHORS['grip']==prop.at(*art.GRIP)
    assert prop.ANCHORS['tip'][0]>prop.ANCHORS['grip'][0]


def test_resident_uses_registered_gear_and_rows():
    path=townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_chief_gatewright.chargen.yaml'
    spec,game=townsfolk.load(path)
    assert not validate(spec)
    inspection=townsfolk.inspection(path)
    assert set(inspection['selected']) <= set(inspection['available'])
    assert townsfolk.TARGETS[path.name.removesuffix('.chargen.yaml')]['actor_metadata']()['actor']['character_id']==game['character_id']


def test_gatewright_polish_uses_authored_expression_and_pack():
    from ambition_sprite2d_renderer.chargen.face import expression_palette
    from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts
    path = townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_chief_gatewright.chargen.yaml'
    spec, game = townsfolk.load(path)
    assert 'authority_engineering_field_pack' in game['gear']
    assert len(gear_parts(game['gear'])) == len(game['gear'])
    profile = expression_palette(spec.face.expression_profile)
    assert profile['neutral'].smile > 0.5
    assert profile['happy'].open > profile['neutral'].open
    assert townsfolk._profile_inputs(path)[0].is_file()
    assert art.GRIP == (0., 0.) and art.TIP == (25., 0.) and art.BUTT == (-5., 0.)
