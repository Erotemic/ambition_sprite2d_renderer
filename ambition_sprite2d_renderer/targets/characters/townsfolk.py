"""Townsfolk: ordinary residents made by the character generator (``chargen``).

Each resident is one spec file, ``data/townsfolk/<target>.chargen.yaml``. The
file is a chargen spec (``ambition-chargen-v1``; a field it leaves out is
drawn from its ``base`` and ``seed``) with one more section, ``game``:

* ``character_id``: the game's catalog id (``npc_<...>``);
* ``description``: the ``authoring_description`` of the actor sidecar;
* ``rows`` (optional): ``townsfolk`` (the default:
  :data:`~ambition_sprite2d_renderer.chargen.sheets.TOWNSFOLK_ROWS`),
  ``full`` (:data:`~ambition_sprite2d_renderer.chargen.sheets.PUBLISH_ROWS`:
  moving, fighting, holding items) or a list of clip names;
* ``extra_rows`` (optional): additional clip names to publish after that
  profile, without copying the profile's list into every character file;
* ``grip`` (optional): the grip class its item rows are posed for
  (``chargen.motion.GRIPS``; default ``blade``);
* ``gear`` (optional): things it carries or wears that the generator has
  no slot for, by name (:data:`._townsfolk_gear.GEAR`: a laser sword, a
  wizard's hat), drawn in every view with its body.
* ``holds`` (optional): the thing the game puts in its hand
  (``chargen.toon.held.THINGS``; ``held_item`` in the character catalog). It is
  an item and is not painted here. The sheet gets the rows of a body that holds
  a thing (:data:`~ambition_sprite2d_renderer.chargen.sheets.HOLDING_ROWS`).
* ``wardrobe`` (optional): the shared body this resident has
  (``data/wardrobes.yaml``). It gives the body, the style and the defaults of
  the face and the clothes. The resident is drawn in neutral colours with a
  tint for each part, and shares its pictures and its motion with every other
  character on that body (``authoring/part_wardrobe.py``).
* ``frame_bottom_padding`` (optional): extra rig pixels below the ground line
  for poses that bring the art past the standard frame.

The target id is the file name. A new resident is a new file: this module
registers each file it finds.

The first residents (2026-10-24) live in the Pirate Port (``port_*``) and the
Ninja Village (``village_*``) of the gate network.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Tuple

import yaml

from ambition_sprite2d_renderer.chargen.sheets import (
    HOLDING_ROWS,
    PUBLISH_ROWS,
    TOWNSFOLK_ROWS,
    RiggedCharacter,
    actor_metadata,
    publish_sheet,
    write_idle_canonical,
)
from ambition_sprite2d_renderer.chargen.spec import CharacterSpec, complete

SPECS = Path(__file__).resolve().parents[2] / "data" / "townsfolk"


#: The fields of a resident's ``game`` section (the module docstring, and
#: the actor metadata, ``action_set``, ``traits`` and ``jump``; ``concept``
#: and ``identity_kind`` describe it to the art inspector).
GAME_FIELDS = frozenset({"character_id", "description", "rows", "extra_rows", "grip", "gear", "holds", "head", "frame_bottom_padding",
                         "action_set", "traits", "jump", "concept", "identity_kind", "wardrobe"})


#: The shared bodies (``data/wardrobes.yaml``).
WARDROBES = SPECS.parent / "wardrobes.yaml"


def wardrobes() -> Dict[str, dict]:
    return yaml.safe_load(WARDROBES.read_text(encoding="utf8"))["wardrobes"]


def _on_shared_body(data: dict, wardrobe: dict) -> dict:
    """The recipe ``data`` on the body of ``wardrobe``. The resident's own face,
    clothes and age stay; its own body does not."""
    if data["base"] != wardrobe["base"]:
        raise ValueError(f"{data['name']}: the base {data['base']} is not that of its wardrobe, {wardrobe['base']}")
    outfit = dict(data.get("outfit") or {})
    for kind, values in wardrobe.get("cut", {}).items():
        slot, _, value = kind.partition(":")
        if outfit.get(slot) == value and f"{slot}_drape" not in outfit:
            outfit = {**outfit, **values}
    age = {"age": data["body"]["age"]} if "age" in (data.get("body") or {}) else {}
    return {**data, "family": wardrobe["family"], "body": {**wardrobe["body"], **age}, "outfit": outfit,
            "face": {**wardrobe["face"], **(data.get("face") or {})}}


def check_game(path: Path, data: dict) -> None:
    """Refuse a resident file whose recipe would be drawn wrong in silence:
    an unknown ``game`` field (a ``row`` for ``rows`` was ignored), an unknown
    grip, gear or row profile, or a schema other than the generator's (which
    ``complete`` would replace). Before anything is drawn or solved."""
    from ambition_sprite2d_renderer.chargen.motion import GRIPS, WEAPON_VARIANT_GRIPS
    from ambition_sprite2d_renderer.chargen.spec import SCHEMA
    from ambition_sprite2d_renderer.chargen.toon.held import THINGS

    from ._townsfolk_gear import GEAR, HEADS

    problems = []
    if data.get("schema", SCHEMA) != SCHEMA:
        problems.append(f"schema: {data['schema']!r} is not {SCHEMA!r}")
    game = data.get("game")
    if not isinstance(game, dict):
        problems.append("game: missing")
        game = {}
    problems += [f"game.{key}: not a field (known: {', '.join(sorted(GAME_FIELDS))})" for key in sorted(set(game) - GAME_FIELDS)]
    problems += [f"game.{key}: missing" for key in ("character_id", "description") if key not in game]
    rows = game.get("rows", "townsfolk")
    named_rows = isinstance(rows, list) and bool(rows) and all(isinstance(r, str) and r.strip() for r in rows)
    if not (rows in ("townsfolk", "full") or named_rows):
        problems.append(f"game.rows: {rows!r} is neither 'townsfolk', 'full' nor a list of clip names")
    extra_rows = game.get("extra_rows", [])
    valid_extras = isinstance(extra_rows, list) and all(isinstance(r, str) and r.strip() for r in extra_rows)
    if not valid_extras:
        problems.append(f"game.extra_rows: {extra_rows!r} is not a list of nonempty clip names")
    grip = game.get("grip", "blade")
    if grip not in GRIPS:
        problems.append(f"game.grip: {game['grip']!r} is not one of {', '.join(GRIPS)}")
    selected = (rows if named_rows else []) + (extra_rows if valid_extras else [])
    for row in dict.fromkeys(selected):
        supported = WEAPON_VARIANT_GRIPS.get(row)
        if supported is not None and grip not in supported:
            problems.append(f"game rows: {row!r} needs one of these grips: {', '.join(supported)}; got {grip!r}")
    problems += [f"game.gear: {name!r} is not one of {', '.join(sorted(GEAR))}" for name in game.get("gear", []) if name not in GEAR]
    if game.get("holds") is not None and game["holds"] not in THINGS:
        problems.append(f"game.holds: {game['holds']!r} is not one of {', '.join(sorted(THINGS))}")
    if game.get("head") is not None and game["head"] not in HEADS:
        problems.append(f"game.head: {game['head']!r} is not one of {', '.join(sorted(HEADS))}")
    if game.get("wardrobe") is not None and game["wardrobe"] not in wardrobes():
        problems.append(f"game.wardrobe: {game['wardrobe']!r} is not one of {', '.join(sorted(wardrobes()))}")
    padding = game.get("frame_bottom_padding", 0)
    if not isinstance(padding, int) or padding < 0:
        problems.append(f"game.frame_bottom_padding: {padding!r} is not a whole number of pixels >= 0")
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))


def load(path: Path) -> Tuple[CharacterSpec, dict]:
    """The spec of a resident file, and its ``game`` section (``check_game``)."""
    data = yaml.safe_load(path.read_text(encoding="utf8"))
    check_game(path, data)
    game = data.pop("game")
    if game.get("wardrobe"):
        shared = wardrobes()[game["wardrobe"]]
        data = _on_shared_body(data, shared)
        game.setdefault("frame_bottom_padding", shared.get("frame_bottom_padding", 0))
    return complete(data), game


def _metadata(path: Path) -> dict:
    spec, game = load(path)
    return _game_metadata(spec, game)


def _game_metadata(spec: CharacterSpec, game: dict) -> dict:
    """Apply optional authored actor metadata to a resident."""
    meta = actor_metadata(spec, character_id=game["character_id"], description=game["description"])
    if "action_set" in game:
        meta["actions"]["default_preset"] = game["action_set"]
    if "traits" in game:
        meta["body"]["traits"] += game["traits"]
        meta["tags"] += game["traits"]
    if "jump" in game:
        meta["capabilities"]["traversal"]["jump"] = game["jump"]
    return meta


def publication_rows(game: dict) -> list[str]:
    """The chosen profile plus opt-in rows, preserving order without duplicates.

    The normal profiles stay small; weapon variants cost publication work only
    for characters that select them. ``check_game`` validates the recipe and
    ``sheets.row_demand`` checks clip existence before solving any frames.
    """
    rows = game.get("rows", "townsfolk")
    base = {"townsfolk": TOWNSFOLK_ROWS, "full": PUBLISH_ROWS}[rows] if isinstance(rows, str) else rows
    weapon = ["fight_draw", "fight_stow"] if "workshop_wrench" in game.get("gear", []) else []
    held = HOLDING_ROWS if game.get("holds") else ()
    rows = [*base, *held, *game.get("extra_rows", []), *weapon]
    if "chair_sit_idle" in rows:
        rows.extend(("chair_talk", "chair_look_back", "lie_awake", "lie_talk"))
    return list(dict.fromkeys(rows))


def inspection(path: Path) -> dict:
    """Describe source support and the selected profile without drawing frames."""
    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.chargen.sheets import COMPOSED
    spec, game = load(path)
    return {"available": sorted(set(_instrument_library(build(spec), game)) | set(COMPOSED)),
            "selected": publication_rows(game), "profile": game.get("rows", "townsfolk"),
            "visual_family": spec.family, "species": spec.head.species, "body_base": spec.base,
            "concept": game.get("concept"), "identity_kind": game.get("identity_kind", "unknown")}


#: The complete rigs from sheet builds, by resident source file and recipe text.
_WRITTEN: Dict[Tuple[Path, str], Tuple[dict, dict]] = {}


@contextmanager
def _resident_rig_options(game: dict):
    from ambition_sprite2d_renderer.chargen import extras

    from ._townsfolk_gear import HEADS, gear_parts

    with extras.using(*gear_parts(game.get("gear", [])), head=HEADS.get(game.get("head"))):
        yield {"grip": game.get("grip", "blade"), "frame_bottom_padding": game.get("frame_bottom_padding", 0)}


def _instrument_library(figure, game: dict):
    from ambition_sprite2d_renderer.chargen.motion import build_library

    from ._band_instruments import PERFORMANCE_ROWS, band_clips

    library = build_library(figure, game.get("grip", "blade"))
    if set(publication_rows(game)).intersection(PERFORMANCE_ROWS):
        library.update(band_clips(figure, {}))
    if "workshop_wrench" in game.get("gear", []):
        from dataclasses import replace
        from ambition_sprite2d_renderer.chargen.motion import Kit, _even

        k = Kit(figure)
        brace = k.crouch(0.32, lean=44, head=(14, 0), face="pained",
                         rh=k.hand("right", -0.52, 0.85, 0.1),
                         lh=k.hand("left", 0.16, 0.36, -0.12),
                         rf=k.foot("right", 0.36, 0), lf=k.foot("left", -0.4, 0, toe=-54))
        down = k.lying(face_up=False, blink=1.0, death_eye_vis=1.0)
        library["injured"] = replace(library["crouch"], name="injured", keys=_even([brace, brace]))
        library["death"] = replace(library["death"], keys=_even([brace, k.crouch(0.36, lean=65, face="pained"), down, down]))
        library["death_idle"] = replace(library["death_idle"], keys=_even([down, down]))
        for name, clip in library.items():
            if name.startswith(("fight_", "jab", "attack_", "smash_", "air_", "special_", "dash_attack")):
                keys = [(t, replace(pose, extra={**pose.extra, "wrench_vis": 1.0})) for t, pose in clip.keys]
                library[name] = replace(clip, keys=keys)
        draw = [
            k.stand(),
            k.stand(lean=6, rh=k.hand("right", -0.14, 0.28, 0.02)),
            k.stand(lean=8, rh=k.hand("right", -0.08, 0.31, 0.08), wrench_vis=1.0),
            k.guard(rh=k.hand("right", 0.27, 0.55, 0.12), wrench_vis=1.0),
            k.guard(wrench_vis=1.0),
        ]
        for name, poses in (("fight_draw", draw), ("fight_stow", draw[::-1])):
            library[name] = replace(library["fight_idle"], name=name, frames=5, ms=56, loop=False, keys=_even(poses))
    return library


def write_resident(spec: CharacterSpec, game: dict, out_dir: Path, *, draw=None):
    """A resident's character files from its whole recipe: its spec drawn
    with its gear, its item clips posed for its grip, its frame padding, and
    only the clips its published rows draw. Publication and a named-target
    preview (`chargen.studio`) both make them here."""
    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.chargen.rig import write_character

    from ._band_instruments import PERFORMANCE_ROWS

    with _resident_rig_options(game) as options:
        library = _instrument_library(build(spec), game) if "workshop_wrench" in game.get("gear", []) or set(publication_rows(game)).intersection(PERFORMANCE_ROWS) else None
        return write_character(spec, out_dir, rows=publication_rows(game), library=library, draw=draw, **options)


#: The files that turn a resident's recipe into character files, besides
#: the generator: a named-target preview's cache names them.
RECIPE_CODE = (Path(__file__), Path(__file__).with_name("_townsfolk_gear.py"),
               Path(__file__).with_name("_fantasy_gear.py"),
               Path(__file__).with_name("_authority_leadership.py"),
               Path(__file__).with_name("_authority_state_gear.py"),
               Path(__file__).with_name("_gatewright_gear.py"),
               Path(__file__).parent.parent / "_gate_analyzer_art.py",
               Path(__file__).parent.parent / "_authority_insignia.py",
               Path(__file__).with_name("_band_agents_gear.py"),
               Path(__file__).with_name("_band_instruments.py"),
               Path(__file__).with_name("_quine_gear.py"),
               Path(__file__).with_name("_authority_gear.py"))


def _profile_inputs(path: Path) -> list[Path]:
    from ambition_sprite2d_renderer.chargen.face import expression_profile_path

    profile = (yaml.safe_load(path.read_text(encoding="utf8")).get("face") or {}).get("expression_profile")
    game = yaml.safe_load(path.read_text(encoding="utf8")).get("game") or {}
    shared = wardrobes()[game["wardrobe"]] if game.get("wardrobe") else {}
    profile = profile or shared.get("face", {}).get("expression_profile")
    return ([expression_profile_path(profile)] if profile else []) + ([WARDROBES] if shared else [])


def _rig_cache_key(path: Path) -> Tuple[Path, str]:
    text = path.read_text(encoding="utf8")
    return path.resolve(), text + "\n".join(p.read_text(encoding="utf8") for p in _profile_inputs(path))


def _cached_rigs(key: Tuple[Path, str]) -> Tuple[dict, dict] | None:
    rigs = _WRITTEN.get(key)
    if rigs is not None and all(rig.is_file() for facing in rigs for rig in facing.values()):
        return rigs
    return None


def _rigs(path: Path, spec: CharacterSpec, game: dict, out_dir: Path) -> Tuple[dict, dict]:
    key = _rig_cache_key(path)
    rigs = _cached_rigs(key)
    if rigs is None:
        files = write_resident(spec, game, out_dir)
        rigs = (files.rigs, files.mirrored_rigs)
        _WRITTEN[key] = rigs
    return rigs


def _publish_dyed(spec: CharacterSpec, game: dict, out_dir: Path, *, target: str, metadata: dict, rows: list, grip: str):
    """The sheet of a resident on a shared body: neutral pictures, and a tint
    for each track. Its still has the colours that the game shows."""
    from ambition_sprite2d_renderer.authoring.part_flipbook import parts_apart
    from ambition_sprite2d_renderer.authoring.texel_density import shared_body
    from ambition_sprite2d_renderer.chargen.dye import Dyer
    from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM

    dyer = Dyer()
    files = write_resident(spec, game, out_dir, draw=dyer)
    frame = json.loads(next(iter(files.rigs.values())).read_text(encoding="utf8"))["frame"]
    pixels = spec.body.height_cm * PX_PER_CM * frame.get("render_scale", 1)
    size = shared_body.set((pixels, wardrobes()[game["wardrobe"]]["world_height"]))
    try:
        with parts_apart():
            outputs = publish_sheet(spec, out_dir, files.rigs, target=target, metadata=metadata, rows=rows, grip=grip,
                                    mirrored=files.mirrored_rigs, tints=dyer.tints)
    finally:
        shared_body.reset(size)
    with _resident_rig_options(game) as options:
        write_idle_canonical(target, spec, out_dir, **options)
    return outputs


def _make(path: Path):
    target = path.name.removesuffix(".chargen.yaml")

    def render(out_dir: str | Path, **opts):
        del opts
        spec, game = load(path)
        meta = _game_metadata(spec, game)
        rows = publication_rows(game)
        grip = game.get("grip", "blade")
        if game.get("wardrobe"):
            return _publish_dyed(spec, game, Path(out_dir), target=target, metadata=meta, rows=list(rows), grip=grip)
        rigs, mirrored = _rigs(path, spec, game, Path(out_dir))
        return publish_sheet(spec, Path(out_dir), rigs, target=target, metadata=meta, rows=list(rows), grip=grip, mirrored=mirrored)

    def render_canonical(out_dir: str | Path, **opts) -> Path:
        del opts
        from ambition_sprite2d_renderer.authoring.sheet_build import write_canonical

        spec, game = load(path)
        out_dir = Path(out_dir)
        rows = publication_rows(game)
        prepared = _cached_rigs(_rig_cache_key(path))
        if prepared is None and rows[0] == "idle":
            with _resident_rig_options(game) as options:
                return write_idle_canonical(target, spec, out_dir, **options)
        rigs, mirrored = prepared if prepared is not None else _rigs(path, spec, game, out_dir)
        sheet = RiggedCharacter(rigs, rows[:1], mirrored)
        return write_canonical(target, sheet.rows(), sheet.render_frame, out_dir)

    return target, render, render_canonical


def _targets() -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for path in sorted(SPECS.glob("*.chargen.yaml")):
        target, render, render_canonical = _make(path)
        out[target] = {"render": render, "render_canonical": render_canonical, "actor_metadata": lambda path=path: _metadata(path),
                       "data": [path, *_profile_inputs(path)], "inspection": lambda path=path: inspection(path)}
    return out


TARGETS = _targets()

__all__ = ["GAME_FIELDS", "RECIPE_CODE", "SPECS", "TARGETS", "check_game", "load", "write_resident"]
