"""Invariants of the experimental mesh paint path, not art snapshots."""
from collections import Counter

import numpy as np
import pytest
from PIL import Image, ImageDraw

from ambition_sprite2d_renderer.experiments.mallory_mesh import geometry as g
from ambition_sprite2d_renderer.experiments.mallory_mesh import mallory
from ambition_sprite2d_renderer.experiments.mallory_mesh.head import make_head
from ambition_sprite2d_renderer.targets._authority_insignia import CONTOURS


def area(points):
    p = np.asarray(points)
    return abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1)
                      - p[:, 1] * np.roll(p[:, 0], -1))) / 2


@pytest.mark.parametrize('contour', CONTOURS)
def test_concave_seal_triangulation_preserves_area_and_perimeter(contour):
    triangles = g.triangulate_contour(contour)
    assert len(triangles) == len(contour) - 2
    p = np.asarray(contour)
    assert sum(area(p[list(t)]) for t in triangles) == pytest.approx(area(p))
    edges = Counter(tuple(sorted((a,b))) for t in triangles
                    for a,b in zip(t, t[1:] + t[:1]))
    perimeter = {tuple(sorted((i, (i+1) % len(p)))) for i in range(len(p))}
    assert {e for e,n in edges.items() if n == 1} == perimeter
    assert all(n <= 2 for n in edges.values())
    # Both winding orders are valid inputs.
    assert sum(area(p[::-1][list(t)]) for t in g.triangulate_contour(p[::-1])) == pytest.approx(area(p))


def test_emblem_is_a_projection_of_shared_contours():
    meshes = []
    center = np.array([1., 2., 3.])
    right, down = np.array([0.,0.,1.]), np.array([0.,1.,0.])
    mallory.insignia(meshes, center, right, down, .2)
    assert len(meshes) == len(CONTOURS)
    for (mesh, _), contour in zip(meshes, CONTOURS):
        expected = center + .2 * (np.asarray(contour)[:, :1]*right
                                  + np.asarray(contour)[:, 1:]*down)
        np.testing.assert_allclose(mesh.vertices, expected)


@pytest.mark.parametrize('radius', [0,1,3,8])
def test_joined_outline_matches_reference_dilation(radius):
    body = Image.new('RGBA',(29,31))
    draw = ImageDraw.Draw(body)
    draw.rectangle((0,8,15,19),fill=(200,100,50,255))
    draw.ellipse((11,3,27,25),fill=(50,100,200,255))
    result = g.joined_outline(body,radius,(34,22,48))
    # Independent, deliberately simple reference, including radius zero.
    # Pillow's rank filter in this environment crashes on a 1x1 kernel.
    src = np.asarray(body.getchannel('A'))
    expected = np.zeros_like(src)
    for y,x in np.ndindex(src.shape):
        expected[y,x] = src[max(0,y-radius):y+radius+1,
                            max(0,x-radius):x+radius+1].max()
    np.testing.assert_array_equal(result.getchannel('A'),expected)
    mask = np.asarray(body)[...,3] == 255
    np.testing.assert_array_equal(np.asarray(result)[mask],np.asarray(body)[mask])


def test_subdivided_head_closed_connected_surface():
    mesh = make_head()
    edges = Counter(tuple(sorted((a,b))) for f in mesh.faces
                    for a,b in zip(f,f[1:]+f[:1]))
    assert set(edges.values()) == {2}
    assert np.isfinite(mesh.vertices).all()
    neighbors = [[] for _ in mesh.vertices]
    for a,b in edges:
        neighbors[a].append(b); neighbors[b].append(a)
    seen, pending = {0}, [0]
    while pending:
        for j in neighbors[pending.pop()]:
            if j not in seen:
                seen.add(j); pending.append(j)
    assert len(seen) == len(mesh.vertices)


def test_depth_raster_selects_visible_surface():
    verts = np.array([[-.25,.20,.0],[.25,.20,.0],[.25,.70,.0],[-.25,.70,.0]])
    face = ((0,1,2,3),)
    back = g.Mesh(verts,face)
    front = g.Mesh(verts+[0,0,.1],face)
    mask, _, positions, materials, *_ = g.raster([(front,1),(back,0)],0,size=64,ss=1)
    assert mask.any()
    assert np.all(materials == 1)
    np.testing.assert_allclose(positions[:,2],.1,atol=1e-6)


def test_glasses_surface_points_resolve():
    head = mallory.head_scene(glasses=False)[0][0]
    surface = mallory.Surface(head)
    points = surface.path([(.06,.439),(.09,.432),(.226,.436),(.253,.451)])
    assert np.isfinite(points).all()
    assert np.all(points[:,2] > 0)


@pytest.mark.parametrize('make', [mallory.hair, mallory.hair_tail,
                                 mallory.swept_forelock,
                                 lambda: mallory.temple_lock(-1),
                                 lambda: mallory.temple_lock(1)])
def test_polished_hair_closed_meshes(make):
    mesh = make()
    edges = Counter(tuple(sorted((a, b))) for face in mesh.faces
                    for a, b in zip(face, face[1:] + face[:1]))
    assert set(edges.values()) == {2}
    assert np.isfinite(mesh.vertices).all()
    assert np.all(np.linalg.norm(np.cross(
        mesh.vertices[g.triangles(mesh)[:, 1]] - mesh.vertices[g.triangles(mesh)[:, 0]],
        mesh.vertices[g.triangles(mesh)[:, 2]] - mesh.vertices[g.triangles(mesh)[:, 0]],
    ), axis=1) > 1e-12)


def test_polished_lens_rims_attached_to_head():
    surface = mallory.Surface(mallory.head_scene(glasses=False)[0][0])
    for side in (-1, 1):
        pts = surface.path([(side*x, y) for x, y in mallory.GLASSES_RIM])
        assert np.isfinite(pts).all()
        assert np.all(pts[:, 2] > 0)


@pytest.mark.parametrize('yaw', [0, 45, 90, 135, 180, -45])
def test_polished_full_scene_fits_frame(yaw):
    meshes = mallory.head_scene() + mallory.uniform_full()
    assert all(np.isfinite(mesh.vertices).all() and 0 <= mat < len(mallory.PAL)
               for mesh, mat in meshes)
    image = mallory.render(meshes, yaw, size=128, ss=1, full=True)
    box = image.getchannel('A').getbbox()
    assert box is not None
    assert 0 < box[0] < box[2] < image.width
    assert 0 < box[1] < box[3] < image.height
