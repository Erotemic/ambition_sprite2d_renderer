"""Contracts for the two later incarnations of the FSM."""
import math
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.authoring.part_hierarchy import rig_track_parents
from ambition_sprite2d_renderer.authoring.rigdoc import part_channel_opacity
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.characters.ghost_noodle import GHOST
from ambition_sprite2d_renderer.targets.characters.zeus_noodle import ZEUS
from ambition_sprite2d_renderer.targets.characters import son_of_noodle as SON


@pytest.mark.parametrize('actor',[GHOST,ZEUS],ids=lambda a:a.name)
def test_single_target_and_view_contract(actor):
    assert [t.name for t in load_module_targets('characters',actor.name)]==[actor.name]
    assert len(list(actor.rig_dir.glob('*.rig.json')))==8
    assert len({n for n,_,_ in actor.rows})==len(actor.rows)
    for row,count,ms in actor.rows:
        d,clip=actor.source(row)
        assert d.clips[clip]['frames']==count
        assert d.clips[clip]['duration_ms']==ms
        assert d._svg_path().is_file()
    docs=[actor.doc(p.stem.removesuffix('.rig')) for p in actor.rig_dir.glob('*.rig.json')]
    rig_track_parents([d.data for d in docs])
    for d in docs:
        bones={b['name'] for b in d.bones}
        assert len({p['name'] for p in d.parts})==len(d.parts)
        assert all(p['bone'] in bones for p in d.parts)
        svg=ET.parse(d._svg_path()).getroot()
        ids=[e.get('id') for e in svg.iter() if e.get('id')]
        assert len(ids)==len(set(ids))
        assert all(set(p['include'])<=set(ids) for p in d.parts)
        for e in svg.iter():
            c=e.get('clip-path')
            if c and c.startswith('url(#'):assert c[5:-1] in ids


def test_ghost_has_independent_strands_and_no_legs():
    d=GHOST.doc('three_quarter')
    assert not d.ik_legs
    names={p['name'] for p in d.parts}
    assert {f'strand_{i:02}' for i in range(18)}<=names
    assert not any('leg' in b['name'] for b in d.bones)
    w0,q0=d.solve('idle',0);w1,q1=d.solve('idle',.25)
    assert w0['root']!=w1['root']
    assert len({round(q1[f'strand_{i:02}'],3) for i in range(18)})>12
    for row in ('idle','glide','talk','manifest','spirit_pulse','hurt'):
        for i in range(33):
            _,q=d.solve(row,i/32)
            assert sum(q.get(n,default) for n,default in [('eyes_open',1),('eyes_blink',0),('eyes_concerned',0)])==1
            assert sum(q.get(n,default) for n,default in [('mouth_closed',1),('mouth_open',0)])==1
    _,p=d.solve('spirit_pulse',.52)
    assert p['pulse_power']==1
    for row,t in [('death',1),('death_idle',0)]:
        _,q=d.solve(row,t)
        assert all(part_channel_opacity(part,q)==0 for part in d.parts)


def test_zeus_reuses_body_but_owns_head_and_thunder():
    for view in ('front','three_quarter','back','left_three_quarter'):
        son=SON.doc(view);z=ZEUS.doc(view)
        names={p['name']:p for p in z.parts}
        body_names={'torso','pelvis','right_leg_u','left_leg_u','right_arm_u','left_arm_u','cape','skirt_left','skirt_right'}
        assert all(names[n]==next(p for p in son.parts if p['name']==n) for n in body_names)
        assert not any(n.endswith('_stalk') for n in names)
        assert 'beard' in names and 'laurel' in names
        for side in ('left','right'):
            assert names[side+'_thunderbolt']['bone']==side+'_hand'
            assert names[side+'_thunderbolt']['opacity_channel']=='cast_'+side
            assert names[side+'_bracer']['bone']==side+'_arm_l'
        assert names['storm_field']['bone']=='torso'
        w,q=z.solve('idle',0)
        assert q.get('cast_left',0)==q.get('cast_right',0)==0
        for side in ('left','right'):
            origin=side+'_foot'; assert math.dist(w[origin].origin,z.solve('idle',.5)[0][origin].origin)<.001
        if 'storm_call' not in z.clips:continue
        w,q=z.solve('storm_call',.7)
        assert q['cast_left']==q['cast_right']==q['divine_radiance']==1
        _,q=z.solve('death',1)
        assert q['divine_radiance']==0
        for row in z.clips:
            for i in range(17):
                _,q=z.solve(row,i/16)
                assert q.get('eye_normal',1)+q.get('eye_angry',0)==1
                assert q.get('mouth_closed',1)+q.get('mouth_open',0)==1


@pytest.mark.parametrize('actor,poses',[(GHOST,[('idle',0),('manifest',.52),('spirit_pulse',.52),('death',.7)]),
    (ZEUS,[('idle',0),('thunderbolt',.48),('storm_call',.7),('judgment',.54),('wrath',.7)])],ids=['ghost','zeus'])
def test_representative_poses_render_without_clipping(actor,poses):
    for row,t in poses:
        for suffix in ('','~mirrored'):
            d,clip=actor.source(row+suffix)
            n=d.clips[clip]['frames'];im=d.render_frame(clip,round(t*(n-1)),n)
            bounds=im.getbbox();assert bounds is not None
            assert 2<bounds[0]<bounds[2]<im.width-2,(row,suffix,bounds)
            assert 2<bounds[1]<bounds[3]<im.height-2,(row,suffix,bounds)
    if actor is GHOST:
        assert actor.render_frame('death_idle',0,2).getbbox() is None


def test_ghost_rice_noodles_have_flat_cut_ends_in_every_view():
    import re
    for path in sorted(GHOST.rig_dir.glob('*.rig.json')):
        d=GHOST.doc(path.stem.removesuffix('.rig'))
        svg=ET.parse(d._svg_path()).getroot()
        strands=[p for p in d.parts if p['name'].startswith('strand_') or '_curl_' in p['name']]
        assert len(strands)==24
        for p in strands:
            group=next(el for el in svg.iter() if el.get('id')==p['include'][0])
            outline=next(el for el in group.iter() if el.get('data-noodle-section')=='flat-rice')
            # The terminal cut joins the ends of the two curved side paths.
            # It must be a straight segment with appreciable width, not a
            # closed spline through a nearly coincident pair of points.
            left,right=outline.get('d').split(' L',1)
            a=tuple(map(float,left.split()[-1].split(',')))
            b=tuple(map(float,right.split()[0].split(',')))
            assert math.dist(a,b)>=10,(path.name,p['name'],a,b)
            assert re.search(r' Z$',right)
