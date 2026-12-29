"""Peyote Lean's sheet asks for the frames that the motion library has."""

from ambition_sprite2d_renderer.targets.characters import peyote_lean


def test_each_row_has_a_pose_for_its_first_and_last_frame():
    for row, count, _ms in peyote_lean.ROWS:
        for index in (0, count - 1):
            assert peyote_lean.render_frame(row, index, count).getbbox(), row
