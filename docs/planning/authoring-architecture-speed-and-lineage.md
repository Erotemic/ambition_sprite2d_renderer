# Character authoring: architecture, speed, and lineage

**Status:** handoff; select work from the remaining tasks below. The
[Ambition queue](../../../../docs/planning/queue.md) selects work across engine
and game programs. This is the active sprite-authoring backlog, not a record
of completed migrations.

The sprite submodule owns authored material and the Python tools that prepare
it. Ambition owns the native schema, runtime behavior and game selections.
Keep the current submodule and the shared publication contract.

- [Architecture and design contracts](../design.md) describe the boundaries,
  invariants, performance protocol and acceptance checks that apply to this work.
- [Shared authoring primitives](../authoring/primitives.md) describe the current
  APIs and usage examples. [AGENTS.md](../../AGENTS.md) defines the authoring and
  test policy.
- [Selected measured results](../../../../dev/ambition_dev_measurements/summaries/2026-12-01-sprite-authoring-architecture.md)
  preserve useful evidence and tradeoffs from the architecture campaign. Treat
  them as historical measurements, not current hardware or performance baselines.

Choose a bounded customer and finish its proof before expanding. Keep the detail
needed to implement outstanding work, including conditions for reopening deferred
investigations. When a task is complete, remove its obligation from this plan;
update durable contracts and preserve significant measurements separately. Routine
completion notes belong in commit history. The previous full handoff is available
in the sprite submodule with
`git show 1f45f8e4cd51:docs/planning/authoring-architecture-speed-and-lineage.md`.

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

   The duplicate check matches helper *names*; most copies have other names.
   Search by body (the normalized statements, with the arguments renamed).
   The 0–1 clamp and the clamped cubic smoothstep are done: their copies
   use `authoring.rig.clamp` and `smoothstep`. These groups remain, each
   checked against its canonical body:

   - **Alpha scale.** `int(clamp(a) * c[3])` truncates; `common_draw.scale_alpha`
     rounds to nearest. Add an explicit rounding mode (for example
     `rounding="down"`) before you migrate the truncating copies:
     `handgen/draw._a` and its copies in `spectral_perturbation`,
     `shift_operator`, `gram_reaper`, `marshal_gallus`, `marshal_gallus_v1`,
     `supreme_leader` (also imported by `command_uplink`), `dealers_hand`,
     `quantum_die` and `hylbert_haunted_props`; `_art_cast_kit.alpha` (read
     as an attribute by `glitch_bug` and `brush_knight`);
     `decomposing_specter._alpha`; `eigenghost._with_alpha`. Nearest-rounding
     copies: `_mary_o_v2_art._with_alpha`, `paul_diracula._fade`,
     `barrow_king._rgba(c, alpha)`, `_character_vfx_common.fade` (imported by
     three `*_vfx` props). Copies that clamp the result and not the fraction
     (`oiler_vfx`, `projectile_outcomes`, `kagero_ofuda`, `richard_duckling`,
     `george_booul._rgba`, `_sanic_support_prop_common.alpha`) differ for a
     fraction above one: keep them unless their callers prove the range.
   - **Colour from a string.** Copies of `core.draw.rgba` in `busy_beaver`,
     `news_board`, `intro_lab_tileset`, `player_robot_fable`,
     `stochastic_parrot`, `_toon_palettes`, `robot_side`, `sandbag`,
     `creator_lab_props`, `town_tileset` (three parse `#RRGGBB` by hand: the
     same for six hex digits) and `interdimensional_gate` (read by
     `triangle_gate`). Unused copies in `_genghis_pair_common`,
     `smirking_behemoth_boss` and `super_mary_o_common`.
     `puppy_slug_velvet` has a local named `rgba`.
   - **Replace alpha.** Copies of `core.draw.with_alpha`: `robot_side`,
     `_portal_arch._rgba` and `shrine._rgba` (alpha defaults to 255),
     `_chest_fx.tint`; an unused one in `creator_lab_props`.
   - **Loop phase.** `_phase(i, n) = i / float(max(1, n))` in `art_forge_props`
     and twelve `history_*_props` equals `rig.frame_phase(i, n, True)`.
   - **Interpolation.** `_goblin_direction._mix` and `octopus._lerp` equal
     `rig.lerp_tuple`; `_runge_kutta_duo` and `paul_diracula._lerp_point` equal
     `rig.lerp_point`; `mary_o_v2_cosmic.mix` and `puppy_slug_velvet._lerp`
     are `lerp(a, b, clamp(t))`.
   - **Smoothstep between two edges.** No shared scalar helper exists. Copies:
     `chargen.geometry.smoothstep` (with an equal-edge guard),
     `robot_slash._smoothstep` (the same guard), `_strike_fx_common._smooth`,
     `gnu_ton_slash._smooth`, `_snakes_on_planes_common._smooth`,
     `solid_snake._smooth`, `fia._ramp` (argument order `x, e0, e1`),
     `backgrounds/sky_parts._smooth`. NumPy copies: `backgrounds/artkit`,
     `terrain/two_state`, `_gate_wormhole_triangles._smooth`.
   - **Band round a spine.** `black_swan._tube`, `moa._tube`, `kooyang._tube`
     and `gnu_ton_boss/_svg.tube` compute one outline: a central-difference
     normal and a half width per point. A helper such as
     `tube_outline(spine, half_widths, lo=-1, hi=1)` reproduces each one
     exactly (the sign changes are exact in floating point).

   Kept as distinct contracts: `barrow_king._smooth` and
   `player_robot_v3_crouch.ease` (no clamp); `_svg_fighter_effects.clamp01`
   (converts to float); the `direction_degrees(a, b) - 90` wrappers (the guide
   documents the rest-angle subtraction); `history_*_props._turn` (it adds in
   a different order from `add(c, rotate_point(...))`). Most capsule and
   stroke helpers draw different outlines and widths.

   Verify each group with `parity_harness.py capture` before the edit and
   `check --strict` after it, on the targets whose import closure reaches the
   changed files. A strict check fails when a selected target is no longer
   discovered (a removed helper can stop its importer from loading). After
   removing a helper, search every importer of it, including names in
   parenthesized imports and module attributes. `handgen/draw`,
   `_art_cast_kit` and `_toon_palettes` reach more than 800 targets: check
   at least two targets for each changed file (`_toon_palettes` is reached
   only through the toon config targets, such as `architect`).
2. **Parts, pose and reusable motion.** Select a current family with a mount
   or motion problem. Use the evaluated pose for paint, attachments, body
   measurements and sockets. Keep anatomical track identity when raster,
   parent or view changes. Use named slots for independently sampled action
   channels, and the existing family geometry for reusable anatomy. Roo and
   an unrelated articulated family are reference customers. Finish when
   keyframes, intermediate poses, transitions and both facings preserve
   the intended joint frames, floor contact, paint order and draw cost.
   For a composable-anatomy or transformation customer, extend the existing
   assembly rather than introducing a universal skeleton or another motion
   format. As an acceptance example, two visually distinct chimera targets
   should be able to reuse an evaluated anatomical assembly (joints, contact
   constraints, sockets and motion) while supplying their own local paint,
   proportions and materials. For a transforming family such as Train Robber
   or Mechanical Bull, use the same authored assembly and stable part
   identities across the forms, with independently keyed components and
   explicit mount changes. Choose the customer because a real authoring or
   gameplay task needs it; do not schedule a cast-wide migration. Demonstrate
   both facings, sampled keys and in-betweens, attachment/landmark agreement,
   intentional visibility and published replay. Verify that reusable anatomy
   reduces duplicate authoring work without sacrificing character-specific art.
3. **Single-frame preview and source edits.** Use the selected target or rig
   and keep its actual view, anchors and dependencies. Compare raw rig
   previews and target-composed previews within their declared scope.
   Keep the earlier poses that a target's trail or other effect needs.
   Investigate named previews that prepare unused clips or import unrelated
   backends. Roo is not one: a cold `canonical pirate_admiral` takes 0.45 s
   and imports 265 modules, with or without `--module`. Time a cold preview
   of each target to find the slow ones. A cold request must render the selected pose and match its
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

5. **Compound props and baked scenery (when you see them).** Jon
   (2026-12-01) wants a prop that draws several objects split into its
   objects, and an object painted into a room's backdrop made a prop of its
   own, so that it can be reused and given interactions. Do this beside other
   work, not as a campaign. Example: the Wet Whistle's upright piano is
   painted into `frontier_props.saloon_room` (the stage block); there is a
   grand piano prop (`art_grand_piano`) but no upright.

### Lineage and shipping

1. **Continue the visual-era audit.** At the 2026-12-01 handoff, eight
   reviewed lineages had 25 visual eras from 41 milestones and the maintained
   catalog had 66 current-source looks. Recheck the census for the selected
   publication before extending it. Compare whole-character stills for the next lineage. Coalesce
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
  Use the [benchmark protocol](../design.md#benchmark-protocol-and-proposed-budgets)
  to set the acceptance target and retain the results under `dev/ambition_dev_measurements`.
  Reopen Chlorine's curve-cache investigation only when a production profile
  shows a substantial cost from repeated controls; the later idle profile
  did not justify that cache. Reproduce the workload before selecting a fix.
  See the [measured evidence](../../../../dev/ambition_dev_measurements/summaries/2026-12-01-sprite-authoring-architecture.md#effects-and-conditional-cache-work).
- **Part replay of the player robot.** `player_robot_v3`'s
  `dash_startup:0` is refused by the part replay check (2.05% of its pixels
  wrong, a blob of 108 pixels), and the row is recorded only. Find the draw
  that does not reproduce the render.
- **The test suite has no lane.** `tests/` takes about four hours in one
  process, the tool's environment has no `pytest-xdist`, and
  `scripts/run_tests.py` does not run it. Run the files that name the changed
  modules; give the suite a lane or a fast subset.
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

## Acceptance and closure

Apply the [verification contract](../design.md#verification-and-acceptance) to
selected work. Keep the parent runtime contracts authoritative and document any
separately authorized changes to gameplay geometry or simulation. Do not promote
conditional work to an active project without its stated trigger. A passing
preview is not a publication or runtime proof. Do not add a completion diary here.
