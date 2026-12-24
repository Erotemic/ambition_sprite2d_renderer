"""A pattern finer than the logical frame must survive publication."""

from PIL import Image

from ambition_sprite2d_renderer.authoring import rigdoc
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, build_rig_flipbook
from ambition_sprite2d_renderer.authoring.texel_density import part_density


def test_close_view_keeps_stripes_and_the_same_pivot(tmp_path):
    stripe = Image.new("RGBA", (32, 32), "black")
    for x in range(0, 32, 2):
        stripe.paste("white", (x, 0, x+1, 32))

    def render(row, index, count):
        canvas = Image.new("RGBA", (96, 96))
        rigdoc.blit_rotated(canvas, stripe, (16, 16), (48, 48), 0)
        return rigdoc.downsampled_canvas(canvas, (24, 24))

    book = build_rig_flipbook(
        "sample", [("idle", 1, 100)], render, None, (12, 16), (24, 24),
        part_detail=part_density(body_px=8, world_height=8),
    )
    result = PartFlipbook.from_published(book.write(tmp_path)["ron"])
    draw = result.clips["idle"][1][0][0]
    part = result.part_image(draw.part)
    y = part.height // 2
    x = part.width // 2
    assert abs(part.getpixel((x, y))[0] - part.getpixel((x+1, y))[0]) > 200
    assert result.frame_size == (24, 24)
    assert draw.at == (0, -4)
    assert result.recompose("idle", 0).getpixel((12, 12))[0] in range(120, 136)


def test_catalog_sizes_parts_without_moving_the_body(tmp_path, monkeypatch):
    import json
    from ambition_sprite2d_renderer.authoring.sheet_build import build_sheet
    from ambition_sprite2d_renderer.authoring.part_flipbook import track_geometry
    from ambition_sprite2d_renderer.density_audit import measure

    monkeypatch.setenv("AMBITION_REPO_ROOT", str(tmp_path))
    monkeypatch.setenv("AMBITION_CONTENT_LIBRARY", "library.json")
    manifest = {"schema": "ambition.content_library.v1", "producers": {"sprites": {
        "character_catalogs": ["cast.ron", "demo.ron"]}}}
    (tmp_path / "library.json").write_text(json.dumps(manifest))
    stripe = Image.new("RGBA", (64, 128), "black")
    for x in range(0, 64, 2):
        stripe.paste("white", (x, 0, x + 1, 128))

    def render(row, index, count):
        canvas = Image.new("RGBA", (512, 512))
        rigdoc.blit_rotated(canvas, stripe, (32, 64), (256 + 4 * index, 256), 0, part_name="body")
        return rigdoc.downsampled_canvas(canvas, (128, 128))

    def build(name, standing):
        for path, height in (("cast", standing), ("demo", 2)):
            (tmp_path / f"{path}.ron").write_text(
                f'(characters: {{"actor": (manifest: "sprites/full/sample_spritesheet.ron", standing_height: Some({height}.0))}})')
        dest = tmp_path / name
        dest.mkdir()
        out = build_sheet("sample", [("idle", 4, 100)], render, dest,
                          frame_size=(128, 128), parts=True, auto_crop=False,
                          animation_key_map={"idle": "idle"})
        return out["ron"].read_text(), out["flipbook"]

    sheet, large = build("large", 28)
    other, small = build("small", 1)
    assert sheet == other
    import numpy as np
    def bounds(book):
        tracks = track_geometry(book)["idle"]
        tracks.update(book.track_geometry.get("idle", {}))
        return [(*point, *box) for point, box in tracks["body"]]
    np.testing.assert_allclose(bounds(large), bounds(small))
    assert large.parts[0].image.height > 50
    assert small.parts[0].image.height < 20
    for height, book in [(28, large), (2, small)]:
        def read(tier, kind):
            return sheet if kind == "spritesheet" else book.to_ron()
        assert .85 < measure(read, "sample", height)["full"] < 1.15


def test_large_foreground_keeps_medium_detail_without_upscaling():
    from ambition_sprite2d_renderer.targets.props._district_props import Piece, targets
    from ambition_sprite2d_renderer.quality import VARIANTS, List_, effective_scale

    small = Piece.foreground((0, 0, 32, 32), None)
    large = Piece.foreground((0, 0, 1568, 768), None)
    assert large.px < small.px
    specs = targets({"small": small, "large": large}, {})
    for variant in VARIANTS[:2]:
        for spec in specs.values():
            density = spec["texels_per_unit"]
            scale = effective_scale(List_([]), variant, density)
            assert density * scale == small.px * variant.nominal_scale
        assert effective_scale(List_([]), variant, 0.5) == 1


def _drawn_anew(count, side=16):
    """A continuous book in which each frame has a picture of its own."""
    def render(row, index, n):
        canvas = Image.new("RGBA", (3 * side, 3 * side))
        art = Image.new("RGBA", (3 * side - 12, 3 * side - 12), (40, 10 * index, 90, 255))
        rigdoc.blit_rotated(canvas, art, (0, 0), (6, 6), 0, part_name="leaf")
        return rigdoc.downsampled_canvas(canvas, (side, side))

    return lambda detail: build_rig_flipbook("sample", [("idle", count, 100)], render, None, (0, side), (side, side), part_detail=detail)


def test_a_body_drawn_anew_in_each_frame_keeps_the_logical_size():
    """Larger parts would be refused, and the sheet painted at this size."""
    from ambition_sprite2d_renderer.authoring.texel_density import size_parts

    draw = _drawn_anew(6)
    details = []

    def render(detail):
        details.append(detail)
        return draw(detail)

    logical = draw(1)
    kept = size_parts(logical, 8, 8, render, frame_texels=6 * 16 * 16)
    assert kept is logical and not details
    larger = size_parts(logical, 8, 8, render, frame_texels=10 ** 9)
    assert details == [part_density(8, 8)] and larger.tight_texels() > logical.tight_texels()


def test_the_check_paints_a_frame_only_for_a_draw_it_has_not_checked():
    from ambition_sprite2d_renderer.authoring.part_flipbook import PartDraw, replay_sample

    body, flash, faded = PartDraw(0, (0, 0), track="body"), PartDraw(1, (0, 0), track="flash"), PartDraw(0, (0, 0), track="body", opacity=0.5)
    seen = set()
    assert replay_sample([[body]] * 4, [False] * 4, seen) == [2]
    assert replay_sample([[body]] * 4, [False] * 4, seen) == []
    assert replay_sample([[flash], [body], [body]], [False] * 3, seen) == [0]
    assert replay_sample([[body], [body], [faded]], [False] * 3, seen) == [], "neither the middle nor the first is new"
    assert replay_sample([[body]] * 3, [False, True, False], seen) == [1], "ink on a frame that is only recorded"


def test_enlarged_foreground_keeps_the_samples_of_the_room():
    from ambition_sprite2d_renderer.quality import VARIANTS, List_, effective_scale
    from ambition_sprite2d_renderer.targets.props._district_props import Piece

    half = next(v for v in VARIANTS if v.nominal_scale == 0.5)
    piece = Piece.foreground((0, 0, 32, 32), None, enlarged=1.5)
    # The room draws one unit of the frame over 1.5 of its own units.
    assert piece.px * effective_scale(List_([]), half, piece.px) / 1.5 >= 2


def test_contour_stays_inside_the_silhouette_and_skips_the_frame_edge():
    import numpy as np
    from PIL import Image
    from ambition_sprite2d_renderer.targets.props._district_props import contour

    image = Image.new("RGBA", (60, 60))
    image.paste((200, 160, 90, 255), (20, 20, 40, 60))
    before, after = np.asarray(image), np.asarray(contour(image, 3.0))
    assert (before[..., 3] == after[..., 3]).all()
    luma = after[..., :3].sum(axis=2)
    assert luma[40, 20] < luma[40, 30] / 2, "the side has a line"
    assert luma[59, 30] == luma[40, 30], "the edge on the frame has none"


def test_near_scenery_keeps_its_samples_at_medium():
    import pytest
    from ambition_sprite2d_renderer.quality import VARIANTS, List_, effective_scale
    from ambition_sprite2d_renderer.targets.props._flat_scenery_art import flat_art
    from ambition_sprite2d_renderer.targets.props._incidental_prop_art import NEAR_DENSITY, targets

    art = {"near": flat_art((20, 20), None), "far": flat_art((20, 20), None)}
    specs = targets(art, near=["near"])
    half = next(v for v in VARIANTS if v.nominal_scale == 0.5)
    density = specs["near"]["texels_per_unit"]
    assert density * effective_scale(List_([]), half, density) == NEAR_DENSITY
    assert "texels_per_unit" not in specs["far"]
    with pytest.raises(ValueError):
        targets(art, near=["missing"])


def test_a_mask_that_knows_its_bounds_paints_the_same_pixels():
    import numpy as np
    from ambition_sprite2d_renderer.targets.props._town_kit import Canvas, Mask

    c = Canvas("bounds", 40, 30, ppu=3)
    disc = c.mask(lambda p: p.ellipse(12, 10, 5), blur=0.6)
    bar = c.mask(lambda p: p.line([(2, 12), (30, 8)], 3))
    both = disc * bar * 0.5
    assert isinstance(both, Mask) and both.box is not None
    plain = np.array(disc) * np.array(bar) * 0.5
    assert np.array_equal(np.array(both), plain)
    outside = np.ones(both.shape, bool)
    outside[both.box] = False
    assert not plain[outside].any()
    # A sum is not zero outside the bounds, so it does not keep them.
    assert getattr(disc + 1.0, "box", None) is None
