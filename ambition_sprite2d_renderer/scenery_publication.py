"""Publish selected scene and terrain products with the shared bundle store.

    python -m ambition_sprite2d_renderer.scenery_publication --theme art --skin art
    python -m ambition_sprite2d_renderer.scenery_publication --missing-only

`--missing-only` keeps every product that is already published, stale and
partial ones too, as the sprite publication's flag does. With no `--theme` or
`--skin` it selects every scene, skin and sky part, so it builds only what is
not published at all."""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from . import publication
from .build_selection import BuildMode
from .content_library import owns_scenery, quality_role
from .products import describe, Digests, variant_directory
from .publication_receipt import BuildReceipt
from .publication_store import Store, identity


#: The kinds of product this module draws, and the command that draws each.
#: A sky part is drawn by `backgrounds parts`, which draws all the parts at
#: once; the unit keeps only its own files.
SCENERY_KINDS = ('theme', 'skin', 'sky')


def _command(prefix, name, output):
    if prefix == 'skin':
        return ['terrain', 'draw', '--out-dir', str(output), name]
    if prefix == 'sky':
        return ['backgrounds', 'parts', '--out-dir', str(output)]
    return ['backgrounds', 'draw', '--jobs', '1', '--out-dir', str(output), name]


def every_unit(definitions):
    """Every scenery product that this module can draw for the selected library."""
    return [uid for uid in definitions if uid.split(':', 1)[0] in SCENERY_KINDS and owns_scenery(uid.split(':', 1)[1])]


def _draw(uid, plan, renderer, snapshot, work):
    """Draw one unit and return the files to accept from its work folder."""
    prefix, name = uid.split(':', 1)
    output = work / 'runtime/full' / plan['root']
    environment = dict(os.environ, PYTHONPATH=str(renderer), AMBITION_REPO_ROOT=str(snapshot),
                       AMBITION_CONTENT_LIBRARY=publication.library_path().relative_to(publication.repo_root()).as_posix(),
                       AMBITION_GENERATION_ROOT=str(work / 'runtime/full'),
                       AMBITION_ART_PROVENANCE_ROOT=str(work / 'provenance'))
    module, *arguments = _command(prefix, name, output)
    subprocess.run([sys.executable, '-m', 'ambition_sprite2d_renderer.' + module, *arguments],
                   cwd=renderer, env=environment, check=True, stdout=sys.stderr)
    files = {}
    from PIL import Image
    from .image_io import settle_png
    for relative in plan['required']:
        path = output / relative
        with Image.open(path) as image:
            image.verify()
        settle_png(path)
        files[plan['root'] + '/' + relative] = (path, 'runtime', 'full')
    if plan['tiers']:
        from .quality import VARIANTS, resize_png, resampling_for_variant
        for variant in VARIANTS:
            tier = quality_role(variant.suffix)
            for relative in plan['required']:
                logical = variant_directory(plan['root'], tier) + '/' + relative
                path = work / 'runtime' / tier / logical
                resize_png(output / relative, path, variant.nominal_scale,
                           min_px=variant.min_frame_px, resampling=resampling_for_variant(variant))
                files[logical] = (path, 'runtime', tier)
    for path in (work / 'provenance').rglob('*.json'):
        files['review/provenance/' + path.relative_to(work / 'provenance').as_posix()] = (path, 'review', 'full')
    return files


def selection(units, store, selected, sources, chain, hashes, *, receipt=None):
    definitions, warnings = describe({})
    units = list(dict.fromkeys(units or every_unit(definitions)))
    if receipt is not None:
        receipt.include(units)
    unknown = set(units) - set(every_unit(definitions))
    if unknown or (not units and warnings):
        error = f"Unknown scenery products: {sorted(unknown)}. {warnings}"
        if receipt is not None:
            for uid in unknown:
                receipt.record(uid, 'refused', error=error)
        raise ValueError(error)
    count = publication.readers(store.bundle(key)["recipe"] for uid, key in selected["bundles"].items()
                                if uid.split(":", 1)[0] in SCENERY_KINDS)
    status = {}
    for uid in units:
        plan = definitions[uid]
        paths = [plan['root'] + '/' + name for name in plan['required']]
        key = selected['bundles'].get(uid)
        if not key:
            state = 'partial' if any(path in selected['files'] for path in paths) else 'missing'
            status[uid] = (state, None)
            continue
        state, reasons = publication.recipe_state(store.bundle(key)['recipe'], sources, chain, hashes, unit=uid, count=count)
        defects = store.integrity(key, hashes=hashes)
        if defects:
            state = 'partial' if any(defect['code'] == 'missing' for defect in defects) else 'stale'
            status[uid] = (state, 'direct')
        else:
            status[uid] = (state, publication.stale_scope(reasons) if state == 'stale' else None)
    return definitions, status


def publish_scenery(store, replacements, selected, *, missing_only, observe=None):
    if missing_only:
        return store.publish(replacements, selected, only_missing=True, observe=observe)
    bundles = selected['bundles'] | replacements
    claimed = {logical for key in replacements.values() for logical, item in store.bundle(key)['files'].items()
               if item['role'] == 'runtime'}
    old_owners = {selected['files'][logical]['unit'] for logical in claimed if logical in selected['files']}
    for owner in sorted(old_owners - replacements.keys()):
        if owner.startswith('producer:variants:'):
            # The scene publishes native tiers with its full-size source.
            del bundles[owner]
        elif owner == 'producer:backgrounds':
            key = bundles[owner]
            legacy = store.bundle(key)
            files = {logical: (store.root / 'bundles' / key / item['path'], item['role'], item['tier'])
                     for logical, item in legacy['files'].items()
                     if item['role'] != 'runtime' or logical not in claimed}
            if any(role == 'runtime' for _, role, _ in files.values()):
                bundles[owner] = store.accept(owner, files, legacy['recipe'], parents=legacy['parents'],
                                              roots=legacy.get('roots'))
            else:
                del bundles[owner]
    return store.publish(bundles, selected, replace=True, observe=observe)


def build(units, *, missing_only=False, jobs=1, loose=False, possibly_stale_only=False,
          force=False, query=None, as_json=False, receipt=None):
    """Inspect or publish selected scene, terrain, and sky bundles."""
    mode = BuildMode.from_flags(loose=loose, missing_only=missing_only,
                                possibly_stale_only=possibly_stale_only, force=force)
    if query == "check":
        mode.check()
    store = Store(publication.store_root())
    if receipt is not None:
        receipt.store = store
    selected = store.selected()
    hashes = Digests(publication.RENDERER / ".cache/publication-inputs.json")
    sources, chain = publication.source_files(), publication.toolchain()
    definitions, status = selection(units, store, selected, sources, chain, hashes, receipt=receipt)
    pending = [uid for uid, (state, scope) in status.items() if mode.includes(state, scope)]
    if query:
        hashes.save()
        if as_json:
            print(json.dumps({'states': {uid: {'state': state, 'scope': scope} for uid, (state, scope) in status.items()},
                              'would_build': pending}, indent=1))
        else:
            for uid, (state, scope) in status.items():
                label = 'possibly stale' if scope == 'shared' else state
                print(f"{'*' if uid in pending else ' '} {uid}: {label}")
        return int(query == 'check' and bool(pending))
    if receipt is not None:
        for uid in status.keys() - set(pending):
            key = selected['bundles'].get(uid)
            receipt.record(uid, 'reused' if key else 'skipped', reused=key)
    if not pending:
        print('scenery: no selected products need generation')
        hashes.save()
        if receipt is not None:
            receipt.selected(selected, selected, cut='read')
        return selected
    replacements = {}
    with (publication.source_snapshot(sources) as (snapshot, original),
          tempfile.TemporaryDirectory(prefix='ambition-scenery-') as temporary):
        renderer = snapshot / publication.RENDERER.relative_to(publication.repo_root())
        recipe = {'inputs': original, 'membership': identity(sorted(original)), 'toolchain': chain, 'scenery': True}
        with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
            drawn = {uid: pool.submit(_draw, uid, definitions[uid], renderer, snapshot, Path(temporary) / str(index))
                     for index, uid in enumerate(pending)}
            try:
                for uid, future in drawn.items():
                    try:
                        files = future.result()
                        key = store.accept(uid, files, dict(recipe, tiers=definitions[uid]['tiers']),
                                           roots=['backgrounds', 'room_dressing'])
                        replacements[uid] = key
                        if receipt is not None:
                            receipt.record(uid, 'built', bundle=key)
                    except (ValueError, OSError, subprocess.CalledProcessError) as error:
                        if receipt is not None:
                            receipt.record(uid, 'failed', error=error)
                        raise
            except BaseException:
                # A failed draw stops the run: drop the draws not yet started.
                for future in drawn.values():
                    future.cancel()
                raise
    published = publish_scenery(store, replacements, selected, missing_only=missing_only,
                                observe=receipt.selected if receipt is not None else None)
    hashes.save()
    return published


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--theme', action='append', default=[])
    parser.add_argument('--skin', action='append', default=[])
    parser.add_argument('--sky', action='append', default=[])
    parser.add_argument('--only-missing', '--missing-only', dest='missing_only', action='store_true',
                        help='keep every published product, stale and partial ones too; with no --theme, --skin or --sky, '
                             'select every scene, skin and sky part')
    parser.add_argument('--loose', action='store_true', help='keep bundles stale only through shared inputs')
    parser.add_argument('--only-possibly-stale', action='store_true', help='rebuild bundles stale only through shared inputs')
    parser.add_argument('--force', action='store_true', help='rebuild selected bundles even if current')
    queries = parser.add_mutually_exclusive_group()
    queries.add_argument('--plan', action='store_true', help='show what generation would select')
    queries.add_argument('--check', action='store_true', help='fail when selected bundles are missing or stale')
    parser.add_argument('--json', action='store_true', help='print a query result or a build receipt as JSON')
    parser.add_argument('--jobs', type=int, default=min(6, max(1, (os.cpu_count() or 2) // 2)),
                        help='draws at a time (each is its own process)')
    args = parser.parse_args(argv)
    units = [f'{kind}:{name}' for kind in SCENERY_KINDS for name in getattr(args, kind)]
    if not units and not any((args.missing_only, args.plan, args.check, args.force, args.loose, args.only_possibly_stale)):
        parser.error('select --theme, --skin or --sky, or pass a build selection or query')
    try:
        if args.json and not (args.check or args.plan):
            mode = BuildMode.from_flags(loose=args.loose, missing_only=args.missing_only,
                                        possibly_stale_only=args.only_possibly_stale, force=args.force)
            receipt = BuildReceipt('scenery', units, mode.value)
            return receipt.run(lambda receipt: build(
                units, missing_only=args.missing_only, jobs=args.jobs, loose=args.loose,
                possibly_stale_only=args.only_possibly_stale, force=args.force, receipt=receipt))
        result = build(units, missing_only=args.missing_only, jobs=args.jobs, loose=args.loose,
                       possibly_stale_only=args.only_possibly_stale, force=args.force,
                       query='check' if args.check else 'plan' if args.plan else None, as_json=args.json)
        return result if isinstance(result, int) else 0
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f'scenery publication: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
