"""The sheet of one of the bossofthegame's named agents (Geppetto, Clause,
Wren), drawn by the character generator in every view.

Each agent is a chargen spec (``data/characters/<name>/<name>.chargen.yaml``)
with its own gear module and the band's instruments
(``_band_instruments.py``), so it has the five drawn views and their mirrors
(eight angles), the motion library's rows, and the rows that play each
instrument (``band_*``). The game's design is
``docs/planning/game/final-boss.md``.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable, Dict, List, Sequence

import yaml

from ...authoring.sheet_build import rendering_canonical_only
from ...chargen import extras
from ...chargen.body import build as build_figure
from ...chargen.motion import Kit, build_library, solve_clip
from ...chargen.pose3d import ViewSolver
from ...chargen.rig import PX_PER_CM, build_rigs, character_svg
from ...chargen.sheets import COMPOSED, FIGHTER_REACTION_ROWS, PUBLISH_ROWS, publish_look, publish_sheet
from ...chargen.spec import CharacterSpec, complete
from ._agent_moves import FIGHTER_ROWS, SIGNATURE_ROWS, SIGNATURES, YIELD_ROWS, yield_clips
from ._band_instruments import ROWS as BAND_ROWS
from ._band_instruments import band_clips, instrument_parts

DATA = Path(__file__).resolve().parents[2] / "data" / "characters"

#: The rows of an agent's sheet: a fighter's (moving, fighting, holding an
#: item), then the band's; `rows_of` adds the agent's own moves. Not the rows of sitting down and sleeping: a
#: sheet that can sit sits down when its body stands idle
#: (`request_actor_pose` in the game's animator), and an agent idles in the
#: fight while it waits for its turn at the player.
OFF_DUTY = ("sit_down", "sit_idle", "stand_up", "sleep")
ROWS = tuple(dict.fromkeys(tuple(r for r in PUBLISH_ROWS if r not in OFF_DUTY) + FIGHTER_ROWS + FIGHTER_REACTION_ROWS)) + YIELD_ROWS + BAND_ROWS


def rows_of(name: str) -> tuple:
    """The rows of the agent ``name``: every agent's, then its own moves'."""
    return ROWS + SIGNATURE_ROWS.get(name, ())


def spec_path(name: str) -> Path:
    return DATA / name / f"{name}.chargen.yaml"


def load_spec(name: str, wear: Dict[str, str] | None = None) -> CharacterSpec:
    """The agent's recipe. ``wear``: outfit fields of this look (a hood, a
    hat) in place of the recipe's."""
    recipe = yaml.safe_load(spec_path(name).read_text(encoding="utf8"))
    recipe["outfit"].update(wear or {})
    return complete(recipe)


def library(fig, grip: str, own_props: Dict[str, float], name: str = ""):
    """The motion library's clips posed for ``grip``, and the band's rows
    (with the agent's own prop put away while it plays)."""
    lib = dict(build_library(fig, grip))
    lib.update(band_clips(fig, {prop: 0.0 for prop in own_props}))
    lib.update(yield_clips(Kit(fig)))
    if name in SIGNATURES:
        lib.update(SIGNATURES[name](Kit(fig)))
    return lib


def _clips(fig, view, doc, *, grip: str, own_props: Dict[str, float], name: str = "") -> Dict[str, dict]:
    lib = library(fig, grip, own_props, name)
    solver = ViewSolver(fig, view, doc, PX_PER_CM)
    return {row: solve_clip(lib[row], solver) for row in rows_of(name) if row in lib}


def build(name: str, parts: Callable, out_dir: Path, *, grip: str, own_props: Dict[str, float],
          wear: Dict[str, str] | None = None, head: Callable | None = None,
          frame_bottom_padding: int = 0) -> Dict[str, Path]:
    """The agent's multiview SVG and one rig per view in ``out_dir``; the
    rigs, by view key."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    spec = load_spec(name, wear)
    svg_path = out_dir / f"{name}.svg"
    with extras.using(parts, instrument_parts, head=head):
        svg_path.write_text(character_svg(spec), encoding="utf8")
        rigs = build_rigs(spec, svg_path, out_dir, clips=partial(_clips, grip=grip, own_props=own_props, name=name),
                          grip=grip, frame_bottom_padding=frame_bottom_padding)
    views = {n: c.view for n, c in library(build_figure(spec), grip, own_props, name).items()}
    for path in rigs.values():
        doc = json.loads(path.read_text(encoding="utf8"))
        doc["chargen"]["publish_views"] = {n: views.get(n, "side") for n in doc["clips"]}
        path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf8")
    return rigs


def actor_metadata(name: str, character_id: str, display_name: str, description: str, traits: Sequence[str]) -> dict:
    return {
        "actor": {"character_id": character_id, "display_name": display_name, "actor_id": name},
        "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": "Medium",
                 "traits": ["story", "humanoid", "agent", "generated", *traits], "locomotion_hint": "Walk"},
        "brain": {"default_preset": "melee_brute_striker"},
        "actions": {"default_preset": "striker_swipe"},
        "visual": {"default_pose": "idle", "canonical_source": f"ambition_sprite2d_renderer/data/characters/{name}/{name}.chargen.yaml"},
        "tags": ["story", "agent", "enemy", "generated", "svg_rigged"],
        "animation_bindings": {"default": {"animation": "idle", "events": []}, "interaction.talk": {"animation": "talk", "events": []}},
        "authoring_description": description,
        "missing_information": ["The concept sheets show other forms (weight tiers, thinking modes); this sheet is one form."],
    }


#: The last sheet that each agent published in this process. A look of the
#: agent uses it, so one publication draws the body once.
_PUBLISHED: Dict[str, object] = {}


@contextmanager
def _base_sheet(name: str, render: Callable):
    """The published sheet of the agent ``name``: the one of this process, or
    a new one in a temporary directory."""
    sheet = _PUBLISHED.get(name)
    if sheet is not None and (sheet.directory / f"{name}_parts.ron").is_file():
        yield sheet
        return
    with TemporaryDirectory(prefix=f"{name}-base-") as directory:
        render(directory)
        yield _PUBLISHED.pop(name)


def make_render(name: str, parts: Callable, metadata: dict, *, grip: str, own_props: Dict[str, float],
                target: str = "", head: Callable | None = None, wear: Dict[str, str] | None = None,
                frame_bottom_padding: int = 0):
    """``target`` and ``wear``: another look of the agent, on a sheet of its
    own name that holds only the parts it changes."""
    options = dict(grip=grip, own_props=own_props, head=head, frame_bottom_padding=frame_bottom_padding)

    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        out_dir = Path(out_dir)
        # One publication holds the files of both looks.
        rigs = build(name, parts, out_dir / (f"{target}_rig" if wear else "rig"), wear=wear, **options)
        if wear and not rendering_canonical_only():
            with _base_sheet(name, make_render(name, parts, metadata, **options)) as base:
                return publish_look(out_dir, rigs, base, target=target, metadata=metadata)
        rows = [r for r in rows_of(name) if r in COMPOSED or r in json.loads(next(iter(rigs.values())).read_text(encoding="utf8"))["clips"]]
        return publish_sheet(load_spec(name, wear), out_dir, rigs, target=target or name, metadata=metadata, rows=rows, grip=grip,
                             published=lambda sheet: _PUBLISHED.__setitem__(name, sheet))

    def source_rows():
        lib = library(build_figure(load_spec(name, wear)), grip, own_props, name)
        return lib, [row for row in rows_of(name) if row in COMPOSED or row in lib]

    render.source_rows = source_rows
    return render


__all__ = ["ROWS", "actor_metadata", "build", "library", "load_spec", "make_render", "spec_path"]
