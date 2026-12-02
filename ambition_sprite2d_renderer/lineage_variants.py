"""Render maintained lineage looks with the current authoring framework."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
from functools import lru_cache
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile

from .yaml_io import safe_load

ROOT = Path(__file__).resolve().parent
RECIPES = ROOT / 'data/lineage_variants.yaml'
OUT = ROOT.parent / 'generated/review/lineage_variants'


def recipes(path: Path = RECIPES) -> dict:
    return safe_load(path.read_text())['variants']


def select(book: dict, names: list[str]) -> dict:
    if not names:
        return book
    found = {key: row for key, row in book.items() if key in names or row['lineage'] in names}
    unknown = set(names) - set(found) - {row['lineage'] for row in found.values()}
    if unknown:
        raise ValueError('Unknown lineage or variant: ' + ', '.join(sorted(unknown)))
    return found


@lru_cache(maxsize=64)
def _module_targets(stem: str) -> dict:
    from .registry.discovery import load_module_targets

    return {target.name: target for target in load_module_targets("characters", stem)}


def _source_path(source: dict) -> Path:
    path = (ROOT / source['path']).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError('Maintained source is not in the authoring package: ' + source['path'])
    return path


def source_target(source: dict):
    if source['kind'] == 'target':
        name = source['name']
        owner = source.get('module', name)
        try:
            targets = _module_targets(owner)
        except Exception as error:
            raise ValueError(f"Could not load module {owner!r}: {type(error).__name__}: {error}") from error
        target = targets.get(name)
        if target is None:
            raise ValueError(f"Current target is not registered in {owner!r}: {name}")
        target.canonical_stem(source.get('look'))
        return target
    if source['kind'] == 'config':
        from .registry.discovery import Target

        if 'look' in source:
            raise ValueError('A canonical look needs a registered target')
        return Target.from_config(config_path=_source_path(source), category='characters')
    raise ValueError('Unknown maintained render source: ' + str(source['kind']))


def _source_route(source: dict, root: Path) -> dict:
    if source['kind'] == 'rig':
        path = _source_path(source)
        if not path.name.endswith('.rig.json') or 'look' in source:
            raise ValueError('A review rig needs a .rig.json document')
        return {'kind': 'rig', 'name': path.name.removesuffix('.rig.json'),
                'rig_path': path.relative_to(root).as_posix()}

    from .publication_worker import target_spec

    route = target_spec(source_target(source), Path(), root)
    if source.get('look') is not None:
        route['look'] = source['look']
    return route


def render(key: str, row: dict, out: Path) -> dict:
    result = dict(row, id=key)
    try:
        route = _source_route(row['source'], ROOT.parent)
        destination = out / key
        destination.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='lineage-', dir=out) as scratch:
            source = _canonical_image(route, ROOT.parent, Path(scratch))
            image, _ = _install_still(source, destination)
        result.update(state='ready', target=route['name'], image=str(image.resolve()))
    except Exception as error:
        result.update(state='failed', failure=f'{type(error).__name__}: {error}')
    return result


def _canonical_image(route: dict, root: Path, out: Path) -> Path:
    if route['kind'] == 'rig':
        from .authoring.rigdoc import RigDocument
        from .authoring.sheet_build import write_canonical

        rig = RigDocument.load(root / route['rig_path'])
        return write_canonical(route['name'], rig.rows(), rig.render_frame, out)

    from .authoring.canonical import draw_canonical_of
    from .read_record import _one_target

    spec = dict(route)
    if spec['config_path']:
        spec['config_path'] = str(root / spec['config_path'])
    options = {'look': route['look']} if 'look' in route else {}
    return draw_canonical_of(_one_target(spec), out, **options)


def _install_still(source: Path, destination: Path) -> tuple[Path, str]:
    from .publication_store import copy_digest

    destination.mkdir(parents=True, exist_ok=True)
    image = destination / source.name
    with tempfile.TemporaryDirectory(dir=destination, prefix=".still-") as scratch:
        temporary = Path(scratch) / source.name
        digest, _ = copy_digest(source, temporary)
        temporary.replace(image)
    return image.resolve(), digest


def _worker(spec: dict) -> int:
    from . import read_record

    root, work = Path(spec["root"]), Path(spec["work"])
    read_record.start(root, [work])
    route = spec["target"]
    image = _canonical_image(route, root, work)
    reads = [Path(path).relative_to(root).as_posix() for path in read_record.recorded()]
    value = {"image": image.name, "target": route["name"], "reads": reads,
             "directories": read_record.directories(), "absent": read_record.absent()}
    (work / "result.json").write_text(json.dumps(value), encoding="utf8")
    return 0


def _render_snapshot(key, row, route, work, renderer, snapshot, original, chain) -> dict:
    from .publication_store import identity

    try:
        work.mkdir()
        spec = {"root": str(snapshot), "work": str(work), "target": route}
        environment = dict(os.environ, AMBITION_REPO_ROOT=str(snapshot), PYTHONPATH=str(renderer),
                           PYTHONDONTWRITEBYTECODE="1")
        process = subprocess.run(
            [sys.executable, "-m", "ambition_sprite2d_renderer.lineage_variants", "--worker", json.dumps(spec)],
            cwd=renderer, env=environment, capture_output=True, text=True,
        )
        if process.returncode:
            raise RuntimeError(process.stderr.strip() or f"worker exited {process.returncode}")
        result = json.loads((work / "result.json").read_text())
        recipe = {
            "inputs": {name: original[name] for name in result["reads"]},
            "listings": {entry["path"]: identity(entry["members"]) for entry in result["directories"]},
            "absent": result["absent"],
            "toolchain": chain,
            "route": route,
        }
        return dict(row, id=key, state="ready", target=result["target"],
                    image=str(work / result["image"]), recipe=recipe)
    except (ValueError, OSError, RuntimeError, KeyError) as error:
        return dict(row, id=key, state="failed", failure=f"{type(error).__name__}: {error}")


def _prior_rows(path: Path) -> dict:
    try:
        return {row["id"]: row for row in json.loads(path.read_text())["variants"]}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def _retained_row(key, row, prior, route, files, chain, hashes, out) -> dict:
    from .publication import recipe_state

    rendered_source = prior.get("rendered_source", prior["source"])
    products = {name: prior[name] for name in ("image", "image_sha256", "recipe", "target") if name in prior}
    image = products.get("image")
    recipe = products.get("recipe")
    current = (
        rendered_source == row["source"]
        and image is not None
        and isinstance(products.get("image_sha256"), str)
        and Path(image).resolve().parent == (out / key).resolve()
        and route is not None and recipe is not None and recipe.get("route") == route
        and recipe_state(recipe, files, chain, hashes, first_change=True)[0] == "current"
        and hashes.file(Path(image)) == products.get("image_sha256")
    )
    if current:
        return dict(row, **products, id=key, state="ready")
    state = "failed" if prior.get("state") == "failed" and rendered_source == row["source"] else "stale"
    if state == "failed":
        products["failure"] = prior["failure"]
    return dict(row, **products, id=key, state=state, rendered_source=rendered_source)


def _resolve_routes(book, keys, root):
    routes, failures = {}, {}
    for key in keys:
        try:
            routes[key] = _source_route(book[key]["source"], root)
        except (ValueError, OSError) as error:
            failures[key] = dict(book[key], id=key, state="failed", failure=str(error))
    return routes, failures


def _render_selected(book, chosen, out, jobs, force):
    from .products import Digests
    from .publication import library_path, repo_root, source_files, source_snapshot, toolchain
    from .publication_store import identity

    out.mkdir(parents=True, exist_ok=True)
    path = out / "manifest.json"
    previous = _prior_rows(path)
    root = repo_root().resolve()
    manifest = library_path(root)
    include_library = manifest.is_file() and ROOT.is_relative_to(root)
    if not include_library:
        root = ROOT.parent
    files = source_files(root=root, include_library=include_library)
    chain = {"sha256": identity(toolchain())}
    routes, failures = _resolve_routes(book, chosen, root)
    hashes = Digests()
    pending = [key for key in chosen if key in routes and (
        force or key not in previous or
        _retained_row(key, book[key], previous[key], routes[key], files, chain, hashes, out)["state"] != "ready"
    )]
    updates = {key: failures[key] for key in chosen.keys() & failures.keys()}
    with tempfile.TemporaryDirectory(dir=out, prefix=".lineage-") as scratch:
        if pending:
            with source_snapshot(files) as (snapshot, original), ThreadPoolExecutor(max_workers=jobs) as pool:
                renderer = snapshot / ROOT.parent.relative_to(root)
                futures = {
                    pool.submit(_render_snapshot, key, chosen[key], routes[key], Path(scratch) / key,
                                renderer, snapshot, original, chain): key
                    for key in pending
                }
                for future in as_completed(futures):
                    key = futures[future]
                    updates[key] = future.result()
        with (out / ".lineages.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            latest = _prior_rows(path)
            if pending or latest != previous:
                files = source_files(root=root, include_library=include_library)
                hashes = Digests()
            rows = _write_review(path, book, chosen, routes, latest, updates, files, chain, hashes)
    print(f"Maintained variant report: {path}", file=sys.stderr)
    return [row for row in rows if row["id"] in chosen]


def _write_review(path, book, chosen, routes, prior, updates, files, chain, hashes):
    from .publication_store import write_json

    out = path.parent
    for key, row in updates.items():
        if row["state"] == "ready":
            image, digest = _install_still(Path(row["image"]), out / key)
            row.update(image=str(image), image_sha256=digest)
        print(f"{key}: {row['state']}", file=sys.stderr)
    latest = prior | updates
    rows = []
    for key in sorted(latest.keys() & book.keys()):
        record = latest[key]
        # The input check also covers each retained variant's source owner.
        route = routes.get(key) if key in chosen else (record.get("recipe") or {}).get("route")
        rows.append(_retained_row(key, book[key], record, route, files, chain, hashes, out))
    if rows != list(prior.values()) or not path.is_file():
        write_json(path, _report(rows))
    return rows


def _report(rows) -> dict:
    return {"schema": "ambition.maintained_lineage_variants.v1", "variants": rows,
            "scope": "Current authored render sources. Historical refs are optional provenance, not render inputs."}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, epilog="The repository wrapper accepts --archive-reference as its first argument for archive research.")
    parser.add_argument('names', nargs='*', help='lineage names or variant ids; default: all maintained variants')
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--plan', action='store_true', help='resolve current sources without rendering')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--force', action='store_true', help='Draw the selected variants again')
    parser.add_argument('--jobs', type=int, choices=range(1, 7), default=2)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--worker', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker:
        return _worker(json.loads(args.worker))
    try:
        book = recipes()
        chosen = select(book, [] if args.all else args.names)
    except ValueError as error:
        parser.error(str(error))
    rows = []
    if args.plan:
        for key, row in chosen.items():
            result = dict(row, id=key)
            try:
                result.update(state='available', target=_source_route(row['source'], ROOT.parent)['name'])
            except (ValueError, OSError) as error:
                result.update(state='failed', failure=str(error))
            rows.append(result)
    else:
        rows = _render_selected(book, chosen, args.out.resolve(), args.jobs, args.force)
    rows.sort(key=lambda row: row['id'])
    report = _report(rows)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        failed = sum(row['state'] == 'failed' for row in rows)
        stale = sum(row['state'] == 'stale' for row in rows)
        print(f"{len(rows)} maintained variants, {failed} failures, {stale} stale")
    return int(any(row['state'] in {'failed', 'stale'} for row in rows))


if __name__ == '__main__':
    raise SystemExit(main())
