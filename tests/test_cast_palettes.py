"""Palette swaps of the redrawn cast."""
from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring import recolour
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.targets.characters import cast_swaps, galwah_v2, mallory_malice_v2  # noqa: F401  (they fill the table of colours)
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
    assert "".join(actor.marks.real(p.svg) for p in actor.posed("idle", 0.0, "quarter", "calm")[0]).count(C["g_coat"]) > 0


def test_each_team_has_a_swap_and_the_forms_of_mallory_agree():
    assert set(table.TEAMS) == set(table.SWAPS)
    for who, team in table.TEAMS.items(): assert len(team) == 4 and team.count(None) <= 1 and all(t is None or t in table.SWAPS[who][1] for t in team)
    base, chaos, heart = (table.SWAPS[k][1] for k in ("mallory", "chaos", "heart")); assert set(base) == set(chaos) == set(heart) and all(chaos[k]["hair"] == heart[k]["hair"] for k in chaos)


#: What can be drawn in another way than the plain body: a form in the row of the other form, clothes that fly, a flash of light.
HARD = {"fia_v4": ("transform", 7), "oiler_v2": ("transform", 9), "oiler_buff_v2": ("transform", 9), "alice_v3": ("walk", 2), "bob_v2": ("walk", 2)}


def _frame(target, row, index, count, look=None):
    """One frame, drawn in the colours of ``look``."""
    if target in cast_swaps.BY_NAME:
        prefix, named = table.SWAPS[table.RECOLOURED[target]]
        with palette.worn(palette.colours(prefix, named[look]) if look else {}):
            if target == "alice_v3": return alice_v3.AliceSheet((row,)).render_frame(row, index, count)
            bob_v2._doc.cache_clear()
            try: return bob_v2.render_frame(row, index, count)
            finally: bob_v2._doc.cache_clear()
    return (cast_swaps._actor(table.RECOLOURED[target], target, look) if look else cast_swaps._plain(target)).frame_of(row, index, count)


@pytest.mark.parametrize("target", table.RECOLOURED)
def test_a_look_published_as_colours_is_the_look_drawn_on_its_own(target, tmp_path):
    """The masks over the art of the character, against a drawing in the other colours."""
    row, count = HARD.get(target, ("idle", 1)); look = list(table.SWAPS[table.RECOLOURED[target]][1])[1]
    if target in cast_swaps.BY_NAME:
        cast_swaps._module(target).render(tmp_path, rows=[row]); count = alice_v3.AliceSheet((row,)).rows()[0][1] if target == "alice_v3" else bob_v2.rows_of((row,))[0][1]
    else:
        actor = replace(cast_swaps._plain(target)); actor.rows = [(name, count, *rest) for name, _, *rest in actor.rows if name == row]; actor.render(tmp_path)
    recolour.copied_sheet(target, f"{target}_{look}", tmp_path, tmp_path)
    book = PartFlipbook.from_published(tmp_path / f"{target}_{look}_parts.ron")
    # A form can have none of the colours: Fia's is black, and the big Oiler has no coat.
    shown = 0
    for index in sorted({0, count // 3, count // 2, count - 1}):
        got = book.recompose(row, index); want = _frame(target, row, index, count, look); plain = _frame(target, row, index, count)
        flat = lambda image: np.asarray(Image.alpha_composite(Image.new("RGBA", want.size, (110, 120, 130, 255)), image.resize(want.size)).convert("RGB"), np.int16)
        body = np.asarray(want)[..., 3] > 0
        far = lambda image: np.abs(flat(image) - flat(want)).max(-1)[body].mean()
        assert far(got) < 6
        shown = max(shown, far(plain))
    assert shown > 6
