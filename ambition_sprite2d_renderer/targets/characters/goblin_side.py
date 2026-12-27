"""Opaque right-facing green goblin target for side-scrolling games.

The goblin's look is one of ``_goblin_look.LOOKS`` (the default, the Smash
skins, the heavies, Fretjaw and the hall's goblins), chosen from the
archetype or named by a config's ``spec_overrides: {look: ...}``. Its MOVES
are key poses in ``_goblin_moves.py`` (a full platform-fighter moveset: a
stabbing jab string, tilts, smashes, aerials, specials, grabs and throws,
shield and dodges, the damage, ledge, item and presentation rows) and its
rows and fighter-category coverage are ``_goblin_motion.py``. A pose is laid
out here (``_layout``: the whole goblin can turn about its body, legs plant
by IK or tuck by angle, the weapon points anywhere) and its look's parts are
placed on it. Swing smears, sparks, dust and the rest are drawn from
the pose's ``fx`` strengths, and ``attack_hitboxes`` measures each strike's
volume from where the weapon (or boot, or teeth) is on its active frames.

The ``blink_out`` and ``blink_in`` rows are Ambition's short-range teleport /
precision-blink ability split into source and destination phases, not an eyelid
blink.  The goblin remains fully opaque inside the character
silhouette; translucent pixels are reserved for outer antialiasing and FX.

For this right-facing target, the far shoulder stays behind the torso. The far
forearm can cross in front. The near weapon arm stays on the visible chest plane.  The head is one rigid part turned as a unit, so
ears, nose, eye, mouth and teeth do not shear apart.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

from PIL import Image
from ambition_sprite2d_renderer.core.draw import rgba, with_alpha

from ...profiling import profile
from ...authoring import rigdoc, shape_rig
from ...authoring.common_draw import RESAMPLING
from ...authoring.generator import CharacterGenerator
from ...authoring.rig import add, clamp, ease_out_cubic, smoothstep, two_bone_knee, vec
from ...authoring.skeleton import Skeleton, two_bone_ik_points
from ...core.measure import measure_body_metrics
from ...registry import CharacterJob
from . import _goblin_look as LOOK
from . import _goblin_moves as MOVES
from . import _goblin_direction as DIR
from ._goblin_motion import AERIAL_CONTACT, COUNTER_ATTACKS, GOBLIN_ROWS, MOVEMENT_ATTACKS, SMASH_CONTACT
from . import _goblin_defense as DEFENSE
from ambition_sprite2d_renderer.core.draw import blending_draw

Color = Tuple[int, int, int, int]
Point = Tuple[float, float]






def parse_background(value: str) -> Optional[Color]:
    return None if str(value).lower() == "transparent" else rgba(str(value))




def _rot(p: Point, degrees: float) -> Point:
    """``p`` turned ``degrees`` clockwise on screen (y down)."""
    r = math.radians(degrees)
    return (p[0] * math.cos(r) - p[1] * math.sin(r), p[0] * math.sin(r) + p[1] * math.cos(r))


@lru_cache(maxsize=32)
def _upper_body_skeleton(upper: float, lower: float) -> Skeleton:
    """Build the torso tree in design units. The chest supplies socket offsets."""
    rig = Skeleton().bone("spine")
    rig.bone("torso", "spine", (0., -9.))
    rig.bone("neck", "torso")
    for side in ("far", "near"):
        arm = side + "_upper"
        rig.bone(arm, "torso", length=upper)
        rig.bone(side + "_lower", arm, (upper, 0.), length=lower)
    return rig


def _hull(points) -> list:
    """The convex hull of ``points`` (monotone chain)."""
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


@dataclass(frozen=True)
class GoblinSpec:
    target: str
    seed: int
    archetype: str
    held_item: str
    #: The ``_goblin_look.LOOKS`` entry it is drawn as.
    look: str
    head_w: float
    head_h: float
    snout_len: float
    ear_w: float
    ear_h: float
    body_w: float
    body_h: float
    arm_upper: float
    arm_lower: float
    leg_upper: float
    leg_lower: float
    hand_r: float
    foot_w: float
    foot_h: float
    eye_w: float
    eye_h: float
    tooth_size: float
    # Per-character art overrides. None selects the look default.
    eye_inset: Optional[float] = None
    eye_socket_darkness: Optional[float] = None


@dataclass
class GoblinPose:
    """One frame of the goblin, as ``_goblin_moves`` keys it (see that
    module's docstring for each field). Angles are clockwise on screen."""

    x: float = 0.0
    y: float = 0.0
    spin: float = 0.0
    bx: float = 0.0
    by: float = 0.0
    tilt: float = 0.0
    spine: float = 0.0
    twist: float = 0.0
    hips: float = 0.0
    yaw: float = 0.0
    head_yaw: float = 0.0
    turn_mirror: bool = False
    turn_pose: bool = False
    paired_turn: bool = False
    nheel: float = 0.0
    fheel: float = 0.0
    grip: float = 0.0
    floor: float = 0.0
    arrow_nocked: bool = False
    bow_pull: float = 0.0
    hx: float = 0.0
    hy: float = 0.0
    head: float = 0.0
    nu: float = 28.0
    nl: float = 18.0
    fu: float = 136.0
    fl: float = 152.0
    wa: float = -18.0
    wpn: float = 1.0
    nleg: tuple = ("a", 62.0, 82.0)
    fleg: tuple = ("a", 92.0, 98.0)
    blink: bool = False
    squint: float = 0.0
    dead: bool = False
    mouth: float = 0.0
    #: Far forearm across the front of the chest (grab or punch).
    fz: float = 0.0
    fx: Dict[str, float] = field(default_factory=dict)

    @classmethod
    def from_moves(cls, values: Dict[str, object]) -> "GoblinPose":
        fx = {k[3:]: float(v) for k, v in values.items() if k.startswith("fx.")}
        fields_ = {k: v for k, v in values.items() if not k.startswith("fx.") and k in cls.__dataclass_fields__}
        return cls(fx=fx, **fields_)


class SideGoblinGenerator(CharacterGenerator):
    #: Every frame is painted through rigdoc's seams: the sheet publishes its
    #: part flipbook (``authoring.sheet.publish_generator_flipbook``).
    publishes_part_flipbook = True

    name = "goblin"
    target = "goblin"

    #: Every row the goblin can publish (``_goblin_motion.GOBLIN_ROWS``); a
    #: config's ``animations`` list picks which ones its sheet carries. The
    #: rows ``blink_out`` / ``blink_in`` are Ambition's teleport (see the
    #: module docstring).
    ANIMATIONS: Dict[str, Dict[str, int]] = {
        name: {"frames": frames, "duration_ms": ms} for name, frames, ms in GOBLIN_ROWS
    }

    def animations(self) -> Dict[str, Dict[str, int]]:
        rows = super().animations()
        if self.publishes_alternate_facing:
            turn = rows["turnaround"]
            frames = 12
            rows["turnaround"] = {"frames": frames, "duration_ms": turn["frames"] * turn["duration_ms"] // frames}
        return rows

    def build_spec(self, job: CharacterJob) -> GoblinSpec:
        seed, archetype, held_item = job.seed, job.archetype, job.held_item
        rng = random.Random(seed)
        archetype_key = str(archetype or "default").lower()
        look = LOOK.look_for_archetype(archetype)
        if held_item is None:
            if any(token in archetype_key for token in ["chieftain", "chief", "brute"]):
                held_item = "hammer"
            elif any(token in archetype_key for token in ["shaman", "bard", "drummer"]):
                held_item = "staff"
            elif "scout" in archetype_key:
                held_item = "bow"
            else:
                held_item = rng.choice(["dagger", "spear", "sword"])
        scale = 1.0
        if any(token in archetype_key for token in ["chieftain", "chief", "brute"]):
            scale = 1.14
        elif "scout" in archetype_key:
            scale = 0.93
        elif any(token in archetype_key for token in ["shaman", "bard", "drummer"]):
            scale = 1.02
        return GoblinSpec(
            target=self.name,
            seed=seed,
            archetype=archetype,
            held_item=held_item,
            look=look,
            head_w=rng.uniform(29.0, 32.0) * scale,
            head_h=rng.uniform(23.5, 26.0) * scale,
            snout_len=rng.uniform(7.0, 8.5) * scale,
            ear_w=rng.uniform(15.0, 17.0) * scale,
            ear_h=rng.uniform(11.0, 13.0) * scale,
            body_w=rng.uniform(21.0, 23.0) * scale,
            body_h=rng.uniform(18.0, 20.0) * scale,
            arm_upper=rng.uniform(11.5, 13.0) * scale,
            arm_lower=rng.uniform(10.5, 12.0) * scale,
            leg_upper=rng.uniform(11.0, 13.0) * scale,
            leg_lower=rng.uniform(10.5, 12.0) * scale,
            hand_r=rng.uniform(3.2, 3.8) * scale,
            foot_w=rng.uniform(10.5, 12.0) * scale,
            foot_h=rng.uniform(4.8, 5.6) * scale,
            eye_w=rng.uniform(4.5, 5.4) * scale,
            eye_h=rng.uniform(7.2, 8.8) * scale,
            tooth_size=rng.uniform(2.4, 3.2) * scale,
        )

    def sample_spec(self, job: CharacterJob) -> GoblinSpec:
        # Remembered so ``attack_hitboxes`` (which the sheet asks for by frame
        # size alone) measures this goblin's own limbs and weapon.
        spec = super().sample_spec(job)
        inset, darkness = LOOK.resolve_eye_parameters(spec.look, spec.eye_inset, spec.eye_socket_darkness)
        spec = replace(spec, eye_inset=inset, eye_socket_darkness=darkness)
        self._last_spec = spec
        self._contact_windows = {}
        for binding in job.animation_bindings.values():
            name = binding.get('animation')
            events = binding.get('events', ())
            starts = [e['t'] for e in events if e.get('event') == 'hitbox_active_start']
            ends = [e['t'] for e in events if e.get('event') == 'hitbox_active_end']
            if name and len(starts)==len(ends)==1 and starts[0]<ends[0]:
                self._contact_windows.setdefault(name, set()).add((starts[0],ends[0]))
        return spec

    def pose_contacts(self, spec, size):
        row = "chair_sit_idle"
        pose = self.pose_for_animation(row, 0, 12)
        scale = size[0] / (128.0 * LOOK.LOOKS[spec.look]["canvas"])
        layout = self._layout(spec, pose, scale)
        x, y = layout["pelvis"]
        return {row: ("seat", (x - 2.0 * layout["Sk"], y + 4.0 * layout["Sk"]))}

    def gait_cycles(self, spec, size):
        """Get the ground travel of the walk and run cycles."""
        look = LOOK.LOOKS[spec.look]
        unit = look["k"] * size[0] / (128.0 * look["canvas"])
        heavy = getattr(self, "heavy", False)
        return {row: MOVES.gait_travel(row, heavy=heavy) * unit for row in ("walk", "run")}

    def pose_for_animation(self, animation: str, frame_index: int, frame_count: int) -> GoblinPose:
        return self.pose_at(animation, MOVES.clip_time(animation, frame_index, frame_count))

    def pose_at(self, animation: str, t: float) -> GoblinPose:
        """The goblin's pose at clip time ``t`` (``_goblin_moves``)."""
        if animation == "idle_look_up":
            return GoblinPose.from_moves(MOVES.look_up(t, self._idle_reference()))
        if animation in ("chair_sit_down", "chair_sit_idle", "chair_stand_up"):
            rest = self._idle_reference()
            seated = dict(rest, bx=-5.0, by=17.0, tilt=4.0, head=-3.0, nu=59.0,
                          nl=17.0, wa=-79.0, fu=92.0, fl=44.0,
                          nleg=MOVES.g(16.0), fleg=MOVES.g(6.0))
            if animation == "chair_sit_idle":
                return GoblinPose.from_moves(dict(seated, head=-3.0 + 3.0 * math.sin(t * math.tau)))
            progress = 1.0 - t if animation == "chair_stand_up" else t
            return GoblinPose.from_moves(MOVES.lerp_pose(rest, seated, smoothstep(progress)))
        return GoblinPose.from_moves(MOVES.pose(animation, t))

    def _idle_reference(self) -> MOVES.Pose:
        return MOVES.idle(0.)

    def _limb_chain(self, root: Point, upper: float, lower: float, a1: float, a2: float) -> Tuple[Point, Point]:
        mid = add(root, vec(upper, a1))
        end = add(mid, vec(lower, a2))
        return mid, end

    def _draw_blink_out_fx(self, img: Image.Image, root_x: float, ground_y: float, S: float, frame_index: int, frame_count: int, pal: Dict[str, Color]) -> None:
        d = blending_draw(img)
        t = 0.0 if frame_count <= 1 else frame_index / float(frame_count - 1)
        charge = smoothstep(clamp(t / 0.56, 0.0, 1.0))
        burst = smoothstep(clamp((t - 0.32) / 0.48, 0.0, 1.0))
        source_x = root_x + 9 * S
        mid_y = ground_y - 48 * S

        for rscale, alpha in [
            (0.62 + 0.55 * charge, int(145 * max(charge, 0.15))),
            (0.44 + 0.70 * burst, int(110 * max(burst, 0.12))),
        ]:
            rx, ry = 8.0 * S * rscale, 13.0 * S * rscale
            box = (source_x - rx, mid_y - ry - 4 * S, source_x + rx, mid_y + ry - 4 * S)
            d.ellipse(box, outline=with_alpha(pal["eye"], alpha), width=max(1, int(1.3 * S)))

        for i, dx in enumerate((-10, -4, 3, 10)):
            height = (27.0 - i * 2.2 + 8.0 * burst) * S
            alpha = int((88 - i * 14) * max(charge, burst))
            if alpha > 0:
                x = source_x + dx * S
                d.line([(x, mid_y - height / 2), (x + 6 * S, mid_y + height / 2)], fill=with_alpha(pal["cloth"], alpha), width=max(1, int(1.6 * S)))
                d.line([(x + 3 * S, mid_y - height / 2), (x - 4 * S, mid_y + height / 2)], fill=with_alpha(pal["eye"], max(18, alpha - 20)), width=max(1, int(0.9 * S)))

        for i in range(4):
            frac = i / 3.0 if 3 else 0.0
            sx = source_x - 9 * S + frac * 18 * S
            sy = mid_y - 11 * S - frac * 6 * S
            ex = sx + (6 + i * 2) * S
            ey = sy - (8 + i * 2) * S
            d.line([(sx, sy), (ex, ey)], fill=with_alpha(pal["eye"], int(62 * max(charge, burst))), width=max(1, int(1.0 * S)))

        ripple_alpha = int(76 * max(charge, burst))
        if ripple_alpha > 0:
            d.ellipse((source_x - 18 * S, ground_y - 7 * S, source_x + 15 * S, ground_y + 1 * S), outline=with_alpha(pal["cloth"], ripple_alpha), width=max(1, int(1.0 * S)))

    def _draw_blink_in_fx(self, img: Image.Image, root_x: float, ground_y: float, S: float, frame_index: int, frame_count: int, pal: Dict[str, Color]) -> None:
        d = blending_draw(img)
        t = 0.0 if frame_count <= 1 else frame_index / float(frame_count - 1)
        appear = smoothstep(clamp(t / 0.60, 0.0, 1.0))
        settle = ease_out_cubic(appear)
        dest_x = root_x + 9 * S
        mid_y = ground_y - 48 * S

        for rscale, alpha in [
            (1.25 - 0.45 * settle, int(150 * max(0.18, 1.0 - t * 0.55))),
            (0.52 + 0.30 * appear, int(116 * max(0.20, 1.0 - t * 0.35))),
        ]:
            rx, ry = 8.2 * S * rscale, 13.0 * S * rscale
            box = (dest_x - rx, mid_y - ry - 4 * S, dest_x + rx, mid_y + ry - 4 * S)
            d.ellipse(box, outline=with_alpha(pal["eye"], alpha), width=max(1, int(1.3 * S)))

        for i, dx in enumerate((-14, -7, 0, 8, 14)):
            height = (28.0 - i * 2.5 + 7.0 * (1.0 - settle)) * S
            alpha = int((92 - i * 12) * max(0.18, 1.0 - t * 0.42))
            x = dest_x + dx * S
            d.line([(x, mid_y - height / 2), (dest_x, mid_y)], fill=with_alpha(pal["cloth"], alpha), width=max(1, int(1.5 * S)))
            d.line([(x, mid_y + height / 2), (dest_x + 2 * S, mid_y - 2 * S)], fill=with_alpha(pal["eye"], max(16, alpha - 18)), width=max(1, int(0.9 * S)))

        ripple_alpha = int(76 * max(0.18, 1.0 - t * 0.35))
        d.ellipse((dest_x - 18 * S, ground_y - 7 * S, dest_x + 15 * S, ground_y + 1 * S), outline=with_alpha(pal["eye"], ripple_alpha), width=max(1, int(1.0 * S)))

    def _composite_teleport_actor(self, base: Image.Image, actor: Image.Image, animation: str, frame_index: int, frame_count: int, S: float) -> None:
        alpha_bbox = actor.getchannel("A").getbbox()
        if alpha_bbox is None:
            return
        x1, y1, x2, y2 = alpha_bbox
        t = 0.0 if frame_count <= 1 else frame_index / float(frame_count - 1)
        slice_w = max(1, int(5 * S))
        if animation == "blink_out":
            progress = smoothstep(clamp((t - 0.02) / 0.98, 0.0, 1.0))
            for i, x in enumerate(range(x1, x2, slice_w)):
                strip = actor.crop((x, y1, min(x + slice_w, x2), y2))
                if strip.getchannel("A").getbbox() is None:
                    continue
                frac = 0.5 if x2 == x1 else ((x + slice_w * 0.5) - x1) / float(max(1, x2 - x1))
                dx = (frac - 0.5) * (21.0 * S * progress) + math.sin(frac * math.pi * 7.0 + progress * 6.0) * 1.6 * S * progress
                dy = -(5.0 + abs(frac - 0.5) * 17.0) * S * progress
                alpha_scale = max(0.06, 1.0 - 0.88 * progress)
                if progress > 0.35 and (i + int(progress * 9)) % 3 == 0:
                    alpha_scale *= 0.35
                a = strip.getchannel("A").point(lambda v, s=alpha_scale: max(0, min(255, int(v * s))))
                strip.putalpha(a)
                rigdoc.composite_layer(base, strip, (int(x + dx), int(y1 + dy)), name="strip")
        else:
            progress = smoothstep(clamp(t / 1.0, 0.0, 1.0))
            for i, x in enumerate(range(x1, x2, slice_w)):
                strip = actor.crop((x, y1, min(x + slice_w, x2), y2))
                if strip.getchannel("A").getbbox() is None:
                    continue
                frac = 0.5 if x2 == x1 else ((x + slice_w * 0.5) - x1) / float(max(1, x2 - x1))
                dx = (frac - 0.5) * (22.0 * S * (1.0 - progress))
                dy = -(3.0 + abs(frac - 0.5) * 15.0) * S * (1.0 - progress)
                alpha_scale = min(1.0, 0.18 + 0.94 * progress)
                if progress < 0.45 and (i + frame_index) % 4 == 0:
                    alpha_scale *= 0.55
                a = strip.getchannel("A").point(lambda v, s=alpha_scale: max(0, min(255, int(v * s))))
                strip.putalpha(a)
                rigdoc.composite_layer(base, strip, (int(x + dx), int(y1 + dy)), name="strip")
            full_alpha = smoothstep(clamp((progress - 0.34) / 0.66, 0.0, 1.0))
            if full_alpha > 0:
                # Faded as one picture (one overlay), not part by part.
                rigdoc.composite_layer(base, rigdoc.faded_canvas(actor, full_alpha), name="resolved")


    # --- layout -----------------------------------------------------------------------

    #: The body's centre above the ground, and the head / hips / shoulders
    #: about it, in 128-frame units (the goblin as it was always drawn; a
    #: look may move the head and shoulders, ``_goblin_look`` ``layout``).
    BODY_UP = 37.0
    HEAD_AT = (16.0, -25.0)
    HIPS = {"far": (-5.0, 9.0), "near": (7.0, 9.0)}
    BASE_X, GROUND = 60.0, 101.0
    #: Kicks hit with the near foot, the bite with the snout.
    KICKS = frozenset({"attack_down", "air_back", "air_down", "dirt_kick", "dive_stomp"})
    BITES = frozenset({"pummel", "dash_attack"})
    PUNCHES = frozenset({"jab_2", "forearm_check"})
    #: Rows whose speed lines stream vertically.
    DESCENDING = frozenset({"air_down", "dive_stomp", "meteor"})
    VERTICAL = DESCENDING | {"scramble_leap", "spring_pounce"}

    def _figure(self, spec: GoblinSpec, S: float) -> Tuple[float, Point]:
        """The figure's scale and where its feet's centre (``BASE_X`` on the
        ground) lands, for a canvas of ``S`` pixels a 128-frame unit. A look
        drawn bigger (``k``) scales about its feet on a canvas ``canvas``
        times the frame, the extra room above it and to both sides."""
        look = LOOK.LOOKS[spec.look]
        c = look["canvas"]
        return S * look["k"], ((self.BASE_X + (c - 1.0) * 64.0) * S, (self.GROUND + (c - 1.0) * 128.0) * S)

    def _hip_offset(self, spec: GoblinSpec, p: GoblinPose, side: str) -> Point:
        hx, hy = self.HIPS[side]
        sign = 1. if side == "near" else -1.
        if p.paired_turn and p.turn_mirror:
            hx, hy = self.HIPS["far" if side == "near" else "near"]
            sign = -sign
        if p.turn_pose and p.yaw:
            width = 9.5 if LOOK.LOOKS[spec.look]["torso"] == "barrel" else 7.5
            front_x = -width if side == "near" else width
            hx = hx + (front_x - hx) * p.yaw if p.paired_turn else front_x
        return hx + sign * 2.8 * p.hips, hy - 9.

    def _layout(self, spec: GoblinSpec, p: GoblinPose, S: float, *, other_side: bool = False) -> Dict[str, object]:
        """Every joint of the goblin for pose ``p``, in canvas pixels; ``Sk``
        is the figure's own scale."""
        Sk, (fx0, ground) = self._figure(spec, S)
        place = LOOK.LOOKS[spec.look]["layout"]
        head_at = place.get("head_at", self.HEAD_AT)
        yaw = DIR.chest_yaw(p.twist, p.yaw)
        if p.paired_turn:
            yaw += DIR.chest_yaw(p.twist) * (1. - yaw)
        head_yaw = DIR.head_yaw(p.head_yaw)
        chest = DIR.chest_geometry(LOOK.LOOKS[spec.look], yaw)
        root = (fx0 + p.x * Sk, ground + p.y * Sk)
        rest_body = (root[0] + p.bx * Sk, root[1] + (-self.BODY_UP + p.by) * Sk)
        pelvis = add(rest_body, _rot((0., 9.*Sk), p.spin))
        legs = (("far", p.fleg, p.fheel), ("near", p.nleg, p.nheel))
        if p.paired_turn:
            # Lower the pelvis until both ankles are in reach of their hips.
            reach = (spec.leg_upper + spec.leg_lower - .01) * Sk
            drop = 0.
            for side, leg, _ in legs:
                hx, hy = self._hip_offset(spec, p, side)
                hip = add(pelvis, _rot((hx * Sk, hy * Sk), p.spin))
                ankle, _ = self._ankle_for(spec, hip, leg, Sk, fx0, ground)
                height = math.sqrt(max(0., reach * reach - (ankle[0] - hip[0]) ** 2))
                drop = max(drop, ankle[1] - hip[1] - height)
            pelvis = (pelvis[0], pelvis[1] + drop)
        upper_turn = p.spin + p.spine
        torso_angle = p.tilt*.5+upper_turn
        rig = _upper_body_skeleton(spec.arm_upper, spec.arm_lower)
        angles = {"spine": p.spine, "torso": p.tilt*.5}
        offsets = {"neck": chest["neck"]}
        for side, u, l in (("far", p.fu, p.fl), ("near", p.nu, p.nl)):
            # The move channels use world angles. Convert them to local angles
            # so the FK chain keeps its root at the torso socket.
            angles[side + "_upper"] = u - torso_angle
            angles[side + "_lower"] = l - u
            offsets[side + "_upper"] = chest[side]
        bones = rig.world(angles, root_angle=p.spin, offsets=offsets)

        def canvas(point: Point) -> Point:
            return add(pelvis, (point[0]*Sk, point[1]*Sk))

        body = canvas(bones["torso"].origin)

        def at(off: Point, angle=upper_turn, center=body) -> Point:
            return add(center, _rot((off[0]*Sk, off[1]*Sk), angle))

        # The right arm holds the weapon. It is far from the camera in the first two turn views.
        weapon_side, support_side = ("far", "near") if p.turn_pose and p.turn_mirror else ("near", "far")
        out: Dict[str, object] = {"body": body, "ground": ground, "S": S, "Sk": Sk,
                                  "pelvis": pelvis, "root": root, "neck_base": canvas(bones["neck"].origin),
                                  "torso_angle": bones["torso"].angle, "yaw": yaw, "head_yaw": head_yaw,
                                  "chest": chest, "weapon_side": weapon_side, "support_side": support_side}
        # Head looks down the attack lane independently of chest yaw.
        # The neck follows the chest's collar, and the yawing skull moves
        # its own center back over the neck in front/quarter views.
        head_place = p.head_yaw if p.paired_turn else head_yaw
        head_x = head_at[0]*(1.-head_place) + chest["neck_shift"]*(1.-head_place) + p.hx
        out["head"] = at((head_x, head_at[1] + p.hy))
        if self._on_floor(p):
            # The torso and the head rest on the floor, not in it. A planted
            # foot stays, so its leg extends.
            torso, head = LOOK.body_outline(spec.look)
            low = max(
                max(_rot((x*Sk, y*Sk), turn)[1] for x, y in points) + center[1]
                for points, center, turn in ((torso, body, out["torso_angle"]), (head, out["head"], p.head + p.spin)))
            sink = (low - ground) / Sk - 1.
            if sink > .01:
                return self._layout(spec, replace(p, y=p.y - sink), S, other_side=other_side)
        for side, leg, heel in legs:
            upper = bones[side + "_upper"]
            lower = bones[side + "_lower"]
            out[f"{side}_arm"] = (canvas(upper.origin), canvas(lower.origin), canvas(lower.tip))
            hip = at(self._hip_offset(spec, p, side), p.spin, pelvis)
            front = head_yaw == 1. if p.paired_turn else p.yaw == 1.
            knee, ankle, planted = self._leg(spec, hip, leg, Sk, fx0, ground, heel,
                                               bend_sign=-1. if p.turn_pose and front and side=="near" else 1.)
            out[f"{side}_leg"] = (hip, knee, ankle, planted)
            out[f"{side}_heel"] = heel if leg[0] == "g" else 0.
        hand_spacing = self.WEAPON_HAND_SPACING.get(spec.held_item.lower())
        if spec.held_item.lower() == "bow" and p.bow_pull > 0.0:
            hand_spacing = p.bow_pull
        self._hold_weapon(spec, p, out, hand_spacing if p.grip > 0. else None)
        out["other_side"] = other_side
        if other_side:
            # Keep the solved points in the facing frame. Change the camera
            # order of the physical limbs before the final screen reflection.
            for part in ("arm", "leg", "heel"):
                near, far = f"near_{part}", f"far_{part}"
                out[near], out[far] = out[far], out[near]
            out["weapon_side"], out["support_side"] = support_side, weapon_side
            out["chest"] = DIR.swap_chest_depth(chest)
        return out

    def _foot_tilt(self, spec, p, lay, side):
        """The angle of the foot. In the air it follows its shin. Near the
        floor it turns flat, so that the toe stays above the floor."""
        _hip, knee, ankle, planted = lay[side + "_leg"]
        if planted:
            return lay[side + "_heel"]
        tilt = (math.degrees(math.atan2(ankle[1] - knee[1], ankle[0] - knee[0])) - 90.) * .6
        if self._on_floor(p):
            Sk, k = lay["Sk"], 1. + .3*(LOOK.LOOKS[spec.look]["limb"] - 1.)
            while tilt > 0. and ankle[1] + _rot((16.8*k*Sk, 3.6*Sk), tilt)[1] > lay["ground"] + Sk:
                tilt -= 1.
        return tilt

    @staticmethod
    def _heel_offset(spec, Sk, angle):
        # Keep the forward sole contact fixed when the heel lifts. This is
        # the actual foot painter's toe, with the same limb-size adjustment.
        k = 1. + .3*(LOOK.LOOKS[spec.look]["limb"]-1.)
        toe = (16.8*k*Sk, 3.6*Sk)
        turned = _rot(toe, angle)
        return toe[0]-turned[0], toe[1]-turned[1]

    @staticmethod
    def _project_grip(point, centers, radius, minimum=0.):
        """Closest point in the intersection of both arm reach annuli.

        The common grip must respect both extension and fold limits. A
        projected point in the outer disks alone can fold one arm beyond
        reach, causing the independently solved hands to slide on the haft.
        """
        def reachable(p):
            return all(minimum-1e-8 <= math.dist(p,c) <= radius+1e-8 for c in centers)
        if reachable(point):return point
        candidates=[]
        radii=(minimum,radius) if minimum>0 else (radius,)
        for c in centers:
            dx,dy=point[0]-c[0],point[1]-c[1]
            d=math.hypot(dx,dy)
            for r in radii:
                if d:
                    q=(c[0]+dx*r/d,c[1]+dy*r/d)
                    if reachable(q):candidates.append(q)
                else:
                    for x,y in ((r,0),(-r,0),(0,r),(0,-r)):
                        q=(c[0]+x,c[1]+y)
                        if reachable(q):candidates.append(q)
        a,b=centers
        dx,dy=b[0]-a[0],b[1]-a[1]
        d=math.hypot(dx,dy)
        if d>0:
            for r in radii:
                for t in radii:
                    if abs(r-t)-1e-8<=d<=r+t+1e-8:
                        x=(r*r-t*t+d*d)/(2*d)
                        h=math.sqrt(max(0.,r*r-x*x))
                        mid=(a[0]+dx*x/d,a[1]+dy*x/d)
                        for sign in (-1,1):
                            q=(mid[0]-sign*dy*h/d,mid[1]+sign*dx*h/d)
                            if reachable(q):candidates.append(q)
        if not candidates:
            return point  # No common grip for this geometry.
        return min(candidates,key=lambda q:math.dist(q,point))

    @staticmethod
    def _on_floor(p) -> bool:
        """A foot is planted, or the body lies or rolls on the floor."""
        return p.floor > 0. or any(
            "g" in (leg[0], *(q[0] for q in leg[1:3] if isinstance(q, tuple))) for leg in (p.nleg, p.fleg))

    #: The most that the arms lift a weapon to clear the floor, in figure units.
    FLOOR_LIFT = 9.0

    def _hold_weapon(self, spec, p, lay, hand_spacing):
        """Put the weapon in the hands. Keep it above the floor.

        A planted or lying goblin first lifts a weapon that would go into the
        floor. If the arms cannot lift it enough, the weapon turns to the
        nearest angle that clears. A goblin in the air can strike below its
        feet. ``wa`` is the weapon's angle and ``grip_at`` its grip point."""
        Sk = lay["Sk"]
        arms = {side: lay[side + "_arm"] for side in ("near", "far")}
        primary = lay["weapon_side"]

        def raised(arm, lift):
            """Raise the hand. The elbow stays on its side of the arm."""
            shoulder, elbow, hand = arm
            bend = (hand[0]-shoulder[0])*(elbow[1]-shoulder[1]) - (hand[1]-shoulder[1])*(elbow[0]-shoulder[0])
            return (shoulder, *two_bone_ik_points(
                shoulder, (hand[0], hand[1] - lift), spec.arm_upper*Sk, spec.arm_lower*Sk,
                bend=-1. if bend >= 0. else 1., fold_margin=.01*Sk, extension_margin=.01*Sk))

        def hold(wa, lift):
            lay.update({side + "_arm": arm for side, arm in arms.items()}, wa=wa)
            if hand_spacing is not None:
                self._two_hand_grip(spec, p, lay, hand_spacing, lift)
                return
            if lift:
                lay[primary + "_arm"] = raised(arms[primary], lift)
            lay["grip_at"] = lay[primary + "_arm"][2]

        if p.wpn <= .5:
            hand_spacing = None
        on_floor = self._on_floor(p)
        if on_floor:
            # An empty fist rests on the floor.
            rest = lay["ground"] - (spec.hand_r*(1.+.3*(LOOK.LOOKS[spec.look]["limb"]-1.)) + .8)*Sk
            for side, arm in arms.items():
                if arm[2][1] > rest and (side != primary or p.wpn <= .5):
                    arms[side] = raised(arm, arm[2][1] - rest)
        hold(p.wa, 0.)
        item = spec.held_item.lower()
        if p.wpn <= .5 or item == "bow" or not on_floor:
            return
        outline = LOOK.weapon_extent(LOOK.LOOKS[spec.look], item)

        def depth():
            """How far the weapon goes below the floor."""
            return lay["grip_at"][1] + max(_rot((x*Sk, y*Sk), lay["wa"])[1] for x, y in outline) - lay["ground"]

        lift = min(depth(), self.FLOOR_LIFT*Sk)
        if lift <= .05*Sk:
            return
        hold(p.wa, lift)
        # The arms can be at their limit, so measure what is left.
        for turn in range(2, 182, 2):
            if depth() <= .1*Sk:
                return
            for signed in (turn, -turn):
                hold(p.wa + signed, lift)
                if depth() <= .1*Sk:
                    return

    def _two_hand_grip(self, spec, p, lay, hand_spacing, lift=0.):
        """Use the same two-bone IK as the feet to grip one rigid handle.

        One hand is ``hand_spacing`` behind the weapon's grip point. The other
        is at the point, or, if the support hand leads, farther back."""
        Sk=lay["Sk"]
        upper,lower=spec.arm_upper*Sk,spec.arm_lower*Sk
        radius=upper+lower-.05*Sk
        primary=lay['weapon_side']
        support=lay['support_side']
        near,far=lay[primary+'_arm'],lay[support+'_arm']
        behind=vec(-hand_spacing*Sk,lay['wa'])
        support_leads=spec.held_item.lower() in self.SUPPORT_HAND_LEADS
        near_at=vec(-(hand_spacing+self.LEAD_HAND_SPACING)*Sk,lay['wa']) if support_leads else (0.,0.)
        centers=[(arm[0][0]-at[0],arm[0][1]-at[1]) for arm,at in ((near,near_at),(far,behind))]
        target=self._project_grip((near[2][0],near[2][1]-lift),centers,radius,abs(upper-lower)+.01*Sk)
        weight=clamp(p.grip,0.,1.)
        def mix(a,b):return (a[0]+(b[0]-a[0])*weight,a[1]+(b[1]-a[1])*weight)
        def solve(chain, end, bend_sign):
            shoulder = chain[0]
            # Use the same bend branch and the actual reachable tip.
            mid, tip = two_bone_ik_points(
                shoulder, end, upper, lower, bend=bend_sign,
                fold_margin=.01*Sk, extension_margin=.05*Sk,
            )
            return shoulder, mid, tip
        near=solve(near,mix(near[2],add(target,near_at)),-1.)
        lay["grip_at"]=(near[2][0]-near_at[0]*weight,near[2][1]-near_at[1]*weight)
        far=solve(far,mix(far[2],add(lay["grip_at"],behind)),1.)
        lay[primary+"_arm"],lay[support+"_arm"]=near,far

    def _ankle_for(self, spec: GoblinSpec, hip: Point, leg, Sk: float, fx0: float, ground: float) -> Tuple[Point, bool]:
        mode = leg[0]
        if mode == "g":
            lift = (2.0 + spec.foot_h * 0.5 + float(leg[2])) * Sk
            return (fx0 + float(leg[1]) * Sk, ground - lift), True
        if mode == "a":
            _knee, ankle = self._limb_chain(hip, spec.leg_upper * Sk, spec.leg_lower * Sk, float(leg[1]), float(leg[2]))
            return ankle, False
        # ("mix", leg_a, leg_b, u): both placed, then blended.
        (pa, ga), (pb, gb) = (self._ankle_for(spec, hip, leg[1], Sk, fx0, ground),
                              self._ankle_for(spec, hip, leg[2], Sk, fx0, ground))
        u = float(leg[3])
        return (pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u), (gb if u >= 0.5 else ga)

    def _leg(self, spec: GoblinSpec, hip: Point, leg, Sk: float, fx0: float, ground: float, heel: float = 0., bend_sign: float = 1.) -> Tuple[Point, Point, bool]:
        if leg[0] == "a":
            knee, ankle = self._limb_chain(hip, spec.leg_upper * Sk, spec.leg_lower * Sk, float(leg[1]), float(leg[2]))
            return knee, ankle, False
        ankle, planted = self._ankle_for(spec, hip, leg, Sk, fx0, ground)
        if leg[0] == "g" and heel:
            ankle = add(ankle, self._heel_offset(spec, Sk, heel))
        thigh, shin = spec.leg_upper * Sk, spec.leg_lower * Sk
        knee = two_bone_knee(hip, ankle, thigh, shin, bend=bend_sign)
        # A deep crouch puts the knee on the floor, not through it. The foot
        # then slides back to keep the length of the shin.
        rest = ground - 1.9 * LOOK.LOOKS[spec.look]["limb"] * Sk
        if planted and knee[1] > rest and abs(rest - hip[1]) < thigh and abs(ankle[1] - rest) < shin:
            knee = (hip[0] + math.sqrt(thigh ** 2 - (rest - hip[1]) ** 2), rest)
            ankle = (knee[0] - math.sqrt(shin ** 2 - (ankle[1] - rest) ** 2), ankle[1])
        return knee, ankle, planted

    #: How far each held item reaches from the fist (the figure's 128-frame
    #: units); ``_goblin_look`` draws each to it.
    WEAPON_REACH = {"spear": 29.0, "staff": 29.0, "sword": 25.0, "hammer": 26.0, "bow": 23.0, "dagger": 19.0}
    WEAPON_HAND_SPACING = {"hammer": 7.5, "spear": 14.0}
    #: From the leading support hand back to the near hand: two fists wide.
    LEAD_HAND_SPACING = 11.0
    #: Weapons that the support (far) hand holds nearer to the head. Its arm
    #: then comes round the front of the chest, and the near arm stays whole.
    SUPPORT_HAND_LEADS = frozenset({"hammer"})

    def _weapon_reach(self, spec: GoblinSpec) -> float:
        """How far the held item reaches from the fist, in canvas units."""
        return self.WEAPON_REACH.get(spec.held_item.lower(), 19.0) * LOOK.LOOKS[spec.look]["k"]

    def _strike_points(self, spec: GoblinSpec, animation: str, p: GoblinPose, S: float, *, layout=None) -> List[Point]:
        """Return the contact landmarks for this pose in canvas space."""
        lay = self._layout(spec, p, S) if layout is None else layout
        Sk = lay["Sk"]
        if animation in self.KICKS:
            side = "far" if lay["other_side"] else "near"
            _hip, knee, ankle, planted = lay[side + "_leg"]
            tilt = self._foot_tilt(spec, p, lay, side)
            at = (ankle[0], min(ankle[1],lay['ground']-3.6*Sk)) if planted else ankle
            k = 1.+.3*(LOOK.LOOKS[spec.look]['limb']-1.)
            return [add(at,_rot((x*Sk,y*Sk),tilt)) for x,y in LOOK.scaled([(-4.6,1.2),(1.5,-3.2),(16.5,2.2),(18.,2.9),(12.5,3.6),(-3.,3.6)],k,(0.,3.6))]
        if animation in self.BITES:
            head = lay['head']
            return [add(head,_rot((x*Sk,y*Sk),p.head+p.spin)) for x,y in ((10,-5),(19,1),(13,7))]
        if animation in self.PUNCHES:
            _shoulder, elbow, fist = lay[lay["support_side"] + "_arm"]
            return [elbow, fist]
        if animation == "shoulder_check":
            shoulder = lay[lay["weapon_side"] + "_arm"][0]
            return [add(shoulder, _rot((x * Sk, y * Sk), lay["torso_angle"]))
                    for x, y, *_ in LOOK.SHOULDER_PAD]
        hand = lay["grip_at"]
        outline = (LOOK.SPEAR_BUTT if animation == "spear_butt" else
                   LOOK.weapon_contact_outline(LOOK.LOOKS[spec.look], spec.held_item.lower()))
        if outline is not None:
            return [add(hand, _rot((x*Sk,y*Sk),lay["wa"])) for x,y in outline]
        reach = self._weapon_reach(spec) * S
        return [add(hand, vec(reach * k, lay["wa"])) for k in (0.3, 0.65, 1.0)]

    # --- effects ------------------------------------------------------------------------

    def _blit(self, img: Image.Image, key: tuple, size: Tuple[float, float], pivot: Point, paint, at: Point,
              degrees: float = 0.0, opacity: float = 1.0, name: str = "fx") -> None:
        """One effect glyph, painted once (cached by ``key``) and placed."""
        if opacity <= 0.02:
            return
        image, piv = shape_rig.piece(key, (int(math.ceil(size[0])), int(math.ceil(size[1]))), pivot, paint)
        rigdoc.blit_rotated(img, image, piv, at, degrees, min(1.0, opacity), part_name=name)

    def _fx_behind(self, img: Image.Image, spec: GoblinSpec, animation: str, frame_index: int, frame_count: int,
                   p: GoblinPose, lay: Dict[str, object], S: float, pal: Dict[str, Color]) -> None:
        fx = p.fx
        body = lay["body"]
        if fx.get("shield", 0.0) > 0.02:
            r = 30 * S
            self._blit(img, ("goblin_fx_shield", pal["eye"], S), (2 * r + 4, 2 * r + 4), (r + 2, r + 2),
                       lambda d: (d.ellipse((2, 2, 2 * r + 2, 2 * r + 2), fill=with_alpha(pal["eye"], 70),
                                            outline=with_alpha(pal["eye_glow"], 220), width=max(1, int(1.6 * S)))),
                       (body[0] + 2 * S, body[1] - 6 * S), 0.0, fx["shield"], "shield")
        trail = fx.get("trail", 0.0)
        if trail > 0.02 and p.wpn > 0.5 and animation not in MOVES.GOBLIN_LOOPS:
            self._draw_trail(img, spec, animation, frame_index, frame_count, S, pal, trail)

    def _draw_trail(self, img, spec, animation, frame_index, frame_count, S, pal, strength) -> None:
        """The smear the weapon tip swept since the last frame: a fan of
        translucent wedges fading toward where it was."""
        if frame_count < 2 or frame_index == 0:
            return
        t = MOVES.clip_time(animation, frame_index, frame_count)
        dt = 1.0 / (frame_count - 1)
        reach = self._weapon_reach(spec) * S
        outer, inner = [], []
        for k in range(6, -1, -1):
            q = self.pose_at(animation, max(0.0, t - dt * k / 6.0))
            layout = self._layout(spec, q, S)
            hand = layout["grip_at"]
            outer.append(add(hand, vec(reach, layout["wa"])))
            inner.append(add(hand, vec(reach * 0.45, layout["wa"])))
        span = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(outer, outer[1:]))
        if span < 6 * S:
            return
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = blending_draw(layer)
        n = len(outer) - 1
        for k in range(n):
            alpha = int(150 * min(1.0, strength) * (k + 1) / n)
            d.polygon([outer[k], outer[k + 1], inner[k + 1], inner[k]], fill=with_alpha(pal["eye_glow"], alpha))
        d.line(outer[n // 2:], fill=with_alpha(pal["eye"], int(220 * min(1.0, strength))), width=max(1, int(1.6 * S)))
        rigdoc.composite_layer(img, layer, name="trail")

    def _fx_front(self, img: Image.Image, spec: GoblinSpec, animation: str, frame_index: int, frame_count: int,
                  p: GoblinPose, lay: Dict[str, object], S: float, pal: Dict[str, Color]) -> None:
        fx = p.fx
        body, ground, head = lay["body"], lay["ground"], lay["head"]
        t = MOVES.clip_time(animation, frame_index, frame_count)
        outline = pal["outline"]
        spark = fx.get("spark", 0.0)
        if spark > 0.02:
            # On the blade, not past its tip: where the hit lands.
            pts = self._strike_points(spec, animation, p, S, layout=lay)
            at = pts[-2] if len(pts) > 2 else pts[-1]
            r = 9 * S

            def star(d, r=r):
                pts = []
                for k in range(16):
                    ang = math.radians(k * 22.5)
                    rr = r if k % 2 == 0 else r * 0.38
                    pts.append((r + 2 + math.cos(ang) * rr, r + 2 + math.sin(ang) * rr))
                d.polygon(pts, fill=with_alpha(pal["eye_glow"], 255), outline=with_alpha(pal["eye"], 255))

            self._blit(img, ("goblin_fx_spark", pal["eye"], S), (2 * r + 4, 2 * r + 4), (r + 2, r + 2), star, at,
                       22.5 * (frame_index % 2), spark, "spark")
        charge = fx.get("charge", 0.0)
        if charge > 0.02 and p.wpn > 0.5:
            hand = lay["grip_at"]
            at = add(hand, vec(self._weapon_reach(spec) * S, lay["wa"]))
            r = 7 * S
            self._blit(img, ("goblin_fx_charge", pal["eye"], S), (2 * r + 4, 2 * r + 4), (r + 2, r + 2),
                       lambda d: (d.ellipse((2, 2, 2 * r + 2, 2 * r + 2), outline=with_alpha(pal["eye"], 255), width=max(1, int(1.6 * S))),
                                  d.line([(r + 2, 2), (r + 2, 2 * r + 2)], fill=with_alpha(pal["eye_glow"], 255), width=max(1, int(1.0 * S))),
                                  d.line([(2, r + 2), (2 * r + 2, r + 2)], fill=with_alpha(pal["eye_glow"], 255), width=max(1, int(1.0 * S)))),
                       at, 360.0 * t, charge, "charge")
        dust = fx.get("dust", 0.0)
        if dust > 0.02:
            for side, fade in (("near", 1.0), ("far", 0.8)):
                ankle = lay[f"{side}_leg"][2]
                self._dust(img, (ankle[0] + 3 * S, min(ground, ankle[1] + 5 * S)), S, dust * fade, f"{side}_dust")
        shock = fx.get("shock", 0.0)
        if shock > 0.02:
            x = self._strike_points(spec, animation, p, S, layout=lay)[-1][0] if p.wpn > 0.5 else body[0] + 14 * S
            rx, ry = 20 * S, 3.5 * S
            self._blit(img, ("goblin_fx_shock", pal["eye"], S), (2 * rx + 4, 2 * ry + 4), (rx + 2, ry + 2),
                       lambda d: d.ellipse((2, 2, 2 * rx + 2, 2 * ry + 2), outline=with_alpha(pal["eye"], 230), width=max(1, int(1.4 * S))),
                       (x, ground), 0.0, shock, "shock")
        # Damage impact feedback is emitted by the engine at the resolved
        # contact point. A reaction clip must not paint its own hit burst.
        flash = fx.get("flash", 0.0)
        if flash > 0.02:
            r = 22 * S
            self._blit(img, ("goblin_fx_flash", S), (2 * r + 4, 2 * r + 4), (r + 2, r + 2),
                       lambda d: d.ellipse((2, 2, 2 * r + 2, 2 * r + 2), outline=(255, 255, 255, 255), width=max(1, int(2.0 * S))),
                       body, 0.0, flash, "flash")
        stars = fx.get("stars", 0.0)
        if stars > 0.02:
            for k in range(3):
                ang = math.tau * (k / 3.0 + t)
                at = (head[0] + 12 * S * math.cos(ang), head[1] - 16 * S + 4 * S * math.sin(ang))
                self._small_star(img, at, S, pal, stars, f"star{k}")
        if animation == "sleep" or fx.get("zzz", 0.0) > 0.02:
            for k in range(2):
                u = (t + k / 2.0) % 1.0
                at = (head[0] + 6 * S + 6 * S * u, head[1] - 16 * S - 14 * S * u)
                self._blit(img, ("goblin_fx_z", S), (10 * S, 10 * S), (5 * S, 5 * S),
                           lambda d: d.line([(2 * S, 2 * S), (8 * S, 2 * S), (2 * S, 8 * S), (8 * S, 8 * S)],
                                            fill=(220, 240, 255, 255), width=max(1, int(1.4 * S))),
                           at, -10.0, math.sin(math.pi * u), f"z{k}")
        rock = fx.get("rock", 0.0)
        if 0.0 < rock < 0.999:
            q = self.pose_at(animation, 0.5)
            layout = self._layout(spec, q, S)
            start = layout[layout["support_side"] + "_arm"][2]
            at = (start[0] + 42 * S * rock, start[1] - 18 * S * math.sin(math.pi * rock) + 10 * S * rock)
            r = 3.5 * S
            self._blit(img, ("goblin_fx_rock", S), (2 * r + 4, 2 * r + 4), (r + 2, r + 2),
                       lambda d: d.polygon([(2, r + 2), (r, 2), (2 * r + 2, r), (2 * r, 2 * r + 2), (r - 1, 2 * r + 2)],
                                           fill=(128, 118, 104, 255), outline=outline),
                       at, 300.0 * rock, 1.0, "rock")
        elif rock >= 0.999:
            pass
        if fx.get("rock", 0.0) > 0.0 and fx.get("rock", 0.0) < 0.05:
            # Still in the fist.
            pass
        mound = fx.get("mound", 0.0)
        if mound > 0.02:
            w, h = 30 * S, 12 * S
            self._blit(img, ("goblin_fx_mound", S), (2 * w + 4, h + 4 * S + 4), (w + 2, h * 0.5 + 2),
                       lambda d: (d.pieslice((2, 2, 2 * w + 2, 2 * h + 2), 180, 360, fill=(110, 82, 56, 255), outline=outline),
                                  d.rectangle((2, h + 2, 2 * w + 2, h + 4 * S + 2), fill=(110, 82, 56, 255))),
                       (body[0], ground - h * 0.5 + 2 * S), 0.0, mound, "mound")

    def _dust(self, img, at: Point, S: float, opacity: float, name: str) -> None:
        r = 5 * S

        def paint(d, r=r):
            for dx, dy, k in ((-3, 1, 0.8), (0, -1, 1.0), (3, 1, 0.8)):
                rr = r * k
                cx, cy = 2 * r + dx * S, r + dy * S
                d.ellipse((cx - rr, cy - rr * 0.7, cx + rr, cy + rr * 0.7), fill=(176, 150, 108, 200))

        self._blit(img, ("goblin_fx_dust", S), (4 * r, 2 * r), (2 * r, r), paint, at, 0.0, opacity, name)

    def _small_star(self, img, at: Point, S: float, pal, opacity: float, name: str) -> None:
        r = 3.5 * S

        def paint(d, r=r):
            pts = []
            for k in range(10):
                ang = math.radians(k * 36 - 90)
                rr = r if k % 2 == 0 else r * 0.45
                pts.append((r + 2 + math.cos(ang) * rr, r + 2 + math.sin(ang) * rr))
            d.polygon(pts, fill=(255, 214, 92, 255), outline=pal["outline"])

        self._blit(img, ("goblin_fx_star", S), (2 * r + 4, 2 * r + 4), (r + 2, r + 2), paint, at, 0.0, opacity, name)

    # --- hit volumes ----------------------------------------------------------------------

    def _strike_rows(self):
        return tuple(row for row in GOBLIN_ROWS if row[0] in MOVES.MOVES)

    def _strike_frame_active(self, name, i, p):
        if name in DEFENSE.PASSIVE:
            return False
        contact = SMASH_CONTACT.get(name) or AERIAL_CONTACT.get(name)
        if contact is not None:
            first, end = contact
            return first <= i < end
        if name in COUNTER_ATTACKS:
            _, _, first, end = COUNTER_ATTACKS[name]
            return first <= i < end
        if name in MOVEMENT_ATTACKS:
            _, _, first, end = MOVEMENT_ATTACKS[name]
            return first <= i < end
        windows = getattr(self,'_contact_windows',{}).get(name,())
        if len(windows)==1:
            n = self.animations()[name]['frames']
            start,end = next(iter(windows))
            # Markers describe the playback interval, not key interpolation.
            return round(start*n) <= i < round(end*n)
        return p.fx.get("trail", 0.0) >= 0.5 or p.fx.get("spark", 0.0) >= 0.75

    def attack_hitboxes(self, size: Tuple[int, int]) -> Dict[str, Dict[str, object]]:
        """Each strike row's volume, measured from where the weapon (or boot,
        or teeth) actually is on its active frames, in source-canvas pixels.
        The first active frame starts at contact. Later contiguous active
        frames include their intervening sweep. Do not damage with the
        weapon during anticipation or bridge gaps between active windows."""
        spec = getattr(self, "_last_spec", None)
        if spec is None:
            return {}
        S = size[0] / (128.0 * LOOK.LOOKS[spec.look]["canvas"])
        out: Dict[str, Dict[str, object]] = {}

        def footprint(points):
            poly = _hull(points)
            if len(poly) < 3:
                return {}
            xs, ys = [q[0] for q in poly], [q[1] for q in poly]
            x0, y0 = int(math.floor(min(xs))), int(math.floor(min(ys)))
            x1, y1 = int(math.ceil(max(xs))), int(math.ceil(max(ys)))
            return {"bbox": (x0, y0, x1 - x0, y1 - y0),
                    "poly": [(round(x, 2), round(y, 2)) for x, y in poly]}

        for name, frames, _ms in self._strike_rows():
            # The tackle uses an explicit body volume in its move contract.
            # Do not replace its grab volume with a blade polygon.
            if name in ('headlong_charge', 'air_land') or name in MOVES.GOBLIN_LOOPS:
                continue
            dt = 1.0 / max(1, frames - 1)
            active: List[int] = []
            points: List[Point] = []
            frame_shapes = [{} for _ in range(frames)] if name in {
                "tilt_forward", "attack_up", "air_forward", "dash_attack", "scrap_flail",
                "club_sweep", "forearm_check", "gavel_rap",
                *SMASH_CONTACT, *AERIAL_CONTACT,
            } else None
            weapon = (name not in self.KICKS | self.BITES | self.PUNCHES and name != "shoulder_check" and
                      LOOK.weapon_contact_outline(LOOK.LOOKS[spec.look], spec.held_item.lower()) is not None)
            r = (1.15 * LOOK.LOOKS[spec.look]["k"] if weapon else 3.) * S
            for i in range(frames):
                t = MOVES.clip_time(name, i, frames)
                p = self.pose_at(name, t)
                if not self._strike_frame_active(name, i, p):
                    continue
                span = 1.0 if active and active[-1] == i - 1 else 0.0
                if name == "smash_down" and i == 5:
                    # The rear cut starts at the blade after it changes sides.
                    span = 0.0
                active.append(i)
                frame_points: List[Point] = []
                for k in range(4):
                    q = self.pose_at(name, max(0.0, t - dt * span * k / 3.0))
                    # Each point a small square: a thrust that moves straight
                    # along its own line still has a volume.
                    for x, y in self._strike_points(spec, name, q, S):
                        frame_points += [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
                if frame_shapes is None:
                    points.extend(frame_points)
                else:
                    shape = footprint(frame_points)
                    if shape:
                        shape["bbox"] = dict(zip(("x", "y", "w", "h"), shape["bbox"]))
                    frame_shapes[i] = shape
            if active:
                shape = footprint(points) if frame_shapes is None else {"frames": frame_shapes}
                if shape:
                    out[name] = {"active_frames": active, **shape}
        return out

    # --- the frame --------------------------------------------------------------------------

    def _render_highres(self, spec: GoblinSpec, animation: str, frame_index: int, frame_count: int, size: Tuple[int, int], background: Optional[Color], scale: int, p: GoblinPose, *, other_side: bool = False, anatomical_tracks: bool = False) -> Image.Image:
        if spec.held_item.lower() == "none":
            p = replace(p, wpn=0.0, grip=0.0)
        W, H = size[0] * scale, size[1] * scale
        bg = (0, 0, 0, 0) if background is None else background
        img = Image.new("RGBA", (W, H), bg)
        # Scale the 128-base character to the requested frame width so a
        # render_scale>1 canvas draws the SAME character with more native
        # pixels (matches the toon generator's S=(W/128)*ss). A look on a
        # bigger canvas (``_goblin_look``) has that much more frame.
        S = float(scale) * (size[0] / (128.0 * LOOK.LOOKS[spec.look]["canvas"]))
        painter = LOOK.Painter(spec.look, eye_inset=spec.eye_inset,
                               eye_socket_darkness=spec.eye_socket_darkness)
        pal = self._fx_palette(painter.pal)
        lay = self._layout(spec, p, S, other_side=other_side)
        ground_y, Sk = lay["ground"], lay["Sk"]
        root_x = lay["root"][0]
        # No baked ground drop shadow; the scene renderer owns contact shadows.

        # The teleport glyphs as one effect piece a frame (not one draw a stroke).
        if animation in {"blink_out", "blink_in"}:
            fx = self._draw_blink_out_fx if animation == "blink_out" else self._draw_blink_in_fx
            part = shape_rig.piece(
                ("goblin_blink_fx", animation, frame_index, frame_count, round(root_x, 3), round(ground_y, 3), spec.look, img.size),
                img.size,
                (0.0, 0.0),
                lambda dd: fx(dd._img, root_x, ground_y, S, frame_index, frame_count, pal),
            )
            shape_rig.place(img, part, (0.0, 0.0), 0.0, "blink_fx")

        speed = p.fx.get("speed", 0.0)
        if speed > 0.02:
            # Speed lines: each one piece (its length) slid to its height,
            # streaming off behind the body.
            body = lay["body"]
            vertical = animation in self.VERTICAL
            for i in range(4):
                y = body[1] + (-12 + i * 8 + math.sin(frame_index + i) * 2) * S
                span, lpad = (26 - i * 3) * S, 3 * S
                line = shape_rig.piece(
                    ("goblin_speed_line", i, round(S, 4)),
                    (span + 2 * lpad, 2 * lpad + 2 * S),
                    (lpad, lpad + 2 * S),
                    lambda dd, span=span, lpad=lpad: dd.line([(lpad, lpad + 2 * S), (lpad + span, lpad)], fill=(150, 212, 105, 90), width=max(1, int(1.5 * S))),
                )
                if vertical:
                    # Streaming off whichever way the goblin is not going.
                    down = 1.0 if animation in self.DESCENDING else -1.0
                    at = (body[0] + (-12 + i * 8) * S, body[1] - down * (46 - i * 2) * S)
                    rigdoc.blit_rotated(img, line[0], line[1], at, 90.0 * down, min(1.0, speed), part_name=f"speed_line{i}")
                else:
                    rigdoc.blit_rotated(img, line[0], line[1], (body[0] - (46 - i * 2) * S, y), 0.0, min(1.0, speed),
                                        part_name=f"speed_line{i}")

        character_img = img if animation not in {"blink_out", "blink_in"} else rigdoc.raster_input_canvas((W, H))
        self._fx_behind(character_img, spec, animation, frame_index, frame_count, p, lay, S, pal)

        self._draw_goblin(character_img, spec, painter, p, lay, anatomical_tracks=anatomical_tracks)
        self._fx_front(character_img, spec, animation, frame_index, frame_count, p, lay, S, pal)

        if animation in {"blink_out", "blink_in"}:
            self._composite_teleport_actor(img, character_img, animation, frame_index, frame_count, S)
        return img

    @staticmethod
    def _fx_palette(look_pal: Dict[str, Color]) -> Dict[str, Color]:
        """The colours the effects draw in, from the look."""
        return {"outline": look_pal["ink"], "eye": look_pal["eye"], "eye_glow": look_pal["eye_glow"],
                "skin": look_pal["skin"], "skin_shadow": look_pal["skin_sh"], "cloth": look_pal["cloth"]}

    def _draw_goblin(self, img: Image.Image, spec: GoblinSpec, painter: "LOOK.Painter", p: GoblinPose, lay: Dict[str, object], *, anatomical_tracks: bool = False) -> None:
        """Place the anatomical layers of the laid-out skeleton in depth order."""
        Sk, ground_y = lay["Sk"], lay["ground"]
        look, pal, limb = painter.L, painter.pal, painter.L["limb"]
        yaw, head_yaw = lay["yaw"], lay["head_yaw"]
        turn_yaw = DIR.head_yaw(p.yaw) if p.turn_pose else 0.

        groups = []

        def group(items) -> None:
            groups.append(list(items))

        def paint(items) -> None:
            # Every ink before any fill: the segments read as one limb.
            for part, at, deg, name in items:
                shape_rig.place(img, part[0] if isinstance(part[0], tuple) else part, at, deg, name + ("_ink" if isinstance(part[0], tuple) else ""))
            for part, at, deg, name in items:
                if isinstance(part[0], tuple):
                    shape_rig.place(img, part[1], at, deg, name)

        def tones(near: bool):
            return DIR.limb_tones(pal,near,turn_yaw)

        weapon_side = lay['weapon_side']
        support_side = lay['support_side']

        def limb_side(side: str) -> str:
            if not anatomical_tracks:
                return side
            return "right" if side == weapon_side else "left"

        def limb_items(a, b, c, l1, l2, radii, fill, shade, name, wraps=False, sleeve=None, root_join_radius=0.):
            r0, r1, r2 = (r * limb for r in radii)
            arm = name.endswith('_arm')
            upper_kind, lower_kind = ('upper_arm','forearm') if arm else ('thigh','shin')
            upper = painter.segment(Sk, l1, r0, r1, fill, shade, kind=upper_kind, root_join_radius=root_join_radius) if sleeve is None else painter.segment(Sk, l1, r0 + 0.6, r1 + 0.9, *sleeve)
            return [
                (upper, a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), name + "_upper"),
                (painter.segment(Sk, l2, r1, r2, fill, shade, wraps, kind=lower_kind), b, math.degrees(math.atan2(c[1] - b[1], c[0] - b[0])), name + "_lower"),
            ]

        def leg(side: str) -> None:
            hip, knee, ankle, planted = lay[f"{side}_leg"]
            near = side == "near"
            anatomical_side = limb_side(side)
            items = limb_items(hip, knee, ankle, spec.leg_upper, spec.leg_lower, (2.7, 1.9, 1.6), *tones(near), f"{anatomical_side}_leg")
            # A planted foot lies flat on the ground; one in the air follows its shin.
            tilt = self._foot_tilt(spec, p, lay, side)
            at = (ankle[0], min(ankle[1], ground_y - 3.6 * Sk)) if planted or self._on_floor(p) else ankle
            foot = DIR.foot(painter,Sk,near,turn_yaw) if turn_yaw else painter.foot(Sk,near)
            items.append((foot, at, tilt, f"{anatomical_side}_foot"))
            group(items)

        item = spec.held_item.lower()
        supporting = (item in self.WEAPON_HAND_SPACING or item == "bow") and p.wpn > .5 and p.grip > .01
        other_side = lay["other_side"]
        # A bow's draw arm comes across the front of the chest.
        behind_chest = supporting and item != "bow"
        cross = (p.fz >= .5 and (not other_side or support_side == "far")) or supporting

        chest = lay['chest']

        def arm_items(side: str):
            shoulder, elbow, hand = lay[f"{side}_arm"]
            near = side == "near"
            sleeve = None
            if look["sleeve"]:
                cloth, cloth_sh = pal[look["sleeve"]], pal[look["sleeve"] + "_sh"]
                sleeve = (LOOK.blend(cloth,cloth_sh,0. if near else (1.-turn_yaw)**2),cloth_sh)
            # Blend a bare shoulder only inside the chest fill. Quantize
            # the conservative radius down (not the yaw) so the reusable
            # arm art needs just a handful of seam variants.
            join = 0.
            if near and look['outfit'] not in ('tunic','host','bard'):
                clearance = DIR.shoulder_clearance(chest,side)
                whole = 2.3*limb+LOOK.OW+1.
                # When the round end of the arm is inside the chest, all of
                # its contour is over the chest or over the chest's own
                # contour, and all of it can go.
                safe = whole if clearance >= 2.3*limb else max(0.,clearance-.4)
                join = math.floor(4*min(safe,whole))/4
            anatomical_side = limb_side(side)
            segments = limb_items(shoulder, elbow, hand, spec.arm_upper, spec.arm_lower,
                                  (2.3, 1.7, 1.5), *tones(near), f"{anatomical_side}_arm",
                                  wraps="wraps" in look["gear"], sleeve=sleeve,
                                  root_join_radius=join)
            turn = lay["wa"] if ((side==weapon_side and p.wpn > .5) or (side==support_side and supporting)) else segments[-1][2]
            grips = supporting and item != "bow" and not turn_yaw
            piece = (painter.grip_hand(Sk, near) if grips else
                     DIR.hand(painter,Sk,near,turn_yaw) if turn_yaw or other_side else painter.hand(Sk,near))
            fist = (piece, hand, turn, f"{anatomical_side}_hand")
            return segments, fist

        far, far_hand = arm_items("far")
        near, near_hand = arm_items("near")
        leg("far")
        # Profile/quarter: the far shoulder is occluded by the chest.
        # Front: both shoulders and arms are on the visible plane.
        front = yaw == 1.
        weapon_behind = weapon_side == 'far' and not front and not cross
        def weapon():
            if p.wpn > .5:
                grip = lay["grip_at"]
                if item == "bow" and p.arrow_nocked:
                    draw_hand = lay[support_side + "_arm"][2]
                    nock = _rot(((draw_hand[0] - grip[0]) / Sk,
                                 (draw_hand[1] - grip[1]) / Sk), -lay["wa"])
                    part = painter.bow(Sk, nock, True)
                else:
                    part = painter.weapon(Sk, item)
                group([(part, grip, lay["wa"], "weapon")])
        def pauldron(side):
            if 'pauldron' in look['gear'] and side == weapon_side:
                group([(painter.pauldron(Sk),lay[side+'_arm'][0],lay['torso_angle'],'pauldron')])
        if not front:
            # A chest seen from the side hides the far arm. The forearm
            # appears again only past the chest's outline.
            group(far if behind_chest or not cross else far[:1])
            pauldron('far')
            if not cross:
                if weapon_behind:weapon()
                group([far_hand])
        body, head = lay["body"], lay["head"]
        head_turn = p.head + p.spin
        opposite_head = other_side or (anatomical_tracks and p.turn_mirror)
        far_ear = (DIR.ear(painter, Sk, head_yaw, True, opposite=opposite_head) if head_yaw
                   else painter.far_ear(Sk, opposite=opposite_head))
        group([(far_ear, head, head_turn, "far_ear")])
        if head_yaw:
            group([(DIR.ear(painter, Sk, head_yaw, False, opposite=opposite_head), head, head_turn, "near_ear")])
        base = lay["neck_base"]
        top = add(head, _rot((-4.0 * (1.-head_yaw) * Sk, 7.0 * Sk), head_turn))
        thick = min(limb, 1.3)
        neck = painter.segment(Sk, round(math.hypot(top[0] - base[0], top[1] - base[1]) / Sk, 1), 4.5 * thick, 3.8 * thick, pal["skin"], pal["skin_sh"])
        group([(neck, base, math.degrees(math.atan2(top[1] - base[1], top[0] - base[0])), "neck")])
        leg("near")
        torso = DIR.torso(painter, Sk, yaw, opposite=weapon_side == 'far', swapped_depth=other_side)
        group([(torso, body, lay["torso_angle"], "torso")])
        if front or cross:
            if front or not behind_chest:
                group(far if front else far[1:])
            if front:pauldron('far')
            if not supporting and weapon_side!='far':
                group([far_hand])
        squint = round(p.squint * 10.0) / 10.0
        mouth = round(min(1.0, max(0.0, p.mouth)) * 2.0) / 2.0
        face = (DIR.head(painter, Sk, head_yaw, p.blink, squint, p.dead, mouth, opposite=opposite_head) if head_yaw
                else painter.head(Sk, p.blink, squint, p.dead, mouth, opposite=opposite_head))
        group([(face, head, head_turn, "head")])
        # Keep the near arm's ink and fill layers together at its elbow.
        group(near)
        pauldron('near')
        if not weapon_behind:weapon()
        # A hand covers its own grip; both fists cover the rigid haft when
        # supporting. The far arm's depth is independent of weapon identity.
        if supporting or (weapon_side=='far' and not weapon_behind):
            group([far_hand])
        group([near_hand])

        # The bold silhouette is behind the whole figure.
        for items in groups:
            for part, at, deg, name in items:
                shape_rig.place(img, LOOK.edge(part, Sk), at, deg, name + "_edge")
        for items in groups:
            paint(items)

    @profile
    def render_animation_frame(
        self,
        spec: GoblinSpec,
        animation: str,
        frame_index: int,
        frame_count: int,
        size: Tuple[int, int] = (128, 128),
        background: Optional[Color] = None,
        supersample: int = 4,
        downsample: str = "lanczos",
        *,
        other_side: bool = False,
        turn_anchor_x: Optional[float] = None,
        anatomical_tracks: bool = False,
    ) -> Image.Image:
        turning = animation == "turnaround"
        paired_turn = turning and turn_anchor_x is not None
        if turning and other_side:
            frame_index = frame_count - 1 - frame_index
        if paired_turn:
            offset = round(2 * turn_anchor_x - size[0])
            home = self._idle_reference()
            opposite_profile = frame_index == 0
            if frame_index in (0, frame_count - 1):
                pose = GoblinPose.from_moves(home)
            else:
                phase = MOVES.clip_time(animation, frame_index, frame_count)
                scale = size[0] / (128.0 * LOOK.LOOKS[spec.look]["canvas"])
                figure_scale, (figure_x, _) = self._figure(spec, scale)
                axis = ((size[0] + offset) * .5 - figure_x) / figure_scale
                pose = GoblinPose.from_moves(MOVES.paired_turnaround(phase, home, axis))
        else:
            pose = self.pose_for_animation(animation, frame_index, frame_count)
            opposite_profile = other_side and not turning
        high = self._render_highres(spec, animation, frame_index, frame_count, size, background,
                                    max(1, int(supersample)), pose, other_side=opposite_profile,
                                    anatomical_tracks=anatomical_tracks)
        resample = RESAMPLING.NEAREST if downsample == "nearest" else RESAMPLING.LANCZOS
        frame = rigdoc.downsampled_canvas(high, size, resample)
        reflected = opposite_profile or (turning and pose.turn_mirror)
        if reflected:
            frame = rigdoc.mirrored_canvas(frame)
        if not turning or other_side == reflected:
            return frame

        # Put all views of the turn at the feet of the destination idle.
        if not paired_turn:
            scale = size[0] / (128.0 * LOOK.LOOKS[spec.look]["canvas"])
            feet_x = self._figure(spec, scale)[1][0]
            offset = round(2 * feet_x - size[0])
        canvas = Image.new("RGBA", size, (0, 0, 0, 0) if background is None else background)
        rigdoc.composite_canvas(canvas, frame, ((-offset if other_side else offset), 0))
        return canvas

    @profile
    def render_frame(
        self,
        spec: GoblinSpec,
        animation: str,
        frame_index: int,
        size: Tuple[int, int],
        job: CharacterJob,
        *,
        other_side: bool = False,
        turn_anchor_x: Optional[float] = None,
        anatomical_tracks: bool = False,
    ) -> Image.Image:
        anim = self.animations()[animation]
        if animation == "turnaround" and self.publishes_alternate_facing and turn_anchor_x is None:
            _, turn_anchor_x = self._turn_reference(spec, job, size)
        return self.render_animation_frame(
            spec,
            animation,
            frame_index % anim["frames"],
            anim["frames"],
            size,
            background=parse_background(job.render.background),
            supersample=job.render.supersample,
            downsample=job.render.downsample,
            other_side=other_side,
            turn_anchor_x=turn_anchor_x,
            anatomical_tracks=anatomical_tracks,
        )

    def render_alternate_frame(self, spec, animation, frame_index, size, job) -> Image.Image:
        anchor = None
        if animation == "turnaround":
            _, anchor = self._turn_reference(spec, job, size)
        return self.render_frame(spec, animation, frame_index, size, job, other_side=True,
                                 turn_anchor_x=anchor, anatomical_tracks=True)

    def _turn_reference(self, spec, job, size):
        idle = self.render_frame(spec, "idle", 0, size, job)
        return idle, measure_body_metrics(idle)["feet_pixel"]["x"]

    def sheet_frames(self, spec, job, size, publication):
        if not publication.mirror_of:
            return super().sheet_frames(spec, job, size, publication)

        reference, anchor = None, None
        if "turnaround" in publication.animations:
            reference, anchor = self._turn_reference(spec, job, size)

        def render_paired(animation, index):
            if animation not in publication.animations:
                raise KeyError(animation)
            original = publication.mirror_of.get(animation, animation)
            return self.render_frame(spec, original, index, size, job,
                                     other_side=animation != original, turn_anchor_x=anchor, anatomical_tracks=True)

        return render_paired, reference

    def render_portraits(self, spec: GoblinSpec, job: CharacterJob, *, target: str, out_dir: str):
        visual = dict(job.visual or {})
        portrait = visual.get("portrait")
        has_portrait_guide = isinstance(portrait, dict) and "face_guide" in portrait
        if not has_portrait_guide and "face_guide" not in visual:
            animation, frame = self.canonical_pose()
            pose = self.pose_for_animation(animation, frame, self.animations()[animation]["frames"])
            width = job.render.frame_width
            scale = width / (128.0 * LOOK.LOOKS[spec.look]["canvas"])
            layout = self._layout(spec, pose, scale)
            figure_scale = layout["Sk"]
            # Use the skull position in this look's native canvas.
            visual["face_guide"] = {
                "center": layout["head"],
                "size": (spec.head_w * figure_scale, spec.head_h * figure_scale),
            }
            job = replace(job, visual=visual)
        return super().render_portraits(spec, job, target=target, out_dir=out_dir)


class GoblinEnemyGenerator(SideGoblinGenerator):
    """Use the goblin rig with dedicated ground-combat timing and poses."""

    def __init__(self, heavy=False, spear=False, variant=None):
        from . import _goblin_enemy_motion as enemy
        self.heavy = heavy
        self.spear = spear
        if variant is not None:
            self.name = self.target = f"goblin_{variant}_enemy"
        else:
            self.name = self.target = "goblin_spear_enemy" if spear else "goblin_heavy_enemy" if heavy else "goblin_enemy"
        self._attack = enemy.attack_pose(heavy, spear)
        self._secondary_attacks = {}
        if spear:
            self._secondary_attacks["spear_butt"] = enemy.spear_butt_pose()
        if variant == "bruiser":
            self._secondary_attacks["club_sweep"] = enemy.club_sweep_pose()
            self._secondary_attacks["forearm_check"] = enemy.forearm_check_pose()
        elif variant == "fretjaw":
            self._secondary_attacks["gavel_rap"] = enemy.gavel_rap_pose()
        elif heavy:
            self._secondary_attacks["shoulder_check"] = enemy.shoulder_check_pose()
        self._locomotion = enemy.transitions(heavy, spear)
        self._reactions = enemy.reactions(heavy, spear)
        self._defense = {name: DEFENSE.clip(MOVES, name, heavy=heavy, spear=spear)
                         for name in (*DEFENSE.EXISTING, *DEFENSE.CANDIDATES)}
        from . import _goblin_movement_attacks as movement_combat
        home = enemy.idle(0., heavy, spear)
        names = ('jumping_overhead', 'landing_strike') if heavy else ('aerial_thrust',) if spear else tuple(MOVEMENT_ATTACKS)
        self._movement_attacks = {name: movement_combat.candidate(MOVES, name, heavy=heavy, spear=spear, home=home)
                                  for name in names}
        self.ANIMATIONS = {**{name: row for name, row in SideGoblinGenerator.ANIMATIONS.items()
                                if name not in MOVEMENT_ATTACKS or name in names},
                           "walk": {"frames": 8, "duration_ms": 80 if heavy else 50},
                           "run": {"frames": 8, "duration_ms": 65 if heavy else 32},
                           "notice": {"frames": 6, "duration_ms": 60},
                           "attack_side": {"frames": sum(enemy.attack_frames(heavy, spear)), "duration_ms": 40}}
        for name in self._secondary_attacks:
            frames, ms, _, _ = enemy.SECONDARY_CLOCKS[name]
            self.ANIMATIONS[name] = {"frames": frames, "duration_ms": ms}

    def pose_at(self, animation, t):
        from . import _goblin_enemy_motion as enemy
        if animation == "turnaround":
            return GoblinPose.from_moves(MOVES.turnaround(t, self._idle_reference()))
        if animation == "attack_side":
            return GoblinPose.from_moves(self._attack(t))
        if animation in self._secondary_attacks:
            return GoblinPose.from_moves(self._secondary_attacks[animation](t))
        if animation in self._movement_attacks:
            return GoblinPose.from_moves(self._movement_attacks[animation](t))
        if animation in ("walk", "run", "dash"):
            return GoblinPose.from_moves(enemy.gait(t, self.heavy, animation, self.spear))
        if animation in self._locomotion:
            return GoblinPose.from_moves(self._locomotion[animation](t))
        if animation == "fall":
            return GoblinPose.from_moves(MOVES.falling(t,heavy=self.heavy,spear=self.spear))
        if animation in self._defense:
            return GoblinPose.from_moves(self._defense[animation](t))
        if animation in self._reactions:
            return GoblinPose.from_moves(self._reactions[animation](t))
        if animation == "idle":
            return GoblinPose.from_moves(enemy.idle(t, self.heavy, self.spear))
        if animation == "notice":
            return GoblinPose.from_moves(enemy.notice(t, self.heavy, self.spear))
        return super().pose_at(animation, t)

    def _idle_reference(self) -> MOVES.Pose:
        from . import _goblin_enemy_motion as enemy
        return enemy.idle(0., self.heavy, self.spear)

    def _strike_rows(self):
        rows = tuple(row for row in super()._strike_rows() if row[0] in self.ANIMATIONS)
        attacks = ("attack_side", *self._secondary_attacks)
        return (*rows, *((name, self.ANIMATIONS[name]["frames"],
                         self.ANIMATIONS[name]["duration_ms"]) for name in attacks))

    def _strike_frame_active(self, name, i, p):
        from . import _goblin_enemy_motion as enemy
        if name == "attack_side":
            startup, active, _ = enemy.attack_frames(self.heavy, self.spear)
            return startup <= i < startup+active
        if name in self._secondary_attacks:
            _, _, first, end = enemy.SECONDARY_CLOCKS[name]
            return first <= i < end
        return super()._strike_frame_active(name, i, p)
