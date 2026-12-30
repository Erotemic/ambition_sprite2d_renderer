"""Palette swaps of the redrawn cast."""
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.targets.characters import galwah_v2, mallory_malice_v2  # noqa: F401  (they fill the table of colours)
from ambition_sprite2d_renderer.targets.characters import alice_v3, bob_v2, earl_v2, eve_v2, fia_v4, mallory_v2, oiler_v2, sybil_v2  # noqa: F401
from ambition_sprite2d_renderer.targets.characters._alice_v3.head import C
from ambition_sprite2d_renderer.targets.characters._cast import palette, swaps as table


@pytest.mark.parametrize("who, swap", [(w, s) for w, (_, named) in table.SWAPS.items() for s in named])
def test_a_swap_names_real_colours_and_leaves_the_skin(who, swap):
    prefix, named = table.SWAPS[who]; changed = palette.colours(prefix, named[swap])
    assert changed and all(k in C for k in changed) and not any(k.startswith(prefix + "skin") for k in changed)


def test_a_shade_follows_its_colour_and_can_be_named(monkeypatch):
    monkeypatch.setattr(palette, "C", {})
    palette.register(coat="#404060", coat_sh=None, hair="#703020", hair_sh="#402010")
    changed = palette.colours("", dict(coat="#808080", hair="#808080"))
    assert changed["coat_sh"] == changed["coat"]
    assert palette.rgb(changed["hair_sh"])[0] < 128
    assert palette.colours("", dict(coat="#808080", coat_sh="#010203"))["coat_sh"] == "#010203"
    assert palette.follow("#703020", "#402010", "#703020") == "#402010"
    with pytest.raises(ValueError, match="no such colours"):
        palette.colours("", dict(cape="#808080"))


def test_an_actor_in_a_swap_has_the_same_shapes_and_the_table_is_as_before():
    actor = galwah_v2.actor(); before = dict(C); swap = replace(actor, name="swap", palette=palette.colours("g_", table.SWAPS["galwah"][1]["royal"]))
    a, b = (x.posed("idle", 0.0, "quarter", "calm")[0] for x in (actor, swap)); assert C == before
    assert [(p.track, p.point, p.angle) for p in a] == [(p.track, p.point, p.angle) for p in b] and "".join(p.svg for p in a) != "".join(p.svg for p in b)
    assert "".join(p.svg for p in actor.posed("idle", 0.0, "quarter", "calm")[0]).count(C["g_coat"]) > 0


def test_each_team_has_a_swap_and_the_forms_of_mallory_agree():
    assert set(table.TEAMS) == set(table.SWAPS)
    for who, team in table.TEAMS.items(): assert len(team) == 4 and team.count(None) <= 1 and all(t is None or t in table.SWAPS[who][1] for t in team)
    base, chaos, heart = (table.SWAPS[k][1] for k in ("mallory", "chaos", "heart")); assert set(base) == set(chaos) == set(heart) and all(chaos[k]["hair"] == heart[k]["hair"] for k in chaos)
