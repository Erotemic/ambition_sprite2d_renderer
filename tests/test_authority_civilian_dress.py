"""The civilian dress uses ordinary chargen and a single reusable gate mark."""
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import zmap_for
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.spec import CharacterSpec, generate, validate
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.targets._authority_insignia import CONTOURS, polygons
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


def test_normalized_seal_can_be_reused_on_a_surface():
    # Normalized contours remain renderer-independent and fit the authored box.
    assert len(CONTOURS) == 2
    for contour, mapped in zip(CONTOURS, polygons(lambda x,y: (3*x+4, 2*y+1))):
        assert len(contour) >= 3
        assert all(-1 <= x <= 1 and -1 <= y <= 1 for x,y in contour)
        assert mapped == [(3*x+4, 2*y+1) for x,y in contour]
        assert abs(sum(a[0]*b[1]-b[0]*a[1]
                       for a,b in zip(contour,contour[1:]+contour[:1]))) > 0


def test_optional_hair_material_preserves_default_records():
    data = generate('slim_female', 42).to_dict()
    assert 'streak_color' not in data['hair']
    assert 'crown_volume' not in data['hair']
    data['hair'].update(style='bun', streak_color='#c9c6c3', crown_volume=.8)
    spec = CharacterSpec.from_dict(data)
    assert not validate(spec)
    assert spec.to_dict()['hair']['streak_color'] == '#c9c6c3'
    assert spec.to_dict()['hair']['crown_volume'] == .8


def test_civilian_gear_uses_existing_joint_tracks():
    spec, game = townsfolk.load(townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_first_commissioner.chargen.yaml')
    assert not validate(spec)
    fig=build(spec)
    for view in VIEWS:
        ctx=make_ctx(fig,view,Canvas(2.5,(160,580)))
        zmap=zmap_for(view,spec.outfit.tucked)
        parts=[part for gear in gear_parts(game['gear']) for part in gear(ctx,zmap)]
        assert any(p.bone=='torso' for p in parts)
        assert any(p.bone=='head' for p in parts)
        assert all(p.bone in {'torso','head','near_arm_u','near_arm_l','far_arm_u','far_arm_l'} for p in parts)
        assert all(p.els for p in parts)
        assert all('nan' not in el.d.lower() and 'inf' not in el.d.lower() for p in parts for el in p.els)
