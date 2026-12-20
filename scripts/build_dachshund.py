"""Build Frank's long body, short legs and four-contact walk."""

import json
from math import sin, cos, radians

from build_house_dog_rigs import COMPANION_RIG, LEGS, PKG, fit_legs, rig_path
from ambition_sprite2d_renderer.authoring.rig import two_bone_ik
from ambition_sprite2d_renderer.authoring.surface_gait import sample_step
from ambition_sprite2d_renderer.authoring.rigdoc import sample_channel_spec
from ambition_sprite2d_renderer.devtools.svg_rig_tool import install_catalog
from ambition_sprite2d_renderer.targets.characters._house_dog import borrowed_clips

NAME = "dog_frank"
SVG = PKG / "data" / "characters" / NAME / "dog_frank_side.svg"
VIEW = "Frank - Side Right"
INK = "#301c23"
COAT = "#b14b28"
TAN = "#f8ac59"
# Hip, knee and ankle positions along the spine in drawing units.
STANCE = {
    "far_hind": (142, 166, 142),
    "near_hind": (187, 211, 187),
    "far_fore": (395, 371, 395),
    "near_fore": (445, 421, 445),
}


def path(d, color, width=6):
    return f'<path d="{d}" fill="{color}" stroke="{INK}" stroke-linecap="round" stroke-linejoin="round" stroke-width="{width}"/>'


def art(parts):
    layers = {
        "body": path(
            "M119 266 Q129 218 193 227 C276 237 357 249 408 221 Q458 205 483 258 Q511 324 450 342 C390 356 324 321 244 329 Q133 351 119 296 Z",
            COAT,
        )
        + path(
            "M138 260 Q152 232 205 240 Q289 254 362 249 C283 267 189 242 138 271Z",
            "#dc7034",
            0,
        )
        + path(
            "M144 304 C213 340 312 289 427 323 L446 339 C311 312 217 346 144 319Z",
            "#803620",
            0,
        ),
        "tail_base": path(
            "M145 255 Q110 254 82 207 Q72 196 65 210 Q74 262 135 280Z", COAT
        ),
        "tail_tip": path(
            "M66 212 Q37 166 50 131 Q52 125 55 131 Q54 169 83 202 Q87 219 66 212Z", COAT
        ),
        "neck": path("M398 255 Q441 230 442 191 L526 220 Q502 315 446 336Z", COAT)
        + path("M418 235 Q457 260 504 252 L498 277 Q457 288 404 256Z", "#257a80")
        + '<circle cx="480" cy="286" r="13" fill="#ffcc53" stroke="#301c23" stroke-width="5"/>',
        "head": path(
            "M441 217 C429 158 504 137 535 173 Q546 186 552 206 L615 215 Q629 225 620 242 Q593 260 532 251 Q504 271 470 253Z",
            COAT,
        )
        + path("M512 237 Q531 212 557 215 L611 223 L609 242 Q551 257 512 237Z", TAN, 0)
        + path("M599 215 Q614 202 628 215 Q634 234 610 236Z", "#211924", 4)
        + path("M505 194 Q511 180 524 190 Q520 197 505 194Z", TAN, 0)
        + '<ellipse cx="615" cy="217" rx="6" ry="3" fill="#aaa2ae"/>',
        "ear": path(
            "M483 178 C457 160 414 189 408 233 C403 277 430 300 468 279 C493 258 501 190 483 178Z",
            "#64292a",
        )
        + path("M422 244 Q425 188 470 184 Q436 204 433 254Z", "#90372a", 0),
        "eye_open": '<ellipse cx="519" cy="207" rx="10" ry="13" fill="#211924"/><circle cx="522" cy="202" r="4" fill="white"/>',
        "eye_happy": path("M508 210 Q519 195 531 210", "none"),
        "eye_x": path("M512 200 L526 214 M526 200 L512 214", "none"),
        "jaw": path("M524 243 Q560 249 605 240 Q605 269 539 262Z", TAN),
        "tongue": path("M557 249 Q581 243 578 254 Q566 278 553 255Z", "#f37a81", 4),
    }
    for leg in LEGS:
        near = leg.startswith("near")
        color = COAT if near else "#75312a"
        foot = TAN if near else "#ad5933"
        hip, knee, ankle = (
            parts[leg + "_" + k]["pivot"] for k in ("upper", "lower", "paw")
        )
        for key, a, b, r, c in (
            ("upper", hip, knee, 21, color),
            ("lower", knee, ankle, 16, foot),
        ):
            segment = f'x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke-linecap="round"'
            layers[leg + "_" + key] = "".join(
                f'<line {segment} stroke="{fill}" stroke-width="{width}"/>'
                for fill, width in [(INK, 2 * r + 10), (c, 2 * r)]
            )
        x, y = ankle
        layers[leg + "_paw"] = (
            f'<g transform="translate({x} {y})">'
            + path("M-16 -8 Q-4 -20 14 -7 Q39 -6 40 8 Q38 17 -16 13Z", foot, 5)
            + path("M20 5 L21 12 M30 5 L31 12", "none", 3)
            + "</g>"
        )
    groups = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="640mm" height="512mm" viewBox="0 0 640 512">',
        f'<g id="frank" inkscape:groupmode="layer" inkscape:label="{VIEW}">',
    ]
    for name, part in sorted(parts.items(), key=lambda item: item[1]["z"]):
        groups.append(
            f'  <g id="{part["include"][0]}" data-rig-part="{name}" data-rig-bone="{part["bone"]}" data-rig-z="{part["z"]}">{layers[name]}</g>'
        )
    return "\n".join(groups + ["</g>", "</svg>", ""])


def contacts(clip, parts, bones, action):
    """Solve each paw in floor coordinates. The short forelegs fold back."""
    channels = clip["channels"]
    loop = clip["loop"]
    samples = 16 if loop else 12
    unit = 0.25
    for leg in LEGS:
        upper, lower, paw = (leg + "_" + k for k in ("upper", "lower", "paw"))
        fore = "fore" in leg
        shift = (0.5 if leg.startswith("far") else 0) + (
            0 if fore else (0.5 if action == "run" else 0.25)
        )
        keys = {k: [] for k in (upper, lower, paw)}
        for i in range(samples + int(not loop)):
            t = i / samples
            drop = sample_channel_spec(channels["root_y"], t, loop)
            tilt = sample_channel_spec(channels.get("body", {"const": 0}), t, loop)
            a = radians(tilt)
            hx, hy = parts[upper]["pivot"]
            dx, dy = (hx - 320) * unit, (hy - 300) * unit
            hip = (dx * cos(a) - dy * sin(a), drop + dx * sin(a) + dy * cos(a))
            x, y = parts[paw]["pivot"]
            step = lift = pitch = 0
            if action in ("walk", "run"):
                step, lift, pitch = sample_step(
                    t + shift,
                    0,
                    8 if action == "walk" else 11,
                    4 if action == "walk" else 6,
                )
            elif action == "petted":
                step = drop * (1.78 if fore else 1.22)
            elif not fore:
                step = drop * 1.3
            goal = ((x - 320) * unit + step, (y - 300) * unit - lift)
            u, l = two_bone_ik(
                hip,
                goal,
                bones[upper]["length"],
                bones[lower]["length"],
                -1 if fore else 1,
            )
            for key, angle in ((upper, u - tilt), (lower, l - u), (paw, pitch - l)):
                keys[key].append(
                    [round(t, 6), round(angle - bones[key]["rest_angle"], 4)]
                )
        channels.update({key: {"keys": v} for key, v in keys.items()})


def main():
    doc = json.loads(COMPANION_RIG.read_text())
    doc["name"] = NAME
    doc["svg_source"].update(
        path=f"../../../../data/characters/{NAME}/{SVG.name}", view=VIEW
    )
    doc["frame"].update(width=196, center_x=98)
    parts = {p["name"]: p for p in doc["parts"]}
    bones = {b["name"]: b for b in doc["bones"]}
    for leg, xs in STANCE.items():
        for key, x in zip(("upper", "lower", "paw"), xs):
            parts[leg + "_" + key]["pivot"][0] = x
    for k in ("tail_base", "tail_tip"):
        parts[k]["pivot"][0] -= 65
    bones["tail_base"]["offset"][0] -= 65 * 0.25
    fit_legs(doc, 0.55)
    clips = doc["clips"] = borrowed_clips("companion_dog")
    for action, clip in clips.items():
        c = clip["channels"]
        if action in ("walk", "run"):
            clip["duration_ms"] = 77 if action == "walk" else 52
            c["root_y"] = {"expr": "0.4*cos(2*tau*t)"}
            c["ear"] = {"expr": "9*sin(tau*t+0.7)"}
        elif action in ("sit_down", "sit_idle", "stand_up"):
            phase = {"sit_down": "t", "sit_idle": "1", "stand_up": "(1-t)"}[action]
            c["root_y"] = {"expr": f"7*{phase}"}
            c["body"] = {"expr": f"-10*{phase}"}
        elif action == "petted":
            c["root_y"]["expr"] = "0.34*(" + c["root_y"]["expr"] + ")"
        elif action == "death":
            c["body"] = {"expr": "5*t"}
            c["root_y"] = {"expr": "12*t"}
        else:
            continue
        contacts(clip, parts, bones, action)
    rig = rig_path(NAME)
    rig.parent.mkdir(parents=True, exist_ok=True)
    SVG.parent.mkdir(parents=True, exist_ok=True)
    SVG.write_text(art(parts))
    rig.write_text(json.dumps(doc, indent=1) + "\n")
    install_catalog(SVG, [rig])


if __name__ == "__main__":
    main()
