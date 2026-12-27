"""Endpoint and linkage checks for the shared Train Robber transformation."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.targets.characters import train_robber_transform as T
from ambition_sprite2d_renderer.authoring.rig import add, rotate_point as rot, vec as polar


def test_rail_and_robot_support():
    origin, _, _, rise, legs = T.geometry(0.)
    for leg in legs.values():
        assert math.isclose(origin[1] + leg.driver[1] + T.DRIVER_RADIUS, T.GROUND)
        assert math.isclose(origin[1] + leg.ankle[1] + T.BOOT_SUPPORT, T.GROUND)
        assert origin[1] + T.shoe_bottom(leg) <= T.GROUND - 3
    pilot = T.pilot_geometry(rise)
    # The attachment and front lip are both ahead of the leading axle.
    assert pilot.mount[0] > legs[1].ankle[0] + 40
    assert pilot.mount[0] + max(rot(p, pilot.angle)[0] for p in T.PILOT_HULL) > legs[1].ankle[0] + 80
    assert 8 < T.GROUND - (origin[1] + pilot.mount[1] + max(rot(p, pilot.angle)[1] for p in T.PILOT_HULL)) < 15
    origin, _, _, rise, legs = T.geometry(1.)
    assert math.dist(T.pilot_geometry(rise).mount, (0., 0.)) < 1e-8
    for leg in legs.values():
        assert math.isclose(origin[1] + T.shoe_bottom(leg), T.GROUND)
        assert origin[1] + leg.ankle[1] + T.BOOT_SUPPORT <= T.GROUND - 5


def test_links_and_clearance_throughout_transform():
    for i in range(1001):
        origin, _, _, rise, legs = T.geometry(i/1000)
        pilot = T.pilot_geometry(rise)
        assert math.isclose(math.dist(pilot.root, pilot.elbow), T.PILOT_LINK)
        assert math.isclose(math.dist(pilot.elbow, pilot.mount), T.PILOT_LINK)
        assert origin[1] + pilot.mount[1] + max(rot(p, pilot.angle)[1] for p in T.PILOT_HULL) <= T.GROUND - 8
        for leg in legs.values():
            assert math.isclose(math.dist(leg.root, leg.knee), T.THIGH)
            assert math.isclose(math.dist(leg.knee, leg.ankle), T.SHIN)
            assert math.isclose(math.dist(leg.knee, leg.driver), T.DRIVER_OFFSET)
            pin = add(leg.driver, polar(15., leg.lower+180.))
            assert math.isclose(math.dist(leg.knee, pin), T.DRIVER_OFFSET-15.)
            assert origin[1] + T.shoe_bottom(leg) <= T.GROUND + 1e-8


def test_staged_docking_and_faceplate():
    # Both rail arms are longitudinal assemblies, rather than raised hands.
    _, angle, _, _, _ = T.geometry(0.)
    near = T.arm_geometry(0., angle, -1)
    far = T.arm_geometry(0., angle, 1)
    assert math.isclose(near.root[1], near.elbow[1])
    assert math.isclose(near.elbow[1], near.wrist[1])
    assert math.isclose(far.root[1], far.wrist[1])
    # The near grapple closes at the tender's fixed berth, not in free space.
    tender = polar(99., 200.)
    dock = add(tender, (-56., 0.))
    finger_tip = add(near.wrist, rot((29.+17., 0.), near.lower))
    assert math.dist(finger_tip, dock) < 5.
    assert near.grip > .9 and far.grip > .9
    assert T.mask_offset(0.) == 0.
    assert T.mask_offset(1.) == T.MASK_TRAVEL
    # A 22 px lamp, centered at (7,-9), is entirely inside the central
    # opaque area of the closed plate (slots are 34 px off-center).
    assert abs(7.-T.MASK_CENTER[0])+22. < T.MASK_PIN_X-3.6
    assert 22. < 25.
    assert T.MASK_CENTER[1]+T.mask_offset(1.)-25. >= -9.+22.
    # Holds, separate arm releases, and a late reveal are authored into the
    # timeline, rather than deriving all part angles from a single phase.
    assert T.geometry(.28)[3] == T.geometry(.33)[3]
    assert T.geometry(.31)[1] == T.geometry(.39)[1]
    assert T.arm_geometry(.15, 90., -1).grip < T.arm_geometry(.15,90.,1).grip
    assert T.mask_offset(.70) == 0.
    assert T.geometry(.72)[1] < 0.  # torso follows through before settling


def test_arm_links_and_mask_guides_throughout_transform():
    for i in range(1001):
        t=i/1000.
        _, angle, _, _, _ = T.geometry(t)
        for side in (-1,1):
            arm = T.arm_geometry(t,angle,side)
            assert math.isclose(math.dist(arm.mount,arm.root),58.)
            assert math.isclose(math.dist(arm.root,arm.elbow),T.ARM)
            assert math.isclose(math.dist(arm.elbow,arm.wrist),T.FORE)
            assert 0. <= arm.grip <= 1.
        # The stationary guide pin stays within the rigid sliding slot.
        slot_y = T.MASK_CENTER[1]+T.mask_offset(t)
        assert abs(T.MASK_PIN_Y-slot_y) <= 25.


def test_four_driver_chassis_and_folding_couplings():
    for i in range(1001):
        origin, _, _, rise, legs = T.geometry(i/1000.)
        for side, leg in legs.items():
            drive = T.inner_drive(leg,side,rise)
            assert math.isclose(math.dist(leg.root,drive.center),T.INNER_HANGER)
            assert math.isclose(math.dist(drive.pin,drive.center),15.)
            assert math.isclose(math.dist(drive.outer_pin,leg.driver),15.)
            assert math.isclose(math.dist(drive.pin,drive.elbow),T.COUPLING_LINK)
            assert math.isclose(math.dist(drive.elbow,drive.outer_pin),T.COUPLING_LINK)
            assert origin[1]+drive.center[1]+T.INNER_DRIVER_RADIUS <= T.GROUND+1e-8
            if i == 0:
                assert math.isclose(origin[1]+drive.center[1]+T.INNER_DRIVER_RADIUS,T.GROUND)
                assert math.isclose(math.dist(drive.pin,drive.outer_pin),2*T.COUPLING_LINK)
            if i == 1000:
                assert origin[1]+drive.center[1]+T.INNER_DRIVER_RADIUS < T.GROUND-60.


def test_disguise_panels_deploy_at_independent_times():
    for side in (-1,1):
        _,angle,_,rise,legs=T.geometry(0.)
        arm=T.arm_geometry(0.,angle,side)
        assert T.door_angle(0.,side,arm.lower) == arm.lower
        assert T.running_board_angle(0.,side,legs[side].upper) == (0. if side>0 else 180.)
        _,angle,_,rise,legs=T.geometry(1.)
        arm=T.arm_geometry(1.,angle,side)
        assert T.door_angle(1.,side,arm.lower) == arm.lower+180.
        assert T.running_board_angle(1.,side,legs[side].upper) == legs[side].upper
    # The near door begins opening before the far door releases, and both
    # clear the hands by the time the faceplate reveals the eye.
    assert T.door_angle(.16,-1,0.) > 90.
    assert T.door_angle(.16,1,0.) == 0.
    assert T.door_angle(.70,-1,0.) == T.door_angle(.70,1,0.) == 180.
    assert T.mask_offset(.70) == 0.


def test_rail_disguise_really_occludes_eye_and_hands(monkeypatch):
    # Removing the concealed parts from the painter must not alter the rail
    # image. The same omission in robot mode must change the result.
    original=T.paint_part
    def omit(c,name,*args,**kwargs):
        if name=='eye' or any(x in name for x in ('_finger','_tip','_thumb','_palm')):
            return
        return original(c,name,*args,**kwargs)
    for face in (1,-1):
        folded=T.frame_at(0.,face).tobytes()
        standing=T.frame_at(1.,face).tobytes()
        with monkeypatch.context() as m:
            m.setattr(T,'paint_part',omit)
            assert T.frame_at(0.,face).tobytes() == folded
            assert T.frame_at(1.,face).tobytes() != standing


def test_heel_carriers_and_stowed_sole_clearance():
    for i in range(1001):
        t=i/1000.
        origin,_,_,_,legs=T.geometry(t)
        for side,leg in legs.items():
            assert math.isclose(math.dist(leg.ankle,T.shoe_hinge(leg)),math.hypot(*T.SHOE_HINGE))
            assert origin[1]+T.shoe_bottom(leg)<=T.GROUND+1e-8
            if i==0:
                # Inboard and raised above the axle, not dragged behind it.
                h=T.shoe_hinge(leg)
                assert side*(h[0]-leg.ankle[0])<0
                assert h[1]<leg.ankle[1]-10
            elif i==1000:
                assert math.dist(T.shoe_hinge(leg),add(leg.ankle,T.SHOE_HINGE))<1e-8


def test_hat_deploys_only_after_body_lock():
    rest=T.hat_geometry(0.)
    full_body=T.geometry(1.)
    for i in range(1001):
        t=i/1000.
        body,hat=T.split_time(t)
        if t<=T.BODY_END:
            assert T.hat_geometry(hat)==rest
        else:
            assert T.geometry(body)==full_body
    leaves,crown=T.hat_geometry(.5)
    assert all(angle==0. for _,angle in leaves.values())
    assert crown==rest[1]  # brim locks first; the crown has not moved
    assert T.hat_geometry(.82)[1][1]<T.hat_geometry(1.)[1][1]  # spring overshoot
    assert T.hat_geometry(1.)[1]==(0.,-47.)
    for facing in (1, -1):
        _, stowed = T.frame_at(T.BODY_END, facing, inspect=True)
        _, deployed = T.frame_at(T.BODY_END, facing, inspect=True, hat_phase=1.)
        changed = {name for name in stowed if stowed[name] != deployed[name]}
        assert changed == {"hat_crown", "hat_lift", "hat_brim_-1", "hat_brim_1"}


def test_stowed_hat_and_sole_occlusion(monkeypatch):
    # All three hat pieces really exist; their raster is hidden behind the
    # head before the late flourish. The footplates are almost entirely
    # behind conventional wheel and frame artwork in rail mode.
    import numpy as np
    original=T.paint_part
    def omit_hat(c,name,*a,**kw):
        if not name.startswith('hat_'):
            return original(c,name,*a,**kw)
    def omit_shoes(c,name,*a,**kw):
        if not name.endswith('_shoe'):
            return original(c,name,*a,**kw)
    for face in (1,-1):
        for t in (0.,T.BODY_END,1.):
            im=T.frame_at(t,face)
            with monkeypatch.context() as m:
                m.setattr(T,'paint_part',omit_hat)
                assert (im.tobytes()==T.frame_at(t,face).tobytes())==(t<1.)
        rail=T.frame_at(0.,face)
        robot=T.frame_at(1.,face)
        with monkeypatch.context() as m:
            m.setattr(T,'paint_part',omit_shoes)
            rail_visible=np.count_nonzero(np.any(np.asarray(rail)!=np.asarray(T.frame_at(0.,face)),axis=2))
            robot_visible=np.count_nonzero(np.any(np.asarray(robot)!=np.asarray(T.frame_at(1.,face)),axis=2))
            assert rail_visible < 300
            assert robot_visible > 4000


def test_published_blend_keeps_assembly_mounts_and_joined_geometry(tmp_path, monkeypatch):
    # Keep enough frames for the part atlas to meet the draw budget.
    rows = [(row, min(n, 25), ms) for row, n, ms in T.BASE_ROWS]
    mirrored = [(row + "~mirrored", n, ms) for row, n, ms in rows]
    monkeypatch.setattr(T, "BASE_ROWS", rows)
    monkeypatch.setattr(T, "ROWS", rows + mirrored)
    T.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / "train_robber_transform_parts.ron")

    assert book.realize == "parts" and not book.baked_clips
    assert book.track_parents["near_arm_tip0"] == "near_arm_finger0"
    assert book.track_parents["hat_brim_-1"] == "head"
    assert all("front_boot" not in tracks for tracks in book.track_geometry.values()), "the game reads no boot"
    links = [
        ("neck_link", "head", 43.),
        ("pilot_upper", "pilot_lower", T.PILOT_LINK),
        ("near_arm_fore", "near_arm_palm", T.FORE),
        ("far_arm_upper", "far_arm_fore", T.ARM),
        ("front_shin", "front_driver", T.DRIVER_OFFSET),
    ]
    for row in ("transform", "transform~mirrored"):
        frames = book.clips[row][1]
        for previous, following in zip(frames, frames[1:]):
            draws = {draw.track: draw for draw in blend_draws(previous, following, .5, book.track_parents)}
            for parent, child, length in links:
                assert math.dist(draws[parent].at, draws[child].at) == pytest.approx(length, abs=.5)
