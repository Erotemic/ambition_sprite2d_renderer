"""Proportion and fixed-length articulation contracts for the two studies."""
import numpy as np
import pytest

from ambition_sprite2d_renderer.experiments.mallory_mesh import body, eve, mallory


@pytest.mark.parametrize('side', [-1,1])
@pytest.mark.parametrize('pose', mallory.ARM_POSES)
def test_mallory_arm_lengths_do_not_depend_on_pose(side,pose):
    arm,*_ = mallory.arm_pose(side,pose)
    assert np.linalg.norm(arm.elbow-arm.shoulder) == pytest.approx(mallory.UPPER_ARM)
    assert np.linalg.norm(arm.wrist-arm.elbow) == pytest.approx(mallory.FOREARM)
    path = np.asarray(body.sleeve_path(arm))
    np.testing.assert_allclose(path[[0,4,-1]], [arm.shoulder,arm.elbow,arm.wrist])
    assert np.all(np.linalg.norm(np.diff(path,axis=0),axis=1)>0)


def test_reach_clamps_instead_of_stretching():
    a=body.solve_arm((0,0,0),(0,5,0),(1,0,0),.515,.475)
    assert np.linalg.norm(a.wrist-a.shoulder)<.99
    assert np.linalg.norm(a.elbow-a.shoulder)==pytest.approx(.515)
    assert np.linalg.norm(a.wrist-a.elbow)==pytest.approx(.475)


@pytest.mark.parametrize('side',[-1,1])
def test_hand_is_mirrored_and_has_thumb_on_index_edge(side):
    meshes=body.hand_meshes((0,0,0),(0,1,0),(0,0,1),side,10,
                           finger_materials=tuple(range(14,19)))
    assert [m for _,m in meshes]==[10,14,15,16,17,18]
    assert all(np.isfinite(m.vertices).all() for m,_ in meshes)
    # x is the palm's transverse axis for this frame. Thumb and index
    # share one edge of the palm, and the little finger is opposite.
    index=meshes[1][0].vertices[:,0].mean()
    little=meshes[4][0].vertices[:,0].mean()
    thumb=meshes[5][0].vertices[:,0].mean()
    assert side*thumb < side*index < 0 < side*little


def test_sisters_have_a_shared_scale_and_ground():
    ms=mallory.head_scene()+mallory.uniform_full()
    es=eve.head_scene()+eve.body_scene()
    height=[]
    for scene in (ms,es):
        v=np.concatenate([m.vertices for m,_ in scene])
        scale,shift=body.full_projection(scene)
        assert scale==body.FULL_SCALE
        assert v[:,1].max()*scale+shift==pytest.approx(body.FLOOR*scale+body.FULL_SHIFT)
        height.append(np.ptp(v[:,1]))
    assert .84 < height[1]/height[0] < .88


@pytest.mark.parametrize('pose', mallory.ARM_POSES)
def test_mallory_pose_preview_fits_frame(pose):
    scene=mallory.head_scene()+mallory.uniform_full(pose)
    image=mallory.render(scene,45,size=128,ss=1,full=True)
    x0,y0,x1,y1=image.getbbox()
    assert 0 < x0 < x1 < image.width
    assert 0 < y0 < y1 < image.height


def test_eve_hood_covers_rear_cranium():
    # Inspect depth-buffer materials, not just the outline. At the rear
    # quarter a sliver of cheek or chin may be visible near the aperture.
    for yaw in (135,180,225):
        _,_,positions,materials,*_=eve.geo.raster(eve.head_scene(),yaw,size=256,ss=1)
        # The revised open lower edge permits the anterior cheek at a
        # rear-quarter angle. The posterior scalp must remain covered.
        scalp = (positions[:,1]<.72)&(positions[:,2]<=0.)
        assert not np.any((materials==eve.SKIN)&scalp)
        rear = (positions[:,1]<.72)&(positions[:,2]<-.15)
        assert not np.any(np.isin(materials,(eve.HAIR,eve.LOCK))&rear)
