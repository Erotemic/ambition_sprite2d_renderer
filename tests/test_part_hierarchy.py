"""The offline hierarchy follows the runtime's rigid-transform contract."""
import math
from dataclasses import replace
from types import SimpleNamespace

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring import part_flipbook, rigdoc
from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PartDraw, PartFlipbook, PartRaster, TWEEN_LINEAR, build_rig_flipbook, recorded_paint, tween_draws,
    _merge_rigid_neighbours, _share_transformed_parts,
)
from ambition_sprite2d_renderer.authoring.part_hierarchy import PartPlacement, blend_draws, validate_hierarchy
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.authoring.shape_rig import place


def test_locked_parts_keep_their_attachment_and_floor():
    scene = PartScene(SimpleNamespace(TARGET_NAME="locked_test", FRAME_SIZE=(80, 80), GROUND=72), subpixel=True)
    scene.bind("palm", (36., 61.), degrees=31.)
    toe = scene.attach("toe", "palm", offset=(12., 3.), degrees=-31.)
    with scene.part("palm"):
        scene.oval((0., 0.), 12., 4., "red")
    with scene.part("toe"):
        scene.disk((0., 0.), 5., "gold")
    bounds = scene.visible_y_bounds()

    scene.lock_rigid_run(0, "palm")

    assert [draw.name for draw in scene.ops] == ["palm"]
    assert scene.visible_y_bounds() == pytest.approx(bounds)
    assert scene.attach("tip", "toe", offset=(3., 0.)).at == pytest.approx(toe.point((3., 0.)))
    scene.align_ground(72.)
    assert scene.visible_y_bounds()[1] == pytest.approx(72. * scene.s - 1., abs=.5)


def test_a_length_change_keeps_the_drawn_arm_on_its_hand(tmp_path):
    arm = (Image.new("RGBA", (40, 12), "red"), (0, 6))
    hand = (Image.new("RGBA", (8, 8), "gold"), (4, 4))

    def render(_row, index, _count):
        canvas = Image.new("RGBA", (96, 72))
        scale = 0.5 + 0.5 * index
        place(canvas, arm, (20, 36), 0.0, "arm", scale_x=scale)
        place(canvas, hand, (20 + 40 * scale, 36), 0.0, "hand", parent="arm")
        return rigdoc.downsampled_canvas(canvas, (48, 36))

    book = build_rig_flipbook("stretch", [("reach", 2, 90)], render, None, (24, 32), (48, 36),
                             tween_rows=["reach"])
    published = PartFlipbook.from_published(book.write(tmp_path)["ron"])
    draws = {d.track: d for d in tween_draws(published, "reach", 0, 0.5)}
    assert draws["arm"].scale == pytest.approx((0.75, 1.0))
    assert draws["arm"].part == published.clips["reach"][1][1][0].part
    assert draws["hand"].at == pytest.approx((draws["arm"].at[0] + 15, draws["arm"].at[1]))


def test_a_draw_keeps_its_track_when_its_mount_changes(tmp_path):
    wrist = (Image.new("RGBA", (8, 8), "red"), (4, 4))
    tools = [(Image.new("RGBA", (length, 8), "gold"), (4, 4)) for length in (20, 36)]

    def render(_row, index, _count):
        canvas = Image.new("RGBA", (96, 120))
        hand = PartPlacement("hand", (32., 64.), 0. if index == 0 else 90.)
        tool = hand.attach("tool", offset=(20., 0.)) if index < 2 else PartPlacement("tool", (48., 100.), 90.)
        place(canvas, tools[index == 2], tool.at, tool.degrees, tool.name, parent=tool.parent, bound=True)
        place(canvas, wrist, hand.at, hand.degrees, hand.name)
        return rigdoc.downsampled_canvas(canvas, (48, 60))

    book = build_rig_flipbook("mount", [("action", 3, 90)], render, None, (24, 55), (48, 60),
                             tween_rows=["action"])
    published = PartFlipbook.from_published(book.write(tmp_path)["ron"])
    _, frames = published.clips["action"]
    assert [frame[0].track for frame in frames] == ["tool"] * 3
    assert [frame[0].parent for frame in frames] == ["hand", "hand", None]
    held, hand = tween_draws(published, "action", 0, 0.5)
    assert held.at == pytest.approx((hand.at[0] + 10 / math.sqrt(2), hand.at[1] + 10 / math.sqrt(2)))
    released, _ = tween_draws(published, "action", 1, 0.5)
    assert released.at == pytest.approx(tuple((a + b) / 2 for a, b in zip(frames[1][0].at, frames[2][0].at)))
    assert released.parent is None
    assert released.part == frames[1][0].part != frames[2][0].part


def test_local_sampling_keeps_a_raster_as_it_passes_through_zero_turn():
    art = Image.new("RGBA", (26, 13), "gold")
    art.paste("red", (2, 3, 15, 7))

    def render(_row, index, _count):
        canvas = Image.new("RGBA", (96, 80))
        place(canvas, (art, (4, 6)), (31 + index, 41), (18.0, 0.0, -18.0)[index],
              "tool", resample_local=True)
        return rigdoc.downsampled_canvas(canvas, (48, 40))

    book = build_rig_flipbook("tool", [("aim", 3, 100)], render, None, (24, 40), (48, 40),
                             tween_rows=["aim"])
    draws = [frame[0] for frame in book.clips["aim"][1]]
    assert len({draw.part for draw in draws}) == 1
    assert [draw.at[0] for draw in draws] == [-8.5, -8, -7.5]


def test_voyager_preview_releases_the_record_without_moving_its_launch():
    from ambition_sprite2d_renderer.targets.characters import anne_druid as anne

    def sample(body, phase):
        with recorded_paint(paint=False) as record:
            frame = anne.render_pose("voyager_cast", body, 10, record_phase=phase)
        return {draw.name: draw for draw in record.ops_for(frame)}

    launch = sample(4, anne.VOYAGER_RELEASE_PHASE)
    released = sample(4, anne.VOYAGER_RELEASE_PHASE + 1e-7)
    assert launch["record"].parent == "near_hand"
    assert released["record"].parent is None
    assert math.dist(launch["record"].world, released["record"].world) < 1e-4

    throw, recovery = sample(4, 0.8), sample(9, 0.8)
    assert throw["near_hand"].world != recovery["near_hand"].world
    assert throw["record"].world == recovery["record"].world
    assert throw["record_wake"].world == recovery["record_wake"].world
    assert recovery["record_wake"].parent == "record"


def _fixture():
    parts = [PartRaster('a', Image.new('RGBA', (2, 2), 'red'), (1, 1)),
             PartRaster('b', Image.new('RGBA', (3, 3), 'blue'), (1, 1))]
    def pose(turn, variant=0):
        c, s = math.cos(turn), math.sin(turn)
        return [PartDraw(variant, (20*c, -20+20*s), turn, track='hand'),
                PartDraw(0, (0, -20), turn, track='root'),
                PartDraw(0, (10*c, -20+10*s), turn, track='elbow')]
    before, after = pose(0), pose(math.pi/2, 1)
    after.append(PartDraw(0, (0, -15), math.pi/2, track='watch'))
    return PartFlipbook('chain', (28, 40), (14, 35), parts,
                        {'idle': (.1, [before, after])}, tweens={'idle': TWEEN_LINEAR},
                        track_parents={'hand': 'elbow', 'elbow': 'root', 'watch': 'root'})


def test_model_scene_applies_body_pitch_to_a_bound_attachment():
    from ambition_sprite2d_renderer.targets.characters._imp_parts import ImpScene

    scene = ImpScene("held-pose", (64, 64), (30., 40.), pitch=90.)
    hand = scene.bind("hand", (7., 0.), degrees=90.)
    item = scene.attach("item", hand.name, offset=(6., 0.), degrees=-90.)
    for placement in (item, hand):
        with scene.part(placement.name):
            scene.disk((0., 0.), 2., "red")
    with recorded_paint(paint=False) as record:
        frame = scene.finish()
    item_draw, hand_draw = record.ops_for(frame)
    assert item_draw.parent == hand_draw.name
    assert item_draw.world == (24., 47.)
    assert hand_draw.world == (30., 47.)
    assert item_draw.degrees - hand_draw.degrees == -90.


def test_cafe_pour_keeps_the_arm_and_mounts_the_steam(monkeypatch):
    from ambition_sprite2d_renderer.targets.characters import automaton_cafe_keeper as cafe

    def render(phase):
        with recorded_paint() as record:
            frame = cafe.view_frame(cafe.pose("interact", 5, 12, equipment_phase=phase), 0.)
        return frame, {op.name: op for op in record.ops_for(frame)}

    monkeypatch.setattr(PartScene, "_cache", {})
    base, before = render(.33)
    _, after = render(.57)
    assert before["near_hand"].world == after["near_hand"].world
    assert before["kettle"].world == after["kettle"].world
    assert before["kettle"].degrees != after["kettle"].degrees
    kettle = PartPlacement("kettle", after["kettle"].world, after["kettle"].degrees)
    assert math.dist(kettle.point((10., -7.)), after["steam"].world) < .5
    tray = PartPlacement("tray", after["tray"].world, after["tray"].degrees)
    assert math.dist(tray.point((0., -5.)), after["cup"].world) < .5
    assert after["cup"].degrees == 0.

    PartScene._cache.clear()
    render(.34)
    assert render(.33)[0].tobytes() == base.tobytes()


def test_hierarchical_tween_and_blend_keep_attachments_and_draw_order(tmp_path):
    flipbook = _fixture()
    before, after = flipbook.clips['idle'][1]
    def check(draws):
        assert [d.track for d in draws[:3]] == ['hand', 'root', 'elbow']
        assert math.dist(draws[0].at, draws[2].at) == pytest.approx(10)
        assert math.dist(draws[2].at, draws[1].at) == pytest.approx(10)
        assert draws[2].at[0] == pytest.approx(10/math.sqrt(2))
    check(tween_draws(flipbook, 'idle', 0, .5))
    assert tween_draws(flipbook, 'idle', 0, .5)[0].part == 0
    blended = blend_draws(before, after, .5, flipbook.track_parents)
    check(blended)
    assert blended[0].part == 1
    assert math.dist(blended[3].at, blended[1].at) == pytest.approx(5)
    assert tween_draws(flipbook, 'idle', 0, 0) == before
    assert blend_draws(before, after, 1, flipbook.track_parents) == after
    paths = flipbook.write(tmp_path)
    restored = PartFlipbook.from_published(paths['ron'])
    assert restored.track_parents == flipbook.track_parents
    # RON quantizes angles to 4 decimal places; no change to its semantics.
    assert math.dist(tween_draws(restored, 'idle', 0, .5)[0].at, (math.sqrt(200), -20+math.sqrt(200))) < .001


def test_invalid_hierarchy_is_refused():
    f = _fixture()
    for parents in ({'elbow': 'hand', 'hand': 'elbow'}, {'hand': 'absent'}, {'hand': 'watch'}):
        with pytest.raises(ValueError):
            validate_hierarchy(parents, f.clips)


def test_named_geometry_survives_recording_budget_merge(monkeypatch, tmp_path):
    size = (40, 32)
    rows = [("idle", 3, 100)]
    feet = (16.0, 27.0)
    pivot = (46., 45.)
    socket = Image.new("RGBA", (13, 13), "red")
    socket.paste("gold", (0, 2, 5, 11))
    cover = Image.new("RGBA", (37, 37), "blue")
    cover.paste("purple", (0, 5, 10, 31))

    def render(row, index, count):
        canvas = Image.new("RGBA", (120, 96))
        if index < 2:
            rigdoc.blit_rotated(canvas, socket, (6, 6), (pivot[0] + index * 6, pivot[1]), 0., part_name="near_hand")
        rigdoc.blit_rotated(canvas, cover, (18, 18), (pivot[0] + min(index, 1) * 45, pivot[1]), 0.,
                            part_name="cover")
        return rigdoc.downsampled_canvas(canvas, size, Image.Resampling.LANCZOS)

    initial = build_rig_flipbook("joined", rows, render, None, feet, size)
    monkeypatch.setattr(part_flipbook, "REALIZE_MAX_DRAWS", 1)
    joined = build_rig_flipbook("joined", rows, render, None, feet, size, geometry_tracks=("near_hand",))
    assert joined.draw_count() == initial.draw_count() - 1
    assert "near_hand" not in {draw.track for draw in joined.clips["idle"][1][0]}
    assert "near_hand" in {draw.track for draw in joined.clips["idle"][1][1]}
    assert joined.track_geometry == {"idle": {"near_hand": part_flipbook.track_geometry(initial)["idle"]["near_hand"]}}
    for index in range(3):
        assert joined.recompose("idle", index).tobytes() == initial.recompose("idle", index).tobytes()
    restored = PartFlipbook.from_published(joined.write(tmp_path)["ron"])
    samples = restored.track_geometry["idle"]["near_hand"]
    assert samples[2] is None
    for before, after in zip(joined.track_geometry["idle"]["near_hand"][:2], samples[:2]):
        assert after[0] == pytest.approx(before[0], abs=0.0001)
        assert after[1] == pytest.approx(before[1], abs=0.0001)

    with part_flipbook.parts_apart():
        apart = build_rig_flipbook("joined", rows, render, None, feet, size, geometry_tracks=("near_hand",))
    assert {draw.track for draw in apart.clips["idle"][1][0]} == {"near_hand", "cover"}, "each part keeps its track for its tint"

    moving = build_rig_flipbook(
        "joined", rows, render, None, feet, size, ["idle"],
        geometry_tracks=("near_hand",), pose_tracks=("near_hand",),
    )
    assert moving.draw_count() == joined.draw_count()
    assert moving.track_geometry["idle"]["near_hand"] == joined.track_geometry["idle"]["near_hand"]
    assert moving.recompose("idle", 0).tobytes() == joined.recompose("idle", 0).tobytes()
    moving = PartFlipbook.from_published(moving.write(tmp_path)["ron"])
    start, end = (next(draw for draw in frame if draw.track == "near_hand") for frame in moving.clips["idle"][1][:2])
    assert start.part != end.part
    sample = next(draw for draw in tween_draws(moving, "idle", 0, 0.5) if draw.track == "near_hand")
    assert sample.part == start.part
    assert sample.at == pytest.approx(tuple((a + b) * .5 for a, b in zip(start.at, end.at)))


def test_scene_attachments_supply_the_published_hierarchy(tmp_path):
    settings = SimpleNamespace(TARGET_NAME="scene_attachment", FRAME_SIZE=(64, 64))

    def render(row, index, count):
        scene = PartScene(settings, subpixel=True)
        scene.bind("wrist", (32, 32), degrees=90 * index)
        scene.attach("card", "wrist", offset=(12, 0), degrees=20 * index)
        with scene.part("card"):
            scene.poly([(-2, -3), (2, -3), (2, 3), (-2, 3)], "red", None)
        with scene.part("wrist", scale_y=1.5):
            scene.disk((0, 0), 6, "blue", None)
        return scene.finish()

    flipbook = build_rig_flipbook(settings.TARGET_NAME, [("idle", 2, 100)], render,
                                  None, (0, 0), settings.FRAME_SIZE, ["idle"], paint=False)
    paths = flipbook.write(tmp_path)
    restored = PartFlipbook.from_published(paths["ron"])
    assert restored.track_parents == {"card": "wrist"}
    before, after = restored.clips["idle"][1]
    assert before[0].at == (44, 32)
    assert after[0].at == (32, 44)
    card, wrist = tween_draws(restored, "idle", 0, .5)
    assert [card.track, wrist.track] == ["card", "wrist"]
    assert math.dist(card.at, wrist.at) == pytest.approx(12)
    assert card.at == pytest.approx((32 + 12 / math.sqrt(2),) * 2, abs=.001)
    assert card.rotation - wrist.rotation == pytest.approx(math.radians(10), abs=.001)


def test_atlas_optimization_preserves_joint_identity_and_basis():
    f = _fixture()
    # Exact symmetric art can otherwise become half a sprite, or be merged
    # with the next rigid draw. These parts are coordinate frames, not just pixels.
    merged = _merge_rigid_neighbours(f)
    assert merged is f
    # A protected part can share only identical local art with the same pivot.
    turned = f.parts[0].image.transpose(Image.Transpose.ROTATE_90)
    f.parts.append(PartRaster('c', turned, (1, 1)))
    f.clips['idle'][1][1][2] = replace(f.clips['idle'][1][1][2], part=2)
    changed = _share_transformed_parts(f)
    assert changed.clips['idle'][1][1][2].at == f.clips['idle'][1][1][2].at
    assert changed.clips['idle'][1][1][2].rotation == f.clips['idle'][1][1][2].rotation


def test_rigid_merge_keeps_the_shared_joint_for_a_moving_child():
    parts = [
        PartRaster('torso', Image.new('RGBA', (8, 8), 'red'), (4, 4)),
        PartRaster('belt', Image.new('RGBA', (8, 2), 'blue'), (4, 1)),
        PartRaster('sash', Image.new('RGBA', (2, 6), 'green'), (1, 0)),
    ]
    before = [
        PartDraw(0, (4, -12), track='torso'),
        PartDraw(1, (4, -12), track='belt'),
        PartDraw(2, (8, -12), track='sash'),
    ]
    after = [
        PartDraw(0, (4, -12), math.pi / 2, track='torso'),
        PartDraw(1, (4, -12), math.pi / 2, track='belt'),
        PartDraw(2, (4, -6), math.pi / 4, track='sash'),
    ]
    book = PartFlipbook(
        'belt', (40, 40), (12, 20), parts, {'idle': (.1, [before, after])},
        tweens={'idle': TWEEN_LINEAR}, track_parents={'belt': 'torso', 'sash': 'belt'},
    )

    merged = _merge_rigid_neighbours(book)
    assert merged.track_parents == {'sash': 'torso'}
    validate_hierarchy(merged.track_parents, merged.clips)
    assert [draw.track for draw in merged.clips['idle'][1][0]] == ['torso', 'sash']
    for t in (.125, .5, .875):
        old_sash = tween_draws(book, 'idle', 0, t)[-1]
        new_sash = tween_draws(merged, 'idle', 0, t)[-1]
        assert new_sash.at == old_sash.at
        assert new_sash.rotation == old_sash.rotation
        old_sash = blend_draws(before, after, t, book.track_parents)[-1]
        new_sash = blend_draws(*merged.clips['idle'][1], t, merged.track_parents)[-1]
        assert new_sash.at == old_sash.at
        assert new_sash.rotation == old_sash.rotation

    pair_only = replace(book, clips={'idle': (.1, [before[:2], after[:2]])}, track_parents={'belt': 'torso'})
    assert _merge_rigid_neighbours(pair_only) is pair_only

    # A belt with its own opacity keys cannot share one draw with the torso.
    after[1] = replace(after[1], opacity=.5)
    assert _merge_rigid_neighbours(book) is book


def test_ground_alignment_preserves_the_recorded_attachment():
    settings = SimpleNamespace(TARGET_NAME="grounded_scene", FRAME_SIZE=(64, 64))
    scene = PartScene(settings)
    scene.bind("body", (28, 24), degrees=90)
    scene.attach("pack", "body", offset=(8, -12), degrees=-20)
    for name in ("pack", "body"):
        with scene.part(name):
            scene.disk((0, 0), 4, "blue", None)

    top, bottom = scene.visible_y_bounds()
    delta = round(60 * scene.s - (bottom + 1))
    assert delta > 0
    assert scene.align_ground(60) == (top + delta) / scene.s

    with recorded_paint(paint=False) as record:
        frame = scene.finish()
    pack, body = record.ops_for(frame)
    assert (pack.name, pack.parent, body.name) == ("pack", "body", "body")
    assert (pack.world[0] - body.world[0], pack.world[1] - body.world[1]) == (12, 8)


def test_heavy_pirate_records_the_grip_through_cleaver_release():
    from ambition_sprite2d_renderer.targets.characters import pirate_heavy as pirate

    spec = pirate.VARIANTS["broadside_bess"]
    count = next(count for row, count, _ in pirate.ROWS if row == "death")

    def record_frame(index):
        with recorded_paint(paint=False) as record:
            image = pirate._draw_variant("death", index, count, spec)
        return {op.name: op for op in record.ops_for(image)}

    held = record_frame(0)
    released = record_frame(count - 1)
    assert held["right_upper_arm"].parent == "torso"
    assert held["right_forearm"].parent == "right_upper_arm"
    assert held["right_hand"].parent == "right_forearm"
    assert held["cleaver"].parent == "right_hand"
    assert held["cleaver"].world == held["right_hand"].world
    assert released["cleaver"].bound
    assert released["cleaver"].parent is None
    assert released["cleaver"].world != released["right_hand"].world


def test_plant_measurement_reads_pixels_during_part_recording():
    from ambition_sprite2d_renderer.targets.characters import _mite_v2

    path = _mite_v2.doc("exploding_mite_v2").source_path
    direct = rigdoc.RigDocument.load(path)
    recorded = rigdoc.RigDocument.load(path)
    count = int(direct.clips["run"]["frames"])
    times = [direct.frame_time("run", i, count) for i in range(count)]

    expected = direct.plant_offsets("run", times)
    assert all(lift < 0 for lift in expected)
    with recorded_paint(paint=False):
        assert recorded.plant_offsets("run", times) == expected


def test_cactus_tail_phase_changes_tail_without_moving_body():
    from ambition_sprite2d_renderer.targets.characters import cactus_cat

    def recorded_pose(tail_phase):
        with recorded_paint(paint=False) as record:
            image = cactus_cat.render_pose('walk', 2, 12, tail_phase=tail_phase)
        return {part.name: (part.world, part.degrees, part.parent) for part in record.ops_for(image)}

    first = recorded_pose(.75)
    second = recorded_pose(.25)
    assert recorded_pose(.75) == first
    assert first.keys() == second.keys()
    assert [name for name in first if name.startswith('tail_')] == [
        'tail_branch', 'tail_tip', 'tail_middle', 'tail_base',
    ]
    assert first['tail_base'][0] == second['tail_base'][0]
    assert first['tail_branch'][0] != second['tail_branch'][0]
    assert all(first[name] == second[name] for name in first if not name.startswith('tail_'))


@pytest.mark.parametrize("view", ["side", "quarter", "front"])
def test_snake_eyes_scarf_and_dice_can_move_independently(view):
    from ambition_sprite2d_renderer.targets.characters import snake_eyes

    def recorded_pose(scarf_phase, rattle_phase):
        with recorded_paint(paint=False) as record:
            image = snake_eyes.render_pose(
                'rattle', 2, 12, view, scarf_phase=scarf_phase, rattle_phase=rattle_phase
            )
        return {part.name: (part.world, part.degrees, part.parent) for part in record.ops_for(image)}

    base = recorded_pose(0., 0.)
    flutter = recorded_pose(.25, 0.)
    rattle = recorded_pose(0., .0625)
    assert recorded_pose(0., 0.) == base
    assert list(base) == list(flutter) == list(rattle)
    assert {name for name in base if flutter[name] != base[name]} == {'scarf_tails'}
    assert {name for name in base if rattle[name] != base[name]} == {'die_lower', 'die_upper'}
    scarf_at, _, scarf_parent = flutter['scarf_tails']
    lower_at, _, lower_parent = rattle['die_lower']
    assert (scarf_at, scarf_parent) == (base['scarf_tails'][0], 'scarf')
    assert (lower_at, lower_parent) == (base['die_lower'][0], 'rattle_cuff')
    assert rattle['die_upper'][2] == 'die_lower'
    assert math.dist(rattle['die_upper'][0], lower_at) == pytest.approx(19., abs=.5)


def test_sea_serpent_can_sample_flames_without_moving_parts():
    from ambition_sprite2d_renderer.targets.characters import sea_serpent

    def recorded_pose(flame_phase):
        with recorded_paint(paint=False) as record:
            image = sea_serpent.pose('fly', 2, 16, flame_phase=flame_phase)
        return record.ops_for(image)

    first = recorded_pose(0.)
    second = recorded_pose(.25)
    assert [part.name for part in first] == [part.name for part in second]
    flames = {part.name for part in first if part.name.startswith('fire_')}
    assert flames
    changed = set()
    for a, b in zip(first, second):
        assert (a.world, a.degrees, a.scale_x, a.scale_y, a.parent) == (
            b.world, b.degrees, b.scale_x, b.scale_y, b.parent,
        )
        if a.name in flames:
            assert a.parent == 'body_' + a.name.removeprefix('fire_')
        if a.sprite.size != b.sprite.size or a.sprite.tobytes() != b.sprite.tobytes():
            changed.add(a.name)
    assert changed == flames


def test_siren_can_sample_tail_motion_without_moving_limbs():
    from ambition_sprite2d_renderer.targets.characters import siren

    def recorded_pose(tail_phase):
        with recorded_paint(paint=False) as record:
            image = siren.pose('swim', 2, 16, 'side', tail_phase=tail_phase)
        return {part.name: (part.world, part.degrees, part.parent) for part in record.ops_for(image)}

    first = recorded_pose(0.)
    second = recorded_pose(.25)
    assert recorded_pose(0.) == first
    assert list(first) == list(second)
    assert {name for name in first if first[name] != second[name]} == {
        'tail_0', 'tail_1', 'tail_2', 'tail_fluke',
    }
    assert first['tail_0'][0] == second['tail_0'][0]
    assert [second[name][2] for name in ('tail_0', 'tail_1', 'tail_2', 'tail_fluke')] == [
        'torso', 'tail_0', 'tail_1', 'tail_2',
    ]


def test_loan_shark_can_write_while_the_body_keeps_its_walk_sample():
    from ambition_sprite2d_renderer.targets.characters import loan_shark

    closed = loan_shark.pose('walk', 3, 16, ledger_phase=0.)
    writing = loan_shark.pose('walk', 3, 16, ledger_phase=.75)
    assert replace(
        writing, book_open=closed.book_open, book_tilt=closed.book_tilt, writing_angle=closed.writing_angle,
    ) == closed
    before, opened = map(loan_shark.ledger_placement, (closed, writing))
    assert before.pencil is None
    assert opened.book.parent == opened.grip.name
    assert math.dist(opened.book.at, opened.grip.at) == pytest.approx(math.dist(before.book.at, before.grip.at))

    assert opened.pencil is not None
    tip, end = opened.pencil
    assert math.dist(tip, opened.far_hand) == pytest.approx(math.hypot(18, 6))
    assert math.dist(end, opened.far_hand) == pytest.approx(math.hypot(8, 5))
    assert loan_shark.ledger_placement(writing) == opened
    closed_frame = loan_shark.render_frame('walk', 3, 16, ledger_phase=0.)
    writing_frame = loan_shark.render_frame('walk', 3, 16, ledger_phase=.75)
    assert closed_frame.tobytes() != writing_frame.tobytes()


def test_sunk_cost_can_retime_tilt_with_a_fixed_grip_and_connected_chain():
    from ambition_sprite2d_renderer.targets.characters import sunk_cost_fallacy

    low = sunk_cost_fallacy.pose('attack_side', 25, 44, chest_tilt_phase=.1)
    high = sunk_cost_fallacy.pose('attack_side', 25, 44, chest_tilt_phase=.45)
    assert replace(high, chest=low.chest, chest_ahead=low.chest_ahead) == low
    assert low.chest.degrees != high.chest.degrees
    assert low.chest.at != high.chest.at
    for pose in (low, high):
        assert max(pose.chest.point(p)[1] for p in sunk_cost_fallacy.CHEST_BODY) <= sunk_cost_fallacy.GROUND
        assert math.dist(pose.grip.at, pose.chest.at) <= sunk_cost_fallacy.CHAIN_LENGTH + 1e-9
        chain = sunk_cost_fallacy.chain_path(pose.grip.at, pose.chest.at)
        assert chain[0] == pose.grip.at
        assert chain[-1] == pytest.approx(pose.chest.at)
