# Design history

A viewing aid: **how each character looked over time, and which model drew each
look.** It makes progression sheets such as "Alice, May to October".

## Maintained sources are the normal render path

Use `scripts/regen/lineages.sh --all` from the superproject to render maintained
variants through the current authoring framework. Its recipe catalog is
`ambition_sprite2d_renderer/data/lineage_variants.yaml`. It needs no Git history
or archive. This package supplies reference images and provenance for research;
it does not define the reproducible source of a maintained variant.

Import important old appearance values, SVGs, or rig data into current authoring
formats. Share current renderers and posing code. Do not keep a full retired
renderer for each era. Reference commits can stay as metadata without being
runtime inputs. See the [current workflow](../../../docs/tools/generated-visual-tools.md#maintained-character-lineage-variants).

Use `source.kind: rig` and a package-relative `.rig.json` path for a
review rig. Keep its SVG with the rig document in `data/lineage_variants/`.
The renderer uses the canonical frame of the first clip. These documents
are outside runtime target discovery.

## Why this is walled off

An old design is not an authority. A retired drawing that sits in the tree
becomes something to import, to "just fix", or to keep in step. So this tool
keeps four promises:

1. **No old code or art enters the tree.** `lineages.yaml` stores the commit
   and review notes for each recorded milestone.
2. **Pixels are made on demand by that commit's own code.** The tool checks the
   commit out in a scratch worktree outside the repository, runs the renderer
   that existed then, and keeps the still in an ignored cache
   (`~/.cache/ambition-design-history`, or `$AMBITION_DESIGN_HISTORY_CACHE`).
3. **Nothing in `ambition_sprite2d_renderer` imports this package**, and
   `pyproject.toml` does not package it. Deleting this directory changes no
   behavior of the renderer.
4. **Output is ignored.** Sheets go to `generated/design_history/`; `*.png` and
   `generated/` are git-ignored here.

The catalog keeps one small text record for each milestone.
Set `art_origin` when the archive shows which commit adds the first sprite
for a character. The inspector reads its date and attribution from that
commit. An era may use a later commit to show the complete look.

## Where the history lives

The renderer's past is three repositories' worth of commits:

| Segment | What | Source |
|---|---|---|
| `A00` | the first 2D character lab under `tools/generators/gen2d` | `ambition` epoch 0 |
| `A0` | the renderer as a subdirectory of the main repo, May-Jun 2026 | `ambition` epoch 0 |
| `R0` | the renderer's own repository, Jun-Sep 2026 | `ambition_sprite2d_renderer` epoch 0 |
| `R1` | the active renderer repository | this checkout |

Epoch 0 of both lives in the `ambition-history` store
(`refs/epochs/<repo>/000/heads/main`). `fetch` makes every ref exist; the store
defaults to a sibling `ambition-history` checkout, else a cache directory
(`--store`, `$AMBITION_HISTORY_STORE`).
For the first character lab, use `--python` with an interpreter that
has Pydantic 2, Typer, Pillow, and PyYAML.

## Which model drew it

`attribution.py` reads, strongest first:

| Basis | Evidence |
|---|---|
| `measured` | the resource ledger (`.llm_resource_tally`), keyed by commit id; from about August 2026 |
| `declared` | a `Co-Authored-By` trailer |
| `message` | the subject or body names a model ("Big GPT 5.6 Alice improvement") |
| `unsigned` | none of the above, from Jon's account or an agent's: **GPT** (Jon's rule, 2026-10-25: "100% GPT") |
| `unknown` | nothing says |

A model named without its version ("Codex", "Claude Code", Jon's rule's
"GPT") is inferred as the newest version of its family on the commit's date
(`models.py`): the newest version that a ledger row or trailer signs with,
dated by the first commit that names it. Before the first known version it
is "GPT before 5.5".

Jon's rule: a commit that no model signed is likely GPT's. Claude Code adds a
`Co-Authored-By` trailer and GPT mostly does not. The ledger agrees: of its
measured commits, 42 of 908 Claude-only commits have no trailer, and 10 of 11
GPT-only commits have none. Jon's own hand commits (a pointer bump, a format
run) look the same; the basis says `unsigned` and the share is marked as inferred, for example
`GPT-5.6 (inferred, no trailer, version inferred from date)`, with the version of its date.

A date-selected version is an inference, not a measured model version. A
message mention can describe a plan rather than the author.

A commit is evidence about a *session*, not proof that one model drew every
pixel, and an era's commit may be a polish over earlier art. The basis is shown
so a reader can discount it. Where it says nothing, the sheet says nothing.

### Who wrote the generator (`authorship.py`)

The commit that pins an era is often not the commit that made the look: it can
be the last commit before a redesign, a refactor, a merge, or the import that
started an epoch. So `authorship.py` measures the generator itself. It finds
the files that draw the era's target at the era's commit (by name, see
`generator_files`), runs `git blame` on each, attributes the commit of each
line as above, and counts lines. It keeps two parts apart, because an SVG is
many lines: **art** (the `.svg` drawings) and **code** (modules, configs, rig
documents).

* A line that blame gives to an import commit is found by its text in the
  same file before the import. An import is the commit that first adds the
  renderer package to a stretch: the root of `R1`, and in `R0` the
  "Initial commit" after the host's LICENSE root. A line that is not found
  there counts as `unknown`.
* A commit that no model signed is GPT, `(no trailer)` (see above).
* The confidence is `high` when the files name the target, at least 90% of
  the lines have a named author and the main author is declared or measured;
  `medium` when at least half do; else `low`. The blames are cached under
  `<cache>/blame`; a blame of a fixed commit never changes, and a change to how
  imports are followed changes the cache's version (`_LINES_VERSION`).

### A person's drawing (`authors.yaml`)

A drawing Jon made by hand may be committed by an agent session (its trailer
names the model) or from his account (Jon's rule would say GPT).
`authors.yaml` names the commit and the files whose lines are the person's;
that outranks every other basis, for those files only.

## Every variation, and the holistic looks (`variations.py`)

`python -m design_history survey --all --jobs 6` draws a still at every
candidate commit of every lineage and writes `variations.yaml`: each run of
identical pixels is a variation. A lineage is surveyed in tracks, its `ids`
and then each generation or form target alone, because two generations are
drawn at the same commits. A **holistic** look is the last variation of a
burst of work (variations less than 8 hours apart), or a variation that the
next one redraws completely (Alice's white coat, replaced ten minutes later;
Jon wants it), unless its still is almost the same as the previous holistic
look (a refactor that redraws a look keeps the look's first author). The record keeps every variation and
its distance, so the thresholds can change without a new render. The curated
looks stay in `lineages.yaml`. Give each reviewed milestone a `review`
reason from its whole-character still. Use `revision_of` to attach a
same-look milestone to the commit of its earlier visual era. The revision
keeps its own target, image, label, and attribution. A survey distance can
help select previews for review.

## From a character to its lineage (`characters.py`)

A character has three names: a lineage (here), a renderer target, and a
catalog id (a row of a game's `character_catalog.ron`, or `boss:<key>` of
`boss_art_keys.ron`). A lineage claims the targets in its `ids` and in the
`id` of each era. A catalog row names its sheet; the sheet's provenance record
names its target; a row with `form_of` is a look of another row and finds that
row's lineage. A `<base>_vN` target beside `<base>` is a new generation of the
same character: one lineage names both, and the old target stays published.

## Use

Run from `tools/ambition_sprite2d_renderer/`, with the renderer's interpreter:

```bash
python -m design_history fetch                 # make the history refs exist
python -m design_history list                  # curated lineages
python -m design_history survey alice          # draw candidate commits, show distinct looks
python -m design_history survey alice --sweep 25   # also every 25th commit (shared-helper changes)
python -m design_history build alice           # the curated progression sheet
python -m design_history build alice --cached-only --include-revisions
python -m design_history character alice --no-blame --json
python -m design_history build --all
python -m design_history attribution <commit>
python -m design_history character npc_paul_diracula   # catalog id, target or lineage: eras and authorship
python -m design_history census                # coverage of the cast, authorship per era, sheet cost
python -m pytest tests/test_design_history.py   # the wall, the curated shape, the census guard
```

`survey` finds commits touching a lineage's `paths`, draws each (cached), and
keeps the first commit of every run of identical pixels. Read its sheet under
`generated/design_history/survey/`, then write the looks that matter into
`lineages.yaml` as `eras`. A path pattern cannot see a change made through a
helper that many characters share; name the helper in `paths` or `--sweep`.

Use `build --cached-only` to draw one tile per visual era from the
archive cache. Add `--include-revisions` to draw the complete milestone
sheet. The sheets are in `generated/design_history/`.
`character --json` gives the reviewed reasons, linked revisions, and
available authorship. `census --json` counts the eras, the recorded
milestones, and the reviewed lineages. It reports the target-owned
runtime bytes for each quality tier in the selected publication. The
totals exclude review files and shared atlases. Set `AMBITION_ART_STORE`
to select a different publication for the cost report.

Some commits do not render (an old command is missing, or the tree is broken at
that point). Those are skipped and cached as failures, so they cost nothing the
second time.

Use `frame:<animation>@<sheet>` to select frame zero of a published row.
The reader uses the named sheet's grid, packed pages or part table. For older
sheets, it can read frame rectangles from the YAML manifest. A missing sheet
or row gives a failure. Use a different pick in the milestone record
when a revision puts two characters in one sheet. Older cached frame picks
remain available as earlier previews. Run archive preparation to verify them.

## Prepare archive reference images

From the superproject, after the normal developer setup:

```bash
./scripts/regen/lineages.sh --archive-reference --plan --json
./scripts/regen/lineages.sh --archive-reference --all --jobs 2
python3 scripts/asset_inspector.py build
```

The first command reads the current recipes and reports cache coverage. It does
not fetch or render. The second fetches historical refs when needed and updates
active refs from the local checkouts. It prepares each recorded milestone and
variation with that revision's renderer. It does not run a new survey, change
`lineages.yaml` or `variations.yaml`, or choose which looks the game will ship.
The inspector build then copies the available stills into its offline index.

A run can be restricted and resumed:

```bash
./scripts/regen/lineages.sh --archive-reference alice bob --jobs 2
./scripts/regen/lineages.sh --archive-reference --all --offline --curated-only
./scripts/regen/lineages.sh --archive-reference alice --retry-failed
```

Without the superproject wrapper, run `python -m design_history prepare` in
this directory. Set `AMBITION_HISTORY_STORE` for the source store and
`AMBITION_DESIGN_HISTORY_CACHE` for the image cache. Use the tool's Python
override for a different rendering environment. The default is two workers;
one to six are supported. Each historical command has a 120-second limit;
use `--timeout SECONDS` for a known slower renderer. Historical scratch checkouts remain outside the
working source tree and are removed after the run.

The report is `<cache>/prepared.json`, or `--report PATH`. It records the full
source revision, target aliases in their trial order, frame/file pick, image
path, pixel hash, recorded reference hashes, and Python package versions.
Each recipe is counted once even when several lineages refer to it.

- `ready`: the still is available and matches the recorded hash when one exists.
- `different`: the still was made, but its pixels differ from the recorded hash.
  Review the image and environment before accepting it.
- `failed`: rendering failed, or a previous failure was kept. Read its failure
  text. Use `--retry-failed` after fixing the cause; successful images are kept.
- `missing-source`: the source revision or renderer layout could not be found.
  Fetch the history store before retrying.
- A plan also reports `cached` and `missing` without decoding or drawing images.

A rendering run returns nonzero if any requested recipe is unresolved, failed,
or different. Other recipes still complete. Per-recipe caches allow a later run
to resume. Progress goes to stderr; `--json` leaves stdout as one JSON report.
A plan returns zero because missing products are useful plan results.

Historical code uses the selected Python environment. A new dependency version
can change pixels or break an old renderer. The report exposes this; the command
does not claim that current packages recreate every old environment exactly.
A family that produces several canonicals needs an explicit `pick` on its
recorded era, such as `file:<name>` or `frame:idle@<sheet>`. Select the image
after visual review. The tool does not guess a character from a family.
Model attribution is not an input to these render recipes.

These outputs are review stills, not animation sheets or runtime skins. The
[character generations plan](../../../docs/planning/game/character-generations.md)
owns visual-era review, selection, and runtime publication. It allows normalized
generators for old looks and does not require copying retired code into the
active renderer. A runtime skin must use the normal publication boundary and
must not change the character's mechanics. Do not package every recorded Git
revision as a playable skin.

## Curated lineages

Use `current_products` to claim exact runtime manifest paths, such as
`sprites/gnu_ton_boss/giant_gnu_spritesheet.ron`, when one target publishes
several characters. These claims select current art in the inspector. The
`ids`, `pick`, and `eras` still select historical renders. Use `continues` for
the previous lineage of the same character. Use `split_from` for a list of
shared origins. A split keeps each current character separate.

Written from the survey sheets (2026-10-07): Alice, Bob, Emmy (`noether`), the
player robot, the four vikings (and a combined `vikings` sheet), the
Mockingbird, the raptor stalker, GNU-ton (the scholar riding the gnu), the giant
gnu alone, the scholar alone, the burning flying shark, the treasure chest and
Oiler. `boss_chest` is surveyed and has one look, shown under `treasure_chest`.

* **The player robot** is one lineage of three deliberately distinct catalog
  characters (`robot` v0, `player_robot_v2`, `player_robot_v3`; there is no v1).
  The repo's own note is `game/ambition_content/src/player_robot_lineage.rs`:
  each version is its own catalog row (its own body, kit and voice, so you can
  meet, fight and play as an old version of yourself), and `derived_from` names
  the version before it as provenance only. Nothing is inherited along the chain,
  and no further character is part of it. Each era names its own target id
  because the id changed with the character. The Fable 5 bone-and-keyframe
  candidate sits in its place in time as an experiment, not a catalog character.
* **GNU-ton** was one fused sheet (scholar on the giant) until the 2026-07-05
  split; the giant and the scholar then have sheets of their own. The Hall of
  Characters does not draw the scholar standalone (observed, not changed).
* A model name shown with a commit is the session's, not proof about each pixel.
* Generator files are found by name. A shared helper that no path and no
  lineage `paths` pattern names is not counted, and a script that wrote an SVG
  counts through the commit that wrote the SVG.

The art inspector (`python3 scripts/asset_inspector.py build`) shows each
character's lineages, with the cached stills, and the authorship of its
current generator on the character's asset page.

## Limits

* The still is the commit's own canonical image (or the idle frame in the
  earliest, config-driven eras). It is for comparing designs, not poses.
* A character whose id was reused for a different design looks like a change;
  that is why identity notes live in `lineages.yaml`.
* Old commits run under today's Python packages. A commit that needs an older
  dependency fails and is reported.
