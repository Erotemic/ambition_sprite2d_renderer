"""Locomotion uses the shared articulated rig, with explicit support phases."""
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, add3
from ambition_sprite2d_renderer.chargen.motion import Kit, build_library, solve_clip, _stride_root_up
from ambition_sprite2d_renderer.chargen.pose3d import Foot, Pose, RestFrame, ViewSolver, blend
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM, draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import generate


def test_mixed_space_foot_blend_preserves_grounded_endpoint():
    fig = build(generate('average_female', 7))
    rest = RestFrame(fig)
    ground = Pose(root=(0., 6., -3.))
    air = Pose(feet={'right': Foot(at=(0., 45., 12.), body=True)})
    for a, b, t in ((ground, air, 0.), (air, ground, 1.)):
        result = blend(a, b, t, rest)
        ankle = add3(add3(fig.joints['right_hip'], result.root), result.feet['right'].at)
        assert ankle == pytest.approx(fig.joints['right_ankle'])
    mid = blend(ground, air, .5, rest)
    assert math.dist(mid.feet['right'].at, (0., 0., 0.)) > 35


def test_world_to_pelvis_foot_conversion_round_trip():
    fig = build(generate('average_male', 7))
    rest = RestFrame(fig)
    foot = Foot(at=(1.2, -3.5, 4.5), toe=13., roll=.5)
    root = (1., 6., -4.)
    spin = 31.
    local = rest.foot_from_hip('left', foot, root=root, spin=spin)
    x, y, z = local.at
    c, s = math.cos(math.radians(spin)), math.sin(math.radians(spin))
    restored = add3(add3(fig.joints['left_hip'], root), (x, c*y+s*z, -s*y+c*z))
    assert restored == pytest.approx(add3(fig.joints['left_ankle'], foot.at))
    assert local.toe + spin == pytest.approx(foot.toe)
    assert local.roll == foot.roll


@pytest.mark.parametrize('base', ['average_female', 'average_male', 'heavy_male'])
def test_strides_are_bilateral_and_preserve_flight(base):
    fig = build(generate(base, 13))
    k = Kit(fig)
    lib = build_library(fig)
    for name in ('run', 'dash'):
        clip = lib[name]
        keys = [p for _, p in clip.keys[:-1]]
        n = len(keys)
        assert clip.loop and clip.keys[0][1] == clip.keys[-1][1]
        clearance = []
        for i, pose in enumerate(keys):
            other = keys[(i+n//2)%n]
            assert pose.root == pytest.approx(other.root)
            assert pose.feet['left'].at[1:] == pytest.approx(other.feet['right'].at[1:])
            assert pose.hands['left'].at[1:] == pytest.approx(other.hands['right'].at[1:])
            assert all(math.dist(f.at, (0., 0., 0.)) < k.L for f in pose.feet.values())
            clearance.append(-pose.root[1]/k.H - _stride_root_up(k, pose.feet, 0.))
        assert min(clearance) == pytest.approx(0., abs=1e-9)
        assert max(clearance) > .03
    assert lib['dash_startup'].keys[-1][1] == lib['dash'].keys[0][1]
    assert lib['run_stop'].keys[0][1] == lib['run'].keys[0][1]


def test_common_clips_solve_on_the_existing_rig(tmp_path):
    spec = generate('average_female', 13)
    views = [VIEW_BY_KEY[key] for key in ('front', 'front_3q', 'side', 'back_3q', 'back')]
    fig, drawn = draw_views(spec, views)
    lib = build_library(fig)
    names = ('run', 'dash', 'dash_startup', 'run_stop', 'jump_squat', 'jump',
             'double_jump', 'fall', 'land', 'land_light', 'land_hard', 'wall_jump')
    for view, dv in zip(views, drawn):
        raw = view_document(spec, fig, dv, tmp_path/'probe.svg', tmp_path)
        solver = ViewSolver(fig, view, raw, PX_PER_CM)
        for name in names:
            clip = solve_clip(lib[name], solver)
            assert clip['frames'] >= lib[name].frames
            for channel in clip['channels'].values():
                values = [key[1] for key in channel['keys']] if 'keys' in channel else [channel['const']]
                assert all(math.isfinite(v) for v in values)
