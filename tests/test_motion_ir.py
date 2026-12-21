from dataclasses import replace
import json
import shutil
import xml.etree.ElementTree as ET

import pytest
from pathlib import Path

from ambition_sprite2d_renderer.authoring.motion_ir import (
    CharacterMotionBinding,
    ClipDefinition,
    ClipPoseKey,
    PoseDefinition,
    PoseState,
    ScalarKey,
    ScalarTrack,
    Transform2D,
    MOTION_SPACE_V1,
    MotionLibrary,
)
from ambition_sprite2d_renderer.authoring.motion_evaluation import sample_clip_state
from ambition_sprite2d_renderer.authoring.rig_gameplay_body import gameplay_body_metrics
from ambition_sprite2d_renderer.devtools.motion_ir_tool import apply_pose_draft, pose_draft, preview_pose_draft
from ambition_sprite2d_renderer.targets.characters import (
    director,
    pugnacious_polygon,
    pointed_polygon,
)


CANONICAL_POSES = {
    "humanoid/fighting_polygon/idle",
    "humanoid/fighting_polygon/crouch",
    "humanoid/fighting_polygon/jab/anticipation",
    "humanoid/fighting_polygon/jab/contact",
    "humanoid/fighting_polygon/jab/recovery",
    "humanoid/fighting_polygon/ftilt/anticipation",
    "humanoid/fighting_polygon/ftilt/contact",
    "humanoid/fighting_polygon/ftilt/recovery",
    "humanoid/fighting_polygon/grab/anticipation",
    "humanoid/fighting_polygon/grab/extension",
    "humanoid/fighting_polygon/grab/hold",
    "humanoid/fighting_polygon/grab/recovery",
    "humanoid/fighting_polygon/pummel/contact",
    "humanoid/fighting_polygon/throw_forward/anticipation",
    "humanoid/fighting_polygon/throw_forward/release",
    "humanoid/fighting_polygon/throw_forward/recovery",
}


def _bindings():
    return (
        CharacterMotionBinding.load(pointed_polygon.MOTION_PATH),
        CharacterMotionBinding.load(pugnacious_polygon.MOTION_PATH),
    )


def test_sword_and_brawler_own_separate_libraries_on_one_rig_profile():
    """They are different humanoids, so their BASE motion differs, not just their attacks.

    A swordsman and a brawler do not stand, walk or guard alike, so the two
    libraries are forked outright rather than sharing clips with attack
    overrides. What still has to match is the rig profile: the same skeleton
    reads both, which is what lets a pose be carried from one to the other.

    The fork is only safe while it stays COMPLETE. A brawler library missing
    clips the sword has is a fighter with holes in its vocabulary that nothing
    else would report, so the row sets are compared rather than counted.
    """
    sword, brawler = _bindings()
    assert sword.library_path != brawler.library_path
    assert sword.rig_svg != brawler.rig_svg

    sword_prepared = sword.load_prepared()
    brawler_prepared = brawler.load_prepared()
    assert sword_prepared.library.id == "humanoid/fighting_polygon_v1"
    assert brawler_prepared.library.id == "humanoid/fighting_brawler_v1"
    assert sword_prepared.rig.profile == brawler_prepared.rig.profile == "humanoid-articulated-v1"
    sword_rows = set(sword_prepared.library.clips)
    brawler_rows = set(brawler_prepared.library.clips)
    assert sword_rows - brawler_rows == {"double_jump_fall", "polygon_vector_lunge"}
    assert brawler_rows - sword_rows == {"double_jump", "polygon_brawler_collar"}
    assert set(sword_prepared.library.poses) == CANONICAL_POSES
    # Pose ids name the library they belong to; a fork that kept the sword's ids
    # would read as the same poses in a diff and in every debugger.
    assert all(
        pose.startswith("humanoid/fighting_brawler/")
        for pose in brawler_prepared.library.poses
    )


def test_sword_prepares_shared_east_motion_in_its_west_facing_art_frame():
    sword, brawler = _bindings()
    source = MotionLibrary.load(sword.library_path)
    prepared = sword.load_prepared()
    brawler_prepared = brawler.load_prepared()

    assert sword.motion_source_facing == "east"
    assert prepared.rig.facing == "west"
    assert prepared.reflects_motion_x is True
    assert brawler_prepared.reflects_motion_x is False

    source_contact = source.poses["humanoid/fighting_polygon/jab/contact"]
    prepared_contact = prepared.library.poses[source_contact.id]
    assert prepared_contact.state.root.position[0] == -source_contact.state.root.position[0]
    assert (
        prepared_contact.state.bones["near_arm_u"].rotation_deg
        == -source_contact.state.bones["near_arm_u"].rotation_deg
    )

    # Reflection is a prepared character-local view, not a forked source
    # library.  Every pose and clip must convert losslessly back to the one
    # shared source representation so Godot edits can be written safely.
    for pose_id, source_pose in source.poses.items():
        assert prepared.to_source_pose(prepared.library.poses[pose_id]).to_dict() == source_pose.to_dict()
    for clip_id, source_clip in source.clips.items():
        assert prepared.to_source_clip(prepared.library.clips[clip_id]).to_dict() == source_clip.to_dict()


def test_motion_library_serializes_the_coordinate_contract_instead_of_implying_godot_semantics():
    sword, _ = _bindings()
    raw = json.loads(sword.library_path.read_text(encoding="utf8"))
    assert raw["space"] == MOTION_SPACE_V1
    assert raw["space"]["bone_transform"] == "parent_local_delta_from_svg_rest"
    assert raw["space"]["y_axis"] == "down"
    assert raw["space"]["positive_rotation"] == "clockwise"


def test_motion_library_discovers_independent_pose_and_clip_files_without_a_global_file_census():
    sword, _ = _bindings()
    raw = json.loads(sword.library_path.read_text(encoding="utf8"))
    assert raw["pose_roots"] == ["poses"]
    assert raw["clip_roots"] == ["clips"]
    assert "poses" not in raw or isinstance(raw["poses"], str)
    assert "clips" not in raw or isinstance(raw["clips"], str)

    base = sword.library_path.parent
    assert len(list((base / "poses").glob("*.pose.json"))) == len(CANONICAL_POSES)
    assert {p.name.removesuffix(".clip.json") for p in (base / "clips").glob("*.clip.json")} == set(sword.load_prepared().library.clips)


def test_pose_centric_clips_reference_reusable_named_whole_body_poses():
    sword, _ = _bindings()
    library = sword.load_prepared().library

    jab = library.clips["jab"]
    refs = {key.pose for key in jab.pose_keys if key.pose is not None}
    assert refs == {
        "humanoid/fighting_polygon/jab/anticipation",
        "humanoid/fighting_polygon/jab/contact",
        "humanoid/fighting_polygon/jab/recovery",
    }
    contact = library.poses["humanoid/fighting_polygon/jab/contact"]
    assert contact.state.bones
    assert "near_arm_u" in contact.state.bones
    assert contact.state.bones["near_arm_u"].rotation_deg != 0.0


def test_clip_sampling_is_separate_from_animation_time():
    sword, _ = _bindings()
    prepared = sword.load_prepared()
    jab = prepared.library.clips["jab"]
    # Twelve frames of 19 ms (`devtools/polygon_keys.ATTACK_FRAMES`, `ROW_MS`).
    assert jab.frame_count == 12
    assert jab.frame_duration_ms == 19
    assert jab.duration_s == pytest.approx(12 * 0.019)
    assert [key.at_s for key in jab.pose_keys] == pytest.approx([i * 0.019 for i in range(12)])
    phases = jab.frame_phases(jab.frame_count)
    assert phases == pytest.approx([i / 12 for i in range(12)])
    with pytest.raises(ValueError, match="source declares 12"):
        jab.frame_phases(11)

    doc = prepared.to_rig_document()
    phase, _ = doc.frame_sample("jab", 11, 12, phase_at_frame=jab.frame_phase)
    assert phase == phases[-1]
    assert doc.frame_time("jab", 11, 12) == 1.0


@pytest.mark.parametrize(
    "target, pose_id, frame",
    [
        (pointed_polygon, "humanoid/fighting_polygon/jab/contact", 5),
        (director, "humanoid/director/jab/contact", 2),
    ],
    ids=["polygon", "director"],
)
def test_pose_draft_saves_shared_source_and_refuses_a_stale_draft(tmp_path, target, pose_id, frame):
    original = CharacterMotionBinding.load(target.MOTION_PATH)
    character = original.character
    library = tmp_path / "motion"
    shutil.copytree(original.library_path.parent, library)
    bindings = {}
    for name in (character, "shared_reader"):
        path = tmp_path / "characters" / name / f"{name}.motion.json"
        path.parent.mkdir(parents=True)
        raw = json.loads(original.path.read_text())
        raw["character"] = name
        raw["rig"]["svg"] = str(original.rig_svg)
        raw["motion_library"] = str(library / original.library_path.name)
        path.write_text(json.dumps(raw))
        bindings[name] = path

    selected = bindings[character]
    draft = pose_draft(selected, pose_id)
    assert draft["affected_bindings"] == sorted(bindings)
    prepared = CharacterMotionBinding.load(selected).load_prepared()
    jab = prepared.library.clips["jab"]
    phase = next(key.at_s for key in jab.pose_keys if key.pose == pose_id) / jab.duration_s
    before = prepared.to_rig_document().render_at("jab", phase).tobytes()
    files = {path: path.read_bytes() for path in library.rglob("*.json")}
    output = tmp_path / "draft.json"
    output.write_text(json.dumps(draft))
    baseline = preview_pose_draft(output, "jab", frame)

    draft["state"]["bones"]["near_arm_u"]["rotation_deg"] += 7.5
    output.write_text(json.dumps(draft))
    preview = preview_pose_draft(output, "jab", frame)
    assert (preview.character, preview.clip, preview.frame, preview.frame_count) == (character, "jab", frame, jab.frame_count)
    assert preview.image.tobytes() != baseline.image.tobytes()
    assert all(path.read_bytes() == contents for path, contents in files.items())
    source = apply_pose_draft(output)
    assert source == Path(draft["source"])
    assert {path for path, contents in files.items() if path.read_bytes() != contents} == {source}
    after = CharacterMotionBinding.load(bindings["shared_reader"]).load_prepared()
    assert after.library.poses[pose_id].state.to_dict() == draft["state"]
    assert after.to_rig_document().render_at("jab", phase).tobytes() != before

    contents = source.read_bytes()
    with pytest.raises(ValueError, match="changed after the pose draft"):
        apply_pose_draft(output)
    with pytest.raises(ValueError, match="changed after the pose draft"):
        preview_pose_draft(output, "jab", frame)
    assert source.read_bytes() == contents

    output.write_text(json.dumps(pose_draft(selected, pose_id)))
    source_stamps = {path: path.stat().st_mtime_ns for path in files}
    rebuilt = preview_pose_draft(output, "jab", frame)
    repeat = preview_pose_draft(output, "jab", frame)
    assert preview.image.tobytes() == rebuilt.image.tobytes() == repeat.image.tobytes()
    assert all(path.stat().st_mtime_ns == stamp for path, stamp in source_stamps.items())


def test_renderer_projection_is_generated_from_motion_ir_and_contains_no_legacy_solver_language():
    for target in (pointed_polygon, pugnacious_polygon):
        doc = target._doc()
        assert doc.data["generated_projection"]["schema"] == "ambition-rigdoc-projection-v1"
        assert doc.ik_legs == []
        assert doc.ik_chains == []
        assert set(doc.clips) == set(target._prepared().library.clips)
        for clip in doc.clips.values():
            for spec in clip["channels"].values():
                assert "expr" not in spec
            assert not any(
                channel.startswith(("near_foot_", "far_foot_", "near_hand_", "far_hand_"))
                for channel in clip["channels"]
            )


@pytest.mark.parametrize("character", ["director", "director_boss"])
def test_director_dash_keeps_its_frame_space_when_svg_units_change(character, tmp_path):
    data = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer/data/characters"
    binding = CharacterMotionBinding.load(data / character / f"{character}.motion.json")
    baseline = binding.load_prepared()
    original_doc = baseline.to_rig_document()

    factor = 2.75
    svg = ET.parse(binding.rig_svg)
    root = svg.getroot()
    view_box = [float(value) for value in root.attrib["viewBox"].split()]
    root.set("viewBox", " ".join(str(factor * value) for value in view_box))
    group = ET.Element("{http://www.w3.org/2000/svg}g", transform=f"scale({factor})")
    group.extend(root)
    root[:] = [group]
    svg_path = tmp_path / f"{character}.svg"
    svg.write(svg_path, encoding="utf8")

    rescaled = replace(
        binding,
        rig_svg=svg_path,
        motion_to_rig=binding.motion_to_rig * factor,
        render=replace(binding.render, frame_px_per_rig_unit=binding.render.frame_px_per_rig_unit / factor),
    ).load_prepared()
    rescaled_doc = rescaled.to_rig_document()
    row = "dash_attack"
    dash = baseline.library.clips[row]
    distances = []
    for phase in (0.0, 0.19, 0.5, 0.79, 1.0):
        original_world, original_params = original_doc.solve(row, phase)
        rescaled_world, rescaled_params = rescaled_doc.solve(row, phase)
        distances.append(original_params["root_x"])
        for name, bone in original_world.items():
            assert rescaled_world[name].origin == pytest.approx(bone.origin, abs=1e-5)
            assert rescaled_world[name].angle == pytest.approx(bone.angle)
            assert rescaled_world[name].length == pytest.approx(bone.length)
        assert rescaled_params == pytest.approx(original_params)
        original_state = sample_clip_state(baseline.library, dash, phase * dash.duration_s)
        rescaled_state = sample_clip_state(rescaled.library, rescaled.library.clips[row], phase * dash.duration_s)
        assert rescaled_state.root.position == pytest.approx(tuple(value * factor for value in original_state.root.position))

    assert 0.0 < max(distances) - min(distances) < original_doc.frame["width"]
    for original_part, rescaled_part in zip(original_doc.data["parts"], rescaled_doc.data["parts"], strict=True):
        assert {**rescaled_part, "pivot": original_part["pivot"]} == original_part
        assert rescaled_part["pivot"] == pytest.approx(original_part["pivot"], abs=2e-6, rel=0)
    options = {"padding": 0, "frame_size": (original_doc.frame["width"], original_doc.frame["height"])}
    metrics = gameplay_body_metrics(original_doc, **options)
    assert metrics is not None
    assert gameplay_body_metrics(rescaled_doc, **options) == metrics


@pytest.mark.parametrize("factor", [0.0, -1.0, float("nan"), float("inf")])
def test_motion_binding_requires_a_positive_finite_conversion(factor):
    binding, _ = _bindings()
    with pytest.raises(ValueError, match="motion_to_rig"):
        replace(binding, motion_to_rig=factor)


@pytest.mark.parametrize("reflect", [False, True])
def test_motion_units_apply_to_named_and_inline_keys_overrides_and_tracks(reflect, tmp_path):
    from ambition_sprite2d_renderer.targets.characters import director

    baseline = CharacterMotionBinding.load(director.MOTION_PATH).load_prepared()
    (tmp_path / "poses").mkdir()
    (tmp_path / "clips").mkdir()
    manifest = tmp_path / "library.json"
    manifest.write_text(json.dumps({
        "schema": "ambition-motion-library-v1",
        "id": "unit-map",
        "rig_profile": baseline.rig.profile,
        "space": MOTION_SPACE_V1,
    }))
    pose = PoseDefinition(
        "translated",
        PoseState(root=Transform2D(position=(4.0, 6.0)),
                  bones={"near_arm_u": Transform2D(position=(2.0, 3.0), rotation_deg=10.0)}),
    )
    (tmp_path / "poses/translated.pose.json").write_text(json.dumps(pose.to_dict()))
    clip = ClipDefinition(
        id="translated", loop=False, duration_s=1.0, frame_count=2, frame_duration_ms=500,
        pose_keys=(
            ClipPoseKey(0.0, pose=pose.id, overrides={"root": {"position": [8.0, 10.0]}}),
            ClipPoseKey(1.0, state=PoseState(root=Transform2D(position=(12.0, 14.0)))),
        ),
        tracks=(
            ScalarTrack("bone.near_arm_u.position.x", (ScalarKey(0.0, 16.0),)),
            ScalarTrack("parameter.paint.position.x", (ScalarKey(0.0, 0.75),)),
        ),
    )
    (tmp_path / "clips/translated.clip.json").write_text(json.dumps(clip.to_dict()))

    same = baseline.rig.facing
    opposite = "east" if same == "west" else "west"
    binding = replace(
        baseline.binding, library_path=manifest, motion_to_rig=2.5,
        motion_source_facing=opposite if reflect else same,
    )
    prepared = binding.load_prepared()
    prepared_clip = prepared.library.clips[clip.id]
    sign = -1.0 if reflect else 1.0
    state = sample_clip_state(prepared.library, prepared_clip, 0.0)
    assert state.root.position == (20.0 * sign, 25.0)
    assert state.bones["near_arm_u"].position == (40.0 * sign, 7.5)
    assert state.bones["near_arm_u"].rotation_deg == 10.0 * sign
    assert state.parameters["paint.position.x"] == 0.75
    assert sample_clip_state(prepared.library, prepared_clip, 1.0).root.position == (30.0 * sign, 35.0)
    assert prepared.to_source_pose(prepared.library.poses[pose.id]).to_dict() == pose.to_dict()
    assert prepared.to_source_clip(prepared_clip).to_dict() == clip.to_dict()
    _, parameters = prepared.to_rig_document().solve(clip.id, 0.0)
    assert parameters["paint.position.x"] == 0.75


def test_a_clip_that_swaps_torsos_shows_exactly_one_on_every_frame():
    """A swap set is all-or-nothing per key, and silence reads as hidden.

    ⛔ The renderer falls back to a part's `opacity_default` only when the
    channel is ABSENT. The projection makes a channel present on EVERY key of a
    clip the moment one key mentions it, so a clip that turned the trunk for
    three frames left the other three with all torsos at zero — a fighter with
    a hole where his chest goes, in the published sheet, on frames nobody was
    looking at because they were the calm ones.

    Checked as a SUM rather than a presence: two torsos at once is the same
    authoring mistake wearing the opposite sign.
    """
    from ambition_sprite2d_renderer.targets.characters import (
        director,
        officer,
        pointed_polygon,
        pugnacious_polygon,
    )

    swap = ("torso_front_vis", "torso_side_vis", "torso_back_vis")
    for target in (director, officer, pointed_polygon, pugnacious_polygon):
        doc = target._doc()
        for name, clip in doc.clips.items():
            channels = {key: clip["channels"][key] for key in swap if key in clip["channels"]}
            if not channels:
                continue  # never turns the trunk; the default keeps it visible
            totals = [
                round(sum(track["keys"][index][1] for track in channels.values()), 4)
                for index in range(len(next(iter(channels.values()))["keys"]))
            ]
            assert totals == [1.0] * len(totals), (
                f"{doc.data['name']} {name}: torso visibility per frame {totals}"
            )
