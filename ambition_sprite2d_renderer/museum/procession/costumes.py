"""Fit the procession drawings to the current fighter joints.

The two rigs use different render scales. All paint dimensions here are
in the SVG coordinate system of the rig, before its render scale.
"""

from copy import deepcopy
from functools import cache
from pathlib import Path
from xml.etree import ElementTree as ET

from ...authoring import svg_parts
from ...authoring.rigdoc import RigDocument

ART = Path(__file__).parent
INK = "#151522"
# Coat, trousers, trim.
CLOTH = {
    "alice_puppet": ("#155369", "#155369", "#efe8ce"),
    "bob_puppet": ("#a87d48", "#795634", "#ffe6a0"),
    "alice_tailored": ("#14445a", "#24202a", "#efc678"),
    "bob_tailored": ("#305581", "#302827", "#e8b658"),
    "alice_satchel": ("#0e6977", "#223747", "#f2ba58"),
    "bob_satchel": ("#32688b", "#38383d", "#efad33"),
    "alice_white": ("#efe3ca", "#424e6b", "#a44748"),
    "bob_wrench": ("#346987", "#3b3842", "#edb558"),
}


@cache
def drawing(name):
    return ET.parse(ART / (name + ".svg")).getroot()


def group(source, name):
    return deepcopy(drawing(source).find(f".//*[@id='{name}']"))


def element(text):
    return ET.fromstring(text)


def head(style, view):
    alice = style.startswith("alice")
    x, y = (0 if view == "front" else 8, -34 if alice else -42)
    layer = element(f'<g transform="translate({x} {y})"/>')
    if view.startswith("back"):
        color = "#ad5b39" if style == "alice_white" else INK
        layer.append(
            element(
                f'<path fill="{color}" stroke="{INK}" stroke-width="4" d="M-44 8 Q-52 -58 0 -57 Q55 -57 44 12 L37 49 Q0 62 -40 49Z"/>'
            )
        )
    elif style.endswith("puppet"):
        face = group(style, "puppet-head")
        features = face.find(".//*[@id='features']")
        if view == "front":
            features.set("transform", "translate(-18 0)")
        elif view == "side":
            eyes = features.find(".//*[@id='eyes']")
            del eyes[2:]
            eyes.set("transform", "translate(10 0)")
            features.set("transform", "translate(11 0)")
        center = 197 if alice else 190
        layer.set("transform", f"translate({x} {y}) scale(.88) translate({-center} {-center})")
        layer.extend(face)
    elif style == "alice_white":
        layer.set("transform", f"translate({x} {y}) scale(4)")
        layer.append(group(style, "hair-back"))
        layer.append(group(style, "head-side" if view == "side" else "head"))
    else:
        angle = {"front": "front", "side": "side"}.get(view, "tq")
        if style == "alice_tailored" and angle == "front":
            angle = "tq"
        layer.set("transform", f"translate({x} {y}) scale(.84) translate(-64 -64)")
        face = group("heads", f"{style.replace('_', '-')}-{angle}")
        if style == "alice_tailored" and view == "front":
            face.find(".//*[@id='features']").set("transform", "translate(-16 0)")
        layer.append(face)
    return layer


def coat(style, view):
    cloth, _, trim = CLOTH[style]
    alice = style.startswith("alice")
    width = {"side": 0.72, "front": 1}.get(view, 0.9)
    y = -53 if alice else -104
    body = element(
        f'<g transform="translate(0 {y}) scale({width} 1)" stroke="{INK}" stroke-linejoin="round" stroke-width="4"/>'
    )
    skin = "#e5c5a6" if alice else "#b58261"
    body.append(element(f'<path fill="{skin}" d="M-15 -39 H15 V5 H-15Z"/>'))
    if style == "alice_white" and not view.startswith("back"):
        front = element('<g transform="scale(4 3.7)"> <g transform="translate(0 26)"/> </g>')
        front[0].append(group(style, "tails"))
        front.append(group(style, "torso"))
        bag = group(style, "satchel")
        bag.set("transform", "translate(-9 21)")
        front.append(bag)
        body.append(front)
        return body
    if style == "bob_wrench":
        vest = group(style, "torso")
        vest.set("transform", "scale(1.15 1) translate(-342 -296)")
        body.append(vest)
        return body
    length = 150 if style == "alice_tailored" else 109
    radius = 40 if alice else 48
    body.append(element(f'<path fill="{cloth}" d="M-{radius} 2 Q0 -21 {radius} 2 L38 {length} H-38Z"/>'))
    if style.endswith("puppet"):
        for row in range(6):
            for col in range(row % 2, 4, 2):
                body.append(
                    element(
                        f'<rect x="{col * 18 - 35}" y="{row * 16 + 6}" width="16" height="14" stroke="none" fill="{trim}"/>'
                    )
                )
        body.append(element(f'<path fill="{trim}" d="M-34 -4 L30 -8 L8 18 L27 60 L10 68 L-6 20Z"/>'))
    elif style == "alice_tailored":
        body.append(element('<path fill="#211e2c" d="M-39 -7 H33 L17 14 L-26 46 L-22 15Z"/>'))
        for i in range(7):
            body.append(
                element(
                    f'<circle cx="{8 if view == "front" else 28}" cy="{20 + i * 19}" r="6" fill="{INK}"/>'
                )
            )
    else:
        if not view.startswith("back"):
            body.append(element(f'<path fill="{trim}" d="M-23 -6 L8 21 L31 -5 L12 32 V92 H3 V32Z"/>'))
        body.append(element(f'<path fill="{trim}" d="M-39 80 H39 V100 H-39Z"/>'))
        if style.endswith("satchel"):
            body.append(element('<path fill="#764424" d="M27 -8 L38 -3 L-30 95 L-40 87Z"/>'))
            body.append(element('<circle cx="18" cy="14" r="10" fill="#efbb53"/>'))
        else:
            body.append(element('<rect x="-9" y="78" width="25" height="23" rx="3" fill="#704629"/>'))
    return body


def limb(style, bone, length, angle):
    cloth, pants, trim = CLOTH[style]
    arm = "arm" in bone
    puppet = style.endswith("puppet")
    lower = bone.endswith("_l")
    radius = 10 if puppet else (14 if arm else 18)
    color = cloth if arm else pants
    if lower and arm and style == "bob_wrench":
        color, trim = "#ae7759", "#adcfe1"
    if bone.startswith("far"):
        color = "#" + "".join(f"{int(color[i : i + 2], 16) * 3 // 4:02x}" for i in (1, 3, 5))
    if lower and not arm and not puppet:
        radius = 13
    layer = element(f'<g transform="rotate({angle})" stroke="{INK}" stroke-width="4"/>')
    layer.append(
        element(
            f'<rect x="{-radius}" y="{-radius}" width="{length + 2 * radius}" height="{2 * radius}" rx="{radius}" fill="{color}"/>'
        )
    )
    if puppet:
        for x in (0, length):
            layer.append(element(f'<circle cx="{x}" r="14" fill="{color}"/>'))
            layer.append(element(f'<circle cx="{x}" r="4" fill="{trim}" stroke="none"/>'))
    elif lower:
        if arm:
            cuff = 2 if style == "bob_wrench" else length - 14
            layer.append(element(f'<rect x="{cuff}" y="-15" width="13" height="30" fill="{trim}"/>'))
        else:
            layer.append(
                element(
                    f'<path fill="#684435" d="M22 -16 L{length + 6} -12 V12 L22 16Z M13 -19 H27 V19 H13Z"/>'
                )
            )
    return layer


def fit(doc, style, view, directory):
    """Keep the grip, tool, foot and motion data of the fighter."""
    data = dict(doc.data, svg_source=dict(doc.svg_source), parts=[])
    source = data["svg_source"]
    root = ET.parse(doc._svg_path()).getroot()
    layer = next(
        g for g in root if g.get(f"{{{svg_parts.INK_NS}}}label", "").lower() == source["view"].lower()
    )
    if style == "alice_white":
        root.insert(0, deepcopy(drawing(style)[0]))
    if style == "bob_wrench" and view == "side":
        for i, g in enumerate(layer):
            if g.get("id") in (
                "torso",
                "head",
                "hips",
                "far-arm-u",
                "near-arm-u",
                "near-arm-l",
                "far-arm-l",
            ):
                layer[i] = group(style, g.get("id"))
        data["parts"] = [p for p in doc.parts if p["name"] not in ("pack", "scarf_end")]
    else:
        lengths = {b["name"]: b["length"] / source["scale"] for b in data["bones"]}
        for part in doc.parts:
            name = part["name"]
            bone = part["bone"]
            if (
                name in {"pole", "letter", "wrench", "wrench_back", "analyzer", "neck", "neck_upper"}
                or "_hand" in name
                or name.endswith(("_foot", "_foot__footwear"))
                or (name == "satchel" and style.endswith(("satchel", "wrench")))
                or (bone == "head" and style == "bob_wrench")
            ):
                data["parts"].append(part)
                continue
            if name == "head":
                paint = head(style, view)
            elif name == "torso":
                paint = coat(style, view)
            elif bone.endswith(("_arm_l", "_arm_u", "_leg_l", "_leg_u")) and name == (
                bone + "__outer" if style.startswith("alice") and "_arm" in bone else bone
            ):
                paint = limb(style, bone, lengths[bone], part["rest_angle"])
            else:
                continue
            x, y = part["pivot"]
            ox, oy = source.get("origin", (0, 0))
            key = f"costume-{view}-{name}"
            item = ET.SubElement(layer, "g", id=key, transform=f"translate({x + ox} {y + oy})")
            item.append(paint)
            data["parts"].append(dict(part, include=[key]))
    path = directory / (view + ".svg")
    ET.ElementTree(root).write(path, encoding="utf-8")
    source["path"] = path.name
    return RigDocument(data, source_path=path.with_suffix(".rig.json"))
