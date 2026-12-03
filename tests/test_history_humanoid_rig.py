"""History humanoid geometry, action clocks and published runtime parts."""
from __future__ import annotations

import importlib
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import _history_humanoid_rig as R
from ambition_sprite2d_renderer.targets.characters import _history_humanoid_art as A
from ambition_sprite2d_renderer.authoring.rig import direction_degrees, rotate_point
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.targets.characters._history_warrior_designs import DESIGNS


@pytest.mark.parametrize('d', list(DESIGNS.values()), ids=list(DESIGNS))
def test_clock(d):
    w,a,r=d.timing
    assert R.attack_pose(d,w).active
    assert not R.attack_pose(d,w+a).active
    assert R.attack_pose(d,w+a+r).strike == 0.
    _,n,ms=next(row for row in R.rows(d) if row[0]=='attack_side')
    assert n*ms == w+a+r
    # Startup is pinned on swing elapsed seconds, while the preceding
    # brain tell is pinned on a global looping clock. Its single ready
    # pose must not accidentally play the entire startup animation.
    _,wn,wm=next(row for row in R.rows(d) if row[0]=='windup')
    if d.windup_motion is None:
        for i in range(wn):
            p=R.pose(d,'windup',i,wn)
            assert p.load == 1. and p.strike == 0.
    else:
        assert wn*wm >= w+wm
        assert R.pose(d,'brain_windup',0,1) == R.Pose(notice=1.)
        assert R.pose(d,'windup',0,wn) == R.attack_pose(d,0.)
        assert R.pose(d,'windup',wn-1,wn) == R.attack_pose(d,w)
        assert R.pose(d,'windup',wn-2,wn) == R.attack_pose(d,w)
        poses=[R.pose(d,'windup',i,wn) for i in range(wn)]
        assert any(0 < p.load < 1 for p in poses)
        assert any(0 < p.strike < 1 for p in poses)
        for i in range(wn):
            if i*wm < w:
                assert not poses[i].active
    for i in range(n):
        if i*ms < w+a and (i+1)*ms > w:
            p=R.pose(d,'attack_side',i,n)
            assert p.strike == 1. and p.active



@pytest.mark.parametrize('d', list(DESIGNS.values()), ids=list(DESIGNS))
def test_joint_lengths_and_grips(d):
    q=d.proportions
    for row,n,_ in R.rows(d):
        if row.endswith('~mirrored'):continue
        for i in range(n):
            p=R.pose(d,row,i,n)
            arms,grip,axis=R.arms_geometry(d,p)
            assert math.hypot(*axis) == pytest.approx(1.)
            for side in (-1,1):
                a,b,c=arms[side]
                assert math.dist(a,b) == pytest.approx(q.upper)
                assert math.dist(b,c) == pytest.approx(q.fore)
                (a,b,c),_=R.leg_geometry(d,p,side)
                assert math.dist(a,b) == pytest.approx(q.thigh)
                assert math.dist(b,c) == pytest.approx(q.shin)
            if d.two_handed:
                for side,offset in [(-1,-8.),(1,8.)]:
                    assert arms[side][-1] == pytest.approx(R.add(grip,R.mul(axis,offset)))
            else:
                assert arms[-1][-1] == grip


@pytest.mark.parametrize('d', list(DESIGNS.values()), ids=list(DESIGNS))
def test_walk_contacts(d):
    # A planted foot goes rearward at constant height during support, in
    # object space. Test the actual IK endpoints, not just the requested goals.
    for side in (-1,1):
        samples=[]
        for k in range(120):
            cycle=k/120
            joints,_=R.leg_geometry(d,R.Pose(cycle=cycle,walk=1.),side)
            samples.append(joints)
        for k,(_,knee,ankle) in enumerate(samples):
            next_ankle=samples[(k+1)%120][-1]
            u=(k/120+(0. if side==1 else .5))%1
            if .02 < u < d.gait.stance-.02:
                assert next_ankle[0]<ankle[0]
                assert ankle[2] == pytest.approx(R.GROUND-9.,abs=.20)
            assert math.dist(knee,samples[(k+1)%120][1])<8.


def test_vandal_dips_brush_in_held_pot():
    d=DESIGNS['vandal']
    arms,grip,axis=R.arms_geometry(d,R.Pose(cycle=.5))
    assert R.add(grip,R.mul(axis,36.)) == pytest.approx(R.add(arms[1][-1],(0.,0.,2.)))


@pytest.mark.parametrize('d', list(DESIGNS.values()), ids=list(DESIGNS))
def test_handgen_grip_socket(d):
    for yaw in (R.SIDE_YAW, 180-R.SIDE_YAW):
        P=R.projection(yaw)
        for p in (R.Pose(),R.Pose(load=1.),R.Pose(strike=1.),R.Pose(fall=.3)):
            arms,grip,axis=R.arms_geometry(d,p)
            for side in (-1,1) if d.two_handed else (-1,):
                _,b,w=[P(*v) for v in arms[side]]
                geo,scale,roll,offset,angle,wrist=A.hand_mount(
                    d,w,direction_degrees(b,w),side==(-1 if yaw<90 else 1),True,side,yaw,axis)
                v=R.projected_vector(P,axis)
                assert math.cos(math.radians(angle-direction_degrees((0.,0.),v))) == pytest.approx(0.,abs=1e-6)
                dx,dy=rotate_point(offset,angle)
                assert (wrist[0]+dx,wrist[1]+dy)==pytest.approx(w)


@pytest.mark.parametrize('name', list(DESIGNS))
def test_published(name,tmp_path):
    module=importlib.import_module('ambition_sprite2d_renderer.targets.characters.'+name)
    module.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/(name+'_parts.ron'))
    assert fb.realize=='parts'
    assert set(fb.clips)=={r for r,_,_ in module.ROWS}
    assert fb.track_parents['weapon']==('torso' if module.DESIGN.two_handed else 'arm_-1_hand')
    assert 'alarm' not in fb.track_parents
    # The shared Viking raster must survive a paint=False recording, even
    # when a ji's secondary blade is painted over it in the local canvas.
    # Compare authored local extents against the published weapon raster.
    scene=PartScene(module,subpixel=True)
    A.paint(scene,module.DESIGN,R.Pose(),R.SIDE_YAW)
    for track in ('weapon','offhand'):
        local=next((op for op in scene.ops if op.name==track),None)
        if local is None:continue
        published=next(draw for draw in fb.clips['idle'][1][0] if draw.track==track)
        source_box=visible_bbox(local.image)
        packed_box=visible_bbox(fb.parts[published.part].image)
        assert source_box and packed_box
        for dim in (0,1):
            expected=(source_box[dim+2]-source_box[dim])/scene.s
            actual=packed_box[dim+2]-packed_box[dim]
            assert actual==pytest.approx(expected,abs=5.),(track,dim,expected,actual)
    # Notice is acting/stance only; the engine can add any marker.
    for row in ('notice','notice~mirrored'):
        for i in range(len(fb.clips[row][1])):
            assert all(draw.track != 'alarm' for draw in tween_draws(fb,row,i,0.))
    if module.DESIGN.offhand!='none':
        assert fb.track_parents['offhand']=='arm_+1_hand'
    for side in (-1,1):
        for limb,end in [('arm','hand'),('leg','foot')]:
            expected='weapon' if limb=='arm' and module.DESIGN.two_handed else f'{limb}_{side:+d}_lower'
            assert fb.track_parents[f'{limb}_{side:+d}_{end}']==expected
            if limb=='arm' and module.DESIGN.two_handed:
                assert fb.track_parents[f'{limb}_{side:+d}_lower']==f'{limb}_{side:+d}_hand'
    def in_bounds(image):
        b=visible_bbox(image)
        return b and b[0]>0 and b[1]>0 and b[2]<image.width and b[3]<image.height
    for row,n,ms in module.ROWS:
        assert fb.clips[row][0]==pytest.approx(ms/1000.)
        for i in range(n):
            im=fb.recompose(row,i)
            base=row.removesuffix('~mirrored')
            if base=='death_idle' or (base=='death' and i==n-1):
                assert visible_bbox(im) is None
                continue
            assert in_bounds(im),(name,row,i,visible_bbox(im))
            if row in fb.tweens:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                assert in_bounds(im),(name,row,i,'midpoint',visible_bbox(im))
            if module.DESIGN.two_handed and base in ('windup','attack_side','idle','walk') and i<n-1:
                # Check actual published runtime interpolation, not just the
                # keyframe solver. Both grip sockets must follow the shaft.
                for frac in (0.,.25,.5,.75):
                    draws={draw.track:draw for draw in tween_draws(fb,row,i,frac)}
                    weapon=draws['weapon']
                    dx=-math.sin(weapon.rotation)*weapon.scale[1]*8.
                    dy=math.cos(weapon.rotation)*weapon.scale[1]*8.
                    for side in (-1,1):
                        hand=draws[f'arm_{side:+d}_hand']
                        assert math.dist(hand.at,(weapon.at[0]+side*dx,weapon.at[1]+side*dy)) < .75,(row,i,frac,side)



@pytest.mark.parametrize('name', ['terracotta_warrior','desert_bandit','viking_raider'])
def test_cutting_edge_faces_swing(name):
    module=importlib.import_module('ambition_sprite2d_renderer.targets.characters.'+name)
    d=module.DESIGN
    for yaw,sign in ((R.SIDE_YAW,1),(180-R.SIDE_YAW,-1)):
        c=PartScene(module,subpixel=True)
        # The local Y axis points to the blade. A clockwise right-facing
        # swing has leading local -X; the other side reverses that sign.
        A.weapon_art(c,d,(200.,160.),(0.,0.,1.),yaw,R.Pose())
        op=next(op for op in c.ops if op.name=='weapon')
        if d.weapon=='sword':
            # The curved point trails the leading edge.
            # Check the far-end blade pixels only, not the symmetric guard.
            y0=round(op.pivot[1]+55*c.s)
            b=op.image.crop((0,y0,op.image.width,op.image.height)).getbbox()
            assert b
            centre=(b[0]+b[2])/2-op.pivot[0]
            assert centre*sign > 3*c.s
        else:
            # The chopping blade protrudes into the direction of motion.
            b=op.image.getbbox()
            left=op.pivot[0]-b[0]
            right=b[2]-op.pivot[0]
            assert (left-right)*sign > 8*c.s


def test_terracotta_chop_intermediates():
    d=DESIGNS['terracotta_warrior']
    w,a,r=d.timing
    _,n,ms=next(row for row in R.rows(d) if row[0]=='attack_side')
    assert ms <= 25
    release=[R.pose(d,'attack_side',i,n) for i in range(n)
             if w-d.windup_motion[1] < i*ms < w]
    assert len(release) >= 7
    angles=[R.stance(d,p).angle for p in release]
    assert all(x<y for x,y in zip(angles,angles[1:]))
    assert all(0 < p.strike < 1 for p in release)
    for yaw in (R.SIDE_YAW,180-R.SIDE_YAW):
        arms,grip,axis=R.arms_geometry(d,R.attack_pose(d,w))
        tip=R.projection(yaw)(*R.add(grip,R.mul(axis,126.)))
        assert abs(tip[1]-R.GROUND)<8
