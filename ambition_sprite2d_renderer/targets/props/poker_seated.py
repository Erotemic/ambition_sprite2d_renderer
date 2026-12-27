"""The characters who sit at a card table, from their own rigs.

Each character is drawn by the rig this renderer draws it with, at a
larger size, in poses for cards: resting at the table, thinking, peeking at
its cards, pushing chips, knocking, folding, winning, losing, showing. Each
pose is rendered with in-between frames from the rest pose, so the table can
play the way into a pose and back out of it. Blinking and talking are frames
of their own, so a face can move while the body holds a pose.

Only what shows above the table is kept: every frame of a character is cut
to one box, and the table line (where the rail meets its waist) is recorded
as the anchor. Each character publishes `sprites/full/poker/<id>.png` (an
atlas) and `<id>.puppet.ron` (its frames and clips, a
`bevy_poker::PuppetSheetDef`), which `ambition_poker::puppets` loads.

A character can also have a face set that the player turns on and off
(`FaceSet`): a twin of every frame, and the frames of the change at a pose of
its own. Scout's is its poker face, the visor dark. Frames that come out the
same share one cell of the atlas.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image

TARGET_NAME = "poker_seated"
INSTALL_SUBDIR = "poker"
# The sheet's frame rectangles and anchors are in these pixels.
PUBLICATION_TIERS = ["full"]
#: The characters, by the presenter key `ambition_poker` seats them under.
CHARACTER_IDS = ["npc_galwah", "card_shark", "player_robot_v3", "npc_fia",
                 "npc_fantasy_knight", "npc_hobford_cricket", "npc_hobford_duckworth"]
SHEET_FILES = [f"{cid}{ext}" for cid in CHARACTER_IDS for ext in (".png", ".puppet.ron")]

Point = Tuple[float, float]


@dataclass
class Frame:
    image: Image.Image
    # In the frame's own pixels: the table line under the character, and the
    # hands (for cards held in them).
    anchor: Point
    near_hand: Point
    far_hand: Point


@dataclass
class Clip:
    name: str
    frames: List[int]
    # Frames that replace the last frame while it holds: a blink and talking.
    blink: Optional[int] = None
    talk: List[int] = field(default_factory=list)


@dataclass
class FaceSet:
    """Another face for every frame, which the player turns on and off: its
    ``alt`` is added to each frame's pose. The switch is the pose ``switch``;
    at that pose the face goes through ``enter`` (on its way to ``alt``) or
    ``leave`` (back to the character's own face)."""

    alt: dict
    switch: str
    enter: List[dict]
    leave: List[dict]


#: The poses every character has, in this order. Each is entered from rest.
POSES = ["think", "peek", "push", "knock", "fold", "win", "lose", "reveal", "lean_in"]
#: How many frames lead into each pose (the last is the pose itself).
STEPS = 3


def lerp_pose_dict(a: dict, b: dict, u: float) -> dict:
    """The way from pose `a` to pose `b` of a CharGen character: numbers and
    tuples move, names (faces, mouth shapes) switch half way."""
    out = {}
    for key in set(a) | set(b):
        va, vb = a[key], b[key]
        if isinstance(va, (int, float)):
            out[key] = va + (vb - va) * u
        elif isinstance(va, tuple):
            out[key] = tuple(x + (y - x) * u for x, y in zip(va, vb))
        else:
            out[key] = vb if u >= 0.5 else va
    return out


def ease(u: float) -> float:
    return u * u * (3 - 2 * u)


# --------------------------------------------------------------------------
# Galwah: his CharGen rig


def galwah():
    """Galwah, on his CharGen rig (`experiments.galwah_chargen`): he works the
    hand out. A set mouth, a hand to his chin, a finger raised when he has
    proved it."""
    import tempfile

    from ambition_sprite2d_renderer.chargen.motion import Kit as PoseKit, Clip as ChargenClip
    from ambition_sprite2d_renderer.chargen.sheets import RiggedCharacter
    from ambition_sprite2d_renderer.experiments.galwah_chargen import __main__ as G

    view = "front_3q"
    scale = 5

    def frames_of(poses: List[dict]) -> List[Frame]:
        names = [f"poker_{i}" for i in range(len(poses))]

        def add_clips(fig, library):
            kit = PoseKit(fig)
            for name, p in zip(names, poses):
                pose = kit.pose(
                    lean=p["lean"], head=p["head"], face=p["face"], vis=p["vis"], blink=p["blink"],
                    rh=kit.hand("right", *p["rh"], pole=(0.35, 0.18, -0.93), wrist=0.0),
                    lh=kit.hand("left", *p["lh"], pole=(0.35, 0.18, -0.93), wrist=0.0),
                    relaxed_left=1.0, relaxed_right=1.0, geometric_arm_depth=1.0,
                )
                library[name] = ChargenClip(name, 1, 100, False, [(0.0, pose)], view, "misc")
            return names

        out_dir = Path(tempfile.mkdtemp(prefix="galwah-poker-"))
        files = G.write(out_dir, views=[v for v in G.VIEWS if v.key == view], clips=names,
                        add_clips=add_clips, include_mirror=False)
        sheet = RiggedCharacter(files.rigs, tuple(names), files.mirrored_rigs)
        doc = sheet.docs[view]
        doc.frame["render_scale"] = scale
        out = []
        for name in names:
            img = sheet.render_frame(name, 0, 1)
            world, _ = doc.solve(name, 0.0)
            pelvis = world["pelvis"].origin
            near = world["near_arm_hand"].tip
            far = world["far_arm_hand"].tip
            out.append(Frame(img, (pelvis[0] * scale, (pelvis[1] - 4.0) * scale), (near[0] * scale, near[1] * scale),
                             (far[0] * scale, far[1] * scale)))
        return out

    frames_of.batch = True  # type: ignore[attr-defined]

    rest = dict(lean=6.0, head=(0.0, 0.0), rh=(0.5, 0.72, 0.12), lh=(0.6, 0.74, 0.1), face="neutral", vis="rest", blink=0.0)
    poses = {
        "think": dict(rest, rh=(0.3, -0.02, -0.05), head=(-6.0, 0.0), face="look_up", lean=3.0),
        "peek": dict(rest, rh=(0.45, 0.35, 0.0), lh=(0.5, 0.38, 0.05), head=(14.0, 0.0), face="look_down", lean=9.0),
        "push": dict(rest, lh=(0.95, 0.55, 0.1), lean=14.0, face="determined"),
        "knock": dict(rest, lh=(0.62, 0.52, 0.1)),
        "fold": dict(rest, lh=(0.8, 0.32, 0.22), head=(-6.0, 0.0), lean=-3.0, face="sad"),
        "win": dict(rest, rh=(0.1, -0.9, 0.6), head=(-8.0, 0.0), lean=-4.0, face="happy"),
        "lose": dict(rest, lean=16.0, head=(16.0, 0.0), face="sad", rh=(0.4, 0.85, 0.12), lh=(0.45, 0.86, 0.1)),
        "reveal": dict(rest, rh=(0.85, 0.6, 0.12), lh=(0.9, 0.62, 0.1), face="surprised", lean=10.0),
        "lean_in": dict(rest, lean=14.0, head=(4.0, 0.0), face="determined"),
    }
    blink = dict(blink=1.0)
    talk = [dict(vis="a"), dict(vis="o")]
    return frames_of, lerp_pose_dict, rest, blink, talk, poses


# --------------------------------------------------------------------------
# the card shark: a part scene with his own arms


def card_shark():
    """The card shark: a big shark in a gambler's hat. He leans in, grins
    with all his teeth, and pushes chips with a flat hand. His deck and his
    fan of cards stay in his pocket: at this table the dealer deals."""
    import importlib

    from ambition_sprite2d_renderer.authoring import part_scene as PS
    from ambition_sprite2d_renderer.authoring.skeleton import two_bone_ik_points

    m = importlib.import_module("ambition_sprite2d_renderer.targets.characters.card_shark")
    S = m.S
    k_num, k_den = 7, 3  # 2.33 times his frame: about one sheet pixel per table unit
    PS.PartScene.s = k_num

    class _Rigdoc:
        """The rigdoc module, but reducing a frame to the larger size."""

        def __init__(self, base):
            self._base = base

        def __getattr__(self, name):
            return getattr(self._base, name)

        @staticmethod
        def downsampled_canvas(frame, size, resample=None):
            return frame.resize((size[0] * k_num // k_den, size[1] * k_num // k_den), resample or Image.LANCZOS)

    if not isinstance(PS.rigdoc, _Rigdoc):
        PS.rigdoc = _Rigdoc(PS.rigdoc)
    scale = k_num / k_den
    YAW = 90
    hands: Dict[str, Point] = {}
    targets: Dict[str, Tuple[float, float]] = {}

    def arm(c, q, side, yaw, body, far):
        face = 1 if yaw >= 0 else -1
        root = body(side * 24, -49, 14 if far else -13)
        tilt = q.lean * math.sin(math.radians(yaw))
        fx, fy = targets["far" if far else "near"]
        hip = body(0, 0, 0)
        off = m.rot((face * fx, fy), tilt)
        target = (hip[0] + off[0], hip[1] + off[1])
        bend = 1 if far else -1
        e, h = two_bone_ik_points(root, target, 31, 32, bend, fold_margin=0.5, extension_margin=0.5)
        name = f"arm_{side:+d}"
        fore, hand = name + "_fore", name + "_hand"
        m._segment(c, name + "_upper", root, e, "upper", far, parent="torso")
        m._segment(c, fore, e, h, "fore", far, parent=name + "_upper")
        c.bind(hand, h, parent=fore)
        with c.part(hand, key=("hand", face, far)):
            S.draw_hand(m.SharkPaint(c, face), (0, 0), 0, not far)
        hands["far" if far else "near"] = h

    m._arm = arm

    def frame(pose: dict) -> Frame:
        targets["near"] = pose["near"]
        targets["far"] = pose["far"]
        q = m.Pose(**{k: v for k, v in pose.items() if k not in ("near", "far")})
        img = m.view_frame(q, YAW)
        hip_y = m.GROUND - 70 + q.bob
        hip_x = m.CX
        return Frame(
            img,
            (hip_x * scale, (hip_y - 10) * scale),
            (hands["near"][0] * scale, hands["near"][1] * scale),
            (hands["far"][0] * scale, hands["far"][1] * scale),
        )

    def lerp_pose(a: dict, b: dict, u: float) -> dict:
        out = {}
        for key in set(a) | set(b):
            va, vb = a.get(key, 0.0), b.get(key, 0.0)
            if isinstance(va, tuple):
                out[key] = tuple(x + (y - x) * u for x, y in zip(va, vb))
            else:
                out[key] = va + (vb - va) * u
        return out

    rest = dict(lean=2.0, neck=0.0, jaw=2.0, mood=0.1, near=(52.0, -16.0), far=(64.0, -18.0))
    poses = {
        "think": dict(rest, near=(34.0, -62.0), neck=-4.0, mood=0.35, jaw=2.0),
        "peek": dict(rest, near=(50.0, -40.0), far=(60.0, -42.0), neck=8.0, lean=6.0),
        "push": dict(rest, near=(80.0, -20.0), lean=10.0, mood=0.4, jaw=4.0),
        "knock": dict(rest, near=(58.0, -30.0)),
        "fold": dict(rest, near=(76.0, -36.0), lean=-6.0, neck=-6.0, mood=-0.2, blink=0.6),
        # He wins by raking the pot in with both arms, grinning.
        "win": dict(rest, near=(82.0, -24.0), far=(92.0, -26.0), lean=12.0, neck=-2.0, jaw=16.0, mood=-0.3),
        "lose": dict(rest, lean=12.0, neck=10.0, jaw=6.0, mood=0.0, blink=0.7, near=(46.0, -12.0), far=(58.0, -12.0)),
        "reveal": dict(rest, near=(78.0, -22.0), far=(86.0, -24.0), jaw=12.0, mood=-0.2, lean=6.0),
        "lean_in": dict(rest, lean=10.0, neck=6.0, mood=0.6, jaw=6.0, near=(60.0, -18.0)),
    }
    blink = dict(blink=1.0)
    talk = [dict(jaw=12.0), dict(jaw=7.0)]
    return frame, lerp_pose, rest, blink, talk, poses


# --------------------------------------------------------------------------
# Scout: the robot's rig document, posed by its channels


def scout():
    """Scout: small, eager and wordless. Its arms are short, so its poses are
    big: both fists up to win, a hand on its head to think, its whole visor
    tipped down to peek. Its face is the visor: open, fierce, squinting, or
    shut in a happy curve.

    Its poker face is the visor switched off: a hand to its headphone, the
    eyes fold into a bright line, the line into a dot, and the screen is
    black. Every frame has that blank twin (the face set ``poker_face``)."""
    from ambition_sprite2d_renderer.targets.characters import player_robot_v3 as R

    doc = R.load_doc()
    base = doc.sample("idle", 0.0)
    scale = 3
    lift = 6.0  # the table meets it this far above its pelvis, frame pixels

    def draw(channels: dict):
        solved = doc.solve("idle", 0.0, sampled_channels=channels)
        return R._compose("idle", "idle", 0.0, solved, 0, 1, scale=scale).convert("RGBA"), solved[0]

    def frame(pose: dict) -> Frame:
        pose = dict(pose)
        visor = pose.pop("visor", None)
        channels = dict(base, **pose)
        if visor is not None:
            # The face layers draw the black screen and the eyes, and between
            # two expressions both are part-transparent: a dark visor starts
            # from the open face, whole, whatever the pose's expression.
            channels = {k: (0.0 if k.endswith("_vis") else v) for k, v in channels.items()}
            channels.update(face_open_vis=1.0, eye_squint=0.0)
        img, world = draw(channels)
        if visor is not None:
            # With no face the visor is bare: where the two differ is the screen.
            bare, _ = draw(dict(channels, face_open_vis=0.0))
            img = visor_frame(np.asarray(img), np.asarray(bare), visor, scale)
        pelvis = world["pelvis"].origin
        near = world["near_arm_hand"].tip
        far = world["far_arm_hand"].tip
        return Frame(
            img,
            (pelvis[0] * scale, (pelvis[1] - lift) * scale),
            (near[0] * scale, near[1] * scale),
            (far[0] * scale, far[1] * scale),
        )

    def lerp_pose(a: dict, b: dict, u: float) -> dict:
        out = {}
        for key in set(a) | set(b):
            va, vb = a.get(key, base.get(key, 0.0)), b.get(key, base.get(key, 0.0))
            out[key] = va + (vb - va) * u
        return out

    rest = dict(near_arm_u=-40.0, near_arm_l=-20.0, far_arm_u=-35.0, far_arm_l=-20.0, head=0.0, torso=0.0)
    fierce = dict(face_open_vis=0.0, face_fierce_vis=1.0)
    happy = dict(face_open_vis=0.0, blink_vis=1.0)
    poses = {
        "think": dict(rest, near_arm_u=-150.0, near_arm_l=-20.0, head=-8.0, eye_squint=0.4),
        "peek": dict(rest, near_arm_u=-100.0, near_arm_l=-50.0, far_arm_u=-95.0, far_arm_l=-50.0, head=14.0, torso=6.0),
        "push": dict(rest, near_arm_u=-90.0, near_arm_l=0.0, far_arm_u=-80.0, far_arm_l=0.0, torso=10.0, **fierce),
        "knock": dict(rest, near_arm_u=-75.0, near_arm_l=-30.0),
        "fold": dict(rest, near_arm_u=-130.0, near_arm_l=40.0, head=-10.0, eye_squint=0.6),
        "win": dict(rest, near_arm_u=-165.0, near_arm_l=-10.0, far_arm_u=-160.0, far_arm_l=-10.0, head=-10.0, **happy),
        "lose": dict(rest, torso=14.0, head=22.0, near_arm_u=-10.0, far_arm_u=-10.0, eye_squint=0.8),
        "reveal": dict(rest, near_arm_u=-95.0, near_arm_l=-10.0, far_arm_u=-90.0, far_arm_l=-10.0, head=-6.0),
        "lean_in": dict(rest, torso=10.0, head=8.0, **fierce),
        # A hand up to the headphone: the visor's switch.
        "face_switch": dict(rest, near_arm_u=-170.0, near_arm_l=-40.0, head=-4.0),
    }
    blink = dict(happy)
    # It has no mouth: it talks with its head and its eyes.
    talk = [dict(head=-4.0, eye_squint=0.3), dict(head=3.0)]
    faces = {
        "poker_face": FaceSet(
            alt=dict(visor="off"),
            switch="face_switch",
            enter=[dict(visor=stage) for stage in CRT_OFF],
            leave=[dict(visor=stage) for stage in CRT_ON],
        )
    }
    return frame, lerp_pose, rest, blink, talk, poses, faces


#: The visor switching off, like an old screen: the eyes squash, become one
#: bright line, the line becomes a dot, the dot goes out. Each stage is
#: ``("squash", height, width, whiteness)`` or ``("line", length, whiteness, alpha)``.
CRT_OFF = [("squash", 0.5, 1.0, 0.25), ("squash", 0.16, 1.1, 0.6), ("line", 1.0, 0.85, 1.0), ("line", 0.3, 1.0, 1.0), ("line", 0.06, 1.0, 0.6)]
#: And on again: a dot, a line, the eyes opening out of it.
CRT_ON = [("line", 0.06, 1.0, 0.8), ("line", 0.7, 0.9, 1.0), ("squash", 0.2, 1.08, 0.55), ("squash", 0.62, 1.0, 0.2)]

EYE = np.array([13.0, 239.0, 255.0])


def visor_frame(lit: np.ndarray, bare: np.ndarray, visor, scale: float) -> Image.Image:
    """Scout's frame with its visor off (``"off"``) or at a stage of the
    switch (`CRT_OFF`, `CRT_ON`). ``lit`` is the frame with its face, ``bare``
    the same frame with no face layers: they differ on the screen."""
    screen = np.abs(lit.astype(np.int16) - bare.astype(np.int16)).max(-1) > 8
    rgb = lit[..., :3].astype(np.float32)
    # The eyes are the screen's cyan, with their soft edges into the black.
    glow = np.clip((np.minimum(rgb[..., 1], rgb[..., 2]) - rgb[..., 0]) / 60.0, 0.0, 1.0) * screen
    out = lit.astype(np.float32)
    out[..., :3] *= (1.0 - glow)[..., None]
    if visor != "off":
        layer = eye_stage(glow, visor, scale) * screen
        colour = lambda white: EYE + (255.0 - EYE) * white  # noqa: E731
        white = visor[3] if visor[0] == "squash" else visor[2]
        out[..., :3] = out[..., :3] * (1.0 - layer[..., None]) + colour(white) * layer[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def eye_stage(glow: np.ndarray, stage, scale: float) -> np.ndarray:
    """The coverage of the eyes at one stage of the switch, on the frame."""
    ys, xs = np.nonzero(glow > 0.5)
    centre = np.array([xs.mean(), ys.mean()])
    # The axis through both eyes follows the head's tilt.
    left, right = xs < np.median(xs), xs >= np.median(xs)
    axis = np.array([xs[right].mean() - xs[left].mean(), ys[right].mean() - ys[left].mean()])
    axis /= np.linalg.norm(axis)
    normal = np.array([-axis[1], axis[0]])
    h, w = glow.shape
    gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
    du = (gx - centre[0]) * axis[0] + (gy - centre[1]) * axis[1]
    dn = (gx - centre[0]) * normal[0] + (gy - centre[1]) * normal[1]
    if stage[0] == "squash":
        _kind, height, width, _white = stage
        # Sample the eyes where this pixel was before the squash.
        sx = centre[0] + axis[0] * du / width + normal[0] * dn / height
        sy = centre[1] + axis[1] * du / width + normal[1] * dn / height
        ix, iy = np.clip(np.rint(sx).astype(int), 0, w - 1), np.clip(np.rint(sy).astype(int), 0, h - 1)
        return glow[iy, ix]
    _kind, length, _white, alpha = stage
    pu = (xs - centre[0]) * axis[0] + (ys - centre[1]) * axis[1]
    half = max(float(np.abs(pu).max()) * length, 0.8 * scale)
    thick = 0.8 * scale
    along = np.clip(np.abs(du) - half, 0.0, None)
    d = np.hypot(along, dn)
    core = np.clip(thick + 0.8 - d, 0.0, 1.0)
    halo = 0.35 * np.clip(1.0 - (d - thick) / (2.5 * scale), 0.0, 1.0)
    return np.maximum(core, halo) * alpha


# --------------------------------------------------------------------------
# Fia: a character of chargen, posed by its pose kit and drawn from her rig


def fia():
    """Fia: an inventor who measures twice. She sits up straight, rests her
    gloved hands on the rail, and her face does the talking: her rig has
    the emotions and the mouth shapes."""
    import tempfile
    from functools import partial

    from ambition_sprite2d_renderer.targets.characters import fia as F
    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.chargen.spec import check
    from ambition_sprite2d_renderer.chargen.motion import Kit as PoseKit, Clip as ChargenClip
    from ambition_sprite2d_renderer.chargen.rig import write_character

    spec = F.load_spec("fia")
    figure = build(check(spec))
    kit = PoseKit(figure)
    view = F.FIA_DEFAULT_VIEW
    scale = 5

    def pose_of(p: dict):
        return kit.pose(
            lean=p["lean"],
            head=p["head"],
            rh=kit.hand("right", *p["rh"]),
            lh=kit.hand("left", *p["lh"]),
            face=p["face"],
            vis=p["vis"],
            blink=p["blink"],
        )

    def frames_of(poses: List[dict]) -> List[Frame]:
        library = F.motion_library("fia", figure)
        names = []
        for i, p in enumerate(poses):
            name = f"poker_{i}"
            library[name] = ChargenClip(name, 1, 100, False, [(0.0, pose_of(p))], view, "misc")
            names.append(name)
        out_dir = Path(tempfile.mkdtemp(prefix="fia-poker-"))
        with F.using_art("fia"):
            files = write_character(spec, out_dir, clips=partial(F.fia_clips, library=library, target="fia"), library=library,
                                    clips_by_view={view: set(names)}, include_mirror=False)
        sheet = F.FiaPoseSheet(files.rigs, tuple(names), files.mirrored_rigs, target="fia")
        doc = sheet.docs[view]
        doc.frame["render_scale"] = scale
        out = []
        for name in names:
            img = sheet.render_frame(name, 0, 1)
            world, _ = doc.solve(name, 0.0)
            pelvis = world["pelvis"].origin
            near = world["near_arm_hand"].tip
            far = world["far_arm_hand"].tip
            out.append(Frame(img, (pelvis[0] * scale, (pelvis[1] - 4.0) * scale), (near[0] * scale, near[1] * scale),
                             (far[0] * scale, far[1] * scale)))
        return out

    frames_of.batch = True  # type: ignore[attr-defined]

    rest = dict(lean=3.0, head=(0.0, 0.0), rh=(0.5, 0.72, 0.12), lh=(0.6, 0.74, 0.1), face="neutral", vis="rest", blink=0.0)
    poses = {
        "think": dict(rest, rh=(0.3, -0.02, -0.05), head=(-6.0, 0.0), face="look_up"),
        "peek": dict(rest, rh=(0.45, 0.35, 0.0), lh=(0.5, 0.38, 0.05), head=(14.0, 0.0), face="look_down", lean=6.0),
        "push": dict(rest, lh=(0.95, 0.55, 0.1), lean=10.0, face="determined"),
        "knock": dict(rest, lh=(0.62, 0.52, 0.1)),
        "fold": dict(rest, lh=(0.8, 0.32, 0.22), head=(-4.0, 0.0), face="sad"),
        "win": dict(rest, rh=(0.1, -0.9, 0.2), face="happy"),
        "lose": dict(rest, lean=12.0, head=(16.0, 0.0), face="sad", rh=(0.4, 0.85, 0.12), lh=(0.45, 0.86, 0.1)),
        "reveal": dict(rest, rh=(0.85, 0.6, 0.12), lh=(0.9, 0.62, 0.1), face="surprised"),
        "lean_in": dict(rest, lean=10.0, head=(4.0, 0.0), face="smug"),
    }
    blink = dict(blink=1.0)
    talk = [dict(vis="a"), dict(vis="o")]
    return frames_of, lerp_pose_dict, rest, blink, talk, poses


# --------------------------------------------------------------------------
# residents made by the character generator


def resident(target: str, temper: Dict[str, dict], held: Tuple[str, ...] = ()):
    """A resident of `data/townsfolk`, with its own gear but for what is in
    `held`. `temper` changes the shared poses to how this one plays."""
    import tempfile

    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.chargen.motion import Clip as ChargenClip, Kit as PoseKit, build_library
    from ambition_sprite2d_renderer.chargen.rig import write_character
    from ambition_sprite2d_renderer.chargen.sheets import RiggedCharacter
    from ambition_sprite2d_renderer.targets.characters import townsfolk as T

    view = "front_3q"
    scale = 5
    spec, game = T.load(T.SPECS / f"{target}.chargen.yaml")
    # A weapon stays off the table: the hands are for cards.
    game = {**game, "gear": [g for g in game.get("gear", []) if g not in held]}

    def frames_of(poses: List[dict]) -> List[Frame]:
        with T._resident_rig_options(game) as options:
            figure = build(spec)
            kit = PoseKit(figure)
            library = dict(build_library(figure, options["grip"]))
            names = []
            for i, p in enumerate(poses):
                pose = kit.pose(
                    lean=p["lean"], head=p["head"], face=p["face"], vis=p["vis"], blink=p["blink"],
                    rh=kit.hand("right", *p["rh"]), lh=kit.hand("left", *p["lh"]),
                )
                names.append(f"cards_{i}")
                library[names[-1]] = ChargenClip(names[-1], 1, 100, False, [(0.0, pose)], view, "misc")
            files = write_character(spec, Path(tempfile.mkdtemp(prefix=f"{target}-cards-")), library=library,
                                    clips_by_view={view: set(names)}, include_mirror=False, **options)
            sheet = RiggedCharacter(files.rigs, tuple(names), files.mirrored_rigs)
            doc = sheet.docs[view]
            doc.frame["render_scale"] = scale
            out = []
            for name in names:
                img = sheet.render_frame(name, 0, 1)
                world, _ = doc.solve(name, 0.0)
                pelvis, near, far = world["pelvis"].origin, world["near_arm_hand"].tip, world["far_arm_hand"].tip
                out.append(Frame(img, (pelvis[0] * scale, (pelvis[1] - 4.0) * scale), (near[0] * scale, near[1] * scale),
                                 (far[0] * scale, far[1] * scale)))
            return out

    frames_of.batch = True  # type: ignore[attr-defined]

    rest = dict(lean=3.0, head=(0.0, 0.0), rh=(0.5, 0.72, 0.12), lh=(0.6, 0.74, 0.1), face="neutral", vis="rest", blink=0.0)
    poses = {
        "think": dict(rest, rh=(0.3, -0.02, -0.05), head=(-6.0, 0.0), face="look_up"),
        "peek": dict(rest, rh=(0.45, 0.35, 0.0), lh=(0.5, 0.38, 0.05), head=(14.0, 0.0), face="look_down", lean=6.0),
        "push": dict(rest, lh=(0.95, 0.55, 0.1), lean=11.0, face="determined"),
        "knock": dict(rest, lh=(0.62, 0.52, 0.1)),
        "fold": dict(rest, lh=(0.8, 0.32, 0.22), head=(-4.0, 0.0), face="sad"),
        "win": dict(rest, rh=(0.1, -0.9, 0.4), head=(-6.0, 0.0), face="happy"),
        "lose": dict(rest, lean=13.0, head=(16.0, 0.0), face="sad", rh=(0.4, 0.85, 0.12), lh=(0.45, 0.86, 0.1)),
        "reveal": dict(rest, rh=(0.85, 0.6, 0.12), lh=(0.9, 0.62, 0.1), face="surprised"),
        "lean_in": dict(rest, lean=11.0, head=(4.0, 0.0), face="determined"),
    }
    poses = {name: dict(pose, **temper.get(name, {})) for name, pose in poses.items()}
    return frames_of, lerp_pose_dict, rest, dict(blink=1.0), [dict(vis="a"), dict(vis="o")], poses


def knight():
    """Sir Cumference: he sits as straight as his armour lets him, and wins
    with a fist in the air."""
    return resident("valley_knight", {"lose": dict(lean=8.0), "lean_in": dict(lean=8.0)},
                    held=("laser_sword",))


def cricket():
    """Cricket, the young wizard: all of her goes into a win or a loss."""
    return resident("hobford_cricket", {
        "win": dict(rh=(0.1, -0.95, 0.4), lh=(0.2, -0.9, 0.35), head=(-10.0, 0.0)),
        "lean_in": dict(face="happy", lean=14.0),
    })


# --------------------------------------------------------------------------
# Duckworth: the duck rig, without his shield


def duckworth():
    """Duckworth: his shield is against his chair. He talks with his wings."""
    from dataclasses import fields, replace

    from ambition_sprite2d_renderer.targets.characters import hobford_duckworth as H

    duck = H.duck
    costume = replace(H.COSTUME, paint_gear=lambda fig, pose, near_tip: None)
    scale = duck.SUPER
    # The table hides him from the hip down, so no pose moves his legs.
    at = dict(x=0.0, y=0.0, seated=1.0)

    def frame(pose: dict) -> Frame:
        image = Image.new("RGBA", (duck.FRAME_W * scale, duck.FRAME_H * scale))
        drawn = duck.Pose(**pose)
        duck._draw_character(image, drawn, costume)
        x, y = 64.0 + drawn.x, 70.0 + drawn.y

        def tip(root: Point, reach: float, degrees: float) -> Point:
            a = math.radians(degrees)
            return ((x + root[0] + reach * math.cos(a)) * scale, (y + root[1] + reach * math.sin(a)) * scale)

        return Frame(image, (x * scale, (y + 17.0) * scale), tip((14.0, -2.0), 25.0, drawn.wing_r), tip((-13.0, -3.0), 24.0, drawn.wing_l))

    names = {f.name for f in fields(duck.Pose)}
    assert {"wing_l", "wing_r", "lean", "head_tilt", "beak_open", "eye_closed"} <= names
    rest = dict(at, lean=2.0, wing_r=48.0, wing_l=112.0, beak_open=0.0, eye_closed=False)
    poses = {
        "think": dict(rest, wing_r=-62.0, lean=-3.0),
        "peek": dict(rest, wing_r=22.0, wing_l=70.0, lean=12.0),
        "push": dict(rest, wing_r=6.0, lean=11.0),
        "knock": dict(rest, wing_r=34.0, lean=5.0),
        "fold": dict(rest, wing_r=-18.0, lean=-7.0),
        "win": dict(rest, wing_r=-70.0, wing_l=250.0, lean=-5.0, beak_open=0.9),
        "lose": dict(rest, wing_r=64.0, wing_l=100.0, lean=17.0, eye_closed=True),
        "reveal": dict(rest, wing_r=10.0, wing_l=60.0, lean=6.0, beak_open=0.5),
        "lean_in": dict(rest, wing_r=40.0, lean=13.0),
    }
    return frame, lerp_pose_dict, rest, dict(eye_closed=True), [dict(beak_open=0.8), dict(beak_open=0.45)], poses


CHARACTERS: Dict[str, Callable] = {
    "npc_galwah": galwah, "card_shark": card_shark, "player_robot_v3": scout, "npc_fia": fia,
    "npc_fantasy_knight": knight, "npc_hobford_cricket": cricket, "npc_hobford_duckworth": duckworth,
}


# --------------------------------------------------------------------------
# rendering, cutting and packing


@dataclass
class FacePack:
    """A face set as published: the twin of every frame, and the frames of
    the switch."""

    name: str
    switch: str
    frames: List[int]
    enter: List[int]
    leave: List[int]


def render_character(cid: str):
    made = CHARACTERS[cid]()
    frame_fn, lerp_pose, rest, blink, talk, poses = made[:6]
    faces: Dict[str, FaceSet] = made[6] if len(made) > 6 else {}
    frames: List[Frame] = []
    clips: List[Clip] = []

    wanted: List[dict] = []

    def add(pose: dict) -> int:
        wanted.append(pose)
        return len(wanted) - 1

    def with_face(pose: dict, extra: dict) -> dict:
        return dict(pose, **extra)

    r = add(rest)
    clips.append(Clip("rest", [r], blink=add(with_face(rest, blink)), talk=[add(with_face(rest, t)) for t in talk]))
    # The shared poses, then the character's own (such as a face switch).
    for name in POSES + [n for n in poses if n not in POSES]:
        target = poses[name]
        seq = [add(lerp_pose(rest, target, ease((s + 1) / STEPS))) for s in range(STEPS)]
        clip = Clip(name, seq)
        if name in ("think", "peek", "lean_in", "push"):
            clip.blink = add(with_face(target, blink))
        if name in ("think", "lean_in", "win", "lose", "reveal"):
            clip.talk = [add(with_face(target, talk[0]))]
        clips.append(clip)
    packs: List[FacePack] = []
    base_count = len(wanted)
    for name, face in faces.items():
        twins = [add(with_face(wanted[i], face.alt)) for i in range(base_count)]
        at = poses[face.switch]
        packs.append(FacePack(name, face.switch, twins, [add(with_face(at, e)) for e in face.enter],
                              [add(with_face(at, e)) for e in face.leave]))
    t = time.time()
    if getattr(frame_fn, "batch", False):
        frames.extend(frame_fn(wanted))
    else:
        for pose in wanted:
            frames.append(frame_fn(pose))
    print(f"  {cid}: {len(frames)} frames in {time.time() - t:.1f}s", flush=True)
    return frames, clips, packs


def cut_and_pack(out: Path, cid: str, frames: List[Frame], clips: List[Clip], faces: Sequence[FacePack] = (), pad: int = 6) -> None:
    # One box for all frames: everything above the lowest table line, plus a
    # little below it for the rail to cover.
    boxes = []
    below = 40
    for f in frames:
        a = np.asarray(f.image)[..., 3]
        ys, xs = np.nonzero(a > 8)
        bottom = int(f.anchor[1]) + below
        keep = ys <= bottom
        boxes.append((xs[keep].min(), ys[keep].min(), xs[keep].max(), bottom))
    x0 = max(0, min(b[0] for b in boxes) - pad)
    y0 = max(0, min(b[1] for b in boxes) - pad)
    x1 = max(b[2] for b in boxes) + pad
    y1 = max(b[3] for b in boxes)
    w, h = x1 - x0, y1 - y0
    # Frames that come out the same share one cell: a blank visor makes many.
    cells: Dict[bytes, int] = {}
    cuts: List[Image.Image] = []
    cell_of: List[int] = []
    for f in frames:
        cut = f.image.crop((x0, y0, x1, y1))
        # Fade out what hangs below the table line, so no edge shows if the
        # rail does not cover all of it.
        arr = np.asarray(cut).astype(np.float32)
        line = f.anchor[1] - y0
        ramp = np.clip(1.0 - (np.arange(h)[:, None] - (line + below * 0.5)) / (below * 0.5), 0, 1)
        arr[..., 3] *= ramp
        data = arr.astype(np.uint8)
        key = data.tobytes()
        if key not in cells:
            cells[key] = len(cuts)
            cuts.append(Image.fromarray(data, "RGBA"))
        cell_of.append(cells[key])
    cols = max(1, int(math.ceil(math.sqrt(len(cuts) * h / w))))
    rows = int(math.ceil(len(cuts) / cols))
    atlas = Image.new("RGBA", (cols * w, rows * h), (0, 0, 0, 0))
    for i, cut in enumerate(cuts):
        atlas.alpha_composite(cut, ((i % cols) * w, (i // cols) * h))
    entries = []
    for f, cell in zip(frames, cell_of):
        cx, cy = (cell % cols) * w, (cell // cols) * h
        entries.append(
            dict(
                rect=(cx, cy, w, h),
                anchor=(f.anchor[0] - x0, f.anchor[1] - y0),
                near_hand=(f.near_hand[0] - x0, f.near_hand[1] - y0),
                far_hand=(f.far_hand[0] - x0, f.far_hand[1] - y0),
            )
        )
    # A palette of 256 colours: these are flat cartoon colours, and the
    # atlas is five times smaller for it with no visible change.
    atlas.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(out / f"{cid}.png", optimize=True)

    def pt(p):
        return f"({p[0]:.1f}, {p[1]:.1f})"

    lines = ["(", f'    character: "{cid}",', f"    frame_size: ({w}, {h}),", "    frames: ["]
    for e in entries:
        x, y, fw, fh = e["rect"]
        lines.append(f"        (rect: ({x}, {y}, {fw}, {fh}), anchor: {pt(e['anchor'])}, near_hand: {pt(e['near_hand'])}, far_hand: {pt(e['far_hand'])}),")
    lines.append("    ],")
    lines.append("    clips: [")
    for c in clips:
        blink = f"Some({c.blink})" if c.blink is not None else "None"
        lines.append(f'        (name: "{c.name}", frames: {list(c.frames)}, blink: {blink}, talk: {list(c.talk)}),')
    lines.append("    ],")
    lines.append("    faces: [")
    for face in faces:
        lines.append(f'        (name: "{face.name}", switch: "{face.switch}", frames: {list(face.frames)}, enter: {list(face.enter)}, leave: {list(face.leave)}),')
    lines.append("    ],")
    lines.append(")")
    (out / f"{cid}.puppet.ron").write_text("\n".join(lines) + "\n")
    print(f"{cid}: {len(frames)} frames ({len(cuts)} cells) of {w}x{h}, atlas {atlas.size}, {(out / f'{cid}.png').stat().st_size // 1024} KiB")


def render(out_dir, **opts):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    assert sorted(CHARACTER_IDS) == sorted(CHARACTERS), "CHARACTER_IDS names every character drawn here"
    for cid in CHARACTER_IDS:
        frames, clips, faces = render_character(cid)
        cut_and_pack(out, cid, frames, clips, faces)
    return [out / name for name in SHEET_FILES]
