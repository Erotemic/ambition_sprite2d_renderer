"""Contracts for the multiview, part-based Son of Noodle rig."""
from pathlib import Path
import math

from ambition_sprite2d_renderer.authoring.part_hierarchy import rig_track_parents
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.characters import son_of_noodle as N


def test_single_publication_and_all_view_sources():
    assert [t.name for t in load_module_targets('characters', N.TARGET_NAME)] == [N.TARGET_NAME]
    assert len({r[0] for r in N.ROWS}) == len(N.ROWS)
    for row, count, ms in N.ROWS:
        d, clip = N.source(row)
        assert clip in d.clips
        assert d.clips[clip]['frames'] == count
        assert d.clips[clip]['duration_ms'] == ms
        assert d._svg_path().is_file()


def test_rigid_tracks_and_anatomical_costume():
    docs=[N.doc(p.stem.removesuffix('.rig')) for p in N.RIG_DIR.glob('*.rig.json')]
    parents=rig_track_parents([d.data for d in docs])
    assert parents['right_eye_angry'] == 'right_stalk'
    assert parents['left_eye_angry'] == 'left_stalk'
    assert parents['skirt_left'] == parents['skirt_right'] == 'pelvis'
    assert parents['cape'] == 'torso'
    for d in docs:
        bones={b['name']:b for b in d.bones}
        assert bones['right_eye']['parent']=='right_stalk'
        assert bones['left_eye']['parent']=='left_stalk'
        assert all(p['bone'] in bones for p in d.parts)
        assert len({p['name'] for p in d.parts}) == len(d.parts)
    front=N.doc('front').solve('idle',0)[0]
    back=N.doc('back').solve('idle',0)[0]
    assert front['left_arm_u'].origin[0] > front['right_arm_u'].origin[0]
    assert back['left_arm_u'].origin[0] < back['right_arm_u'].origin[0]


def test_all_active_expression_and_hand_rasters_exist():
    # An SVG display:none layer needs the editor-only marker, otherwise it
    # disappears in the runtime pose even if the opacity channel is enabled.
    d=N.doc('three_quarter')
    for p in d.parts:
        if p.get('opacity_channel'):
            assert d.sprite_raster(p,1) is not None, p['name']
    for clip in d.clips:
        for i in range(101):
            _,params=d.solve(clip,i/100)
            for a,b in [('eye_normal','eye_angry'),('mouth_closed','mouth_open'),
                        ('grip_left','open_left'),('grip_right','open_right')]:
                assert params.get(a,1)+params.get(b,0)==1, (clip,i,a,b)


def test_idle_feet_stay_planted_and_cloth_ignores_leg_targets():
    for view in ('front','three_quarter','back','left_three_quarter'):
        d=N.doc(view)
        base,_=d.solve('idle',0)
        for i in range(17):
            w,_=d.solve('idle',i/16)
            for side in ('left','right'):
                name=side+'_foot'
                assert math.dist(w[name].origin,base[name].origin)<.001
        shifted,_=d.solve('idle',0,channel_overrides={'right_foot_lift':35,'left_foot_lift':20})
        for name in ('cape','skirt_left','skirt_right','halo'):
            assert shifted[name]==base[name]


def test_divine_effects_are_separate_and_move_with_their_anchors():
    for view in ('three_quarter','left_three_quarter','front','back'):
        d=N.doc(view)
        parts={p['name']:p for p in d.parts}
        assert parts['radiance']['bone']=='radiance'
        assert parts['radiance']['opacity_channel']=='divine_radiance'
        for side in ('right','left'):
            assert parts[side+'_aureole']['bone']==side+'_aureole'
            assert parts[side+'_cast_radiance']['bone']==side+'_hand'
            assert parts[side+'_shoulder_meatball']['bone']=='torso'
        for i in range(17):
            _,q=d.solve('idle',i/16)
            assert 0 <= q['divine_radiance'] < .1
        if 'ascend' not in d.clips:
            continue
        idle,_=d.solve('idle',0)
        asc,q=d.solve('ascend',.7)
        assert q['divine_radiance']==1
        assert q['cast_right']==q['cast_left']==1
        assert all(asc[side+'_foot'].origin[1] < idle[side+'_foot'].origin[1]-10 for side in ('left','right'))
        _,q=d.solve('death',1)
        assert q['divine_radiance']==q['floating_noodles']==0
