"""Peyote Lean: the coyote outlaw who rides with Marshal Gallus (gate
addresses SIDING and LEADENSADDLE).

Drawn from Jon's character sheets (``assets/concept_art/misc/Peyote Lean*.png``):
a very tall, narrow coyote with his hips forward and his shoulders laid back.
His ears stand up through a wide hat whose brim comes down to a point in
front; his snout is in a strapped cage with a brass tag; a tattered duster
hangs open over a gun belt with a star on its buckle, a fringed cape lies on
his shoulders, a coil of rope is on his far hip.

A PAPER DOLL of real pieces: ``_peyote_lean_doll`` paints them from
``assets/peyote_lean.svg``, ``_peyote_lean_pose`` puts a pose on his joints and
``_peyote_lean_cloth`` swings what hangs from him. This module puts the pieces
on the joints, back to front, for three views: from the side turned a little to
the viewer (all his fighting rows), the same with his face to the viewer
(``walk_toward``), and from behind.

He carries his revolver as the held item ``frontier_revolver``, so no row draws
it: the track ``near_hand`` turns with the line of the gun (`posed_hand.rs` in
the game). His left is drawn as his right turned over by the game, as for the
other residents.
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_flipbook import TWEEN_SMOOTH_POSE, publish_rig_flipbook
from ...authoring.portrait import FaceGuide, PortraitClip, render_framed_portrait, write_portrait_sheet
from ...authoring.sheet_build import build_sheet, write_canonical
from ...chargen.pose3d import ITEM_REST
from ...core.measure import body_metrics_for_box
from . import _peyote_lean_pose as body
from ._peyote_lean_cloth import Drive, Hang, shape, swing
from ._peyote_lean_doll import K, SHEET, Piece, heading, hang, outline, raster

Point = Tuple[float, float]

TARGET_NAME = "peyote_lean"
FRAME_SIZE = (460, 400)
#: The floor and the place of his hips across the frame.
FLOOR = 350.0
CENTER = 230.0
SUPER = 3

#: His head is a tenth larger than on the sheet: the eye and the cage must read
#: on a body 77 world units tall.
HEAD = 1.1
SHOULDER, ELBOW, WRIST, GRIP = (430.0, 385.0), (403.0, 616.0), (352.0, 800.0), (348.0, 845.0)
TAIL_ROOT = (500.0, 770.0)
_DOWN = 300.0


def _upright(x: float, y: float, **kw) -> Piece:
    return Piece((x, y), (x, y + _DOWN), **kw)


PIECES: Dict[str, Piece] = {
    "tail": Piece((705.0, 758.0), (912.0, 1000.0), 0.12, 1.45, flip=True),
    "lining": Piece((590.0, 640.0), (590.0, 1110.0), 0.15),
    "far_flap": Piece((690.0, 655.0), (775.0, 1240.0), 0.2),
    "near_flap": Piece((440.0, 440.0), (215.0, 1230.0), 0.25),
    "cape": Piece((440.0, 345.0), (375.0, 560.0), 0.35),
    "torso": _upright(600.0, 655.0),
    "pelvis": _upright(600.0, 700.0),
    "neck": _upright(525.0, 345.0),
    "scarf": _upright(560.0, 350.0),
    "collar": _upright(480.0, 340.0),
    "holster": Piece((515.0, 690.0), (508.0, 860.0)),
    "rope": Piece((690.0, 690.0), (690.0, 950.0)),
    "head": _upright(548.0, 292.0, grow=HEAD),
    "lid": _upright(548.0, 1442.0, grow=HEAD),
    "far_ear": _upright(632.0, 142.0, grow=HEAD),
    "near_ear": _upright(536.0, 158.0, grow=HEAD),
    "tag": Piece((659.0, 312.0), (659.0, 405.0), grow=HEAD),
    "near_upper": Piece(SHOULDER, ELBOW),
    "near_fore": Piece(ELBOW, WRIST),
    "near_hand": Piece(GRIP, (332.0, 990.0)),
    "far_upper": Piece(SHOULDER, ELBOW, art="near_upper", shade=0.72),
    "far_cuff": Piece((963.0, 1766.0), (936.0, 1950.0), art="cuff", shade=0.8),
    "far_fore": Piece(ELBOW, WRIST, art="near_fore", shade=0.78),
    "far_hand": Piece((688.0, 588.0), (674.0, 700.0), shade=0.92),
    "near_thigh": Piece((598.0, 700.0), (485.0, 992.0), art="thigh"),
    "near_shin": Piece((604.0, 985.0), (607.0, 1318.0), art="shin"),
    "near_foot": Piece((607.0, 1318.0), (607.0, 1378.0), art="foot"),
    "far_thigh": Piece((598.0, 700.0), (485.0, 992.0), art="thigh", shade=0.8),
    "far_shin": Piece((604.0, 985.0), (607.0, 1318.0), art="shin", shade=0.85),
    "far_foot": Piece((607.0, 1318.0), (607.0, 1378.0), art="foot", shade=0.85),
    "front_head": _upright(1652.0, 420.0, grow=0.98),
    "front_neck": _upright(1655.0, 530.0),
    "back_head": _upright(1680.0, 940.0, grow=1.04),
    "back_ear_l": _upright(1614.0, 790.0, grow=1.3, art="back_ear"),
    "back_ear_r": _upright(1614.0, 790.0, grow=1.3, art="back_ear", flip=True),
    "back_collar": _upright(1680.0, 1000.0, grow=0.78),
    "back_coat": _upright(1680.0, 1295.0, grow=0.92),
    "back_flap_l": Piece((440.0, 440.0), (215.0, 1230.0), 0.25, art="near_flap"),
    "back_flap_r": Piece((440.0, 440.0), (215.0, 1230.0), 0.25, art="near_flap", flip=True, shade=0.9),
    "back_cape_l": Piece((440.0, 345.0), (375.0, 560.0), 0.35, art="cape"),
    "back_cape_r": Piece((440.0, 345.0), (375.0, 560.0), 0.35, art="cape", flip=True, shade=0.94),
}

SIDE = body.Camera("side", 1.0, 0.62)
#: Toward the viewer and away, a step goes mostly into the picture.
TOWARD = body.Camera("toward", 0.42, 0.62)
AWAY = body.Camera("away", 0.45, -0.95)
CLIMB = body.Camera("climb", 0.12, -1.0)

CAMERAS: Dict[str, body.Camera] = {"walk_toward": TOWARD, "idle_back": AWAY, "walk_away": AWAY, "ladder_climb": CLIMB}


def _even(rest: float, more: float = 0.0, tip: float = 0.0) -> Tuple[float, float, float]:
    return (rest, rest + more, rest + tip)


def _flap(name: str, rest: float = 0.0) -> Hang:
    return Hang(_even(rest or PIECES[name].rest), length=PIECES[name].length)


HANGS: Dict[str, Hang] = {
    "near_flap": _flap("near_flap"),
    "lining": _flap("lining"),
    "far_flap": _flap("far_flap"),
    "back_flap_l": _flap("back_flap_l", 9.0),
    "back_flap_r": _flap("back_flap_r", -9.0),
    "cape": Hang(_even(PIECES["cape"].rest), speed=(18.0, 14.0, 11.0), air=(0.35, 0.6, 0.9), follow=0.8, most=60.0),
    "back_cape_l": Hang(_even(9.0), speed=(18.0, 14.0, 11.0), air=(0.35, 0.6, 0.9), follow=0.8, most=60.0),
    "back_cape_r": Hang(_even(-9.0), speed=(18.0, 14.0, 11.0), air=(0.35, 0.6, 0.9), follow=0.8, most=60.0),
    "tail": Hang((64.0, 60.0, 40.0), speed=(12.0, 9.0, 7.0), air=(1.3, 1.5, 1.6), follow=0.7, length=PIECES["tail"].length),
    "back_tail": Hang((14.0, 4.0, -18.0), speed=(12.0, 9.0, 7.0), air=(0.6, 0.9, 1.1), follow=0.5, length=PIECES["tail"].length),
    "rope": Hang((0.0, 0.0, 0.0), speed=(11.0, 11.0, 11.0), air=(0.4, 0.4, 0.4), follow=0.2, damp=0.35, length=PIECES["rope"].length),
    "tag": Hang((0.0, 0.0, 0.0), speed=(13.0, 13.0, 13.0), air=(0.6, 0.6, 0.6), follow=0.0, damp=0.25),
    "ears": Hang((0.0, 0.0, 0.0), speed=(20.0, 16.0, 16.0), air=(0.3, 0.3, 0.3), follow=0.0, damp=0.4, most=28.0),
}


def _breeze(t: float) -> Point:
    """A light air that moves the cloth while he stands."""
    return (0.05 + 0.07 * math.sin(math.tau * t), 0.0)


#: The air a row moves through, in weights of the cloth: (back, up).
WIND: Dict[str, Callable[[float], Point]] = {
    **{row: _breeze for row in ("idle", "idle_back", "aim", "talk", "fight_idle", "interact")},
    "walk": lambda t: (0.12, 0.0), "walk_toward": lambda t: (0.05, 0.0), "walk_away": lambda t: (0.05, 0.0),
    "fight_walk": lambda t: (0.08, 0.0),
    "run": lambda t: (0.75, 0.12),
    "skid": lambda t: (0.6 - 1.1 * min(1.0, t * 1.6), 0.0),
    "jump": lambda t: (0.25, -0.2 + 0.4 * t), "fall": lambda t: (0.3, 0.75 + 0.06 * math.sin(math.tau * t)),
    "land": lambda t: (0.1, 0.7 * max(0.0, 1.0 - 3.0 * t)),
    "shoot": lambda t: (0.55 * max(0.0, 1.0 - abs(t - 0.45) / 0.3), 0.0),
    "launch_up": lambda t: (0.2, -0.6 * min(1.0, 2.0 * t)), "launch_horizontal": lambda t: (-0.9 * min(1.0, 2.0 * t), 0.0),
    "launch_down": lambda t: (0.0, 0.9 * min(1.0, 2.0 * t)),
}

#: Rows whose lowest boot sets the floor: a run's feet ride his hips.
PLANTED = ("run",)
#: Rows with his eyes shut, from this part of the row on.
SHUT: Dict[str, float] = {
    "hurt": 0.2, "death": 0.1, "death_idle": 0.0, "hit_high": 0.2, "hit_mid": 0.2, "hit_low": 0.2, "hit_air": 0.15,
    "launch_up": 0.15, "launch_horizontal": 0.15, "launch_down": 0.1, "tumble": 0.0, "prone_face_up": 0.0,
    "prone_face_down": 0.0, "grabbed": 0.0,
}


def _turned(at: Point, joint: Point, sheet: Point, turn: float, grow: float = 1.0) -> Point:
    """Where the sheet's point is when the piece on ``joint`` is at ``at``, turned."""
    r = math.radians(turn)
    c, s = math.cos(r), math.sin(r)
    x, y = (sheet[0] - joint[0]) * grow, (sheet[1] - joint[1]) * grow
    return (at[0] + x * c - y * s, at[1] + x * s + y * c)


class Stand:
    """The joints of one moment on the picture plane, and the turns of the
    pieces that carry the others."""

    def __init__(self, pose, camera: body.Camera, up: float = 0.0) -> None:
        self.j3 = body.joints(pose)
        self.j = {k: camera.see((v[0], v[1] + up, v[2])) for k, v in self.j3.items() if not k.endswith("_item")}
        across = max(0.25, abs(camera.fore))
        self.hips = pose.spin * across
        self.trunk = (pose.spin + pose.lean) * across + pose.side * camera.side
        self.neck = self.trunk + pose.head[0] * 0.5 * across
        self.head = self.trunk + pose.head[0] * across + pose.head[1] * camera.side * 0.5

    def on_trunk(self, sheet: Point) -> Point:
        return _turned(self.j["waist"], PIECES["torso"].joint, sheet, self.trunk)

    def on_hips(self, sheet: Point) -> Point:
        return _turned(self.j["hips"], PIECES["pelvis"].joint, sheet, self.hips)

    def head_at(self) -> Point:
        neck = PIECES["neck"].joint
        return _turned(self.on_trunk(neck), neck, PIECES["head"].joint, self.neck)

    def on_head(self, sheet: Point) -> Point:
        return _turned(self.head_at(), PIECES["head"].joint, sheet, self.head, HEAD)

    def boots(self) -> float:
        """The lowest point of his boots."""
        return max(self.j[f"{s}_ankle"][1] + body.sole(body.boot_pitch(self.j3, s)) for s in ("right", "left"))


def _times(count: int, loop: bool) -> List[float]:
    return [i / count for i in range(count)] if loop else [i / max(1, count - 1) for i in range(count)]


def _still(_t: float) -> Point:
    return (0.0, 0.0)


def _drives(at: Callable[[float], Stand], wind: Callable[[float], Point], camera: body.Camera) -> Dict[str, Callable[[float], Drive]]:
    """What moves each hanging piece."""
    def air(t: float) -> Point:
        x, y = wind(t)
        return (x * max(0.2, camera.fore), y)

    def arm(t: float) -> float:
        """The gun arm lifts the cape that lies on it."""
        j = at(t).j
        raised = heading(j["right_shoulder"], j["right_elbow"]) - 7.0 - at(t).trunk
        return min(35.0, 0.35 * raised) if raised > 0.0 else min(12.0, -0.12 * raised)

    def trunk(sheet: Point, push=lambda t: 0.0):
        return lambda t: Drive(at(t).on_trunk(sheet), at(t).trunk, air(t), push(t))

    def hips(sheet: Point):
        return lambda t: Drive(at(t).on_hips(sheet), at(t).hips, air(t))

    def head(sheet: Point):
        return lambda t: Drive(at(t).on_head(sheet), 0.0, air(t))

    out = {"lining": hips(PIECES["lining"].joint)}
    if camera.side < 0.0:
        return {**out, "back_flap_l": trunk(BACK_FLAPS[0]), "back_flap_r": trunk(BACK_FLAPS[1]),
                "back_cape_l": trunk(BACK_CAPES[0]), "back_cape_r": trunk(BACK_CAPES[1]), "back_tail": hips(BACK_TAIL),
                "ears": head(PIECES["near_ear"].joint)}
    return {**out, "near_flap": trunk(PIECES["near_flap"].joint), "far_flap": hips(PIECES["far_flap"].joint),
            "cape": trunk(PIECES["cape"].joint, arm), "tail": hips(TAIL_ROOT), "rope": hips(PIECES["rope"].joint),
            "tag": head(PIECES["tag"].joint), "ears": head(PIECES["near_ear"].joint)}


#: From behind, the halves of the skirt and of the cape meet on his spine.
BACK_FLAPS = ((540.0, 440.0), (660.0, 440.0))
BACK_CAPES = ((534.0, 366.0), (666.0, 366.0))
BACK_TAIL = (606.0, 672.0)


@lru_cache(maxsize=64)
def _row(animation: str):
    """Each frame of a row: how he stands, and the turns of what hangs."""
    clip = body.library()[animation]
    camera = CAMERAS.get(animation, SIDE)
    times = _times(clip.frames, clip.loop)
    up = 0.0
    if animation in PLANTED:
        up = -max(Stand(body.clip_pose(animation, t), camera).boots() for t in times)

    @lru_cache(maxsize=None)
    def at(t: float) -> Stand:
        return Stand(body.clip_pose(animation, t), camera, up)

    drives = _drives(at, WIND.get(animation, _still), camera)
    hung = {name: swing(HANGS[name], drive, clip.frames, clip.ms / 1000.0, clip.loop) for name, drive in drives.items()}
    return [(at(t), {name: heads[i] for name, heads in hung.items()}) for i, t in enumerate(times)]


class Painter:
    """Places the pieces of one frame, back to front. ``finish`` lifts him so
    far that no limb is under the floor, lays the cloth on the floor, and
    paints."""

    def __init__(self) -> None:
        self.draws: list = []

    def put(self, name: str, at: Point, turn: float, *, bend=(0.0, 0.0), long: float = 1.0, wide: float = 1.0,
            spun: float = 0.0, cloth: bool = False, track: str = "") -> None:
        self.draws.append((name, at, turn, bend, long, wide, spun, cloth, track or name))

    def limb(self, name: str, a: Point, b: Point) -> None:
        """A piece along the line ``a`` to ``b``, shorter where it points at the viewer."""
        self.put(name, a, heading(a, b), long=max(0.35, min(1.1, math.dist(a, b) / PIECES[name].length)))

    def hang(self, name: str, at: Point, heads: Sequence[float], hang: str = "") -> None:
        turn, mid, tip = shape(heads, HANGS[hang or name].rest)
        self.put(name, at, turn + HANGS[hang or name].rest[0], bend=(mid, tip), cloth=True)

    def fist(self, st: Stand) -> None:
        """The hand on the gun. The game lays the gun along the line 24 degrees
        above forward in an unturned hand, so the draw turns with the GUN and
        the turn of the fist on its forearm is painted into its picture."""
        a, b = st.j["right_elbow"], st.j["right_wrist"]
        fore = heading(a, b)
        item = st.j3.get("right_item")
        # A gun that no pose points hangs a little out of the forearm's line.
        up = math.degrees(math.atan2(-item[1], item[2])) if item else 22.0 - 90.0 - fore
        turn = ITEM_REST - up
        kept = round(((fore - turn + 180.0) % 360.0 - 180.0) / 15.0) * 15.0
        self.put("near_hand", hang(b, fore, 45.0), turn, spun=kept)

    @staticmethod
    def _bottom(draw, turn: Optional[float] = None) -> float:
        name, at, angle, bend, long, _wide, spun, _cloth, _track = draw
        r = math.radians(angle if turn is None else turn)
        points = outline(PIECES[name], name, bend, spun)
        return at[1] + float((points[:, 0] * math.sin(r) + points[:, 1] * long * math.cos(r)).max())

    def finish(self, fine: int = 0) -> Image.Image:
        """The frame; or, for a close-up, the picture at ``fine`` pixels a frame pixel."""
        density = fine or SUPER
        lift = max(0.0, max(self._bottom(d) for d in self.draws if not d[7]) - 1.0)
        canvas = Image.new("RGBA", tuple(v * density for v in FRAME_SIZE), (0, 0, 0, 0))
        for draw in self.draws:
            name, at, turn, bend, long, wide, spun, cloth, track = draw
            if cloth:
                turn = self._laid(draw, turn, lift)
            image, pivot = raster(PIECES[name], name, float(density), bend, spun)
            x = (CENTER + at[0] * K) * density
            y = (FLOOR + (at[1] - lift) * K) * density
            rigdoc.blit_rotated(canvas, image, pivot, (round(x), round(y)), turn, part_name=track, scale_x=wide, scale_y=long)
        if fine:
            return canvas
        return rigdoc.downsampled_canvas(canvas, FRAME_SIZE, Image.Resampling.LANCZOS)

    def _laid(self, draw, turn: float, lift: float) -> float:
        """``turn``, further round until the cloth is off the floor."""
        way = math.copysign(1.0, turn)
        for _ in range(40):
            if self._bottom(draw, turn) - lift <= 4.0 or abs(turn) > 150.0:
                break
            turn += 3.0 * way
        return turn


def _legs(p: Painter, st: Stand, wide: float = 1.0) -> None:
    for side, pre in (("left", "far"), ("right", "near")):
        hip, knee, ankle = (st.j[f"{side}_{part}"] for part in ("hip", "knee", "ankle"))
        p.limb(f"{pre}_shin", knee, ankle)
        p.put(f"{pre}_foot", ankle, body.boot_pitch(st.j3, side) * max(0.4, wide), wide=wide)
        p.limb(f"{pre}_thigh", hip, knee)


def _far_arm(p: Painter, st: Stand) -> None:
    elbow, wrist = st.j["left_elbow"], st.j["left_wrist"]
    p.limb("far_fore", elbow, wrist)
    p.put("far_cuff", elbow, heading(st.j["left_shoulder"], elbow))
    p.put("far_hand", wrist, heading(elbow, wrist))


def paint_side(st: Stand, hung, *, shut: bool = False, face: bool = False, wide: float = 1.0, fine: int = 0) -> Image.Image:
    """He looks to the right, or (``face``) at the viewer."""
    p = Painter()
    j = st.j
    in_front = st.j3["left_wrist"][2] - st.j3["left_shoulder"][2] > -20.0
    p.hang("tail", st.on_hips(TAIL_ROOT), hung["tail"])
    p.hang("lining", st.on_hips(PIECES["lining"].joint), hung["lining"])
    p.hang("far_flap", st.on_hips(PIECES["far_flap"].joint), hung["far_flap"])
    if not in_front:
        _far_arm(p, st)
    p.limb("far_upper", j["left_shoulder"], j["left_elbow"])
    _legs(p, st, wide)
    p.put("rope", st.on_hips(PIECES["rope"].joint), hung["rope"][0], cloth=True)
    p.put("torso", j["waist"], st.trunk)
    p.put("pelvis", j["hips"], st.hips)
    p.hang("near_flap", st.on_trunk(PIECES["near_flap"].joint), hung["near_flap"])
    p.put("holster", st.on_hips(PIECES["holster"].joint), st.hips + PIECES["holster"].rest)
    if in_front:
        _far_arm(p, st)
    turn = st.head
    if face:
        p.put("front_neck", st.on_trunk((560.0, 345.0)), st.neck)
    else:
        p.put("neck", st.on_trunk(PIECES["neck"].joint), st.neck)
    p.put("scarf", st.on_trunk(PIECES["scarf"].joint), st.trunk)
    raised = j["right_wrist"][1] < min(j["right_elbow"][1], j["right_shoulder"][1] + 60.0) - 60.0
    if not raised:
        p.limb("near_fore", j["right_elbow"], j["right_wrist"])
    p.limb("near_upper", j["right_shoulder"], j["right_elbow"])
    if not raised:
        p.fist(st)
    p.hang("cape", st.on_trunk(PIECES["cape"].joint), hung["cape"])
    p.put("collar", st.on_trunk(PIECES["collar"].joint), st.trunk)
    if face:
        at = _turned(st.on_trunk((560.0, 345.0)), (560.0, 345.0), (558.0, 268.0), st.neck)
        p.put("front_head", at, turn)
        p.put("tag", _turned(at, (0.0, 0.0), (62.0, 172.0), turn, 0.98), hung["tag"][0])
    else:
        p.put("far_ear", st.on_head(PIECES["far_ear"].joint), turn + hung["ears"][1])
        p.put("head", st.head_at(), turn)
        if shut:
            p.put("lid", st.head_at(), turn)
        p.put("tag", st.on_head(PIECES["tag"].joint), hung["tag"][0])
        p.put("near_ear", st.on_head(PIECES["near_ear"].joint), turn + hung["ears"][0])
    if raised:
        # A hand that goes up past his shoulder is nearer than his cape and hat.
        p.limb("near_fore", j["right_elbow"], j["right_wrist"])
        p.put("far_cuff", j["right_elbow"], heading(j["right_shoulder"], j["right_elbow"]), track="near_cuff")
        p.fist(st)
    return p.finish(fine)


def paint_back(st: Stand, hung, wide: float = 0.62) -> Image.Image:
    """He looks away from the viewer."""
    p = Painter()
    j = st.j
    p.hang("lining", st.on_hips(PIECES["lining"].joint), hung["lining"])
    # A hand that is behind him is between the viewer and his coat.
    behind = {s: st.j3[f"{s}_wrist"][2] < st.j3[f"{s}_shoulder"][2] - 8.0 for s in ("left", "right")}

    def arms(over: bool) -> None:
        for side, pre in (("left", "far"), ("right", "near")):
            if behind[side] is not over:
                continue
            p.limb(f"{pre}_fore", j[f"{side}_elbow"], j[f"{side}_wrist"])
            p.limb(f"{pre}_upper", j[f"{side}_shoulder"], j[f"{side}_elbow"])
            if side == "left":
                p.put("far_hand", j["left_wrist"], heading(j["left_elbow"], j["left_wrist"]))
            else:
                p.fist(st)

    arms(False)
    _legs(p, st, wide)
    p.hang("back_flap_l", st.on_trunk(BACK_FLAPS[0]), hung["back_flap_l"])
    p.hang("back_flap_r", st.on_trunk(BACK_FLAPS[1]), hung["back_flap_r"])
    p.hang("tail", st.on_hips(BACK_TAIL), hung["back_tail"], "back_tail")
    p.put("back_coat", j["waist"], st.trunk)
    arms(True)
    p.hang("back_cape_l", st.on_trunk(BACK_CAPES[0]), hung["back_cape_l"])
    p.hang("back_cape_r", st.on_trunk(BACK_CAPES[1]), hung["back_cape_r"])
    neck = (600.0, 345.0)
    p.put("back_collar", st.on_trunk((602.0, 352.0)), st.trunk)
    head = _turned(st.on_trunk(neck), neck, (606.0, 268.0), st.neck)
    for name, x, lag in (("back_ear_l", -72.0, 0), ("back_ear_r", 72.0, 1)):
        p.put(name, _turned(head, (0.0, 0.0), (x, -140.0), st.head, 1.04), st.head + hung["ears"][lag])
    p.put("back_head", head, st.head)
    return p.finish()


#: A turn round: (the row it takes its stand from, its left is shown, the
#: width of his boots, his face to the viewer). It starts as he looks to the
#: left and ends as he looks to the right.
TURNS: Dict[str, Tuple[Tuple[str, bool, float, bool], ...]] = {
    "turnaround": (("idle", True, 1.0, False), ("walk_toward", True, 0.8, True), ("walk_toward", False, 0.6, True),
                   ("walk_toward", False, 0.85, True), ("idle", False, 1.0, False)),
    "turn_away": (("idle", True, 1.0, False), ("idle_back", True, 0.62, False), ("ladder_climb", False, 0.45, False),
                  ("idle_back", False, 0.62, False), ("idle", False, 1.0, False)),
}

#: (row, frames, milliseconds a frame), as the generated townsperson he was published them.
ROWS: List[Tuple[str, int, int]] = [
    ("idle", 8, 120), ("idle_back", 8, 120), ("walk", 8, 100), ("walk_away", 8, 100), ("walk_toward", 8, 100), ("run", 8, 75),
    ("skid", 4, 60), ("jump", 6, 95), ("fall", 6, 95), ("land", 6, 72), ("ladder_climb", 8, 100), ("aim", 6, 100),
    ("shoot", 6, 58), ("attack_side", 8, 60), ("fight_idle", 8, 110), ("fight_walk", 8, 95), ("hurt", 5, 90), ("death", 8, 110),
    ("death_idle", 4, 200), ("talk", 6, 100), ("interact", 6, 90), ("turnaround", 5, 90), ("turn_away", 5, 90),
    ("hit_high", 5, 70), ("hit_mid", 5, 70), ("hit_low", 5, 70), ("hit_air", 7, 50), ("launch_up", 6, 70),
    ("launch_horizontal", 6, 70), ("launch_down", 13, 33), ("tumble", 8, 70), ("prone_face_up", 6, 120),
    ("prone_face_down", 6, 120), ("getup", 8, 70), ("grabbed", 6, 90),
]


def _turn_frame(animation: str, index: int) -> Image.Image:
    row, left, wide, face = TURNS[animation][index]
    # A turn stands still: the idle's joints seen by the row's camera.
    away = row in ("idle_back", "ladder_climb")
    st = Stand(body.clip_pose("idle_back" if away else "idle", 0.0), CAMERAS.get(row, SIDE))
    hung = _row(row)[0][1]
    frame = paint_back(st, hung, wide) if away else paint_side(st, hung, face=face, wide=wide)
    return rigdoc.mirrored_canvas(frame) if left else frame


def render_frame(animation: str, index: int, count: int, *, fine: int = 0) -> Image.Image:
    """``fine``: see ``Painter.finish``; it is for the rows from the side."""
    if animation in TURNS:
        return _turn_frame(animation, index)
    st, hung = _row(animation)[index]
    if animation in ("idle_back", "walk_away", "ladder_climb"):
        return paint_back(st, hung, 0.45 if animation == "ladder_climb" else 0.62)
    shut = animation in SHUT and index / max(1, count - 1) >= SHUT[animation]
    return paint_side(st, hung, shut=shut, face=animation == "walk_toward", wide=0.8 if animation == "walk_toward" else 1.0, fine=fine)


def _body_metrics(frame_width: int, frame_height: int) -> dict:
    """His body is the man in the coat, not the coat: the brim, the hem and the
    tail are outside it. The game scales him by the height of this box."""
    return body_metrics_for_box((round(CENTER) - 39, round(FLOOR) - 262, round(CENTER) + 39, round(FLOOR) + 1),
                                frame_width, frame_height)


def _ground_travel(row: str) -> float:
    """Frame pixels that the ground goes by in one cycle, from the boot that
    stands on it."""
    frames = 48
    ankles = [body.joints(body.clip_pose(row, i / frames))["right_ankle"] for i in range(frames)]
    low = max(p[1] for p in ankles)
    steps = [ankles[i][2] - ankles[(i + 1) % frames][2] for i in range(frames)
             if low - ankles[i][1] < 12.0 and low - ankles[(i + 1) % frames][1] < 12.0]
    return sum(steps) / len(steps) * frames * K


_TRAITS = ["humanoid", "townsfolk", "coyote", "frontier", "western"]

ACTOR_METADATA = {
    "actor": {"character_id": "npc_peyote_lean", "display_name": "Peyote Lean"},
    "authoring_description": (
        "Peyote Lean, a coyote outlaw of the Frontier dimension (gate addresses SIDING and LEADENSADDLE) who rides with "
        "Marshal Gallus. Drawn from Jon's character sheets; he parodies no one. A very tall, narrow gunslinger: ears that "
        "stand up through a wide hat, a long snout in a strapped cage with a brass star tag, a fringed cape with a gold star "
        "over a long tattered duster, a red neckerchief, a double gun belt with a star buckle, a holster, a coil of rope, "
        "slim stitched trousers, spurred boots and a large ragged tail. His revolver is the held item `frontier_revolver`."
    ),
    "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": "Medium", "traits": _TRAITS, "locomotion_hint": "Walk"},
    "capabilities": {
        "traversal": {"walk": True, "jump": None, "climb": None, "fly": None, "swim": None, "crawl": None, "use_lifts": True,
                      "door_access": ["public"]},
        "interactions": {"talk": True, "trade": None, "carry": None, "open_doors": ["public"]},
    },
    "brain": {"default_preset": "patrol_peaceful"},
    "actions": {"default_preset": "peaceful"},
    "visual": {"default_pose": "idle"},
    "tags": _TRAITS,
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "interaction.talk": {"animation": "talk", "events": []},
    },
}

#: The game puts the revolver on ``near_hand`` and reads the others for contacts.
_GEOMETRY = ("head", "near_hand", "far_hand", "near_foot", "far_foot")
#: Cloth and feet change their picture as they move; their place still tweens.
_POSED = ("near_foot", "far_foot", "near_hand", "near_flap", "far_flap", "lining", "cape", "tail")
_TWEENS = {"walk": TWEEN_SMOOTH_POSE, "run": TWEEN_SMOOTH_POSE}


def render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    transform: dict = {}
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=True,
        crop_margin=4, actor_metadata=ACTOR_METADATA, body_metrics_fn=_body_metrics, sheet_tuning={"collision_scale": 1.7},
        parts=True, frame_transform_out=transform, geometry_tracks=_GEOMETRY, pose_tracks=_POSED, tween_rows=_TWEENS,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, outputs, transform, out_dir, tween_rows=_TWEENS,
                                 gait_cycle_px={row: _ground_travel(row) for row in _TWEENS})
    return [Path(outputs[k]) for k in ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
            if outputs.get(k)] + list(parts.values())


def render_canonical(out_dir: str | Path, **_opts) -> Path:
    return write_canonical(TARGET_NAME, ROWS, render_frame, Path(out_dir))


def render_portraits(out_dir: str | Path, **_opts) -> List[Path]:
    """His head and shoulders, painted from the pieces at the size of the portrait."""
    fine = 8
    face = FaceGuide(center_x=CENTER + 5.0, center_y=FLOOR - 218.0, width=60.0, height=56.0,
                     source_width=float(FRAME_SIZE[0]), source_height=float(FRAME_SIZE[1]))
    still = render_framed_portrait(render_frame("idle", 0, 8, fine=fine), face, view_width=116.0, center_y=FLOOR - 199.0)
    return write_portrait_sheet(TARGET_NAME, {"default": PortraitClip.still(still)}, Path(out_dir))


TARGETS = {
    TARGET_NAME: {
        "render": render, "render_canonical": render_canonical, "render_portraits": render_portraits,
        "actor_metadata": ACTOR_METADATA, "data": [SHEET],
    },
}
