"""The long puppy slug is continuous skin with a rigid articulated face."""
import math

from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.targets.characters import ai_era_enemies as slug

TARGET = 'puppy_slug_variant2'
ROWS = slug.TARGET_ROWS[TARGET]


def test_skin_coordinates_and_loops():
    for name, count, _ in ROWS:
        for i in range(count):
            p = slug._pose_puppy_slug_v2(name, i, count)
            spans = [slug._skin_span(p, u / 100) for u in range(101)]
            assert all(a[0] < b[0] for a, b in zip(spans, spans[1:]))
            for u in (.125, .23, .30, .44, .52, .65, .73, .82, .87):
                x, top, bottom = slug._skin_span(p, u)
                assert top <= bottom
                for v in (0., .3, .61, 1.):
                    px, py = slug._skin_point(p, u, v)
                    assert px == x
                    assert py == pytest.approx(top + v * (bottom-top))
    for name, count, _ in ROWS[:2]:
        # Body and head motion wrap around the same continuous phase.
        a = slug._pose_puppy_slug_v2(name, 0, count)
        b = slug._pose_puppy_slug_v2(name, count, count)
        assert slug._head_anchor(a) == pytest.approx(slug._head_anchor(b))
        for u in (.2, .5, .8):
            assert slug._skin_span(a, u) == pytest.approx(slug._skin_span(b, u))


def _local(draw, parent):
    dx, dy = (draw.at[i]-parent.at[i] for i in range(2))
    c, s = math.cos(parent.rotation), math.sin(parent.rotation)
    return (c*dx+s*dy, -s*dx+c*dy)


def test_runtime_hierarchy_and_collision(tmp_path):
    slug.TARGETS[TARGET]['render'](tmp_path)
    manifest = yaml.safe_load((tmp_path / f'{TARGET}_spritesheet.yaml').read_text())
    bbox = manifest['body_metrics']['body_pixel_bbox']
    assert (bbox['w'], bbox['h']) == (203, 57)
    book = PartFlipbook.from_published(tmp_path / f'{TARGET}_parts.ron')
    assert not book.baked_clips
    assert book.track_parents == slug.TRACK_PARENTS
    assert set(book.tweens) == set(slug.TWEEN_ROWS)
    assert book.frame_count() == sum(n for _, n, _ in ROWS)
    jaw_parts, tongue_parts = set(), set()
    max_error = 0.
    for row, (_, frames) in book.clips.items():
        for i in range(len(frames)):
            for t in ((0., .25, .5, .75) if row in book.tweens else (0.,)):
                draws = tween_draws(book, row, i, t)
                tracks = {d.track: d for d in draws}
                jaw, head, tongue = (tracks[k] for k in ('jaw','head','tongue'))
                expected = tuple(x*2 for x in slug.HINGE)
                max_error = max(max_error, math.dist(_local(jaw,head),expected))
                assert math.dist(jaw.at,tongue.at) < .01
                assert jaw.rotation == pytest.approx(tongue.rotation)
                jaw_parts.add(jaw.part)
                tongue_parts.add(tongue.part)
                assert len(draws) <= 8
                image = Image.new('RGBA', book.frame_size)
                book.draw_frame(image,row,i,book.feet,draws=draws)
                bb = image.getchannel('A').getbbox()
                assert bb and min(bb[0],bb[1],image.width-bb[2],image.height-bb[3]) > 0, (row,i,t,bb)
    assert max_error < 1.15
    # The half-pixel reduction grid may produce several published rasters
    # of a single authored part. Check the authored identity as well.
    assert len(jaw_parts) <= 3 and len(tongue_parts) <= 3
    assert [k for k in slug._PIECES if k[0] == "ps2_jaw"] == [("ps2_jaw",)]
    assert [k for k in slug._PIECES if k[0] == "ps2_tongue"] == [("ps2_tongue",)]


def test_death_stays_on_support_plane():
    # Check the whole sprite excluding low-alpha resampling fringe.
    row, n, _ = ROWS[-1]
    for i in range(n):
        im = slug._render_puppy_slug_v2(row,i,n)
        bb = im.getchannel('A').point(lambda a: 255 if a >= 32 else 0).getbbox()
        assert abs(bb[3]-2*slug.GROUND) <= 3


def test_closed_tongue_occluded(monkeypatch):
    from PIL import ImageChops
    closed = slug._render_puppy_slug_v2('idle', 0, 6)
    opened = slug._render_puppy_slug_v2('howl', 3, 6)
    original = slug._Frame.put
    def omit_tongue(self, img, key, paint, at, name, degrees=0.):
        if name != 'tongue':
            original(self, img, key, paint, at, name, degrees)
    monkeypatch.setattr(slug._Frame, 'put', omit_tongue)
    no_tongue = slug._render_puppy_slug_v2('idle', 0, 6)
    assert ImageChops.difference(closed.convert('RGB'), no_tongue.convert('RGB')).getbbox() is None
    no_tongue = slug._render_puppy_slug_v2('howl', 3, 6)
    assert ImageChops.difference(opened.convert('RGB'), no_tongue.convert('RGB')).getbbox() is not None
