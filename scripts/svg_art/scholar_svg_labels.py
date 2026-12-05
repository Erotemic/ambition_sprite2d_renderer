"""Stable, descriptive Inkscape object names for the GNU-ton scholar.

Every drawable is explicitly mapped to its artistic role, *not* numbered by
Inkscape. The rig-part ids remain intact. The generated SVG is both the
human-editable artwork and the sprite/rig input.

Mutually exclusive variants are sublayers of shared Eyes, Mouths, or Book
folders. Non-default variants are hidden in the SVG editor, but a marked
hidden variant is shown by the subset rasterizer when its rig part is sampled.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
INK = "http://www.inkscape.org/namespaces/inkscape"
INK_LABEL = f"{{{INK}}}label"
INK_MODE = f"{{{INK}}}groupmode"
DRAWABLES = {"ellipse", "circle", "path", "rect", "polygon", "polyline", "line", "use"}

ET.register_namespace("", SVG)
ET.register_namespace("inkscape", INK)

# One precise purpose per primitive, in generator order. If a designer adds a
# new primitive, update this list instead of allowing another 'ellipse205'.
DRAWABLE_PURPOSES: dict[str, tuple[str, ...]] = {
    'far_foot_art': ('Rear shoe outline', 'Rear shoe leather shine', 'Rear shoe gold buckle', 'Rear shoe buckle opening', 'Rear shoe sole seam'),
    'far_shin': ('Rear white stocking outline', 'Rear stocking calf shadow', 'Rear stocking front highlight', 'Rear stocking cuff seam'),
    'far_breeches': ('Rear upper trouser leg', 'Rear trouser seat shadow', 'Rear trouser leg highlight', 'Rear knee fold', 'Rear trouser knee seam'),
    'far_coat_tail': ('Rear coat skirt silhouette', 'Rear lit fabric panel', 'Rear skirt hem braid', 'Rear skirt fold shadow'),
    'near_coat_tail': ('Front coat skirt silhouette', 'Front skirt inset shadow', 'Front skirt lit edge', 'Front skirt hem braid', 'Front skirt fold highlight'),
    'wig_queue': ('Hanging wig silhouette', 'Hanging wig deep curl shadow', 'Hanging wig lit lock', 'Hanging wig curved ridge highlight', 'Hanging wig curl crease'),
    "far_shoulder_ink": ("Far shoulder exposed cap contour beneath jacket",),
    "far_arm_upper": ("Far continuous sleeve cloth fill", "Far distal sleeve contour", "Far sleeve lit fold", "Far sleeve underside shadow", "Far sleeve ridge highlight", "Far elbow cloth crease"),
    "far_arm_lower": ("Rear forearm coat sleeve outline", "Rear forearm sleeve highlight", "Rear forearm gold cuff piping"),
    "far_cuff": ("Rear linen wrist cuff", "Rear wrist cuff fold"),
    "principia_open_cover": ("Opened book outer cover", "Opened book centre spine gold crease"),
    "principia_open_left": ("Opened book left paper page", "Left page top writing", "Left page middle writing", "Left page bottom writing"),
    "principia_open_right": ("Opened book right paper page", "Right page top writing", "Right page middle writing", "Right page bottom writing"),
    'principia_book': ('Leather book silhouette', 'Exposed paper block', 'Page edge lines', 'Front leather panel', 'Spine leather shadow', 'Gilt cover border', 'Gilt orbital diagram', 'Central sun', 'Orbiting body', 'Top gilt rule', 'Bottom gilt rule', 'Upper spine band', 'Lower spine band'),
    'far_hand_fist': ('Far gripping fist silhouette', 'Far hand underside shadow', 'Far hand thumb and knuckle light', 'Far finger first fold', 'Far finger second fold'),
    "neck_base": ("Neck skin connecting head to torso", "Neck shadow behind cravat"),
    'torso_coat': ('Tailored coat silhouette', 'Coat far shadow panel', 'Coat near lit panel', 'Waist fold shadow', 'Waist fold highlight'),
    'pelvis_panel': ('Breeches seat silhouette', 'Breeches seat rear shadow', 'Breeches seat near lit panel', 'Breeches center fold'),
    'waistcoat': ('Waistcoat silhouette', 'Waistcoat shadow', 'Waistcoat highlight', 'Waistcoat center seam', 'Button 1 base', 'Button 1 highlight', 'Button 2 base', 'Button 2 highlight', 'Button 3 base', 'Button 3 highlight', 'Button 4 base', 'Button 4 highlight', 'Waistcoat pocket seam'),
    'far_lapel': ('Far lapel silhouette', 'Far lapel folded fabric', 'Far lapel braid shadow', 'Far lapel braid highlight'),
    'near_lapel': ('Near lapel silhouette', 'Near lapel folded fabric', 'Near lapel braid shadow', 'Near lapel braid highlight'),
    'cravat': ('Cravat silhouette', 'Cravat fold shadow', 'Cravat knot highlight', 'Cravat knot crease', 'Cravat hanging crease'),
    "coat_pin": ("Gold lapel pin diamond base", "Lapel pin inner diamond"),
    'near_breeches': ('Front upper trouser leg', 'Front trouser seat shadow', 'Front trouser highlight', 'Front knee fold', 'Front knee seam'),
    'near_shin': ('Front white stocking silhouette', 'Front stocking calf shadow', 'Front stocking highlight', 'Front stocking cuff seam'),
    'near_shoe': ('Front shoe outer leather', 'Front shoe leather shine', 'Front shoe gold buckle', 'Front shoe buckle opening', 'Front shoe sole seam'),
    'wig_back_mass': ('Rear peruke silhouette', 'Rear swept lock', 'Rear deep shadow', 'Far swept lock'),
    'head_face': ('Long face skin and jaw outline', 'Forehead highlight', 'Temple shadow', 'Cheekbone highlight', 'Nose tip base highlight', 'Shade under the cheek along the jaw', 'Ear beneath temple curls', 'Ear fold beneath temple curls', 'Long nose skin shape', 'Nose bridge highlight', 'Nose bridge line', 'Nose tip and underside ink line', 'Nostril wing line', 'Nostril line', 'Line from nose to mouth', 'Chin cleft line', 'Hollow of the cheek line', 'Brow furrow lower line', 'Brow furrow upper line'),
    'wig_crown': ('Parted crown silhouette', 'Near broad curl shadow', 'Upper ridge highlight', 'Forehead curl highlight', 'Far crown shadow', 'Far ridge highlight', 'Center part', 'Near curl crease', 'Lower near curl crease', 'Far curl crease'),
    'wig_curl_0': ('Curl 1 silhouette', 'Curl 1 raised roll', 'Curl 1 ridge highlight', 'Curl 1 recessed turn'),
    'wig_curl_1': ('Curl 2 silhouette', 'Curl 2 raised roll', 'Curl 2 ridge highlight', 'Curl 2 recessed turn'),
    'wig_curl_2': ('Curl 3 silhouette', 'Curl 3 raised roll', 'Curl 3 ridge highlight', 'Curl 3 recessed turn'),
    "eye_angry": ("Actor-right NEAR eye (canvas-left) narrowed sclera", "Actor-right NEAR eye narrowed iris", "Actor-right NEAR eye catchlight", "Actor-right NEAR eye heavy upper lid", "Actor-left FAR eye (canvas-right) narrowed sclera", "Actor-left FAR eye narrowed iris", "Actor-left FAR eye catchlight", "Actor-left FAR eye heavy upper lid", "Actor-right NEAR eye angry brow", "Actor-left FAR eye angry brow", "Bag under the NEAR eye", "Crease between the brows", "Second crease between the brows"),
    "eye_open": ("Actor-right NEAR eye (canvas-left) neutral sclera", "Actor-right NEAR eye neutral iris", "Actor-right NEAR eye catchlight", "Actor-right NEAR eye heavy upper lid", "Actor-left FAR eye (canvas-right) neutral sclera", "Actor-left FAR eye neutral iris", "Actor-left FAR eye catchlight", "Actor-left FAR eye heavy upper lid", "Actor-right NEAR eye stern brow", "Actor-left FAR eye stern brow", "Fold over the NEAR eye", "Bag under the NEAR eye", "Crease between the brows"),
    "eye_surprised": ("Actor-right NEAR eye (canvas-left) surprised sclera", "Actor-right NEAR eye surprised iris", "Actor-right NEAR eye catchlight", "Actor-left FAR eye (canvas-right) surprised sclera", "Actor-left FAR eye surprised iris", "Actor-left FAR eye catchlight", "Actor-right NEAR eye raised brow", "Actor-left FAR eye raised brow"),
    "eye_shut": ("Actor-right NEAR closed eyelid", "Actor-left FAR closed eyelid", "Actor-right NEAR eye stern brow", "Actor-left FAR eye stern brow", "NEAR eyelid outer crease", "Crease between the brows"),
    "eye_dead": ("Actor-right NEAR eye X first stroke", "Actor-right NEAR eye X second stroke", "Actor-left FAR eye X first stroke", "Actor-left FAR eye X second stroke", "Actor-right NEAR eye flat brow", "Actor-left FAR eye flat brow"),
    "eye_dizzy": ("Actor-right NEAR dazed spiral", "Actor-left FAR dazed spiral", "Actor-right NEAR eye raised brow", "Actor-left FAR eye raised brow"),
    "mouth_closed": ("Closed mouth thin frown line", "Lower lip shade"),
    "mouth_smile": ("Smug smile curved line", "Lower lip shade"),
    "mouth_open": ("Open mouth dark cavity", "Open mouth pale top teeth"),
    "mouth_wavy": ("Dazed mouth wavy contour",),
    "mouth_grit": ("Strained gritted teeth silhouette", "Gritted teeth centre crease"),
    "near_shoulder_ink": ("Near shoulder exposed cap contour beneath jacket",),
    "near_arm_upper": ("Near continuous sleeve cloth fill", "Near distal sleeve contour", "Near sleeve lit fold", "Near sleeve underside shadow", "Near sleeve ridge highlight", "Near elbow cloth crease"),
    'near_arm_lower': ('Near forearm silhouette', 'Near forearm shadow', 'Near forearm highlight', 'Wrist braid'),
    'near_cuff': ('Linen cuff silhouette', 'Cuff shadow', 'Cuff highlight', 'Cuff crease'),
    'quill': ('Quill silhouette', 'Lit feather vane', 'Shaded feather vane', 'Central shaft', 'Lower left barb', 'Middle left barb', 'Upper left barb', 'Tip left barb', 'Tip right barb', 'Middle right barb', 'Lower right barb', 'Nib ferrule', 'Ferrule glint'),
    'near_hand_fist': ('Near gripping fist silhouette', 'Near hand underside shadow', 'Near thumb and knuckle light', 'Near finger first fold', 'Near finger second fold', 'Near thumb base crease'),
    "dizzy_stars": ("Dizzy stars left five-point sparkle", "Dizzy stars upper five-point sparkle", "Dizzy stars right five-point sparkle"),
    "flying_apple": ("Flying apple red fruit body", "Apple skin red glint", "Apple brown stem", "Apple green leaf"),
}

# Each family becomes one collapsible Inkscape layer with one sublayer per
# variant. Names and opacity channels distinguish which can be visible in one
# pose. Non-expression props are NOT presented as exclusive choices.
FAMILIES: tuple[tuple[str, str, tuple[str, ...], frozenset[str]], ...] = (
    ("scholar-book-alternatives", "BOOK | choose CLOSED or OPEN (open = 3 page layers)",
     ("principia_book", "principia_open_cover", "principia_open_left", "principia_open_right"),
     frozenset({"principia_book"})),
    ("scholar-eye-alternatives", "FACE | EYES - mutually exclusive expression alternatives",
     ("eye_angry", "eye_open", "eye_surprised", "eye_shut", "eye_dead", "eye_dizzy"),
     frozenset({"eye_open"})),
    ("scholar-mouth-alternatives", "FACE | MOUTH - mutually exclusive expression alternatives",
     ("mouth_closed", "mouth_smile", "mouth_open", "mouth_wavy", "mouth_grit"),
     frozenset({"mouth_closed"})),
    ("scholar-optional-effects", "FX | OPTIONAL - orbiting stars and apple",
     ("dizzy_stars", "flying_apple"), frozenset()),
)


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def annotate_for_inkscape(source: str) -> str:
    """Apply stable identifiers, descriptive shape labels, and art-state folders.

    All original `data-rig-part`, `data-rig-opacity`, and bone assignments are
    retained. Hidden editor alternatives are deliberately marked so the
    sprite subset renderer can reveal them *only when that variant is sampled*.
    """
    root = ET.fromstring(source)
    view = next(
        (node for node in root.iter(f"{{{SVG}}}g")
         if node.get("id") == "scholar-three-quarter"),
        None,
    )
    if view is None:
        raise ValueError("Expected scholar-three-quarter SVG drawing layer")
    rig_parts = {child.get("data-rig-part"): child for child in view if child.get("data-rig-part")}
    if set(rig_parts) != set(DRAWABLE_PURPOSES):
        missing = sorted(set(rig_parts) - set(DRAWABLE_PURPOSES))
        stale = sorted(set(DRAWABLE_PURPOSES) - set(rig_parts))
        raise ValueError(f"Unlabelled or stale scholar rig parts: missing labels={missing}, stale entries={stale}")

    for name, part in rig_parts.items():
        purposes = DRAWABLE_PURPOSES[name]
        shapes = [child for child in part if child.tag.rsplit("}", 1)[-1] in DRAWABLES]
        if len(shapes) != len(purposes):
            raise ValueError(f"{name}: {len(shapes)} SVG shapes but {len(purposes)} purpose labels")
        # Keep the unmodified rig part id; improve its human-readable name.
        part.set(INK_LABEL, name.replace("_", " ").title() + " | " + purposes[0])
        for shape, purpose in zip(shapes, purposes):
            sid = f"{name}--{_slug(purpose)}"
            shape.set("id", sid)
            shape.set(INK_LABEL, purpose)
            shape.set("data-art-purpose", purpose)

    # A layer per family, with each alternative retained as a sublayer. Move
    # whole rig-part groups, never their individual shapes. The z-order used
    # during runtime comes from data-rig-z, not these editor folders.
    for gid, family_label, names, defaults in FAMILIES:
        nodes = [rig_parts[name] for name in names]
        insert_index = min(list(view).index(node) for node in nodes)
        layer = ET.Element(f"{{{SVG}}}g", {
            "id": gid,
            INK_MODE: "layer",
            INK_LABEL: family_label,
            "data-rig-editor-family": gid,
            "data-rig-editor-visibility": "editor-only",
        })
        for name in names:
            node = rig_parts[name]
            view.remove(node)
            node.set("data-rig-editor-variant", name)
            # Layer visibility is an editor convenience, not a rig visibility
            # channel. Even the default variant may be hidden temporarily by
            # an artist when comparing expressions in Inkscape.
            node.set("data-rig-editor-visibility", "editor-only")
            node.set(INK_LABEL,
                     name.replace("_", " ").title() + (" [DEFAULT]" if name in defaults else " [ALTERNATE]"))
            if name not in defaults:
                node.set("style", "display:none")
            layer.append(node)
        view.insert(insert_index, layer)

    # Preserve SVG geometry/IDs; deterministic serialization is important for
    # reviewing authored modifications and diffing generated SVGs.
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + '\n'


def label_generated_rig_guides(svg_path) -> None:
    """Label all hidden joints/bone guides added by the rig catalog builder.

    This is run *after* install_svg_catalog(), which recreates its marker
    subtree each time. It does not alter drawable character geometry.
    """
    from pathlib import Path

    svg_path = Path(svg_path)
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.parse(svg_path, parser=parser).getroot()
    changed = False
    for layer in root:
        if layer.get("id") == "ambition-rig-markers":
            # Markers are still available in the Inkscape layer panel, but
            # should not obscure the character's eyes, blush or coat by
            # default. The actual joints/rig metadata remain untouched.
            layer.set("style", "display:none")
            changed = True
    for elem in root.iter():
        if not isinstance(elem.tag, str):
            continue
        tag = elem.tag.rsplit("}", 1)[-1]
        if tag not in DRAWABLES:
            continue
        meaning = None
        if joint := elem.get("data-joint"):
            meaning = f"Rig rest-pose joint marker: {joint.replace('_', ' ')}"
        elif bone := elem.get("data-rig-bone-guide"):
            meaning = f"Rig bone connection guide: {bone.replace('_', ' ')}"
        elif joint := elem.get("data-rig-joint"):
            meaning = f"Rig catalog joint marker: {joint.replace('_', ' ')}"
        elif part := elem.get("data-rig-bind-pivot"):
            meaning = f"Rig attachment pivot marker: {part.replace('_', ' ')}"
        if meaning:
            elem.set(INK_LABEL, meaning)
            changed = True
    if changed:
        svg_path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' +
                            ET.tostring(root, encoding="unicode") + '\n',
                            encoding="utf8")


def write_object_inventory(svg_path, destination) -> None:
    """Write a searchable, user-facing index of the actual editable art."""
    import csv
    from pathlib import Path

    root = ET.parse(svg_path).getroot()
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    view = next(el for el in root.iter(f"{{{SVG}}}g") if el.get('id') == 'scholar-three-quarter')
    for part in view.iter(f"{{{SVG}}}g"):
        name = part.get('data-rig-part')
        if not name:
            continue
        for el in part:
            if el.tag.rsplit('}', 1)[-1] not in DRAWABLES:
                continue
            rows.append({
                'object_id': el.get('id', ''),
                'purpose': el.get(INK_LABEL, ''),
                'rig_part': name,
                'bone': part.get('data-rig-bone', ''),
                'svg_type': el.tag.rsplit('}', 1)[-1],
                'cx': el.get('cx', ''), 'cy': el.get('cy', ''),
                'rx': el.get('rx', ''), 'ry': el.get('ry', ''),
                'expression_channel': part.get('data-rig-opacity', ''),
            })
    with destination.open('w', newline='', encoding='utf8') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
