"""Write the motion that Alice v3 keeps from v2: joint angles and effect strengths, one sample for each half frame.

    PYTHONPATH=. python scripts/extract_alice_v3_motion.py [RIG_DIR]

The source is the pose library of v2 (``_alice_v2_motion.py``). Change a pose there, or write the move in
``_alice_v3/moves.py``, which replaces the row. RIG_DIR can hold rigs that ``alice_v2.build`` made before.
"""
import json
import sys
import tempfile
from pathlib import Path

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.targets.characters import alice_v2

BONES = dict(torso="torso", head="head", nau="near_arm_u", nal="near_arm_l", fau="far_arm_u", fal="far_arm_l", nlu="near_leg_u",
             nll="near_leg_l", nlf="near_leg_foot", flu="far_leg_u", fll="far_leg_l", flf="far_leg_foot", grip="near_grip")
OUT = Path(alice_v2.__file__).resolve().parents[2] / "data" / "characters" / "alice_v3" / "motion.json"


def face_of(params):
    shown = [k for k, v in params.items() if k.startswith("face_eyes__") and v > 0.5]
    mouth = [k for k, v in params.items() if k.startswith("face_mouth__") and v > 0.5]
    return [shown[0][11:-4] if shown else "neutral", mouth[0].split("__")[2][:-4] if mouth else "rest"]


def main():
    from ambition_sprite2d_renderer.authoring.motion_review import gait_cycle_travel

    with tempfile.TemporaryDirectory() as tmp:
        where = Path(sys.argv[1]) if len(sys.argv) > 1 else None
        rigs = {p.name.split("alice_v2_")[-1].split("alice_")[-1].removesuffix(".rig.json"): p for p in where.glob("*.rig.json")} if where else \
            alice_v2.build(Path(tmp), rows=alice_v2.ROWS)
        docs = {k: RigDocument.load(Path(p)) for k, p in rigs.items()}
    views = next(iter(docs.values())).data["chargen"]["publish_views"]
    out = {}
    for name in alice_v2.ROWS:
        view = views.get(name)
        if view not in ("side", "front_3q") or name not in docs[view].clips:
            continue
        doc = docs[view]
        clip = doc.clips[name]
        n = int(clip["frames"])
        loop = bool(clip.get("loop", True))
        steps = 2 * n if loop else 2 * (n - 1)
        rows, fx, faces = [], {}, []
        for i in range(steps + 1):
            world, params = doc.solve(name, i / steps)
            hip = world["pelvis"].origin
            rows.append([round(v, 2) for v in (hip[0], hip[1], *(world[b].angle for b in BONES.values()))])
            faces.append(face_of(params))
            for key, value in params.items():
                if key.startswith(("fx.", "prop.")):
                    fx.setdefault(key, [0.0] * i).append(round(value, 3))
        out[name] = dict(view=view, frames=n, duration_ms=int(clip["duration_ms"]), loop=loop, joints=rows, faces=faces,
                         fx={k: v for k, v in fx.items() if any(x > 0.01 for x in v) or k == "prop.staff"})
        if name in ("walk", "run"):
            out[name]["travel"] = gait_cycle_travel(doc, name)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dict(joints=["hip_x", "hip_y", *BONES], clips=out), separators=(",", ":")) + "\n")
    print(OUT, len(out), "clips", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
