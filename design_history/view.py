"""One character's lineage as a record: each era with its commit, the target
that draws it, who made the commit, who wrote its generator, and its still if
the cache has one. The `character` command prints it and the art inspector
shows it on an asset page."""

from __future__ import annotations

from pathlib import Path

from .attribution import attribute, curated
from .authorship import Blamer, era_generator
from .characters import CatalogRow, era_ids, lineage_targets, visual_eras, visually_reviewed
from .stills import cached_reference
from .store import Commit, commit_info, git


def lineage_view(
    name: str, spec: dict, *, store: Path | None, cache: Path | None, blamer: Blamer | None,
    current: set[str], ledger: dict | None = None, include_attribution: bool = True,
    catalog: dict[str, CatalogRow] | None = None, local: Path | None = None,
) -> dict:
    """The record of lineage `name`. With no `store`, or an era commit that is
    not in it, the era keeps its commit and label only (`in_store: false`).
    With no `blamer`, no generator authorship is measured. Disable
    `include_attribution` to read commits and cached images without the model
    timeline. A recorded origin includes its commit attribution."""
    timeline = None

    def read_commit(revision: str) -> Commit | None:
        for repo in dict.fromkeys((store, local)):
            if repo is None:
                continue
            sha = git(repo, "rev-parse", "--verify", "-q", f"{revision}^{{commit}}", check=False).strip()
            if sha:
                return commit_info(repo, sha)
        return None

    def pin(info: Commit) -> dict:
        nonlocal timeline
        if timeline is None:
            from .models import from_store

            timeline = blamer.timeline if blamer is not None else from_store(store or local, ledger or {}, cache)
        found = attribute(info, ledger or {}, timeline)
        return {"models": list(found.models), "basis": found.basis, "note": found.note, "label": found.label()}

    def milestone(era: dict) -> dict:
        pick = era.get("pick", spec.get("pick"))
        row = {
            "commit": str(era["commit"]),
            "label": era.get("label", ""),
            "note": era.get("note", ""),
            "ids": era_ids(name, spec, era),
            "in_store": False,
            "pick": pick,
        }
        for field in ("review", "revision_of"):
            if field in era:
                row[field] = era[field]
        info = read_commit(row["commit"])
        if info:
            sha = info.sha
            row.update({
                "in_store": True,
                "sha": sha,
                "date": info.date,
                "subject": info.subject,
            })
            if include_attribution:
                row["pin"] = pin(info)
                drawn = sorted({a.models[0] for (c, _), a in curated().items() if c == sha})
                if drawn:
                    row["drawn_by"] = drawn
            if blamer is not None:
                target, files, how = era_generator(blamer.repo(sha), sha, blamer.prefix(sha) or "", spec, era, current)
                row["target"] = target
                row["generator"] = blamer.authorship(sha, files, how).as_dict()
            if cache is not None:
                still, state = cached_reference(cache, sha, row["ids"], pick)
                row["still"] = str(still) if still else None
                row["render"] = state
        return row

    eras = [
        dict(milestone(leader), revisions=[milestone(item) for item in revisions])
        for leader, revisions in visual_eras(spec)
    ]
    character_id = spec.get("character_id")
    character = catalog.get(character_id) if character_id and catalog else None
    origin = None
    if revision := spec.get("art_origin"):
        origin = {"commit": str(revision)}
        if info := read_commit(origin["commit"]):
            origin.update(sha=info.sha, date=info.date, pin=pin(info))
    return {
        "lineage": name,
        "character_id": character_id,
        "name": (character.display_name if character else None) or spec.get("name") or character_id or name,
        "summary": spec.get("summary", ""),
        "art_origin": origin,
        "targets": lineage_targets(spec),
        "current_targets": [t for t in lineage_targets(spec) if t in current],
        "split_from": spec.get("split_from", []),
        "continues": spec.get("continues"),
        "reviewed": visually_reviewed(spec),
        "milestone_count": len(spec.get("eras") or ()),
        "eras": eras,
    }
