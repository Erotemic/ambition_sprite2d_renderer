"""Prepare the Perfect Cellular Automaton from its SVG and motion sources."""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

from ...authoring.fighter_motion_catalog import (
    invert_rotation_channel, materialize_motion_rows, validate_motion_coverage,
)
from ...authoring.motion_ir import RenderBinding, load_svg_rig_definition, project_rig_geometry
from ...authoring.rigdoc import RigDocument
from .pca_combat_authoring import combat_channels, reaction_clips
from .pca_gameplay import RENDER_SCALE, RIG_SIZE
from .pca_motion import (
    APPLICABLE_MOTION_SCOPES, FIGHTER_MOTION_COVERAGE, LOOPING_ROWS,
    PCA_ANIMATION_BINDINGS, PCA_ROWS, POSE_ALIASES,
)


NAME = "perfect_cellular_automaton"
ROOT = Path(__file__).resolve().parents[3]
SVG = ROOT / "assets/perfect-cellular-automaton/PCA-multiview.svg"
MOTION = SVG.with_name("PCA-motion.json")
PROJECTION = ROOT / "generated/review/pca/perfect_cellular_automaton.rig.json"
FRAME_PX_PER_SVG_UNIT = 0.184275 * 96.0 / 25.4


def revision(path: Path) -> tuple[int, int, int]:
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size


def prepare_geometry(svg: Path = SVG) -> dict:
    rig = load_svg_rig_definition(svg, view_id="three_quarter")
    ankles = {side: rig.bone_by_id[f"{side}_leg_foot"] for side in ("near", "far")}
    floor_x, floor_y = rig.root_anchor
    ankle_y = sum(ankle.origin[1] for ankle in ankles.values()) / len(ankles)
    scale = FRAME_PX_PER_SVG_UNIT
    render = RenderBinding(*RIG_SIZE, (64.0, 176.0), scale, 4, RENDER_SCALE,
                           round((floor_y - ankle_y) * scale, 3))
    data = project_rig_geometry(rig, render)
    data["svg_source"]["scale"] = round(data["svg_source"]["scale"], 6)
    # Keep the precision of the published frame and bind pivots.
    for bone in data["bones"]:
        bone["offset"] = [round(value, 3) for value in bone["offset"]]
        bone["length"] = round(bone["length"], 3)
        bone["rest_angle"] = round(bone["rest_angle"], 3)
    for part in data["parts"]:
        part["pivot"] = [round(value, 2) for value in part["pivot"]]
    parts = {part["name"]: part for part in data["parts"]}
    data["ik_legs"] = [
        {"upper": f"{side}_leg_u", "lower": f"{side}_leg_l", "foot": ankle.id,
         "channel_prefix": f"{side}_foot", "rest_x": round((ankle.origin[0] - floor_x) * scale, 3),
         "rest_lift": round((ankle_y - ankle.origin[1]) * scale, 3),
         "rest_pitch": parts[ankle.id]["rest_angle"], "bend": 1.0}
        for side, ankle in ankles.items()
    ]
    return data


def prepare_clips(source: dict) -> dict:
    validate_motion_coverage(row_names=[name for name, _, _ in PCA_ROWS],
                             coverage=FIGHTER_MOTION_COVERAGE, scopes=APPLICABLE_MOTION_SCOPES,
                             character=NAME)
    authored = source["clips"]
    combat = combat_channels()
    reactions = reaction_clips()
    for name, clip in authored.items():
        if name in reactions:
            raise ValueError(f"{name}: the reaction program supplies this clip. Use channel_overrides.")
        overlap = clip["channels"].keys() & combat.get(name, {}).keys()
        if overlap:
            raise ValueError(f"{name}: the combat program supplies {sorted(overlap)}. Use channel_overrides.")
    clips = materialize_motion_rows(rows=PCA_ROWS, clips=authored | reactions, aliases=POSE_ALIASES,
                                    looping_rows=LOOPING_ROWS, character=NAME, keep_extra=True)
    # Open the hands on the first turn. Separate them as the long axis rises.
    times = (0, .16, .31, .49, .69, .84, 1)
    for channel, values in {
        "near_arm_u": (0, -55, -83, -124, -83, -55, 0),
        "near_arm_l": (0, -55, -17, -19, -17, -55, 0),
        "near_arm_hand": (0, 17, -12, 18, -12, 17, 0),
        "far_arm_u": (0, -28, -50, -20, -50, -28, 0),
        "far_arm_l": (0, -42, -18, -14, -18, -42, 0),
        "far_arm_hand": (0, -8, 10, -6, 10, -8, 0),
        "root_x": (0, -2, -4, 4, -4, -2, 0),
        "torso": (0, 6, -7, 9, -7, 6, 0),
        "head": (0, -5, 7, -13, 7, -5, 0),
    }.items():
        clips["svd"]["channels"][channel] = {"keys": [[t, v, "smooth"] for t, v in zip(times, values)]}
    if "roll_back" not in authored:
        clips["roll_back"] = invert_rotation_channel(clips["roll_back"], "pelvis")
    for name, channels in combat.items():
        clips[name]["channels"].update(channels)
        clips[name]["loop"] = False
    for name, channels in source.get("channel_overrides", {}).items():
        if name not in clips:
            raise ValueError(f"Override names unknown clip {name!r}")
        unknown = channels.keys() - clips[name]["channels"].keys()
        if unknown:
            raise ValueError(f"{name}: override names unknown channels {sorted(unknown)}")
        clips[name]["channels"].update(channels)
    return clips


@lru_cache(maxsize=2)
def _prepared_motion(path: Path, source_revision: tuple[int, int, int]) -> tuple[dict, dict]:
    del source_revision
    source = json.loads(path.read_text(encoding="utf8"))
    if source.get("schema") != "ambition.pca_motion.v1":
        raise ValueError(f"Unsupported PCA motion source: {path}")
    metadata = source["actor_metadata"]
    metadata["animation_bindings"] = {key: dict(value) for key, value in PCA_ANIMATION_BINDINGS.items()}
    return prepare_clips(source), metadata


def prepared_motion(path: Path = MOTION) -> tuple[dict, dict]:
    return _prepared_motion(path, revision(path))


def prepare_document(svg: Path = SVG, motion: Path = MOTION) -> RigDocument:
    clips, metadata = prepared_motion(motion)
    data = dict(name=NAME, **prepare_geometry(svg), palette={},
                clips=deepcopy(clips), actor_metadata=deepcopy(metadata),
                sprite_tuning={"collision_scale": 2.4},
                generated_projection={"schema": "ambition.pca_rig_projection.v1",
                                      "source": str(svg), "motion": str(motion)})
    return RigDocument(data, source_path=svg)


def main(argv: list[str] | None = None) -> None:
    import argparse
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Write a rig for review").add_argument("--out", type=Path, default=PROJECTION)
    commands.add_parser("validate", help="Draw the rest pose")
    debug = commands.add_parser("debug", help="Draw a clip with its bone guides")
    debug.add_argument("clips", nargs="+")
    debug.add_argument("--scale", type=int, default=2)
    args = parser.parse_args(argv)
    doc = prepare_document()
    if args.command == "build":
        from ...publication_store import write_json

        out = args.out.resolve()
        doc.svg_source["path"] = os.path.relpath(SVG, out.parent)
        write_json(out, doc.data)
        print(out)
        return
    out = PROJECTION.parent
    out.mkdir(parents=True, exist_ok=True)
    if args.command == "validate":
        doc.data["ik_legs"] = []
        doc.render_at("idle", 0.0).save(out / "rest.png")
        return
    from ...authoring.debug_overlay import render_clip_strip

    for clip in args.clips:
        render_clip_strip(doc, clip, scale=args.scale).save(out / f"debug_{clip}.png")


if __name__ == "__main__":
    main()
