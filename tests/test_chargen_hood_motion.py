"""Native hood action invariants (no full render in the unit suite)."""
import math

import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import sample_channel_spec
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.mantle import Mantle, drape_point
from ambition_sprite2d_renderer.chargen.motion import pose_at
from ambition_sprite2d_renderer.chargen.pose3d import RestFrame
from ambition_sprite2d_renderer.experiments.mallory_mesh import eve, eve_chargen, hood_motion


def test_transition_sculpts_keep_same_skull_and_valid_materials():
    reference=eve.head_scene('up')[0][0]
    for p in (0.,.25,.5,.75,1.):
        scene=eve.transition_scene(p)
        np.testing.assert_array_equal(scene[0][0].vertices,reference.vertices)
        for mesh,mat in scene:
            assert np.isfinite(mesh.vertices).all()
            assert 0 <= mat < len(eve.PAL)
    assert any(m in (eve.REAR_HAIR,eve.REAR_LOCK) for _,m in eve.transition_scene(1.))
    assert not any(m in (eve.HOOD,eve.HOOD_DARK,eve.CREAM) for _,m in eve.transition_scene(1.))


def test_native_hood_action_endpoints_and_reverse():
    fig=build(eve_chargen.character_spec())
    clips=hood_motion.library(fig)
    rest=RestFrame(fig)
    for t in np.linspace(0,1,17):
        a=pose_at(clips['hood_lower'],float(t),rest)
        b=pose_at(clips['hood_raise'],float(1-t),rest)
        assert a.extra['hood_progress']==pytest.approx(b.extra['hood_progress'])
        for side in ('left','right'):
            assert a.hands[side].at==pytest.approx(b.hands[side].at)
    assert clips['hood_lower'].keys[0][1].extra['hood_progress']==0.
    assert clips['hood_lower'].keys[-1][1].extra['hood_progress']==1.
    assert not clips['hood_raise'].loop and not clips['hood_lower'].loop


@pytest.mark.parametrize('reverse',[False,True])
def test_stage_tracks_are_one_hot_even_between_frames(reverse):
    clip={'frames':32,'loop':False,'channels':{'hood_progress':{'keys':[
        [0.,float(reverse),'linear'],[1.,float(not reverse),'linear']]}}}
    hood_motion.stage_tracks(clip)
    channels=clip['channels']
    for t in np.linspace(0,1,251):
        vals=[sample_channel_spec(channels[hood_motion.stage_channel(i)],float(t),False)
              for i in range(hood_motion.STAGES)]
        assert sum(vals)==1. and set(vals)<={0.,1.}
        assert sample_channel_spec(channels['hood_folded_vis'],float(t),False)==vals[-1]
        assert sample_channel_spec(channels['hood_nape_vis'],float(t),False)==1.-vals[-1]
    assert 'hood_progress' not in channels


def test_anterior_mantle_opening_only_changes_neckline():
    fit=dict(neck_y=0.,hem_y=10.,collar_x=4.,collar_z=3.,shoulder_x=12.,shoulder_z=8.,back_drop=2.)
    for a in (math.pi/2,math.pi):
        assert drape_point(a,0.,**fit,front_opening=3.)==pytest.approx(drape_point(a,0.,**fit))
    assert drape_point(0.,0.,**fit,front_opening=3.)[1]==pytest.approx(3.)
    assert drape_point(0.,1.,**fit,front_opening=3.)==drape_point(0.,1.,**fit)
    assert Mantle().neck_opening==0.


def test_hood_motion_art_stays_inside_fixed_authoring_frame():
    # Prove that no stage is cut off by the offline head viewport; include
    # opposing views and room for the joined silhouette stroke.
    for i in range(eve.HOOD_STAGES):
        v=np.concatenate([mesh.vertices for mesh,_ in eve.transition_scene(i/(eve.HOOD_STAGES-1))])
        for yaw in range(-180,181,45):
            a=math.radians(yaw)
            right=np.array([math.cos(a),0.,math.sin(a)])
            cam=np.array([-math.sin(a),0.,math.cos(a)])
            x=.5+.57*(v@right)
            y=.16+.57*(v[:,1]+(v@cam)*math.sin(math.radians(6.)))
            assert min(x.min(),y.min())>.025
            assert max(x.max(),y.max())<.975


def test_rim_grips_follow_same_deformation():
    for t in (0.,.25,.5,.75,1.):
        left=eve.hood_rim_grip(t,'left')
        right=eve.hood_rim_grip(t,'right')
        assert left==pytest.approx(right*np.array([-1.,1.,1.]))
        assert np.isfinite(left).all()
