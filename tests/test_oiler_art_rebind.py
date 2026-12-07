"""Art-only binding refresh must not silently alter authored IK geometry."""
from copy import deepcopy

import pytest

from scripts.build_oiler_rig import _rebind_art, _validate_svg_source


def test_oiler_art_source_contract():
    _validate_svg_source()


def test_rebind_art_preserves_pose_authority():
    part = dict(name="sleeve", bone="arm", include=["old"], pivot=[10., 12.], rest_angle=90., z=1.)
    existing = dict(bones=[dict(name="arm", parent=None, length=10.)],
                    svg_source=dict(view="side", scale=0.5),
                    parts=[part], clips={"attack": {"channels": {"hand_x": {"const": 2.}}}})
    generated = deepcopy(existing)
    generated["svg_source"]["scale"] = 0.6
    generated["bones"][0]["length"] = 12.
    generated["parts"][0]["include"] = ["new"]
    generated["parts"].append({**part, "name": "cuff", "include": ["new_cuff"]})
    bound = _rebind_art(existing, generated)
    assert {k:v for k,v in bound.items() if k != "parts"} == {k:v for k,v in existing.items() if k != "parts"}
    assert [p["include"] for p in bound["parts"]] == [["new"], ["new_cuff"]]
    for changed in ("pivot", "length", "parent"):
        bad = deepcopy(generated)
        if changed == "pivot":
            bad["parts"][0]["pivot"] = [14., 12.]
        elif changed == "length":
            bad["bones"][0]["length"] = 20.
        else:
            bad["bones"][0]["parent"] = "body"
        with pytest.raises(ValueError, match="Art-only rebind"):
            _rebind_art(existing, bad)


def test_sunglasses_are_a_separate_optional_head_part():
    """The accessory can be removed without hiding eyes or expressions."""
    import json
    from scripts.build_oiler_rig import RIG_DIR, VIEWS
    from ambition_sprite2d_renderer.authoring.rigdoc import part_visible

    for spec in VIEWS.values():
        data = json.loads((RIG_DIR / f"{spec.name}.rig.json").read_text())
        glasses = next(p for p in data["parts"] if p["name"] == "sunglasses")
        assert glasses["bone"] == "head"
        assert glasses["opacity_channel"] == "sunglasses_vis"
        assert glasses["opacity_default"] == 1.0
        assert part_visible(glasses, {})
        assert not part_visible(glasses, {"sunglasses": False})
        faces = [p for p in data["parts"] if p.get("opacity_channel", "").startswith("face_")]
        assert faces and all(p["bone"] == "head" and part_visible(p, {"sunglasses": False}) for p in faces)
        assert not set(glasses["include"]).intersection(e for p in faces for e in p["include"])


def test_satchel_keeps_anatomical_left_side_through_turnaround():
    """The same left-hip attachment passes behind the coat on right views.

    The left-facing source is mirrored at publication. Its near hip is the
    anatomical left, even though the stored drawing still faces right.
    """
    import json
    from scripts.build_oiler_rig import RIG_DIR, VIEWS

    for key, spec in VIEWS.items():
        data = json.loads((RIG_DIR / f"{spec.name}.rig.json").read_text())
        bag, = [part for part in data["parts"] if part["name"] == "hip_bag"]
        coat = next(part for part in data["parts"] if part["name"] == "gown")
        assert bag["bone"] == "torso"
        if key in {"side", "three_quarter"}:
            assert bag["z"] < coat["z"], key
        else:
            assert bag["z"] > coat["z"], key


@pytest.mark.parametrize("kind,svg_name", [
    ("oiler", "oiler-multiview.svg"),
    ("oiler_buff", "oiler-buff-multiview.svg"),
])
def test_pixel_sunglasses_match_all_view_bindings(kind, svg_name):
    """Both forms use the same stepped accessory, with no stale drawable IDs."""
    import json
    import xml.etree.ElementTree as ET

    from scripts.build_oiler_rig import ROOT, VIEWS

    root = ROOT / "ambition_sprite2d_renderer"
    svg = ET.parse(root / "data/characters" / kind / svg_name).getroot()
    label = "{http://www.inkscape.org/namespaces/inkscape}label"
    views = {layer.get(label): layer for layer in svg if layer.get("data-view-key")}
    for view, spec in VIEWS.items():
        group, = [g for g in views[spec.view] if g.get("data-rig-part") == "sunglasses"]
        doc = json.loads((root / "targets/characters/rigged" / kind / f"{spec.name}.rig.json").read_text())
        part, = [p for p in doc["parts"] if p["name"] == "sunglasses"]
        assert part["include"] == [p.get("id") for p in group]
        assert part["bone"] == "head" and part["opacity_channel"] == "sunglasses_vis"
        assert part["opacity_default"] == 1.0 and part["feature"] == "sunglasses"
        assert all(p.tag.endswith("}path") and not p.get("stroke") for p in group)
        assert all("C" not in p.get("d", "") for p in group)
        glints = [p for p in group if p.get("fill") == "#f9fafb"]
        assert len(glints) == (1 if view.startswith("side") else 2)
        assert all(p.get("d").count("M") == 5 for p in glints)
