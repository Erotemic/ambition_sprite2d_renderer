"""The first look of Sybil."""

from __future__ import annotations

from functools import lru_cache

import pytest

from ambition_sprite2d_renderer.chargen import extras, face, rig
from ambition_sprite2d_renderer.experiments.sybil_chargen import __main__ as study
from ambition_sprite2d_renderer.experiments.sybil_chargen.cartoon_head import Head, head_parts
from ambition_sprite2d_renderer.targets.characters import sybil


@lru_cache(maxsize=None)
def drawn(look):
    worn = study.LOOKS[look]
    with extras.using(head=lambda *a: head_parts(*a, look=worn.head), dress=worn.dress):
        _, views = rig.draw_views(study.character_spec(look))
    return {dv.view.key: {p.name: p for p in dv.parts} for dv in views}


@pytest.mark.parametrize("look", study.LOOKS)
def test_each_look_draws_in_each_view_with_a_face_for_each_channel(look):
    views = drawn(look)
    assert len(views) == 5
    for key, parts in views.items():
        assert parts["head"].bone == "head" and "nan" not in str(parts["head"].els)
        if not key.startswith("back"):
            assert {face.eyes_part(n) for n in face.FACES} <= set(parts)
            assert parts["face_blink"].opacity == "face_blink_vis"


def test_a_target_is_published_for_each_look():
    assert set(sybil.TARGETS) == set(study.LOOKS) == set(sybil.WORK)
    assert {t["actor_metadata"]["actor"]["character_id"] for t in sybil.TARGETS.values()} == {f"npc_{name}" for name in study.LOOKS}
