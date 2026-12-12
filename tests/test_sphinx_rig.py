"""Check sphinx foot contact, anatomical identities and wing attachment."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint

from ambition_sprite2d_renderer.targets.characters import sphinx as s
from ambition_sprite2d_renderer.targets.characters import manticore
from ambition_sprite2d_renderer.targets.characters import _leonine_art


def root_for(q):
    return s.CX, s.GROUND-s.BODY_RISE+q.bob-53*q.air


@pytest.mark.parametrize('row', ['walk','run'])
@pytest.mark.parametrize('opposite', [False,True])
def test_contact(row,opposite):
    previous={}
    for i in range(256):
        q=s.get_pose(row,i/256)
        for name,h,k,a,p,near,fore,pa in s.leg_joints(row,q,'side',root_for(q),opposite):
            phase=(q.t+(.5 if not near else 0)+(.25 if fore else 0))%1
            assert math.dist(h,k)==pytest.approx(s.LEG_LENGTHS[0])
            assert math.dist(k,a)==pytest.approx(s.LEG_LENGTHS[1])
            if phase < (s.STANCE if row=='walk' else .56):
                assert p[1]==pytest.approx(s.GROUND-10-(0 if near else 13))
                if name in previous and previous[name][0] < phase:
                    assert p[0] <= previous[name][1]+1e-6
                previous[name]=(phase,p[0])
            else:
                previous.pop(name,None)


@pytest.mark.parametrize('row', ['idle','walk','run','talk','sit','sit_idle','attack_side','wing_gust','fly','jump','death'])
def test_wing_and_face_hierarchy(row):
    for i in range(20):
        scene=s.scene(row,i,20); draws={d.name:d for d in scene.ops}
        def at(d):return tuple(x/scene.s for x in d.at)
        for side in ('near','far'):
            arm=draws[side+'_wing_arm'];fan=draws[side+'_wing_fan']
            assert fan.parent==arm.name
            assert math.dist(at(arm),at(fan))==pytest.approx(s.WING_LENGTHS[0],abs=.48)
        for name in ('face','mouth','mane','mane_front','diadem'):
            d=draws[name]; assert d.parent=='head'
            assert d.degrees==draws['head'].degrees
        for name in ('near_fore','far_fore'):
            assert draws[name+'_cuff'].parent==name+'_wrist'
        assert list(draws).index('far_wing_arm') < list(draws).index('torso') < list(draws).index('near_wing_arm')
        assert list(draws).index('near_wing_arm') < list(draws).index('head')


@pytest.mark.parametrize('opposite', [False,True])
def test_swipe_anatomical_forepaw(opposite):
    rest=s.get_pose('idle',0.); strike=s.get_pose('attack_side',.40)
    a={name:foot for name,_,_,_,foot,*_ in s.leg_joints('idle',rest,'side',root_for(rest),opposite)}
    b={name:foot for name,_,_,_,foot,*_ in s.leg_joints('attack_side',strike,'side',root_for(strike),opposite)}
    assert b['near_fore'][1] < a['near_fore'][1]-25
    assert b['far_fore'][1] == pytest.approx(a['far_fore'][1],abs=.1)
    row='attack_side~mirrored' if opposite else 'attack_side'
    with recorded_paint(paint=False) as r:
        frame=s.render_frame(row,4,14)
    ops={d.name:d for d in r.ops_for(frame)}
    assert ops['near_fore_cuff'].parent=='near_fore_wrist'


def test_tail_fixed_lengths_and_shared_lion_art():
    assert s.torso is manticore.torso is _leonine_art.torso
    assert s.leg is manticore.leg is _leonine_art.leg
    for dead in (0.,.5,1.):
        for i in range(24):
            p=s.tail_points((0,0),i/24,dead,0.)
            assert [math.dist(a,b) for a,b in zip(p,p[1:])]==pytest.approx(s.TAIL_LENGTHS)


def test_sit_and_stand_join():
    a=s.pose('sit',11,12); b=s.pose('sit_idle',0,12); c=s.pose('stand',0,12)
    assert a.tobytes()==b.tobytes()==c.tobytes()
    assert s.pose('death',13,14).tobytes()==s.pose('death_idle',0,1).tobytes()


def test_published_interpolation():
    from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook, tween_draws

    rows=[r for r in s.ROWS if r[0] in ('walk','fly','attack_side~mirrored','wing_gust')]
    book=build_rig_flipbook(s.TARGET_NAME,rows,s.render_frame,None,
                            (s.CX,s.GROUND),s.FRAME_SIZE,
                            [r[0] for r in rows],paint=False,
                            track_parents=s.TRACK_PARENTS)
    assert not book.baked_clips
    for row,(_,frames) in book.clips.items():
        for i in range(len(frames)-1):
            for t in (.25,.5,.75):
                d={p.track:p for p in tween_draws(book,row,i,t)}
                for side in ('far','near'):
                    assert math.dist(d[side+'_wing_arm'].at,d[side+'_wing_fan'].at)==pytest.approx(s.WING_LENGTHS[0],abs=.5)
                    for end in ('fore','hind'):
                        key=side+'_'+end
                        assert math.dist(d[key+'_upper'].at,d[key+'_lower'].at)==pytest.approx(s.LEG_LENGTHS[0],abs=.5)
                        assert math.dist(d[key+'_lower'].at,d[key+'_wrist'].at)==pytest.approx(s.LEG_LENGTHS[1],abs=.5)


@pytest.mark.parametrize('opposite',[False,True])
@pytest.mark.parametrize('view',['side','quarter','front'])
def test_projection_depth_order(view,opposite):
    """Track identity is anatomical; paint order is camera-relative."""
    near='far' if opposite else 'near'
    far='near' if opposite else 'far'
    for row in ('idle','walk','run','sit_idle','attack_side','fly','fly_idle','jump','fall','land','death'):
        for i in (0,4,8,11):
            scene=s.scene(row,i,12,view,opposite=opposite)
            names=[d.name for d in scene.ops]; order=names.index
            assert order(far+'_wing_fan') < order(far+'_wing_arm') < order('torso')
            assert order('torso') < order(near+'_wing_fan') < order(near+'_wing_arm') < order('neck')
            assert order('neck') < order('collar') < order('mane') < order('head') < order('face') < order('mane_front') < order('diadem')
            if view=='front':
                for side in (near,far):
                    assert order(side+'_hind_upper') < order('torso') < order(side+'_fore_upper')
            else:
                for end in ('fore','hind'):
                    assert order(far+'_'+end+'_upper') < order('torso')
                assert order('torso') < order(near+'_hind_upper') < order(near+'_wing_fan')
                if row in ('fly','fly_idle','jump','fall','land'):
                    assert order(near+'_fore_upper') < order(near+'_wing_fan')
                else:
                    assert order(near+'_wing_arm') < order(near+'_fore_upper') < order('neck')


def test_front_view_projection():
    q=s.get_pose('idle',0.)
    limbs=s.leg_joints('idle',q,'front',root_for(q))
    by={name:(h,k,a,p) for name,h,k,a,p,*_ in limbs}
    for end in ('fore','hind'):
        for left,right in zip(by['near_'+end],by['far_'+end]):
            assert left[0]+right[0]==pytest.approx(2*s.CX)
            assert left[1]==pytest.approx(right[1])
        h,k,a,p=by['near_'+end]
        assert abs(k[0]-h[0]) < 16.
        assert a[0]==pytest.approx(p[0])
    scene=s.scene('idle',0,12,'front')
    ops={d.name:d for d in scene.ops}
    assert ops['near_wing_arm'].at[1]==ops['far_wing_arm'].at[1]
    assert ops['near_wing_arm'].degrees+ops['far_wing_arm'].degrees==pytest.approx(-180.)
