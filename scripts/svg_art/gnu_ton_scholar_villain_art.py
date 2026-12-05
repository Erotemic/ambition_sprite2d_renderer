#!/usr/bin/env python3
"""Programmatically author GNU-ton's scholar as a clean, flat SVG rig.

The body is simple editable geometry: few nodes, flat colour, an ink outline,
a real pelvis bridge between torso and legs, coat tails behind the body stack,
and part names that say what a part is.

The head is an old, stern man in a full wig (Jon chose it from a sheet of
five, 2026-10-13): a long face, a long nose between his eyes, small eyes
under heavy brows, a hollow cheek, a thin mouth. The wig is parted at the top,
it has three big curls in front of the ear, and it falls down his back (the
part ``wig_queue``, which swings). No hair is in front of his neck: the neck
and the cravat show under his chin.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import svgkit as svg
from scholar_svg_labels import annotate_for_inkscape
from svgkit import ellipse as E, line as L, path as P, smooth as S

HERE = Path(__file__).resolve().parents[2]
DEST = HERE / "ambition_sprite2d_renderer/data/characters/gnu_ton_scholar_villain/gnu_ton_scholar_villain.svg"
W, H = 510, 520
CENTER_X, GROUND_Y = 236.0, 478.0
INK = "#1a1620"
C = {
    "ink": INK,
    "coat": "#344f82",
    "coat_mid": "#25385e",
    "coat_edge": "#688ab6",
    "coat_dark": "#1c2945",
    "coat_light": "#496d9f",
    "gold": "#d7ac58",
    "gold_light": "#f8df9a",
    "gold_dark": "#8c623a",
    "vest": "#9c4148",
    "vest_light": "#c0625d",
    "vest_dark": "#682e3e",
    "skin": "#efb27e",
    "skin_dark": "#ba775c",
    "skin_light": "#f8d3a5",
    "blush": "#d98c8c",
    "wig": "#e1d9c8",
    "wig_mid": "#b4a596",
    "wig_light": "#f6efdc",
    "wig_shadow": "#c6baab",
    "wig_dark": "#85786d",
    "linen": "#f6efdf",
    "linen_dark": "#cbc2ae",
    "pants": "#3a2d40",
    "pants_light": "#55455f",
    "stocking": "#f7f1e5",
    "boot": "#2a2832",
    "boot_light": "#514855",
    "book": "#532e3f",
    "book_light": "#804651",
    "paper": "#fbefcf",
    "feather": "#e9e5d7",
    "feather_line": "#8e928f",
    "shaft": "#b28a58",
    "eye": "#141a25",
    "mouth": "#61243c",
    "tongue": "#bb5b61",
    "tooth": "#fff5e9",
    "apple": "#c83d45",
    "leaf": "#5f8152",
}

J = {
    "pelvis": (192, 322), "neck": (194, 179), "head_top": (198, 89),
    "far_shoulder": (163, 211), "far_elbow": (145, 261), "far_wrist": (139, 300),
    "near_shoulder": (216, 214), "near_elbow": (249, 256), "near_wrist": (266, 223),
    "far_hip": (180, 322), "far_knee": (174, 381), "far_ankle": (170, 434),
    "near_hip": (203, 325), "near_knee": (211, 384), "near_ankle": (207, 434),
    "tail_far": (175, 309), "tail_far_tip": (144, 372),
    "tail_near": (209, 308), "tail_near_tip": (225, 375),
    "wig_queue": (158, 144), "wig_queue_tip": (135, 209),
    "star_halo": (200, 62), "star_halo_tip": (200, 37),
}


def poly(points):
    return S([(*xy, True) for xy in points])


def brush(d, color, sw=3):
    return P(d, "none", color, sw)


def star(cx, cy, radius):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = radius if i % 2 == 0 else radius * 0.45
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return poly(pts)


def piece(key, bone, z, silhouette, fill, details=(), width=4.0, label=None, extra=""):
    svg.part(key, label or key.replace("_", " ").title(), key, bone, z,
             [P(silhouette, fill, INK, width), *details], extra)


def decoration(key, bone, z, items, extra=""):
    svg.part(key, key.replace("_", " ").title(), key, bone, z, list(items), extra)


def swap(key, bone, z, items, channel, default=False):
    extra = f' data-rig-opacity="{channel}"'
    if default:
        extra += ' data-rig-default="1"'
    decoration(key, bone, z, items, extra)



# Where the eyes are, in SVG generator design coordinates (before svgkit's
# +44/+32 shift). Directions describe the ACTOR (his own perspective), not
# pixel axes:
#   actor-right / canvas-left = the NEAR eye, larger, closer to the viewer
#   actor-left / canvas-right = the FAR eye, smaller, by the nose
NEAR_EYE = (207.8, 141.0)
FAR_EYE = (227.4, 140.4)


def draw():
    svg.configure(dx=44, dy=32, ink=INK, ow=1.55, colors=C)

    # Rear lower body
    piece("far_foot_art", "far_foot", 14,
          S([(152,427), (177,427), (194,435), (201,446), (150,446)]),
          C["boot"], [
              P(S([(156,432), (176,432), (191,439), (194,443), (157,442)]), C["boot_light"]),
              P(poly([(164,430), (176,430), (176,438), (164,438)]), C["gold"], INK, 1.5),
              L([(154,445), (198,445)], INK, 2),
          ], width=3.5)
    piece("far_shin", "far_leg_l", 12,
          S([(165,374), (181,374), (180,438), (164,438)]),
          C["stocking"], [
              P(S([(170,388), (176,389), (175,433), (169,433)]), C["linen"]),
              L([(165,392), (180,392)], C["linen_dark"], 1.6),
          ], width=3.3)
    piece("far_breeches", "far_leg_u", 13,
          S([(170,318), (186,316), (191,334), (186,386), (167,384), (165,334)]),
          C["pants"], [
              P(S([(173,330), (181,328), (179,378), (171,379)]), C["pants_light"]),
              L([(167,380), (184,382)], C["coat_dark"], 1.8),
          ], width=3.6)

    # Full, tailored justaucorps skirts. Their roots still surround the hip
    # joints, and the separately skinned tails follow the existing motion.
    piece("far_coat_tail", "tail_far", 9,
          S([(169,299),(186,301),(190,317),(183,351),(170,385),(150,400),(133,394),(141,372),(153,333)]),
          C["coat_mid"], [
              P(S([(171,307),(179,309),(174,351),(163,381),(145,393),(151,367),(163,329)]),C["coat"]),
              L([(138,391),(149,397),(166,387),(179,359)],C["gold_dark"],2.1),
              L([(154,373),(166,343),(173,321)],C["coat_dark"],2.4),
          ], width=3.7)
    piece("near_coat_tail", "tail_near", 10,
          S([(197,300),(218,300),(227,319),(234,349),(237,386),(228,399),(211,397),(199,366),(192,330)]),
          C["coat"], [
              P(S([(201,311),(207,314),(209,347),(221,388),(212,391),(202,363),(196,331)]),C["coat_dark"]),
              P(S([(216,310),(222,321),(229,351),(231,385),(226,390),(219,353)]),C["coat_light"]),
              L([(212,393),(228,395),(234,386)],C["gold"],2.4),
              L([(222,337),(227,374)],C["coat_edge"],1.7),
          ], width=3.7)

    # Long natural curled locks taper down behind the collar. All remain on
    # the original queue bone, so they move as a single hanging mass.
    piece("wig_queue", "wig_queue", 19,
          S([(151,132),(168,142),(177,162),(174,182),(179,200),(171,222),(159,232),(143,230),(130,217),(131,193),(135,171),(143,153)]),
          C["wig_shadow"], [
              P(S([(151,142),(158,151),(154,174),(143,193),(141,211),(147,222),(137,216),(136,195),(143,166)]),C["wig_mid"]),
              P(S([(159,151),(170,164),(165,185),(170,202),(163,219),(151,221),(157,205),(151,188)]),C["wig"]),
              L([(163,161),(159,177),(164,190),(158,204),(151,212)],C["wig_light"],3.2),
              L([(140,202),(143,213),(153,218),(165,210)],C["wig_dark"],1.7),
          ],width=3.0)
    # Rear arm and props
    piece("far_arm_upper", "far_arm_u", 22,
          S([(156,204), (171,208), (168,228), (156,272), (138,268), (141,252), (149,220)]),
          C["coat"], [
              P(S([(154,214), (163,219), (154,259), (145,261)]), C["coat_light"]),
              L([(144,262), (153,265)], C["gold_dark"], 1.9),
          ], width=3.4)
    piece("far_arm_lower", "far_arm_l", 23,
          S([(136,255), (154,261), (151,311), (132,313), (129,305), (131,277)]),
          C["coat"], [
              P(S([(141,270), (149,272), (143,302), (135,304)]), C["coat_light"]),
              L([(133,298), (146,302)], C["gold"], 2.4),
          ], width=3.4)
    piece("far_cuff", "far_arm_l", 24,
          S([(128,299), (146,302), (145,315), (134,321), (125,314)]),
          C["linen"], [L([(129,309), (143,310)], C["linen_dark"], 1.4)], width=2.2)
    piece("principia_open_cover", "far_hand", 28.2,
          S([(103,281), (134,292), (166,281), (170,322), (138,341), (102,325)]),
          C["book"], [L([(138,292), (139,338)], C["gold"], 2.1)], width=2.6,
          extra=' data-rig-opacity="prop.book_open"')
    piece("principia_open_left", "far_hand", 28.4,
          S([(106,282), (132,289), (138,297), (138,329), (130,320), (106,318)]),
          C["paper"], [
              L([(112,294), (128,299)], C["gold_dark"], 1.4),
              L([(112,301), (128,306)], C["gold_dark"], 1.1),
              L([(111,308), (128,313)], C["gold_dark"], 1.1),
          ], width=2.2, extra=' data-rig-opacity="prop.book_open"')
    piece("principia_open_right", "far_hand", 28.6,
          S([(139,297), (142,289), (164,282), (166,316), (142,328), (139,329)]),
          C["linen"], [
              L([(147,300), (160,293)], C["gold_dark"], 1.4),
              L([(147,307), (160,300)], C["gold_dark"], 1.1),
              L([(146,314), (160,307)], C["gold_dark"], 1.1),
          ], width=2.2, extra=' data-rig-opacity="prop.book_open"')
    piece("principia_book", "far_hand", 29,
          S([(101,282),(137,282),(149,290),(154,350),(150,356),(109,358),(103,350)]),
          C["book"], [
              P(poly([(141,287),(151,289),(157,349),(151,353),(146,349)]),C["paper"],INK,1.3),
              L([(148,298),(151,339),(154,348)],C["linen_dark"],1.1),
              P(S([(106,288),(136,287),(144,293),(148,347),(111,351)]),C["book_light"]),
              P(S([(107,288),(115,289),(118,350),(111,353),(106,348)]),C["book"]),
              P(poly([(116,295),(136,294),(142,343),(119,346)]),"none",C["gold"],1.65),
              # Orbital diagram in gilt: central sun, elliptical orbit and
              # tiny moving body. Readable even where title lettering is not.
              E(129,320,9,13,"none",C["gold"],1.7,rot=-18),
              E(129,320,3.0,3.0,C["gold_light"]),
              E(135,310,2.3,2.3,C["gold_light"]),
              L([(119,301),(133,300)],C["gold_light"],1.6),
              L([(122,339),(139,338)],C["gold"],1.35),
              L([(108,298),(115,298)],C["gold_dark"],2.0),
              L([(109,343),(117,343)],C["gold_dark"],2.0),
          ],width=2.8,extra=' data-rig-opacity="prop.book" data-rig-default="1"')
    piece("far_hand_fist", "far_hand", 27,
          S([(129,296),(135,293),(143,295),(148,301),(146,310),(140,315),(132,315),(126,309),(125,303)]),
          C["skin"], [
              P(S([(127,305),(133,309),(140,309),(145,304),(144,311),(138,314),(131,313)]),C["skin_dark"]),
              P(S([(130,298),(135,295),(141,297),(142,302),(136,303),(131,305)]),C["skin_light"]),
              L([(135,304),(143,306)],C["skin_dark"],1.3),
              L([(133,307),(140,310)],C["skin_dark"],1.2),
          ], width=2.3)

    # Core body with explicit pelvis bridge.
    piece("neck_base", "torso", 36,
          S([(180,161), (204,160), (205,199), (180,207), (173,195)]),
          C["skin"], [P(S([(180,178), (191,179), (190,201), (179,199)]), C["skin_dark"])], width=2.6)
    piece("torso_coat", "torso", 40,
          S([(151,210),(168,191),(205,192),(224,205),(229,227),(225,258),(223,294),(210,319),(177,322),(155,306),(151,280),(148,244)]),
          C["coat"], [
              P(S([(150,222),(162,213),(164,261),(164,290),(178,313),(174,319),(156,305),(151,276)]),C["coat_dark"]),
              P(S([(211,206),(222,217),(223,242),(217,286),(207,307),(204,278),(209,250)]),C["coat_light"]),
              L([(155,268),(160,291),(165,299)],C["coat_mid"],2.1),
              L([(217,258),(213,278),(211,293)],C["coat_edge"],1.3),
          ], width=3.9)
    piece("pelvis_panel", "pelvis", 41,
          S([(170,303),(209,303),(219,316),(209,332),(175,333),(165,318)]),
          C["coat_dark"], [
              P(S([(178,306),(204,308),(210,316),(205,325),(180,326),(173,316)]),C["vest_dark"]),
              E(192,317,4.8,4.6,C["gold_dark"],INK,1.2),E(191,316,2.6,2.4,C["gold_light"]),
          ],width=3.1)
    piece("waistcoat", "torso", 42,
          S([(178,203),(201,203),(213,226),(209,273),(207,301),(196,318),(182,316),(173,299),(171,239)]),
          C["vest"], [
              P(S([(176,211),(185,211),(181,241),(181,276),(186,306),(182,310),(176,297),(173,254)]),C["vest_dark"]),
              P(S([(200,216),(207,230),(203,263),(202,294),(197,307),(195,291),(196,246)]),C["vest_light"]),
              L([(194,236),(193,274),(193,308)],C["vest_dark"],1.6),
              *[v for y in (242,260,278,296) for v in (E(195,y,3.9,3.7,C["gold_dark"],INK,1.0),E(194.4,y-0.8,2.3,2.1,C["gold_light"]))],
              L([(181,287),(188,289)],C["vest_dark"],2.5),
          ],width=3.1)
    # Folded coat facings with a narrow gold braid instead of a flat stripe.
    piece("far_lapel", "torso", 43,
          S([(168,192),(181,192),(191,208),(187,241),(176,255),(163,230),(157,209)]),
          C["coat_mid"], [
              P(S([(168,197),(182,203),(182,217),(176,241),(170,221),(163,209)]),C["coat_light"]),
              L([(161,208),(168,225),(177,246)],C["gold_dark"],3.1),
              L([(161,207),(169,223),(177,244)],C["gold"],1.5),
          ],width=3.0)
    piece("near_lapel", "torso", 44,
          S([(201,191),(214,199),(224,210),(215,231),(204,253),(193,236),(194,210)]),
          C["coat_dark"], [
              P(S([(204,196),(216,205),(218,213),(207,237),(204,244),(200,231),(200,210)]),C["coat_light"]),
              L([(218,213),(213,230),(205,246)],C["gold_dark"],3.1),
              L([(218,211),(212,230),(205,244)],C["gold"],1.5),
          ],width=3.0)
    piece("cravat", "torso", 45,
          S([(173,184),(187,182),(202,185),(206,197),(200,211),(202,226),(190,238),(184,217),(176,216),(170,200)]),
          C["linen"], [
              P(S([(175,187),(183,188),(181,200),(187,214),(184,224),(174,209)]),C["linen_dark"]),
              P(S([(188,189),(199,189),(201,198),(192,210),(187,205)]),C["wig_light"]),
              L([(184,195),(192,202),(187,211)],C["linen_dark"],1.7),
              L([(195,210),(195,220),(191,229)],C["linen_dark"],1.5),
          ],width=2.5)
    piece("coat_pin", "torso", 46,
          poly([(211,237), (216,241), (211,246), (206,241)]),
          C["gold"], [P(poly([(211,239), (213,241), (211,243), (209,241)]), C["gold_dark"], INK, 1.0)], width=2.0)

    # Front legs
    piece("near_breeches", "near_leg_u", 50,
          S([(196,319), (211,322), (219,343), (222,380), (209,392), (197,386), (193,355)]),
          C["pants"], [
              P(S([(204,334), (212,345), (215,376), (209,383)]), C["pants_light"]),
              L([(201,384), (217,383)], C["coat_dark"], 1.8),
          ], width=3.6)
    piece("near_shin", "near_leg_l", 51,
          S([(201,378), (221,380), (219,439), (200,439), (197,431), (201,396)]),
          C["stocking"], [
              P(S([(208,397), (214,397), (211,432), (206,432)]), C["linen"]),
              L([(202,392), (220,396)], C["linen_dark"], 1.6),
          ], width=3.3)
    piece("near_shoe", "near_foot", 52,
          S([(198,427), (213,427), (223,435), (244,439), (247,449), (194,449), (192,444)]),
          C["boot"], [
              P(S([(200,431), (212,431), (221,439), (240,441), (243,445), (198,445)]), C["boot_light"]),
              P(poly([(201,430), (214,431), (214,439), (201,438)]), C["gold"], INK, 1.5),
              L([(194,448), (242,448)], INK, 2),
          ], width=3.5)

    # Head and hair.
    piece("wig_back_mass", "head", 57,
          S([(171,153),(155,146),(149,134),(148,118),(150,101),(158,84),(175,72),(192,72),(201,80),(211,72),(224,74),(236,87),(240,105),(239,118),(233,132),(218,141),(191,145)]),
          C["wig_shadow"], [
              P(S([(153,104),(162,86),(177,75),(195,77),(201,88),(184,114),(164,134),(154,129)]),C["wig"]),
              P(S([(150,124),(160,138),(182,143),(198,135),(174,132),(165,117)]),C["wig_mid"]),
              P(S([(219,76),(231,88),(236,104),(233,120),(224,113),(220,92)]),C["wig"]),
          ],width=3.4)
    piece("head_face", "head", 60,
          # He is seen three quarters. The front edge of the face is its far
          # side: the brow, the socket of the far eye, the cheekbone, in to
          # the mouth, the chin. It is not a profile, and the nose is not on it.
          S([(175,124), (188,113), (205,109), (220,112), (229,119.5), (233.6,126.6), (233.4,136), (236,147), (234,158),
             (231,167), (229.8,175), (228.6,182.6), (222,188), (210,191.5), (197,188), (185,179), (176,166), (171,151), (171,136)]),
          C["skin"], [
              P(S([(190,120),(204,114),(219,118),(229,127),(218,128),(204,125),(191,132)]), C["skin_light"]),
              P(S([(184,143),(192,136),(200,136),(197,148),(190,156),(186,161)]),C["skin_dark"]),
              P(S([(196,150),(207,146),(215,149),(212,155),(203,161),(195,161)]),C["skin_light"]),
              P(S([(223,151),(229,157),(230,160),(226,161),(221,158)]),C["skin_light"]),
              # the shade under the cheek, along the jaw
              P(S([(176,152), (183,171), (196,185), (209,190), (200,181), (189,169), (182,152)]), C["skin_dark"]),
              E(178,150,5.6,8.4,C["skin"],INK,2.0),
              L([(178,146), (180,150), (178,154)], C["skin_dark"], 1.4),
              # the nose: long, and BETWEEN his eyes (Jon, 2026-10-13: a nose in
              # profile on a face with two eyes "looks like Picasso"). Its
              # bridge starts between the eyes and goes down toward the far
              # cheek; its tip is round, at the far cheek. The bridge is a thin
              # line, the tip and the underside a heavy one; then the wing of
              # the near nostril, and the nostril.
              P(S([(218.4,136.4), (219.8,142.6), (223.8,150.6), (229.6,157.6), (231.2,161.6), (228,164), (223.4,163.2), (219,160), (216.4,150), (216.6,140)]), C["skin"]),
              P(S([(219,140),(222,148),(229,157),(230,160),(226,160),(221,151)]),C["skin_light"]),
              L([(218.4,136.4), (219.8,142.6), (223.8,150.6)], INK, 1.5),
              L([(219.8,142.6), (223.8,150.6), (229.6,157.6), (231.2,161.6), (228,164), (223.4,163.2)], INK, 2.3),
              L([(220.2,162.6), (217.6,160), (218.8,156.8)], INK, 1.5),
              L([(224.6,161.6), (226.8,161.2)], INK, 1.6),
              # the line from the nose to the mouth, the chin, the hollow of the cheek
              L([(229.6,166), (227.4,169.6), (226.4,174)], C["skin_dark"], 1.7),
              L([(215,186), (217,183)], C["skin_dark"], 1.3),
              L([(190,156), (196,167), (204,174)], C["skin_dark"], 1.8),
              # two lines on his brow
              L([(196,122), (212,120)], C["skin_dark"], 1.2),
              L([(198,117), (210,116)], C["skin_dark"], 1.1),
          ], width=3.6)
    # A parted peruke made of broad interlocking locks, not three circles
    # and a helmet-shaped cap. Highlights follow the swept strands.
    piece("wig_crown", "head", 66,
          S([(164,142),(151,132),(148,122),(142,116),(145,100),(147,91),(156,80),(166,71),(183,65),(194,70),(200,78),(209,69),(223,68),(235,78),(241,93),(244,108),(237,126),(229,125),(222,117),(211,112),(204,116),(194,114),(184,121),(176,134)]),
          C["wig"], [
              P(S([(146,115),(153,97),(166,82),(182,73),(195,79),(199,89),(182,91),(166,103),(158,123),(164,139),(153,131)]),C["wig_shadow"]),
              P(S([(152,101),(160,85),(175,74),(187,72),(193,80),(179,83),(164,92),(157,106)]),C["wig_light"]),
              P(S([(165,128),(170,108),(183,99),(196,95),(201,108),(193,112),(182,118),(174,135)]),C["wig_light"]),
              P(S([(209,74),(224,76),(235,89),(240,103),(234,119),(226,114),(222,95),(213,89)]),C["wig_shadow"]),
              P(S([(209,75),(222,76),(232,87),(235,98),(229,96),(222,87),(211,84)]),C["wig_light"]),
              L([(198,83),(196,92),(200,103),(204,111)],C["wig_dark"],1.7),
              L([(154,119),(160,103),(173,93),(186,89)],C["wig_mid"],1.8),
              L([(172,127),(182,112),(193,107)],C["wig_mid"],1.4),
              L([(212,89),(222,99),(224,112)],C["wig_dark"],1.45),
          ],width=3.4)
    # The curls have thick crescent bodies and recessed inner turns. Their
    # shared silhouette overlaps the crown and hanging wig; they are not
    # detached disks with spiral icons painted on top.
    for idx,(x,y,rx,ry) in enumerate(((161,143,15.5,14.8),(158,166,15.5,14.5),(159,188,14.5,14.0))):
        def at(pts):
            return [(x+a*rx,y+b*ry) for a,b in pts]
        d=S(at([(-.90,-.60),(-.40,-.98),(.28,-.97),(.88,-.61),(1,.14),(.66,.81),(-.05,1),(-.76,.64),(-1,.04)]))
        piece(f"wig_curl_{idx}","head",67+idx*.1,d,C["wig_shadow"],[
            P(S(at([(-.76,-.46),(-.32,-.82),(.29,-.79),(.73,-.43),(.69,.17),(.34,.58),(-.25,.57),(-.51,.31),(-.44,-.13),(-.13,-.32),(.25,-.20),(.35,.05),(.17,.25),(-.07,.16),(.05,-.02),(-.08,-.10),(-.25,.10),(-.19,.39),(.26,.43),(.59,.14),(.55,-.37),(.05,-.58),(-.48,-.43)])),C["wig"]),
            L(at([(-.76,-.41),(-.28,-.73),(.31,-.66),(.64,-.39),(.61,.11)]),C["wig_light"],2.6),
            L(at([(.73,.22),(.40,.65),(-.20,.64),(-.53,.29),(-.44,-.14),(-.13,-.33),(.25,-.20),(.35,.05),(.16,.23),(-.06,.15)]),C["wig_dark"],1.65),
        ],width=2.6)
    # Every expression has the same layout. Eye anatomy (right/left) describes
    # the character, and near/far describe relative camera depth: the NEAR eye
    # is canvas-left and larger, the FAR eye is canvas-right, by the nose.
    nx, ny = NEAR_EYE
    fx, fy = FAR_EYE
    brow = C["wig_dark"]

    def whites(near_h=1.12, far_h=1.12):
        """The two eyes, open: white, iris, catchlight, and the heavy upper lid."""
        return [
            P(S([(nx - 7.8, ny + 1), (nx - 3.8, ny - 2.8 * near_h), (nx + 2.2, ny - 3.4 * near_h), (nx + 7.7, ny), (nx + 2.2, ny + 3.6 * near_h), (nx - 3.8, ny + 3.6 * near_h)]), C["linen"], INK, 1.3),
            E(nx + 1.8, ny + 0.2, 3.2, 3.3, C["eye"]),
            E(nx + 2.6, ny - 0.8, 0.8, 0.8, C["linen"]),
            L([(nx - 8.8, ny + 0.6), (nx - 3.8, ny - 3.6 * near_h), (nx + 2.2, ny - 4.2 * near_h), (nx + 8.6, ny - 0.4)], INK, 2.4),
            P(S([(fx - 4.8, fy + 0.1), (fx - 1.8, fy - 2.9 * far_h), (fx + 2.2, fy - 2.5 * far_h), (fx + 4.6, fy + 0.3), (fx + 1.2, fy + 2.9 * far_h), (fx - 2.8, fy + 2.9 * far_h)]), C["linen"], INK, 1.2),
            E(fx + 1.0, fy + 0.1, 2.2, 2.5, C["eye"]),
            E(fx + 1.6, fy - 0.7, 0.6, 0.6, C["linen"]),
            L([(fx - 5.4, fy - 0.1), (fx - 1.8, fy - 3.5 * far_h), (fx + 2.6, fy - 3.1 * far_h), (fx + 5.0, fy - 0.1)], INK, 2.0),
        ]

    def brows(near, far, near_w=3.6, far_w=3.0):
        """The two brows: each a list of points from its own eye's centre."""
        return [L([(nx + x, ny + y) for x, y in near], brow, near_w), L([(fx + x, fy + y) for x, y in far], brow, far_w)]

    bag = L([(nx - 4.8, ny + 6.4), (nx + 1.2, ny + 7.4), (nx + 6.2, ny + 5.4)], C["skin_dark"], 1.3)
    crease = L([(217.6, 131), (218.2, 135)], C["skin_dark"], 1.3)

    swap("eye_angry", "head", 71, [
        *whites(0.7, 0.75),
        *brows([(-11, -13.5), (-2, -10.5), (9.5, -4.5)], [(-6, -4.2), (0, -8.6), (6, -10.8)], 4.0, 3.3),
        bag, crease,
        L([(216, 129), (217, 133.6)], C["skin_dark"], 1.3),
    ], "eye.angry")
    swap("eye_open", "head", 71, [
        *whites(),
        *brows([(-10.8, -12), (-1.8, -11.5), (9.2, -7)], [(-5.8, -6.3), (0.2, -9.8), (6.2, -9.8)]),
        L([(nx - 6.8, ny - 5.4), (nx + 1.2, ny - 7.2), (nx + 7.2, ny - 4.8)], C["skin_dark"], 1.4),
        bag, crease,
    ], "eye.open", True)
    swap("eye_surprised", "head", 71, [
        E(nx, ny - 0.4, 7.4, 6.6, C["linen"], INK, 1.9),
        E(nx + 1.2, ny - 0.2, 2.5, 2.8, C["eye"]),
        E(nx + 1.9, ny - 1.1, 0.75, 0.75, C["linen"]),
        E(fx, fy - 0.4, 4.6, 5.2, C["linen"], INK, 1.7),
        E(fx + 0.8, fy - 0.2, 1.9, 2.2, C["eye"]),
        E(fx + 1.3, fy - 0.9, 0.55, 0.55, C["linen"]),
        *brows([(-10, -13), (-1, -16.5), (9, -13.5)], [(-5.6, -13), (0.2, -15.4), (5.6, -13.2)], 3.2, 2.8),
    ], "eye.surprised")
    swap("eye_shut", "head", 71, [
        L([(nx - 8.2, ny - 0.2), (nx - 0.4, ny + 3.2), (nx + 8.0, ny - 0.2)], INK, 2.5),
        L([(fx - 5.0, fy - 0.2), (fx, fy + 2.4), (fx + 4.6, fy - 0.2)], INK, 2.0),
        *brows([(-10.8, -11), (-1.8, -11.2), (9.2, -6.4)], [(-5.8, -5.8), (0.2, -9.2), (6.2, -9.6)]),
        L([(nx - 8.4, ny + 1.4), (nx - 11, ny + 3.6)], INK, 1.4),
        crease,
    ], "eye.shut")
    swap("eye_dead", "head", 71, [
        L([(nx - 5.4, ny - 5.0), (nx + 5.4, ny + 5.0)], INK, 2.6),
        L([(nx - 5.4, ny + 5.0), (nx + 5.4, ny - 5.0)], INK, 2.6),
        L([(fx - 3.4, fy - 3.8), (fx + 3.4, fy + 3.8)], INK, 1.9),
        L([(fx - 3.4, fy + 3.8), (fx + 3.4, fy - 3.8)], INK, 1.9),
        *brows([(-10, -11), (-1, -11.6), (9, -10.4)], [(-5.6, -9.6), (0.2, -10.6), (5.8, -10)], 3.2, 2.8),
    ], "eye.dead")
    near_spiral = [(-7, 0), (-4, -6), (2, -7), (8, -4), (8, 3), (3, 7), (-3, 6), (-5, 2), (-2, -3), (4, -2), (4, 3), (1, 4), (-1, 1), (0, -1)]
    far_spiral = [(-4, 0), (-2, -4), (2, -4.5), (5, -1.5), (4.5, 3), (1, 5), (-2, 2), (-1, -1), (2, -1), (2, 1), (0, 1.5)]
    swap("eye_dizzy", "head", 71, [
        L([(nx + x * 0.78, ny + y * 0.78) for x, y in near_spiral], INK, 2.3),
        L([(fx + x * 0.86, fy + y * 0.86) for x, y in far_spiral], INK, 1.8),
        *brows([(-10, -11.5), (-1, -13.5), (9, -11)], [(-5.6, -10.4), (0.2, -12), (5.8, -10.6)], 3.2, 2.8),
    ], "eye.dizzy")

    lip = L([(220, 178.4), (226, 178)], C["skin_dark"], 1.5)
    swap("mouth_closed", "head", 72, [L([(216.6,175.8), (222.6,173.4), (228.4,173.8)], INK, 2.2), lip], "mouth.closed", True)
    swap("mouth_smile", "head", 72, [L([(217,173.4), (222.5,175.8), (229.4,172.4)], INK, 2.2), lip], "mouth.smile")
    swap("mouth_open", "head", 72, [
        P(S([(217.5,171.6), (229,170.8), (230,175.4), (227,181.4), (220.6,181.6), (217.2,176.4)]), C["mouth"], INK, 2.0),
        P(S([(219.6,172), (228.4,171.5), (228.4,174.4), (219.8,174.8)]), C["tooth"]),
    ], "mouth.open")
    swap("mouth_wavy", "head", 72, [L([(216,175.2), (219.5,172.6), (223,175.6), (226.5,172.6), (230,175)], INK, 2.3)], "mouth.wavy")
    swap("mouth_grit", "head", 72, [
        P(S([(217.4,171.6), (230,171), (230,177), (218.4,177.8)]), C["tooth"], INK, 2.0),
        L([(218.6,174.5), (229.6,174.2)], C["mouth"], 1.1),
    ], "mouth.grit")

    # Front arm and quill
    piece("near_arm_upper", "near_arm_u", 78,
          S([(208,206), (225,204), (239,220), (252,240), (256,254), (247,268), (237,265), (224,244), (207,224)]),
          C["coat"], [
              P(S([(211,219),(220,226),(233,244),(240,260),(246,265),(238,264),(224,244),(210,229)]),C["coat_dark"]),
              P(S([(220,209),(231,218),(245,239),(250,250),(247,256),(240,246),(227,224)]), C["coat_light"]),
              L([(215,215),(225,218),(232,226)],C["coat_edge"],1.65),
              L([(237,259), (252,255)], C["gold_dark"], 2.0),
          ], width=3.4)
    piece("near_arm_lower", "near_arm_l", 79,
          S([(244,251), (261,254), (265,247), (269,231), (276,220), (270,210), (259,212), (253,230)]),
          C["coat"], [
              P(S([(247,253),(254,256),(263,237),(267,224),(263,219),(254,239)]),C["coat_dark"]),
              P(S([(259,248),(264,238),(271,219),(267,215),(263,228)]),C["coat_light"]),
              L([(261,220), (273,223)], C["gold"], 2.5),
          ], width=3.4)
    piece("near_cuff", "near_arm_l", 80,
          S([(257,212),(271,213),(280,222),(273,236),(260,233),(254,224)]),
          C["linen"], [P(S([(256,219),(260,224),(267,229),(275,228),(272,234),(261,232)]),C["linen_dark"]),L([(261,217),(271,219)],C["wig_light"],2.4),L([(260,225),(273,228)],C["wig_dark"],1.3)], width=2.2)
    # A broad white goose quill with a split metal nib, swept vane and
    # restrained barbs. Keep the original shaft axis and grip socket so the
    # hit geometry and existing arm orientations do not drift.
    piece("quill", "near_hand", 82,
          S([(264,232),(273,211),(275,192),(280,173),(288,156),(296,141),(307,118),(316,109),(315,128),(317,143),(311,158),(303,171),(293,185),(283,200),(275,221),(270,237)]),
          C["feather"], [
              P(S([(271,217),(279,194),(284,174),(295,155),(307,129),(315,115),(310,141),(305,154),(296,170),(283,198)]),C["wig_light"]),
              P(S([(276,208),(284,193),(296,177),(308,160),(315,143),(315,134),(310,144),(302,159),(291,175),(281,198)]),C["wig_shadow"]),
              L([(267,232),(280,195),(294,162),(311,119)],C["shaft"],2.4),
              L([(280,194),(277,184)],C["feather_line"],1.4),
              L([(285,182),(282,172)],C["feather_line"],1.5),
              L([(290,171),(289,159)],C["feather_line"],1.4),
              L([(296,159),(295,148)],C["feather_line"],1.3),
              L([(300,150),(310,144)],C["feather_line"],1.3),
              L([(293,167),(303,160)],C["feather_line"],1.35),
              L([(287,182),(295,176)],C["feather_line"],1.35),
              P(poly([(265,229),(271,231),(269,238),(263,241),(263,234)]),C["gold_dark"],INK,1.5),
              L([(265,232),(268,233)],C["gold_light"],1.2),
          ],width=2.7,extra=' data-rig-opacity="prop.quill" data-rig-default="1"')
    piece("near_hand_fist", "near_hand", 84,
          S([(258,216),(264,213),(268,209),(274,211),(280,213),(283,220),(279,227),(273,231),(264,231),(258,226)]),
          C["skin"], [
              P(S([(260,221),(266,225),(273,225),(280,221),(278,227),(272,230),(263,229)]),C["skin_dark"]),
              P(S([(264,214),(270,211),(276,214),(274,218),(269,218),(266,221),(261,220)]), C["skin_light"]),
              L([(273,218),(279,221)], C["skin_dark"], 1.35),
              L([(270,222),(276,225)], C["skin_dark"], 1.25),
              L([(263,222),(267,224),(267,228)], C["skin_dark"], 1.4),
          ], width=2.3)

    swap("dizzy_stars", "star_halo", 96,
         [P(star(x, y, r), C["gold"], INK, 2.0)
          for x, y, r in ((154, 66, 13), (208, 45, 15), (255, 79, 12))], "fx.stars")
    swap("flying_apple", "head", 97, [
        E(277,157,11,10,C["apple"],INK,2.4),
        E(273,153,3.0,2.5,C["skin_light"]),
        L([(278,148), (280,142)], INK, 1.8),
        P(S([(280,143), (291,139), (286,148)]), C["leaf"], INK, 1.3),
    ], "prop.apple")

    source = svg.document(
        size=(W, H), design="gnu-ton-scholar-v4-tailored-peruke",
        layer_id="scholar-three-quarter", label="GNU-ton Scholar - Three Quarter",
        comment=["<!-- A programmatic SVG: Editable articulated scholar: tailored coat, layered peruke, Principia and quill. -->"],
        joints=svg.joints_layer(J),
    )
    return annotate_for_inkscape(source)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=DEST)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(draw(), encoding="utf8")
    print(f"wrote {args.output} ({len(svg.PARTS)} independently addressable SVG part layers)")


if __name__ == "__main__":
    main()
