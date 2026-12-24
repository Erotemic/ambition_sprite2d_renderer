#!/usr/bin/env python3
"""How Full Stack's SVG was first drawn (reference, not authority).

    uv run python scripts/svg_art/full_stack_art.py

Writes ``data/characters/full_stack/full_stack.svg``; the SVG owns the art
after this has run once. ``JOINTS`` says where each part turns and ``LAYERS``
lists the parts; ``scripts/build_full_stack_rig.py`` reads both and authors
the rows.

Who it is (the game's ``docs/planning/game/final-boss.md``): the
bossofthegame's agent at its largest, the giant whose shoulders he stands on.
A square robot built like a guitar amplifier stack, seen from the front: a
robot's head of the 1960s on top (a dark equipment housing with a warm
metal faceplate, round bulb eyes, a grille mouth, ear bolts and a pilot
light), on a short swivel seated in the amplifier chassis; the amp head is its
shoulders (a gold panel of knobs, two VU meters, and a flat deck), a 4x12
cabinet for a body, two short boxy legs, and two arms. A red electric bass
sits across the cabinet, with its neck past the left shoulder.

THE ART IS THE BODY. The numbers here are the game's (``npc_full_stack`` in
``character_catalog.ron``), at 1.25 world units to a frame pixel:

- the body box is ``BODY_BOX`` (the amp head, the cabinet and the legs; not
  the robot head, the arms or the guitar): 320 x 384 px, 400 x 480 world;
- its top (``TOP_Y``) is the robot's back, where the Boss stands: the amp
  head's top, its shoulders. The robot's head stands over the middle of it
  (``ROBOT_HEAD_BOX``, not in the body box), so the Boss stands on the right
  shoulder beside it;
- the encounter has a legacy walking polyline (``GUITAR_LINE``). The
  instrument's silhouette is authored independently of that approximation;
  its contours do not have to follow a walkable line.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _cel_profile_kit as K  # noqa: E402
from _cel_profile_kit import cel, ellipse, line, path, smooth  # noqa: E402


def capsule(a, b, r0, r1):
    """The kit's capsule, with ends that are round at the size of a giant."""
    return K.capsule(a, b, r0, r1, steps=32)


ROOT = HERE.parents[1]
OUT = ROOT / "ambition_sprite2d_renderer" / "data" / "characters" / "full_stack" / "full_stack.svg"
VIEW = "Full Stack - Front"
SIZE = (600, 520)
GROUND_Y = 500.0
CENTER_X = 300.0
#: World units for each frame pixel (the catalog's `WorldPerPixel`).
WORLD_PER_PX = 1.25

#: The body box: amp head top to the soles, the cabinet's sides.
BODY_BOX = (140.0, 116.0, 460.0, 500.0)
TOP_Y = BODY_BOX[1]
#: The robot's head over the middle of the top: x0, y0, x1, y1 of its box.
ROBOT_HEAD_BOX = (246.0, 26.0, 354.0, 98.0)
#: The two clear landing pads on the cabinet roof. The robot head is centered between them.
SHOULDER_PADS = ((140.0, 222.0), (378.0, 460.0))
#: Legacy encounter climbing polyline, not an instrument design constraint.
GUITAR_LINE = [(470.0, 430.0), (400.0, 372.0), (330.0, 340.0), (80.0, 150.0)]

PAL = dict(
    ink="#20191f",
    burgundy="#8d3844", burgundy_sh="#502630", burgundy_lt="#b75b60",
    brass="#c49a56", brass_sh="#805b38", brass_lt="#f0d69c",
    amber="#ffb64a", amber_lt="#fff0bd",
    tolex="#342e36", tolex_sh="#201c24", tolex_lt="#51454e",
    cloth="#3c3334", cloth_sh="#29242a", cloth_lt="#51434a",
    cone="#383037", cone_sh="#211d25", cone_lt="#57464b", cap="#80675b",
    gold="#d8b048", gold_sh="#a07c28", gold_lt="#f2d888",
    meter="#f4e8c0", needle="#c03030", glow="#ff4a3a",
    metal="#b4aaa0", metal_sh="#776e72", metal_lt="#e4d9c9", joint="#49404a",
    guitar="#b83d49", guitar_sh="#6e2835", guitar_lt="#e36d66",
    neck="#7a4a26", neck_sh="#52301a", fret="#d8d8d8", string="#f0f0e8",
    pick_guard="#f2ece0", chrome="#d8dce4",
)

#: Bass dimensions in instrument-local coordinates, independent of the
#: encounter's authored climbing polyline. The scale runs from bridge to nut.
BASS_HEEL = (323.95, 347.96)
BASS_NECK_DIRECTION = (-250.0, -190.0)
BASS_NUT = 256.0
BRIDGE_T = 114.0
STRING_OFFSETS = (-6.6, -2.2, 2.2, 6.6)


def bass_point(t, s):
    """Instrument-local coordinates: t toward the nut; s to the bass side."""
    a = BASS_HEEL
    b = (a[0]+BASS_NECK_DIRECTION[0], a[1]+BASS_NECK_DIRECTION[1])
    return K.along(a, b)(t, s)


BASS_FRET_COUNT = 20
# String numbers here run low to high (E, A, D, G), like the gauges drawn
# below. Pitch numbers use MIDI's scientific pitch convention.
BASS_OPEN_MIDI = (28, 33, 38, 43)


def fret_edge(fret):
    """Longitudinal position of the fret wire, with zero at the nut."""
    return -BRIDGE_T + (BASS_NUT+BRIDGE_T)*2**(-fret/12)


def fret_position(fret):
    """Finger-pad center inside the fret space, on the nut side of its wire."""
    if not 1 <= fret <= BASS_FRET_COUNT:
        raise ValueError(f"not a fretted note: {fret}")
    return .64*fret_edge(fret) + .36*fret_edge(fret-1)


def bass_string_offset(string, t):
    """Centerline of string 0=low E ... 3=G at longitudinal coordinate t."""
    if not 0 <= string < len(STRING_OFFSETS):
        raise ValueError(f"invalid bass string: {string}")
    s = STRING_OFFSETS[-1-string]
    return s*(1-.26*(t+BRIDGE_T)/(BASS_NUT+BRIDGE_T))


def bass_fret_contact(string, fret):
    t = fret_position(fret)
    return bass_point(t, bass_string_offset(string,t))


# The fretting hand approaches the neck from its negative-s (lower) side. Four
# knuckles spread along the neck; each finger has a separate proximal and
# distal hinge. Local hand coordinates are mirrored across the bass axis: the
# straight bind axes point across the strings toward positive bass s.
FRET_FINGERS = {
    "fret_index": (13.5, 10., 9.),
    "fret_middle": (4.5, 11., 9.),
    "fret_ring": (-4.5, 10.5, 8.5),
    "fret_pinky": (-13.5, 9.5, 7.5),
}
FRET_BASE_S = -8.0
FRET_WRIST_GAP = 23.0
FRET_REST_T = fret_position(8)-FRET_FINGERS["fret_index"][0]
FRET_REST_S = bass_string_offset(1,fret_position(8))-FRET_WRIST_GAP
FRET_WRIST = bass_point(FRET_REST_T,FRET_REST_S)


def fret_point(t,s):
    return bass_point(FRET_REST_T+t,FRET_REST_S-s)


FRET_JOINTS = {
    joint: fret_point(t,s)
    for name,(t,l1,_l2) in FRET_FINGERS.items()
    for joint,s in ((name,FRET_BASE_S),(name+"_tip",FRET_BASE_S-l1))
}


# The wrist is on the bass side of the strings near the pickup. The hand
# reaches across the strings, not along the face of the control knobs.
PICK_T = -43.0
PICK_S = 28.0
PICK_WRIST = bass_point(PICK_T, PICK_S)
PICK_ANGLE = math.degrees(math.atan2(-BASS_NECK_DIRECTION[0], BASS_NECK_DIRECTION[1]))
PICK_FINGER_BASES = {"pick_index": (14, 4.5), "pick_middle": (14, -3.5)}
ROBOT_EYES = {"eye_left": (276.0, 58.0), "eye_right": (324.0, 58.0)}


def pick_point(x, y):
    return K.xf(PICK_WRIST, PICK_ANGLE, [(x, y)])[0]


# Independently addressable music hardware, in authored frame coordinates.
SPEAKERS = {"speaker_ul": (222, 249), "speaker_ur": (378, 249),
            "speaker_ll": (222, 367), "speaker_lr": (378, 367)}
METERS = {"vu_left": (234, 160), "vu_right": (359, 160)}
VALVES = {"tube_left": (128, 373), "tube_right": (472, 373)}
MUSIC_JOINTS = {**SPEAKERS, **METERS, **VALVES, **ROBOT_EYES,
                "antenna_light": (300, 7), "volume_knob": (418, 151)}

#: Where the drawing's joints are (frame px).
JOINTS: Dict[str, Tuple[float, float]] = dict(
    pelvis=(300.0, 440.0),
    neck=(300.0, 176.0),
    robot_neck=(300.0, 110.0),
    far_shoulder=(140.0, 200.0), far_elbow=(104.0, 300.0), far_wrist=FRET_WRIST,
    near_shoulder=(460.0, 200.0), near_elbow=(505.0, 310.0), near_wrist=PICK_WRIST,
    guitar=(380.0, 390.0),
    far_hip=(215.0, 440.0), near_hip=(385.0, 440.0),
    **MUSIC_JOINTS,
    **FRET_JOINTS,
    **{name: pick_point(*xy) for name, xy in PICK_FINGER_BASES.items()},
)

#: Each bone: (parent, the joint it turns about). Parents first.
BONES = {
    "body": ("", "pelvis"),
    "torso": ("body", "pelvis"),
    "head": ("torso", "neck"),
    "robot_head": ("head", "robot_neck"),
    "guitar": ("torso", "guitar"),
    "far_arm_u": ("torso", "far_shoulder"),
    "far_arm_l": ("far_arm_u", "far_elbow"),
    "far_hand": ("far_arm_l", "far_wrist"),
    "near_arm_u": ("torso", "near_shoulder"),
    "near_arm_l": ("near_arm_u", "near_elbow"),
    "near_hand": ("near_arm_l", "near_wrist"),
    "far_leg": ("body", "far_hip"),
    "near_leg": ("body", "near_hip"),
    **{name: ("torso", name) for name in (*SPEAKERS, *VALVES)},
    **{name: ("head", name) for name in (*METERS, "volume_knob")},
    "antenna_light": ("robot_head", "antenna_light"),
    **{name: ("robot_head", name) for name in ROBOT_EYES},
    **{name: ("near_hand", name) for name in PICK_FINGER_BASES},
    **{bone: (parent,bone) for name in FRET_FINGERS
       for bone,parent in ((name,"far_hand"),(name+"_tip",name))},
}


def rect(x0, y0, x1, y1):
    return smooth([(x0, y0, True), (x1, y0, True), (x1, y1, True), (x0, y1, True)])


def bevel(x0, y0, x1, y1, cut=5):
    return K.poly([(x0 + cut, y0), (x1 - cut, y0), (x1, y0 + cut),
                   (x1, y1 - cut), (x1 - cut, y1), (x0 + cut, y1),
                   (x0, y1 - cut), (x0, y0 + cut)])


def bolt(x, y, r=2.6):
    return [ellipse(x, y, r, r, PAL["brass_lt"]),
            line([(x-r*.6, y+r*.4), (x+r*.6, y-r*.4)], PAL["brass_sh"], 1.0)]


def plate(sil, base="metal", items=(), **kw):
    return cel(sil, PAL[base], PAL[base + "_sh"], PAL[base + "_lt"], items, **kw)


def leg(x0, x1):
    cx = (x0 + x1) / 2
    out = plate(bevel(cx-23, 433, cx+23, 468, 4), "metal")
    out += plate(K.poly([(cx-29, 452), (cx+29, 452), (x1+6, 485), (x0-6, 485)]), "burgundy")
    out += plate(bevel(cx-19, 460, cx+19, 480, 3), "tolex",
                 [line([(cx-12, y), (cx+12, y)], PAL["cloth_lt"], 1.5) for y in (465, 470, 475)])
    out += plate(bevel(x0-11, 479, x1+11, 498.2, 6), "metal",
                 bolt(x0-3, 488) + bolt(x1+3, 488))
    out += cel(rect(x0-10, 493, x1+10, 498.2), PAL["tolex_sh"], None, None, width=2)
    return out


def speaker_mount(cx, cy):
    """Fixed basket, retaining ring, mounting screws and dark backing."""
    out = [ellipse(cx, cy, 58, 58, PAL["brass_sh"]),
           ellipse(cx, cy, 55, 55, PAL["brass"]),
           ellipse(cx, cy, 51, 51, PAL["cone_sh"]),
           ellipse(cx, cy, 47, 47, PAL["cone_lt"])]
    for dx, dy in ((0,-54),(54,0),(0,54),(-54,0)):
        out += bolt(cx+dx, cy+dy, 1.7)
    return out


def speaker_cone(cx, cy):
    """Moving diaphragm/dustcap, with room inside the stationary surround.

    In front projection depth excursion is suggested by a small squash,
    rather than moving the mounting hardware or the cabinet.
    """
    return [ellipse(cx, cy, 44, 44, PAL["cone"]),
            ellipse(cx, cy, 35, 35, PAL["cone_sh"]),
            ellipse(cx, cy, 32, 32, PAL["cone"]),
            ellipse(cx, cy, 16, 16, PAL["cone_sh"]),
            ellipse(cx, cy, 13, 13, PAL["cap"]),
            path(smooth([(cx-10,cy-4),(cx-5,cy-10),(cx+5,cy-9)], closed=False),
                 "none", PAL["metal_lt"], 1.8)]


def cabinet():
    """Four visible cones and a recessed grille, with brass cabinet corners."""
    out = plate(rect(140, 176, 460, 442), "tolex", s=(10,-4))
    out += plate(bevel(151, 184, 449, 432, 7), "brass")
    weave = [line([(156,y), (444,y)], PAL["cloth_lt"], .8) for y in range(190,429,6)]
    weave += [line([(x,188),(x,428)], PAL["cloth_sh"], .9) for x in range(158,445,7)]
    out += plate(bevel(157, 190, 443, 426, 5), "cloth", weave)
    for cx, cy in SPEAKERS.values():
        out += speaker_mount(cx, cy)
    for x in (140,440):
        for y in (176,422):
            out += plate(bevel(x,y,x+20,y+20,3), "brass", bolt(x+10,y+10))
    out += plate(bevel(272, 193, 328, 207, 3), "brass",
                 [line([(280,200),(320,200)], PAL["brass_sh"], 2.2)])
    return out


def head():
    """The amplifier controls and a rigid, level landing deck.

    The center of the roof now includes a recessed neck socket and trim so the
    robot head feels mounted into the amplifier chassis instead of floating
    above it. The shoulder pads remain clear and level."""
    # The outline of the roof is at TOP_Y. There is no handle, tube or arm
    # joint on the landing pads; all of these details sit below the roof.
    out = plate(rect(141.8, TOP_Y+1.8, 458.2, 178), "tolex", s=(8,-3))
    out += plate(rect(142, TOP_Y+2, 458, TOP_Y+12), "brass")
    for x0,x1 in SHOULDER_PADS:
        out += [line([(x0+7, TOP_Y+7),(x1-7, TOP_Y+7)], PAL["tolex_sh"], 2.4)]
        for x in range(int(x0)+9,int(x1)-4,12):
            out += [line([(x,TOP_Y+5),(x+3,TOP_Y+9)], PAL["brass_lt"], 1.3)]
    # Control fascia.
    out += plate(bevel(155, 132, 445, 171, 4), "brass", s=(3,-2))
    # Stationary socket: its top overlaps the moving spindle at the
    # robot_neck pivot. All the mounting hardware is fixed to the chassis,
    # not to the nodding head. Only the central bay interrupts the roof.
    out += plate(bevel(270, 114, 330, 128, 3), "tolex", s=(3,-2))
    out += plate(K.poly([(282,108),(318,108),(326,117),(326,123),
                         (274,123),(274,117)]), "brass",
                 bolt(281,118,2.2) + bolt(319,118,2.2),
                 s=(2.5,-2), width=2.5)
    out += plate(bevel(285,106,315,115,2), "tolex",
                 [line([(290,109),(310,109)],PAL["metal_sh"],1.6)],
                 s=(2,-1), width=2.0)
    for x in (173,194,273,295,317):
        out += [ellipse(x,151,8,8,PAL["tolex_sh"]), ellipse(x,150,6.3,6.3,PAL["metal"]),
                line([(x,150),(x+3,146)],PAL["metal_lt"],1.5)]
    for x, y in METERS.values():
        out += [path(bevel(x-22,137,x+22,165,3),PAL["tolex_sh"],K.INK,1.2),
                path(rect(x-18,140,x+18,161),PAL["meter"]),
                path(smooth([(x-14,155),(x,144),(x+14,155)],closed=False),"none",PAL["gold_sh"],1.2)]
    # Fixed knob socket; the engraved cap turns on its own pivot.
    out += [ellipse(418,151,18,18,PAL["tolex_sh"])]
    return out


def volume_knob():
    out = [ellipse(418,151,14,14,PAL["brass_lt"]),
           ellipse(418,151,11,11,PAL["brass"])]
    for x in (414,421):
        out += [line([(x-2,148),(x,145),(x,157)],PAL["tolex_sh"],2.2)]
    return out


def vu_needle(x, y):
    return [line([(x,y),(x+9,y-14)],PAL["needle"],1.8)]


def robot_head():
    """A square mid-century equipment housing, using the same materials as
    the cabinet and limbs. Preserve the original eye spacing, proportions,
    grille mouth, and pilot lamp. The spindle and head rotate together;
    the fixed collar in head() masks their lower overlap."""
    x0, y0, x1, y1 = ROBOT_HEAD_BOX
    # Continuous spindle, not three separate rings. Its foot extends below
    # the pivot and into the stationary collar at every authored nod angle.
    cx, cy = JOINTS["robot_neck"]
    out = plate(bevel(cx-15, y1-9, cx+15, cy+14, 3), "metal",
                [line([(cx-8, y1-2),(cx-8,cy+10)],PAL["metal_lt"],3)],
                s=(4,-2), width=2.6)
    out += plate(bevel(cx-19, y1-5, cx+19, y1+5, 2), "tolex",
                 [line([(cx-13,y1),(cx+13,y1)],PAL["metal_sh"],1.3)],
                 s=(2,-1), width=2.0)
    # One red pilot light in a brass lamp holder, like the cabinet's valves.
    out += plate(bevel(294,15,306,y0+4,2), "brass", s=(2,-1), width=2.0)
    out += [line([(300,17),(300,9)],K.INK,5),
            line([(300,17),(300,9)],PAL["metal_lt"],2.2),
            ellipse(300,7,6.5,6.5,PAL["glow"]),
            ellipse(300,9,5.9,3.6,"#c03030"),
            ellipse(298,5,2.2,2.2,"#ffe0d8")]
    # Burgundy enamel side housings echo the shoulders. The circular brass
    # fittings echo the speaker retaining rings; no extra side aerials.
    for ex in (x0-8, x1+8):
        out += plate(bevel(ex-9,44,ex+9,80,3), "burgundy",
                     [line([(ex-5,48),(ex+5,48)],PAL["burgundy_lt"],1.2)],
                     s=(2.5,-2),width=2.5)
        out += [ellipse(ex,62,7.2,7.2,PAL["tolex_sh"]),
                ellipse(ex,62,5.9,5.9,PAL["brass"]),
                ellipse(ex-0.7,61.2,4.1,4.1,PAL["brass_lt"]),
                line([(ex-2.7,64),(ex+2.7,60)],PAL["brass_sh"],1.4)]
    # The dark cabinet shell and warm, inset stamped metal faceplate are
    # separate materials; keep the box silhouette nearly rectangular.
    out += plate(bevel(x0,y0,x1,y1,2.5), "tolex", s=(4,-2), width=3.2)
    out += plate(bevel(x0+6,y0+6,x1-6,y1-6,2), "metal", s=(3.5,-2.5), width=1.8)
    # Round incandescent optical bulbs in brass bezels, not a digital face.
    for ex,ey in ROBOT_EYES.values():
        out += [ellipse(ex,ey,15.7,15.7,PAL["tolex_sh"]),
                ellipse(ex,ey,14.3,14.3,PAL["brass_sh"]),
                ellipse(ex,ey,12.9,12.9,PAL["brass"]),
                ellipse(ex-.6,ey-.8,11.7,11.7,PAL["brass_lt"]),
                ellipse(ex,ey,10.5,10.5,PAL["tolex_sh"]),
                ellipse(ex,ey,8.5,8.5,"#54252b"),
                ellipse(ex,ey,7.5,7.5,"#77282e"),
                ellipse(ex-2.2,ey-2.7,2.1,1.7,"#b06c61")]
    # A black, recessed speaker/microphone grille, with legible vertical
    # warm-metal bars and a thin brass lip. No smile or modern display.
    out += [path(bevel(265,76,335,90,2),PAL["brass_sh"],K.INK,1.1),
            path(bevel(267,78,333,88.5,1.5),PAL["tolex_sh"])]
    for x in range(272,330,7):
        out += [line([(x,79.5),(x,87)],PAL["metal_sh"],2.4),
                line([(x-.45,79.5),(x-.45,86.5)],PAL["metal_lt"],1.2)]
    # Small brass corner guards, like the cabinet's larger corner plates.
    for rx in (x0+1.5,x1-11.5):
        for ry in (y0+1.5,y1-11.5):
            out += plate(bevel(rx,ry,rx+10,ry+10,2), "brass",
                         bolt(rx+5,ry+5,1.7),s=(1.3,-1),width=1.2)
    return out


def eye_light(name, x, y):
    """Emissive glass only. The metal bezel stays dark and the lens stays red.

    The bright filament has a warm center and darker glass at the edge.
    Opacity blends this lit state over the unlit bulb, not over the face.
    """
    grad = f"{name}-lens-gradient"
    return [f'<defs><radialGradient id="{grad}" cx="43%" cy="40%" r="62%">'
            '<stop offset="0" stop-color="#fff1c6"/>'
            '<stop offset=".24" stop-color="#ffc16e"/>'
            '<stop offset=".52" stop-color="#f35735"/>'
            '<stop offset=".82" stop-color="#b92925"/>'
            '<stop offset="1" stop-color="#6d252a"/>'
            '</radialGradient></defs>',
            ellipse(x,y,8.4,8.4,f"url(#{grad})"),
            ellipse(x-2.2,y-2.7,2.1,1.7,"#fff5dc"),
            K.glow(x+2.3,y+3.3,2.8,1.0,"#ff9d5c",alpha=.6)]


def antenna_glow():
    return [K.glow(300, 7, 8, 6, PAL["glow"], alpha=0.6)]


def meter_glow(x, y):
    return [K.glow(x, y-9, 17, 9, PAL["amber_lt"], alpha=0.32)]


def tube_glow(x, y):
    # Internal warm light, confined to the existing glass opening.
    return [K.glow(x, y, 5, 18, PAL["amber"], alpha=.65),
            K.glow(x, y, 2, 16, PAL["amber_lt"], alpha=.8)]


def arm_upper(sh, el):
    p = K.along(sh, el)
    out = plate(capsule(sh, el, 19, 16), "metal",
                [line([p(25,-9),p(68,-9)],PAL["metal_lt"],3)])
    # Shoulder armour rotates below the fixed cabinet roof.
    out += plate(capsule(sh,p(34,0),26,23), "burgundy")
    out += [ellipse(*sh,16,16,PAL["brass_sh"]),ellipse(*sh,12,12,PAL["joint"])]
    return out


def arm_lower(el, wr):
    p = K.along(el, wr)
    length = ((wr[0]-el[0])**2+(wr[1]-el[1])**2)**.5
    out = plate(capsule(el, wr, 18, 12), "metal")
    out += [ellipse(*el,18,18,PAL["joint"]),ellipse(*el,12,12,PAL["metal"])]
    shell = K.poly([p(20,-20),p(length-17,-16),p(length-9,-10),
                    p(length-9,10),p(length-17,16),p(20,20),p(13,13),p(13,-13)])
    out += plate(shell,"burgundy",[line([p(t,-9),p(t,9)],PAL["burgundy_sh"],2) for t in (28,35,42)])
    out += plate(capsule(p(length-15,0),wr,13,13),"brass")
    return out


def fret_segment(a, b, r0, r1):
    """Same small cast-metal digit treatment as the plucking hand."""
    return plate(capsule(fret_point(*a),fret_point(*b),r0,r1),
                 "metal",s=(1.6,-1.0),width=1.55)


def fretting_hand():
    """A broad palm on the near edge of the neck, not a fist over the board.

    Fingers curl out of their knuckle sockets. The thumb is mostly behind
    the neck in this view; only its short heel is visible at the index side.
    """
    outline = [(-15,-9),(-18,-3),(-14,5),(-7,9),(7,9),(16,4),
               (19,-4),(15,-9),(7,-11),(-7,-11)]
    out = plate(smooth([fret_point(*xy) for xy in outline]),"metal",
                [line([fret_point(-10,3),fret_point(10,3)],PAL["metal_sh"],1.4)],
                s=(2.5,-1.6),width=2.1)
    # The short thumb heel is tucked beside the palm. No extra free finger
    # appears on the face of the fretboard.
    out += fret_segment((13,2),(18,-5),3.8,3.3)
    for t,_,_ in FRET_FINGERS.values():
        out.append(ellipse(*fret_point(t,FRET_BASE_S),3.4,3.4,PAL["joint"]))
    return out


def fretting_digit(name, distal=False):
    t,l1,l2 = FRET_FINGERS[name]
    s = FRET_BASE_S
    if distal:
        a,b=(t,s-l1),(t,s-l1-l2)
        return fret_segment(a,b,2.9,2.6)
    a,b=(t,s),(t,s-l1)
    out = fret_segment(a,b,3.3,3.0)
    out.append(ellipse(*fret_point(*b),1.9,1.9,PAL["joint"]))
    return out


def pick_shape(points):
    return smooth(K.xf(PICK_WRIST, PICK_ANGLE, points))


def pick_segment(a, b, r0, r1):
    return plate(capsule(pick_point(*a), pick_point(*b), r0, r1),
                 "metal", s=(1.8,-1.2), width=1.8)


def picking_palm():
    """Palm and curled outer fingers. Index and middle have their own joints."""
    out = plate(pick_shape([(-5,-7),(1,-10),(10,-11),(17,-8),
                            (17,7),(12,10),(2,9),(-5,6)]),
                "metal", s=(2.5,-1.6), width=2.4)
    # Two folded fingers on the bridge side; the thumb rests toward the neck.
    for y in (-9.0,-14.0):
        out += pick_segment((10,y),(16,y+1),3.4,3.1)
    out += pick_segment((5,7),(13,13),4.0,3.8)
    out += pick_segment((13,13),(20,12),3.8,3.1)
    return out


def plucking_finger(name):
    """A bent metal finger with a hinge centered on its own knuckle."""
    x,y = PICK_FINGER_BASES[name]
    reach = 12.5 if name == "pick_index" else 15.0
    out = pick_segment((x,y),(x+7,y-.4),3.5,3.25)
    out += pick_segment((x+7,y-.4),(x+reach,y-2.0),3.25,2.7)
    out.append(ellipse(*pick_point(x+6.8,y-.4),1.8,1.8,PAL["joint"]))
    return out


def slap_hand():
    """A closed hand with its thumb extended across the bass strings."""
    out = plate(pick_shape([(-5,-7),(2,-10),(11,-11),(19,-8),
                            (20,-1),(17,7),(8,9),(1,8),(-5,6)]),
                "metal", s=(2.8,-1.5), width=2.5)
    for y in (-6,-1,4):
        out.append(line([pick_point(13,y),pick_point(18,y)],PAL["metal_sh"],1.3))
    out += pick_segment((7,5),(15,10),4.6,4.1)
    out += pick_segment((15,10),(25,8),4.1,3.6)
    return out


def rock_horns(wr):
    """Picking-hand alternate: two raised fingers, two folded, thumb over
    the knuckles. Wrist is the same joint as the normal playing grip."""
    def finger(a, b, r):
        return plate(capsule(a, b, r, r), "metal")
    x,y = wr
    out = []
    # Four distinct digit positions; index and little finger point upward.
    for dx, top in ((-11, -36), (11, -31)):
        out += finger((x+dx,y-9),(x+dx,y+top),4.6)
        out.append(line([(x+dx-3,y+top+10),(x+dx+3,y+top+10)],PAL["metal_sh"],1.5))
    out += plate(bevel(x-16,y-16,x+16,y+5,5),"metal")
    for dx in (-4,4):
        out += plate(bevel(x+dx-4,y-19,x+dx+4,y-5,2),"metal")
    out += finger((x-12,y-3),(x+3,y-11),5)
    return out


def side_tubes():
    """Valve guards on the cabinet sides, not on the shoulder platforms."""
    out = []
    for x in (128,472):
        out += plate(bevel(x-13,340,x+13,415,5),"tolex")
        out += plate(bevel(x-10,345,x+10,402,8),"brass")
        out += cel(bevel(x-6,351,x+6,394,5),PAL["brass_sh"],PAL["tolex_sh"],None)
        out += [line([(x-2,356),(x-2,389)],PAL["amber"],3),
                line([(x+3,356),(x+3,389)],PAL["amber_lt"],1.8)]
        out += plate(rect(x-11,396,x+11,409),"metal")
    return out




def guitar():
    """Fiesta-red sixties solid-body bass, drawn face-on in its own plane.

    The long bass-side horn, shorter treble horn, recessed waists and
    rounded lower bout define the instrument, not the game's slope. All
    hardware, tapered fingerboard and strings share the same scale axis.
    """
    n = bass_point
    nut = BASS_NUT
    red, red_sh, red_lt = "#d04b40", "#912c2d", "#f38468"
    cream, cream_sh = "#f5e5c5", "#bfa68d"
    maple, maple_sh, maple_lt = "#e3b678", "#b17a48", "#f7dca6"
    dark = "#29252b"

    def contour(points, tension=0.85):
        return smooth([n(t,s)+tuple(flags) for t,s,*flags in points], tension=tension)

    def block(t0,t1,s0,s1):
        return K.poly([n(t0,s0),n(t1,s0),n(t1,s1),n(t0,s1)])

    def spot(t,s,r,color):
        return ellipse(*n(t,s),r,r,color)

    def trace(points,color,width):
        return line([n(t,s)+tuple(flags) for t,s,*flags in points],color,width)

    # A sculpted, asymmetrical double-cutaway body. The bass-side horn
    # extends farther toward the headstock to balance the long neck.
    body = contour([
        (0,11,True),(9,14),(23,20),(43,23),(50,31),(45,42),
        (26,51),(5,51),(-17,44),(-35,36),(-55,40),(-76,55),
        (-104,67),(-131,65),(-154,50),(-168,27),(-173,1),
        (-169,-25),(-151,-50),(-125,-65),(-98,-65),(-76,-56),
        (-52,-42),(-33,-40),(-17,-47),(-1,-50),(14,-41),
        (19,-30),(10,-20),(-2,-12,True),
    ])
    guard = contour([
        (1,10,True),(12,18),(28,28),(24,38),(6,40),(-15,34),
        (-34,25),(-56,29),(-79,42),(-107,45),(-124,35),
        (-126,19),(-110,13),(-99,-5),(-111,-23),(-117,-38),
        (-98,-45),(-74,-39),(-51,-26),(-30,-26),(-13,-34),
        (0,-37),(6,-29),(-2,-19),(-3,-10,True),
    ])
    # Simple, legible enamel finish and a laminated cream pickguard.
    items = [
        trace([(34,39),(18,46),(-3,46),(-18,41)],red_lt,2.5),
        trace([(-88,59),(-109,62),(-132,58),(-148,45)],red_lt,3),
        trace([(-158,-31),(-145,-48),(-128,-56)],"#a73531",3.2),
        path(guard,dark,dark,3.1),
        path(guard,cream,cream_sh,.8),
    ]
    for t,s in ((18,31),(-14,30),(-68,32),(-112,34),(-108,-32),(-55,-23),(-11,-29)):
        items += [spot(t,s,1.45,"#938373"),spot(t-.3,s+.3,.55,"#fff9e7")]
    out = cel(body,red,red_sh,red_lt,items,s=(7,-5),l=(2.7,-3.0),width=3.4)

    # Chrome strap buttons at the horn and tail, not on the fingerboard.
    for t,s,dt,ds in ((49,31,5,0),(-172,0,-5,0)):
        out += [trace([(t,s),(t+dt,s+ds)],K.INK,4.5),
                trace([(t,s),(t+dt,s+ds)],PAL["chrome"],2.5)]

    # Traditional four-in-line Fender-style bass headstock. The tuner
    # edge is almost straight, while the opposite edge has the familiar
    # curved transition from the narrow neck to a broad, rounded tip.
    # Keep the tuning posts on a single line, with cloverleaf keys.
    posts = tuple((nut+d, 7.5) for d in (14, 30, 46, 62))
    for t,s in posts:
        out += [trace([(t,s),(t,s+18)],dark,4.0),
                trace([(t,s),(t,s+18)],PAL["chrome"],2.2)]
        # Stamped open-gear tuner: small base and three rounded lobes.
        key = contour([(t-3,s+17,True),(t-5,s+18),
                       (t-7,s+21),(t-6,s+24),(t-3,s+24),
                       (t-3,s+27),(t,s+29),(t+3,s+27),
                       (t+3,s+24),(t+6,s+24),(t+7,s+21),
                       (t+5,s+18),(t+3,s+17,True)], tension=.8)
        out += cel(key,PAL["chrome"],PAL["metal_sh"],"#f9f8f3",
                   s=(1.4,-1.1),width=1.5)
    hs = contour([(nut-2,7.8,True),(nut+6,13),
                  (nut+17,16,True),(nut+62,16,True),
                  (nut+72,12),(nut+76,3),(nut+73,-8),
                  (nut+65,-15),(nut+53,-17),(nut+43,-15),
                  (nut+36,-9),(nut+29,-5),(nut+17,-5),
                  (nut+8,-8),(nut-2,-7.8,True)], tension=.82)
    out += cel(hs,maple,maple_sh,maple_lt,[
        trace([(nut+9,10),(nut+29,12),(nut+55,12)],"#f3d29b",1.0),
        trace([(nut+39,-5),(nut+51,-10),(nut+65,-9)],"#c28e59",.9),
    ],s=(2.2,-1.8),width=2.6)
    for t,s in posts:
        out += [spot(t,s,4.0,dark),spot(t,s,3.1,PAL["chrome"]),
                spot(t,s,1.4,PAL["metal_sh"])]

    # Long, tapered rosewood fingerboard with a visible maple neck edge.
    def half(t):
        return 10.8 - 3.0*(t+4)/(nut+4)
    neck = K.poly([n(-4,-half(-4)),n(nut,-half(nut)),
                   n(nut,half(nut)),n(-4,half(-4))])
    out += cel(neck,maple,maple_sh,maple_lt,s=(1.5,-1.5),width=2.5)
    board = K.poly([n(-4,-half(-4)+1.0),n(nut,-half(nut)+1.0),
                    n(nut,half(nut)-1.0),n(-4,half(-4)-1.0)])
    fret_t = {f:fret_edge(f) for f in range(1,BASS_FRET_COUNT+1)}
    board_items = [trace([(t,-half(t)+1),(t,half(t)-1)],"#c1b7ab",.95)
                   for t in fret_t.values()]
    for f in (3,5,7,9,12,15,17,19):
        t = (fret_t[f]+fret_t[f-1])/2
        for s in ((-3.4,3.4) if f==12 else (0,)):
            board_items += [spot(t,s,1.65,cream)]
    out += cel(board,"#634236","#432c27","#a57858",board_items,
               s=(1.8,1.5),width=1.15)
    out += [path(block(nut-1.5,nut+1.2,-half(nut),half(nut)),cream,K.INK,.8)]

    # The iconic split-coil pickup (two staggered halves), two knobs and
    # jack. No extra decorative hardware competing with the silhouette.
    for t,s0,s1,strings in ((-49,0,12,STRING_OFFSETS[2:]),
                            (-58,-12,0,STRING_OFFSETS[:2])):
        out += [path(block(t-6,t+6,s0,s1),dark,K.INK,1.5),
                trace([(t+4,s0+1),(t+4,s1-1)],"#514c50",1)]
        for s in strings:
            for dt in (-2.2,2.2):
                out += [spot(t+dt,s,1.0,PAL["chrome"])]
    for t,s in ((-83,-28),(-100,-29)):
        out += [spot(t,s,7.1,dark),spot(t,s,5.8,"#77716f"),
                spot(t,s,4.4,PAL["chrome"]),
                trace([(t-1.3,s),(t+1,s+2)],"#faf7ef",1.2)]
    out += [spot(-112,-19,4.2,dark),spot(-112,-19,2.9,PAL["chrome"]),
            spot(-112,-19,1.7,dark)]
    out += [path(block(-BRIDGE_T-9,-BRIDGE_T+7,-14,14),PAL["chrome"],dark,1.6),
            path(block(-BRIDGE_T-8,-BRIDGE_T-5,-12,12),"#847b79")]
    for s in STRING_OFFSETS:
        out += [path(block(-BRIDGE_T-3,-BRIDGE_T+4,s-1.55,s+1.55),"#f3efeb", "#746e70",.7)]
    # Four continuous strings, tapering from bridge to nut and fanning
    # only beyond the nut to the four individual tuning posts.
    for string,((t,ps),width) in enumerate(zip(posts,(1.3,1.05,.85,.7))):
        s = bass_string_offset(string,-BRIDGE_T)
        sn = bass_string_offset(string,nut)
        out += [trace([(-BRIDGE_T,s),(nut,sn,True),(t,ps)],"#403530",width+.35),
                trace([(-BRIDGE_T,s),(nut,sn,True),(t,ps)],"#e6dfcd",width)]
    return out


#: The parts, in the order they are drawn: (group id, label, part, bone, z, opacity channel).
# The far upper arm emerges from behind the cabinet. Its lower arm and
# hand wrap around the bass neck. The picking arm is mounted in front of
# the cabinet and stays entirely in the foreground, even when it crosses
# the head, bass or far arm. Never change these depth relationships as a
# function of pose: rotation in the image plane does not change depth.
LAYERS = [
    ("far-leg", "Far Leg", "far_leg", "far_leg", 10, ""),
    ("near-leg", "Near Leg", "near_leg", "near_leg", 11, ""),
    ("far-arm-upper", "Far Arm - Upper", "far_arm_u", "far_arm_u", 20, ""),
    ("side-tubes", "Side Valves", "side_tubes", "torso", 25, ""),
    *[(name+"-glow", name+" filament", name+"_glow", name, 26, name+"_light")
      for name in VALVES],
    ("torso", "Cabinet", "torso", "torso", 30, ""),
    *[(name, name+" diaphragm", name, name, 31, "") for name in SPEAKERS],
    ("robot-head", "Robot Head", "robot_head", "robot_head", 35, ""),
    *[(name+"-light", name+" glass", name+"_light", name, 36, name+"_light")
      for name in ROBOT_EYES],
    ("antenna-glow", "Pilot lamp glow", "antenna_glow", "antenna_light", 37, "antenna_light"),
    ("head", "Amp Head", "head", "head", 40, ""),
    *[(name+"-glow", name+" glow", name+"_glow", "head", 41, name+"_light")
      for name in METERS],
    *[(name, name+" needle", name, name, 42, "") for name in METERS],
    ("volume-knob", "Volume knob", "volume_knob", "volume_knob", 43, ""),
    ("guitar", "Guitar", "guitar", "guitar", 50, ""),
    ("far-arm-lower", "Far Arm - Lower", "far_arm_l", "far_arm_l", 60, ""),
    ("far-hand", "Fretting Palm", "far_hand", "far_hand", 61, ""),
    *[(bone, bone, bone, bone, z, "") for name in reversed(FRET_FINGERS)
      for bone,z in ((name,61),(name+"_tip",61))],
    ("near-arm-upper", "Near Arm - Upper", "near_arm_u", "near_arm_u", 62, ""),
    ("near-arm-lower", "Near Arm - Lower", "near_arm_l", "near_arm_l", 63, ""),
    ("near-hand", "Picking Palm", "near_hand", "near_hand", 64, "pick_grip_vis"),
    *[(name, name, name, name, 65, "pick_grip_vis") for name in PICK_FINGER_BASES],
    ("near-hand-slap", "Slap Thumb", "near_hand_slap", "near_hand", 66, "slap_vis"),
    ("near-hand-horns", "Rock Horns", "near_hand_horns", "near_hand", 67, "rock_horns_vis"),
]


def drawn() -> Dict[str, list]:
    J = JOINTS
    return {
        "far-leg": leg(180, 250), "near-leg": leg(350, 420),
        "far-arm-upper": arm_upper(J["far_shoulder"], J["far_elbow"]),
        "near-arm-upper": arm_upper(J["near_shoulder"], J["near_elbow"]),
        "torso": cabinet(), "side-tubes": side_tubes(), "head": head(), "guitar": guitar(),
        "robot-head": robot_head(),
        **{name+"-light": eye_light(name,*xy) for name,xy in ROBOT_EYES.items()},
        **{name: speaker_cone(*xy) for name, xy in SPEAKERS.items()},
        **{name: vu_needle(*xy) for name, xy in METERS.items()},
        **{name+"-glow": meter_glow(*xy) for name, xy in METERS.items()},
        **{name+"-glow": tube_glow(*xy) for name, xy in VALVES.items()},
        "antenna-glow": antenna_glow(), "volume-knob": volume_knob(),
        "far-arm-lower": arm_lower(J["far_elbow"], J["far_wrist"]),
        "near-arm-lower": arm_lower(J["near_elbow"], J["near_wrist"]),
        "far-hand": fretting_hand(),
        **{bone: fretting_digit(name,distal) for name in FRET_FINGERS
           for bone,distal in ((name,False),(name+"_tip",True))},
        "near-hand": picking_palm(),
        **{name: plucking_finger(name) for name in PICK_FINGER_BASES},
        "near-hand-slap": slap_hand(),
        "near-hand-horns": rock_horns(J["near_wrist"]),
    }


def svg_text() -> str:
    K.begin(PAL["ink"], 1.8)
    parts = drawn()
    for group, label, name, bone, z, channel in LAYERS:
        K.part(group, label, name, bone, z, parts[group], channel,
               default_on=(channel == "pick_grip_vis"))
    return K.document(
        design="full-stack", layer_id="full_stack", label=VIEW,
        comment=["  <!-- Full Stack: the front, the ground at y=500, 1.25 world units to a pixel.",
                 "       Drawn by scripts/svg_art/full_stack_art.py; each part turns about its bone's joint. -->"],
        joints=dict(JOINTS), size=SIZE,
    )


def world(p):
    """A frame point as the game's offset from the body box's centre."""
    cx = (BODY_BOX[0] + BODY_BOX[2]) / 2
    cy = (BODY_BOX[1] + BODY_BOX[3]) / 2
    return (round((p[0] - cx) * WORLD_PER_PX, 1), round((p[1] - cy) * WORLD_PER_PX, 1))


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".svg.tmp")
    tmp.write_text(svg_text(), encoding="utf8")
    tmp.replace(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
    print("top (world):", world((BODY_BOX[0], TOP_Y)), world((BODY_BOX[2], TOP_Y)))
    print("guitar line (world):", [world(p) for p in GUITAR_LINE])


if __name__ == "__main__":
    main()
