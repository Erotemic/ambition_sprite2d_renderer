"""Galwah Twist, v2: a duelist with a short fuse. One clean cartoon drawing, a coat that moves, a pistol that he does not want to use.

* His drawing: ``_galwah_v2/drawing.py``. His parts and how the coat bends: ``_galwah_v2/parts.py``.
* His attacks are key poses: ``_galwah_v2/moves.py``. For the other rows he has the joint angles of Fia (``_galwah_v2/motion.py``).
* What he carries and the effects of his body: ``_galwah_v2/items.py``.
* This module: the frame, the hit shapes, the portraits and the publication.
"""
from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from . import galwah as V1
from ._alice_v3.parts import Part
from ._cast.figure import drawn
from ._cast.rig import way
from ._cast.target import KEYS, TURN, Actor, write_looks
from ._galwah_v2 import drawing, items, motion, moves, parts

TARGET_NAME = "galwah_v2"
LOOKS = {TARGET_NAME: True, "galwah_v2_shirt": False}
#: The names of the faces in the kept clips -> his faces.
FACES = {**{f: f for f in drawing.FACES}, "face_blink_vis": "asleep", **{f"face_brows__{old}_vis": new for old, new in dict(afraid="worried", angry="angry", determined="determined", happy="happy", neutral="calm", pained="pained", sad="worried", smug="smug", surprised="surprised").items()}}
#: How far his mouth is open for each sound of the talk row.
SOUNDS = {f"face_mouth__neutral__{m}_vis": f"say_{m}" for m in ("a", "e", "m", "o", "rest")}
OPEN = dict(say_a=8.0, say_e=5.0, say_o=6.5, say_m=0.0, say_rest=0.0)
FRAME, GROUND = (380, 306), 276.0
TRAIL = dict(back=.13, steps=14)                       # how much of the row the speed strokes look back
THRUST = 260                                           # the longest stroke beside a thrust
STRAIGHT = {"jab_3", "air_forward", "air_back", "air_down", "ledge_attack"}      # the kicks that go out along the leg
CIRCLE = dict(hand=96, foot=430)                       # the heights of the strokes of the spin
SMOKE = .27                                            # how long the puff is there, as a part of the row
FLASH = .045
#: What hits: a foot and the shin above it, or a hand and the forearm behind it. So a body that is very near is also hit.
HAND, SHOT = 34, 30
PORTRAITS = {"default": ("idle", "front", None, None, 150), "portrait": ("idle", "quarter", "calm", 0.0, 0), "talking": ("talk", "front", None, None, 100),
             **{f: ("idle", "quarter", f, 0.0, 0) for f in ("happy", "determined", "angry", "smug", "surprised", "worried", "pained")}}


def look(face):
    if face in OPEN: return drawing.Galwah(face=drawing.Face(mouth=OPEN[face], teeth=OPEN[face] > 6))
    return drawing.Galwah(face=drawing.Face(**drawing.FACES[face]))


def hull(points):
    """The convex outline of ``points``."""
    pts = sorted(set(points)); half = []
    for seq in (pts, pts[::-1]):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0: out.pop()
            out.append(p)
        half += out[:-1]
    return half


@dataclass
class Galwah(Actor):
    """An actor with speed strokes, smoke and chalk in his frames, and with hit shapes."""

    def solved(self, row, t):
        """His joints at ``t``, without a drawing, and if he is mirrored there."""
        pose, seen, _ = self.motion.at(row, t); return parts.Placed(self.look("calm"), seen.removesuffix("~"), pose), seen.endswith("~")

    def posed(self, row, t, view=None, face=None):
        made, v = super().posed(row, t, view, face)
        return (made if view else self.strokes(row, t, v) + made + self.over(row, t, v)), v

    # ---- effects of his body

    def layer(self, name, draw, at=(0, 0), angle=0.0, reach=(-900, -900, 1800, 1800)):
        svg = drawn(look("calm"), draw); return [Part(name, svg, at, angle, reach)] if svg else []

    def tip(self, v, kind, i):
        """The point of a hand or a foot that strikes."""
        if kind == "hand": return v.fist(i)
        J = v.legs[i]; (hx, hy), (tx, ty) = v._corners(v.rest_legs[i], J["pitch"]); x, y = J["ankle"]; return x + hx * .3 + tx * .7, y + hy * .3 + ty * .7

    def strokes(self, row, t, v):
        """Thin strokes behind him along the way that the hand or foot came, only while it hits."""
        window = motion.hitting(row, t); out = []
        if not window: return out
        if row == "special_down_hit" and t - window[0] < .12: out += self.layer("fx_burst", items.burst, self.tip(v, "hand", 1), v.pose.lean, reach=(-150, -150, 300, 300))
        mirrored = self.turned(row, t); start = max(window[0] - .07, t - TRAIL["back"])
        for kind, i in moves.STRIKE[motion.SAME.get(row) or row]:
            if kind == "shot": continue
            if row == "air_neutral":                      # his hands and his foot go round his own axis: a flat circle at their height
                if (kind, i) == ("hand", 1): continue
                half = int(t * 60) % 2 if kind == "hand" else 1 - int(t * 60) % 2; wide = 330 if kind == "hand" else 270
                path = [(v.middle[0] + wide * math.cos(a), CIRCLE[kind] + 46 * math.sin(a)) for a in (math.pi * (half + .08 + .84 * k / 12) for k in range(13))]
                out += self.layer(f"fx_strokes_{kind}_{i}", lambda p: items.trail(p, path, items.ROUND), reach=(v.middle[0] - 400, CIRCLE[kind] - 110, 800, 220)); continue
            if kind == "hand" or row in STRAIGHT:         # a thrust: straight strokes beside the limb, as long as the way that it came in
                x, y = self.tip(v, kind, i); a = self.solved(row, start)[0]; came = min(THRUST, math.dist(self.tip(a, kind, i), (x, y)) * 1.2); J = v.arms[i] if kind == "hand" else v.legs[i]; g = math.radians(way(*((J["elbow"], J["wrist"]) if kind == "hand" else (J["knee"], J["ankle"])))); path = [(x - (came * (1 - k / 6) + 10) * math.cos(g), y - (came * (1 - k / 6) + 10) * math.sin(g)) for k in range(7)]
                if came > 70: out += self.layer(f"fx_strokes_hand_{i}", lambda p: items.trail(p, path, items.BESIDE if kind == "hand" else items.BESIDE_LEG), reach=(min(p[0] for p in path) - 90, min(p[1] for p in path) - 90, came * abs(math.cos(g)) + 190, came * abs(math.sin(g)) + 190))
                continue
            path = []
            for k in range(TRAIL["steps"] + 1):
                u, flip = self.solved(row, start + (t - start) * k / TRAIL["steps"]); x, y = self.tip(u, kind, i); path.append((2 * v.middle[0] - x if flip != mirrored else x, min(y, v.s.floor - 40)))
            keep = [path[0]]
            for p in path[1:]:
                if math.dist(p, keep[-1]) > 6: keep.append(p)
            keep = items.rounded_path(keep)
            if len(keep) > 4: x0, y0 = min(p[0] for p in keep) - 80, min(p[1] for p in keep) - 80; out += self.layer(f"fx_strokes_{kind}_{i}", lambda p: items.trail(p, keep), reach=(x0, y0, max(p[0] for p in keep) + 80 - x0, max(p[1] for p in keep) + 80 - y0))
        return out

    def over(self, row, t, v):
        """The fire and the smoke of the shot, and the proof in the air."""
        out = []
        if ("shot", 0) in moves.STRIKE.get(motion.SAME.get(row) or row, ()):
            age = t - moves.SHOT
            if -1e-6 <= age < SMOKE:                       # the smoke stays where the shot was
                w, _ = self.solved(row, moves.SHOT - .01); at = w.muzzle(); step = round(age / SMOKE * 8) / 8
                if age > FLASH * .5: out += self.layer("fx_puff", lambda p: items.puff(p, step), at, reach=(-90, -240, 480, 440))
                if age < FLASH: out += self.layer("fx_muzzle_flash", items.flash, v.muzzle(), v.armed()[1], reach=(-60, -90, 260, 180))
        if v.pose.chalk: out += self.layer("fx_chalk", lambda p: items.proof(p, v.pose.chalk, v.pose.crossed), reach=(80, -250, 400, 360))
        return out

    # ---- hit shapes

    def striking(self, row, t):
        """The outline of what hits at ``t``, in published pixels."""
        v, flip = self.solved(row, t); out = []
        for kind, i in moves.STRIKE[motion.SAME.get(row) or row]:
            if kind == "shot":                             # the ball starts at the muzzle: the shape is the fire in front of it
                x, y = v.muzzle(); out += [(x + dx, y + dy) for dx in (0, 150) for dy in (-SHOT, SHOT)]
            elif kind == "hand":
                x, y = v.fist(i); out += [(x + (HAND + 14) * math.cos(a), y + HAND * math.sin(a)) for a in (k * math.pi / 4 for k in range(8))]; x, y = v.arms[i]["elbow"]; out += [(x, y - HAND * .8), (x, y + HAND * .8)]
            else:
                J = v.legs[i]; x, y = J["ankle"]; out += [(x + dx, y + dy) for dx, dy in v._corners(v.rest_legs[i], J["pitch"])]; g = math.radians(way(J["knee"], J["ankle"]))
                for back, wide in ((0, 34), (90, 32), (175, 32)): out += [(x - back * math.cos(g) - o * wide * math.sin(g), y - back * math.sin(g) + o * wide * math.cos(g)) for o in (-1, 1)]
        put = lambda q: (lambda x, y: ((self.frame[0] - x if flip else x) * self.pixels, y * self.pixels))(*self.on_frame(v, q))
        return [put(q) for q in out]

    @lru_cache(maxsize=None)
    def attack_hitboxes(self):
        """For each attack row, the shape that the hand or the foot sweeps in its active frames, in published pixels."""
        out = {}
        for row, count, _ in self.rows:
            if row == "turnaround" or (motion.SAME.get(row) or row) not in moves.HITS: continue
            active, points = [], []
            for i in range(count):
                t = self.time(row, i, count); window = motion.hitting(row, t)
                if not window: continue
                active.append(i)
                for k in range(4): points += self.striking(row, max(window[0], t - k / 4 / (count - 1)))
            poly = [(round(x, 2), round(y, 2)) for x, y in hull(points)]; xs, ys = zip(*poly); x0, y0 = math.floor(min(xs)), math.floor(min(ys))
            out[row] = {"active_frames": active, "bbox": (x0, y0, math.ceil(max(xs)) - x0, math.ceil(max(ys)) - y0), "poly": poly}
        return out

    def __hash__(self): return hash(self.name)
    def __eq__(self, other): return self is other

    # ---- the sheet

    def actor(self):
        """The metadata, with the muzzle of the aimed pistol as a socket."""
        made = super().actor(); v, _ = self.solved("special_neutral", moves.SHOT - .01); x, y = self.on_frame(v, v.muzzle())
        made["sockets"]["muzzle"] = {"source": "explicit.profile.humanoid", "point": {"x": round(x * self.pixels, 1), "y": round(y * self.pixels, 1)}}; return made

    def render(self, out_dir, rows=None):
        """As ``Actor.render``, with the hit shapes of the rows."""
        out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True); rows = [r for r in self.rows if rows is None or r[0] in rows]; transform = {}; names = {r[0] for r in rows}
        outputs = build_sheet(parts=True, frame_transform_out=transform, target=self.name, rows=rows, render_fn=self.frame_of, out_dir=out_dir, frame_size=(self.frame[0] * self.pixels, self.frame[1] * self.pixels), auto_crop=False,
                              actor_metadata=self.actor(), body_metrics_fn=self.body_metrics, pose_bodies="authored", sheet_tuning={"collision_scale": self.collision_scale}, animation_key_map={n: n for n in names},
                              attack_hitboxes={r: h for r, h in self.attack_hitboxes().items() if r in names}, pose_tracks=self.body_tracks([r[0] for r in rows]))
        book = publish_rig_flipbook(self.name, rows, self.frame_of, outputs, transform, out_dir, gait_cycle_px=self.travel(rows), landmarks=self.seat_marks(rows, transform))
        write_looks(outputs, out_dir, self.marks, self.looks)
        return [Path(outputs[k]) for k in KEYS if outputs.get(k)] + list(book.values())


def metadata():
    m = {k: v for k, v in deepcopy(V1.ACTOR_METADATA).items() if k != "sockets"}
    return dict(m, visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_galwah_v2/drawing.py"})


@lru_cache(maxsize=None)
def actor(name=TARGET_NAME) -> Galwah:
    duster = LOOKS[name]
    shape = drawing.Shape() if duster else drawing.Shape(elbow=22, forearm=20)
    moving = motion.Motion(); rows = [(r, c["frames"], c["duration_ms"]) for r, c in moving.data["clips"].items()] + [("turnaround", len(TURN), 44)]
    return Galwah(name=name, figure=parts.figure, look=lambda face: replace(look(face), duster=duster, shape=shape), motion=moving, rows=rows, metadata=metadata(), faces={**FACES, **SOUNDS, **{k: k for k in OPEN}}, body=(-80, 80, 861), frame=FRAME, ground=GROUND,
                  face_box=(-14, -60, 222, 214), portraits=PORTRAITS, made_idle=False, ground_steps=True, sits=True, collision_scale=1.7)


ROWS = tuple(actor().rows)


def attack_hitboxes(): return actor().attack_hitboxes()
def render_frame(row, index, count): return actor().frame_of(row, index, count)

def _target(name):
    a = actor(name)
    return dict(render=lambda out_dir, rows=None, **opts: a.render(out_dir, rows),
                render_canonical=lambda out_dir, **opts: a.render_canonical(out_dir),
                render_portraits=lambda out_dir, **opts: a.render_portraits(out_dir),
                actor_metadata=a.actor)


TARGETS = {name: _target(name) for name in LOOKS}
__all__ = ["ROWS", "TARGET_NAME", "TARGETS", "actor", "attack_hitboxes", "render_frame"]
