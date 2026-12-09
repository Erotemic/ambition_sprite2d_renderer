"""A draw that a later opaque draw of the same raster at the same transform
paints over is not published: the supersampled paint shows only the repeat,
and replaying both draws the resampled edge twice (`math_show_car` head-on,
its rear wheels behind its front ones, 2026-12-09)."""

from ambition_sprite2d_renderer.authoring.part_flipbook import PartDraw, _without_hidden_repeats


def _tracks(draws):
    return [d.track for d in draws]


def test_a_draw_repeated_later_at_its_place_is_hidden():
    rear = PartDraw(3, (10.0, 4.0), track="rear_tire")
    body = PartDraw(5, (0.0, 0.0), track="body")
    front = PartDraw(3, (10.0, 4.0), track="front_tire")
    assert _tracks(_without_hidden_repeats([rear, body, front], {0, 1, 2}, {})) == ["body", "front_tire"]


def test_a_repeat_elsewhere_or_see_through_hides_nothing():
    rear = PartDraw(3, (10.0, 4.0), track="rear_tire")
    beside = PartDraw(3, (10.5, 4.0), track="front_tire")
    faded = PartDraw(3, (10.0, 4.0), track="front_tire", opacity=0.5)
    turned = PartDraw(3, (10.0, 4.0), 0.1, track="front_tire")
    for later in (beside, faded, turned):
        assert _tracks(_without_hidden_repeats([rear, later], {0, 1}, {})) == ["rear_tire", "front_tire"]


def test_a_hidden_repeat_stays_while_a_kept_draw_hangs_from_it():
    rear = PartDraw(3, (10.0, 4.0), track="rear_tire")
    rear_hub = PartDraw(4, (10.0, 4.0), track="rear_hub")
    front = PartDraw(3, (10.0, 4.0), track="front_tire")
    parents = {"rear_hub": "rear_tire"}
    kept = _without_hidden_repeats([rear, rear_hub, front], {0, 1, 2}, parents)
    assert _tracks(kept) == ["rear_tire", "rear_hub", "front_tire"]


def test_a_snapped_repeat_is_painted_twice_and_kept():
    rear = PartDraw(3, (10.0, 4.0), track="rear_tire")
    front = PartDraw(3, (10.0, 4.0), track="front_tire")
    assert _tracks(_without_hidden_repeats([rear, front], set(), {})) == ["rear_tire", "front_tire"]
