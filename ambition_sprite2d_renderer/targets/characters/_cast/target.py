"""Publishes a redrawn character: its frames, body box, portraits and sheet.

A target gives an ``Actor``: which figure draws it, how it moves and how big it is in the frame. Effects that the game places by
itself are not part of the body.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
from typing import Callable

from PIL import Image

from .framing import Framing
from . import seat, stride
from ....authoring import recolour, rigdoc
from ....authoring.canvas_detail import canvas_detail
from ....authoring.part_flipbook import fixed_pose_landmark, publish_rig_flipbook
from ....authoring.portrait import FaceGuide, PortraitClip, render_framed_portrait, write_portrait_sheet
from ....authoring.rigdoc import normalize_render_padding
from ....authoring.sheet_build import build_sheet, canonical_render_only
from .._alice_v3.parts import marked
from .motion import Kept
from .palette import C, colours, worn
from .rig import Pose
from .swaps import SWAPS, RECOLOURED, looks_of

#: A turn, frame by frame: (view, mirrored). It ends in the facing that it is drawn for.
TURN = (("quarter", True), ("side", True), ("front", False), ("side", False), ("quarter", False))
KEYS = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")


@lru_cache(maxsize=None)
def marks_of(target):
    """The marks of the colours that the looks of ``target`` change, and those colours for each look. ``(None, {})`` if it has no such looks."""
    looks = {name: colours(SWAPS[RECOLOURED[target]][0], palette) for name, palette in looks_of(target).items()}
    return recolour.Marks({name: C[name] for look in looks.values() for name in look}, looks) if looks else None, looks


def write_looks(outputs, out_dir, marks, looks):
    """The table of each look, and the masks that they share, beside the sheet in ``outputs``."""
    if looks and outputs.get("flipbook") is not None:
        (Path(out_dir) / recolour.LOOKS).mkdir(exist_ok=True)
        recolour.write(outputs["flipbook"], marks, looks, Path(out_dir) / recolour.LOOKS)


def breathe(t):
    s = math.sin(2 * math.pi * t)
    return Pose(lean=.5 * s, head=1.2 * s, shrug=1.5 + 1.5 * s, scarf=5 * math.sin(2 * math.pi * t - 1))


@dataclass
class Actor:
    name: str
    figure: Callable                       # (look, view, pose) -> parts, joints
    look: Callable                         # face name -> look
    motion: Kept
    rows: list                             # (row, frames, ms)
    metadata: dict
    body: tuple                            # the body box round the feet, in its own units: left, right, top
    faces: dict = field(default_factory=dict)       # the names of the old rig -> the names of the new drawing
    special: dict = field(default_factory=dict)     # row -> function(actor, t) -> parts to draw, for a row that is not one body in one pose
    scale: float = 4.57                    # its units in one base pixel
    frame: tuple = (320, 260)
    ground: float = 240.0
    chin: float = 0.0                      # how high the chin is, in its own units
    face_box: tuple = (0, -80, 200, 220)   # where the face is in the quarter view, in its own units: middle x, middle y, width, height
    portraits: dict = field(default_factory=dict)   # name -> (row, view, face, moment or None for a loop, ms)
    collision_scale: float = 1.72
    made_idle: bool = True                 # it breathes in the pose of the sheet. False: the idle of the old rig
    ground_steps: bool = False
    sits: bool = False                     # it has the chair rows of ``seat``
    pixels: int = 2                        # published pixels in one base pixel
    palette: dict = field(default_factory=dict)     # colours that this look changes (``palette.colours``)

    def __post_init__(self):
        self._posed = {}
        if self.sits and not any(r[0] in seat.ROWS for r in self.rows):
            self.rows = [*self.rows, *((name, frames, ms) for name, (frames, ms, _) in seat.ROWS.items())]
        # An actor made from another one (`replace`) starts from its plain figure.
        drawn = getattr(self.figure, "plain", self.figure)
        self.marks, self.looks = (None, {}) if self.palette else marks_of(self.name)
        self.wears = self.marks.colours if self.marks else self.palette        # what the pen draws with, in place of the plain colours
        if not self.wears:
            self.figure = drawn
            return
        def painted(*a, **k):
            with worn(self.wears): return drawn(*a, **k)
        painted.plain = drawn
        self.figure = painted

    def dressed(self, other):
        """``other``, a form that is drawn in a row of this one, in the colours of this one."""
        return replace(other, name=self.name, palette=self.palette)

    # ---- drawing

    def on_frame(self, v, p):
        return self.frame[0] / 2 + (p[0] - v.middle[0]) / self.scale, self.ground + (p[1] - v.s.floor) / self.scale

    def posed(self, row, t, view=None, face=None):
        """What is drawn: (picture parts, joints). The sheet asks for each frame some times: to find its parts, to measure it and to draw it."""
        key = row, t, view, face
        if key not in self._posed: self._posed[key] = self._pose(row, t, view, face)
        parts, v = self._posed[key]; return list(parts), v

    def _pose(self, row, t, view, face):
        if row in seat.ROWS:
            if not hasattr(self, "_leg"): self._leg = seat.leg_of(self.figure(self.look("calm"), "quarter", Pose())[1].rest_legs)
            pose, seen, f = seat.pose(row, t, self._leg), "quarter", None
            if row == "chair_talk": f = self.motion.at("talk", t)[2] if "talk" in self.motion.data["clips"] else None
        elif row == "idle" and self.made_idle: pose, seen, f = breathe(t), "quarter", None
        else: pose, seen, f = self.motion.at(row, t)
        if self.ground_steps:
            pose = stride.on_path(pose, row, t)
        seen = seen.removesuffix("~")
        look = self.look(face or self.faces.get(f, "calm") if f else face or "calm")
        return self.figure(look, view or seen, pose)

    def draw(self, figures, supersample=None, scale=None, padding=None, to_read=False, window=None):
        """``figures``: a list of (parts, joints, size, tint). ``tint`` is a colour that covers the body, for a flash of light.
        ``to_read``: an effect reads the pixels of this picture. It is not part of the frame, and it is the same however the frame is made.
        ``window``: the box of the frame that is necessary, in base pixels. The other pixels stay empty, and the picture has the same size."""
        rs = int(scale or self.pixels); ss = 2 if to_read else max(int(supersample or 4), rigdoc.part_supersample.get(), canvas_detail.get()); S = rs * ss
        left, top, right, bottom = normalize_render_padding(padding)
        size_px = (int(self.frame[0] + left + right) * S, int(self.frame[1] + top + bottom) * S); box = None
        if window:
            box = tuple(n * S for n in (max(0, math.floor(window[0]) - 2), max(0, math.floor(window[1]) - 2), min(size_px[0] // S, math.ceil(window[2]) + 2), min(size_px[1] // S, math.ceil(window[3]) + 2)))
        x0, y0 = box[:2] if box else (0, 0); canvas = rigdoc.raster_input_canvas(size_px) if to_read else rigdoc.clear_canvas((box[2] - x0, box[3] - y0) if box else size_px)
        for parts, v, size, tint in figures:
            for part in parts:
                if box and self.outside(part, v, size, [n / S for n in box], left, top): continue
                made = marked(part, S / self.scale * size, self.marks, 1.0 - tint[3] if tint else 1.0)
                if made is None: continue
                im, pivot, paint = made
                if tint:
                    flat = Image.new("RGBA", im.size, tint[:3] + (255,)); flat.putalpha(im.getchannel("A")); im = Image.blend(im, flat, tint[3])
                x, y = self.on_frame(v, part.point); x = self.frame[0] / 2 + (x - self.frame[0] / 2) * size; y = self.ground + (y - self.ground) * size
                rigdoc.blit_rotated(canvas, im, pivot, ((x + left) * S - x0, (y + top) * S - y0), part.angle, part_name=part.track, **paint)
        if to_read: return canvas.resize((canvas.width // ss, canvas.height // ss), Image.Resampling.BOX)
        made = canvas if ss == 1 else rigdoc.downsampled_canvas(canvas, (canvas.width // ss, canvas.height // ss))
        if not box: return made
        k = made.width / canvas.width; whole = Image.new("RGBA", tuple(round(n * k) for n in size_px)); whole.paste(made, (round(x0 * k), round(y0 * k))); return whole

    def outside(self, part, v, size, box, left, top):
        """If no pixel of ``part`` can be in ``box``, at any angle."""
        x, y = self.on_frame(v, part.point); x = self.frame[0] / 2 + (x - self.frame[0] / 2) * size + left; y = self.ground + (y - self.ground) * size + top
        a, b, w, h = part.reach; far = math.hypot(max(abs(a), abs(a + w)), max(abs(b), abs(b + h))) / self.scale * size + 1
        return x + far < box[0] or y + far < box[1] or x - far > box[2] or y - far > box[3]

    def frame_of(self, row, index, count):
        if row == "turnaround":
            view, mirrored = TURN[index * len(TURN) // count]; im = self.draw([(*self.figure(self.look("calm"), view, Pose()), 1.0, None)])
            return rigdoc.mirrored_canvas(im) if mirrored else im
        if row in self.special: return self.draw(self.special[row](self, index / max(1, count - 1)))
        t = self.time(row, index, count); im = self.draw([(*self.posed(row, t), 1.0, None)])
        return rigdoc.mirrored_canvas(im) if self.turned(row, t) else im

    def time(self, row, index, count):
        if row in seat.ROWS: return rigdoc.frame_phase(index, count, seat.ROWS[row][2])
        return rigdoc.frame_phase(index, count, row == "idle" and self.made_idle or bool(self.motion.data["clips"][row]["loop"]))

    def turned(self, row, t):
        """If the body is drawn mirrored here: it turns its back in some moves."""
        return row not in seat.ROWS and not (row == "idle" and self.made_idle) and self.motion.at(row, t)[1].endswith("~")

    # ---- the sheet

    def travel(self, rows):
        """The ground of one cycle of each gait, or None if the publisher measures it."""
        return stride.travel(self.pixels / self.scale, sprint=any(r[0] == "sprint" for r in rows)) if self.ground_steps else None

    def seat_marks(self, rows, transform):
        """The contact with the seat in each chair row, for ``publish_rig_flipbook``."""
        def made(book):
            _, v = self.posed("chair_sit_idle", 0.0); at = tuple(n * self.pixels for n in self.on_frame(v, seat.contact(v)))
            return {k: m for r in rows if r[0] in seat.ROWS for k, m in fixed_pose_landmark(book, r[0], "seat", at, transform).items()}
        return made if any(r[0] in seat.ROWS for r in rows) else None

    def body_metrics(self, fw, fh):
        k = fw / self.frame[0]; l, r, top = (n / self.scale for n in self.body); cx, g = self.frame[0] / 2, self.ground
        return {"body_pixel_bbox": {"x": round((cx + l) * k), "y": round((g - top) * k), "w": round((r - l) * k), "h": round(top * k)}, "feet_pixel": {"x": cx * k, "y": g * k},
                "feet_anchor_norm": {"x": 0.0, "y": round(0.5 - g / self.frame[1], 6)}}

    def guide(self, view="quarter"):
        _, v = self.figure(self.look("calm"), view, Pose()); x, y, w, h = self.face_box; X, Y = self.on_frame(v, (x, y)); k = 1 / self.scale
        return FaceGuide(center_x=X, center_y=Y, width=w * k, height=h * k, source_width=float(self.frame[0]), source_height=float(self.frame[1]))

    def actor(self):
        """The metadata, with the sockets at the joints of the idle pose."""
        _, v = self.posed("idle", 0.0); at = lambda p: dict(zip("xy", (round(n * self.pixels, 1) for n in self.on_frame(v, p)))); head = v.move((v.middle[0], -90))
        points = dict(head=head, chest=v.move((v.middle[0], 110)), hand_l=v.fist(0), hand_r=v.fist(1), speech_bubble=(head[0], head[1] - 190), tool_grip=v.fist(1))
        return dict(self.metadata, sockets={k: {"source": "explicit.profile.humanoid", "point": at(p)} for k, p in points.items()})

    def body_tracks(self, rows=None):
        """The name of each part of the body. All of them move between two frames of a loop, also when one gets a new picture:
        else the coat stays behind while the head goes on."""
        return sorted({p.track for row, count, _ in self.rows if (rows is None or row in rows) and (row in self.motion.data["clips"] or row in seat.ROWS) for i in range(count) for p in self.posed(row, self.time(row, i, count))[0]})

    def render(self, out_dir, rows=None):
        out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True); rows = [r for r in self.rows if rows is None or r[0] in rows]; transform = {}
        outputs = build_sheet(parts=True, frame_transform_out=transform, target=self.name, rows=rows, render_fn=self.frame_of, out_dir=out_dir, frame_size=(self.frame[0] * self.pixels, self.frame[1] * self.pixels),
                              auto_crop=False, actor_metadata=self.actor(), body_metrics_fn=self.body_metrics, sheet_tuning={"collision_scale": self.collision_scale}, pose_tracks=self.body_tracks([r[0] for r in rows]))
        book = publish_rig_flipbook(self.name, rows, self.frame_of, outputs, transform, out_dir, gait_cycle_px=self.travel(rows), landmarks=self.seat_marks(rows, transform))
        write_looks(outputs, out_dir, self.marks, self.looks)
        return [Path(outputs[k]) for k in KEYS if outputs.get(k)] + list(book.values())

    def render_canonical(self, out_dir):
        with canonical_render_only():
            outputs = build_sheet(target=self.name, rows=[r for r in self.rows if r[0] == "idle"], render_fn=self.frame_of, out_dir=Path(out_dir), frame_size=(self.frame[0] * self.pixels, self.frame[1] * self.pixels), auto_crop=False)
        return Path(outputs["canonical_transparent"])

    def framing(self, view, face="calm"):
        """How the portrait sees the head in ``view``. It is one for all the frames of a clip, so that the head moves in it and the picture does not."""
        parts, v = self.posed("idle", 0.0, view, face); x, y, w, h = self.face_box; k = 1 / self.scale; on = getattr(v, 'on_head', v.move); X, _ = self.on_frame(v, on((x, y))); _, chin = self.on_frame(v, on((x, self.chin)))
        half = w * k * .22
        return Framing.of(self.draw([(parts, v, 1.0, None)], supersample=2, scale=4, window=(X - half, 0, X + half, chin)), self.frame, X, chin, half)

    def render_portraits(self, out_dir, width=1.35):
        views = {view: self.framing(view) for _, view, *_ in self.portraits.values()}; wide = self.face_box[2] / self.scale * width

        def drawn(row, view, face, t, scale=8): return self.draw([(*self.posed(row, t, view, face), 1.0, None)], supersample=2, scale=scale, window=views[view].room(wide))
        def still(row, view, face, t): return views[view].portrait(drawn(row, view, face, t), wide)
        clips = {}
        for name, (row, view, face, moment, ms) in self.portraits.items():
            clips[name] = PortraitClip.still(still(row, view, face, moment)) if moment is not None else PortraitClip.loop(tuple(still(row, view, face, k / 8) for k in range(8)), duration_ms=ms)
        row, view, face, moment, _ = self.portraits["portrait"]
        return write_portrait_sheet(self.name, clips, Path(out_dir), still_clip="portrait", face=views[view].face(drawn(row, view, face, moment or 0.0, 12)))
