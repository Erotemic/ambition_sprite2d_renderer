"""Check the Kappa art rig, contacts, water states and runtime replay."""
import math

import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PaintedPart, PartDraw, PartFlipbook, PartRaster, recorded_paint,
    replay_measure, CONTINUOUS_REPLAY_TOLERANCE, CONTINUOUS_REPLAY_PARITY,
    CONTINUOUS_REPLAY_BLOB,
)
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import kappa as k


def test_joint_lengths_and_transition():
    for row,n,_ in k.BASE_ROWS:
        for i in range(n):
            p=k.pose(row,i,n)
            for side in (-1,1):
                for chain_fn,project_fn,lengths in ((k.arm_chain,k.arm_geometry,k.ARM_LENGTHS),
                        (k.leg_chain,k.leg_geometry,k.LEG_LENGTHS)):
                    chain=chain_fn(p,side)
                    assert math.dist(chain[0],chain[1])==pytest.approx(lengths[0])
                    assert math.dist(chain[1],chain[2])==pytest.approx(lengths[1])
                    for yaw in k.TURN_YAWS:
                        f,co=k.proj(yaw)
                        expected=np.array([(k.CX+u*co+z*f,y) for u,y,z in chain])
                        projected=np.asarray(project_fn(p,yaw,side))
                        np.testing.assert_allclose(projected,expected)
                        assert math.dist(projected[0],projected[1])<=lengths[0]+1e-6
                        assert math.dist(projected[1],projected[2])<=lengths[1]+1e-6
    assert k.TURN_YAWS[-1]==90
    assert k.pose('bow',9,10)==k.pose('dry_idle',0,4)
    assert k.pose('death',7,8)==k.pose('death_idle',0,1)


def test_water_basin_spills():
    water=[k.pose('bow',i,10).water for i in range(10)]
    assert water==sorted(water,reverse=True)
    assert set(water)=={0,1,2,3}
    assert any(k.pose('bow',i,10).spill for i in range(10))
    wet=np.asarray(k.view_frame(k.Pose(),0))
    dry=np.asarray(k.view_frame(k.Pose(water=0),0))
    def turquoise(im):
        r,g,b,a=np.moveaxis(im,-1,0)
        return np.count_nonzero((b>130)&(g>r.astype(int)+25)&(b>r.astype(int)+25)&(a>180))
    assert turquoise(wet)>50
    assert turquoise(dry)==0


def test_frame_bounds_and_ground():
    for row,n,_ in k.ROWS:
        for i in range(n):
            im=k._render_frame(row,i,n); box=visible_bbox(im)
            assert im.size==k.FRAME_SIZE and box
            assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=3,(row,i,box)
            if not row.startswith('swim'):
                assert abs(box[3]-(k.GROUND+1))<=2,(row,i,box)


def test_recorded_replay():
    # Check every authored frame, not just the publication sample.
    for row,n,_ in k.ROWS:
        for i in range(n):
            with recorded_paint(paint=False) as record:
                frame=k._render_frame(row,i,n)
            ops=record.ops_for(frame)
            assert ops and all(isinstance(op,PaintedPart) for op in ops),(row,i)
            parents = {op.name: op.parent for op in ops if op.bound}
            assert len(parents.keys() - {'sweep_bubbles'}) == 16 and parents['crown'] == 'head', (row,i)
            if 'sweep_bubbles' in parents:
                assert parents['sweep_bubbles'] == 'torso'
            rasters=[]; draws=[]
            for op in ops:
                draws.append(PartDraw(len(rasters),op.world,math.radians(op.degrees),
                    (op.scale_x,op.scale_y),track=op.name,opacity=op.opacity))
                rasters.append(PartRaster(op.name,op.sprite,op.pivot))
            book=PartFlipbook(k.TARGET_NAME,k.FRAME_SIZE,(0.,0.),rasters,{row:(.08,[draws])},track_parents=parents)
            actual=k._render_frame(row,i,n); replay=book.recompose(row,0)
            wrong,blob=replay_measure(actual,replay,**CONTINUOUS_REPLAY_TOLERANCE)
            assert wrong<=CONTINUOUS_REPLAY_PARITY and blob<=CONTINUOUS_REPLAY_BLOB,(row,i,wrong,blob)


def test_carapace_projection():
    # The visible dorsal surface increases toward profile.
    for yaw, expected in ((0,-90.),(90,0.)):
        _,limit=k.shell_projection(yaw)
        assert limit==pytest.approx(expected)
    _,limit=k.shell_projection(45)
    assert -90<limit<0
    for yaw in (45,90):
        right,limit=k.shell_projection(yaw)
        left,left_limit=k.shell_projection(-yaw)
        assert limit==left_limit
        for v in (-.8,0,.6):
            for phi in (-90,limit):
                x,y=right(phi,v)
                assert left(phi,v)==pytest.approx((-x,y))
            assert right(limit,v)[0]<right(-90,v)[0]
            assert right(-90,v,5.)[0]>right(-90,v)[0]
    side,_=k.shell_projection(90)
    assert side(-90,0)[0]-side(0,0)[0]==pytest.approx(k.SHELL_DEPTH)


def test_beak_projects_from_the_skull():
    from ambition_sprite2d_renderer.authoring.part_scene import PartScene
    def bounds(yaw):
        c=PartScene(k)
        with c.part('bill'):
            k.beak(c,yaw)
        draw = c.ops[0]
        im, pivot = draw.image, draw.pivot
        box=im.getbbox()
        return tuple((v-pivot[i%2])/c.s for i,v in enumerate(box))
    front=bounds(0);quarter=bounds(45);side=bounds(90);left=bounds(-90)
    assert front[0]<0<front[2]
    assert front[2]<quarter[2]<side[2]
    assert side[2]>37 and side[0]>4
    assert left[0]==pytest.approx(-side[2],abs=.7)
    assert left[2]==pytest.approx(-side[0],abs=.7)


def test_limb_socket_positions_and_sagittal_bend():
    p=k.Pose()
    for side in (-1,1):
        shoulder,elbow,wrist=k.arm_chain(p,side)
        hip,knee,ankle=k.leg_chain(p,side)
        assert shoulder==pytest.approx((side*19,k.GROUND-57-20,6))
        assert hip==pytest.approx((side*14,k.GROUND-57+15,-5))
        assert elbow[2]<shoulder[2] and knee[2]>hip[2]
        # The legs flex forward, not sideways in the frontal view.
        assert abs(knee[0]-hip[0])<10
        # The shoulder and hip are stationary in body coordinates in gait.
        for row in ('walk','attack_side','swim','bow','death'):
            n=next(n for name,n,_ in k.BASE_ROWS if name==row)
            for i in range(n):
                q=k.pose(row,i,n)
                assert k.arm_chain(q,side)[0]==pytest.approx(k._body_point(q,side*19,-20,6))
                assert k.leg_chain(q,side)[0]==pytest.approx(k._body_point(q,side*14,15,-5))


def test_quarter_limb_layer_depth():
    # In the intermediate views the visible lateral shoulder is on the
    # rear side of the screen, not the leading edge of the chest.
    p=k.Pose()
    for yaw in (-45,45):
        far,near=k.limb_layer_sides(yaw)
        f,co=k.proj(yaw)
        def depth(point):
            u,_,z=point
            return z*co-u*f
        for chain in (k.arm_chain,k.leg_chain):
            assert depth(chain(p,near)[0])>depth(chain(p,far)[0])
        with recorded_paint(paint=False) as record:
            frame=k.view_frame(p,yaw)
        ops=record.ops_for(frame)
        names=[op.name for op in ops]
        by_name={op.name:op for op in ops}
        for kind,project in (('arm',k.arm_geometry),('leg',k.leg_geometry)):
            far_name=f'{kind}_{far:+d}_upper'
            near_name=f'{kind}_{near:+d}_upper'
            assert names.index(far_name)<names.index('torso')<names.index(near_name)
            for side,name in ((far,far_name),(near,near_name)):
                # Ground lock translates all parts in Y, never in X.
                assert by_name[name].world[0]==pytest.approx(project(p,yaw,side)[0][0],abs=0.4)
    for yaw in (-90,0,90):
        assert k.limb_layer_sides(yaw)==(-k.direction(yaw),k.direction(yaw))


@pytest.mark.parametrize('row', ['turnaround', 'turnaround~mirrored'])
def test_turn_tracks_follow_anatomical_limbs(row):
    yaws = k.TURN_YAWS[::-1] if row in k.MIRROR_OF else k.TURN_YAWS
    for index, yaw in enumerate(yaws):
        with recorded_paint(paint=False) as record:
            frame = k._render_frame(row, index, len(yaws))
        pose = k.Pose()
        ops = {op.name: op for op in record.ops_for(frame)}
        ground_delta = ops['torso'].world[1] - k.geometry(pose, yaw)[0][1]
        for side in (-1, 1):
            for kind, tip, project in (('arm', 'hand', k.arm_geometry), ('leg', 'foot', k.leg_geometry)):
                prefix = f'{kind}_{side:+d}'
                parent = 'torso'
                for endpoint, (x, y) in zip(('upper', 'lower', tip), project(pose, yaw, side)):
                    op = ops[f'{prefix}_{endpoint}']
                    assert op.bound and op.parent == parent
                    assert op.world == pytest.approx((x, y + ground_delta), abs=.4)
                    parent = op.name
