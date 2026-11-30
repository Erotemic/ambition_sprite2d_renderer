# Shared platformer locomotion

The chargen motion library authors motion in body-relative units and solves it with the existing rig. This pass does not change gameplay speed, jump velocity, collision, move definitions, rig sockets, or nominal clip durations.

## Run and dash

`StridePhase` in `chargen/motion.py` describes one ankle and its opposite wrist. `stride_poses` generates the other leg and arm with a half-cycle offset. Run and dash have separate authored phases: contact, compression, push-off, flight, and recovery. Dash uses a stronger forward lean and longer stride. Arm poles follow the reach so the elbow does not reverse when the wrist crosses the trunk. The sole height uses the existing footwear geometry and toe pitch to set the root in the authored sagittal pose. The existing per-row planting policy handles remaining pixel/projection offsets. This is not an exact per-view foot lock or a simulation-side locomotion controller.

## Jump and landing

`jump_squat` owns grounded anticipation and forward arm swing; `jump` begins with takeoff, proceeds through knee drive, then settles at the apex. Fall prepares the limbs for landing instead of reusing the takeoff pose. The landing variants begin with ground contact and compress/recover while keeping their ankle targets planted during the impact phase. Double jump retains the side-view flip, with intermediate rotation keys. Off-axis projection of a full somersault is still approximate in the current rig. Wall and ledge transitions reuse the revised common air poses.

`pose3d.blend` now treats omitted foot targets as rest-world targets. When blending to or from a pelvis-relative target, world targets are transformed using their key's root displacement and spin. This avoids the erroneous zero-length foot offset at the hip, and avoids shifting a grounded endpoint when switching spaces.

## Review

From the sprite-renderer submodule:

```bash
PYTHONPATH=. python scripts/review_chargen_locomotion.py /tmp/chargen-locomotion --character fia --character female --character male --view side --view front_3q
PYTHONPATH=. python -m pytest -q tests/test_chargen_locomotion.py tests/test_chargen_smash_poses.py tests/test_chargen_articulation.py
```

The review script uses actual posed rig frames and a fixed comparison scale. Add `--group extra` to see the double jump, skid and wall jump. If comparing against saved old motion and pose modules, use `--previous-motion` and `--previous-pose`. CairoSVG fallback pixels are authoring previews; native publication and gameplay must be checked separately. No new runtime dependencies, parts, bones, or motion systems are required.
