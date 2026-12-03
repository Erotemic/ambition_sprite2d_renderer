"""Check the authored material motion, catalog timing and published parts."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import kiln_sprite as k


ROW = {name:(n,dt) for name,n,dt in k.ROWS}


def test_catalog_timing_and_separate_ranged_release():
    n,dt = ROW['attack_side']
    assert n*dt == k.MELEE_WINDUP+k.MELEE_ACTIVE+k.MELEE_RECOVERY
    for i in range(k.MELEE_WINDUP//dt+1):
        assert k.pose('windup',i,ROW['windup'][0]) == k.pose('attack_side',i,n)
    for ms in range(k.MELEE_WINDUP,k.MELEE_WINDUP+k.MELEE_ACTIVE,dt):
        assert k.melee_pose(ms).spit == 1.
        assert k.melee_pose(ms).charge == 0.
    assert math.prod(ROW['shoot']) == k.RANGED_FIRING
    assert math.prod(ROW['brain_windup']) == k.RANGED_WINDUP
    for i in range(ROW['brain_windup'][0]):
        assert k.pose('brain_windup',i,ROW['brain_windup'][0]).charge >= .8
    assert k.pose('shoot',0,ROW['shoot'][0]).spit == 1.
    assert k.pose('shoot',ROW['shoot'][0]-1,ROW['shoot'][0]).spit == 0.
    assert k.ACTOR_METADATA['animation_bindings']['action.ranged.primary']['animation'] == 'shoot'


def test_material_root_and_rigid_vessel():
    for row,(n,dt) in ROW.items():
        for i in range(n):
            p = k.pose(row,i,n)
            P = k.flame_transform(p)
            assert P(0.,0.) == pytest.approx((0.,0.))
            at,angle = k.vessel_pose(p)
            assert at[0] == k.ORIGIN[0]
    # Charged flame sinks substantially; the pot never squashes.
    idle = k.flame_transform(k.Pose())
    load = k.flame_transform(k.Pose(charge=1.))
    assert abs(load(0.,-30.)[1]) < .65*abs(idle(0.,-30.)[1])
    for row in ('idle','walk','brain_windup','aim','notice'):
        n,dt=ROW[row]
        # Analytic material clock closes exactly at the cycle boundary.
        assert k.flame_transform(k.pose(row,0,n))(5,-25) == pytest.approx(k.flame_transform(k.pose(row,n,n))(5,-25))


def test_published_parts(tmp_path):
    k.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'kiln_sprite_parts.ron')
    assert fb.realize == 'parts'
    assert set(fb.clips) == set(ROW)
    assert fb.track_parents['face'] == 'flame'
    assert fb.track_parents['lip'] == fb.track_parents['flame'] == 'vessel'
    # Vessel art is reused across idle and walk even though pose and angle vary.
    names = {d.track for _,frames in fb.clips.values() for draws in frames for d in draws}
    assert {'vessel','lip','face','flame','pot_shard_-1','pot_shard_+1'} <= names
    assert not any('coal' in name or 'alarm' in name or 'notice' in name for name in names)
    for row,(n,dt) in ROW.items():
        duration,frames=fb.clips[row]
        assert duration == pytest.approx(dt/1000.)
        assert len(frames)==n
        for i in range(n):
            for t in (0.,.5):
                image=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(image,row,i,fb.feet,draws=tween_draws(fb,row,i,t))
                box=image.getbbox()
                if box is None:
                    assert row in ('death','death_idle')
                else:
                    assert 0<box[0]<box[2]<image.width and 0<box[1]<box[3]<image.height
    assert fb.recompose('death',ROW['death'][0]-1).getbbox() is None
    assert fb.recompose('death_idle',0).getbbox() is None
