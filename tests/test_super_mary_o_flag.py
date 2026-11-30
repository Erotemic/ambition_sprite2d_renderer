"""Fixed-canvas flag art, attachment and fabric deformation contracts."""
import math

from ambition_sprite2d_renderer.targets.props import super_mary_o_construction as art


def test_flagpole_has_identical_rgba_stack_seams():
    shaft = art._pole_body_frame("idle", 0, 1)
    cap = art._pole_top_frame("idle", 0, 1)
    row = shaft.crop((0, 0, shaft.width, 1)).tobytes()
    for y in range(shaft.height):
        assert shaft.crop((0, y, shaft.width, y + 1)).tobytes() == row
    assert cap.crop((0, cap.height - 1, cap.width, cap.height)).tobytes() == row
    assert art._pole_top_meta("idle", 0, 1)["anchors"]["body_seam"] == {
        "x": 16.0, "y": 32.0,
    }


def test_flag_hoist_is_pinned_and_each_frame_is_connected():
    spec = art.SPECS["super_mary_o_flag"]
    assert spec.frame_size == (64, 48)
    assert spec.rows == [("idle", 4, 120)]
    frames = [spec.renderer("idle", i, 4) for i in range(4)]
    assert len({im.tobytes() for im in frames}) == 4
    fixed = frames[0].crop((0, 0, 10, 48)).tobytes()
    meta = spec.frame_meta("idle", 0, 4)
    for i, im in enumerate(frames):
        assert im.crop((0, 0, 10, 48)).tobytes() == fixed
        assert spec.frame_meta("idle", i, 4) == meta
        alpha = im.getchannel("A")
        l, t, r, b = alpha.getbbox()
        assert 0 < l < r < im.width and 0 < t < b < im.height
        remaining = {(x, y) for y in range(im.height) for x in range(im.width)
                     if alpha.getpixel((x, y))}
        stack = [remaining.pop()]
        while stack:
            x, y = stack.pop()
            for p in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)):
                if p in remaining:
                    remaining.remove(p)
                    stack.append(p)
        assert not remaining


def test_flag_material_map_is_continuous_periodic_and_nonfolding():
    p = art._flag_cloth_point
    for i in range(48):
        phase = i / 48
        for y in (1.5, 6.0, 10.5):
            assert p(2.5, y, phase) == (2.5, y)
            xs = [2.5 + j * .25 for j in range(51)]
            projected = [p(x, y, phase) for x in xs]
            assert all(a[0] < b[0] for a, b in zip(projected, projected[1:]))
            assert all(math.dist(a, p(x, y, phase + 1)) < 1e-9
                       for x, a in zip(xs, projected))
        for x in (2.5, 6., 8.1, 10.3, 15.):
            assert p(x, 1.5, phase)[1] < p(x, 6., phase)[1] < p(x, 10.5, phase)[1]
    assert len({p(8.1, 5.75, i/4) for i in range(4)}) == 4
