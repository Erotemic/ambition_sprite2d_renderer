"""Old art takes the contour of the cartoon people by one line."""
from PIL import ImageColor

from ambition_sprite2d_renderer.authoring.common_draw import CARTOON, Canvas, cartoon, contour_stroke

INK = ImageColor.getrgb(CARTOON[1])


def test_each_dark_stroke_is_the_contour_when_no_ink_is_named():
    assert contour_stroke(CARTOON, "#40372a", 2.) == (CARTOON[1], 2.8)
    assert contour_stroke(CARTOON, "#c4a579", 2.) == ("#c4a579", 2.)
    assert contour_stroke(None, "#40372a", 2.) == ("#40372a", 2.)


def test_a_named_ink_leaves_dark_cloth_and_far_limbs_alone():
    contour = cartoon("#39332d", "#29303a")
    assert contour_stroke(contour, "#39332d", 1.)[0] == CARTOON[1]
    assert contour_stroke(contour, "#263e36", 6.) == ("#263e36", 6.)


def test_a_wide_stroke_under_a_limb_does_not_get_a_fat_line():
    assert contour_stroke(CARTOON, "#49312b", 30.)[1] == 31.


def test_a_canvas_draws_the_contour_once():
    canvas = Canvas((40, 40), 1)
    canvas.contour = CARTOON
    canvas.poly([(10, 10), (30, 10), (30, 30), (10, 30)], "#c4a579", "#40372a", 2.)
    column = [canvas.image.getpixel((x, 20))[:3] for x in range(40)]
    assert column[10] == INK and column[20] == ImageColor.getrgb("#c4a579")
    assert sum(v == INK for v in column) <= 8
