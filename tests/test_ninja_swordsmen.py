"""Structural rendering checks for the ninjas of the Shadow Dojo: the Heavy, the Duelist and the Oni Leader."""

from __future__ import annotations

from test_ninja_heavy import _opaque_component_sizes

import pytest

from ambition_sprite2d_renderer.targets.characters import ninja_heavy, ninja_shadow_duelist, ninja_shadow_oni_leader

SWORDSMEN = pytest.mark.parametrize("who", [ninja_shadow_duelist, ninja_shadow_oni_leader], ids=["duelist", "oni_leader"])
NINJAS = pytest.mark.parametrize("who", [ninja_heavy, ninja_shadow_duelist, ninja_shadow_oni_leader], ids=["heavy", "duelist", "oni_leader"])


@SWORDSMEN
def test_a_swordsman_of_the_dojo_is_connected_in_every_pose(monkeypatch, who) -> None:
    """No limb, head, foot, scarf, horn or held sword is a piece that floats
    by itself.

    The line of a cut and the dust of a dash are not parts of him. When the
    sword is out of his hand (the pose key ``held`` is 0) it can be a second
    piece."""
    monkeypatch.setattr(who.X, "effects", lambda ctx: [])
    assert "front" in who.X.front_poses, "he has a row that faces the viewer, to turn through"
    failures = []
    for animation, frame_count, _frame_ms in who.ROWS:
        for frame_idx in range(frame_count):
            image = who._render_frame(animation, frame_idx, frame_count)
            # A row that faces the viewer has no pose key ``held``: the sword is in his hand.
            side = who.X.poses.get(animation) if animation not in who.X.front_poses else None
            held = side is None or float(who.X.full(side(frame_idx, frame_count))["held"]) >= 0.5
            significant = [size for size in _opaque_component_sizes(image) if size >= 20]
            if len(significant) not in ((1,) if held else (1, 2)):
                failures.append((animation, frame_idx, held, significant))

    assert failures == []


@NINJAS
def test_a_ninja_of_the_dojo_shows_no_skin_and_his_eyes_are_red(who) -> None:
    """The ninjas show no skin, and their eyes are red lights in the dark
    (Jon, 2026-10-13: "the same red eyes and dark shadows"; and of the heavy,
    "Do the same thing with the ninja heavy in terms of the eyes"): the
    heavy's and the duelist's are in the slit of the hood, the leader's in the
    sockets of his mask."""
    def is_skin(pixel) -> bool:
        r, g, b, a = pixel
        # Skin; not the brass of his sword (its green is far over its blue), not
        # its steel, and not the light of his red scarf (it has little green).
        return a > 200 and r > 150 and r > g > b > 90 and g > 120 and g - b < 60 and r - b > 40

    def is_eye(pixel) -> bool:
        r, g, b, a = pixel
        return a > 200 and r > 215 and g < 90 and b < 90

    image = who._render_frame("idle", 0, dict((row, n) for row, n, _ms in who.ROWS)["idle"]).convert("RGBA")
    box = image.getbbox()
    width, height = image.size
    pixels = image.load()
    # A face or a hand is tens of pixels. A few pixels are where his brass meets a dark edge.
    assert len([(x, y) for y in range(height) for x in range(width) if is_skin(pixels[x, y])]) < 10
    # His eyes are in his head: the top quarter of him (the leader's horns are over his head).
    eye_rows = {y for y in range(int(box[1] + (box[3] - box[1]) * 0.25)) for x in range(width) if is_eye(pixels[x, y])}
    assert eye_rows


def test_a_duelist_throws_from_an_open_hand_in_front_of_him() -> None:
    """The star is in his far hand, clear of his body, until each release."""
    who = ninja_shadow_duelist
    count = who.SHURIKEN_FRAMES
    for i in range(count):
        ctx = who.X.frame_context("shuriken_throw", i, count)
        stars = [stamp for stamp in who.X.effects(ctx) if stamp[2] == "star"]
        thrown = who.SHURIKEN_RELEASES[0] <= i < who.SHURIKEN_RELEASES[0] + 2 or i >= who.SHURIKEN_RELEASES[1]
        assert bool(stars) == (i >= 2 and not thrown), i
        if stars:
            x, y = stars[0][1]
            assert abs(x - ctx.far_hand[0]) < 5 and abs(y - ctx.far_hand[1]) < 6
            assert ctx.far_hand[0] > ctx.neck[0]
    for i in who.SHURIKEN_RELEASES:
        ctx = who.X.frame_context("shuriken_throw", i, count)
        assert ctx.far_hand[0] - ctx.hip[0] > 35


def test_the_leader_throws_his_star_from_the_hand_that_catches_it() -> None:
    """The star is behind his closed hand but for its flight, and the hand is
    where the star comes back to."""
    who = ninja_shadow_oni_leader
    count, a, b = who.WINDMILL_FRAMES, who.WINDMILL_RELEASE, who.WINDMILL_CATCH
    hands = {}
    for i in range(count):
        ctx = who.X.frame_context("windmill_throw", i, count)
        hands[i] = ctx.far_hand
        stars = who._windmill_in_hand(ctx)
        assert bool(stars) == (3 <= i < a or b <= i <= b + 4), i
        assert all(at == ctx.far_hand for _part, at, *_ in stars)
    assert abs(hands[a][0] - hands[b][0]) < 6 and abs(hands[a][1] - hands[b][1]) < 6
