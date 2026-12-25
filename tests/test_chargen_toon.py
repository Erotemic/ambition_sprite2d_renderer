"""The cartoon look (``chargen/toon``): each garment, haircut and hat draws in
each view, and what the look does not have is an error."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ambition_sprite2d_renderer.chargen import spec as specs
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import draw_view
from ambition_sprite2d_renderer.chargen.face import all_face_channel_names
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, VIEWS
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.toon import figure, hair, head

RECORDS = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "data" / "townsfolk"
TOON = sorted(p for p in RECORDS.glob("*.chargen.yaml") if "\nfamily: toon\n" in p.read_text(encoding="utf8"))


def person(base="average_female", **sections):
    plain = {"hair": {"style": "short", "facial": "none"},
             "outfit": {"top": "shirt", "outer": "none", "bottom": "trousers", "shoes": "shoes", "hat": "none", "accessories": []}}
    data = {"base": base, "seed": 5, "family": "toon", **{k: {**plain.get(k, {}), **sections.get(k, {})} for k in {*plain, *sections}}}
    return specs.complete(data)


def parts(spec, view):
    return draw_view(build(specs.check(spec)), view, Canvas(2.5, (160.0, 580.0)))


CASES = ([("outfit", "top", v) for v in figure.TOPS] + [("outfit", "outer", v) for v in figure.OUTERS] + [("outfit", "bottom", v) for v in figure.BOTTOMS]
         + [("outfit", "shoes", v) for v in figure.SHOES] + [("outfit", "hat", v) for v in hair.HATS] + [("hair", "style", v) for v in hair.STYLES]
         + [("hair", "facial", v) for v in hair.BEARDS] + [("face", "nose", v) for v in head.NOSES] + [("face", "jaw", v) for v in head.JAWS]
         + [("face", "brow", v) for v in head.BROWS] + [("face", "mouth", v) for v in head.MOUTHS] + [("outfit", "outer_length", v) for v in figure.LENGTHS if v != "waist"])


@pytest.mark.parametrize("section, field, value", CASES)
def test_each_choice_draws_in_each_view(section, field, value):
    extra = {"outer": "coat"} if field == "outer_length" else {}
    spec = person("average_male" if field == "facial" else "average_female", **{section: {field: value, **extra}})
    for view in VIEWS:
        drawn = parts(spec, view)
        names = [p.name for p in drawn]
        assert len(names) == len(set(names))
        assert {"torso", "head", "near_arm_u", "far_arm_l", "near_leg_u", "near_foot"} <= set(names)
        assert "nan" not in "".join(el.xml for p in drawn for el in p.els)


def test_a_face_has_a_drawing_for_each_channel():
    channels = {p.opacity for p in parts(person(), VIEW_BY_KEY["front_3q"]) if p.opacity}
    assert set(all_face_channel_names()) <= channels


@pytest.mark.parametrize("section, field, value", [("outfit", "outer", "kimono"), ("outfit", "hat", "top_hat"), ("hair", "style", "afro")])
def test_a_choice_that_is_not_drawn_is_an_error(section, field, value):
    with pytest.raises(ValueError, match="the toon look has no"):
        parts(person(**{section: {field: value}}), VIEW_BY_KEY["front"])


def test_a_heavy_man_is_much_wider_than_a_slim_one():
    def waist(base):
        fig = build(specs.check(person(base)))
        return fig.torso.section(fig.y_waist).rx / fig.H
    assert waist("heavy_male") > 1.5 * waist("slim_male")


@pytest.mark.parametrize("path", TOON, ids=lambda p: p.name.split(".")[0])
def test_each_resident_of_the_look_draws(path):
    record = yaml.safe_load(path.read_text(encoding="utf8"))
    record.pop("game")
    for view in VIEWS:
        assert parts(specs.complete(record), view)


@pytest.mark.parametrize("hat", [h for h in hair.HATS if h != "none"])
@pytest.mark.parametrize("base, style, jaw", [("slim_female", "bun", "long"), ("heavy_male", "balding", "wide"), ("average_male", "curly", "square"), ("average_female", "bob", "round")])
def test_a_hat_covers_the_top_of_each_head_and_leaves_the_eyes(hat, base, style, jaw):
    """Above the edge of the hat no hair and no skin shows, and the eyes are
    not under it."""
    import numpy as np

    from ambition_sprite2d_renderer.authoring.draw_recorder import rasterize_svg
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    spec = person(base, hair={"style": style}, face={"jaw": jaw}, outfit={"hat": hat})
    fig = build(specs.check(spec))
    size = (240, 220)

    def paint(drawn):
        body = "".join(f'<g transform="{el.transform}">{el.xml}</g>' for p in drawn for el in p.els)
        top = 580.0 + fig.crown * 2.5
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="220" viewBox="40 {top - 70} 240 220">{body}</svg>'
        return np.asarray(rasterize_svg(svg, size))[..., 3] > 128
    for view in VIEWS:
        drawn = parts(spec, view)
        on_head = paint([p for p in drawn if p.name in ("head", "hair")])
        worn = paint([p for p in drawn if p.name == "hat"])
        place = head.Head(Stage(fig, view, Canvas(2.5, (160.0, 580.0))))
        # Hair can stand out beside the band. Over the band there is only hat.
        edge = min(b[1] for b in hair.seat(place.st, place, hat)) if hat in hair.BANDS else .20
        row = int(70 + (edge - .06) * fig.hh * 2.5)
        bare = on_head[:row] & ~worn[:row]
        assert bare.sum() < 25, f"{view.key}: {bare.sum()} pixels of the head show over the hat"
        if view.c > -.1:
            eyes = paint([p for p in drawn if p.name == "face_eyes__neutral"])
            assert (eyes & worn).sum() < .12 * eyes.sum(), f"{view.key}: the hat is over the eyes"
