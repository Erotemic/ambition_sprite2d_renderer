"""Make one still of a character as a given commit drew it.

The commit's own renderer code runs, in a scratch worktree OUTSIDE the
repository, through the renderer's ordinary ``canonical`` command. Nothing from
the old tree is copied back. The still lands in an ignored cache keyed by commit
and target, so asking twice costs nothing.
"""

from __future__ import annotations

import dataclasses
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from .store import SEGMENTS, Segment, git


def _allow_large_images() -> None:
    """Our own renders can be large (the GNU-ton boss's sheet is 180
    megapixels): Pillow's guard against hostile files does not apply."""
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None


def default_cache() -> Path:
    override = os.environ.get("AMBITION_DESIGN_HISTORY_CACHE")
    if override:
        return Path(override).expanduser()
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "ambition-design-history"


@dataclasses.dataclass
class Still:
    path: Path | None
    target_id: str | None
    #: Pixel identity of the drawn character (cropped to its alpha box), so two
    #: commits that drew the same character compare equal.
    pixel_hash: str | None
    failure: str = ""


class Worktrees:
    """One sparse worktree per history segment, moved between commits."""

    def __init__(self, store: Path, cache: Path, slot: str = ""):
        """`slot` names a set of worktrees, so that processes drawing at the
        same time each move their own."""
        self.store, self.cache, self.slot = store, cache, slot
        self._ready: set[str] = set()

    def _path(self, seg: Segment) -> Path:
        return self.cache / "worktrees" / (f"{self.slot}-{seg.name}" if self.slot else seg.name)

    def at(self, seg: Segment, sha: str) -> Path:
        """The renderer root of ``seg`` checked out at ``sha``."""
        path = self._path(seg)
        if seg.name not in self._ready:
            if not (path / ".git").exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                git(self.store, "worktree", "prune")
                git(self.store, "worktree", "add", "--detach", "--no-checkout", "-f", str(path), sha)
                if seg.prefix:
                    git(path, "sparse-checkout", "init", "--cone")
                    git(path, "sparse-checkout", "set", seg.prefix.rstrip("/"))
            self._ready.add(seg.name)
        git(path, "checkout", "-q", "--detach", "-f", sha)
        git(path, "clean", "-fdq", check=False)
        return path / seg.prefix.rstrip("/") if seg.prefix else path

    def remove(self) -> None:
        for seg in SEGMENTS:
            path = self._path(seg)
            if path.exists():
                git(self.store, "worktree", "remove", "--force", str(path), check=False)
        git(self.store, "worktree", "prune", check=False)


def pixel_hash(png: Path) -> str:
    from PIL import Image

    _allow_large_images()

    with Image.open(png) as image:
        from .progression import character_bbox

        image = image.convert("RGBA")
        box = character_bbox(image) or (0, 0, *image.size)
        cropped = image.crop(box)
        digest = hashlib.sha1(f"{cropped.size}".encode())
        digest.update(cropped.tobytes())
    return digest.hexdigest()[:16]


#: The renderer's package name changed once (the lab was promoted).
PACKAGES = ("ambition_sprite2d_renderer", "proc2d_character_lab")


def package_of(root: Path) -> str | None:
    return next((name for name in PACKAGES if (root / name).is_dir()), None)


def _run(python: str, root: Path, args: list[str], timeout: int | None = None, *, module: bool = True):
    timeout = timeout or int(os.environ.get("AMBITION_DESIGN_HISTORY_RENDER_TIMEOUT", "600"))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH="")
    command = [python]
    if module:
        package = package_of(root)
        if package == "proc2d_character_lab" and not (root / package / "__main__.py").is_file():
            package += ".cli"
        command += ["-m", package]
    return subprocess.run(
        [*command, *args],
        cwd=root, env=env, capture_output=True, text=True, errors="replace", timeout=timeout,
    )


def _import_problem(python: str, root: Path) -> str:
    """Check that Python can import the historical source tree."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH="")
    result = subprocess.run(
        [python, "-c", f"import {package_of(root)} as a; print(a.__file__)"],
        cwd=root, env=env, capture_output=True, text=True, errors="replace",
        timeout=int(os.environ.get("AMBITION_DESIGN_HISTORY_RENDER_TIMEOUT", "600")),
    )
    if result.returncode:
        return "cannot import the historical renderer: " + _tail(result)
    out = result.stdout.strip()
    if not out or not Path(out).resolve().is_relative_to(root.resolve()):
        return "the interpreter imports a different renderer than this commit's"
    return ""


def _png_in(directory: Path, target_id: str) -> Path | None:
    pngs = sorted(directory.glob("*.png"))
    exact = [p for p in pngs if p.stem.startswith(target_id)]
    return (exact or pngs or [None])[0]


#: The fast still, run in the commit's own tree: a character-generator target
#: draws its front three-quarter view (what its canonical would build a whole
#: rig for, about a minute); any other target draws its canonical with
#: ``canonical_render_only`` (no sheet: Wolfenstein 13 s, not 11 minutes).
#: Exit 3: this commit has neither, and the slower rungs run.
_FAST = r"""
import sys
from pathlib import Path
target_id, out, root = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]).resolve()
import ambition_sprite2d_renderer as package
if not Path(package.__file__).resolve().is_relative_to(root):
    sys.exit(5)
try:
    from ambition_sprite2d_renderer.registry.discovery import discover_all_targets
    from ambition_sprite2d_renderer.authoring.sheet_build import canonical_render_only
    from ambition_sprite2d_renderer.authoring.canonical import draw_canonical_of
except ImportError:
    sys.exit(3)
try:
    from ambition_sprite2d_renderer.cli.commands import _ALL_TARGETS as targets  # the CLI's own lookup
except Exception:
    report = discover_all_targets()
    targets = getattr(report, "targets", report)
target = targets.get(target_id)
if target is None:
    sys.exit(4)
specs = [Path(p) for p in (getattr(target, "data_sources", None) or getattr(target, "data", None) or []) if str(p).endswith(".chargen.yaml")]
if specs:
    try:
        from ambition_sprite2d_renderer.chargen.spec import CharacterSpec
        from ambition_sprite2d_renderer.chargen.sheets import render_view
        from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    except ImportError:
        specs = []
if specs:
    import yaml
    from ambition_sprite2d_renderer.chargen.spec import complete
    data = yaml.safe_load(specs[0].read_text())
    data.pop("game", None)  # a townsperson's game settings are not the drawing
    image = render_view(complete(data), VIEW_BY_KEY["front_3q"], px_per_cm=2.0)
    image.crop(image.getbbox()).save(out / f"{target_id}_chargen_front_3q.png")
else:
    with canonical_render_only():
        draw_canonical_of(target, out)
"""


def _rung_fast(python: str, root: Path, target_id: str, out: Path) -> str:
    if package_of(root) != "ambition_sprite2d_renderer":
        return "no fast still at this commit"
    result = _run(python, root, ["-c", _FAST, target_id, str(out), str(root)], module=False)
    if result.returncode == 0 and _png_in(out, target_id):
        return ""
    return {3: "no fast still at this commit", 4: f"no target {target_id} at this commit",
            5: "the interpreter imports a different renderer than this commit's"}.get(result.returncode, _tail(result))


def _words(target_id: str) -> list[str]:
    """The id and its tails (``village_daichi``: ``daichi``): a target id can
    be built from a file's name, so the whole id need not be written."""
    parts = target_id.split("_")
    return [target_id, *("_".join(parts[i:]) for i in range(1, len(parts)) if len("_".join(parts[i:])) >= 4)]


def named_at(root: Path, target_ids: list[str]) -> bool:
    """Whether the tree names one of ``target_ids`` (in a file's name or its
    text, any case): a target nothing names cannot be drawn, so its rungs
    need not run."""
    if any((root / f"draw_{target_id}_spritesheet.py").is_file() for target_id in target_ids):
        return True
    pkg = root / (package_of(root) or "")
    base = pkg if pkg.exists() else root
    words = sorted({w.lower() for tid in target_ids for w in _words(tid)})
    for path in base.rglob("*"):
        if any(w in path.name.lower() for w in words):
            return True
    args = ["grep", "-rqiF", "--include=*.py", "--include=*.yaml", "--include=*.yml", "--include=*.json"]
    for w in words:
        args += ["-e", w]
    return subprocess.run([*args, str(base)]).returncode == 0


def _rung_canonical(python: str, root: Path, target_id: str, out: Path) -> str:
    """The renderer's own still, from the era that has the command."""
    result = _run(python, root, ["canonical", target_id, "--out-dir", str(out)])
    return "" if result.returncode == 0 and _png_in(out, target_id) else _tail(result)


def _rung_config(python: str, root: Path, target_id: str, out: Path) -> str:
    """Draw an early YAML job as a still."""
    pkg = root / (package_of(root) or "")
    configs = sorted(pkg.glob(f"configs/**/{target_id}.yaml")) if pkg.exists() else []
    if not configs:
        return f"no config named {target_id}.yaml"
    config = configs[0]
    target = out / f"{target_id}.png"
    if pkg.name == "proc2d_character_lab":
        result = _run(python, root, ["canonical", str(config), str(target)])
        if result.returncode == 0 and target.exists():
            return ""
    try:
        data = yaml.safe_load(config.read_text())
    except (OSError, ValueError, yaml.YAMLError):
        data = None
    animations = data.get("animations") if isinstance(data, dict) else None
    names = [row for row in animations if isinstance(row, str)] if isinstance(animations, list) else []
    animation = "idle" if not names or "idle" in names else names[0]
    for extra in (["--animation", animation, "--frame-index", "0"], []):
        result = _run(python, root, ["single", str(config), str(target), *extra])
        if result.returncode == 0 and target.exists():
            return ""
    return _tail(result)


def _rung_render(python: str, root: Path, target_id: str, out: Path) -> str:
    """A tack-on target of the middle eras: take its rendered review image."""
    result = _run(python, root, ["render", target_id])
    if result.returncode != 0:
        return _tail(result)
    produced = sorted((root / "generated").glob(f"{target_id}/**/*.png")) if (root / "generated").exists() else []
    ranked = sorted(
        produced,
        key=lambda p: (not any(w in p.stem for w in ("canonical", "preview", "idle")), len(p.stem)),
    )
    if not ranked:
        return "render produced no png"
    shutil.copy(ranked[0], out / f"{target_id}.png")
    return ""


def _tail(result) -> str:
    lines = (result.stderr or result.stdout).strip().splitlines()
    return (lines[-1] if lines else "no output")[:140]


_MODULE = r"""
import importlib, inspect, sys
from pathlib import Path
module, out = importlib.import_module(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
if sys.argv[3] == 'all' and callable(getattr(module, 'render', None)):
    module.render(out)
elif callable(getattr(module, 'render_canonical', None)):
    module.render_canonical(out)
elif callable(getattr(module, 'canonical_preview', None)):
    module.canonical_preview().save(out / 'historical_canonical.png')
elif callable(getattr(module, 'render', None)):
    variant = inspect.signature(module.render).parameters.get('variant')
    if variant is not None and variant.default == 'all':
        print('Multiple historical variants; select a file or frame pick explicitly', file=sys.stderr)
        sys.exit(6)
    module.render(out)
elif callable(getattr(module, 'main', None)):
    sys.argv = [module.__file__, '--out-dir', str(out)]
    module.main()
else:
    raise RuntimeError('This historical module has no supported render entry point')
"""


def _rung_module(python: str, root: Path, target_id: str, out: Path, *, all_outputs=False) -> str:
    """Call a historical target's own public render hook when its CLI omits it."""
    package = package_of(root)
    paths = sorted((root / package / 'targets').rglob(target_id + '.py'), key=lambda path: len(path.parts))
    standalone = root / f"draw_{target_id}_spritesheet.py"
    if standalone.is_file():
        paths.append(standalone)
    if not paths:
        return 'No historical target module named ' + target_id
    notes = []
    for path in paths:
        module = '.'.join(path.relative_to(root).with_suffix('').parts)
        destination = out / target_id
        result = _run(python, root, ['-c', _MODULE, module, str(destination), 'all' if all_outputs else 'single'], module=False)
        if all_outputs and any(path.is_file() for path in destination.rglob('*')):
            return ''
        if result.returncode == 6:
            return 'Multiple historical variants; select a file or frame pick explicitly'
        images = sorted(destination.rglob('*.png'))
        canonical = [image for image in images if 'canonical' in image.stem]
        exact = [image for image in canonical if image.stem.startswith(target_id)]
        transparent = [image for image in (exact or canonical) if 'transparent' in image.stem]
        found = transparent or exact or canonical
        if len(found) == 1:
            shutil.copyfile(found[0], out / (target_id + '_canonical.png'))
            return ''
        notes.append((_tail(result) or 'No canonical image was produced') if not found else 'Multiple historical canonicals; select a file pick explicitly')
    return '; '.join(notes)


RUNGS = (_rung_module, _rung_canonical, _rung_config, _rung_render)


def _outputs_of(python: str, root: Path, target_id: str, out: Path) -> str:
    """Run the target's whole render so its output files exist in ``out``.

    A batched target may exit non-zero after writing its files (a missing
    canonical hook), so the exit code is not trusted: the caller looks for the
    file it wants."""
    failure = _rung_module(python, root, target_id, out, all_outputs=True)
    if not failure:
        return ""
    result = _run(python, root, ["canonical", target_id, "--out-dir", str(out)])
    if any(path.is_file() for path in out.rglob("*")):
        return ""
    result = _run(python, root, ["render", target_id])
    generated = root / "generated" / target_id
    if generated.exists():
        for path in generated.rglob("*"):
            if path.is_file():
                shutil.copy(path, out / path.name)
    return "" if any(out.iterdir()) else _tail(result)


def _first_frame(out: Path, sheet: str, animation: str) -> tuple[Path | None, str]:
    """Read frame zero from the named historical publication."""
    from ambition_sprite2d_renderer.published_frames import load_render

    _allow_large_images()
    published = load_render(out, legacy_grids=True)
    stem = sheet.split("/", 1)[0]
    names = {f"{stem}_spritesheet.ron", f"{stem}_spritesheet_manifest.json", f"{stem}_spritesheet.yaml"}
    detail = next((error for path, error in published.parse_errors.items()
                   if Path(path).name in names), None)
    if detail:
        return None, f"Cannot read sheet {sheet}: {detail}"
    view = published.sheets.get(sheet)
    if view is None:
        return None, f"No sheet named {sheet}"
    if not any(row["animation"] == animation for row in view.sheet["rows"]):
        return None, f"No animation named {animation} in {sheet}"
    frame = out / "picked-frame.png"
    try:
        view.frame_at(animation, 0).save(frame)
    except (OSError, ValueError, KeyError, IndexError) as error:
        return None, f"Cannot read {sheet}/{animation}: {error}"
    return frame, ""


def _pick(python: str, root: Path, target_id: str, pick: str, kept: Path | None = None) -> tuple[Path | None, str]:
    """``file:<name>`` takes a named output; ``frame:<animation>[@<sheet>]``
    takes the first frame of an animation of one of the target's sheets.
    ``kept`` keeps the target's whole render at this commit, so another pick
    of it (the giant gnu and the rider are sheets of one boss) reuses it."""
    out = Path(tempfile.mkdtemp(prefix="dh-pick-"))
    failure = ""
    if kept is not None and (kept / ".done").exists():
        shutil.copytree(kept, out, dirs_exist_ok=True)
    else:
        try:
            failure = _outputs_of(python, root, target_id, out)
        except subprocess.TimeoutExpired:
            failure = "timed out"
        if kept is not None and not failure:
            shutil.copytree(out, kept, dirs_exist_ok=True)
            (kept / ".done").write_text("")
    kind, _, spec = pick.partition(":")
    if kind == "file":
        hit = next(out.rglob(spec), None)
        found, note = (hit, "") if hit else (None, failure or f"no output named {spec}")
    else:
        animation, _, sheet = spec.partition("@")
        found, note = _first_frame(out, sheet or target_id, animation)
        if found is None and failure:
            note = f"{note}. Render failed: {failure}"
    if found is None:
        # Nothing of this scratch directory is returned, so nothing owns it.
        shutil.rmtree(out, ignore_errors=True)
    return found, note


def scratch_root(png: Path) -> Path:
    """The ``dh-*`` temporary directory a rendered PNG sits in, however deep: a
    ``file:`` pick can be a subdirectory of it, and removing only its parent
    leaves the root behind."""
    for parent in png.parents:
        if parent.name.startswith("dh-"):
            return parent
    return png.parent


def render_still(
    python: str, root: Path, target_ids: list[str], pick: str | None = None, kept: Path | None = None
) -> tuple[Path | None, str | None, str]:
    """Try each id, newest name first, and each command, until one draws.
    Returns the PNG (in a temporary directory the caller must move), the id and
    a failure note."""
    if package_of(root) is None:
        return None, None, "the renderer package does not exist at this commit"
    if not named_at(root, target_ids):
        return None, None, f"no file names {'/'.join(target_ids)} at this commit"
    if not pick:
        for target_id in target_ids:
            out = Path(tempfile.mkdtemp(prefix="dh-still-"))
            try:
                failure = _rung_fast(python, root, target_id, out)
            except subprocess.TimeoutExpired:
                failure = "timed out"
            png = _png_in(out, target_id)
            if not failure and png is not None:
                return png, target_id, ""
            shutil.rmtree(out, ignore_errors=True)
            if failure.startswith("the interpreter imports"):
                return None, None, failure
    if failure := _import_problem(python, root):
        return None, None, failure
    notes: list[str] = []
    if pick:
        for target_id in target_ids:
            png, failure = _pick(python, root, target_id, pick, kept / target_id if kept else None)
            if png is not None:
                return png, target_id, ""
            notes.append(f"{target_id}/{pick}: {failure}")
        return None, None, "; ".join(notes)
    for target_id in target_ids:
        for rung in RUNGS:
            out = Path(tempfile.mkdtemp(prefix="dh-still-"))
            try:
                failure = rung(python, root, target_id, out)
            except subprocess.TimeoutExpired:
                failure = "timed out"
            png = _png_in(out, target_id)
            if not failure and png is not None:
                return png, target_id, ""
            shutil.rmtree(out, ignore_errors=True)
            notes.append(f"{target_id}/{rung.__name__[6:]}: {failure}")
            if failure.startswith("Multiple historical variants"):
                return None, target_id, "; ".join(notes)
    return None, None, "; ".join(notes)


def _base_still_key(sha: str, target_ids: list[str], pick: str | None) -> str:
    key = f"{sha[:12]}-{'+'.join(target_ids)}"
    if pick:
        key += "-" + pick.replace(":", "_").replace("@", "_at_").replace("/", "_")
    return key


def still_key(sha: str, target_ids: list[str], pick: str | None = None) -> str:
    """The cache name of one still: a commit, the ids tried and the pick."""
    key = _base_still_key(sha, target_ids, pick)
    return key + "-exact" if pick and pick.startswith("frame:") else key


def cached_still(cache: Path, sha: str, target_ids: list[str], pick: str | None = None) -> Path | None:
    """The still of ``target_ids`` at ``sha`` if it was drawn before. Never
    renders: a reader (the art inspector) shows what the cache has."""
    hit = cache / "stills" / f"{still_key(sha, target_ids, pick)}.png"
    return hit if hit.is_file() else None



def cache_state(cache: Path, sha: str, target_ids: list[str], pick: str | None = None) -> dict:
    """Describe a cached image or failure without running the renderer."""
    if cached_still(cache, sha, target_ids, pick):
        return {'state': 'cached'}
    failure = cache / 'stills' / (still_key(sha, target_ids, pick) + '.failed')
    return {'state': 'failed', 'failure': failure.read_text()} if failure.is_file() else {'state': 'missing'}


def cached_reference(cache: Path, sha: str, target_ids: list[str], pick: str | None = None) -> tuple[Path | None, dict]:
    """Read an archive preview and identify images made before exact frame lookup."""
    hit = cached_still(cache, sha, target_ids, pick)
    if hit:
        return hit, {"state": "cached"}
    state = cache_state(cache, sha, target_ids, pick)
    if pick and pick.startswith("frame:"):
        legacy = cache / "stills" / f"{_base_still_key(sha, target_ids, pick)}.png"
        if legacy.is_file():
            return legacy, dict(state, state="legacy-frame")
    return None, state


def still_for(
    *, python: str, worktrees: Worktrees, cache: Path, seg: Segment, sha: str,
    target_ids: list[str], pick: str | None = None,
) -> Still:
    """The cached still of ``target_ids`` at ``sha``, rendering it if needed."""
    stills = cache / "stills"
    stills.mkdir(parents=True, exist_ok=True)
    key = still_key(sha, target_ids, pick)
    hit = stills / f"{key}.png"
    miss = stills / f"{key}.failed"
    if hit.exists():
        used = stills / f"{key}.id"
        return Still(hit, used.read_text().strip() or None if used.exists() else None, pixel_hash(hit))
    if miss.exists():
        return Still(None, None, None, miss.read_text())
    root = worktrees.at(seg, sha)
    outputs = cache / "outputs"
    if worktrees.slot:
        outputs /= worktrees.slot
    png, used, failure = render_still(python, root, target_ids, pick, kept=outputs / sha[:12])
    if png is None:
        miss.write_text(failure)
        return Still(None, None, None, failure)
    scratch = scratch_root(png)
    shutil.move(str(png), hit)
    shutil.rmtree(scratch, ignore_errors=True)
    (stills / f"{key}.id").write_text(used or "")
    return Still(hit, used, pixel_hash(hit))
