"""A character drawn in neutral has one tint for each part."""
from ambition_sprite2d_renderer.chargen.drawkit import Part
from ambition_sprite2d_renderer.chargen.dye import NEUTRAL, Dyer
from ambition_sprite2d_renderer.chargen.svgout import Dye, El, light, mix, shade

COLORS = {"skin": "#805030", "hair": "#201810", "top": "#f2eee4", "outer": "#2c3c8a", "bottom": "#444444", "shoe": "#222222", "accent": "#e8b43a"}


def _dye(role):
    return Dye(NEUTRAL[role], (role,))


def test_a_mixed_colour_keeps_its_role():
    cloth = _dye("outer")
    assert shade(cloth).roles == ("outer",) and not shade(cloth).lit
    assert light(cloth, 0.3).lit and light(cloth, 0.3).relit("#2c3c8a") == light("#2c3c8a", 0.3)
    assert mix(cloth, _dye("skin"), 0.5).roles == ("outer", "skin")


def test_a_border_is_a_layer_with_its_own_colour_and_the_ink_joins_the_cloth():
    outer, accent = _dye("outer"), _dye("accent")
    ink = El("M0", fill="#221630")
    grey = Part("near_skirt__outer", "near_leg_u", 32.0, [ink, El("M1", fill=outer), El("M2", fill=shade(outer)), El("M3", fill=accent)], "Skirt")
    layers = Dyer._layers(grey, grey, COLORS)
    assert [(name, len(elements)) for name, elements, _tint in layers] == [("near_skirt__outer", 3), ("near_skirt__outer.accent", 1)]
    assert layers[0][2][2] > layers[0][2][0], "the blue of the robe"


def test_a_part_whose_colour_lost_its_role_keeps_its_own_paint():
    grey = Part("torso__top", "torso", 26.0, [El("M1", fill="#eeeeee")], "Top")
    own = Part("torso__top", "torso", 26.0, [El("M1", fill="#8899aa")], "Top")
    assert Dyer._layers(own, grey, COLORS) is None
