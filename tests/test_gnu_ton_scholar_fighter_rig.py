"""Renderer-facing invariants for the scholar's second, fighter rig.

Art choices (specific colors, silhouette, row inventory) remain visual review
work.  These tests check that the two rigs share one art authority, publication
and IK work, and authored movement actually changes the resulting skeleton.
"""
from __future__ import annotations

import math
from pathlib import Path

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.registry.discovery import discover_module_targets

PACKAGE = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer"
ROOT = PACKAGE.parent
FIGHTER = PACKAGE / "targets/characters/rigged/gnu_ton_scholar_fighter.rig.json"
BOSS = PACKAGE / "targets/characters/rigged/gnu_ton_scholar_villain.rig.json"


def rigs():
    return RigDocument.load(BOSS), RigDocument.load(FIGHTER)


def test_fighter_is_registered_and_binds_exactly_the_boss_art_and_skeleton():
    boss, fighter = rigs()
    assert "gnu_ton_scholar_fighter" in discover_module_targets().targets
    assert boss.svg_source == fighter.svg_source
    assert boss.parts == fighter.parts
    assert boss.bones == fighter.bones
    assert boss.ik_legs == fighter.ik_legs
    assert fighter.frame["width"] >= boss.frame["width"]
    assert fighter.frame["height"] >= boss.frame["height"]
    assert {"near_hand", "far_hand", "head", "tail_near", "tail_far"} <= {
        bone["name"] for bone in fighter.bones
    }


def test_fighter_has_runtime_family_coverage_without_rewriting_boss_clips():
    boss, fighter = rigs()
    # Families the engine / Smash-style fighter presentation needs to select.
    # No exact counts: authored poses and timing may continue to be iterated.
    families = (
        {"idle", "walk", "run", "crouch", "jump", "fall", "land"},
        {"shield_raise", "shield_hold", "shield_release", "parry", "air_dodge"},
        {"jab", "dash_attack", "smash_forward", "smash_up", "smash_down"},
        {"air_neutral", "air_forward", "air_back", "air_up", "air_down"},
        {"special_neutral", "special_side", "special_up", "special_down"},
        {"grab", "grab_hold", "throw_forward", "throw_back", "throw_up", "throw_down"},
        {"hit", "launch", "tumble", "prone", "getup", "death"},
        {"ledge_grab", "ledge_getup", "ledge_roll", "ledge_getup_attack"},
    )
    assert all(family <= set(fighter.clips) for family in families)
    assert {"rest", "point", "conduct", "invoke", "hit", "death",
            "brace", "tumble", "dazed", "climb"} <= set(boss.clips)


def test_foot_ik_and_airborne_modes_produce_distinct_world_positions():
    _boss, fighter = rigs()
    idle, _ = fighter.solve("idle", 0.0)
    run, _ = fighter.solve("run", 0.25)
    jump, _ = fighter.solve("jump", 0.5)
    for side in ("near", "far"):
        ankle = f"{side}_foot"
        assert ankle in idle and ankle in run and ankle in jump
        assert math.dist(idle[ankle].origin, run[ankle].origin) > 2
        assert jump[ankle].origin[1] < idle[ankle].origin[1] - 2


def test_attacks_have_real_windup_and_active_limb_displacement():
    _boss, fighter = rigs()
    for attack, bone in (
        ("smash_forward", "near_hand"),
        ("smash_up", "near_hand"),
        ("smash_down", "near_hand"),
        ("air_forward", "near_hand"),
        ("throw_back", "far_hand"),
    ):
        start, _ = fighter.solve(attack, 0.0)
        active, _ = fighter.solve(attack, 0.5)
        distance = math.dist(start[bone].origin, active[bone].origin)
        assert distance > 5, (attack, bone, distance)


def test_props_and_expressions_switch_without_creating_new_arm_bones():
    _boss, fighter = rigs()
    neutral = fighter.solve("idle", 0.5)[1]
    casting = fighter.solve("special_neutral", 0.5)[1]
    grabbing = fighter.solve("grab_hold", 0.5)[1]
    shielding = fighter.solve("shield_hold", 0.5)[1]
    assert neutral["prop.quill"] == neutral["prop.book"] == 1.0
    assert casting["prop.book"] == 0.0
    assert casting["prop.book_open"] == 1.0
    assert grabbing["prop.quill"] == grabbing["prop.book"] == 0.0
    assert shielding["prop.book"] == 1.0
    assert all(part["bone"] in {b["name"] for b in fighter.bones}
               for part in fighter.parts)


def test_looping_fighter_pose_transitions_have_seam_safe_root_motion():
    _boss, fighter = rigs()
    for row in ("idle", "walk", "run", "crouch", "fall", "shield_hold"):
        clip = fighter.clips[row]
        assert clip["loop"]
        start_params = fighter.solve(row, 0.0)[1]
        end_params = fighter.solve(row, 1.0)[1]
        for channel in ("root_x", "root_y", "pelvis", "torso"):
            assert abs(start_params[channel] - end_params[channel]) < 0.01, (row, channel)


def test_specials_have_distinct_implement_poses_and_gravity_dive():
    _boss, fighter = rigs()
    assert "special_air_down" in fighter.clips
    for t in (0.1, 0.2):
        guard = fighter.solve("special_down", t)[1]
        assert guard["prop.book"] == 1.0 and guard["prop.book_open"] == 0.0
        assert guard["bone.far_hand.z"] == 0.0
    release = fighter.solve("special_down", 0.45)[1]
    assert release["bone.far_hand.z"] == 0.0
    flash = fighter.solve("special_neutral", 0.424)[1]
    assert flash["prop.book"] == 0.0 and flash["prop.book_open"] == 1.0
    assert flash["bone.far_hand.z"] == 0.0
    dive, dive_params = fighter.solve("special_air_down", 0.354)
    aerial, _ = fighter.solve("air_down", 0.335)
    assert abs(dive_params["root_x"]) < 1e-4
    assert abs(dive_params["root_y"]) < 1e-4
    assert math.dist(dive["near_hand"].origin, aerial["near_hand"].origin) > 10
    assert dive["near_foot"].origin[1] > aerial["near_foot"].origin[1] + 5



def test_scholar_book_has_stable_grip_and_depth_in_all_clips():
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts, visible_parts
    from ambition_sprite2d_renderer.authoring.part_hierarchy import rig_track_parents
    paths = (BOSS, FIGHTER, FIGHTER.with_name("gnu_ton_scholar_boss.rig.json"))
    for path in paths:
        doc = RigDocument.load(path)
        parts = {part["name"]: part for part in doc.parts}
        book = [part for name, part in parts.items() if name.startswith("principia_")]
        fist = parts["far_hand_fist"]
        assert all(part["bone"] == fist["bone"] == "far_hand" and part["pivot"] == fist["pivot"] for part in book)
        parents = rig_track_parents([doc.data])
        assert all(parents[part["name"]] == "far_hand_fist" for part in book)
        for row in doc.clips:
            for i in range(17):
                params = doc.sample(row, i / 16)
                assert all(params.get(f"bone.{bone}.z", 0) == 0 for bone in ("far_arm_u", "far_arm_l", "far_hand")), (row, i)
                closed, opened = params["prop.book"], params["prop.book_open"]
                assert closed in (0.0, 1.0) and opened in (0.0, 1.0) and closed + opened <= 1, (row, i)
                ordered = ordered_parts(visible_parts(doc.parts, doc.features), params)
                z = {part["name"]: k for k, part in enumerate(ordered)}
                assert z["torso_coat"] < z["far_arm_lower"] < z["far_cuff"]
                assert all(z["far_cuff"] < z[part["name"]] < z["far_hand_fist"] < z["head_face"] for part in book)


def test_scholar_hips_own_coat_and_knees_bend_forward():
    doc = RigDocument.load(BOSS)
    bones = {bone["name"]: bone for bone in doc.bones}
    assert all(bones[name]["parent"] == "pelvis" for name in ("tail_far", "tail_near"))
    assert all(leg["bend"] == 1.0 for leg in doc.ik_legs)
    rest, params = doc.solve("rest", 0)
    leaned, _ = doc.solve("rest", 0, channel_overrides={"torso": 35.0})
    for tail in ("tail_far", "tail_near"):
        assert math.dist(rest[tail].origin, leaned[tail].origin) < 1e-6
        assert abs(rest[tail].angle - leaned[tail].angle) < 1e-6
    # Both knees sit ahead of the hip-to-ankle segment in this 3/4 view.
    for side in ("far", "near"):
        hip, knee, ankle = [rest[f"{side}_{bone}"].origin for bone in ("leg_u", "leg_l", "foot")]
        u = (knee[1] - hip[1]) / (ankle[1] - hip[1])
        assert knee[0] > hip[0] + u * (ankle[0] - hip[0]), side


def test_book_stays_upright_during_ordinary_locomotion():
    doc = RigDocument.load(FIGHTER)
    for row in ("idle", "walk", "run", "crouch_walk"):
        angles = []
        for i in range(33):
            world, _ = doc.solve(row, i / 32)
            angles.append((world["far_hand"].angle + 180) % 360 - 180)
        assert max(angles) - min(angles) <= 4.1, (row, angles)


def test_book_presentation_depth_keeps_both_arms_and_grip_coherent():
    """Every guard frame uses a fixed, complete sleeve/cuff/prop stack.

    A stable book-to-hand transform alone does not ensure a visible guard:
    the other arm used to cut across its cover, and the coat hid the elbow.
    """
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts, visible_parts

    guard_rows = {"shield_raise", "shield_hold", "shield_hit", "shield_release",
                  "parry", "special_neutral", "special_down"}
    book = ("principia_open_cover", "principia_open_left", "principia_open_right",
            "principia_book")
    quill_arm = ("near_arm_upper", "near_arm_lower", "near_cuff", "quill", "near_hand_fist")
    stack = ("torso_coat", "coat_pin", "far_arm_upper", *quill_arm,
             "far_arm_lower", "far_cuff", *book, "far_hand_fist", "wig_back_mass", "head_face")
    for path in (FIGHTER, FIGHTER.with_name("gnu_ton_scholar_boss.rig.json")):
        doc = RigDocument.load(path)
        for row in guard_rows & doc.clips.keys():
            for i in range(65):
                params = doc.sample(row, i / 64)
                parts = ordered_parts(visible_parts(doc.parts, doc.features), params)
                ranks = {p["name"]: j for j, p in enumerate(parts)}
                assert all(ranks[a] < ranks[b] for a, b in zip(stack, stack[1:])), (row, i)
                assert all(params[f"bone.{bone}.z"] == -31.5
                           for bone in ("near_arm_u", "near_arm_l", "near_hand")), (row, i)
                assert params["prop.book"] + params["prop.book_open"] == 1.0, (row, i)
        # Ordinary attacks retain their original foreground quill policy.
        for row in ("idle", "jab"):
            params = doc.sample(row, 0.5)
            parts = ordered_parts(visible_parts(doc.parts, doc.features), params)
            ranks = {p["name"]: j for j, p in enumerate(parts)}
            assert ranks["head_face"] < ranks["near_arm_upper"] < ranks["near_hand_fist"]


def test_guard_depth_can_change_at_stance_boundaries_without_visual_pop():
    """The whole arm switches policy only when its two renderings agree."""
    from PIL import ImageChops

    doc = RigDocument.load(FIGHTER)
    normal = {f"bone.{bone}.z": 0.0 for bone in ("near_arm_u", "near_arm_l", "near_hand")}
    for row, t in (("shield_raise", 0.0), ("shield_release", 1.0),
                   ("special_neutral", 0.0), ("special_neutral", 1.0),
                   ("special_down", 1.0), ("parry", 0.0), ("parry", 1.0)):
        guard = doc.render_at(row, t, scale=1, supersample=2)
        ordinary = doc.render_at(row, t, scale=1, supersample=2,
                                 solved=doc.solve(row, t, channel_overrides=normal))
        assert ImageChops.difference(guard, ordinary).convert("RGB").getbbox() is None, (row, t)
        assert ImageChops.difference(guard.getchannel("A"), ordinary.getchannel("A")).getbbox() is None, (row, t)


def test_consolidated_publication_preserves_every_distinct_pose():
    from ambition_sprite2d_renderer.targets.characters.gnu_ton_scholar_fighter import (
        load_consolidated_doc, scholar_row_documents, SUPPORT_RIG,
    )
    fighter = RigDocument.load(FIGHTER)
    rider = RigDocument.load(SUPPORT_RIG)
    merged = load_consolidated_doc()
    assert all(merged.clips[row] == clip for row, clip in fighter.clips.items())
    assert all(merged.clips["boss_tumble" if row == "tumble" else row] == clip
               for row, clip in rider.clips.items())
    assert set(merged.clips) == set(fighter.clips) | set(rider.clips) | {"boss_tumble"}
    assert merged.clips["boss_tumble"] != merged.clips["tumble"]
    owners = scholar_row_documents(merged)
    assert set(owners) == set(merged.clips) | {"idle_front", "idle_back"}
    assert {name for name in discover_module_targets().targets
            if name.startswith("gnu_ton_scholar_")} == {merged.name}
