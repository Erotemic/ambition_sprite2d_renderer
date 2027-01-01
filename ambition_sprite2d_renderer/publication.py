"""Plan, build, validate, and publish registered sprite bundles."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
import importlib.metadata
from itertools import islice
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from . import artifacts, performance, wardrobes
from .build_selection import BuildMode
from .publication_budget import enter_budget
from .publication_policy import policy, shared_part_owners, target_policy
from .publication_receipt import BuildReceipt
from .publication_worker import _worker, worker_spec, worker_recipe, validate_metadata
from .publication_store import Store, TIERS, MANAGED_ROOTS, copy_digest, digest, identity, relative, write_json

RENDERER = Path(__file__).resolve().parents[1]


def repo_root() -> Path:
    return Path(os.environ.get("AMBITION_REPO_ROOT", RENDERER.parents[1]))


from .content_library import manifest_path as library_path, read as library, publication_root


def store_root() -> Path:
    return Path(os.environ.get("AMBITION_ART_STORE", publication_root()))


def publish_sprites(store: Store, replacements: dict, selected: dict, *, replace: bool, only_missing=False,
                    retired=(), observe=None) -> dict:
    """Publish the selected sprite bundles. A full build retires old sprite bundles."""
    if replace:
        replacements = {unit: key for unit, key in selected["bundles"].items()
                        if not unit.startswith(("target:", "atlas:", "wardrobe:"))} | replacements
    elif not only_missing and set(retired) & selected["bundles"].keys():
        replacements = {unit: key for unit, key in selected["bundles"].items() if unit not in retired} | replacements
        replace = True
    return store.publish(replacements, selected, replace=replace, only_missing=only_missing, observe=observe)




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


def names_in(scope: str | None, requested=(), *, receipt=None) -> tuple[list[str], object]:
    scope = scope or library()["producers"]["sprites"]["collection"]
    report = discover()
    names = list(dict.fromkeys(requested)) if requested else sorted(report.targets) if scope == "all" else collection(scope, report.targets)
    if receipt is not None:
        receipt.include(f"target:{name}" for name in names)
    missing = sorted(set(names) - report.targets.keys())
    if missing:
        error = f"Unregistered publication targets: {', '.join(missing)}. {report.failures}"
        if receipt is not None:
            for name in missing:
                receipt.record(f"target:{name}", "refused", error=error)
        raise ValueError(error)
    owners = shared_part_owners()
    companions = {primary: companion for companion, primary in owners.items()}
    selected_pairs = {form for name in names for form in (owners.get(name, name), companions.get(name, name))}
    unknown = selected_pairs - report.targets.keys()
    if unknown:
        raise ValueError(f"Unregistered shared part forms: {', '.join(sorted(unknown))}")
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
        primary = owners.get(name, name)
        visit(primary)
        if companion := companions.get(primary):
            visit(companion)
    names = ordered
    return names, report


def definition(target) -> dict:
    from .provenance import target_generator
    required = []
    output_root = getattr(target, "publication_root", "sprites")
    if output_root == "sprites":
        output_root = TIERS["full"]
    for name in artifacts.required_names(target):
        prefix = target.portrait_install_subdir if name in target.portrait_files else target.install_subdir
        required.append((Path(output_root) / (prefix or "") / name).as_posix())
    static = policy()["static_props"].get(target.name)
    if static:
        required.append(f"{TIERS['full']}/props/{static}.png")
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


def actor_hint(target) -> dict | None:
    """The character a target's own actor metadata proposes: a discovery hint
    for authoring tools, never a game identity or a registration."""
    if target.category != "characters":
        return None
    actor = (target._actor_metadata or {}).get("actor") or {}
    hint = {key: actor[key] for key in ("character_id", "display_name") if actor.get(key)}
    if target._config_path is not None and "review" in target._config_path.parts:
        hint["review"] = True
    return hint or None


def plan(scope=None, requested=(), *, actor_hints=False) -> dict:
    """With `actor_hints`, each character unit also carries `actor_hint`."""
    scope = scope or library()["producers"]["sprites"]["collection"]
    names, report = names_in(scope, requested)
    units = {"target:" + name: definition(report.targets[name]) for name in names}
    if actor_hints:
        for name in names:
            if hint := actor_hint(report.targets[name]):
                units["target:" + name]["actor_hint"] = hint
    return {"schema": "ambition.art_plan.v1", "scope": scope, "complete": bool(requested) or not report.failures,
            "warnings": report.warnings, "failures": report.failures,
            "units": units,
            "exact": False, "unresolved": [name for name in names if any(p.endswith("_spritesheet.ron") for p in artifacts.required_names(report.targets[name]))]}


def source_files(*, root: Path | None = None, include_library: bool = True) -> dict[str, Path]:
    root = repo_root() if root is None else root
    files = {}
    directories = [RENDERER / name for name in ("ambition_sprite2d_renderer", "assets", "scripts")]
    if include_library:
        manifest = library_path(root)
        sprites = library(root)["producers"]["sprites"]
        directories.extend(manifest.parent / path for path in sprites.get("sources", []))
        for catalog in sprites.get("character_catalogs", ()):
            directories.append(root / relative(catalog))
        files[manifest.relative_to(root).as_posix()] = manifest
    for directory in directories:
        for path in ([directory] if directory.is_file() else directory.rglob("*")):
            if path.is_file() and not any(part in ("__pycache__", ".cache", ".venv", "build", ".profiles") for part in path.parts) and path.suffix != ".pyc":
                files[path.relative_to(root).as_posix()] = path
    for name in ("pyproject.toml", "uv.lock"):
        path = RENDERER / name
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path
    return files


def _canonical_toolchain(chain: dict) -> dict:
    if "packages" not in chain:
        return chain
    # An import path can list the same package more than once.
    versions = sorted({tuple(entry) for entry in chain["packages"]})
    return {**chain, "packages": [list(entry) for entry in versions]}


def toolchain_changed(recipe: dict, chain: dict) -> bool:
    """Whether another toolchain drew this recipe. A recipe with `fonts` names
    the font files its render used, so other installed fonts do not count: two
    machines seldom have the same set."""
    recorded = recipe["toolchain"]
    if recorded == chain:
        return False
    recorded, chain = _canonical_toolchain(recorded), _canonical_toolchain(chain)
    if "fonts" in recipe and "fonts" in recorded and "fonts" in chain:
        installed: dict[str, set] = {}
        for path, sha in chain["fonts"].items():
            installed.setdefault(Path(path).name, set()).add(sha)
        for name, sha in recipe["fonts"].items():
            if sha not in installed.get(name, ()) if sha else name in installed:
                return True
        recorded, chain = ({k: v for k, v in one.items() if k != "fonts"} for one in (recorded, chain))
    return recorded != chain


def toolchain() -> dict:
    fonts = {}
    for directory in (Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts"):
        for path in directory.rglob("*") if directory.is_dir() else []:
            if path.is_file():
                fonts[str(path)] = digest(path)
    return _canonical_toolchain({
        "python": platform.python_version(), "machine": platform.machine(),
        "packages": [[d.metadata["Name"], d.version] for d in importlib.metadata.distributions()],
        "fonts": fonts,
    })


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


#: Folders that a render listed only to check a name. The file that it used is
#: one of its `inputs`, so another file in the folder does not change it.
NAME_CHECK_LISTINGS = ("/data/overlays",)


def recipe_state(recipe: dict | None, files: dict[str, Path], chain: dict, hashes=None, *,
                 unit: str = "", count: dict[str, int] | None = None, first_change: bool = False) -> tuple[str, list[dict]]:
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
    if toolchain_changed(recipe, chain):
        changed.append({"code": "changed-toolchain", "scope": "shared"})
        if first_change:
            return "stale", changed
    if "listings" not in recipe:
        if recipe["membership"] != identity(sorted(files)):
            changed.append({"code": "changed-source-membership", "scope": "shared"})
            if first_change:
                return "stale", changed
    else:
        for directory, expected in recipe["listings"].items():
            if directory.endswith(NAME_CHECK_LISTINGS):
                continue
            if identity(listing(files, directory)) != expected:
                changed.append({"code": "changed-listing", "path": directory,
                                "scope": "direct" if direct_input(unit, directory, count) else "shared"})
                if first_change:
                    return "stale", changed
    if "policy" in recipe and recipe["policy"] != target_policy(unit.removeprefix("target:")):
        changed.append({"code": "changed-policy", "scope": "direct"})
        if first_change:
            return "stale", changed
    for fact, expected in recipe.get("facts", {}).items():
        from .authoring.texel_density import HEIGHT_FACT, catalog_heights
        actual = catalog_heights().get(fact.removeprefix(HEIGHT_FACT)) if fact.startswith(HEIGHT_FACT) else None
        if actual != expected:
            changed.append({"code": "changed-fact", "path": fact, "scope": "direct"})
            if first_change:
                return "stale", changed
    for name in recipe.get("absent", ()):
        if name in files:
            changed.append({"code": "added-input", "path": name,
                            "scope": "direct" if direct_input(unit, name, count) else "shared"})
            if first_change:
                return "stale", changed
    for name, expected in recipe["inputs"].items():
        path = files.get(name)
        actual = hashes.file(path) if hashes is not None and path else digest(path) if path else None
        if actual != expected:
            direct = direct_input(unit, name, count)
            changed.append({"code": "changed-input", "path": name, "scope": "direct" if direct else "shared",
                            **({} if direct or count is None else {"readers": count.get(name, 0)})})
            if first_change:
                return "stale", changed
    return ("stale", changed) if changed else ("current", [])

def listing(files: dict[str, Path], directory: str) -> list[str]:
    """The names in `directory` of the source snapshot, which holds exactly the
    source `files` (what `read_record.directories` listed in it)."""
    prefix = directory.rstrip("/") + "/"
    return sorted({name[len(prefix):].split("/", 1)[0] for name in files if name.startswith(prefix)})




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
            hashes[name], _size = copy_digest(source, target)
        yield root, hashes




def pack_parents(report) -> dict[str, str]:
    from .yaml_io import safe_load
    value = safe_load((RENDERER / "ambition_sprite2d_renderer/data/pack_plan.yaml").read_text())
    stems = {stem for group in value["runtime_groups"] for stem in value["groups"][group]}
    full = TIERS["full"]
    paths = {f"{full}/{stem}_spritesheet.yaml" for stem in stems}
    owners = {}
    shared = shared_part_owners()
    for name, target in report.targets.items():
        for logical in definition(target)["required"]:
            if logical in paths:
                owners[logical] = "target:" + shared.get(name, name)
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
    inputs = {name: digest(path) for name, path in sources.items() if name.endswith(("/authoring/ultrapack.py", "/authoring/packer.py", "/authoring/rectangle_layout.py", "/data/pack_plan.yaml", "/publication.py", "/publication_store.py"))}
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
        full = TIERS["full"]
        for unit, key in parents.items():
            for logical, member in store.bundle(key)["files"].items():
                if logical.startswith(full + "/"):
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
            command = [sys.executable, "-m", "ambition_sprite2d_renderer.authoring.ultrapack", "--from-rendered", str(work / full),
                "--out", str(out), "--state", str(state), "--runtime-only", "--scale", str(scale),
                "--min-frame-px", str(minimum), "--page-size", str(page_size), "--pack-plan", "ambition_sprite2d_renderer/data/pack_plan.yaml", "--jobs", "1"]
            stage_started = time.monotonic()
            done = subprocess.run(command, cwd=renderer, capture_output=True, text=True,
                                  env=dict(os.environ, PYTHONPATH=str(renderer), AMBITION_REPO_ROOT=str(snapshot),
                                           AMBITION_CONTENT_LIBRARY=library_path().relative_to(repo_root()).as_posix()))
            performance.event("coordinator.atlas_tier", stage_started, tier=tier)
            performance.relay(done.stderr)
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


def _history_hints(store, keys):
    """Read a bounded window of manifest tails in bundle ID order."""
    def read(key):
        try:
            return store.history_unit_hint(key)
        except OSError:
            return None

    readers = 8
    keys = iter(keys)
    sample = list(islice(keys, readers))
    started = time.monotonic()
    hints = list(map(read, sample))
    # Fast tail reads cost less than task submission.
    parallel = len(sample) == readers and time.monotonic() - started >= 0.001
    yield from zip(sample, hints)
    if not parallel:
        yield from ((key, read(key)) for key in keys)
        return

    with ThreadPoolExecutor(max_workers=readers) as workers:
        while batch := list(islice(keys, 64)):
            yield from zip(batch, workers.map(read, batch))


def _unselected_targets(names, targets, selected):
    """Keep targets with no selected bundle or claimed product path."""
    return [
        name for name in names
        if not selected["bundles"].get("target:" + name)
        and not any(path in selected["files"] for path in definition(targets[name])["required"])
    ]


def select_reusable(store, selected, names, sources, chain, hashes, mode):
    """Prefer selected bundles, then the first usable historical ID per unit.

    Scan history at most once, only if a unit still needs a bundle. Keep one
    historical manifest at a time, even when no matching recipe exists.
    With LOOSE, a unit with no current bundle gets the historical one with the
    fewest changed inputs, if none of them is the unit's own.
    """
    stats = {"selected_checked": 0, "history_checked": 0, "history_unrelated": 0, "history_invalid": 0,
             "history_reused": 0, "history_seconds": 0.0}
    count = None
    if mode in {BuildMode.LOOSE, BuildMode.POSSIBLY_STALE}:
        count = readers(store.bundle(key)["recipe"] for unit, key in selected["bundles"].items()
                        if unit.startswith("target:"))
    replacements = {}
    unresolved = {}
    kept_loose = 0
    checked = set()
    older: dict[str, list] = {}
    units_reading: dict[str, set] = {}

    def reuse(unit, key, manifest, state=None):
        nonlocal kept_loose
        recipe = manifest["recipe"]
        if manifest["unit"] != unit or recipe is None or recipe.get("quality") is not True:
            return False
        # Art accepted before the tier directories has paths that no reader opens.
        if any(path.startswith("sprites") and not path.startswith(tuple(root + "/" for root in TIERS.values()))
               for path in manifest["files"]):
            return False
        if state is None:
            state = recipe_state(recipe, sources, chain, hashes, unit=unit, count=count,
                                 first_change=mode != BuildMode.LOOSE)
        freshness, reasons = state
        if freshness != "current" and not (mode == BuildMode.LOOSE and stale_scope(reasons) == "shared"):
            return False
        if store._integrity(key, manifest, hashes=hashes):
            return False
        replacements[unit] = key
        kept_loose += int(freshness != "current")
        return True

    for name in names:
        unit = "target:" + name
        key = selected["bundles"].get(unit)
        if mode == BuildMode.FORCE:
            unresolved[unit] = name
            continue
        if mode == BuildMode.POSSIBLY_STALE and not key:
            continue
        if key:
            manifest = store.bundle(key)
            checked.add(key)
            stats["selected_checked"] += 1
            state = None
            if mode == BuildMode.POSSIBLY_STALE:
                state = recipe_state(manifest["recipe"], sources, chain, hashes, unit=unit, count=count)
                if not mode.includes(state[0], stale_scope(state[1])) or store._integrity(key, manifest, hashes=hashes):
                    continue
            if reuse(unit, key, manifest, state):
                continue
        unresolved[unit] = name

    if unresolved and mode != BuildMode.FORCE:
        started = time.monotonic()
        unchecked = (key for key in store.historical_keys() if key not in checked)
        for key, hint in _history_hints(store, unchecked):
            stats["history_checked"] += 1
            if hint is not None and hint not in unresolved:
                stats["history_unrelated"] += 1
                continue
            try:
                manifest = store.bundle(key, cache=False)
            except (ValueError, OSError):
                stats["history_invalid"] += 1
                continue
            unit = manifest["unit"]
            if unit not in unresolved:
                continue
            state = None
            if mode == BuildMode.LOOSE:
                recipe = manifest["recipe"]
                if recipe is None or recipe.get("quality") is not True:
                    continue
                for path in recipe.get("inputs", ()):
                    units_reading.setdefault(path, set()).add(unit)
                # The readers of each input are known after the scan.
                state = recipe_state(recipe, sources, chain, hashes, unit=unit)
                if state[0] != "current":
                    older.setdefault(unit, []).append((len(state[1]), key, state[1]))
                    continue
            if reuse(unit, key, manifest, state):
                del unresolved[unit]
                stats["history_reused"] += 1
                if not unresolved:
                    break
        reading = {path: len(units) for path, units in units_reading.items()}
        for path, few in (count or {}).items():
            reading[path] = max(few, reading.get(path, 0))
        for unit in older.keys() & unresolved.keys():
            for _changes, key, reasons in sorted(older[unit], key=lambda row: row[:2]):
                if any(reason["scope"] == "direct" and (reason["code"] == "changed-policy" or reason["code"] == "changed-fact"
                       or direct_input(unit, reason["path"], reading)) for reason in reasons):
                    continue
                shared = ("stale", [{**reason, "scope": "shared"} for reason in reasons])
                if reuse(unit, key, store.bundle(key, cache=False), shared):
                    del unresolved[unit]
                    stats["history_reused"] += 1
                    break
        stats["history_seconds"] = time.monotonic() - started
    return replacements, list(unresolved.values()), kept_loose, stats


def reusable_sheet(store, bundle, spec, sources, chain, original):
    """Get accepted sheet products when the changed input can be the job."""
    if not bundle or not spec["target"]["config_path"] or spec.get("companion"):
        return None
    manifest = store.bundle(bundle)
    recipe = manifest["recipe"] or {}
    sheet = recipe.get("sheet")
    if sheet is None or manifest["unit"] != "target:" + spec["target"]["name"]:
        return None
    config = Path(spec["target"]["config_path"]).relative_to(spec["root"]).as_posix()
    if sheet.get("config") != config or config not in recipe["inputs"] or config not in original:
        return None
    current = {**recipe, "inputs": {**recipe["inputs"], config: original[config]}}
    state, _ = recipe_state(current, sources, chain, unit=manifest["unit"], first_change=True)
    if state != "current":
        return None
    root = store.root.absolute() / "bundles" / bundle
    files = {}
    for path, logical in sheet["members"].items():
        row = manifest["files"][logical]
        files[path] = {"source": str(root / relative(row["path"])),
                       "sha256": row["sha256"], "bytes": row["bytes"]}
    return {"sheet": sheet, "files": files}


def build(scope=None, requested=(), *, force=False, jobs=1, publish=True, loose=False,
          missing_only=False, possibly_stale_only=False, receipt=None) -> dict:
    """Publish the targets of `scope`. A target is rebuilt unless an accepted
    bundle is current. With `loose`, a bundle stale only for shared reasons
    (`stale_scope`) is kept too: it stays possibly stale until a strict build."""
    enter_budget()
    build_started = time.monotonic()
    mode = BuildMode.from_flags(loose=loose, missing_only=missing_only,
                                possibly_stale_only=possibly_stale_only, force=force)
    names, report = names_in(scope, requested, receipt=receipt)
    owners = shared_part_owners()
    companions = {primary: companion for companion, primary in owners.items()}
    names = [name for name in names if name not in owners]
    performance.event("coordinator.discovery", build_started, targets=len(names))
    if report.failures and not requested:
        raise ValueError(f"Target discovery failed: {report.failures}")
    store = Store(store_root())
    if receipt is not None:
        receipt.store = store
    selected = store.selected()
    maintain_atlases = not requested and mode not in {BuildMode.MISSING, BuildMode.POSSIBLY_STALE}
    if maintain_atlases:
        atlas_owners = set(pack_parents(report).values())
        if any("target:"+name in atlas_owners for name in names):
            for unit in atlas_owners:
                name = unit.removeprefix("target:")
                name = owners.get(name, name)
                if name not in names and "target:" + name not in selected["bundles"]:
                    names.append(name)
    candidates = _unselected_targets(names, report.targets, selected) if missing_only else names
    replacements, pending, kept_loose = {}, [], 0
    hashes = None
    if candidates or maintain_atlases:
        started = time.monotonic()
        sources, chain = source_files(), toolchain()
        from .products import Digests
        hashes = Digests(RENDERER / ".cache/publication-inputs.json")
        performance.event("coordinator.inputs", started, source_files=len(sources), digest_cache_entries=len(hashes.cache))
        started = time.monotonic()
        replacements, pending, kept_loose, lookup_stats = select_reusable(
            store, selected, candidates, sources, chain, hashes, mode)
        performance.event("coordinator.reuse", started, **lookup_stats, pending=len(pending),
                          reused=len(replacements), manifest_cache_bytes=store._cache_bytes)
    if receipt is not None:
        receipt.include(f"target:{name}" for name in names)
        for unit in receipt.units:
            name = unit.removeprefix("target:")
            if owner := owners.get(name):
                receipt.record(unit, "shared", owner=f"target:{owner}")
            elif unit in replacements or (missing_only and unit in selected["bundles"]):
                receipt.record(unit, "reused", reused=replacements.get(unit, selected["bundles"].get(unit)))
            elif name not in pending:
                receipt.record(unit, "skipped")
    # Only units scheduled for rendering need a size estimate.
    sizes = {name: sum(member["bytes"] for member in store.bundle(selected["bundles"]["target:" + name])["files"].values())
             for name in pending if "target:" + name in selected["bundles"]}
    pending.sort(key=lambda name: -sizes.get(name, 0))
    print(f"art: {len(names)} targets, {len(pending)} builds, {len(replacements)} current"
          + (f" ({kept_loose} kept possibly stale: only shared code changed; a build without --loose renders them)" if kept_loose else ""),
          file=sys.stderr, flush=True)
    failures: list[str] = []
    failed_names = set()
    if pending:
        started = time.monotonic()
        with source_snapshot(sources) as (snapshot, original):
            performance.event("coordinator.snapshot", started, source_files=len(original))
            snapshot_renderer = snapshot / RENDERER.relative_to(repo_root())
            snapshot_sources = {path: snapshot / path for path in original}
            budget_source = (RENDERER / "ambition_sprite2d_renderer/publication_budget.py").relative_to(repo_root()).as_posix()
            def render(name):
                started = time.monotonic()
                target = report.targets[name]
                with tempfile.TemporaryDirectory(prefix="ambition-art-build-") as temporary:
                    work = Path(temporary)
                    spec = worker_spec(target, snapshot, work, repo_root())
                    if companion := companions.get(name):
                        spec["companion"] = worker_spec(report.targets[companion], snapshot, work / "companion", repo_root())
                    if mode != BuildMode.FORCE:
                        reused = reusable_sheet(store, selected["bundles"].get("target:" + name),
                                                spec, snapshot_sources, chain, original)
                        if reused:
                            spec["reuse_sheet"] = reused
                    command = [sys.executable, "-m", "ambition_sprite2d_renderer.publication_worker", json.dumps(spec)]
                    profile = os.environ.get("AMBITION_ART_PROFILE_DIR")
                    if profile:
                        Path(profile).mkdir(parents=True, exist_ok=True)
                        command = [sys.executable, "-m", "kernprof", "-l", "-o", str(Path(profile) / (name + ".lprof")),
                                   "-m", "ambition_sprite2d_renderer.publication_worker", json.dumps(spec)]
                    performance.event("coordinator.worker_launch", build_started, target=name)
                    done = subprocess.run(command,
                        cwd=snapshot_renderer, env=dict(os.environ, PYTHONPATH=str(snapshot_renderer), AMBITION_REPO_ROOT=str(snapshot),
                                                       AMBITION_CONTENT_LIBRARY=library_path().relative_to(repo_root()).as_posix()),
                        capture_output=True, text=True)
                    performance.relay(done.stderr)
                    if done.returncode:
                        raise ValueError(f"{name}: {done.stderr[-4000:]}\n{done.stdout[-1000:]}")
                    result = json.loads((work / "result.json").read_text())
                    validation_started = time.monotonic()
                    validate_metadata(result["files"], repo_root())
                    performance.event("coordinator.validate_metadata", validation_started, target=name)
                    recipe = worker_recipe(result, original, chain, name, spec)
                    if budget_source in original and budget_source not in recipe["inputs"]:
                        recipe["orchestration"][budget_source] = original[budget_source]
                    accept_started = time.monotonic()
                    key = store.accept("target:" + name, {k: (Path(v[0]), v[1], v[2]) for k,v in result["files"].items()}, recipe)
                    performance.event("coordinator.accept", accept_started, target=name, files=len(result["files"]))
                    performance.event("coordinator.target", started, target=name)
                    return name, key, time.monotonic() - started
            with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
                futures = {pool.submit(render, name): name for name in pending}
                try:
                    for index, future in enumerate(as_completed(futures), 1):
                        try:
                            name, key, seconds = future.result()
                            replacements["target:" + name] = key
                            if receipt is not None:
                                receipt.record("target:" + name, "built", bundle=key)
                            print(f"art: [{index}/{len(pending)}] {name} {seconds:.1f} s", file=sys.stderr, flush=True)
                        except (ValueError, OSError) as error:
                            failed_names.add(futures[future])
                            failures.append(str(error))
                            if receipt is not None:
                                receipt.record("target:" + futures[future], "failed", error=error)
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
        started = time.monotonic()
        replacements.update(build_packs(store, candidate, report, sources, chain, mode=mode, hashes=hashes))
        performance.event("coordinator.atlases", started)
    if hashes is not None:
        started = time.monotonic()
        shared, unshared = wardrobes.build(store, candidate, sources, chain, mode=mode, state_of=recipe_state, hashes=hashes)
        replacements.update(shared)
        for wardrobe, error in unshared.items():
            failures.append(error)
            print(f"art: FAILED wardrobe {wardrobe}: {error}", file=sys.stderr, flush=True)
            # A member has no part table without its wardrobe, so its new
            # bundle is not published.
            unit = "wardrobe:" + wardrobe
            if unit in selected["bundles"]:
                replacements[unit] = selected["bundles"][unit]
            for name in wardrobes.members()[wardrobe]:
                replacements.pop("target:" + name, None)
                failed_names.add(name)
        performance.event("coordinator.wardrobes", started)
        hashes.save()
    if not publish:
        return {"exact": True, "bundles": replacements,
                "files": sorted({logical for key in replacements.values() for logical in store.bundle(key)["files"]})}
    started = time.monotonic()
    retired = {f"target:{alias}" for alias, owner in owners.items() if f"target:{owner}" in replacements}
    retired |= wardrobes.without_members(store, selected["bundles"] | replacements)
    if maintain_atlases:
        keep = failed_names | {alias for alias, owner in owners.items() if owner in failed_names}
        for name in keep:
            unit = f"target:{name}"
            if unit in selected["bundles"]:
                replacements[unit] = selected["bundles"][unit]
    published = publish_sprites(store, replacements, selected, replace=maintain_atlases,
                                only_missing=missing_only, retired=retired,
                                observe=receipt.selected if receipt is not None else None)
    performance.event("coordinator.publish", started, bundles=len(published["bundles"]))
    performance.event("coordinator.total", build_started, targets=len(names), pending=len(pending), failures=len(failures))
    # The targets that built are published; the ones that failed keep their
    # previous bundle, and the run reports them.
    if failures:
        raise ValueError(f"{len(failures)} target build(s) failed; the others were published.\n" + "\n".join(failures))
    return published


def inventory(*, deep=False, requested=None, include_atlases=True) -> dict:
    from .products import Digests
    report = discover()
    scope = library()["producers"]["sprites"]["collection"]
    declared = policy()["collections"].get(scope, {})
    exclusions = declared.get("except", {}) if isinstance(declared, dict) else {}
    sources, chain = source_files(), toolchain()
    hashes = Digests(RENDERER / ".cache/publication-inputs.json", deep=deep)
    store = Store(store_root())
    selected = store.selected()
    owners = shared_part_owners()
    count = readers(store.bundle(key)["recipe"] for uid, key in selected["bundles"].items() if uid.startswith("target:"))
    units = {}
    for name, target in report.targets.items():
        if requested is not None and name not in requested:
            continue
        unit = definition(target)
        if name in exclusions:
            unit["collection_exclusion"] = exclusions[name]
        key = selected["bundles"].get(unit["id"])
        manifest = store.bundle(key) if key else None
        if not key and name in owners:
            primary = selected["bundles"].get("target:" + owners[name])
            if primary:
                joined = store.bundle(primary)
                if name in (joined["recipe"] or {}).get("forms", {}):
                    key, manifest = primary, joined
        state, reasons = recipe_state(manifest["recipe"] if manifest else None, sources, chain, hashes,
                                      unit=manifest["unit"] if manifest else unit["id"], count=count)
        defects = [dict(defect, scope="direct") for defect in store._integrity(key, manifest, hashes=hashes)] if manifest else [{"code": "missing-bundle", "scope": "direct"}]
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
            if target.prop_role:
                unit["metadata"]["prop_role"] = target.prop_role
            source = target._inspection
            unit["source"] = source() if callable(source) else source
        except Exception as error:
            unit["source"] = {"state": "unavailable", "errors": [str(error)]}
        unit["receipt"] = None
        unit["bundle"] = key
        members = manifest["files"] if manifest else {}
        if manifest and (forms := (manifest["recipe"] or {}).get("forms")):
            members = {logical: members[logical] for logical in forms[name]}
        unit["publication"] = {"selected": bool(key), "files": members}
        if manifest:
            unit["required"] = sorted(set(unit["required"]) | {p.removeprefix(output_root + "/") for p,v in members.items() if p.startswith(output_root + "/") and v["role"] == "runtime"})
        unit["accepted_effects"] = None
        if manifest and unit.get("semantic_effects"):
            from .yaml_io import safe_load
            published_effects = set()
            for logical, member in members.items():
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
            has_tier = any(p.startswith(TIERS[tier] + "/") for p in members)
            unit["status"]["tiers"][tier] = {"state": state if has_tier else "missing", "missing": [], "components": {}}
        units[unit["id"]] = unit
    # A library with no atlas sources publishes no atlas.
    if include_atlases and units.keys().isdisjoint(pack_parents(report).values()):
        include_atlases = False
    for tier in TIERS if include_atlases else ():
        uid = "atlas:"+tier
        key = selected["bundles"].get(uid)
        manifest = store.bundle(key) if key else None
        state, reasons = recipe_state(manifest["recipe"] if manifest else None, sources, chain, hashes, unit=uid, count=count)
        defects = [dict(d, scope="direct") for d in store._integrity(key, manifest, hashes=hashes)] if manifest else [{"code": "missing-bundle", "scope": "direct"}]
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
            "failures": list(report.failures),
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
    shared = shared_part_owners()
    replacements = {}
    for name in names:
        if name in shared:
            primary = selected["bundles"].get("target:" + shared[name])
            if primary and name in (store.bundle(primary)["recipe"] or {}).get("forms", {}):
                continue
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
                full = TIERS["full"]
                if not logical.startswith(full + "/"):
                    continue
                other = TIERS[tier] + logical[len(full):]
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
    parser.add_argument("--density-report", type=Path, help="write the character texture density CSV without a build")
    parser.add_argument("--audit", action="store_true")
    cleanup = parser.add_mutually_exclusive_group()
    cleanup.add_argument("--storage-report", action="store_true", help="measure storage by retention reason")
    cleanup.add_argument("--gc", action="store_true", help="plan offline cleanup, with per-bundle details for --json")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--dry-run", action="store_true")
    action.add_argument("--apply", action="store_true", help="remove unused data from an offline store")
    parser.add_argument("--grace-days", type=int)
    parser.add_argument("--share-selected-pngs", action="store_true",
                        help="share repeated PNG bytes in the selected bundles")
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--json", action="store_true", help="print a query result or a build receipt as JSON")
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
    if args.density_report:
        from .density_audit import report
        report(repo_root() / args.density_report)
        return 0
    if args.apply and not args.gc:
        parser.error("--apply requires --gc")
    if not (args.gc or args.storage_report) and (args.dry_run or args.grace_days is not None):
        parser.error("cleanup options require --gc or --storage-report")
    if args.gc or args.storage_report:
        from .publication_gc import collect
        if any((args.target, args.scope, args.plan, args.check, args.audit, args.worker, args.reference,
                args.force, args.list, args.list_outputs, args.share_selected_pngs, args.adopt_existing,
                args.resolve_layout, args.missing_only, args.loose, args.only_possibly_stale, args.deep)):
            parser.error("--gc operates on the whole store and cannot accompany a build or query")
        try:
            report = collect(Store(store_root()), apply=args.apply, days=7 if args.grace_days is None else args.grace_days)
        except (ValueError, OSError, KeyError, TypeError) as error:
            print(f"art publication cleanup: {error}", file=sys.stderr)
            return 1
        if not args.json:
            del report["bundles"], report["objects"]
        print(json.dumps(report, indent=2))
        return 0
    if args.worker:
        return _worker(json.loads(args.worker))
    if args.reference:
        return reference(args.target)
    try:
        if args.share_selected_pngs:
            print(json.dumps(Store(store_root()).share_selected_pngs(), sort_keys=True))
            return 0
        elif args.audit:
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
                print("\n".join(sorted({p.removeprefix(TIERS["full"] + "/") for u in result["units"].values() for p in u["required"]})))
                return int(not result["complete"])
            if args.plan:
                status = inventory(deep=args.deep, requested={unit["target"] for unit in result["units"].values()}, include_atlases=False)
                result["would_build"] = []
                for uid, unit in result["units"].items():
                    unit["status"] = status["units"][uid]["status"]
                    if mode.includes(unit["status"]["state"], unit["status"]["scope"]):
                        result["would_build"].append(unit["target"])
        else:
            if args.json and not args.resolve_layout:
                receipt = BuildReceipt("sprites", (f"target:{name}" for name in args.target), mode.value)
                return receipt.run(lambda receipt: build(
                    args.scope, args.target, force=args.force, jobs=args.jobs, loose=args.loose,
                    missing_only=args.missing_only, possibly_stale_only=args.only_possibly_stale, receipt=receipt))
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
