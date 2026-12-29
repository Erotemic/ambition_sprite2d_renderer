"""The cartoon look (``chargen/toon``): each garment, haircut and hat draws in
each view, and what the look does not have is an error."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
import yaml

from ambition_sprite2d_renderer.chargen import spec as specs
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import draw_view
from ambition_sprite2d_renderer.chargen.face import all_face_channel_names
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, VIEWS
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.toon import figure, hair, head, library

RECORDS = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "data" / "townsfolk"
TOON = sorted(p for p in RECORDS.glob("*.chargen.yaml") if "\nfamily: toon\n" in p.read_text(encoding="utf8"))


def person(base="average_female", **sections):
    plain = {"hair": {"style": "short", "facial": "none"},
             "outfit": {"top": "shirt", "outer": "none", "bottom": "trousers", "shoes": "shoes", "hat": "none", "accessories": []}}
    data = {"base": base, "seed": 5, "family": "toon", **{k: {**plain.get(k, {}), **sections.get(k, {})} for k in {*plain, *sections}}}
    return specs.complete(data)


def parts(spec, view):
    return draw_view(build(specs.check(spec)), view, Canvas(2.5, (160.0, 580.0)))


#: The setting of a record that names a part of each slot.
SLOTS = {"top": ("outfit", "top"), "outer": ("outfit", "outer"), "bottom": ("outfit", "bottom"), "shoes": ("outfit", "shoes"), "hat": ("outfit", "hat"),
         "accessory": ("outfit", "accessories"), "hair": ("hair", "style"), "beard": ("hair", "facial")}
CASES = ([(section, field, [name] if slot == "accessory" else name) for slot, (section, field) in SLOTS.items() for name in library.names(slot)]
         + [("face", "nose", v) for v in head.NOSES] + [("face", "jaw", v) for v in head.JAWS] + [("face", "brow", v) for v in head.BROWS]
         + [("face", "mouth", v) for v in head.MOUTHS] + [("outfit", "outer_length", v) for v in figure.LENGTHS if v != "waist"])
BASES = ("slim_female", "heavy_female", "average_male", "heavy_male")


@pytest.mark.parametrize("section, field, value", CASES)
def test_each_part_draws_on_each_build_in_each_view(section, field, value):
    extra = {"outer": "coat"} if field == "outer_length" else {}
    if value == "inventor_coat":
        # A record asks for the coat of Garrett with the cut of a coat.
        value, extra = "coat", {"outer_cut": "workwear", "accessories": ["scarf", "belt"]}
    if value == "howie_coat":
        value, extra = "coat", {"outer_cut": "howie"}
    for base, view in ((b, v) for b in BASES for v in VIEWS):
        spec = person(base, **{section: {field: value, **extra}})
        drawn = parts(spec, view)
        names = [p.name for p in drawn]
        assert len(names) == len(set(names))
        assert {"torso", "head", "near_arm_u", "far_arm_l", "near_leg_u", "near_foot"} <= set(names)
        assert "nan" not in "".join(el.xml for p in drawn for el in p.els)


def test_a_face_has_a_drawing_for_each_channel():
    channels = {p.opacity for p in parts(person(), VIEW_BY_KEY["front_3q"]) if p.opacity}
    assert set(all_face_channel_names()) <= channels


def test_a_part_is_named_one_time_and_each_slot_of_a_record_is_known():
    assert set(library._PARTS) == set(SLOTS)
    with pytest.raises(ValueError, match="two parts"):
        library.add("hat", "beret")


@pytest.mark.parametrize("section, field, value", [("outfit", "shoes", "none"), ("outfit", "hat", "great_helm"), ("hair", "style", "pixie"), ("outfit", "accessories", ["webbing"])])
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


@pytest.mark.parametrize("hat", [h for h in library.names("hat") if h != "none"])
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
        edge = min(b[1] for b in hair.seat(place.st, place, library.get("hat", hat))) if library.get("hat", hat).band else .20
        row = int(70 + (edge - .06) * fig.hh * 2.5)
        bare = on_head[:row] & ~worn[:row]
        assert bare.sum() < 25, f"{view.key}: {bare.sum()} pixels of the head show over the hat"
        if view.c > -.1:
            eyes = paint([p for p in drawn if p.name == "face_eyes__neutral"])
            assert (eyes & worn).sum() < .12 * eyes.sum(), f"{view.key}: the hat is over the eyes"


#: A setting with a range, and what must be worn to see it.
RANGES = {("face", k): {} for k in ("eye_size", "eye_spacing", "brow_weight", "brow_height", "nose_size", "nose_length_scale", "nose_width_scale", "nose_projection_scale",
                                    "mouth_width", "lips", "jaw_width", "chin", "ears")}
RANGES |= {("hair", "volume"): {"style": "short"}, ("hair", "length"): {"style": "ponytail"}, ("hair", "beard_length"): {"facial": "full_beard"},
           ("hair", "beard_width"): {"facial": "full_beard"}}
RANGES |= {("body", k): {} for k in ("height_cm", "head", "shoulders", "chest", "waist", "hips", "belly", "legs", "arms", "neck", "limbs", "age")}


def picture(spec, key):
    return "".join(el.xml for p in parts(spec, VIEW_BY_KEY[key]) for el in p.els)


@pytest.mark.parametrize("section, field", RANGES, ids=lambda v: v)
def test_each_setting_that_is_read_changes_the_drawing(section, field):
    """From one end of its range to the other, from the front and the side."""
    low, high = specs.BOUNDS[f"{section}.{field}"]
    worn = RANGES[section, field]
    ends = [person("average_male", **{section: {**worn, field: v}}) for v in (low, high)]
    changed = [picture(ends[0], key) != picture(ends[1], key) for key in ("front", "front_3q", "side")]
    assert sum(changed) >= 2, f"{section}.{field} changes {changed} of the front, the three-quarter and the side view"
    for end in ends:
        assert "nan" not in picture(end, "side")


@pytest.mark.parametrize("section, field, value", [("face", "freckles", .8), ("outfit", "waistcoat_motif", "celestial"), ("face", "cheekbones", .7), ("head", "species", "nautilus")])
def test_a_setting_that_is_not_read_is_an_error(section, field, value):
    with pytest.raises(ValueError, match="toon look (does not read|draws no)"):
        parts(person(**{section: {field: value}}), VIEW_BY_KEY["front"])


@pytest.mark.parametrize("nose", head.NOSES)
@pytest.mark.parametrize("jaw", head.JAWS)
def test_a_profile_goes_in_order_from_the_forehead_to_the_chin(nose, jaw):
    """The tip of the nose is in front of the lips, and they are over the
    chin, for each nose with each jaw."""
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    for size in (.75, 1.3):
        spec = person("average_male", face={"nose": nose, "jaw": jaw, "nose_size": size})
        h = head.Head(Stage(build(specs.check(spec)), VIEW_BY_KEY["side"], Canvas(2.5, (160.0, 580.0))))
        line = h.profile()
        root, tip, under, lip, chin = line[7], line[11], line[14], line[15], line[19]
        assert root[1] < tip[1] < under[1] < lip[1] < chin[1]
        assert tip[0] > max(root[0], under[0], lip[0], chin[0])


def test_one_part_is_the_same_drawing_for_two_people():
    """Two people of one build who wear one garment get one picture of it: a
    part reads the body and its colours, and nothing about the person."""
    one, two = person(palette={"hair": "#222222"}, face={"nose": "long"}), person(palette={"hair": "#ddbb66"}, face={"nose": "button"})
    two.name = "Somebody Else"
    a, b = ({p.name: p.els[0].xml for p in parts(s, VIEW_BY_KEY["front_3q"])} for s in (one, two))
    assert a["head"] != b["head"] or a["nose"] != b["nose"]
    for name in ("torso", "near_arm_u", "near_leg_u", "near_foot", "near_hand"):
        assert a[name] == b[name]


def reach(part):
    """The highest and the lowest y of a part's points."""
    import re

    ys = [float(y) for el in part.els for d in re.findall(r' d="([^"]*)"', el.xml) for y in re.findall(r"-?[\d.]+,(-?[\d.]+)", d)]
    return min(ys), max(ys)


@pytest.mark.parametrize("base, jaw", [("slim_female", "long"), ("heavy_male", "wide"), ("average_male", "square")])
def test_the_views_are_of_one_head(base, jaw):
    """A thing on the head is at one height in all the views."""
    spec = person(base, face={"jaw": jaw, "nose": "long"}, hair={"style": "bun"})
    fig = build(specs.check(spec))
    seen = {}
    for view in VIEWS:
        for part in parts(spec, view):
            if part.name in ("head", "hair", "hair_bun"):
                seen.setdefault(part.name, []).append(reach(part))
    assert len(seen["hair_bun"]) == len(VIEWS)
    for name, spans in seen.items():
        # The nape does not show from the front, so only the top of the hair is one height.
        for side in (0,) if name == "hair" else (0, 1):
            ends = [s[side] for s in spans]
            assert max(ends) - min(ends) < .09 * fig.hh, f"{name}: {ends}"


@pytest.mark.parametrize("nose", head.NOSES)
def test_the_three_views_of_a_nose_are_one_nose(nose):
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    fig = build(specs.check(person("average_male", face={"nose": nose})))
    front, turned, side = (head.Head(Stage(fig, VIEW_BY_KEY[k], Canvas(2.5, (160.0, 580.0)))) for k in ("front", "front_3q", "side"))
    assert front.ridge() == turned.ridge() == side.ridge()
    z, v, _ = side.ridge()[4]
    assert side.profile()[11] == pytest.approx(side.at(side.turned(0, z), v))
    assert front.turned(0, z) < turned.turned(0, z) < side.turned(0, z)


@pytest.mark.parametrize("outer", ["none", "coat"])
def test_a_shoulder_is_on_the_trunk_and_just_over_its_arm(outer):
    """It covers the contour of the arm, but not the hand or the forearm of an
    arm in front of the chest."""
    for view in VIEWS:
        drawn = {p.name: p for p in parts(person("average_male", outfit={"outer": outer}), view)}
        cover, arm = drawn["near_shoulder"], drawn["near_arm_u"]
        assert cover.bone == "torso"
        assert max(arm.z, drawn["torso"].z) < cover.z
        if drawn["near_hand"].z > drawn["torso"].z:
            assert cover.z < drawn["near_hand"].z


@pytest.mark.parametrize("view", ["front", "back"])
@pytest.mark.parametrize("side", [-1.0, 1.0])
def test_a_pose_keeps_the_upper_arm_between_the_trunk_and_its_cover(view, side):
    """An upper arm behind the trunk lets the cover cut a notch in a lapel."""
    from ambition_sprite2d_renderer.chargen.depth import DepthSample, DepthSorter, bind_depth_groups, channel

    drawn = parts(person("average_male", outfit={"outer": "coat"}), VIEW_BY_KEY[view])
    bones = {p.bone for p in drawn}
    doc = {"bones": [{"name": b} for b in bones], "parts": [{"name": p.name, "bone": p.bone, "z": p.z} for p in drawn]}
    bind_depth_groups(drawn, doc)
    z = {p.name: p.z for p in drawn}
    sample = DepthSample(depth=40.0 * side, relative=40.0 * side, below_hip=-60.0)
    solved = DepthSorter(doc, VIEW_BY_KEY[view], 2.5).resolve({f"{d}_arm_u": sample for d in ("near", "far")})
    for depth in ("near", "far"):
        assert z["torso"] < solved[channel(f"{depth}_arm_u")] < z[f"{depth}_shoulder"]


def test_the_cloth_of_a_shoulder_is_under_the_lapel_and_the_collar():
    """It goes to the neck, so it must not cut off a lapel, a tie or a scarf."""
    for accessories in (["bow_tie"], ["scarf"]):
        drawn = {p.name: p for p in parts(person("average_male", outfit={"outer": "coat", "accessories": accessories}), VIEW_BY_KEY["front"])}
        for depth in ("near", "far"):
            assert drawn["torso"].z < drawn[f"{depth}_arm_u"].z < drawn[f"{depth}_shoulder"].z < drawn[f"{depth}_lapel"].z < drawn["neckwear"].z


def test_the_chest_of_a_man_is_wider_than_his_head():
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    for base in ("average_male", "slim_male", "broad_male"):
        fig = build(specs.check(person(base)))
        stage = Stage(fig, VIEW_BY_KEY["front"], Canvas(2.5, (160.0, 580.0)))
        a, b = stage.span(fig.y_chest)
        face = head.Head(stage)
        assert fig.joints["left_shoulder"][0] - fig.joints["right_shoulder"][0] > .86 * (face.rim(.45)[1][0] - face.rim(.45)[0][0]) * fig.hh, base
        # From the side it goes out over the ribs, and is not a board.
        side = Stage(fig, VIEW_BY_KEY["side"], Canvas(2.5, (160.0, 580.0)))
        assert side.span(fig.y_chest)[1] > side.span(fig.y_sh)[1] + 1.5 * fig.k, base


def test_two_arms_beside_the_trunk_are_on_one_side_of_it():
    """A small difference in depth must not put one forearm over the coat and
    one under it, and both legs are in front of the inside of the coat."""
    from ambition_sprite2d_renderer.chargen.depth import DepthSample, DepthSorter, bind_depth_groups, channel

    for view in ("front", "back"):
        drawn = parts(person("average_male", outfit={"outer": "coat", "outer_length": "knee"}), VIEW_BY_KEY[view])
        doc = {"bones": [{"name": b} for b in {p.bone for p in drawn}], "parts": [{"name": p.name, "bone": p.bone, "z": p.z} for p in drawn]}
        bind_depth_groups(drawn, doc)
        z = {p.name: p.z for p in drawn}
        sorter = DepthSorter(doc, VIEW_BY_KEY[view], 2.5)
        at = {f"{d}_arm_l": DepthSample(depth=r, relative=r * sorter.epsilon, below_hip=-10.0) for d, r in (("near", 1.6), ("far", -1.6))}
        at |= {f"{d}_leg_{n}": DepthSample(depth=0.0, relative=0.0, below_hip=20.0) for d in ("near", "far") for n in ("u", "l")}
        solved = sorter.resolve(at)
        assert len({solved[channel(f"{d}_arm_l")] > z["torso"] for d in ("near", "far")}) == 1
        for leg in ("near_leg_u", "far_leg_u", "near_leg_l", "far_leg_l"):
            assert (solved[channel(leg)] > z["coat_lining"]) == (view == "front"), leg


@pytest.mark.parametrize("style", ["short", "bun", "bob"])
def test_the_hair_has_no_barb_at_the_forehead(style):
    """The two lines of a haircut start at one point."""
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    piece, fig = library.get("hair", style), build(specs.check(person()))
    for key in ("front_3q", "side", "back_3q"):
        shell = hair.Shell(head.Head(Stage(fig, VIEW_BY_KEY[key], Canvas(2.5, (160.0, 580.0)))), piece.cut, piece.stand, hangs=bool(piece.hangs))
        for top, low in shell.edges():
            assert top[0] == low[-1]


def inked(part):
    """The left and the right end of the contours of a part, on the curves."""
    import re

    xs = []
    for d in re.findall(r'<path d="([^"]*)" fill="none"', "".join(el.xml for el in part.els)):
        last = None
        for kind, numbers in re.findall(r"([MLC])([^MLCZ]*)", d):
            points = [float(x) for x in re.findall(r"(-?[\d.]+),-?[\d.]+", numbers)]
            if kind == "C":
                for c1, c2, end in zip(*[iter(points)] * 3):
                    xs += [(1 - t) ** 3 * last + 3 * t * (1 - t) ** 2 * c1 + 3 * t * t * (1 - t) * c2 + t ** 3 * end for t in (i / 8 for i in range(9))]
                    last = end
            else:
                xs += points
                last = points[-1]
    return min(xs), max(xs)


@pytest.mark.parametrize("base", BASES)
def test_the_thighs_are_as_wide_as_the_seat(base):
    """Wide hips on thin legs are a nappy."""
    for view in VIEWS:
        drawn = {p.name: p for p in parts(person(base), view)}
        near, far, seat = (inked(drawn[n]) for n in ("near_leg_u", "far_leg_u", "pelvis"))
        assert min(near[0], far[0]) == pytest.approx(seat[0], rel=.08), view.key
        assert max(near[1], far[1]) == pytest.approx(seat[1], rel=.08), view.key


@pytest.mark.parametrize("base", ["slim_female", "average_female", "heavy_female"])
def test_a_chest_is_the_same_on_both_sides_and_a_man_has_no_bust(base):
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    def stage(base, key, bust):
        return Stage(build(specs.check(person(base, body={"bust": bust}))), VIEW_BY_KEY[key], Canvas(2.5, (160.0, 580.0)))
    front, side = stage(base, "front", .6), stage(base, "side", .6)
    fig = front.fig
    y = (fig.y_chest + fig.y_under) / 2
    for a in (13, 32, 52, 66):
        assert front.at(-a, y)[0] == pytest.approx(-front.at(a, y)[0], abs=.01)
    assert side.span(y)[1] > stage(base, "side", 0.0).span(y)[1] + 1
    man = stage("heavy_male", "side", 1.0)
    assert man.span(man.fig.y_chest) == stage("heavy_male", "side", 0.0).span(man.fig.y_chest)
    assert picture(person(base, body={"bust": .2}), "front_3q") != picture(person(base, body={"bust": .9}), "front_3q")


def test_each_detail_draws_on_each_build_in_each_view():
    """Each thing on the clothes, over an apron, a robe and a vest with a tunic
    and a long skirt, and with no coat."""
    from ambition_sprite2d_renderer.chargen import extras
    from ambition_sprite2d_renderer.chargen.toon.details import DETAILS
    from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts

    seen = set()
    for base in ("slim_female", "heavy_male"):
        for outer in ("apron", "robe", "vest", "none"):
            skirt = "long_skirt" if outer == "vest" else "trousers"
            spec = person(base, outfit={"top": "tunic", "outer": outer, "outer_length": "knee", "bottom": skirt, "accessories": ["bow_tie"] if outer == "vest" else [], "hat": "beret" if outer == "none" else "none"}, hair={"style": "bun"})
            for view in VIEWS:
                plain = {p.name for p in parts(spec, view)}
                for name in DETAILS:
                    with extras.using(*gear_parts([name])):
                        drawn = parts(spec, view)
                    names = [p.name for p in drawn]
                    assert len(names) == len(set(names)), name
                    assert plain <= set(names), name
                    assert "nan" not in "".join(el.xml for p in drawn for el in p.els), name
                    if set(names) - plain:
                        seen.add(name)
    assert seen == set(DETAILS)


def test_a_thing_in_the_hand_is_under_the_fingers_and_none_is_lost():
    from ambition_sprite2d_renderer.chargen import extras
    from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts

    for name in ("laser_sword", "flashlight"):
        for view in VIEWS:
            with extras.using(*gear_parts([name])):
                order = [p.name for p in parts(person(), view)]
            assert order.index(name) < order.index("near_hand"), (name, view.key)
    with extras.using(*gear_parts(["poncho"])), pytest.raises(ValueError, match="no drawing for the gear 'poncho'"):
        parts(person(), VIEW_BY_KEY["front"])


def test_the_review_list_names_records_that_exist():
    listed = yaml.safe_load((RECORDS.parents[2] / "docs/style_passes.yaml").read_text(encoding="utf8"))
    for batch in listed["batches"]:
        assert batch["status"] in ("proposed", "approved", "changes", "rejected", "published")
        for name in batch["people"]:
            assert (RECORDS / f"{name}.chargen.yaml").is_file(), name


def test_chops_leave_the_chin_bare_and_reach_the_ear():
    """In each view of the face, there is hair by the ear and none on the chin."""
    import numpy as np

    from ambition_sprite2d_renderer.authoring.draw_recorder import rasterize_svg

    spec = person("broad_male", hair={"facial": "chops"})
    fig = build(specs.check(spec))
    top = 580.0 + fig.crown * 2.5
    for key in ("front", "front_3q", "side"):
        chops = [p for p in parts(spec, VIEW_BY_KEY[key]) if p.name == "facial_hair"]
        body = "".join(f'<g transform="{el.transform}">{el.xml}</g>' for p in chops for el in p.els)
        ink = np.asarray(rasterize_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="220" viewBox="40 {top - 70} 240 220">{body}</svg>', (240, 220)))[..., 3] > 128
        from ambition_sprite2d_renderer.chargen.toon.stage import Stage
        h = head.Head(Stage(fig, VIEW_BY_KEY[key], Canvas(2.5, (160.0, 580.0))))
        spot = lambda a, v: (int(160 + h.at(*h.ring(a, v)[:2])[0] * 2.5 - 40), int(580 + h.at(0, v)[1] * 2.5 - top + 70))
        x, y = spot(0, .90)
        assert not ink[y, min(x, 239)], key
        x, y = spot(-66, .62)
        assert ink[y - 6:y + 7, x - 6:x + 7].any(), key


@pytest.mark.parametrize("sleeves, joined", [("long", True), ("short", True), ("rolled", False)])
def test_no_line_crosses_an_elbow_when_the_arm_is_one_material(sleeves, joined):
    """A sleeve or a bare arm goes on through the elbow. A rolled sleeve ends there."""
    import numpy as np

    from ambition_sprite2d_renderer.authoring.draw_recorder import rasterize_svg

    spec = person("average_male", outfit={"sleeves": sleeves, "top": "tshirt"}, palette={"skin": "#e8c0a0"})
    spec.outfit.top_color = "#e0d8c0"
    fig = build(specs.check(spec))
    view = VIEW_BY_KEY["side"]
    arm = [p for p in parts(spec, view) if p.name.startswith(("near_arm_u", "near_arm_l", "near_elbow"))]
    body = "".join(f'<g transform="{el.transform}">{el.xml}</g>' for p in arm for el in p.els)
    a, b, c = (view.project(fig.joints[f"right_{n}"]) for n in ("shoulder", "elbow", "wrist"))
    x0, y0 = 160 + b[0] * 2.5 - 60, 580 + b[1] * 2.5 - 60
    image = np.asarray(rasterize_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="{x0} {y0} 120 120">{body}</svg>', (120, 120))).astype(int)
    along = [(b[0] + (e[0] - b[0]) * t, b[1] + (e[1] - b[1]) * t) for e in (a, c) for t in np.arange(0, .31, .01)]
    dark = [image[int(60 + (y - b[1]) * 2.5), int(60 + (x - b[0]) * 2.5), :3].sum() < 260 for x, y in along]
    assert (not any(dark)) == joined


def _cartoon_documents(rows):
    import tempfile

    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.chargen.rig import write_character

    files = write_character(specs.check(person("average_female", outfit={"top": "blouse", "sleeves": "long"})), Path(tempfile.mkdtemp()), rows=rows)
    return {key: RigDocument.load(path) for key, path in files.rigs.items()}


def test_a_wrist_bends_as_a_wrist_and_the_item_still_points_where_the_swing_says():
    """The hand stays near the line of its forearm. The grip turns for the
    rest, and it is the grip that the game holds an item by."""
    from ambition_sprite2d_renderer.chargen.family import FAMILIES

    limit, turned = FAMILIES["toon"].wrist, 0.0
    apart = lambda a, b: (a - b + 180) % 360 - 180
    doc = _cartoon_documents(["idle", "item_swing", "item_swing_up", "item_swing_down"])["side"]
    rest = doc.solve("idle", 0.0)[0]
    rest_bend, rest_grip = (apart(rest[a].angle, rest[b].angle) for a, b in (("near_arm_hand", "near_arm_l"), ("near_grip", "near_arm_hand")))
    held = next(p for p in doc.data["parts"] if p["name"] == "near_hand")
    assert held["bone"] == "near_grip"
    for clip in ("item_swing", "item_swing_up", "item_swing_down"):
        frames = int(doc.clips[clip]["frames"])
        for i in range(frames):
            world = doc.solve(clip, doc.frame_time(clip, i))[0]
            assert abs(apart(world["near_arm_hand"].angle, world["near_arm_l"].angle) - rest_bend) < limit + 6, (clip, i)
            turned = max(turned, abs(apart(world["near_grip"].angle, world["near_arm_hand"].angle) - rest_grip))
    assert turned > 30


def test_a_swing_does_not_put_a_hand_over_the_face():
    doc = _cartoon_documents(["idle", "item_swing", "item_swing_up", "item_swing_down"])["side"]
    fig = build(specs.check(person("average_female", outfit={"top": "blouse", "sleeves": "long"})))
    for clip in ("item_swing", "item_swing_up", "item_swing_down"):
        frames = int(doc.clips[clip]["frames"])
        for i in range(frames):
            world = doc.solve(clip, doc.frame_time(clip, i))[0]
            head = world["head"]
            for grip in ("near_grip", "far_grip"):
                x, y = world[grip].origin
                c, s = math.cos(math.radians(head.angle)), math.sin(math.radians(head.angle))
                dx, dy = x - head.origin[0], y - head.origin[1]
                along, over = dx * c + dy * s, -dx * s + dy * c
                scale = float(doc.data["chargen"]["px_per_cm"]) * fig.hh
                assert not (abs(over) < .30 * scale and .15 * scale < along < .80 * scale), (clip, i, grip)


def test_a_body_at_ease_with_a_thing_keeps_its_fist_closed_and_still():
    """The rows the game draws while an item is in the hand: the near hand is a
    fist on the thing in each frame, and the free hand does the talking."""
    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.chargen.motion import ITEM_AT_EASE, GRIPS, build_library

    assert set(ITEM_AT_EASE) == set(GRIPS)
    for grip in GRIPS:
        library = build_library(build(person()), grip)
        for name in ("idle", "walk", "talk", "wave"):
            clip = library[f"item_{name}"]
            assert (clip.frames, clip.ms, clip.loop) == (library[name].frames, library[name].ms, library[name].loop)
            hands = [pose.hands["right"] for _, pose in clip.keys]
            assert all(hand.item is not None for hand in hands), (grip, name)
            assert not any(pose.extra.get("open_right") for _, pose in clip.keys), (grip, name)
            reach = max(abs(a - b) for one in hands for a, b in zip(one.at, hands[0].at))
            assert reach < 8.0, (grip, name, reach)
        assert any(pose.extra.get("open_left") for _, pose in library["item_wave"].keys)


def test_the_item_and_the_painted_thing_are_one_drawing():
    from ambition_sprite2d_renderer.chargen.toon.held import THINGS
    from ambition_sprite2d_renderer.targets.characters import townsfolk
    from ambition_sprite2d_renderer.targets.props import hand_items, history_items

    assert {thing for thing, *_ in hand_items.ITEMS.values()} | set(history_items.TARGETS) == set(THINGS)
    holders = {}
    for path in sorted(RECORDS.glob("*.chargen.yaml")):
        game = yaml.safe_load(path.read_text(encoding="utf8"))["game"]
        if game.get("holds"):
            holders[path.name.split(".")[0]] = game
    assert {"valley_knight", "valley_wizard", "hobford_cricket"} <= set(holders)
    for name, game in holders.items():
        assert game["holds"] in THINGS and game["holds"] not in game.get("gear", []), name
        assert "item_idle" in townsfolk.publication_rows(game), name


def test_no_prop_is_baked_into_the_hand_of_a_cartoon_person():
    """Jon, 2026-12-28: a prop in a hand is a held item, never a part of the
    sheet. The exceptions are older, and show only in a row of their own: the
    instrument while it is played, and the wrench while it is used."""
    from ambition_sprite2d_renderer.chargen.toon.gear import HELD
    from ambition_sprite2d_renderer.chargen.toon.held import THINGS

    own_row = {"band_guitar", "band_bass", "fireplace_guitar", "beacon_bass", "twin_guitar", "twin_bass", "workshop_wrench"}
    for path in sorted(RECORDS.glob("*.chargen.yaml")):
        record = yaml.safe_load(path.read_text(encoding="utf8"))
        if record.get("family") == "toon":
            baked = set(record["game"].get("gear", [])) & (set(THINGS) | HELD) - own_row
            assert not baked, f"{path.name}: {sorted(baked)} must be `game.holds`"


def test_the_hand_drawn_dress_of_a_person_comes_with_nothing_from_the_hands():
    """The art of a person of history goes on the body of this look. What was
    in a hand is an item, and the invisible hand of Adam Smithy is no hand."""
    from ambition_sprite2d_renderer.chargen import overlay
    from ambition_sprite2d_renderer.chargen.toon import heirlooms
    from ambition_sprite2d_renderer.chargen.toon.held import THINGS

    def drawn(name, view="front_3q"):
        record = yaml.safe_load((RECORDS / f"history_{name}.chargen.yaml").read_text(encoding="utf8"))
        record.pop("game")
        return [p.name for p in parts(specs.complete(record), VIEW_BY_KEY[view])]
    moolah = drawn("mansa_moolah")
    assert any(n.endswith("_hair") for n in moolah if n.startswith("drawn_"))
    assert not [n for n in moolah if n.startswith("drawn_") and "hand" in n]
    smithy = drawn("adam_smithy")
    assert "far_lace" in smithy and not [n for n in smithy if n.startswith("far_hand")] and "near_hand" in smithy
    for person in heirlooms.HELD:
        assert f"history_{person}" in overlay.available() and heirlooms.item_name(person) in THINGS
        near, far, half = heirlooms.extent(person)
        assert near < 0 < far and half > 0, person


def test_a_bare_chest_and_bare_feet_have_no_cloth():
    skin = person("average_male").palette.skin
    bare = person("average_male", outfit={"top": "tshirt", "top_color": skin, "sleeves": "short", "shoes": "shoes", "shoe_color": skin, "bottom": "shorts"})
    dressed = person("average_male", outfit={"top": "tshirt", "top_color": "#3060a0", "sleeves": "short", "shoes": "shoes", "shoe_color": "#202020", "bottom": "shorts"})
    size = lambda spec, name: sum(len(el.xml) for p in parts(spec, VIEW_BY_KEY["front_3q"]) if p.name == name for el in p.els)
    assert size(bare, "near_arm_u") < size(dressed, "near_arm_u")
    assert "near_foot" in [p.name for p in parts(bare, VIEW_BY_KEY["side"])]


def test_a_nose_is_small_unless_the_record_asks_for_a_large_one():
    """Jon, 2026-12-27: the long pointed nose is for a person who is to have one."""
    from dataclasses import replace

    from ambition_sprite2d_renderer.chargen.toon.head import NOSES, Head
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    def reach(**face):
        spec = person()
        st = Stage(build(replace(spec, face=replace(spec.face, **face))), VIEW_BY_KEY["side"], Canvas(2.5, (160.0, 580.0)))
        return max(z for z, _, _ in Head(st).ridge()) - .35

    for nose in NOSES:
        assert .03 < reach(nose=nose, nose_size=1.0) < .14, nose
    assert reach(nose="long", nose_size=1.0, nose_projection_scale=1.8) > .18


def test_glasses_sit_on_the_nose():
    """The nose is in front of the lenses, and the bridge goes over it."""
    from dataclasses import replace

    spec = person()
    spec = replace(spec, outfit=replace(spec.outfit, accessories=["round_glasses"]))
    for view in VIEWS:
        z = {p.name: p.z for p in parts(spec, view)}
        assert ("glasses" in z) == ("nose" in z) == ("glasses_bridge" in z), view.key
        if "nose" in z:
            assert z["face_eyes__neutral"] < z["glasses"] < z["nose"] < z["glasses_bridge"], view.key


def test_a_slim_person_has_arms_and_not_twigs():
    from ambition_sprite2d_renderer.targets.characters import townsfolk

    for path in sorted(RECORDS.glob("*.chargen.yaml")):
        spec, _ = townsfolk.load(path)
        if spec.family == "toon":
            figure = build(spec)
            assert figure.arm_r[1] / figure.k >= 3.6, path.name


@pytest.mark.parametrize("base", ("average_female", "average_male"))
@pytest.mark.parametrize("shape", head.EYES)
def test_an_eye_at_rest_does_not_stare(shape, base):
    """White all round an iris is a stare: the lids lie on it, over and under."""
    import numpy as np

    from ambition_sprite2d_renderer.authoring.draw_recorder import rasterize_svg
    from ambition_sprite2d_renderer.chargen.toon.stage import Stage

    spec = person(base, face={"eye_shape": shape, "brow": "arched"})
    fig = build(specs.check(spec))
    [part] = [p for p in parts(spec, VIEW_BY_KEY["front"]) if p.name == "face_eyes__neutral"]
    top = 580.0 + (fig.crown + .30 * fig.hh) * 2.5
    body = "".join(f'<g transform="{el.transform}">{el.xml}</g>' for el in part.els)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="160 {top} 40 24">{body}</svg>'
    pixels = np.asarray(rasterize_svg(svg, (400, 240))).astype(int)
    white = (pixels[..., :3].min(axis=2) > 215) & (pixels[..., 3] > 200)
    dark = (pixels[..., :3].max(axis=2) < 70) & (pixels[..., 3] > 200)
    assert white.sum() > 40, "the eye has a white"
    # From the front the iris is in the middle of the eye.
    place = head.Head(Stage(fig, VIEW_BY_KEY["front"], Canvas(2.5, (160.0, 580.0))))
    x, y = [(x, y) for s, x, y, _w, _t in head._sockets(place) if s > 0][0]
    column, row = round(x * 2.5 * 10), round((580.0 + y * 2.5 - top) * 10)
    assert dark[row - 10: row + 10, column - 10: column + 10].any(), "the iris is there"
    # The glint is on its other half.
    over, under = white[: row - 12, column - 14: column - 4], white[row + 12:, column - 14: column + 14]
    assert not over.any() and not under.any(), f"{shape}: white shows over or under the iris"


def test_long_hair_is_behind_the_neck():
    """Jon, 2026-12-28, of Boudica: hair in front of the neck is a hood."""
    for view in VIEWS:
        if view.c > .1:
            z = {p.name: p.z for p in parts(person(hair={"style": "long"}), view)}
            assert z["hair_back"] < z["neck"] < z["torso"], view.key


def test_red_cheeks_are_only_on_a_person_whose_record_asks_for_them():
    """A red round on every face is a doll's. Some have it, and it is their own."""
    asks = [r for r in RECORDS.glob("*.chargen.yaml") if (yaml.safe_load(r.read_text()).get("face") or {}).get("cheek_color")]
    maras = [r for r in asks if r.name.startswith("mara_")]
    assert 0 < len(maras) < len(list(RECORDS.glob("mara_*.chargen.yaml"))) - 1
    assert len(asks) < 40
    assert specs.Face().cheek_color == 0.0


def test_mail_lies_in_the_lap_of_a_person_on_a_chair(tmp_path, monkeypatch):
    """The skirt of a shirt of mail does not hang through the knees of one who sits."""
    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.chargen.drape import SEATED_VIS
    from ambition_sprite2d_renderer.targets.characters import townsfolk

    record, game = townsfolk.load(townsfolk.SPECS / "hobford_cumference.chargen.yaml")
    monkeypatch.setattr(townsfolk, "publication_rows", lambda _game: ["idle", "chair_sit_idle"])
    doc = RigDocument.load(townsfolk.write_resident(record, game, tmp_path).rigs["front_3q"])
    drawn = {part["name"]: part.get("opacity_channel") for part in doc.parts}
    assert [drawn[name] for name in ("mail_skirt", "mail_skirt_half_sits", "mail_skirt_sits")] == list(SEATED_VIS)
    seen = [doc.sample("chair_sit_idle", .3)[name] for name in SEATED_VIS]
    assert seen == [0.0, 0.0, 1.0]
    assert not set(SEATED_VIS) & set(doc.clips["idle"]["channels"]), "a standing person keeps the skirt that hangs"
