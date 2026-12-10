"""Geometric invariants of the experimental Eve study, not art snapshots."""
from collections import Counter

import numpy as np
import pytest

from ambition_sprite2d_renderer.experiments.mallory_mesh import eve


def test_eve_head_is_closed_and_connected():
    mesh = eve.make_head()
    edges = Counter(tuple(sorted((a, b))) for f in mesh.faces
                    for a, b in zip(f, f[1:] + f[:1]))
    assert set(edges.values()) == {2}
    neighbors = [[] for _ in mesh.vertices]
    for a, b in edges:
        neighbors[a].append(b)
        neighbors[b].append(a)
    seen, pending = {0}, [0]
    while pending:
        for j in neighbors[pending.pop()]:
            if j not in seen:
                seen.add(j)
                pending.append(j)
    assert len(seen) == len(mesh.vertices)
    assert np.isfinite(mesh.vertices).all()


@pytest.mark.parametrize('mood', eve.MOODS)
def test_ink_paths_resolve_on_eve_surface(mood):
    surface = eve.Surface(eve.make_head())
    tex, marks = eve.face(mood, 128)
    assert tex.shape == (128, 128, 4)
    for points, _, width in marks:
        assert width > 0
        p = surface.path(points)
        assert np.isfinite(p).all()
        assert np.all(p[:, 2] > -1), (mood, points)


@pytest.mark.parametrize('book', [False, True])
def test_scene_materials_and_indices(book):
    for m, mat in eve.head_scene() + eve.body_scene(book=book):
        assert 0 <= mat < len(eve.PAL)
        assert np.isfinite(m.vertices).all()
        assert all(0 <= i < len(m.vertices) for f in m.faces for i in f)


def test_head_preview_has_clear_frame_margin():
    im = eve.render(eve.head_scene(), 45, mode='head', size=96, ss=1)
    x0, y0, x1, y1 = im.getbbox()
    assert 0 < x0 < x1 < im.width
    assert 0 < y0 < y1 < im.height
