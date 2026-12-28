"""Write the motion that the redrawn Fia keeps from her old rigs, one file for each way that she moves.

    PYTHONPATH=. python scripts/extract_fia_motion.py SCRATCH_DIR [fia fia_void fia_descent_void]

Her touched and powered looks move as ``fia``. A view that ends in ``~`` is drawn mirrored: she turns her back in some moves.
"""
import json
import sys
from pathlib import Path

from ambition_sprite2d_renderer.targets.characters import fia
from ambition_sprite2d_renderer.targets.characters._fia_attack_motion_fx import facing_at, view_at

BONES = dict(torso="torso", head="head", nau="near_arm_u", nal="near_arm_l", nah="near_arm_hand", fau="far_arm_u", fal="far_arm_l", fah="far_arm_hand",
             nlu="near_leg_u", nll="near_leg_l", nlf="near_leg_foot", flu="far_leg_u", fll="far_leg_l", flf="far_leg_foot")
VIEWS = {"front": "front", "front_3q": "quarter", "side": "side", "back_3q": "back", "back": "back"}
OUT = Path(fia.__file__).resolve().parents[2] / "data" / "characters"


def main(scratch, target):
    sheet = fia._make_sheet(target, Path(scratch) / target); clips = {}
    for row, frames, ms in sheet.rows():
        if "~" in row or row in fia.FIA_COMPOSED or row == "transform": continue
        default = sheet.views[row]; base = sheet.docs[default]; clip = base.clips[row]; loop = bool(clip.get("loop", True)); n = 2 * frames if loop else 2 * frames - 1
        joints, faces, views = [], [], []
        for k in range(n + 1 if loop else n):
            i = k % n; t = base.frame_time(row, i, n); facing = facing_at(clip, t); flip = False
            if facing is not None: key, flip = facing; doc = ((sheet.mirrored_docs or sheet.docs) if flip else sheet.docs)[key]
            else: key = view_at(clip, t, default, [v for v, d in sheet.docs.items() if row in d.clips]); doc = sheet.docs[key]
            t, lift = doc.frame_sample(row, i, n); channels = doc.sample(row, t)
            world, _ = doc.solve(row, t, channel_overrides=doc.lowered(row, t, lift, sampled_channels=channels) if lift else None, sampled_channels=channels)
            cx, ground = doc.frame["center_x"], doc.frame["ground_y"]; hip = world["pelvis"].origin
            joints.append([round(v, 2) for v in (hip[0] - cx, ground - hip[1], ground - max(world[f"{s}_leg_foot"].origin[1] for s in ("near", "far")), *(world[b].angle for b in BONES.values()))])
            on = [c for c, v in channels.items() if c.endswith("_vis") and c.startswith(("face_", "expr", "eye")) and v > .5]
            faces.append(on[0] if on else "calm"); views.append(VIEWS[key] + ("~" if flip else ""))
        clips[row] = dict(frames=frames, duration_ms=ms, loop=loop, joints=joints, faces=faces, views=views)
    out = OUT / "fia_v4" / f"{target}.json"; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(joints=["hip_x", "hip_height", "foot", *BONES], clips=clips), separators=(",", ":")) + "\n"); print(out.name, len(clips), "clips", out.stat().st_size // 1024, "KB", sorted({f for c in clips.values() for f in c["faces"]}), sorted({v for c in clips.values() for v in c["views"]}))
    print(clips["idle"]["joints"][0], clips["jab"]["joints"][5])


if __name__ == "__main__":
    for t in sys.argv[2:] or ("fia", "fia_void", "fia_descent_void"): main(sys.argv[1], t)
