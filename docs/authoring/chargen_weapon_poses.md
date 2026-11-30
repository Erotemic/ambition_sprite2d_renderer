# Shared weapon poses and attachment review

The shared chargen library authors weapon poses in
[`chargen/motion.py`](../../ambition_sprite2d_renderer/chargen/motion.py).
The character's generated grip class selects the material published under
`item_hold`, `item_hold_crouch`, and the four `item_swing*` names. These are
ordinary humanoid part tracks, using the same rig, joints, wrist constraints,
planting policy, and publisher as the rest of the character.

## Give each grip a readable action

Blade and two-handed cuts load above the shoulder, cross the target, and
brake into a diagonal. A centre-held staff uses a forward thrust and a free
hand for balance; its high, low, and backward actions have their own paths. A tool has
a heavier overhead load and a lower finishing angle. Shield actions move
the shield toward the requested direction instead of reusing one forward
bash for all four rows.

These poses use `Kit.braced` to transfer weight between fixed ankle targets.
The hips and knees load the action without switching to a different stance
between its windup and strike. The shared weapon helper expresses item
pitch above the gameplay floor and compensates for trunk lean before passing
the direction to `Kit.hand`. Wrist and arm limits still apply; inspect the
solved hand and actual attached art instead of assuming a requested angle
was achieved. The two-handed closure uses that solved item axis, including
the main wrist's rotation limit, to place the second fist. Closing around
the unattained requested direction can visibly detach that fist from the
item. Far-arm reach and wrist constraints still limit possible closure.

Follow-through needs its own motion before braking. After contact, keep the
hand travelling through the target while the hips and chest carry the cut;
then arrest the weapon and settle into guard. Retracting the hand as soon as
the strike lands makes even a large windup read as a checked blow. A later
braking key preserves the pass-through without extending the entire move.

The pose library does not know the equipped item's length, grip point, or
collision shape. An angle that clears the floor with a short sword can put
a long axe through it. Review the real art at its registered world size and
grip. A centre-held staff needs clearance at both ends. Two hands on the
item's axis do not by themselves prove that both hands lie on its handle.

## Understand what the runtime currently selects

Grip class is a generation parameter (`build_rigs(..., grip=...)`, or a
townsfolk spec's `game.grip`). The supplied runtime reads the hand tracks in
the published animation. It does not automatically substitute a different
grip library when another item is equipped. Default character generation
uses `blade`; a character published with `staff` has the staff version of
the same row names.

The source snapshot used for this review has these item relationships:

| Item artwork | Registered visual size and grip | Existing action | Role in the review |
|---|---|---|---|
| Gun sword | 54 × 14 world units, grip 0.19 | Ranged weapon | Long blade attachment |
| Javelin | 58 × 7, centre grip | Throw on use | Centre-held staff attachment |
| Axe | 40 × 18, grip 0.15 | Swipe using the ordinary attack row | Tool and two-handed attachment |
| Pool noodle | 72 × 14, grip 0.14 | Batter using `item_swing*` | Existing batter presentation |
| Viking shield art | Review fixture: 24 × 24, centre grip | No generic held-item shield registration | Shield pose inspection |

The registrations belong to the parent repository's
`game/ambition_content/assets/data/held_item_art.ron` and
`crates/ambition_characters/src/brain/action_set/mod.rs`. Review pairings do not add
item definitions or alter their gameplay actions.

## Select a larger vocabulary without enlarging every character

The library provides three additional named actions. They are opt-in rows,
outside both `TOWNSFOLK_ROWS` and `PUBLISH_ROWS`:

| Row | Intention | Authored grips |
|---|---|---|
| `item_cut_return` | A rising return cut, suitable as a contrasting second strike | `blade`, `two_handed` |
| `item_thrust` | A direct extension, short carry, and deliberate retraction | `blade`, `two_handed`, `staff` |
| `item_cut_heavy` | A committed overhead cut with a distinct brake | `blade`, `two_handed` |

Use a resident's `game.extra_rows` to add these to an existing profile:

```yaml
game:
  character_id: npc_example_fighter
  description: A fighter with authored weapon variants.
  rows: full
  grip: blade
  extra_rows: [item_cut_return, item_thrust, item_cut_heavy]
```

The extra list appends in order and removes duplicates. It also works with
an explicit `game.rows` list. Recipe validation rejects incompatible
variant/grip combinations before rendering, and the existing row-demand
planner rejects unknown clip names before solving. Only selected clips and
the views they need are solved by the resident publication path; no extra
variant is automatically added to the cast.

Fia's custom hair and coat clip callback also passes `PUBLISH_ROWS` to the
shared builder. It computes those secondary channels only for demanded
clips and views, retaining idle in every view for her transformation. Her
mirrored rigs reuse the prepared clips with their own asymmetric art.
Adding a library row should not make a named character solve it unless
that character's publication needs it.

These new rows publish the side view. They do not introduce an automatic
combat turn. The other views can be inspected with the review command,
but two-hand reach in a back three-quarter view needs further work before
enabling a turn through it. A valid arm pose does not by itself prove that
the second hand has reached the weapon's axis.

An authored gameplay move must still select the published clip name through
the existing animation binding. Publishing a row does not add a new input,
combo transition, weapon registration, or automatic on-equip profile switch.
The supplied engine can bind these rows through named `MoveSpec` clips in
content data. Its `ItemSwingDir` and `ItemSwingFact` path still recognizes
the four ordinary `item_swing` rows, so a new row does not inherit that
procedural held-item fallback. Odile is a useful next content fixture: her
source selects the full blade-grip profile and an existing swipe action.
Review the variants with the intended weapon's actual size and grip: the
more committed cuts cannot inherit the clearance of a level long-item
thrust. The existing `item_swing` remains suitable for the registered long
batter presentation; blade-specific variants can use a larger arc.

## Check action phase as well as row duration

An active move requests `ClipTime::Phase`. The animator chooses the frame
with `floor(move_phase * exported_frame_count)`, clamped at the end. The
row's nominal duration is therefore not the move's duration. Authored frame
samples use `i / (frame_count - 1)` for a non-looping row, so a key's sample
time is also not exactly the phase at which that frame first appears.

In the reviewed source, the pool noodle's batter lasts 360 ms and its
active window is 80–200 ms: normalized phase 0.222–0.556. Load should finish
before that interval, contact should be visible inside it, and recovery
should read after it. The revised weapon rows put their load, contact, and
follow-through keys at 0.18, 0.38, and 0.56; the other attack helpers retain
their own timing. The blade/two-handed forward swing adds a separate brake
at 0.72, keeping the hand extended through the follow pose. This starts the sweep earlier without changing the
gameplay window or asserting that its rectangle follows the visible tip.
Check the solved frame count: adaptive sampling can
add frames when a forearm turns quickly. Declared swing rows remain 10 ×
50 ms, but publication may refine their samples. The focused review reports
both counts and distinguishes library cadence from the noodle move's phase
playback.

The current batter hit regions are body-local rectangles. They use committed
facing and the engine's body/gravity placement; they do not follow the
rendered hand, item tip, or item length. The batter prefab clears authored
volume VFX bindings, so those volumes do not resolve a weapon-art shape.
Better art alone does not make contact geometry follow the visible swing.

For character-owned attacks, the shared `Clip.contacts` field can retain
named authoring intent independently of cosmetic effects. Alice uses it to
publish separate contact beats through the existing shape-frame format.
Her move windows still own live damage timing. See
[Alice's contact contract](alice_fighter_poses.md#separate-contacts-from-cosmetic-effects)
before using that authoring metadata as a gameplay gate.

The parent source owners are
`crates/ambition_characters/src/moveset_prefabs.rs`,
`crates/ambition_combat/src/moveset/mod.rs`, and
`crates/ambition_render/src/rendering/posed_hand.rs`. Keep a presentation
review separate from claims about damage coverage.

## Review selected rows with native art

From the sprite-renderer repository:

```bash
PYTHONPATH=. python3 scripts/review_chargen_weapons.py /tmp/chargen-weapons \
  --game-root /path/to/ambition \
  --character female --view side --view front_3q
```

Pass `--previous-motion /path/to/earlier/motion.py` for a comparison on the
same character art. Narrow the run with repeated `--grip`, `--row`, or
`--view` arguments. The command prepares one shared pose library per
character/grip and solves only the requested rows and views. It loads
registered prop PNGs when available; otherwise it renders only the required
native prop targets into the review directory. It does not publish the cast.

For the optional blade rows, use a supported grip and request the rows
explicitly. A newly added row has no previous version to compare, so review
it without `--previous-motion`:

```bash
PYTHONPATH=. python3 scripts/review_chargen_weapons.py /tmp/chargen-cuts \
  --game-root /path/to/ambition --character female --grip blade \
  --row item_cut_return --row item_thrust --row item_cut_heavy \
  --view side --view front_3q
```

The compositor uses the registered size, image-x grip, and 24-degree hand
rest angle, placing the item behind the evaluated near-hand part. It retains
an overscan margin for long tips and uses a fixed scale and idle-floor
reference across comparisons. This is a native authoring review, not a
runtime capture of the engine's depth and lighting. The shield is explicitly
marked as a fixture because the supplied manifest has no generic shield.

Inspect exported frames first. Additional interpolated GIFs are review-only
and do not enable tweening for attack rows. Publish selected registered
characters through the parent repository's normal
`scripts/regen/sprites.sh --target ...` workflow after reviewing the source.

## Next integration boundary

The next useful step is an authored binding from an equipped action to its
pose profile, attachment geometry, and contact phases. It should reuse the
character's part rasters while selecting prepared animation tracks. Before
adding more weapon styles, make that selection visible in a runtime review
with the actual active hit region. This would let authors choose gameplay
presentation without duplicating whole character sheets or adding another
item-type branch to the engine.

Continuous two-handed staff support also needs an explicit release/blend
contract. Interpolating the second-hand spacing to zero during a one-handed
throw makes that hand converge on the main grip before it releases. The
staff retains its existing one-handed support in this pass; its authored
thrust and directional paths do not require a new grip constraint system.

There is also a concrete elbow-transition limit to address in a separate
solver review. On the reviewed female side rig, the 95% arm-reach cap leaves
the two possible elbow locations about 9.83 logical pixels apart, while the
solver's threshold for a cheap branch crossover is about 7.63 pixels. A late
elbow-pole reversal cannot cross that gap; the wrist clamps instead of
producing the requested deep cut. The revised poses use reachable paths on
the existing branch. An intentional elbow/forearm-roll transition should
have explicit support and visible diagnostics, rather than relying on more
pose keys or widening a joint limit.

See also [action poses](chargen_action_poses.md) and
[platformer locomotion](chargen_locomotion.md), and
[Alice's range-pole fighter poses](alice_fighter_poses.md).
