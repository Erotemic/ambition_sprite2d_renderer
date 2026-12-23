"""Record source files read by one isolated render worker.

The worker starts recording before it loads its target. This includes shared
art and modules loaded at import time. The publication owner copies these
sources before it starts the worker.

An optional input is a path the render asked about (``Path.exists``,
``is_file``, ``os.path.isfile``): it changes the result by being there or
not. A present one is recorded as a read; an absent one as an ``a`` line,
so the file appearing later makes the render stale. No audit event reports a
``stat``, so ``start`` wraps ``os.stat`` and ``os.lstat`` (the import system
calls ``posix.stat`` directly and is not seen).
"""

from __future__ import annotations

import importlib
import json
import os
import stat as _stat
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Iterable

#: Set by the publish: the directory that gets `<target>.reads`.
READS_ENV = "AMBITION_SPRITE_READS_DIR"

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC

_files: set[str] | None = None
_opened: set[str] = set()
_dirs: set[str] | None = None
_absent: set[str] | None = None
_root = ""
_excluded: tuple[str, ...] = ()
_hooked = False
_raw_lstat = os.lstat
#: Values that the render took from a file which holds many unrelated ones.
_facts: dict[str, Any] = {}
#: Name of each font file the render asked for, with its digest (None: absent).
_fonts: dict[str, str | None] = {}
#: The render could use a font that no hook reports.
_fonts_unknown = False
#: Set while an observation resolves its path: `realpath` stats each part.
_observing_now = threading.local()


def _relative(path: object) -> str | None:
    if path is None or isinstance(path, int):
        return None
    try:
        real = os.path.realpath(os.fsdecode(path))
    except (TypeError, ValueError):
        return None
    if not real.startswith(_root + os.sep):
        return None
    if any(real == prefix or real.startswith(prefix + os.sep) for prefix in _excluded):
        return None
    parts = real.split(os.sep)
    if "__pycache__" in parts or ".venv" in parts or real.endswith((".py", ".pyc")):
        return None
    return os.path.relpath(real, _root)


def _from_the_import_system() -> bool:
    frame = sys._getframe(2)
    while frame is not None:
        if frame.f_code.co_filename.startswith("<frozen importlib"):
            return True
        frame = frame.f_back
    return False


def _hook(event: str, args: tuple) -> None:
    global _fonts_unknown
    if event == "subprocess.Popen" and _files is not None:
        _fonts_unknown = True
    if _files is None or _dirs is None or getattr(_observing_now, "busy", False):
        return
    _observing_now.busy = True
    try:
        _observe(event, args)
    finally:
        _observing_now.busy = False


def _observe(event: str, args: tuple) -> None:
    if event == "open":
        path, mode, flags = args
        if mode is not None:
            if any(char in mode for char in "wax+"):
                return
        elif flags & _WRITE_FLAGS:
            return
        if (rel := _relative(path)) is not None and os.path.isfile(os.path.join(_root, rel)):
            _files.add(rel)
            _opened.add(rel)
    elif event in ("os.listdir", "os.scandir"):
        # The import system lists each package directory it searches. That
        # is the code, which the static import closure keys.
        if _from_the_import_system():
            return
        if (rel := _relative(args[0])) is not None:
            _dirs.add(rel)


def _observing(stat):
    """``stat`` that also records the source path it was asked about: a
    regular file as read, a missing path as absent. Not re-entered:
    resolving the path (``os.path.realpath``) calls ``lstat`` itself."""
    def observed(path, *args, **kwargs):
        if getattr(_observing_now, "busy", False) or _files is None or isinstance(path, int) or kwargs.get("dir_fd") is not None:
            return stat(path, *args, **kwargs)
        try:
            result = stat(path, *args, **kwargs)
        except FileNotFoundError:
            _note(path, absent=True)
            raise
        if _stat.S_ISREG(result.st_mode):
            _note(path, absent=False)
        return result
    observed.__wrapped__ = stat
    return observed


def _note(path, *, absent: bool) -> None:
    _observing_now.busy = True
    try:
        rel = _relative(path)
    finally:
        _observing_now.busy = False
    if rel is None or _files is None or _absent is None:
        return
    (_absent if absent else _files).add(rel)


def start(root: Path, excluded: Iterable[Path]) -> None:
    """Record from now on, in this process. An audit hook cannot be removed,
    so a process records at most one target's render."""
    global _files, _dirs, _absent, _root, _excluded, _hooked, _fonts_unknown
    _root = os.path.realpath(root)
    _excluded = tuple(os.path.realpath(path) for path in excluded)
    _files, _dirs, _absent = set(), set(), set()
    _opened.clear()
    _facts.clear()
    _fonts.clear()
    _fonts_unknown = False
    if not _hooked:
        _watch_fonts()
        sys.addaudithook(_hook)
        os.stat = _observing(os.stat)
        os.lstat = _observing(os.lstat)
        _hooked = True


def _watch_fonts() -> None:
    """Record the font files that Pillow opens (in C, so no audit event tells),
    and an SVG with text that the system fonts can draw."""
    from PIL import ImageFont

    load = ImageFont.FreeTypeFont.__init__

    def observed(self, font=None, *args, **kwargs):
        name = None if font is None or hasattr(font, "read") else Path(os.fsdecode(font)).name
        try:
            load(self, font, *args, **kwargs)
        except OSError:
            if name:
                _fonts.setdefault(name, None)
            raise
        if name:
            from .publication_store import digest
            _fonts[name] = digest(Path(os.fsdecode(self.path)))
    ImageFont.FreeTypeFont.__init__ = observed

    try:
        import resvg_py
    except ImportError:
        return
    draw = resvg_py.svg_to_bytes

    def drawn(*args, **kwargs):
        global _fonts_unknown
        text = kwargs.get("svg_string") or (args[0] if args else None)
        if not kwargs.get("skip_system_fonts") and (not isinstance(text, str) or "<text" in text):
            _fonts_unknown = True
        return draw(*args, **kwargs)
    drawn.__wrapped__ = draw
    resvg_py.svg_to_bytes = drawn


def fonts() -> dict[str, str | None] | None:
    """The font files the render used, or None when it could use any."""
    if _fonts_unknown or any(name in sys.modules for name in ("matplotlib.font_manager", "cairosvg", "cairo")):
        return None
    return dict(sorted(_fonts.items()))


def facts() -> dict[str, Any]:
    return dict(sorted(_facts.items()))


def fact(name: str, read) -> Any:
    """``read()``, recorded as this one value and not as the files it reads.

    A catalog holds the values of a thousand characters: a new line of dialogue
    for one of them must not make the art of the others stale."""
    busy = getattr(_observing_now, "busy", False)
    _observing_now.busy = True
    try:
        value = read()
    finally:
        _observing_now.busy = busy
    if _files is not None:
        _facts[name] = value
    return value


def _modules() -> set[str]:
    """The renderer's Python files that this process imported, relative to
    the repository."""
    if not _root:
        return set()
    renderer = os.path.realpath(Path(__file__).resolve().parents[1])
    out = set()
    for module in list(sys.modules.values()):
        file = getattr(module, "__file__", None)
        if not file:
            continue
        real = os.path.realpath(file)
        parts = real.split(os.sep)
        if (
            real.endswith(".py")
            and real.startswith(renderer + os.sep)
            and real.startswith(_root + os.sep)
            and ".venv" not in parts
        ):
            out.add(os.path.relpath(real, _root))
    return out


def recorded() -> list[str] | None:
    """The files this process has recorded so far, as absolute paths, or
    None when it does not record (`provenance` keeps them as the render's inputs)."""
    if _files is None:
        return None
    return sorted(os.path.join(_root, rel) for rel in _files | _modules())


def opened(path: str) -> bool:
    """Return whether the current stage opened this repository-relative file."""
    return path in _opened


def absent() -> list[str]:
    """The source paths the render asked about that were not there, relative
    to the repository: each one appearing makes the render stale."""
    if _absent is None:
        return []
    def missing(rel: str) -> bool:
        try:
            _raw_lstat(os.path.join(_root, rel))
        except OSError:
            return True
        return False
    return sorted(rel for rel in list(_absent) if missing(rel))


def directories() -> list[dict]:
    """The directory membership that a recorded publication used."""
    return [{"path": rel, "members": sorted(os.listdir(os.path.join(_root, rel)))}
            for rel in sorted(_dirs or ()) if os.path.isdir(os.path.join(_root, rel))]


def merge(files: list[str], directories: list[dict], absent: Iterable[str] = (),
          facts: dict | None = None, fonts: dict | None = None) -> None:
    """Add the input observations of a rendering worker. Without ``fonts`` it
    could have used any font."""
    global _fonts_unknown
    if _files is None or _dirs is None or _absent is None:
        return
    _facts.update(facts or {})
    _fonts.update(fonts or {})
    _fonts_unknown = _fonts_unknown or fonts is None
    _absent.update(absent)
    for path in files:
        rel = _relative(path)
        if rel:
            _files.add(rel)
        elif path.endswith(".py") and os.path.realpath(path).startswith(_root + os.sep):
            _files.add(os.path.relpath(os.path.realpath(path), _root))
    for item in directories:
        _dirs.add(item["path"])


def exclude(path: Path) -> None:
    global _excluded
    _excluded = (*_excluded, os.path.realpath(path))


def write(path: Path) -> None:
    """Write the record: `f <file>`, `d <directory>` and `a <absent path>`
    lines, relative to the repository, sorted. Written whole, then moved
    into place."""
    files, dirs = sorted((_files or set()) | _modules()), sorted(_dirs or ())
    text = ("".join(f"f {rel}\n" for rel in files) + "".join(f"d {rel}\n" for rel in dirs)
            + "".join(f"a {rel}\n" for rel in absent()))
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".partial")
    partial.write_text(text)
    partial.replace(path)




def _one_target(spec: dict) -> Any:
    """The one target `spec` names, built as discovery builds it, from its own
    module or config only."""
    from .registry import discovery

    if spec["kind"] == "config" and spec.get("lineup_row"):
        lineup = discovery._discover_faction_lineup(Path(spec["config_path"]))
        if spec["name"] not in lineup:
            raise SystemExit(f"{spec['config_path']} has no lineup row {spec['name']!r}")
        return lineup[spec["name"]]
    if spec["kind"] == "config":
        return discovery.Target.from_config(
            config_path=Path(spec["config_path"]), category=spec["category"]
        )
    dotted = spec["module_path"]
    stem = dotted.rsplit(".", 1)[-1]
    module = importlib.import_module(dotted)
    if isinstance(getattr(module, "TARGETS", None), dict):
        built = discovery._build_module_targets(module, stem, spec["category"], dotted, [])
        for target in built:
            if target.name == spec["name"]:
                return target
        raise SystemExit(f"{dotted} defines no target {spec['name']!r}")
    return discovery._build_module_target(module, stem, spec["category"], dotted, module.render)




