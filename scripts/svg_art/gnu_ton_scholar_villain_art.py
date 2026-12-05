#!/usr/bin/env python3
"""Programmatically author GNU-ton's scholar as a clean, flat SVG rig.

The body is simple editable geometry: few nodes, flat colour, an ink outline,
continuous breeches between torso and legs, hip-mounted coat skirts,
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
    "pants_light": "#62506e",
    "pants_dark": "#292237",
    "pants_mid": "#483b52",
    "stocking_sh": "#c1b6a6",
    "stocking_light": "#fff9eb",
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
    "far_hip": (174, 320), "far_knee": (177, 379), "far_ankle": (163, 434),
    "near_hip": (204, 322), "near_knee": (222, 381), "near_ankle": (214, 434),
    "tail_far": (164, 303), "tail_far_tip": (148, 393),
    "tail_near": (209, 304), "tail_near_tip": (190, 397),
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



# Canonical unforeshortened eye. Local x increases from the outer corner
# towards the nose. A negative horizontal scale reflects the same anatomy
# for the opposite frontal eye; gaze is a local displacement of the iris.
NEUTRAL_BROW = ((-10.8, -12), (-1.8, -11.5), (9.2, -7))


def scholar_eye_open(x, y, horizontal=1.0, aperture=1.12, gaze=1.8):
    def at(points):
        return [(x + horizontal*a, y+b) for a,b in points]
    return [
        P(S(at([(-7.8,1),(-3.8,-2.8*aperture),(2.2,-3.4*aperture),
                (7.7,0),(2.2,3.6*aperture),(-3.8,3.6*aperture)])),C["linen"],INK,1.3),
        E(x+horizontal*gaze,y+.2,3.2*abs(horizontal),3.3,C["eye"]),
        E(x+horizontal*gaze+.8,y-.8,.8,.8,C["linen"]),
        L(at([(-8.8,.6),(-3.8,-3.6*aperture),(2.2,-4.2*aperture),(8.6,-.4)]),INK,2.4),
    ]


def scholar_rolled_curl(name, x, y, rx, ry, z, horizontal=1):
    """One rolled peruke lock, shared by frontal, rear and oblique art."""
    def at(pts):
        return [(x+horizontal*a*rx,y+b*ry) for a,b in pts]
    d=S(at([(-.90,-.60),(-.40,-.98),(.28,-.97),(.88,-.61),(1,.14),(.66,.81),(-.05,1),(-.76,.64),(-1,.04)]))
    piece(name,"head",z,d,C["wig_shadow"],[
        P(S(at([(-.76,-.46),(-.32,-.82),(.29,-.79),(.73,-.43),(.69,.17),(.34,.58),(-.25,.57),(-.51,.31),(-.44,-.13),(-.13,-.32),(.25,-.20),(.35,.05),(.17,.25),(-.07,.16),(.05,-.02),(-.08,-.10),(-.25,.10),(-.19,.39),(.26,.43),(.59,.14),(.55,-.37),(.05,-.58),(-.48,-.43)])),C["wig"]),
        L(at([(-.76,-.41),(-.28,-.73),(.31,-.66),(.64,-.39),(.61,.11)]),C["wig_light"],2.6),
        L(at([(.73,.22),(.40,.65),(-.20,.64),(-.53,.29),(-.44,-.14),(-.13,-.33),(.25,-.20),(.35,.05),(.16,.23),(-.06,.15)]),C["wig_dark"],1.65),
    ],width=2.6)


def along_joint(a, b):
    """Normalized longitudinal coordinate, transverse offset in design px.

    Negative transverse offsets face forward on a descending leg. Each
    adjoining segment overlaps its joint instead of ending at the marker.
    """
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx, dy)
    nx, ny = -dy/length, dx/length
    return lambda t, w: (a[0]+t*dx+w*nx, a[1]+t*dy+w*ny)


def coat_upper_sleeve(side, shoulder, elbow, z, radius):
    """A tailored sleeve with a continuous cloth shoulder instead of a joint ring.

    The cap's outline is an underlay on the SAME upper-arm bone, below the
    torso. Its fill and the distal outline still obey the ordinary arm depth.
    Thus only the exposed cap is inked; overlapping blue fabric covers the
    ink at the armhole, including when the arm swings through a guard. Both
    strokes use runs of one closed spline, so they meet without a corner.
    """
    q = along_joint(shoulder, elbow)
    def points(pts):
        return [q(t, w*radius) for t,w in pts]
    def d(pts):
        return S(points(pts))
    # Round cap centred on the shoulder pivot; enough material above the
    # pivot to stay inside the jacket as the sleeve rotates. The sleeve
    # tapers toward the elbow, with overlap underneath the forearm.
    outline = points([(-.26,0),(-.21,-.62),(-.09,-.93),(.12,-1),
                      (.40,-.96),(.74,-.82),(1.07,-.70),(1.15,0),
                      (1.07,.70),(.74,.82),(.40,.96),(.12,1),
                      (-.09,.93),(-.21,.62)])
    # The proximal arc has no hard line inside the torso. Only its portion
    # beyond the combined silhouette survives the later fabric fills.
    decoration(side+"_shoulder_ink",side+"_arm_u",38.5,
               [P(svg.smooth_run(outline,10,8),"none",INK,4.0)])
    fill = S(outline)
    # Light and shadow are inset and tapered at the shoulder: do not draw a
    # second closed dark shape around the root. The shared blue base remains
    # continuous with torso_coat in all three views.
    details = [P(fill,C["coat"]),
               P(svg.smooth_run(outline,4,6),"none",INK,3.2),
               P(d([(.045,-.35),(.18,-.58),(.39,-.67),(.69,-.53),(.96,-.36),
                    (.83,-.12),(.43,-.18),(.18,-.23)]),C["coat_light"]),
               P(d([(.16,.58),(.35,.73),(.68,.64),(1.04,.51),(.91,.19),
                    (.54,.30),(.32,.38)]),C["coat_dark"]),
               L(points([(.22,-.53),(.35,-.59),(.50,-.55)]),C["coat_edge"],1.15),
               L(points([(.81,.22),(.91,.43),(1.02,.49)]),C["coat_mid"],1.5)]
    decoration(side+"_arm_upper",side+"_arm_u",z,details)


def trousers(side, z):
    near = side == "near"
    q = along_joint(J[side+"_hip"], J[side+"_knee"])
    width = 1.0 if near else 0.88
    def d(points):
        return S([q(t, w*width) for t,w in points])
    name = side+"_breeches"
    piece(name, side+"_leg_u", z,
          d([(-.18,-8),(-.09,-16),(.25,-17),(.62,-14),(.94,-11),(1.12,-8),(1.18,2),(1.09,11),(.77,12),(.39,15),(.05,16),(-.16,9)]),
          C["pants"] if near else C["pants_dark"], [
              P(d([(-.04,8),(.25,14),(.65,10),(.96,8),(1.10,3),(1.06,8),(.76,11),(.38,14),(.04,15)]),C["pants_dark"]),
              P(d([(-.04,-11),(.26,-13),(.57,-10),(.84,-7),(.99,-3),(.72,-2),(.44,-5),(.13,-5)]),C["pants_light"] if near else C["pants_mid"]),
              P(d([(.82,-10),(.94,-11),(1.10,-7),(1.14,3),(1.08,10),(.96,9),(.98,-1)]),C["pants_mid"]),
              L([q(.99,-8*width),q(1.04,0),q(1.03,8*width)],C["pants_dark"],1.7),
          ],width=3.0)


def stocking(side, z):
    near = side == "near"
    q = along_joint(J[side+"_knee"], J[side+"_ankle"])
    width = 1.0 if near else .89
    def d(points):
        return S([q(t,w*width) for t,w in points])
    piece(side+"_shin",side+"_leg_l",z,
          d([(-.13,-9),(.08,-11),(.30,-12),(.53,-9),(.88,-7),(1.13,-7),(1.14,6),(.92,7),(.54,9),(.32,12),(.06,10),(-.13,8)]),
          C["stocking"] if near else C["linen_dark"], [
              P(d([(-.06,5),(.21,10),(.48,8),(.84,5),(1.10,5),(1.12,-1),(.77,1),(.45,3),(.20,4)]),C["stocking_sh"]),
              P(d([(.05,-6),(.25,-8),(.53,-6),(.86,-4),(1.08,-3),(.97,-1),(.51,-2),(.23,-3)]),C["stocking_light"] if near else C["linen"]),
              L([q(.13,-8*width),q(.19,0),q(.13,8*width)],C["stocking_sh"],1.4),
          ],width=2.8)


def shoe(side, key, z):
    near = side == "near"
    x,y=J[side+"_ankle"]
    w=1.0 if near else .91
    def q(a,b): return (x+a*w,y+b)
    def d(points): return S([q(a,b) for a,b in points])
    # heel, instep, rounded toe, and flat sole. Both soles share GROUND_Y.
    piece(key,side+"_foot",z,
          d([(-11,-9),(-4,-12),(6,-9),(14,-3),(27,0),(37,4),(39,10),(34,12),(-12,12),(-15,7),(-14,-3)]),C["boot"],[
              P(d([(-9,-5),(-3,-9),(5,-6),(15,1),(27,3),(31,6),(12,5),(2,1),(-9,2)]),C["boot_light"]),
              P(poly([q(-3,-9),q(10,-6),q(9,3),q(-4,0)]),C["gold"],INK,1.4),
              P(poly([q(0,-6),q(7,-4),q(6,0),q(-1,-2)]),C["boot"]),
              L([q(-11,9),q(10,9),q(34,9)],INK,1.7),
          ],width=3.0)


def draw():
    svg.configure(dx=44, dy=32, ink=INK, ow=1.55, colors=C)

    # Rear leg and a long, gravity-hung back skirt. The hips, not the
    # torso lean, own the cloth roots. The front opening shows the breeches.
    stocking("far", 12)
    trousers("far", 13)
    shoe("far", "far_foot_art", 14)
    piece("far_coat_tail", "tail_far", 9,
          S([(156,294),(181,298),(185,316),(177,345),(167,368),(161,390),(151,398),(132,397),(121,390),(131,375),(141,340),(147,314)]),
          C["coat_dark"], [
              P(S([(156,303),(171,308),(169,336),(157,363),(148,389),(135,392),(129,388),(141,363),(150,332)]),C["coat_mid"]),
              L([(125,388),(135,394),(151,394),(159,388)],C["gold_dark"],2.3),
              L([(154,319),(149,345),(138,376)],C["coat"],2.4),
          ],width=3.0)
    # Both skirts fall behind the legs: the nearer panel overlaps the far
    # skirt, not the far knee, so the full leg anatomy remains readable.
    piece("near_coat_tail", "tail_near", 10,
          S([(190,293),(216,296),(225,310),(220,331),(211,351),(207,371),(207,387),(200,397),(182,403),(162,397),(150,389),(161,369),(171,343),(181,321)]),
          C["coat"], [
              P(S([(191,304),(198,309),(188,335),(175,365),(164,388),(179,397),(163,393),(156,387),(172,354),(181,330)]),C["coat_dark"]),
              P(S([(208,302),(220,311),(215,334),(205,356),(201,376),(202,386),(194,394),(186,394),(189,370),(198,343)]),C["coat_light"]),
              L([(154,388),(165,395),(183,399),(199,393),(204,387)],C["gold"],2.4),
              L([(203,329),(194,351),(187,378)],C["coat_edge"],1.7),
          ],width=3.0)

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
    # Book arm and props. The upper sleeve must remain visible when the
    # elbow crosses the chest. Leave a depth interval (46.5..52.5) for
    # the complete quill arm during book-presentation clips. The book arm
    # never changes depth; its wrist, cuff and fingers always agree.
    coat_upper_sleeve("far", J["far_shoulder"], J["far_elbow"], 46.2, 11.5)
    piece("far_arm_lower", "far_arm_l", 53,
          S([(136,255), (154,261), (151,311), (132,313), (129,305), (131,277)]),
          C["coat"], [
              P(S([(141,270), (149,272), (143,302), (135,304)]), C["coat_light"]),
              L([(133,298), (146,302)], C["gold"], 2.4),
          ], width=3.4)
    piece("far_cuff", "far_arm_l", 54,
          S([(128,299), (146,302), (145,315), (134,321), (125,314)]),
          C["linen"], [L([(129,309), (143,310)], C["linen_dark"], 1.4)], width=2.2)
    # The book and its visible gripping fingers all share the same wrist
    # transform. Closed cover and open spread meet the same grip at (139,300).
    # The paper never paints over the fingers. The closed book is held at its
    # lower fore-edge, rather than suspended from the middle of an unseen fist.
    piece("principia_open_cover", "far_hand", 55.2,
          S([(99,258),(133,267),(139,272),(174,258),(177,300),(140,319),(99,303)]),
          C["book"],[L([(139,272),(140,316)],C["gold"],2.1)],width=2.6,
          extra=' data-rig-opacity="prop.book_open"')
    piece("principia_open_left", "far_hand", 55.4,
          S([(102,259),(128,265),(138,275),(138,309),(127,302),(103,297)]),C["paper"],[
              L([(109,273),(129,280)],C["gold_dark"],1.4),
              L([(109,281),(129,288)],C["gold_dark"],1.1),
              L([(109,289),(129,296)],C["gold_dark"],1.1),
          ],width=2.0,extra=' data-rig-opacity="prop.book_open"')
    piece("principia_open_right", "far_hand", 55.6,
          S([(140,275),(146,267),(172,259),(173,295),(150,307),(140,309)]),C["linen"],[
              L([(147,279),(166,271)],C["gold_dark"],1.4),
              L([(147,287),(166,279)],C["gold_dark"],1.1),
              L([(147,295),(166,287)],C["gold_dark"],1.1),
          ],width=2.0,extra=' data-rig-opacity="prop.book_open"')
    piece("principia_book", "far_hand", 56,
          S([(99,240),(137,238),(149,247),(154,309),(150,318),(104,320),(98,313)]),
          C["book"],[
              P(poly([(139,244),(149,246),(157,308),(151,314),(145,310)]),C["paper"],INK,1.3),
              L([(148,253),(152,295),(154,307)],C["linen_dark"],1.1),
              P(S([(104,245),(135,244),(143,250),(148,309),(106,314)]),C["book_light"]),
              P(S([(103,245),(112,246),(116,313),(106,316),(101,310)]),C["book"]),
              P(poly([(114,251),(135,250),(142,304),(117,308)]),"none",C["gold"],1.65),
              E(128,278,9,13,"none",C["gold"],1.7,rot=-18),
              E(128,278,3.0,3.0,C["gold_light"]),
              E(134,268,2.3,2.3,C["gold_light"]),
              L([(118,257),(132,256)],C["gold_light"],1.6),
              L([(121,300),(139,299)],C["gold"],1.35),
              L([(103,253),(112,253)],C["gold_dark"],2.0),
              L([(105,305),(115,305)],C["gold_dark"],2.0),
          ],width=2.7,extra=' data-rig-opacity="prop.book" data-rig-default="1"')
    piece("far_hand_fist", "far_hand", 56.8,
          S([(134,295),(142,294),(150,295),(155,300),(152,307),(146,313),(137,315),(128,311),(125,305),(128,299)]),
          C["skin"],[
              P(S([(128,305),(135,310),(143,310),(152,303),(150,309),(144,314),(135,314),(129,311)]),C["skin_dark"]),
              P(S([(131,299),(137,296),(145,296),(148,299),(142,302),(134,304),(130,307)]),C["skin_light"]),
              L([(138,304),(147,305),(151,302)],C["skin_dark"],1.3),
              L([(135,308),(143,310),(148,307)],C["skin_dark"],1.2),
          ],width=2.2)

    # Core body with explicit pelvis bridge.
    piece("neck_base", "torso", 36,
          S([(180,161), (204,160), (205,199), (180,207), (173,195)]),
          C["skin"], [P(S([(180,178), (191,179), (190,201), (179,199)]), C["skin_dark"])], width=2.6)
    piece("torso_coat", "torso", 40,
          S([(151,210),(168,191),(205,192),(224,205),(229,227),(225,258),(223,294),(215,313),(205,317),(177,313),(155,306),(151,280),(148,244)]),
          C["coat"], [
              P(S([(150,222),(162,213),(164,261),(164,290),(178,313),(174,319),(156,305),(151,276)]),C["coat_dark"]),
              P(S([(211,206),(222,217),(223,242),(217,286),(207,307),(204,278),(209,250)]),C["coat_light"]),
              L([(155,268),(160,291),(165,299)],C["coat_mid"],2.1),
              L([(217,258),(213,278),(211,293)],C["coat_edge"],1.3),
          ], width=3.9)
    # Breeches seat: continuous with the two thighs. No separate red
    # belt/hip plate. The torso and waistcoat cover the top of the seat.
    piece("pelvis_panel", "pelvis", 11,
          S([(165,292),(192,291),(216,296),(222,309),(218,326),(205,334),(193,329),(181,334),(166,327),(159,314)]),
          C["pants"],[
              P(S([(163,300),(176,296),(181,318),(187,327),(180,332),(165,325),(160,315)]),C["pants_dark"]),
              P(S([(194,297),(211,300),(216,312),(211,325),(203,330),(198,324)]),C["pants_mid"]),
              L([(193,313),(192,322),(191,329)],C["pants_dark"],1.6),
          ],width=1.6)
    piece("waistcoat", "torso", 42,
          S([(178,203),(201,203),(213,226),(209,273),(208,300),(202,323,True),(193,313,True),(181,323,True),(173,299),(171,239)]),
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

    # Front leg overlaps the pelvis and skirt, which never inherits knee rotation.
    stocking("near", 16)
    trousers("near", 17)
    shoe("near", "near_shoe", 18)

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
              # The ear remains anatomically present beneath the front rolls.
              E(174,148.5,4.8,7.4,C["skin"],INK,2.0),
              L([(174,144.8), (176,148.5), (174,152.4)], C["skin_dark"], 1.4),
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
    # Move the front rolls up and towards the temple, covering the ear
    # as in the frontal drawing. The lower roll follows the jaw rather
    # than hanging off the outside of the cheek.
    for idx,(x,y,rx,ry) in enumerate(((168,138,15.5,14.8),(166.5,160,15.5,14.5),(164,182,14.5,14.0))):
        scholar_rolled_curl(f"wig_curl_{idx}",x,y,rx,ry,67+idx*.1)
    # Every expression has the same layout. Eye anatomy (right/left) describes
    # the character, and near/far describe relative camera depth: the NEAR eye
    # is canvas-left and larger, the FAR eye is canvas-right, by the nose.
    nx, ny = NEAR_EYE
    fx, fy = FAR_EYE
    brow = C["wig_dark"]

    def whites(near_h=1.12, far_h=1.12):
        """The two eyes, open: white, iris, catchlight, and the heavy upper lid."""
        return [
            *scholar_eye_open(nx,ny,aperture=near_h),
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
        *brows(NEUTRAL_BROW, [(-5.8, -6.3), (0.2, -9.8), (6.2, -9.8)]),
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
    coat_upper_sleeve("near", J["near_shoulder"], J["near_elbow"], 78, 13.6)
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
        size=(W, H), design="gnu-ton-scholar-v5-draped-coat",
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
