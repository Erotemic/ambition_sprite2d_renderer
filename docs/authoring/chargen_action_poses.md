# Shared action poses

The shared chargen motion library authors poses in the body's own units.
It uses the existing humanoid solver, drawn views, and part publication.
Characters inherit these poses unless their target replaces the shared row.

## Make the contact pose survive export

Short attacks step between exported frames. A key at normalized time 0.45
does not appear in a six-frame clip sampled at 0, 0.2, 0.4, 0.6, 0.8, and 1.
The interpolated samples can both have a bent arm even when the contact key
has full reach.

`motion._sampled_landmarks` retains the authored keys and extends each selected
interior pose to the nearest frame sample when it remains between the adjacent
keys. This makes a short load, contact, or recoil visible. It does not change
clip names or declared frame counts and durations. Use it for selected short
actions; a hold on every motion can make a continuous swing too abrupt.

The solver can add frames when a forearm turns too far between samples. Compare
the solved frame count and total duration after editing fast actions. The
minimum frame duration can lengthen an over-sampled clip. Fix the pose path
before treating a larger export as a visual improvement.

## Pose choices

The jab keeps the free hand near the cheek, reaches clearly at contact, and
retracts into its guard. The rear-hand cross has its own loaded position and
counterbalance. The kick raises its knee before extension and folds through a
chamber before the foot returns to the floor. Its supporting ankle stays in
the stage frame.

Directional aerials keep their feet relative to the pelvis. A bent trailing
leg separates the striking leg from the ordinary jump silhouette. Keep the
face visible when the arms balance a downward strike.

The rising special uses intermediate quarter-turn poses. Pose blending takes
the shortest angular path, so a direct 0-to-360-degree pair has no rotation.
The intermediate poses keep consecutive changes below 180 degrees. Check
the native sprite canvas as well as an overscanned review: a complete turn
can extend the head below the ordinary standing bounds.

`Kit.pose(root=...)` takes forward, up, and out as fractions of body height.
`Pose.root`, including a value passed to `dataclasses.replace`, stores out,
down, and forward in centimetres. Recovery poses must use the correct space.

## Review a small set

From the sprite-renderer repository:

```bash
PYTHONPATH=. python3 scripts/review_chargen_moves.py /tmp/chargen-actions \
  --character female --character male --character crew \
  --view side --view published --group strikes

PYTHONPATH=. python3 -m pytest -q \
  tests/test_chargen_motion_landmarks.py \
  tests/test_chargen_locomotion.py \
  tests/test_chargen_articulation.py \
  tests/test_chargen_smash_poses.py \
  tests/test_chargen_combat_turn.py
```

Pass `--previous-motion /path/to/saved/motion.py` to compare an earlier pose
library on the same character art. Add `--previous-pose` only when the earlier
version also needs its own blend implementation. Select `--character fia`
to retain her normal hair and coat tracks. `--view published` uses the shared
combat-turn policy; fixed views help inspect limb and attachment geometry.

The main GIF shows the exported frame cadence. Files named
`*_interpolated.gif` show continuous rig poses for review. They do not change
the runtime tween policy. Default part publication interpolates run and
several other locomotion loops; dash and attacks retain their existing policy.
The line in each preview is the idle floor reference, not a drawn shadow or
a simulated jump trajectory.

Publish selected registered targets through the parent repository's normal
`scripts/regen/sprites.sh --target ...` command. The review command writes
preview files only. Keep broad regeneration separate from a source edit.
