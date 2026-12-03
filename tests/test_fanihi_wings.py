"""Keep the flying fox's membrane attached and its wing bones inextensible."""
from dataclasses import replace
import math

import pytest
import yaml
from PIL import Image

from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K
from ambition_sprite2d_renderer.targets.characters import _bat_wing as W
from ambition_sprite2d_renderer.targets.characters import fanihi as F
from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges


def poses():
    for i in range(96):
        phase = math.tau * i / 96
        for far in (False, True):
            yield F._flight_wing(phase, 74 + 48 * math.sin(phase), 1., 1., far=far)
    for spread in (.32, .52, .72, .9, 1., 1.15):
        for far in (False, True):
            yield F._action_wing(104., spread, 1., .7, far=far)


def test_spatial_bone_lengths_do_not_change_when_folded():
    for pose in poses():
        bones = W.solve(F.WING, pose)
        assert math.dist(bones.shoulder, bones.elbow) == pytest.approx(F.WING.humerus)
        assert math.dist(bones.elbow, bones.wrist) == pytest.approx(F.WING.forearm)
        assert math.dist(bones.wrist, bones.thumb) == pytest.approx(F.WING.thumb)
        for digit, length in zip(bones.digits, F.WING.finger_lengths, strict=True):
            assert digit[0] == bones.wrist
            for a, b, frac in zip(digit[:-1], digit[1:], F.WING.phalanges, strict=True):
                assert math.dist(a, b) == pytest.approx(length * frac)


def test_fingers_fold_instead_of_scaling_as_one_fan():
    straight = W.WingPose(elbow=.1, wrist=6., curl=.05, bank=0.)
    folded = replace(straight, elbow=.65, wrist=-15., curl=.85, spread=.75)
    a, b = (W.solve(F.WING, p) for p in (straight, folded))
    # A bend at the elbow shortens the root-to-wrist chord, not the bones.
    assert math.dist(b.shoulder, b.wrist) < math.dist(a.shoulder, a.wrist) - 2
    # Distal flexion changes the wrist-to-tip chord independently of the arm.
    for da, db in zip(a.digits, b.digits, strict=True):
        assert math.dist(db[0], db[-1]) < .93 * math.dist(da[0], da[-1])
    # Different thumb/finger rotation, not a homogeneous affine fan scale.
    assert abs(b.digits[-1][-1][2] - b.digits[0][-1][2]) > 2


def test_membrane_attaches_to_bones_and_ankle():
    shoulder, ankle = (74., 70.), (51., 79.)
    for pose in poses():
        bones = W.solve(F.WING, pose)
        surface = W.surface(F.WING, pose, shoulder, ankle)
        assert surface.arm[0] == shoulder
        wrist = W.project(bones.wrist, shoulder, pose)
        assert surface.arm[-1] == wrist
        assert surface.panels[0][-1] == ankle
        assert surface.panels[1][-1] == ankle
        for rib, digit in zip(surface.ribs, bones.digits, strict=True):
            assert rib[0] == wrist
            assert rib[-1] == W.project(digit[-1], shoulder, pose)
            assert all(any(math.dist(q, W.project(joint, shoulder, pose)) < 1e-7 for q in rib)
                       for joint in digit)
        for index, panel in enumerate(surface.panels[2:]):
            i = len(surface.ribs) - 2 - index
            assert panel[:len(surface.ribs[i])] == surface.ribs[i]
            assert panel[-1] == wrist


def test_recovery_has_wrist_follow_through():
    # Same shoulder sweep at opposite parts of the cycle; different bends.
    down = F._flight_wing(0., 74., 1., 1.)
    up = F._flight_wing(math.pi, 74., 1., 1.)
    assert down.sweep == up.sweep
    assert up.elbow > down.elbow + .4
    assert up.curl > down.curl + .5
    assert up.wrist < down.wrist - 20
    # The continuous parameter function closes at the loop seam.
    for field in ('elbow', 'wrist', 'curl', 'bank', 'spread', 'camber'):
        assert getattr(down, field) == pytest.approx(getattr(F._flight_wing(math.tau, 74., 1., 1.), field))


def test_clip_contract():
    assert F.FRAME_SIZE == (160, 128)
    old = {name: (count, ms) for name, count, ms in K.ENEMY_ROWS}
    assert [name for name, _, _ in F.ROWS] == list(old)
    for name, count, ms in F.ROWS:
        n, d = old[name]
        assert count * ms == n * d
        if name in ('idle', 'walk'):
            assert count == 2 * n
        else:
            assert (count, ms) == old[name]


def test_authored_frames_and_between_samples_fit():
    for name, n, _ in F.ROWS:
        # In-between authoring samples, including the cycle seam; these are
        # evaluated poses, not claims about runtime skeletal interpolation.
        samples = [i / 2 for i in range(2 * n if name in K.LOOPS else 2 * n - 1)]
        for i in samples:
            im = F._render_frame(name, i, n)
            assert im.size == F.FRAME_SIZE
            assert not clipped_frame_edges(im), (name, i)
            box = im.getchannel('A').point(lambda a: 255 if a > 16 else 0).getbbox()
            if box is not None:
                assert box[0] >= 2 and box[1] >= 2, (name, i, box)
                assert box[2] <= im.width - 2 and box[3] <= im.height - 2, (name, i, box)


def test_sheet_render(tmp_path):
    paths = F.render(tmp_path)
    assert all(path.is_file() for path in paths)
    data = yaml.safe_load((tmp_path / 'fanihi_spritesheet.yaml').read_text())
    assert (data['frame_width'], data['frame_height']) == F.FRAME_SIZE
    assert [(row['animation'], row['frame_count'], row['duration_ms']) for row in data['rows']] == F.ROWS
    with Image.open(tmp_path / 'fanihi_spritesheet.png') as sheet:
        assert sheet.getbbox() is not None
