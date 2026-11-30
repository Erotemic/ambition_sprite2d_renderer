"""The room is a collection of editable props, not a baked background."""
from ambition_sprite2d_renderer.targets.props import evil_hamlet_props as art
from ambition_sprite2d_renderer.targets.props._district_props import draw, frame_size


def test_modular_hamlet_has_independent_registered_targets():
    assert len(art.MODULAR_PIECES) == 26
    assert set(art.WEST_NAMES).isdisjoint(art.EAST_NAMES)
    assert (*art.WEST_NAMES, *art.EAST_NAMES) == tuple(art.MODULAR_PIECES)
    for name, piece in art.MODULAR_PIECES.items():
        assert name in art.TARGETS
        image = draw(name, piece, art.PAL)
        assert image.size == frame_size(piece)
        assert image.getchannel("A").getbbox() is not None
    assert frame_size(art.PIECES["hamlet_west"]) == (1932, 608)
    assert frame_size(art.PIECES["hamlet_east"]) == (2480, 512)


def test_each_traversable_structure_preserves_its_support_height():
    supports = {
        "hamlet_flour_bin": (544, 624, 608),
        "hamlet_flour_rack": (608, 704, 544),
        "hamlet_bakery_loft": (688, 928, 496),
        "hamlet_west_landing": (928, 1056, 496),
        "hamlet_east_landing": (1152, 1264, 528),
        "hamlet_crier_platform": (1264, 1424, 592),
    }
    for name, (x0, x1, y) in supports.items():
        piece = art.MODULAR_PIECES[name]
        assert piece.frame[1] == y
        im = draw(name, piece, art.PAL)
        alpha = im.getchannel("A")
        left = int((x0 - piece.frame[0]) * piece.px)
        right = int((x1 - piece.frame[0]) * piece.px)
        assert alpha.crop((left, 0, right, 1)).getextrema()[0] == 255


def test_future_moving_components_are_separate_from_fixed_supports():
    for moving, fixed in [
        ("hamlet_curfew_bell", "hamlet_bell_support"),
        ("hamlet_well_bucket", "hamlet_well"),
        ("hamlet_bakery_door", "hamlet_bakery"),
        ("hamlet_closed_door", "hamlet_closed_cottage"),
    ]:
        a, b = art.MODULAR_PIECES[moving], art.MODULAR_PIECES[fixed]
        assert a.frame != b.frame
        ax, ay, ax1, ay1 = a.frame
        bx, by, bx1, by1 = b.frame
        assert max(ax, bx) < min(ax1, bx1)
        assert max(ay, by) < min(ay1, by1)
