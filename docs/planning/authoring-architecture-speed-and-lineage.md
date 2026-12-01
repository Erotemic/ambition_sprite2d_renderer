# Character authoring: architecture, speed, and lineage

**Status:** handoff updated 2026-12-01. Use the open work below for sprite
authoring, preview, publication and related runtime checks. The
[Ambition queue](../../../../docs/planning/queue.md) selects work across
engine and game programs.

The sprite submodule owns authored material and the Python tools that prepare
it. Ambition owns the native schema, runtime behavior and game selections.
Keep the current submodule and the shared publication contract. The linked
documents keep design decisions, operating instructions and completed evidence.

## Remaining work

### Authoring and iteration

1. **Primitives.** Inventory real duplicate geometry, timing and drawing
   operations in new and existing targets. Review stroke geometry, caps,
   opacity, and color rounding first. Use the
   [shared authoring guide](../authoring/primitives.md) and
   `python -m ambition_sprite2d_renderer.devtools.authoring_duplicates`.
   Finish a group when two real families use the common implementation, or
   the remaining differences have a documented purpose. Compare actual
   frames and products. Add coverage to the existing duplicate check only
   when it can identify a confirmed duplicate without rejecting a distinct
   contract.
2. **Parts, pose and reusable motion.** Select a current family with a mount
   or motion problem. Use the evaluated pose for paint, attachments, body
   measurements and sockets. Keep anatomical track identity when raster,
   parent or view changes. Use named slots for independently sampled action
   channels, and the existing family geometry for reusable anatomy. Roo and
   an unrelated articulated family are reference customers. Finish when
   keyframes, intermediate poses, transitions and both facings preserve
   the intended joint frames, floor contact, paint order and draw cost.
3. **Single-frame preview and source edits.** Use the selected target or rig
   and keep its actual view, anchors and dependencies. Compare raw rig
   previews and target-composed previews within their declared scope.
   Keep the earlier poses that a target's trail or other effect needs.
   Investigate named previews that prepare unused clips or import unrelated
   backends. A cold request must render the selected pose and match its
   expected anchors and pixels. For a new source-edit route, demonstrate a
   save to its real source, a rebuild that preserves the edit, a repeat
   rebuild with no source writes, and rejection of a stale draft. Keep
   disposable projections read-only. Pointed Polygon, PCA, Robot v3 and
   Scientist already have source routes. See
   [SA1](../../../../docs/planning/engine/asset-authoring-and-prepared-media.md#sa1--editable-sources-and-disposable-sprite-projections)
   for their contracts.
4. **SVG conversion only for a selected customer.** For a redesign, authoring
   problem or measured cost, compare the existing source with the proposed
   editable scene. A reviewer must be able to edit it in Inkscape and check
   frames, layers and metadata. Fix capture gaps or unnamed groups only if
   they block that customer. Keep Jon's visual acceptance before replacing
   its PIL source. Remove the displaced drawing or merge-back path after
   the new source is accepted. See the
   [SVG migration contract](../../../../docs/planning/engine/svg-component-character-migration.md).

### Lineage and shipping

1. **Continue the visual-era audit.** Eight reviewed lineages have 25 visual
   eras from 41 milestones. The maintained catalog has 66 current-source
   looks. Compare whole-character stills for the next lineage. Coalesce
   adjacent revisions of one appearance and keep their commits, references
   and authorship. Record the reason for each distinct era and reproduce
   the census against the selected publication. Port important missing
   looks into current sources and verify the maintained set with the
   archive unavailable. See the
   [design history workflow](../../design_history/README.md#use).
2. **Select a shipping set before adding skins.** Q170 leaves the choice of
   looks to the game. Link each selected generation to an audited era,
   publish it through the normal pipeline, and distinguish review looks
   from shipped skins in the Inspector. Use actual package bytes per tier.
   Selection UI, unlock rules and the Android tier set still need product
   choices. Judge missing-row fallbacks for each selected look. Keep a
   variant with its own kit a separate character when the design calls for
   it. The player robot versions already have this distinction. See
   [the generation design](../../../../docs/planning/game/character-generations.md).
3. **Prove presentation-only skins.** The engine already carries `WornSkin`
   and requests its art. For the first selected skin, verify phase mapping,
   body-box scaling and deliberate row fallbacks. Add a headless proof that
   the same actions produce the same body, combat geometry and simulation
   state with and without the skin. Inspect the selected tiers and package
   output before expanding the set.

### Publication and runtime

- **Profile before changing costs.** G1–G6, the worker memory budget and
  regional atlas passes are implemented. Measure a populated no-op build,
  one motion or raster edit, or an actual memory-limit case when that
  workload matters. Name the affected stage, current cost and exit target
  first. Preserve source and absence evidence, replay checks, stable layout
  and fresh-build equivalence. Stop when the target is met or repeat
  measurements put the remaining saving within run variation. Do not
  schedule Goblin-specific tuning or a persistent cache without evidence
  of a meaningful cost. See the
  [generation receipts](../../../../docs/planning/engine/sprite-generation-and-iteration.md)
  and [publication workflow](../../../../docs/tools/sprite-publication.md).
- **Hardware acceptance.** Run `scripts/measure/rig_packet8_gpu_bench.py`
  on a hardware GPU against the current direct and composed paths. Record
  load and readiness time, source draws, finishing pixels, GPU time and
  retained bytes. Measure per-pane pixels with `capture_scene` when a view
  is costly. Count part, required baked and composed textures
  separately. Exercise rotated and tweened parts, quality changes, effect
  parity, room transitions and portal views at game scale. Include the
  first frame of a new atlas page and thin outlines. Use the result before
  selecting batching, instance buffers, palette work or wider raster
  changes. See the
  [runtime protocol](../../../../docs/planning/engine/runtime-rigged-sprite-animation.md)
  and [Mary-O parity contract](../../../../docs/planning/engine/mary-o-part-realization.md).
- **Runtime pose and attachment gaps.** Reproduce the authored-row loop
  mismatch before publishing a single loop rule for animation and landmarks.
  Check the shark saddle against its required published pose attachment.
  For a selected body-rig customer, publish explicit track-to-joint
  bindings and verify pirate equipment, pivots and both facings with
  `scripts/measure/measure_track_joints.py`. Body-rig admission stays off
  until Jon approves the changed hurt geometry and the app suite passes
  with it on. Convert more pirate limb or neck rasters only if a current
  measurement improves on the historical 38% saving. A bounds consumer
  needs its own landmark witness. See the
  [semantic part contract](../../../../docs/planning/engine/semantic-part-rendering-and-ragdolls.md#pose-authority-attachments-and-future-physics).
- **Effects and held items.** Verify posed hands through the held-item
  up, down and back rows, including mirrored aim and the authored strike
  volume. Settle the melee agreement workflow with Jon before changing its
  geometry authority. For the cosmic barrier, prove complete part-group
  coverage or an intentional fallback for five parts over two pages,
  rotation, scale and reflection. Check independently owned reader leases,
  tier and form changes, rewind, portal transit, another live room and
  owner despawn. Exercise the material and mesh. Keep headless builds valid.
  Keep
  [rig-impostor containment](../../../../docs/planning/tracks.md#rig-impostor-containment--a-part-drawn-body-is-drawn-whole-or-refused)
  in its selected engine work. Consider a general mask or contour cache when
  a second group effect needs it or current art exceeds the barrier limits.
  Compare hit-flash changes and other composition work against the measured
  material path. An optional physical pose provider needs a real mechanic.
  See the [effect and lifecycle contract](../../../../docs/planning/engine/semantic-part-rendering-and-ragdolls.md#part-group-geometry-and-barrier-lifecycle).
- **Conditional compatibility and density.** The old parity run recorded
  8–26 pixel differences between feet metadata on Director, Officer and
  Medic. It also found half-pixel blur or 2–8 pixels of clipping on some
  baked Mary-O frames. Recheck current readers and a shipped baked fallback
  before choosing a repair. The
  cast-wide texel-density rollout remains on hold. Resolve manifest-derived
  collision scale and world heights, then measure tier, mipmap, page and
  composed-cell limits before choosing a rollout. Ultra vector-source
  realization also requires a real quality target and measured cost.
  See the
  [density constraints](../../../../docs/planning/engine/character-texel-density.md).

## Current implementation status

| Area | Verified checkpoint |
| --- | --- |
| Shared math and paint | Multiple families share IK, geometry, scalar keys, Bézier and ellipse sampling, contour and outline pens, and glow compositing. The latest contour pass removes 16 local samplers and preserves 228 publication files. |
| Parts and motion | Paint records attachment graphs for Roo, the Train Robber, the equines, Gargoyle, Giant Spider and other families. Keyframes and pose actions share the existing evaluators. Native single-frame previews sample the Searchlight Crawler, Moon Steel and Iron Lotus slots independently. |
| Direct iteration | Dedicated canonical requests and explicit shared owners skip catalog discovery. In five cold Cactus Cat runs the median falls from 1.03 to 0.13 s and peak RSS from 119 to 33 MiB. The checked PNGs and 1,936 catalog entries match. |
| Publication | G1–G6 are implemented. Memory limits cover concurrent workers. Part recording preserves needed geometry. Runtime atlas passes retain unchanged regions. Native hardware validation is listed above. |
| Lineage | All 66 maintained looks rendered without the archive in the latest check. Iron Lotus and Moon Steel have editable parts and keep their archived references and review crops. |

Native SVG rig previews, effect composition and Perfect Cellular
Automaton use the same phase and floor offset for a selected frame.
The SVG mites use the shared idle measurement for their gameplay
body bounds.

Marie Curry, Leib-Knives and Anne Druid use the same side-view arm,
hand, and equipment hierarchy. Their arm rasters change length along the bone
as the wrist moves. Marie can preview the ladle at its own phase with
the body held at one pose. Leib's slash mark uses the same local raster
composition as the dressed arm. See [local artwork](#22-local-artwork-and-stable-attachment-frames).

Both Marshal Gallus looks publish the quickdraw as shared arm and
equipment tracks. The revolver changes mount from holster to hand.
Mary-O's Cosmic form uses the same hybrid publication entry point.

Anne Druid's record and Marie Curry's toss take their launch point
from the release pose. The equipment path uses its own phase after
launch.

The Train Robber train, robot, and transformation share wheel dimensions,
headlamp paint, and the pressure gauge. The robot and transformation share
arm and leg paint and evaluate the same gripper attachments. The
transformation can draw a pose with neither playable target loaded.
All 72 publication files for the three forms match. The 64 maintained
variants keep their images and provenance.

Hermit Crab, Mantis Shrimp, Kappa, Octopus, and Sea Anemone use the
same yaw projection. Octopus and Mantis Shrimp use the same limb pose
for depth sorting and paint. Octopus evaluates eight arm paths per
frame, down from 16. In four sampled Mantis Shrimp poses, the arm solves
decrease from four to two, the abdomen evaluations from five to one,
and the camera setups from nine to one. The paint scopes record the 35
parent links. All 120 publication files and all 64 maintained variant
images and records match.

The 27 standalone cast members and 17 looks in the Crypto Crew and
two ninja families load their round recipes on request. Their
side-view renderers use the same authored art and poses.

The first consolidation checked Cactus Cat, Snake Eyes, Card Shark,
Lampy Rider, Cuckoo Clock, and Wanda. The six before/after publications
match all 139 members, including actor metadata, review art, parts, and
quality tiers. They pass deep checks and reuse their selected bundles.
The [shared primitives guide](../authoring/primitives.md) names the entry
points. The duplicate report groups syntax matches for review. The named
canonical requests for the four western characters each paint one frame.
Their pixels match the full-publication stills. A cold and a warm maintained
review both completed for the two Alice looks and the original Robot look.
The Train Robber's two forms and transformation publish through these
same APIs. Its linkage tests check the independently keyed doors, arms,
mask, and wheels.

The train and robot painters record the parent of each track at its
evaluated placement. The two separate parent tables are removed. The
robot places its scarf in the head frame and reads its swing from the
pose. In 32 samples across both facings, a separate scarf sample keeps
the socket, other transforms, and paint order. The robot and the
transformation share one gripper. The robot retains its first finger's
91-degree tip flexion. The transformation uses 106 degrees for all
three tips and keeps its discrete samples through the covered joints.
The train and robot publish 55 and 56 parent links. All 766 sampled
frames and all 72 files across the three bundles match. Each bundle
passes deep verification and reuse.

The wildlife kits use `ScaledFrame` for scaling about the ground pivot
and `Gait` for the two regional stance fractions. All 1,184 checked
frames across 32 targets and all 63 publication files for the Asian
Black Bear, Japanese Macaque, and Tanuki match. Each bundle passes the
deep check and is reused. Naga loads the shared geometry, curve, and
part APIs and passes its part-first publication check.

The floor step and surface gait share their stance and swing equations.
The bandits retain a 58% stance. Bob and the creature builders retain
their own pitch gains. All 1,483 frames across 30 checked targets, all
111 files across five deep-checked bundles, and all 50 files from 11 rig
builders match.

The stage cast uses the common two-bone limb solve. The paint adapter
applies the cast's 0.05-pixel reach margins and bend direction. Mummy
and Cave Bear use intermediate bends. The adapter blends the middle
joint and keeps the same tip. The point solver returns the authored
goal exactly when it is within reach. All 1,258 checked frames across
34 targets match. The six deep-checked bundles match all 132 files.

Replicator, Replicator Copy, and Free Radical use the common canvas.
Free Radical keeps its oval resolution and the offsets and widths of
the bond strokes. All 1,419 checked frames across seven targets and
all 105 files from five deep-checked publications match.

Hedge Fund and Moving Goalposts use the common canvas. Goalposts
retains its net and telescoping geometry. Hedge Fund retains 12
samples per cubic segment and fades before reduction. Naga uses
the same open stroke helper. Of 1,416 frames from seven targets,
1,306 match exactly. The other 110 are Hedge Fund frames with at
most 20 different pixels each at a foot edge. The difference comes
from cubic evaluation at a raster boundary. The three publication
bundles pass deep verification and reuse. Their actor metadata and
sheet placement data match.

Cactus Cat and Roo place their tail sections in the parent's frame.
Cactus Cat samples its tail phase independently of the body. The
attachments retain their order in 192 interpolated walk and run poses
in both facings. The largest link length difference is 0.208 pixels
at the published placement precision. All 212 frames and all 24
publication files match.

Fia keeps each sprite track when her transformation selects a new
texture. Her three forms keep all 108 checked transformation frames.
Her published bundle records 80 parent links, including torso to waist
panel and panel to hem. Across 72 sampled poses, the largest coat socket
error in parent coordinates decreases from 0.354 pixels to rounding
noise. The full-resolution atlas area increases by 2.3%. The bundle
retains 44 of its 54 files byte for byte. The two transformation rigs
and the part atlases and tables change.

Fia's three cold stills now prepare one rig each. The previous path
prepared 22. The images match. In one local production build, the
portrait step takes 3.0 s, down from 33.5 s. The bundle passes deep
verification and reuse. This meets the single-rig still requirement.

Townsfolk use the same idle still writer as Fia. In four cold calls
(Port Wren, Village Nagisa, Peyote Lean, and Quison), preparation draws
one view and solves one clip. The earlier route drew 5–10 views and
solved 31–57 clips. The full frames, idle poses, and cropped PNGs match,
including Nagisa's asymmetric art, Peyote's gear, and Quison's frame
padding. In one local run per target, cold calls took 1.3–1.7 s, down
from 3.7–7.6 s. Port Wren and Quison pass the deep check and reuse
their bundles. All 62 files match. The portrait step reuses the
prepared rigs and takes about 0.05–0.06 s in both builds.

Alice v2 uses its portrait poses to request six clip views and three
rigs. Previously it solved 605 clip views and prepared five rigs.
Fia and townsfolk use the same selection API to prepare idle.
Across three cold calls to Alice's registered portrait hook, median
time decreases from 13.6 s to 11.5 s and median peak memory decreases
from 419 MiB to 400 MiB. The portrait PNG, portrait RON, and canonical
still match. The editable multiview SVG keeps all five views.
Portrait rigs are temporary. Before this cut the portrait build replaced
the sheet's five review rigs. The published review rigs now match the
149 clip views that the sheet builds. The other 25 bundle files match.
The bundle passes deep verification and reuse.

Fia's three maintained recipes use current targets. All three historical
stills render from `957d29d`. They are 1–2 pixels wider than the current
stills at the same height. The bespoke artwork first appears at `5750934`.
That revision requests a torso loft option that the geometry supplies in
`957d29d`.

The Fia recipe selects the head for the idle still, the sheet, and both
ends of each transformation. It uses the same art scope that Alice and
townsfolk use for gear. A plain chargen draw loads no character target.
All 162 publication files match. The three bundles pass the deep check
and are reused. All three maintained stills match their former hashes
and retain their reference commits.

Fia's transformation now binds two art views for the previous form and
uses the destination motion. It keeps the full-sheet cell positions.
Previous-form preparation drops from ten rigs and 114 clip-view entries
to two drawn views and zero clip solves per build. Across one local call
per form, median sheet preparation time drops from 25.7 s to 15.1 s.
Peak process memory across the three calls drops from 93 MiB to 86 MiB.
Each bundle drops 13 duplicate review files. All 123 retained files
match, including the transformation rigs and the runtime parts and
attachment tables. The three bundles pass the deep check and are reused.
The maintained stills retain their image hashes and reference commits.

Studio loads the named rows for Alice v2 and Fia from their recipes.
It prepares the selected row and returns one image in native coordinates
for a single-frame request. A checked Fia walk and Alice's One-Time Pad
each draw one art view. The right-facing Fia transformation draws one
view from each form. Across 24 samples, both facings of the Fia
transformation, a walk, two turnarounds, and two Alice actions match
their full-sheet frames.
The cache reuses unchanged preparations. Changing the previous form's
SVG bytes with the same file timestamp changes the next Fia preview.
All 153 files across the four native bundles match. Each bundle passes
the deep check and is reused.

Paul Diracula v2 uses the same lagged rotation response on the cape
during slash recovery. It adds a bounded correction to the authored
cape keys. Two slash frames change, by 5.084 and 0.410 degrees at
their keys. The other 83 frames match. Across 65 phases sampled in
both orders, the shoulder socket, body pose, and paint order match.
The two cape links keep their local position to rounding precision
across 80 published walk and run tweens. The bundle passes deep
verification and reuse. Sixteen of 24 files match. The eight changed
files are the part tables and atlases. The full atlas grows from
318×215 to 318×239 and the clip tables add 17 draws across the 85
frames. Both maintained stills match the visible crops from
`039a376` and `b0e13f2`.

The first draft of Marshal Gallus and Rocq use one limb model and one
common motion sampler. Each look supplies its shoulder and neck
positions. The painters keep their materials and silhouettes. Each
look sets its own lighting pose, death sequence, and appearance
channels. The maintained targets `marshal_gallus_v1` and
`marshal_gallus` keep the references `8141b7c` and `015613c`.
Both stills match the historical crops. Twenty frames per reference
also match their historical pixels and pose channels across idle,
walk, quickdraw, death, and seated.
All 316 frames and pose records match the current sources before the
change. All 42 files across the two bundles match. Both bundles pass
deep verification and reuse. The first draft's pen keeps its alpha
replacement, and Rocq's pen keeps its layer composition.

The two Gallus looks and the Supreme Leader now use one outlined pen.
It keeps the integer stroke widths and groups each translucent fill
with its outline. The first draft selects alpha replacement. Glow
supports filled ellipses and the steam rings. The spline sampler also
supplies the Catmull–Rom segment used by chargen. All 479 frames and
63 publication files match. The three bundles pass deep verification
and reuse. The four checked chargen SVGs and both Gallus reference
stills match.

Anchoring Bias, Motor Neuron, and Brainstorm use the same local contour
pen and Catmull–Rom sampler. The pen keeps their rounded point positions,
stroke joins, and ellipse samples. Applying source-over to the body
changes 43 Anchoring Bias frames and 80 Motor Neuron frames. Those
painters select alpha replacement for these layers. Brainstorm uses
source-over for the body and cloud. All three keep alpha replacement in
their effect buffers. All 249 authored frames and all 63 publication
files match. Each bundle passes the deep check and is reused.

A cold registered still draws one frame for Stagehand, Critic, Mime,
Asian Black Bear, Japanese Macaque, and Tanuki. The six images match
the stills from the previous 37-frame path. Stagehand renders with
Pillow and the standard library. The default and human admiral stills
match the previous maintained review output.

The shared bindings preserve all 376 checked Card Shark and Lampy Rider
frames and their recorded placements. All 48 publication members match,
including the hierarchy, actor, review and quality products. The two
characters pass the deep publication check. A check of 30 independent
motion combinations confirmed card release visibility, unchanged foot
placements, unchanged flight geometry during a glow change, and paint
order in both facings. A check of 534 interpolated poses from the
full-resolution tables confirmed the attachment positions. A reduced
quality table contains the atlas. The runtime reads motion from the full
table when it draws that atlas.

Roo and Pirate Raider match all 620 checked frames and all 50
publication members after the binding and pose changes. The body-rig
and quality outputs match. Roo's publisher samples each of his 576
frames once for both paint and semantic joints. A check of 128
published samples in walking, turning and airborne motion confirms
attachment lengths and paint order. Four out-of-order accessory
samples retain the hand and foot placements. Roo's maintained review
renders one current-source still. With the review crop, it matches
the canonical publication and authored reference `0b1f9227826b`.
The human look uses the original palette and costume through the
current pirate painter under the same `npc_pirate_admiral` identity.
All 570 archived poses from `ffb6038e7615` are raster-equivalent when
the current painter uses the archived pose values. At most 0.89% of
pixels in the combined visible bounds exceed the edge tolerance in
any frame. The human review samples current motion. The archived turn
has five frames at 44 ms each. The current turn has eleven at 20 ms
each. The historical sampling remains part of the reference. Both
current-source stills reuse their PNGs and report on a warm request.

**Single-pose lineage review, 2026-12-01.** Both admiral looks use
`pirate_admiral.render_frame` for named rows at the published frame
size. Each request paints one frame with Pillow and the standard
library. The PNG comparison uses the same pixel check as the
publication comparison. Idle, walk, the middle of the turn, and
air-forward match all four wallaroo reference frames exactly. For
the human reference, at most 0.87% of the visible bounds differ by
more than six channel levels. The human review turn uses frame index
5 of 11 samples. Its reference uses index 2 of 5. Both current idle
poses match their maintained stills before the review crop.

Roo's paint scopes now supply all 35 links in his published hierarchy.
Four pirates and the Kernel Guide use the same arm scopes. Their
cutlass, glint, pistol, and tablet attach to the evaluated hand or item.
Roo's floor check uses the same weapon frame and boot angle as paint.
In 2,064 walk link samples across both facings, the largest error
relative to the endpoint offsets drops from 8.55 pixels to rounding
noise. A separate sword angle moves the glint and keeps the grip and
other placements. The human walking leg and boot placements match.

All 806 authored frames match. All 25 Roo publication files and 85 of
the other 125 files match. The five other part tables and atlases change
at each quality tier. The summed full-resolution atlas area grows 3.3%.
The Kernel Guide's largest comparison between old and new published
keyframes has a channel difference above 12 in 2.11% of the visible
bounds. Each bundle passes the deep check and is reused.

The comparison harness reads the 664 published frames of Roo, Pirate
Raider, and Pirate Lookout from parts and from the SVG export's baked
pages. It reports a matching contract and shows the raster changes at
the published anchors. The three SVG contract checks pass. This tool
change retains all 74 published members of Roo, Raider, and Card Shark.
With only Pillow and the standard library, it compares 824 frames of
these before and after publications and finds exact pixels. The part
reader now uses the same RON parser as the comparison harness. Reading
Roo's 1.98 MB table took a median 0.66 s over three reads, up from
0.12 s. That increase was below 10% of a full Roo build.

## 1. Objective and design rules

Make it pleasant for a human (or an agent) to author, understand, modify, render,
and retain a character. Make the simplest correct implementation the easiest to
find. Make fast regeneration a property of the architecture, not a separate
renderer that drifts from the real one. Preserve the art and the distinct visual
history of the cast as shared machinery improves.

Three kinds of reuse matter:

- **Mathematics:** one implementation of a mathematical operation for a given
  contract (coordinate convention, units, edge cases). No new two-bone IK solver
  just because a new character has knees.
- **Construction:** reusable local art, attachment frames, motion evaluation,
  and family-specific building blocks, without forcing unrelated characters into
  one anatomical model.
- **Work:** evaluate, draw, rasterize, pack, and validate only what is needed,
  at the appropriate granularity. Reuse the results when their inputs agree.

A good abstraction is named for something an author understands, has a small
contract, has at least one real consumer, and makes the consumer simpler. For a
new cross-family abstraction require a second genuinely different consumer or a
clear existing duplicate to migrate. Do not make a new framework in parallel
with one that already does the job. Prefer extension, consolidation, and removal
of obsolete paths. Allow deliberately bespoke art and specialized mathematics
when the reason is concrete.

### Existing boundaries to retain

- Read [README](../../README.md), [GOALS](../../GOALS.md), [AGENTS](../../AGENTS.md),
  [design](../design.md), and the [motion authoring guide](../agent_motion_authoring.md).
  This document elaborates those directions; it does not replace them.
- The registered `Target` and its published products are the universal contract.
  `FrameSource` is a useful optional authoring adapter, not a required base class.
  A rig is optional. Procedural Python, SVG, config jobs, chargen, and hybrids
  remain legitimate. Static props and effects should not acquire a skeleton just
  to use shared geometry or rendering.
- This repository owns authored material, values, and authoring tools. The main
  repository owns the meaning of runtime schemas, rules, and simulation. A
  shared secondary-motion authoring model is appropriate here; live response to
  physics and the runtime interpretation of published data belong in the engine.
- No baked drop shadows; no new binary art committed; no new worktrees in agent
  workflows. Do not change gameplay identity, hitboxes, sockets, move timings, or
  skin mechanics as incidental consequences of rendering cleanup.

## 2. A small vocabulary for authors

| Concept | Author's question | Meaning |
|---|---|---|
| Shape | What does it look like? | Local geometry and paint: paths, fills, strokes, images, material effects. |
| Part | What moves together? | Local artwork with a stable identity and a pivot. It can change appearance without changing identity. |
| Rig | How is it attached? | Named coordinate frames and their parent relationships, possibly with constraints. No requirement that each joint has artwork. |
| Pose | Where is everything now? | A configuration or intent: joint transforms, targets, parameters, visibility, expression, view. |
| Motion | How does it change? | A time-dependent function or authored clip producing pose values. |
| Scene | What should be drawn now? | Resolved artwork, transforms, order, visibility, and optional effects. |
| Look | What version of the character is this? | A maintained appearance recipe selecting materials, proportions, art, and compatible motion/rig bindings. |

These are concepts, not seven compulsory classes or inheritance levels. A
projectile can be a function of phase that draws a shape. Chlorine can evaluate
several gas volumes directly. Roo can place parts on a rig. A look can point to a
plain existing target; it need not be a new format. The test is whether an author
can explain how an image was made by reading the source, not how many layers of
objects it passes through.

### 2.1 Geometry and coordinate conventions

Use plain tuples and numbers for ordinary geometry. The geometry-only portion
should be importable with the standard library. Use the existing `core/` and
`authoring/` boundary; the README allows Pillow in the render core but pure
mathematics need not import it. Consolidate vector arithmetic, dot/cross products,
rotation, transforms, interpolation, curves, and bounds. Prefer existing names
with documented conventions over a new vector class or overloaded operators.

Document the existing screen convention (x right, y down, clockwise-positive
angles, usually degrees in authoring). Convert explicitly to other conventions:
`part_flipbook`/hierarchy rotation radians, SVG units and affine transforms,
chargen's 3D coordinates, and runtime world coordinates. Preserve each legacy
caller's angle zero, bend sign, length, scale, and target-clamping semantics
through adapters. A reflection is not a rotation; specify handedness and local
versus world transforms explicitly. Do not silently normalize a legacy convention.

A reusable IK result should make the effective reachable target and joint
positions available (or have an explicit adapter to obtain them). Document
unreachable, coincident, straight, folded, and zero-length cases. Use
`authoring/skeleton.py:two_bone_ik` and `two_bone_ik_points` as the starting point;
inspect their actual contracts before migrating callers. A shared solver should
not import character palettes, motion libraries, or a drawing backend.

**Side-view knees, 2026-11-30.** `authoring/rig.py` supplies the angle and
point solvers and imports only the standard library. The procedural Robot,
Goblin, and Toon painters use `two_bone_knee` when source data sets the ankle
position. The function calculates the knee with the family's reach margins.
It uses the same bend calculation as the angle solver. All 188 checked frame
rasters match across six target configurations.

**Planar limb solving, 2026-12-01.** Heavy Robot and the Runge-Kutta
Duo use `two_bone_aim` to point the lower segment from the solved
joint to the authored goal. The Vikings and both Sanic looks use the
clamped endpoint. A pole selects the bend side. All 1,734 frames from
the four families match. All 120 files from the five checked
publications match. The bundles pass deep verification and reuse.

**Cast bend weights, 2026-12-01.** The cast uses the shared point solver.
The signed bend weight scales the joint offset across the aim line.
The cast supplies a downward aim when its goal is less than 0.001 px
from the root. Across 34,972 limb solves in 43 looks, the tips match
and the largest joint difference is less than 0.000000000001 px.
All 1,419 sampled frames match. The Anne Druid and Leib-Knives
bundles match all 44 files, pass the deep check, and reuse. The 64
maintained stills and their reference records match.

The three Heavy Pirates use the shared point solver and point rotation.
The legs keep the authored ankle positions. Across all 135 poses the
largest change in a hand position is less than 0.000000000001 px.
All 135 gameplay frames and 72 publication files match the references.
The bundle passes the deep check and reuse.

**Command Uplink, 2026-12-01.** The target uses `OutlinedPen` for
shapes and circular glows. This restores registry discovery after the
removal of the Supreme Leader's private pen. All 45 frames match the
version that used that pen. The bundle passes deep verification and
reuse.

**Canvas and cubic paths, 2026-12-01.** Loan Shark, Halo and Horns,
and Sunk Cost use the same round caps. The canvas can transform the
points and keep their stroke widths. The shark family, Halo and
Horns, and Sunk Cost sample cubic paths with their original Bernstein
basis. Stereotyping uses the contour pen and the shared gait. All 679
frames, 108 publication files, and 228 tween samples match. The five
bundles pass deep verification and reuse. All 64 maintained stills
and their references match.

**Shared spline and scalar samples, 2026-12-01.** The Vikings and both
Snakes on Planes looks use `core.curves.catmull_rom_path`. The Viking
pen sets the stroke resolution. Each snake samples the curve again at
equal distances to place its body sections. Train Robber, the pirate
crew, Chargen, and prop and effect authors use `authoring.rig.lerp`.
The migration removes 48 copies of the scalar formula. The duplicate
check finds those copies in the previous source and passes on the
current source. All 321 files from 14 bundles and all 64 maintained
lineage records match. The bundles pass deep verification and reuse.
Viking Warrior, Snakes on a Paper Plane, and Train Robber each render
one frame with Pillow and the standard library.

**Shared screen vectors, 2026-12-01.** The motion IR, pose audit,
sprite sampler, seven character targets and Automaton Explosions use
the shared vector and rotation operations in `authoring.rig`. This
removes 18 local implementations. The sampler uses a separate
component scale for unequal x and y factors. Sanic's pivot rotation
keeps its order of operations at raster boundaries. The duplicate
check covers the three shared vector operations. All 175 files from
eight production bundles and all 64 maintained lineage records match.
The bundles pass deep verification and reuse.

**Point and color interpolation, 2026-12-01.** The historical props,
the stage cast, the snake family, and the Gram Reaper use
`authoring.rig.lerp_point`. The palette helpers in
`authoring.common_draw` replace local interpolation in both Gallus
looks, the town kit, the AI-era family, and the effects. They keep
the weight bounds and alpha of each caller. The two arithmetic
orders can round a channel differently at a half value. The
duplicate check covers the shared formulas. All 258 files from
14 production bundles match. The bundles pass deep verification
and reuse. The 153 sampled frames from five other characters match.
All 64 maintained lineage images and reference records match.

**Blurred effects, 2026-12-01.** Six character painters and the Sanic
Ring use `core.draw.paint_blurred_overlay`. This replaces their local
paint, blur, and composite steps. The ContourPen characters, Barrow
King, Command Uplink, Halo and Horns, and Decomposing Specter use
`blur_transparent_sprite` on the layers they already paint. The two
functions use premultiplied color by default. Existing straight RGBA
effects pass their mode explicitly. Coverage masks keep their own blur.
All 262 files from 15 bundles match. The bundles pass deep verification
and reuse. All 64 maintained stills and reference records match.

### 2.2 Local artwork and stable attachment frames

Use `draw.part()` and the existing local-paint/recording infrastructure rather
than adding another drawing DSL. Art for a boot, eye, watch, or sleeve is a
function of its local parameters, not of the absolute pose. Place it by an
explicit transform. For example (schematic, using the existing part scope):

```python
with draw.part('watch', watch_pivot, watch_angle):
    draw_pocket_watch(draw, radius, palette)
```

The watch drawing should not need to know what clip Roo is playing. The pivot
and local shape are separate so a change of angle does not require new pixels.
A joint can exist without ink; a part may share a joint with other art. Keep
logical track IDs distinct from atlas texture IDs and display names. Preserve
identity when the same part changes texture, face expression, or view. Keep
layer order independent of parent order: e.g., a hand can belong to a forearm
and still draw over the head. Specify visibility and near/far depth explicitly.
A physical left/right limb is not necessarily always the near/far limb.

Marie Curry and Leib-Knives record equipment, hand, forearm, and
upper arm links to the torso. Scale along the arm keeps the sleeve
at the wrist when the pose changes its length. The ladle changes
raster at a fixed grip. Its angle changes by 0.0023 degrees across
two samples 0.000002 phase units apart. In 182 in-between samples
across four rows, the grip error is zero and the largest forearm
error is 0.271 frame pixels. The Rust player and offline sampler
agree on the draw order and transforms at 90 sampled poses.

Of 325 direct frames, 316 match and nine have resized arm art.
The part atlases and placement tables change in each quality tier.
The new placement and atlas packing change some edges in replayed
keyframes. The draw count stays at 3,154 across Marie's frames and
3,144 across Leib's frames. Data Lovelace's bundle matches. All
three bundles pass the deep check and are reused. The 64 maintained
lineage images and their references match.

Anne Druid's staff has one track for back, hand and floor placements.
Part schema 8 records a parent on a draw when the mount changes.
The publisher keeps the shared parent table for constant bindings.
In-betweens with a shared parent use its frame. A change of mount
uses the world positions and keeps the track. The runtime draw
record stays within 32 bytes. The compiler uses a new path for the
binary layout. It still reads earlier RON tables.

The offline sampler and the Rust player agree at 294 in-between
poses and 15 blend poses. The largest grip error is 0.190 frame
pixels across the carried poses. The floor error is zero. The
staff's map stays within 0.446 pixels of its socket. Five of 260
direct frames change where the arm changes length. The published
sheet and portrait files match. Eight part files change across
the four tiers. The draw count changes from 8,330 to 7,838. No
frame adds draws. Leib-Knives and Data Lovelace keep identical
bundles. The three bundles pass the deep check and are reused.
The 64 maintained stills and reference records match.

Both Marshal Gallus looks use one revolver and flash painter. In
quickdraw, the far revolver keeps one track through the mount
change. One local raster serves each form of the track, including
its zero-rotation keys. The Rust and offline players agree on 168
samples, including 28 through transfers. The mounted grip error is
zero. The flash stays within 0.225 pixels of the muzzle.

The modern look draws 12 to 13 parts in this clip. The first look
draws 11 to 12. Each adds one full atlas of about 1.1 million texels
and its quality tiers. Other clips use the baked sheet. All 316
direct frames match. The layered replay differs at edges in three
of the 24 quickdraw keys under the existing replay measure. The
largest changed area is less than 0.012 percent.

The common hybrid publisher replaces the separate Cosmic form
export. All 63 existing files across the two Gallus looks and the
Cosmic form match. The 16 new files are the Gallus part atlases
and tables. All three bundles pass the deep check and reuse.
The 64 maintained images and reference records match.

Anne's Voyager record stays on the hand through the release key.
Its flight starts at that grip and retains the authored path.
The wake follows the record. The direct preview can set the record
phase while it holds the body pose. Marie's toss uses the same
launch method. Across 175 poses the Rust and offline players agree.
The largest Voyager errors are 0.195 pixels at the grip, 0.154 on
the flight path, and 0.138 at the wake.

Seven of 470 direct frames change. The changes are in Voyager and
toss. Both characters keep their draw counts. Nine of 66 bundle
members change, all in the part tables or atlases. Data Lovelace's
bundle matches. All three bundles pass the deep check and reuse.
The 64 maintained images and reference records match.

Use the existing `DrawRecorder`, `PillowPartDraw`, `shape_rig`, SVG parts and
scene machinery. Support native SVG and direct raster output, but do not require
all Pillow paint operations (especially procedural effects) to round-trip through
SVG. Prefer reusable part art for articulation; use directly painted frames
where deformation, material, or cost warrants it. The choice is per character
or layer, not an architectural ranking.

**Part scenes, 2026-12-01.** The attachment recorder added a field to its
draw tuples. Painters that edited those tuples stopped rendering. Named
scene draws now keep the parent when ground alignment or collapse changes
the placement. Imp and woodland, Gargoyle, and Giant Spider use the
common scene. The Automaton bugs use one dissolve function and keep
their own timing and fragment drift. The horse, unicorn, and kelpie
record flame parents from the painted anatomy. All 3,285 checked
frames match, using the previous scene for the broken paths. Kelpie,
Oriotoko, and Stack Overflow keep all 72 bundle files and pass deep
verification and reuse. All 64 maintained stills match and keep their
lineage references. The ground measurement finds both visible edges
from one alpha mask. In three runs of 116 warm Stack Overflow frames,
the median is 1.65 s. The previous scene with NumPy takes 1.58 s.
The shared measurement uses Pillow and the standard library.

**Western attachments, 2026-12-01.** Cactus Cat records 19 parent links
from its posed legs, ears, head, and tail. Snake Eyes records 12 from
its coil, head, clothes, and dice. The two separate graph tables are
removed. Snake Eyes can sample the scarf and dice at separate phases.
Changing the scarf phase changes only the scarf tails. Changing the
dice phase changes only the two dice. All 476 checked frames, 612
interpolated samples, and 48 publication files match. Both bundles pass
deep verification and reuse.

**Aquatic attachments, 2026-12-01.** Sea Serpent records 47 parent links
from paint. Siren records 25. Both use the shared limb painter and cubic
fill. The limb painter records each parent and gives the angle of the
painted limb to the caller. Siren uses that angle for its fin and hand.
Sea Serpent can sample flame flicker at a separate time. Siren can
sample tail motion at a separate time. All 382 frames, 510 interpolated
samples, and 48 publication files match. Both bundles pass deep
verification and reuse. All 64 maintained stills and their lineage
references match.

**Spatial limbs and the Hermit Crab staff, 2026-12-01.** Hermit Crab,
Mantis Shrimp, and Kappa use `two_bone_ik_spatial` with their authored
reach limits. It calls the 2D solver in the bend plane. Hermit Crab
uses the solved limbs for depth order and paint. Its claw places the
staff at the grip and keeps the same grip through the turn. The scene
records all 24 links. Naga uses
the painted limb angles for its bracer, hand, and pauldron. Hermit Crab
renders one canonical frame with Pillow and the standard library.
All 710 frames, 564 interpolated samples, 96 publication files, and
64 maintained stills match. All four bundles pass deep verification
and reuse.

**Ledger and chest attachments, 2026-12-01.** Loan Shark places its
ledger from the grip. The ledger frame sets page art, the writing
hand's target, and the pencil tip. The ledger action can use a separate
phase. Sunk Cost uses the chest handle frame for the artwork and chain.
Its painted chest body sets the floor limit. The chest tilt can use
a separate phase while the grip stays fixed. All 3,894 body-frame and
tilt combinations meet the floor and chain limits. All 236 default
frames, 42 publication files, and 64 maintained stills match. Both
bundles pass deep verification and reuse.

**Rigid attachment merges, 2026-12-01.** Publication can merge a child
with its parent when they share a pivot and angle, stay adjacent in
paint order, and meet the merge limits for placement and atlas area.
The parent keeps its joint and both tracks keep their authored geometry.
Children of the merged track attach to the parent. Naga publishes 21
links with the same 4,342 draws and atlas area. Hermit Crab saves one
draw per frame and keeps the same surviving placements across 180
tween samples and 1,728 clip transition samples. All 717 authored
frames and 64 maintained lineage records match. Published replay
changes in two Naga turn frames and 106 Hermit Crab frames pass the
existing tolerance. All four checked bundles pass deep verification
and reuse.

**Geometry before recording merges, 2026-12-01.** The first recording
of Train Robber's transformation has all 95 tracks. The second
recording joins parts that share a pivot and angle. It can remove the
original name of a bearing from the draw list. The sheet recipe names
the tracks whose geometry must survive. Publication saves the original
points and bounds for those tracks in the full part table. Train
Robber selects its assembly tracks. Chargen selects the head, hands,
and feet for its shared resident and character rig. These samples
give the source pivot and box. Train Robber's 1,288 recovered samples
match the first recording. Fukuzawa recovers 667 samples for its head,
near hand, and both feet. Its far hand keeps its own draw. The named
selection adds 41 KB to Fukuzawa's full part table. Saving all joined
canonical tracks in the trial added 660 KB. Both targets keep the
same draw counts and atlas area. The four checked bundles pass deep
verification and reuse. The two full part tables change only their
geometry records. The other 107 files and all 64 lineage records
match.

**Train Robber's assembly, 2026-12-01.** The transformation records
76 parent links from its paint scopes. The gripper uses the digit
placements from the robot form. Publication gets all 95 part names
from the first scene for geometry recovery. All 1,394 saved geometry
samples match. The hat phase can change the crown and brim while the
body stays at the selected pose. A canonical request evaluates one
scene. Across 624 offline blends, the largest checked link error
decreases from 0.78 to 0.29 pixels. All 216 Train Robber keyframes keep
their visible bounds and pass the part replay check. The 19,836 draws
and 2,002,944 full-resolution atlas texels match. Only the Train
Robber part atlas and table change at each tier. All 24 Mechanical
Bull bundle files match. Both bundles pass deep verification and reuse.
All 556 checked source frames and all 64 maintained lineage records
match.

**Pose tracks through raster changes, 2026-12-01.** The Chargen sheet
names both feet as pose tracks. Recording keeps a foot's track when it
joins the footwear at the same pivot and angle. A tween moves the
track across a raster change and keeps the source raster until the
next key. The compiler selects that tween target at preparation time.
The native reader and the authoring replay use the same rule. A
rig-document frame request can sample between the authored keys.
In the canonical walk, the largest foot-position error drops from
7.16 to 1.07 pixels for Fukuzawa and from 7.07 to 1.25 for Port Wren.
Fukuzawa's sole height differs from the source by at most one pixel.
Port Wren differs by at most two. All 96 native foot samples match
the authoring replay. The atlas pixels, keyframe draws, and geometry
match for both residents. Three bundles pass deep verification and
reuse. All 64 maintained lineage records match.

**Heavy Pirate grips, 2026-12-01.** All three part rigs record the
arm, forearm, and hand links. Broadside Bess and Salt Annet keep the
cleaver on the hand until the authored release. The release keeps
the same track in world space. The 72 quarter-frame walk samples keep
their foot transforms. Iron Mary's maximum wrist gap falls from
0.49 to 0.10 px. The published grip angle also stays within 0.003
degrees of the authored angle. Four old draws turned it by 180 degrees.

Iron Mary uses one raster per fist. She uses 26 draws per frame
instead of 28. The full atlas uses 598 fewer texels. The crop adds
one row above the art and moves the in-frame feet and sockets down
with it. The half and quarter tiers use 768 and 384 more texels
respectively. All 135 source frames and 64 maintained lineage
records match. The bundle passes the deep and quality checks and
publication reuses it.

**SVG mite legs, 2026-12-01.** The three mite rigs use their
authored shin parents during part interpolation. The largest knee
gap in 144 sampled walk and run poses falls from 3.83 to 0.33 px.
The floor probe reads the painted rig during part recording. It
keeps the two-pixel lift of Exploding Mite's run. Its replay floor
is within one pixel of the source at the checked keys and quarter
frames. The three rigs keep the same draw counts and atlas sizes.
Only their twelve part tables change. The build passes deep
verification and reuse. All 64 maintained lineage records match.

**Mechanical Bull, 2026-12-01.** The transformation renders from its
tracked family artwork. It shares profile reflection and metal
fittings with Train Robber. The paint scopes supply 23 parent links
for the neck, face, forearms, and fingers. Across 576 offline blends
between adjacent keys, the largest checked link-length error decreases
from 0.62 to 0.32 pixels. Both facings keep the authored sample timing.
The draw count stays at 16,280. The full part atlas grows from 811,008
to 864,256 texels. All 340 checked source frames match. All 200
Mechanical Bull keyframes keep their visible bounds and pass the
part replay check. Only the part atlas and table change at each tier.
The Train Robber transformation bundle matches.

### 2.3 Pose evaluation and motion composition

Treat a pose as values and motion as a function of time. Preserve hand-authored
angles, procedural cycles, and semantic targets as valid inputs. Where an artist
means "put the hand here", solve the limb from the target; where the artist
means "swing by this angle", FK is the clearer representation. Reuse the existing
`motion_ir.py`, `motion_evaluation.py`, `motion_authoring.py`, `motion_retarget.py`,
`skeleton.py`, and `articulation_layers.py:PoseComposer`; reconcile their overlap
rather than writing another clip representation.

A useful evaluated-pose boundary for articulated families includes the local and
world joint frames, resolved contact constraints, view/appearance channels,
ordered visible part placements, and relevant landmarks. The precise type can
follow the current evaluator. Compute the pose once per requested sample and
consume it for artwork, body-rig products, socket transforms, and previews.
Keep logical (unscaled) coordinates separate from output raster size, and do not
make procedural targets manufacture irrelevant joints or geometry.

**Round cast pose evaluation, 2026-12-01.** The round cast uses the
shared spatial solver with its own reach margins. The pose supplies
limb joints to the figure, its equipment, and its alternate views.
All three Ninja Heavy looks grip the club at the solved wrist.
Evil Heavy, Evil Zombie, and the Failed Prototype put their fittings
on the solved limbs. Evil Zombie's torn sleeve points toward the
authored wrist goal. Georg Canter's front and side art use the same
front legs. Admiral Grass Hopper's body sets its rear knee pole once.
All 352 turn views across 44 looks and 144 publication files match.
All six bundles pass deep verification and reuse. All 64 maintained
stills match and keep their lineage references.

Compose locomotion, action, expression and secondary motion with explicit channel
ownership and deterministic precedence. Keep motion time, playback rate, phase,
and bake sampling distinct. Preserve planted feet, authored impact holds, sharp
changes in visibility, and event times. Smoothness is not indiscriminate blending
of every value. Use the existing `sprite_sampling.py` adaptive sample machinery
where supported, with mandatory key/contact/event boundaries and the correct
runtime interpolation oracle. Avoid increasing all frame counts as a substitute
for stable attachments and appropriate interpolation.

**Pose keys, 2026-12-01.** Robot v3, Roo, and the Polygon authoring tools
use `authoring.rig.sample_pose_keys` for ordered whole-pose keys. The
shared sampler selects the segment and applies the easing. Each family
sets how its pose fields blend. This keeps support, visibility, and
blade changes tied to their authored segments. Roo keeps quadratic
ease-in, and Polygon wind-ups keep quadratic ease-out. Robot v3
samples 324 poses for its 41 strikes and uses each pose for both
facings. Its previous build sampled 648. All four Robot rig views
regenerate byte for byte. All 1,954 checked frames, 6,934 pose samples,
and 126 generated Polygon motion files match. Both admiral looks keep
their PNGs and reference commits.

**Scalar tracks, 2026-12-01.** The motion evaluator and rig projection
share the phase conversion and key sampler. A held wrist track on
Pointed Polygon's jab and walk changes at the authored key in both
paths. The previous paths could differ by one key value at the same
time. A complete pose selects its key pair once. Three runs of the
jab and walk bake plans for Pointed Polygon and Officer give a median
of 63 ms, down from 604 ms, with the same sample times. All 8,205
checked editor and rig poses match before and after to six decimals.
All 593 checked images and 64 maintained stills match. The stills keep
their lineage references. Pointed Polygon and Player Robot Fable retain
all 48 bundle files. Both bundles pass deep verification and reuse.

`single` can paint a selected rig frame through `PoseComposer`.
Searchlight Crawler samples separate aim, beam, iris, and alarm clips
over one walk pose. Moon Steel and Iron Lotus retime slots from
their idle clips. Each slot samples its existing keys. The composer
keeps the base frame's floor offset and shifts the composed contact
goals with the root. The three previews use one solve each and omit
NumPy, Qt, and the part publisher. The 48 checked Searchlight Crawler
and Dividing Mite publication files match. All 66 maintained lineage
images and provenance records match.

Recent Roo hierarchy work is an experimental concrete starting point. Generalize
its graph only after reviewing the existing rig structures and runtime contract.
A child's position/rotation should interpolate in its parent's frame. Specify
scale inheritance rather than assuming pixel-scale changes represent bone-length
changes. Texture selection and z-order are independent. Account for shortest
angle arcs versus deliberately authored spins, reflections, disappearing parts,
and parent availability. Derive hierarchy data from the authored rig as far as
possible, not a second hand-maintained graph of texture names. Existing targets
without hierarchy must retain their old behavior. Engine changes require both
Python/Rust parity and runtime verification, not just attractive offline GIFs.

The SVG Parrot, Owl, Swallows and Vulture use one flight sampler and one
wing motion for attack tells. Each builder sets its pitch, stroke,
foot targets, and expression. It places the feet after it applies body
and root changes. Chicken, Hen and Penguin share the tell row timing
and eye-state selection. The two Parrot looks share their core row
timing. The SVG turn views also share the flight height. A cold SVG
front-turn preview loads one rig document, down from two. Its pixels
match. All 1,426 sampled poses, 212 direct Parrot frames, 20 regenerated
rig and SVG files, and 198 published files across nine bundles match.
The nine bundles pass the deep check and are reused.

`HandGeometry` evaluates the digits once in hand space. Hand paint and
landmarks share the projected joints. Dealer's Hand uses them for the
signet, die and release effects. The tengu place the sword and fan from
the evaluated grip. Chargen and Wolfenstein use the shared palm-side
sort with their own camera depth and paint. All 39 Dealer's Hand
frames match, along with 20 Wolfenstein hand rasters and their pivots.
Dealer's Hand uses 39 digit solves, down from 193. All 624 tengu
equipment samples match across both facings.
All 166 files in the nine hand and glow review bundles match. The
bundles pass the deep check and reuse. All 64 maintained stills and
reference records match.

### 2.4 Multiview and secondary motion

A part can have independently drawn views with corresponding local anchors;
choose views from orientation and use explicit visibility/depth. The source can
be 2D contours, authored SVG, or projection of simple 3D geometry. Reuse chargen
projection math when appropriate (`chargen/geometry.py`, `pose3d.py`) without
imposing chargen anatomy. A genuine turn can expose the far eye, change muzzle
contour and depth order, and move a tail behind the body. Squeezing the finished
sprite horizontally is not a substitute. Maintain the same physical side for an
asymmetric scar, holster, etc., unless a deliberate mirrored art variant is
specified. Distinct directional textures may still change discretely; interpolate
joint transforms independently. Do not promise arbitrary continuous texture morphs.

Secondary motion should describe an attachment chain, rest orientations, lengths,
stiffness, damping, gravity influence, inertia and angle limits. Use a small
shared mathematical model for coat panels, scarf ends, ears, chains and tails.
Roo's cloth should attach to the waist, not inherit leg rotations. Hem segments
move more freely than roots. Preserve useful authored motion for extreme poses.
Offline motion evaluation must be deterministic: a frame requested out of order
must not depend on a previous random render call. For stateful dynamics, define
initial state, time step, reset/loop semantics, and precomputation or checkpointing.
The engine can later simulate secondary motion from real acceleration and gravity;
keep those runtime effects visual, bounded, and separate from gameplay geometry.
A general deformable cloth/mesh solver is not a prerequisite for the first pass.

**Paired motion rows, 2026-12-01.** Chargen and the generator sheets
use the same `FacingRows` plan for timing, row pairs, and the default
tween selection. The 11 one-sided residents now tween 19 opposite-facing
rows. The maximum foot-position error in their opposite-facing walks
drops from 8.54 to 1.31 pixels. All 152 new midpoints pass the existing
comparison with a held frame. Ten quarter-frame samples have a
larger image difference than a held frame under that same check.
The worst image difference decreases in each of those clips.
All 1,824 foot samples match the native reader. Across 13 bundles,
5,674 keyframes match. Draw counts, atlas bytes, and all 64 lineage
records match. Only the 11 full part tables change. The 13 bundles
pass deep verification and reuse.

**Transform phase, 2026-12-01.** Chargen publishes `SmoothPose` for
tweened locomotion rows. The publisher and native reader use the
authored cubic phase for position, angle, and scale. Raster selection
steps at the key. Opacity and tint use linear time. Across 39 rows,
all 936 samples pass the held-frame check. Linear playback exceeds
the margin in 20 samples. Applying the cubic phase to the feet alone
still exceeds it in 14 samples. The maximum foot-position error drops
from 3.76 to 0.56 pixels. Use `devtools.tween_oracle --phase` to include
quarter samples in the replay check. All 12 Chargen bundles keep the
same keyframes, atlas rasters, and draw counts. Only their part tables
change at the four quality levels.

**Vera Ruin's face, 2026-12-01.** The paint scopes attach the eyes,
mouth, and lens glint to the head. Publication combines the eyes with
the head. The mouth and glint keep their own rasters. All 48 idle and
talk samples keep their common pivot and angle. The earlier part table
has 12 separations of up to 0.375 pixels or 1.29 degrees. The draw
count remains 6,229. Two of the 243 published keyframes have pixel
differences within the replay margin. The full atlas uses 0.55% more
texels. The native reader and Python agree on all 984 samples for
Chargen and Vera Ruin. All 14 bundles pass deep verification and reuse.

**Equipment mounts, 2026-12-01.** The shared part scene applies the
body transform after it evaluates local attachments. Karasu-tengu
and Daitengu record the hand and held-item links from the same grip
frames they paint. The two tengu and Imp match all 622 published
frames and 72 files. The tengu grip and held art match in 624
in-between poses across both facings.

Tilda uses the hand frame for the tray and kettle. The cup stays
upright at the tray socket. The steam follows the kettle nozzle.
The pour channel can sample the arm and equipment at different
times. A steam strength uses the same raster on cold and warm
requests. Across 328 samples, the body rasters and placements match.
Maximum steam socket error decreases from 1.70 to 0.38 pixels.
The cup socket stays within 0.43 pixels. Tilda keeps 3,636 draws,
26 parent links, and 144,256 atlas texels. Eighteen published frames
exceed the standard pixel tolerance for the equipment change.
The sheet contract matches. All four bundles pass deep verification
and reuse, and all 64 maintained lineage records match.

## 3. Make direct rendering easy and dependency-light

The standalone cast puts its optional recipes in `_round_looks`.
The target's `ROUND` attribute and the round CLI load those recipes.
All 27 side previews render with the round modules blocked. Twenty-six
also render with NumPy blocked. Wolfenstein uses NumPy in his side art.
The round painter uses the shared stamp painter for mounted layers.
This restores Anne Druid's staff in the three-quarter view.

All 81 sampled side frames and 216 round views match the reference
pixels. The Anne reference passes her staff placement to the previous
painter in its tuple form. The 88 files in four publication bundles
match. The bundles pass the deep check and reuse. The 64 maintained
stills and their reference records match.

In five fresh processes per revision, Anne's median time to import
the target and draw the first side frame falls from 0.445 to 0.328 s.
Median peak memory falls from 71.4 to 59.5 MiB. Leib-Knives and Marie
Curry also use less memory in the same check.

The Crypto Crew, Ninja Heavy, and Ninja Shadow Duelist share the
`RoundLooks` lookup. Selecting one key builds that look. Reading the
keys or drawing side frames loads neither NumPy nor the round renderer.
Kagero and the Oni Leader use the round renderer's shared authored-frame
helpers.

The 51 sampled side frames and 152 round views match the reference
pixels. The 66 files in the Eve, Ninja Wrestler, and Blue Scarf Duelist
publication bundles match. The three bundles pass the deep check and
reuse. The 64 maintained stills and their reference records match.

In five fresh processes per revision, the median import and first
side-frame time falls from 0.382 to 0.255 s for Eve, 0.517 to 0.417 s
for Ninja Wrestler, and 0.443 to 0.307 s for Blue Scarf Duelist.
Median peak memory drops by about 12 MiB in each case.

`Person.render_frame` takes the output size choice on each call.
Portraits request the paint canvas for side and front poses. Round views
select the canvas or sheet sampling with one authored-frame function.
The Oni Leader's mixed-view turnaround and Jeff Hinter's armor
transition pass the choice through. A nested sheet render keeps its
own size. The 52 portrait files, 40 round views, and 80 sampled gameplay
frames match the references. The three publication bundles match all
66 files, pass the deep check, and reuse. The 64 maintained stills
and their reference records match.

The existing dependency direction is `core <- authoring <- targets`; registration,
publication, editor bridges, and history tooling should consume it, not be imported
by mathematical helpers. Preserve the two existing target-registration surfaces.

```text
shape / local art  +  optional motion / rig / constraints
                  -> evaluated scene (or direct paint)
                  -> native raster / recording / optional SVG rasterizer
                  -> frame source or target product hooks
                  -> existing publisher, validation, quality tiers, atlases
```

This is a dataflow, not a mandatory new scene serialization layer. Allow a
character module to render one native frame with Python and Pillow without
importing all other character generators, Qt, a history store, or a packer.
Use lazy target/generator resolution and local imports at optional capability
boundaries. Inspect `registry/discovery.py`, `registry/character_generators.py`,
and `authoring/canonical.py` when a selected preview loads another family's
dependencies. The prior missing-`resvg_py` failures show how an
unrelated SVG consumer can block direct procedural work. Audit actual transitive
imports before changing package extras; NumPy, YAML, resvg, lxml, Rich, and rectpack
are legitimate where used. Do not remove a declared dependency until consumers
are migrated. Keep production backend selection explicit: CairoSVG fallback is
not necessarily pixel-equivalent to native resvg and should not silently publish
as the native backend. Keep Qt and archive tooling off the render path.

Expose an easy, documented single-frame path for each authoring surface, reusing
`FrameSource`/`Target.render_canonical` or family hooks where appropriate. It must
not implicitly render every clip or publish the runtime bundle. Keep previews,
canonical stills, portrait renders (native resolution), full gameplay products,
and installed/published products distinct. Fast review is not publication evidence.

The CLI loads the full catalog when a command needs it. A canonical
request can load the dedicated target module or an explicit shared
module. `single` loads the generator in its config. `--look` uses the
target's named canonical hook. Cactus Cat and Ninja Bruiser render when
NumPy, resvg, Qt, the packer, and the history modules are unavailable.

In five cold processes per case, the median time for Cactus Cat falls
from 1.03 to 0.13 s. Peak RSS falls from 119 to 33 MiB. The number of
target modules falls from 839 to two. Ninja Bruiser with its module
selected falls from 1.00 to 0.14 s and loads five target modules.
Sandbag's config frame falls from 1.02 to 0.18 s and loads four.
The three images match. All 1,936 checked catalog entries and the
unqualified grouped and config stills match. The 48 Gargoyle and
Ninja Bruiser publication files and all 66 maintained lineage
images and provenance records match.

**Sanic and Super Sanic, 2026-12-01.** A cold canonical request paints
one frame. The previous path also painted 168 frames for the gameplay
body bounds. The still uses the same frame and crop settings as the
full build. Only the full build measures attack boxes and body bounds.
All 64 maintained stills and their references match.

The registered Heavy Pirate preview uses the common still writer.
Broadside Bess is the default. Each of the three named looks paints
one frame and uses the visible bounds of that frame for the crop.
The visible pixels match the full-publication stills. All 64
maintained stills and their reference records match.

The three SVG mite targets and the two SVG Genghis targets use the
shared rig-document sheet publisher. The mite body-metrics callback
measures the standing floor for a full sheet. A still now paints one
frame per mite. The previous request painted nine. Still requests
for these families run without loading the part publisher. All five
stills and 120 bundle files match. The bundles pass deep verification
and reuse.

Exploding Mite's eight subframe walk previews paint 8 idle and 16
walk frames. The previous path painted 64 idle and 16 walk frames.
The first walk keyframe paints 10 frames. The previous path painted
17. Editing walk keys keeps the idle measurement. Editing idle keys
or rig geometry updates the floor. All 288 sampled native frames of
the three SVG mites match. All 64 maintained stills and their
provenance records match.

The Polygon and swing-fighter targets use the Motion IR clip clock
for frame selection, overscan, and strike axes. Void Pointed Polygon
uses the source sword axes and can publish the trail for its attacks.
Pointed Polygon's draft preview paints one final-resolution frame for
a clip without a trail. It keeps the row bounds and its planting.
The `walk` preview uses 20 paints. The previous path used 34.
All four checked draft images and 336 complete-row frames match.
The 24 checked Void Pointed Polygon attack frames render with their
source-based effects. Its quality products pass the evidence check.
All 48 Pointed Polygon and Officer publication files match. Both
bundles pass deep verification and reuse. All 64 maintained
stills and provenance records match.

## 4. Character lineage is a first-class design constraint

Follow the parent repository's
[`character-generations.md`](../../../../docs/planning/game/character-generations.md)
and [maintained lineage workflow](../../../../docs/tools/generated-visual-tools.md#maintained-character-lineage-variants).
The archive is for evidence and research, not a production dependency. Keep the
historical package `design_history/` isolated from the installed renderer.

### 4.1 Distinguish identities and costs

| Identifier | Purpose | Does not imply |
|---|---|---|
| Character/catalog ID | Gameplay identity, kit and simulation | A unique renderer or single visual look |
| Lineage | Character as known to the player/design history | An art construction family |
| Era | Visually distinct holistic historical appearance | One era per commit or per refactor |
| Maintained variant ID | Current render source for a look | A published or selected skin |
| Target ID | Registered render/publish product identity | A new gameplay character |
| Part/rig family | Reused construction and posing infrastructure | Shared lore, ancestry, or lineage |
| Source revision/provenance | Evidence of a prior render or authorship | Executable source selection for maintained looks |

These dimensions are related, not interchangeable. A pirate family can serve
multiple distinct lineages. One lineage can have both a human and a wallaroo
look. Some intentionally separate character versions (including robot versions
with different mechanics) stay separate identities even if visually related.
Do not infer a new gameplay character from a target suffix or conflate skins
with forms having mechanics. See the parent plan for the exact `WornSkin` rules.

### 4.2 Keep the look, not a copy of its renderer

The current `ambition_sprite2d_renderer/data/lineage_variants.yaml` maps a
maintained variant to a current registered target or config; extend that catalog
only when an actual source-selection need arises. Existing supported forms can
reference current SVGs, rig data, configs and family implementations through
those targets. Preserve the important artistic choices as current authored data
or compact local drawing functions, not copies of historical Python pipelines.
A preserved look can use the latest common IK, part rendering, and motion tools
while retaining its old proportions, shapes, palette, and characteristic style.
Use explicit overrides for old silhouettes that cannot be expressed with the
current family. Do not create a giant conditional function with one branch per
historical commit or an inheritance chain of every redesign.

For a major redesign, first check which old look is worth preserving. Save or
identify its source recipe and representative reference, then author the new
look. If migration has no intentional artistic change, do not register a new era.
For Roo, the human pirate and wallaroo are distinct maintained review looks.
Both use the current sword rig. The human art uses the shared human pirate
shapes with its own materials and costume. Keep small coat articulation
changes in the same wallaroo era. Shipping a skin requires a separate
selection and the ordinary publication steps.

The two Stochastic Parrot looks keep their own poses and turn views.
The SVG look matches the still from `f0ada62` exactly. The procedural
look has the same canvas as `8f5f2f3dce`. Its current still differs above
the comparison tolerance in 22.67% of the visible bounds. The same
difference is present before the shared motion changes. All 64 maintained
stills match their previous images, identities, and references.

The Dividing Mite and Exploding Mite each have two distinct maintained
looks. The early looks have two-legged drone bodies. The SVG looks
have eight legs, with a twin-core cell and a bomb shell. The Genghis
pair's procedural stills face forward. Their SVG stills use profile
poses with pointing and thinking gestures. The review compared both
looks of each character. Each still keeps its own source and
reference revision. All 64 maintained records match.

The Mockingbird and ninja review records seven visual eras across 13
milestones. The Inspector keeps all the reference images and attribution.
The eight previously maintained looks have cached reference stills. Seven
match within the standard raster tolerance. Ninja Heavy's dark dojo look differs in 2.72%
of its visible bounds against a 2% threshold. This difference is also
present in the previous maintained render.

The census reads the active publication index. The eight checked looks
use 11.40 MB of target-owned runtime files. Full uses 7.26 MB, half uses
2.15 MB, quarter uses 1.21 MB, and Potato uses 0.77 MB. The report excludes
review files and shared atlases. The existing catalog uses the new
Mockingbird and the six dojo looks. The first Mockingbird remains a
published reference. This review adds no runtime skin rows.

Moon Steel uses 21 editable SVG parts and a current rig with 20 parent
links. The rig keeps the idle bob, both scarf ends, and the sash on
separate channels. The default review uses the archived crop. The full
rig frame fits both feet. On the 105 by 128 review canvas, the masks at
alpha 32 agree on 98.5% of their union. Antialiasing and other pixel
changes exceed the standard raster tolerance. The reference stays at
`5b54832769cd`. The review uses a named canonical look of Shadow Duelist.
All 65 maintained variants render with no archive. The previous 64
variants and all 72 current Shadow Duelist publication files match.

Iron Lotus uses 24 editable SVG parts and 23 parent links. Its six idle
keys keep the wrist, kanabo, and grip in one chain. The two scarf ends
attach to the head. Both named reviews use `rig_review_hooks` to draw
one frame from the current rig. Iron Lotus keeps the 175 by 217 archive
crop from `73efbd5`. The
masks at alpha 32 agree on 99.3% of their union. The still differs above
the standard raster tolerance in 7.4% of the visible bounds. The other
idle keys keep at least 98% mask overlap with their source frames. The
part export gives 144 draws across the six keys and preserves the parent
links. All seven visual eras from the Mockingbird and ninja review have
current sources. All 66 maintained variants render with no archive.
The previous 65 keep their images and provenance. All 144 publication
files for the six current ninja looks match.

Old variants need the animation vocabulary appropriate to their use, not forced
modern Smash pose parity. Retarget modern posing only where useful and compatible;
record missing-row fallbacks. Skin appearance must not change the worn character's
body, combat geometry, move timing, or other simulation. Preserve historical
chronology and provenance independently of a normalized source; a refactor or
algorithmic speedup must not retroactively attribute old art to the refactor's
author. `design_history/lineages.yaml` and `variations.yaml` are historical indices,
not a verified census of distinct looks. Keep the documented visual audit and
curation step; do not coalesce eras solely by pixel-distance thresholds.

### 4.3 Lineage rendering should be inexpensive

Use three distinct work products, with no implicit escalation:

1. **Archive references:** optional research/review via existing archive tooling;
   preserve its cached evidence. Do not run archive replay as part of normal art
   generation, or create new agent worktrees to recover a look. If references
   aren't available, report the gap instead of making history up.
2. **Maintained stills / selected pose strips:** current `lineages.sh` default
   path. Render only the requested looks and review poses. Do not publish sheets,
   portraits, all tiers, or every move just to inspect a historical silhouette.
3. **Curated shipping generations:** ordinary registered targets/products and
   publisher. Explicit selection, with size/time/coverage measurements; no quota
   and no automatic publication of all history. Use the ordinary quality products
   and skin rules, not a parallel historical-asset system.

The lineage renderer loads each selected character module directly.
A config recipe opens its named file and loads the selected generator.
Alice v2 prepares the canonical row for a still.

**Still reuse, 2026-11-30.** A worker draws a still from the publication source
snapshot. The report records the resolved target, the observed inputs and the
PNG checksum. A repeat request verifies that evidence before it draws. The
report marks an unselected still stale if its inputs change. A label or reference
edit updates the report. Use `--force` to draw the selected stills again.
One run with three Alice and Robot variants and one worker took 3.76 s cold and
1.53 s warm. The warm run started no render workers and kept the PNG and report
timestamps. The three PNGs and their lineage records match the previous renderer.
The tests and the isolated source check cover archive-free rendering, changed
inputs, and repair of a damaged still.

**Source locality, 2026-12-01.** The warm profile spent 1.80 s in
route resolution during a 2.69 s profiled run. Direct source selection
keeps the resolved routes, references, and PNG bytes for all 64 variants.
A warm request for one look in a full report loads only its character
family and keeps all 64 rows ready. Across
three warm requests for eight Fia, Alice, and admiral looks, median
time drops from 1.71 s to 0.55 s. Median peak memory drops from 132 MiB
to 41 MiB. The human admiral's recipe records 38 inputs, down from 85.
An edit outside its render sources reuses the still. An edit to its
palette makes it stale and changes the next requested still.

Reuse native canonical hooks and remove redundant PNG conversions when the
output and crop contract agree.

Across compatible looks, share local art, prepared rigs, static pose evaluation,
and motion definitions when inputs actually match. Avoid keying solely on
character ID or lineage, since palette, proportions, rig, view, and quality can
change. Do not share pose results across different anatomical bindings without
proof of equivalence. Include lineage look identity and dependency evidence in
review provenance even when a raster is physically deduplicated. Do not combine
all historical looks in one huge atlas just to deduplicate parts: preserve product
locality, independent publication, and memory budgets. Consider cross-target
sharing only within the existing shared-atlas policy and after measuring benefit.

## 5. Speed is a design objective, not a quality toggle

Distinguish (a) edit-to-preview latency, (b) cold target regeneration, (c) warm
incremental regeneration and roster throughput, (d) lineage review throughput,
and (e) runtime draw/interpolation cost and packaged asset size. Improving one
can make another worse. For example more parts can reduce texture bytes but add
draw instances and metadata. Measure each separately. No default reduction of
resolution, supersampling, validation, or motion quality to claim a speedup.

### 5.1 Existing machinery to extend, not replace

- Parent `scripts/regen/sprites.sh` plans selected products and immutable bundles
  from a source snapshot, records read files/listed directories and policy rows,
  reuses current recipes, and supports multi-target jobs and atomic publication.
  `--only-missing`/`--missing-only` retains even stale selected bundles; it is not
  a freshness check. Use `--plan`, `--check`, `--audit` and the documented reports.
  See [sprite publication](../../../../docs/tools/sprite-publication.md).
- `publication.py`, `publication_store.py`, `read_record.py`, `products.py`,
  `build_selection.py`, `quality.py`, and `provenance.py` already supply much of
  the planning and evidence system. No replacement build system.
- `shape_rig`, `svg_parts`, `part_flipbook`, `sheet_build`, `frame_source`, and
  `sprite_sampling` already contain part reuse, windowed rasterization, recording,
  packing, sampling and replay paths. The existing SVG transform cache and bounded
  rotation worker pool are configurable. Read their cache keys and ownership before
  adding another cache. MaxRects packing already abandoned expensive exhaustive
  size searches; do not reintroduce them.
- `core/memory_budget.py` provides allocation guards; it is not a global concurrent
  scheduler. Existing publication worker cap is six, with default up to six and
  about half the CPUs. Coordinate nested worker pools and memory estimates instead
  of multiplying workers at each level. Keep profiler instrumentation optional.

### 5.2 Initial evidence and benchmark design

Previous exploratory session, same snapshot plus overlays (not remeasured in
this documentation pass): 12 Chlorine idle frames spent about 43% of the sampled
render in Gaussian blur and 38% in Bezier evaluation; 33 Roo frames across four
clips spent about 26% of the sampled part build in Pillow transforms. A bounded
Bezier-sampling cache prototype reduced the median time for 37 representative
Chlorine frames from 3.36 s to 2.82 s (~1.19x), with all 37 pixel-identical and
~99% cache hits. These are local microbenchmarks, not whole-roster speedups or
current baseline guarantees. Reproduce with recorded inputs before landing.

In the current Chlorine source, the first 12 direct idle frames spend
14% of the profile in cubic evaluation. This idle sample does not
justify a cache. Reopen the cache investigation when a production
profile shows a large cost from repeated controls.

**Glow layer profile, 2026-12-01.** A `cProfile` run drew the first and
middle frame of each row from current source. The 20 Gram Reaper frames
called `paint_blurred_overlay` 528 times. These calls took 46% of the
profile. The color blur accounted for 32% of the total. The 10 Dealer's
Hand frames spent 10% in the same function. This measures direct frames.
Use three isolated timing runs without the profiler to decide if a
bounded blur helps. End the trial if it saves less than 20% for these
Gram Reaper frames or adds more than 5% for Dealer's Hand. Require exact
pixels for both. If the trial passes, check forced Gram Reaper
publication. Require at least a 10% median time reduction and exact tier
and bundle output before keeping the change.

**Bounded glow result, 2026-12-01.** `paint_blurred_overlay` filters the
painted region and retains the full support of the three box passes.
The hand painter uses the same path. [Pillow 12.2 box blur source](https://github.com/python-pillow/Pillow/blob/12.2.0/src/libImaging/BoxBlur.c)

Three unprofiled runs on Python 3.12 and Pillow 12.2 at medium quality
gave median direct times of 44.76 to 26.49 s for Gram Reaper and 2.51
to 2.32 s for Dealer's Hand. All 30 frames match. Gram Reaper's direct
blur samples went from 1,047 million raster pixels to 28 million.
Three forced single-worker builds gave a median of 237.63 to 140.07 s
for Gram Reaper. Peak process RSS ranged from 236 to 242 MiB. All 18
Gram Reaper files match across all six builds. Both alpha modes match
at clipped edges and over transparent color. The trial meets its exit
criteria.

Extend `scripts/profile_benchmarks.py` (already has quick/representative suites,
explicit targets, repeat count, isolated reports) rather than starting a second
profiling tool. Use the unprofiled timing path for speed comparisons and profiles
for diagnosis; if an unprofiled suite mode is missing, add one there. Start with:

| Case | Representative | Questions |
|---|---|---|
| Direct static/short procedural | Existing cheap prop or enemy | Import + one-frame overhead; does any full-sheet work run? |
| Procedural material | Chlorine; Bromine if present | Curve sampling, local blur/composite, allocation costs |
| Articulated procedural | `pirate_admiral` (Roo) | Pose evaluation, part capture, raster reuse, keyframe + tween parity |
| SVG rig | `oiler` or `noether` | Native subset rasterization, rotations, cache reuse |
| Chargen | `alice_v2` and a compatible second body | Projected art, view/rig binding, retargeting |
| Stress | One existing large boss/long animation from profile results | Peak RSS, page count, decode/packing/validation costs |
| Lineage | Alice maintained variants and one other multi-look lineage | Canonical-only, no-archive repeat, targeted invalidation |

Keep the existing representative targets as a broader regression set. Use
registered IDs verified in the current checkout. Record commit/snapshot, recipe,
Python/Pillow/resvg versions, backend, seed, size/tier, job/rotation limits,
CPU/memory environment, and whether caches are cold, warm or forced. Distinguish
process startup/discovery, preparation/evaluation, local art rasterization,
composition, packing, validation, serialization, portraits, tier conversion,
and bundle selection/install where applicable. Record wall and CPU time, peak
RSS (include worker processes), generated pixels/texels, part/texture/draw counts,
cache hit/miss counts and bytes, output bytes by tier, and number of executed
stages. Report medians and spread over at least three unprofiled repetitions;
use a single worker for attribution and actual production parallelism for
throughput. Use isolated output/cache locations or the existing force controls,
not another Git worktree. Leave benchmarks out of normal pytest.

Proposed initial performance budgets (engineering targets to ratify after a
baseline, not current measured results):

- An unchanged request on a warm accepted cache executes zero art render, pack,
  or tier-conversion stages for those unchanged products. A doc-only change
  should not invalidate art recipes that do not read the doc. A selected lineage
  label or provenance-only change should rebuild metadata, not pixels.
- Single-frame/canonical preview must not generate a full sheet unless an
  explicitly reported legacy fallback is unavoidable. Aim for subsecond warm
  single-frame feedback on ordinary targets on a reference development machine,
  excluding application/editor startup; establish separate realistic budgets
  for heavy SVGs and bosses.
- An appearance-only change invalidates dependent art, not independent motion
  compilation; a changed clip invalidates its affected poses rather than all
  local artwork. Start by measuring and reusing within a target before introducing
  persistent partial-target caching. Correct dependency invalidation is mandatory.
- For behavior-preserving cleanup, investigate median slowdowns above 5% on the
  representative suite when larger than measurement noise. For an optimization
  require an evidenced meaningful improvement (e.g. 10% on its named stage or
  target, or a clear memory/latency win), report the end-to-end tradeoff, and do not
  demand a fictitious global speedup. Allow justified, documented art improvements
  to cost more. No fragile wall-time thresholds in ordinary unit tests.
- Record full/derived tier bytes and peak memory; keep within existing allocation
  reserve and configured worker budgets. Do not ship more lineage skins by default
  just because generation is faster. Assess Android package and in-game CPU/GPU
  costs using real products on target hardware. Set runtime draw/time budgets
  with the main repo's measurements rather than extrapolating from PNG sizes.

### 5.3 Optimization order

Use the [cost investigation under Remaining work](#publication-and-runtime)
to select a change. Remove repeated work first. Changes to an effect region
must preserve its filter support and transparent bounds. Changes to sampling
must preserve contact, event, and hold boundaries. Keep worker limits and
failure isolation when changing how many products run together.

Recording-only optimizations deserve care. Current part builders sometimes paint,
reduce, capture, and replay to establish equivalence. Do not assume an apparently
redundant transform is redundant when it is the independent reference for a
parity check. Separate authoritative publication checks from optional review
images. Use existing parity/equivalence facilities and hash validated inputs
before reusing evidence. Native tier rendering versus derived quality conversion
must preserve the declared product semantics. No silent skips of validators.

### 5.4 Cache design

Keep caching out of character art authoring wherever practical. Cache the
smallest useful deterministic artifact, with explicit ownership and bounded
memory. Use immutable input values or canonical content digests, not object IDs,
mutable arrays, or filename alone. A cache should not return a mutable Pillow
image that a consumer can accidentally paint into and corrupt for everyone else.
Use copies or clear immutable ownership conventions. For transforms include pivot,
logical scale, subpixel phase, resampling/rotation convention, alpha treatment,
and destination quality; for local rasters include geometry, appearance/view,
resolved palette, backend/version, rasterization options and scale. For pose
results include motion, rig/look binding, time, constraints, seed and context
needed by the evaluation. Avoid hashing entire source trees for each frame.

Layer the work: compiled motion/rig per source instance; bounded local geometry
and part/transform caches per worker; product-level persistence through existing
recipe evidence. Consider persistent intermediate reuse across targets/lineages
only when cold profiles show a real saving after key computation, disk I/O, and
validation overhead. Do not store binaries in Git. Prefer compact reusable data
rather than every unique rotated frame forever. Define clear/reset behavior,
versioned keys, atomic writes, no cache poisoning on failure, and debug hit/miss
counters. Always allow a cold build from the current source without any cache.

## 6. Canonical authoring inventory and migration strategy

The following is an initial map of real source modules, not a directive to move
everything to a new path. Audit signatures and dependency edges; document a
canonical import for each contract as consolidation lands.

| Author need | Start with |
|---|---|
| IK, rotations, FK | `authoring/skeleton.py`, `rig.py`, current transform helpers; consolidate duplicated math |
| Curves and paint primitives | `core/curves.py`, `core/draw.py`, `authoring/common_draw.py`, `sheet_build.py` |
| Pose composition and clips | `motion_ir.py`, `motion_evaluation.py`, `motion_authoring.py`, `articulation_layers.py`, `animation_constraints.py`, `animation_keys.py` |
| Gaits and foot contact | `surface_gait.py`, existing rig constraints and [walk cycle baseline](../walk_cycle_baseline.md) |
| Local art/pivots and draw order | `draw_recorder.py`, `shape_rig.py`, `svg_parts.py`, `svg_scene.py`, `rigdoc.py` |
| Part publication and interpolation | `part_flipbook.py`, `part_hierarchy.py`, `sprite_sampling.py`; the runtime owns interpolation semantics |
| Body geometry and sockets | `body_rig.py`, `rig_gameplay_body.py`, `gameplay_geometry.py`, `core/measure.py`, actor contract |
| Multiview anatomy | `chargen/geometry.py`, `pose3d.py`, `rig.py`, `motion_retarget.py`; reuse only appropriate portions |
| Single-frame and published output | `FrameSource`, `Target`, `canonical.py`, `portrait.py`, `sheet_build.py`, existing publisher |
| Maintained visual looks | `data/lineage_variants.yaml`, `lineage_variants.py`, normal target/config authoring |
| Historical evidence | `design_history/` (isolated) and parent lineage plan |

IK callers share the planar and spatial solvers. Adapters keep conventions such
as the reach margin, joint pole, and aim beyond the reachable point. Check
unreachable targets and singular poses, including the returned end point.
Clockwork, Magic, and Elemental art use the common Canvas and Bézier path.
Keep generic drawing independent of private target art.

### Prevent duplication from returning

Point-to-point turns use `authoring.rig.direction_degrees`.
Thirteen local direction functions are gone. Eight art adapters
keep their downward rest axis and call the shared function.
The 632 sampled gameplay frames and 32 round views match their
references. All 22 files in the Train Robber transformation bundle
match. The deep check passes and publication reuses the bundle.
The 64 maintained stills and their reference records match.

- Use the [authoring guide](../authoring/primitives.md) linked from `AGENTS.md`.
  It gives runnable examples for direct paint, motion, and articulated parts.
  Update the example when a migration changes the authoring entry point.
- Before adding generic math, search existing core/authoring and family helpers.
  If a shared operation is missing a case, improve it with the relevant contract
  and migrate consumers rather than writing a private solver. New specialized
  code is permitted with a concrete reason and ownership in the appropriate layer.
- An extracted helper is not a completed consolidation until real callers migrate.
  Include deletion/adapter counts and changed import paths in the handoff.
- Use the AST report to review math, interpolation, and drawing helpers.
  It matches the arguments of simple arithmetic by position. Its
  `--check` mode rejects arithmetic copies of `lerp`, `add`, `sub`,
  `mul`, `lerp_point`, `direction_degrees`, and the shared color helpers. Review
  other report groups and record why intentional variants differ before
  adding checks for those groups. Check import boundaries with the
  existing dependency tests.
- Use the existing clean-process checks for lightweight imports and selected CLI
  renders. Test imports in a fresh process so a cached dependency cannot hide
  an unwanted import.

## 7. Implementation sequence and exit criteria

Use [Remaining work](#remaining-work) to choose a bounded change.
Finish its authoring and publication proof before expanding to more targets.
Preserve lineage during every migration.

### Verification and handoff for each change

- Use a small number of mathematical and renderer-invariant tests: finite IK,
  attachment length/pivots, loop/contact semantics, view ordering, stable identity,
  cache invalidation, import isolation, and deterministic evaluation. Follow the
  submodule AGENTS test policy. Use `equivalence_harness.py`, `core/equivalence.py`,
  existing parity/part replay tests and pose sampling tools for representative
  render comparisons. Preserve original bytes where this is the contract; use
  existing transparent-pixel/parity tolerances where the pipeline already does.
- Compare key poses, intermediate poses, and clip transitions at stable world
  anchors, not individually fitted thumbnails. Check quality tiers, bounds,
  sockets and runtime-readable manifests when affected. A deliberately changed
  image requires review and explicit rationale, not a relaxed parity threshold.
- Check both cold and warm paths, changing one dependency at a time; verify a
  different look, backend or quality cannot reuse the wrong artifact. Check a
  scoped lineage render retains/report-stales other rows correctly. Test missing
  archive and missing unrelated optional dependencies. Do not mark stale review
  material as current.
- When changing runtime interpretation, include Rust tests/compile checks and
  game playback/performance verification (report unavailable tooling honestly).
  Keep semantic geometry and skin mechanics unchanged unless separately authorized.
- Deliver a source-only overlay with explicit affected paths, submodule commit
  commands and parent gitlink update. Give real generator previews and benchmark
  evidence when implementing art/performance. No broad staging, no generated
  binary assets in commits, no new worktrees. If a benchmark or validation is not
  run, state that; do not use a passing preview as a substitute.

## 8. Next investigations and exit criteria

See [Remaining work](#remaining-work). The earlier implementation sections
keep the design and measured results.
