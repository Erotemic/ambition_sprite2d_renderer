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
