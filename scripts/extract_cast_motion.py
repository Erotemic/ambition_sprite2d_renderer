"""Write the motion that a redrawn character keeps from the old rigs: joint angles and faces, two samples for each frame.

    PYTHONPATH=. python scripts/extract_cast_motion.py [oiler_v2 oiler_buff_v2]

The output is ``data/characters/<name>/motion.json``. ``_cast/motion.py`` plays it on the new bones.
"""
import json
import sys
from pathlib import Path

from ambition_sprite2d_renderer.targets.characters import oiler, oiler_buff

BONES = dict(torso="torso", head="head", nau="near_arm_u", nal="near_arm_l", nah="near_arm_hand", fau="far_arm_u", fal="far_arm_l", fah="far_arm_hand",
             nlu="near_leg_u", nll="near_leg_l", nlf="near_leg_foot", flu="far_leg_u", fll="far_leg_l", flf="far_leg_foot")
VIEWS = {"oiler_front.rig.json": "front", "oiler_three_quarter.rig.json": "quarter", "oiler_side.rig.json": "side"}
DATA = Path(oiler.__file__).resolve().parents[2] / "data" / "characters"
SKIP = {"transform", "turnaround"}


def shown(params, prefix, default):
    on = [k[len(prefix):-4] for k, v in params.items() if k.startswith(prefix) and k.endswith("_vis") and v > .5]
    return on[0] if on else default


def oiler_source(row, i):
    name, clip = oiler.CLIP_SOURCE[row]
    return oiler._load_doc(name), clip, VIEWS[name]


def buff_source(row, i):
    try:
        doc, clip, _ = oiler_buff.frame_source(row, i)
        doc.clips[clip]
    except KeyError:                                 # the thin man lends what the buff rig does not have
        return oiler_source(row, i)
    return doc, clip, VIEWS[Path(doc.source_path).name]


CAST = {"oiler_v2": (oiler.BASE_ROWS, oiler_source), "oiler_buff_v2": (oiler_buff.BASE_ROWS, buff_source)}


def extract(name):
    rows, source = CAST[name]; clips = {}
    for row, frames, ms in rows:
        if row in SKIP: continue
        doc, clip, _ = source(row, 0); loop = bool(doc.clips[clip].get("loop", True)); steps = 2 * frames if loop else 2 * (frames - 1)
        joints, faces, views = [], [], []
        for k in range(steps + 1):
            t = k / steps; doc, clip, view = source(row, min(frames - 1, round(k / 2)))
            world, params = doc.solve(clip, t); cx, ground = doc.frame["center_x"], doc.frame["ground_y"]
            hip = world["pelvis"].origin; feet = [world[f"{s}_leg_foot"].origin[1] for s in ("near", "far")]
            joints.append([round(v, 2) for v in (hip[0] - cx, ground - hip[1], ground - max(feet), *(world[b].angle for b in BONES.values()))])
            faces.append(shown(params, "face_", "knowing")); views.append(view)
        clips[row] = dict(frames=frames, duration_ms=ms, loop=loop, joints=joints, faces=faces, views=views)
    out = DATA / name / "motion.json"; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(joints=["hip_x", "hip_height", "foot", *BONES], clips=clips), separators=(",", ":")) + "\n")
    print(out, len(clips), "clips", out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    for n in sys.argv[1:] or CAST: extract(n)
