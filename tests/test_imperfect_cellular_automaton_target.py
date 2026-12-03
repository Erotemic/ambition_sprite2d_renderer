from ambition_sprite2d_renderer.authoring import rigdoc
from ambition_sprite2d_renderer.targets.characters import imperfect_cellular_automaton as target
from ambition_sprite2d_renderer.targets.characters.pca_authoring import prepare_geometry


def test_each_row_is_published_from_both_sides():
    base = [name for name, _frames, _duration in target.BASE_ROWS]
    assert base, "premise: she has rows"
    rows = {name: (frames, duration) for name, frames, duration in target.ROWS}
    for name in base:
        assert rows[target.MIRRORED.format(name)] == rows[name]
        assert target.MIRROR_OF[target.MIRRORED.format(name)] == name


def test_the_other_side_of_her_is_not_a_flip_of_this_side():
    # Her halves differ, so the row the game draws when she faces left is
    # drawn from her other side. A flip of this side would be the same pixels.
    this_side = target.render_frame("idle", 0, 10)
    other_side = target.render_frame("idle~mirrored", 0, 10)
    assert this_side.size == other_side.size == target.FRAME_SIZE
    assert this_side.getchannel("A").getbbox() is not None
    assert other_side.tobytes() != rigdoc.mirrored_canvas(this_side).tobytes()


def test_she_stands_at_the_same_place_from_both_sides():
    meta = target.frame_meta("idle", 0, 10)["anchors"]
    mirrored = target.frame_meta("idle~mirrored", 0, 10)["anchors"]
    for name, point in meta.items():
        assert abs(mirrored[name]["x"] - (target.FRAME_SIZE[0] - point["x"])) < 1e-3
        assert mirrored[name]["y"] == point["y"]


def test_the_grid_on_her_chest_changes_state_each_frame():
    states = [target.grid_state("idle", frame) for frame in range(target.GRID_STATES)]
    assert sorted(states) == list(range(target.GRID_STATES))
    assert target.render_frame("idle", 0, 10).tobytes() != target.render_frame("idle", 1, 10).tobytes()


def test_her_rig_has_the_bones_of_the_clips_she_borrows():
    # She plays the perfect one's clips. A channel that names a bone she does
    # not have would be read as a free parameter, and the limb would not move.
    doc = target._doc()
    perfect = prepare_geometry()
    assert {bone["name"] for bone in perfect["bones"]} <= {bone["name"] for bone in doc.bones}


def test_imperfect_cellular_automaton_declares_model_lineage():
    provenance = target.ACTOR_METADATA["provenance"]
    assert provenance["variant_family"] == target.TARGET_NAME
    assert provenance["lineage"][-1]["revision_id"] == provenance["variant_id"]
    assert provenance["lineage"][-1]["parent_revision_id"] == provenance["lineage"][-2]["revision_id"]


def test_borrowed_hand_and_eye_channels_have_visible_art():
    """Each PCA swap has a raster, even when hidden in the SVG editor."""
    from ambition_sprite2d_renderer.authoring.rigdoc import part_channel_opacity
    for mirrored in (False, True):
        doc = target._doc(mirrored)
        for prefix, variants in (("near_hand", ("open", "fist", "palm", "claw")),
                                 ("far_hand", ("open", "fist", "palm", "claw")),
                                 ("eyes", ("open", "fierce", "smug", "wide", "laugh"))):
            parts = [p for p in doc.parts if p.get("opacity_channel", "").startswith(prefix + ".")]
            assert {p['opacity_channel'] for p in parts} == {f'{prefix}.{v}' for v in variants}
            assert sum(part_channel_opacity(p, {}) for p in parts) == 1
            for p in parts:
                sprite = doc.sprite_raster(p, 2.)
                assert sprite is not None and sprite.image.getchannel('A').getbbox()
            assert len({doc.sprite_raster(p, 2.).image.tobytes() for p in parts}) == len(variants)


def test_every_authored_pose_selects_one_swap_and_one_grid_state():
    # No disappearing hands or double-rendered faces, including the clips
    # that do not author PCA swap channels at all.
    for row, count, _duration in target.ROWS:
        original, mirrored = target._row(row)
        for i in range(count):
            doc, _t, (_world, params) = target._solve(original, mirrored, i, count)
            for prefix in ('near_hand.', 'far_hand.', 'eyes.', 'grid_'):
                values = [v for k,v in params.items() if k.startswith(prefix)]
                assert sum(values) == 1 and set(values) <= {0, 1}, (row,i,prefix)


def test_hands_and_eyes_follow_pca_strike_channels():
    # The borrowed side kick intentionally closes both hands and narrows the
    # eyes during its active interval, then opens the hands again.
    for mirrored in (False, True):
        _, _, (_, start) = target._solve('attack_side', mirrored, 0, 6)
        _, _, (_, strike) = target._solve('attack_side', mirrored, 2, 6)
        _, _, (_, end) = target._solve('attack_side', mirrored, 5, 6)
        for side in ('near', 'far'):
            assert start[f'{side}_hand.open'] == end[f'{side}_hand.open'] == 1
            assert strike[f'{side}_hand.fist'] == 1
        assert strike['eyes.fierce'] == 1


def test_extreme_poses_leave_room_for_crown_and_tail():
    # The long crown and curved tail reach outside the original overscan
    # during inherited rolls, tumbles and the final death pose.
    counts = {row: n for row, n, _ in target.BASE_ROWS}
    for row, i in [('death', 7), ('tumble', 0), ('tumble', 6), ('getup_roll', 2)]:
        for facing in (row, target.MIRRORED.format(row)):
            im = target.render_frame(facing, i, counts[row])
            box = im.getchannel('A').getbbox()
            assert box and min(box[0], box[1], im.width - box[2], im.height - box[3]) >= 3, (facing, i, box)


def test_grin_follows_the_inherited_expression_without_moving_the_head():
    """Changing a face selector alters the mouth as well as the eye cells."""
    variants = ('open', 'fierce', 'smug', 'wide', 'laugh')
    for mirrored in (False, True):
        doc, t, (world, params) = target._solve('idle', mirrored, 0, 10)
        hx, hy = target._out_point(world['head'].origin)
        # In the fixed idle pose this region covers the grin below the visor.
        box = (int(hx), int(hy + 4), int(hx + 62), int(hy + 30))
        mouths = []
        for variant in variants:
            selected = dict(params)
            selected.update({f'eyes.{v}': float(v == variant) for v in variants})
            im = doc.render_at('idle', t, solved=(world, selected), padding=target.PADDING,
                               supersample=target.RIG_RENDER_SUPERSAMPLE)
            mouths.append(im.crop(box).tobytes())
        assert len(set(mouths)) == len(variants)
