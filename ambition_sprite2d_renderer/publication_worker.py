"""Produce and validate one complete target from an immutable source snapshot."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from . import artifacts, performance, publication_review, wardrobes
from .authoring import recolour
from .publication_policy import policy, target_policy
from .publication_store import TIERS, copy_digest, identity, relative, write_json


def target_spec(target, root: Path, repo: Path) -> dict:
    return {"name": target.name, "kind": target.kind, "category": target.category,
            "module_path": target.module_path, "lineup_row": getattr(target, "_lineup_row", False),
            "config_path": str(root / target._config_path.relative_to(repo)) if target._config_path else None}



def worker_spec(target, snapshot: Path, work: Path, repo: Path) -> dict:
    """The exact parameters that can affect a target's published products."""
    return {"target": target_spec(target, snapshot, repo), "root": str(snapshot), "work": str(work),
            "static_prop": policy()["static_props"].get(target.name),
            "tiers": getattr(target, "publication_tiers", list(TIERS)),
            "output_root": getattr(target, "publication_root", "sprites"),
            # Found here: a worker that listed the residents would depend on all of them.
            "wardrobe_member": any(target.name in names for names in wardrobes.members().values())}


def worker_recipe(result, original, chain, name, spec):
    """Keep the observed output dependencies and separate coordinator evidence.

    A module the worker actually reads stays an input. The coordinator is
    evidence only when it is not one of those reads. Older recipes retain
    their original strict input sets; there is no inferred legacy equivalence.
    """
    inputs = {path: original[path] for path in result["reads"] if path in original}
    for path, sha in original.items():
        if path.endswith(("/publication_worker.py", "/publication_policy.py", "/artifacts.py",
                          "/publication_store.py", "/library.json", "/quality.py")):
            inputs[path] = sha
    orchestration = {path: sha for path, sha in original.items() if path.endswith("/publication.py") and path not in inputs}
    listings = {row["path"]: identity(row["members"]) for row in result["directories"]}
    recipe = {"inputs": inputs, "listings": listings, "absent": result.get("absent", []),
            "policy": target_policy(name), "toolchain": chain, "quality": True,
            "tiers": spec["tiers"], "orchestration": orchestration}
    if result.get("facts"):
        recipe["facts"] = result["facts"]
    if "forms" in result:
        recipe["forms"] = result["forms"]
    if "sheet" in result:
        recipe["sheet"] = result["sheet"]
    return recipe


def _input_record(root: Path) -> dict:
    from . import read_record

    return {"reads": [Path(path).relative_to(root).as_posix() for path in read_record.recorded() or ()],
            "directories": read_record.directories(), "absent": read_record.absent(),
            "facts": read_record.facts()}


def _merge_inputs(root: Path, record: dict) -> None:
    from . import read_record

    read_record.merge([str(root / path) for path in record["reads"]],
                      record["directories"], record["absent"], record.get("facts"))


def _worker(spec: dict) -> int:
    started = time.monotonic()
    from . import read_record
    root, work = Path(spec["root"]), Path(spec["work"])
    read_record.start(root, [work, root / "tools/ambition_sprite2d_renderer/generated"])
    files, sheet = _render_products(spec, work)
    forms = {}
    if spec.get("looks"):
        forms[spec["target"]["name"]] = sorted(files)
        token = recolour.sheet_of_the_base.set(work / "render")
        try:
            for look in spec["looks"]:
                own, _ = _render_products(look, Path(look["work"]))
                # The looks of one character read the same masks.
                forms[look["target"]["name"]] = sorted(own)
                files.update(own)
        finally:
            recolour.sheet_of_the_base.reset(token)
    if companion := spec.get("companion"):
        other, _ = _render_products(companion, Path(companion["work"]))
        if overlap := files.keys() & other.keys():
            raise ValueError(f"Both forms produce {sorted(overlap)}")
        names = spec["target"]["name"], companion["target"]["name"]
        form_members = dict(zip(names, (set(files), set(other)), strict=True))
        files.update(other)
        look = Path(files[f"{TIERS['full']}/{names[1]}_parts.ron"][0])
        if part_look_base(look) != names[0]:
            share_part_products(files, names, work / "shared")
        for name, members in form_members.items():
            members &= files.keys()
            for directory in TIERS.values():
                logical = f"{directory}/{name}_parts.ron"
                if logical in members:
                    table = Path(files[logical][0])
                    members.update(f"{directory}/{page}" for page in artifacts.references(table))
            forms[name] = sorted(members)
    result = {"files": files, **_input_record(root)}
    if forms:
        result["forms"] = forms
    elif sheet:
        result["sheet"] = sheet
    write_json(work / "result.json", result)
    performance.event("worker.total", started, target=spec["target"]["name"], category=spec["target"]["category"], files=len(files), inputs=len(result["reads"]))
    return 0


def _sheet_key(target) -> str | None:
    if target.kind != "config" or getattr(target, "_lineup_row", False):
        return None
    try:
        # Keep dictionary order. Actor metadata can emit fields in this order.
        encoded = json.dumps(target._job.for_sheet().to_dict(), allow_nan=False)
    except (ValueError, TypeError):
        return None
    return hashlib.sha256(encoded.encode()).hexdigest()


def _restore_sheet(rendered: Path, reuse: dict) -> bool:
    try:
        for name, row in reuse["files"].items():
            dest = rendered / relative(name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if copy_digest(Path(row["source"]), dest) != (row["sha256"], row["bytes"]):
                raise ValueError(f"Changed sheet member: {name}")
    except (OSError, ValueError):
        if rendered.exists():
            shutil.rmtree(rendered)
        return False
    return True


def _render_products(spec: dict, work: Path) -> tuple[dict, dict | None]:
    started = time.monotonic()
    from . import read_record
    target = read_record._one_target(spec["target"])
    performance.event("worker.load", started, target=target.name)
    rendered = work / "render"
    stage_started = time.monotonic()
    sheet = None
    if key := _sheet_key(target):
        root = Path(spec["root"])
        loaded = _input_record(root)
        # Record any reads of the raw config during sheet production.
        read_record.start(root, [Path(spec["work"]), root / "tools/ambition_sprite2d_renderer/generated"])
        reuse = spec.get("reuse_sheet")
        reused = bool(reuse and reuse["sheet"]["job"] == key and _restore_sheet(rendered, reuse))
        if reused:
            evidence = reuse["sheet"]["evidence"]
            _merge_inputs(root, evidence)
        else:
            target.render_sheet(rendered)
            evidence = _input_record(root)
        _merge_inputs(root, loaded)
        config = target._config_path.relative_to(root).as_posix()
        if not read_record.opened(config):
            sheet = {"job": key, "config": config, "evidence": evidence}
    else:
        target.render_sheet(rendered)
        reused = False
    performance.event("worker.sheet", stage_started, target=target.name, reused=reused)
    sheet_paths = {path for path in rendered.rglob("*") if path.is_file()} if sheet else set()
    if target.supports_portraits:
        stage_started = time.monotonic()
        if sheet:
            portraits = work / "portraits"
            target.render_portraits(portraits)
            for path in portraits.rglob("*"):
                if path.is_file():
                    dest = rendered / path.relative_to(portraits)
                    if dest.exists():
                        raise ValueError(f"{target.name}: sheet and portraits both write {dest.name}")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    path.rename(dest)
        else:
            target.render_portraits(rendered)
        performance.event("worker.portraits", stage_started, target=target.name)
    stage_started = time.monotonic()
    members = artifacts.collect(target, rendered)
    from PIL import Image
    from .image_io import configure_generated_image_reads, settle_png
    from .quality import part_flipbook_claims, sheet_page_claims
    configure_generated_image_reads()
    # The packer settles the edges of its own pages, one frame at a time.
    packed = {page.resolve() for claims in (sheet_page_claims(rendered), part_flipbook_claims(rendered))
              for pages in claims.values() for page in pages}
    for path in set(members.values()):
        if path.suffix == ".png":
            with Image.open(path) as image:
                image.verify()
            if path.resolve() not in packed:
                settle_png(path)
    output_root = spec.get("output_root", "sprites")
    full_root = TIERS["full"] if output_root == "sprites" else output_root
    files = {full_root + "/" + name: [str(path), "runtime", "full"] for name, path in members.items()}
    if spec.get("static_prop"):
        canonical = rendered / f"{target.name}_canonical_transparent.png"
        if not canonical.is_file():
            raise ValueError(f"Missing static prop product: {canonical}")
        settle_png(canonical)
        files[f"{TIERS['full']}/props/{spec['static_prop']}.png"] = [str(canonical), "runtime", "full"]
    if spec.get("wardrobe_member"):
        # The wardrobe stage publishes the part table of this character.
        for logical, row in files.items():
            if wardrobes.is_member_table(logical, target.name):
                row[1] = wardrobes.MEMBER_ROLE
    runtime_sources = {Path(row[0]).resolve() for row in files.values()}
    review = publication_review.compact(rendered, work / "review", runtime_sources)
    for path, (name, published) in review.items():
        if path.parent.name != recolour.LOOKS:
            files[f"review/{name}"] = [str(published), "review", "full"]
    if sheet and not spec.get("static_prop") and output_root == "sprites":
        table = rendered / f"{target.name}_spritesheet.ron"
        if table.is_file() and artifacts.drawn_from_parts(table.read_text()):
            # A review file has its published form in a sheet that is used again.
            local = {path: path.relative_to(rendered).as_posix() for path in sheet_paths if path.resolve() in runtime_sources}
            local |= {published: name for path, (name, published) in review.items() if path in sheet_paths}
            sheet["members"] = {local[Path(row[0])]: name for name, row in files.items() if Path(row[0]) in local}
            if len(sheet["members"]) != len(local):
                sheet = None
        else:
            sheet = None
    else:
        sheet = None
    performance.event("worker.collect", stage_started, target=target.name, files=len(files))
    if output_root == "sprites" and any(tier != "full" for tier in spec["tiers"]):
        from .quality import (VARIANTS, SheetSource, build_sheet_variant,
            build_parts_variant, build_portrait_variant, resize_png, portrait_claims, sheet_page_claims,
            part_flipbook_claims, publish_source_quality_target)
        full = work / "assets" / TIERS["full"]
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
            stage_started = time.monotonic()
            dest = work / "assets" / TIERS[tier]
            if target.kind == "config" and (not sheets or any(sheets.values())):
                # A painted generator sheet is drawn again at the tier's scale;
                # one drawn from parts has no page to draw, and its tiers are
                # its record scaled and its parts downsampled, as below.
                publish_source_quality_target(target, variant, dest)
            else:
                for ron in sheets:
                    source_sheet = SheetSource.load(ron)
                    try:
                        build_sheet_variant(source_sheet, dest / ron.relative_to(full), variant,
                                            texels_per_unit=target.texels_per_unit)
                    finally:
                        source_sheet.close()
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
            performance.event("worker.quality", stage_started, target=target.name, tier=tier)
    return files, sheet


def part_look_base(table: Path) -> str | None:
    """The base of a table that holds only the parts a look changes. Its pages
    need no shared layout: the game draws the base parts from the base pages."""
    from .core.equivalence import parse_ron

    over = parse_ron(table.read_text()).get("over")
    return over["base"] if over else None


def share_part_products(files: dict, names: tuple[str, str], stage: Path) -> None:
    """Replace each pair of private tables and their pages with a shared layout."""
    from .authoring.part_page_sharing import write_layout

    for tier, directory in TIERS.items():
        tables = [f"{directory}/{name}_parts.ron" for name in names]
        if not any(name in files for name in tables):
            if tier == "full":
                raise ValueError(f"Missing part tables for {', '.join(names)}")
            continue
        inputs = [Path(files.pop(name)[0]) for name in tables]
        for table in inputs:
            for page in artifacts.references(table):
                files.pop(f"{directory}/{page}")
        binaries = tuple(f"/{name.removesuffix('.ron')}.bin" for name in tables)
        for name in list(files):
            if name.startswith("__prepared/sprite_parts/") and name.endswith(binaries):
                del files[name]
        output = stage / directory
        write_layout(*inputs, output)
        files.update({f"{directory}/{path.name}": [str(path), "runtime", tier] for path in output.iterdir()})


def validate_metadata(files: dict, repo: Path) -> None:
    roots = sorted({str(Path(row[0]).parent) for logical, row in files.items()
                    if row[1] == "runtime" and logical.endswith("_spritesheet.ron")})
    if not roots:
        return
    # The game's own parser is an extra check, run only when a built validator
    # is already there. Art never waits on cargo: without it the check is not
    # run, and the game's loader still reports metadata it cannot read.
    binary = Path(os.environ.get("AMBITION_ART_CONTENT_BIN", repo / "target/debug/ambition_content"))
    if not binary.is_file():
        print(f"art: Rust metadata check not run (no {binary})", file=sys.stderr)
        return
    # A validator from before the last change of the format refuses good art.
    built = binary.stat().st_mtime
    sources = [path for crate in ("ambition_sprite_part_format", "ambition_sprite_sheet")
               for path in (repo / "crates" / crate / "src").rglob("*.rs")]
    if any(path.stat().st_mtime > built for path in sources):
        print(f"art: Rust metadata check not run ({binary} is older than the sheet format)", file=sys.stderr)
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



if __name__ == "__main__":
    sys.exit(_worker(json.loads(sys.argv[1])))
