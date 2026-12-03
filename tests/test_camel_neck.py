"""Regression checks for the continuous camel skin and moving poll."""
import pytest
from PIL import Image, ImageChops

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.authoring.rig import sub, unit, rotate_point

from ambition_sprite2d_renderer.targets.characters import camel


def test_shoulder_tangents_and_poll_attachment():
    art = camel.ART
    _, n, ms = next(row for row in art.ROWS if row[0] == 'graze')
    assert n * ms == 1440
    for i in range(n):
        p = art.pose('graze', i, n)
        for yaw in (0, 45):
            trunk, upper, lower = art.body_contour(p, yaw)
            assert trunk[-1] == upper[0]
            assert trunk[0] == lower[0]
            # The cubic tangent is shared at each join. Finite samples
            # approximate it from both directions.
            def cosine(a, b):
                return sum(x*y for x, y in zip(unit(a), unit(b)))
            assert cosine(sub(trunk[-1], trunk[-2]), sub(upper[1], upper[0])) > .75
            assert cosine(sub(lower[0], lower[1]), sub(trunk[1], trunk[0])) > .75
            _, head = art.head_pose(p, yaw)
            poll = rotate_point(sub(head, p.origin), -p.pitch)
            center = tuple((a+b)/2 for a,b in zip(upper[-1], lower[-1]))
            assert center == pytest.approx(poll)


def test_runtime_neck_attachment(tmp_path):
    camel.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path / 'camel_parts.ron')
    assert fb.realize == 'parts'
    for row in ('graze', 'attack_side'):
        _, frames = fb.clips[row]
        for i in range(len(frames)):
            # The attack is a one-shot. Do not tween its final recovery
            # frame back to its first windup frame.
            times = (0., .5, .999) if row == 'graze' or i < len(frames)-1 else (0.,)
            for t in times:
                draws = tween_draws(fb, row, i, t)
                masks = []
                for track in ('torso', 'head'):
                    im = Image.new('RGBA', fb.frame_size)
                    fb.draw_frame(im, row, i, fb.feet,
                                  draws=[d for d in draws if d.track == track])
                    masks.append(im.getchannel('A').point(lambda a: 255 if a >= 128 else 0))
                overlap = ImageChops.multiply(*masks).histogram()[255]
                assert overlap > 16, (row, i, t, overlap)
