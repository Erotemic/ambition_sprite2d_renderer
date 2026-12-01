"""People of the cast in the round (``_round_cast.Round``): each person in
``PEOPLE`` draws in the views they have no art for, inside their
frames, standing where their own rows stand; and a true left view is not the
mirror of the right one (each rests with the two hands doing different
things)."""
from __future__ import annotations

import importlib
from dataclasses import replace
import math

import numpy as np
import pytest
from PIL import ImageOps

from ambition_sprite2d_renderer.targets.characters import _person_round as O

PEOPLE = ("anne_druid", "davy_hylbert", "erdish", "galwah", "jeff_hinter", "joseph_furrier", "leib_knives", "m_leblanc", "mami_marzakhani", "marie_curry",
          "neil_ongras_turfson", "paradox_barber", "pipi_tau", "python_goras", "ramen_nujan") + tuple(
    f"crypto_crew:{who}" for who in ("craig", "eve", "judy", "mallory", "olivia", "peggy", "sybil", "trent", "trudy", "victor", "walter")) + (
    "admiral_grass_hopper", "data_lovelace", "evil_failed_prototype", "evil_heavy", "evil_zombie", "fascist_enforcer", "georg_canter", "girdle",
    "jeff_hinter_armored", "ninja_heavy", "ninja_heavy:ninja_heavy_eye_band", "ninja_heavy:ninja_heavy_bare_arms", "ninja_kagero",
    "ninja_shadow_duelist", "ninja_shadow_duelist:ninja_shadow_duelist_eye_band", "ninja_shadow_duelist:ninja_shadow_duelist_blue_scarf",
    "ninja_shadow_oni_leader", "wolfenstein")


def _round(who):
    """``module`` (its ``ROUND``) or ``module:target`` (its ``ROUNDS[target]``:
    a module of many people, the crypto crew)."""
    module, _, target = who.partition(":")
    m = importlib.import_module(f"ambition_sprite2d_renderer.targets.characters.{module}")
    return m.ROUNDS[target] if target else m.ROUND


def _box(img):
    return img.getchannel("A").point(lambda a: 255 if a > 16 else 0).getbbox()


@pytest.mark.parametrize("who", PEOPLE)
def test_draws_in_the_round_inside_the_frame(who):
    r = _round(who)
    figure = r.figure()
    floor = _box(r.body.own_frames()["front_3q"])[3]
    for key in ("side", "back"):
        img = O.draw(r.body.K, figure, O.VIEW_BY_KEY[key])
        # The drawn size (a large kit draws at a scale of its frame).
        w, h = img.size
        box = _box(img)
        assert box is not None, key
        assert box[0] > 0 and box[1] > 0 and box[2] < w and box[3] < h, (key, box)
        # The person stands where the person's own rows stand.
        assert abs(box[3] - floor) <= 1, (key, box, floor)


@pytest.mark.parametrize("who", PEOPLE)
def test_a_true_left_view_is_not_the_mirror_of_the_right(who):
    r = _round(who)
    figure = r.figure()
    right = O.draw(r.body.K, figure, O.VIEW_BY_KEY["front_3q"])
    left = O.draw(r.body.K, figure, O.VIEW_BY_KEY["front_3q_left"])
    mirrored = np.asarray(ImageOps.mirror(right), float)
    differs = np.abs(np.asarray(left, float) - mirrored).max(axis=-1) > 60.0
    body = np.asarray(right.getchannel("A")) > 16
    # Measured 2026-10-25 (Hylbert): 417 of his 2658 pixels.
    assert differs.sum() > 0.05 * body.sum()


def test_held_club_uses_the_reachable_wrist_in_each_look():
    for look in ("ninja_heavy", "ninja_heavy_eye_band", "ninja_heavy_bare_arms"):
        original = _round(f"ninja_heavy:{look}")
        goal = (0., -25., 1000.)
        hand = replace(original.stance.hands["r"], at=goal)
        stance = replace(original.stance, hands={**original.stance.hands, "r": hand})
        posed = replace(original, stance=stance)

        parts = {part.name: part for part in posed.figure().parts}
        wrist = parts["r_arm"].joints[-1]
        assert math.dist(wrist, goal) > posed.body.upper + posed.body.fore
        assert parts["club"].joints[0] == wrist
        assert parts["club"].anchor == wrist


def test_upper_arm_art_follows_the_edited_stance():
    original = _round("evil_heavy")
    hand = replace(original.stance.hands["r"], at=(0., -38., 30.))
    stance = replace(original.stance, hands={**original.stance.hands, "r": hand})
    pose = replace(original, stance=stance)

    original_parts = {part.name: part for part in original.figure().parts}
    parts = {part.name: part for part in pose.figure().parts}
    emblem = parts["armband_emblem"].anchor
    shoulder, elbow, _ = parts["r_arm"].joints
    assert emblem != original_parts["armband_emblem"].anchor
    assert math.dist(shoulder, emblem) + math.dist(emblem, elbow) == pytest.approx(math.dist(shoulder, elbow))
    assert parts["armband"].anchor == pytest.approx(tuple((a + b) / 2. for a, b in zip(emblem, elbow)))
