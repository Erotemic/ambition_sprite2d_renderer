"""Check the wing geometry and paper hinges of the flight targets."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import (
    african_grey_parrot, andean_condor, frigatebird, golden_eagle, origami_bird,
)
from ambition_sprite2d_renderer.core.measure import visible_bbox

BIRDS = [african_grey_parrot, andean_condor, frigatebird, golden_eagle]


@pytest.mark.parametrize('bird', BIRDS, ids=lambda bird: bird.TARGET_NAME)
def test_wing_lengths(bird):
    for row, _, _ in bird.ROWS:
        for i in range(64):
            pose = bird.ART.pose(row, i, 64)
            for near in (False, True):
                for view in ('side', 'quarter', 'front'):
                    shoulder, wrist, tip, *_ = bird.ART.wing_geometry(pose, near, view)
                    assert math.dist(shoulder, wrist) == pytest.approx(bird.SPEC.arm)
                    assert math.dist(wrist, tip) == pytest.approx(bird.SPEC.hand)


@pytest.mark.parametrize('bird', BIRDS + [origami_bird], ids=lambda bird: bird.TARGET_NAME)
def test_turnaround_fits(bird):
    for i in range(5):
        im = bird.render_frame('turnaround', i, 5)
        x0, y0, x1, y1 = visible_bbox(im)
        assert 0 < x0 < x1 < im.width
        assert 0 < y0 < y1 < im.height


@pytest.mark.parametrize('sign', [-1, 1])
def test_paper_wing_is_rigid(sign):
    flat = origami_bird.wing_points(sign, 0.)
    for angle in range(-60, 81, 5):
        raised = origami_bird.wing_points(sign, angle)
        assert raised[:2] == flat[:2]
        for i in range(4):
            for j in range(i):
                assert math.dist(raised[i], raised[j]) == pytest.approx(math.dist(flat[i], flat[j]))


def test_species_have_independent_planforms_and_stroke_ranges():
    parrot, condor, frigate = (bird.ART for bird in BIRDS[:3])
    assert len({type(art) for art in (parrot, condor, frigate)}) == 3
    assert len({art.plan.primary_tips for art in (parrot, condor, frigate)}) == 3
    # The frigatebird has the narrowest wing relative to the wing chain.
    relative_chord = [art.s.chord / (art.s.arm + art.s.hand)
                      for art in (parrot, condor, frigate)]
    assert relative_chord[2] < relative_chord[1] < relative_chord[0]
    def span(art, channel, row):
        samples = [getattr(art.pose(row, i, 128), channel) for i in range(128)]
        return max(samples) - min(samples)
    assert span(parrot, 'wing', 'idle') > 10 * span(condor, 'wing', 'idle')
    assert span(parrot, 'wing', 'walk') > span(condor, 'wing', 'walk') > span(frigate, 'wing', 'walk')
    # The front-view frigatebird has a crooked wrist. The condor soars
    # on almost straight wings. These are geometry differences, not color.
    angles = [abs(art.front_angles[1] - art.front_angles[0])
              for art in (parrot, condor, frigate)]
    assert angles[1] < angles[0] < angles[2]


def test_frigate_tail_steers_and_closes_in_attack():
    art = frigatebird.ART
    def fork(row, i, n):
        scene, pose = art.scene(row, i, n)
        tracks = {op.name: op for op in scene.ops}
        a, b = tracks['tail_streamer_-1'], tracks['tail_streamer_1']
        assert a.parent == b.parent == 'tail'
        return abs(a.degrees - b.degrees), pose
    spread, idle = fork('idle', 0, 8)
    closed, attack = fork('attack_side', 4, 9)
    assert closed < spread
    assert attack.pouch < .1
    assert art.pose('notice', 4, 9).pouch > .95


@pytest.mark.parametrize('bird', BIRDS[:3], ids=lambda bird: bird.TARGET_NAME)
def test_all_variant_authored_frames_fit(bird):
    for row, count, _ in bird.ROWS:
        for i in range(count):
            im = bird.render_frame(row, i, count)
            bb = visible_bbox(im)
            if bb is not None:
                assert 0 < bb[0] < bb[2] < im.width
                assert 0 < bb[1] < bb[3] < im.height
