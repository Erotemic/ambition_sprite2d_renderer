# Ambition 2D Sprite Renderer

> ## ⭐ What this repository IS — read this before deciding where code goes
>
> **This is Ambition's character-authoring submodule.** The name is stale: it
> says "sprite renderer" because sprite sheets were the first thing it
> published, and renaming the repository is deliberately *not* being done yet.
> Read the name as a historical accident and the boundary below as the truth.
>
> **This repository owns character-SPECIFIC AUTHORED MATERIAL:**
>
> - bespoke per-character Python renderers, and the shared family helpers they
>   choose to use
> - paper dolls, SVG parts, bone rigs, scene graphs — every representation an
>   author reaches for
> - pose and motion authoring: clips, timing, anchors, sockets, face guides
> - character metadata and presentation material (sheets, portraits, review
>   images)
> - and, increasingly, **game/ruleset-specific character FACET VALUES** — the
>   numbers and choices that make *this* character *this* fighter
>
> **The main Rust repository owns the MEANING of all of that:** the schema a
> facet conforms to, the preparation that turns authored values into runtime
> data, and the runtime interpretation of the result. It decides what a facet
> *is*; this repository decides what a given character's value *for* it is.
>
> ```text
> here                              ambition (Rust)
> ─────────────────────────────     ─────────────────────────────
> character-authored package    →   schema · preparation · runtime meaning
> "George's forward-smash is X"     "what a forward-smash IS, and how it runs"
> ```
>
> ⛔ **so the test for "does this belong here?" is not "is it about a
> character?" — it is "is it a VALUE an author chose, or a RULE the engine
> enforces?"** A rule that happens to be written in Python still belongs in the
> Rust repo's vocabulary; a value that happens to be a Rust constant today still
> belongs, eventually, here.
>
> ⚠ **the seam is emerging, not finished.** Character-owned facts still live as
> game-side Rust constants and registration-time mutations in places. That is
> transitional and known — the direction is that they migrate here as authored
> package data, and the Rust side consumes *prepared* character data rather than
> reaching into a definition and editing it after registration. Do not treat the
> current scattering as the intended design, and do not flag-day migrate it.
>
> ⛔ **do NOT create a second character submodule, and do NOT rename this one**
> until that seam is real. Two half-built homes for the same thing is worse than
> one badly-named one.

The publication entry point is `scripts/regen/sprites.sh` in the parent
repository. It plans registered products, builds from a source snapshot, and
selects immutable bundles. `--only-missing` keeps published units, including
stale and partial units. `--missing-only` is an alias.
`--plan`, `--check`, `--audit`, and
`--resolve-layout` expose publication evidence. See the parent repository's
`docs/tools/sprite-publication.md`. Rendering commands remain available for
source previews; custom targets do not install runtime files.

Procedural 2D sprite renderer for Ambition. Discovery unifies registered
outputs into one `Target` registry while preserving plural authoring methods.
Two registration surfaces share the package:

1. **Config-authored (generator) targets** — YAML-driven characters built
   on the `CharacterGenerator` base class (robot / goblin / ninja / boss /
   toon / sandbag / …). Jobs in `configs/*.yaml` describe the spec;
   `registry.character_generators.get_generator` loads the generator
   for the selected job. This is the "character lab" surface
   formerly published as `proc2d_character_lab`.
2. **Module-authored (tack-on) targets** — per-target modules under
   `targets/<category>/`. Each module exposes a `render()` function;
   discovery walks the tree and registers them automatically. No
   central registration list — dropping a file in the right category
   subdir is the entire integration step.

These registration surfaces do not prescribe how a sprite is constructed. A
module or generator may use direct procedural Python, shared family helpers, a
bone rig, SVG parts, a scene graph, or a specialized hybrid. **A character rig
is always optional.** The common boundary is the published sprite sheet and its
runtime-facing metadata.

Tack-on targets are split across five category subdirs:

| Category | What goes here | Examples |
|---|---|---|
| [`targets/characters/`](ambition_sprite2d_renderer/targets/characters/) | Anything controllable by a brain — characters, bosses, tiny enemies | `ghoul_skulker`, `weird_hermit`, `mockingbird_boss/` (multi-file) |
| [`targets/props/`](ambition_sprite2d_renderer/targets/props/) | Items, weapons, gates, scene dressing, batched entity sheets | `lasersword`, `interdimensional_gate`, `entities` |
| [`targets/projectiles/`](ambition_sprite2d_renderer/targets/projectiles/) | Thrown / launched sprites | `glider` |
| [`targets/tiles/`](ambition_sprite2d_renderer/targets/tiles/) | LDtk tileset atlases | `intro_lab_tileset`, `town_tileset` |
| [`targets/icons/`](ambition_sprite2d_renderer/targets/icons/) | UI ability/item icons | `item_icons` |

## Package layout

The package is organized by role; the import boundary `core` ← `authoring`
← `targets` keeps the render heart dependency-light.

| Dir | Role | Deps |
|---|---|---|
| [`core/`](ambition_sprite2d_renderer/core/) | Rendering primitives — draw, pipeline, measure, frameset, the single RON emitter | **Pillow + stdlib only** |
| [`authoring/`](ambition_sprite2d_renderer/authoring/) | Render spines + per-paradigm helpers (`sheet`, `sheet_build`, `skeleton`, `rigdoc`, `ultrapack`, …) | +PIL |
| [`targets/`](ambition_sprite2d_renderer/targets/) | The actual sprite content (characters/props/tiles/icons) | +authoring |
| [`registry/`](ambition_sprite2d_renderer/registry/) | Target discovery (`discovery`), job config (`config`), generator roster (`character_generators`), pack policy (`pack_groups`) | — |
| [`cli/`](ambition_sprite2d_renderer/cli/) | Command-line surface — `commands` (logic), `parser` (argparse + `main`), `console` | — |
| [`gui/`](ambition_sprite2d_renderer/gui/) | PySide6 rig editor | +PySide6 |
| [`devtools/`](ambition_sprite2d_renderer/devtools/) | Author-facing inspection (`debug_hitboxes`) + editor bridges (`ldtk_manifest`) | — |
| [`chargen/`](ambition_sprite2d_renderer/chargen/) | The character generator: specs → multiview SVG → humanoid rigs (see "Generated characters") | +authoring |
| [`handgen/`](ambition_sprite2d_renderer/handgen/) | The hand generator: one 3D hand posed and drawn from either side (see "Generated hands") | — |
| `configs/` · `data/` | YAML generator jobs · optional rig templates + `pack_plan.yaml` | data |

## Published target contract

The registry and runtime care about reproducible published products, not the
source character representation. A normal character publish produces:

- sprite-sheet image page(s),
- animation/frame layout manifests,
- an actor sidecar with body geometry, anchors, sockets, animation bindings, and
  other available metadata, and
- canonical review images.

Character targets may also publish an independent dialog-portrait product:

- ``<target>_portraits.png`` — one or more close-up frames, and
- ``<target>_portraits.ron`` — named clips, frame rectangles, timing, and the
  required ``default`` clip.

Portraits are rerendered from the character's native authoring source; they are
never enlarged from the gameplay sheet. Config generators receive a default
face-guide compositor. Module characters receive a conservative default from a
fresh canonical authoring render, and may override it with ``render_portraits``
for family-specific or fully custom detailed art. This extends the target
contract without requiring a shared pose model or rig implementation.

Metadata such as a face guide, head anchor, or default pose is cross-family
output metadata. Direct Python and specialized renderers can emit it just as a
rig can. Keep rig-internal bones private unless a published consumer actually
needs them.

Every newly authored character must also carry an ``authoring_description`` in
its local source metadata. This is a behind-the-scenes note, not in-world lore:
it identifies the person, work, or genre being parodied; records the
biographical, visual, and mechanical inspirations; and distinguishes deliberate
gameplay inventions from claims about the source subject. Python targets put the
same string in local ``ACTOR_METADATA``; YAML jobs use a top-level
``authoring_description:`` field. The actor sidecar publishes it so review tools
and future catalogs do not have to recover design intent from filenames.

### Provenance records

Each publish records which generator made which file (`provenance.py`). A
target install, a `backgrounds draw` / `parts` and a `terrain draw` write one
JSON record per unit (target, theme, skin) into
`crates/ambition_platformer2d_actor_monolith/asset_provenance/<root>/`, beside
the runtime asset root and never in it. A record names the generator (source
file, module, command), each output with its sha256 (and, for backgrounds and
terrain, the callable that drew it) and the inputs the render read. A module
that makes many targets from data files names each target's file with a
`"data": [path]` key in `TARGETS` (as `townsfolk.py` does).
`python -m ambition_sprite2d_renderer.provenance backfill` records art that
was published before records existed, from `.cache/sheets` digests and the
generators' plans. `list --json` exports the registry with each target's
generator and outputs. The art inspector (`tools/asset_inspector` in the game
repository) reads both.

## Choosing an authoring family

Choose the method that best expresses the sprite:

- use a **single-file procedural target** for focused bespoke geometry;
- use a **multi-file target** for a large character with its own scene, parts,
  editor, or helper modules;
- use a **config-driven generator family** when many variants genuinely share a
  renderer and parameter schema;
- use a **rig/rig-document or SVG-part family** when articulated parts, reusable
  poses, IK, or editor-backed authoring are useful;
- extract a **shared family helper** when several related characters already
  repeat the same anatomy, pose, or composition concepts.

Do not move a character into a rig or another family merely to make the source
tree uniform. Family consolidation should preserve or improve the artistic
result and make the implementation easier to understand.

## Modal CLI

Run commands from the renderer checkout root. In an Ambition checkout that is
usually `tools/ambition_sprite2d_renderer/`. The preferred command surface is
the project entry point installed by `uv`; it makes the active project explicit
and avoids accidentally invoking a stale globally installed package.

If output unexpectedly lands in another checkout, verify the imported source:

```bash
uv run python -c 'import ambition_sprite2d_renderer as a; print(a.__file__)'
```

**Unified Target commands** (take an optional `<TARGET>` from `list`; no arg = bulk):

```bash
uv run ambition-sprite2d-renderer list                    # every registered target, grouped by category
uv run ambition-sprite2d-renderer canonical [<target>]    # one canonical, or the full gallery
uv run ambition-sprite2d-renderer sheet     [<target>]    # gameplay sheet only
uv run ambition-sprite2d-renderer portraits [<target>]    # native portrait product for supported characters
uv run ambition-sprite2d-renderer install   [<target>]    # install rendered products
uv run ambition-sprite2d-renderer publish   [<target>]    # gameplay sheet + portraits + install
uv run ambition-sprite2d-renderer gifs      [<target>]    # per-animation GIF previews
uv run ambition-sprite2d-renderer debug-hitboxes <target> # hitbox/hurtbox overlay strips
uv run ambition-sprite2d-renderer audit-poses <target>     # geometry-only rig pose diagnostics
```

`python -m ambition_sprite2d_renderer ...` is also supported by a complete
checkout, but the console entry point above is the recommended authoring loop.

A canonical request uses a dedicated target module when its name matches
the target. For a target in a shared module, give the module with
`--module`. Use `--look` to draw a declared review look.

```bash
uv run ambition-sprite2d-renderer canonical cactus_cat
uv run ambition-sprite2d-renderer canonical ninja_heavy_eye_band --module characters/ninja_heavy
uv run ambition-sprite2d-renderer canonical ninja_heavy --look iron_lotus
```

**Generator-pipeline commands** (take config paths or have unique semantics):

```bash
uv run ambition-sprite2d-renderer draw-all                 # render every config in configs/
uv run ambition-sprite2d-renderer draw-review              # render every config in configs/review/
uv run ambition-sprite2d-renderer draw-character <cfg>     # one config: canonical + spritesheet + YAML
uv run ambition-sprite2d-renderer draw-factions            # music-faction lineup review render
uv run ambition-sprite2d-renderer draw-runtime-npcs        # render+install the curated runtime-NPC subset
uv run ambition-sprite2d-renderer spritesheet <cfg> <out>  # one config's sheet to a specific path
uv run ambition-sprite2d-renderer single <source> <out>    # one frame from a config or rig document
uv run ambition-sprite2d-renderer regenerate-all           # draw-all + publish + draw-runtime-npcs
```

## Profiling regeneration

The renderer keeps optional `line_profiler` decorators in the expensive command,
sheet-building, packing, portrait, and representative generator-family paths.
They are inert when `line_profiler` is absent and when profiling is not enabled.

Compare authoring time and memory with profiling disabled:

```bash
scripts/profile_benchmarks.py --unprofiled --repeat 3 --target chlorine_elemental
```

The runner uses a temporary output directory for each run. The report gives
each elapsed time and, on systems that supply them, process CPU time and
peak RSS. The JSON report includes the median and range for each measurement.

Install the profiler once into the existing sprite-renderer environment:

```bash
cd tools/ambition_sprite2d_renderer
uv pip install --python .venv/bin/python line_profiler
cd ../..
```

Then profile a complete uncached regeneration with the ordinary script:

```bash
LINE_PROFILE=1 ./scripts/regen/sprites.sh --force
```

The shell orchestrator profiles only expensive sprite-renderer subprocesses;
helper probes and machine-readable commands run with profiling disabled. Normal
full regeneration batches explicit target rosters through `publish-many`, so
registry imports and YAML discovery are amortized across dozens of targets
instead of repeated for every character. Each expensive subprocess receives a
unique output prefix under:

```text
tools/ambition_sprite2d_renderer/.profiles/regen-<timestamp>-<pid>/
```

This avoids the modern decorator interface's default `profile_output.lprof`
being overwritten by the many Python processes involved in a full regeneration.
The regeneration wrapper also disables the profiler's very large stdout report
and duplicate timestamped text copy. By default each subprocess writes only its
compact `.lprof` file and prints explicit start/finish markers. Long roster
commands emit flushed per-character progress, so a profile file appearing only
at process exit is not mistaken for a hung renderer. Set
`AMBITION_LINE_PROFILE_TEXT=1` to additionally write one detailed `.txt` sidecar.

Inspect an individual report using the command printed at the end of the run:

```bash
tools/ambition_sprite2d_renderer/.venv/bin/python \
    -m line_profiler -rtmz path/to/report.lprof
```

For a faster first pass, isolate one target or skip atlas repacking:

```bash
LINE_PROFILE=1 ./scripts/regen/sprites.sh --target pipi_tau
AMBITION_ULTRAPACK=0 LINE_PROFILE=1 ./scripts/regen/sprites.sh --force
```

For SVG-rigged characters, independent part rotations are prepared concurrently
before the frame is composited in authoritative SVG z-order. The shared transform
cache defaults to 128 MiB and at most four rotation workers. Tune those authoring
resources without changing render semantics via:

```bash
AMBITION_SPRITE_TRANSFORM_CACHE_MB=256 ambition-sprite2d-renderer sheet noether
AMBITION_SPRITE_ROTATE_WORKERS=1 LINE_PROFILE=1 ambition-sprite2d-renderer sheet noether
```

`AMBITION_SPRITE_ROTATE_WORKERS=1` is useful for a strictly sequential diagnostic
profile; ordinary publication uses the bounded parallel transform path.

`run_developer_setup.sh` is not part of this loop. Use it for initial bootstrap
or when project dependencies, the selected Python version, submodules, or host
packages change; normal profiling and regeneration reuse the existing `.venv`.

Atlas packing (`authoring/packer.py`) trims each frame and places the frames,
tallest first, on shelves with a deterministic best-fit pass. It does not
search for a minimal page: that search repeated an NP-hard placement many
times per sheet and dominated profiled roster regeneration. Published pages
are still cropped to occupied extents and validated by a lossless
packed-pixel check. A shared atlas tier keeps its pack state in its bundle,
so the next publication patches the pages of a sheet whose pixels alone
changed and packs again only when a frame's trimmed size or the sheet set
changed (`publication.build_packs`, `ultrapack.pack_tier`).

The default packer does not read layout caches or run extra optimization
trials. For release preparation, see [offline atlas layout optimization](docs/authoring/atlas-layout-optimization.md).

**Pipeline commands** (their own semantics; see `--help` for flags):

```
python -m ambition_sprite2d_renderer ultrapack ...           # pool ALL targets into shared cropped
                                                             # atlas pages at one quality tier
                                                             # (locality via data/pack_plan.yaml)
python -m ambition_sprite2d_renderer ldtk-manifest --out <f> # LDtk visual manifest for
                                                             # ambition_ldtk_tools apply-manifest
```

`sheet` and `portraits` write their products to
`tools/ambition_sprite2d_renderer/generated/<target>/`. `install` copies every
declared product into `crates/ambition_actors/assets/sprites/`. `publish`
renders the gameplay sheet, renders portraits when supported, and installs the
complete bundle. `publish-many` performs the same operation for an explicit
list while loading the target registry once; regeneration uses it after its
per-target cache has selected the stale subset.

The bulk forms of `sheet` / `install` / `publish` are scoped to the tack-on
surface (characters/props/tiles/icons); main YAML configs and review NPCs
have their own bulk paths (`draw-all` / `draw-runtime-npcs`).

## Adding a new sprite

Run `python -m ambition_sprite2d_renderer list` to see what's
already registered before adding a new one.

The **canonical spec for the tack-on API** lives in the module
docstring of
[`ambition_sprite2d_renderer/registry/discovery.py`](ambition_sprite2d_renderer/registry/discovery.py).
That's the source of truth — this section is the practical walkthrough.

### 1. Pick a category

- **characters/** — anything controllable by a brain (state machine,
  RL agent, player input). Normal characters, bosses, tiny enemies.
- **props/** — items, weapons, gates, scene dressing, batched entity
  sheets.
- **tiles/** — LDtk tileset atlases (cells designed to repeat).
- **icons/** — UI ability/item icons.

A target can move between categories with a plain `git mv` — discovery
is path-agnostic beyond the category dir, and the relative-import
depth (`...authoring.sheet_build` etc.) is the same in every category. No
registration diff is involved.

### 2. Single-file target (most common)

Drop `targets/<category>/<name>.py`:

```python
"""Standalone generator for the my_new_enemy character."""
from __future__ import annotations
from pathlib import Path
from typing import List

from ...authoring.sheet_build import build_sheet

TARGET_NAME = "my_new_enemy"
# Optional — defaults to `{TARGET_NAME}_spritesheet.{png,yaml,ron}` plus
# `{TARGET_NAME}_actor.ron` (the actor-contract sidecar is auto-appended
# even to explicit lists), matching what `build_sheet` writes.
SHEET_FILES = [
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
]
ROWS = [("idle", 6, 120), ("walk", 8, 90), ("hurt", 4, 90), ("death", 8, 110)]


def _render_frame(anim, frame_idx, nframes):
    ...  # PIL rendering


def render(out_dir: str | Path, **opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_render_frame,
        out_dir=out_dir,
    )
    return [outputs["spritesheet"], outputs["yaml"], outputs["ron"],
            outputs["preview"], outputs["canonical"], outputs["canonical_transparent"]]
```

Every character module automatically receives a default portrait by freshly
invoking its canonical authoring path. A family or bespoke target may override
that fallback:

```python
def render_portraits(out_dir: str | Path, **opts) -> List[Path]:
    # Rerender from this target's native source, then write
    # my_new_enemy_portraits.png + my_new_enemy_portraits.ron.
    ...
```

The common helpers in `authoring/portrait.py` provide canonical and face-guide
framing plus manifest packing, but the hook may be entirely bespoke. It must not
read or enlarge the published gameplay sheet. Discovery declares canonical
portrait filenames for all character targets; multipart publishers may declare
additional files and an install subdirectory.

That's it. `list` will show it; `publish my_new_enemy` will write +
install it.

[`targets/characters/ghoul_skulker.py`](ambition_sprite2d_renderer/targets/characters/ghoul_skulker.py)
is a good copy-paste starting point for single-file characters.

### 3. Multi-file target (for big characters with helpers/configs)

If a target needs its own helper modules, part-config YAML files, or
part-editor scripts, ship it as a package directory:

```
targets/characters/my_boss/
  __init__.py            # exposes TARGET_NAME, SHEET_FILES, render(), install()
  sprite_generator.py
  part_editor.py
  my_boss_parts.yaml
  my_boss_scene.yaml
```

The `__init__.py` exposes the same tack-on API as a single-file
target. See
[`targets/characters/mockingbird_boss/__init__.py`](ambition_sprite2d_renderer/targets/characters/mockingbird_boss/__init__.py)
for the canonical example.

### 4. Multiple targets in one module

If one file naturally produces several related sheets (e.g. an entity
batch), expose a `TARGETS` dict instead of a single `render`:

```python
TARGETS = {
    "alpha": {"render": render_alpha, "sheet_files": [...]},
    "beta": {"render": render_beta},  # sheet_files defaults from the name
}
```

Each entry becomes its own registry key.

### Custom install (optional)

The default installer copies every declared gameplay and portrait product
from `generated/<name>/` into `crates/ambition_actors/assets/sprites/`. If your
target ships a subdirectory of part files (or otherwise needs non-flat gameplay
installation), expose `install(render_dir, dest_root) -> Iterable[Path]`. The
common target installer still adds declared portrait files afterward.

### Working with procedural and rigged characters

The registry command is the same for every character; what changes is the
authoring source that must be updated before `sheet` is run.

**Direct/procedural module target.** Edit the Python target (and any private
family helpers it owns), then render the target directly:

```bash
uv run ambition-sprite2d-renderer sheet weird_hermit
uv run ambition-sprite2d-renderer gifs weird_hermit
```

There is no rig rebuild step unless that particular target explicitly owns one.

**Canonical SVG + generated rig.** The SVG supplies part art and attachment
geometry, while the rig/builder supplies anatomy, natural pose, IK, and clips.
When the SVG changes, rebuild the generated rig *before* opening that rig in the
GUI; opening a `.rig.json` directly does not refresh it from its SVG. Patent
Clerk's normal edit/review loop is:

```bash
uv run python scripts/build_scientist_fighter_rigs.py build patent_clerk
uv run --extra gui python -m ambition_sprite2d_renderer.gui \
  ambition_sprite2d_renderer/targets/characters/rigged/patent_clerk/patent_clerk_side.rig.json
uv run ambition-sprite2d-renderer sheet patent_clerk
uv run ambition-sprite2d-renderer gifs patent_clerk
```

The source SVG may intentionally use a splayed/exploded pose so every part is
easy to see. That layout is art/geometry authoring, not the character's neutral
stance. Natural limb targets and bend direction belong to rig authoring.

Player Robot v3 is also SVG-rigged but has its own builder:

```bash
uv run python scripts/build_player_robot_v3_svg.py build
uv run --extra gui python -m ambition_sprite2d_renderer.gui \
  ambition_sprite2d_renderer/targets/characters/rigged/player_robot_v3/player_robot_v3.rig.json
uv run ambition-sprite2d-renderer sheet player_robot_v3
```

All the robot's views are layers of `player-robot-v3.svg`, each in its own cell
of a grid on the canvas: the side view, the pure side view (a torso and a pelvis
seen from the side; its other parts are clones of the side view's), the back
and the front. Each view has a rig (`player_robot_v3*.rig.json`), and the same
build writes them all at the scale of the side view. Each view layer has its own
pixel grid (`data-rig-pixel-origin`, in the layer's own coordinates), so a cell
moved on the canvas keeps the pixels of its art. After a change of the views,
write the SVG's managed rig block again:

```bash
uv run python -m ambition_sprite2d_renderer.devtools.svg_rig_tool install-catalog \
  ambition_sprite2d_renderer/data/characters/player_robot_v3_svg/player-robot-v3.svg \
  ambition_sprite2d_renderer/targets/characters/rigged/player_robot_v3/*.rig.json
```

The rows of `BACK_ROWS` (`player_robot_v3_back.py`: the ladder `climb`) are
drawn from the back view. These rows are IK rows: a clip gives where each hand
and each foot is. The robot has one ear cup, so a back row is not mirrored for
the other facing. The rows of `PURE_SIDE_ROWS` (`player_robot_v3_wall_climb.py`)
are drawn from the pure side view.

A rig's logical authoring frame and its published raster need not be identical.
Large rotations such as rolls should use rig-render overscan so parts are painted
outside the logical frame before publication crops or packs them. Padding a
finished frame is too late: pixels clipped during rig composition are already
lost. Keep the logical coordinates stable and add overscan at the rig render
seam when a motion envelope needs more room.

Generated products remain under `generated/<target>/`; they are review/build
artifacts and are not committed.

#### Fighter motion vocabulary and coverage

The long-term fighter animation vocabulary is recorded in
[`data/fighter_motion_vocabulary.yaml`](ambition_sprite2d_renderer/data/fighter_motion_vocabulary.yaml).
It preserves the full motion list even when current art does not justify every
left/right, grounded/aerial, hit-reaction, item, or results variation.

Each catalog entry has two useful levels:

- `future_slot` is the fine-grained eventual animation slot. This is where later
  art can split variants without renaming or losing the original requirement.
- `category` is the current-art coverage unit. A mature fighter should cover
  every category whose `scope` applies to that fighter, but several future
  variants may intentionally share that one row today.

`fighter_core` applies to a full fighter. `generic_item` applies when the
character participates in the dynamic held-item system. Specialized item and
status scopes are capability-gated rather than mandatory for every character.
Ambition-specific additions such as `idle_look_up` and `crouch_walk` live in the
catalog's `ambition_extensions` section rather than silently changing the
supplied source list.

The current full-fighter profiles live beside their character authoring:

- [`patent_clerk_motion.py`](ambition_sprite2d_renderer/targets/characters/patent_clerk_motion.py)
- [`player_robot_v3_motion.py`](ambition_sprite2d_renderer/targets/characters/player_robot_v3_motion.py)
- [`carl_stargan_motion.py`](ambition_sprite2d_renderer/targets/characters/carl_stargan_motion.py)
- [`pca_motion.py`](ambition_sprite2d_renderer/targets/characters/pca_motion.py)

The generated scientist fighters import their row declaration directly in
`scripts/build_scientist_fighter_rigs.py`, so Carl Stargan and Patent Clerk use
the same row authority for rig generation and sheet publication. For Carl:

```bash
uv run python scripts/build_scientist_fighter_rigs.py build carl_stargan
uv run ambition-sprite2d-renderer sheet carl_stargan
```

Player Robot v3 uses its dedicated builder. PCA uses the joints and part
bindings in `PCA-multiview.svg`. Edit authored clips in `PCA-motion.json`.
Use `channel_overrides` to change a channel that the combat program supplies.
The target prepares the rig from these sources. To write a rig for review,
run the first command below.

```bash
uv run python -m ambition_sprite2d_renderer.targets.characters.pca_authoring build
uv run ambition-sprite2d-renderer sheet perfect_cellular_automaton
```

Character-specific special mappings stay visual. Robot v3 resolves neutral to
shoot, side to blink, up to boot-thruster hover, and down to charge. Carl uses
pale-blue-dot, cosmic-calendar, cosmic-drift recovery, and
billions-and-billions, with starstuff as his Final Smash. PCA keeps its existing
shoot / special / fly / charge vocabulary, with a dedicated Final Smash row.
Gameplay damage, knockback, cancels, and move semantics remain game-side.
Coverage is checked with:

```bash
uv run python -m pytest tests/test_fighter_motion_vocabulary.py -q
```

This coverage file is deliberately an authoring contract, not gameplay move
data. Damage, knockback, cancels, charge rules, and move-to-clip binding belong
to the game-side character/moveset definition; the sprite repository owns the
visual motion rows those moves can request.

#### Rig pose auditing

Full fighters now have enough animation rows that visual review alone is a poor
first line of defense. Run the geometry-only pose auditor before reviewing the
full spritesheet:

```bash
uv run ambition-sprite2d-renderer audit-poses carl_stargan
uv run ambition-sprite2d-renderer sheet carl_stargan
```

`audit-poses` loads the `.rig.json` directly and evaluates the same FK/IK solve
used by publication. The core audit does **not** rasterize SVG art, so it works
on machines without `resvg_py` and is suitable for agent/CI inspection. It
checks, among other things:

- elbow and knee IK branch consistency;
- natural/recovery forearms that point away from the explicitly authored
  natural arm pose;
- nearly straight elbows and overreaching hand trajectories;
- hand orientation drifting far away from its normal forearm relationship;
- large wrist/forearm discontinuities between adjacent animation frames;
- planted-foot movement in poses expected to hold still; and
- bones leaving the logical rig frame, which is a cue to verify render
  overscan rather than post-render padding.

For canonical SVG paper dolls, `features.source_pose_role =
"geometry-layout-only"` means `natural_pose.arms` is required anatomy authority.
The exploded SVG itself must not silently decide how a neutral elbow bends or
which way a resting forearm points.

When native `resvg_py` is unavailable, SVG-backed character rendering also has a
**CairoSVG review fallback**. It emits a loud `RuntimeWarning` and records
`cairosvg` provenance when it has to rebuild a scientist rig. Use that path for
authoring/visual inspection only: CairoSVG can shift antialiasing and derived
part bounds slightly, so native resvg remains the publication/canonical backend
and will replace a fallback-built rig when it is available again.

The default output directory is:

```text
generated/<target>/diagnostics/pose_audit/
```

It contains:

- `pose_audit.json` — machine-readable per-frame metrics and findings;
- `pose_skeletons.png` — every sampled animation frame as a compact skeleton
  contact sheet;
- `pose_flagged_skeletons.png` — only animations/frames with findings;
- `pose_flagged_detail.png` — larger annotated tiles for the highest-priority
  suspicious frames; and
- `pose_flagged_art.png` when `resvg_py` is available, with the solved skeleton
  overlaid on the rasterized rig art.

The command reports findings but exits successfully by default. CI or strict
authoring checks can opt into a gate:

```bash
uv run ambition-sprite2d-renderer audit-poses carl_stargan --fail-on error
uv run ambition-sprite2d-renderer audit-poses carl_stargan --fail-on warning
```

Use `--no-art` when only deterministic geometry products are desired.

### Helpers and authoring families

- **Generic drawing + spritesheet building** — lives under
  [`authoring/`](ambition_sprite2d_renderer/authoring/):
  [`sheet_build.py`](ambition_sprite2d_renderer/authoring/sheet_build.py)
  (`build_sheet` + math + draw primitives) and
  [`common_draw.py`](ambition_sprite2d_renderer/authoring/common_draw.py)
  (generator-helper drawing primitives). The RON emitter and core
  draw/measure primitives live in
  [`core/`](ambition_sprite2d_renderer/core/). Use these from any target.
- **Character-family helpers** shared by several related characters live
  under `targets/characters/` with a leading underscore so discovery skips
  them. A family helper may be procedural, rigged, part-based, or hybrid. See
  [`targets/characters/_pirate_common.py`](ambition_sprite2d_renderer/targets/characters/_pirate_common.py)
  for a pirate-specific parametric rig; it is an example of a useful family,
  not a base class all characters should adopt.
- **Rig and rig-document helpers** are available for sprites that benefit from
  articulated parts or editor-backed posing. Their use is optional.

### Config-driven generator target instead of a module target

Use the YAML-driven generator surface when a character naturally belongs to a
family with a reusable renderer and parameter schema:

1. Drop a generator class under `targets/characters/<name>_side.py`
   (subclass `CharacterGenerator` from `authoring/generator.py`;
   implement `build_spec` + `render_frame`).
2. Register an instance in the `GENERATORS` dict in
   [`registry/character_generators.py`](ambition_sprite2d_renderer/registry/character_generators.py).
3. Add `configs/<name>.yaml` (or a review config under
   `configs/review/`) describing the render parameters.
4. Add the file's stem to
   [`GENERATOR_MODULE_STEMS`](ambition_sprite2d_renderer/registry/discovery.py)
   in `registry/discovery.py` so discovery skips it.

[`targets/characters/robot_side.py`](ambition_sprite2d_renderer/targets/characters/robot_side.py)
+ [`configs/robot.yaml`](ambition_sprite2d_renderer/configs/robot.yaml) is a
canonical config-driven generator example. It is not a mandate to convert
bespoke module targets into parameterized humanoid variants.

Config-driven characters automatically receive a native default portrait. A
job may refine the cross-family face guide and declare named still or animated
clips without changing its generator:

```yaml
visual:
  default_pose: idle
  portrait:
    face_guide:
      center: [64, 27]
      size: [24, 29]
      source_size: [128, 128]
  portraits:
    default:
      animation: idle
      frame: 1
    speaking:
      animation: talk
      frames: [0, 1, 2, 3, 4, 5]
      duration_ms: 105
      looping: true
    focused:
      animation: interact
      frame: 4
```

The guide uses logical source-canvas coordinates. It is equally valid for a
procedural, part-based, or rigged generator and does not prescribe how the
character is posed.

## Generated hands (`handgen`)

Hands at the Dealer's Hand's level of detail, from one 3D model. A
`HandSpec` (skeleton and proportions; `SPECS` default/slender/broad/stubby,
`.scaled()`, `.mirrored()` for a left hand) is posed by a `HandPose`
(per-finger curls, thumb opposition, spread, hook, wrist bend; `POSES` and `blend`), seen
by a `Camera` (wrist on screen, finger direction, `roll` 0 palm to 180
back, pitch) and drawn by `draw_hand` in a `HandStyle` (`STYLES` skin,
spectral, glove). The model places, the 2D parts draw: one ink outline round
the silhouette, soft seams where parts overlap, faint joints, and the
pad or nail side of each phalanx chosen by the model. `HandDrawing.landmarks`
(joints, tips, `grip`, `forearm`) are for hanging things on; a stub of forearm dissolves behind the heel (`wrist=` "fade", "cut", or "none" for a caller with its own cuff); `between=` draws a held
item over the palm and under the closing fingers (with `held_at=`, in its
turn by depth). `solve` poses by contact: `grip(spec, radius)` closes every
digit on a rod and returns it, `pinch(spec, finger)` meets the thumb's tip
and a finger's, `close_until_contact`/`rest_tip_on`/`touch` are the parts.
A style may grow CLAWS (`HandStyle.claw`) and ink its parts boldly
(`seam_width`). For a character with its own cartoon look, let the model
only PLACE: `digits`, `landmarks` and `paint_order` (the model's far-to-near
order of phalanges, palm and held item) are what its own 2D parts are drawn
from (Wolfenstein's hands: `targets/characters/wolfenstein.py`).

```bash
uv run python -m ambition_sprite2d_renderer.handgen model --out OUT/model.png    # the bare model's turnaround
uv run python -m ambition_sprite2d_renderer.handgen poses --style spectral --out OUT/poses.png
uv run python -m ambition_sprite2d_renderer.handgen solved --out OUT/solved.png   # grips and pinches
```

## Character specs and review casts

`CharacterJob` accepts optional `name`, `output_name`, and `spec` fields.
The `toon` target uses those `spec` overrides to author silhouette-first
characters without inventing a brand new renderer per NPC. Review presets can
be intentionally trope-heavy. (The General, `absurd_general`, was one of them
until 2026-10-13; he is an SVG rig of his own now.) Example:

```yaml
target: toon
name: Merchant Prototype
output_name: merchant_prototype
archetype: merchant_prototype
spec:
  torso_w: 31.5
  leg_upper: 10.5
```

The curated review pass lives in `ambition_sprite2d_renderer/configs/review/`
and is meant to answer the question, “do these feel like different characters?”
Use `draw-review` to regenerate the current cast along with a canonical contact
sheet. The `raid_enforcer` preset is a fictional raid-enforcer enemy pass: severe
cap, charcoal tunic, red armband with an invented black sigil, collar skull
tabs, and a long rifle so it reads as a distinct villain rather than a variant
of the General.

## Generated characters (`chargen`)

The character generator makes many distinct humanoid townsfolk from simple
parts, for minor background characters. A small record, the **spec**, is drawn
in five views (front, front 3/4, side, back 3/4, back; a left view is the
mirror of its right twin) from ONE 3D description, so the views agree. The
output is a multiview SVG in the `humanoid_svg_rig` contract (the one Oiler
uses) and one `.rig.json` per view, so a generated character is posed, audited
and published by the same tools as the hand-made cast.

```bash
uv run ambition-sprite2d-renderer chargen cast --count 24 --seed 7 --out OUT --turnaround 3
uv run ambition-sprite2d-renderer chargen new --base slim_male --seed 3 -o baker.json   # then edit it
uv run ambition-sprite2d-renderer chargen show baker.json --out OUT    # SVG + turnaround
uv run ambition-sprite2d-renderer chargen rig baker.json --out OUT     # + rigs + posed rows
uv run ambition-sprite2d-renderer chargen sheet baker.json --out OUT   # + the gameplay sprite sheet
uv run ambition-sprite2d-renderer chargen faces baker.json --out OUT   # the expression sheet
uv run ambition-sprite2d-renderer chargen wardrobe baker.json --out OUT  # the wardrobe swaps
uv run ambition-sprite2d-renderer chargen species --out OUT            # a head of every species
uv run ambition-sprite2d-renderer chargen bases                        # the bases and their ranges
```

**The spec** (`chargen/spec.py`, schema `ambition-chargen-v1`) is JSON or
YAML: `name`, `base`, `seed`, and the sections `body` (height in cm, head
size, shoulders, chest, waist, hips, belly, bust, legs, arms, neck, limb
thickness, age), `face` (eye shape, size and spacing; brows; nose; mouth;
lips; jaw and chin; ears), `hair` (style, facial hair, volume, length),
`palette` (skin, hair and eye colours) and `outfit` (top, sleeves, neckline,
outer garment and its length, trousers or skirt, shoes or boots, hat,
accessories, colours, and `wardrobe` alternates) and `head` (species, muzzle
length, ear kind). `BOUNDS` and the choice lists are the hard limits;
`validate()` names every break. A file may leave fields out: they are drawn
from its `base` and `seed`, and a field it gives changes only that field.
The same spec always gives byte-identical SVG.

The smooth human face construction adds six independent identity controls:
`face.head_width`, `face.facial_length` (eye-to-mouth proportions),
`face.forehead_slope`, `face.cheekbones`, `face.orbit_depth`, and
`face.chin_projection`. Width, length and depth use 1 as neutral; the signed
forehead, cheekbone and chin values use 0. All six are drawn from the seed
without changing earlier draws. A partial spec may override any of them, and
all six values are serialized so explicit neutral values survive save/load.
They change the same projected head surface in all five views; the crown,
chin height and skeletal joints do not move. Classic and anatomical face
constructions and nonhuman species ignore the six controls.

Set `head.species` to `kangaroo` to use this head on a humanoid body. For a
wallaroo, set `head.muzzle` to `0.76`, `head.skull` to `1.20`, and
`head.ear_length` to `0.76`. Set `head.cheek_stripe` to `0` and use a dark
gray coat with `palette.skin: "#5f5450"`.

**Bases** are a build (slim, average, broad, heavy) in each sex, named
symmetrically (`slim_female`, `slim_male`). A base gives the range each body
number is drawn from and the odds of each hair and facial-hair style. To add a
base, add its build to `BUILDS` and its ranges to `_ranges` in `spec.py`.

**Families** (`chargen/family.py`, `spec.family`) are the looks a spec is
drawn in. A family is a proportion profile (`Proportions`: hip height, neck,
head width, shoulders, limb radii, fist, shoes), a face profile (`FaceStyle`:
eye size and opening, iris or dot pupil, brow weight, nose) and a drawing
style (`svgout.Style`: ink, outline weight, inner line weight, shade tint and
band, light rim), made active while a view is drawn (`svgout.using`). The
seed draws the same body numbers in every family; the family changes how they
become a drawing. `standard` (the default, not written to a record) is the
house look and draws byte-identical SVG to the generator before families.
`crew` is the look of the cryptography crew (`crypto_crew.py`), measured from
their sheets: a shorter leg, a longer neck, a wide round head with a large
nose, a narrow body, thick limbs, large fists, heavy shoes, a heavy violet
outline, a cool shade and a light rim. The Iron Bastion garrison
(`data/townsfolk/tower_*.chargen.yaml`) is drawn in it. To add a family, add
one row to `FAMILIES`; do not fork a drawing module. `chargen new --family`,
`chargen cast --family`; `chargen bases` lists the families.

**Overlays** (`chargen/overlay.py`, `spec.overlay`) are hand-drawn art on
the parts of one character: the 3D figure places, the 2D art draws. A spec
names a file in `data/overlays/<name>.overlay.svg`: one cell per view key
(`data-view`), and in a cell one group per rig part
(`data-overlay-part`). A group either replaces the part's drawing or draws
over it as a new part on the same bone (`data-overlay-mode`). Its paths are
in SVG units with an anchor joint of the view at (0, 0)
(`data-overlay-anchor`: `neck` is the head's pivot, `waist` the torso's, a
`*_grip` a hand's, a `*_hip` a coat skirt's). The art follows two measures
of the figure (`data-overlay-scale`; the file's `data-overlay-ref` holds the
measures of the figure it was drawn on), so it grows with a taller character
or a longer trunk. A group's own `transform` only places it over the
generated SVG in an editor. A left view is the mirror of its right twin. A
spec without an overlay does not write the field; the studio switches it
(`overlay`). Nicholas Tezla (`data/townsfolk/science_nikobolt.chargen.yaml`)
is drawn this way.

**How a character is drawn.** `body.py` turns a spec into 3D joints and
*lofts*: bodies of horizontal rings (torso, neck, head with the face's relief
as radial bumps). `geometry.py` projects them: a loft's silhouette is the
visible arc of each ring, and a *coverage margin* `m(alpha, y)` (positive
where covered) cuts a region out of a surface — the hairline, a V-neck, an
open coat, a beard — so a garment or a hairstyle is the same region in every
view. Limbs are tubes (a crease at the joint, not a full outline), a person's
hands are the hand generator's model (below), shoes convex hulls of 3D points. `draw.py` paints each view as rig
parts (`data-rig-part`/`-bone`/`-z`/`-feature`; the paint order depends on the
view). Every view is drawn at one scale (`PX_PER_CM`), so a tall character is
a tall sprite.

**The rig is derived from the spec**, not read back off the drawing: `rig.py`
hands the figure's projected joints and the parts to
`humanoid_svg_rig.humanoid_document_from_geometry` (the same binder Oiler's
markers feed), so bones, pivots and sockets are exact for any proportions.
Each hand is drawn on a `near_grip`/`far_grip` bone whose pivot is the centre
of the fist: the item socket. The fist is drawn so an item held in it runs
forward and 24° up on screen in every view (`draw.ITEM_REST_ANGLE`, the
runtime's `ITEM_REST_ANGLE`), so a held item seats in the hand without a
per-character offset.

**Hands** (`chargen/hand.py`) are `handgen`'s skeleton (the Dealer's hand)
placed in the figure's hand frame and painted as SVG: one outline round the
whole hand, a thin seam where a finger crosses the palm, and a wrist stub
that starts at the wrist with the forearm's own width and direction, is
inked along its sides only (no line across the wrist), and never reaches back
over a cuff. At sprite size a finger is two or three pixels: the model buys
the silhouette (knuckles, a thumb, a heel flaring out of the wrist) and the
right order of fingers and palm in every view. A person's hand has two
parts: `<depth>_hand` (the loose fist that holds items, channel
`<depth>_hand_vis`, shown by default) and `<depth>_hand_open` (an open hand
turned palm to the camera, `<depth>_hand_open_vis`). A pose asks for an open
hand with `open_right`/`open_left` (0 a fist, 1 open; the solver writes both
channels, so a blend never hides both); `wave`, `talk`, `shrug`, `pet`,
`cry`, `scared`, `interact` and `entrance` use it. An animal keeps its own
paws (`draw.modeled_hands`).

**Motion** (`motion.py`, `pose3d.py`) is posed once, in 3D, for every view: a
`Pose` places the root, spins and leans the body, and puts each hand and foot
somewhere around its shoulder or hip (with an elbow/knee pole and a wrist
bend); `ViewSolver` projects it into one view's IK channels. A reach toward
the camera is drawn swung off the view axis (an animator's cheat), an elbow
changes sides only where that is cheap, and a fast swing is sampled with more
frames, so no clip pops. `build_library` holds the clip union of the cast and
more (locomotion, air, wall/ledge/ladder, swim, defence, strikes, aerials,
specials, grabs and throws, reactions, status, items, social and emotes,
talk per emotion); each clip names the view the sheet draws it from (a
ladder from behind, a chat at three-quarters). Use `pose_audit` and native
frame previews to check the views a clip publishes. Review the other views
before changing its turn policy.

For shared pose work, see [platformer locomotion](docs/authoring/chargen_locomotion.md),
[action poses and review](docs/authoring/chargen_action_poses.md),
and [weapon poses and attachment review](docs/authoring/chargen_weapon_poses.md).
`scripts/review_chargen_moves.py` renders selected rows with their normal rig
and can compare a saved motion module at the published frame cadence. This
review does not generate or publish the full cast.
Optional weapon variants can be added to a resident with `game.extra_rows`
without enlarging the normal row profiles. For Alice's native range-pole
attacks, see [Alice fighter poses](docs/authoring/alice_fighter_poses.md) and
`scripts/review_alice_fighter.py`. Named contact cues select her pole geometry
independently of trail strength. Hash Collision retains its two authored
catch rectangles and selects native geometry only for the launcher. Review
the actual published part interpolation when changing pole-bound effects.

**Held items.** The runtime puts an item's grip on the hand part's pivot
(the `near_grip` bone) and holds it ACROSS the fist: forward and 24° up with
the arm hanging, turning with the hand. A grip class (`motion.GRIPS`:
`blade`, `two_handed`, `gun`, `staff`, `shield`, `tool`, `carried`,
`thrown`) poses the `item_*` clips its own way: each item key names where
the item points (`Kit.hand(..., item=DEG)`) and the solver turns the wrist
so it points there in each view (within `WRIST_LIMIT`); `two_handed` closes
the far fist on the item's solved line. Publish with `grip=` (a townsfolk spec's
`game.grip`). `sheets.held_items_sheet`/`grips_sheet` draw the game's own
item art (`held_item_art.ron`) on the fist through the clips, as the game
places it. A sheet's rows are `sheets.TOWNSFOLK_ROWS` by default, or
`PUBLISH_ROWS` (moving, fighting, holding items; a townsfolk spec's
`game.rows: full`).

**Faces** (`face.py`): an `Expression` (brows, lids, squint, gaze, pupils,
smile, open, width, roundness, skew, teeth) per emotion (`neutral`, `happy`,
`angry`, `afraid`, `sad`, `surprised`, `smug`, `pained`, `determined`) and
look (`look_left`…). Each face's eyes, brows and each talking mouth (visemes
`rest`, `a`, `e`, `o`, `m`) are rig parts behind opacity channels
(`face_channels(face, viseme)`); a clip key names its face and viseme.
`face_blink` is an overlay part for the engine's blink (an effect of the
body, not a sheet row).

**Species heads** (`species.py`, `head.species`: `human`, `horse`, `dog`,
`cat`, `bird`, `pigeon`, `sea_lion`, `alligator`, `finch`) are fresh anthropomorphic heads on the same humanoid body,
each a head model (rows, relief, face layout, ears, mane/tuft/crest or none). They
wear every hat, take every expression and pose like any other spec. Never
trace or adapt an existing animal sprite for one. A species head says where
its neck goes into it (`HeadModel.neck_f`): the neck's top ring is fitted
inside the head there, the head turns about that point (less far than a
human's, `pose3d.SPECIES_HEAD_TURN`), and the neck's upper part
(`neck_upper`, and a horse's mane) is carried by the head over the neck the
body carries. Every rig declares that join to `pose_audit` (`continuity`:
`head_on_neck`, `neck_under_head`), so a head that floats or a neck that
opens is an audit error.

The `finch` head is round and full-cheeked on a short neck, with a short,
deep, conical seed-cracker's beak (`head.beak_depth`, the trait Darwin's
finches differ most in), dark bead eyes, no crest and no ears. Its plumage
may have a dark cap over the crown (`head.cap`, a goldfinch's) and a red
face round the beak (`head.face_patch`, a goldfinch's or a house finch's).

The `alligator` head is LOW and FLAT, not a dinosaur's tall skull: the
snout is most of its length, broad, ending in a bulbous U (not a crocodile's
V), with a nostril knob on top of the tip. The top is a nearly flat line back
to a thick neck; the eye bumps (drawn domes, `headdraw._dome`) rise above it
with the eyes high at the back, under a heavy lid. The jaw line is scalloped
and curls up behind the eye (the smile), with a row of white teeth on a dark
gum line that reads at game scale; it opens on a hinge at the back. Square
scute plates run down the back of the head and the neck, sparse raised
scales sit on the snout, and the hands have claws. The lower jaw and throat
are pale (`HeadModel.muzzle_alpha`, `throat`). Hair and hats sit on the back
of the head, not the snout (`HeadModel.skull_keys`). Coats are dark olive to
black, and albino (`species.ALBINO`, with pink-red eyes and pink nostrils
and mouth); on a white hide, face paint adds only the red.

**The geisha wardrobe** is in the same vocabulary: `outer: kimono` (ankle
long, wrapped left over right, the collar over a white under-collar and
pulled down at the nape, wide sleeves whose pouch hangs from the upper arm;
`outer_color`, `trim_color` for the collar, lining and hem, `motif`:
`none`/`blossom`/`dot`), the accessory `obi` (`obi_color`, `obi_knot`:
`taiko`/`bow`), `hair.style: nihongami` (a wig-like shimada that sits on any
head, with `hair.ornaments` kanzashi, 0..6, in `hair.ornament_color`),
`face.makeup: geisha` (white face paint, red lips and eye corners; on an
animal a pale face and red on the front of the jaw line) and
`shoes: geta` (tabi on wooden sandals with two teeth and a thong strap,
`geta_height` cm). Geta raise the whole figure (`Figure.sole_y`): every
height is measured from the soles, planted feet stay on the ground, and a
pose on the ground (`Kit.pose(ground=True)`) is lowered by the geta. So geta
and other footwear cannot be wardrobe alternates of each other.

**Silhouette options** (2026-11-25): `outfit.shoe_style: chunky` (a heavy
work boot or shoe: a thick welted sole, a broad toe, a wide boot shaft under
a turned cuff), `outfit.fit: baggy` (wide trousers gathered in a round fold
where the boot or the ankle takes them in), `outfit.gloves`
(`none`/`full`/`fingerless`, in `glove_color`, "" the shoes' leather; a
glove's cuff is inked over the wrist) and `outfit.outer_flare` (0..1: how
far a long coat's skirt swings out at its hem). Like the geisha fields they
are written only when not at their default. Fia (`targets/characters/fia.py`)
wears all four. The kimono's
wrap and the kanzashi are not symmetric; a left view (a mirror) shows them
the other way. These fields are written to a record only when they are not
at their default, so older records and their SVGs do not change. The
resident `data/townsfolk/village_nagisa.chargen.yaml` (the game's
`npc_village_nagisa`, Nagisa the Gatekeeper) puts them on the alligator head.

**Components** (`wear.py`): legwear, top, outer layer, footwear, hair, hat
and accessories are separate parts tagged `slot:kind` (`data-rig-feature`),
layered by slot (`wear.LAYER`); a skirt or coat tail is split per leg so it
moves with the thigh. `outfit.wardrobe` lists alternates ("hat:top_hat",
"outer:coat") drawn into the same rig, hidden; a document's `features` turns
any of them on (`rigdoc.part_visible`). A sheet may name any library clip as a row, and the
composed `turnaround` and `turn_away` turns (through the front and through
the back).

Review sheets: `chargen faces SPEC`, `chargen wardrobe SPEC`, `chargen
species`, and `posed_sheet` for clip strips.

**Smooth human hairstyles** (`chargen/hairdesign.py`): the existing style,
volume and length controls now select shaped crown masses and cut boundaries,
with lock and curl regions painted on the same surface. Short, swept, pixie,
center-parted, curly, afro, bob, long, gathered, buzz and balding cuts retain
the existing hair features and head bone. The bob and long styles put the far
curtain behind the head in three-quarter views; a replacement of the hair
part removes its procedural far curtain too. Handed swept and pixie cuts
request true mirrored-figure rows through `rig.one_sided`. Classic and
anatomical faces, nonhuman heads and the nihongami retain their former art.

**To add a part** (a hairstyle, a hat, a garment): add its name to the choice
list in `spec.py` (and to the odds in `_draw` if generation should pick it),
then draw it in `draw.py` from the figure's lofts — a hairstyle is a hairline
in `_HAIRLINES` (`headdraw.py`) plus, for hanging hair, a loft in
`hair_parts`; a garment (`wear.py`) is a shell of a loft (`loft.shell(t)`)
with a coverage margin; a worn thing is 3D points through `ctx.p`. Tag it with
its `slot:kind` feature. Draw it in 3D, never per view. No drop shadows. To
add a clip, add it to `build_library` from the `Kit` builders and run the
chargen tests (the audit must stay clean in every view).

## Conventions

- Generated outputs live under `generated/` and are gitignored.
- Targets must be deterministic for a given input (same code → same bytes).
- The publishing contract is shared; the internal authoring representation is
  not. Do not require rigs, bones, or a universal pose model from every target.
- Runtime assets are written only by explicit `install` / `publish` /
  `regenerate-all` / `draw-runtime-npcs` (or `draw-all` with an explicit
  `--out-dir` for generator targets).
- Do not commit `.png`, `.yaml`, etc., from `generated/`.

See [`docs/design.md`](docs/design.md) for the architecture rationale
and [`docs/ENTITY_TODOS.md`](docs/ENTITY_TODOS.md) for outstanding
entity-sprite work.

### Hand-drawn women, rigged by program: the Medic and the Actor

Two characters are drawn by a person in Inkscape and rigged by a program. The
file under `assets/` is the ART; the file under `data/characters/<name>/` is that
art with a bone catalog and a marker layer built onto it, and `rigbuild` is the
second half. Their art already carries the whole static rig -- one part group per
rigid piece declaring its `data-rig-part` / `data-rig-bone` / `data-rig-z`, plus
a `rig-joints` layer of measured joints -- so
[`annotated_side_rig`](ambition_sprite2d_renderer/rigbuild/annotated_side_rig.py)
derives only what a drawing cannot state: the pelvis' own pivot, the ground
point, and the scale that puts a millimetre drawing into the shared library's
671-unit standing height.

```bash
uv run python -m ambition_sprite2d_renderer.rigbuild.build_medic
uv run python -m ambition_sprite2d_renderer.rigbuild.build_performer
uv run python -m ambition_sprite2d_renderer.devtools.svg_rig_tool validate \
    ambition_sprite2d_renderer/data/characters/medic/medic.svg
uv run python scripts/check_character_reads.py medic performer
uv run ambition-sprite2d-renderer sheet medic
```

⛔ **NEAR AND FAR COME FROM PAINT ORDER, NOT FROM THE LAYER NAME.** Both women
face east, so what paints BEHIND the torso is her left and reads far. The art
arrived with four limbs labelled the other way round, and the ids are now made to
agree with the stack rather than with the labels.

⛔⛔ **A DEPTH TINT MUST NOT BE ALPHA.** Group `opacity` reads as "one shade back"
only because art is reviewed on white; in the published rig every part is
rasterized to its OWN transparent raster, so a 0.88 far arm is not paler, it is
SEE-THROUGH and the stage shows through it. The Performer's far-side tint is baked
into opaque fills and strokes.

#### What a pose file cannot tell you

[`scripts/check_character_reads.py`](scripts/check_character_reads.py) measures
three things on the published pixels, because none of them are facts about the
angles that produced them:

- **a limb may not show only its TIP**, far from its own joint. The Medic's shirt
  is black and her arms are not, so with the far shoulder tucked behind the trunk
  her forearm emerges past the shirt's edge and publishes as a fist growing out
  of her hip -- while the silhouette stays one connected component, the limb stays
  adjacent to the trunk, and the upper arm's pixels stay present. The measured
  bound on her rig is `far_arm_u <= 95`: 54px of shoulder at the drawn rest
  angle, 28 at 90, 13 from 100 up;
- **a grounded row's lowest foot belongs on the floor.** Above it is an authored
  lift and is reported, not failed; below it is always wrong;
- **the silhouette is one piece.**

⭐ **The bar is each drawing's own.** The Medic shows 54px of shoulder at rest and
the Actor 12, because a cardigan panel hangs in front of hers -- one threshold
would either pass every broken frame of the Medic's or condemn the Actor as she
was drawn. The rest pose sets the bar per character, and what separates an
orphaned limb from an honest one is whether the MIDDLE segment is on screen: the
Actor's rear leg starts 15px from its hip in a lunge and reads perfectly, because
a whole shin and boot come out from under the coat hem.

#### Stage machinery, and a gun

Three authored effects are not swings. `swing_effects` grew them because the
reviewer and the PUBLISHER have to call the same code or the sheet ships without
them, and because none of them can be expressed as a ribbon:

| effect | who | what it draws |
|---|---|---|
| `trapdoor` | Actor, down special | a hole in the boards under her, opening, with dust |
| `wire` | Actor, up special | a flyline from her harness point straight up out of frame |
| `mend` | Medic, down special | soft rings rising off the hand that is working |

⭐ **`mend` is the only one that goes UP and does not reach.** Everything else
here travels outward because it is going to hurt somebody; a heal has to read as
the opposite, so its rings stay inside her own silhouette and fade at the top
rather than opening into a cone.

⛔ **None of the three publishes a hit volume.** A hole in the floor, a wire and
a dressing hurt nobody, so their specs carry no `hitbox.active` at all and name
their live frames on the effect's own style block instead — which is also how the
Medic's ADRENALINE avoids shipping an attack box for a move that only costs her.

⛔ **`base == tip` is a null axis and draws nothing.** `near_arm_l` ENDS at the
wrist, which is exactly where `near_arm_hand` starts, so a strike authored
wrist-to-wrist measured zero length, `from_bones` returned `None` for every frame,
and the effect was silent with no error anywhere.

The Officer's side special is the fourth: he draws. The holster rides his
`pelvis` and is drawn in every frame he has; the pistol rides his near hand as an
alternate at zero opacity, and `shoot` is the only row that raises it.

⛔⛔ **`build_catalog` used to DROP `data-rig-opacity`.** The channel never reached
the catalog, `motion_ir` read none, and every alternate drew unconditionally — so
the shipped Officer published with a spare fist beside his hip and a second torso
beside his head, in all 136 rows, at nearly twice his real width. His alternates
were also drawn BESIDE him in an exploded authoring layout and had to be placed
onto the body; a trunk in a swap set is fitted to the trunk's box (his hand-drawn
back is 87% as wide, and centred alone it left the shoulders a hairline short of
the sleeves) and lengthened to tuck behind the pelvis, while a hand in one is only
centred — fitted, a drawn fist becomes a mitt.

⛔ **A discharge leaves the MUZZLE, and `from_part` cannot find it.** A service
pistol is a slide with a grip at ninety degrees: nearly as wide as it is long, so
the principal axis of its silhouette comes out on the diagonal and the shot
published forty degrees off the barrel. A strike spec now takes `extend`, which
pushes the far end past the bone along the same line — the right answer for a
held prop whose bore is drawn along its own bone. And the round leaves BEFORE the
recoil: authored with the muzzle already rising, the cone follows the barrel into
the sky.

#### Their movesets

Both fork the polygon reference libraries rather than sharing them, and both
publish through
[`_authored_swing_fighter`](ambition_sprite2d_renderer/targets/characters/_authored_swing_fighter.py),
which is the Officer's pipeline written down once: overscan for the poses, the
further overscan the EFFECTS need, the effect composited per CLIP because a
whoosh is not a frame-local fact, and the hit volume built from the same spec
that drew it.

| | Medic (`medic_triage_v1`) | Performer (`performer_stage_v1`) |
|---|---|---|
| forked from | `fighting_brawler_v1` | `fighting_polygon_v1` |
| identity | field paramedic; push, lift, carry | performer; every gesture held |
| hands | open palms, never a fist | one long line at a time |
| light | cold white-cyan: a trace, then a discharge | warm amber stage light, lagging the gesture |
| signature | ADRENALINE / TOURNIQUET / FIELD DRESSING / RESCUE LIFT | MONOLOGUE / THE LINE / THE TRAP / CURTAIN CALL |
| forward smash | the defibrillator, both palms on one line | THE DUEL SCENE: a lunge with a blade of light |
| the pair | one special SPENDS her margin, the other kneels and repays it | down is a trap door, up is a flyline: the stage moves her |

⭐ **The Performer has no sword part and is not getting one.** Her reach is the
swing's own axis extended past her hand, and the hit volume is built from that
same number -- so the blade a player sees IS the blade that hits them. It is a
thin volume over a long reach on purpose: she trades area for distance.

⛔⛔ **`reentry` IS FIRE UNLESS YOU SAY OTHERWISE.** Its default shells are a
capsule's plasma sheath, so the Medic's defibrillator first published as a
burning wedge. A character whose language is not heat must author its `shells`.

⛔ **A two-frame active window is a two-frame hull**, so a fast limb live for two
frames publishes a sliver whatever else the spec says; and a `poke` lens as wide
as the limb is a card, not a lance.

Neither woman has `torso_side` / `torso_back` art, so their libraries carry no
shoulder-socket offsets -- the shared clips translate `near_arm_u` onto a TURNED
torso's shoulder, which on a one-torso rig detaches the arm instead of
foreshortening it. The torso visibility parameters are left in place and are
inert, so restoring the turn is an ART step, not a motion edit.

### Label-driven traced humanoids and Noether's panelled dress

Canonical traced humanoids normally use explicit `data-rig-part` /
`data-rig-joint` attributes.  A traced paper doll may instead opt into the
`standard-humanoid` label contract when its Inkscape labels follow the existing
Ambition vocabulary (`Upper Arm - Near Right`, `Lower Leg - Far Left`,
`Hand Tip - Near`, and so on).  Generated XML ids are never semantic authority.
An anatomical `left`/`right` token is checked against the view's
`data-rig-side-map`; if the same label also says `near`/`far`, the two must
agree.

Noether uses that label-driven path.  Her `Noether - Side Left` view carries the
small amount of metadata that cannot be inferred safely from labels:

```text
facing:          east
projection:      three-quarter
side map:        right=near,left=far
pose authority:  geometry-only
part order:      document
```

Her long dress is not cloth-simulated.  The traced `dress-base` plus left,
center, and right dress panels are bound to three pelvis-child skirt bones using
the `Skirt-Pivot-Left`, `Skirt-Pivot-Center`, and `Skirt-Pivot-Right` markers.
The side panels receive restrained secondary rotation while the real upper/lower
legs remain underneath for collision, IK, crouches, jumps, and kicks.  Natural
arm pose and elbow anatomy live in the generated rig specification rather than
being inferred from the source drawing.

Build, audit, and render Noether with:

```bash
uv run python scripts/build_scientist_fighter_rigs.py build noether
uv run ambition-sprite2d-renderer audit-poses noether --fail-on warning
uv run ambition-sprite2d-renderer sheet noether
```

The build reads `assets/noether.svg` but never rewrites it.  The generated rig
lives under `ambition_sprite2d_renderer/targets/characters/rigged/noether/`.
Noether currently participates in the same complete `fighter_core` +
`generic_item` motion contract as the other full fighters; her signature rows
are symmetry/conservation themed and the SVG's east-facing view receives
mirrored fighter choreography automatically.
