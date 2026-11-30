# Alice's range-pole fighter poses

The current target is `alice_v2`. Its motion lives in
[`_alice_v2_motion.py`](../../ambition_sprite2d_renderer/targets/characters/_alice_v2_motion.py),
with native pole art, effects, and publication in
[`alice_v2.py`](../../ambition_sprite2d_renderer/targets/characters/alice_v2.py).
The older `alice_cryptographer` renderer and `scripts/review_alice.py` do not
review this target.

Alice uses the shared chargen body, part rig, hand constraints, and IK. Her
range pole is part of her authored gear, with effects located from the
solved grip. It is not the generic equipped-item fixture used to review a
resident's `item_swing`. Keep the pole, hands, torso, and effects in the same
native review.

## Give the pole a complete action

Her staff stance uses fixed ankle targets and transfers weight through the
hips. Express the pole pitch relative to the floor, then compensate for
trunk lean when sending it to the hand solver. An uncompensated horizontal
request tilts down when she leans into a thrust. Inspect the solved result:
the hand's reach, elbow branch, and wrist limit can prevent the requested
direction from being reached.

Keep a thrust distinct from a cut. A thrust loads behind the body, extends
through its contact pose, and retracts visibly. A cut continues its arc
before braking. One-Time Pad needs a load, descending impact, and rebound;
recovering from the blow should not drag the visible pole below the floor.
Key Exchange needs a directed launch and a separate brake. Aerial attacks
need a striking silhouette and a counterbalancing leg or free arm, with
the pole reaching its target during the move's active phase.

Use the existing `staff_stance`, `strike`, `Kit.braced`, and pose sampling
helpers. Do not fix an unattainable direction by widening joint limits or
introducing a second hand solver. A loaded hand behind the shoulder may
also cross an angle branch and trigger excessive adaptive samples; move
the grip along a reachable path while keeping the pole's intended load.

## Review gameplay phase and authored hit geometry together

The gameplay bindings and active windows come from the parent repository's
`game/ambition_content/assets/data/movesets/alice.ron`. The runtime selects
an exported frame with `floor(move_phase * frame_count)`. Nonloop authored
pose samples use `i / (frame_count - 1)`, so key time and first displayed
move phase are different. A contact key that looks good in a native GIF
can still arrive late in the gameplay window.

Alice's publication derives `attack_hitboxes` from the actual pole motion.
Frames qualify when the pole is shown and `fx.trail` or `fx.spark` reaches
0.5. The publisher sweeps pole points over the preceding sample interval,
collects qualifying samples, and publishes a convex hull for that row.
Animation binding events currently use the first and last qualifying
frame as an envelope. This is a row-level authored volume, not a separate
collision polygon for each moment of the swing.

Consequently, a pose or effect-strength edit can change exported contact
geometry even when the gameplay RON is unchanged. Compare the generated
active-frame list, gameplay-window overlap, polygon bounds, and polygon
area alongside the pictures. A longer cosmetic trail must not silently be
described as a damage-neutral change. Ground clearance is an art check;
the actual engine's combat placement and collision still need a gameplay
capture after publication.

Record nominal and exported frame counts separately. The shared
`solve_clip` sampler can add frames for fast forearm rotation and adjusts
frame duration. First remove unintended elbow flips or angle wraps. If a
larger intended arc still requires refinement, report the prepared frame
cost rather than claiming that unchanged nominal metadata implies an
unchanged asset budget.

## Focused native review

From the renderer repository:

```bash
PYTHONPATH=. python3 scripts/review_alice_fighter.py /tmp/alice-fighter-review \
  --moveset /path/to/ambition/game/ambition_content/assets/data/movesets/alice.ron
```

The review prepares Alice's library once, solves selected rows, and uses
her real gear/effect compositor. It can compare an earlier Alice motion
module on the same body and art. It renders exported frames and additional
in-between studies; use the help output for row, view, and comparison
options. Published turn views must be inspected as well as a fixed side
view. The parent publication's tween policy remains authoritative.

The geometry report distinguishes native pose samples from gameplay
frame-selection intervals. It also records source hashes so comparisons
can be matched to the source that generated them. The review is an
authoring preview, not a running-game recording, and it does not regenerate
the cast.

Check actual part interpolation separately from dense rig previews. The
parent policy enables Linear tweening for slash, One-Time Pad, and Key
Exchange before recording/optimizing their parts. It cannot be applied as
an equivalent cosmetic flag after publication. At a view/raster change,
unmatched part tracks hold the current draw even in a Linear clip. The
reviewed slash has such a turn where the body and pole hold but a matched
spark interpolates, briefly separating the effect from the tip. Transient
charge/spark rasters can also outlive their matching pole sample for part
of a frame. Preserve this distinction in review evidence and address
effect attachment/transition identity when improving those boundaries.

After source review, publish the registered `alice_v2` target through the
parent repository's normal `scripts/regen/sprites.sh --target alice_v2`
workflow and inspect the actual gameplay presentation. Confirm visible
contact, the active region, hitstop, and recovery together.

## Next integration work

Separate cosmetic trail intensity from authored contact-phase intent when
the prepared character contract can represent that distinction. Reuse the
same pole path and sampling evidence, while letting a trailing visual
remain strong after contact without expanding a damage-volume envelope.
Also review attack-to-attack transitions: a convincing standalone return
cut does not yet establish a convincing combo from the preceding finish.

For Alice specifically, inspect Hash Collision's two pins and launcher
next, followed by the vertical aerials. Its existing second-pin and launcher
keys need a gameplay-phase comparison, and the polygon exporter recognizes
trail/spark rather than the pin effect. The gameplay RON already contains
pin rectangles, so trace which generated bindings supplement or replace
those rectangles before changing their meaning. Named contact cues for
each beat would make this review more precise than inferring contact from
a decorative effect threshold.

The native audit also needs a coordinate repair: Alice reframes the
chargen rig from center/ground `(96, 246)` to `(160, 286)` but retains
continuity geometry in its original frame basis. Translating the
continuity points and polygons by `(64, 40)` removes the associated
baseline head/neck false positives in the review diagnostic. Repair that
metadata using the common framing path; do not hide genuine hand or
motion findings by disabling the audit.

See [shared weapon poses](chargen_weapon_poses.md) and
[shared action poses](chargen_action_poses.md).
