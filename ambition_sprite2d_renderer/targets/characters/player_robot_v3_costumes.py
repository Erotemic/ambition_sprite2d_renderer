"""Scout's costumes: a bow, a bow tie, a pirate costume and a ninja costume.

A costume is a look of Scout, published as art of its own. It is drawn on his
own rig: the parts of the costume are pinned to his bones
(``data/characters/player_robot_v3_svg/player-robot-v3-costumes.svg``, one
group for each part in each view), and the shell can have other paint. So each
row, each view and each effect of the robot is the robot's, and the costume
moves with him. The products are renamed to the look. A look that is only
other colours needs no art: its catalog row names a ``color_shift``.

A new costume is its groups in the SVG (``data-costume``) and a row of
``COSTUMES``. The game then needs a catalog row for the look (``form_of``) and
an item that wears it (``items.ron``).
"""
from __future__ import annotations

import atexit
import copy
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List

from PIL import Image, ImageChops

from ...authoring.rigdoc import RigDocument
from contextlib import nullcontext
from ...authoring.part_flipbook import parts_apart
from ...authoring.svg_parts import INK_NS
from . import player_robot_v3

TEXT_SUFFIXES = {".ron", ".yaml", ".yml", ".json", ".txt"}


def renamed(text: str, base: str, look: str) -> str:
    """``text`` (a file name or a product's text) with the base target's name
    replaced by the look's."""
    return re.sub(rf"\b{re.escape(base)}(?=[_.\"'/]|$)", look, text)


COSTUME_SVG = (
    Path(__file__).resolve().parents[2]
    / "data/characters/player_robot_v3_svg/player-robot-v3-costumes.svg"
)

#: The painted regions of the shell, by the ids of the rig's art. The pure side
#: view is clones of the side view, and takes its paint with them.
REGIONS: Dict[str, tuple] = {
    "head": ("path3119", "front-head-0", "back-head-0"),
    "torso": (
        "path3280", "path3280-3", "torso-open-shell", "torso-profile-shell", "torso-side-shell",
        "front-torso-front-0", "back-torso-back-0",
    ),
    "sleeves": (
        "path4625", "path4109", "front-far-arm-l-0", "front-near-arm-l-0",
        "back-far-arm-l-0", "back-near-arm-l-0",
    ),
    "boots": (
        "path4617", "path4615", "front-far-foot-0", "front-near-foot-0",
        "back-far-foot-0", "back-near-foot-0",
    ),
    "toes": ("path4629", "path4627"),
}


@dataclass(frozen=True)
class Costume:
    """One costume: the look it is published as, and its paint by region."""

    look: str
    display: str
    paint: Dict[str, str] = field(default_factory=dict, hash=False)


COSTUMES: Dict[str, Costume] = {
    "bow_tie": Costume("player_robot_v3_bow_tie", "Scout (Bow Tie)"),
    "bow": Costume("player_robot_v3_bow", "Scout (Bow)"),
    "pirate": Costume(
        "player_robot_v3_pirate",
        "Scout (Pirate)",
        {"torso": "#b3293d", "sleeves": "#fbf1d8", "boots": "#7a4a28", "toes": "#8f5a33"},
    ),
    "ninja": Costume("player_robot_v3_ninja", "Scout (Ninja)"),
}


@lru_cache(maxsize=1)
def _workspace() -> Path:
    """Where the dressed SVGs of this process are written."""
    folder = Path(tempfile.mkdtemp(prefix="player-robot-v3-costumes-"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    return folder


#: How far the dressed canvas goes past the rig's on each side, in its units: a
#: hat is taller than the robot, and what is off the canvas is not drawn. The
#: rig's views keep their pixel grids (`svg_source.origin`).
CANVAS_MARGIN = 20.0


def _widened(root: ET.Element) -> None:
    x, y, width, height = (float(v) for v in root.get("viewBox").split())
    width, height = width + 2 * CANVAS_MARGIN, height + 2 * CANVAS_MARGIN
    root.set("viewBox", f"{x - CANVAS_MARGIN:g} {y - CANVAS_MARGIN:g} {width:g} {height:g}")
    root.set("width", f"{width:g}mm")
    root.set("height", f"{height:g}mm")


def _views(root: ET.Element) -> Dict[str, ET.Element]:
    return {node.get(f"{{{INK_NS}}}label", ""): node for node in root}


def _painted(style: str, colour: str) -> str:
    return re.sub(r"(^|;)\s*fill:[^;]*", rf"\1fill:{colour}", style)


@lru_cache(maxsize=None)
def _dressed_svg(name: str, rig_svg: Path, dyeable: bool) -> Path:
    """The rig's SVG with the costume's groups in its views and its paint on
    the shell."""
    root = ET.fromstring(rig_svg.read_bytes())
    _widened(root)
    by_id = {node.get("id"): node for node in root.iter() if node.get("id")}
    for region, colour in COSTUMES[name].paint.items():
        for element in REGIONS[region]:
            node = by_id[element]
            node.set("style", _painted(node.get("style", ""), colour))
    views = _views(root)
    for label, layer in _views(ET.fromstring(COSTUME_SVG.read_bytes())).items():
        # Every group goes in, so a clone finds what it clones. A part draws
        # only the ids it includes.
        if label in views:
            views[label].extend(list(layer))
    # Flat portraits keep the rose paint. A rig takes its colour at draw time.
    if dyeable:
        neutral = {"#ff3f74": "#f2f2f4", "#d6275a": "#c8c8d0", "#ff9dba": "#ffffff",
                   "#a5123f": "#94949c", "#ff6b94": "#ffffff"}
        for node in root.iter():
            if node.get("id", "").startswith("bow-") and "style" in node.attrib:
                node.set("style", re.sub("#[0-9a-f]{6}", lambda m: neutral.get(m[0], m[0]), node.get("style")))
    out = _workspace() / (name + ("-neutral" if dyeable else "") + ".svg")
    out.write_bytes(ET.tostring(root))
    return out


@lru_cache(maxsize=None)
def _costume_parts(name: str, view: str) -> List[ET.Element]:
    layer = _views(ET.fromstring(COSTUME_SVG.read_bytes())).get(view)
    return [] if layer is None else [group for group in layer if group.get("data-costume") == name]


def dress(name: str, doc: RigDocument, dyeable: bool = False) -> RigDocument:
    """``doc`` (one view of the robot) wearing the costume ``name``."""
    data = copy.deepcopy(doc.data)
    source = data["svg_source"]
    source["path"] = str(_dressed_svg(name, doc._svg_path(), dyeable))
    bones = {}
    for part in data["parts"]:
        bones.setdefault(part["bone"], part)
    for group in _costume_parts(name, source["view"]):
        # A piece is pinned where the bone's own art is.
        host = bones[group.get("data-rig-bone")]
        part = {
            "name": group.get("data-rig-part"),
            "bone": host["bone"],
            "z": float(group.get("data-rig-z")),
            "kind": "sprite",
            "include": [group.get("id")],
            "pivot": list(host["pivot"]),
            "rest_angle": host["rest_angle"],
        }
        if group.get("data-rig-opacity"):
            part["opacity_channel"] = group.get("data-rig-opacity")
            part["opacity_default"] = float(group.get("data-rig-opacity-default", 0.0))
        data["parts"].append(part)
    data["parts"].sort(key=lambda part: part["z"])
    return RigDocument(data, doc.source_path)


@lru_cache(maxsize=None)
def dresser(name: str, dyeable: bool = False) -> Callable[[RigDocument], RigDocument]:
    """The one ``dress`` function of a costume (the rig cache is keyed by it)."""
    return lambda doc: dress(name, doc, dyeable)


def head_picture(name: str, dye: tuple[int, int, int] | None = None) -> Image.Image:
    """Scout's head in the costume, in the side view: the item's icon. ``dye``
    is the colour of a bow, which the game multiplies into its light parts."""
    if dye is not None:
        plain, light = head_picture(name), _head(name, dyeable=True)
        tint = ImageChops.multiply(light.convert("RGB"), Image.new("RGB", light.size, dye))
        ribbon = ImageChops.difference(plain.convert("RGB"), light.convert("RGB")).convert("L").point(lambda v: min(255, v * 8))
        return Image.merge("RGBA", (*Image.composite(tint, light.convert("RGB"), ribbon).split(), light.getchannel("A")))
    return _head(name)


def _head(name: str, dyeable: bool = False) -> Image.Image:
    with player_robot_v3.wearing(dresser(name, dyeable)):
        doc = player_robot_v3.load_doc()
    data = copy.deepcopy(doc.data)
    data["parts"] = [part for part in data["parts"] if part["bone"] == "head" or part["name"] == "costume_bow_tie"]
    return RigDocument(data, doc.source_path).render_at("idle", 0.0, scale=4)


def _publish(name: str, render: Callable, out_dir, opts) -> List[Path]:
    """Render the robot in the costume, with each product renamed to the look."""
    base, look = player_robot_v3.TARGET_NAME, COSTUMES[name].look
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    with tempfile.TemporaryDirectory(prefix=f"{look}-") as temp:
        dyeable = name in ("bow", "bow_tie") and render is player_robot_v3.render
        with player_robot_v3.wearing(dresser(name, dyeable)), (parts_apart() if dyeable else nullcontext()):
            render(temp, **opts)
        for path in sorted(path for path in Path(temp).rglob("*") if path.is_file()):
            target = out_dir / renamed(path.name, base, look)
            if path.suffix in TEXT_SUFFIXES:
                target.write_text(renamed(path.read_text(), base, look))
            else:
                shutil.copyfile(path, target)
            written.append(target)
    return written


def _entry(name: str) -> dict:
    costume = COSTUMES[name]
    metadata = copy.deepcopy(player_robot_v3.ACTOR_METADATA)
    metadata["actor"]["character_id"] = costume.look
    metadata["actor"]["display_name"] = costume.display
    metadata["authoring_description"] = f"{costume.display}: Scout's own rig, dressed in the {name} costume."

    def render(out_dir, **opts):
        return _publish(name, player_robot_v3.render, out_dir, opts)

    def render_portraits(out_dir, **opts):
        return _publish(name, player_robot_v3.render_portraits, out_dir, opts)

    return {"render": render, "render_portraits": render_portraits, "actor_metadata": metadata}


TARGETS: Dict[str, dict] = {costume.look: _entry(name) for name, costume in COSTUMES.items()}
