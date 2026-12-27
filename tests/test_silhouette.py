"""The dark line round a figure: behind all its parts, never on an effect."""

from PIL import Image, ImageDraw

from ambition_sprite2d_renderer.authoring import silhouette
from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PLACEMENT_CONTINUOUS, PLACEMENT_SNAPPED, PartDraw, PartFlipbook, PartRaster)


def block(name, size, colour):
    return PartRaster(name, Image.new("RGBA", size, colour), (size[0] / 2, size[1] / 2))


def book(frames, placement=PLACEMENT_SNAPPED):
    parts = [block("torso", (20, 30), (200, 40, 40, 255)), block("arm", (10, 24), (40, 200, 40, 255)),
             block("glow", (30, 30), (255, 255, 255, 60)), block("spark", (8, 8), (255, 255, 0, 255))]
    return PartFlipbook("figure", (80, 80), (40, 40), parts, {"idle": (0.1, frames)}, placement=placement)


def figure():
    return [PartDraw(3, (0, -30), track="overlay:fx_behind"), PartDraw(0, (0, 0), track="torso"),
            PartDraw(1, (6, 0), track="arm"), PartDraw(2, (0, 0), track="glow"), PartDraw(3, (24, 24), track="spark")]


STYLE = silhouette.Silhouette(units=2, bare=("overlay:*", "spark"))


def test_every_edge_is_behind_the_body_and_in_front_of_what_was_behind_it():
    made = book([figure()])
    silhouette.add(made, STYLE, 2.0)
    assert [d.track for d in made.clips["idle"][1][0]] == [
        "overlay:fx_behind", "torso_edge", "arm_edge", "torso", "arm", "glow", "spark"]


def test_the_line_is_round_the_figure_only():
    for placement in (PLACEMENT_SNAPPED, PLACEMENT_CONTINUOUS):
        before, after = book([figure()], placement), book([figure()], placement)
        silhouette.add(after, STYLE, 2.0)
        old, new = before.recompose("idle", 0), after.recompose("idle", 0)
        ink = STYLE.ink
        # Outside the torso, for the whole width of 4 pixels, and no further.
        assert max(abs(a - b) for a, b in zip(new.getpixel((34, 57)), ink)) < 24, placement
        assert new.getpixel((34, 62))[3] == old.getpixel((34, 62))[3], placement
        # Where the arm is over the torso the art is as it was.
        for x in range(33, 49):
            assert new.getpixel((x, 40)) == old.getpixel((x, 40)), (placement, x)


def test_an_edge_moves_with_its_part():
    made = book([figure()])
    made.track_parents = {"arm": "torso"}
    made.clips["idle"][1][0][2].rotation = 0.5
    made.pose_tracks = frozenset({"arm"})
    silhouette.add(made, STYLE, 2.0)
    draws = {d.track: d for d in made.clips["idle"][1][0]}
    assert (draws["arm_edge"].at, draws["arm_edge"].rotation) == (draws["arm"].at, 0.5)
    assert made.track_parents["arm_edge"] == "torso" and "arm_edge" in made.pose_tracks


def test_a_figure_that_is_one_picture_costs_no_draw():
    made = book([[PartDraw(0, (0, 0), track="overlay:composited")]])
    silhouette.add(made, silhouette.Silhouette(units=2), 2.0)
    assert len(made.clips["idle"][1][0]) == 1 and len(made.parts) == 4
    assert made.recompose("idle", 0).getbbox()[0] < 30


def test_the_line_has_one_width_on_a_slope():
    image = Image.new("L", (80, 80), 0)
    ImageDraw.Draw(image).ellipse((20, 20, 59, 59), fill=255)
    alpha, pad = silhouette.grown(image, 5.0)
    centre = pad + 39.5
    for dx, dy in ((1, 0), (0.7071, 0.7071), (0.9239, 0.3827)):
        reach = max(r for r in range(40) if alpha.getpixel((round(centre + r * dx), round(centre + r * dy))) > 127)
        assert 23 <= reach <= 26, (dx, dy, reach)
