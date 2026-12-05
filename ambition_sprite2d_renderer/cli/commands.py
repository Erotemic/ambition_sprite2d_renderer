"""CLI command implementations.

Every ``draw_*`` pipeline function and ``_cmd_*`` argparse handler lives
here. The argparse wiring that dispatches to them is in ``parser.py``;
this module imports nothing from there (one-way: parser -> commands).
"""

from __future__ import annotations

import argparse
from functools import cache
import json
import os
import sys
from pathlib import Path
from typing import List

from ..registry.character_generators import generator_names, get_generator
from ..profiling import profile
from ..authoring.canonical import (
    draw_canonical_of,
    render_canonical,
    write_canonicals,
    write_gallery,
)
from .console import print_canonical_outputs, print_path, print_paths
from rich import print as rich_print
from ..registry import CharacterJob, load_jobs
from ..registry import (
    CATEGORIES,
    DiscoveryReport,
    RUNTIME_ADAPTER_CONFIG_STEMS,
    Target,
    discover_all_targets,
)
import time


def package_dir() -> Path:
    return Path(__file__).resolve().parents[2]


def repo_root() -> Path:
    # <repo>/tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/cli/
    # commands.py -> repo root. Only meaningful for a checkout inside the
    # ambition repo (install/publish default destinations); AMBITION_REPO_ROOT
    # overrides for standalone checkouts.
    override = os.environ.get("AMBITION_REPO_ROOT")
    if override:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[4]


# Defaults are computed against the package, not the cwd, so the CLI works
# regardless of where the user runs it from.
DEFAULT_CONFIG_DIR = Path(__file__).resolve().parent.parent / "configs"
DEFAULT_REVIEW_CONFIG_DIR = DEFAULT_CONFIG_DIR / "review"
DEFAULT_ASSET_DIR = package_dir() / "generated"
DEFAULT_FACTION_CONFIG = DEFAULT_CONFIG_DIR / "factions" / "music_factions.yaml"


def _render_progress_enabled() -> bool:
    value = os.environ.get("AMBITION_RENDER_PROGRESS")
    return value is not None and value.strip().lower() not in {
        "",
        "0",
        "false",
        "no",
        "off",
    }


def _render_progress(message: str) -> None:
    if _render_progress_enabled():
        print(message, flush=True)


# ---- Target registry ---------------------------------------------------------
#
# Unified discovery across every surface: tack-on Python modules under
# `targets/<category>/` AND YAML adapter configs under `configs/` /
# `configs/review/`. See `target_registry.discover_all_targets`.
#
# Adding a tack-on: drop a `.py` (or package dir) into the right
# category subdir. Adding an adapter target: drop a YAML config under
# `configs/` or `configs/review/`. Either way, no edit to this file
# is required.

@cache
def _registry() -> DiscoveryReport:
    """Discover the full catalog when a command needs it."""
    return discover_all_targets()


def _validate_adapter_jobs(jobs: list[tuple[Path, CharacterJob]]) -> None:
    """Reject invalid CharacterJob targets before any expensive rendering.

    ``configs/*.yaml`` and ``configs/review/*.yaml`` are the adapter/config
    authoring surface. Their ``target:`` field therefore names a registered
    :class:`CharacterGenerator`, not an arbitrary unified target. Module-authored
    characters are rendered through the unified target commands instead.

    Keeping this check at the adapter boundary prevents a typo or a stale config
    for a migrated module target from failing minutes into a batch render.
    """

    problems: list[str] = []
    module_targets = {
        name for name, target in _registry().targets.items() if target.kind == "module"
    }
    names = generator_names()
    available = ", ".join(names)
    for path, job in jobs:
        if job.target in names:
            continue
        if job.target in module_targets:
            problems.append(
                f"{path}: target {job.target!r} is module-authored, not a "
                "CharacterGenerator target; remove the stale YAML config and "
                f"render it by target name (for example `publish {job.target}`)"
            )
        else:
            problems.append(
                f"{path}: unknown CharacterGenerator target {job.target!r}; "
                f"available=[{available}]"
            )

    # ⛔⛔ AND THE FIELD THAT DECIDES WHICH FILE GETS WRITTEN IS THE OUTPUT STEM,
    # NOT THE TARGET. The check above rejects a config whose `target:` is
    # module-authored; it cannot see a config that names a PERFECTLY LEGAL rig
    # and then publishes it under a name a module target owns.
    #
    # ⚠ That is not hypothetical. `configs/player_robot_v3.yaml` declared
    # `target: robot` — a real generator — with `output_name: player_robot_v3`,
    # which is a module target (the SVG rig). Both rendered. A single-target
    # publish wrote the SVG rig's 3072x2468 sheet; a full `draw_all` then wrote
    # the robot rig over the top of it at 2815x2312, byte-identical to
    # `player_robot_v2`. The game drew the wrong body for a day, and every
    # targeted fix was undone by the next full run.
    #
    # The old assumption — "module targets win discovery conflicts" — was never
    # enforced anywhere. This is where it is enforced.
    # ⭐ THE INVARIANT IS "ONE SHEET, ONE RENDERER" — not "no name may appear
    # twice". A config that publishes as `sandbag` while using the `sandbag`
    # generator is fine: the module supplies the generator the config drives, so
    # both routes draw the SAME art. What must never happen is two DIFFERENT
    # renderers writing one file.
    for path, job in jobs:
        stem = job.output_stem(path)
        if stem in module_targets and job.target != stem:
            problems.append(
                f"{path}: publishes as {stem!r} — a module target — but renders "
                f"with the {job.target!r} generator. Two different renderers "
                "would write the same sheet and the last one to run wins. "
                f"Delete this config and render by target name (`publish {stem}`)."
            )

    if problems:
        details = "\n".join(f"  - {problem}" for problem in problems)
        raise ValueError(f"invalid adapter character config(s):\n{details}")


def validate_adapter_config_dirs(*config_dirs: str | Path) -> int:
    """Preflight one or more CharacterJob config directories.

    Returns the number of configs checked. This is intentionally render-free so
    the root asset regeneration script can fail before doing expensive work.
    """

    jobs: list[tuple[Path, CharacterJob]] = []
    for config_dir in config_dirs:
        jobs.extend(load_jobs(Path(config_dir)))
    _validate_adapter_jobs(jobs)
    return len(jobs)



def _get_target(name: str) -> Target:
    """Look up a target from the unified registry.

    If the name isn't registered but a matching file exists under
    ``targets/<category>/<name>.py``, surface the discovery warning for
    it (typically "no `render()` function") so the user knows *why*
    their file isn't registered, instead of just "unknown target."
    """
    report = _registry()
    if name in report.targets:
        return report.targets[name]
    # Look for a discovery warning matching this name. Warnings are
    # formatted as "<category>/<stem>: <reason>" so an `endswith` /
    # `:` split is enough to find the relevant one.
    for line in report.warnings:
        head, _, reason = line.partition(":")
        if head.endswith(f"/{name}"):
            raise SystemExit(
                f"error: target {name!r} is not registered.\n"
                f"  reason: {reason.strip()}\n"
                f"  location: {head.strip()}.py\n"
                f"  see `registry/discovery.py` for the Target protocol contract."
            )
    raise SystemExit(
        f"error: unknown target: {name!r}\n  run `list` to see the registered targets."
    )


def _canonical_target(name: str, module: str | None) -> Target:
    """Load a dedicated target or a named module before full discovery."""
    from ..registry.discovery import load_module_targets

    if module is None:
        owners = [(category, name) for category in reversed(CATEGORIES)]
    else:
        category, _, stem = module.partition("/")
        if category not in CATEGORIES or not stem.isidentifier():
            raise SystemExit("error: --module requires CATEGORY/MODULE")
        owners = [(category, stem)]

    for category, stem in owners:
        try:
            targets = load_module_targets(category, stem)
        except Exception as error:
            if module is None:
                break
            raise SystemExit(
                f"error: could not load {module!r} ({type(error).__name__}: {error})"
            ) from error
        for target in targets:
            if target.name == name:
                return target

    if module is not None:
        raise SystemExit(f"error: target {name!r} is not registered in {module!r}")
    return _get_target(name)


def sandbox_sprites_dir() -> Path:
    from ..content_library import sprite_dir
    from ..provenance import asset_root
    return asset_root() / sprite_dir()


def generated_dir(target_name: str) -> Path:
    return DEFAULT_ASSET_DIR / target_name


def _render_job_portraits(
    job: CharacterJob, stem: str, out_dir: str | Path
) -> List[Path]:
    """Render the standard portrait product for one config-backed job."""

    generator = get_generator(job.target)
    spec = generator.sample_spec(job)
    return list(
        generator.render_portraits(
            spec, job, target=stem, out_dir=str(Path(out_dir))
        )
    )


# ---- Adapter (character lab) commands -----------------------------------------


@profile
def draw_all(
    config_dir: str | Path = DEFAULT_CONFIG_DIR,
    out_dir: str | Path = DEFAULT_ASSET_DIR,
    *,
    jobs: list[tuple[Path, CharacterJob]] | None = None,
) -> List[Path]:
    out_dir = Path(out_dir)
    config_dir_path = Path(config_dir)
    default_runtime_dir = (
        config_dir_path.resolve() == Path(DEFAULT_CONFIG_DIR).resolve()
    )
    job_items = list(load_jobs(config_dir_path) if jobs is None else jobs)
    _validate_adapter_jobs(job_items)
    selected_jobs: list[tuple[Path, CharacterJob, str]] = []
    for path, job in job_items:
        # The default configs/ directory has accumulated a few older review
        # jobs for compatibility. Keep draw-all focused on the runtime sheets
        # so it stays quick and does not unexpectedly publish review variants.
        # Custom config dirs still render every .yaml they contain.
        config_stem = path.stem
        if default_runtime_dir and config_stem not in RUNTIME_ADAPTER_CONFIG_STEMS:
            continue
        selected_jobs.append((path, job, job.output_stem(path)))

    total = len(selected_jobs)
    workers = min(render_workers(), total)
    if workers <= 1:
        outputs: List[Path] = []
        for index, (path, job, stem) in enumerate(selected_jobs, start=1):
            outputs.extend(_render_one_job(path, job, stem, out_dir, index, total))
        return outputs
    # One process per job: each job writes only its own files, and a worker
    # imports its own copy of every module cache. The outputs are returned in
    # roster order, as the serial loop returns them.
    from concurrent.futures import ProcessPoolExecutor

    _render_progress(f"    [draw-all] {total} sheet(s) on {workers} worker(s)")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(_render_one_job, path, job, stem, out_dir, index, total)
            for index, (path, job, stem) in enumerate(selected_jobs, start=1)
        ]
        return [path for future in futures for path in future.result()]


def render_workers() -> int:
    """Processes a batch render may use: `AMBITION_SPRITE_JOBS`, else 1.

    The renderer is single-threaded Python, so one process uses one core of
    the machine.
    """
    try:
        return max(1, int(os.environ.get("AMBITION_SPRITE_JOBS", "1")))
    except ValueError:
        return 1


def _render_one_job(
    path: Path, job: CharacterJob, stem: str, out_dir: Path, index: int, total: int
) -> List[Path]:
    """One job's sheet and portraits. A module-level function, so a process
    pool can run it."""
    from ..authoring.sheet import write_spritesheet

    _render_progress(f"    [sheet {index}/{total}] {stem}")
    image_out = out_dir / f"{stem}_spritesheet.png"
    manifest_out = out_dir / f"{stem}_spritesheet.yaml"
    outputs = list(write_spritesheet(job, image_out, manifest_out, source_config=path))
    _render_progress(f"    [portrait {index}/{total}] {stem}")
    outputs.extend(_render_job_portraits(job, stem, out_dir))
    return outputs


@profile
def draw_review(
    config_dir: str | Path = DEFAULT_REVIEW_CONFIG_DIR,
    out_dir: str | Path = DEFAULT_ASSET_DIR / "review",
) -> List[Path]:
    # Scoped to `config_dir` — use the adapter-only `write_canonicals`
    # path rather than `draw_canonicals` (which now does the full
    # adapters + tack-ons + review-NPCs gallery and would balloon a
    # review-of-this-dir into a full-roster render).
    job_items = list(load_jobs(Path(config_dir)))
    _render_progress(f"    [draw-review] {len(job_items)} configured character(s)")
    outputs = draw_all(config_dir, out_dir, jobs=job_items)
    _render_progress("    [draw-review] canonical gallery pass")
    outputs += write_canonicals(
        config_dir,
        Path(out_dir) / "canonicals",
        jobs=job_items,
        progress=_render_progress_enabled(),
    )
    return outputs


@profile
def draw_canonicals(
    config_dir: str | Path = DEFAULT_CONFIG_DIR,
    out_dir: str | Path = DEFAULT_ASSET_DIR / "canonicals",
    *,
    adapters_only: bool = False,
) -> List[Path]:
    """Draw the full canonical gallery: adapters + tack-ons + review NPCs.

    Every canonical is drawn fresh by invoking the per-target renderer
    — does NOT read from any cached ``generated/<name>/`` files. Tiles
    are composited onto a consistent gallery backdrop with per-category
    section headers (Adapter targets, Review NPCs, Tack-on
    characters/props/tiles/icons) so it reads as one unified review piece.

    Set ``adapters_only=True`` for the legacy behavior that walks
    ``configs/*.yaml`` only (adapter targets, no tack-ons or review NPCs).
    """
    if adapters_only:
        return write_canonicals(config_dir, out_dir)
    outputs, warnings = write_gallery(out_dir, _registry().targets.values())
    for line in warnings:
        print(f"warning: {line}", file=sys.stderr)
    return outputs


def resolve_config_path(value: str | Path) -> Path:
    """Resolve a config name or path to a concrete ``Path``.

    Lookup order:

    1. If ``value`` is a path that exists, return it as-is.
    2. ``configs/<value>.yaml`` (main adapter rigs).
    3. ``configs/review/<value>.yaml`` (review NPCs).

    Raises ``FileNotFoundError`` with the search paths if no match.
    Lets callers pass a short name (``boss``,
    ``robot_guardian``, ``architect``) instead of the full
    ``ambition_sprite2d_renderer/configs/boss.yaml`` path.
    """
    candidate = Path(value)
    if candidate.exists():
        return candidate
    # Strip any extension the user typed so `boss.yaml` and `boss`
    # both work.
    stem = candidate.stem if candidate.suffix else candidate.name
    candidates = [
        DEFAULT_CONFIG_DIR / f"{stem}.yaml",
        DEFAULT_REVIEW_CONFIG_DIR / f"{stem}.yaml",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        f"config not found: {value!r}; tried {[str(p) for p in [candidate, *candidates]]}"
    )


@profile
def draw_character(
    config: str | Path, out_dir: str | Path = DEFAULT_ASSET_DIR
) -> List[Path]:
    """Render both review artifacts for one character config.

    This is the one-shot path for art iteration: it writes the canonical still
    frame used for visual review and the runtime spritesheet + YAML manifest
    used by the game.  It deliberately shares the same `CharacterJob` adapter
    path as `single` and `spritesheet`, so the canonical pose and the sheet are
    generated from the exact same spec.

    Canonical PNGs land in ``<out_dir>/canonicals/`` so they don't visually
    mix with the per-character spritesheet PNGs in ``<out_dir>/`` when an
    artist pages through the folder. Spritesheet + manifest stay at the
    top of ``<out_dir>`` because that's where the runtime asset loader
    looks for them.
    """
    from ..authoring.sheet import write_spritesheet

    config_path = Path(config)
    out_dir = Path(out_dir)
    job = CharacterJob.load(config_path)
    _validate_adapter_jobs([(config_path, job)])
    stem = job.output_stem(config_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    canonical_dir = out_dir / "canonicals"
    canonical_dir.mkdir(parents=True, exist_ok=True)
    canonical_out = canonical_dir / f"{stem}_canonical.png"
    render_canonical(job).save(canonical_out)

    sheet_out = out_dir / f"{stem}_spritesheet.png"
    manifest_out = out_dir / f"{stem}_spritesheet.yaml"
    image_out, yaml_out = write_spritesheet(
        job, sheet_out, manifest_out, source_config=config_path
    )
    actor_out = out_dir / f"{stem}_actor.ron"
    outputs = [canonical_out, image_out, yaml_out]
    if actor_out.exists():
        outputs.append(actor_out)
    outputs.extend(_render_job_portraits(job, stem, out_dir))
    return outputs


@profile
def draw_factions(
    config: str | Path = DEFAULT_FACTION_CONFIG,
    out_dir: str | Path = DEFAULT_ASSET_DIR / "factions",
) -> List[Path]:
    from ..authoring.faction_lineup import write_faction_lineup

    return write_faction_lineup(config, out_dir)


def _cmd_draw_all(args: argparse.Namespace) -> int:
    print_paths(draw_all(args.config_dir, args.out_dir))
    return 0


def _cmd_draw_review(args: argparse.Namespace) -> int:
    print_paths(draw_review(args.config_dir, args.out_dir))
    return 0


def _cmd_validate_configs(args: argparse.Namespace) -> int:
    """Validate config-authored character jobs without rendering anything."""

    try:
        count = validate_adapter_config_dirs(args.config_dir, args.review_dir)
    except Exception as ex:  # noqa: BLE001 - CLI boundary reports config failures
        print(f"error: sprite config preflight failed:\n{ex}", file=sys.stderr)
        return 1
    print(f"validated {count} adapter character config(s)")
    return 0


def _cmd_canonical(args: argparse.Namespace) -> int:
    """`canonical [<name>]` — draw one canonical, or the full gallery."""
    if args.target:
        target = _canonical_target(args.target, args.module)
        options = {} if args.look is None else {"look": args.look}
        try:
            target.canonical_stem(args.look)
        except ValueError as error:
            raise SystemExit(f"error: {error}") from error
        out = draw_canonical_of(target, args.out_dir, **options)
        print_paths([out])
        return 0
    if args.module is not None or args.look is not None:
        raise SystemExit("error: --module and --look require TARGET")
    print_canonical_outputs(
        draw_canonicals(
            args.config_dir,
            args.out_dir,
            adapters_only=args.adapters_only,
        )
    )
    return 0


def _cmd_draw_character(args: argparse.Namespace) -> int:
    try:
        config_path = resolve_config_path(args.config)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    outputs = draw_character(config_path, args.out_dir)
    print_paths(outputs)
    if getattr(args, "debug_hitboxes", False):
        from ..devtools.debug_hitboxes import render_debug_overlay

        # Find the YAML sidecar in the outputs to feed to the
        # overlay. `draw_character` returns it as the third path
        # (canonical, sheet PNG, sheet YAML, optional actor RON).
        yaml_out = next((p for p in outputs if p.suffix == ".yaml"), None)
        if yaml_out is None:
            print(
                "warning: --debug-hitboxes set but no YAML manifest in outputs",
                file=sys.stderr,
            )
            return 0
        try:
            written = render_debug_overlay(yaml_out)
        except FileNotFoundError as e:
            print(f"error: debug overlay failed: {e}", file=sys.stderr)
            return 1
        print_path(written, prefix="  debug overlay: ")
    return 0


def _cmd_draw_factions(args: argparse.Namespace) -> int:
    print_paths(draw_factions(args.config, args.out_dir))
    return 0


def _cmd_portrait_gallery(args: argparse.Namespace) -> int:
    """Build a visual contact sheet from installed portrait products."""
    from ..authoring.portrait import write_portrait_gallery

    out, warnings = write_portrait_gallery(
        args.source_dir, args.out, columns=args.columns
    )
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    print_path(out)
    return 0


def _cmd_ldtk_manifest(args: argparse.Namespace) -> int:
    """Emit the LDtk visual manifest for the published sprite sheets.

    Producer half of the sprite -> LDtk-editor bridge; the manifest is
    consumed by `ambition_ldtk_tools` `visual-manifest apply-manifest`.
    """
    from ..devtools.ldtk_manifest import build_manifest, write_manifest

    sprites_dir = Path(args.sprites_dir) if args.sprites_dir else sandbox_sprites_dir()
    out_path = Path(args.out) if args.out else sprites_dir / "ldtk_sprite_manifest.json"
    manifest = build_manifest(
        sprites_dir,
        repo_root=repo_root(),
        all_sheets=args.all_sheets,
    )
    write_manifest(manifest, out_path)
    if args.format == "json":
        print(json.dumps(manifest, indent=2, sort_keys=True))
    else:
        print(
            f"wrote {out_path} "
            f"({len(manifest['tilesets'])} tilesets, "
            f"{len(manifest['entity_icons'])} entity icons)"
        )
    return 0


def _cmd_audit_installed(args):
    from ..publication import audit
    print(json.dumps(audit(Path(args.sprites_dir).parent if args.sprites_dir else None), indent=1))
    return 0


def _targets_json() -> dict:
    """Each registered target as data: its generator (`provenance.target_generator`)
    and the files under the sprite root it claims, plus the procedural
    generators and the discovery warnings."""
    from .. import provenance

    report = _registry()
    targets = {}
    for name, tgt in sorted(report.targets.items()):
        row = provenance.target_generator(tgt)
        row["outputs"] = tgt.claimed_install_names()
        from ..publication import definition
        row["product"] = definition(tgt)
        row["runtime_review"] = tgt.category == "characters" and tgt._config_path is not None and "review" in tgt._config_path.parts
        targets[name] = row
    return {
        "schema": "ambition.sprite_targets.v1",
        "targets": targets,
        "generators": {name: get_generator(name).default_animations() for name in generator_names()},
        "warnings": list(report.warnings),
    }


def _cmd_list_targets(args: argparse.Namespace) -> int:
    if getattr(args, "json", False):
        print(json.dumps(_targets_json(), indent=1, sort_keys=True))
        return 0
    print(
        "# procedural generators (driven by configs/*.yaml — renders via draw-character / draw-all):"
    )
    for target in generator_names():
        generator = get_generator(target)
        print(f"  {target}: {', '.join(generator.default_animations())}")
    print("# registered targets (unified — works with render/publish/canonical):")
    report = _registry()
    by_category: dict[str, list[str]] = {cat: [] for cat in CATEGORIES}
    for name, tgt in report.targets.items():
        by_category.setdefault(tgt.category, []).append(name)
    for category in CATEGORIES:
        names = sorted(by_category.get(category, []))
        if not names:
            continue
        print(f"  [{category}]")
        for name in names:
            path = report.targets[name]._config_path
            marker = (
                "  (runtime)"
                if category == "characters" and path is not None and "review" in path.parts
                else ""
            )
            print(f"    {name}{marker}")
    if report.warnings:
        print(
            "# warnings (files in targets/ that don't conform to the Target API):",
            file=sys.stderr,
        )
        for line in report.warnings:
            print(f"  {line}", file=sys.stderr)
    return 0


def _cmd_spritesheet(args: argparse.Namespace) -> int:
    from ..authoring.sheet import write_spritesheet

    job = CharacterJob.load(args.config)
    print_paths(
        write_spritesheet(
            job, args.output, args.manifest_out, source_config=args.config
        )
    )
    return 0


def _single_rig(source: Path, animation: str, index: int, actions: list[str]):
    from ..authoring.articulation_layers import Articulation, PoseComposer
    from ..authoring.rigdoc import RigDocument

    doc = RigDocument.load(source)
    counts = {name: count for name, count, _ in doc.rows()}
    if animation not in counts:
        raise ValueError(f"unknown clip: {animation}")
    if not actions:
        return doc.render_frame(animation, index, counts[animation])

    slots = []
    for value in actions:
        slot, separator, motion = value.partition("=")
        clip, at, phase = motion.rpartition("@")
        if not separator or not slot or (at and not clip):
            raise ValueError("use SLOT=CLIP@PHASE or SLOT=PHASE for --action")
        time = float(phase)
        if not 0.0 <= time <= 1.0:
            raise ValueError(f"action phase must be from zero to one: {value!r}")
        slots.append(Articulation(slot, clip or None, time, retime_base=not at))
    return PoseComposer(doc).render_frame(animation, index, counts[animation], slots)


def _cmd_single(args: argparse.Namespace) -> int:
    source = Path(args.config)
    if source.name.endswith(".rig.json"):
        try:
            img = _single_rig(source, args.animation, args.frame_index, args.action)
        except (ValueError, IndexError) as error:
            raise SystemExit(f"error: {source}: {error}") from error
    else:
        if args.action:
            raise SystemExit("error: --action requires a .rig.json source")
        job = CharacterJob.load(source)
        generator = get_generator(job.target)
        spec = generator.sample_spec(job)
        img = generator.render_single(spec, args.animation, args.frame_index, job)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    img.save(output)
    print_paths([output])
    return 0


def _manifest_image_path(manifest_path: Path, manifest: dict) -> Path:
    image = (
        manifest.get("image")
        or manifest.get("spritesheet")
        or manifest_path.with_suffix(".png").name
    )
    image_path = Path(str(image))
    if not image_path.is_absolute():
        image_path = manifest_path.parent / image_path
    return image_path


def _manifest_page_images(manifest_path: Path, manifest: dict) -> dict[int, "object"]:
    """Open every page image of a sheet, keyed by page index.

    A multi-page (packed or grid-split) sheet lists its pages in
    ``images`` (0-indexed, ``page``/``fpage`` address into it); a
    single-page sheet only has ``image``. Missing files are skipped so a
    partially-published sheet still yields the pages it has."""
    from PIL import Image

    names = manifest.get("images") or [
        manifest.get("image")
        or manifest.get("spritesheet")
        or manifest_path.with_suffix(".png").name
    ]
    pages: dict[int, object] = {}
    for idx, name in enumerate(names):
        path = Path(str(name))
        if not path.is_absolute():
            path = manifest_path.parent / path
        if path.exists():
            pages[idx] = Image.open(path).convert("RGBA")
    return pages


def _frame_from_rect(rect: dict, pages: dict, fw: int | None, fh: int | None):
    """Reconstruct one logical frame from a sheet rect (packed or unpacked).

    Crops the (possibly alpha-trimmed) rect from its own page — ``fpage``
    for packed sheets, ``page`` for the grid layout, else page 0 — then
    pastes it at the trim offset ``off`` onto a transparent logical
    ``fw×fh`` canvas. So a trimmed rect and a full grid cell both yield a
    consistently-sized, anchored frame (no per-frame jitter in the GIF).
    Returns ``None`` if the rect's page image is unavailable."""
    from PIL import Image

    page_idx = int(rect.get("fpage", rect.get("page", 0)))
    sheet = pages.get(page_idx)
    if sheet is None:
        sheet = pages.get(0)
    if sheet is None:
        return None
    x, y, w, h = int(rect["x"]), int(rect["y"]), int(rect["w"]), int(rect["h"])
    crop = sheet.crop((x, y, x + w, y + h))
    off = rect.get("off") or (0, 0)
    ox, oy = int(off[0]), int(off[1])
    if fw and fh and (ox or oy or w != int(fw) or h != int(fh)):
        canvas = Image.new("RGBA", (int(fw), int(fh)), (0, 0, 0, 0))
        canvas.alpha_composite(crop, (ox, oy))
        return canvas
    return crop


def _animation_rows_from_manifest(
    manifest: dict,
) -> list[tuple[str, list[dict], int | None]]:
    rows: list[tuple[str, list[dict], int | None]] = []
    animations = manifest.get("animations")
    if isinstance(animations, dict):
        for name, data in animations.items():
            if not isinstance(data, dict):
                continue
            frames = data.get("frames")
            if isinstance(frames, list):
                rows.append(
                    (
                        str(name),
                        [dict(frame) for frame in frames if isinstance(frame, dict)],
                        data.get("duration_ms"),
                    )
                )
    raw_rows = manifest.get("rows")
    if isinstance(raw_rows, list):
        for row in raw_rows:
            if not isinstance(row, dict):
                continue
            name = row.get("animation") or row.get("name") or row.get("id")
            rects = row.get("rects") or row.get("frames")
            if name and isinstance(rects, list):
                frames = []
                for rect in rects:
                    if not isinstance(rect, dict):
                        continue
                    data = dict(rect)
                    if "w" not in data and "width" in data:
                        data["w"] = data["width"]
                    if "h" not in data and "height" in data:
                        data["h"] = data["height"]
                    frames.append(data)
                rows.append((str(name), frames, row.get("duration_ms")))
    return rows


def _safe_filename_part(text: str) -> str:
    return (
        "".join(c if c.isalnum() or c in {"-", "_"} else "_" for c in text).strip("_")
        or "animation"
    )


def write_animation_gifs_for_target(
    target_name: str, out_dir: Path | None = None
) -> list[Path]:
    """Write one GIF per animation row for a registered sprite target.

    The command reads the target's generated sheet manifest instead of creating
    one combined review strip.  Output goes under generated/gifs/<target>/ by
    default so quick-review GIFs never clutter the runtime sprite directory.
    """
    from PIL import Image
    from ..yaml_io import safe_load

    target = _get_target(target_name)
    generated = generated_dir(target.name)
    if not generated.exists() or not any(generated.glob("*_spritesheet.yaml")):
        target.render_sheet(generated)
    manifest_paths = sorted(generated.glob("*_spritesheet.yaml"))
    if not manifest_paths:
        raise FileNotFoundError(
            f"no generated spritesheet YAML found for {target_name!r} in {generated}"
        )

    root = (
        Path(out_dir)
        if out_dir is not None
        else DEFAULT_ASSET_DIR / "gifs" / target.name
    )
    written: list[Path] = []
    for manifest_path in manifest_paths:
        manifest = safe_load(manifest_path.read_text(encoding="utf8")) or {}
        if not isinstance(manifest, dict):
            continue
        # Slice from every page (packed sheets span `.1.png`/`.2.png`/…), not
        # just the base image — a frame is addressed by its own `fpage`/`page`.
        pages = _manifest_page_images(manifest_path, manifest)
        if not pages:
            continue
        fw = manifest.get("frame_width")
        fh = manifest.get("frame_height")
        stem = manifest_path.stem
        if stem.endswith("_spritesheet"):
            stem = stem[:-12]
        # Common case: generated/gifs/<target>/<animation>.gif.
        # Multi-sheet targets still get a sheet-stem subfolder.
        target_out = root if stem == target.name else root / stem
        target_out.mkdir(parents=True, exist_ok=True)
        for animation, frames, row_duration in _animation_rows_from_manifest(manifest):
            if not frames:
                continue
            images = []
            durations = []
            for frame in frames:
                try:
                    img = _frame_from_rect(frame, pages, fw, fh)
                except Exception:
                    img = None
                if img is None:
                    continue
                images.append(img)
                durations.append(int(frame.get("duration_ms") or row_duration or 100))
            if not images:
                continue
            out = target_out / f"{_safe_filename_part(animation)}.gif"
            # Flatten onto the studio background (same as the canonical/preview
            # renders) so the transparent logical canvas doesn't index-quantize
            # to a random palette color.
            flattened = []
            for img in images:
                base = Image.new("RGBA", img.size, (43, 33, 40, 255))
                base.alpha_composite(img)
                flattened.append(base.convert("P", palette=Image.Palette.ADAPTIVE))
            flattened[0].save(
                out,
                save_all=True,
                append_images=flattened[1:],
                duration=durations,
                loop=0,
                disposal=2,
            )
            written.append(out)
    return written


def _cmd_gifs(args: argparse.Namespace) -> int:
    written = write_animation_gifs_for_target(
        args.target, Path(args.out_dir) if args.out_dir else None
    )
    if not written:
        rich_print(
            f"[yellow]No animation GIFs were written for {args.target!r}[/yellow]"
        )
        return 1
    rich_print(f"[bold green]Animation GIFs for {args.target}:[/bold green]")
    print_paths(written, prefix="  ")
    return 0


def _cmd_audit_poses(args: argparse.Namespace) -> int:
    """Run the geometry-only rig pose auditor for one target."""
    from ..authoring.pose_audit import find_rig_document, run_pose_audit

    rig_path = find_rig_document(args.target, explicit=args.rig)
    out_dir = (
        Path(args.out_dir)
        if args.out_dir is not None
        else DEFAULT_ASSET_DIR / args.target / "diagnostics" / "pose_audit"
    )
    result = run_pose_audit(
        target=args.target,
        rig_path=rig_path,
        out_dir=out_dir,
        with_art=not args.no_art,
    )
    summary = result.summary()
    rich_print(
        f"[bold]Pose audit: {args.target}[/bold] "
        f"{summary['animations']} animations / {summary['frames']} frames | "
        f"[red]{summary['errors']} errors[/red] | "
        f"[yellow]{summary['warnings']} warnings[/yellow] | "
        f"{summary['info']} notes | {summary['flagged_frames']} flagged frames"
    )
    for code, count in summary["findings_by_code"].items():
        rich_print(f"  {code}: {count}")
    priority_frames = [
        frame
        for frame in result.frames
        if frame.severity == "error"
        or any(finding.code != "arm_target_clamped" for finding in frame.findings)
    ]
    priority_frames.sort(
        key=lambda frame: (0 if frame.severity == "error" else 1, -len(frame.findings), frame.animation, frame.frame)
    )
    if priority_frames:
        rich_print("[bold]Priority frames:[/bold]")
        for frame in priority_frames[:12]:
            codes = ", ".join(finding.code for finding in frame.findings[:3])
            rich_print(f"  {frame.animation}:{frame.frame} [{frame.severity}] {codes}")
    print_paths(result.output_paths.values(), prefix="  ")

    if args.fail_on == "warning" and (result.error_count or result.warning_count):
        return 2
    if args.fail_on == "error" and result.error_count:
        return 2
    return 0


# ---- Target sheet / install / publish commands -------------------------------

# Tack-on categories that bulk operations scope to. The adapter
# surface (`characters` includes both tack-on and main-config targets;
# `review_npcs` is its own thing) has its own bulk paths via
# `draw-all` / `draw-runtime-npcs`.
_TACKON_CATEGORIES = frozenset({"characters", "props", "tiles", "icons"})


def _module_target_names() -> list[str]:
    """Names of every module-authored (non-config) target, sorted."""
    return sorted(
        name for name, t in _registry().targets.items() if t.kind == "module"
    )


def _portrait_target_names() -> list[str]:
    """Every character target that publishes the portrait product."""
    return sorted(
        name
        for name, target in _registry().targets.items()
        if target.category == "characters" and target.supports_portraits
    )


def _target_render_opts(args: argparse.Namespace) -> dict[str, object]:
    opts: dict[str, object] = {}
    if getattr(args, "quality_scale", None) is not None:
        opts["quality_scale"] = args.quality_scale
    if getattr(args, "downsample", None) is not None:
        opts["downsample"] = args.downsample
    return opts




@profile
def _render_target(target_name: str, *, output_dir: Path | None = None, **opts) -> List[Path]:
    started = time.perf_counter()
    _render_progress(f"[render] resolve {target_name}")
    target = _get_target(target_name)
    out_dir = output_dir if output_dir is not None else generated_dir(target_name)
    _render_progress(
        f"[render] start {target_name} | module={getattr(target, 'module_path', '<adapter>')} "
        f"| out={out_dir}"
    )
    paths = list(target.render_sheet(out_dir, **opts))
    _render_progress(
        f"[render] complete {target_name} in {time.perf_counter() - started:.2f}s "
        f"| outputs={len(paths)}"
    )
    print_paths(paths)
    return paths


@profile
def _render_portraits_target(target_name: str, **opts) -> List[Path]:
    target = _get_target(target_name)
    if not target.supports_portraits:
        raise SystemExit(
            f"error: target {target_name!r} does not publish portraits; "
            "portrait products are required for character targets and optional "
            "for other target categories"
        )
    paths = list(target.render_portraits(generated_dir(target_name), **opts))
    print_paths(paths)
    return paths


@profile
def _render_target_bundle(target_name: str, **opts) -> List[Path]:
    paths = _render_target(target_name, **opts)
    target = _get_target(target_name)
    if target.supports_portraits:
        paths.extend(_render_portraits_target(target_name, **opts))
    return paths




@profile
def _bulk_over(
    op_name: str,
    target_names: list[str],
    op: "callable",
) -> int:
    """Run an operation over targets with durable elapsed/ETA reporting."""
    for line in _registry().warnings:
        print(f"discovery warning: {line}", file=sys.stderr)

    names = list(target_names)
    total = len(names)
    started = time.perf_counter()
    recent: list[float] = []
    failures: list[str] = []

    def fmt(seconds: float) -> str:
        seconds = max(0, int(round(seconds)))
        hours, rem = divmod(seconds, 3600)
        minutes, secs = divmod(rem, 60)
        return f"{hours:d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:d}:{secs:02d}"

    for index, name in enumerate(names, 1):
        elapsed = time.perf_counter() - started
        if recent:
            rolling = sum(recent[-8:]) / len(recent[-8:])
            eta_text = f" | eta {fmt(rolling * (total - index + 1))}"
        else:
            eta_text = ""
        width = len(str(max(1, total)))
        print(
            f"[{index:>{width}}/{total} {100.0 * (index - 1) / max(1, total):5.1f}%] "
            f"{op_name} {name} | elapsed {fmt(elapsed)}{eta_text}",
            flush=True,
        )
        item_started = time.perf_counter()
        try:
            op(name)
        except KeyboardInterrupt:
            duration = time.perf_counter() - item_started
            print(
                f"interrupted during {name} after {fmt(duration)} "
                f"({index - 1}/{total} completed)",
                file=sys.stderr,
                flush=True,
            )
            raise
        except Exception as ex:  # noqa: BLE001 - bulk operation reports and continues
            duration = time.perf_counter() - item_started
            print(f"error: target {name!r} failed after {fmt(duration)}: {ex}", file=sys.stderr)
            failures.append(name)
        else:
            duration = time.perf_counter() - item_started
            recent.append(duration)
            rolling = sum(recent[-8:]) / len(recent[-8:])
            print(
                f"    done {name} in {fmt(duration)} | {index}/{total} complete | "
                f"eta {fmt(rolling * (total - index))}",
                flush=True,
            )

    elapsed = time.perf_counter() - started
    if failures:
        print(
            f"\n{op_name} finished in {fmt(elapsed)} with {len(failures)} "
            f"failure(s): " + ", ".join(failures),
            file=sys.stderr,
        )
        return 1
    print(f"{op_name} finished: {total} target(s) in {fmt(elapsed)}", flush=True)
    return 0



def _cmd_sheet(args: argparse.Namespace) -> int:
    """`sheet [<name>]` — render one sheet, or every tack-on sheet.

    Sheet generation is expensive enough that silent execution is hostile to
    diagnosis. Enable target + per-animation progress by default for this CLI
    entry point; developers can still opt out with either environment variable
    set to ``0``.
    """
    os.environ.setdefault("AMBITION_RENDER_PROGRESS", "1")
    os.environ.setdefault("AMBITION_SPRITE_PROGRESS", "1")
    opts = _target_render_opts(args)
    if args.target:
        _render_target(args.target, output_dir=args.output_dir, **opts)
        return 0
    if args.output_dir is not None:
        raise SystemExit("error: sheet --output-dir requires a target")
    return _bulk_over(
        "sheet", _module_target_names(), lambda name: _render_target(name, **opts)
    )


def _cmd_portraits(args: argparse.Namespace) -> int:
    """`portraits [<name>]` — render native portrait products."""
    opts = _target_render_opts(args)
    if args.target:
        _render_portraits_target(args.target, **opts)
        return 0
    return _bulk_over(
        "portraits",
        _portrait_target_names(),
        lambda name: _render_portraits_target(name, **opts),
    )


def _cmd_portrait_files(args: argparse.Namespace) -> int:
    """Print installed-relative portrait products for cache tooling.

    Multiple target names are resolved in one process so regeneration can
    inspect a whole batch without paying registry discovery once per target.
    ``--with-target`` emits tab-separated target/path records suitable for a
    shell cache map; the historical one-target plain-path output remains the
    default.
    """

    targets = list(args.targets)
    include_target = bool(args.with_target or len(targets) > 1)
    for target_name in targets:
        target = _get_target(target_name)
        prefix = Path(target.portrait_install_subdir or "")
        for filename in target.portrait_files:
            rel = (prefix / filename).as_posix()
            if include_target:
                print(f"{target_name}\t{rel}")
            else:
                print(rel)
    return 0












def _cmd_debug_hitboxes(args: argparse.Namespace) -> int:
    """Overlay per-animation hurt + hit boxes on a rendered spritesheet.

    Reads the sheet's YAML manifest, finds the matching PNG, and
    writes a sibling ``*_debug.png`` with cyan hurtbox + red hitbox
    outlines (+ legend) over every frame. Sprite authors run this
    after a render to verify the boxes line up with the visible
    body / strike pose.
    """
    from ..devtools.debug_hitboxes import render_debug_overlay

    yaml_path = _resolve_sheet_yaml(args.yaml_or_target)
    if yaml_path is None:
        print(
            f"error: {args.yaml_or_target!r} is neither a file nor a known target name "
            f"(searched {sandbox_sprites_dir()})",
            file=sys.stderr,
        )
        return 1
    out_path = args.out
    try:
        written = render_debug_overlay(yaml_path, out_path)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print_path(written, prefix="wrote debug overlay: ")
    return 0


def _resolve_sheet_yaml(value: str | Path) -> Path | None:
    """Resolve a YAML path or a short target name to a sheet manifest.

    Lookup order:

    1. ``value`` as a path that exists.
    2. ``<sandbox_sprites>/<value>_spritesheet.yaml`` (standard
       install location).
    3. ``<sandbox_sprites>/<stem>_spritesheet.yaml`` where
       ``stem`` is ``value`` with any extension stripped (so
       ``boss``, ``boss.yaml``, and ``boss_spritesheet.yaml``
       all resolve to the same file).
    """
    candidate = Path(value)
    if candidate.exists():
        return candidate
    sprites_dir = sandbox_sprites_dir()
    stem = candidate.stem if candidate.suffix else candidate.name
    # Strip a trailing `_spritesheet` so users can pass either
    # `boss` or `boss_spritesheet`.
    if stem.endswith("_spritesheet"):
        stem = stem[: -len("_spritesheet")]
    for path in (
        sprites_dir / f"{stem}_spritesheet.yaml",
        sprites_dir / "review" / f"{stem}_spritesheet.yaml",
    ):
        if path.exists():
            return path
    return None


@profile
def _cmd_ultrapack(args: argparse.Namespace) -> int:
    """Pool every target's frames into shared uniform atlas pages at one quality
    tier. Writes pages + catalog (runtime artifacts) to ``--out``; the labeled
    page overlays + pack report land under ``out/diagnostics/`` only with
    ``--debug-views``, so the published pack stays clean by default."""
    from ..authoring.ultrapack import (
        PackPlan,
        ultrapack,
        ultrapack_rendered,
        write_debug_views,
        write_pack,
    )

    plan = PackPlan.load(args.pack_plan) if args.pack_plan else None
    if args.from_rendered is not None:
        pack = ultrapack_rendered(
            Path(args.from_rendered),
            scale=args.scale,
            min_frame_px=args.min_frame_px,
            page_size=args.page_size,
            plan=plan,
        )
    else:
        pack = ultrapack(
            list(_registry().targets.values()),
            scale=args.scale,
            min_frame_px=args.min_frame_px,
            page_size=args.page_size,
            plan=plan,
        )

    written = write_pack(pack, args.out, name=args.name)
    if args.debug_views:
        written += write_debug_views(
            pack, args.out, name=args.name, debug_dir=args.debug_dir
        )
    print(
        f"ultrapack '{args.name}' @ scale {args.scale:g}: "
        f"{len(pack.frames)} frames from "
        f"{len({f.target for f in pack.frames})} targets -> "
        f"{len(pack.pages)} pages ({pack.fill_fraction() * 100:.1f}% fill)"
    )
    print_paths(written)
    return 0


def _cmd_publish(args):
    from ..publication import build
    build(requested=[args.target] if args.target else ())
    return 0


def _cmd_publish_many(args):
    from ..publication import build
    build(requested=list(dict.fromkeys(args.targets)))
    return 0


def _cmd_regenerate_all(args):
    from ..publication import build
    build()
    return 0
