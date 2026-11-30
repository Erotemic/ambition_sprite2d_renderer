"""Replay's sparse search must have the same masks as the dense oracle."""
import numpy as np
import pytest
from PIL import Image
from ambition_sprite2d_renderer.authoring.part_flipbook import wrong_pixels


def dense_oracle(reference, candidate, threshold, radius, edge):
    def premultiply(im):
        a = np.asarray(im).astype(np.uint16)
        a[..., :3] = a[..., :3] * a[..., 3:4] // 255
        return a.astype(np.int16)
    a, b = premultiply(reference), premultiply(candidate)
    h, w = a.shape[:2]
    def unmatched(x, y):
        padded = np.pad(y, ((radius, radius), (radius, radius), (0, 0)))
        matched = np.zeros((h, w), bool)
        for oy in range(2 * radius + 1):
            for ox in range(2 * radius + 1):
                matched |= np.abs(x - padded[oy:oy+h, ox:ox+w]).max(axis=-1) <= threshold
        return ~matched
    drawn = (a[..., 3] > 0) | (b[..., 3] > 0)
    if edge:
        inner = np.zeros_like(drawn)
        inner[edge:-edge, edge:-edge] = True
        drawn &= inner
    return (unmatched(a, b) | unmatched(b, a)) & drawn, drawn


@pytest.mark.parametrize("radius", [0, 1, 2])
@pytest.mark.parametrize("threshold", [0, 35, 64, 255])
@pytest.mark.parametrize("edge", [0, 2])
def test_sparse_and_dense_replay_match_oracle(radius, threshold, edge):
    rng = np.random.default_rng(402)
    a = np.zeros((37, 45, 4), np.uint8)
    a[4:33, 3:40] = rng.integers(0, 256, (29, 37, 4), dtype=np.uint8)
    a[0, 0] = [255, 90, 0, 255]  # frame edge
    a[-1, -1] = [90, 255, 0, 127]
    sparse = a.copy()
    sparse[11:13, 14:17] = 255
    sparse[0, 0] = 0
    sparse[0, 1] = a[0, 0]
    dense = rng.integers(0, 256, a.shape, dtype=np.uint8)
    for b in (a, sparse, dense, np.zeros_like(a)):
        ref, candidate = Image.fromarray(a), Image.fromarray(b)
        want = dense_oracle(ref, candidate, threshold, radius, edge)
        got = wrong_pixels(ref, candidate, threshold, radius, edge)
        assert all(np.array_equal(x, y) for x, y in zip(want, got))
