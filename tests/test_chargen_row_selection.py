"""Additive recipe rows reuse the profiles and reject incompatible pose grips."""
from pathlib import Path

import pytest

from ambition_sprite2d_renderer.chargen.motion import GRIPS, WEAPON_VARIANT_GRIPS
from ambition_sprite2d_renderer.chargen.sheets import PUBLISH_ROWS, TOWNSFOLK_ROWS
from ambition_sprite2d_renderer.targets.characters.townsfolk import check_game, publication_rows


def recipe(**game):
    return {"game": {"character_id": "test_resident", "description": "Selection contract fixture", **game}}


@pytest.mark.parametrize("profile,base", [("townsfolk", TOWNSFOLK_ROWS), ("full", PUBLISH_ROWS)])
def test_additions_preserve_profile_order_and_deduplicate(profile, base):
    game = recipe(rows=profile, extra_rows=[base[0], "authored_extra", "authored_extra"])["game"]
    check_game(Path("fixture.chargen.yaml"), {"game": game})
    assert publication_rows(game) == [*dict.fromkeys(base), "authored_extra"]
    assert publication_rows({"rows": profile}) == list(base)


def test_explicit_rows_can_be_extended_and_default_stays_unchanged():
    assert publication_rows({}) == list(TOWNSFOLK_ROWS)
    assert publication_rows({"rows": ["idle", "custom", "idle"], "extra_rows": ["custom", "another"]}) == [
        "idle", "custom", "another"]


@pytest.mark.parametrize("value", [None, "item_thrust", [None], [""], [" "]])
def test_extra_rows_need_a_list_of_nonempty_names(value):
    with pytest.raises(ValueError, match="game.extra_rows"):
        check_game(Path("fixture.chargen.yaml"), recipe(extra_rows=value))


@pytest.mark.parametrize("field", ["rows", "extra_rows"])
def test_known_variants_require_a_supported_grip(field):
    for row, supported in WEAPON_VARIANT_GRIPS.items():
        for grip in GRIPS:
            data = recipe(grip=grip, **{field: [row]})
            if grip in supported:
                check_game(Path("fixture.chargen.yaml"), data)
            else:
                with pytest.raises(ValueError, match="needs one of these grips"):
                    check_game(Path("fixture.chargen.yaml"), data)


def test_optional_variants_do_not_expand_default_publication():
    for profile in ("townsfolk", "full"):
        assert set(publication_rows({"rows": profile})).isdisjoint(WEAPON_VARIANT_GRIPS)
