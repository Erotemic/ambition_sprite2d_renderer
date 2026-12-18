"""Pose and visual-state contracts for the Gram Reaper's baked cloth clips."""
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.targets.characters import gram_reaper as g


def pose(row, index):
    count = {name: count for name, count, _ in g.ROWS}[row]
    return g._pose_for(row, index, count)


def test_legacy_rows_preserved_and_new_rows_appended():
    assert g.ROWS[:10] == [
        ("idle", 8, 120), ("walk", 8, 110), ("attack_side", 16, 60),
        ("ortho_slash", 16, 60), ("vanish", 8, 80), ("enrage", 10, 90),
        ("turn", 8, 70), ("edge_volley", 12, 70), ("hurt", 3, 90),
        ("death", 12, 110),
    ]
    assert g.ROWS[10:12] == [("null_space", 12, 90), ("exposed", 16, 70)]
    assert {name for name, _, _ in g.ROWS[12:14]} == {"phase_shift", "ascend"}
    assert g.ROWS[14:] == [("exposed_beat", 10, 80)]


@pytest.mark.parametrize("row", ["phase_shift", "ascend"])
def test_phase_transition_ends_on_idle_first_frame(row):
    # The conductor returns to idle after the transition lock.
    count = {name: count for name, count, _ in g.ROWS}[row]
    end, rest = pose(row, count - 1), pose("idle", 0)
    assert not g.has_cast_graph(end)
    assert end.centre == pytest.approx(rest.centre)
    assert (end.lean, end.hood_tilt) == pytest.approx((rest.lean, rest.hood_tilt))
    for near in (False, True):
        assert g._hand(end, near) == pytest.approx(g._hand(rest, near))
    assert g._scythe_top(end) == pytest.approx(g._scythe_top(rest))
    assert any(g.has_cast_graph(pose(row, i)) for i in range(count))


def test_null_space_separates_graph_instead_of_reusing_enrage():
    assert pose("enrage", 5).null_split == 0
    assert pose("null_space", 0).null_split == 0
    assert pose("null_space", 5).null_split == 1
    assert pose("null_space", 5).null_fire == 0
    assert pose("null_space", 6).null_fire > 0
    p = replace(g.Pose(), graph_rot=0)
    closed = g._graph_points(p)
    split = g._graph_points(replace(p, null_split=1))
    assert split[0] == closed[0]
    assert split[1][0] > closed[1][0]
    assert split[7][0] < closed[7][0]


def test_exposed_state_tracks_observed_basis_guard():
    for i in range(13):
        assert pose("exposed", i).exposed == 1
        assert pose("exposed", i).graph_cut > 0
    for i in range(13, 16):
        assert pose("exposed", i).exposed == 0
        assert pose("exposed", i).graph_cut == 0
    assert pose("exposed", 15).lean == pytest.approx(g.Pose().lean)
    assert pose("exposed", 15).scythe == pytest.approx(g.Pose().scythe)


def test_move_tells_have_distinct_channels():
    sweep = pose("attack_side", 5)
    projection = pose("ortho_slash", 5)
    volley = pose("edge_volley", 4)
    assert sweep.scythe < 0 and sweep.charge == 1
    assert projection.projection == 1 and projection.focus == 1
    assert volley.projection == 0 and volley.focus == 1
    assert volley.volley < 0 < pose("edge_volley", 5).volley


def test_cloth_contour_interpolates_control_points():
    controls = [(0, 0), (2, 1), (1, 3), (0, 4)]
    result = g._curve(controls, steps=4)
    assert result[::4] == controls


def test_spectral_relocation_has_disembodied_seam():
    assert pose("vanish", 0).dissolve == 0
    assert pose("vanish", 7).dissolve == 0
    for i in (3, 4):
        p = pose("vanish", i)
        assert p.dissolve == 1
        assert p.fade == 0
    assert pose("death", 11).dissolve == 1


def test_attack_trail_tracks_actual_weapon_and_respects_strike_frames():
    for i in range(16):
        p = pose("attack_side", i)
        assert bool(p.blade_history) == (6 <= i <= 9)
        if p.blade_history:
            prev = pose("attack_side", i - 1)
            assert g._blade_edge(p.blade_history[0]) == pytest.approx(g._blade_edge(prev))
            assert len(p.blade_history) == 4
            assert p.blade_history[-1].scythe != p.scythe


def test_weapon_cutting_edge_and_graph_stay_within_frame():
    # The existing sheet is a fixed 352x352 cell; the conductor depends on it.
    for name, count, _ in g.ROWS:
        for i in range(count):
            p = pose(name, i)
            for x, y in g._blade_edge(p) + g._graph_points(p):
                assert 3 <= x <= g.FRAME_SIZE[0] - 3, (name, i, x)
                assert 3 <= y <= g.FRAME_SIZE[1] - 3, (name, i, y)


def test_cloth_attachment_stays_in_shoulder_frame():
    for name, count, _ in g.ROWS:
        for i in range(count):
            p = pose(name, i)
            assert g._body_space(p, 0, 0) == pytest.approx(g._shoulder(p))


def test_relaxed_arm_anatomy_and_cast_silhouettes():
    p = pose("idle", 0)
    for near in (False, True):
        shoulder, elbow, wrist, _ = g._arm_joints(p, near)
        assert g.math.dist(shoulder, elbow) == pytest.approx(25)
        assert g.math.dist(elbow, wrist) == pytest.approx(25)
        assert elbow[1] > shoulder[1]
    assert g._hand(p, False)[0] < g._shoulder(p)[0] - 40
    assert g._hand(p, True)[0] > g._shoulder(p)[0] + 45
    for row, peak in (("edge_volley", 4), ("ortho_slash", 5)):
        p = pose(row, peak)
        # The casting wrist must be clear of the hood; gesture toward the
        # constellation instead of reaching across the face.
        assert g._hand(p, False)[0] < g._shoulder(p)[0] - 50


def test_grip_and_neutral_endpoint_agree():
    p = pose("idle", 0)
    for row in ("attack_side", "ortho_slash", "edge_volley"):
        start = pose(row, 0)
        assert g._hand(start, True) == pytest.approx(g._hand(p, True))
        assert g._hand(start, False) == pytest.approx(g._hand(p, False))
    # Exactly the same joint solution drives both the grip and the blade.
    for row, n, _ in g.ROWS:
        for i in range(n):
            p = pose(row, i)
            assert g.math.dist(g._hand(p, True), g._scythe_top(p)) == pytest.approx(65)


def test_cast_geometry_does_not_masquerade_as_a_guard():
    assert not g.has_cast_graph(pose("idle", 0))
    assert not g.has_cast_graph(pose("walk", 3))
    assert all(not g.has_cast_graph(pose("exposed", i)) for i in range(16))
    assert not g.has_cast_graph(pose("edge_volley", 4))
    assert g.has_cast_graph(pose("null_space", 8))
    assert all(pose("null_space", i).exposed == 0 for i in range(12))


def test_exposed_core_is_large_and_gold_only_during_guard_break():
    from PIL import Image

    guarded = pose("idle", 0)
    normal = g._core_vertices(guarded)
    for i in range(16):
        p = pose("exposed", i)
        vertices = g._core_vertices(p)
        # The expanded silhouette is part of the tell, independent of hue.
        height = g.math.dist(vertices[0], vertices[3])
        baseline = g.math.dist(normal[0], normal[3])
        image = Image.new("RGBA", tuple(n*g.SUPER for n in g.FRAME_SIZE))
        g.draw_core(image, p)
        x, y = map(round, g._s(g._body_space(p, 0, 38)))
        r, green, b, alpha = image.getpixel((x,y))
        assert alpha == 255
        if i < 13:
            assert height > 1.5*baseline
            assert r > 220 and green > 170 and r-b > 65
        else:
            assert height < 1.1*baseline
            assert b >= r


def test_exposed_core_has_weapon_and_grip_clearance():
    from PIL import Image, ImageDraw, ImageChops

    # Include every recovery frame, not just the representative preview pose.
    # The test checks the actual weapon/hand raster, including blade, ferrule,
    # shaft and glow, instead of just the shaft's centre line.
    for i in range(16):
        p = pose("exposed", i)
        weapon = Image.new("RGBA", tuple(n*g.SUPER for n in g.FRAME_SIZE))
        g.draw_scythe(weapon, p)
        g.draw_arm(weapon, p, near=True)
        mask = Image.new("L", weapon.size)
        d = ImageDraw.Draw(mask)
        vertices = [g._s(v) for v in g._core_vertices(p)]
        d.polygon(vertices, fill=255)
        d.line(vertices+[vertices[0]], fill=255, width=12*g.SUPER, joint="curve")
        assert ImageChops.multiply(mask, weapon.getchannel("A")).getbbox() is None, i


def test_every_frame_publishes_the_core_it_draws():
    points = g._body_points()
    assert set(points) == {name for name, _n, _d in g.ROWS}
    for name, n, _d in g.ROWS:
        assert len(points[name]["core"]) == n, name


def test_the_published_core_is_the_painted_crystal():
    # The game measures his basis from this point and draws his heartbeat
    # on it: it must be where the warm crystal is painted, not near it.
    import numpy as np
    for i in (0, 6, 12):
        img = np.asarray(g._render_frame("exposed", i, 16)).astype(float)
        r, gg, b, a = (img[..., k] for k in range(4))
        px, py = g.core_point("exposed", i, 16)
        yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
        warm = (a > 200) & (r > 100) & (r > gg + 30) & (gg > b + 20) & (abs(xx - px) < 22) & (abs(yy - py) < 26)
        ys, xs = np.nonzero(warm)
        assert warm.sum() > 150, f"frame {i}: no gold crystal near the published core"
        assert abs(xs.mean() - px) < 3 and abs(ys.mean() - py) < 3, (i, (xs.mean(), ys.mean()), (px, py))


def test_a_turned_frame_publishes_its_flipped_core():
    n = next(count for name, count, _d in g.ROWS if name == "turn")
    x, _y = g._body_space(g._pose_for("turn", n - 1, n), 0, 38)
    assert g.core_point("turn", n - 1, n)[0] == round(g.FRAME_SIZE[0] - x, 3)


def test_a_quality_tier_scales_the_body_points():
    from ambition_sprite2d_renderer.quality import RonParser, dump, _scale_animation_metrics
    node = RonParser('(points: {"core": (frames: [(100.0, 50.0), (10.0, 20.0)])})').parse()
    assert dump(_scale_animation_metrics(node, 0.5)).replace(" ", "").find('(frames:[(50.0,25.0),(5.0,10.0)])') >= 0, dump(_scale_animation_metrics(node, 0.5))


def test_the_exposed_heart_beats_lub_dub_then_rests():
    n = next(count for name, count, _d in g.ROWS if name == "exposed_beat")
    beats = [g._pose_for("exposed_beat", i, n).beat for i in range(n)]
    lub, dub = beats[1], beats[3]
    assert lub > 0.9 and 0.5 < dub < lub, beats
    assert beats[2] < 0.2 and beats[0] < 0.1, "the beats are two, with a fall between"
    assert max(beats[5:]) < 0.05, "then the heart rests"


def test_a_beat_swells_the_gold_and_leaves_the_core_where_it_is():
    import numpy as np
    n = next(count for name, count, _d in g.ROWS if name == "exposed_beat")

    def gold(i):
        img = np.asarray(g._render_frame("exposed_beat", i, n)).astype(float)
        r, gg, b, a = (img[..., k] for k in range(4))
        return int(((a > 200) & (r > 200) & (gg > 120) & (b < 140)).sum())

    assert gold(1) > gold(6) * 1.25, (gold(1), gold(6))
    assert len({g.core_point("exposed_beat", i, n) for i in range(n)}) == 1, "the heart beats in place"
    # Its rest is the held exposed frame the conductor shows before it.
    assert g.core_point("exposed_beat", 0, n) == g.core_point("exposed", 12, 16)
