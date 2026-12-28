"""Palette swaps of the redrawn cast."""
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.targets.characters import galwah_v2, mallory_malice_v2  # noqa: F401  (they fill the table of colours)
from ambition_sprite2d_renderer.targets.characters import alice_v3, bob_v2, earl_v2, eve_v2, fia_v4, mallory_v2, oiler_v2  # noqa: F401
from ambition_sprite2d_renderer.targets.characters._alice_v3.head import C
from ambition_sprite2d_renderer.targets.characters._cast import palette


@pytest.mark.parametrize("who, swap", [(w, s) for w, (_, swaps) in palette.SWAPS.items() for s in swaps])
def test_a_swap_names_real_colours_and_leaves_the_skin(who, swap):
    prefix, swaps = palette.SWAPS[who]; changed = palette.colours(prefix, swaps[swap])
    assert changed and all(k in C for k in changed) and not any(k.startswith(prefix + "skin") for k in changed)


def test_a_shade_follows_its_colour_and_can_be_named():
    changed = palette.colours("g_", dict(coat="#808080")); assert changed["g_coat_sh"] != C["g_coat_sh"]
    assert palette.rgb(changed["g_coat_sh"])[0] < 128 and palette.colours("g_", dict(coat="#808080", coat_sh="#010203"))["g_coat_sh"] == "#010203"
    assert palette.follow(C["g_coat"], C["g_coat_sh"], C["g_coat"]) == C["g_coat_sh"]
    with pytest.raises(ValueError, match="no such colours"): palette.colours("g_", dict(cape="#808080"))


def test_an_actor_in_a_swap_has_the_same_shapes_and_the_table_is_as_before():
    actor = galwah_v2.actor(); before = dict(C); swap = replace(actor, name="swap", palette=palette.colours("g_", palette.SWAPS["galwah"][1]["royal"]))
    a, b = (x.posed("idle", 0.0, "quarter", "calm")[0] for x in (actor, swap)); assert C == before
    assert [(p.track, p.point, p.angle) for p in a] == [(p.track, p.point, p.angle) for p in b] and "".join(p.svg for p in a) != "".join(p.svg for p in b)
    assert "".join(p.svg for p in actor.posed("idle", 0.0, "quarter", "calm")[0]).count(C["g_coat"]) > 0
