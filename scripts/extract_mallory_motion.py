"""Write the motion that the redrawn Mallory keeps from her old rig: joint angles, faces and hands, two samples for each frame.

    PYTHONPATH=. python scripts/extract_mallory_motion.py RIG_DIR [mallory_malice | mallory_heart_of_gold]

``RIG_DIR`` keeps the rigs of ``mallory_analyst``. They are made (some minutes) if they are not there yet. The output is
``data/characters/mallory_v2/motion.json``. With the name of a powered form it is ``data/characters/NAME_v2/motion.json``, and only
the rows that the form does not share with her base form (``OWN``). A view that ends in ``~`` is drawn mirrored.
"""
import importlib
import json
import sys
from pathlib import Path

from ambition_sprite2d_renderer.chargen import sheets
from ambition_sprite2d_renderer.chargen.combat_turn import facing_at, view_at
from ambition_sprite2d_renderer.targets.characters import mallory_analyst

BONES = dict(torso="torso", head="head", nau="near_arm_u", nal="near_arm_l", nah="near_arm_hand", fau="far_arm_u", fal="far_arm_l", fah="far_arm_hand",
             nlu="near_leg_u", nll="near_leg_l", nlf="near_leg_foot", flu="far_leg_u", fll="far_leg_l", flf="far_leg_foot")
VIEWS = {"front": "front", "front_3q": "quarter", "side": "side", "back_3q": "back", "back": "back"}
OWN = ("transform", "chaos_invocation", "heart_invocation", "probability_seed_cast", "probability_seed_hold", "probability_ward_cast", "probability_field_cast")
OUT = Path(mallory_analyst.__file__).resolve().parents[2] / "data" / "characters" / "mallory_v2" / "motion.json"


def rigs(folder, end="", name="mallory"):
    return {v: p for v in VIEWS if (p := Path(folder) / f"{name}_{v}{end}.rig.json").exists()}


def hand(channels, side):
    """What the old hand did: "open", "rest" or "fist"."""
    on = [name for name, key in (("open", "open"), ("rest", "relaxed")) if channels.get(f"{side}_hand_{key}_vis", 0) > .5]
    return on[0] if on else "fist"


def main(folder, form=None):
    name = form or "mallory"; source = importlib.import_module(f"ambition_sprite2d_renderer.targets.characters.{form}") if form else mallory_analyst
    rows = tuple(r for r in source.ROWS if not form or (r if isinstance(r, str) else r[0]) in (*OWN, "idle")); out = OUT.parents[1] / f"{form}_v2" / OUT.name if form else OUT
    if len(rigs(folder, "_mirrored", name)) < len(VIEWS): source.write(folder, rows=rows)
    sheet = sheets.RiggedCharacter(rigs(folder, name=name), rows, rigs(folder, "_mirrored", name)); clips = {}
    for row, frames, ms in sheet.rows():
        if "~" in row or row in sheets.COMPOSED or form and row not in OWN: continue
        default = sheet.views[row]; base = sheet.docs[default]; clip = base.clips[row]; loop = bool(clip.get("loop", True)); n = 2 * frames if loop else 2 * frames - 1
        joints, faces, views, hands = [], [], [], []
        for k in range(n + 1 if loop else n):
            i = k % n; t = base.frame_time(row, i, n); facing = facing_at(clip, t); flip = False
            if facing is not None: key, flip = facing; doc = (sheet.mirrored_docs if flip else sheet.docs)[key]
            else: key = view_at(clip, t, default, [v for v, d in sheet.docs.items() if row in d.clips]); doc = sheet.docs[key]
            t, lift = doc.frame_sample(row, i, n); channels = doc.sample(row, t)
            world, _ = doc.solve(row, t, channel_overrides=doc.lowered(row, t, lift, sampled_channels=channels) if lift else None, sampled_channels=channels)
            cx, ground = doc.frame["center_x"], doc.frame["ground_y"]; hip = world["pelvis"].origin
            joints.append([round(v, 2) for v in (hip[0] - cx, ground - hip[1], ground - max(world[f"{s}_leg_foot"].origin[1] for s in ("near", "far")), *(world[b].angle for b in BONES.values()))])
            on = [c for c, v in channels.items() if c.endswith("_vis") and c.startswith(("face_", "expr", "eye")) and v > .5]
            faces.append(on[0] if on else "calm"); views.append(VIEWS[key] + ("~" if flip else "")); hands.append([hand(channels, "near"), hand(channels, "far")])
        clips[row] = dict(frames=frames, duration_ms=ms, loop=loop, joints=joints, faces=faces, views=views, hands=hands)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(joints=["hip_x", "hip_height", "foot", *BONES], clips=clips), separators=(",", ":")) + "\n")
    print(out, len(clips), "clips", out.stat().st_size // 1024, "KB", sorted({f for c in clips.values() for f in c["faces"]}), sorted({v for c in clips.values() for v in c["views"]}))


if __name__ == "__main__": main(*sys.argv[1:])
