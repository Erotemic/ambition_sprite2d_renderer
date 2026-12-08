"""Tests for the alpha-trim + shelf atlas packer (authoring/packer.py)."""
from PIL import Image, ImageDraw

from ambition_sprite2d_renderer.authoring.packer import FrameInput, pack_frames


def _blob(w, h, cx, cy, r, col=(60, 130, 200, 255)):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    return im


def test_trim_and_pack_is_lossless_and_reclaims_space():
    frames = [
        FrameInput(key=("a", i), image=_blob(384, 529, 192 + i, 264, 28), logical_size=(384, 529))
        for i in range(8)
    ]
    res = pack_frames(frames, max_dim=4096, padding=2, trim=True)
    # All frames placed, every placement carries trim geometry.
    assert set(res.placements) == {("a", i) for i in range(8)}
    # Packed area is a fraction of the logical area (frames are ~99% transparent).
    logical = 384 * 529 * 8
    packed = sum(p.size[0] * p.size[1] for p in res.pages)
    assert packed < logical * 0.3, (packed, logical)
    # Reconstructing each frame from its page + offset reproduces the source
    # (pack_frames asserts this internally; re-check here for documentation).
    for fr in frames:
        p = res.placements[fr.key]
        recon = Image.new("RGBA", (p.src_w, p.src_h), (0, 0, 0, 0))
        sub = res.pages[p.page].crop((p.x, p.y, p.x + p.w, p.y + p.h))
        recon.alpha_composite(sub, (p.off_x, p.off_y))
        assert recon.tobytes() == fr.image.tobytes()


def test_cross_target_frames_share_pages():
    frames = []
    for t, (w, h) in enumerate([(384, 529), (128, 95)]):
        for i in range(4):
            frames.append(FrameInput(key=(t, i), image=_blob(w, h, w // 2, h // 2, 20), logical_size=(w, h)))
    res = pack_frames(frames, max_dim=4096, padding=1, trim=True)
    pages_t0 = {res.placements[(0, i)].page for i in range(4)}
    pages_t1 = {res.placements[(1, i)].page for i in range(4)}
    assert pages_t0 & pages_t1, "different targets should be able to share a page"


def test_identical_pixels_share_storage_with_independent_frame_geometry():
    frames = [
        FrameInput("short", _blob(32, 32, 10, 15, 4), (32, 32)),
        FrameInput("tall", _blob(32, 64, 22, 45, 4), (32, 64)),
        FrameInput("red", _blob(32, 32, 10, 15, 4, (240, 20, 40, 255)), (32, 32)),
    ]
    result = pack_frames(frames)
    short, tall, red = (result.placements[frame.key] for frame in frames)
    assert (short.page, short.x, short.y) == (tall.page, tall.x, tall.y)
    assert (short.page, short.x, short.y) != (red.page, red.x, red.y)
    assert (short.src_w, short.src_h, short.off_x, short.off_y) == (32, 32, 6, 11)
    assert (tall.src_w, tall.src_h, tall.off_x, tall.off_y) == (32, 64, 18, 41)


def test_multipage_when_capped_small():
    frames = [
        FrameInput(
            key=i,
            image=_blob(200, 200, 100, 100, 90, (60 + i, 130, 200, 255)),
            logical_size=(200, 200),
        )
        for i in range(6)
    ]
    # Cap so only ~2 trimmed (~182px) rects fit per row/page → forces multiple pages.
    res = pack_frames(frames, max_dim=256, padding=1, trim=True)
    assert len(res.pages) > 1
    for p in res.pages:
        assert p.size[0] <= 256 and p.size[1] <= 256


def test_fully_transparent_frame_is_handled():
    frames = [FrameInput(key=0, image=Image.new("RGBA", (128, 128), (0, 0, 0, 0)), logical_size=(128, 128))]
    res = pack_frames(frames, max_dim=512, trim=True)
    p = res.placements[0]
    # Empty frame collapses to a 1x1 placeholder at the origin; reconstruction
    # is still a fully transparent logical frame.
    assert (p.w, p.h) == (1, 1)
    assert (p.src_w, p.src_h) == (128, 128)


def test_untrimmed_passthrough_keeps_full_frames():
    frames = [FrameInput(key=i, image=_blob(64, 64, 32, 32, 20), logical_size=(64, 64)) for i in range(3)]
    res = pack_frames(frames, max_dim=512, padding=0, trim=False)
    for fr in frames:
        p = res.placements[fr.key]
        assert (p.w, p.h) == (64, 64)
        assert (p.off_x, p.off_y) == (0, 0)


def test_near_square_search_reuses_first_success(monkeypatch):
    import ambition_sprite2d_renderer.authoring.rectangle_layout as packer_mod

    calls = []

    def fake_pack(sizes, *, side, bin_count):
        calls.append((side, bin_count))
        if bin_count == 1 and side < 320:
            return []
        return [(0, i * 10, 0, w, h, i) for i, (w, h) in enumerate(sizes)]

    monkeypatch.setattr(packer_mod, "_pack_rects_once", fake_pack)
    side, rects = packer_mod._pack_near_square(
        [(100, 100)] * 4,
        page_cap=512,
        target_fill=0.95,
        alignment=64,
    )

    assert side == 320
    assert len(rects) == 4
    # The successful trial is returned directly; there is no duplicate final pack.
    assert calls == [(256, 1), (320, 1)]


def test_near_square_skips_impossible_single_page_trial(monkeypatch):
    import ambition_sprite2d_renderer.authoring.rectangle_layout as packer_mod

    calls = []

    def fake_pack(sizes, *, side, bin_count):
        calls.append((side, bin_count))
        return [(i, 0, 0, w, h, i) for i, (w, h) in enumerate(sizes)]

    monkeypatch.setattr(packer_mod, "_pack_rects_once", fake_pack)
    side, rects = packer_mod._pack_near_square(
        [(200, 200), (200, 200)],
        page_cap=256,
    )

    assert side == 256
    assert len(rects) == 2
    assert calls == [(256, float("inf"))]


def test_normal_pack_path_does_not_use_legacy_maxrects(monkeypatch):
    import ambition_sprite2d_renderer.authoring.packer as packer_mod

    monkeypatch.setattr(
        packer_mod,
        "_maxrects",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("legacy MaxRects used")),
    )
    frames = [
        FrameInput(key=i, image=_blob(96, 96, 48, 48, 18), logical_size=(96, 96))
        for i in range(40)
    ]
    result = packer_mod.pack_frames(frames, max_dim=512, page_size=512, padding=1, trim=True)

    assert len(result.placements) == len(frames)


def test_shelf_packer_is_deterministic_and_non_overlapping():
    import ambition_sprite2d_renderer.authoring.packer as packer_mod

    sizes = [(90, 40), (70, 60), (55, 55), (40, 80), (25, 25), (80, 30)]
    first = packer_mod._pack_rects_once(sizes, side=160, bin_count=float("inf"))
    second = packer_mod._pack_rects_once(sizes, side=160, bin_count=float("inf"))
    assert first == second
    assert len(first) == len(sizes)

    by_page = {}
    for page, x, y, w, h, rid in first:
        assert 0 <= x and x + w <= 160
        assert 0 <= y and y + h <= 160
        for ox, oy, ow, oh, _orid in by_page.setdefault(page, []):
            assert x + w <= ox or ox + ow <= x or y + h <= oy or oy + oh <= y
        by_page[page].append((x, y, w, h, rid))


def test_linear_sampling_keeps_coverage_and_each_frames_own_edge_colour():
    images = []
    for colour in ((240, 20, 40), (20, 180, 240)):
        image = Image.new("RGBA", (6, 6))
        for y, alpha in enumerate((32, 128, 255, 192), start=1):
            for x in range(1, 5):
                image.putpixel((x, y), (*colour, alpha))
        images.append(image)
    packed = pack_frames([
        FrameInput(key=i, image=image, logical_size=image.size)
        for i, image in enumerate(images)
    ], trim=False)
    for i, source in enumerate(images):
        p = packed.placements[i]
        page = packed.pages[p.page]
        region = page.crop((p.x, p.y, p.x + p.w, p.y + p.h))
        assert region.getchannel("A").tobytes() == source.getchannel("A").tobytes()
        for y in range(source.height):
            for x in range(source.width):
                pixel = source.getpixel((x, y))
                if pixel[3]:
                    assert region.getpixel((x, y)) == pixel
        # The cut's transparent neighbour has this frame's colour, not black
        # or the colour of the next packed frame.
        assert region.getpixel((0, 2)) == (*source.getpixel((1, 2))[:3], 0)


def test_offline_search_improves_shelf_stress_and_preserves_orientation(tmp_path):
    from ambition_sprite2d_renderer.authoring.layout_search import LayoutSearch
    from ambition_sprite2d_renderer.authoring.rectangle_layout import layout_cost, validate_layout

    sizes = [(50, 100), (50, 60), (50, 40)]
    seed = LayoutSearch(tmp_path, trials=0)
    baseline = seed.solve(sizes, page_cap=100)
    assert seed.reports[-1].trials_run == 0
    search = LayoutSearch(tmp_path, trials=12)
    improved = search.solve(sizes, page_cap=100)
    validate_layout(sizes, improved, page_cap=100)
    assert search.reports[-1].cache_hit
    assert layout_cost(improved)[0] < layout_cost(baseline)[0]
    assert layout_cost(improved)[1] <= layout_cost(baseline)[1]
    # A later cache-only pack retains the improvement without more trials.
    reuse = LayoutSearch(tmp_path, trials=0)
    assert reuse.solve(sizes, page_cap=100) == improved
    assert reuse.reports[-1].trials_run == 0
    assert reuse.reports[-1].cache_hit


def test_offline_search_is_deterministic_when_resumed(tmp_path):
    from ambition_sprite2d_renderer.authoring.layout_search import LayoutSearch
    from ambition_sprite2d_renderer.authoring.rectangle_layout import layout_cost, validate_layout

    sizes = [(90, 40), (70, 60), (55, 55), (40, 80), (25, 25), (80, 30)]
    seed = LayoutSearch(tmp_path / "resume", trials=2)
    before = seed.solve(sizes, page_cap=160)
    resumed = LayoutSearch(tmp_path / "resume", trials=20)
    after = resumed.solve(sizes, page_cap=160)
    fresh = LayoutSearch(tmp_path / "fresh", trials=20).solve(sizes, page_cap=160)
    assert after == fresh
    assert all(a <= b for a, b in zip(layout_cost(after), layout_cost(before)))
    validate_layout(sizes, after, page_cap=160)
    assert resumed.reports[-1].trials_done <= 20


def test_invalid_cached_layout_is_not_used(tmp_path):
    import json
    import pytest
    from ambition_sprite2d_renderer.authoring.layout_search import LayoutSearch

    sizes = [(20, 20), (20, 20)]
    search = LayoutSearch(tmp_path)
    baseline = search.solve(sizes, page_cap=128)
    path = next(tmp_path.glob("*.json"))
    record = json.loads(path.read_text())
    record["rects"][1][1:3] = record["rects"][0][1:3]
    path.write_text(json.dumps(record))
    with pytest.warns(RuntimeWarning, match="overlapping rectangles"):
        assert search.solve(sizes, page_cap=128) == baseline
    assert not search.reports[-1].cache_hit


def test_cached_layout_reused_for_new_pixels_and_offsets(tmp_path):
    from ambition_sprite2d_renderer.authoring.layout_search import LayoutSearch

    def frames(colour, delta):
        return [FrameInput(i, _blob(100, 100, 40 + delta, 40, 10 + i, colour), (100, 100))
                for i in range(3)]

    search = LayoutSearch(tmp_path, trials=4)
    first = pack_frames(frames((30, 40, 50, 255), 0), layout_search=search)
    reuse = LayoutSearch(tmp_path)
    inputs = frames((200, 30, 50, 255), 5)
    second = pack_frames(inputs, layout_search=reuse)
    assert reuse.reports[-1].cache_hit and reuse.reports[-1].trials_run == 0
    for frame in inputs:
        a, b = first.placements[frame.key], second.placements[frame.key]
        assert (a.page, a.x, a.y, a.w, a.h) == (b.page, b.x, b.y, b.w, b.h)
        assert b.off_x == a.off_x + 5
        image = Image.new("RGBA", frame.logical_size)
        image.alpha_composite(second.pages[b.page].crop((b.x, b.y, b.x + b.w, b.y + b.h)), (b.off_x, b.off_y))
        assert image.tobytes() == frame.image.tobytes()


def test_offline_search_stops_at_area_and_page_lower_bounds(tmp_path):
    from ambition_sprite2d_renderer.authoring.layout_search import LayoutSearch

    search = LayoutSearch(tmp_path, trials=100)
    search.solve([(100, 100)], page_cap=100)
    report = search.reports[-1]
    assert report.best == report.baseline == (10000, 1)
    assert report.trials_run == 0


def test_geometry_only_resume_does_not_need_images(tmp_path, capsys):
    from ambition_sprite2d_renderer.authoring.layout_search import LayoutSearch, main
    from ambition_sprite2d_renderer.authoring.rectangle_layout import layout_cost

    sizes = [(50, 100), (50, 60), (50, 40)]
    baseline = LayoutSearch(tmp_path).solve(sizes, page_cap=100)
    assert main(["--cache-dir", str(tmp_path), "--trials", "12", "--max-pools", "1"]) == 0
    assert "Extended 1 of 1 eligible pools" in capsys.readouterr().out
    improved = LayoutSearch(tmp_path).solve(sizes, page_cap=100)
    assert layout_cost(improved)[0] < layout_cost(baseline)[0]
