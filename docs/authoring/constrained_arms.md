# Constrained arm authoring (opt-in)

The old wrist-target/pole solve can make a geometrically reachable but
unbelievable pose. In Girdle R6, an apparently correct wrist missed the
full hand's extent; the distal segment ran into the head, and near-axis
forearms looked clipped in some views. R7 preserves the quiet clasp.

`chargen.arm_constraints` separates authored intent from feasibility:

- `ArmModel.from_figure` resolves the actual arm lengths, radii, and
  rest-body clearance volumes. `loft_bounds` can also sample the resolved
  garment shell. Custom head artwork should supply its own `Box` or
  `Prism` bounds. Only the proximal upper arm has an attachment allowance
  at the torso/neck base. The hand and forearm have no such exemption.
- `ArmGoal(point, pole, axis, tip=True)` specifies a distal hand landmark
  and approach direction. Without `tip`, the point is the wrist. This is
  an empty-hand axis, not an articulated finger or grip/contact constraint.
- `solve_arm` searches the existing analytic two-bone elbow circle, keeps
  segment lengths and the requested target, and rejects candidates that
  violate shoulder lift, elbow fold, wrist bend, or capsule clearance.
  Optional `views`/`min_projected` floors reject near-end-on projections
  for gestures that must be readable from all selected cameras. Use an
  appropriate policy for deliberately foreshortened combat motions.
- `plan_arm_path` chooses a connected sequence of elbow branches across
  author-supplied exterior waypoints, rejecting excessive elbow steps and
  sampled collisions in the shared wrist/pole/axis interpolation. It does
  not automatically invent wrist waypoints or silently move a target. On
  failure, `InfeasibleArm` identifies the first failing goal/transition.
- `ArmSolution.hand(model)` emits `pose3d.Hand(direction=...)`. All keys in
  a transition for that arm must supply an explicit direction. The
  projected FK compiler consumes this axis, disables the readability
  displacement on that arm, and derives axial art scaling from the actual
  projected wrist-to-tip length. Existing poses with no explicit direction
  retain their old projection and animation channels. The fixed-length
  legacy view solver rejects the explicit axis rather than silently losing
  contact. Items/two-handed grips are not yet supported by this path.

For a concrete example, see `experiments/girdle_chargen/arm_study.py`.
It plans a slow separate gesture from posterior resting hands to a distal
landmark below the face, using the fitted jacket shell and conservative
bounds of the legacy vector head. The ordinary idle/talk/walk/think
library is unchanged. Include `arm_study` explicitly in `--clips` to
compile the example; it is not a default clip or a production cutover.

## Review the actual projected artwork

3D centreline constraints do not certify sprite silhouettes. The optional
`chargen.arm_review` tool compares opaque head and arm/hand masks from
actual compiled art at sampled phases. It includes occluded parts: an
intersection may be deliberate contact or a hand behind the head. Only
use `--require-clear` for a clip whose design forbids all projected overlap.

```sh
python -m ambition_sprite2d_renderer.chargen.arm_review /tmp/girdle \
  arm_study /tmp/arm-overlap.json --frames 80 --require-clear
```

## Scope and remaining work

This is offline authoring, not runtime physics or a continuous collision
certificate. Capsule/convex-slab clipping is conservative against its
supplied volumes, but loft bounds are sampled, hand radius and the shoulder
attachment allowance are approximations, and torso/head rest bounds do
not track a turning head or animated clothing. The transition test samples
interpolation rather than proving swept clearance. No general inter-arm,
leg, or object collision solver exists here. Real glasses adjustment needs
an authored exterior contact landmark, an appropriate finger shape/roll,
head/neck motion and contact-aware layering in every view. Preserve the
safe R7 idle until that gesture is actually reviewed. The study tests a
hand landmark, not the accuracy of individual fingertip art.
