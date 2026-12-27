"""A door that is a prop opens, and a door cut from a wall leaves a doorway."""

from __future__ import annotations

import numpy as np

from ambition_sprite2d_renderer.targets.props._district_props import DoorLeaf, Piece, draw, split_door
from ambition_sprite2d_renderer.targets.props._door_leaf import OPENING_FRAMES, opening


def _wall(c, _k):
    c.put(c.mask(lambda pen: pen.rect(0, 0, 200, 160)), (220, 210, 190))
    c.put(c.mask(lambda pen: pen.rect(80, 60, 130, 160)), (160, 60, 50))


def _split():
    pieces = {"wall": Piece((0, 0, 200, 160), _wall)}
    whole = pieces["wall"]
    split_door(pieces, "wall", "door", (DoorLeaf((80, 60, 130, 160)),))
    return whole, pieces


def _pixels(image):
    return np.asarray(image.convert("RGBA"), dtype=int)


def test_a_split_door_covers_its_doorway_with_the_same_picture():
    whole, pieces = _split()
    painted = _pixels(draw("wall", whole, {}))
    together, door = draw("wall", pieces["wall"], {}).convert("RGBA"), draw("door", pieces["door"], {}).convert("RGBA")
    px, (x, y, *_rest) = whole.px, pieces["door"].frame
    assert _pixels(together)[round(110 * px), round(105 * px), :3].max() < 40, "the wall shows a dark doorway"
    together.alpha_composite(door, (round(x * px), round(y * px)))
    assert np.abs(_pixels(together) - painted).max() <= 1


def test_the_row_starts_closed_and_ends_open():
    _whole, pieces = _split()
    piece = pieces["door"]
    closed = draw("door", piece, {})
    frames = opening(closed, piece.leaves, piece.px, piece.frame[:2])
    assert len(frames) == OPENING_FRAMES
    assert np.abs(_pixels(frames[0]) - _pixels(closed)).max() <= 1
    x, y = (round((v - o) * piece.px) for v, o in zip((118, 90), piece.frame))
    assert _pixels(frames[-1])[y, x, :3].sum() < _pixels(closed)[y, x, :3].sum()
