"""The colony is made of stable, independently articulated ant poses."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.targets.characters import driver_ants as ants


@pytest.mark.parametrize('soldier', [False, True])
def test_tripod_legs(soldier):
    for rear in (0., .5, 1.):
        for side in (-1, 1):
            for j in range(3):
                offset = .5 * ((j + (side > 0)) % 2)
                for k in range(32):
                    t = k / 32
                    hip, knee, tip = ants.leg_geometry(soldier,t,1.,rear,side,j)
                    assert math.dist(hip,knee) == pytest.approx(4.35)
                    assert math.dist(knee,tip) == pytest.approx(5.15)
                    step, lift = ants.GAIT.foot_offset(t,offset)
                    raised = 2.4 * rear if soldier and j == 2 else 0.
                    assert tip == pytest.approx((side*(3.6+(.35 if j==1 else 0.)),
                                                  -lift-raised,(-4.8,.05,5.0)[j]+step))
                    if (t+offset)%1 < ants.GAIT.stance:
                        assert tip[1] == pytest.approx(-raised)


def test_column_attack_timing():
    assert len(set(a.name for a in ants.ANTS)) == len(ants.ANTS)
    assert {a.caste for a in ants.ANTS} == {'worker','brood','soldier'}
    assert len(ants.ANTS) == 20
    sizes = {r: (n,dt) for r,n,dt in ants.ROWS}
    assert math.prod(sizes['windup']) == ants.WINDUP_MS
    assert math.prod(sizes['attack_side']) == ants.WINDUP_MS + ants.ACTIVE_MS + ants.RECOVER_MS
    lead = next(a for a in ants.ANTS if a.name == 'guard_0')
    n, _ = sizes['windup']
    load = ants.colony_pose(lead,'windup',int(n*.7),n)
    assert load.rear > .5 and load.jaw > .8
    assert load.x <= lead.x
    n, _ = sizes['attack_side']
    first = ants.WINDUP_FRAMES
    end = first + ants.CONTACT_FRAMES
    active = ants.colony_pose(lead,'attack_side',first,n)
    assert lead.x < active.x < lead.x + ants.REACH
    assert ants.colony_pose(lead,'attack_side',end-1,n).x > active.x
    assert active.jaw < load.jaw
    assert [i for i, frame in enumerate(ants.bite_hitbox()['frames']) if frame['poly']] == list(range(first, end))
    for a in ants.ANTS:
        assert ants.colony_pose(a,'attack_side',n-1,n).x == pytest.approx(a.x)
    event = ants.ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']
    assert event[0]['t'] == pytest.approx(first/n)
    assert event[1]['t'] == pytest.approx(end/n)


def test_death_escape():
    n = next(n for row,n,dt in ants.ROWS if row == 'death')
    for a in ants.ANTS:
        start = ants.colony_pose(a,'death',0,n)
        end = ants.colony_pose(a,'death',n-1,n)
        assert (end.x-start.x,end.y-start.y) == pytest.approx(a.escape)
        assert math.sin(math.radians(end.yaw))*a.escape[0] >= 0


def test_part_publication(tmp_path):
    ants.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path/'driver_ants_parts.ron')
    names = {a.name for a in ants.ANTS}
    assert fb.realize == 'parts'
    assert set(fb.clips) == {row for row,_,_ in ants.ROWS}
    assert fb.pose_tracks == names
    assert len(fb.parts) < sum(n for _,n,_ in ants.ROWS)*len(names)/2
    for row,n,dt in ants.ROWS:
        duration, frames = fb.clips[row]
        assert len(frames) == n
        assert duration == pytest.approx(dt/1000.)
        for i,draws in enumerate(frames):
            # No baked punctuation, sparks or unnamed whole-column art.
            assert {d.track for d in draws} == names
            for t in ((0.,.5) if i<n-1 or row in ants.LOOPS else (0.,)):
                frame = Image.new('RGBA',fb.frame_size)
                fb.draw_frame(frame,row,i,fb.feet,draws=tween_draws(fb,row,i,t))
                b = frame.getbbox()
                if b is None:
                    assert row=='death' and i>=n-2
                else:
                    assert 0<b[0]<b[2]<frame.width and 0<b[1]<b[3]<frame.height
    assert fb.recompose('death',len(fb.clips['death'][1])-1).getbbox() is None
