# Alice's range-pole fighter poses

The current target is `alice_v3` (`targets/characters/alice_v3.py`, `_alice_v3/`): her staff moves are key poses in
`_alice_v3/moves.py`. It uses the contacts, the effects and the hit shapes of `alice_v2`. Run `tests/test_alice_v3.py` after a change
of a pose. The rest of this page is about `alice_v2`, which stays renderable.

`alice_v2` is a chargen target. Its authors use the shared chargen body,
rig, IK, hand constraints and part publisher. The older `alice_cryptographer`
target and `scripts/review_alice.py` do not review this target.

| Material | Owner |
|---|---|
| Poses and movement | [`_alice_v2_motion.py`](../../ambition_sprite2d_renderer/targets/characters/_alice_v2_motion.py) |
| Named contact intent | [`_alice_v2_contacts.py`](../../ambition_sprite2d_renderer/targets/characters/_alice_v2_contacts.py) |
| Gear and pole dimensions | [`_alice_v2_gear.py`](../../ambition_sprite2d_renderer/targets/characters/_alice_v2_gear.py) |
| Effects, native hit geometry and publication | [`alice_v2.py`](../../ambition_sprite2d_renderer/targets/characters/alice_v2.py) |
| Shared contact frame mapping | [`contact_cues.py`](../../ambition_sprite2d_renderer/authoring/contact_cues.py) |

The game owns damage rules, move windows and collision meaning. Alice's
move data is in the parent repository at
`game/ambition_content/assets/data/movesets/alice.ron`.

## Give the pole a complete action

Her staff stance uses fixed ankle targets and transfers weight through the
hips. Express pole pitch relative to the floor, then compensate for trunk
lean before sending it to the hand solver. Inspect the solved result: arm
reach, elbow branch and wrist limits can prevent the requested direction.

A thrust loads behind the body, extends through contact and retracts. A cut
continues its arc before braking. One-Time Pad needs a load, descending
impact and rebound. Key Exchange needs a directed launch and a separate
brake. Aerial attacks need a clear strike and a counterbalancing leg or free
arm. Recovering from a grounded blow must not drag the pole below the floor.

Use `staff_stance`, `strike`, `Kit.braced` and the existing pose sampler.
Do not widen joint limits to reach an impossible pose. A grip behind the
shoulder can cross an angle branch and add adaptive samples. Change the
reachable path first. Record nominal and prepared frame counts separately.

Hash Collision has three beats: a front pin, a rear pin and a rising
launcher. Keep the pins low enough to read as floor contacts, but place the
grip high enough for the long pole to clear the floor. The transfer between
pins must fit their short gap. A full overhead reset cannot occupy that gap.

## Separate contacts from cosmetic effects

`Clip.contacts` carries `ContactCue(name, start, end)` values. `solve_clip`
retains them as `contact_cues` in the prepared rig. These are half-open
intervals in normalized move phase. Trail, spark and charge strength have
no role in Alice's contact selection.

The initial named-cue migration retains the previous native contact cells
and polygons for fifteen unchanged pole-strike rows. Hash Collision and
the two vertical aerials have reviewed contact spans. The source file names
each beat. An author can strengthen a trail without expanding the contact
envelope. A pose change can still change the native pole geometry.

The two time axes differ. The runtime displays frame `i` over
`[i / n, (i + 1) / n)`. A nonlooping authored clip samples that pose at
`i / (n - 1)`. `contact_frames` uses the displayed cell. It runs after
adaptive pose preparation, with the actual exported frame count.

Two named contacts must not claim the same displayed cell when the row
needs separate shapes. `contact_frame_map` reports that conflict. Increase
the useful frame budget or revise the intervals; do not union unrelated
beats to hide insufficient sampling. Frame cells still quantize the cue.
A future window can select a cue's shape outside its exact fractional
interval if its opening falls in the same claimed cell.

## Preserve Hash Collision's authored catches

In the supplied runtime, an Active volume with a VFX binding first requests
native sprite geometry. A resolved sprite shape replaces the volume's RON
shape. Alice previously published a single launcher hull for Hash Collision,
so both pin windows could use that hull too.

The corrected row uses the existing `AnimationBox.frames` representation:

| Beat | Native frame payload | Geometry selected by the move |
|---|---|---|
| Front pin | Empty | The first RON catch rectangle |
| Rear pin | Empty | The second RON catch rectangle |
| Launcher | The pole's swept hull for this beat | Native-derived launcher region |

The row has no coarse `poly`, `parts` or `bbox` fallback. An empty selected
cell therefore retains that window's RON volume. This preserves the two
authored catches and their Autolink reactions. A small disc around each
drawn pin would change those catches. The launcher hull is copied into its
contact cells so the Active opening selects the intended beat.

The runtime selects geometry once when each Active window opens and holds
it for that window. It does not continuously trace the moving pole. It then
maps sprite pixels to body space and applies the configured art-area minimum
and reach back to the body origin. A source-pixel hull is not the final
runtime collision region.

The RON windows remain the live damage gates. Alice's actor sidecar records
separate start/end events for all named contacts, including the two gaps.
That sidecar is publication metadata; the inspected sandbox does not use
those events to schedule move damage. A gap in a geometry table alone does
not disable damage because an empty cell can fall back to the RON volume.

## Attach effects through published parts

`FxCanvas.place` and `Glyphs.place` accept an explicit `track`. Use a stable
instance name when an effect has a parent. A counter based on draw order can
rename a spark when another optional effect appears earlier in the frame.

Alice declares pole-bound spark, burst, charge, cast, sight and key tracks
through the publisher's existing `track_parents` graph. The graph is supplied
before part recording and optimization. Trail history, emitted darts,
floor pins and dust remain independent of the pole.

The graph must include the body that carries the pole. A pole-only graph can
move the tool while the hand holds its previous raster at a view change.
Alice uses `part_hierarchy.rig_track_parents` to derive draw parents from
the existing bones and sprite ownership. It selects a stable representative
on each bone and connects it to the nearest drawn ancestor. Optional hand
pictures and the pole attach to the lower arm; an optional picture is never
the required parent of another body part.

Keep canonical track names such as `near_hand`, `far_hand` and `head`.
Runtime item placement, landmarks and requested-part draws use those names.
Renaming only the weapon by view can break clip blends; renaming the body
can break those semantic readers. The derived hierarchy preserves both
attachment and identity without a second hand solver or a copied bone table.

This graph is enabled for Alice. Other generated targets keep their current
publication path. The graph protects some draws from merging and transformed
raster sharing. Measure atlas texels and draw counts when enabling it for
another family; an unchanged number of authored parts is not proof of an
unchanged published cost.

Review the actual published draws at intermediate fractions. A dense rig
solve is a different representation. Part raster changes and disappearing
effects need a review with the existing runtime interpolation rules. Check
the drawn pole endpoint and the hand grip as well as the effect pivot.
Do not infer attachment correctness from a count of moving draws.

Parent interpolation is not a new IK solve. The pole can stay on the near
hand while the assisting hand has a small offset from the shaft between
frames. Inspect that offset in the published draws. Reparenting only the
assisting hand to the pole can move the separation to its wrist or elbow.
Use a reachable authored path and a measured sampling budget instead.

The parent repository's tween policy participates in part preparation.
Enable that policy before recording. Assigning Linear metadata after
publication does not reproduce the same part sharing or interpolation.

## Carry annotations when changing the frame

Alice uses a larger frame to fit the pole. Use
`rigdoc.reframe_document` to change the frame origin. It translates absolute
continuity annotations and authored gameplay shapes while keeping local
bones and pose channels intact. Changing only canvas size or render scale
does not rescale the authored rig.

Previously Alice moved center/ground from `(96, 246)` to `(160, 286)` without
moving continuity annotations. The shared reframe path removes those false
head/neck reports. It does not suppress hand-orientation or motion findings.

## Focused native review

From the renderer repository:

```bash
PYTHONPATH=. python3 scripts/review_alice_fighter.py /tmp/alice-fighter-review \
  --row hash_collision --row air_up --row air_down \
  --moveset /path/to/ambition/game/ambition_content/assets/data/movesets/alice.ron
```

The command prepares one library and selected row/view solves. It renders
native art, pole and effects, plus strips at the gameplay frame cells for
each Active beat. `--previous-motion` compares poses. When the old contact
exporter also changed, supply its saved module with `--previous-target`.
This keeps the before geometry tied to its original contract.

The report records source hashes, nominal/prepared frame budgets, cue spans,
pole geometry and the source-based geometry selection at each Active
opening. Character profiles can retime live move clocks while preserving
source motion phase. The source RON duration and the row's frame cadence
are not necessarily the live gameplay duration. Contact coverage is an
authoring diagnostic, not a measure of successful hits.

After source review, publish `alice_v2` through the parent repository's
`scripts/regen/sprites.sh --target alice_v2`. Inspect visible contact, catch
placement, hitstop and recovery in the running game. Source application and
asset regeneration are separate operations.

## Next integration work

Make native-versus-moveset geometry an explicit authored choice in the game
contract. A VFX binding currently selects collision authority as a side
effect. Keep that engine change separate from Alice's chosen shapes and
timing. The existing frame table supports this repair without a new schema.

Then review attack-to-attack transitions and content bindings for the shared
return cut, thrust and heavy cut. Published vocabulary alone does not add
inputs or combos. Check each entry guard and prior finish in actual move
playback before assigning a new sequence.

See [shared weapon poses](chargen_weapon_poses.md) and
[shared action poses](chargen_action_poses.md).
