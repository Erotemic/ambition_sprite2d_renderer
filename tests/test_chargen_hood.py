"""Authored hood-state geometry and depth-resolved art contracts."""

import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.chargen import hood, spec, rig
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.experiments.mallory_mesh import eve, eve_chargen
from ambition_sprite2d_renderer.experiments.mallory_mesh.rig_art import HeadFrame


def test_hood_state_is_optional_and_round_trips():
    plain=spec.generate('average_female',17)
    assert 'hood' not in plain.to_dict()['outfit']
    for state in ('up','down','none'):
        s=eve_chargen.character_spec(state)
        assert spec.validate(s)==[]
        assert spec.CharacterSpec.from_json(s.to_json())==s
    invalid=eve_chargen.character_spec('sideways')
    assert any('outfit.hood' in msg for msg in spec.validate(invalid))


def test_hood_states_preserve_skull_and_skeleton():
    up=build(eve_chargen.character_spec('up'))
    down=build(eve_chargen.character_spec('down'))
    assert up.joints==down.joints
    up_mesh=eve.head_scene('up')
    down_mesh=eve.head_scene('down')
    np.testing.assert_array_equal(up_mesh[0][0].vertices,down_mesh[0][0].vertices)
    assert up_mesh[0][0].faces==down_mesh[0][0].faces
    assert any(mat==eve.HOOD for _,mat in up_mesh)
    assert not any(mat in (eve.HOOD,eve.HOOD_DARK,eve.CREAM) for _,mat in down_mesh)


def test_posterior_cloth_respects_the_neck():
    fig=build(eve_chargen.character_spec())
    for loft in (hood.folded_surface(fig,hood.Hood()),hood.raised_nape_surface(fig)):
        for y in np.linspace(loft.top,loft.bottom,20):
            section=loft.section(y)
            nk=fig.neck.section(min(fig.neck.bottom,max(fig.neck.top,y)))
            # None of the cloth can pass across the anterior neck.
            assert section.cz+section.rzf < nk.cz
            assert section.rx>0.


def test_material_partition_preserves_joined_silhouette():
    frame=HeadFrame(eve.head_scene('up'),eve.PAL,eve.INK,yaw=0.,size=160,
                    skin=eve.SKIN,hair_materials=(eve.HAIR,eve.LOCK))
    a,b=frame.split_materials(frame.base,(eve.HOOD,eve.HOOD_DARK,eve.HOOD_LIGHT,eve.CREAM))
    assert a.getbbox() and b.getbbox()
    aa,bb=np.asarray(a),np.asarray(b)
    assert not np.any((aa[:,:,3]>0)&(bb[:,:,3]>0))
    np.testing.assert_array_equal(np.asarray(Image.alpha_composite(a,b)),np.asarray(frame.base))


@pytest.mark.parametrize('key',['front','back'])
def test_state_specific_native_hood_parts(key):
    view=VIEW_BY_KEY[key]
    for state in ('up','down'):
        with eve_chargen.using_art():
            fig,drawn=rig.draw_views(eve_chargen.character_spec(state),[view])
        parts={p.name:p for p in drawn[0].parts}
        assert 'neck_upper' in parts and 'mantle_body' in parts
        assert ('hood_raised' in parts)==(state=='up')
        assert ('hood_nape' in parts)==(state=='up')
        assert ('hood_folded' in parts)==(state=='down')
        cloth=parts['hood_nape' if state=='up' else 'hood_folded']
        assert cloth.bone=='torso' and cloth.depth_layer=='fixed'
        # Anatomically posterior material must not cover the front neck.
        if key=='front':
            assert cloth.z<parts['neck'].z
        else:
            assert cloth.z>parts['neck_upper'].z
        if state=='up':
            assert parts['hood_raised'].bone=='head'
