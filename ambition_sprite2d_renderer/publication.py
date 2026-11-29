"""Plan, build, validate, and publish registered sprite bundles."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from . import artifacts
from .build_selection import BuildMode
from .publication_store import Store, TIERS, MANAGED_ROOTS, copy_digest, digest, identity, write_json

RENDERER = Path(__file__).resolve().parents[1]


def repo_root() -> Path:
    return Path(os.environ.get("AMBITION_REPO_ROOT", RENDERER.parents[1]))


from .content_library import manifest_path as library_path, read as library, publication_root


def store_root() -> Path:
    return Path(os.environ.get("AMBITION_ART_STORE", publication_root()))


def publish_sprites(store: Store, replacements: dict, selected: dict, *, replace: bool, only_missing=False, hashes=None) -> dict:
    """Publish ``replacements`` over ``selected``. With ``hashes`` (a
    `Digests`), a bundle file whose size and mtime are the ones it was hashed
    at is not hashed again: the store checks every selected bundle on each
    publication, and the bundles are immutable."""
    bundles = {unit: key for unit, key in selected["bundles"].items()
               if not replace or not unit.startswith(("target:", "atlas:"))}
    bundles.update(replacements)
    published = store.publish(bundles, selected, replace=True, only_missing=only_missing)
    if hashes is not None:
        hashes.save()
    return published


_POLICY: dict = {}


def policy() -> dict:
    """The sprite policy file, parsed once per file version (a report asks once per target)."""
    import copy
    from .yaml_io import safe_load
    path = library_path().parent / library()["producers"]["sprites"]["policy"]
    st = path.stat()
    stamp = (str(path), st.st_size, st.st_mtime_ns)
    if _POLICY.get("stamp") != stamp:
        _POLICY.update(stamp=stamp, data=safe_load(path.read_text()))
    return copy.deepcopy(_POLICY["data"])


def discover():
    from .registry import discover_all_targets
    return discover_all_targets()


def collection(scope: str, registered) -> list[str]:
    """The targets a declared collection names: a list of names, or
    `{except: {name: reason}}`, every registered target but those."""
    declared = policy()["collections"][scope]
    if isinstance(declared, list):
        return declared
    excepted = declared["except"]
    unknown = sorted(set(excepted) - set(registered))
    if unknown:
        raise ValueError(f"Collection {scope} excepts unregistered targets: {', '.join(unknown)}")
    return sorted(set(registered) - set(excepted))


def names_in(scope: str | None, requested=()) -> tuple[list[str], object]:
    scope = scope or library()["producers"]["sprites"]["collection"]
    report = discover()
    names = list(dict.fromkeys(requested)) if requested else sorted(report.targets) if scope == "all" else collection(scope, report.targets)
    missing = sorted(set(names) - report.targets.keys())
    if missing:
        raise ValueError(f"Unregistered publication targets: {', '.join(missing)}. {report.failures}")
    ordered, visiting = [], set()
    def visit(name):
        if name in visiting:
            raise ValueError(f"Publication dependency cycle at {name}")
        if name in ordered:
            return
        if name not in report.targets:
            raise ValueError(f"Unregistered publication dependency: {name}")
        visiting.add(name)
        for dependency in getattr(report.targets[name], "publication_dependencies", ()):
            visit(dependency)
        visiting.remove(name)
        ordered.append(name)
    for name in names:
        visit(name)
    names = ordered
    return names, report


def definition(target) -> dict:
    from .provenance import target_generator
    required = []
    output_root = getattr(target, "publication_root", "sprites")
    for name in artifacts.required_names(target):
        prefix = target.portrait_install_subdir if name in target.portrait_files else target.install_subdir
        required.append((Path(output_root) / (prefix or "") / name).as_posix())
    static = policy()["static_props"].get(target.name)
    if static:
        required.append(f"sprites/props/{static}.png")
    source_state = "missing" if any(not Path(path).is_file() for path in target.data_sources) else "available"
    inspection = getattr(target, "_inspection", None)
    if isinstance(inspection, dict) and inspection.get("state") == "invalid":
        source_state = "invalid"
    return {"id": "target:" + target.name, "source_state": source_state, "target": target.name, "kind": target.category,
            "generator": target_generator(target), "required": sorted(set(required)),
            "dynamic_members": any(name.endswith("_spritesheet.ron") for name in required),
            "static_prop": static, "root": output_root, "tiers": getattr(target, "publication_tiers", list(TIERS)),
            "dependencies": getattr(target, "publication_dependencies", []),
            "gameplay_targets": getattr(target, "gameplay_targets", []),
            "semantic_effects": getattr(target, "semantic_effects", []),
            "repair": f"./scripts/regen/sprites.sh --target {target.name}"}


def plan(scope=None, requested=()) -> dict:
    scope = scope or library()["producers"]["sprites"]["collection"]
    names, report = names_in(scope, requested)
    return {"schema": "ambition.art_plan.v1", "scope": scope, "complete": bool(requested) or not report.failures,
            "warnings": report.warnings, "failures": report.failures,
            "units": {"target:" + name: definition(report.targets[name]) for name in names},
            "exact": False, "unresolved": [name for name in names if any(p.endswith("_spritesheet.ron") for p in artifacts.required_names(report.targets[name]))]}


def source_files() -> dict[str, Path]:
    root = repo_root()
    files = {}
    for directory in (RENDERER / "ambition_sprite2d_renderer", RENDERER / "assets", RENDERER / "scripts", *[library_path().parent / path for path in library()["producers"]["sprites"].get("sources", [])]):
        for path in ([directory] if directory.is_file() else directory.rglob("*")):
            if path.is_file() and not any(part in ("__pycache__", ".cache", ".venv", "build", ".profiles") for part in path.parts) and path.suffix != ".pyc":
                files[path.relative_to(root).as_posix()] = path
    files[library_path().relative_to(root).as_posix()] = library_path()
    for name in ("pyproject.toml", "uv.lock"):
        path = RENDERER / name
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path
    return files


def toolchain() -> dict:
    fonts = {}
    for directory in (Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts"):
        for path in directory.rglob("*") if directory.is_dir() else []:
            if path.is_file():
                fonts[str(path)] = digest(path)
    return {"python": platform.python_version(), "machine": platform.machine(),
            "packages": sorted([d.metadata["Name"], d.version] for d in importlib.metadata.distributions()),
            "fonts": fonts}


#: An input that at most this many accepted bundles read is specific to them.
FEW_READERS = 5


def readers(recipes) -> dict[str, int]:
    """How many recipes read each input: a widely read file is shared renderer code."""
    count: dict[str, int] = {}
    for recipe in recipes:
        for name in (recipe or {}).get("inputs", {}):
            count[name] = count.get(name, 0) + 1
    return count


def direct_input(unit: str, path: str, count: dict[str, int] | None) -> bool:
    """Whether `path` is one of `unit`'s own inputs rather than shared code.

    An input is direct when few bundles read it, or when its file or folder name
    matches the target (`_goblin_look.py` for `goblin_bruiser_club`). Recorded
    reads are coarse: importing a package reads every module in it, so a shared
    count alone would call `alice.py` shared for the Alice target. Without a
    count every input is direct, which is the strict answer."""
    if count is None or count.get(path, 0) <= FEW_READERS:
        return True
    name = unit.split(":", 1)[-1]
    first = name.split("_", 1)[0]
    parts = Path(path).parts
    for part in (Path(path).name.split(".", 1)[0], *parts[-3:-1]):
        stem = part.strip("_")
        if stem and (stem == name or name.startswith(stem + "_") or stem.startswith(first)):
            return True
    return False


def recipe_state(recipe: dict | None, files: dict[str, Path], chain: dict, hashes=None, *,
                 unit: str = "", count: dict[str, int] | None = None) -> tuple[str, list[dict]]:
    """`current` only when every recorded input is unchanged: the strict guarantee.

    Each reason has a `scope`: `direct` when the unit's own inputs changed, or
    `shared` when only shared renderer code, the toolchain or the set of source
    files changed. A unit stale only for shared reasons is possibly stale: it
    may well render the same pixels (`stale_scope`).

    A recipe with `listings` names the directories its render listed (a glob
    of a data folder): a file added elsewhere does not change it. A recipe
    without them (recorded before they were) keys every source file's name.
    A target recipe's `policy` is the part of the sprite policy its render
    read, so editing the collections does not change it. Its `absent` paths
    are optional inputs the render looked for and did not find
    (`read_record.absent`): one that is now a source file changes it."""
    if recipe is None:
        return "unknown", [{"code": "unknown-inputs", "scope": "direct"}]
    changed = []
    if recipe["toolchain"] != chain:
        changed.append({"code": "changed-toolchain", "scope": "shared"})
    if "listings" not in recipe:
        if recipe["membership"] != identity(sorted(files)):
            changed.append({"code": "changed-source-membership", "scope": "shared"})
    else:
        for directory, expected in recipe["listings"].items():
            if identity(listing(files, directory)) != expected:
                changed.append({"code": "changed-listing", "path": directory,
                                "scope": "direct" if direct_input(unit, directory, count) else "shared"})
    if "policy" in recipe and recipe["policy"] != target_policy(unit.removeprefix("target:")):
        changed.append({"code": "changed-policy", "scope": "direct"})
    for name in recipe.get("absent", ()):
        if name in files:
            changed.append({"code": "added-input", "path": name,
                            "scope": "direct" if direct_input(unit, name, count) else "shared"})
    for name, expected in recipe["inputs"].items():
        path = files.get(name)
        actual = hashes.file(path) if hashes is not None and path else digest(path) if path else None
        if actual != expected:
            direct = direct_input(unit, name, count)
            changed.append({"code": "changed-input", "path": name, "scope": "direct" if direct else "shared",
                            **({} if direct or count is None else {"readers": count.get(name, 0)})})
    return ("stale", changed) if changed else ("current", [])


def listing(files: dict[str, Path], directory: str) -> list[str]:
    """The names in `directory` of the source snapshot, which holds exactly the
    source `files` (what `read_record.directories` listed in it)."""
    prefix = directory.rstrip("/") + "/"
    return sorted({name[len(prefix):].split("/", 1)[0] for name in files if name.startswith(prefix)})


def target_policy(name: str) -> dict:
    """The part of the sprite policy a target's render reads."""
    rules = policy()
    found = {"static_prop": rules["static_props"].get(name)}
    baked = rules.get("baked_pages", {}).get(name)
    if baked:
        # A part-first sheet whose pages the game still reads (`build_sheet`).
        found["baked_pages"] = baked
    tweened = rules.get("tween_rows", {}).get(name)
    if tweened is not None:
        # The clips its part flipbook tweens (`declared_tween_rows`).
        found["tween_rows"] = list(tweened)
    return found


def stale_scope(reasons: list[dict]) -> str | None:
    """`direct` if any reason is the unit's own, `shared` if all are shared, None if none."""
    if not reasons:
        return None
    return "direct" if any(reason.get("scope", "direct") == "direct" for reason in reasons) else "shared"


@contextmanager
def source_snapshot(files: dict[str, Path]):
    with tempfile.TemporaryDirectory(prefix="ambition-art-source-") as temporary:
        root = Path(temporary)
        hashes = {}
        for name, source in files.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            hashes[name] = digest(target)
        yield root, hashes


def _spec(target, root: Path) -> dict:
    return {"name": target.name, "kind": target.kind, "category": target.category,
            "module_path": target.module_path, "lineup_row": getattr(target, "_lineup_row", False),
            "config_path": str(root / target._config_path.relative_to(repo_root())) if target._config_path else None}


def _worker(spec: dict) -> int:
    from . import read_record
    root, work = Path(spec["root"]), Path(spec["work"])
    read_record.start(root, [work, root / "tools/ambition_sprite2d_renderer/generated"])
    target = read_record._one_target(spec["target"])
    rendered = work / "render"
    target.render_sheet(rendered)
    if target.supports_portraits:
        target.render_portraits(rendered)
    members = artifacts.collect(target, rendered)
    from PIL import Image
    from .image_io import configure_generated_image_reads
    configure_generated_image_reads()
    for path in set(members.values()):
        if path.suffix == ".png":
            with Image.open(path) as image:
                image.verify()
    output_root = spec.get("output_root", "sprites")
    files = {output_root + "/" + name: [str(path), "runtime", "full"] for name, path in members.items()}
    if spec.get("static_prop"):
        canonical = rendered / f"{target.name}_canonical_transparent.png"
        if not canonical.is_file():
            raise ValueError(f"Missing static prop product: {canonical}")
        files[f"sprites/props/{spec['static_prop']}.png"] = [str(canonical), "runtime", "full"]
    runtime_sources = {Path(row[0]).resolve() for row in files.values()}
    for path in rendered.rglob("*"):
        if path.is_file() and path.resolve() not in runtime_sources:
            files[f"review/{path.relative_to(rendered).as_posix()}"] = [str(path), "review", "full"]
    if output_root == "sprites" and any(tier != "full" for tier in spec["tiers"]):
        from .quality import (VARIANTS, SheetSource, build_sheet_variant,
            build_parts_variant, build_portrait_variant, resize_png, portrait_claims, sheet_page_claims,
            part_flipbook_claims, publish_source_quality_target)
        full = work / "assets/sprites"
        for logical, row in files.items():
            if row[1] != "runtime":
                continue
            dest = work / "assets" / logical
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(row[0], dest)
        sheets = sheet_page_claims(full)
        parts = part_flipbook_claims(full)
        portraits = portrait_claims(full)
        claimed = {page.resolve() for pages in sheets.values() for page in pages}
        claimed |= {page.resolve() for pages in parts.values() for page in pages}
        claimed |= {page.resolve() for page in portraits.values()}
        for variant in VARIANTS:
            tier = {"0_5x": "half", "0_25x": "quarter", "potato": "potato"}[variant.suffix]
            if tier not in spec["tiers"]:
                continue
            dest = work / "assets" / TIERS[tier]
            if target.kind == "config" and (not sheets or any(sheets.values())):
                # A painted generator sheet is drawn again at the tier's scale;
                # one drawn from parts has no page to draw, and its tiers are
                # its record scaled and its parts downsampled, as below.
                publish_source_quality_target(target, variant, dest)
            else:
                for ron in sheets:
                    sheet = SheetSource.load(ron)
                    try:
                        build_sheet_variant(sheet, dest / ron.relative_to(full), variant)
                    finally:
                        sheet.close()
            for ron in parts:
                build_parts_variant(ron, dest / ron.relative_to(full), variant)
            for ron, png in portraits.items():
                build_portrait_variant(ron, png, dest / ron.relative_to(full), variant)
            for png in full.rglob("*.png"):
                if png.resolve() not in claimed:
                    resize_png(png, dest / png.relative_to(full), variant.nominal_scale, min_px=variant.min_frame_px)
            for metadata in set(sheets) | set(parts) | set(portraits):
                if not (dest / metadata.relative_to(full)).is_file():
                    raise ValueError(f"Missing quality metadata: {tier}: {metadata.name}")
            for path in dest.rglob("*"):
                if path.is_file():
                    for page in artifacts.references(path):
                        if not (path.parent / page).is_file():
                            raise ValueError(f"Missing quality page: {path}: {page}")
                    logical = f"{TIERS[tier]}/{path.relative_to(dest).as_posix()}"
                    files[logical] = [str(path), "runtime", tier]
    reads = read_record.recorded() or []
    write_json(work / "result.json", {"files": files, "reads": [Path(p).relative_to(root).as_posix() for p in reads],
                                      "directories": read_record.directories(), "absent": read_record.absent()})
    return 0


def validate_metadata(files: dict) -> None:
    roots = sorted({str(Path(row[0]).parent) for logical, row in files.items()
                    if row[1] == "runtime" and logical.endswith("_spritesheet.ron")})
    if not roots:
        return
    # The game's own parser is an extra check, run only when a built validator
    # is already there. Art never waits on cargo: without it the check is not
    # run, and the game's loader still reports metadata it cannot read.
    binary = Path(os.environ.get("AMBITION_ART_CONTENT_BIN", repo_root() / "target/debug/ambition_content"))
    if not binary.is_file():
        print(f"art: Rust metadata check not run (no {binary})", file=sys.stderr)
        return
    command = [str(binary), "--inspect-art"]
    for root in roots:
        command += ["--sheet-root", root]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise ValueError(f"Metadata validation failed: {done.stderr[-2000:]}")
    report = json.loads(done.stdout)
    if report.get("failures"):
        raise ValueError(f"Invalid sheet metadata: {report['failures']}")
    for path, records in report.get("sheets", {}).items():
        for record in records:
            rows = [row for row in record["rows"] if not row["valid"]]
            pages = [page for page in record["pages"] if not page["exists"]]
            if rows or pages:
                # Name what failed: a bare path sends the reader to rebuild the
                # whole target with no idea which row or page to look at.
                raise ValueError(f"Invalid sheet rows or pages: {path}: invalid rows {rows[:8]}; "
                                 f"missing pages {pages[:8]}")


def pack_parents(report) -> dict[str, str]:
    from .yaml_io import safe_load
    value = safe_load((RENDERER / "ambition_sprite2d_renderer/data/pack_plan.yaml").read_text())
    stems = {stem for group in value["runtime_groups"] for stem in value["groups"][group]}
    paths = {f"sprites/{stem}_spritesheet.yaml" for stem in stems}
    owners = {}
    for name, target in report.targets.items():
        for logical in definition(target)["required"]:
            if logical in paths:
                owners[logical] = "target:" + name
    if paths - owners.keys():
        raise ValueError(f"Atlas inputs have no producer: {sorted(paths - owners.keys())}")
    return owners


#: The logical name of an atlas tier's pack state in its bundle (role
#: ``state``: never published). It lets the next pack patch the pages of
#: the sheets whose pixels alone changed (`ultrapack.pack_tier`).
ATLAS_STATE = "state/atlas_{}.json"


def _restore_atlas(store: Store, key: str | None, tier: str, out: Path, state_path: Path) -> str | None:
    """Copy the accepted atlas ``key``'s pages, catalog and pack state into
    private staging (``out``, ``state_path``), each checked against the
    digest the bundle recorded, so the pack patches what changed instead of
    packing again. The state itself says when it applies (the packer's code,
    settings, sheet set, catalog and frame sizes: `ultrapack._plan_patch`);
    otherwise the pack is a full one. Returns why nothing was restored, or
    None. An accepted page is never patched in place."""
    if not key:
        return "no accepted atlas"
    files = store.bundle(key)["files"]
    state_row = files.get(ATLAS_STATE.format(tier))
    if state_row is None:
        return "the accepted atlas kept no pack state"
    bundle = store.root / "bundles" / key
    out.mkdir(parents=True, exist_ok=True)
    members = [(bundle / row["path"], out / Path(logical).name, row) for logical, row in files.items()
               if logical.startswith(f"sprite_packs/{tier}/") and row["role"] == "runtime"]
    for source, dest, row in [*members, (bundle / state_row["path"], state_path, state_row)]:
        try:
            found, _size = copy_digest(source, dest)
        except OSError:
            found = None
        if found != row["sha256"]:
            shutil.rmtree(out, ignore_errors=True)
            state_path.unlink(missing_ok=True)
            return f"{source.name} differs from its record"
    try:
        state = json.loads(state_path.read_text())
    except ValueError:
        shutil.rmtree(out, ignore_errors=True)
        state_path.unlink(missing_ok=True)
        return "unreadable pack state"
    # The page records are [size, mtime, pixel digest]. The pages were just
    # checked against their digests, so a page of the recorded size is known
    # by its record at its new mtime, and is not decoded again.
    for name, record in (state.get("pages") or {}).items():
        page = out / name
        if isinstance(record, list) and len(record) == 3 and page.is_file() and page.stat().st_size == record[0]:
            record[1] = page.stat().st_mtime_ns
    state_path.write_text(json.dumps(state))
    return None


def _portable_state(state_path: Path, dest: Path) -> Path:
    """``state_path`` without the mtimes of this staging (the sheet memo, the
    page mtimes): the same pack keeps the same bytes, so the atlas bundle's
    identity does not change with the run."""
    state = json.loads(state_path.read_text())
    state["digests"] = {}
    state["pages"] = {name: [record[0], 0, record[2]] for name, record in (state.get("pages") or {}).items()}
    dest.write_text(json.dumps(state, sort_keys=True))
    return dest


def build_packs(store: Store, bundles: dict, report, sources: dict, chain: dict, *, mode=BuildMode.DEFAULT,
                hashes=None) -> dict:
    owners = pack_parents(report)
    parents = {unit: bundles[unit] for unit in set(owners.values()) if unit in bundles}
    if not parents:
        return {}
    if set(parents) != set(owners.values()):
        raise ValueError(f"Missing atlas dependencies: {sorted(set(owners.values()) - parents.keys())}")
    inputs = {name: digest(path) for name, path in sources.items() if name.endswith(("/authoring/ultrapack.py", "/authoring/packer.py", "/data/pack_plan.yaml", "/publication.py", "/publication_store.py"))}
    # An atlas reads its parents' bundles and the packer, never a listing.
    recipe = {"inputs": inputs, "listings": {}, "toolchain": chain, "quality": True}
    def needs_pack(tier):
        key = bundles.get("atlas:" + tier)
        if not key or store.bundle(key)["parents"] != parents or store.integrity(key, hashes=hashes):
            return True
        state, reasons = recipe_state(store.bundle(key)["recipe"], sources, chain)
        return mode.includes(state, stale_scope(reasons))

    required = [tier for tier in TIERS if needs_pack(tier)]
    result = {"atlas:"+tier: bundles["atlas:"+tier] for tier in TIERS if tier not in required}
    if not required:
        return result
    with source_snapshot(sources) as (snapshot, _original), tempfile.TemporaryDirectory(prefix="ambition-art-pack-") as temporary:
        work = Path(temporary)
        recipe["inputs"] = {name: _original[name] for name in recipe["inputs"]}
        for unit, key in parents.items():
            for logical, member in store.bundle(key)["files"].items():
                if logical.startswith("sprites/"):
                    dest = work / logical
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(store.root / "bundles" / key / member["path"], dest)
        renderer = snapshot / RENDERER.relative_to(repo_root())
        settings = {"full": (1,1,2048), "half": (.5,1,1024), "quarter": (.25,1,512), "potato": (.0625,8,256)}
        for tier in required:
            scale, minimum, page_size = settings[tier]
            out = work / "packs" / tier
            state = work / (tier + ".state.json")
            # The last accepted atlas of this tier, whatever its parents: a
            # recolour patches its pages (`_restore_atlas`).
            not_restored = _restore_atlas(store, bundles.get("atlas:" + tier), tier, out, state)
            command = [sys.executable, "-m", "ambition_sprite2d_renderer.authoring.ultrapack", "--from-rendered", str(work / "sprites"),
                "--out", str(out), "--state", str(state), "--runtime-only", "--scale", str(scale),
                "--min-frame-px", str(minimum), "--page-size", str(page_size), "--pack-plan", "ambition_sprite2d_renderer/data/pack_plan.yaml", "--jobs", "1"]
            done = subprocess.run(command, cwd=renderer, capture_output=True, text=True,
                                  env=dict(os.environ, PYTHONPATH=str(renderer), AMBITION_REPO_ROOT=str(snapshot),
                                           AMBITION_CONTENT_LIBRARY=library_path().relative_to(repo_root()).as_posix()))
            if done.returncode:
                raise ValueError(f"Atlas {tier}: {done.stderr[-3000:]}")
            catalog = out / "ultrapack.json"
            files = {f"sprite_packs/{tier}/{path.name}": (path, "runtime", tier)
                     for path in [catalog] + [out / page for page in json.loads(catalog.read_text())["pages"]]}
            if state.is_file():
                files[ATLAS_STATE.format(tier)] = (_portable_state(state, work / (tier + ".state.portable.json")), "state", tier)
            result["atlas:"+tier] = store.accept("atlas:"+tier, files, recipe, parents=parents)
            how = next((line.split(": ", 1)[-1] for line in done.stdout.splitlines() if line.startswith("ultrapack '")), "")
            print(f"art: atlas {tier}: {how}" + (f" ({not_restored})" if not_restored else ""), file=sys.stderr, flush=True)
    return result


def build(scope=None, requested=(), *, force=False, jobs=1, publish=True, loose=False,
          missing_only=False, possibly_stale_only=False) -> dict:
    """Publish the targets of `scope`. A target is rebuilt unless an accepted
    bundle is current. With `loose`, a bundle stale only for shared reasons
    (`stale_scope`) is kept too: it stays possibly stale until a strict build."""
    mode = BuildMode.from_flags(loose=loose, missing_only=missing_only,
                                possibly_stale_only=possibly_stale_only, force=force)
    names, report = names_in(scope, requested)
    if report.failures and not requested:
        raise ValueError(f"Target discovery failed: {report.failures}")
    store = Store(store_root())
    selected = store.selected()
    maintain_atlases = not requested and mode not in {BuildMode.MISSING, BuildMode.POSSIBLY_STALE}
    if maintain_atlases:
        atlas_owners = set(pack_parents(report).values())
        if any("target:"+name in atlas_owners for name in names):
            names = list(dict.fromkeys(names + [unit.removeprefix("target:") for unit in atlas_owners if unit not in selected["bundles"]]))
    sources, chain = source_files(), toolchain()
    from .products import Digests
    hashes = Digests(RENDERER / ".cache/publication-inputs.json")
    accepted = {}
    directory = store.root / "bundles"
    for path in sorted(directory.iterdir()) if directory.is_dir() else ():
        if path.name.startswith("."):
            continue
        try:
            manifest = store.bundle(path.name)
            if manifest["recipe"] is not None:
                accepted.setdefault(manifest["unit"], []).append((path.name, manifest))
        except (ValueError, OSError):
            continue
    replacements = {}
    pending = []
    count = readers(store.bundle(key)["recipe"] for unit, key in selected["bundles"].items() if unit.startswith("target:"))
    kept_loose = 0
    def usable(unit, manifest):
        state, reasons = recipe_state(manifest["recipe"], sources, chain, hashes, unit=unit, count=count)
        return state == "current" or (loose and stale_scope(reasons) == "shared")
    for name in names:
        unit = "target:" + name
        if missing_only and (unit in selected["bundles"] or any(
                path in selected["files"] for path in definition(report.targets[name])["required"])):
            continue
        if possibly_stale_only:
            key = selected["bundles"].get(unit)
            if not key:
                continue
            state, reasons = recipe_state(store.bundle(key)["recipe"], sources, chain, hashes, unit=unit, count=count)
            if not mode.includes(state, stale_scope(reasons)) or store.integrity(key, hashes=hashes):
                continue
        candidates = accepted.get(unit, [])
        candidates.sort(key=lambda row: row[0] != selected["bundles"].get(unit))
        reusable = next((key for key, manifest in candidates if not force
            and manifest["recipe"].get("quality") is True
            and usable(unit, manifest)
            and not store.integrity(key, hashes=hashes)), None)
        if reusable and loose and recipe_state(store.bundle(reusable)["recipe"], sources, chain, hashes)[0] != "current":
            kept_loose += 1
        if reusable:
            replacements[unit] = reusable
        else:
            pending.append(name)
    hashes.save()
    sizes = {unit: sum(member["bytes"] for member in store.bundle(key)["files"].values())
             for unit, key in selected["bundles"].items()}
    pending.sort(key=lambda name: -sizes.get("target:" + name, 0))
    print(f"art: {len(names)} targets, {len(pending)} builds, {len(replacements)} current"
          + (f" ({kept_loose} kept possibly stale: only shared code changed; a build without --loose renders them)" if kept_loose else ""),
          file=sys.stderr, flush=True)
    failures: list[str] = []
    if pending:
        with source_snapshot(sources) as (snapshot, original):
            snapshot_renderer = snapshot / RENDERER.relative_to(repo_root())
            def render(name):
                started = time.monotonic()
                target = report.targets[name]
                with tempfile.TemporaryDirectory(prefix="ambition-art-build-") as temporary:
                    work = Path(temporary)
                    spec = {"target": _spec(target, snapshot), "root": str(snapshot), "work": str(work),
                            "static_prop": policy()["static_props"].get(name), "tiers": getattr(target, "publication_tiers", list(TIERS)),
                            "output_root": getattr(target, "publication_root", "sprites")}
                    command = [sys.executable, "-m", "ambition_sprite2d_renderer.publication", "--worker", json.dumps(spec)]
                    profile = os.environ.get("AMBITION_ART_PROFILE_DIR")
                    if profile:
                        Path(profile).mkdir(parents=True, exist_ok=True)
                        command = [sys.executable, "-m", "kernprof", "-l", "-o", str(Path(profile) / (name + ".lprof")),
                                   "-m", "ambition_sprite2d_renderer.publication", "--worker", json.dumps(spec)]
                    done = subprocess.run(command,
                        cwd=snapshot_renderer, env=dict(os.environ, PYTHONPATH=str(snapshot_renderer), AMBITION_REPO_ROOT=str(snapshot),
                                                       AMBITION_CONTENT_LIBRARY=library_path().relative_to(repo_root()).as_posix()),
                        capture_output=True, text=True)
                    if done.returncode:
                        raise ValueError(f"{name}: {done.stderr[-4000:]}\n{done.stdout[-1000:]}")
                    result = json.loads((work / "result.json").read_text())
                    validate_metadata(result["files"])
                    inputs = {path: original[path] for path in result["reads"] if path in original}
                    # The recipe owner affects every build. Of the sprite
                    # policy, a build reads only its own row (`target_policy`).
                    for path, sha in original.items():
                        if path.endswith(("/publication.py", "/artifacts.py", "/publication_store.py", "/library.json", "/quality.py")):
                            inputs[path] = sha
                    listings = {row["path"]: identity(row["members"]) for row in result["directories"]}
                    recipe = {"inputs": inputs, "listings": listings, "absent": result.get("absent", []),
                              "policy": target_policy(name), "toolchain": chain,
                              "quality": True, "tiers": getattr(target, "publication_tiers", list(TIERS))}
                    key = store.accept("target:" + name, {k: (Path(v[0]), v[1], v[2]) for k,v in result["files"].items()}, recipe)
                    return name, key, time.monotonic() - started
            with ThreadPoolExecutor(max_workers=min(6, max(1, jobs))) as pool:
                futures = {pool.submit(render, name): name for name in pending}
                try:
                    for index, future in enumerate(as_completed(futures), 1):
                        try:
                            name, key, seconds = future.result()
                            replacements["target:" + name] = key
                            print(f"art: [{index}/{len(pending)}] {name} {seconds:.1f} s", file=sys.stderr, flush=True)
                        except (ValueError, OSError) as error:
                            failures.append(str(error))
                            print(f"art: [{index}/{len(pending)}] FAILED {futures[future]}: {error}", file=sys.stderr, flush=True)
                except BaseException:
                    for future in futures:
                        future.cancel()
                    raise
            # A source that changes while targets render does not throw the
            # run away: each bundle records the inputs it was built from, so a
            # status query reports it stale and the next build replaces it.
            now = source_files()
            used = {name: sha for key in replacements.values() for name, sha in (store.bundle(key)["recipe"] or {}).get("inputs", {}).items()}
            moved = sorted(name for name, expected in used.items() if name not in now or digest(now[name]) != expected)
            if moved:
                print(f"art: {len(moved)} source(s) changed during generation; their bundles are stale: "
                      + ", ".join(moved[:10]), file=sys.stderr)
            if toolchain() != chain:
                print("art: the rendering toolchain changed during generation; the new bundles are stale", file=sys.stderr)
    candidate = selected["bundles"] | replacements
    if maintain_atlases:
        replacements.update(build_packs(store, candidate, report, sources, chain, mode=mode, hashes=hashes))
    if not publish:
        return {"exact": True, "bundles": replacements,
                "files": sorted({logical for key in replacements.values() for logical in store.bundle(key)["files"]})}
    published = publish_sprites(store, replacements, selected, replace=maintain_atlases, only_missing=missing_only,
                                hashes=hashes)
    # The targets that built are published; the ones that failed keep their
    # previous bundle, and the run reports them.
    if failures:
        raise ValueError(f"{len(failures)} target build(s) failed; the others were published.\n" + "\n".join(failures))
    return published


def inventory(*, deep=False, requested=None, include_atlases=True) -> dict:
    from .products import Digests
    report = discover()
    sources, chain = source_files(), toolchain()
    hashes = Digests(RENDERER / ".cache/publication-inputs.json", deep=deep)
    store = Store(store_root())
    selected = store.selected()
    count = readers(store.bundle(key)["recipe"] for uid, key in selected["bundles"].items() if uid.startswith("target:"))
    units = {}
    for name, target in report.targets.items():
        if requested is not None and name not in requested:
            continue
        unit = definition(target)
        key = selected["bundles"].get(unit["id"])
        manifest = store.bundle(key) if key else None
        state, reasons = recipe_state(manifest["recipe"] if manifest else None, sources, chain, hashes, unit=unit["id"], count=count)
        defects = [dict(defect, scope="direct") for defect in store.integrity(key, hashes=hashes)] if key else [{"code": "missing-bundle", "scope": "direct"}]
        if defects:
            state = "missing" if not manifest else "partial" if any(r["code"] == "missing" for r in defects) else "stale"
        if not manifest and any(path in selected["files"] for path in unit["required"]):
            state = "partial"
        output_root = unit["root"]
        unit["kind"] = {"characters": "actor", "props": "prop", "tiles": "tile", "icons": "icon", "projectiles": "projectile"}.get(target.category, target.category)
        unit["required"] = [p.removeprefix(output_root + "/") for p in unit["required"]]
        unit["optional"] = []
        unit["metadata"] = {}
        unit["source"] = None
        try:
            unit["metadata"] = dict(target._actor_metadata)
            source = target._inspection
            unit["source"] = source() if callable(source) else source
        except Exception as error:
            unit["source"] = {"state": "unavailable", "errors": [str(error)]}
        unit["receipt"] = None
        unit["bundle"] = key
        unit["publication"] = {"selected": bool(key), "files": manifest["files"] if manifest else {}}
        if manifest:
            unit["required"] = sorted(set(unit["required"]) | {p.removeprefix(output_root + "/") for p,v in manifest["files"].items() if p.startswith(output_root + "/") and v["role"] == "runtime"})
        unit["accepted_effects"] = None
        if manifest and unit.get("semantic_effects"):
            from .yaml_io import safe_load
            published_effects = set()
            for logical, member in manifest["files"].items():
                if logical.startswith(output_root + "/") and logical.endswith("_spritesheet.yaml"):
                    path = store.root / "bundles" / key / member["path"]
                    if path.is_file():
                        data = safe_load(path.read_text())
                        published_effects.update(row["animation"] for row in data["rows"])
                        unit["accepted_effects"] = sorted(published_effects)
            if unit["accepted_effects"] is None and state == "current":
                unit["accepted_effects"] = unit["semantic_effects"]
        unit["status"] = {"state": state, "reasons": reasons + defects, "scope": stale_scope(reasons + defects) if state == "stale" else None,
                          "evidence_complete": bool(manifest and manifest["recipe"]),
                          "required": unit["required"], "tiers": {}, "repair": unit["repair"]}
        for tier in (t for t in unit["tiers"] if t != "full"):
            members = [p for p in (manifest or {}).get("files", {}) if p.startswith(TIERS[tier] + "/")]
            unit["status"]["tiers"][tier] = {"state": state if members else "missing", "missing": [], "components": {}}
        units[unit["id"]] = unit
    for tier in TIERS if include_atlases else ():
        uid = "atlas:"+tier
        key = selected["bundles"].get(uid)
        manifest = store.bundle(key) if key else None
        state, reasons = recipe_state(manifest["recipe"] if manifest else None, sources, chain, hashes, unit=uid, count=count)
        defects = [dict(d, scope="direct") for d in store.integrity(key, hashes=hashes)] if key else [{"code": "missing-bundle", "scope": "direct"}]
        if manifest and any(selected["bundles"].get(parent) != expected for parent, expected in manifest["parents"].items()):
            state = "stale"
            reasons.append({"code": "changed-parent", "scope": "direct"})
        if defects:
            state = "missing" if not key else "stale"
        units[uid] = {"id":uid,"kind":"atlas","root":"sprite_packs/"+tier,"generator":{"id":"ultrapack","family":"ultrapack"},
            "required":[Path(p).name for p in (manifest or {}).get("files",{})],"optional":[],"metadata":{},"source":None,"tiers":[],
            "repair":"./scripts/regen/sprites.sh","bundle":key,"publication":{"files":manifest["files"] if manifest else {}},
            "status":{"state":state,"reasons":reasons+defects,"scope":stale_scope(reasons+defects) if state == "stale" else None,
                      "evidence_complete":bool(manifest and manifest["recipe"]),"tiers":{},"repair":"./scripts/regen/sprites.sh"}}
    hashes.save()
    return {"schema": "ambition.art_products.v1", "complete": requested is not None or not report.failures, "warnings": list(report.warnings),
            "units": units, "receipts": [], "publication": selected, "store": str(store.root)}


def audit(asset_root: Path | None = None) -> dict:
    store = Store(store_root())
    selected = store.selected()
    asset_root = asset_root or repo_root() / "game/ambition_content_library/generated/runtime"
    unmanaged = []
    for root in selected.get("roots", MANAGED_ROOTS):
        for path in (asset_root / root).rglob("*"):
            if path.is_file() and not path.name.startswith("."):
                logical = path.relative_to(asset_root).as_posix()
                current = selected["files"].get(logical)
                unmanaged.append({"path": str(path), "logical_path": logical,
                                  "published_owner": current.get("unit") if current else None,
                                  "matches_published_bytes": digest(path) == current["sha256"] if current else None})
    active = set(selected["bundles"].values())
    historical = [path.name for path in (store.root / "bundles").iterdir()
                  if path.is_dir() and not path.name.startswith(".") and path.name not in active] if (store.root / "bundles").is_dir() else []
    from .products import describe
    scenery, _ = describe({})
    registered = {"target:" + name for name in discover().targets} | {"atlas:" + tier for tier in TIERS} | set(scenery)
    return {"schema":"ambition.art_audit.v1", "generation":selected["generation"],
            "unmanaged_files":unmanaged, "historical_bundles":sorted(historical),
            "unregistered_units": sorted(set(selected["bundles"]) - registered)}


def adopt_existing(asset_root: Path, *, scope="runtime") -> dict:
    """Import existing bytes with unknown recipe evidence. Rendered evidence is not inferred."""
    names, report = names_in(scope)
    store = Store(store_root())
    selected = store.selected()
    replacements = {}
    for name in names:
        target = report.targets[name]
        uid = "target:" + name
        previous = selected["bundles"].get(uid)
        if previous and store.bundle(previous)["recipe"] is not None:
            replacements[uid] = previous
            continue
        found = {}
        declared = definition(target)
        for logical in declared["required"]:
            path = asset_root / logical
            if path.is_file():
                found[logical] = (path, "runtime", "full")
                for page in artifacts.references(path):
                    source = path.parent / page
                    if source.is_file():
                        found[(Path(logical).parent / page).as_posix()] = (source, "runtime", "full")
        for logical in list(found):
            if logical.endswith("_spritesheet.ron"):
                stem = logical.removesuffix("_spritesheet.ron")
                for suffix in ("_parts.ron", "_actor.ron", "_body_rig.ron"):
                    path = asset_root / (stem + suffix)
                    if path.is_file():
                        found[stem + suffix] = (path, "runtime", "full")
                        for page in artifacts.references(path):
                            found[(Path(stem).parent / page).as_posix()] = (path.parent / page, "runtime", "full")
        for tier in ("half", "quarter", "potato"):
            for logical in list(found):
                if not logical.startswith("sprites/"):
                    continue
                other = TIERS[tier] + logical[len("sprites"):]
                path = asset_root / other
                if path.is_file():
                    found[other] = (path, "runtime", tier)
                    for page in artifacts.references(path):
                        found[(Path(other).parent / page).as_posix()] = (path.parent / page, "runtime", tier)
        if found:
            replacements["target:" + name] = store.accept("target:" + name, found, None)
    owners = pack_parents(report)
    parents = {unit: replacements[unit] for unit in set(owners.values()) if unit in replacements}
    for tier in TIERS:
        catalog = asset_root / "sprite_packs" / tier / "ultrapack.json"
        if catalog.is_file():
            files = {f"sprite_packs/{tier}/{path.name}":(path,"runtime",tier) for path in [catalog]+[catalog.parent/page for page in json.loads(catalog.read_text())["pages"]]}
            replacements["atlas:"+tier] = store.accept("atlas:"+tier,files,None,parents=parents)
    return publish_sprites(store, replacements, selected, replace=True)


def reference(names) -> int:
    """Paint the full sheet of each named target for a person to look at.

    A sheet is published part-first: the game and the asset inspector draw its
    frames from parts, and no page is stored. A reference paints every frame
    to pages, on request, into the git-ignored `.agent/sprite_reference/`.
    """
    if not names:
        print("art publication: --reference needs one or more --target", file=sys.stderr)
        return 2
    from .authoring.sheet_build import PAINT_REFERENCE_ENV
    from .registry import discover_all_targets

    os.environ[PAINT_REFERENCE_ENV] = "1"
    targets = discover_all_targets().targets
    unknown = [name for name in names if name not in targets]
    if unknown:
        print(f"art publication: unknown target(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    for name in names:
        out = repo_root() / ".agent" / "sprite_reference" / name
        shutil.rmtree(out, ignore_errors=True)
        targets[name].render_sheet(out)
        for page in sorted(out.rglob("*_spritesheet*.png")):
            print(page)
    return 0


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path)
    parser.add_argument("--worker")
    parser.add_argument("--target", action="append", nargs="+", default=[],
                       help="select one or more targets (repeatable; space-separated)")
    parser.add_argument("--scope", help="declared collection, or all registered targets")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--list-outputs", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--only-missing", "--missing-only", dest="missing_only", action="store_true", help="keep every selected target, including stale and partial products")
    parser.add_argument("--loose", action="store_true",
                        help="rebuild only targets whose own inputs changed; keep those that only shared renderer code made stale")
    parser.add_argument("--only-possibly-stale", action="store_true", help="rebuild published targets with shared-only staleness")
    parser.add_argument("--resolve-layout", action="store_true")
    parser.add_argument("--adopt-existing", type=Path)
    parser.add_argument("--jobs", type=int, default=min(6, max(1, (os.cpu_count() or 2)//2)))
    parser.add_argument("--reference", action="store_true",
                        help="paint each --target's full sheet (every frame) into .agent/sprite_reference/<target>/; publishes nothing")
    args = parser.parse_args(argv)
    # --target may be repeated or carry several names in one flag; flatten to one list.
    args.target = [name for chunk in args.target for name in chunk]
    try:
        mode = BuildMode.from_flags(loose=args.loose, missing_only=args.missing_only,
                                    possibly_stale_only=args.only_possibly_stale, force=args.force)
        if args.check:
            mode.check()
    except ValueError as error:
        parser.error(str(error))
    if args.check and args.plan:
        parser.error("--check and --plan cannot be combined")
    if args.library:
        os.environ["AMBITION_CONTENT_LIBRARY"] = (repo_root() / args.library).resolve().relative_to(repo_root()).as_posix()
    if args.worker:
        return _worker(json.loads(args.worker))
    if args.reference:
        return reference(args.target)
    try:
        if args.audit:
            result = audit()
        elif args.adopt_existing:
            result = adopt_existing(args.adopt_existing, scope=args.scope)
        elif args.check:
            names, _ = names_in(args.scope, args.target)
            result = inventory(deep=args.deep, requested=set(names), include_atlases=not args.target)
            failed = not result["complete"] or any(
                mode.includes(unit["status"]["state"], unit["status"]["scope"])
                for unit in result["units"].values()
            )
            if not args.json:
                for uid, unit in result["units"].items():
                    scope = unit["status"].get("scope")
                    print(f"{uid}: {unit['status']['state']}" + (" (possibly: only shared code changed)" if scope == "shared" else ""))
                return int(failed)
        elif args.plan or args.list or args.list_outputs:
            result = plan(args.scope, args.target)
            if args.list:
                print("\n".join(u["target"] for u in result["units"].values()))
                return int(not result["complete"])
            if args.list_outputs:
                print("\n".join(sorted({p.removeprefix("sprites/") for u in result["units"].values() for p in u["required"]})))
                return int(not result["complete"])
            if args.plan:
                status = inventory(deep=args.deep, requested={unit["target"] for unit in result["units"].values()}, include_atlases=False)
                result["would_build"] = []
                for uid, unit in result["units"].items():
                    unit["status"] = status["units"][uid]["status"]
                    if mode.includes(unit["status"]["state"], unit["status"]["scope"]):
                        result["would_build"].append(unit["target"])
        else:
            result = build(args.scope, args.target, force=args.force, jobs=args.jobs,
                           publish=not args.resolve_layout, loose=args.loose, missing_only=args.missing_only,
                           possibly_stale_only=args.only_possibly_stale)
        if not args.json and not any((args.audit, args.adopt_existing, args.check, args.plan, args.resolve_layout)):
            print(f"Published {result['generation']}: {len(result['bundles'])} bundles, {len(result['files'])} runtime files.")
        else:
            print(json.dumps(result, sort_keys=True, indent=1))
        return int(args.check and failed)
    except (ValueError, OSError) as error:
        print(f"art publication: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
