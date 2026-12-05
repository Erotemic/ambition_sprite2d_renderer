"""Mary-O's cartoon material survives the existing solid-disk spin."""
import numpy as np

from ambition_sprite2d_renderer.targets.props import (
    _spinning_coin_art as coin,
    super_mary_o_props as art,
)


def test_cartoon_stamp_and_outline_survive_the_turn():
    frames = [art._coin_frame("spin", i, 6) for i in range(6)]

    def count_color(frame, color):
        pixels = np.asarray(frame)
        return np.count_nonzero(
            np.all(pixels[..., :3] == color, axis=-1)
            & (pixels[..., 3] == 255)
        )

    for i, frame in enumerate(frames):
        assert count_color(frame, coin.INK) > 0
        if i == 3:
            # At 90 degrees only the colored solid edge is visible.
            assert count_color(frame, coin.STAMP) == 0
            assert count_color(frame, coin.EDGE) > 0
        else:
            assert count_color(frame, coin.STAMP) > 0
            assert count_color(frame, coin.FIELD) > 0


def test_face_remains_upright_on_the_other_side():
    # Both faces are the same artwork, not a mirrored numeral.
    frames = [art._coin_frame("spin", i, 6) for i in (1, 5)]
    for i, frame in zip((1, 5), frames):
        pixels = np.asarray(frame)
        stamp = np.all(pixels[..., :3] == coin.STAMP, axis=-1)
        stamp &= pixels[..., 3] == 255
        # The sloping head of the 1 extends farther left of its stem.
        # Compare on the upper half, relative to the projected face center.
        face_center = 48 + (-1 if i == 1 else 1) * 5.5 / 4
        upper = np.where(stamp[:48])[1] + .5
        assert upper.min() < face_center - 2.5
        assert upper.max() < face_center + 3.0
