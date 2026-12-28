"""Write the motion that Bob v2 keeps from v1: joint angles and effect strengths, two samples for each frame.

    PYTHONPATH=. python scripts/extract_bob_v2_motion.py

The source is the rigs of v1 (``rigged/bob``, made by ``build_bob_rig.py``). Write a new move in ``_bob_v2/moves.py``,
which replaces the row.
"""
import json
from pathlib import Path

from ambition_sprite2d_renderer.authoring.motion_review import gait_cycle_travel
from ambition_sprite2d_renderer.targets.characters import bob
from ambition_sprite2d_renderer.targets.characters._bob_motion import BOB_FRONT_ROWS, BOB_QUARTER_ROWS, BOB_ROWS

BONES = dict(torso="torso", head="head", nau="near_arm_u", nal="near_arm_l", fau="far_arm_u", fal="far_arm_l", nlu="near_leg_u", nll="near_leg_l", nlf="near_foot",
             flu="far_leg_u", fll="far_leg_l", flf="far_foot", wrench="near_hand", scarf="scarf")
OUT = Path(bob.__file__).resolve().parents[2] / "data" / "characters" / "bob_v2" / "motion.json"
ANKLE = 9.5


def shown(params, group, default):
    on = [k.split(".")[1] for k, v in params.items() if k.startswith(group + ".") and v > 0.5]
    return on[0] if on else default


def main():
    clips = {}
    for name, frames, ms in BOB_ROWS:
        if name == "turnaround":
            continue
        doc = bob._view(name)
        clip = doc.clips[name]
        loop = bool(clip.get("loop", True))
        steps = 2 * frames if loop else 2 * (frames - 1)
        rows, fx, faces = [], {}, []
        for i in range(steps + 1):
            world, params = doc.solve(name, i / steps)
            hip = world["pelvis"].origin
            lift = min(bob.GROUND_Y - ANKLE - world[f"{s}_foot"].origin[1] for s in ("near", "far"))
            rows.append([round(v, 2) for v in (hip[0] - 170.0, bob.GROUND_Y - hip[1], max(0.0, lift), *(world[b].angle for b in BONES.values()))])
            faces.append([shown(params, "eye", "open"), shown(params, "mouth", "closed")])
            for key, value in params.items():
                if key.startswith(("fx.", "prop.")):
                    fx.setdefault(key, [0.0] * i).append(round(value, 3))
            for key in fx:
                fx[key] += [0.0] * (i + 1 - len(fx[key]))
        view = "front" if name in BOB_FRONT_ROWS else "quarter" if name in BOB_QUARTER_ROWS else "side"
        clips[name] = dict(view=view, frames=frames, duration_ms=ms, loop=loop, joints=rows, faces=faces,
                           fx={k: v for k, v in fx.items() if any(x > 0.01 for x in v) or k == "prop.wrench"})
        if name in ("walk", "run"):
            clips[name]["travel"] = gait_cycle_travel(doc, name)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dict(joints=["hip_x", "hip_height", "lift", *BONES], clips=clips), separators=(",", ":")) + "\n")
    print(OUT, len(clips), "clips", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
