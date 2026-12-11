# Jeff Hinter on the native CharGen rig

Opt-in native character using his existing front, three-quarter and profile
head painters through the vector backend. Rear head cels retain his shaggy
hair and nape. All five views bind the head to the native neck and use the
same expression/viseme channels. The production target and actor bindings
are unchanged.

The optional `outfit.shirt_collar_color` enables a contrasting folded collar
on a collared sweater. The collar is painted on the fitted garment surface;
it follows the torso, including its far-side occlusion. Unset preserves the
existing monochromatic sweater and the serialized legacy spec.

Generate the editable vector art, spec and five native rigs:

```sh
python -m ambition_sprite2d_renderer.experiments.hinter_chargen /tmp/hinter
```

Review all five views:

```sh
python -m ambition_sprite2d_renderer.chargen.motion_review \
  /tmp/hinter /tmp/hinter-review \
  --views front front_3q side back_3q back --clips idle walk talk
```

The default eight clips are idle, walk, talk, think, interact, run, crouch,
and jump. Idle and talk use custom 3D wrist targets and elbow poles, with the
shared native limb/depth solver. Locomotion uses the shared motion library.

The ability pass adds `hint`, `visualize_2d`, `shout_14`, `shout_3` and
`taunt`. The hint uses the native pointing hand. The visualization reveals
points before switching to grouped colors; the two shouts preserve their
distinct outcomes, including the 3 becoming a 2. The numbers and scatter
plot are opt-in rig parts. `manifold_shrinkwrap` (also unarmored `block`) contracts five mesh fits
around the animated torso, pelvis, limbs, hands and shoes. The `transform`
clip locks a complete slate armor wardrobe at phase 0.56, with a bright
mesh and chest flash, then settles into the armored idle stance. Both
wardrobes share the figure, head and articulation, including hand variants.
The finite mesh stages are built on the body's profiles, not a continuously
solved arbitrary silhouette.

Generate the persistent armored form and review the handoff:

```sh
python -m ambition_sprite2d_renderer.experiments.hinter_chargen /tmp/hinter-armored --armored
python -m ambition_sprite2d_renderer.chargen.motion_review \
  /tmp/hinter /tmp/hinter-transform-review --clips transform manifold_shrinkwrap
python -m ambition_sprite2d_renderer.chargen.motion_review \
  /tmp/hinter-armored /tmp/hinter-armored-review --clips idle walk talk block
```

Armored `block` uses a guarded pose rather than another mesh fit. The
shared motion-review tool uses overscan and a horizontally symmetric crop
about the authored ground anchor, so one-sided effects no longer shift the
character off-center in review cells.
Production remains on the original implementation until native publication
and gameplay parity are reviewed.

## Reversible wardrobe and armored combat

`detransform` uses the reversed authored pose/effect sequence: it begins in
armor, releases the wardrobe at phase 0.44 (the complement of the forward
lock), expands the manifold, and returns to the plain idle pose. The same
explicit wardrobe gates also switch the original single-ear HUD; the rear
views show the ear unit rather than an eye pane through the hair.

`--armored` additionally enables the following new fixed-facing clips:
`shield_hold`, `shield_hit`, `jab`, `jab_2`, `attack_side`, `attack_up`,
`attack_down`, `smash_forward`, `smash_up`, `smash_down`, the three matching
`smash_charge_*` holds, and `hurt`. Armored `block` now includes the legacy
plate impact motif. The offense is newly authored, not a legacy attack
migration. These clips describe visual poses, not gameplay damage,
invulnerability, hitboxes, locomotion or combat timing policy.

The opt-in projected compiler `seams` contract ties identical authored
poses to a reference clip endpoint. It resolves history-dependent FK and
depth differences at the handoff without changing the authored timeline or
copying effects. Reference clips can be sampled without publishing them.
Hinter uses this for both form transitions, charge-to-release, guard hit
recovery and the armored return to idle. Stage turns and item IK remain
explicitly unsupported by this compiler.

```sh
python -m ambition_sprite2d_renderer.experiments.hinter_chargen /tmp/hinter-armored --armored
python -m ambition_sprite2d_renderer.chargen.motion_review /tmp/hinter-armored /tmp/hinter-combat-review \
  --views front front_3q side back_3q back \
  --clips detransform block shield_hit jab attack_side attack_up attack_down smash_forward smash_up smash_down hurt
```

The subsequent scholar prop pass includes the remaining plain-form legacy
row names: `hit`, `death`, `attack_side`, `fight_idle`, `fight_walk`,
`front` and `front_talk`. These use the ordinary fixed-facing library;
armored `attack_side` retains its authored combat choreography. The front
rows publish the corresponding front view. No production bindings change.
