# Galwah on the native CharGen rig

This opt-in study uses the native CharGen body, limbs, clothing, face
channels, and projected 3D motion. It does not change the production
Galwah target, actor metadata, or published animation bindings.

The existing Galwah painter supplies the front and three-quarter face
art to the shared vector backend. The profile and rear head cels use the
same palette, skull proportions, and tousled hair. Each head binds to the
native head and neck. The face uses the native expression and viseme
channels. No part contains an embedded raster image.

The reusable `outfit.outer_finish: frock_coat` adds a high collar,
short cravat, high waistcoat, fitted opening, and two rows of brass buttons
to an open collared coat. `outer_drape: open_hanging` uses the shared
waist-hung panel rig. The panels use the tailored coat release and move
with the sewn waist seam, not with individual leg bones. The ordinary
three-piece jacket and gold-piped formal coat retain their finishes.

Generate the spec, editable vector art and five native view rigs:

```sh
python -m ambition_sprite2d_renderer.experiments.galwah_chargen /tmp/galwah
```

Review their motion with the common projected rig viewer:

```sh
python -m ambition_sprite2d_renderer.chargen.motion_review \
  /tmp/galwah /tmp/galwah-review \
  --views front front_3q side back_3q back --clips idle walk talk
```

The default entry point writes idle, walk, talk, think, interact, run,
crouch and jump. The authored social poses use shared 3D wrist targets
and elbow poles. The walk uses the shared locomotion and foot placement.
The first ability pass adds `pocket_watch` (one-shot watch inspection)
and `theorem` (quill held at the native grip, accumulating five roots and a
permutation path). The watch drawing is a vector adaptation of the legacy
shape. The prop pass adds `hair_rake`, `duel` (a visual pistol aligned to the
native grip, with a grip-local muzzle flash) and `death` (shared collapse
with falling page stages). It also publishes the remaining legacy row
names, using shared fixed-facing combat and reaction poses where a bespoke
legacy migration is not needed. The gun attachment is visual FK, not
weapon IK, projectile spawning or gameplay timing. The original production
rows stay intact. The opt-in study is not
published as the production actor. Use the experiment entry point rather
than the plain spec loader to obtain the authored face and attachments.
