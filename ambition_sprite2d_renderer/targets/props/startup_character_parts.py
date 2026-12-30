"""Publish dense part atlases for the character clips in the startup card."""

from pathlib import Path

from ...authoring.part_flipbook import build_rig_flipbook
from ...authoring.part_hierarchy import rig_track_parents
from ..characters import director, player_robot_v3 as robot

PUBLICATION_TIERS = ["full"]
SHEET_FILES = [
    "director_closeup_parts.ron",
    "director_closeup_parts.png",
    "player_robot_v3_closeup_parts.ron",
    "player_robot_v3_closeup_parts.png",
]

#: The card blends between clips that show Scout from the front and from the
#: side. His limbs turn on these joints, so they stay on the body between
#: the two views. The hips are the root.
ROBOT_TRACK_PARENTS = {
    "pelvis_front": "pelvis_back",
    "torso_back": "pelvis_back",
    "torso_front": "torso_back",
    "torso_profile": "torso_back",
    "neck_ring": "torso_back",
    "head": "neck_ring",
    "antenna_near": "head",
    "head_side": "head",
    "face_open": "head",
    "face_blink": "head",
} | {
    f"{side}_{child}": parent if parent in ("torso_back", "pelvis_back") else f"{side}_{parent}"
    for side in ("far", "near")
    for child, parent in (
        ("arm_u", "torso_back"), ("arm_l", "arm_u"), ("hand", "arm_l"),
        ("leg_u", "pelvis_back"), ("leg_l", "leg_u"), ("foot", "leg_l"),
    )
}


def _publish(out_dir, name, rows, render_frame, selected, feet, texel_scale, track_parents, tweens=()):
    rows = [row for row in rows if row[0] in selected]
    if {row[0] for row in rows} != selected:
        raise ValueError(f"{name} must publish all of {sorted(selected)}")

    def draw(clip, index, count):
        return render_frame(clip, index, count, scale=texel_scale, supersample=2)

    first_clip, count, _ = rows[0]
    size = draw(first_clip, 0, count).size
    flipbook = build_rig_flipbook(
        name, rows, draw, None, tuple(value * texel_scale for value in feet),
        size, [row for row in tweens if row in selected], track_parents=track_parents,
    )
    flipbook.texel_scale = texel_scale
    return list(flipbook.write(out_dir).values())


def render(out_dir, **_opts):
    out_dir = Path(out_dir)
    director_feet = director._body_metrics(*director._publication_frame_size())["feet_pixel"]
    robot_feet = robot.body_metrics(*robot.FRAME_SIZE)["feet_pixel"]
    # The robot renders without its gameplay sheet padding.
    pad_x, pad_y, _, _ = robot.PUBLISH_PADDING
    return _publish(
        out_dir, "director_closeup", director._doc().rows(), director.closeup_frame,
        {"casual_idle", "talk", "receive_low", "present_gift"}, (director_feet["x"], director_feet["y"]),
        texel_scale=16, track_parents=rig_track_parents([director._doc().data]),
    ) + _publish(
        out_dir, "player_robot_v3_closeup", robot.ROWS, robot.render_frame,
        {"idle", "walk", "item_hold", "grab_hold"}, (robot_feet["x"] - pad_x, robot_feet["y"] - pad_y),
        texel_scale=9, track_parents=ROBOT_TRACK_PARENTS, tweens=robot.TWEENED_ROWS,
    )
