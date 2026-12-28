"""Eve v2: her rows, her layer order, her accents and her body box."""
import pytest

from ambition_sprite2d_renderer.targets.characters import _eve_prism_fx as prism
from ambition_sprite2d_renderer.targets.characters import eve_v2
from ambition_sprite2d_renderer.targets.characters._alice_v3.parts import picture
from ambition_sprite2d_renderer.targets.characters.eve_sculpted import CLOCKS, ROWS

ACTOR = eve_v2.actor("eve_v2")
FRAMES = {row: count for row, count, _ in ACTOR.rows}
KEPT = list(ACTOR.motion.data["clips"])
TRUNK = {"cloak", "hips_ink", "hips", "tunic", "near_skirt", "far_skirt", "star", "head", "near_capelet"}


def scene(row, t, look="eve_v2"):
    return eve_v2.actor(look).scene(row, t)[0]


def test_both_looks_have_every_old_row():
    for name in eve_v2.LOOKS:
        assert {r for r, *_ in eve_v2.actor(name).rows} >= set(ROWS)


def test_every_part_of_every_row_fits_in_its_reach():
    """``picture`` raises an error if a part touches the edge of its reach."""
    seen = {}
    for name in eve_v2.LOOKS:
        for row in KEPT:
            for t in (0.0, 0.3, 0.6):
                seen.update({(p.svg, p.reach): row for p in scene(row, t, name)})
    for svg, reach in seen:
        picture(svg, reach, 0.12)


@pytest.mark.parametrize("row", ["idle", "jab", "smash_up", "air_back", "roll_forward", "prone_face_up", "turnaround", "turn_away"])
def test_a_frame_draws(row):
    assert ACTOR.frame_of(row, 1, FRAMES[row]).getchannel("A").getbbox()


@pytest.mark.parametrize("row", KEPT)
def test_her_far_arm_is_behind_her_and_her_near_arm_is_in_front(row):
    for t in (0.0, 0.35, 0.7):
        view = ACTOR.motion.at(row, t)[1].removesuffix("~")
        order = [p.track for p in ACTOR.posed(row, t)[0]]
        assert len(order) == len(set(order))
        if view not in ("quarter", "side"):
            continue
        at = {name: order.index(name) for name in order}
        body = [at[n] for n in TRUNK & set(at) if n != "cloak"] + [at[f"{s}_{n}"] for s in ("near", "far") for n in ("thigh", "shin", "boot")]
        assert at["cloak"] < min(at[f"far_{n}"] for n in ("sleeve", "forearm", "hand", "cuff"))
        assert max(at[f"far_{n}"] for n in ("sleeve", "forearm", "hand", "cuff")) < min(body)
        assert min(at[f"near_{n}"] for n in ("forearm", "hand", "cuff")) > max(body)
        assert at["near_sleeve"] > max(at["tunic"], at["near_skirt"], at["near_thigh"])


@pytest.mark.parametrize("row", [*prism.LIMBS, "special_down"])
def test_every_active_frame_of_a_strike_has_an_accent(row):
    first, last, total = CLOCKS[row]
    count, active = FRAMES[row], 0
    for i in range(count):
        t = ACTOR.time(row, i, count)
        if first <= t * total <= last:
            active += 1
            assert any(p.track.startswith("prism_") for p in scene(row, t)), i
    assert active or row in ("special_down",)


def test_a_grab_has_no_accent():
    for row in ("grab", "throw_forward", "idle", "walk"):
        assert not any(p.track.startswith("prism_") for i in range(5) for p in scene(row, i / 4))


@pytest.mark.parametrize("row", KEPT)
def test_no_foot_is_in_the_floor(row):
    for i in range(7):
        _, v = ACTOR.posed(row, i / 6)
        assert max(v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)) < v.s.floor + 1


def test_the_body_box_is_round_her_body():
    width, height = (n * ACTOR.pixels for n in ACTOR.frame)
    box = ACTOR.body_metrics(width, height)["body_pixel_bbox"]
    left, top, right, bottom = ACTOR.frame_of("idle", 0, FRAMES["idle"]).getchannel("A").getbbox()
    assert left <= box["x"] and box["x"] + box["w"] <= right
    assert abs(box["y"] - top) < 12 and abs(box["y"] + box["h"] - bottom) < 6


@pytest.mark.parametrize("row", list(eve_v2.ROLLS))
def test_a_roll_stays_on_the_floor(row):
    """The lowest pixel of her is at the floor in each frame after the kept start."""
    kept, start, _ = eve_v2.ROLLS[row]
    for i in range(FRAMES[row]):
        if kept and i / (FRAMES[row] - 1) <= kept + eve_v2.JOIN:
            continue
        low = ACTOR.frame_of(row, i, FRAMES[row]).getchannel("A").getbbox()[3] / ACTOR.pixels
        assert abs(low - ACTOR.ground) < 6, i


@pytest.mark.parametrize("row", ["air_back", "air_up", "air_forward", "air_neutral", "air_down", "smash_up", "fall"])
def test_every_part_fits_in_its_reach(row):
    """A part that is larger than its reach stops the publication of her whole sheet."""
    a = eve_v2.actor("eve_v2"); count = next(c for r, c, _ in a.rows if r == row)
    for i in range(count):
        for q in a.scene(row, a.time(row, i, count))[0]: picture(q.svg, tuple(q.reach), .12)


@pytest.mark.parametrize("view", ["front", "quarter", "side", "back"])
def test_she_is_whole_without_her_cloak(view):
    """Her body is not only what the cloak and hanging arms leave to be seen: she has a tunic, a belt and a skirt from all sides."""
    from dataclasses import replace
    parts, v = eve_v2.actor("eve_v2").figure(replace(eve_v2.look("calm", hood=False), cloak=False), view); names = {p.track for p in parts}
    assert {"tunic", "near_skirt"} <= names and not names & {"cloak", "near_capelet", "near_wrap", "star"}
    xs = [q[0] for q in v.bodice[:3]] + [q[0] for q in v.bodice[3:]]; sleeve = v.s.sleeve; J = [a["shoulder"][0] for a in v.rest_arms]
    if view != "side": assert min(xs) < min(J) + sleeve and max(xs) > max(J) - sleeve
