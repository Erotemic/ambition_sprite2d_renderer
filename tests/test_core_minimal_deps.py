"""Guard: the rendering core stays renderable with only Pillow + stdlib.

The portability goal (docs/planning/sprite-renderer-refactor.md) is that a
chatbot agent with just ``pip install Pillow`` can author and render a sprite.
That only holds if ``ambition_sprite2d_renderer.core`` never grows a heavy
import. This test enforces it two ways:

  1. Static: scan every ``core/*.py`` source for a forbidden top-level import.
  2. Dynamic: import the package and exercise the seam types.

If you reach for ``yaml`` / ``rich`` / ``PySide6`` / ``numpy`` inside ``core``,
move it to an edge module instead.
"""
from __future__ import annotations

import ast
import importlib
from pathlib import Path
import subprocess
import sys

import pytest

FORBIDDEN = {"yaml", "rich", "PySide6", "numpy", "scipy", "cv2"}
CORE_DIR = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "core"


def _imported_top_modules(src: str) -> set[str]:
    tree = ast.parse(src)
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods.add(node.module.split(".")[0])
    return mods


@pytest.mark.parametrize("src_file", sorted(CORE_DIR.glob("*.py")), ids=lambda p: p.name)
def test_core_has_no_heavy_imports(src_file: Path) -> None:
    used = _imported_top_modules(src_file.read_text())
    offenders = used & FORBIDDEN
    assert not offenders, f"{src_file.name} imports forbidden deps: {sorted(offenders)}"


def test_core_imports_and_seam_usable() -> None:
    core = importlib.import_module("ambition_sprite2d_renderer.core")
    fs = core.frameset_from_states(
        "demo", (128, 128), {"idle": lambda d, s: None, "hit": lambda d, s: None}
    )
    assert fs.animation_names == ["idle", "hit"]
    assert fs.animation("idle").frame_count == 1
    assert fs.crop == "tight"


def test_procedural_frames_render_without_publication_dependencies() -> None:
    subprocess.run([sys.executable, "-c", """
from importlib.abc import MetaPathFinder
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

class Unavailable(MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name.split(".")[0] in {"numpy", "yaml", "PySide6", "rich", "resvg_py"}:
            raise ImportError(name)

class OtherTrainForms(MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name.rsplit(".", 1)[-1] in {"train_robber", "train_robber_robot"}:
            raise ImportError(name)

sys.meta_path.insert(0, Unavailable())
other_forms = OtherTrainForms()
sys.meta_path.insert(0, other_forms)
from ambition_sprite2d_renderer.targets.characters import train_robber_transform
frame = train_robber_transform.frame_at(.6, face=-1, hat_phase=.3)
assert frame.size == train_robber_transform.FRAME_SIZE and frame.getbbox()
sys.meta_path.remove(other_forms)

from ambition_sprite2d_renderer.registry import Target
from ambition_sprite2d_renderer.targets.characters import (
    cactus_cat, card_shark, command_uplink, halo_horns_effect, hermit_crab,
    pirate_admiral, stagehand, stereotyping,
)
for target in (cactus_cat, card_shark):
    row, count, _ = target.ROWS[0]
    frame = target.render_frame(row, 1, count)
    assert frame.size == target.FRAME_SIZE and frame.getbbox()

with TemporaryDirectory() as out:
    from PIL import Image
    for look in (None, "human"):
        with Image.open(pirate_admiral.render_canonical(out, look=look)) as still:
            assert still.getbbox()

    for module in (stagehand, hermit_crab, command_uplink, halo_horns_effect, stereotyping):
        target = Target.from_module(
            name=module.TARGET_NAME, module_path=module.__name__, category="characters",
            render=module.render, sheet_files=(),
        )
        with Image.open(target.render_canonical(Path(out) / target.name)) as still:
            assert still.size == module.FRAME_SIZE and still.getbbox()
"""], cwd=CORE_DIR.parents[1], check=True)
