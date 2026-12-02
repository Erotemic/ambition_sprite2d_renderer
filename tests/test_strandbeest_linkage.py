"""Check the closed mechanical linkage and its published part intent."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.authoring.jansen import JansenLinkage
from ambition_sprite2d_renderer.targets.characters import strandbeest as s


def test_closed_linkage_and_continuity():
    previous = None
    for i in range(1441):
        q = s.solve_leg(math.tau*i/1440)
        for (a, b), length in s.RODS.items():
            assert math.dist(q[a], q[b]) == pytest.approx(length, abs=1e-8)
        assert q['A'] == (-38., -7.8)
        assert q['O'] == (0., 0.)
        if previous:
            assert max(math.dist(q[k], previous[k]) for k in q) < .8
        previous = q
    for k, point in s.solve_leg(0.).items():
        assert previous[k] == pytest.approx(point, abs=1e-8)


def test_reference_pose_and_inherited_dimensions():
    original = JansenLinkage()
    # The published reference foot position uses the same coordinates.
    assert original.solve(0.)['T'] == pytest.approx((-43.1601, -91.7569), abs=.0001)
    variant = replace(original, b=42.)
    assert variant.solve(0.)['T'] != original.solve(0.)['T']
    for i in range(360):
        q = variant.solve(math.tau*i/360.)
        for (a,b), length in variant.rod_lengths.items():
            assert math.dist(q[a], q[b]) == pytest.approx(length, abs=1e-8)


def test_gait_has_support_and_correct_stroke_direction():
    # The nominal ground is tangent to the lowest portion of the foot path.
    # There is no per-leg translation, foot target or scale adjustment.
    ground = s.GROUND-4.5
    for i in range(720):
        phase = i/720.
        feet = [s.leg_points(phase, j, far)['T']
                for j in range(len(s.STATIONS)) for far in (False, True)]
        assert max(y for _, y in feet) <= ground + .01
        assert max(y for _, y in feet) >= ground - .5
        assert sum(y >= ground-2. for _, y in feet) >= 2
    # The bottom arc passes through zero crank angle. In the forward walk,
    # it moves backward relative to the chassis; the upper arc returns it.
    f0 = s.leg_points(-.07, 0)['T']
    f1 = s.leg_points(.07, 0)['T']
    assert f1[0] < f0[0] - 20.
    assert abs(f1[1] - f0[1]) < 1.
    assert s.leg_points(.62, 0)['T'][0] > s.leg_points(.38, 0)['T'][0]


@pytest.mark.parametrize('face', [1, -1])
def test_rigid_part_rasters_and_bounds(face):
    # The same part rasters and pivots are used throughout each gait.
    baseline = None
    for i in range(8):
        image, ops = s.frame_at(i/8, face, inspect=True)
        parts = {d.name: (id(d.image), d.pivot, d.scale_y) for d in ops}
        assert len(parts) == len(ops) <= 64
        if baseline is None:
            baseline = parts
        assert parts == baseline
        x0, y0, x1, y1 = image.getbbox()
        assert 0 < x0 < x1 < image.width
        assert 0 < y0 < y1 < image.height
        assert y1 <= s.GROUND+5


def test_published_parts_and_interpolation(tmp_path):
    from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
    from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws

    s.render(tmp_path)
    f = PartFlipbook.from_published(tmp_path/'strandbeest_parts.ron')
    assert f.realize == 'parts' and not f.baked_clips
    assert set(f.tweens) == set(s.TWEENS)
    joints = {'OZ': ('O','Z'), 'ZW': ('Z','W'), 'AW': ('A','W'),
              'VU': ('V','U'), 'ZX': ('Z','X'),
              'upper': ('A','X'), 'lower': ('W','U')}
    for row, face in [('walk', 1), ('walk~mirrored', -1)]:
        frames = f.clips[row][1]

        def points(track, phase):
            name, kind = track.split('_')
            q = s.leg_points(phase, int(name[-1]), name.startswith('far'))
            a, b = (q[k] for k in joints[kind])
            def convert(p):
                return (s.CX+face*(p[0]-s.CX)-f.feet[0], p[1]-f.feet[1])
            return convert(a), convert(b)

        # The atlas optimizer can reverse a bar raster. Calibrate its local
        # x-axis from the first pose, then check the interpolated endpoints.
        offsets = {}
        for d in frames[0]:
            if d.track != 'chassis' and not d.track.startswith('sail'):
                a,b = points(d.track,0.)
                offsets[d.track] = math.atan2(b[1]-a[1], b[0]-a[0])-d.rotation
        for i, previous in enumerate(frames):
            following = frames[(i+1)%len(frames)]
            for t in (.25, .5, .75):
                for d in blend_draws(previous, following, t, f.track_parents):
                    if d.track in offsets:
                        a,b = points(d.track,(i+t)/len(frames))
                        length = math.dist(a,b)
                        angle = d.rotation+offsets[d.track]
                        endpoint = (d.at[0]+length*math.cos(angle),
                                    d.at[1]+length*math.sin(angle))
                        assert math.dist(d.at,a) < 1.
                        assert math.dist(endpoint,b) < 1.1
        for i in (0, len(frames)//2, len(frames)-1):
            assert f.recompose(row,i).getbbox()
