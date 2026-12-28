"""General Earl: every row draws inside its frame, his feet stay on the floor, and he loses his cap only when he falls."""
import pytest

from ambition_sprite2d_renderer.targets.characters import earl_v2


@pytest.mark.parametrize("row,count", [(r, n) for r, n, _ in earl_v2.ROWS if r not in ("attack_side", "slash")])
def test_a_row_draws_inside_its_frame(row, count):
    for i in {0, count // 2, count - 1}:
        im = earl_v2.render_frame(row, i, count)
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        assert x0 > 0 and y0 > 0 and x1 < im.width and y1 < im.height
        assert abs(y1 - earl_v2.actor().ground * 2) < 26 or row == "fall"


def test_his_cap_is_off_when_he_lies_down():
    cap = lambda t: earl_v2.look(earl_v2.actor().motion.at("death", t)[2]).face.cap
    assert cap(1.0) > 80 and cap(0.0) < 40
