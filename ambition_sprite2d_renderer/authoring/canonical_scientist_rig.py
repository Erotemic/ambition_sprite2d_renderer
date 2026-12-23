"""Prepare rigs from the scientist SVGs and clip builder."""

from __future__ import annotations

import hashlib
import importlib.util
import inspect
from functools import lru_cache
import sys
from pathlib import Path
from types import ModuleType

from .. import read_record
from .rigdoc import RigDocument

ROOT = Path(__file__).resolve().parents[2]
BUILDER_PATH = ROOT / "scripts" / "build_scientist_fighter_rigs.py"
EXPECTED_SCHEMA = "canonical-svg-rig-v3"

_SVG_NAMES = {
    "patent_clerk": "patent-clerk.svg",
    "carl_stargan": "carl-stargan.svg",
    "noether": "noether.svg",
}
_RIG_NAMES = {
    "patent_clerk": "patent_clerk_side.rig.json",
    "carl_stargan": "carl_stargan_side.rig.json",
    "noether": "noether_side.rig.json",
}


def svg_path(character: str) -> Path:
    try:
        filename = _SVG_NAMES[character]
    except KeyError as ex:
        raise KeyError(f"unknown canonical scientist fighter {character!r}") from ex
    return ROOT / "assets" / filename


def rig_path(character: str) -> Path:
    try:
        filename = _RIG_NAMES[character]
    except KeyError as ex:
        raise KeyError(f"unknown canonical scientist fighter {character!r}") from ex
    return (
        ROOT
        / "ambition_sprite2d_renderer"
        / "targets"
        / "characters"
        / "rigged"
        / character
        / filename
    )


def _revision(path: Path) -> tuple[int, int, int]:
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size


def source_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def builder_sha256(character: str) -> str:
    motion = ROOT / "ambition_sprite2d_renderer" / "targets" / "characters" / f"{character}_motion.py"
    read_record.merge([str(BUILDER_PATH), str(motion)], [])
    hashes = source_sha256(BUILDER_PATH) + source_sha256(motion)
    return hashlib.sha256(hashes.encode("ascii")).hexdigest()


def _native_resvg_importable() -> bool:
    """Whether native publication output can be preferred on this machine."""
    try:
        import resvg_py
    except (ImportError, ModuleNotFoundError):
        return False
    svg_to_bytes = getattr(resvg_py, "svg_to_bytes", None)
    return callable(svg_to_bytes) and inspect.isbuiltin(inspect.unwrap(svg_to_bytes))


@lru_cache(maxsize=8)
def _load_doc_cached(path: Path, revision: tuple[int, int, int]) -> RigDocument:
    del revision
    return RigDocument.load(path)


def _read_projection(path: Path) -> RigDocument | None:
    try:
        return _load_doc_cached(path, _revision(path))
    except (ValueError, OSError, AttributeError):
        return None


def _status(character: str, doc: RigDocument | None) -> tuple[bool, str]:
    source = svg_path(character)
    if not source.exists():
        return False, f"missing canonical SVG: {source}"
    if doc is None:
        return False, f"missing or invalid generated rig: {rig_path(character)}"
    provenance = doc.data.get("build_provenance")
    if not isinstance(provenance, dict):
        return False, "generated rig has no native-renderer provenance"
    if provenance.get("schema") != EXPECTED_SCHEMA:
        return False, f"unexpected rig provenance schema: {provenance.get('schema')!r}"
    if provenance.get("builder_sha256") != builder_sha256(character):
        return False, "clip builder changed after the rig was generated"
    renderer = provenance.get("renderer")
    if renderer not in {"resvg_py", "cairosvg"}:
        return False, f"rig was built by unsupported renderer: {renderer!r}"
    if renderer == "cairosvg" and _native_resvg_importable():
        return False, "review-only CairoSVG rig can be rebuilt by available native resvg_py"
    if not provenance.get("renderer_version"):
        return False, "rig does not record the SVG renderer version"
    if provenance.get("svg_sha256") != source_sha256(source):
        return False, "canonical SVG changed after the rig was generated"
    if provenance.get("part_order") != "svg-document":
        return False, "generated rig does not preserve canonical SVG document order"
    return True, "current"


def rig_status(character: str) -> tuple[bool, str]:
    """Report the stored projection's state without changing it."""
    return _status(character, _read_projection(rig_path(character)))


def _load_builder() -> ModuleType:
    if not BUILDER_PATH.exists():
        raise FileNotFoundError(BUILDER_PATH)
    spec = importlib.util.spec_from_file_location(
        "_ambition_scientist_fighter_rig_builder",
        BUILDER_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import rig builder from {BUILDER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    exec(compile(BUILDER_PATH.read_bytes(), str(BUILDER_PATH), "exec"), module.__dict__)
    return module


@lru_cache(maxsize=8)
def _compile_rig(character: str, svg_hash: str, builder_hash: str, native_renderer: bool) -> RigDocument:
    del svg_hash, builder_hash, native_renderer
    builder = _load_builder()
    try:
        character_spec = builder.SPECS[character]
    except (AttributeError, KeyError) as ex:
        raise RuntimeError(f"builder has no specification for {character!r}") from ex
    return RigDocument(builder.build_document(character_spec), source_path=rig_path(character))


def load_scientist_rig(character: str) -> RigDocument:
    """Load a current rig. Prepare an in-memory rig when the stored one is stale."""
    doc = _read_projection(rig_path(character))
    current, _ = _status(character, doc)
    if current and doc is not None:
        return doc
    return _compile_rig(character, source_sha256(svg_path(character)), builder_sha256(character), _native_resvg_importable())
