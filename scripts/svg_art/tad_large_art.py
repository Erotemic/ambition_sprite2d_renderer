#!/usr/bin/env python3
"""How Tad Large's SVG was first drawn (reference, not authority).

``data/characters/tad_large/tad_large.svg`` owns the art and may have been
edited since; this script reproduces the drawing as it was first committed.

    uv run python scripts/svg_art/tad_large_art.py OUT.svg

Tad Large is Dr. Tad Small's giant robot, and it is the ROBOT MODE of the
machine whose beast mode is the Mockingbird (``mockingbird_boss_v2_art``). It
has the Mockingbird's palette and its machinery, and each piece of the bird
has a place in the robot, so that a later transformation can move it there:

=====================  ==============================================
In the Mockingbird     In Tad Large
=====================  ==============================================
the engine-heart, ribs the chest: the same heart behind the same ribs
the hull               the back and the yoke, with a high collar
the steel neck         the waist
the hood of the skull  the near pauldron, closed: no eye and no fangs
the two back spines    the two horns of hair
the lower jaw          the goatee, on a hinge
the swept wings        the tails of the laboratory coat
the thruster           split along its length: two legs, a bell a foot
the rotors             folded away: the robot does not show them
one claw               the far hand; the near one is a fist round it
=====================  ==============================================

The rest is Tad: he built it as a portrait of himself. The robot shows no
fangs and no face of the bird.

Drawn facing right, turned a little to the camera. The ground is at y 800.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import svgkit as svg
from mockingbird_boss_v2_art import C, FAR, INK, LW, OW, col, cylinder, rivets, shaded
from svgkit import clipped, ellipse, ink, line, part, path, poly, smooth

W, H = 1000, 900
DX, DY = 180.0, 60.0
GROUND = 800.0

J = dict(
    body=(368.0, 482.0),
    chest=(368.0, 436.0),
    neck=(392.0, 206.0),
    head_top=(396.0, 70.0),
    jaw=(424.0, 166.0),
    jaw_tip=(446.0, 236.0),
    near_shoulder=(284.0, 270.0),
    near_elbow=(238.0, 396.0),
    near_wrist=(282.0, 502.0),
    near_tip=(296.0, 572.0),
    far_shoulder=(486.0, 262.0),
    far_elbow=(552.0, 372.0),
    far_wrist=(580.0, 470.0),
    far_tip=(590.0, 536.0),
    near_tail=(300.0, 470.0),
    near_tail_tip=(196.0, 660.0),
    far_tail=(428.0, 470.0),
    far_tail_tip=(486.0, 640.0),
    near_hip=(322.0, 516.0),
    near_knee=(316.0, 606.0),
    near_ankle=(312.0, 712.0),
    far_hip=(420.0, 512.0),
    far_knee=(434.0, 600.0),
    far_ankle=(436.0, 700.0),
)

#: Half the width of a leg at the hip, the ankle, the mouth of the bell.
LEG = dict(thigh=29.0, ankle=43.0, bell=70.0)
HEAD = dict(x=396.0, y=118.0, half_width=68.0, top=50.0, chin=184.0)


def tint(a: str, b: str, t: float) -> str:
    p, q = (tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(p, q))


# ---- legs: the thruster, split in two ---------------------------------------------
def leg(side: str, z: float) -> None:
    c = col(side == "far")
    hip, knee, ankle = (J[f"{side}_{n}"] for n in ("hip", "knee", "ankle"))
    r = LEG["thigh"]
    sil, thigh = cylinder(f"clip-{side}-thigh", hip, knee, r, c, rings=(.34, .86), cap=False)
    thigh += [ellipse(*hip, r + 4, r + 4, c["armor"], INK, LW), ellipse(*hip, 12, 12, c["steel_lo"], INK, LW), ellipse(*hip, 5, 5, c["steel_hi"])]
    ink(f"{side}_thigh", f"{side}_thigh", z - .4, sil)
    part(f"{side}-thigh", f"Thigh - {side}", f"{side}_thigh", f"{side}_thigh", z, thigh)

    # The shin is a boot: black armour, a hazard band, a knee cap.
    kx, ky = knee
    ax, ay = ankle
    a = LEG["ankle"]
    boot = smooth([(kx - 30, ky - 8, True), (kx + 34, ky - 8, True), (kx + 44, ky + 40), (ax + a + 4, ay - 26), (ax + a - 2, ay + 4, True),
                   (ax - a + 2, ay + 4, True), (ax - a - 6, ay - 26), (kx - 42, ky + 40)])
    band = poly([(ax - 80, ay - 34), (ax + 80, ay - 34), (ax + 80, ay - 14), (ax - 80, ay - 14)])
    extra = [path(band, C["hazard"], INK, 1.2)]
    extra += [line([(ax - 78 + k * 26, ay - 10), (ax - 62 + k * 26, ay - 38)], C["armor_lo"], 8.0) for k in range(7)]
    lo = [(kx - 60, ky - 20), (kx - 24, ky - 12), (kx - 24, ky + 50), (ax - a + 18, ay + 10), (ax - 90, ay + 10)]
    hi = [(kx + 12, ky + 14), (kx + 26, ky + 14), (kx + 32, ky + 40), (ax + 30, ay - 42), (ax + 18, ay - 42), (kx + 20, ky + 42)]
    shin = shaded(f"clip-{side}-boot", boot, c["armor"], c["armor_lo"], c["armor_hi"], lo, hi, extra)
    cap = smooth([(kx - 28, ky - 20), (kx + 8, ky - 30), (kx + 40, ky - 14), (kx + 40, ky + 16), (kx + 10, ky + 32), (kx - 26, ky + 18)])
    shin += [path(cap, c["steel"], INK, LW), line([(kx - 12, ky - 14), (kx + 10, ky - 20), (kx + 30, ky - 10)], c["steel_hi"], 4.0)]
    ink(f"{side}_shin", f"{side}_shin", z - .3, boot)
    part(f"{side}-shin", f"Shin - {side}", f"{side}_shin", f"{side}_shin", z + .4, shin)

    # The foot is one bell of the thruster, mouth down.
    b = LEG["bell"]
    bell = smooth([(ax - a + 8, ay - 4, True), (ax + a - 8, ay - 4, True), (ax + a + 4, ay + 34), (ax + b + 6, GROUND - 16, True),
                   (ax + b + 6, GROUND, True), (ax - b, GROUND, True), (ax - b, GROUND - 16, True), (ax - a - 2, ay + 34)])
    foot = shaded(f"clip-{side}-bell", bell, c["steel_lo"], c["steel_dk"], c["steel"], [(ax - 100, ay - 10), (ax - 18, ay - 10), (ax - 28, ay + 40), (ax - 40, GROUND + 6), (ax - 100, GROUND + 6)],
                  [(ax + 16, ay), (ax + 28, ay), (ax + 34, ay + 40), (ax + 52, GROUND - 18), (ax + 36, GROUND - 18), (ax + 22, ay + 40)])
    foot += [line([(ax - a + 2, ay + 22), (ax, ay + 27), (ax + a, ay + 22)], INK, 2.2)]
    lip = smooth([(ax - b - 2, GROUND - 16, True), (ax + b + 8, GROUND - 16, True), (ax + b + 8, GROUND, True), (ax - b - 2, GROUND, True)])
    foot += [path(lip, c["steel_dk"], INK, LW), line([(ax - b + 8, GROUND - 8), (ax + b - 4, GROUND - 8)], c["core"], 4.6), line([(ax - 20, GROUND - 8), (ax + 40, GROUND - 8)], c["core_hi"], 2.6)]
    ink(f"{side}_foot", f"{side}_foot", z - .2, bell)
    part(f"{side}-foot", f"Foot - {side}", f"{side}_foot", f"{side}_foot", z + .2, foot)


# ---- the coat tails: the swept wings, hung from the waist -------------------------
def tail(side: str, z: float) -> None:
    far = side == "far"
    c = col(far)
    corners = ([(398, 452), (462, 452), (548, 640), (450, 668)] if far else [(362, 452), (262, 452), (140, 668), (282, 690)])
    a, b, d, e = corners  # inner root, outer root, outer tip, inner tip
    at = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    chord = lambda u, v: at(at(b, d, u), at(a, e, u), v)
    sil = poly([a, b, d, e])
    items = [path(sil, c["armor"]), path(poly([chord(0, .05), chord(1, .05), chord(1, .32), chord(0, .32)]), c["armor_hi"]),
             path(poly([chord(0, .72), chord(1, .72), chord(1, 1), chord(0, 1)]), c["armor_lo"])]
    items += [line([chord(u, .06), chord(u, .98)], C["seam"], 1.6) for u in (.45, .78)]
    items += rivets([chord(u, .55) for u in (.55, .68)], 2.2, c["steel"])
    items.append(path(poly([chord(.84, .06), chord(.94, .06), chord(.94, .98), chord(.84, .98)]), C["hazard"], INK, 1.0))
    items += [line([chord(.96, v), chord(.82, v + .1)], C["armor_lo"], 7.0) for v in (.02, .24, .46, .68, .90)]
    body = clipped(f"clip-{side}-tail", sil, items) + [path(sil, "none", INK, LW)]
    body += [line([b, d], INK, 11.0), line([b, d], c["steel"], 6.6), line([at(b, d, .04), at(b, d, .96)], c["steel_hi"], 2.0)]
    ink(f"{side}_tail", f"{side}_tail", z - .3, sil)
    part(f"{side}-tail", f"Coat Tail - {side}", f"{side}_tail", f"{side}_tail", z, body)


# ---- the trunk ------------------------------------------------------------------------
def trunk() -> None:
    c = C
    # The hips: a black block with a steel belt.
    hips = smooth([(292, 462, True), (450, 462, True), (464, 500), (438, 540), (372, 552), (306, 544), (278, 504)])
    ink("hips", "body", 17, hips)
    part("hips", "Hips", "hips", "body", 30, shaded("clip-hips", hips, c["armor"], c["armor_lo"], c["armor_hi"], [(260, 450), (312, 450), (322, 560), (260, 560)],
         [(392, 476), (444, 476), (446, 494), (394, 494)], []) + [line([(290, 468), (372, 474), (452, 468)], INK, 15), line([(290, 468), (372, 474), (452, 468)], c["steel"], 9.6),
         path(poly([(366, 456), (404, 456), (404, 488), (366, 488)]), C["hazard"], INK, LW), path(poly([(376, 465), (394, 465), (394, 479), (376, 479)]), c["armor_lo"])])
    # The waist: the bird's neck.
    sil, waist = cylinder("clip-waist", (370, 400), (370, 466), 44.0, c, rings=(), cap=False)
    for y in (418, 436, 454):
        waist += [ellipse(370, y, 60, 10.5, c["steel_lo"], INK, LW), ellipse(376, y - 2.6, 44, 4.2, c["steel_hi"])]
    ink("waist", "body", 18, sil)
    part("waist", "Waist", "waist", "body", 31, waist)

    # The back: the hull, on end.
    back = smooth([(300, 202, True), (258, 218), (226, 262), (218, 322), (236, 384), (282, 424, True), (372, 430, True), (372, 210, True)])
    ink("back", "chest", 19, back)
    seams = [line([(224, 300), (300, 306)], C["seam"], 2.2), line([(232, 366), (300, 362)], C["seam"], 2.2)] + rivets([(244, 330), (240, 280), (258, 392)], 2.6, c["steel"])
    part("back", "Back", "back", "chest", 32, shaded("clip-back", back, c["armor"], c["armor_lo"], c["armor_hi"], [(200, 330), (250, 320), (300, 430), (200, 440)],
         [(250, 238), (274, 222), (262, 262), (246, 300), (238, 296)], seams))

    # The heart, behind its ribs.
    cx, cy = 388.0, 338.0
    heart = smooth([(cx - 104, cy - 40), (cx - 60, cy - 88), (cx + 20, cy - 96), (cx + 84, cy - 66), (cx + 108, cy - 6), (cx + 88, cy + 56), (cx + 30, cy + 88), (cx - 50, cy + 84), (cx - 100, cy + 36)])
    items = [path(heart, c["core"]), path(smooth([(cx - 120, cy + 20), (cx - 40, cy + 62), (cx + 50, cy + 58), (cx + 120, cy + 10), (cx + 120, cy + 110), (cx - 120, cy + 110)]), c["core_lo"]),
             ellipse(cx + 14, cy - 8, 66, 50, c["core_hi"]), ellipse(cx + 18, cy - 14, 36, 25, c["core_hot"])]
    items += [line([(cx + k * 30, cy - 100), (cx + k * 34, cy), (cx + k * 30, cy + 100)], c["core_lo"], 4.0) for k in (-3, -2, -1, 0, 1, 2, 3)]
    ink("heart", "chest", 20, heart)
    part("heart", "Heart", "heart", "chest", 33, clipped("clip-heart", heart, items) + [path(heart, "none", INK, LW)])
    # What is on it when the heart is low: the rig sets how much.
    part("heart-dark", "Heart - Dark", "heart_dark", "chest", 34, [path(heart, "#160b0c", INK, LW)], ' data-rig-opacity="heart.dark"')
    ribs = []
    for y, reach, sag in ((288, 104, 10), (324, 116, 15), (360, 112, 18), (394, 88, 18)):
        pts = [(288, y - 12), (340, y + sag * .7), (cx + 18, y + sag), (cx + reach * .74, y + sag * .3), (cx + reach, y - 20)]
        ribs += [line(pts, INK, 17), line(pts, c["steel"], 11), line([(x, yy - 2.6) for x, yy in pts[1:4]], c["steel_hi"], 3.2)]
    sternum = [(cx + 34, 262), (cx + 42, 330), (cx + 28, 412)]
    ribs += [line(sternum, INK, 19), line(sternum, c["steel_lo"], 12.6), line([(x + 2, y) for x, y in sternum], c["steel"], 4.0)]
    part("ribs", "Ribs", "ribs", "chest", 36, ribs)

    # The yoke over it, and the lapels of a coat: a black V.
    yoke = smooth([(252, 250, True), (272, 214), (330, 194), (438, 192), (494, 212), (512, 252, True), (500, 286, True), (440, 268, True), (424, 296, True), (396, 262), (300, 272, True), (262, 296, True)])
    extra = [path(poly([(304, 230), (346, 230), (332, 254), (290, 254)]), C["hazard"], INK, 1.2), path(poly([(316, 230), (328, 230), (314, 254), (302, 254)]), C["armor_lo"])]
    extra += rivets([(362, 250), (476, 254), (492, 236)], 2.8, c["steel"])
    shirt = poly([(368, 186), (478, 186), (470, 214), (432, 298), (414, 298), (382, 226)])
    extra += [path(shirt, c["steel_lo"], INK, LW), path(poly([(432, 186), (478, 186), (470, 214), (432, 298), (424, 298)]), c["steel"], INK, 1.2)]
    extra += [ellipse(427, y, 5, 5, c["hazard"], INK, 1.2) for y in (262, 282)]
    ink("yoke", "chest", 21, yoke)
    part("yoke", "Yoke", "yoke", "chest", 38, shaded("clip-yoke", yoke, c["armor"], c["armor_lo"], c["armor_hi"], [(240, 268), (330, 254), (520, 262), (520, 310), (240, 310)],
         [(284, 218), (336, 202), (436, 200), (484, 216), (436, 210), (336, 212)], extra))


def collar() -> None:
    """The stand collar of his coat, and the neck in it.

    All of the collar is BEHIND the head: its two wings open to the sides, and no
    turn of the head puts a wing on the face. It is steel, as Tad's own collar is
    pale: the black goatee shows on it. The neck is what joins the two."""
    c = C
    rear = smooth([(312, 214, True), (300, 150, True), (346, 172), (440, 172), (488, 148, True), (478, 214, True)])
    ink("collar_back", "chest", 14, rear)
    part("collar-back", "Collar - Behind", "collar_back", "chest", 24, [path(rear, c["steel_dk"], INK, LW)])
    # The neck: a dark post with three steel rings.
    neck = smooth([(362, 150, True), (430, 150, True), (434, 190), (440, 232, True), (420, 252), (386, 244), (360, 226, True), (360, 190)])
    ink("neck", "chest", 22, neck)
    rings = [q for y in (182, 200, 218) for q in (line([(352, y - 3), (398, y + 6), (444, y - 3)], INK, 13), line([(352, y - 3), (398, y + 6), (444, y - 3)], c["steel_dk"], 8), line([(392, y + 4), (428, y - 1)], c["steel"], 3.0))]
    part("neck", "Neck", "neck", "chest", 39, clipped("clip-neck", neck, [path(neck, c["armor_lo"])] + rings) + [path(neck, "none", INK, LW)])
    near = smooth([(304, 226, True), (268, 118, True), (324, 158), (366, 200), (392, 262, True), (344, 250)])
    front = smooth([(486, 224, True), (520, 118, True), (472, 158), (440, 200), (424, 262, True), (460, 250)])
    for name, sil, edge in (("near", near, [(272, 124), (322, 164), (360, 205), (386, 254)]), ("front", front, [(516, 124), (474, 164), (445, 205), (428, 254)])):
        ink(f"collar_{name}", "chest", 22, sil)
        part(f"collar-{name}", f"Collar - {name}", f"collar_{name}", "chest", 40, [path(sil, c["steel_lo"], INK, LW), line(edge, c["steel_hi"], 4.0)])


# ---- the head: Tad ----------------------------------------------------------------------
def horn(base, tip, bend, width):
    """A horn of hair: a back spine of the bird, larger."""
    (bx, by), (tx, ty) = base, tip
    mx, my = (bx + tx) / 2 + bend[0], (by + ty) / 2 + bend[1]
    return smooth([(bx - width / 2, by, True), (mx - width * .36, my), (tx, ty, True), (mx + width * .30, my + 4), (bx + width / 2, by, True)])


def head() -> None:
    c, h = C, HEAD
    x, y, w = h["x"], h["y"], h["half_width"]
    for name, sil, lit in (("far_horn", horn((446, y - 34), (494, y - 132), (12, 4), 46), [(452, y - 54), (474, y - 94), (489, y - 120)]),
                           ("near_horn", horn((342, y - 28), (300, y - 136), (-16, 4), 58), [(330, y - 52), (310, y - 90), (301, y - 120)])):
        ink(name, "head", 23, sil)
        part(name.replace("_", "-"), name.replace("_", " ").title(), name, "head", 41 if name[0] == "f" else 49, [path(sil, c["armor"], INK, LW), line(lit, c["sheen"], 3.4)])
    skull = smooth([(x - w, y - 4), (x - w * .82, y - 50), (x - 8, h["top"]), (x + w * .74, y - 48), (x + w, y - 2), (x + w * .94, y + 34), (x + w * .60, h["chin"] - 6), (x + 6, h["chin"]), (x - w * .62, h["chin"] - 14), (x - w * .96, y + 30)])
    lo = [(x - 90, y - 60), (x - w * .70, y - 50), (x - w * .66, y + 10), (x - w * .30, h["chin"] + 10), (x - 90, h["chin"] + 10)]
    hi = [(x + 2, h["top"] + 7), (x + 34, h["top"] + 18), (x + 50, y - 38), (x + 34, y - 44), (x + 6, h["top"] + 18)]
    extra = [line([(x - w, y - 26), (x, y - 36), (x + w, y - 26)], C["seam"], 2.0), line([(x - w * .5, y + 6), (x - w * .52, y + 34), (x - w * .36, y + 58)], c["steel_lo"], 2.6)]
    extra += rivets([(x - w * .74, y + 2), (x - w * .72, y + 30)], 3.0, c["steel_hi"])
    ink("skull", "head", 24, skull)
    part("skull", "Skull", "skull", "head", 44, shaded("clip-skull", skull, c["steel"], c["steel_lo"], c["steel_hi"], lo, hi, extra))
    # The nose, and the moustache: two swept plates.
    nose = smooth([(x + 28, y + 6, True), (x + 44, y + 10), (x + 62, y + 34), (x + 46, y + 44), (x + 24, y + 38, True)])
    face = [path(nose, c["steel_hi"], INK, LW), line([(x + 30, y + 36), (x + 46, y + 39)], c["steel_lo"], 3.0)]
    for s, reach, lift in ((-1, 74, 30), (1, 48, 26)):
        sx = x + 36
        plate = smooth([(sx, y + 40, True), (sx + s * reach * .42, y + 40), (sx + s * reach * .78, y + 38), (sx + s * reach, y + 48 - lift, True),
                        (sx + s * reach * .92, y + 48), (sx + s * reach * .50, y + 60), (sx, y + 56, True)])
        face.append(path(plate, c["armor"], INK, LW))
        face.append(line([(sx + s * 7, y + 46), (sx + s * reach * .50, y + 47), (sx + s * reach * .82, y + 42)], c["sheen"], 3.0))
    part("face", "Nose and Moustache", "face", "head", 52, face)
    # The goatee is the lower jaw, on a hinge under the moustache.
    goatee = smooth([(x + 8, y + 52, True), (x + 60, y + 50, True), (x + 62, y + 70), (x + 48, y + 118, True), (x + 24, y + 86), (x + 8, y + 68)])
    ink("goatee", "jaw", 25, goatee)
    part("goatee", "Goatee", "goatee", "jaw", 50, [path(goatee, c["armor"], INK, LW), line([(x + 18, y + 66), (x + 32, y + 88), (x + 45, y + 108)], c["sheen"], 3.6)])
    mouth = smooth([(x + 10, y + 46, True), (x + 58, y + 44, True), (x + 54, y + 70), (x + 32, y + 76), (x + 14, y + 68)])
    part("mouth", "Mouth", "mouth", "head", 46, [path(mouth, c["mouth"], INK, LW), line([(x + 20, y + 62), (x + 48, y + 60)], c["core"], 5.0)])
    # The goggles, pushed up.
    g = [line([(x - w * .98, y - 24), (x - 10, y - 36), (x + w * .96, y - 28)], INK, 17), line([(x - w * .98, y - 24), (x - 10, y - 36), (x + w * .96, y - 28)], c["steel_dk"], 11)]
    for gx, r in ((x + 8, 19), (x + 47, 16)):
        g += [ellipse(gx, y - 38, r, r * .98, c["steel_lo"], INK, LW), ellipse(gx, y - 38, r * .72, r * .70, c["teal"], INK, 1.4),
              path(smooth([(gx - r * .5, y - 40), (gx - r * .1, y - 38 - r * .55), (gx + r * .15, y - 38 - r * .5), (gx - r * .32, y - 32)]), c["teal_hi"])]
    part("goggles", "Goggles", "goggles", "head", 54, g)
    eyes()


def eyes() -> None:
    """Two slits of light under heavy brows that meet: he is cross."""
    c, x, y = C, HEAD["x"], HEAD["y"]
    centres = ((x + 4, 1.0), (x + 46, .74))
    sock = lambda ex, k: path(smooth([(ex - 21 * k, y - 10, True), (ex + 19 * k, y - 4, True), (ex + 18 * k, y + 14), (ex, y + 18), (ex - 19 * k, y + 10)]), "#08080b", INK, LW)

    def lamp(ex, k, h):
        return [path(smooth([(ex - 15 * k, y - 4, True), (ex + 15 * k, y + 2, True), (ex + 13 * k, y + 2 + 9 * h), (ex, y + 2 + 11 * h), (ex - 13 * k, y + 8 * h)]), c["eye"], None),
                ellipse(ex + 3 * k, y + 5 * h, 6.4 * k, 4.6 * h, c["eye_hi"])]
    brows = lambda drop: [path(smooth([(x - 26, y - 19 + drop * .2, True), (x + 24, y - 3 + drop, True), (x + 27, y + 7 + drop, True), (x + 2, y - 3 + drop * .6), (x - 24, y - 8 + drop * .2, True)]), c["armor"], INK, LW),
                          path(smooth([(x + 66, y - 17 + drop * .2, True), (x + 31, y - 3 + drop, True), (x + 29, y + 7 + drop, True), (x + 48, y - 2 + drop * .6), (x + 66, y - 8 + drop * .2, True)]), c["armor"], INK, LW)]
    sockets = [sock(ex, k) for ex, k in centres]
    states = {
        "open": sockets + [q for ex, k in centres for q in lamp(ex, k, 1.0)] + brows(-3),
        "angry": sockets + [q for ex, k in centres for q in lamp(ex, k, .86)] + brows(3),
        "shut": sockets + [line([(ex - 14 * k, y + 5), (ex + 14 * k, y + 8)], c["eye_off"], 5.0) for ex, k in centres] + brows(3),
        "dead": sockets + [q for ex, k in centres for q in (line([(ex - 9 * k, y - 2), (ex + 9 * k, y + 13)], c["steel_lo"], 4.0), line([(ex + 9 * k, y - 1), (ex - 9 * k, y + 13)], c["steel_lo"], 4.0))] + brows(-3),
    }
    for name, body in states.items():
        part(f"eye-{name}", f"Eyes - {name}", f"eye_{name}", "head", 51, body, f' data-rig-opacity="eye.{name}"' + (' data-rig-default="1"' if name == "open" else ""))


# ---- the arms ------------------------------------------------------------------------------
def arm(side: str, z: float) -> None:
    far = side == "far"
    c = col(far)
    sh, el, wr = (J[f"{side}_{n}"] for n in ("shoulder", "elbow", "wrist"))
    sil, upper = cylinder(f"clip-{side}-upper", sh, el, 24.0, c, rings=(.5, .8), cap=False)
    dx = -20 if not far else 20
    ram = [(sh[0] + dx, sh[1] + 34), (el[0] + dx * 1.2, el[1] - 12)]
    upper += [line(ram, INK, 14), line(ram, c["hydraulic"], 9), line([ram[0], ((ram[0][0] + ram[1][0]) / 2, (ram[0][1] + ram[1][1]) / 2)], c["steel_hi"], 5)]
    ink(f"{side}_upper", f"{side}_arm", z - .5, sil)
    part(f"{side}-upper", f"Upper Arm - {side}", f"{side}_upper", f"{side}_arm", z, upper)

    ux, uy = wr[0] - el[0], wr[1] - el[1]
    d = math.hypot(ux, uy)
    ux, uy = ux / d, uy / d
    nx, ny = -uy, ux
    L = lambda t, s: (el[0] + ux * d * t + nx * s, el[1] + uy * d * t + ny * s)
    if far:
        gaunt = [L(-.10, -26), L(.25, -34), L(.98, -30) + (True,), L(.98, 30) + (True,), L(.25, 34), L(-.10, 26)]
    else:
        # A gauntlet that grows to the fist.
        gaunt = [L(-.14, -32), L(.28, -50), L(1.02, -52) + (True,), L(1.02, 50) + (True,), L(.28, 46), L(-.14, 30)]
    sil = smooth(gaunt)
    wide = 34 if far else 54
    band = poly([L(.70, -wide), L(.90, -wide), L(.90, wide), L(.70, wide)])
    extra = [path(band, C["hazard"], INK, 1.2)] + [line([L(.93, -wide + k * 22), L(.67, -wide + 12 + k * 22)], C["armor_lo"], 7.0) for k in range(7)]
    fore = shaded(f"clip-{side}-fore", sil, c["armor"], c["armor_lo"], c["armor_hi"], [L(-.3, wide * .35), L(.4, wide * .45), L(1.1, wide * .45), L(1.1, 80), L(-.3, 80)],
                  [L(.06, -wide * .55), L(.60, -wide * .72), L(.60, -wide * .48), L(.10, -wide * .32)], extra)
    fore += [ellipse(*el, 25, 25, c["steel_lo"], INK, LW), ellipse(*el, 10, 10, c["hydraulic"], INK, 1.2)]
    ink(f"{side}_fore", f"{side}_fore", z - .4, sil)
    part(f"{side}-fore", f"Gauntlet - {side}", f"{side}_fore", f"{side}_fore", z + 1, fore)


def fist() -> None:
    """The near hand: a block of a fist, its back to the camera, its thumb in front."""
    c = C
    wx, wy = J["near_wrist"]
    back = smooth([(wx - 50, wy + 2, True), (wx + 42, wy - 12, True), (wx + 58, wy + 28), (wx + 56, wy + 72), (wx + 40, wy + 96), (wx - 20, wy + 104), (wx - 44, wy + 84), (wx - 52, wy + 40)])
    lo = [(wx - 70, wy - 4), (wx - 28, wy - 6), (wx - 24, wy + 70), (wx + 40, wy + 82), (wx + 70, wy + 80), (wx + 50, wy + 120), (wx - 70, wy + 120)]
    hi = [(wx + 8, wy + 8), (wx + 40, wy + 2), (wx + 46, wy + 24), (wx + 14, wy + 26)]
    body = shaded("clip-near-fist", back, c["steel"], c["steel_lo"], c["steel_hi"], lo, hi, [])
    # Knuckles along the lower edge, and the folds between the fingers.
    for k in range(4):
        fx = wx - 34 + k * 23
        body += [path(smooth([(fx - 11, wy + 60, True), (fx + 11, wy + 57, True), (fx + 13, wy + 86), (fx + 4, wy + 102 - k), (fx - 9, wy + 92)]), c["steel"], INK, LW),
                 line([(fx - 5, wy + 66), (fx + 6, wy + 64)], c["steel_hi"], 4.0)]
    thumb = smooth([(wx + 38, wy + 10, True), (wx + 66, wy + 22), (wx + 74, wy + 52), (wx + 58, wy + 72), (wx + 42, wy + 56)])
    body += [path(thumb, c["steel_lo"], INK, LW), line([(wx + 52, wy + 24), (wx + 63, wy + 42)], c["steel_hi"], 3.6)]
    ink("near_fist", "near_hand", 59.4, back)
    part("near-fist", "Fist", "near_fist", "near_hand", 64, body)


def claw() -> None:
    """The far hand: a claw of the bird, larger, open or shut."""
    c = col(True)
    wx, wy = J["far_wrist"]
    tx, ty = J["far_tip"]
    d = math.hypot(tx - wx, ty - wy)
    ux, uy = (tx - wx) / d, (ty - wy) / d
    nx, ny = -uy, ux
    L = lambda a, b: (wx + ux * a + nx * b, wy + uy * a + ny * b)
    for state, spread in (("open", 1.0), ("shut", .12)):
        items = []
        for k in (-1, 1, 0):
            out, reach = k * (18 + 44 * spread), 104 - 14 * abs(k)
            m = k or 1
            pts = [L(18, k * 14 + m * 11) + (True,), L(18 + reach * .42, out + m * 12), L(18 + reach * .78, out * .92 + m * 6), L(18 + reach, out * .26) + (True,),
                   L(18 + reach * .66, out * .62 - m * 5), L(18 + reach * .40, out * .80 - m * 9), L(18, k * 14 - m * 11) + (True,)]
            items += [path(smooth(pts), c["steel"], INK, LW), line([L(28, k * 14), L(18 + reach * .44, out - 2), L(18 + reach * .72, out * .80)], c["steel_hi"], 3.0),
                      ellipse(*L(18 + reach * .42, out), 5, 5, c["hydraulic"], INK, 1.0)]
        palm = smooth([L(-10, -26), L(26, -30), L(40, 0), L(26, 30), L(-10, 26)])
        items += [path(palm, c["steel_lo"], INK, LW), ellipse(wx, wy, 14, 14, c["steel_dk"], INK, LW), ellipse(wx, wy, 5, 5, c["steel_hi"])]
        part(f"far-claw-{state}", f"Claw - {state}", f"far_claw_{state}", "far_hand", 12, items, f' data-rig-opacity="far_claw.{state}"' + (' data-rig-default="1"' if state == "open" else ""))


def pauldrons() -> None:
    """The near one is the hood of the bird's skull, closed on the shoulder."""
    c = C
    sx, sy = J["near_shoulder"]
    sil = smooth([(sx + 74, sy - 46, True), (sx + 30, sy - 76), (sx - 34, sy - 74), (sx - 82, sy - 38), (sx - 104, sy + 20), (sx - 104, sy + 74, True), (sx - 72, sy + 42), (sx - 34, sy + 30),
                  (sx + 20, sy + 32), (sx + 66, sy + 12, True)])
    lo = [(sx - 120, sy + 90), (sx - 98, sy + 14), (sx - 40, sy + 2), (sx + 30, sy + 6), (sx + 90, sy - 14), (sx + 90, sy + 60), (sx - 60, sy + 80)]
    hi = [(sx + 30, sy - 66), (sx - 30, sy - 64), (sx - 72, sy - 32), (sx - 88, sy + 4), (sx - 64, sy - 20), (sx - 24, sy - 46), (sx + 28, sy - 50)]
    rim = [(sx - 98, sy + 62), (sx - 70, sy + 34), (sx - 34, sy + 22), (sx + 20, sy + 24), (sx + 62, sy + 6)]
    body = shaded("clip-near-pauldron", sil, c["armor"], c["armor_lo"], c["armor_hi"], lo, hi, [line([(sx + 50, sy - 58), (sx - 20, sy - 58), (sx - 76, sy - 14)], c["sheen"], 2.4)])
    body += [line(rim, c["sheen"], 3.6)]
    ink("near_pauldron", "near_pauldron", 60.5, sil)
    part("near-pauldron", "Pauldron - near (the hood)", "near_pauldron", "near_pauldron", 66, body)

    f = FAR
    fx, fy = J["far_shoulder"]
    sil = smooth([(fx - 34, fy - 34, True), (fx + 4, fy - 58), (fx + 48, fy - 40), (fx + 68, fy + 4), (fx + 62, fy + 38, True), (fx + 20, fy + 22), (fx - 30, fy + 16, True)])
    ink("far_pauldron", "far_pauldron", 12.4, sil)
    part("far-pauldron", "Pauldron - far", "far_pauldron", "far_pauldron", 14.5, shaded("clip-far-pauldron", sil, f["armor"], C["armor_lo"], f["armor_hi"],
         [(fx - 40, fy + 4), (fx + 30, fy + 6), (fx + 80, fy + 20), (fx + 60, fy + 60), (fx - 40, fy + 40)], [(fx + 4, fy - 48), (fx + 40, fy - 32), (fx + 52, fy - 6), (fx + 32, fy - 22)], []))


def draw() -> str:
    svg.configure(dx=DX, dy=DY, ink=INK, ow=OW * 1.25, colors=C)
    tail("far", 7)
    arm("far", 10)
    claw()
    leg("far", 15)
    trunk()
    collar()
    head()
    tail("near", 27.5)
    leg("near", 26)
    arm("near", 60)
    fist()
    pauldrons()
    return svg.document(
        size=(W, H), design="tad-large-side", layer_id="tad-large-side", label="Tad Large - Side Right",
        comment=[
            "  <!-- Tad Large: the giant robot of Dr. Tad Small, and a portrait of him. It is the",
            "       robot mode of the machine whose beast mode is the Mockingbird: the same",
            "       palette, and the same pieces in other places. Each part is a layer with a",
            "       data-rig-part name; *_ink layers are silhouettes grown by the outline width.",
            "       Swap sets (the eyes, the claw) sit on top of each",
            "       other and the rig shows one at a time (data-rig-opacity). The hidden Rig",
            "       Joints layer marks every joint the skeleton is built on. -->",
        ],
        joints=svg.joints_layer(J),
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    Path(sys.argv[1]).write_text(draw())
