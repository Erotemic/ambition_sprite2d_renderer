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
robot's head of the 1960s on top (a riveted box of chrome with round bulb
eyes, a grille for a mouth, ear bolts and an antenna with a lamp on it), on a
short ribbed neck that rises out of the amp head; the amp head is its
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

import sys
from pathlib import Path
from typing import Dict, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _cel_profile_kit as K  # noqa: E402
from _cel_profile_kit import capsule, cel, ellipse, line, path, smooth  # noqa: E402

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

#: Where the drawing's joints are (frame px).
JOINTS: Dict[str, Tuple[float, float]] = dict(
    pelvis=(300.0, 440.0),
    neck=(300.0, 176.0),
    robot_neck=(300.0, 110.0),
    far_shoulder=(140.0, 200.0), far_elbow=(104.0, 300.0), far_wrist=(186.0, 243.0),
    near_shoulder=(460.0, 200.0), near_elbow=(505.0, 310.0), near_wrist=(386.0, 395.0),
    guitar=(380.0, 390.0),
    far_hip=(215.0, 440.0), near_hip=(385.0, 440.0),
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


def speaker(cx, cy):
    out = [ellipse(cx, cy, 58, 58, PAL["brass_sh"]),
           ellipse(cx, cy, 55, 55, PAL["brass"]),
           ellipse(cx, cy, 51, 51, PAL["cone_sh"]),
           ellipse(cx, cy, 47, 47, PAL["cone_lt"]),
           ellipse(cx, cy, 44, 44, PAL["cone"]),
           ellipse(cx, cy, 35, 35, PAL["cone_sh"]),
           ellipse(cx, cy, 32, 32, PAL["cone"]),
           ellipse(cx, cy, 16, 16, PAL["cone_sh"]),
           ellipse(cx, cy, 13, 13, PAL["cap"])]
    out.append(path(smooth([(cx-10,cy-4),(cx-5,cy-10),(cx+5,cy-9)], closed=False),
                    "none", PAL["metal_lt"], 1.8))
    for dx, dy in ((0,-54),(54,0),(0,54),(-54,0)):
        out += bolt(cx+dx, cy+dy, 1.7)
    return out


def cabinet():
    """Four visible cones and a recessed grille, with brass cabinet corners."""
    out = plate(rect(140, 176, 460, 442), "tolex", s=(10,-4))
    out += plate(bevel(151, 184, 449, 432, 7), "brass")
    weave = [line([(156,y), (444,y)], PAL["cloth_lt"], .8) for y in range(190,429,6)]
    weave += [line([(x,188),(x,428)], PAL["cloth_sh"], .9) for x in range(158,445,7)]
    out += plate(bevel(157, 190, 443, 426, 5), "cloth", weave)
    for cx in (222,378):
        for cy in (249,367):
            out += speaker(cx,cy)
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
    # Center neck well: a dark recessed bay beneath the robot head, with a
    # brass surround that visually ties the robot assembly into the amp head.
    socket = bevel(266, 113, 334, 139, 4)
    socket_inner = bevel(272, 117, 328, 136, 3)
    out += path(socket, PAL["brass_sh"], K.INK, 1.6),
    out += [path(socket_inner, PAL["tolex_sh"], PAL["ink"], 1.0)]
    # Lower collar / service plate under the neck.
    collar = bevel(279, 108, 321, 123, 3)
    out += plate(collar, "metal", [line([(286,115),(314,115)], PAL["metal_lt"], 1.4)], s=(2,-1))
    # small anchor bolts, hinting the head is mechanically mounted.
    for bx in (284, 316):
        out += bolt(bx, 120.5, 2.0)
    for x in (173,194,273,295,317):
        out += [ellipse(x,151,8,8,PAL["tolex_sh"]), ellipse(x,150,6.3,6.3,PAL["metal"]),
                line([(x,150),(x+3,146)],PAL["metal_lt"],1.5)]
    for x in (234,359):
        out += [path(bevel(x-22,137,x+22,165,3),PAL["tolex_sh"],K.INK,1.2),
                path(rect(x-18,140,x+18,161),PAL["meter"]),
                path(smooth([(x-14,155),(x,144),(x+14,155)],closed=False),"none",PAL["gold_sh"],1.2),
                line([(x,160),(x+9,146)],PAL["needle"],1.8)]
    # A single oversized volume knob, with an engraved 11.
    out += [ellipse(418,151,18,18,PAL["tolex_sh"]),ellipse(418,151,14,14,PAL["brass_lt"]),
            ellipse(418,151,11,11,PAL["brass"])]
    for x in (414,421):
        out += [line([(x-2,148),(x,145),(x,157)],PAL["tolex_sh"],2.2)]
    return out


# Keep the original chrome robot's colors separate from the warmer cabinet.
ROBOT_PAL = dict(
    ink="#141418", metal="#8c919c", metal_sh="#5c616c", metal_lt="#b8bdc6",
    joint="#3a3e48", chrome="#d8dce4", cone_sh="#0e0d0c", gold="#d8b048",
    glow="#ff4a3a",
)

ROBOT_EYES = ((276.0, 58.0), (324.0, 58.0))


def robot_head():
    """A robot's head as the 1960s drew one: a riveted box of chrome, two
    round bulb eyes in rings, a mouth that is a speaker grille, a bolt for
    each ear and an antenna with a lamp on it. The neck now ends in a more
    substantial yoke so the head visually keys into the amplifier body."""
    x0, y0, x1, y1 = ROBOT_HEAD_BOX
    out = []
    # neck yoke and ribs: the yoke broadens where it meets the amp head,
    # helping the assembly feel mounted rather than perched.
    out += cel(bevel(276, 114, 324, 123, 3), ROBOT_PAL["metal"], ROBOT_PAL["metal_sh"], ROBOT_PAL["metal_lt"], s=(2,-1))
    out += [line([(284,118),(316,118)], ROBOT_PAL["metal_sh"], 1.2)]
    for i, y in enumerate((100.0, 106.0, 112.0)):
        out += cel(rect(286 - i, y - 3, 314 + i, y + 3), ROBOT_PAL["metal_sh"], ROBOT_PAL["joint"], ROBOT_PAL["metal"], s=(1, -1))
    # tie bars from the lowest rib into the yoke.
    out += [line([(289,112),(283,117)], ROBOT_PAL["metal_lt"], 1.5),
            line([(311,112),(317,117)], ROBOT_PAL["metal_lt"], 1.5)]
    # the antenna and its lamp
    out.append(line([(300, y0), (300, 9)], ROBOT_PAL["ink"], 5.0))
    out.append(line([(300, y0), (300, 9)], ROBOT_PAL["metal_lt"], 2.6))
    out.append(ellipse(300, 7, 6.5, 6.5, ROBOT_PAL["glow"]))
    out.append(ellipse(298, 5, 2.2, 2.2, "#ffd0c8"))
    # the ears: a drum on each side with a bolt in it
    for ex, sx in ((x0 - 9, -1), (x1 + 9, 1)):
        out += cel(rect(ex - 8, 44, ex + 8, 80), ROBOT_PAL["metal_sh"], ROBOT_PAL["joint"], ROBOT_PAL["metal"], s=(2, -1))
        out.append(ellipse(ex, 62, 5.0, 5.0, ROBOT_PAL["chrome"]))
        out.append(line([(ex + sx * 4, 46), (ex + sx * 12, 34)], ROBOT_PAL["metal_lt"], 2.0))
        out.append(ellipse(ex + sx * 12, 34, 2.6, 2.6, ROBOT_PAL["gold"]))
    # the box, its face plate, its rivets
    face = []
    face.append(path(rect(x0 + 10, y0 + 12, x1 - 10, y1 - 8), ROBOT_PAL["metal_sh"], ROBOT_PAL["ink"], 1.2))
    for (ex, ey) in ROBOT_EYES:
        face.append(ellipse(ex, ey, 15.0, 15.0, ROBOT_PAL["chrome"]))
        face.append(ellipse(ex, ey, 11.0, 11.0, ROBOT_PAL["cone_sh"]))
        face.append(ellipse(ex, ey, 7.5, 7.5, ROBOT_PAL["glow"]))
        face.append(ellipse(ex - 2.5, ey - 2.5, 2.4, 2.4, "#ffe0d8"))
    # the mouth: a grille of bars, like the cabinet below it
    face.append(path(rect(268, 76, 332, 88), ROBOT_PAL["cone_sh"], ROBOT_PAL["ink"], 1.0))
    face += [line([(x, 77.5), (x, 86.5)], ROBOT_PAL["metal_lt"], 1.4) for x in range(274, 330, 7)]
    for rx in (x0 + 5, x1 - 5):
        for ry in (y0 + 5, y1 - 5):
            face.append(ellipse(rx, ry, 2.2, 2.2, ROBOT_PAL["chrome"]))
    out += cel(rect(x0, y0, x1, y1), ROBOT_PAL["metal"], ROBOT_PAL["metal_sh"], ROBOT_PAL["metal_lt"], face, s=(7, -3))
    return [item.replace(f'stroke="{K.INK}"', f'stroke="{ROBOT_PAL["ink"]}"') for item in out]


def robot_eye_glow():
    """Its bulb eyes and its antenna lamp flare with the feedback."""
    out = [K.glow(ex, ey, 24, 24, ROBOT_PAL["glow"], alpha=0.6) for ex, ey in ROBOT_EYES]
    # The original beacon itself is unchanged; its halo must fit the frame.
    out.append(K.glow(300, 7, 8, 6, ROBOT_PAL["glow"], alpha=0.6))
    return out


def eye_glow():
    """The meters pinned in the red, and the cones glowing: feedback."""
    out = []
    for x in (234, 359):
        out.append(K.glow(x, 151, 30, 22, PAL["glow"], alpha=0.55))
    for cx in (222, 378):
        for cy in (249, 367):
            out.append(K.glow(cx, cy, 60, 60, PAL["glow"], alpha=0.32))
    return out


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


def hand(wr, fretting):
    # Keep the fretting hand across the neck and the picking hand near the
    # strings. The hand bones have independent world-space pitch.
    angle = 37.23 if fretting else -52.77
    return K.hand_grip(wr, angle, PAL["metal"], PAL["metal_sh"],
                       PAL["metal_lt"], k=1.42, side=-1 if fretting else 1)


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


#: Bass dimensions in instrument-local coordinates, independent of the
#: encounter's authored climbing polyline. The scale runs from bridge to nut.
BASS_HEEL = (323.95, 347.96)
BASS_NECK_DIRECTION = (-250.0, -190.0)
BASS_NUT = 256.0
BRIDGE_T = 114.0
STRING_OFFSETS = (-6.6, -2.2, 2.2, 6.6)


def guitar():
    """Fiesta-red sixties solid-body bass, drawn face-on in its own plane.

    The long bass-side horn, shorter treble horn, recessed waists and
    rounded lower bout define the instrument, not the game's slope. All
    hardware, tapered fingerboard and strings share the same scale axis.
    """
    a = BASS_HEEL
    b = (a[0]+BASS_NECK_DIRECTION[0], a[1]+BASS_NECK_DIRECTION[1])
    n = K.along(a, b)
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
    fret_t = {f:-BRIDGE_T+(nut+BRIDGE_T)*2**(-f/12) for f in range(1,21)}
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
    for s,(t,ps),width in zip(reversed(STRING_OFFSETS),posts,(1.3,1.05,.85,.7)):
        sn = s*.74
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
    ("torso", "Cabinet", "torso", "torso", 30, ""),
    ("robot-head", "Robot Head", "robot_head", "robot_head", 35, ""),
    ("robot-glow", "Robot Eye Glow", "robot_glow", "robot_head", 36, "glow"),
    ("head", "Amp Head", "head", "head", 40, ""),
    ("glow", "Feedback Glow", "glow", "head", 41, "glow"),
    ("guitar", "Guitar", "guitar", "guitar", 50, ""),
    ("far-arm-lower", "Far Arm - Lower", "far_arm_l", "far_arm_l", 60, ""),
    ("far-hand", "Fretting Hand", "far_hand", "far_hand", 61, ""),
    ("near-arm-upper", "Near Arm - Upper", "near_arm_u", "near_arm_u", 62, ""),
    ("near-arm-lower", "Near Arm - Lower", "near_arm_l", "near_arm_l", 63, ""),
    ("near-hand", "Picking Hand", "near_hand", "near_hand", 64, "pick_grip_vis"),
    ("near-hand-horns", "Rock Horns", "near_hand_horns", "near_hand", 65, "rock_horns_vis"),
]


def drawn() -> Dict[str, list]:
    J = JOINTS
    return {
        "far-leg": leg(180, 250), "near-leg": leg(350, 420),
        "far-arm-upper": arm_upper(J["far_shoulder"], J["far_elbow"]),
        "near-arm-upper": arm_upper(J["near_shoulder"], J["near_elbow"]),
        "torso": cabinet(), "side-tubes": side_tubes(), "head": head(), "glow": eye_glow(), "guitar": guitar(),
        "robot-head": robot_head(), "robot-glow": robot_eye_glow(),
        "far-arm-lower": arm_lower(J["far_elbow"], J["far_wrist"]),
        "near-arm-lower": arm_lower(J["near_elbow"], J["near_wrist"]),
        "far-hand": hand(J["far_wrist"], True),
        "near-hand": hand(J["near_wrist"], False),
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
