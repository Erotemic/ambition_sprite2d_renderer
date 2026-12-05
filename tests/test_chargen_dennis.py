"""Dennis uses the shared humanoid hand, tool grip, and combat motion library."""
import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import modeled_hands
from ambition_sprite2d_renderer.chargen.limbs import arm_profile
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.sheets import RiggedCharacter
from ambition_sprite2d_renderer.targets.characters.townsfolk import (
    SPECS, inspection, load, publication_rows, write_resident,
)

PATH = SPECS / "dennis_finch.chargen.yaml"


def test_dennis_recipe_retains_identity_and_supports_combat_rows():
    spec, game = load(PATH)
    assert game["character_id"] == "npc_creator"
    assert spec.head.species == "finch"
    assert spec.body.height_cm == 180
    assert game["action_set"] == "dennis_defender"
    chosen = set(publication_rows(game))
    assert {"idle", "talk", "death", "death_idle", "fight_idle", "fight_walk",
            "jab_2", "item_swing", "jab_3", "shield_hold", "spot_dodge"} <= chosen
    assert chosen <= set(inspection(PATH)["available"])


@pytest.mark.parametrize("species,expected", [("human", True), ("finch", True), ("dog", False)])
def test_hand_and_forearm_use_the_same_model(species, expected):
    fig = build(generate("average_male", 13, {"head": {"species": species}}))
    assert modeled_hands(fig) is expected
    for side in ("left", "right"):
        assert (arm_profile(fig, side, False) is not None) is expected


def test_resident_rig_carries_wrench_on_the_animated_grip(tmp_path):
    spec, game = load(PATH)
    files = write_resident(spec, game, tmp_path)
    sheet = RiggedCharacter(files.rigs, publication_rows(game), files.mirrored_rigs)
    for doc in sheet.docs.values():
        parts = {part["name"]: part for part in doc.parts}
        assert {"near_hand_open", "far_hand_open", "near_hand", "far_hand"} <= parts.keys()
        assert parts["wrench"]["bone"] == parts["near_hand"]["bone"] == "near_grip"
        assert parts["wrench"]["opacity_channel"] == parts["near_hand"]["opacity_channel"]
        assert parts["wrench"]["pivot"] == parts["near_hand"]["pivot"]
    # The three contacts extend the intended limb in front of the body.
    for clip, joint, phase in (("jab_2", "far_grip", .45),
                               ("item_swing", "near_grip", .38),
                               ("jab_3", "near_leg_foot", .45)):
        doc = sheet.docs[sheet.views[clip]]
        world, _ = doc.solve(clip, phase)
        assert world[joint].origin[0] - doc.frame["center_x"] > 20
