"""Check the evolved Jansen walker and its published runtime parts."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.jansen import JansenLinkage
from ambition_sprite2d_renderer.targets.characters import strandbeest_windflower as s


def test_long_stride_linkage_and_support():
    base = JansenLinkage()
    assert s.JANSEN != base
    previous = None
    ys = []
    base_xs = []
    xs = []
    for i in range(1441):
        theta = math.tau*i/1440
        q = s.JANSEN.solve(theta)
        for (a, b), length in s.RODS.items():
            assert math.dist(q[a], q[b]) == pytest.approx(length, abs=1e-8)
        if previous is not None:
            assert max(math.dist(q[k], previous[k]) for k in q) < .7
        previous = q
        xs.append(q['T'][0])
        ys.append(q['T'][1])
        base_xs.append(base.solve(theta)['T'][0])
        feet = [s.leg_points(i/1440, station, far)['T']
                for station in range(len(s.STATIONS)) for far in (False, True)]
        ground = s.GROUND - 4.5
        assert max(y for _, y in feet) <= ground + .01
        assert max(y for _, y in feet) >= ground - 1.
        assert sum(y >= ground-1.7 for _, y in feet) >= 2
    assert max(xs)-min(xs) > 1.2*(max(base_xs)-min(base_xs))
    assert max(ys)-min(ys) > 18.
    for key, point in s.JANSEN.solve(0.).items():
        assert previous[key] == pytest.approx(point, abs=1e-8)
    # The low stroke moves backward relative to the chassis.
    assert s.leg_points(.07, 0)['T'][0] < s.leg_points(-.07, 0)['T'][0]-15.


@pytest.mark.parametrize('face', [1, -1])
def test_rigid_part_rasters_and_bounds(face):
    baseline = None
    for i in range(16):
        image, ops = s.frame_at(i/16, face, inspect=True)
        parts = {d.name: (id(d.image), d.pivot, d.scale_y) for d in ops}
        assert len(parts) == len(ops) == 46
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
    f = PartFlipbook.from_published(tmp_path/'strandbeest_windflower_parts.ron')
    assert f.realize == 'parts' and not f.baked_clips
    assert set(f.tweens) == set(s.TWEENS)
    joints = {'OZ': ('O', 'Z'), 'ZW': ('Z', 'W'), 'AW': ('A', 'W'),
              'VU': ('V', 'U'), 'ZX': ('Z', 'X'),
              'upper': ('A', 'X'), 'lower': ('W', 'U')}
    max_start = max_end = 0.
    for row, face in [('walk', 1), ('walk~mirrored', -1)]:
        frames = f.clips[row][1]

        def points(track, phase):
            name, kind = track.split('_')
            q = s.leg_points(phase, int(name[-1]), name.startswith('far'))
            a, b = (q[k] for k in joints[kind])

            def convert(p):
                return (s.CX+face*(p[0]-s.CX)-f.feet[0], p[1]-f.feet[1])
            return convert(a), convert(b)

        offsets = {}
        for frame in frames:
            by_track = {d.track: d for d in frame}
            upper = by_track['windwheel']
            lower = by_track['drive_wheel']
            assert math.remainder(upper.rotation-lower.rotation, math.tau) == pytest.approx(0., abs=1e-6)
        for d in frames[0]:
            if not d.track.startswith(('near', 'far')):
                continue
            else:
                a, b = points(d.track, 0.)
                offsets[d.track] = math.atan2(b[1]-a[1], b[0]-a[0])-d.rotation
        for i, previous in enumerate(frames):
            following = frames[(i+1) % len(frames)]
            for t in (.25, .5, .75):
                blended = blend_draws(previous, following, t, f.track_parents)
                by_track = {d.track: d for d in blended}
                upper = by_track['windwheel']
                lower = by_track['drive_wheel']
                assert math.remainder(upper.rotation-lower.rotation, math.tau) == pytest.approx(0., abs=1e-6)
                expected = face * math.tau * ((i+t)/len(frames) + 1/3)
                assert math.remainder(upper.rotation-expected, math.tau) == pytest.approx(0., abs=1e-4)
                for d in blended:
                    if d.track in offsets:
                        a, b = points(d.track, (i+t)/len(frames))
                        length = math.dist(a, b)
                        angle = d.rotation+offsets[d.track]
                        endpoint = (d.at[0]+length*math.cos(angle),
                                    d.at[1]+length*math.sin(angle))
                        max_start = max(max_start, math.dist(d.at, a))
                        max_end = max(max_end, math.dist(endpoint, b))
        for i in (0, len(frames)//2, len(frames)-1):
            assert f.recompose(row, i).getbbox()
    print(f'Maximum published endpoint errors: {max_start:.3f}, {max_end:.3f} px')
    assert max_start < 1.
    assert max_end < 1.1
