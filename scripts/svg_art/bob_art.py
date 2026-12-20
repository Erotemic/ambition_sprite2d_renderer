#!/usr/bin/env python3
"""Draw Bob in profile and supply the shared field gear for his other views."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import svgkit as svg
from svgkit import capsule, clipped, ellipse, line, part, path, smooth

W, H = 720, 640
#: The figure is designed about x=256 on a ground at y=471, then shifted so
#: the drawing leaves room for a full overhead swing and a long forward reach.
DX, DY = 84.0, 98.0
INK = "#14110f"
OW = 1.95  # outline width (parts carry their own outlines)

C = dict(
    skin="#b66b40",
    skin_light="#e49859",
    skin_shadow="#803e28",
    hair="#2b201b",
    hair_mid="#4a362c",
    hair_light="#6f5142",
    beard="#312027",
    beard_dark="#251a15",
    shirt="#30477b",
    shirt_dark="#192744",
    shirt_light="#728dc0",
    vest="#b76a26",
    vest_dark="#713b21",
    vest_light="#ecaa46",
    pants="#534352",
    pants_dark="#292434",
    pants_light="#80616a",
    boot="#69371f",
    boot_light="#a75a2a",
    sole="#15100d",
    leather="#7a4a2a",
    leather_light="#a86c3c",
    leather_dark="#43281a",
    steel="#c3c9cf",
    steel_light="#eef2f5",
    steel_dark="#5d6670",
    brass="#d99c3e",
    brass_light="#f2c86e",
    glass="#64d6fa",
    glass_dark="#3a8a92",
    device="#ddd6bf",
    device_dark="#7b745f",
    screen="#41c4ac",
    led="#e0533f",
    eye_white="#f5efe6",
    iris="#3d2a1e",
    mouth="#4d1d1a",
    tongue="#c46a62",
    tooth="#f6efe0",
    stripe="#192744",
    tooth_ink="#14110f",
)
FAR = dict(skin="#924526", shirt="#293e6c", shirt_light="#7786ae", pants="#493b49", pants_light="#71545f",
           boot="#3a251b", boot_light="#5f4030")

J = dict(
    scarf_pin=(214,196),
    pelvis=(250.0, 302.0),
    neck=(258.0, 182.0),
    head_top=(266.0, 108.0),
    near_shoulder=(266.0, 196.0),
    near_elbow=(276.0, 258.0),
    near_wrist=(292.0, 308.0),
    far_shoulder=(246.0, 192.0),
    far_elbow=(238.0, 254.0),
    far_wrist=(252.0, 304.0),
    near_hip=(258.0, 304.0),
    near_knee=(272.0, 382.0),
    near_ankle=(266.0, 452.0),
    far_hip=(242.0, 300.0),
    far_knee=(246.0, 380.0),
    far_ankle=(226.0, 452.0),
)


def wide(points, k=1.16, cx=258.0):
    """Points widened about x=cx: Bob's trunk is drawn narrow, then broadened."""
    return [(cx + (q[0] - cx) * k,) + tuple(q[1:]) for q in points]


def ws(points, **kw):
    return smooth(wide(points), **kw)


def wl(points, stroke, sw):
    return line(wide(points), stroke, sw)


def outlined(sil, fill, items=(), cid=None, width=None):
    """A filled shape, its shading clipped inside, then its outline."""
    body = [path(sil, fill)]
    if items:
        body = clipped(cid, sil, [path(sil, fill)] + list(items))
    return body + [path(sil, "none", INK, width or 2 * OW)]


# ---- head ----------------------------------------------------------------------
SKULL = [
    (232, 150),
    (231, 128),
    (238, 110),
    (252, 99),
    (272, 97),
    (288, 104),
    (297, 117),
    (300, 128, True),
    (314, 141, True),
    (301, 147),
    (303, 156),
    (300, 170),
    (286, 178),
    (268, 178),
    (252, 170),
    (240, 162),
]


#: The head is drawn 12% larger than its first sketch, about the neck.
HEAD_XF = (258.0, 182.0, 1.12)


def goggles(x, y, w):
    return [
        ellipse(x, y, w + 3, 11, C["brass"], INK, 3, -8),
        ellipse(x, y, w, 8, "#3192bd", INK, 2, -8),
        ellipse(x - 1, y - 2, w * 0.82, 5, C["glass"], rot=-8),
        line([(x - w * 0.6, y + 1), (x - w * 0.22, y - 5)], "#fffbea", 3),
    ]


def scarf(x, y, drift):
    def fold(h):
        return [(x - 46, y + h - 6), (x - 23, y + h), (x + drift, y + h + 10), (x + 43, y + h - 4)]

    edge = smooth(
        [
            (x - 47, y + 6),
            (x - 41, y - 14),
            (x - 13, y - 20),
            (x + 39, y - 14),
            (x + 45, y + 6),
            (x + drift, y + 32),
            (x - 22, y + 19),
            (x - 50, y + 13, True),
        ]
    )
    return outlined(
        edge,
        "#ffe2a4",
        [
            line(fold(17), "#bb713c", 8),
            line(fold(10), "#314775", 10),
            line(fold(1), "#fff9db", 4),
            *[
                line([(a, b - 3), (a + 4, b + 3), (a + 10, b - 1)], "#ffe9b0", 2.5)
                for a, b in [(x - 43, y + 7), (x - 29, y + 10), (x - 15, y + 14)]
            ],
        ],
        "clip-scarf",
    )


def scarf_end(x, y):
    def edge(points):
        return [(x + a, y + b) for a, b in points]

    cloth = smooth(edge([(0, -6), (-28, 24), (-41, 79), (-66, 128), (-34, 136), (-13, 94), (-4, 54), (12, 15)]))
    body = outlined(
        cloth,
        "#f7da9b",
        [
            line(edge([(5, 10), (-12, 44), (-25, 94), (-48, 140)]), "#b66d38", 9),
            line(edge([(-15, 12), (-32, 55), (-42, 98), (-61, 132)]), "#fff6d1", 6),
            line(edge([(-61, 103), (-24, 118)]), "#334679", 17),
            line(edge([(-57, 102), (-47, 103), (-44, 112), (-33, 108), (-30, 116)]), "#ffe2a4", 3),
            line(edge([(-65, 115), (-28, 130)]), "#70402a", 3),
        ],
        "clip-tail",
    )
    for i in range(5):
        a, b = x - 62 + 7 * i, y + 127 + 2 * i
        body += [line([(a, b), (a - 5, b + 10)], INK, 5), line([(a, b), (a - 5, b + 10)], "#ffdfaa", 2.8)]
    part("scarf-end", "Scarf end", "scarf_end", "scarf", 18, body)


def trouser_leg(hip, knee, ankle, col):
    x, y = knee
    a, b = hip
    thigh = smooth(
        [
            (a - 23, b - 6),
            (a, b - 15),
            (a + 25, b - 7),
            (a + 24, b + 35),
            (x + 22, y - 8),
            (x + 18, y + 13),
            (x - 4, y + 16),
            (x - 23, y + 6),
            (x - 17, y - 6, True),
            (a - 26, b + 45),
        ]
    )
    upper = [
        path(
            svg.poly([(a - 25, b), (a + 24, b), (a + 15, b + 25), (a - 11, b + 44), (x - 16, y - 7), (x - 29, y)]),
            col["pants_dark"],
        ),
        path(svg.poly([(a + 14, b + 19), (a + 22, b + 16), (x + 20, y - 10), (x + 6, y - 21)]), col["pants_light"]),
        path(
            svg.poly([(x - 19, y - 8), (x + 10, y + 1), (x - 15, y - 2), (x + 4, y + 10), (x - 25, y + 6)]),
            col["pants_dark"],
        ),
        line([(x + 3, y - 8), (x + 15, y - 2)], col["pants_light"], 3),
    ]
    a, b = ankle
    shin = smooth(
        [
            (x - 17, y - 7),
            (x + 18, y - 7),
            (a + 18, b - 36),
            (a + 22, b - 27),
            (a + 14, b - 18),
            (a + 12, b + 2),
            (a - 14, b + 2),
            (a - 17, b - 25),
            (a - 22, b - 31),
            (x - 19, y + 23),
        ]
    )
    lower = [
        path(
            svg.poly([(x - 24, y), (x + 3, y), (a - 9, b - 42), (a + 10, b - 28), (a - 24, b - 20)]),
            col["pants_dark"],
        ),
        path(svg.poly([(x + 11, y + 2), (x + 15, y + 9), (a + 13, b - 40), (a, b - 35)]), col["pants_light"]),
        line([(a - 16, b - 36), (a - 5, b - 31), (a + 13, b - 38)], col["pants_dark"], 3),
    ]
    return thigh, upper, shin, lower


def curls(x, y):
    locks = []
    for dx, dy, k in [(8, 41, 0.81), (-3, 24, 1.09), (1, 4, 0.91), (16, -11, 1.02), (34, -18, 0.62)]:

        def lock(points):
            return [(x + dx + a * k, y + dy + b * k, *rest) for a, b, *rest in points]

        locks += [
            path(
                smooth(
                    lock(
                        [(15, 2), (3, 9), (-10, 7), (-13, 0, True), (-15, 12), (-7, 19), (2, 20), (14, 14), (20, 9)]
                    )
                ),
                C["hair"],
                INK,
                2.6,
            ),
            line(lock([(-9, 12), (0, 14), (11, 9)]), C["hair_mid"], 3.8),
        ]
    return locks


def beard_tips(x, y):
    tips = []
    for dx, dy in [(-21, -11), (-11, -4), (0, 0), (11, -2)]:
        a, b = x + dx, y + dy
        tips += [
            path(
                smooth([(a - 10, b - 12), (a - 5, b - 1), (a + 5, b + 5, True), (a + 9, b - 12)], closed=False),
                C["beard"],
                INK,
                2,
            ),
            line([(a - 6, b - 11), (a - 2, b - 5)], C["hair_mid"], 3),
        ]
    return tips


def notebook(x, y):
    return [
        path(svg.poly([(x - 15, y - 39), (x + 12, y - 44), (x + 19, y + 5), (x - 8, y + 7)]), "#7f3324", INK, 3),
        line([(x - 12, y - 36), (x + 10, y - 40)], "#ffeac5", 4),
        line([(x - 9, y - 29), (x - 4, y + 1)], C["brass"], 3),
        ellipse(x + 3, y - 20, 6, 6, "none", C["brass_light"], 2.5),
    ]


def pack(x, y):
    bag = smooth([(x - 20, y + 6), (x + 19, y), (x + 24, y + 72), (x - 17, y + 81)])
    body = outlined(
        bag,
        C["leather"],
        [
            line([(x - 15, y + 13), (x - 12, y + 72)], C["leather_light"], 6),
            line([(x - 19, y + 36), (x + 20, y + 31)], INK, 3),
            path(
                svg.poly([(x - 11, y + 30), (x + 1, y + 29), (x + 2, y + 43), (x - 10, y + 44)]), C["brass"], INK, 2
            ),
        ],
        "clip-pack",
    )
    body += [
        ellipse(x, y, 22, 20, "#d18d4d", INK, 3),
        ellipse(x - 4, y, 16, 19, "#ffe0a3", INK, 2),
        line(
            [(x - 13, y + 10), (x - 14, y - 4), (x - 5, y - 11), (x + 4, y - 4), (x, y + 4), (x - 6, y)],
            "#a95a2b",
            3,
        ),
    ]
    plans = []
    for dx, hue in [(-11, "#70bdda"), (2, "#ffe6b6")]:
        a = x + dx
        plans += [
            path(svg.poly([(a - 17, y - 38), (a - 5, y - 42), (a + 11, y), (a - 3, y + 3)]), hue, INK, 2.5),
            ellipse(a - 11, y - 40, 6, 3, "#84513b", INK, 2, -15),
            line([(a - 11, y - 23), (a + 1, y - 27)], C["leather_light"], 5),
        ]
    body = plans + body
    part("pack", "Field pack", "pack", "torso", 17, body)


def cargo(x, y):
    return [
        path(svg.poly([(x - 14, y), (x + 13, y - 2), (x + 12, y + 24), (x - 12, y + 26)]), "#715765", INK, 2),
        path(
            svg.poly([(x - 15, y - 3), (x + 14, y - 5), (x + 14, y + 4), (x, y + 10), (x - 15, y + 6)]),
            "#93717a",
            INK,
            2,
        ),
        ellipse(x, y + 5, 2, 2, C["brass_light"]),
    ]


def compass(x, y):
    return [
        line([(x, y - 17), (x, y)], C["brass"], 4),
        ellipse(x, y, 12, 13, C["brass"], INK, 3),
        ellipse(x, y, 9, 10, "#fff4ce", INK, 1.5),
        path(svg.poly([(x - 3, y), (x + 5, y - 9), (x + 3, y + 2), (x - 5, y + 8)]), "#b33427", INK, 1),
    ]


def head_part():
    svg.transform(HEAD_XF)
    sil = smooth(SKULL)
    items = [
        # cheek light and the shadow under the jaw
        path(smooth([(276, 132), (294, 130), (300, 146), (284, 150)]), C["skin_light"]),
        path(smooth([(250, 160), (290, 168), (300, 186), (240, 186)]), C["skin_shadow"]),
        # beard: sideburn, jaw and chin, a mustache over the mouth
        path(smooth([(262, 130, True), (270, 136), (276, 150), (286, 154), (298, 150), (304, 156), (302, 170),
                     (290, 180), (266, 180), (252, 170), (256, 146)]), C["beard"]),
        path(smooth([(284, 151), (296, 148), (304, 152), (300, 156), (288, 156)]), C["beard_dark"]),
        line([(262, 158), (270, 168), (284, 172)], C["beard_dark"], 1.6),
        line([(276, 160), (286, 166)], C["beard_dark"], 1.4),
        # nose shading and nostril
        line([(300, 129), (309, 141), (302, 145)], C["skin_shadow"], 1.6),
        ellipse(301, 143, 2.0, 1.2, C["skin_shadow"]),
        # ear
        ellipse(258, 140, 6.5, 9.0, C["skin"], INK, 1.6),
        line([(257, 135), (260, 141), (257, 146)], C["skin_shadow"], 1.6),
    ]
    body = clipped("clip-head", sil, [path(sil, C["skin"])] + items)
    # hair: tousled crown and a longish back, over the skull outline
    hair = smooth([(230, 146), (227, 128), (231, 112), (240, 100), (252, 92, True), (262, 96), (272, 88, True),
                   (280, 95), (292, 92, True), (296, 102), (300, 112, True), (288, 112), (274, 110), (260, 115),
                   (252, 124), (248, 136), (246, 150, True), (238, 156)])
    body += [path(sil, "none", INK, 2 * OW), path(hair, C["hair"], INK, 2 * OW)]
    for pts in ([(236, 112), (248, 104), (262, 102)], [(232, 132), (238, 120), (250, 112)], [(276, 96), (288, 100)]):
        body.append(line(pts, C["hair_light"], 1.8))
    # brow
    body.append(path(smooth([(279, 122, True), (288, 115), (301, 119, True), (291, 124)]), C["hair"], INK, 1.0))
    body.append(path(smooth([(250,103),(223,113),(215,131,True),(225,128,True),(219,151),
                              (208,152,True),(228,164),(248,151),(248,122)]), C["hair"],INK,3))
    body.append(line([(221,148),(232,136),(235,124)],C["hair_light"],3))
    body += curls(227,101) + beard_tips(282,176)
    body.append(line([(228,128),(251,109),(290,104)],INK,11))
    body.append(line([(228,128),(251,109),(290,104)],C["leather_light"],6))
    body += goggles(289,104,13)
    svg.transform(None)
    part("head", "Head", "head", "head", 60, body)


EYE = (290.0, 132.0)


def face_parts():
    svg.transform(HEAD_XF)
    x, y = EYE
    white = path(smooth([(x - 8, y), (x - 1, y - 5), (x + 5, y - 3), (x + 7, y + 1), (x + 1, y + 4), (x - 5, y + 3)]),
                 C["eye_white"], INK, 1.2)
    open_ = [white, ellipse(x + 2.2, y - 0.2, 3.4, 4.0, INK), ellipse(x + 1.5, y - 1.2, 0.8, 0.8, "#ffffff")]
    angry = [white, ellipse(x + 2.2, y + 0.4, 2.6, 2.6, C["iris"]),
             path(smooth([(x - 8, y - 7, True), (x + 8, y - 1, True), (x + 8, y - 6, True)]), C["hair"], INK, 1.0)]
    shut = [line([(x - 6, y + 0.5), (x, y + 2.6), (x + 6, y)], INK, 1.8)]
    dead = [line([(x - 4, y - 3), (x + 4, y + 3)], INK, 2.0), line([(x - 4, y + 3), (x + 4, y - 3)], INK, 2.0)]
    dizzy = [path(smooth([(x - 5, y), (x, y - 4), (x + 5, y), (x, y + 3.5), (x - 2, y), (x, y - 1.5), (x + 1.5, y)],
                         closed=False), "none", INK, 1.4)]
    part("eye-open", "Eye - Open", "eye_open", "head", 62, open_, ' data-rig-opacity="eye.open" data-rig-default="1"')
    part("eye-angry", "Eye - Angry", "eye_angry", "head", 62, angry, ' data-rig-opacity="eye.angry"')
    part("eye-shut", "Eye - Shut", "eye_shut", "head", 62, shut, ' data-rig-opacity="eye.shut"')
    part("eye-dead", "Eye - Dead", "eye_dead", "head", 62, dead, ' data-rig-opacity="eye.dead"')
    part("eye-dizzy", "Eye - Dizzy", "eye_dizzy", "head", 62, dizzy, ' data-rig-opacity="eye.dizzy"')
    mx, my = 297.0, 160.0
    closed = [line([(mx - 7, my), (mx, my + 1), (mx + 5, my - 1)], "#e89c68", 2.2)]
    smile = [line([(mx - 7, my - 1), (mx - 1, my + 2.5), (mx + 5, my - 1.5)], "#efb686", 2.5)]
    open_m = [path(smooth([(mx - 8, my - 2), (mx + 6, my - 3), (mx + 4, my + 7), (mx - 4, my + 8)]), C["mouth"], INK, 1.4),
              path(smooth([(mx - 6, my - 1.5), (mx + 5, my - 2.5), (mx + 4, my + 0.5), (mx - 5, my + 1)]), C["tooth"]),
              path(smooth([(mx - 3, my + 6), (mx + 3, my + 5), (mx + 1, my + 7.5)]), C["tongue"])]
    grit = [path(smooth([(mx - 8, my - 2, True), (mx + 6, my - 3, True), (mx + 5, my + 3, True), (mx - 7, my + 3, True)]),
                 C["tooth"], INK, 1.4),
            line([(mx - 7, my + 0.3), (mx + 5.5, my)], INK, 1.0),
            line([(mx - 3, my - 2.4), (mx - 3, my + 3)], INK, 0.9), line([(mx + 1, my - 2.7), (mx + 1, my + 3)], INK, 0.9)]
    part("mouth-closed", "Mouth - Closed", "mouth_closed", "head", 63, closed,
         ' data-rig-opacity="mouth.closed" data-rig-default="1"')
    part("mouth-smile", "Mouth - Smile", "mouth_smile", "head", 63, smile, ' data-rig-opacity="mouth.smile"')
    part("mouth-open", "Mouth - Open", "mouth_open", "head", 63, open_m, ' data-rig-opacity="mouth.open"')
    part("mouth-grit", "Mouth - Grit", "mouth_grit", "head", 63, grit, ' data-rig-opacity="mouth.grit"')
    svg.transform(None)


# ---- torso, satchel, hips ------------------------------------------------------
TORSO = [(236, 194), (250, 184), (268, 184), (282, 194), (292, 214), (294, 246), (290, 276), (284, 304),
         (228, 304), (222, 274), (224, 236), (228, 208)]


def torso_parts():
    sil = ws(TORSO)
    vest_front = ws([(266, 196), (284, 200), (292, 218), (294, 248), (290, 278), (284, 304), (264, 304),
                    (270, 262), (272, 226)])
    vest_back = ws([(236, 196), (252, 192), (256, 230), (252, 270), (250, 304), (226, 304), (222, 270),
                   (224, 232), (228, 208)])
    items = [
        path(ws([(276, 196), (292, 212), (294, 250), (286, 250), (282, 214)]), C["shirt_light"]),
        path(vest_back, C["vest"], INK, 1.6),
        path(vest_front, C["vest"], INK, 1.6),
        # shading on the vest and the hi-vis band round it
        path(ws([(224, 236), (234, 238), (236, 300), (224, 300)]), C["vest_dark"]),
        path(ws([(282, 220), (292, 222), (292, 276), (284, 296)]), C["vest_light"]),
        # pocket flaps and a pen
        path(ws([(274, 274, True), (288, 272, True), (288, 282, True), (274, 284, True)]), C["vest_dark"], INK, 1.2),
        wl([(278, 268), (279, 280)], C["steel"], 2.2),
        path(ws([(276, 214, True), (288, 214, True), (288, 224, True), (276, 224, True)]), C["vest_dark"], INK, 1.2),
        # shirt collar at the neck
        path(ws([(252, 186, True), (266, 192), (272, 206, True), (262, 200), (254, 196)]), C["shirt_light"], INK, 1.2),
    ]
    body = [path(ws([(248, 168), (266, 170), (270, 196), (246, 196)]), C["skin"], INK, 2 * OW)]  # neck
    body += outlined(sil, C["shirt"], items, "clip-torso")
    # satchel strap across the chest, shoulder to back hip, and its buckle
    body.append(wl([(268, 190), (256, 230), (236, 276), (226, 290)], C["leather_dark"], 11.0))
    body.append(wl([(268, 190), (256, 230), (236, 276), (226, 290)], C["leather"], 7.0))
    body.append(path(ws([(252, 236, True), (262, 238, True), (259, 247, True), (249, 245, True)]), "none",
                     C["brass"], 2.2))
    body += scarf(257,194,24)
    pack(204,205)
    scarf_end(*J["scarf_pin"])
    part("torso", "Torso", "torso", "torso", 50, body)
    # the satchel itself rides on Bob's back hip
    bag = ws([(198, 262), (212, 254), (236, 256), (240, 270), (238, 304), (226, 312), (202, 310), (194, 296)])
    flap = ws([(198, 262), (212, 254), (236, 256), (240, 270), (236, 284), (200, 282)])
    satchel = outlined(bag, C["leather"]) + [path(flap, C["leather_light"], INK, 1.8),
                                             path(ws([(216, 280, True), (222, 280, True), (222, 290, True),
                                                      (216, 290, True)]), C["brass"], INK, 1.2),
                                             wl([(204, 298), (232, 298)], C["leather_dark"], 1.4)]
    satchel = notebook(211,261) + satchel
    part("satchel", "Satchel", "satchel", "torso", 46, satchel)


def hips_part():
    sil = ws([(226, 292, True), (286, 292, True), (290, 312), (284, 330), (230, 332), (224, 314)])
    items = [path(ws([(222, 290, True), (292, 290, True), (292, 302, True), (222, 302, True)]), C["leather_dark"]),
             path(ws([(274, 291, True), (286, 291, True), (286, 302, True), (274, 302, True)]), "none", C["brass"], 2.2)]
    body = outlined(sil, C["pants"], items, "clip-hips")
    body += compass(278,321)
    part("hips", "Hips", "hips", "pelvis", 48, body)


# ---- legs ------------------------------------------------------------------------
def leg_parts(side):
    near = side == "near"
    col = C if near else {**C, **FAR}
    zb = 30 if near else 20
    hip, knee, ankle = J[f"{side}_hip"], J[f"{side}_knee"], J[f"{side}_ankle"]
    thigh, items, shin, lower = trouser_leg(hip, knee, ankle, col)
    items += cargo(hip[0] + 4, hip[1] + 36)
    part(
        f"{side}-leg-u",
        f"Thigh - {side}",
        f"{side}_leg_u",
        f"{side}_leg_u",
        zb + 2,
        outlined(thigh, col["pants"], items, f"clip-{side}-thigh"),
    )
    part(
        f"{side}-leg-l",
        f"Shin - {side}",
        f"{side}_leg_l",
        f"{side}_leg_l",
        zb + 1,
        outlined(shin, col["pants"], lower, f"clip-{side}-shin"),
    )
    ax, ay = ankle
    # Work boots laced up over the trouser hems: drawn above the shin.
    boot = smooth(
        [
            (ax - 19, ay - 32),
            (ax + 17, ay - 32),
            (ax + 17, ay - 6),
            (ax + 35, ay - 3),
            (ax + 44, ay + 9),
            (ax + 44, ay + 18, True),
            (ax - 18, ay + 18, True),
            (ax - 19, ay + 2),
        ]
    )
    items = [
        path(
            smooth(
                [
                    (ax - 20, ay + 11, True),
                    (ax + 44, ay + 11, True),
                    (ax + 44, ay + 20, True),
                    (ax - 20, ay + 20, True),
                ]
            ),
            C["sole"],
        ),
        path(
            smooth(
                [
                    (ax - 19, ay - 28, True),
                    (ax + 15, ay - 30, True),
                    (ax + 15, ay - 21, True),
                    (ax - 19, ay - 19, True),
                ]
            ),
            col["boot_light"],
            INK,
            1.4,
        ),
        line([(ax + 18, ay - 2), (ax + 34, ay + 4)], col["boot_light"], 2.0),
    ]
    items.append(
        path(
            smooth([(ax + 14, ay + 2), (ax + 24, ay - 1), (ax + 41, ay + 7), (ax + 21, ay + 7)]), col["boot_light"]
        )
    )
    items += [
        line([(ax - 17, ay - 16), (ax + 13, ay - 18)], C["leather_light"], 7),
        ellipse(ax - 6, ay - 17, 5, 4, "none", C["brass"], 2.5),
    ]
    for k in range(3):
        items.append(line([(ax + 2 + k * 4, ay - 14 + k * 4), (ax + 10 + k * 4, ay - 12 + k * 4)], C["sole"], 1.4))
    part(
        f"{side}-foot",
        f"Boot - {side}",
        f"{side}_foot",
        f"{side}_foot",
        zb + 3,
        outlined(boot, col["boot"], items, f"clip-{side}-boot"),
    )


# ---- arms and hands ---------------------------------------------------------------
def arm_parts(side):
    near = side == "near"
    col = C if near else {**C, **FAR}
    zb = 80 if near else 10
    sh, el, wr = J[f"{side}_shoulder"], J[f"{side}_elbow"], J[f"{side}_wrist"]
    upper = capsule(sh, el, 21.5, 16.5)
    ux, uy = el[0] - sh[0], el[1] - sh[1]
    d = math.hypot(ux, uy)
    nx, ny = -uy / d, ux / d
    cuff_a = (el[0] - ux / d * 14, el[1] - uy / d * 14)
    items = [
        line([(sh[0] + nx * 7, sh[1] + ny * 7), (el[0] + nx * 6, el[1] + ny * 6)], col["shirt_light"], 4.0),
        # the rolled sleeve: a band of turned-back cloth above the elbow
        path(
            smooth(
                [
                    (cuff_a[0] + nx * 16, cuff_a[1] + ny * 16, True),
                    (el[0] + nx * 16, el[1] + ny * 16, True),
                    (el[0] - nx * 16, el[1] - ny * 16, True),
                    (cuff_a[0] - nx * 16, cuff_a[1] - ny * 16, True),
                ]
            ),
            "#a4a4c7",
        ),
        line(
            [(cuff_a[0] + nx * 16, cuff_a[1] + ny * 16), (cuff_a[0] - nx * 16, cuff_a[1] - ny * 16)],
            C["stripe"],
            1.6,
        ),
    ]
    items += [
        path(
            svg.poly(
                [
                    (sh[0] - 22, sh[1] - 2),
                    (sh[0] - 6, sh[1] + 26),
                    (el[0] - 10, el[1] - 17),
                    (el[0] - 26, el[1] - 17),
                ]
            ),
            C["shirt_dark"],
        ),
        line([(sh[0] + 8, sh[1] + 4), (el[0] + 7, el[1] - 24)], C["shirt_light"], 3),
    ]
    part(
        f"{side}-arm-u",
        f"Upper Arm - {side}",
        f"{side}_arm_u",
        f"{side}_arm_u",
        zb,
        outlined(upper, col["shirt"], items, f"clip-{side}-arm-u"),
    )
    fore = capsule(el, wr, 14.0, 11.0)
    items = [line([(el[0] + 5, el[1] + 2), (wr[0] + 4, wr[1] - 2)], C["leather_light"], 3.0)]
    part(
        f"{side}-arm-l",
        f"Forearm - {side}",
        f"{side}_arm_l",
        f"{side}_arm_l",
        zb - 2,
        outlined(fore, col["skin"], items, f"clip-{side}-arm-l"),
    )
    wx, wy = wr
    # Hands are drawn pointing +x from the wrist (the hand bone's rest angle).
    fist = smooth(
        [
            (wx - 6, wy - 10),
            (wx + 10, wy - 12),
            (wx + 20, wy - 7),
            (wx + 22, wy + 4),
            (wx + 16, wy + 11),
            (wx + 2, wy + 12),
            (wx - 6, wy + 8),
        ]
    )
    fist_items = [
        line([(wx + 10, wy - 11), (wx + 12, wy + 10)], INK, 1.4),
        line([(wx + 15, wy - 9), (wx + 17, wy + 9)], C["skin_shadow"], 1.2),
        path(
            smooth([(wx - 2, wy - 12), (wx + 12, wy - 16), (wx + 16, wy - 10), (wx + 4, wy - 6)]),
            C["leather_light"],
            INK,
            1.4,
        ),
    ]
    open_hand = smooth(
        [
            (wx - 6, wy - 9),
            (wx + 14, wy - 10),
            (wx + 30, wy - 8),
            (wx + 32, wy - 3),
            (wx + 30, wy + 2),
            (wx + 16, wy + 6),
            (wx + 2, wy + 10),
            (wx - 6, wy + 7),
        ]
    )
    open_items = [
        line([(wx + 16, wy - 4), (wx + 30, wy - 4)], C["skin_shadow"], 1.2),
        line([(wx + 14, wy + 1), (wx + 28, wy + 0)], C["skin_shadow"], 1.2),
        path(
            smooth([(wx + 2, wy - 8), (wx + 16, wy - 18), (wx + 20, wy - 14), (wx + 8, wy - 4)]),
            col["skin"],
            INK,
            1.4,
        ),
    ]
    grip = "near" if near else "far"
    part(
        f"{side}-hand-fist",
        f"Hand Fist - {side}",
        f"{side}_hand_fist",
        f"{side}_hand",
        zb + 4,
        outlined(fist, C["leather"], fist_items, f"clip-{side}-fist"),
        f' data-rig-opacity="hand.{grip}.fist" data-rig-default="1"',
    )
    part(
        f"{side}-hand-open",
        f"Hand Open - {side}",
        f"{side}_hand_open",
        f"{side}_hand",
        zb + 4,
        outlined(open_hand, C["leather"], open_items, f"clip-{side}-open"),
        f' data-rig-opacity="hand.{grip}.open"',
    )


def wrench_body(grip, angle=0.0, k=1.22):
    """The big adjustable wrench drawn about its grip: the handle runs up -y
    from the grip, the open jaw at the top; scaled by ``k`` and turned by
    ``angle`` degrees about the grip."""
    gx, gy = grip
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    def m(pts):
        return [(gx + k * (q[0] * ca - q[1] * sa), gy + k * (q[0] * sa + q[1] * ca)) + tuple(q[2:]) for q in pts]

    def ms(pts):
        return smooth(m(pts))

    def ml(pts, stroke, sw):
        return line(m(pts), stroke, sw)

    handle = ms([(-6, 26, True), (6, 26, True), (6, -74, True), (-6, -74, True)])
    head = ms([(-16, -70), (-18, -90), (-10, -104, True), (-4, -104, True), (-4, -92, True), (8, -92, True),
               (8, -106, True), (16, -102), (18, -86), (14, -70)])
    return [path(handle, C["steel"], INK, 2 * OW),
            ml([(-2, 22), (-2, -70)], C["steel_light"], 2.0),
            ml([(3, -10), (3, -60)], C["steel_dark"], 1.2),
            path(ms([(-7, 4, True), (7, 4, True), (7, 28, True), (-7, 28, True)]), C["leather_dark"], INK, 1.4),
            path(head, C["steel"], INK, 2 * OW),
            ml([(-12, -74), (-13, -88)], C["steel_light"], 2.0),
            # the adjusting worm screw
            path(ms([(-8, -78, True), (8, -78, True), (8, -70, True), (-8, -70, True)]), C["brass"], INK, 1.2),
            ml([(-4, -78), (-4, -70)], C["brass_light"], 1.0),
            ml([(1, -78), (1, -70)], C["brass_light"], 1.0)]


def wrench_part():
    """The wrench gripped in the near fist (its handle up the hand's local
    -y, so a hand pitched 90 degrees holds it level and forward), and the
    same wrench stowed in its strap across Bob's back when his hands are busy:
    the rig shows one or the other (``prop.wrench`` / ``prop.wrench_back``)."""
    wx, wy = J["near_wrist"]
    part("wrench", "Wrench", "wrench", "near_hand", 82, wrench_body((wx + 9, wy)),
         ' data-rig-opacity="prop.wrench" data-rig-default="1"')
    part("wrench-back", "Wrench - Stowed", "wrench_back", "torso", 44, wrench_body((209, 266), 187.0, 0.92),
         ' data-rig-opacity="prop.wrench_back"')


def analyzer_part():
    """The lock / cipher analyzer, held up in the far hand when Bob receives."""
    wx, wy = J["far_wrist"]
    box = smooth([(wx + 4, wy - 26, True), (wx + 36, wy - 26, True), (wx + 36, wy + 6, True), (wx + 4, wy + 6, True)])
    body = [path(box, C["device"], INK, 2 * OW),
            path(smooth([(wx + 9, wy - 21, True), (wx + 31, wy - 21, True), (wx + 31, wy - 8, True), (wx + 9, wy - 8, True)]),
                 C["screen"], INK, 1.2),
            line([(wx + 12, wy - 14), (wx + 17, wy - 11), (wx + 27, wy - 18)], "#e8fff7", 1.6),
            ellipse(wx + 12, wy - 1, 2.4, 2.4, C["led"]), ellipse(wx + 20, wy - 1, 2.4, 2.4, C["device_dark"]),
            ellipse(wx + 28, wy - 1, 2.4, 2.4, C["device_dark"]),
            line([(wx + 36, wy - 18), (wx + 46, wy - 30)], C["steel_dark"], 2.4)]
    part("analyzer", "Analyzer", "analyzer", "far_hand", 16, body, ' data-rig-opacity="prop.analyzer"')


def draw() -> str:
    svg.configure(dx=DX, dy=DY, ink=INK, ow=OW, colors=C)
    arm_parts("far")
    analyzer_part()
    leg_parts("far")
    leg_parts("near")
    torso_parts()
    hips_part()
    head_part()
    face_parts()
    wrench_part()
    arm_parts("near")
    return svg.document(
        size=(W, H),
        design="bob-fighter-side-v2",
        layer_id="bob-side",
        label="Bob - Side Right",
        comment=[
            "  <!-- Bob, the cryptography crew's hardware engineer, as a fighter: side view,",
            "       facing right, about 375 units tall on a 720x640 drawing whose ground is",
            "       y=569. Each part is a layer with a data-rig-part name; the rig in",
            "       targets/characters/rigged/bob/ turns these parts about their joints.",
            "       Swap sets sit on top of each other and the rig shows one of each at a",
            "       time (data-rig-opacity): the hands' fist/open, the eyes, the mouth, and",
            "       the props (the wrench in the near fist, the analyzer in the far hand).",
            "       The hidden Rig Joints layer marks every joint the skeleton is built on. -->",
        ],
        joints=svg.joints_layer(J, {"head_top": HEAD_XF}),
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    Path(sys.argv[1]).write_text(draw())
