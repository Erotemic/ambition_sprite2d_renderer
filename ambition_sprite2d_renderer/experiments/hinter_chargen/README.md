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

The next migration is his legacy `hint`, `visualize_2d`, `shout_14`, `shout_3`,
`manifold_shrinkwrap` (also `block`), and `taunt` clips. The plotted points,
dimensional number effects, fitted surface and `jeff_hinter_armored` form
must also be migrated. These remain available through the unchanged legacy
production implementation until their native equivalents are ready.
