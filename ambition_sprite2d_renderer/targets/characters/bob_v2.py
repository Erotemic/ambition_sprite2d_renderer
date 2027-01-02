"""Bob, v2: a clean base drawing in flat colour and one bold line, with his tools as layers on top.

* His drawing is code with named measures: ``_bob_v2/drawing.py``. What he carries is in ``_bob_v2/items.py``.
* His wrench moves are key poses: ``_bob_v2/moves.py``. The other rows keep the joint angles of v1 (``_bob_v2/motion.py``).
* The frame is made of named parts (``_bob_v2/parts.py``), so the game can draw him from them.
* This module: the frame, the effects (shared with ``bob``), the hit shapes, the portraits and the publication.
"""
from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import replace
from functools import lru_cache, partial
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image

from ...authoring import rigdoc
from ._cast import seat, stride
from ._cast.palette import worn
from ._cast.target import marks_of, write_looks
from ...authoring.canvas_detail import canvas_detail
from ...authoring.part_flipbook import fixed_pose_landmark, publish_rig_flipbook
from ...authoring.portrait import FaceGuide, PortraitClip, render_framed_portrait, write_portrait_sheet
from ...authoring.rigdoc import normalize_render_padding
from ...authoring.sheet_build import build_sheet, canonical_render_only
from ...chargen.sheets import COMPOSED
from . import bob as V1
from ._alice_v3.body import turn
from ._alice_v3.parts import marked
from ._bob_motion import BOB_ROWS
from ._bob_v2 import drawing, items, motion, parts
from ._svg_fighter_effects import compose_rig_frame

TARGET_NAME = "bob_v2"
ROWS = tuple(BOB_ROWS) + tuple((row, *motion.clip_of(row)[:2]) for row in ("sprint", *seat.ROWS))
SCALE = motion.SCALE
#: The frame of v1, at two pixels for each of its pixels.
FRAME_W, FRAME_H, FRAME_CX, FRAME_GROUND = V1.FRAME_SIZE[0], V1.FRAME_SIZE[1], V1.FEET[0], V1.GROUND_Y
RENDER_SCALE = 2
SUPERSAMPLE = 4
TURN_VIEW = {"side": "side", "front_3q": "quarter", "front": "front", "back_3q": "back", "back": "back"}
TURN_ROW = {"front": "idle_front", "quarter": "idle", "side": "idle_side"}


class Joint:
    """A place and an angle, in base pixels of the frame."""

    def __init__(self, origin, angle, length=0.0):
        self.origin, self.angle, self.length = origin, angle, length

    def to_world(self, p):
        r = math.radians(self.angle)
        return self.origin[0] + p[0] * math.cos(r) - p[1] * math.sin(r), self.origin[1] + p[0] * math.sin(r) + p[1] * math.cos(r)

    @property
    def tip(self):
        return self.to_world((self.length, 0.0))


def on_frame(v, p):
    """A point of his body in base pixels: the middle of his hips is at the centre of the frame, his soles are on the ground."""
    return FRAME_CX + (p[0] - v.middle[0]) / SCALE, FRAME_GROUND + (p[1] - v.s.floor) / SCALE


def tool_joint(v):
    """The hand of v1 for the effects: its -y goes along the tool, and ``WRENCH_HEAD`` is at the end that hits."""
    at, angle = v.held
    a = math.radians(angle + 90)
    if v.pose.tool in items.LONG:
        end = None
    elif v.pose.tool == "rivet_gun":
        end = (226 - 34 * v.pose.kick, -38)
    else:
        end = (159, 96) if v.pose.loose else (226, 0)
    x, y = on_frame(v, at)
    joint = Joint((x, y), angle + 90)
    if end is None:                                            # the handle of v1 was beside its hand bone
        joint.origin = x - V1.WRENCH_GRIP[0] * math.cos(a), y - V1.WRENCH_GRIP[0] * math.sin(a)
        return joint
    t = turn(end, (0, 0), math.radians(angle))
    goal = on_frame(v, (at[0] + t[0], at[1] + t[1]))
    off = joint.to_world(V1.WRENCH_HEAD)
    joint.origin = x + goal[0] - off[0], y + goal[1] - off[1]
    return joint


class BobDocument:
    """His motion with the interface that the effects and the frame composer read from a rig document."""

    def __init__(self, rows: Sequence[str] | None = None, view: str | None = None, marks=None):
        self.view, self.marks = view, marks
        self.frame = dict(width=FRAME_W, height=FRAME_H, center_x=FRAME_CX, ground_y=FRAME_GROUND, render_scale=RENDER_SCALE)
        self.clips = {}
        for row in rows or [r[0] for r in ROWS]:
            if row not in COMPOSED:
                frames, ms, loop = motion.clip_of(row)
                self.clips[row] = dict(frames=frames, duration_ms=ms, loop=loop)
        # The composer keeps room for this many draws of the body.
        self.parts = [None] * 34
        self._solved: OrderedDict = OrderedDict()

    def frame_time(self, clip, index, count=None):
        return rigdoc.frame_phase(index, int(count or self.clips[clip]["frames"]), bool(self.clips[clip]["loop"]))

    def figure(self, clip, t):
        key = clip, round(t, 5)
        if key not in self._solved:
            pose, view = motion.pose_at(clip, t)
            pose = stride.on_path(pose, clip, t)
            with worn(self.marks.colours if self.marks else {}):
                self._solved[key] = parts.figure(motion.look_at(clip, t), self.view or view, pose)
            if len(self._solved) > 400:
                self._solved.popitem(last=False)
        return self._solved[key]

    def solve(self, clip, t):
        _, v = self.figure(clip, t)
        q = v.pose
        place = lambda p: on_frame(v, p)
        fist = lambda i: Joint(place(v.fist(i)), drawing.way(v.arms[i]["elbow"], v.arms[i]["wrist"]))
        up = lambda p, angle, length: Joint(place(p), angle - 90, length / SCALE)
        world = dict(pelvis=Joint(place(v.move(v.middle)), 0.0), torso=up(v.move(v.middle), q.lean, 250), head=up(v.move((v.middle[0], -6)), q.lean * .35 + q.head, 200),
                     near_foot=Joint(place(v.legs[0]["ankle"]), 0.0), far_foot=Joint(place(v.legs[1]["ankle"]), 0.0),
                     far_hand=fist(1), near_hand=tool_joint(v) if v.held else fist(0))
        params = motion.channels(clip, t)
        params["prop.wrench"] = 1.0 if v.held else 0.0
        params["prop.analyzer"] = 1.0 if q.other == "analyzer" else 0.0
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


@lru_cache(maxsize=1)
def _doc() -> BobDocument:
    return BobDocument()


@lru_cache(maxsize=1)
def _marked_doc(marks) -> BobDocument:
    return BobDocument(marks=marks)


RELEASE = 5.0 / 9.0                                            # when the packet leaves his hand in ``packet_toss``


@lru_cache(maxsize=1)
def packet_release() -> Tuple[float, float]:
    world, _ = _doc().solve("packet_toss", RELEASE)
    return world["far_hand"].to_world((8.0, 0.0))


def effects(doc, animation, frame_count):
    """The effects of v1 on his new tools. Only the wrench leaves a smear, and the packet in his hand is a drawn item."""
    behind, front = V1._behind(doc, animation, frame_count), V1._front(animation, frame_count)

    def back(canvas, t, world, params):
        _, v = doc.figure(animation, t)
        behind(canvas, t, world, params if v.pose.tool in items.LONG else dict(params, **{"fx.trail": 0.0}))

    def before(canvas, t, world, params):
        gone = params.get("fx.packet", 0.0)
        front(canvas, t, world, dict(params, **{"fx.packet": 0.0, "fx.packet_hold": 0.0}))
        if 0.0 < gone < 0.999:
            x, y = packet_release()
            V1._place(canvas, "packet", (x + 64.0 * gone, y - 14.0 * math.sin(math.pi * gone) + 6.0 * gone), 1.0 if gone < 0.75 else (1.0 - gone) / 0.25, 25.0 * gone)
    return back, before


def render_frame(animation: str, frame_idx: int, frame_count: int, marks=None) -> Image.Image:
    """``marks``: for the sheet of a character with looks (``_cast.target.marks_of``)."""
    doc = _marked_doc(marks) if marks else _doc()
    if animation in COMPOSED:
        turned, mirrored = COMPOSED[animation][frame_idx % len(COMPOSED[animation])]
        view = TURN_VIEW[turned]
        im = _turned(view, marks).render_at(TURN_ROW.get(view, "idle"), 0.0)
        return rigdoc.mirrored_canvas(im) if mirrored else im
    behind, front = effects(doc, animation, frame_count)
    return compose_rig_frame(doc, animation, frame_idx, frame_count, behind=behind, front=front, fx_pieces=True)


@lru_cache(maxsize=None)
def _turned(view, marks=None):
    return BobDocument(("idle", "idle_front", "idle_side"), view, marks)


# --- hit shapes -----------------------------------------------------------------------------------------------------------------


def hits_at(row: str, t: float) -> bool:
    """If a strike of ``row`` is at work at ``t``."""
    if row in motion.HITS:
        return any(a - 1e-6 <= t <= b + 1e-6 for a, b in motion.HITS[row])
    if row in motion.MOVES:
        return False
    fx = motion.channels(row, t)
    return max(fx.get("fx.trail", 0.0), fx.get("fx.whirl", 0.0)) >= 0.5 or fx.get("fx.spark", 0.0) >= 0.75


def tool_outline(row: str, t: float) -> List[Tuple[float, float]]:
    """The part of the tool that hits, in base pixels."""
    _, v = _doc().figure(row, t)
    if not v.held:
        return []
    at, angle = v.held
    long = v.pose.tool in items.LONG
    shift = v.pose.tail if long else 0
    return [on_frame(v, (at[0] + p[0], at[1] + p[1])) for p in (turn((x - shift, y), (0, 0), math.radians(angle)) for x, y in items.HULL["long" if long else v.pose.tool])]


@lru_cache(maxsize=1)
def attack_hitboxes() -> Dict[str, dict]:
    """Each row that strikes gets the shape that his drawn tool (or his boot) sweeps in its active frames, in published pixels."""
    out: Dict[str, dict] = {}
    doc = _doc()
    for name, frames, _ms in ROWS:
        if name in COMPOSED or doc.clips[name]["loop"]:
            continue
        active, points = [], []
        for i in range(frames):
            t = doc.frame_time(name, i, frames)
            stomp = motion.kept_channel(name, "fx.stomp", t) >= 0.75
            if not stomp and not hits_at(name, t):
                continue
            step = (1.0 if active and active[-1] == i - 1 else 0.3) / (frames - 1)
            active.append(i)
            opens = max((a for a, b in motion.HITS.get(name, ()) if a <= t + 1e-6), default=0.0)       # what the tool did before the hit does not hit
            if stomp:
                x, y = doc.solve(name, t)[0]["near_foot"].origin
                points += [(x + dx, y + dy) for dx, dy in ((-10.0, -12.0), (26.0, -12.0), (-10.0, 10.0), (26.0, 10.0))]
            else:
                for k in range(5):
                    points += tool_outline(name, max(opens, t - step * k / 4))
        if not active:
            continue
        poly = [(round(x * RENDER_SCALE, 2), round(y * RENDER_SCALE, 2)) for x, y in V1._hull(points)]
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        x0, y0 = int(math.floor(min(xs))), int(math.floor(min(ys)))
        out[name] = {"active_frames": active, "bbox": (x0, y0, int(math.ceil(max(xs))) - x0, int(math.ceil(max(ys))) - y0), "poly": poly}
    return out


# --- the actor -----------------------------------------------------------------------------------------------------------------


def body_metrics(fw: int, fh: int) -> dict:
    """The body that the game uses: his torso and legs from his hair to his soles, not a tool or an arm that swings."""
    k = fw / FRAME_W
    return {"body_pixel_bbox": {n: round(x * k) for n, x in V1.BODY_BOX.items()}, "feet_pixel": {"x": FRAME_CX * k, "y": FRAME_GROUND * k},
            "feet_anchor_norm": {"x": round(FRAME_CX / FRAME_W - 0.5, 6), "y": round(0.5 - FRAME_GROUND / FRAME_H, 6)}}


def _bindings() -> Dict[str, dict]:
    """The rows of v1 for each action, with the times at which the new moves hit."""
    boxes, count = attack_hitboxes(), {n: k for n, k, _ in ROWS}
    out = {}
    for action, bound in V1._bindings().items():
        row, events = bound["animation"], bound["events"]
        if events and events[0]["event"].startswith("hitbox"):
            box = boxes.get(row)
            source = events[0]["source"]
            events = [{"t": round(box["active_frames"][0] / count[row], 3), "event": "hitbox_active_start", "source": source},
                      {"t": round(min(1.0, (box["active_frames"][-1] + 1) / count[row]), 3), "event": "hitbox_active_end", "source": source}] if box else []
        out[action] = {"animation": row, "events": events}
    return out


def _sockets() -> Dict[str, dict]:
    doc, source = _doc(), "explicit.profile.bob"
    world, _ = doc.solve("idle", 0.0)
    aim, _ = doc.solve("aim", 0.0)
    head, chest = world["head"], world["torso"]
    points = {"head": head.to_world((head.length * .5, 0.0)), "chest": chest.to_world((chest.length * .62, 0.0)), "hand_l": world["near_hand"].origin, "hand_r": world["far_hand"].origin,
              "speech_bubble": (head.tip[0], head.tip[1] - 16.0), "muzzle": aim["far_hand"].to_world((12.0, -6.0)), "projectile_origin": packet_release(), "wrench_head": chest.to_world((10.0, 10.0))}
    return {k: {"source": source, "point": {"x": round(x * RENDER_SCALE, 1), "y": round(y * RENDER_SCALE, 1)}} for k, (x, y) in points.items()}


def face_guide(doc=None, row="idle", t=0.0) -> FaceGuide:
    """Where his face is in the frame."""
    _, v = (doc or _doc()).figure(row, t)
    x, y = on_frame(v, v.move((v.middle[0] + 14, -88)))
    return FaceGuide(center_x=x, center_y=y, width=44.0, height=48.0, source_width=float(FRAME_W), source_height=float(FRAME_H))


def actor_metadata() -> dict:
    face = face_guide()
    return dict(
        V1.ACTOR_METADATA, sockets=_sockets(), animation_bindings=_bindings(),
        visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_bob_v2/drawing.py",
                "portrait": {"face_guide": {"center": {"x": face.center_x * RENDER_SCALE, "y": face.center_y * RENDER_SCALE}, "size": {"width": face.width * RENDER_SCALE, "height": face.height * RENDER_SCALE},
                                            "source_size": {"width": FRAME_W * RENDER_SCALE, "height": FRAME_H * RENDER_SCALE}}}},
        authoring_description=(
            "Bob is the conventional receiver in cryptography examples, personified as the engineer who waits at the other end of Alice's "
            "channel. Version 2 is drawn by hand in flat colour with one bold line: a broad man with swept-back curls, a full beard and "
            "goggles on his forehead, a cream scarf with a blue zigzag, an amber vest over a blue shirt with rolled sleeves, a satchel, "
            "brown gloves and fold-over boots. His multi-tool is a red handle on his "
            "belt: when he takes it, a wrench, a rivet gun, a ship's hatch or an analyzer forms on it out of light."))


#: name: (row, view, moment or None for the loop, milliseconds, face)
PORTRAITS = {
    "default": ("idle_front", None, 150, None),
    "portrait": ("idle_front", 0, 0, None),
    "talking": ("talk", None, 104, None),
    "determined": ("idle", 0, 0, "determined"),
    "verifying": ("idle", 0, 0, "thinking"),
    "hurt": ("idle", 0, 0, "pained"),
    "pleased": ("idle", 0, 0, "happy"),
    "sick": ("idle", 0, 0, "worried"),
}


def render_portraits(out_dir: Path, *, target=TARGET_NAME, **opts) -> List[Path]:
    """His portraits, drawn large from the same parts, never from the sheet. No tool is in them."""
    del opts
    doc = BobDocument()

    def frame(row, index, count, face):
        t = doc.frame_time(row, index, count)
        pose, view = motion.pose_at(row, t)
        look = motion.look_at(row, t)
        if face:
            look = replace(look, face=drawing.Face(**drawing.FACES[face]))
        doc._solved[row, round(t, 5)] = parts.figure(look, view, replace(pose, tool=None, other=None, stowed=False, arms=(None, None)))
        guide = face_guide(doc, row, t)
        if view == "front":
            guide = replace(guide, center_x=guide.center_x - 14 / SCALE)
        return render_framed_portrait(doc.render_at(row, t, supersample=2, scale=8), guide, view_width=86.0, center_y=guide.center_y + 19.0)

    clips = {}
    for name, (row, index, ms, face) in PORTRAITS.items():
        count = doc.clips[row]["frames"]
        clips[name] = PortraitClip.loop(tuple(frame(row, i, count, face) for i in range(count)), duration_ms=ms) if index is None else PortraitClip.still(frame(row, index, count, face))
    return write_portrait_sheet(target, clips, Path(out_dir), still_clip="portrait")


def rows_of(names=None) -> List[Tuple[str, int, int]]:
    """The rows with the lengths that the motion has."""
    out = []
    for name, frames, ms in ROWS:
        if names is None or name in names:
            if name not in COMPOSED:
                frames, ms, _ = motion.clip_of(name)
            out.append((name, frames, ms))
    return out


def body_tracks(rows) -> List[str]:
    """The name of each part of his body. All of them move between two frames, also when one gets a new picture:
    else his boots and his scarf stay behind while the rest goes on."""
    doc = _doc()
    return sorted({p.track for row, count, _ in rows if row in doc.clips for i in range(count) for p in doc.figure(row, doc.frame_time(row, i, count))[0]})


def render(out_dir: str | Path, *, rows: Sequence[str] | None = None, target=TARGET_NAME, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    made, size = rows_of(rows), (FRAME_W * RENDER_SCALE, FRAME_H * RENDER_SCALE)
    frame_transform: dict = {}
    marks, looks = marks_of(target)
    draw = partial(render_frame, marks=marks)
    outputs = build_sheet(parts=True, frame_transform_out=frame_transform, target=target, rows=made, render_fn=draw, out_dir=out_dir, frame_size=size, auto_crop=False,
                          actor_metadata=actor_metadata(), body_metrics_fn=body_metrics, pose_bodies="authored", sheet_tuning={"collision_scale": 2.08},
                          animation_key_map={n: n for n, _, _ in made}, attack_hitboxes=attack_hitboxes(), pose_tracks=body_tracks(made))
    travel = stride.travel(RENDER_SCALE / SCALE, sprint=True)

    def contacts(book):
        _, v = _doc().figure("chair_sit_idle", 0.0)
        at = tuple(n * RENDER_SCALE for n in on_frame(v, seat.contact(v)))
        return {k: m for row in seat.ROWS for k, m in fixed_pose_landmark(book, row, "seat", at, frame_transform).items()}

    flipbook = publish_rig_flipbook(target, made, draw, outputs, frame_transform, out_dir, gait_cycle_px=travel, landmarks=contacts)
    write_looks(outputs, out_dir, marks, looks)
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[k]) for k in keys if outputs.get(k)] + list(flipbook.values())


def render_canonical(out_dir: str | Path, *, target=TARGET_NAME, **opts) -> Path:
    del opts
    with canonical_render_only():
        outputs = build_sheet(target=target, rows=rows_of(("idle",)), render_fn=render_frame, out_dir=Path(out_dir), frame_size=(FRAME_W * RENDER_SCALE, FRAME_H * RENDER_SCALE), auto_crop=False)
    return Path(outputs["canonical_transparent"])


__all__ = ["ROWS", "TARGET_NAME", "BobDocument", "attack_hitboxes", "render", "render_canonical", "render_frame", "render_portraits"]
