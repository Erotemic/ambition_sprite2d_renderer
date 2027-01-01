"""The people who are drawn on ``_person_rig``: each sheet has the rows it
names, and no frame of it is cut by the edge of its cell."""
from __future__ import annotations

import importlib
from pathlib import Path
import subprocess
import sys

import pytest

from ambition_sprite2d_renderer.targets.characters import _person_rig

#: module -> the sheets it publishes.
MODULES = {
    "girdle": ("girdle",),
    "neil_ongras_turfson": ("neil_ongras_turfson",),
    "m_leblanc": ("m_leblanc",),
    "python_goras": ("python_goras",),
    "galwah": ("galwah",),
    "jeff_hinter": ("jeff_hinter",),
    "jeff_hinter_armored": ("jeff_hinter_armored",),
    "marie_curry": ("marie_curry",),
    "leib_knives": ("leib_knives",),
    "mami_marzakhani": ("mami_marzakhani",),
    "anne_druid": ("anne_druid",),
    "davy_hylbert": ("davy_hylbert",),
    "pipi_tau": ("pipi_tau",),
    "paradox_barber": ("paradox_barber",),
    "data_lovelace": ("data_lovelace",),
    "georg_canter": ("georg_canter",),
    "admiral_grass_hopper": ("admiral_grass_hopper",),
    "joseph_furrier": ("joseph_furrier",),
    "fascist_enforcer": ("fascist_enforcer",),
    "wolfenstein": ("wolfenstein",),
    "evil_heavy": ("evil_heavy",),
    "evil_failed_prototype": ("evil_failed_prototype",),
}
SHEETS = [(module, sheet) for module, sheets in MODULES.items() for sheet in sheets]


def test_side_frames_render_without_the_round_dependencies():
    subprocess.run([sys.executable, "-c", """
import importlib
import sys

class WithoutRoundRenderer:
    def find_spec(self, fullname, path=None, target=None):
        if (fullname == "numpy" or fullname.startswith("numpy.")
                or fullname.endswith(("._round_cast", "._person_round", "._round_wear"))
                or "._round_looks." in fullname):
            raise ModuleNotFoundError(fullname, name=fullname)

sys.meta_path.insert(0, WithoutRoundRenderer())
package = "ambition_sprite2d_renderer.targets.characters."

def draw_idle(rows, render):
    count = next(n for row, n, _ in rows if row == "idle")
    assert render("idle", 0, count).getbbox() and "numpy" not in sys.modules

for name in ("anne_druid", "leib_knives", "marie_curry"):
    character = importlib.import_module(package + name)
    draw_idle(character.ROWS, character._render_frame)

crew = importlib.import_module(package + "crypto_crew")
for target, person in crew.PEOPLE.items():
    assert target in crew.ROUNDS
    draw_idle(person.rows, crew.frame_of(target))

for name in ("ninja_heavy", "ninja_shadow_duelist"):
    family = importlib.import_module(package + name)
    assert set(family.ROUNDS) == set(family.TARGETS)
    for made in family.MADE.values():
        draw_idle(made.X.rows, made.X.render_frame)
"""], cwd=Path(__file__).resolve().parents[1], check=True)


def test_native_frame_size_is_local_to_the_request(monkeypatch):
    from ambition_sprite2d_renderer.targets.characters import ninja_shadow_oni_leader as oni

    person = oni.X
    counts = {row: count for row, count, _ in person.rows}
    idle_count = counts["idle"]
    sheet_frame = person.render_frame("idle", 0, idle_count)
    effects = person.effects
    nested_frames = []

    def preview_effects(ctx):
        if ctx.i == 1:
            nested_frames.append(person.render_frame("idle", 0, idle_count))
        return effects(ctx)

    monkeypatch.setattr(person, "effects", preview_effects)
    native = person.render_frame("idle", 1, idle_count, native=True)
    assert native.size == person.K.canvas
    assert len(nested_frames) == 1
    assert nested_frames[0].size == person.K.out
    assert nested_frames[0].tobytes() == sheet_frame.tobytes()

    index = oni.TURN_FRONT[0]
    turn_count = counts["turnaround"]
    native_front = person.render_frame("turnaround", index, turn_count, native=True)
    sheet_front = person.render_frame("turnaround", index, turn_count)
    assert native_front.size == person.K.canvas
    assert person.K.downsample(native_front).tobytes() == sheet_front.tobytes()


def test_coincident_cast_joint_aims_down():
    from ambition_sprite2d_renderer.targets.characters._ai_era_kit import solve

    root = (3.0, 4.0)
    joint, tip = solve(root, (3.0005, 4.0), 10.0, 8.0, 0.5)

    assert joint[0] < root[0]
    assert tip == pytest.approx((3.0, 6.05))
    assert solve(root, root, 10.0, 8.0, 0.5) == (joint, tip)


def _person(module: str, sheet: str):
    importlib.import_module(f"ambition_sprite2d_renderer.targets.characters.{module}")
    return _person_rig.CAST[sheet]


@pytest.mark.parametrize("module,sheet", SHEETS)
def test_every_row_of_the_sheet_has_a_pose(module, sheet):
    _person(module, sheet).check()


def test_an_idle_row_is_one_the_game_knows():
    """The game plays `idle` (or `rest`) for a body at rest."""
    for module, sheet in SHEETS:
        rows = {name for name, _frames, _ms in _person(module, sheet).rows}
        assert rows & {"idle", "rest"}, sheet


def test_the_armored_hinter_is_the_man_of_the_other_sheet():
    """A character with a transform is one character with two sides: the
    armored sheet has the build, the stance and the head of the plain one,
    and the two changes meet at the same poses."""
    from ambition_sprite2d_renderer.targets.characters import jeff_hinter as plain
    from ambition_sprite2d_renderer.targets.characters import jeff_hinter_armored as armored

    assert armored.X.b is plain.X.b
    assert armored.X.rest == plain.X.rest
    pose = plain.X.full(plain.X.poses["idle"](0, 8))
    assert [name for _piece, name in armored.X.head_layers(pose)][: len(plain.X.head_layers(pose))] == [name for _piece, name in plain.X.head_layers(pose)]
    frames = dict((name, n) for name, n, _ms in armored.X.rows)["transform"]
    assert plain.TRANSFORM in plain.X.rows
    first = armored.X.render_frame("transform", 0, frames)
    last = armored.X.render_frame("transform", frames - 1, frames)
    assert first.tobytes() != last.tobytes()
    assert last.tobytes() == plain.X.render_frame("transform", 0, frames).tobytes()
    assert first.tobytes() == plain.X.render_frame("transform", frames - 1, frames).tobytes()


def test_a_mans_chest_does_not_stand_out_of_his_trunk():
    """`make_torso` is the trunk of a man: its chest is not in front of the
    wider of the shoulder and the waist by more than `CHEST_OUT`, whatever a
    character asks for."""
    kit = _person_rig.Kit((208, 176))
    narrow = _person_rig.make_torso(kit, ("t_narrow",), (200, 60, 60, 255), (120, 30, 30, 255), front=(8.0, 13.0, 8.0, 9.0))
    flat = _person_rig.make_torso(kit, ("t_flat",), (200, 60, 60, 255), (120, 30, 30, 255), front=(8.0, 8.0 + _person_rig.CHEST_OUT, 8.0, 9.0))
    assert narrow(0, 0)[0].getchannel("A").tobytes() == flat(0, 0)[0].getchannel("A").tobytes()
