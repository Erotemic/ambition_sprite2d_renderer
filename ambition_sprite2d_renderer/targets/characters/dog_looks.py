"""Publish dog coats and removable boots on the original leg and paw joints."""

from copy import deepcopy
from functools import partial
from math import atan2, degrees
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from ...authoring.rigdoc import RigDocument
from . import (
    _house_dog,
    charley_beagle_svg,
    companion_dog,
    dog_bezoar,
    dog_frank,
    dog_honey,
    dog_roadie,
    evil_attack_hound,
    evil_spectral_wolf,
)

# Each coat uses the shape and motion of its source dog.
COATS = {
    "dog_biscuit": (
        dog_honey,
        "Biscuit",
        "Cream coat with a caramel saddle and large ears.",
        {
            "#b97940": "#ffe8b0",
            "#d09658": "#fff5db",
            "#795038": "#ad7443",
            "#bc8048": "#f5cf92",
            "#966238": "#c98851",
            "#d8a66d": "#fff2d4",
            "#986033": "#e6ac71",
            "#855332": "#c4976d",
            "#d5b181": "#fff9ea",
        },
    ),
    "dog_ink": (
        dog_roadie,
        "Ink",
        "Blue-black cattle dog with silver ticking and white socks.",
        {
            "#697178": "#384161",
            "#9ca2a0": "#a8c4d4",
            "#343a3f": "#171925",
            "#555e63": "#262944",
            "#7c8589": "#53618a",
            "#dbc8a8": "#f5f1e4",
            "#cda77b": "#8897b3",
            "#b98c60": "#424e71",
            "#454c51": "#21243a",
            "#9f7956": "#323953",
            "#b8a48b": "#bbc4cb",
        },
    ),
    "dog_pepper": (
        dog_bezoar,
        "Pepper",
        "Tall charcoal dog with copper markings and a curled ear.",
        {
            "#b98855": "#383038",
            "#d1a477": "#60515a",
            "#a07145": "#26212a",
            "#92704d": "#53352a",
            "#b08b62": "#d68243",
            "#b88a5d": "#bd683a",
            "#d9b98e": "#e5b17a",
            "#c99865": "#f2b568",
        },
    ),
}
BOOTS = {
    "dog_frank": ("#8662d9", "#493389", "#f8e2ff"),
    "dog_ink": ("#eb9e23", "#ac541a", "#fff5bf"),
    "dog_pepper": ("#129a97", "#15565c", "#dcffed"),
}
RED = ("#db3349", "#8e2039", "#ffd674")
SVG = "{http://www.w3.org/2000/svg}"


def fit_boot(groups, pivots, paw, colors):
    """Keep the cuff on the leg and the sole on the paw through flexion."""
    upright = paw.endswith("_foot")
    lower = (
        paw.replace("_foot", "_leg_l") if upright else paw.removesuffix("paw") + "lower"
    )
    x, y = pivots[paw]
    knee_x, knee_y = pivots[lower]
    scale = 0.86 if upright else (y - 300) / (157 if "fore" in paw else 155)
    bright, dark, trim = colors
    fabric = dark if paw.startswith("far") else bright
    ink = "#291c30"
    angle = degrees(atan2(knee_x - x, y - knee_y))
    cuff = ET.SubElement(
        groups[lower],
        SVG + "g",
        transform=f"translate({x} {y}) rotate({angle}) scale(1 {scale})",
    )
    ET.SubElement(
        cuff,
        SVG + "path",
        d="M-24 -39 H24 L21 8 H-21 Z",
        fill=fabric,
        stroke=ink,
        **{"stroke-width": "6"},
    )
    ET.SubElement(
        cuff,
        SVG + "rect",
        x="-27",
        y="-49",
        width="54",
        height="18",
        rx="5",
        fill=trim,
        stroke=ink,
        **{"stroke-width": "5"},
    )
    shoe = groups[paw]
    if upright:
        # The naturalist wears field shoes. Keep the toe angle of those shoes.
        shoe[0].set("fill", fabric)
        shoe[1].set("stroke", trim)
        return
    shoe[:] = []
    sole = ET.SubElement(
        shoe, SVG + "g", transform=f"translate({x} {y}) scale(1 {scale})"
    )
    ET.SubElement(
        sole,
        SVG + "path",
        d="M-22 -16 Q-3 -23 19 -14 L32 -3 Q59 -1 53 21 Q47 30 -19 26 Q-31 22 -22 -16Z",
        fill=fabric,
        stroke=ink,
        **{"stroke-width": "6"},
    )
    ET.SubElement(
        sole, SVG + "path", d="M-24 13 Q10 19 54 12 L53 22 Q44 32 -21 27 Z", fill=ink
    )
    ET.SubElement(
        sole,
        SVG + "path",
        d="M10 -7 L24 -12 M17 2 L31 -3",
        stroke=trim,
        **{"stroke-width": "5"},
    )


def dressed_rig(source, directory, coat, booties):
    """Use a private drawing for each side. Keep the source rig in the cache unchanged."""
    data = deepcopy(source.data)
    spec = data["svg_source"]
    path = source.source_path.parent / spec["path"]
    tree = ET.parse(path)
    groups = {
        g.get("data-rig-part"): g
        for g in tree.iter(SVG + "g")
        if g.get("data-rig-part")
    }
    if coat in COATS:
        palette = COATS[coat][3]
        for element in tree.iter():
            for attr in ("fill", "stroke"):
                if element.get(attr) in palette:
                    element.set(attr, palette[element.get(attr)])
        if coat == "dog_biscuit":
            ET.SubElement(
                groups["body"],
                SVG + "path",
                d="M218 234 Q257 194 334 220 Q315 285 275 271 Q244 268 218 234Z",
                fill="#bd723e",
            )
        if coat == "dog_pepper":
            ET.SubElement(
                groups["body"],
                SVG + "path",
                d="M405 247 Q437 267 465 246 Q477 300 441 328 L412 317 Q428 294 405 247Z",
                fill="#fff3dc",
            )
    if booties:
        pivots = {p["name"]: p["pivot"] for p in data["parts"]}
        for paw in (p for p in pivots if p.endswith(("_paw", "_foot"))):
            fit_boot(groups, pivots, paw, BOOTS.get(coat, RED))
    drawing = Path(directory) / path.name
    tree.write(drawing, encoding="utf-8")
    spec["path"] = str(drawing)
    return RigDocument(data, source.source_path)


def entry(coat, base, metadata, booties):
    target = coat + ("_booties" if booties else "")
    actor = deepcopy(metadata)
    actor["actor"]["character_id"] = "npc_" + target
    if booties:
        actor["authoring_description"]["visual_inspirations"].append(
            "Boots with bright cuffs and dark soles."
        )

    def render(out_dir, **opts):
        with TemporaryDirectory() as directory:

            def dress(source):
                return dressed_rig(source, directory, coat, booties)

            if base in (evil_attack_hound, evil_spectral_wolf):
                return base.publish(
                    target, dress(RigDocument.load(base.RIG_PATH)), actor, out_dir
                )
            return _house_dog.render(
                base.TARGET_NAME, actor, out_dir, look=target, dress=dress
            )

    return {"render": render, "actor_metadata": actor}


TARGETS = {
    dog.TARGET_NAME + "_booties": entry(dog.TARGET_NAME, dog, dog.ACTOR_METADATA, True)
    for dog in (
        companion_dog,
        dog_frank,
        dog_honey,
        dog_roadie,
        dog_bezoar,
        evil_attack_hound,
        evil_spectral_wolf,
    )
}
TARGETS[charley_beagle_svg.TARGET_NAME + "_booties"] = {
    "render": partial(charley_beagle_svg.render, booties=True),
    "actor_metadata": charley_beagle_svg.BOOT_METADATA,
}
for coat, (base, name, description, _) in COATS.items():
    metadata = _house_dog.actor_metadata(
        {"character_id": "npc_" + coat, "display_name": name}, [description]
    )
    for boots in (False, True):
        TARGETS[coat + ("_booties" if boots else "")] = entry(
            coat, base, metadata, boots
        )
