# Agent Notes: Sprite Renderer Tests

⭐ **Read [`README.md`](README.md)'s opening boundary block first.** In short:
this is Ambition's **character-authoring** submodule under a stale name. It owns
character-specific authored MATERIAL and VALUES; the main Rust repository owns
the schema, preparation, and runtime meaning those values conform to. When you
are deciding where something goes, the question is *"is this a value an author
chose, or a rule the engine enforces?"* — not *"is this about a character?"*

## ⛔ First rule for props: a still prop has nothing alive or moving in it

A prop with one frame shows only things that are still in life. Do not draw
any of these on it, not as a joke and not as a small detail:

- a living thing or a part of one: a creature, an insect, a spider, an eye that
  looks out of a jar, an egg or a crate, a face on an object;
- a thing that moves by itself: fire, smoke, rain, drips, running water, a
  cloud, a live screen, a pulse line, a blinking lamp.

The maintainer said on 2026-12-26, about a spider and an egg with eyes on lost
baggage: "Static items should not have anything dynamic in them."

If the idea needs life, use a real character, a looping target or an engine
effect. If not, remove the idea. Get character from shape, wear, labels and
colour. A statue, a mask or a framed picture is a still thing and is permitted.
**A prop that a map can use many times has no detail that a player remembers**:
no sock out of a suitcase, no special sticker, no patch. It looks wrong the
second time (maintainer, 2026-12-26). Put such a detail only on a prop that the
game shows once.

New props use the thick black contour, flat colours and one hard shade of the
cartoon pen (`targets/props/_toon_pen.py`), so that they agree with each other.

Put these rules in each brief that you give to an art agent, and examine each
finished sheet against them before you publish. The details are in "what moves
is never painted still" below.

This submodule contains renderer framework code and authored sprite content. Keep
those two concerns separate when adding tests.

## Authoring architecture

To examine the clothing layers, covered shapes and joints of a published character,
use the exploded view in the Ambition repository: `scripts/dev/cast_parts.py`
(guide: `docs/tools/generated-visual-tools.md`).

Start with the [shared authoring primitives](docs/authoring/primitives.md)
for geometry, scalar keys, direct paint, and procedural part scenes.
Use [remaining sprite work](docs/planning/authoring-architecture-speed-and-lineage.md#remaining-work)
for the current plan and acceptance checks.

The universal contract is a registered target that reproducibly publishes
visual assets, animation/frame metadata, actor metadata, and review artifacts.
The target's internal drawing or posing representation is not part of that
contract.

**Default new sprites to genuine runtime part-based rendering.** Author
reusable rasters with named tracks and meaningful pivots; use the existing
part-first publication path (`build_sheet(parts=True)`,
`publish_rig_flipbook` or the appropriate shared equivalent). Procedural
articulation that only exports flattened frames is not runtime part-based.
Enable appropriate interpolated clips and review the in-between poses, not
just the discrete frames. Prefer authored turnaround clips for directional
actors, including distinct three-quarter and front views when meaningful.
For asymmetric actors, maintain object-space attachment identities throughout
both turns and locomotion. Use the existing `mirror_of` / `~mirrored` row
mechanism for actual opposite-facing art; do not flip one-sided features to
the other side. Honor the mirrored feet anchor for those rows. Check that
planted feet sweep rearward relative to the body in forward locomotion, and
swing forward while lifted; review both facings at interpolated phases.

A flipbook is a legitimate artistic choice: a whole actor may need frame-by-frame
art, and a rig may contain animated/deforming flipbook components (faces,
cloth, liquids, effects, etc.) or baked clips. Use the representation that
produces the right art and runtime cost; document the reason for a new
baked-only target, and do not force skeletal rigs or migrate existing targets
merely for consistency. Verify the published runtime realization rather than
assuming a parts file means the game actually draws parts.

Reuse or improve the existing rig, IK, forward kinematics, pose channels,
part-scene, compositing, and publication abstractions. In particular, use
`authoring.skeleton.two_bone_ik_points` (or `two_bone_ik`) for two-link chains
instead of reimplementing the solver. Unify at the family level when multiple
related targets genuinely share anatomy, pose math, part composition, or
animation construction. Keep cross-family output metadata such as bounds,
anchors, sockets, face guides, and default poses independent of rig internals.

**Haunted items must have an ordinary prop form.** Every new possessed
appliance or household object should also be publishable and placeable as the
unpossessed object in a citizen's home. Share the underlying object geometry,
materials and physical sockets between both forms; make ghost effects, damage,
animated limbs and other possession-specific features optional. Functional
hardware must make sense before possession (e.g. a vacuum hose connects to
its intake and docks in a storage clip, a toaster has normal feet). Preserve
physical chirality in the ordinary artwork too. Register ordinary scenery in
`game/ambition_content/assets/data/prop_sheets/`, not as a hostile or
peaceful copy of the enemy. A single baked idle frame is appropriate for
static scenery; it does not replace the runtime part rig of the haunted actor.
Review both forms together before publication. See the shared appliances in
`targets/props/household_appliances.py` in the sprite renderer for an example.

## Sprite art rules: no drop shadows

**NO BAKED DROP SHADOWS ON SPRITES.** Do not draw floor/contact ellipses,
shadow puddles, cast-shadow silhouettes, detached blobs under hovering actors,
or similar fake ground shadows into character, prop, projectile, or effect
frames. Do not add them for sprite previews either. Leave grounding, contact
lighting, and any environment-dependent shadows to the game renderer.
Interior shading that belongs to the object (creases, bruises, face and body
shadows, occlusion between attached parts) is allowed; this prohibition is
against *detached* drop/ground shadows and not against shading generally.

For actors that roll, tumble, or otherwise rotate continuously under physics,
do not bake the full-body rotation into discrete locomotion sprite frames.
Author expressions, localized squash/stretch, attachments, and effects in the
sprite sheets; drive the actual rolling rotation through the engine's pose and
interpolation when that behavior is integrated. Sprite generators do not
implement gameplay motion themselves.

## Sprite art rules: no prop is baked into a character or a hand

If a character has a prop in its hand, the prop is a **held item** of the game.
This is a rule of the maintainer (2026-12-26, and again 2026-12-28): "You don't
bake props into players or into characters' hands. Don't ever do that."

- Draw the thing in `chargen/toon/held.py`, publish it with
  `targets/props/hand_items.py`, and register it in the game
  (`held_items.ron`, `held_item_art.ron`, `items.ron`, and `held_item` of the
  character).
- The record of the character names it in `game.holds`. The sheet of the
  character then has the poses that hold a thing, with an empty fist.
- `game.gear` is only for what is worn: clothes, badges, pouches, jewels.
- A review sheet (`scripts/review_style_batch.py`) draws the item in the hand,
  so that a reviewer sees both. That picture is not a sheet of the game.
- Some old sheets still have a baked prop (the overlays in `data/overlays`).
  When you move such a character to the cartoon look, take the prop out.

## Sprite art rules: what moves is never painted still

If a thing moves in the world, it must move in the game. This is a rule of the
maintainer (2026-12-23), because agents painted a mill's water wheel and flags
into still scenery.

- Before you draw a prop, list the parts that move: wheels, flags, washing,
  smoke, falling or running water, flames, ropes with a load, pendulums,
  fans, needles, blinking lamps, screens.
- Draw each moving part as its own target, apart from the still art. A still
  building with one animated layer over it costs less memory than an animated
  building.
- Give that target a looping `idle` row. In a district module, set
  `Piece(..., frames=N, frame_ms=M)`; `draw` then gets the loop time, 0 to 1.
  The last frame must meet the first. `hill_village_props.mill_wheel` and
  `gate_outpost_props.flag` are examples.
- Or use an engine effect where one exists: fire is `ignition_looks.ron`, water
  volumes are the game's, and a thing that carries a body is a moving platform.
- A thing that travels (a lift car, a cart) is not painted at half way. Leave
  it out, or let the engine move it.
- **People, animals and creatures are never in still scenery**, not indoors,
  not behind a window, not as a silhouette, not in a crowd at the back
  (maintainer, 2026-12-26, said many times). A still person looks wrong, and
  an animated one in a prop costs more than a real character. Leave the place
  empty and put an actual character there in the map. A statue, a mask or a
  framed picture is a thing and is permitted.
- If you see old art that breaks this rule, fix it in the same change.

## Optional profiling instrumentation

Expensive shared render-spine functions and representative generator-family
entry points may keep the committed `@profile` decorator imported from
`ambition_sprite2d_renderer.profiling`. That module must retain its no-op
fallback so `line_profiler` is never a required runtime or test dependency.
Do not replace this with unconditional profiler imports. A full profile run is
started with `LINE_PROFILE=1 ./scripts/regen/sprites.sh --force`; the shell script gives
each expensive subprocess a separate output prefix.

## Test policy

Prefer tests that protect renderer and tooling invariants:

- sheet-builder manifest shape, paths, and sidecar generation
- registry discovery and install/copy contracts
- packing, cropping, scaling, alpha compositing, and frame extraction
- schema serialization and editor/rig math
- runtime-facing contracts that game code truly depends on

Avoid tests that merely freeze authored content decisions:

- exact animation row lists or frame counts for one character unless runtime code
  directly depends on that exact vocabulary
- exact tile names, prop names, palette tokens, or preview inventory for a single
  content set
- pixel-count or color-count assertions for art direction
- slow full-sheet renders whose only assertion is that a named art asset still
  exists

When a content target needs review, render it with the CLI and inspect the
preview artifacts. Keep that as a manual or optional visual-review workflow, not
as normal pytest coverage.

## Recommended pattern

Use a small number of representative render-basis tests to exercise each
renderer surface: config-authored characters, module-authored props/tiles, and
sidecar/manifest generation. These tests should assert generic properties such
as non-empty images, valid YAML shape, valid RON sidecars, and installable file
contracts. They should not assert that a specific authored sprite sheet kept the
same artistic choices.

When adding a new content target, do not add a new per-target test by default.
Add tests only when the change introduces reusable renderer behavior or a real
runtime-facing contract.

<!-- BEGIN llm_resource_tally v0.3.0 (managed block — regenerated by `install`; edits below will be overwritten) -->
## LLM resource accounting
A git post-commit hook — and Claude Code hooks when wired — records the measured token and model
usage this repository costs. It is automatic bookkeeping and is not part of whatever task you were
given.

- Rows and mutable rollups are written under `.llm_resource_tally/local/`, which is gitignored.
  Recording therefore never modifies a tracked file and never blocks a commit, merge, rebase, or
  stash.
- Never hand-edit, hand-count, revert, or clean up ledger rows, and never let accounting block the
  repository work you were asked to do. Recording is best-effort by design.
- **Publish before you hand off substantial work.** Run
  `python3 .llm_resource_tally/tool publish`: it snapshots local rows onto the tracked append-only
  ledger under `.llm_resource_tally/ledger/` and refreshes the tracked `lifetime-totals.json`.
  Stage and commit what it writes, preferably as its own commit so accounting stays out of
  unrelated diffs. This is routine — nobody should have to remember to ask you for it, and
  unpublished rows exist only on this machine.
- If accounting itself looks unhealthy, run `python3 .llm_resource_tally/tool doctor` — it checks
  hook wiring, backends, transcript retention, and ledger health, and names what to fix. Otherwise
  continue the repository task normally.
- After a fresh clone, run `python3 .llm_resource_tally/tool install` once to arm git-local hooks.
  It is offline and idempotent, and it reads the committed `.llm_resource_tally/settings.json`
  policy.
<!-- END llm_resource_tally -->
