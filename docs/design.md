# Design notes

## Universal target contract

The renderer unifies **registered outputs**, not character internals.
Publishing a character target reproducibly produces the runtime-facing visual
artifacts needed by the game:

- one or more sprite-sheet image pages,
- animation/frame layout metadata,
- actor metadata such as body geometry, anchors, sockets, and animation
  bindings where available, and
- canonical review output, and
- for portrait-capable characters, an independent portrait-sheet image and
  named-clip manifest.

The contract does not prescribe how the character is drawn or posed before the
artifacts are assembled.

## Plural authoring families

A character may be authored with bespoke procedural Python, a config-driven
`CharacterGenerator`, shared family helpers, a bone/rig document, SVG parts, a
scene graph, or a specialized hybrid. These are implementation families beneath
the same target/publishing boundary.

A rig is always optional. Use one when articulated parts, IK, reusable poses, or
an editor-backed workflow improve the character. Do not migrate a distinctive
procedural or specialized renderer onto a rig merely to make the repository
look uniform. Conversely, consolidate targets into a shared family when several
characters genuinely use the same anatomy, composition, or pose model.

The two registry authoring surfaces are orthogonal to those families:

- **module-authored targets** expose Python publishing hooks and may use any
  internal family;
- **config-authored targets** bind YAML jobs to a `CharacterGenerator`, whose
  implementation may itself be procedural, rigged, part-based, or hybrid.

## Config-driven character pipeline

Robot, goblin, boss, sandbag, and related targets use a shared config-driven
pipeline:

1. load a small YAML job,
2. choose a target generator,
3. sample a deterministic spec,
4. render animation frames,
5. compose a labeled sprite sheet and manifests.

This pipeline keeps target-specific drawing isolated while config shape,
manifest shape, body metrics, canonical previews, and generated-sheet naming
stay stable. It is a useful family/publishing surface, not the required internal
shape of every character.

## Shared animation vocabulary

`animation_vocab.py` is the canonical place for row names. The core vocabulary
matches the runtime character grid:

```text
idle, walk, run, jump, fall, slash, hit, death, blink_out, blink_in, dash
```

The extended review vocabulary covers player mechanics that exist or are likely
near-term but do not yet have a complete Rust animation selector:

```text
crouch, wall_slide, wall_jump, ledge_grab, climb, swim, interact, talk, block
```

Extended rows should be generated in Python first, reviewed visually, and then
wired into Rust deliberately in a later integration pass.

## Robot target

The side-view robot remains the primary player-character design reference. It
now supports the core runtime rows plus an extended review set for mechanics
that previously fell back to weak or mismatched poses:

- crouch / compressed idle,
- wall slide,
- wall jump,
- ledge grab / pull-up,
- climb,
- swim,
- interact,
- talk,
- block / guard.

`configs/robot.yaml` stays runtime-compatible. `configs/player_extended.yaml`
is the review sheet for the richer set.

## Sandbag target

Sandbag is no longer only a tack-on renderer. `SandbagGenerator` wraps the
same procedural sandbag drawing code behind `CharacterGenerator`, and
`configs/sandbag.yaml` renders an 11-row runtime-compatible sheet with
`crop: false` so 128×128 cells are preserved.

The tack-on command renders the sparse idle/hit/death output:

```bash
python -m ambition_sprite2d_renderer sheet sandbag
```

## Variants

`draw-all` uses the config filename as the output stem. This allows several
jobs for the same generator without overwriting outputs:

```text
robot_spritesheet.png
robot_runner_spritesheet.png
robot_guardian_spritesheet.png
player_extended_spritesheet.png
```

Future variants should normally be new YAML jobs when they remain members of
the same generator family. Add new target code when a variant needs a different
body plan, construction technique, or renderer.

## Portrait product

A dialog portrait is a separately published sprite-sheet product:

```text
<target>_portraits.png
<target>_portraits.ron
```

The manifest names a required `default` clip plus any authored static or
animated expressions. Each clip owns ordered frame rectangles, duration, and
looping policy. The runtime catalog references this product independently from
the gameplay sheet.

Portrait production remains family-specific:

- config-driven `CharacterGenerator` targets receive a default compositor that
  rerenders a canonical pose at high source resolution and frames it from a
  logical face guide;
- module-authored characters receive a conservative default by freshly invoking
  their canonical authoring path; `sheet_build` families can do this in a
  canonical-only mode without enumerating or packing every animation;
- a module may override the fallback with `render_portraits`, reusing a
  procedural family helper, rendering an SVG/rig document at a larger scale, or
  drawing custom portrait-specific detail;
- targets that cannot freshly produce a canonical or portrait render must add an
  explicit hook rather than enlarge pixels from the gameplay sheet.

`FaceGuide` is cross-family authoring metadata. It describes a logical face
region in the source character canvas and does not imply bones, IK, or a rig.
The common portrait packer owns only the published PNG/RON vocabulary; it does
not own the character's pose representation. Config generators may declare
multiple frame indices for a named clip, while module targets remain free to
construct equivalent clips through bespoke procedural, SVG, rigged, or other
family-specific authoring code.

## Optional rig family and cross-family metadata

The rig-related modules provide reusable articulated-character machinery such
as bones, sockets, part ordering, pose validation, IK, and editor-backed rig
documents. Those concepts are valuable for characters that benefit from them;
they are not prerequisites for character registration or publication.

Some metadata is useful across all authoring families and must not be confused
with rig internals:

- a `FaceGuide` or portrait framing region can be emitted by direct Python,
  SVG, rigged, or specialized renderers;
- gameplay sockets and anchors may be authored directly, derived from pixels,
  or exported from a rig;
- body bounds and feet positions are normally measured from rendered frames;
- default poses and animation semantics describe published assets, not the
  method used to construct them.

Keep rig-only data private unless a published consumer needs it. Promote a
concept into shared metadata because sheets, portraits, or runtime systems use
it — not because one family happens to represent it with bones.

## Side-view walk-cycle baseline

Several side-facing biped families share one authored walk/run philosophy: an
8-frame contact/down/passing/up loop driven by ankle targets, with the knee
solved by a two-bone IK pass and an explicit near/far limb draw order. This
produces planted feet, cleaner silhouettes, and more stable depth reads than
the older direct-angle-only leg swing.

See `walk_cycle_baseline.md` for the practical recipe, the target list, and the
warning that mostly-front-facing characters such as ninja should not borrow
this side-profile treatment merely because both are humanoid.

## Package standards

- Keep target code under `ambition_sprite2d_renderer/targets/<category>/`
  where category is one of `characters/`, `props/`, `tiles/`, `icons/`,
  `projectiles/`.
  Catalog discovery walks these dirs when requested; see
  [`registry/discovery.py`](../ambition_sprite2d_renderer/registry/discovery.py)
  for the discovery contract and the README's "Adding a new sprite"
  section for the practical walkthrough.
- Generic helpers (drawing primitives and sheet-building infrastructure) live
  under `authoring/` —
  [`sheet_build.py`](../ambition_sprite2d_renderer/authoring/sheet_build.py) and
  [`common_draw.py`](../ambition_sprite2d_renderer/authoring/common_draw.py);
  the RON emitter and measure primitives live in
  [`core/`](../ambition_sprite2d_renderer/core/).
- Character-family helpers shared by several related characters live under
  `targets/characters/` with a leading underscore so discovery skips them — see
  `_pirate_common.py`. A family helper may be procedural, rigged, part-based, or
  hybrid.
- Keep abandoned experiments quarantined (see `pca_legacy/` at the repo root),
  never on the live render path.
- Keep each family API as small as its use cases allow. Do not invent a global
  pose or rig abstraction solely to make unrelated characters conform.
- Keep YAML jobs human-editable and deterministic where YAML is the chosen
  authoring surface.
- Keep generated sprite sheets and manifests outside the package, normally in
  `generated/` or a deliberate asset install destination.

## Authoring architecture and reuse

The [active sprite plan](planning/authoring-architecture-speed-and-lineage.md#remaining-work)
selects outstanding work. This section records durable design contracts, not
implementation status. Use [AGENTS.md](../AGENTS.md), the
[shared primitives guide](authoring/primitives.md) and the
[motion authoring guide](agent_motion_authoring.md) for working instructions.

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

`FrameSource` is an optional adapter. A rig is not required for direct paint,
static props or effects. This submodule owns authored material, values and
creation tools; the parent repository owns native schema semantics, live
physics, rules, simulation and game selection. Follow the existing part-based
rendering policy in AGENTS.md, including justified flipbook or baked cases.
Do not introduce baked drop shadows, commit generated binary art, or create
agent worktrees. Do not incidentally change gameplay identity, hitboxes,
sockets, move timings or skin mechanics.

### Authoring vocabulary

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

### Geometry and coordinate conventions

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

A reusable IK result should expose the reachable target and joint positions.
Use the canonical solvers in `authoring.rig` (see the primitives guide and the
existing `authoring.skeleton` adapter). Preserve reach margins, pole, bend
sign, length and the distinction between aiming at a requested target and
ending at a reachable target. Define behavior for unreachable, coincident,
straight, folded and zero-length cases. Mathematical helpers do not import
character palettes, motion libraries or drawing backends.

Consolidate at the contract level. Paint is not interchangeable merely
because two shapes look similar: preserve stroke width, endpoints, sampling,
color rounding, clipping and alpha semantics. Source-over and alpha
replacement are different operations. Gallus's first draft and the
Anchoring Bias/Motor Neuron body layers retain alpha replacement; Brainstorm
uses source-over for its body and cloud. The three effect buffers retain alpha
replacement. Prefer the shared paint helpers with explicit modes; preserve
straight-RGBA versus premultiplied blur and distinguish a color layer from
a coverage mask. The primitives guide owns the actual API examples.

### Local artwork and stable attachment frames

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

Use the existing `DrawRecorder`, `PillowPartDraw`, `shape_rig`, SVG parts and
scene machinery. Support native SVG and direct raster output, but do not require
all Pillow paint operations (especially procedural effects) to round-trip through
SVG. Prefer reusable part art for articulation; use directly painted frames
where deformation, material, or cost warrants it. The choice is per character
or layer, not an architectural ranking.

Evaluate attachments before paint and record the parent from the evaluated
placement; do not maintain a second graph of texture names. Interpolate a
child's transform in its parent's frame when it shares the parent at both
ends. A physical part keeps its identity when its mount changes (hand,
holster, floor, or world). Part schema 8 supports the parent override on a
recorded draw; a constant parent remains in the shared parent table. At a
mount change, interpolate the world placements rather than treating unlike
local frames as one frame. Preserve the 32-byte runtime draw-record budget
and compatibility with earlier RON tables. The parent engine contract owns
schema meaning and runtime implementation.

Specify scale inheritance rather than assuming pixel scale is bone length.
Preserve shortest-angle arcs versus deliberate spins, reflection, visibility
and parent availability. For an intentionally detached or released part,
use its evaluated release pose and then its authored world motion. Art that
moves with it follows that same attachment. In the authoring representation,
paint scale can affect the raster independently of the joint geometry.

For publication, a rigid child may merge with its parent only with compatible
pivot/angle, adjacent paint order, placement and atlas-area limits. Keep the
parent joint, both tracks' authored geometry and the descendants' attachments.
Name consumer-relevant tracks in `geometry_tracks` when a reduction pass can
remove their draw names. Preserve the first recording's points and bounds in
the full part table; optimized rasters are not the authority for landmarks.
Save only needed geometry instead of retaining every joined track by default.
A selected pose track (such as a foot) can tween through a texture change;
the source raster stays until the next key. Existing targets without these
policies retain their behavior. See the parent
[semantic part contract](../../../docs/planning/engine/semantic-part-rendering-and-ragdolls.md)
and [publication protocol](../../../docs/planning/engine/part-first-publication.md).

### Pose evaluation and motion composition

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

Compose locomotion, action, expression and secondary motion with explicit channel
ownership and deterministic precedence. Keep motion time, playback rate, phase,
and bake sampling distinct. Preserve planted feet, authored impact holds, sharp
changes in visibility, and event times. Smoothness is not indiscriminate blending
of every value. Use the existing `sprite_sampling.py` adaptive sample machinery
where supported, with mandatory key/contact/event boundaries and the correct
runtime interpolation oracle. Avoid increasing all frame counts as a substitute
for stable attachments and appropriate interpolation.

`PoseComposer` samples independently owned slots over the base pose and
keeps its floor offset; composed contact goals move with the root. Use the
same evaluated joint frames for the painter, paint order, landmarks and
attached items. Compute an anatomical assembly once and let different looks
provide compatible local art and proportions. Compose an unrelated limb or
body plan only where the attachment and motion contracts genuinely agree.
Family-level shared geometry should not require importing another playable
target's pipeline.

The Mechanical Bull uses this boundary for the quadruped, the minotaur, and
the change between them. The quadruped supplies four hoof goals. The minotaur
supplies biped contact goals and hand offsets. Both feed the same linkage and
paint. The folded pose keeps the locations of the covered fittings and omits
their draws. The quadruped sheet uses `PartScene.lock_rigid_run` to draw each
locked forefoot as one raster. The individual joints still determine the
mounting points and floor measurements. The individual digits draw when the
mechanism opens. The upright sheet uses the digit rasters from its first frame.

### Multiview and secondary motion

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

Use the same facing-row plan, sampling and loop policy for paired authored
rows. For rows published with `SmoothPose`, use the authored cubic phase
for transform position, angle and scale; raster selection steps at the key,
while opacity and tint use linear time. The publisher, native reader and
comparison oracle must agree. This is a per-row policy, not a global easing
change. Use `devtools.tween_oracle --phase` for intermediate quarter samples.

### Native previews and dependency boundaries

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
dependencies. An unrelated SVG consumer must not block direct procedural work. Audit actual transitive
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

Keep view, frame size, crop, phase and anchors explicit. Native rig previews
and target-composed previews have distinct declared scope; effects may need
preceding poses and floor/bounds measurements. Cache those measurements only
with their actual input dependencies. A canonical request loads its dedicated
or explicit shared module; a named config selects its generator and `--look`
uses the named canonical hook. Do not require a full catalog for selected
requests. A portrait can prepare only its necessary views and clips without
replacing the sheet's review rigs. The full gameplay build owns the full-row
body and attack-box measurements.

## Character lineage and look identity

Follow the parent repository's
[`character-generations.md`](../../../docs/planning/game/character-generations.md)
and [maintained lineage workflow](../../../docs/tools/generated-visual-tools.md#maintained-character-lineage-variants).
The archive is for evidence and research, not a production dependency. Keep the
historical package `design_history/` isolated from the installed renderer.

### Distinguish identities and costs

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

### Keep the look, not a copy of its renderer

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

Old variants need the animation vocabulary appropriate to their use, not forced
modern Smash pose parity. Retarget modern posing only where useful and compatible;
record missing-row fallbacks. Skin appearance must not change the worn character's
body, combat geometry, move timing, or other simulation. Preserve historical
chronology and provenance independently of a normalized source; a refactor or
algorithmic speedup must not retroactively attribute old art to the refactor's
author. `design_history/lineages.yaml` and `variations.yaml` are historical indices,
not a verified census of distinct looks. Keep the documented visual audit and
curation step; do not coalesce eras solely by pixel-distance thresholds.

### Lineage rendering and publication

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

The maintained still report records resolved target, observed inputs and PNG
checksum. Verify that evidence on reuse; mark unselected changed sources stale.
A provenance/label change updates metadata. Use `--force` to redraw the selected
looks. Scope current-source rendering without loading unrelated families. Do
not assume archive parity from a maintained image alone; preserve reference
revisions, review crops and known discrepancies. See the
[design history workflow](../design_history/README.md#use) and the
[historical comparison evidence](../../../dev/ambition_dev_measurements/summaries/2026-12-01-sprite-authoring-architecture.md#lineage-review-and-package-cost).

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

## Publication and performance contracts

Distinguish (a) edit-to-preview latency, (b) cold target regeneration, (c) warm
incremental regeneration and roster throughput, (d) lineage review throughput,
and (e) runtime draw/interpolation cost and packaged asset size. Improving one
can make another worse. For example more parts can reduce texture bytes but add
draw instances and metadata. Measure each separately. No default reduction of
resolution, supersampling, validation, or motion quality to claim a speedup.

### Existing machinery to extend, not replace

- Parent `scripts/regen/sprites.sh` plans selected products and immutable bundles
  from a source snapshot, records read files/listed directories and policy rows,
  reuses current recipes, and supports multi-target jobs and atomic publication.
  `--only-missing`/`--missing-only` retains even stale selected bundles; it is not
  a freshness check. Use `--plan`, `--check`, `--audit` and the documented reports.
  See [sprite publication](../../../docs/tools/sprite-publication.md).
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
  scheduler. Respect the configured publication worker cap. Coordinate nested worker pools and memory estimates instead
  of multiplying workers at each level. Keep profiler instrumentation optional.

Select a measured workload under the [active plan](planning/authoring-architecture-speed-and-lineage.md#publication-and-runtime).
Remove repeated work first. Preserve the complete filter support and transparent
bounds of effects, contact/event/hold boundaries of sampled motion, worker limits
and failure isolation. Do not remove independent evidence work just because it
looks redundant: recording, reduction and replay can provide the reference for
parity. Reuse validated evidence only with matching inputs; distinguish optional
review images from authoritative publication. Native quality rendering and derived
tier conversion must preserve the declared product semantics. No silent validator
skips. Historical costs live in
[dev measurements](../../../dev/ambition_dev_measurements/summaries/2026-12-01-sprite-authoring-architecture.md).

### Benchmark protocol and proposed budgets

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

Record selected useful results in `dev/ambition_dev_measurements/summaries/`
with the measured source revision, method, scope and any available raw evidence
reference. Routine implementation counts belong in commits. Distinguish an
unmeasured target from an observed result; carry uncertainty and negative results
forward when they affect the next decision.

### Cache design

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

## Verification and acceptance

Use the [primitives guide](authoring/primitives.md) as the canonical authoring
inventory; keep generic helpers independent of private target art. Before adding
math or a new authoring layer, search the core, authoring and family helpers.
Extend an existing contract if possible. Finish consolidation by migrating real
callers; report the adapters/deletions and imports in the change handoff. Review
AST duplicate groups using `python -m ambition_sprite2d_renderer.devtools.authoring_duplicates`.
Its `--check` rejects arithmetic copies of `lerp`, `add`, `sub`, `mul`,
`lerp_point`, `direction_degrees` and the shared color helpers. Only enforce
additional groups after distinguishing intentional contracts. Check dependency
boundaries and selected CLI renders in fresh processes.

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
