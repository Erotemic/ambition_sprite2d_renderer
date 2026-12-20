#!/usr/bin/env python3
"""Draw the front and both three-quarter views. The belt holds the wrench at the left hip."""

from __future__ import annotations

import sys
from pathlib import Path

import svgkit as svg
from bob_art import (
    C,
    INK,
    OW,
    outlined,
    wrench_body,
    goggles,
    scarf,
    pack,
    compass,
    cargo,
    curls,
    beard_tips,
    trouser_leg,
    notebook,
    scarf_end,
)
from svgkit import capsule, clipped, ellipse, line, part, path, smooth

W, H = 720, 640
CX = 340.0

J = dict(
    scarf_pin=(300, 300),
    pelvis=(340.0, 400.0),
    neck=(340.0, 282.0),
    head_top=(340.0, 194.0),
    near_hip=(360.0, 406.0),
    near_knee=(364.0, 480.0),
    near_ankle=(364.0, 550.0),
    far_hip=(320.0, 406.0),
    far_knee=(316.0, 480.0),
    far_ankle=(316.0, 550.0),
)


def mirror(points):
    """Points reflected across the centre line (a corner flag kept)."""
    return [(2 * CX - q[0],) + tuple(q[1:]) for q in points]


# ---- head ----------------------------------------------------------------------
FACE = [
    (306, 228),
    (312, 206),
    (340, 197),
    (368, 206),
    (374, 228),
    (372, 254),
    (362, 278),
    (340, 288),
    (318, 278),
    (308, 254),
]


def quarter_head():
    face = smooth(
        [
            (308, 226),
            (322, 200),
            (360, 200),
            (380, 222),
            (378, 247),
            (382, 268),
            (374, 286),
            (350, 296),
            (319, 278),
            (310, 251),
        ]
    )
    body = outlined(
        face,
        C["skin"],
        [
            path(smooth([(305, 211), (338, 216), (333, 244), (345, 267), (315, 270)]), C["skin_shadow"]),
            path(smooth([(340, 242), (351, 245), (349, 253), (336, 251)]), C["skin_light"]),
        ],
        "clip-cheek",
    )
    hair = smooth(
        [
            (320, 265),
            (301, 275),
            (287, 266, True),
            (300, 259, True),
            (285, 250, True),
            (297, 238, True),
            (291, 218),
            (306, 202),
            (302, 193, True),
            (321, 194),
            (338, 180, True),
            (349, 188),
            (363, 184, True),
            (380, 201),
            (382, 214),
            (364, 207),
            (340, 217),
            (329, 239),
        ]
    )
    body += [
        path(hair, C["hair"], INK, 4),
        line([(297, 223), (314, 206), (336, 198)], C["hair_light"], 5),
        line([(297, 253), (307, 246), (311, 228)], C["hair_mid"], 5),
        line([(316, 202), (324, 200), (336, 189)], C["hair_light"], 3),
    ]
    beard = smooth(
        [
            (323, 234),
            (332, 243),
            (341, 257),
            (358, 255),
            (375, 256),
            (379, 250, True),
            (384, 270),
            (377, 292),
            (351, 297),
            (320, 282),
            (312, 259),
        ]
    )
    body += [
        path(beard, C["beard"], INK, 3),
        line([(322, 264), (336, 282), (356, 289)], C["hair_mid"], 5),
        ellipse(314, 244, 9, 12, C["skin"], INK, 3),
        line([(310, 242), (315, 239), (316, 249)], C["skin_shadow"], 3),
        path(smooth([(340, 265, True), (355, 255), (365, 256), (378, 264, True), (360, 262)]), INK),
        path(
            smooth([(357, 238, True), (368, 249), (366, 253), (358, 254), (354, 252, True)], closed=False),
            C["skin_light"],
            INK,
            2,
        ),
        line([(295, 230), (321, 211), (369, 203)], INK, 13),
        line([(295, 230), (321, 211), (369, 203)], C["leather_light"], 7),
        ellipse(315, 214, 4, 5, C["brass"], INK, 1.6),
    ]
    body += curls(293, 191) + beard_tips(357, 294)
    body.append(
        path(
            smooth([(295, 237), (306, 227), (324, 217, True), (320, 227), (310, 236), (307, 245, True)]),
            C["hair"],
            INK,
            2,
        )
    )
    body.append(line([(301, 234), (315, 226)], C["hair_light"], 2.8))
    body.append(ellipse(359, 252, 2.5, 1.3, C["skin_shadow"]))
    body += goggles(375, 201, 8) + goggles(345, 205, 14)
    for x, w in [(343, 11), (373, 7)]:
        body.append(
            path(
                smooth(
                    [(x - w - 2, 226, True), (x - 3, 216 if x < 350 else 220), (x + w, 221, True), (x + 4, 227)]
                ),
                C["hair"],
                INK,
                2,
            )
        )
    part("head", "Head", "head", "head", 60, body)


def head_part():
    sil = smooth(FACE)
    beard = smooth(
        [
            (307, 238),
            (312, 256),
            (324, 266),
            (340, 268),
            (356, 266),
            (368, 256),
            (373, 238),
            (376, 262),
            (368, 286),
            (340, 300),
            (312, 286),
            (304, 262),
        ]
    )
    items = [
        path(smooth([(344, 206), (366, 212), (372, 232), (360, 236), (350, 220)]), C["skin_light"]),
        path(smooth([(306, 236), (318, 238), (318, 262), (308, 256)]), C["skin_shadow"]),
        # the nose
        line([(336, 236), (334, 252), (340, 256), (346, 252)], C["skin_shadow"], 1.6),
        ellipse(336, 254, 1.8, 1.1, C["skin_shadow"]),
        ellipse(344, 254, 1.8, 1.1, C["skin_shadow"]),
    ]
    body = []
    body += curls(300, 194)
    for x in (301.0, 379.0):
        body.append(ellipse(x, 240, 6.5, 10.0, C["skin"], INK, 1.6))
        body.append(line([(x, 234), (x + (2 if x < CX else -2), 240), (x, 246)], C["skin_shadow"], 1.4))
    for side in (-1, 1):
        body.insert(
            0,
            path(
                smooth(
                    [
                        (340 + side * x, y)
                        for x, y in [(31, 208), (45, 228), (43, 251), (51, 260), (35, 266), (27, 248)]
                    ]
                ),
                C["hair"],
                INK,
                3,
            ),
        )
    body += clipped("clip-front-head", sil, [path(sil, C["skin"])] + items)
    body.append(path(sil, "none", INK, 2 * OW))
    # the beard over the jaw (it hangs below the chin), then the mustache
    body.append(path(beard, C["beard"]))
    body.append(
        path(
            smooth([(304, 262), (312, 286), (340, 300), (368, 286), (376, 262)], closed=False), "none", INK, 2 * OW
        )
    )
    body.append(line([(318, 276), (330, 286), (340, 289)], C["beard_dark"], 1.6))
    body.append(line([(362, 276), (350, 286), (340, 289)], C["beard_dark"], 1.6))
    body.append(
        path(
            smooth(
                [(324, 262), (332, 258), (340, 260), (348, 258), (356, 262), (350, 266), (340, 264), (330, 266)]
            ),
            C["beard_dark"],
            INK,
            1.0,
        )
    )
    # hair: a tousled crown down to the sideburns
    hair = smooth(
        [
            (302, 244),
            (300, 222),
            (306, 204),
            (318, 192, True),
            (328, 194),
            (338, 184, True),
            (346, 192),
            (358, 186, True),
            (366, 196),
            (376, 204),
            (380, 222),
            (378, 244),
            (372, 228),
            (364, 214),
            (350, 208),
            (340, 212),
            (330, 208),
            (316, 214),
            (308, 228),
        ]
    )
    body.append(path(hair, C["hair"], INK, 2 * OW))
    for pts in (
        [(310, 214), (320, 202), (332, 198)],
        [(350, 198), (362, 202), (370, 212)],
        [(336, 192), (342, 200)],
    ):
        body.append(line(pts, C["hair_light"], 1.8))
    body += beard_tips(340, 297)
    # brows
    for pts in ([(318, 224, True), (326, 220), (334, 223, True), (326, 226)],):
        body.append(path(smooth(pts), C["hair"], INK, 1.0))
        body.append(path(smooth(mirror(pts)), C["hair"], INK, 1.0))
    body.append(line([(301, 217), (338, 204), (379, 217)], INK, 10))
    body.append(line([(301, 217), (338, 204), (379, 217)], C["leather_light"], 6))
    for lx in (324, 356):
        body += goggles(lx, 205, 12)
    part("head", "Head", "head", "head", 60, body)


def face_parts(quarter):
    eyes = ((342, 11), (373, 6.5)) if quarter else ((327, 9), (353, 9))
    open_, shut, angry = [], [], []
    y = 235
    for x, w in eyes:
        iris = x + (w * 0.29 if quarter else 0)
        for parts, lid in ((open_, 7), (angry, 3)):
            parts += [
                path(smooth([(x - w, y), (x, y - lid), (x + w, y), (x, y + 5)]), C["eye_white"], INK, 1.8),
                ellipse(iris, y - 1, 4.1, 5.2, INK),
                ellipse(iris - 1, y - 3, 1.8, 1.8, "#ffffff"),
            ]
        shut.append(line([(x - w, y), (x, y + 3), (x + w, y)], INK, 2.6))
    part(
        "eye-open", "Eye - Open", "eye_open", "head", 62, open_, ' data-rig-opacity="eye.open" data-rig-default="1"'
    )
    part("eye-shut", "Eye - Shut", "eye_shut", "head", 62, shut, ' data-rig-opacity="eye.shut"')
    part("eye-angry", "Eye - Angry", "eye_angry", "head", 62, angry, ' data-rig-opacity="eye.angry"')
    mx, my = (361 if quarter else CX), 271.0
    closed = [line([(mx - 7, my), (mx, my + 1), (mx + 7, my)], "#e89c68", 2.4)]
    smile = [line([(mx - 8, my - 1), (mx, my + 3), (mx + 8, my - 1)], "#efb686", 2.5)]
    open_m = [
        path(
            smooth([(mx - 8, my - 2), (mx + 8, my - 2), (mx + 5, my + 7), (mx - 5, my + 7)]), C["mouth"], INK, 1.4
        ),
        path(smooth([(mx - 6, my - 1.5), (mx + 6, my - 1.5), (mx + 5, my + 0.8), (mx - 5, my + 0.8)]), C["tooth"]),
        path(smooth([(mx - 3, my + 5), (mx + 3, my + 5), (mx, my + 7)]), C["tongue"]),
    ]
    part(
        "mouth-closed",
        "Mouth - Closed",
        "mouth_closed",
        "head",
        63,
        closed,
        ' data-rig-opacity="mouth.closed" data-rig-default="1"',
    )
    part("mouth-smile", "Mouth - Smile", "mouth_smile", "head", 63, smile, ' data-rig-opacity="mouth.smile"')
    part("mouth-open", "Mouth - Open", "mouth_open", "head", 63, open_m, ' data-rig-opacity="mouth.open"')


# ---- torso, satchel, hips --------------------------------------------------------
TORSO = [
    (289, 302),
    (318, 286),
    (340, 284),
    (362, 286),
    (390, 300),
    (392, 332),
    (386, 370),
    (380, 406),
    (300, 406),
    (294, 370),
    (287, 332),
]


def torso_parts(quarter, reverse):
    center = 358 if quarter else CX
    sign = -1 if reverse else 1
    items = [line([(center, 298), (center, 400)], INK, 33), line([(center, 298), (center, 400)], C["shirt"], 28)]
    for side in (-1, 1):
        x = center + side * 17
        items.append(line([(x, 302), (x, 397)], C["vest_light"], 4))
    for y in range(335, 396, 17):
        items.append(ellipse(center, y, 2.5, 2.5, C["brass"], INK, 1))
    x = center - 29
    for i, color in enumerate(("#e54227", "#fff5ac", "#97e6fa")):
        items.append(line([(x + i * 6 - 7, 324 + i * 3), (x + i * 6 - 6, 350)], color, 4))
    items.append(
        path(svg.poly([(x - 11, 341), (x + 11, 341), (x + 10, 359), (x - 10, 359)]), C["vest_light"], INK, 2)
    )
    items += [
        path(
            svg.poly([(282, 306), (center, 328), (299, 331), (315, 371), (295, 355), (304, 391), (282, 406)]),
            C["vest_dark"],
        ),
        path(svg.poly([(center + 19, 312), (399, 310), (380, 363), (center + 21, 357)]), C["vest_light"]),
        path(svg.poly([(296, 378), (326, 390), (310, 390), (326, 405), (296, 400)]), C["vest_dark"]),
    ]
    body = outlined(smooth(TORSO), C["vest"], items, "clip-front-torso")
    strap = [(center + sign * 23, 300), (center, 333), (CX - sign * 36, 394)]
    for color, width in ((INK, 16), (C["leather"], 12), (C["leather_light"], 3)):
        body.append(line(strap, color, width))
    body.append(ellipse(center, 334, 9, 7, "none", C["brass"], 3))
    body += scarf(CX, 295, center - CX)
    part("torso", "Torso", "torso", "torso", 50, body)
    pack(285 if quarter else 301, 310)
    scarf_end(*J["scarf_pin"])
    x = CX - sign * (48 if not quarter else 40)
    bag = smooth([(x - 21, 383), (x + 21, 378), (x + 22, 423), (x - 21, 428)])
    satchel = outlined(
        bag,
        C["leather"],
        [
            line([(x - 23, 390), (x + 23, 386)], C["leather_light"], 21),
            line([(x - 23, 401), (x + 23, 397)], INK, 2),
            path(svg.poly([(x - 5, 395), (x + 5, 395), (x + 5, 407), (x - 5, 407)]), C["brass"], INK, 2),
        ],
        "clip-bag",
    )
    satchel = notebook(x, 386) + satchel
    part("satchel", "Satchel", "satchel", "pelvis", 52, satchel)


def hips_part(reverse, quarter):
    cx = 355 if quarter else CX
    sil = smooth([(300, 396, True), (380, 396, True), (384, 414), (378, 434), (302, 434), (296, 414)])
    items = [
        path(smooth([(294, 396, True), (386, 396, True), (386, 408, True), (294, 408, True)]), C["leather_dark"]),
        path(
            smooth([(cx - 8, 396, True), (cx + 8, 396, True), (cx + 8, 408, True), (cx - 8, 408, True)]),
            "none",
            C["brass"],
            2.2,
        ),
        line([(340, 410), (340, 434)], C["pants_dark"], 1.6),
    ]
    body = outlined(sil, C["pants"], items, "clip-front-hips")
    body += compass(317 if reverse else 363, 424)
    part("hips", "Hips", "hips", "pelvis", 51, body)


# ---- legs and arms -----------------------------------------------------------------
def leg_parts(side, joints, quarter):
    hip, knee, ankle = joints[f"{side}_hip"], joints[f"{side}_knee"], joints[f"{side}_ankle"]
    s = 1.0 if side == "near" else -1.0
    back = quarter and side == "near"
    depth = 10 if back else 0
    col = dict(C, pants="#403646", pants_light="#685366", boot="#4b2a22") if back else C
    thigh, items, shin, lower = trouser_leg(hip, knee, ankle, col)
    items += cargo(hip[0] + s * 10, hip[1] + 36)
    part(
        f"{side}-leg-u",
        f"Thigh - {side}",
        f"{side}_leg_u",
        f"{side}_leg_u",
        32 - depth,
        outlined(thigh, col["pants"], items, f"clip-front-{side}-thigh"),
    )
    part(
        f"{side}-leg-l",
        f"Shin - {side}",
        f"{side}_leg_l",
        f"{side}_leg_l",
        31 - depth,
        outlined(shin, col["pants"], lower, f"clip-front-{side}-shin"),
    )
    ax, ay = ankle
    # A work boot seen toe-on: the shaft, the rounded toe cap, the sole.
    toe = (16 if back else 12) if quarter else 0
    boot = smooth(
        [
            (ax - 17, ay - 32),
            (ax + 17, ay - 32),
            (ax + 21 + toe * 0.45, ay - 5),
            (ax + 22 + toe, ay + 12),
            (ax + 18 + toe, ay + 19, True),
            (ax - 18, ay + 19, True),
            (ax - 22, ay + 12),
            (ax - 19, ay - 2),
        ]
    )
    items = [
        path(
            smooth(
                [
                    (ax - 24, ay + 12, True),
                    (ax + 24 + toe, ay + 12, True),
                    (ax + 24 + toe, ay + 21, True),
                    (ax - 24, ay + 21, True),
                ]
            ),
            C["sole"],
        ),
        path(
            smooth(
                [
                    (ax - 19, ay - 28, True),
                    (ax + 19, ay - 28, True),
                    (ax + 19, ay - 19, True),
                    (ax - 19, ay - 19, True),
                ]
            ),
            C["boot_light"],
            INK,
            1.4,
        ),
        path(svg.poly([(ax - 24, ay - 18), (ax - 11, ay - 17), (ax - 7, ay + 7), (ax - 23, ay + 11)]), "#3f231e"),
        line([(ax - 12, ay + 6), (ax + toe, ay - 2), (ax + toe + 19, ay + 2)], C["leather_dark"], 3),
        line([(ax - 4, ay + 6), (ax + toe, ay + 2), (ax + toe + 11, ay + 3)], col["boot_light"], 4),
    ]
    items.append(
        path(
            svg.poly([(ax - 20, ay - 20), (ax + 19, ay - 21), (ax + 19, ay - 13), (ax - 21, ay - 11)]),
            C["leather_dark"],
            INK,
            1.2,
        )
    )
    items.append(ellipse(ax - 11, ay - 16, 5, 4, "none", C["brass"], 2.5))
    for k in range(3):
        dx = toe * (0.45 + 0.17 * k)
        items.append(line([(ax + dx - 6, ay - 16 + k * 5), (ax + dx + 6, ay - 17 + k * 5)], "#da9651", 2.2))
    items += [
        line([(ax - 18, ay - 26), (ax + 18, ay - 26)], col["boot_light"], 6),
        line([(ax - 16, ay - 21), (ax + 18, ay - 21)], INK, 2),
    ]
    part(
        f"{side}-foot",
        f"Boot - {side}",
        f"{side}_foot",
        f"{side}_foot",
        34 - depth,
        outlined(boot, col["boot"], items, f"clip-front-{side}-boot"),
    )


def arm_parts(side, joints, back):
    sh, el, wr = joints[f"{side}_shoulder"], joints[f"{side}_elbow"], joints[f"{side}_wrist"]
    s = 1.0 if side == "near" else -1.0
    depth = 65 if back else 0
    upper = capsule(sh, el, 21.5, 16.5)
    # Draw the cuff perpendicular to the sleeve.
    dx, dy = el[0] - sh[0], el[1] - sh[1]
    length = (dx * dx + dy * dy) ** 0.5

    def sleeve(u, v):
        return el[0] + (u * dy - v * dx) / length, el[1] - (u * dx + v * dy) / length

    items = [
        path(
            svg.poly([sleeve(-22, 64), sleeve(-6, 35), sleeve(-16, 22), sleeve(1, 12), sleeve(-22, 10)]),
            C["shirt_dark"],
        ),
        line([sleeve(9, 65), sleeve(13, 52), sleeve(10, 31)], C["shirt_light"], 4),
        path(svg.poly([sleeve(-21, 18), sleeve(21, 18), sleeve(21, 2), sleeve(-21, 2)]), "#ada7c6", INK, 2),
        line([sleeve(-12, 14), sleeve(10, 14)], "#dad4df", 3),
    ]
    part(
        f"{side}-arm-u",
        f"Upper Arm - {side}",
        f"{side}_arm_u",
        f"{side}_arm_u",
        72 - depth,
        outlined(upper, C["shirt"], items, f"clip-front-{side}-arm-u"),
    )
    fore = capsule(el, wr, 13.0, 10.5)
    items = [line([(el[0] + s * 5, el[1] + 4), (wr[0] + s * 4, wr[1] - 4)], C["skin_light"], 3.0)]
    part(
        f"{side}-arm-l",
        f"Forearm - {side}",
        f"{side}_arm_l",
        f"{side}_arm_l",
        70 - depth,
        outlined(fore, C["skin"], items, f"clip-front-{side}-arm-l"),
    )
    wx, wy = wr
    fist = smooth(
        [
            (wx - 11, wy - 4),
            (wx, wy - 8),
            (wx + 11, wy - 4),
            (wx + 12, wy + 10),
            (wx + 6, wy + 20),
            (wx - 6, wy + 20),
            (wx - 12, wy + 10),
        ]
    )
    knuckles = [
        line([(wx - 13, wy - 2), (wx + 13, wy - 2)], C["leather_dark"], 7),
        line([(wx - 9, wy + 1), (wx + 9, wy + 1)], C["leather_light"], 2),
        line([(wx - 8, wy + 14), (wx + 8, wy + 14)], C["skin_shadow"], 1.3),
        path(
            smooth([(wx - s * 12, wy + 2), (wx - s * 6, wy - 2), (wx - s * 4, wy + 10), (wx - s * 10, wy + 12)]),
            C["leather_light"],
            INK,
            1.2,
        ),
    ]
    for y in (4, 10):
        knuckles.append(line([(wx + s, wy + y), (wx + 9 * s, wy + y - 1)], C["leather_dark"], 1.8))
    part(
        f"{side}-hand-fist",
        f"Hand Fist - {side}",
        f"{side}_hand_fist",
        f"{side}_hand",
        76 - depth,
        outlined(fist, C["leather"], knuckles, f"clip-front-{side}-fist"),
        f' data-rig-opacity="hand.{side}.fist" data-rig-default="1"',
    )
    open_hand = smooth(
        [
            (wx - 10, wy - 4),
            (wx + 10, wy - 4),
            (wx + 12, wy + 14),
            (wx + 8, wy + 28),
            (wx - 8, wy + 28),
            (wx - 12, wy + 14),
        ]
    )
    fingers = [line([(wx + d, wy + 14), (wx + d, wy + 28)], C["leather_dark"], 2) for d in (-5, 0, 5)]
    fingers.append(line([(wx - 11, wy + 1), (wx + 11, wy + 1)], C["leather_dark"], 6))
    part(
        f"{side}-hand-open",
        f"Hand Open - {side}",
        f"{side}_hand_open",
        f"{side}_hand",
        76 - depth,
        outlined(open_hand, C["leather"], fingers, f"clip-front-{side}-open")
        + [
            path(
                smooth(
                    [(wx - s * 7, wy + 4), (wx - s * 19, wy + 15), (wx - s * 16, wy + 19), (wx - s * 6, wy + 13)]
                ),
                C["leather_light"],
                INK,
                2,
            )
        ],
        f' data-rig-opacity="hand.{side}.open"',
    )


def draw(quarter=False, reverse=False):
    svg.configure(dx=0, dy=0, ink=INK, ow=OW, colors=C)
    joints = dict(J)
    sign = -1 if reverse else 1
    for side, d in (("near", sign), ("far", -sign)):
        if quarter and d < 0:
            joints.update(
                {f"{side}_shoulder": (303, 306), f"{side}_elbow": (275, 359), f"{side}_wrist": (310, 393)}
            )
        elif quarter:
            joints.update(
                {f"{side}_shoulder": (376, 299), f"{side}_elbow": (393, 354), f"{side}_wrist": (403, 398)}
            )
        else:
            joints.update(
                {
                    f"{side}_shoulder": (340 + d * 44, 304),
                    f"{side}_elbow": (340 + d * 63, 359),
                    f"{side}_wrist": (340 + d * 56, 406),
                }
            )
    if quarter:
        joints.update(
            near_hip=(354, 403),
            far_hip=(320, 408),
            near_knee=(377, 477),
            far_knee=(311, 480),
            near_ankle=(383, 550),
            far_ankle=(307, 550),
        )
    for side in ("far", "near"):
        leg_parts(side, joints, quarter)
        arm_parts(side, joints, quarter and (side == "near") != reverse)
    hips_part(reverse, quarter)
    torso_parts(quarter, reverse)
    if quarter:
        quarter_head()
    else:
        head_part()
    face_parts(quarter)
    if quarter:
        wx, wy = joints["near_wrist"]
        part(
            "wrench",
            "Wrench",
            "wrench",
            "near_hand",
            74 if reverse else 9,
            wrench_body((wx, wy + 8), 55 if reverse else 18),
            ' data-rig-opacity="prop.wrench"',
        )
    part(
        "wrench-back",
        "Wrench - Stowed",
        "wrench_back",
        "pelvis",
        45,
        wrench_body((340 + sign * 42, 370), 166 if sign > 0 else 194, 0.92),
        ' data-rig-opacity="prop.wrench_back" data-rig-default="1"',
    )
    view = "quarter_left" if reverse else "quarter" if quarter else "front"
    return svg.document(
        size=(W, H),
        design=f"bob-{view}",
        layer_id=f"bob-{view}",
        label=f"Bob - {view}",
        comment=[],
        joints=svg.joints_layer(joints),
    )


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    (directory / "bob_front.svg").write_text(draw())
    (directory / "bob_quarter.svg").write_text(draw(True))
    (directory / "bob_quarter_left.svg").write_text(draw(True, True))
