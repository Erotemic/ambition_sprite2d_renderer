"""The goblin's fighter contract.

The runtime-facing promises: every applicable fighter-motion category
resolves to a row the generator can draw; the rows the goblin published
before its moveset keep their names, frame counts and durations; the base
config publishes every row and binds only rows it publishes; and each
strike row publishes a hit volume measured from the pose.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from ambition_sprite2d_renderer.authoring.fighter_motion_catalog import (
    applicable_categories,
    validate_motion_coverage,
)
from ambition_sprite2d_renderer.authoring.sheet import build_spritesheet
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.registry.character_generators import get_generator
from ambition_sprite2d_renderer.targets.characters import _goblin_moves as moves
from ambition_sprite2d_renderer.targets.characters._goblin_motion import (
    APPLICABLE_MOTION_SCOPES,
    FIGHTER_MOTION_COVERAGE,
    GOBLIN_LOOPS,
    GOBLIN_ROWS,
    LEGACY_ROWS,
)

CONFIG = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "configs" / "goblin.yaml"
ROW_NAMES = [name for name, _frames, _ms in GOBLIN_ROWS]


def test_goblin_covers_every_current_applicable_motion_category():
    assert set(FIGHTER_MOTION_COVERAGE) == applicable_categories(APPLICABLE_MOTION_SCOPES)
    validate_motion_coverage(
        row_names=set(ROW_NAMES),
        coverage=FIGHTER_MOTION_COVERAGE,
        scopes=APPLICABLE_MOTION_SCOPES,
        character="goblin",
    )


def test_goblin_keeps_its_legacy_rows_and_their_timing():
    anims = get_generator("goblin").animations()
    for name, frames, ms in LEGACY_ROWS:
        assert anims[name] == {"frames": frames, "duration_ms": ms}, name


def test_every_goblin_row_has_a_pose():
    assert len(ROW_NAMES) == len(set(ROW_NAMES))
    # The chair rows move between each goblin's own rest and its seat, so the
    # generator poses them.
    seated = {"chair_sit_down", "chair_sit_idle", "chair_stand_up"}
    assert set(moves.CLIPS) | seated == set(ROW_NAMES)
    gen = get_generator("goblin")
    assert GOBLIN_LOOPS <= set(ROW_NAMES)
    for name, frames, _ms in GOBLIN_ROWS:
        for i in range(frames):
            if name in seated:
                drawn = gen.pose_for_animation(name, i, frames)
                pose = {"nleg": drawn.nleg, "fleg": drawn.fleg}
            else:
                pose = moves.pose(name, moves.clip_time(name, i, frames))
            for leg in ("nleg", "fleg"):
                assert pose[leg][0] in ("g", "a", "mix"), (name, i, leg)


def test_goblin_config_binds_only_published_rows():
    cfg = yaml.safe_load(CONFIG.read_text())
    assert set(cfg["animations"]) <= set(ROW_NAMES)
    for key, binding in cfg["animation_bindings"].items():
        assert binding["animation"] in cfg["animations"], key


def test_goblin_strikes_publish_measured_hit_volumes():
    generator = get_generator("goblin")
    generator.sample_spec(CharacterJob.load(CONFIG))
    boxes = generator.attack_hitboxes((256, 256))
    for row in ("slash", "jab", "jab_3", "smash_forward", "smash_up", "smash_down", "air_forward", "air_back",
                "air_neutral", "air_up", "air_down",
                "shiv_lunge", "throw_up", "throw_down", "goblin_frenzy", "scramble_leap", "dive_stomp"):
        box = boxes[row]
        assert box["active_frames"], row
        samples = [shape for shape in box.get("frames", [box]) if shape]
        assert samples, row
        for shape in samples:
            assert len(shape["poly"]) >= 3, row
            bounds = shape["bbox"]
            w, h = (bounds["w"], bounds["h"]) if isinstance(bounds, dict) else bounds[2:]
            assert w > 0 and h > 0, row
    # A forward strike lands ahead of the goblin's body (centre x 60 of 128),
    # a back air behind it.
    assert boxes["slash"]["bbox"][0] + boxes["slash"]["bbox"][2] > 60 * 2
    back = boxes["air_back"]
    assert back["active_frames"] == [2, 3]
    for frame in back["active_frames"]:
        assert max(x for x, _ in back["frames"][frame]["poly"]) < 60 * 2

    low = boxes["smash_down"]
    front, *_, rear = low["active_frames"]
    assert min(x for x, _ in low["frames"][front]["poly"]) > 60 * 2
    assert max(x for x, _ in low["frames"][rear]["poly"]) < 60 * 2

    flail = boxes["scrap_flail"]
    frames = flail["frames"]
    first, *_, last = flail["active_frames"]
    assert [index for index, shape in enumerate(frames) if shape] == flail["active_frames"]
    assert max(x for x, _ in frames[first]["poly"]) < 60 * 2
    assert max(x for x, _ in frames[last]["poly"]) > 60 * 2


def test_goblin_flail_sheet_keeps_the_active_frame_geometry():
    job = CharacterJob.load(CONFIG)
    job.animations = ["idle", "scrap_flail"]
    _, manifest = build_spritesheet(job)
    strike = manifest["body_metrics"]["animations"]["scrap_flail"]
    frames = strike["hitbox"]["frames"]
    row = next(row for row in manifest["rows"] if row["animation"] == "scrap_flail")
    assert len(frames) == row["frame_count"]
    assert strike["frame_duration_secs"] == row["duration_secs"]
    assert [i for i, frame in enumerate(frames) if frame] == [4, 5, 6, 7]
