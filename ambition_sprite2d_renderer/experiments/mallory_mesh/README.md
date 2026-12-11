# Mallory mesh authoring experiment

This is an opt-in, code-authored art prototype, not an installed game actor.
It preserves the connected head geometry, graphic facial strokes, angular
hair, bold joined outline and Gate Authority coat developed during the art
study. It does not change existing chargen, Mallory, registered sprite targets,
or asset publication. No earlier experimental overlays are required.

From the character-authoring submodule, in its usual Python environment:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory --mode full --angles 0 45 90 135 180 -45 --size 1000
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory-head --mode head --size 600
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory-delight --mode bust --mood delight --angles 45 --size 850
python -m pytest -q tests/test_experimental_mesh_geometry.py
```

The normal renderer's NumPy and Pillow dependencies suffice. No SciPy, new
asset dependency, or external image generator is needed. PNG previews are
written only to the explicitly selected output directory.

## Source layout

- `geometry.py`: closed mesh subdivision, orthographic depth rasterization,
  contour triangulation, geometric primitives, and binary joined outlines.
- `head.py`: the authored head cage and angular hair base. The nose belongs
  to the connected surface rather than a separate relief layer.
- `mallory.py`: head/hair/accessories, surface-attached facial stroke paths,
  uniform geometry and material painting. The glasses are actual 3D rims;
  the facial strokes have view-independent output-space width. Filled eye
  apertures and irises continue to foreshorten with the surface.
- `__main__.py`: explicit preview-only entry point.

The gold emblem is projected directly from
`targets/_authority_insignia.py::CONTOURS`. The medallion and dossier share
this existing design, rather than defining a parallel symbol. Triangulation
preserves its concave contours and negative space.

## Integration boundary

The full-body artwork is statically posed. There are no animation clips,
production anchors, wardrobe support, runtime parts, or registered actor
metadata yet. The dossier is a separate art mesh in the static scene, not
an inventory implementation. Keep it out of body parts when integrating a
held-item system. Do not replace the live Mallory with this preview or turn
these images into a flattened runtime flipbook. The next integration should
attach the new head to the existing articulated humanoid authoring contract,
then move the clothing and poses into that same contract. The experimental
rasterizer is for authoring, not the Rust runtime.

## Second art polish pass

The swept forelock and temple curls are closed, subdivided volumes with
separate material shading. The main crown remains a continuous cap fitted
to the skull; all hair is composited before the joined outline. The curved
tail, higher lens rims, bolder lashes and revised smile retain the same
head coordinate system and depth-tested, output-space facial ink.

The uniform now has layered lapel facings, a folded jabot, seated brass
buttons, a gently sloping coat hem, inner coat facings, shoulder rank bars,
and shaped boots with heel and forefoot soles. The medallion and dossier
still consume the existing shared GA contours without modifying them.

The regression tests additionally exercise the five closed hair volumes,
the actual authored glasses paths, and frame coverage in six full-body
views. This is not a proof of absence of mesh intersections or a visual
quality metric. The posed hands and long coat still need character acting,
more elegant tailoring and production rigging before publication.

## Eve: second character study

`eve.py` is a preview-only second consumer of the experimental mesh
geometry and depth rasterizer. It adds an independent, rounder head sculpt,
a fitted open hood with a turned rim, brown curled locks, blue eyes and six
expressions. `surface_ink.py` isolates the surface projection and constant
output-width stroke painting for this study. The geometry primitives and
simple static prop constructors are reused from the earlier Mallory study;
Mallory's existing rendering code is unchanged. A family-level extraction
can follow once the two character designs are settled.

The existing Eve remains in `targets/characters/crypto_crew.py`, with her
original animated listening gestures and metadata. This experiment does not
replace that target. The purple dress, layered mantle, fuller silhouette,
satchel and held book are provisional static artwork, not new actor or
inventory semantics. The book is optional and its decoration uses the
existing GA seal rather than the reference illustration's star. The seal's
presence is an art-study choice, not a new story fact. The hood is an open
cloth surface, while the face and curls are connected closed mesh pieces.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve /tmp/eve-head --mode head --size 600
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve /tmp/eve-full --mode full --size 650
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve /tmp/eve-surprised --mode bust --angles 45 --mood surprised --size 500
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve /tmp/eve-empty --mode full --no-book --angles 45
python -m pytest -q tests/test_experimental_eve_mesh.py
```

Body construction and pose are deliberately preliminary. The mantle, sleeves,
hand grip, face and hood still need artistic iteration. No runtime rigging,
wardrobe, inventory binding, animation or canonical publication is implemented.

## Shared proportions and Mallory arm study

`body.py` supplies a common orthographic preview scale and ground alignment,
fixed-length two-bone arm solving, continuous sleeve paths, and independently
sculpted palms, fingers and thumbs. The geometry is authored in character-local
units. Full-mode previews of both sisters at the same pixel size are directly
comparable; do not normalize their visible heights independently. Eve's revised
body is about 86% of Mallory's total visible mesh height (including hair/hood).
Her head design and blue eyes remain unchanged. The hood retains crown clearance
and tapers toward the lower rear drape.

Mallory's full-body scene supports four poses (`neutral`, `dossier`, `gesture`,
`explain`). All four use the same upper-arm and forearm lengths. Sleeves taper
through the solved elbow, cuffs follow the wrist, and finger boundary ink is
computed from visible surfaces rather than a view-specific stamp. The dossier
is present only in its named pose. Bust and head modes retain their existing
preview framing; `--pose` is for full mode.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory --mode full --pose dossier --size 800
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory-gesture --mode full --pose gesture --size 800
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve /tmp/eve --mode full --size 800
python -m pytest -q tests/test_experimental_mesh_geometry.py tests/test_experimental_eve_mesh.py tests/test_experimental_sisters_body.py
```

The added tests check fixed bone lengths, clamped reach, thumb chirality,
shared floor/scale, pose frame coverage, and rear hood coverage. This is still
an offline static art study: production animation, collision, grip attachment,
wardrobe semantics, and canonical publication are not implemented.

## Hero-direction polish

The follow-up art pass refines Mallory's wrist targets, gesture directions,
sleeve tapers and cuffs, and Eve's torso, sleeves and off-hand geometry. The
rear hood clearance from the previous pass is retained. The `sheets` module
renders a comparison at the common orthographic scale without normalizing
individual character heights. It removes only horizontal transparent margins.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.sheets /tmp/sisters.png --sheet hero
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.sheets /tmp/turnaround.png --sheet turnaround
```

This remains a preview-only experiment, not a production actor replacement.

## Eve: native chargen bridge

`eve_chargen.py` is the first opt-in native chargen version of the mesh
character. A normal CharacterSpec resolves the body, sleeve, hands, feet,
skirt and skeleton. The existing extras custom-head hook supplies Eve's
sculpted head, hood and curls. `rig_art.py` resolves depth per authored view
and converts the flat colors into vector paths with `chargen/flat_art.py`.
The head, eyes, brows, mouth/visemes and blink are separate head-bone parts
with standard chargen expression channels. Mirrored art is emitted explicitly
for asymmetric hair and the beauty mark. No PNG head flipbook is embedded.

`chargen/mantle.py` provides a reusable short capelet builder: the central
cloth and clasp attach to the torso, while outer flaps use auxiliary
shoulder-pivoted bones parented to the upper arms and inherit their depth
groups. The cloth follows 40 percent of the upper-arm turn, limited to 24
degrees relative to the torso. The standalone Eve preview uses the
same gathered surface formula, with appropriate model-space dimensions.
Use the custom gear callback to add a mantle to other characters; there
is not yet a new serialized Outfit slot or a studio selector.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen /tmp/eve-rig --clips idle walk talk interact think
python -m pytest -q tests/test_chargen_mesh_eve.py
```

This generates a standard spec, SVG, and directional rig JSON documents.
Regenerate with this entry point (loading the spec alone does not activate
the custom art callbacks). The default clips are a small review selection
of existing chargen motions. The book and satchel remain only in the
standalone preview; the native rig does not bake in inventory props.
Eve's 150 cm spec is provisional relative to a proposed 174 cm Mallory.
Further cloth deformation and tailoring still need art work. The production character targets, publishing and game integration
are unchanged. Review renders may use CairoSVG; use native resvg for
canonical publication.


## Native Eve: hanging skirt and open-hand roll

Eve opts into `outfit.bottom_drape: hanging`, `bottom_flare: 0.54`
and `bottom_hem_band: 0.065` (the band uses the accent color). A closed
skirt is now one waist-pivoted silhouette, rather than two coat tails.
Nine closed loft variants share the same waistband and range from resting
cloth to extra forward/rear fullness. The standard IK pose solver samples
the projected thigh and calf envelope in skirt-local coordinates and selects
the least-full variant that provides coverage, or the least-overflow variant
when all candidates fall short. The very bottom of the tilted hem is excluded
from that test so naturally emerging boots do not cause spurious changes.
Each variant is a complete drawing, including folds and the hem band. The
clip compiler converts their visibility to atomic hold keys at the native
frame clock. The whole skirt still swings and gathers using the existing
rotation and vertical squash channels. Coats retain their two-panel bones
and motion; the legacy legged skirt remains the default.

The garment is an articulated approximation, not a continuous cloth solver.
Shape selection is discrete and can still change noticeably across some
strides. A wider authored bank or an interpolating garment deformation
mechanism may improve that later; extreme poses are not guaranteed to fit.
The mantle's shoulder flaps are counter-rotated after limb IK, so their
attachment follows the shoulder while their angular motion is bounded. The
clasp and central cloth remain torso-bound. Existing arms, wrists, grip
points and held-item mechanics are unchanged.

`body.open_hand_roll: natural` chooses the broad hand face closest to the
unrolled wrist's anatomical thumb direction, preserving chirality and the
wrist pivot. The default remains `palm_forward`. This is an art-orientation
choice for open hands, not a change to grasp sockets, weapon alignment or IK.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen /tmp/eve-rig --clips idle walk talk interact think run crouch jump
python -m pytest -q tests/test_chargen_mesh_eve.py tests/test_chargen_hanging_coat.py tests/test_chargen_hand_alignment.py
```

## Projected limb authoring experiment

The Eve chargen entry point defaults to `--projection readable`. This is an
opt-in authoring path for the experiment, not a change to standard chargen
characters or the production actor. The other comparison modes are `legacy`
(existing IK) and `direct` (uncorrected projected 3D joints). All three use the
native motion library. `readable` limits near-axis middle-joint corrections to
8% of the shorter rest segment; it keeps the requested projected endpoint.

The projected solver writes native FK rotations, local attachment offsets, and
axial sprite squash. The original editable SVG remains intact; a companion
`.projected.svg` aligns the limb part art to its local image Y axis so squash
shortens the limb without narrowing it. Projected output does not retain the
legacy IK chains that would override those authored joints. This is suitable
for the listed ordinary preview clips, not yet for runtime contact IK, item
IK, transform pins, stage turns, or production publication. The body/torso
projection itself is still the existing chargen approximation.

The adaptive dress and mantle are solved from the final projected FK world
positions. `projection_review` additionally measures actual painted leg alpha
outside the selected skirt alpha within the central 80% of garment-local
height (one base-pixel outline tolerance). It writes the solved joint overlay
and highlights exposed pixels; this is sampled review evidence rather than a
continuous cloth collision guarantee.

From the sprite renderer submodule:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen /tmp/eve-project --projection readable --clips idle talk walk run crouch jump interact think
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen /tmp/eve-legacy --projection legacy --views front back --no-mirror --clips talk walk run crouch jump
python -m ambition_sprite2d_renderer.chargen.projection_review /tmp/eve-project/eve_mesh_chargen_back.rig.json /tmp/eve-review --clips run crouch jump --times .38 .5 .48
python -m pytest -q tests/test_chargen_limb_projection.py
```

The body rig's actual elbow and knee origins are the projection authority, not
its unshortened nominal bone tips. Review grip orientation, rapid near-axis
turns and shoulder-flap seams before promoting this into the production rig.

## Projected motion and shoulder-cloth polish

The readable projection now uses a smooth bounded joint release. A near-zero
axis uses the preceding visible direction; the displayed axis returns to
exact projection as the segment becomes longer. The authored joint offsets
continue to place the elbow, wrist, knee, and ankle at the selected points.
Loop compilation warms the pose and depth state on one preceding cycle.
There is no new runtime channel. Direct mode still preserves the direct
joint positions. These measures reduce the ambiguity of a nearly end-on
limb; they do not guarantee smooth motion for every possible input pose.

The projected empty-hand parts now bind to the wrist bone instead of the
item-grip bone. The companion SVG aligns their artwork to the hand axis.
Hand length can shorten with the projected forearm; width remains fixed.
The grip offset uses the same longitudinal factor. Wrist bend uses the
actual projected forearm direction rather than the readability offset.
Static hand-shape artwork still supplies palm roll; this is not dynamic
3D hand articulation or item contact IK. The legacy grasp path is intact.

`outfit.sleeve_joint_ink: soft` selects lighter elbow-cap ink and a shorter
crease for cloth sleeves. The default `standard` retains the original paint.
The mantle has tapered fold bands, less ink in the overlap, and a bounded
flap response that fades as an upper arm foreshortens. The collar and clasp
remain attached to the torso. The flaps still use their native auxiliary
bones and depth groups. This is an improvement to the authored joins, not
a general runtime silhouette-union operation.

Use the synchronized native rig reviewer to inspect all phases of the
motion. It uses one common crop and scale for each clip, preserves the
floor and root offsets, and can show the solved skeleton and exposed leg
pixels. It produces GIFs, four-phase contact sheets, and a JSON report.
The default sample count is the largest native frame count among the
selected views. Use `--frames` for an explicitly resampled overview.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen /tmp/eve-rig --projection readable --clips idle talk walk run crouch jump interact think
python -m ambition_sprite2d_renderer.chargen.motion_review /tmp/eve-rig /tmp/eve-review --views front front_3q side back --clips talk walk run crouch jump --coverage --scale 3
python -m ambition_sprite2d_renderer.chargen.motion_review /tmp/eve-rig /tmp/eve-skeleton --clips run --skeleton --coverage
python -m pytest -q tests/test_chargen_limb_projection.py tests/test_chargen_mesh_eve.py tests/test_chargen_hanging_coat.py tests/test_chargen_hand_alignment.py tests/test_chargen_motion_review.py
```

Reachable static ankle targets, hand attachment offsets, raster axes, and
sample framing have focused regression checks. Held items, transform pins,
combat, runtime foot contact, continuous cloth deformation, and canonical
publication still require integration and review. Production Eve and Mallory
are unchanged.

## Mallory on the native rig

`mallory_chargen.py` supplies the sculpted head as native face parts, with
`mallory_mesh.json` controlling the standard expression vocabulary. Both sisters
share `rig_art.py` for the mesh-to-vector head bridge and rig writing. Mallory
uses the opt-in `crew_tailored` proportions, a mid-calf open hanging coat, and
piped trim. `poised_motion.py` changes idle, talk and think keys while keeping
the normal travel and combat library. The three coat pieces share the existing
two waist-suspended cloth bones; the two front silhouettes are not joined
across the opening. The far-facing cloth is painted behind the legs. This is
an approximation, not continuous cloth deformation or collision detection.

Generate and review the ordinary preview clips:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.mallory_chargen \
    /tmp/mallory-rig --projection readable \
    --clips idle talk walk run crouch jump interact think
python -m ambition_sprite2d_renderer.chargen.motion_review \
    /tmp/mallory-rig /tmp/mallory-review --clips idle talk walk run --scale 3
```

The `--no-mirror` flag is useful for quicker geometry studies. The default
build also emits the mirrored head artwork. The experimental entry point is
not a production target or published sprite. It does not yet attach a dossier,
implement item/contact IK for projected limbs, or guarantee collision-free
coat motion. Existing generated families and legacy garment cuts are retained.

### Formal tailoring and social posture

Mallory selects `outfit.outer_finish: formal_piped`: contrasting notched
facings on the fitted coat surface, a wider gold hem, restrained vertical
seams, and a waist join with no transverse silhouette stroke. The open
hanging coat matches the upper shell through the attachment overlap and
releases below it. Its separate animated panels retain their outer cut and
hem ink. This is an authored join, not a runtime silhouette union or a
collision solver. The older `piped` finish is unchanged. A standing neck
collar, layered ivory cravat, canonical GA seal, brass fasteners and sleeve
braid are authored in `uniform_parts` on the native rig.

The `crew_tailored` family uses narrower and shorter footwear and a more
tapered hand silhouette. The poised social profile uses an asymmetric
planted stance and resting hand near the hip, without changing locomotion,
combat, or contact clips. `sleeve_joint_ink: soft` also reduces the interior
shoulder seam. Opaque sculpted-head art is backed by one traced silhouette
to prevent pale rasterization seams between adjacent color regions; separate
face layers remain transparent. Neither the dossier nor item attachment IK
is implemented in this pass.

### Readable arm layering and independent rear hair

The readable projected-limb mode gives both arms a foreground trunk lane in
front views, and a behind-trunk lane in rear views. This follows the same
anatomical anterior-side convention from opposite camera directions without
moving the solved joints. The camera-side arm stays in the foreground in
oblique/profile views; the other arm uses measured depth. Foreground arms
still use head depth for head crossings. This is a deliberate stylized
silhouette policy for ordinary gestures and locomotion, not exact 3D
occlusion of arms deliberately reaching behind the body;
`direct` and `legacy` retain their geometric/previous depth choices. Mantle
flaps continue to follow their associated sleeve group. The natural empty
hand treatment now uses softer finger curl and spread; grasp and item fits
are unchanged. Soft sleeve joints use a cloth-filled elbow hub instead of
an additional outlined disc.

Mallory's ponytail and tie have an auxiliary bone parented to the sculpted
head. Their independent art uses the same model-space scale and neck origin.
In front and side views the rear lock is behind the neck and torso; in rear
views it lies over the nape. Small bounded pose-driven secondary rotation
keeps its tie anchored; this is not a simulated spring or dynamic strand
collision. The formal open coat retains more length and its front/rear
swing is partially coupled. Legacy hanging coats and closed skirts keep
prior motion behavior. These remain opt-in preview characters; no production
actor or canonical asset publication changes in this pass.


### Eve's hood wardrobe states

`outfit.hood` is an optional authored garment state (`none`, `up`, `down`).
`none` is omitted from ordinary generated records. The Eve target supplies
its corresponding artwork; this is not yet a generic Studio hat option or
a gameplay wardrobe state machine. For continuity with the existing Eve entry
point, the default is `up`.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen \
    /tmp/eve-up --hood up --clips idle talk walk run crouch jump
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen \
    /tmp/eve-down --hood down --clips idle talk walk run crouch jump
python -m ambition_sprite2d_renderer.chargen.motion_review \
    /tmp/eve-down /tmp/eve-down-review --clips idle talk walk run --scale 3
```

The same connected skull, authored facial channels and rig are used for both
states. The raised hood's aperture clears the native neck below the jaw.
The rear hood covers the nape and joins the shoulder garment with a separate
posterior drape. The head and hood art are partitioned after the shared depth
resolve; this preserves occlusion and the shared outer ink. A folded hood
rests on the torso in the lowered state. The exposed hair has a fitted crown, parted curls and six longer swept rear
locks. Rear hair is partitioned after depth resolution, so it stays behind
the anterior neck and mantle rather than painting over the face or chest.
The native smooth-neck profile and lowered anterior mantle opening expose
the throat without changing the posterior collar fit. Curved cloth bands
follow the folded hood surface, and the rear connector has a flared lower
edge rather than an isolated head-shaped ring.
`chargen/hood.py` fits the posterior cloth parts to the resolved neck/torso,
so a later hooded target can reuse them with its own raised head sculpt.

Generate the two states into different directories. The material masks are
state-specific, including the face layers, so merely hiding the raised hood
part in an up-state rig is not a correct hood-down swap. The dedicated action rig now demonstrates lowering and raising the hood:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen \
    /tmp/eve-hood-action --transition --projection readable
python -m ambition_sprite2d_renderer.chargen.motion_review \
    /tmp/eve-hood-action /tmp/eve-hood-review \
    --clips hood_lower hood_raise --frames 16 --scale 3
```

The action rig has two native non-looping clips. A shared hood transform moves
all rim and shell materials through nine depth-resolved shapes; the wrist
targets follow the same rim in body space. One-hot visibility tracks select
a complete head/hood stage at each compiled frame; no fractional crossfade
of silhouettes is required. Body, sleeve, mantle and hand motion retain
native bones. During the rearward contact segment geometric arm depth is
selected explicitly rather than forcing the ordinary anterior-arm policy.
The action keeps the face neutral; the ordinary up/down rigs still provide
all facial channels. This is a separate action-authoring rig, not a complete
persistent wardrobe state machine. The two normal states and the action
rig use the same skull, body spec and skeleton. Hand contact remains an
authored approximation, and the final fold is a discrete garment swap.
Continuous cloth simulation, runtime state persistence, Studio controls and
canonical publication are not implemented. Existing characters are unaffected unless their target
opts into these garment parts. Production Eve remains unchanged.

### One-rig hood wardrobe and state-qualified motion

The earlier static `--hood` and demonstration `--transition` builds remain
available for isolated art review. `--wardrobe` now generates both states
and both actions in **one native rig per directional view**, including its
true opposite-facing artwork. There is no duplicate skeleton, torso,
skirt, mantle, sleeve, or hand art per wardrobe state. The two head art
banks preserve the appropriate depth-resolved facial masks, so blinking,
expressions and speech remain ordinary native channels in either state.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen \
    /tmp/eve-wardrobe --wardrobe --hood up \
    --clips idle talk walk run crouch jump interact think
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.hood_wardrobe_review \
    /tmp/eve-wardrobe /tmp/eve-wardrobe-review --scale 3
```

Ordinary clips are solved once; wardrobe variants retain the original
body, limb, depth, and cloth tracks and differ only in head/hood visibility.
The same endpoint drawings are used during ordinary clips and at the start
and end of the hood actions. Intermediate stages use the existing sculpted
transition art (neutral face). All visibility changes are held one-hot
swaps. The two actions share a fixed 64-frame / 25 ms clock in every view;
the build rejects a directional clock or stage mismatch. Action endpoints
use the model-space pose at ordinary idle phase zero.

The authoring row graph is written to `wardrobe_rows.json` and each rig's
`chargen.wardrobe_motion`. `chargen/wardrobe_motion.py` provides reusable
visibility banking, row qualification, and a reference preview selector.
The first state has the unqualified row names (`idle`, `talk`, `walk`, ...).
The lowered state has `idle__hood_down`, `talk__hood_down`, etc. The
`--hood down` option changes only the initial selection/default visibility,
never the meaning of those row names. Both actions are nonlooping; only
completion of `hood_lower` commits `down`, and completion of `hood_raise`
commits `up`. Ordinary motion changes and changes of direction do not
change the selected state. The preview policy cancels an interrupted
transition back to its source state; it does not reverse mid-pull or queue
a second request.

For a non-canonical runtime-format part-table export:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.hood_wardrobe_publish \
    /tmp/eve-wardrobe /tmp/eve-wardrobe-parts
```

This uses `RiggedCharacter`'s ordinary facing-row mapping and the existing
part flipbook recorder to export one shared part atlas/table. State-qualified
locomotion retains the original smooth-pose tween mode, and hood transitions
step between native frames. `--rows idle idle__hood_down --no-mirror` is a
small export smoke test. The export manifest records whether the row set is
complete. It is not the canonical sheet/actor publication pipeline.

**Runtime boundary:** the `wardrobe_rows.json` graph describes authored
row choices; it is not yet a Rust runtime schema. The current renderer
consumes compiled part-frame rows, not live Python opacity channels. The
Rust actor/action controller must own a persistent per-actor hood state,
select state-qualified rows before ordinary facing resolution, start the
appropriate one-shot action, and commit its target on action completion.
It must preserve the state across movement, conversations, and facing
changes, and define interruption/rollback behavior. Do not register this
experimental output as production Eve until that controller and normal
publication contracts are integrated against the actual current engine.

### Eve's continuous flared skirt

Eve opts into `outfit.bottom_cut = "soft_flared"` with
`bottom_drape = "hanging"`, `bottom_flare = 0.50` and
`bottom_hem_band = 0.060`. The underlying body spec and waist pivot are
unchanged. `soft_skirt_loft` in `chargen/drape.py` fits smooth monotone
radius curves to the waist and hem while sampling the existing fitted
upper-skirt envelope for hip clearance. This avoids copying a protruding
hip ring followed by a narrower crotch ring into the cloth silhouette.
The hem may widen for body shapes that require extra clearance.

The skirt is still a single articulated shell with nine waist-matched
fullness alternatives. The new cut releases extra cloth earlier around a
raised knee and retains more material near the moving hem. The visible
front arc is used by both the part painter and its projected-fit table;
this gives the hem and its binding consistent curved edges. Tapered fold
planes extend into the hem band using the same angular fields. These are
shared 3D garment surfaces, not per-view drawings. The classic cut
remains the default and retains its previous rendering path.

Generate both hood states on the shared rig and review the revised cut:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen \
    /tmp/eve-skirt --wardrobe --hood up \
    --clips idle talk walk run crouch jump interact think
python -m ambition_sprite2d_renderer.chargen.motion_review \
    /tmp/eve-skirt /tmp/eve-skirt-review \
    --clips idle__hood_down walk__hood_down run__hood_down crouch__hood_down \
    --coverage --scale 3
python -m pytest -q tests/test_chargen_soft_skirt.py
```

The fit remains a sampled-envelope approximation, and cloth swaps remain
discrete. It does not prove clearance over the entire cycle, and fast
running or jumping can still expose some leg artwork. The ordinary body,
head, motion library, hood transition endpoints and wardrobe row graph
are otherwise unchanged.


### Mantle sleeve occlusion

A mantle is an outer shoulder garment, not just a detail painted on the
trunk. Resolve its rest ordering after the ordinary arm-depth pass: keep
each flap above its own sleeve, and the central drape above both upper
sleeves. The native depth sorter reserves a foreground sleeve lane below
the mantle, while the distal arm and hand retain their ordinary depth
choices. Rear arms remain behind the torso in readable projection. This
changes paint order only; the limb solver, cloth attachment transforms,
wardrobe bank visibility and skirt geometry are unchanged. Rigs without
a short mantle do not use the additional lane.

Review idle and active gestures from both axial and oblique views. The
remaining shoulder-flap joins and extreme raised-arm poses may still need
more detailed cloth deformation; this is not per-pixel cloth collision.

### Gathered shoulder cloth and continuous sleeve ink

Eve uses the opt-in `Mantle(cut="gathered", clearance=1.37,
neck_opening=.075)` and `outfit.sleeve_joint_ink="continuous"`.
The main capelet has rounded longitudinal edges, a raised front hem,
fold planes that narrow into the clasp, and one continuous decorative
binding. Moving shoulder underlaps remain attached to the existing
mantle bones but carry no second binding. The existing garment depth
constraint remains intact. The rounded profile is sampled along the
side edges as well as the horizontal arcs; drawing straight chords
would hide the designed shoulder curvature.

The continuous elbow style omits the proximal circular ink on the
forearm's anatomical underdrawing as well as its sewn sleeve. It keeps
joint fills and the outside rails, with butt-ended strokes at the join.
This prevents the bare arm's ring from printing through the upper sleeve
when the forearm paints ahead of it. A feature-bound silhouette backing
for the cloth elbow lies behind both sleeve fills, preserving the outer
outline where the joint extends past the trunk. A restrained cloth-tone
edge distinguishes foreground crossings. It is still independent articulated
part artwork, not a general union-of-silhouettes renderer. Extreme arm
bends can expose a soft edge or an underlap; the standard and soft ink
modes and the classic mantle cut remain available for existing art.

Review both hood states and the hood actions on the same wardrobe rig:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen \
    /tmp/eve-gathered --wardrobe --hood down \
    --clips idle talk walk run crouch jump
python -m ambition_sprite2d_renderer.chargen.motion_review \
    /tmp/eve-gathered /tmp/eve-gathered-review \
    --clips idle talk walk run crouch jump hood_lower hood_raise --scale 3
python -m pytest -q tests/test_chargen_gathered_mantle.py tests/test_chargen_mantle_depth.py
```

### Eve: curl, hand, and cloth refinement

The lowered and raised hood share interpolated closed hair sweeps with a
finite five-tone hair palette. Graceful resting fingers are opt-in through
`body.rest_hand_style`; quiet and social poses use the relaxed alternative,
while energetic actions and item grips retain the usual artwork. Both native
clip compilers use the same hand selection policy.

The mantle keeps its original neckline and clasp. The shoulder underlaps
follow a larger but bounded angular range and release slightly as the arm
lifts. A conservative projected cape mesh tests overlapping forearm samples;
whole forearms can pass behind cloth, but hands retain independent depth.
This is an approximate painter order, not a per-pixel depth buffer or a
cloth simulation. The soft skirt's angular hem relief follows its existing
shape bank, and fold paint, trim and coverage tests use the same surface.
The variants remain discrete, and garment length and waist attachment remain
bounded by the existing rig.

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh.eve_chargen \
    /tmp/eve-polished --wardrobe --hood down --clips idle talk walk run crouch jump
python -m ambition_sprite2d_renderer.chargen.motion_review \
    /tmp/eve-polished /tmp/eve-polished-review \
    --clips idle talk walk run crouch jump hood_lower hood_raise --scale 3
```
