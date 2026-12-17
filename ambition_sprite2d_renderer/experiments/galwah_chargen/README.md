# Galwah on the native CharGen rig

This study uses the native CharGen body, limbs, clothing, face
channels, and projected 3D motion.

**Production since 2026-12-17.** The `galwah` target publishes this study as the
game's sheet, canonical still and portraits (`targets/characters/_chargen_study.py`). It keeps the
target's actor metadata (without the old frame's fixed sockets) and its published row names.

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
weapon IK, projectile spawning or gameplay timing. Use the experiment entry point rather
than the plain spec loader to obtain the authored face and attachments.

## Concept-art field gear

The frock coat has a more visible opening, brass front and sleeve buttons,
a standing collar, a buttoned back waist tab and a cream shirt cuff reveal.
`shoe_style: tailored` is an opt-in leather shoe finish, keeping the old
foot ground plane and using the same projected footwear surface.

`sidearm.py` draws the belt and buckle, leather right-hip holster, and the
visible pistol grip in body-space coordinates. The exposed grip and held
pistol switch on complementary visibility tracks. The duel uses a grip
contact derived from the holster artwork at both the draw and return;
its authored firing phase remains unchanged, but the clip allows extra
frames for reholstering. This is visual articulation, not item IK or a
change to gameplay. The period-inspired pistol artwork has brass scroll
marks; a literal engraving is not legible at game resolution.

`write()` produces five ordinary rigs and five mirror-source rigs, with
independent compiled motion for the physical right hand. A sheet publisher
must use the mirror-source rigs for left-facing rows, rather than flip the
ordinary artwork. This preserves the holster's handedness (the production
sheet does: its `~mirrored` rows come from those rigs).


## Concealed holster and swept hair

The holster is now on the belt surface, below the visible outer coat
parts, not attached to the outer coat. It is never brought forward to fake
a reveal. Three discrete authored coat cuts use the same sewn waist and
existing panel FK: closed, partly swept and swept back. `coat_reveal`
shows an idle coat adjustment; the walk/run and duel choose the cuts on
the authored clock. This is shape-bank animation, not cloth simulation.

The cream collared shirt is the default; the earlier waistcoat/cravat art
is retained as an optional inner layer (`galwah_waistcoat_vis`). To review
Galwah without the outer coat, generate the same rig with coat-only layers
hidden in every clip:

```sh
python -m ambition_sprite2d_renderer.experiments.galwah_chargen /tmp/galwah --clips idle walk duel coat_reveal
python -m ambition_sprite2d_renderer.experiments.galwah_chargen /tmp/galwah-coatless --coatless --clips idle walk duel
```

The hair uses curved, layered locks in all five authored head views, and
the native three-quarter/profile noses are softened. The original eye,
brow and mouth expression recipes remain unchanged. No live wardrobe
switch, coat-removal animation or production actor bindings are added.

## Independent skull and hair

The five directional heads have rounded bald skulls, with the nose, jaw
and ears attached to the skin silhouette. `head_hair` is separately
painted in hair colors and bound to the same head bone, with a closed
outer-lock and hairline contour. Hiding that layer leaves a complete
bald head; the original facial-expression channels are unchanged. The
lock tips are moderated relative to the first swept-hair study.

Solid garment rings now interpolate the coverage boundary between angular
samples instead of snapping to a sampled point. The swept coat starts its
lower-front release after the sewn torso overlap; the three coat cuts and
existing panel bones remain unchanged. This is still a discrete cut bank,
not continuous cloth deformation.
