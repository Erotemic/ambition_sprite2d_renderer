"""Alice, v3: drawn by hand in flat colour and one bold line, with a long bo staff.

* Her drawing is code with named measures: ``_alice_v3/head.py``, ``face.py``, ``hands.py`` and ``body.py``.
* Her staff moves are key poses: ``_alice_v3/moves.py``. The other rows keep the joint angles of v2 (``_alice_v3/motion.py``).
* The frame is made of named parts (``_alice_v3/parts.py``), so the game can draw her from them.
* This module: the frame, the effects and hit shapes (shared with ``alice_v2``), the portraits and the publication.
"""
from __future__ import annotations
from functools import partial

import math
from collections import OrderedDict
from dataclasses import replace
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image

from ...authoring import rigdoc
from ...authoring.canvas_detail import canvas_detail
from ...authoring.part_flipbook import fixed_pose_landmark, publish_rig_flipbook
from ...authoring.portrait import FaceGuide, PortraitClip, render_framed_portrait, write_portrait_sheet
from ...authoring.rigdoc import normalize_render_padding
from ...authoring.sheet_build import build_sheet, canonical_render_only
from ...chargen.sheets import COMPOSED
from . import alice_v2 as V2
from ._alice_v2_contacts import CONTACT_CUES
from ._alice_v2_motion import ROWS as BASE_ROWS
from ._alice_v3 import body, face as face_module, motion, parts
from ._alice_v3.parts import marked
from ._cast.palette import worn
from ._cast.target import marks_of, write_looks
from ._svg_fighter_effects import compose_rig_frame

ROWS = (*BASE_ROWS, *motion.CHAIRS)
TARGET_NAME = "alice_v3"
SCALE = motion.SCALE
FRAME_W, FRAME_H, FRAME_CX, FRAME_GROUND = 400, 380, 176.0, 322.0
RENDER_SCALE = 2
SUPERSAMPLE = 4
#: With this much of the pole behind her near hand (units of her body), its butt is the end that strikes.
STRIKES_BEHIND = 180
TURN_VIEW = {"side": "side", "front_3q": "quarter", "front": "front", "back_3q": "back", "back": "back"}


class Joint:
    """A place and an angle, in base pixels of the frame."""

    def __init__(self, origin, angle):
        self.origin, self.angle = origin, angle

    def to_world(self, p):
        r = math.radians(self.angle)
        return (self.origin[0] + p[0] * math.cos(r) - p[1] * math.sin(r), self.origin[1] + p[0] * math.sin(r) + p[1] * math.cos(r))


def on_frame(v, p):
    """A point of her body in base pixels: the middle of her hips is at the centre of the frame, her soles are on the ground."""
    return FRAME_CX + (p[0] - v.crotch[0]) / SCALE, FRAME_GROUND + (p[1] - v.s.floor) / SCALE


class AliceDocument:
    """Her motion with the interface that the effects, the hit shapes and the frame composer read from a rig document."""

    def __init__(self, rows: Sequence[str] = ROWS, view: str | None = None, *, coat=True, marks=None):
        self.coat, self.marks = coat, marks
        self.view = view
        self.frame = dict(width=FRAME_W, height=FRAME_H, center_x=FRAME_CX, ground_y=FRAME_GROUND, render_scale=RENDER_SCALE)
        self.clips = {}
        for row in rows:
            if row in COMPOSED:
                continue
            frames, ms, loop = motion.clip_of(row)
            self.clips[row] = dict(frames=frames, duration_ms=ms, loop=loop,
                                   contact_cues=[c.to_dict() for c in CONTACT_CUES.get(row, ())])
        # The composer keeps room for this many draws of the body.
        self.parts = [None] * 34
        self._solved: OrderedDict = OrderedDict()

    def frame_time(self, clip, index, count=None):
        n = int(count or self.clips[clip]["frames"])
        return rigdoc.frame_phase(index, n, bool(self.clips[clip]["loop"]))

    def figure(self, clip, t):
        key = clip, round(t, 5)
        if key not in self._solved:
            pose, view = motion.pose_at(clip, t)
            if self.view:
                view = self.view
                if view == "front":
                    pose = motion.MADE["idle_front"][0](t)
                elif view == "back":
                    pose = body.Pose()
            if view == "back" and clip != "climb":
                pose = replace(pose, pole=None)
            with worn(self.marks.colours if self.marks else {}):
                self._solved[key] = parts.figure(motion.look_at(clip, t), view, pose, coat=self.coat)
            if len(self._solved) > 400:
                self._solved.popitem(last=False)
        return self._solved[key]

    def solve(self, clip, t):
        _, v = self.figure(clip, t)
        place = lambda p: on_frame(v, p)
        arm = lambda i: Joint(place(v.arms[i]["wrist"]), body.way(v.arms[i]["elbow"], v.arms[i]["wrist"]))
        pivot, hips = v.trunk_point
        chest = body.turn((v.crotch[0], 80), pivot, math.radians(v.pose.lean))
        world = dict(pelvis=Joint(place(hips), 0.0), torso=Joint(place((chest[0] + hips[0] - pivot[0], chest[1] + hips[1] - pivot[1])), v.pose.lean),
                     head=Joint(place(v.head_point[1]), v.pose.head), near_leg_foot=Joint(place(v.legs[0]["ankle"]), 0.0),
                     far_leg_foot=Joint(place(v.legs[1]["ankle"]), 0.0), far_grip=arm(1), near_grip=arm(0))
        params = {k: motion.channel(clip, k, t) for k in motion.data()["clips"].get(clip, {}).get("fx", {})}
        params["prop.staff"] = 1.0 if v.pole_at else 0.0
        if v.pole_at:
            at, angle, tail = v.pole_at
            world["near_grip"] = Joint(place(at), angle)
            # The longer end is the one that strikes: the head of the pole, or the butt when she drives it out behind her.
            ahead, way = (body.POLE - tail, 1.0) if tail < STRIKES_BEHIND else (tail, -1.0)
            along = lambda n: (way * n / SCALE, 0.0)
            world["near_grip"].pole = {"tip": along(ahead + 20), "inner": along(ahead * 0.72), "mid": along(ahead * 0.5),
                                       "butt": along(ahead - body.POLE), "grip": (0.0, 0.0)}
        else:
            world["near_grip"].pole = dict.fromkeys(("tip", "inner", "mid", "butt", "grip"), (0.0, 0.0))
        return world, params

    def render_at(self, clip, t, supersample=None, scale=None, solved=None, padding=None, **_):
        rs = int(scale or RENDER_SCALE)
        ss = max(int(supersample or SUPERSAMPLE), rigdoc.part_supersample.get(), canvas_detail.get())
        left, top, right, bottom = normalize_render_padding(padding)
        S = rs * ss
        canvas = Image.new("RGBA", ((FRAME_W + left + right) * S, (FRAME_H + top + bottom) * S))
        drawn, v = self.figure(clip, t)
        for part in drawn:
            made = marked(part, S / SCALE, self.marks)
            if made is None:
                continue
            x, y = on_frame(v, part.point)
            rigdoc.blit_rotated(canvas, made[0], made[1], ((x + left) * S, (y + top) * S), part.angle, part_name=part.track, **made[2])
        if ss == 1:
            return canvas
        return rigdoc.downsampled_canvas(canvas, (canvas.width // ss, canvas.height // ss))


def lemniscate(canvas, centre, phase, strength):
    """The mark of the figure eight: the line that the ends of the pole draw, bright where the pole is now."""
    wide, high, steps = 62.0, 25.0, 40
    at = lambda u: (centre[0] + wide * math.sin(2 * math.pi * u), centre[1] - high * math.sin(4 * math.pi * u))
    tail = min(1.0, phase * 1.15)
    for k in range(steps):
        near = (k + 1) / steps
        a, b = at(phase - tail * (1 - k / steps)), at(phase - tail * (1 - near))
        canvas.line([a, b], (86, 196, 196, int(210 * strength * near)), 1.0 + 2.6 * near)
        canvas.line([a, b], (255, 236, 176, int(255 * strength * near ** 3)), 0.5 + 1.1 * near)


def effects(doc, animation, frame_count):
    """The effects of v2 on her staff. Her neutral air has the lemniscate in place of the compass."""
    behind, front = V2._effects(doc, "", animation, frame_count)
    if animation != "air_neutral":
        return behind, front

    def eight(canvas, t, world, params):
        strength = params.get("fx.compass", 0.0)
        behind(canvas, t, world, dict(params, **{"fx.compass": 0.0}))
        if strength > 0.02:
            lemniscate(canvas, world["torso"].origin, max(0.0, min(1.0, (t - 0.08) / 0.84)), strength)
    return eight, front


class AliceSheet:
    """Her rows as frames, with her effects."""

    def __init__(self, rows: Sequence[str] = ROWS, *, coat=True, marks=None) -> None:
        self.names = list(rows)
        self.doc = AliceDocument(dict.fromkeys([*rows, "idle"]), coat=coat, marks=marks)
        self.turned = {k: AliceDocument(("idle",), v, coat=coat, marks=marks) for k, v in TURN_VIEW.items()}
        self.track_parents = dict(V2.TRACK_PARENTS)

    def body_tracks(self) -> List[str]:
        """The name of each part of her body. All of them move between two frames, also when one gets a new picture:
        else her coat stays behind while her head goes on."""
        return sorted({p.track for row, count, _ in self.rows() if row in self.doc.clips
                       for i in range(count) for p in self.doc.figure(row, self.doc.frame_time(row, i, count))[0]})

    def doc_of(self, row, view=None):
        return self.doc, ""

    def doc_at(self, row, t):
        return self.doc, ""

    def rows(self) -> List[Tuple[str, int, int]]:
        return [(n, len(COMPOSED[n]), V2.COMPOSED_FRAME_MS) if n in COMPOSED else
                (n, self.doc.clips[n]["frames"], self.doc.clips[n]["duration_ms"]) for n in self.names]

    def frame_size(self) -> Tuple[int, int]:
        return FRAME_W * RENDER_SCALE, FRAME_H * RENDER_SCALE

    def render_frame(self, animation: str, frame_idx: int, frame_count: int, view=None) -> Image.Image:
        if animation in COMPOSED:
            turn, mirrored = COMPOSED[animation][frame_idx % len(COMPOSED[animation])]
            im = self.turned[turn].render_at("idle", 0.0)
            return rigdoc.mirrored_canvas(im) if mirrored else im
        behind, front = effects(self.doc, animation, frame_count)
        return compose_rig_frame(self.doc, animation, frame_idx, frame_count, behind=behind, front=front, fx_pieces=True)


def travel(rows) -> Dict[str, float]:
    clips = motion.data()["clips"]
    out = {r: clips[r]["travel"] for r in rows if clips.get(r, {}).get("travel")}
    if "walk" in rows:
        out["walk"] = motion.WALK[0] / motion.SCALE * RENDER_SCALE
    return out


ACTOR_METADATA = dict(
    V2.ACTOR_METADATA,
    visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_alice_v3/body.py"},
    authoring_description=(
        "Alice is the conventional sender in cryptography and security examples, personified as a courier and cartographer: the textbook "
        "phrase 'Alice sends a message to Bob' made into a life spent carrying secrets through rooms that may be listening. She parodies no "
        "one. Version 3 is drawn by hand in flat colour with one bold line: a full navy bob with a side-swept fringe under a gold band, an "
        "open teal coat with light lapels and purple cuffs over a red turtleneck, slate trousers, red boots with turned-down cuffs, a leather "
        "satchel on her right hip, and a striped bo staff nearly as long as she is tall. Her sealed letters are for Bob."),
)


#: name: (row, view, frame or None for the loop, milliseconds, face)
PORTRAITS = {
    "default": ("idle", "quarter", None, 150, None),
    "portrait": ("idle", "quarter", 1, 0, None),
    "speaking": ("talk", "quarter", None, 105, None),
    "focused": ("idle", "quarter", 0, 0, "thinking"),
    "determined": ("fight_idle", "quarter", 0, 0, "determined"),
    "hurt": ("idle", "quarter", 0, 0, "pained"),
    "pleased": ("idle", "quarter", 0, 0, "happy"),
    "sick": ("idle", "quarter", 0, 0, "worried"),
}


def render_portraits(out_dir: Path, *, target=TARGET_NAME, **opts) -> List[Path]:
    """Her portraits, drawn large from the same parts, never from the sheet. The staff and the letter are not in them."""
    del opts
    doc = AliceDocument(ROWS, coat=target != "alice_v3_knit")

    def frame(row, index, count, face):
        t = doc.frame_time(row, index, count)
        pose, view = motion.pose_at(row, t)
        look = motion.look_at(row, t)
        if face:
            look = replace(look, face=replace(face_module.Face(), **face_module.EXPRESSIONS[face]))
        if row != "fight_idle":
            pose = replace(pose, letter=False)
        doc._solved[row, round(t, 5)] = made = parts.figure(look, view, replace(pose, pole=None, far_grip=None, hands=("loose", "loose")), coat=doc.coat)
        v = made[1]
        x, y = on_frame(v, (v.head_point[1][0] + 4, v.head_point[1][1] - 54))
        size = 100 / SCALE
        guide = FaceGuide(center_x=x, center_y=y, width=size * 0.95, height=size * 1.05, source_width=float(FRAME_W), source_height=float(FRAME_H))
        source = doc.render_at(row, t, supersample=2, scale=8)
        return render_framed_portrait(source, guide, view_width=guide.width * 1.9, center_y=guide.center_y + guide.height * 0.42)

    clips = {}
    for name, (row, _view, index, ms, face) in PORTRAITS.items():
        count = doc.clips[row]["frames"]
        if index is None:
            clips[name] = PortraitClip.loop(tuple(frame(row, i, count, face) for i in range(count)), duration_ms=ms)
        else:
            clips[name] = PortraitClip.still(frame(row, index, count, face))
    return write_portrait_sheet(target, clips, Path(out_dir), still_clip="portrait")


def render(out_dir: str | Path, *, rows: Sequence[str] = ROWS, target=TARGET_NAME, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    marks, looks = marks_of(target)
    sheet = AliceSheet(rows, coat=target != "alice_v3_knit", marks=marks)
    hits = V2.attack_hitboxes(sheet)
    frame_transform: dict = {}
    outputs = build_sheet(
        parts=True, frame_transform_out=frame_transform, target=target, rows=sheet.rows(), render_fn=sheet.render_frame, out_dir=out_dir,
        frame_size=sheet.frame_size(), auto_crop=False, actor_metadata=dict(ACTOR_METADATA, animation_bindings=V2._bindings(hits)),
        sheet_tuning={"collision_scale": 1.7}, animation_key_map={n: n for n in sheet.names}, attack_hitboxes=hits, track_parents=sheet.track_parents, pose_tracks=sheet.body_tracks())
    def contacts(book):
        _, seated = sheet.doc.figure("chair_sit_idle", 0)
        x, y = seated.trunk_point[1]
        seat = tuple(n * RENDER_SCALE for n in on_frame(seated, (x, y + 36)))
        marks = {}
        for row in motion.CHAIRS:
            marks.update(fixed_pose_landmark(book, row, "seat", seat, frame_transform))
        return marks

    made = publish_rig_flipbook(target, sheet.rows(), sheet.render_frame, outputs, frame_transform, out_dir,
                                landmarks=contacts, gait_cycle_px=travel(sheet.names))
    write_looks(outputs, out_dir, marks, looks)
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[k]) for k in keys if outputs.get(k)] + list(made.values())


def render_canonical(out_dir: str | Path, *, target=TARGET_NAME, **opts) -> Path:
    del opts
    sheet = AliceSheet(("idle",), coat=target != "alice_v3_knit")
    with canonical_render_only():
        outputs = build_sheet(target=target, rows=sheet.rows(), render_fn=sheet.render_frame, out_dir=Path(out_dir), frame_size=sheet.frame_size(), auto_crop=False)
    return Path(outputs["canonical_transparent"])


TARGETS = {
    name: dict(render=partial(render, target=name),
               render_canonical=partial(render_canonical, target=name),
               render_portraits=partial(render_portraits, target=name))
    for name in (TARGET_NAME, "alice_v3_knit")
}

__all__ = ["TARGETS", "ACTOR_METADATA", "ROWS", "TARGET_NAME", "AliceDocument", "AliceSheet", "render", "render_canonical", "render_portraits"]
