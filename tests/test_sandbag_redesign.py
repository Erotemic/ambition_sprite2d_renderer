"""Keep the redesigned training bag compatible with its original contract."""
import pytest
from PIL import Image
from ambition_sprite2d_renderer.core.draw import blending_draw

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.targets.characters import sandbag as s


def test_canonical_body_and_anchor():
    frame = s.render_sandbag_frame('idle', 0, 6)
    assert frame.size == (128, 128)
    metrics = s._measure_body_extent(frame)
    # These are the measured values of the original pale-cloth sprite.
    assert metrics['body_pixel_bbox'] == {'x': 41, 'y': 28, 'w': 48, 'h': 85}
    assert metrics['feet_pixel'] == {'x': 64.5, 'y': 112.0}
    assert metrics['feet_anchor_norm'] == {'x': 0.003906, 'y': -0.375}


def test_sparse_publication_and_death_clearance(tmp_path):
    s.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path / 'sandbag_parts.ron')
    assert fb.realize == 'parts'
    assert fb.frame_size == (128, 128)
    assert fb.feet == (64.5, 112.0)
    assert list(fb.clips) == ['idle', 'hit', 'death', 'death_brutality', 'death_brutality_shred']
    assert s.SANDBAG_ROWS == [('idle', 6, 120), ('hit', 4, 75), ('death', 7, 112), ('death_brutality', 14, 56), ('death_brutality_shred', 30, 40)]
    for row, count, ms in s.SANDBAG_ROWS:
        dt, poses = fb.clips[row]
        assert len(poses) == count
        assert dt == pytest.approx(ms / 1000)
        for i in range(count):
            for image in (s.render_sandbag_frame(row, i, count), fb.recompose(row, i)):
                box = image.getchannel('A').getbbox()
                assert box is not None
                assert 0 < box[0] < box[2] < 128, (row, i, box)
                assert 0 < box[1] < box[3] < 128, (row, i, box)


def test_adapter_review_rows_still_render():
    # The sparse target publishes only three rows; the shared character
    # adapter retains its broader animation vocabulary for the inspector.
    for row, timing in s.SandbagGenerator().animations().items():
        for i in range(timing['frames']):
            frame = s.render_sandbag_frame(row, i, timing['frames'])
            assert frame.size == (128, 128)
            assert frame.getchannel('A').getbbox() is not None, (row, i)


def test_brutality_has_only_canvas_parts_and_settles(tmp_path):
    s.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path / 'sandbag_parts.ron')
    count = 14
    assert fb.clips['death_brutality'][0] * count == pytest.approx(7 * .112)
    _, poses = fb.clips['death_brutality']
    for draws in poses:
        assert len(draws) == 3, draws
        assert {draw.track for draw in draws} == {
            'ruptured_left', 'ruptured_right', 'ruptured_lining'}
    start = fb.recompose('death_brutality', 0).getchannel('A').getbbox()
    final = fb.recompose('death_brutality', count - 1).getchannel('A').getbbox()
    assert start[3] - start[1] > 75
    assert final[3] - final[1] < 16
    assert abs(start[3] - final[3]) <= 2
    assert fb.recompose('death_brutality', count - 1).tobytes() == fb.recompose('death_brutality', count - 2).tobytes()



def test_shreds_partition_the_original_canvas():
    pieces = s._shredded_sack_parts()
    assert len(pieces) == 16  # fifteen cloth pieces and the detached strap
    half = s._PIECE_HALF
    size = (s._s(2*half), s._s(2*half))
    source = Image.new('RGBA', size)
    d = blending_draw(source)
    s._paint_sack(d, half, half, .96, 1., 1.)
    for sign in (-1, 1):
        s._draw_eye(d, half + sign * 9 * .96, half - 8 - sign * .4,
                    expression='x')
    # Reassemble the alpha masks at their original positions. The label
    # partition must cover every painted texel without introducing fragments
    # from outside the actual material or assigning a texel to two pieces.
    from PIL import ImageChops
    assembled = Image.new('L', size)
    for shred in pieces[:-1]:
        image, pivot = shred.part
        x, y = shred.origin
        left = round((x-65+half)*s.SCALE-pivot[0])
        top = round((y-71+half)*s.SCALE-pivot[1])
        placed = Image.new('L', size)
        placed.paste(image.getchannel('A'), (left, top))
        assert ImageChops.multiply(assembled, placed).getbbox() is None
        assembled = ImageChops.add(assembled, placed)
    assert ImageChops.difference(assembled, source.getchannel('A')).getbbox() is None


def test_shredded_death_has_independent_cloth_and_sand(tmp_path):
    s.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path / 'sandbag_parts.ron')
    dt, poses = fb.clips['death_brutality_shred']
    assert dt == pytest.approx(.040)
    assert len(poses) == 30
    tracks = {piece.name for piece in s._shredded_sack_parts()}
    assert len(tracks) == 16
    sand_tracks = {"sand_fill_back", "sand_fill_front"}
    for draws in poses:
        assert len(draws) == 18
        assert {draw.track for draw in draws} == tracks | sand_tracks
        assert draws[0].track == "sand_fill_back"
        assert draws[-1].track == "sand_fill_front"
    # Each scrap is a separate persistent raster, not a flattened explosion
    # frame. The two granular layers bracket the unchanged cloth tracks.
    for track in tracks:
        draws = [next(d for d in frame if d.track == track) for frame in poses]
        assert len({d.part for d in draws}) == 1
        assert len({d.at for d in draws}) > 2
    first = fb.recompose('death_brutality_shred', 0).getchannel('A').getbbox()
    spread = fb.recompose('death_brutality_shred', 5).getchannel('A').getbbox()
    last = fb.recompose('death_brutality_shred', 29).getchannel('A').getbbox()
    assert spread[2]-spread[0] > first[2]-first[0] + 20
    assert last[3]-last[1] < 16
    assert last[3] <= 113
    assert fb.recompose('death_brutality_shred', 29).tobytes() == fb.recompose('death_brutality_shred', 28).tobytes()


def test_sand_fill_expands_and_settles():
    parcels = s._sand_parcels()
    assert len(parcels) == 272
    assert any(p.front for p in parcels) and any(not p.front for p in parcels)
    assert any(p.radius > 2.5 for p in parcels)
    assert any(p.radius < 1.0 for p in parcels)
    starts = [s._sand_pose(p, 0.) for p in parcels]
    spread = [s._sand_pose(p, .24) for p in parcels]
    end = [s._sand_pose(p, 1.12) for p in parcels]
    width = lambda poses: max(p[0] for p in poses) - min(p[0] for p in poses)
    assert width(spread) > width(starts) + 35.
    for parcel, pose in zip(parcels, end):
        assert pose[1] == pytest.approx(parcel.floor)
        assert pose[-1] == pytest.approx(1.)
    assert end == [s._sand_pose(p, 1.16) for p in parcels]
    for step in range(30):
        for parcel in parcels:
            x, y, radius, stretch, angle, rest = s._sand_pose(parcel, step*.04)
            extent = radius*stretch*1.13
            assert 2. < x-extent < x+extent < 126.
            assert 2. < y-extent < y+extent < 126.
