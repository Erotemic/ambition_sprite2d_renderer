"""Ramen-nujan's CharGen study: his face, his noodles and his published rows."""
import json

from pathlib import Path

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.chargen import extras, face, rig
from ambition_sprite2d_renderer.experiments.ramen_nujan_chargen import __main__ as study, maths, scarf
from ambition_sprite2d_renderer.targets.characters import ramen_nujan as target


@pytest.fixture(scope='module')
def rigs(tmp_path_factory):
    files=study.write(tmp_path_factory.mktemp('ramen'),clips=('idle','jab','attack_up','special_down','knockdown','death'))
    return {name:json.loads(Path(path).read_text()) for name,path in files.rigs.items()}


def test_his_own_face_and_his_noodles_are_in_every_view():
    with extras.using(head=study.head_parts,dress=study.tailor,post_head=(study.scarf_art,)):
        _,views=rig.draw_views(study.character_spec())
    assert len(views)==5
    for dv in views:
        parts={p.name:p for p in dv.parts}
        assert 'ramen-' in str(parts['head'].els), 'the generated face is not his'
        assert 'hair' not in parts
        assert {'scarf_behind_neck','scarf_under_chin','scarf_on_shoulders','scarf_a0_noodles','scarf_c0_noodles'}<=parts.keys()
        if not dv.view.key.startswith('back'):
            for name in face.TALKING:
                for vis in face.VISEMES:
                    assert face.mouth_part(name,vis) in parts


def test_a_noodle_runs_through_a_joint():
    assert {name for name,*_ in scarf.TAILS}==scarf.STRANDS.keys()
    for tail,links,_lead,_spread,_at in scarf.TAILS:
        for x,swings,_reach,_fall in scarf.STRANDS[tail]:
            assert len(swings)==links
            # It bends through a joint: neighbouring links swing opposite ways.
            assert all(a*b<0. for a,b in zip(swings,swings[1:]))
            for swing in swings:
                line=scarf._run(x,swing)
                assert line[0]==pytest.approx((x,0.)) and line[-1]==pytest.approx((x,scarf.LINK))


def test_the_noodles_are_not_one_stiff_ribbon():
    for t in (0.,.3,.6):
        strands=[scarf._bend('run',t,True,lead,spread,links) for _n,links,lead,spread,_at in scarf.TAILS]
        for strand in strands:
            assert abs(strand[-1][0]-strand[0][0])>20., 'a strand droops along its length'
        ends=[strand[-1][0] for strand in strands]
        assert max(ends)-min(ends)>8., 'the strands part'


def test_the_study_animates_every_published_row():
    from ambition_sprite2d_renderer.chargen.body import build
    library=study.motion_library(build(study.character_spec()))
    assert set(target.SHEET_ROWS)<=library.keys()
    assert set(maths.CUES)<=set(target.SHEET_ROWS)
    assert {s for cues in maths.CUES.values() for s,_a,_b in cues}==set(maths.SYMBOLS)


@pytest.mark.parametrize('clip,joint',[('jab','near'),('attack_up','near'),('special_down','near')])
def test_his_symbols_stay_upright(rigs,clip,joint):
    doc=RigDocument(rigs['front_3q']); rest,_=doc.solve('rest',0.)
    name=maths.hanger(joint)
    for i in range(9):
        world,_=doc.solve(clip,i/8.)
        turn=(world[name].angle-rest[name].angle+180.)%360.-180.
        assert abs(turn)<12., (clip,i,turn)


@pytest.mark.parametrize('clip,view',[('knockdown','side'),('death','front_3q')])
def test_the_tails_do_not_go_through_the_floor(rigs,clip,view):
    data=rigs[view]; doc=RigDocument(data); ground=float(data['frame']['ground_y'])
    for i in range(9):
        world,_=doc.solve(clip,i/8.)
        for tail,links,_lead,_spread,_at in scarf.TAILS:
            assert max(world[scarf.bone(tail,j)].origin[1] for j in range(1,links))<ground+4.


def test_the_scarf_goes_round_his_neck(rigs):
    for name,data in rigs.items():
        z={p['name']:p['z'] for p in data['parts']}
        assert z['scarf_behind_neck']<z['neck']<z['scarf_under_chin']<z['head']<z['scarf_on_shoulders'],name
    clips=rigs['front_3q']['clips']
    for clip in clips.values():
        track=clip['channels']['depth_group.near_arm_u.z']
        heights=[track['const']] if 'const' in track else [key[1] for key in track['keys']]
        assert max(heights)<scarf.ON_SHOULDERS, 'his shoulder is under the scarf'
