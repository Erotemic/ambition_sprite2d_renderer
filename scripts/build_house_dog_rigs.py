#!/usr/bin/env python3
"""Build the rig documents of the three house dogs.

    uv run python scripts/svg_art/house_dogs_art.py   # the drawings, once
    uv run python scripts/build_house_dog_rigs.py

Each house dog is drawn with the companion dog's parts about the companion
dog's joints (``scripts/svg_art/house_dogs_art.py``). So its rig document is
the companion dog's, with the dog's own name and drawing, and with NO clips:
the clips stay the companion dog's, and a house dog borrows them when its
document loads (``targets/characters/_house_dog.py``). A change to how the
companion dog moves is then a change to how each of them moves.

The legs of each dog have its own length (``_house_dog.LEG_SCALE``): the
joints of each leg are moved as the drawing moved them, and the bones of the
leg are made again from those joints.

This script never draws. It also refreshes the rig catalog in each SVG.
"""

from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ambition_sprite2d_renderer.devtools.svg_rig_tool import install_repo_metadata  # noqa: E402
from ambition_sprite2d_renderer.targets.characters._house_dog import HIP_Y, JAW_PIVOTS, LEFT_SIDE, LEG_SCALE, leg_y, rig_path  # noqa: E402

PKG = ROOT / "ambition_sprite2d_renderer"
RIGGED = PKG / "targets" / "characters" / "rigged"
COMPANION_RIG = RIGGED / "companion_dog" / "companion_dog_side.rig.json"

#: name -> the label of the view of its right side in its SVG.
DOGS = {
    "dog_honey": "Honey - Side Right",
    "dog_roadie": "Roadie - Side Right",
    "dog_bezoar": "Bezoar - Side Right",
}
#: name -> the label of the view of its left side, for a dog that has one.
LEFT_VIEWS = {"dog_honey": "Honey - Left Side"}


LEGS = ("far_hind", "far_fore", "near_hind", "near_fore")


def fit_legs(doc: dict, scale: float) -> None:
    """Move the joints of each leg to where a leg ``scale`` as long has them,
    and make the bones of the leg again from the joints."""
    unit = float(doc["svg_source"]["scale"])
    parts = {part["name"]: part for part in doc["parts"]}
    bones = {bone["name"]: bone for bone in doc["bones"]}
    body = parts["body"]["pivot"]
    # The body stands as far over the ground as its legs are long.
    bones["body"]["offset"][1] = round(bones["body"]["offset"][1] * scale, 4)
    for leg in LEGS:
        upper, lower, paw = (parts[f"{leg}_{piece}"] for piece in ("upper", "lower", "paw"))
        for part in (upper, lower, paw):
            part["pivot"] = [part["pivot"][0], round(leg_y(part["pivot"][1], scale), 3)]

        def reach(a: list, b: list) -> tuple:
            dx, dy = b[0] - a[0], b[1] - a[1]
            return math.hypot(dx, dy) * unit, math.degrees(math.atan2(dy, dx))

        upper_len, upper_angle = reach(upper["pivot"], lower["pivot"])
        lower_len, lower_angle = reach(lower["pivot"], paw["pivot"])
        upper["rest_angle"], lower["rest_angle"] = round(upper_angle, 4), round(lower_angle, 4)
        bone = bones[f"{leg}_upper"]
        bone["offset"] = [round((upper["pivot"][0] - body[0]) * unit, 4), round((upper["pivot"][1] - body[1]) * unit, 4)]
        bone["length"], bone["rest_angle"] = round(upper_len, 4), round(upper_angle, 4)
        bone = bones[f"{leg}_lower"]
        bone["offset"] = [round(upper_len, 4), 0]
        bone["length"], bone["rest_angle"] = round(lower_len, 4), round(lower_angle - upper_angle, 4)
        bone = bones[f"{leg}_paw"]
        bone["offset"], bone["rest_angle"] = [round(lower_len, 4), 0], round(-lower_angle, 4)
    assert body[1] == HIP_Y, "the body joint is on the line the legs are measured from"


def shared_template(companion: dict) -> dict:
    """Strip companion-specific head attachments before fitting another dog.

    The original body/leg pivots and clips remain the shared authority.
    The house dogs have their own jaw, tongue, and neck art and pivots.
    """
    doc = copy.deepcopy(companion)
    parts = doc["parts"]
    bones = doc["bones"]
    by_bone = {b["name"]: b for b in bones}
    by_part = {p["name"]: p for p in parts}
    if "jaw" in by_part:
        i = parts.index(by_part["jaw"])
        doc["parts"] = [p for p in parts if p["name"] not in {"jaw", "tongue"}]
        doc["parts"].insert(i, dict(name="bark_mouth", bone="head", z=41,
            kind="sprite", include=["bark-mouth"], pivot=list(by_part["head"]["pivot"]),
            rest_angle=0, opacity_channel="bark_mouth"))
        doc["bones"] = [b for b in bones if b["name"] not in {"jaw", "tongue"}]
    if "neck" in by_bone:
        head, neck = by_bone["head"], by_bone["neck"]
        head.update(parent=neck["parent"], offset=list(neck["offset"]))
        doc["bones"].remove(neck)
        by_part["neck"].update(bone="body", pivot=list(by_part["body"]["pivot"]))
    return doc


def give_a_mouth_at_rest(doc: dict) -> None:
    """Use head-local hinges for opted-in dogs; others keep mouth swaps."""
    bark = next(part for part in doc["parts"] if part["name"] == "bark_mouth")
    if doc["name"] in JAW_PIVOTS:
        pivot, tongue_pivot = map(list, JAW_PIVOTS[doc["name"]])
        head = next(part for part in doc["parts"] if part["name"] == "head")
        scale = doc["svg_source"]["scale"]
        doc["bones"].append(dict(name="jaw", parent="head", length=0, rest_angle=0,
            offset=[(p-h)*scale for p, h in zip(pivot, head["pivot"])]))
        doc["parts"][doc["parts"].index(bark)] = dict(name="jaw", bone="jaw", z=39,
            kind="sprite", include=["lower-jaw"], pivot=pivot, rest_angle=0)
        doc["bones"].append(dict(name="tongue", parent="jaw", length=0, rest_angle=0,
            offset=[(p-h)*scale for p, h in zip(tongue_pivot, pivot)]))
        doc["parts"].insert(doc["parts"].index(next(p for p in doc["parts"] if p["name"] == "jaw"))+1,
            dict(name="tongue", bone="tongue", z=39, kind="sprite", include=["tongue"],
                 pivot=tongue_pivot, rest_angle=0))
        return
    bark["z"] = 39
    rest = copy.deepcopy(bark)
    rest.update(name="rest_mouth", include=["rest-mouth"], opacity_channel="rest_mouth", opacity_default=1)
    doc["parts"].insert(doc["parts"].index(bark), rest)


def fit_neck(doc: dict) -> None:
    """Keep the neck and collar on their own head-hinge joint."""
    if doc["name"] not in {"dog_bezoar", "dog_roadie"}:
        return
    head = next(b for b in doc["bones"] if b["name"] == "head")
    doc["bones"].insert(doc["bones"].index(head), dict(name="neck", parent="body",
        offset=list(head["offset"]), length=0, rest_angle=0))
    head.update(parent="neck", offset=[0, 0])
    parts = {p["name"]: p for p in doc["parts"]}
    parts["neck"].update(bone="neck", pivot=list(parts["head"]["pivot"]))


def main() -> None:
    companion = shared_template(json.loads(COMPANION_RIG.read_text()))
    for name, view in DOGS.items():
        sides = [(False, f"{name}_side", view)]
        if name in LEFT_SIDE:
            sides.append((True, LEFT_SIDE[name], LEFT_VIEWS[name]))
        for left_side, svg_name, label in sides:
            doc = copy.deepcopy(companion)
            doc["name"] = name
            doc["svg_source"]["path"] = f"../../../../data/characters/{name}/{svg_name}.svg"
            doc["svg_source"]["view"] = label
            doc["clips"] = {}
            fit_legs(doc, LEG_SCALE[name])
            give_a_mouth_at_rest(doc)
            fit_neck(doc)
            if name in LEFT_SIDE:
                # A row of the left side is mirrored about the middle of the
                # frame, so the dog stands at the middle of it.
                doc["frame"]["width"] = 176
                doc["frame"]["center_x"] = 88
            out = rig_path(name, left_side)
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf8")
            tmp.replace(out)
            print(f"wrote {out.relative_to(ROOT)}")
    for changed in install_repo_metadata(ROOT):
        print(f"catalog {Path(changed).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
