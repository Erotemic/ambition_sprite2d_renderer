"""An animal with scales sheds no feathers, and its hit and its dust still show."""

from importlib import import_module

import pytest

TARGETS = "ambition_sprite2d_renderer.targets.characters."


@pytest.mark.parametrize("name", ("triceratops", "pachycephalosaurus", "dilophosaurus", "compsognathus"))
def test_no_feather_is_drawn(name):
    fx = import_module(TARGETS + name).BIRD
    placed = []
    fx.glyphs.place = lambda _canvas, glyph, _at, weight, **_: placed.append((glyph, weight))
    world, _ = fx.doc().solve("idle", 0.0)
    fx._front(None, 0.5, world, {"fx.feathers": 1.0, "fx.drift": 1.0, "fx.hit": 1.0})
    assert not [glyph for glyph, _ in placed if "feather" in glyph]
    assert ("hit", 1.0) in placed


def test_a_bird_still_sheds_feathers():
    fx = import_module(TARGETS + "dodo") if hasattr(import_module(TARGETS + "dodo"), "BIRD") else import_module(TARGETS + "ostrich")
    assert fx.BIRD.feather_names
