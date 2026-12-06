# GNU-ton Scholar: fighting-game / roster animation candidate

**Art authority:** the previously accepted D2 character, `gnu_ton_scholar_villain.svg` and its Python generator. This work **does not redraw the face, nose, costume, or underlying body**. It adds fighter-specific pose authoring to the same 19-bone SVG rig.

**Fighter output:** `gnu_ton_scholar_fighter.rig.json`, independently discoverable as target `gnu_ton_scholar_fighter`. The 10 original `gnu_ton_scholar_villain` boss animation rows remain untouched. Both rigs use the same editable SVG art and the same skinned part layers.

## Motion direction

The scholar is a fencer/caster, not a generic sword fighter:

- **Duelist neutral:** bent knees, staggered planted feet, quill presented in the near hand, book at the back hip.
- **Ground attacks:** rapid quill jabs, a fencing tilt, vertical flourish, low sweep, charged book/quill strikes. Anticipation, active silhouette and recovery are distinct poses.
- **Aerials:** distinct neutral spin, forward and backward swipes, upward quill reach and downward attack. Both feet move with the body instead of staying pinned to the floor.
- **Defense:** a book-led shield/parry that raises the actual far-hand book *in front of the coat*, rather than a generic clenched-fist block; spot dodge, forward/back rolls, air dodge and tech.
- **Concept specials:** neutral open-book invocation, advancing quill thrust, upward casting lift, and book counter. These are **visual candidates**, not executable moves.
- **Grabs and throws:** both arms reach without weapon props, hold, pummel, release and four directional throw poses.
- **Reactions and traversal:** knockback, tumbling, prone/getup, jumps and landings, ledge and wall transitions, item poses, taunt, entrance, victory and loss.
- **Smash reaction vocabulary:** a hit at the head, body or legs and in the air (`hit_high`, `hit_mid`, `hit_low`, `hit_air`, each ending on its settled recoil); launches up, back and down; prone face up and face down; a run brake (`run_stop`); a floor tech that slaps the floor with the book, and a tech roll. The grounded ones are planted on the floor when drawn (`frame.plant`, `PLANTED` in the pose library).

There are **105 authored animation clips**. Ground movement and defensive holds loop; attacks have anticipation → active → follow-through/recovery beats. The common `humanoid.Body` forward kinematics and two IK legs remain the only pose solver. The drawing remains an editable labeled SVG.

## Source paths (submodule-relative)

- `scripts/gnu_ton_scholar_fighter_poses.py`: semantic pose *values* and reusable clip helpers
- `scripts/build_gnu_ton_scholar_fighter_rig.py`: generates the new fighter rig doc without rewriting the boss SVG/catalog
- `ambition_sprite2d_renderer/targets/characters/rigged/gnu_ton_scholar_fighter.rig.json`: generated independent fighter target
- `tests/test_gnu_ton_scholar_fighter_rig.py`: renderer and geometry contract tests

## Rebuild and test

From the submodule root:

```bash
cd /home/joncrall/code/ambition/tools/ambition_sprite2d_renderer
uv run python scripts/build_gnu_ton_scholar_fighter_rig.py
uv run python -m pytest -q tests/test_gnu_ton_scholar_fighter_rig.py
```

The builder requires the D2 SVG and boss rig to be installed first (the previous D2 overlay). **Do not regenerate the SVG to change fighter poses**. Edit the fighter pose library, run the fighter builder, and publish `gnu_ton_scholar_fighter` via the existing sprite renderer workflow.

## The face stays clear

A pose that is held (the stance, a loop, the end of a row) does not put the quill arm, the hand or the quill in front of the face. The stance is a low guard: the hand in front of the chest, the quill forward as a foil. A strike can go through the face; a hold can not. An arm that is up reaches forward of the face (`nu` near -40) and not along it (`nu` near -80). The boss rig copies the stance, so build the boss rig also (`scripts/build_gnu_ton_scholar_boss_rig.py`) after a change of it.

## Integration limits

- This is a **publishable animation/rig target**, not yet a selectable fighter in Ambition. The game still needs character registration, move commands, timing/active-frame binding, hitbox/hurtbox authoring, projectile/reflect/counter behavior, shield/dodge rules, asset selection and facing acceptance tests.
- The motion library's in-sheet root offsets illustrate poses; the runtime movement controller remains authoritative for horizontal motion, jumps and knockback.
- Standard fist artwork is reused for grabs and item poses; open palms and distinct item sockets can be authored later if needed.
- This rig shares the D2 *face* with the boss but does not alter the game's currently shipped rider.
- Sprite image acceptance should be repeated with the native `resvg-py` renderer. Review renders produced with CairoSVG are not guaranteed pixel-identical.

## December 5 redesign pass

The shipped fighter and mounted-boss rider share the revised SVG artwork.
The coat, peruke, book and quill have been redrawn within the existing rig;
no chargen dependency or new anatomy solver is introduced. The 49 part
names, 19 bones, rest joints and actor identity remain stable.

The active combat table is now `game/ambition_content/assets/data/movesets/gnu_ton.ron`
in the parent repository (the original integration-limit notes above describe
its October candidate state). The melee and Fluxion pose timings now target
that table's Active windows. Opticks presents the book, Third Law shows its
guard from the start, and the portal special gestures downward before its
exit pose. `special_air_down` is a distinct gravitation plunge; its movement
is still supplied by the engine's existing impulse. No damage, knockback,
physics, portal-fist placement or attack timing values are changed. The
separate boss rig still preserves the original boss row order.

Rebuild all three shared rigs with the existing art/rig builders. Full
publication and in-game balance remain acceptance tasks.

## Anatomy and grip refinement

The follow-up preserves the 49 art parts and 19 bones, but revises hip,
knee and ankle bind geometry, with matching breeches, stockings and shoes.
The breeches seat is behind the thighs rather than a separate waistcoat
plate. The skirt panels hang from the pelvis, behind both legs, and their
motion follows bounded trailing angles instead of torso rotation. The coat
front remains open. Both leg chains use the same anatomical knee bend.

The Principia and all its open-book variants share the far hand's joint
and rotation. The arm, cuff, book and grasp have a stable paint order;
closed/open book visibility is held rather than crossfaded. Ordinary movement
holds book orientation with only a small amount of motion. The guard and
back-air poses deliberately expose the book silhouette. These changes do not
modify the active windows, clip counts, damage or physics of the previous pass.

All three scholar targets use the shared part publisher, retaining named
mount tracks. Held poses and selected locomotion loops interpolate in the
published hierarchy; contact/flip rows retain authored stepped playback.
The renderer tests sample every clip for book visibility, mount and depth
invariants. Inspect runtime part playback and in-game collision alignment
when accepting the art; the new anatomical bind joints are not a change to
the gameplay collider.

## Book presentation depth

The book arm has a fixed depth stack: the upper sleeve crosses in front of
the coat, the forearm and cuff lead into the book, and the grip paints over
either book drawing. The head stays above that stack. Shield raise, hold,
hit, release, parry, Opticks and Third Law use a constant quill-arm depth
in the gap between the book shoulder and forearm. This exposes the cover
without moving the book independently or animating through intermediate depth
orders. Ordinary attacks keep their original foreground quill policy.
Presentation entry/exit at the ordinary stance is pixel-identical under
either policy; the tests compare both renderings. Guard and parry elbow
angles hold the book clear of the face and the lowered quill.

## Front and rear viewpoints

The existing three-quarter rig remains the authority for all original rows.
`gnu_ton_scholar_axial_art.py` shares its material palette and design scale,
while authoring separate, editable front and rear SVGs with their own joint
markers. `build_gnu_ton_scholar_axial_rigs.py` builds the two matching rigs.
The topology is the same: `near_hand` carries the quill (anatomical left),
`far_hand` the Principia (anatomical right), and the pelvis owns the coat tails.
The front shows the face, lapels, cravat and decorated book cover; the back
shows the gathered wig, coat seams, rear skirts and plain book cover.

All three scholar publication targets append `idle_front` and `idle_back`.
These are 16-frame, 100-ms looping rows with planted feet, a stable held body with subtle head acting,
independent wrist-mounted implements, and a blink in the front view. They
publish into the same runtime part atlas as the original rows. Explicit
`~mirrored` aliases draw the identical axial view for the opposite lateral
facing, so the engine's ordinary mirror policy cannot swap the implements.
The rows have independent bind geometry: do not apply side-view combat poses
or interpolate across view changes. Automatic gameplay view selection, a
turnaround transition, and axial combat/dialogue rows are not added here.

To rebuild just the axial artwork and rig documents, from the renderer root:

```bash
uv run python scripts/svg_art/gnu_ton_scholar_axial_art.py
uv run python scripts/build_gnu_ton_scholar_axial_rigs.py
uv run pytest -q tests/test_gnu_ton_scholar_axial_rigs.py tests/test_gnu_ton_scholar_fighter_rig.py
```

Then regenerate the three existing scholar targets from the game root.

### Front face reconciliation

The three-quarter face remains the art reference. The front generator's
`front_face` and `front_expression` author its frontal nose, cheek planes,
chin, eye sockets and thin mouth at corresponding vertical landmarks.
The front curls are set a little farther apart to expose the eye corners.
The rear drawing, bind joints, head pivots, expression channels, and all
combat rows remain unchanged. The front face stays opaque during its blink;
only the eye art switches. This is still axial idle art, not a new directional
combat or dialogue library.

### Continuous jacket shoulders

All three views use `coat_upper_sleeve` in the bespoke art generator. The
proximal sleeve contour is a separate `near_shoulder_ink` / `far_shoulder_ink`
part below the torso; the matching blue sleeve fill and distal contour use
the existing upper-arm part and depth policy. Both contour runs come from
one spline and both parts bind to the same shoulder pivot. The body and sleeve
fills occlude the internal cap outline, while the exposed silhouette retains
its ink. Cloth shading is inset at the shoulder, not a closed joint ring.
These two extra parts follow the existing upper-arm tracks during interpolation.
The guard depth policy, skeleton, implement grip, and all animation channels
are unchanged. Rebuild the three-quarter art and its three rig documents,
then the axial art and its two rig documents after modifying the shared helper.

### Rear-view implement and sleeve depth

The rear idle is not a mirrored front idle. Its Principia and quill are
carried on the side of the torso away from the camera: both render behind
its coat and arm artwork. The rear forearms and cuffs render below the
upper sleeves, so the nearer elbows cover the overlapping distal fabric.
The hands remain above their cuffs but below the upper sleeves. This order
is fixed for the entire rear loop (and its identical alternate-facing row).
The front and three-quarter book-presentation policies are unchanged;
implement pivots, track parents, pose channels and bind geometry are unchanged.

### Stable axial holds and handedness

The front presents the Principia at screen left and the quill at screen
right; the rear reverses those screen positions, preserving the same
anatomical hands. The near/far bone and track identities are unchanged.
The axial idle fixes pelvis, torso, limb and implement transforms. The
previous tiny pelvis oscillation drove a disproportionate IK knee swing
near full extension, and small subpixel joint translations caused the
recorded raster phase to change. A restrained head nod and the existing
blink remain; no combat clip or shared renderer policy is changed.

### Facial silhouette and peruke occlusion

The frontal face tapers below the cheekbones into a small rounded chin,
using the oblique face's height landmarks. `scholar_eye_open` supplies the
same open-eye contour and upper lid for both frontal eyes (reflected in
head space) and the oblique near eye. The front brows use the same neutral
brow control points. Front eye parts render below the crown and temple curls
so hair naturally occludes the extreme outer brow ends. The oblique temple
rolls move upwards and towards the face, concealing the ear. All views use
`scholar_rolled_curl` for their roll geometry; in the rear the six rolls
render beneath the rear wig mass, neck and coat. The enlarged rear nape
continues into the tied queue. No new bones, pivots, pose channels or
implement placement changes are required.


## Shared publication

Publish only `gnu_ton_scholar_fighter`. It includes the distinct rider rows,
the rider apple reaction as `boss_tumble`, and both axial idle views with
their alternate facings. The four support rigs are authoring inputs, not
publication targets. The rider keeps its own gameplay scale and named boss
row bindings. The shared sheet retains baked pages for the boss renderer.
