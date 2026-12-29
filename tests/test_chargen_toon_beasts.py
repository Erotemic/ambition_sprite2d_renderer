"""The heads of the animals in the cartoon look, and the kimono."""

import numpy as np
import pytest

from ambition_sprite2d_renderer.chargen import spec as specs
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.face import TALKING, VISEMES, mouth_part
from ambition_sprite2d_renderer.chargen.toon import library
from ambition_sprite2d_renderer.chargen.toon.beast import BEASTS
from ambition_sprite2d_renderer.chargen.toon.solid import cone, outline, thin
from test_chargen_toon import VIEW_BY_KEY, VIEWS, parts, person


def beast(species, base="average_female", portrait="", **more):
    return person(base, head={"species": species, **({"portrait": portrait} if portrait else {})}, **more)


def painted(drawn, fig, size=(420, 300)):
    from ambition_sprite2d_renderer.authoring.draw_recorder import rasterize_svg

    body = "".join(f'<g transform="{el.transform}">{el.xml}</g>' for p in drawn for el in p.els)
    top = 580.0 + fig.crown * 2.5
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="-40 {top - 120} {size[0]} {size[1]}">{body}</svg>'
    return np.asarray(rasterize_svg(svg, size))[..., 3] > 128


@pytest.mark.parametrize("species", BEASTS)
def test_each_animal_draws_in_each_view(species):
    for base in ("slim_female", "heavy_male"):
        for view in VIEWS:
            drawn = parts(beast(species, base), view)
            names = [p.name for p in drawn]
            assert len(names) == len(set(names))
            assert "nan" not in "".join(el.xml for p in drawn for el in p.els)
            assert ("face_eyes__neutral" in names) == (view.c > -.1)
            if view.c > -.1:
                # A face can say each sound in each mood that talks.
                assert {mouth_part(n, v) for n in TALKING for v in VISEMES} <= set(names)


@pytest.mark.parametrize("species", BEASTS)
def test_the_mouth_and_the_nose_are_on_the_head(species):
    """They are placed on the muzzle, not in front of it."""
    fig = build(specs.check(beast(species)))
    for view in VIEWS:
        if view.c <= -.1:
            continue
        drawn = {p.name: p for p in parts(beast(species), view)}
        head = painted([drawn["head"]], fig)
        # A nose is on the end of the muzzle, so a little of it stands out.
        near = np.zeros_like(head)
        for dx in range(-9, 10, 3):
            for dy in range(-9, 10, 3):
                near |= np.roll(head, (dy, dx), (0, 1))
        for name in ("nose", mouth_part("neutral", "rest")):
            if name in drawn and not (name != "nose" and species in ("pigeon", "owl", "goose", "finch")):
                it = painted([drawn[name]], fig)
                assert (it & ~near).sum() < .06 * it.sum() + 4, f"{species} {view.key}: {name} is off the head"


@pytest.mark.parametrize("species", BEASTS)
@pytest.mark.parametrize("hat", ["cap", "headscarf", "brimmed", "helmet", "flat_cap"])
def test_a_hat_leaves_the_eyes_of_an_animal(species, hat):
    spec = beast(species, outfit={"hat": hat})
    fig = build(specs.check(spec))
    for view in VIEWS:
        if view.c > -.1:
            drawn = {p.name: p for p in parts(spec, view)}
            eyes, worn = painted([drawn["face_eyes__neutral"]], fig), painted([drawn["hat"]], fig)
            # The eyes of an alligator are on the top of its head, before the hat.
            if drawn["face_eyes__neutral"].z < drawn["hat"].z:
                assert (eyes & worn).sum() < .30 * eyes.sum(), f"{species} {view.key}"


def test_an_animal_has_the_body_of_a_person():
    one, two = build(specs.check(beast("horse"))), build(specs.check(person("average_female")))
    assert one.joints == two.joints and one.spec.head.species == "horse"


def test_each_view_is_of_one_solid():
    """An outline goes round all of its balls, and is closed."""
    discs = [[(0.0, .4, .4)], [(x, v, r) for _l, x, v, r in cone((0, .2, .7, .2), (0, .8, .7, .1))]]
    line = np.asarray(outline(discs, 0.0))
    for form in discs:
        for x, y, r in form:
            assert np.hypot(line[:, 0] - x, line[:, 1] - y).min() > r - .02
    assert np.hypot(*(line[0] - line[-1])) < .03
    assert len(thin([tuple(q) for q in line])) < len(line)


def test_a_person_can_wear_what_nagisa_wears():
    """The kimono, the obi, the geta and the wig are parts for anybody."""
    worn = {"outer": "kimono", "accessories": ["obi"], "shoes": "geta", "motif": "blossom"}
    for species in ("human", "alligator"):
        spec = person("slim_female", head={"species": species}, hair={"style": "nihongami", "ornaments": 6}, face={"makeup": "geisha"}, outfit=worn)
        for view in VIEWS:
            names = {p.name for p in parts(spec, view)}
            assert {"kimono_collar", "coat_front", "near_sleeve", "near_foot"} <= names
            assert names & {"wig", "wig_roll"}
            assert ("obi_knot" in names) == (view.key != "front")
    assert library.get("outer", "kimono").closed


def test_the_wig_leaves_the_eyes():
    spec = person("slim_female", head={"species": "alligator"}, hair={"style": "nihongami", "ornaments": 6})
    fig = build(specs.check(spec))
    for key in ("front", "front_3q", "side"):
        drawn = {p.name: p for p in parts(spec, VIEW_BY_KEY[key])}
        eyes = painted([drawn["face_eyes__neutral"]], fig)
        over = painted([p for p in drawn.values() if p.name == "kanzashi"], fig)
        assert (eyes & over).sum() < .1 * eyes.sum(), key
        assert drawn["face_eyes__neutral"].z > max(p.z for p in drawn.values() if p.name.startswith("wig"))


def test_the_head_of_an_alligator_is_low_and_long_with_its_eyes_on_the_top():
    """Not a person with a snout (Jon, 2026-12-27)."""
    spec = beast("alligator")
    fig = build(specs.check(spec))
    drawn = {p.name: p for p in parts(spec, VIEW_BY_KEY["side"])}
    rows, cols = np.nonzero(painted([drawn["head"]], fig))
    high, long = np.ptp(rows), np.ptp(cols)
    assert long > 2.0 * high
    eyes = np.nonzero(painted([drawn["face_eyes__neutral"]], fig))[0]
    assert eyes.mean() < rows.min() + .08 * high, "the eyes are over the skull"
    # From three-quarters, the far eye is behind the head.
    drawn = {p.name: p for p in parts(spec, VIEW_BY_KEY["front_3q"])}
    assert drawn["face_eyes__neutral_far"].z < drawn["head"].z < drawn["face_eyes__neutral"].z
    assert drawn["face_eyes__neutral_far"].opacity == drawn["face_eyes__neutral"].opacity


def test_will_force_has_a_head_that_no_other_horse_has():
    own = {"facial_hair", "quiff", "tail", "horse_neck"}
    for key in ("front", "front_3q", "side", "back_3q", "back"):
        names = lambda spec: {p.name for p in parts(spec, VIEW_BY_KEY[key])}
        assert own - (set() if VIEW_BY_KEY[key].c > -.1 else {"facial_hair"}) <= names(beast("horse", portrait="will_force"))
        # The seed gives each record some hair, and an animal has its coat.
        assert not own & names(beast("horse", hair={"facial": "handlebar", "style": "pompadour"}))


def test_a_portrait_and_hooves_are_of_the_toon_look():
    from dataclasses import replace

    spec = beast("horse", portrait="will_force", outfit={"shoes": "hooves"})
    assert "near_feather" in {p.name for p in parts(spec, VIEW_BY_KEY["side"])}
    assert len(specs.validate(replace(spec, family="standard"))) == 2
    with pytest.raises(ValueError, match="no portrait"):
        parts(beast("horse", portrait="nobody"), VIEW_BY_KEY["side"])



def test_the_crow_is_one_raven():
    """His feathers and his bristles are his own: another bird has none."""
    crow, bird = beast("pigeon", portrait="edgar_crow"), beast("pigeon")
    for view in VIEWS:
        mine, other = ({p.name for p in parts(spec, view)} for spec in (crow, bird))
        assert "quiff" in mine - other
        assert ("facial_hair" in mine) == (view.c > -.1)


def test_the_white_face_of_a_mime_is_of_the_toon_look():
    spec = person("slim_male", face={"makeup": "mime"})
    for view in VIEWS:
        assert ({"face_paint", "eye_diamonds"} <= {p.name for p in parts(spec, view)}) == (view.c > -.1)
    spec.family = "humanoid"
    assert any("only the toon family" in e for e in specs.validate(spec))


def test_agatha_and_cubrick_have_heads_of_their_own():
    """A bear with white curls that her ears come out through, and a man whose
    head is a cube: its sides are straight, and it has two of them in a
    three-quarter view."""
    agatha, cubrick = beast("bear", portrait="agatha_grizzly"), person("average_male", head={"portrait": "stanley_cubrick"})
    for view in VIEWS:
        names = {p.name for p in parts(agatha, view)}
        assert {"quiff", "ear_left", "ear_right"} <= names, view.key
        drawn = {p.name: p for p in parts(cubrick, view)}
        assert {"head", "hair"} <= set(drawn) and ("nose" in drawn) == (view.c > -.1), view.key
        rows, cols = np.nonzero(painted([drawn["head"]], build(specs.check(cubrick))))
        assert .75 < np.ptp(rows) / np.ptp(cols) < 1.25 or view.key.endswith("3q"), view.key


def test_a_lamp_for_a_head_has_a_lens_and_no_face():
    """John Beacon has a stage light where his head would be."""
    from ambition_sprite2d_renderer.chargen.toon.portraits import PORTRAITS

    assert not PORTRAITS["spotlight"].FACE
    for view in VIEWS:
        names = [p.name for p in parts(person(head={"portrait": "spotlight"}), view)]
        assert "yoke" in names and "head" in names, view.key
        assert not [n for n in names if n.startswith(("eyes", "mouth", "brows", "face_blink"))], view.key


def garrett(view):
    outfit = {"outer": "coat", "outer_cut": "workwear", "outer_open": True, "outer_length": "knee", "accessories": ["scarf", "belt", "round_glasses"]}
    return parts(beast("finch", "average_male", portrait="garrett", outfit=outfit), view)


def test_the_coat_of_garrett_has_no_lapel_and_his_scarf_is_over_the_collar():
    """Jon, 2026-12-28: the lapel stood up into his chin at three quarters."""
    for view in VIEWS:
        z = {p.name: p.z for p in garrett(view)}
        assert not [n for n in z if n.endswith("_lapel")], view.key
        assert z["torso"] < z["scarf_turns"] and z["head"] < z["scarf_turns"], view.key
        assert ("scarf_ends" in z) == (view.c > -.1), view.key


def test_the_near_lapel_rolls_round_the_neck_at_three_quarters():
    """No part of it is over the collar, so it does not reach the chin."""
    import re

    view = VIEW_BY_KEY["front_3q"]
    spec = person("average_male", outfit={"outer": "jacket", "outer_open": True, "outer_length": "hip"})
    fig = build(spec)
    drawn = next(p for p in parts(spec, view) if p.name == "near_lapel")
    shape = re.search(r'<path d="(M [^"]+Z)" fill="[^"]+" fill-opacity="1.0"/>', "".join(el.xml for el in drawn.els)).group(1)
    ys = [float(q.split(",")[1]) for q in re.findall(r"-?[\d.]+,-?[\d.]+", shape)]
    assert min(ys) > fig.y_nb - 2.0 * fig.k


@pytest.mark.parametrize("species", BEASTS)
@pytest.mark.parametrize("hat", ["tricorne", "bowler", "top_hat", "beanie", "peaked_cap", "campaign"])
def test_the_skull_of_an_animal_is_in_its_hat(species, hat):
    """Over the band there is hat, and the ears that come through it. The head
    never goes up behind the hat or out at its side."""
    from ambition_sprite2d_renderer.chargen.svgout import Canvas
    from ambition_sprite2d_renderer.chargen.toon import hats
    from ambition_sprite2d_renderer.chargen.toon.library import get
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage
    fig = build(specs.check(beast(species, outfit={"hat": hat})))
    for view in VIEWS:
        head = BEASTS[species](Stage(fig, view, Canvas(1.0, (0.0, 0.0))))
        fit = hats.Fit(head.st, head, get("hat", hat).solid, hats.ends_of(head.st, head, 0.0))
        (x0, y0), (x1, y1) = fit.ends
        assert min(y0, y1) - fit.tall * max(up for up, _k in fit.solid.crown) < head.skull_top() + .02, f"{view.key}: the crown is not as tall as the skull"
        for s, x, y in ((-1, x0, y0), (1, x1, y1)):
            edge = head.skull_edge(y)
            assert edge is None or s * (x - edge[(s + 1) // 2]) > -.02 or head.hat_seat(), f"{view.key}: the band is narrower than the skull"
