"""The motion library: every row the cast performs, for any generated body.

Each clip is a few 3D key poses (``pose3d.Pose``) with their timing, built
from the body's own lengths, so a tall slim person and a short heavy one
both reach their own hands to the same places. ``library_clips`` solves every
clip in a view into that view's rig channels, a key per frame, so the five
views perform the same motion.

Rows: the union of the hand-made cast's rows and the rows the game asks for
(``fighter_motion_vocabulary.yaml``, the runtime's ``CharacterAnim`` and state
chains, the moveset fallbacks), plus social rows. :data:`PUBLISH_VIEW` says
which view the sprite sheet draws each row from (fights from the side, a
ladder from behind, a chat at three-quarters); ``turnaround`` and
``turn_away`` pass through the back views.

Posing rules followed throughout: a strike has anticipation (a wind-up the
other way), contact, follow-through past the target and a recovery; weight
shows in the hips (they drop into a landing, rise on a push-off); and the
trunk leans along the line of the action. No pose is a T-pose.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from .body import Figure
from .combat_turn import Turn, with_combat_turns
from .face import face_channels, face_channel_default, is_face_swap_channel
from .family import family_of
from .geometry import View
from .pose3d import ITEM_REST, Foot, Hand, Pose, RestFrame, ViewSolver, blend
from ..authoring.contact_cues import ContactCue
from ..authoring.surface_gait import sample_step

Vec = Tuple[float, float, float]


@dataclass
class Clip:
    name: str
    frames: int
    ms: int
    loop: bool
    keys: List[Tuple[float, Pose]]
    #: The view the sprite sheet draws this row from.
    view: str = "side"
    category: str = "misc"
    #: Optional body-yaw choreography, sampled from the existing drawn views.
    turn: Turn = ()
    #: Contact intent in move phase, independent of cosmetic effect strength.
    contacts: Tuple[ContactCue, ...] = ()
    #: Optional in-place drawing cycle, distinct from fixed-stage combat turns.
    #: A mirrored entry uses the opposite figure's art when available.
    facing_cycle: Tuple[Tuple[str, bool], ...] = ()


# ---- the vocabulary of poses -----------------------------------------------------------------


class Kit:
    """Pose builders in the body's own units: arm reach ``A``, leg length
    ``L``, height ``H``. Hands are offsets from the shoulder in the trunk
    frame (``fwd``, ``down``, ``out`` as parts of ``A``); feet are offsets
    from their rest place on the ground (or, ``body=True``, from the hip),
    as parts of ``L``."""

    def __init__(self, fig: Figure) -> None:
        self.fig = fig
        self.rest = RestFrame(fig)
        self.A = self.rest.ua["right"] + self.rest.fa["right"]
        self.L = self.rest.th["right"] + self.rest.sh["right"]
        self.H = fig.H
        #: How far the figure stands above the ground (on geta).
        self.lift = -fig.sole_y
        r = self.rest.rest_hand("right").at
        self.low_guard = family_of(fig.spec).low_guard
        self.rest_hand = (r[2] / self.A, r[1] / self.A, -r[0] / self.A)

    # hands and feet
    def hand(self, side: str, fwd: float, down: float, out: float = 0.15, *, pole: Vec = (0.25, 0.2, -1.0), wrist: float = 0.0,
             item: Optional[float] = None, item_out: float = 0.0, two_hand: float = 0.0) -> Hand:
        """``wrist``: the hand bent off its forearm's line, degrees (a held
        item runs across the fist, so it turns with it). ``item``: the angle
        above forward (degrees; 90 straight up, 180 back, -90 down) a held
        item points, which turns the wrist in its place; ``item_out`` tips it
        out to the side. ``two_hand``: the other hand closes on the item
        this many cm along it."""
        sgn = -1.0 if side == "right" else 1.0
        if self.low_guard and side == "left" and item is None and 0.0 < fwd <= .36 and -.16 <= down <= .30 and out <= .30:
            # The hand that guards while the other works.
            fwd, down = fwd + .10, max(down, self.low_guard)
        at = (sgn * out * self.A, down * self.A, fwd * self.A)
        p = (sgn * pole[0], pole[1], pole[2])
        it = None
        if item is not None:
            r = math.radians(item)
            it = (sgn * item_out, -math.sin(r), math.cos(r))
        return Hand(at, p, wrist, it, two_hand)

    def hand_on_waist(self, side: str, *, height: float = .065,
                      azimuth: float = 74., pole: Vec = (.88,.25,-.15),
                      wrist: float = -4., clearance: Optional[float] = None) -> Hand:
        """Place a relaxed palm against the clothed flank in body space.

        ``height`` is relative to the belt in torso lengths; ``azimuth`` is
        measured from the front toward the actor's side. Clearance is the
        palm-centre offset from the cloth in cm (default ~half the hand's
        thickness). Resolve the same fitted shell as the painter, then
        compensate for the palm's offset from the wrist along the solved
        forearm. This is an authored rest-contact approximation, not
        runtime IK against moving cloth or individually posed fingers.
        Unreachable targets return the best reachable wrist found by the
        bounded refinement rather than stretching the limb.
        """
        from .drawkit import make_ctx
        from .geometry import VIEWS, add3, sub3, norm3, scale3
        from .svgout import Canvas
        from .wear import waist_contact_surface
        from .pose3d import solve_reachable3

        if side not in ('left','right') or not 60. <= azimuth <= 110. or not -.12 <= height <= .12:
            raise ValueError('waist contact requires a side, flank azimuth and height near the belt')
        fig = self.fig
        if not hasattr(self,'_contact_ctx'):
            self._contact_ctx = make_ctx(fig,VIEWS[0],Canvas(1.,(0.,0.)))
        shell, y = waist_contact_surface(self._contact_ctx,fig.y_belt+height*fig.T)
        sign = -1. if side == 'right' else 1.
        root = fig.joints[f'{side}_shoulder']
        length = math.dist(fig.joints[f'{side}_wrist'],fig.joints[f'{side}_handtip'])
        clearance = .11*length if clearance is None else clearance
        if clearance < 0. or not math.isfinite(clearance):
            raise ValueError('waist contact clearance must be finite and nonnegative')
        contact = shell.point(sign*azimuth,y,clearance)
        bend = (sign*pole[0],pole[1],pole[2])
        palm_offset = .42*length
        target = contact
        # Solve the wrist whose palm centre lies on the requested contact.
        # Reuse the existing 3D chain solve; the point is view-independent.
        best = (math.inf,root)
        for _ in range(24):
            elbow, end = solve_reachable3(root,target,self.rest.ua[side],self.rest.fa[side],bend)
            palm = add3(end,scale3(norm3(sub3(end,elbow)),palm_offset))
            error = sub3(contact,palm)
            residual = math.hypot(*error)
            if residual < best[0]:
                best = (residual,end)
            if residual <= .025*fig.k:
                break
            target = add3(end,error)
        # The best reachable iterate also handles a target at the reach limit.
        return Hand(sub3(best[1],root),bend,wrist)

    def foot(self, side: str, fwd: float = 0.0, lift: float = 0.0, out: float = 0.0, toe: float = 0.0, *, pole: Vec = (0.0, 0.0, 1.0), roll: float = 0.0) -> Foot:
        sgn = -1.0 if side == "right" else 1.0
        return Foot((sgn * out * self.L, -lift * self.L, fwd * self.L), toe, (sgn * pole[0], pole[1], pole[2]), roll=roll)

    def bfoot(self, side: str, fwd: float, down: float, out: float = 0.05, toe: float = 0.0, *, pole: Vec = (0.0, 0.0, 1.0)) -> Foot:
        sgn = -1.0 if side == "right" else 1.0
        return Foot((sgn * out * self.L, down * self.L, fwd * self.L), toe, (sgn * pole[0], pole[1], pole[2]), True)

    def step(self, side: str, phase: float, half_stride: float, lift: float, *, stance: float = 0.5) -> Foot:
        """Move the sole back at constant speed while it supports the body."""
        fwd, height, pitch = sample_step(phase, 0.0, half_stride, lift,
                                         stance=stance, pitch_per_lift=110.)
        support = phase % 1.0 <= stance
        return self.foot(side, fwd, height, toe=pitch, roll=float(support))

    def relax(self, side: str) -> Hand:
        f, d, o = self.rest_hand
        return self.hand(side, f * 0.9, d * 0.95, o)

    # whole poses
    def pose(self, *, root=(0.0, 0.0, 0.0), spin=0.0, lean=0.0, side=0.0, head=(0.0, 0.0), rh=None, lh=None, rf=None, lf=None,
             face: str = "neutral", vis: str = "rest", blink: float = 0.0, ground: bool = False, **extra) -> Pose:
        """A pose. ``root`` is (forward, UP, out) in parts of ``H``.
        ``ground``: the body lies or sits on the ground, so a figure raised
        on geta is lowered by their height (its feet stand on nothing)."""
        hands = {"right": rh or self.relax("right"), "left": lh or self.relax("left")}
        feet = {}
        if rf is not None:
            feet["right"] = rf
        if lf is not None:
            feet["left"] = lf
        r = (root[2] * self.H, -root[1] * self.H, root[0] * self.H)
        if ground and self.lift:
            r = (r[0], r[1] + self.lift, r[2])
        return Pose(root=r, spin=spin, lean=lean, side=side, head=head, hands=hands, feet=feet,
                    face=face_channels(face, vis, blink=blink), extra=extra)

    def stand(self, **kw) -> Pose:
        return self.pose(**kw)

    def guard(self, **kw) -> Pose:
        """A ready stance: knees soft, weight forward, fists up."""
        base = dict(root=(0.0, -0.035, 0.0), lean=8.0, head=(-4.0, 0.0),
                    rh=self.hand("right", 0.45, 0.45, 0.08, pole=(0.4, 0.6, -0.4)),
                    lh=self.hand("left", 0.3, 0.5, 0.12, pole=(0.4, 0.6, -0.4)),
                    rf=self.foot("right", 0.12, 0.0, 0.03), lf=self.foot("left", -0.12, 0.0, 0.03), face="determined")
        base.update(kw)
        return self.pose(**base)

    def braced(self, *, front: float = 0.24, rear: float = -0.24,
               weight: float = 0.52, drop: float = 0.065, spread: float = 0.055,
               front_lift: float = 0.0, rear_lift: float = 0.0,
               front_toe: float = 0.0, rear_toe: float = 0.0, **kw) -> Pose:
        """A fighting pose on a staggered base, using the existing foot IK.

        ``front``/``rear`` and lifts are in leg lengths, ``drop`` is in body
        heights. ``weight`` places the pelvis between the two ankle targets
        (0 rear, 1 front); it is an authored weight-transfer cue, not a
        dynamic balance solver. Keep the ankle offsets unchanged between
        loaded and striking keys for a planted blow. To step, author a lift
        before moving the ankle. Braced feet author sole contact for
        fixed-stage turns; override a foot with ``foot(..., roll=0)`` to
        lift it into a step. The guard's hands can be replaced by any
        fighter, including a weapon grip. No joint math lives here.
        """
        root_z = (rear + (front - rear) * weight) * self.L / self.H
        base = dict(root=(root_z, -drop, 0.0), lean=8.0, head=(-6.0, 0.0),
                    rh=self.hand("right", 0.50, 0.20, 0.12, pole=(0.45, 0.75, -0.4)),
                    lh=self.hand("left", 0.25, 0.05, 0.15, pole=(0.45, 0.75, -0.4)),
                    rf=self.foot("right", front, front_lift, spread, toe=front_toe, roll=1.0),
                    lf=self.foot("left", rear, rear_lift, spread, toe=rear_toe, roll=1.0),
                    face="determined")
        base.update(kw)
        return self.pose(**base)

    def crouch(self, depth: float = 0.22, **kw) -> Pose:
        base = dict(root=(0.0, -depth, 0.0), lean=22.0 * depth / 0.22, head=(-14.0 * depth / 0.22, 0.0),
                    rh=self.hand("right", 0.5, 0.55, 0.15), lh=self.hand("left", 0.4, 0.6, 0.18),
                    rf=self.foot("right", 0.08, 0.0, 0.05), lf=self.foot("left", -0.08, 0.0, 0.05, toe=-8))
        base.update(kw)
        return self.pose(**base)

    def air(self, **kw) -> Pose:
        """In the air: knees tucked a little, arms out for balance."""
        base = dict(lean=6.0, rh=self.hand("right", 0.35, 0.55, 0.35, pole=(0.6, 0.4, -0.5)),
                    lh=self.hand("left", -0.1, 0.6, 0.4, pole=(0.6, 0.4, -0.5)),
                    rf=self.bfoot("right", 0.25, 0.75), lf=self.bfoot("left", -0.1, 0.85))
        base.update(kw)
        return self.pose(**base)

    def lying(self, *, face_up: bool = True, **kw) -> Pose:
        """Flat on the ground (on the back, or face down)."""
        s = -88.0 if face_up else 88.0
        base = dict(root=(-0.02 if face_up else 0.02, -0.4, 0.0), spin=s,
                    rh=self.hand("right", 0.05, 0.85, 0.35), lh=self.hand("left", -0.05, 0.85, 0.4),
                    rf=self.bfoot("right", 0.05, 0.98, 0.06), lf=self.bfoot("left", 0.0, 0.98, 0.1), ground=True)
        base.update(kw)
        return self.pose(**base)

    def sitting(self, **kw) -> Pose:
        base = dict(root=(-0.04, -0.21, 0.0), lean=4.0, rh=self.hand("right", 0.55, 0.62, 0.15), lh=self.hand("left", 0.5, 0.65, 0.2),
                    rf=self.foot("right", 0.42, 0.0, 0.02), lf=self.foot("left", 0.36, 0.0, 0.02))
        base.update(kw)
        return self.pose(**base)

    def hang(self, **kw) -> Pose:
        """Hanging by the hands from a ledge above and in front."""
        base = dict(root=(-0.03, -0.0, 0.0), lean=-4.0, head=(-12.0, 0.0),
                    rh=self.hand("right", 0.3, -0.85, 0.12, pole=(0.5, 0.0, -0.6)), lh=self.hand("left", 0.25, -0.88, 0.14, pole=(0.5, 0.0, -0.6)),
                    rf=self.bfoot("right", 0.12, 0.95), lf=self.bfoot("left", 0.02, 0.97), face="determined")
        base.update(kw)
        return self.pose(**base)


def _seq(name, frames, ms, loop, keys, view="side", cat="misc") -> Clip:
    return Clip(name, frames, ms, loop, keys, view, cat)


def strike_keys(
    start: Pose, wind: Pose, contact: Pose, follow: Pose, *,
    phases: Tuple[float, float, float] = (0.28, 0.45, 0.62),
    recoil: Optional[Tuple[float, Pose]] = None,
    end: Optional[Pose] = None,
) -> List[Tuple[float, Pose]]:
    """Set the load, contact, and follow-through poses of a strike.

    A recoil key can bring the limb back before the body returns to its stance.
    Phase values refer to pose time from 0 to 1.
    """
    load_at, contact_at, follow_at = phases
    keys = [(0.0, start), (load_at, wind), (contact_at, contact), (follow_at, follow)]
    if recoil is not None:
        keys.append(recoil)
    keys.append((1.0, start if end is None else end))
    return keys


def rising_palm(kit: Kit, name: str, start: Pose, *, airborne: bool,
                reach: float, phases: Tuple[float, float, float]) -> Clip:
    """Sweep the striking palm from chest height to above the head."""
    hand = kit.hand
    guard = hand("left", 0.18, -0.10, 0.25)
    load = dict(lean=12, rh=hand("right", 0.13, 0.45, 0.21), lh=guard)
    hit = dict(lean=-9, rh=hand("right", reach, -0.79, 0.10, wrist=-18),
               lh=guard, face="determined")
    follow = dict(lean=-13, rh=hand("right", 0.05, -0.87, 0.24, wrist=-8),
                  lh=hand("left", 0.24, 0.30, 0.22))
    if airborne:
        wind = kit.air(rf=kit.bfoot("right", 0.33, 0.38), lf=kit.bfoot("left", -0.16, 0.62), **load)
        contact = kit.air(rf=kit.bfoot("right", 0.11, 0.54), lf=kit.bfoot("left", -0.33, 0.78), **hit)
        finish = kit.air(rf=kit.bfoot("right", 0.08, 0.69), lf=kit.bfoot("left", -0.28, 0.76), **follow)
    else:
        feet = dict(front=0.25, rear=-0.29, front_toe=5, rear_toe=-10)
        wind = kit.braced(weight=0.34, drop=0.16, **feet, **load)
        contact = kit.braced(weight=0.66, drop=0.05, **feet, **hit)
        finish = kit.braced(weight=0.62, drop=0.07, **feet, **follow)
    frames = 9
    keys = strike_keys(start, wind, contact, finish, phases=phases)
    return Clip(name, frames, 39, False, _sampled_landmarks(frames, keys),
                category="aerial" if airborne else "attack")


def split_kick(kit: Kit, name: str, start: Pose, *, reach: float = 0.92, height: float = 0.20,
               phases: Tuple[float, float, float] = (0.16, 0.34, 0.62), frames: int = 10, ms: int = 40) -> Clip:
    """An aerial that threatens both sides at once.

    The knees tuck to the chest, then the front foot drives forward and the
    rear heel drives back on one line at hip height (``height`` leg lengths
    below the hip, ``reach`` leg lengths out). The arms open against the legs.
    The legs stay out through the lingering hit, then fold back to ``start``.
    """
    hand, foot = kit.hand, kit.bfoot
    tuck = kit.air(lean=11, head=(-6, 0), rh=hand("right", 0.22, 0.26, 0.20), lh=hand("left", 0.12, 0.30, 0.24),
                   rf=foot("right", 0.30, 0.36, toe=-10), lf=foot("left", 0.06, 0.40, toe=-6), face="determined")
    split = kit.air(lean=2, head=(-3, 0), rh=hand("right", 0.58, 0.10, 0.30, pole=(0.6, 0.2, -0.6)),
                    lh=hand("left", -0.52, 0.14, 0.30, pole=(0.6, 0.2, -0.6)),
                    rf=foot("right", reach, height, toe=-14), lf=foot("left", -reach * 0.94, height + 0.06, toe=24),
                    face="angry")
    hold = kit.air(lean=4, head=(-4, 0), rh=hand("right", 0.52, 0.16, 0.30), lh=hand("left", -0.46, 0.20, 0.30),
                   rf=foot("right", reach * 0.86, height + 0.05, toe=-10), lf=foot("left", -reach * 0.80, height + 0.10, toe=20),
                   face="determined")
    fold = kit.air(lean=8, rh=hand("right", 0.30, 0.20, 0.30), lh=hand("left", 0.0, 0.24, 0.32),
                   rf=foot("right", 0.36, 0.52), lf=foot("left", -0.20, 0.62))
    keys = strike_keys(start, tuck, split, hold, phases=phases, recoil=(0.80, fold))
    return Clip(name, frames, ms, False, _sampled_landmarks(frames, keys), category="aerial")


def _sampled_landmarks(frames: int, keys: Sequence[Tuple[float, Pose]]) -> List[Tuple[float, Pose]]:
    """Keep a short pose hold through the nearest published frame.

    Retain the authored times. An impact between two frame samples must
    still show its full reach in a stepped clip. Extend each interior key
    to its nearest sample only when that sample stays between its two
    neighbours; no hold crosses another authored landmark.
    """
    held = dict(keys)
    for index, (time, pose) in enumerate(keys[1:-1], 1):
        sample = math.floor(time * (frames - 1) + 0.5) / max(1, frames - 1)
        if keys[index - 1][0] < sample < keys[index + 1][0] and sample not in held:
            held[sample] = pose
    return sorted(held.items())


def _cycle(poses: Sequence[Pose]) -> List[Tuple[float, Pose]]:
    """Evenly spaced keys of a loop that ends where it began."""
    n = len(poses)
    return [(i / n, p) for i, p in enumerate(poses)] + [(1.0, poses[0])]


def _even(poses: Sequence[Pose]) -> List[Tuple[float, Pose]]:
    n = len(poses)
    return [(i / max(1, n - 1), p) for i, p in enumerate(poses)]


#: How much of the drop at the end of a step the bend of a resting knee takes (H).
LEG_GIVE = 0.020

# Each phase describes one leg's ankle from the hip, in leg lengths, and
# the *opposite* arm's wrist from the shoulder, in arm lengths. No duplicated
# IK or view-dependent silhouettes. Positive toe pitch points down.
@dataclass(frozen=True)
class StridePhase:
    ankle_fwd: float
    ankle_down: float
    toe: float
    opposite_hand_fwd: float
    opposite_hand_down: float
    clearance: float  # desired sole clearance, in body heights
    lean: float


# Touchdown, load, toe-off, flight, heel recovery, passing, knee drive,
# reach. The paired leg is four phases ahead. Root bob is shared by both
# legs; this makes successive left and right contacts equivalent.
_RUN = (
    StridePhase(.35, .90, -13, .53, .36, 0., 13),
    StridePhase(.02, .84, 0, .28, .50, 0., 15),
    StridePhase(-.34, .86, 32, .02, .65, 0., 17),
    StridePhase(-.39, .55, 46, -.24, .64, .075, 15),
    StridePhase(-.19, .47, 29, -.29, .61, 0., 13),
    StridePhase(.06, .49, 12, -.15, .64, 0., 15),
    StridePhase(.36, .61, -3, .13, .56, 0., 17),
    StridePhase(.43, .78, -15, .43, .40, .075, 15),
)

# A travelling run covers ground at a steady rate under the hip.
# Both feet leave the ground on samples 3 and 7. Keep the bend at
# touchdown so the shin can extend without a jump at the reach limit.
_ROAD_RUN = (
    StridePhase(.45, .84, -13, .53, .36, 0., 13),
    StridePhase(-.09, .82, 0, .28, .50, 0., 15),
    StridePhase(-.63, .71, 32, .02, .65, 0., 17),
    StridePhase(-.57, .48, 46, -.24, .64, .075, 15),
    StridePhase(-.28, .40, 29, -.29, .61, 0., 13),
    StridePhase(.08, .46, 12, -.15, .64, 0., 15),
    StridePhase(.50, .56, -3, .13, .56, 0., 17),
    StridePhase(.58, .71, -15, .43, .40, .075, 15),
)

_SPRINT = (
    StridePhase(.53, .82, -13, .59, .36, 0., 21),
    StridePhase(-.068, .80, 0, .30, .48, 0., 23),
    StridePhase(-.64, .68, 32, .02, .62, 0., 25),
    StridePhase(-.54, .45, 46, -.28, .64, .09, 23),
    StridePhase(-.265, .33, 29, -.32, .61, 0., 21),
    StridePhase(.075, .41, 12, -.19, .60, 0., 23),
    StridePhase(.53, .55, -3, .14, .53, 0., 25),
    StridePhase(.635, .695, -15, .51, .36, .09, 23),
)

# The dash is an accelerating sprint, not a faster playback of the jog.
# Longer stride, lower trunk, stronger arm pump and pronounced flight.
_DASH = (
    StridePhase(.40, .89, -9, .59, .36, 0., 26),
    StridePhase(-.04, .82, 3, .20, .50, 0., 29),
    StridePhase(-.48, .79, 39, -.23, .65, .045, 30),
    StridePhase(-.28, .45, 44, -.30, .62, 0., 26),
    StridePhase(.13, .49, 19, -.06, .60, 0., 29),
    StridePhase(.49, .68, -9, .52, .34, .045, 30),
)


def _stride_root_up(k: Kit, feet: Dict[str, Foot], clearance: float) -> float:
    """Align the lower pitched sole to the nominal support plane in 3D.

    Reuse the footwear construction used by the view solver's sole-roll
    constraint. This authors root height from contact geometry instead of
    tuning a different bob for every character. Row planting still removes
    residual projection/raster offsets; it must not plant flight frames.
    """
    from .wear import foot_points, shoe_size

    fig = k.fig
    bottoms = []
    for side, foot in feet.items():
        ankle = fig.joints[f"{side}_ankle"]
        hip = fig.joints[f"{side}_hip"]
        sole, _, _ = foot_points(fig, side, shoe_size(fig))
        a = math.radians(foot.toe)
        extent = max((q[1]-ankle[1])*math.cos(a) + (q[2]-ankle[2])*math.sin(a) for q in sole)
        bottoms.append(hip[1] + foot.at[1] + extent)
    return (max(bottoms)-fig.sole_y)/k.H + clearance


def stride_poses(k: Kit, phases: Sequence[StridePhase], *, stride_scale: float = 1.0) -> List[Pose]:
    """Counter-swing and support/flight on the existing humanoid solver.

    Ankles are root-relative here; the existing row-planting pass aligns
    the lowest support frame, preserving flight. No gameplay translation.
    """
    n = len(phases)
    if n < 4 or n % 2:
        raise ValueError("a bilateral stride needs an even number of phases")
    poses = []
    for i, a in enumerate(phases):
        b = phases[(i+n//2) % n]
        def foot(side, key):
            return k.bfoot(side, key.ankle_fwd * stride_scale, key.ankle_down, .045, toe=key.toe)
        def hand(side, key):
            # Keep the elbow on the posterior side of the reach throughout
            # the swing. A fixed world pole crosses the reach direction at
            # the back of the arc, so the solver can choose a reversed arm.
            f, d = key.opposite_hand_fwd, key.opposite_hand_down
            return k.hand(side, f, d, .13, pole=(.16, f, -d))
        feet = {"right": foot("right", a), "left": foot("left", b)}
        poses.append(k.pose(root=(0., _stride_root_up(k, feet, a.clearance), 0.), lean=a.lean,
                            head=(-.72*a.lean, 0.),
                            rf=feet["right"], lf=feet["left"],
                            rh=hand("right", b), lh=hand("left", a),
                            face="determined"))
    return poses


def running_poses(k: Kit, *, sprint: bool = False, stride_scale: float = 1.0) -> List[Pose]:
    return stride_poses(k, _DASH if sprint else _RUN, stride_scale=stride_scale)


# ---- the library -----------------------------------------------------------------------------


#: How a held item is held: each grip class poses the item clips its own
#: way (a sword is raised, a gun aimed, a staff planted, a shield held up,
#: a heavy thing carried in both hands).
GRIPS = ("blade", "two_handed", "gun", "staff", "shield", "tool", "carried", "level", "thrown")

#: Where a person at ease holds a thing of each grip class: the hand forward,
#: down and out (parts of the arm), and the pitch of the thing in degrees above
#: level. A blade hangs with its point to the floor in front. A thing to use
#: (``carried``) is at the belt, and a staff stands. A thing that must stay
#: ``level`` (a model on its board, an open book) is out in front of the belt.
ITEM_AT_EASE = {
    "blade": (0.16, 0.84, 0.22, -30.0),
    "two_handed": (0.16, 0.84, 0.22, -30.0),
    "tool": (0.16, 0.84, 0.22, -26.0),
    "gun": (0.14, 0.86, 0.20, -52.0),
    "thrown": (0.14, 0.86, 0.20, -30.0),
    "staff": (0.50, 0.52, 0.16, 88.0),
    "shield": (0.30, 0.50, 0.14, 88.0),
    "carried": (0.52, 0.60, 0.10, 46.0),
    "level": (0.50, 0.58, 0.12, 4.0),
}

#: Optional authored attacks. These are available to an explicit row selection,
#: not appended to either normal publication profile. A cut assumes blade-sized
#: art; the very long, end-gripped Batter keeps the ordinary item_swing rows.
WEAPON_VARIANT_GRIPS = {
    "item_cut_return": ("blade", "two_handed"),
    "item_thrust": ("blade", "two_handed", "staff"),
    "item_cut_heavy": ("blade", "two_handed"),
}


def _grip_poses(k: "Kit", grip: str) -> Dict[str, object]:
    """The item poses of one grip class: ``ready`` (item_hold), ``crouch``,
    the ``throw_*`` keys, ``swings`` (name -> wind, hit, follow), optional
    late ``brakes`` and the explicitly selectable weapon ``variants``."""
    R, Lf = "right", "left"
    brakes = {}
    variants = []
    two = 0.0
    if grip == "two_handed":
        two = 0.22 * k.A
    elif grip == "staff":
        two = 0.0

    def h(fwd, down, out=0.1, item=0.0, pole=(0.3, 0.6, -0.5), **kw):
        return k.hand(R, fwd, down, out, pole=pole, item=item, two_hand=two, **kw)

    def guard(**kw):
        return k.guard(face=kw.pop("face", "determined"), **kw)

    def weapon_pose(fwd, down, pitch, *, lean=8.0, weight=0.52, drop=0.07,
                    out=0.12, pole=(0.35, 0.65, -0.45), **kw):
        """A planted weapon pose; pitch is measured above the gameplay floor.

        Hand item directions live in the trunk frame. Add the trunk lean
        to keep the authored weapon pitch stable as the body loads a blow.
        The ordinary hand solver still applies its wrist and reach limits.
        """
        if k.low_guard and down < -0.20:
            # These arms do not go over a head this large, and its face must
            # stay clear. With the weight on the rear foot a high blow is
            # loaded: that is behind the shoulder. Else it is in front.
            fwd, down = (-0.50, 0.10) if weight < 0.45 else (max(fwd, 0.72), down)
        base = dict(front=0.29 if grip == "two_handed" else 0.26,
                    rear=-0.29 if grip == "two_handed" else -0.25,
                    weight=weight, drop=drop, lean=lean, head=(-0.65 * lean, 0.),
                    front_toe=4., rear_toe=-8.,
                    rh=k.hand(R, fwd, down, out, pole=pole, item=pitch + lean, two_hand=two),
                    lh=k.hand(Lf, 0.24, -0.05, 0.22, pole=(0.4, 0.65, -0.45)),
                    face="determined")
        base.update(kw)
        return k.braced(**base)

    if grip in ("blade", "two_handed"):
        # The ordinary Batter row carries the hand and chest through contact
        # before braking. Its shallow finish also serves very long end-gripped
        # props; deeper blade cuts are separate, explicitly selected rows below.
        heavy = grip == "two_handed"
        side_out = 0.02 if heavy else 0.12
        def blade(fwd, down, pitch, **kw):
            return weapon_pose(fwd, down, pitch, out=side_out, **kw)
        ready = blade(0.42, 0.43 if heavy else 0.33, 50. if heavy else 62., lean=6.)
        swings = {
            "item_swing": (
                blade(0.17 if heavy else 0.03, -0.42, 126., lean=-8., weight=0.34, drop=0.08, side=-4.),
                blade(0.79 if heavy else 0.84, 0.16, 2., lean=17., weight=0.70, drop=0.08, face="angry"),
                blade(0.84 if heavy else 0.90, 0.28, -16., lean=24., weight=0.82, drop=0.055,
                      rear_toe=-18., front_toe=2.)),
            "item_swing_up": (
                blade(0.28, 0.50, -18., lean=8., weight=0.43, drop=0.11),
                blade(0.40, -0.62, 88., lean=-4., weight=0.53, drop=0.035, head=(-18., 0.), face="angry"),
                blade(0.12, -0.68, 110., lean=-8., weight=0.50, drop=0.04, head=(-20., 0.))),
            "item_swing_down": (
                blade(0.18, -0.65, 104., lean=-5., weight=0.38, drop=0.035),
                blade(0.55, 0.55, -20., lean=23., weight=0.72, drop=0.055, face="angry"),
                blade(0.45, 0.50, -16., lean=18., weight=0.62, drop=0.065)),
            "item_swing_back": (
                blade(0.55, 0.12, 30., lean=9., weight=0.62, drop=0.075),
                blade(-0.64, 0.18, 168., lean=-10., weight=0.30, drop=0.08,
                      pole=(0.55, 0.3, -0.7), head=(4., 0.), face="angry"),
                blade(-0.40, 0.30, 153., lean=-5., weight=0.36, drop=0.08)),
        }
        brakes["item_swing"] = blade(0.65 if heavy else 0.70, 0.38, -14.,
                                     lean=20., weight=0.74, drop=0.07, rear_toe=-10.)
        crouch = blade(0.48, 0.35, 48. if heavy else 58., lean=16., drop=0.19)

        # Unlike the all-item Batter, these cuts are authored for blade art.
        # Stay on the hold's elbow branch throughout. A late pole reversal
        # cannot produce a deep cut: the solver correctly retains that branch,
        # and the requested item angle would just run into its wrist limit.
        return_wind = blade(0.78, 0.25, -20., lean=18., weight=0.68, drop=0.03)
        return_hit = blade(0.88, 0.03, 25., lean=16., weight=0.70, drop=0.055,
                           face="angry", rear_toe=-16.)
        return_through = blade(0.54, -0.52, 105., lean=-4., weight=0.47, drop=0.035,
                               head=(-18., 0.))
        return_brake = blade(0.18, -0.59, 140., lean=-10., weight=0.38, drop=0.045,
                             head=(-16., 0.))
        variants.append(_seq("item_cut_return", 12, 45, False,
                             [(0., ready), (0.18, return_wind), (0.38, return_hit),
                              (0.55, return_through), (0.70, return_brake), (1., ready)], cat="item"))

        heavy_wind = blade(0.12, -0.68, 122., lean=-11., weight=0.28, drop=0.045,
                           front_toe=10.)
        heavy_hit = blade(0.86, -0.02, 0., lean=18., weight=0.74, drop=0.035,
                          rear_toe=-20., face="angry")
        heavy_through = blade(0.95, 0.20, -34., lean=20., weight=0.86, drop=0.,
                              rear_toe=-22., front_toe=0.)
        heavy_brake = blade(0.86, 0.30, -30., lean=17., weight=0.76, drop=0.025,
                            rear_toe=-12.)
        heavy_recover = blade(0.46, 0.18, 24., lean=9., weight=0.55, drop=0.07)
        variants.append(_seq("item_cut_heavy", 12, 60, False,
                             [(0., ready), (0.25, heavy_wind), (0.43, heavy_hit),
                              (0.58, heavy_through), (0.73, heavy_brake),
                              (0.89, heavy_recover), (1., ready)], cat="item"))
    elif grip == "staff":
        # A centre-held polearm loads into a thrust and high/low strikes
        # instead of the blade's cut. Keep the existing one-hand contract,
        # including its release into a throw. Length belongs to the item;
        # check its actual art at publish.
        def staff(fwd, down, pitch, **kw):
            return weapon_pose(fwd, down, pitch, out=0.08, **kw)
        ready = staff(0.32, 0.50, 88., lean=5.)
        swings = {
            "item_swing": (
                staff(0.10, 0.43, 16., lean=0., weight=0.28, drop=0.08),
                staff(0.80, 0.25, 4., lean=16., weight=0.72, drop=0.075, face="angry"),
                staff(0.60, 0.32, 10., lean=11., weight=0.63, drop=0.075)),
            "item_swing_up": (
                staff(0.28, 0.50, 22., lean=12., weight=0.40, drop=0.12),
                staff(0.55, -0.25, 80., lean=-6., weight=0.55, drop=0.04, head=(-18., 0.), face="angry"),
                staff(0.40, -0.32, 98., lean=-8., weight=0.52, drop=0.045, head=(-20., 0.))),
            "item_swing_down": (
                staff(0.30, -0.37, 92., lean=-4., weight=0.38, drop=0.055),
                staff(0.66, 0.52, -42., lean=20., weight=0.70, drop=0.10, face="angry"),
                staff(0.50, 0.54, -38., lean=20., weight=0.64, drop=0.12)),
            "item_swing_back": (
                staff(0.50, 0.37, 16., lean=10., weight=0.60),
                staff(-0.50, 0.28, 170., lean=-8., weight=0.30, drop=0.08, head=(5., 0.), face="angry"),
                staff(-0.30, 0.35, 154., lean=-4., weight=0.40, drop=0.08)),
        }
        crouch = staff(0.38, 0.35, 70., lean=15., drop=0.19)
    elif grip == "tool":
        # A forward-weighted tool uses the whole body to load and brake.
        # Its downstroke keeps the hand high enough for a long axe head.
        def tool(fwd, down, pitch, **kw):
            return weapon_pose(fwd, down, pitch, out=0.16, **kw)
        ready = tool(0.34, 0.63, 28., lean=6., drop=0.06)
        swings = {
            "item_swing": (
                tool(0.12, -0.45, 118., lean=-9., weight=0.32, drop=0.08),
                tool(0.72, 0.26, -18., lean=22., weight=0.75, drop=0.11, face="angry"),
                tool(0.52, 0.40, -25., lean=21., weight=0.70, drop=0.12)),
            "item_swing_up": (
                tool(0.26, 0.58, -28., lean=16., weight=0.40, drop=0.13),
                tool(0.45, -0.48, 68., lean=-6., weight=0.55, drop=0.045, head=(-16., 0.), face="angry"),
                tool(0.22, -0.54, 92., lean=-8., weight=0.50, drop=0.05)),
            "item_swing_down": (
                tool(0.14, -0.63, 98., lean=-7., weight=0.36, drop=0.07),
                tool(0.62, 0.22, -42., lean=26., weight=0.74, drop=0.13, face="angry"),
                tool(0.48, 0.32, -36., lean=23., weight=0.70, drop=0.14)),
            "item_swing_back": (
                tool(0.50, 0.21, 30., lean=12., weight=0.60),
                tool(-0.56, 0.20, 160., lean=-14., weight=0.28, drop=0.085, head=(6., 0.), face="angry"),
                tool(-0.34, 0.37, 145., lean=-8., weight=0.36, drop=0.085)),
        }
        crouch = tool(0.46, 0.43, 24., lean=18., drop=0.20)
    elif grip == "gun":
        ready = guard(lean=4, head=(2, 0), rh=h(0.95, 0.08, 0.02, item=0.0, pole=(0.5, 0.6, -0.3)))
        swings = {
            "item_swing": (guard(lean=-6, rh=h(0.6, 0.3, 0.05, item=30.0)), guard(lean=10, rh=h(0.97, 0.05, 0.02, item=-2.0), face="angry"),
                           guard(lean=4, rh=h(0.85, -0.1, 0.02, item=18.0))),
            "item_swing_up": (guard(lean=0, rh=h(0.8, 0.1, 0.02, item=10.0)), k.pose(lean=-10, head=(-24, 0), rh=h(0.5, -0.8, 0.05, item=62.0), face="angry"),
                              k.pose(lean=-10, head=(-24, 0), rh=h(0.48, -0.82, 0.05, item=66.0))),
            "item_swing_down": (guard(lean=6, rh=h(0.8, 0.1, 0.02, item=0.0)), guard(lean=16, head=(16, 0), rh=h(0.75, 0.65, 0.02, item=-42.0), face="angry"),
                                guard(lean=16, head=(16, 0), rh=h(0.72, 0.68, 0.02, item=-46.0))),
            "item_swing_back": (guard(lean=0, rh=h(0.8, 0.1, 0.02, item=0.0)), guard(lean=-10, side=-6, rh=h(-0.6, 0.2, 0.4, item=178.0), face="angry"),
                                guard(lean=-10, rh=h(-0.6, 0.25, 0.4, item=176.0))),
        }
        crouch = k.crouch(0.2, rh=h(0.95, 0.15, 0.02, item=0.0, pole=(0.5, 0.6, -0.3)))
    elif grip == "shield":
        def shield(fwd, down, pitch=88., **kw):
            return weapon_pose(fwd, down, pitch, out=0.07, pole=(0.45, 0.65, -0.45), **kw)
        ready = shield(0.45, 0.22, lean=6.)
        swings = {
            "item_swing": (
                shield(0.24, 0.24, lean=-4., weight=0.35),
                shield(0.78, 0.14, 78., lean=17., weight=0.73, face="angry"),
                shield(0.58, 0.18, 84., lean=10., weight=0.60)),
            "item_swing_up": (
                shield(0.34, 0.40, 82., lean=10., weight=0.43, drop=0.10),
                shield(0.43, -0.45, 82., lean=-5., weight=0.55, drop=0.04, head=(-16., 0.), face="angry"),
                shield(0.36, -0.34, 92., lean=-3., weight=0.52, drop=0.045)),
            "item_swing_down": (
                shield(0.43, -0.22, 100., lean=-3., weight=0.40),
                shield(0.60, 0.61, 84., lean=22., weight=0.70, drop=0.15, face="angry"),
                shield(0.45, 0.48, 90., lean=16., weight=0.60, drop=0.12)),
            "item_swing_back": (
                shield(0.53, 0.12, 85., lean=8., weight=0.62),
                shield(-0.48, 0.15, 100., lean=-10., weight=0.30, side=-6., head=(6., 0.), face="angry"),
                shield(-0.28, 0.25, 96., lean=-6., weight=0.40)),
        }
        crouch = shield(0.46, 0.32, 88., lean=17., drop=0.20)
    else:  # carried, thrown
        lift = grip in ("carried", "level")
        ready = guard(lean=2, rh=h(0.4, 0.5 if lift else 0.62, 0.05 if lift else 0.15, item=0.0 if lift else 35.0),
                      lh=k.hand(Lf, 0.38, 0.52, 0.05) if lift else None)
        swings = {name: (guard(lean=-6, rh=h(-0.2, 0.3, 0.2, item=120.0)), guard(lean=16, rh=h(0.9, 0.2, 0.05, item=10.0), face="angry"),
                         guard(lean=14, rh=h(0.5, 0.75, 0.0, item=-50.0)))
                  for name in ("item_swing", "item_swing_up", "item_swing_down", "item_swing_back")}
        crouch = k.crouch(0.2, rh=h(0.45, 0.6, 0.08, item=10.0))
    if grip in WEAPON_VARIANT_GRIPS["item_thrust"]:
        def thrust(fwd, down, pitch=0., **kw):
            return weapon_pose(fwd, down, pitch, out=0.02 if grip == "two_handed" else 0.08, **kw)
        chamber = thrust(0.15, 0.10, lean=-5., weight=0.32, drop=0.075)
        contact = thrust(0.94, 0.08, lean=23., weight=0.83, drop=0.065,
                         rear_toe=-19., face="angry")
        through = thrust(0.96, 0.10, -2., lean=25., weight=0.86, drop=0.065, rear_toe=-22.)
        recoil = thrust(0.27, 0.12, 3., lean=10., weight=0.50, drop=0.075)
        variants.append(_seq("item_thrust", 12, 45, False,
                             [(0., ready), (0.20, chamber), (0.44, contact),
                              (0.55, through), (0.78, recoil), (1., ready)], cat="item"))
    throw = {
        "throw_wind": guard(lean=-14, side=-4, rh=h(-0.45, -0.55, 0.3, item=140.0, pole=(0.5, 0.2, -0.6)), lh=k.hand(Lf, 0.6, 0.3, 0.2),
                            rf=k.foot(R, 0.2), lf=k.foot(Lf, -0.25)),
        "throw_release": guard(root=(0.04, -0.04, 0), lean=22, rh=h(0.95, 0.1, 0.05, item=10.0), lh=k.hand(Lf, -0.2, 0.6, 0.3),
                               rf=k.foot(R, 0.3), lf=k.foot(Lf, -0.25, toe=-15), face="angry", vis="a"),
        "throw_follow": guard(root=(0.04, -0.05, 0), lean=20, rh=h(0.55, 0.75, -0.1, item=-50.0), rf=k.foot(R, 0.28)),
    }
    return {"ready": ready, "crouch": crouch, "swings": swings,
            "brakes": brakes, "variants": variants, **throw}


def build_library(fig: Figure, grip: str = "blade", *,
                  walk_stride: float | None = None, run_stride_scale: float | None = None) -> Dict[str, Clip]:
    """The clip union for ``fig``; the item clips (``item_*``) are posed for
    the grip class ``grip`` (one of :data:`GRIPS`)."""
    if grip not in GRIPS:
        raise KeyError(f"unknown grip {grip!r}; one of {GRIPS}")
    k = Kit(fig)
    R, Lf = "right", "left"
    out: Dict[str, Clip] = {}

    def add(c: Clip) -> None:
        out[c.name] = c

    stand = k.stand()
    guard = k.guard()

    # ---- stance and locomotion --------------------------------------------------------
    add(_seq("idle", 8, 120, True, _cycle([
        k.pose(root=(0, 0, 0), lean=0.0, head=(0, 0)),
        k.pose(root=(0, -0.004, 0), lean=1.0, head=(1.5, 0)),
        k.pose(root=(0, -0.006, 0), lean=1.4, head=(2.0, 1.0)),
        k.pose(root=(0, -0.003, 0), lean=0.6, head=(0.8, 0.5)),
    ]), view="front_3q", cat="idle"))
    add(_seq("idle_side", 8, 120, True, out["idle"].keys, view="side", cat="idle"))
    add(_seq("idle_back", 8, 120, True, out["idle"].keys, view="back_3q", cat="idle"))
    add(_seq("idle_look_up", 6, 90, False, _even([stand, k.pose(lean=-6, head=(-26, 0), face="surprised")]), view="front_3q", cat="idle"))

    def walk_pose(ph: float, stride: float = 0.26, bob: float = 0.012, lean: float = 3.0, arm: float = 0.28, face: str = "neutral") -> Pose:
        c = math.cos(ph)
        phase = ph / math.tau
        # A long step takes the hips down, or the legs do not reach. They are lowest
        # when both feet are on the ground, and the knee gives a little between.
        reach = (1.0 - math.sqrt(max(0.0, 1.0 - (stride * 0.5) ** 2))) * k.L / k.H
        sink = max(0.0, reach - LEG_GIVE) * (0.45 + 0.55 * abs(c))
        return k.pose(root=(0.0, -bob * abs(c) + bob * 0.5 - sink, 0.0), lean=lean, head=(-lean * 0.5, 0.0),
                      rf=k.step(R, phase, stride * 0.5, 0.12),
                      lf=k.step(Lf, phase + 0.5, stride * 0.5, 0.12),
                      rh=k.hand(R, 0.12 - arm * c, 0.88, 0.16, pole=(0.25, 0.2, -1.0)),
                      lh=k.hand(Lf, 0.12 + arm * c, 0.88, 0.16, pole=(0.25, 0.2, -1.0)), face=face)

    gait = family_of(fig.spec).body
    stride = gait.walk_stride if walk_stride is None else walk_stride
    add(_seq("walk", 8, 100, True, _cycle([
        walk_pose(2 * math.pi * i / 8, stride=stride, bob=gait.walk_bob, arm=gait.walk_arm_swing)
        for i in range(8)
    ]), view=fig.spec.walk_view, cat="locomotion"))
    add(_seq("walk_away", 8, 100, True, out["walk"].keys, view="back_3q", cat="locomotion"))
    add(_seq("walk_toward", 8, 100, True, out["walk"].keys, view="front_3q", cat="locomotion"))
    walk_start = out["walk"].keys[0][1]
    add(_seq("walk_stop", 4, 70, False, _even([walk_start, k.pose(root=(0.01, -0.01, 0), lean=-3), stand]), view=fig.spec.walk_view, cat="locomotion"))

    # Squared up to a foe: the guard, breathing, and the guard carried forward
    # in short steps (feet never cross, fists stay up). A provoked resident
    # stands and closes in like this between swings.
    def fight_pose(ph: float) -> Pose:
        c, s = math.cos(ph), math.sin(ph)
        return k.braced(weight=0.52 + 0.035 * c, drop=0.065 + 0.006 * s,
                        lean=9.0 + 2.0 * s, head=(-6.0 - 1.0 * s, 0.0),
                        rh=k.hand(R, 0.50 + 0.025 * c, 0.20 + 0.02 * s, 0.12, pole=(0.45, 0.75, -0.4)),
                        lh=k.hand(Lf, 0.25 - 0.025 * c, 0.05 + 0.02 * s, 0.15, pole=(0.45, 0.75, -0.4)))

    # Small staggered steps, with a separate lift for each foot. Feet do
    # not cross; the same hand guard carries through the shuffle.
    def fight_step(ph: float) -> Pose:
        c, s = math.cos(ph), math.sin(ph)
        return k.braced(front=0.24 + 0.055 * c, rear=-0.24 - 0.055 * c,
                        weight=0.52 + 0.05 * s, drop=0.065 - 0.008 * abs(s),
                        front_lift=max(0.0, -s) * 0.065, rear_lift=max(0.0, s) * 0.065,
                        lean=10.0, head=(-7.0, 0.0))

    add(_seq("fight_idle", 8, 110, True, _cycle([fight_pose(2 * math.pi * i / 4) for i in range(4)]), cat="idle"))
    add(_seq("fight_walk", 8, 95, True, _cycle([fight_step(2 * math.pi * i / 8) for i in range(8)]), cat="locomotion"))

    run_poses = (stride_poses(k, _ROAD_RUN) if run_stride_scale is None else
                 running_poses(k, stride_scale=run_stride_scale))
    dash_poses = running_poses(k, sprint=True)
    run_start = run_poses[0]
    add(_seq("run", 8, 75, True, _cycle(run_poses), view=fig.spec.run_view, cat="locomotion"))
    # A planted rear foot takes the load; the front knee drives as the
    # torso tips forward. End on exactly the first dash pose.
    dash_load = k.braced(front=.10, rear=-.17, weight=.38, drop=.085,
                         lean=23, head=(-16, 0),
                         rh=k.hand(R, -.20, .67, .14), lh=k.hand(Lf, .46, .40, .14))
    dash_drive = k.pose(root=(0, -.045, 0), lean=29, head=(-20, 0),
                         rf=k.bfoot(R, .24, .61, .04, toe=-3),
                         lf=k.bfoot(Lf, -.32, .91, .04, toe=26),
                         rh=k.hand(R, -.32, .61, .14), lh=k.hand(Lf, .55, .34, .14),
                         face="determined")
    add(_seq("dash_startup", 4, 50, False, _even([stand, dash_load, dash_drive, dash_poses[0]]), cat="locomotion"))
    add(_seq("dash", 6, 65, True, _cycle(dash_poses), cat="locomotion"))
    add(_seq("sprint", 8, 75, True, _cycle(stride_poses(k, _SPRINT)), cat="locomotion"))
    skid = k.pose(root=(-0.02, -0.06, 0), lean=-14.0, head=(8, 0), rf=k.foot(R, 0.3, 0.0, 0.0, toe=-25), lf=k.foot(Lf, -0.12, 0.0),
                  rh=k.hand(R, 0.4, 0.4, 0.4), lh=k.hand(Lf, 0.0, 0.5, 0.45), face="surprised")
    add(_seq("skid", 4, 60, False, _even([run_start, skid, skid]), cat="locomotion"))
    # A run's brake: the front heel plants far ahead, the hips drop and stay
    # back, and the chest carries on over the front knee; arms thrown forward.
    brake = k.pose(root=(-0.03, -0.1, 0), lean=18.0, head=(-6, 0), rf=k.foot(R, 0.42, 0.0, 0.02, toe=-30), lf=k.foot(Lf, -0.22, 0.0, 0.02, toe=10),
                   rh=k.hand(R, 0.7, 0.3, 0.3, pole=(0.4, 0.5, -0.5)), lh=k.hand(Lf, 0.55, 0.15, 0.4, pole=(0.4, 0.5, -0.5)), face="determined")
    add(_seq("run_stop", 5, 60, False, _even([run_start, brake, replace(brake, lean=8.0, root=(0., .045*k.H, -.015*k.H)), stand]), view=fig.spec.run_view, cat="locomotion"))
    add(_seq("turnaround", 5, 60, False, _even([stand, stand]), cat="locomotion"))
    add(_seq("turn_away", 3, 80, False, _even([stand, stand]), view="back_3q", cat="locomotion"))
    add(_seq("stumble", 6, 70, False, _even([walk_pose(0.4), k.pose(root=(0.03, -0.05, 0), lean=28, head=(-20, 0), rf=k.foot(R, 0.25),
                                                                    lf=k.foot(Lf, -0.2, 0.1), rh=k.hand(R, 0.6, 0.3, 0.4), lh=k.hand(Lf, 0.5, 0.2, 0.45),
                                                                    face="afraid"), k.guard()]), cat="locomotion"))
    slide = k.pose(root=(0.0, -0.33, 0.0), spin=-28, lean=-10, rf=k.bfoot(R, 0.75, 0.55), lf=k.bfoot(Lf, 0.25, 0.75),
                   rh=k.hand(R, -0.3, 0.6, 0.3), lh=k.hand(Lf, -0.2, 0.75, 0.3), face="determined", ground=True)
    add(_seq("slide", 6, 70, False, _even([run_start, slide, slide, k.crouch(0.15)]), cat="locomotion"))
    crouch = k.crouch()
    add(_seq("crouch_start", 3, 60, False, _even([stand, crouch]), cat="locomotion"))
    add(_seq("crouch", 5, 95, True, _cycle([crouch, k.crouch(0.225, lean=23)]), cat="locomotion"))
    add(_seq("crouch_end", 3, 60, False, _even([crouch, stand]), cat="locomotion"))

    def cwalk(ph: float) -> Pose:
        c, s = math.cos(ph), math.sin(ph)
        return k.crouch(0.24, rf=k.foot(R, 0.12 * c + 0.06, max(0.0, -s) * 0.05), lf=k.foot(Lf, -0.12 * c - 0.04, max(0.0, s) * 0.05),
                        rh=k.hand(R, 0.5 - 0.12 * c, 0.55), lh=k.hand(Lf, 0.4 + 0.12 * c, 0.6))

    add(_seq("crouch_walk", 8, 88, True, _cycle([cwalk(2 * math.pi * i / 8) for i in range(8)]), cat="locomotion"))

    def crawl(ph: float) -> Pose:
        c = math.cos(ph)
        return k.pose(root=(0.06, -0.33, 0.0), spin=72.0, lean=6.0, head=(-60, 0), ground=True,
                      rh=k.hand(R, 0.62 + 0.14 * c, 0.42, 0.2, pole=(0.3, 0.0, -1.0)), lh=k.hand(Lf, 0.62 - 0.14 * c, 0.42, 0.2, pole=(0.3, 0.0, -1.0)),
                      rf=k.bfoot(R, -0.25 - 0.1 * c, 0.55, 0.06, pole=(0.0, 1.0, 0.3)), lf=k.bfoot(Lf, -0.25 + 0.1 * c, 0.55, 0.06, pole=(0.0, 1.0, 0.3)))

    add(_seq("crawl_start", 4, 80, False, _even([crouch, crawl(0.0)]), cat="locomotion"))
    add(_seq("crawl", 8, 110, True, _cycle([crawl(2 * math.pi * i / 8) for i in range(8)]), cat="locomotion"))
    add(_seq("teeter_start", 3, 70, False, _even([stand, k.pose(lean=-14, side=6, rh=k.hand(R, 0.2, -0.2, 0.6, pole=(0.6, 0, -0.4)),
                                                            lh=k.hand(Lf, 0.0, -0.1, 0.65, pole=(0.6, 0, -0.4)), face="afraid")]), cat="footing"))

    def teeter(ph: float) -> Pose:
        s = math.sin(ph)
        return k.pose(lean=-10 + 10 * s, side=4 * s, head=(10 * s, 0), rf=k.foot(R, 0.0, 0.0, toe=-12), lf=k.foot(Lf, -0.1, 0.06 + 0.04 * s),
                      rh=k.hand(R, 0.2 + 0.2 * s, -0.25 + 0.15 * s, 0.6, pole=(0.6, 0, -0.4)),
                      lh=k.hand(Lf, 0.1 - 0.2 * s, -0.15 - 0.15 * s, 0.65, pole=(0.6, 0, -0.4)), face="afraid")

    add(_seq("teeter", 8, 90, True, _cycle([teeter(2 * math.pi * i / 8) for i in range(8)]), cat="footing"))
    add(_seq("platform_drop", 4, 60, False, _even([k.crouch(0.12), k.air(root=(0, -0.04, 0), face="surprised")]), cat="footing"))

    # ---- air ---------------------------------------------------------------------------
    # Anticipation is grounded; the jump row itself starts with a push-off
    # silhouette. Gameplay controls the actual vertical trajectory.
    squat = k.crouch(.135, lean=23, head=(-16, 0),
                     rh=k.hand(R, -.28, .64, .17), lh=k.hand(Lf, -.23, .68, .19),
                     rf=k.foot(R, .075, out=.045), lf=k.foot(Lf, -.095, out=.045),
                     face="determined")
    swing = k.crouch(.055, lean=13, head=(-12, 0),
                     rh=k.hand(R, .45, .36, .16), lh=k.hand(Lf, .35, .44, .19),
                     rf=k.foot(R, .075, out=.045), lf=k.foot(Lf, -.095, out=.045),
                     face="determined")
    rise = k.pose(lean=4, head=(-10, 0),
                  rh=k.hand(R, .49, -.57, .18, pole=(.35, .85, -.4)),
                  lh=k.hand(Lf, -.18, .68, .19, pole=(.35, .85, -.4)),
                  rf=k.bfoot(R, .18, .86, .045, toe=17),
                  lf=k.bfoot(Lf, -.20, .94, .05, toe=28), face="determined")
    drive = k.air(lean=10, head=(-10, 0),
                  rh=k.hand(R, .57, -.12, .18, pole=(.35,.85,-.4)),
                  lh=k.hand(Lf, -.22, .66, .24, pole=(.30,.85,-.4)),
                  rf=k.bfoot(R, .38, .55, .045, toe=7),
                  lf=k.bfoot(Lf, -.25, .85, .05, toe=28), face="determined")
    apex = k.air(lean=7, head=(-5, 0),
                 rh=k.hand(R, .42, .52, .25, pole=(.3,.86,-.4)),
                 lh=k.hand(Lf, -.23, .66, .30, pole=(.3,.86,-.4)),
                 rf=k.bfoot(R, .35, .60, .055, toe=6),
                 lf=k.bfoot(Lf, -.22, .71, .07, toe=22), face="determined")
    falling = k.air(lean=-2, head=(8, 0),
                    rh=k.hand(R, .27, .67, .40, pole=(.5,.85,-.2)),
                    lh=k.hand(Lf, -.15, .73, .43, pole=(.5,.85,-.2)),
                    rf=k.bfoot(R, .14, .91, .06, toe=-3),
                    lf=k.bfoot(Lf, -.11, .94, .075, toe=8), face="determined",
                    open_right=1., open_left=1.)
    add(_seq("jump_squat", 3, 50, False, _even([stand, squat, swing]), cat="air"))
    add(_seq("jump", 6, 95, False, [(0., rise), (.20, drive), (.60, apex), (1., apex)], cat="air"))
    # Keep the established second-jump flip, but fold the legs during the
    # turn and return to the same balanced apex instead of generic air.
    flip = k.air(spin=120, lean=14, head=(-10,0),
                 rf=k.bfoot(R,.37,.44,.06), lf=k.bfoot(Lf,.21,.49,.06),
                 rh=k.hand(R,.38,.52,.18), lh=k.hand(Lf,.33,.49,.20), face="determined")
    add(_seq("double_jump", 6, 70, False, [(0., apex), (.33, flip),
             (.67, replace(flip, spin=240.)), (1., replace(apex, spin=360.))], cat="air"))
    fall_balance = replace(falling, lean=1., head=(5., 0.),
                           hands={R:k.hand(R,.32,.65,.36,pole=(.5,.85,-.2)),
                                  Lf:k.hand(Lf,-.18,.72,.38,pole=(.5,.85,-.2))},
                           feet={R:k.bfoot(R,.19,.88,.06, toe=2), Lf:k.bfoot(Lf,-.13,.91,.075, toe=10)})
    add(_seq("fall", 6, 95, True, _cycle([falling, fall_balance]), cat="air"))
    add(_seq("fall_special", 6, 95, True, _cycle([k.air(lean=10, head=(14, 0), face="pained", rh=k.hand(R, 0.1, 0.7, 0.3),
                                                        lh=k.hand(Lf, 0.0, 0.75, 0.35)), k.air(lean=12, head=(16, 0), face="pained")]), cat="air"))
    # Ground contact begins at the ankles, then the hips absorb the impact.
    # Preserve the foot positions through compression/rebound; do not replay
    # an airborne falling frame after the physics has reported contact.
    def landing(drop, lean, face="determined"):
        return k.pose(root=(0., -drop, 0.), lean=lean, head=(-.70*lean, 0),
                      rf=k.foot(R, .09, out=.05), lf=k.foot(Lf, -.09, out=.05),
                      rh=k.hand(R,.37,.61,.24,pole=(.3,.85,-.4)),
                      lh=k.hand(Lf,.02,.73,.28,pole=(.3,.85,-.4)),
                      face=face, open_right=1., open_left=1.)
    contact = landing(.035, 7.)
    land = landing(.14, 24.)
    rebound = landing(.055, 10.)
    hard = landing(.255, 39., "pained")
    add(_seq("land", 6, 72, False, [(0.,contact), (.20,land), (.60,rebound), (1.,stand)], cat="air"))
    add(_seq("land_light", 4, 60, False, _even([contact, landing(.07, 14.), stand]), cat="air"))
    add(_seq("land_hard", 8, 95, False, [(0.,contact), (.16,hard), (.40,hard),
              (.72,landing(.13, 21.)), (1.,stand)], cat="air"))
    add(_seq("land_recovery", 6, 75, False, _even([land, rebound, stand]), cat="air"))
    add(_seq("air_land", 4, 60, False, _even([contact, land, stand]), cat="air"))
    tumble_keys = [(i / 8, k.air(spin=45.0 * i, rf=k.bfoot(R, 0.35, 0.55), lf=k.bfoot(Lf, -0.1, 0.7), rh=k.hand(R, 0.3, -0.4, 0.5),
                                 lh=k.hand(Lf, -0.3, 0.3, 0.55), face="pained")) for i in range(8)]
    add(_seq("tumble", 8, 70, True, tumble_keys + [(1.0, replace(tumble_keys[0][1], spin=360.0))], cat="reaction"))
    add(_seq("float_glide", 8, 110, True, _cycle([k.air(lean=18, rh=k.hand(R, 0.2, 0.0, 0.75, pole=(0.7, 0.2, -0.2)),
                                                        lh=k.hand(Lf, 0.0, 0.0, 0.8, pole=(0.7, 0.2, -0.2))),
                                                  k.air(lean=16, rh=k.hand(R, 0.2, 0.08, 0.75, pole=(0.7, 0.2, -0.2)),
                                                        lh=k.hand(Lf, 0.0, 0.1, 0.8, pole=(0.7, 0.2, -0.2)))]), cat="air"))
    add(_seq("hover", 8, 78, True, out["float_glide"].keys, cat="air"))
    add(_seq("footstool_jump", 4, 70, False, _even([apex, rise]), cat="air"))

    # ---- walls, ledges and climbing ----------------------------------------------------------
    cling = k.pose(root=(0.05, 0.0, 0.0), lean=-6, head=(-8, 0), rh=k.hand(R, 0.45, -0.25, 0.25, pole=(0.5, 0.3, -0.6)),
                   lh=k.hand(Lf, 0.4, 0.15, 0.3, pole=(0.5, 0.3, -0.6)), rf=k.bfoot(R, 0.3, 0.75), lf=k.bfoot(Lf, 0.25, 0.92), face="determined")
    add(_seq("wall_grab", 6, 110, True, _cycle([cling, replace(cling, lean=-5)]), cat="wall"))
    add(_seq("wall_land", 4, 55, False, _even([apex, cling]), cat="wall"))
    add(_seq("wall_slide", 6, 95, True, _cycle([k.pose(root=(0.05, 0, 0), lean=-4, rh=k.hand(R, 0.45, -0.55, 0.25, pole=(0.5, 0.3, -0.6)),
                                                      lh=k.hand(Lf, 0.35, 0.35, 0.3), rf=k.bfoot(R, 0.32, 0.72), lf=k.bfoot(Lf, 0.1, 0.95),
                                                      face="pained"),
                                               k.pose(root=(0.05, 0, 0), lean=-4, rh=k.hand(R, 0.45, -0.5, 0.25, pole=(0.5, 0.3, -0.6)),
                                                      lh=k.hand(Lf, 0.35, 0.3, 0.3), rf=k.bfoot(R, 0.32, 0.7), lf=k.bfoot(Lf, 0.1, 0.95), face="pained")]),
              cat="wall"))

    def wclimb(ph: float) -> Pose:
        c = math.cos(ph)
        return k.pose(root=(0.05, 0.0, 0.0), lean=-6, rh=k.hand(R, 0.45, -0.35 - 0.3 * c, 0.2, pole=(0.5, 0.3, -0.6)),
                      lh=k.hand(Lf, 0.42, -0.35 + 0.3 * c, 0.24, pole=(0.5, 0.3, -0.6)),
                      rf=k.bfoot(R, 0.3, 0.85 + 0.12 * c), lf=k.bfoot(Lf, 0.3, 0.85 - 0.12 * c), face="determined")

    add(_seq("wall_climb", 8, 100, True, _cycle([wclimb(2 * math.pi * i / 8) for i in range(8)]), cat="wall"))
    add(_seq("wall_jump", 8, 70, False, [(0.0, cling), (0.25, k.crouch(0.1, lean=-10)), (0.45, swing), (0.7, rise), (1.0, apex)], cat="wall"))
    hang = k.hang()
    add(_seq("ledge_catch", 4, 60, False, _even([falling, hang]), cat="ledge"))
    add(_seq("ledge_grab", 6, 100, True, _cycle([hang, k.hang(lean=-6, rf=k.bfoot(R, 0.16, 0.94), lf=k.bfoot(Lf, -0.02, 0.97))]), cat="ledge"))
    add(_seq("ledge_hang", 6, 100, True, out["ledge_grab"].keys, cat="ledge"))
    pull = k.pose(root=(0.03, 0.12, 0.0), lean=24, head=(-14, 0), rh=k.hand(R, 0.35, 0.2, 0.18), lh=k.hand(Lf, 0.3, 0.25, 0.2),
                  rf=k.bfoot(R, 0.4, 0.6), lf=k.bfoot(Lf, 0.1, 0.8), face="determined")
    kneel = k.crouch(0.24, root=(0.02, -0.24, 0.0), rf=k.foot(R, 0.15), lf=k.foot(Lf, -0.1, 0.0, toe=-20))
    add(_seq("ledge_climb", 6, 100, False, _even([hang, pull, kneel, stand]), cat="ledge"))
    add(_seq("ledge_getup", 6, 40, False, _even([hang, pull, kneel, stand]), cat="ledge"))
    add(_seq("ledge_roll", 8, 37, False, _even([hang, pull, k.crouch(0.3, spin=120), k.crouch(0.3, spin=300), k.crouch(0.15, spin=360), stand]),
              cat="ledge"))
    add(_seq("ledge_jump", 6, 70, False, _even([hang, pull, rise, apex]), cat="ledge"))
    add(_seq("ledge_drop", 4, 70, False, _even([hang, falling]), cat="ledge"))
    sweep = k.crouch(0.28, lean=10, rf=k.bfoot(R, 0.85, 0.3), rh=k.hand(R, 0.3, 0.8, 0.3), lh=k.hand(Lf, -0.2, 0.8, 0.3), face="angry")
    add(_seq("ledge_attack", 8, 37, False, _even([hang, pull, kneel, sweep, kneel, stand]), cat="ledge"))
    add(_seq("ledge_getup_attack", 8, 37, False, out["ledge_attack"].keys, cat="ledge"))

    def ladder(ph: float) -> Pose:
        c = math.cos(ph)
        return k.pose(root=(0.03, 0.0, 0.0), lean=-2, head=(-10, 0),
                      rh=k.hand(R, 0.25, -0.5 - 0.35 * c, 0.2, pole=(0.7, 0.2, -0.4)), lh=k.hand(Lf, 0.25, -0.5 + 0.35 * c, 0.2, pole=(0.7, 0.2, -0.4)),
                      rf=k.bfoot(R, 0.2, 0.8 + 0.15 * c, 0.08), lf=k.bfoot(Lf, 0.2, 0.8 - 0.15 * c, 0.08))

    add(_seq("climb", 8, 100, True, _cycle([ladder(2 * math.pi * i / 8) for i in range(8)]), view="back", cat="climb"))
    add(_seq("ladder_climb", 8, 100, True, out["climb"].keys, view="back", cat="climb"))

    def swim(ph: float) -> Pose:
        c, s = math.cos(ph), math.sin(ph)
        return k.pose(root=(0.0, -0.25, 0.0), spin=70, head=(-55, 0),
                      rh=k.hand(R, 0.6 + 0.3 * c, 0.1 + 0.5 * s, 0.25, pole=(1.0, -0.3, -0.2)), lh=k.hand(Lf, 0.6 - 0.3 * c, 0.1 - 0.5 * s, 0.3, pole=(1.0, -0.3, -0.2)),
                      rf=k.bfoot(R, -0.05 + 0.1 * s, 0.9), lf=k.bfoot(Lf, -0.05 - 0.1 * s, 0.9))

    add(_seq("swim", 12, 80, True, _cycle([swim(2 * math.pi * i / 8) for i in range(8)]), cat="swim"))

    # ---- defence ------------------------------------------------------------------------------
    shield = k.guard(root=(0, -0.05, 0), lean=4, rh=k.hand(R, 0.38, 0.12, 0.05, pole=(0.6, 0.5, -0.3)),
                     lh=k.hand(Lf, 0.4, 0.18, 0.02, pole=(0.6, 0.5, -0.3)), face="determined")
    add(_seq("shield_raise", 3, 60, False, _even([stand, shield]), cat="defense"))
    add(_seq("block", 6, 85, True, _cycle([shield, k.guard(root=(0, -0.055, 0), lean=5, rh=shield.hands["right"], lh=shield.hands["left"],
                                                           face="determined")]), cat="defense"))
    add(_seq("shield_hold", 6, 85, True, out["block"].keys, cat="defense"))
    add(_seq("shield_release", 3, 60, False, _even([shield, stand]), cat="defense"))
    add(_seq("shield_hit", 4, 60, False, _even([replace(shield, root=(0, 0, -0.03 * k.H)), shield]), cat="defense"))
    parry = k.guard(lean=-4, rh=k.hand(R, 0.55, 0.0, 0.3, pole=(0.6, 0.5, -0.3)), lh=k.hand(Lf, 0.2, 0.4, 0.2), face="smug")
    add(_seq("parry", 6, 60, False, _even([stand, parry, parry, stand]), cat="defense"))
    dodge = k.crouch(0.08, lean=-14, side=10, head=(-6, 0), rh=k.hand(R, 0.1, 0.4, 0.4), lh=k.hand(Lf, -0.1, 0.4, 0.45), face="surprised")
    add(_seq("spot_dodge", 6, 55, False, _even([stand, dodge, dodge, stand]), cat="defense"))
    ball = k.crouch(0.32, lean=40, head=(-30, 0), rh=k.hand(R, 0.35, 0.45, 0.1), lh=k.hand(Lf, 0.3, 0.45, 0.12),
                    rf=k.bfoot(R, 0.55, 0.4), lf=k.bfoot(Lf, 0.5, 0.45))

    def roll(dirn: float) -> List[Tuple[float, Pose]]:
        return [(0.0, stand), (0.15, k.crouch(0.18)), *[(0.2 + 0.6 * i / 6, replace(ball, spin=dirn * 360.0 * i / 6,
                                                                                   root=(0.0, 0.0, dirn * 0.04 * k.H * i)))
                                                         for i in range(7)], (1.0, k.crouch(0.1))]

    add(_seq("roll", 8, 58, False, roll(1.0), cat="defense"))
    add(_seq("roll_forward", 8, 58, False, roll(1.0), cat="defense"))
    add(_seq("roll_back", 8, 58, False, roll(-1.0), cat="defense"))
    add(_seq("roll_backward", 8, 58, False, roll(-1.0), cat="defense"))
    add(_seq("air_dodge", 6, 60, False, _even([apex, k.air(spin=-20, rh=k.hand(R, 0.3, 0.3, 0.1), lh=k.hand(Lf, 0.25, 0.35, 0.12),
                                                          rf=k.bfoot(R, 0.45, 0.5), lf=k.bfoot(Lf, 0.4, 0.55), face="determined"), apex]), cat="defense"))

    # ---- strikes ------------------------------------------------------------------------------
    combat_guard = k.braced(front=0.25, rear=-0.26, weight=0.50, drop=0.07, front_toe=4, rear_toe=-8, head=(-4, 0))

    def strike(name: str, wind: Pose, hit: Pose, follow: Pose, frames: int = 8, ms: int = 60, cat: str = "attack", start: Pose = combat_guard,
               end: Optional[Pose] = None, sampled: bool = False) -> None:
        keys = strike_keys(start, wind, hit, follow, end=end)
        add(_seq(name, frames, ms, False, _sampled_landmarks(frames, keys) if sampled else keys, cat=cat))

    # Keep the free hand at cheek height. Small punches transfer weight
    # without resetting the feet, and heavy blows use a broader base.
    cheek = k.hand(Lf, 0.24, -0.14, 0.22, pole=(0.4, 0.65, -0.45))
    jab_wind = k.braced(weight=0.42, drop=0.068, lean=3, head=(-5, 0), front_toe=4, rear_toe=-12, rear_lift=0.01,
                        rh=k.hand(R, 0.27, 0.03, 0.12, pole=(0.45, 0.75, -0.4)), lh=cheek)
    jab_hit = k.braced(weight=0.68, drop=0.065, lean=12, head=(-10, 0), front_toe=7, rear_toe=-18, rear_lift=0.03,
                       rh=k.hand(R, 0.94, -0.10, 0.10, pole=(0.3, 0.8, -0.2)), lh=cheek, face="angry")
    jab_follow = k.braced(weight=0.60, drop=0.065, lean=8, head=(-7, 0), front_toe=5, rear_toe=-14, rear_lift=0.02,
                          rh=k.hand(R, 0.54, -0.05, 0.14, pole=(0.3, 0.8, -0.2)), lh=cheek, face="determined")
    strike("jab", jab_wind, jab_hit, jab_follow, frames=6, ms=40, sampled=True)
    gauntlet_wind = k.braced(
        weight=0.36, drop=0.08, lean=-12, front_toe=5, rear_toe=-16,
        rh=k.hand(R, 0.18, -0.73, 0.20), lh=cheek, face="determined",
    )
    gauntlet_hit = k.braced(
        weight=0.68, drop=0.12, lean=21, front_toe=5, rear_toe=-16,
        rh=k.hand(R, 0.94, 0.19, 0.12), lh=cheek, face="angry",
    )
    gauntlet_follow = k.braced(
        weight=0.62, drop=0.12, lean=17, front_toe=5, rear_toe=-16,
        rh=k.hand(R, 0.60, 0.51, 0.03), lh=cheek, face="determined",
    )
    strike("gauntlet_drop", gauntlet_wind, gauntlet_hit, gauntlet_follow,
           frames=16, ms=55, sampled=True)
    drive_wind = k.braced(
        weight=0.32, drop=0.11, lean=-9, front_toe=5, rear_toe=-18,
        rh=k.hand(R, 0.24, -0.11, 0.24), lh=k.hand(Lf, 0.31, 0.14, 0.12), face="determined",
    )
    drive_hit = k.braced(
        weight=0.76, drop=0.10, lean=26, front_toe=5, rear_toe=-18, rear_lift=0.045,
        rh=k.hand(R, 0.70, 0.07, 0.20), lh=k.hand(Lf, 0.38, 0.23, 0.08), face="angry",
    )
    drive_follow = k.braced(
        weight=0.61, drop=0.084, lean=12, front_toe=5, rear_toe=-18,
        rh=k.hand(R, 0.41, 0.21, 0.13), lh=k.hand(Lf, 0.25, 0.26, 0.12), face="determined",
    )
    strike("armored_drive", drive_wind, drive_hit, drive_follow,
           frames=14, ms=50, sampled=True)
    cross_wind = k.braced(weight=0.34, drop=0.08, lean=-4, side=-6, head=(2, 0), front_toe=2, rear_toe=-12,
                          rh=k.hand(R, 0.37, -0.12, 0.16), lh=k.hand(Lf, 0.10, 0.24, 0.20, pole=(0.4, 0.65, -0.5)))
    jab2_hit = k.braced(weight=0.72, drop=0.075, lean=16, side=6, head=(-11, 0), front_toe=7, rear_toe=-18, rear_lift=0.03,
                        rh=k.hand(R, 0.22, -0.20, 0.16), lh=k.hand(Lf, 0.94, -0.07, 0.10, pole=(0.3, 0.8, -0.2)), face="angry")
    cross_follow = k.braced(weight=0.65, drop=0.075, lean=11, side=4, head=(-8, 0), front_toe=5, rear_toe=-14, rear_lift=0.02,
                            rh=k.hand(R, 0.30, -0.12, 0.18), lh=k.hand(Lf, 0.50, 0.10, 0.02, pole=(0.4, 0.7, -0.3)))
    strike("jab_2", cross_wind, jab2_hit, cross_follow, frames=6, ms=40, sampled=True)
    # Lift the knee first, drive the heel out, then fold through the same
    # chamber before the foot returns to the floor. The other leg supports.
    kick_wind = k.braced(weight=0.10, drop=0.09, lean=-5, head=(2, 0), rear_toe=-12,
                         rf=k.bfoot(R, 0.34, 0.33, 0.08, toe=8), rh=k.hand(R, 0.12, 0.20, 0.32), lh=cheek)
    kick_hit = k.braced(weight=0.15, drop=0.065, lean=-18, head=(12, 0), rear_toe=-12,
                        rf=k.bfoot(R, 0.92, 0.13, 0.06, toe=-6),
                        rh=k.hand(R, -0.13, 0.38, 0.34), lh=cheek, face="angry")
    kick_recoil = replace(kick_wind, lean=-7, feet={**kick_wind.feet, R: k.bfoot(R, 0.32, 0.45, 0.08, toe=8)})
    strike("jab_3", kick_wind, kick_hit, kick_recoil, frames=8, ms=45, sampled=True)
    strike("punch", jab_wind, jab_hit, jab_follow, frames=6, ms=45, sampled=True)
    side_wind = k.braced(front=0.29, rear=-0.26, weight=0.32, drop=0.085, lean=-8, side=-5, head=(6, 0),
                         front_toe=9, rear_toe=-18, rear_lift=0.015,
                         rh=k.hand(R, -0.38, 0.12, 0.28, pole=(0.9, 0.1, -0.3), wrist=-25), face="angry")
    side_hit = k.braced(front=0.29, rear=-0.26, weight=0.72, drop=0.085, lean=20, head=(-13, 0),
                        front_toe=10, rear_toe=-28, rear_lift=0.045,
                        rh=k.hand(R, 0.94, -0.05, 0.02, pole=(0.3, 0.8, -0.2)),
                        lh=k.hand(Lf, 0.08, 0.15, 0.18), face="angry")
    side_follow = k.braced(front=0.29, rear=-0.26, weight=0.78, drop=0.095, lean=23, head=(-12, 0),
                           front_toe=8, rear_toe=-24, rear_lift=0.035,
                           rh=k.hand(R, 0.66, 0.44, -0.08, wrist=12), lh=k.hand(Lf, 0.20, 0.02, 0.18))
    strike("attack_side", side_wind, side_hit, side_follow)
    strike("attack", side_wind, side_hit, side_follow)
    strike("slash", side_wind, side_hit, side_follow, ms=75)
    # Uppercut: the fist travels from the waist past the chin to overhead;
    # the knees drive upward while both ankles stay on the ground.
    up_wind = k.braced(weight=0.35, drop=0.14, lean=15, head=(-8, 0), front_toe=3, rear_toe=-14, rear_lift=0.01,
                       rh=k.hand(R, -0.08, 0.66, 0.20), face="angry")
    up_hit = k.braced(weight=0.60, drop=0.045, lean=-9, head=(-18, 0), front_toe=10, rear_toe=-18, rear_lift=0.05,
                      rh=k.hand(R, 0.34, -0.86, 0.08, pole=(0.6, 0.2, -0.6)),
                      lh=k.hand(Lf, 0.26, 0.28, 0.18), face="angry")
    up_follow = k.braced(weight=0.62, drop=0.055, lean=-12, head=(-14, 0), front_toe=8, rear_toe=-16, rear_lift=0.035,
                         rh=k.hand(R, 0.04, -0.91, 0.20, pole=(0.6, 0.2, -0.6)), lh=k.hand(Lf, 0.3, 0.3, 0.2))
    strike("attack_up", up_wind, up_hit, up_follow)
    down_start = k.braced(front=0.30, rear=-0.28, drop=0.13, lean=18, front_toe=4, rear_toe=-8)
    down_wind = k.braced(front=0.30, rear=-0.28, weight=0.35, drop=0.15, lean=11, front_toe=5, rear_toe=-12, rear_lift=0.01,
                         rh=k.hand(R, -0.25, 0.35, 0.27, wrist=-16), face="angry")
    down_hit = k.braced(front=0.30, rear=-0.28, weight=0.71, drop=0.20, lean=30, head=(-8, 0), front_toe=10, rear_toe=-18, rear_lift=0.03,
                        rh=k.hand(R, 0.82, 0.43, 0.12, pole=(0.4, 0.7, -0.3)), lh=k.hand(Lf, -0.12, 0.35, 0.32), face="angry")
    strike("attack_down", down_wind, down_hit, replace(down_hit, lean=23, hands={**down_hit.hands, R: k.hand(R, 0.64, 0.54, 0.1)}), start=down_start)

    # A separate loaded pose for each smash direction. The three release
    # clips have matching windups, not three copies of a forward charge.
    smash_wind = k.braced(front=0.34, rear=-0.34, weight=0.26, drop=0.115, lean=-15, side=-5, head=(9, 0),
                          front_toe=10, rear_toe=-20, rear_lift=0.015,
                          rh=k.hand(R, -0.43, 0.12, 0.35, pole=(0.8, 0.2, -0.4), wrist=-20),
                          lh=k.hand(Lf, 0.46, -0.16, 0.10), face="angry", vis="e")
    smash_hit = k.braced(front=0.34, rear=-0.34, weight=0.76, drop=0.115, lean=24, side=5, head=(-13, 0),
                         front_toe=12, rear_toe=-30, rear_lift=0.045,
                         rh=k.hand(R, 0.95, -0.12, 0.04, pole=(0.3, 0.8, -0.2)),
                         lh=k.hand(Lf, 0.18, -0.12, 0.20), face="angry", vis="a")
    smash_follow = k.braced(front=0.34, rear=-0.34, weight=0.81, drop=0.135, lean=30, head=(-14, 0),
                            front_toe=8, rear_toe=-24, rear_lift=0.035,
                            rh=k.hand(R, 0.71, 0.29, -0.16, wrist=12), lh=k.hand(Lf, 0.21, -0.08, 0.20))
    add(_seq("smash_forward", 10, 70, False, [(0.0, combat_guard), (0.3, smash_wind), (0.45, smash_hit), (0.6, smash_follow),
                                              (0.8, k.braced(front=0.34, rear=-0.34, weight=0.56, drop=0.09)), (1.0, combat_guard)], cat="smash"))
    sup_wind = k.braced(front=0.24, rear=-0.25, weight=0.37, drop=0.19, lean=19, head=(-10, 0), front_toe=3, rear_toe=-16, rear_lift=0.015,
                        rh=k.hand(R, 0.0, 0.76, 0.20), lh=k.hand(Lf, 0.22, 0.5, 0.23), face="angry")
    sup_hit = k.braced(front=0.24, rear=-0.25, weight=0.62, drop=0.045, lean=-13, head=(-23, 0), front_toe=12, rear_toe=-18, rear_lift=0.05,
                       rh=k.hand(R, 0.38, -0.86, 0.12, pole=(0.6, 0.2, -0.6)),
                       lh=k.hand(Lf, 0.50, -0.73, 0.23, pole=(0.6, 0.2, -0.6)), face="angry", vis="a")
    sup_follow = k.braced(front=0.24, rear=-0.25, weight=0.57, drop=0.06, lean=-8, head=(-15, 0), front_toe=8, rear_toe=-14, rear_lift=0.035,
                          rh=k.hand(R, -0.10, -0.86, 0.18, pole=(0.6, 0.2, -0.6)), lh=k.hand(Lf, 0.2, -0.28, 0.22))
    add(_seq("smash_up", 10, 67, False, [(0.0, combat_guard), (0.3, sup_wind), (0.5, sup_hit), (0.7, sup_follow), (1.0, combat_guard)], cat="smash"))
    sdn_wind = k.braced(front=0.32, rear=-0.30, weight=0.40, drop=0.065, lean=-13, head=(-8, 0), front_toe=6, rear_toe=-14, rear_lift=0.01,
                        rh=k.hand(R, -0.12, -0.90, 0.22, pole=(0.6, 0.2, -0.6)), lh=k.hand(Lf, 0.12, -0.85, 0.30, pole=(0.6, 0.2, -0.6)), face="angry")
    sdn_hit = k.braced(front=0.32, rear=-0.30, weight=0.68, drop=0.20, lean=35, head=(-7, 0), front_toe=10, rear_toe=-22, rear_lift=0.035,
                       rh=k.hand(R, 0.73, 0.49, 0.16), lh=k.hand(Lf, 0.66, 0.56, 0.25), face="angry", vis="a")
    sdn_follow = k.braced(front=0.32, rear=-0.30, weight=0.62, drop=0.18, lean=24, head=(-6, 0), front_toe=8, rear_toe=-16, rear_lift=0.025,
                          rh=k.hand(R, 0.44, 0.74, 0.22), lh=k.hand(Lf, 0.38, 0.72, 0.27))
    add(_seq("smash_down", 10, 68, False, [(0.0, combat_guard), (0.3, sdn_wind), (0.5, sdn_hit), (0.7, sdn_follow), (1.0, combat_guard)], cat="smash"))
    for d, wind in (("forward", smash_wind), ("up", sup_wind), ("down", sdn_wind)):
        add(_seq(f"smash_charge_{d}", 8, 70, True, _cycle([wind, replace(wind, root=(wind.root[0], wind.root[1] + 0.005 * k.H, wind.root[2]), lean=wind.lean + 1.0)]), cat="smash"))
    add(_seq("smash_charge", 8, 70, True, out["smash_charge_forward"].keys, cat="smash"))
    dash_hit = k.braced(front=0.44, rear=-0.40, weight=0.72, drop=0.14, lean=29, head=(-14, 0),
                        front_toe=10, rear_lift=0.06, rear_toe=-20, rh=k.hand(R, 0.91, 0.06, 0.10),
                        lh=k.hand(Lf, 0.76, 0.20, 0.17), face="angry", vis="a")
    dash_follow = k.braced(front=0.44, rear=-0.40, weight=0.77, drop=0.15, lean=26, head=(-10, 0), front_toe=8, rear_toe=-16, rear_lift=0.04,
                           rh=k.hand(R, 0.60, 0.42, 0.1), lh=k.hand(Lf, 0.20, 0.30, 0.24))
    dash_start = k.braced(front=0.16, rear=-0.40, weight=0.46, drop=0.09, lean=22,
                          rh=k.hand(R, -0.12, 0.40, 0.18), lh=k.hand(Lf, 0.36, 0.16, 0.12))
    dash_step = k.braced(front=0.30, rear=-0.40, weight=0.48, drop=0.10, lean=26,
                         rf=k.foot(R, 0.30, 0.10, 0.055, toe=12), rear_toe=-12,
                         rh=k.hand(R, 0.26, 0.29, 0.20), lh=k.hand(Lf, 0.48, 0.14, 0.14))
    add(_seq("dash_attack", 10, 42, False, [(0., dash_start), (.12, dash_step), (.25, dash_hit),
            (.50, dash_follow), (.75, k.braced(drop=0.12)), (1., combat_guard)], cat="attack"))
    add(_seq("stomp", 6, 70, False, _even([k.pose(rf=k.bfoot(R, 0.3, 0.55), lean=-6, face="angry"),
                                           k.braced(front=0.30, drop=0.10, weight=0.68, face="angry"), combat_guard]), cat="attack"))

    # ---- aerials ------------------------------------------------------------------------------
    nair_keys = [(0.0, apex), (0.2, k.air(spin=40, rf=k.bfoot(R, 0.45, 0.6), lf=k.bfoot(Lf, -0.45, 0.6), rh=k.hand(R, 0.6, 0.1, 0.4),
                                          lh=k.hand(Lf, -0.5, 0.1, 0.4), face="angry")),
                 (0.45, k.air(spin=200, rf=k.bfoot(R, 0.6, 0.5), lf=k.bfoot(Lf, -0.6, 0.5), rh=k.hand(R, 0.6, 0.0, 0.5), lh=k.hand(Lf, -0.6, 0.0, 0.5),
                              face="angry")), (0.75, k.air(spin=355)), (1.0, apex)]
    add(_seq("air_neutral", 8, 60, False, nair_keys, cat="aerial"))
    # These rows step in the published parts by default. Keep the chamber,
    # extension and recoil visible at that cadence, with an opposing bent
    # limb that separates the striking silhouette from an ordinary jump.
    fair_guard = k.hand(Lf, 0.24, 0.26, 0.25, pole=(0.45, 0.65, -0.5))
    fair_keys = [(0.0, apex),
                (0.15, k.air(lean=-6, head=(3, 0), rh=k.hand(R, 0.45, -0.55, 0.15), lh=fair_guard,
                             rf=k.bfoot(R, 0.42, 0.50), lf=k.bfoot(Lf, -0.23, 0.82), face="determined")),
                (0.3, k.air(lean=-16, head=(8, 0), rh=k.hand(R, -0.35, -0.76, 0.18, pole=(0.5, 0.2, -0.6)),
                            lh=fair_guard, rf=k.bfoot(R, 0.42, 0.38), lf=k.bfoot(Lf, -0.30, 0.79), face="angry")),
                (0.5, k.air(lean=23, head=(-16, 0), rh=k.hand(R, 0.94, -0.12, 0.08),
                            lh=fair_guard, rf=k.bfoot(R, -0.35, 0.82), lf=k.bfoot(Lf, 0.48, 0.43), face="angry")),
                (0.7, k.air(lean=18, head=(-10, 0), rh=k.hand(R, 0.62, 0.48, 0.10, wrist=12), lh=fair_guard,
                            rf=k.bfoot(R, -0.22, 0.80), lf=k.bfoot(Lf, 0.35, 0.55))), (1.0, apex)]
    add(_seq("air_forward", 10, 44, False, _sampled_landmarks(10, fair_keys), cat="aerial"))
    bair_keys = [(0.0, apex),
                (0.3, k.air(lean=12, head=(-5, 0), rf=k.bfoot(R, 0.35, 0.35), lf=k.bfoot(Lf, 0.05, 0.72),
                            rh=k.hand(R, 0.40, -0.12, 0.25), lh=k.hand(Lf, 0.10, 0.25, 0.30), face="angry")),
                (0.5, k.air(lean=34, head=(10, 0), rf=k.bfoot(R, -0.90, 0.24, toe=12), lf=k.bfoot(Lf, 0.38, 0.47),
                            rh=k.hand(R, 0.58, 0.06, 0.18), lh=k.hand(Lf, 0.23, 0.33, 0.30), face="angry")),
                (0.7, k.air(lean=20, head=(4, 0), rf=k.bfoot(R, -0.48, 0.48), lf=k.bfoot(Lf, 0.18, 0.62),
                            rh=k.hand(R, 0.36, 0.15, 0.22), lh=k.hand(Lf, 0.02, 0.34, 0.30))), (1.0, apex)]
    add(_seq("air_back", 7, 62, False, _sampled_landmarks(7, bair_keys), cat="aerial"))
    uair_keys = [(0.0, apex),
                (0.3, k.air(spin=-32, lean=-8, rf=k.bfoot(R, 0.50, 0.34), lf=k.bfoot(Lf, 0.20, 0.47),
                            rh=k.hand(R, 0.28, 0.10, 0.22), lh=k.hand(Lf, -0.05, 0.35, 0.28), face="angry")),
                (0.55, k.air(root=(0, 0.14, 0), spin=-142, lean=8, rf=k.bfoot(R, -0.20, 0.94, toe=-8), lf=k.bfoot(Lf, 0.44, 0.42, toe=5),
                             rh=k.hand(R, 0.30, 0.48, 0.16), lh=k.hand(Lf, 0.08, 0.50, 0.22), face="angry")),
                (0.8, k.air(root=(0, 0.10, 0), spin=-265, rf=k.bfoot(R, 0.40, 0.44), lf=k.bfoot(Lf, 0.10, 0.53),
                            rh=k.hand(R, 0.32, 0.30, 0.22), lh=k.hand(Lf, -0.02, 0.42, 0.28))), (1.0, apex)]
    add(_seq("air_up", 7, 62, False, _sampled_landmarks(7, uair_keys), cat="aerial"))
    dair_keys = [(0.0, apex),
                (0.3, k.air(lean=-12, head=(-2, 0), rf=k.bfoot(R, 0.42, 0.35), lf=k.bfoot(Lf, 0.32, 0.47),
                            rh=k.hand(R, 0.36, 0.10, 0.24), lh=k.hand(Lf, -0.12, 0.45, 0.30), face="angry")),
                (0.55, k.air(lean=6, head=(10, 0), rf=k.bfoot(R, 0.10, 0.96, toe=-18), lf=k.bfoot(Lf, -0.28, 0.72, toe=12),
                             rh=k.hand(R, 0.40, 0.15, 0.18, pole=(0.4, 0.7, -0.3)),
                             lh=k.hand(Lf, -0.30, 0.35, 0.32, pole=(0.6, 0.3, -0.6)), face="angry", vis="o")),
                (0.78, k.air(lean=10, head=(4, 0), rf=k.bfoot(R, 0.22, 0.69), lf=k.bfoot(Lf, -0.22, 0.76),
                             rh=k.hand(R, 0.20, 0.20, 0.25), lh=k.hand(Lf, -0.14, 0.40, 0.32))), (1.0, apex)]
    add(_seq("air_down", 7, 70, False, _sampled_landmarks(7, dair_keys), cat="aerial"))

    # ---- specials and ranged -----------------------------------------------------------
    gather = k.crouch(0.1, lean=-6, rh=k.hand(R, -0.05, 0.5, 0.05, pole=(0.4, 0.4, -0.6)), lh=k.hand(Lf, -0.05, 0.52, 0.0, pole=(0.4, 0.4, -0.6)),
                      face="determined")
    blast = k.guard(root=(0.03, -0.06, 0), lean=14, rh=k.hand(R, 0.98, 0.1, 0.02, pole=(0.3, 0.8, -0.2), wrist=0),
                    lh=k.hand(Lf, 0.95, 0.15, -0.05, pole=(0.3, 0.8, -0.2)), rf=k.foot(R, 0.25), lf=k.foot(Lf, -0.2), face="angry", vis="a")
    add(_seq("special", 8, 72, False, [(0.0, guard), (0.35, gather), (0.55, blast), (0.75, blast), (1.0, guard)], cat="special"))
    add(_seq("special_neutral", 8, 72, False, out["special"].keys, cat="special"))
    add(_seq("special_side", 10, 66, False, [(0.0, guard), (0.25, side_wind), (0.45, replace(dash_hit, root=(0.1 * k.H * 0, -0.12 * k.H * 0, 0.12 * k.H))),
                                              (0.7, dash_hit), (1.0, guard)], cat="special"))
    # Consecutive turns stay below 180 degrees: pose blending follows the
    # shortest angular path, so a lone 0 -> 360 pair would not turn at all.
    spiral = k.air(root=(0, 0.14, 0), rh=k.hand(R, 0.25, -0.55, 0.16), lh=k.hand(Lf, 0.15, 0.22, 0.20),
                   rf=k.bfoot(R, 0.38, 0.50), lf=k.bfoot(Lf, 0.10, 0.63), head=(-10, 0), face="angry")
    add(_seq("special_up", 12, 100, False, [(0.0, guard), (0.2, sup_wind), (0.4, replace(sup_hit, spin=0.0)),
                                            (5 / 11, replace(spiral, spin=90)), (6 / 11, replace(spiral, spin=180)),
                                            (7 / 11, replace(spiral, spin=270)),
                                            (8 / 11, k.air(spin=360, rh=k.hand(R, 0.1, -0.95, 0.2, wrist=-30))),
                                            (0.8, falling), (1.0, falling)], cat="special"))
    add(_seq("special_down", 10, 48, False, [(0.0, guard), (0.3, sdn_wind), (0.5, sdn_hit), (0.8, sdn_hit), (1.0, guard)], cat="special"))
    add(_seq("final_smash", 12, 90, False, [(0.0, guard), (0.25, k.pose(root=(0, 0.03, 0), lean=-10, head=(-24, 0),
                                                                        rh=k.hand(R, 0.1, -0.95, 0.45, pole=(0.6, 0.2, -0.6)),
                                                                        lh=k.hand(Lf, 0.1, -0.95, 0.5, pole=(0.6, 0.2, -0.6)), face="surprised", vis="o")),
                                            (0.5, blast), (0.75, replace(blast, lean=20)), (1.0, guard)], cat="special"))
    aim_pose = k.guard(lean=4, rh=k.hand(R, 0.97, 0.05, 0.02, pole=(0.3, 0.8, -0.2), wrist=0), lh=k.hand(Lf, 0.72, 0.12, -0.04), face="determined")
    add(_seq("aim", 6, 100, True, _cycle([aim_pose, replace(aim_pose, lean=4.5)]), cat="ranged"))
    recoil = replace(aim_pose, lean=-2, hands={**aim_pose.hands, "right": k.hand(R, 0.85, -0.05, 0.02, pole=(0.3, 0.8, -0.2), wrist=-5)})
    add(_seq("shoot", 6, 58, False, _even([aim_pose, aim_pose, recoil, aim_pose]), cat="ranged"))
    add(_seq("charge", 8, 76, True, _cycle([gather, replace(gather, lean=-7)]), cat="ranged"))
    add(_seq("cast", 8, 80, False, [(0.0, stand), (0.35, k.pose(lean=-6, rh=k.hand(R, 0.3, -0.6, 0.3, pole=(0.6, 0.2, -0.6)),
                                                                lh=k.hand(Lf, 0.2, -0.55, 0.35, pole=(0.6, 0.2, -0.6)), face="determined", vis="o")),
                                    (0.6, blast), (1.0, stand)], cat="ranged"))

    # ---- grabs and throws ----------------------------------------------------------------------
    reach = k.guard(root=(0.03, -0.05, 0), lean=18, rh=k.hand(R, 0.97, 0.25, 0.08), lh=k.hand(Lf, 0.95, 0.3, -0.05), face="determined")
    hold = k.guard(root=(0.02, -0.04, 0), lean=8, rh=k.hand(R, 0.72, 0.25, 0.08), lh=k.hand(Lf, 0.7, 0.3, -0.02), face="smug")
    add(_seq("grab", 6, 70, False, _even([guard, reach, hold]), cat="grab"))
    load = k.guard(root=(-0.01, -0.075, 0), lean=16, rf=k.foot(R, 0.16, 0.08),
                   lf=k.foot(Lf, -0.22), rh=k.hand(R, 0.15, 0.32), lh=k.hand(Lf, 0.6, 0.34))
    plant = k.guard(root=(0.045, -0.085, 0), lean=23, head=(-12, 0),
                    rf=k.foot(R, 0.34), lf=k.foot(Lf, -0.30, toe=9),
                    rh=k.hand(R, 0.98, 0.12, 0.08), lh=k.hand(Lf, 0.80, 0.31, -0.05))
    add(_seq("grab_dash", 10, 54, False, [(0, load), (0.22, plant), (0.36, plant),
                                          (0.58, reach), (0.76, hold), (1, guard)], cat="grab"))
    add(_seq("grab_hold", 6, 100, True, _cycle([hold, replace(hold, lean=9)]), cat="grab"))
    add(_seq("pummel", 4, 55, False, _even([hold, replace(hold, feet={"right": k.bfoot(R, 0.55, 0.5)}, face=face_channels("angry")), hold]), cat="grab"))
    add(_seq("grab_release", 4, 70, False, _even([hold, guard]), cat="grab"))
    toss_up = k.pose(lean=-12, head=(-20, 0), rh=k.hand(R, 0.3, -0.9, 0.15, pole=(0.6, 0.2, -0.6)), lh=k.hand(Lf, 0.25, -0.88, 0.2, pole=(0.6, 0.2, -0.6)),
                     face="angry", vis="a")
    add(_seq("throw_forward", 8, 60, False, _even([hold, replace(hold, lean=-6), k.guard(lean=22, rh=k.hand(R, 0.95, 0.2, 0.1),
                                                                                      lh=k.hand(Lf, 0.9, 0.25, -0.05), face="angry", vis="a"), guard]),
              cat="grab"))
    add(_seq("throw_back", 8, 60, False, _even([hold, k.pose(lean=-24, side=-8, head=(10, 0), rh=k.hand(R, -0.6, 0.0, 0.4), lh=k.hand(Lf, -0.55, 0.05, 0.45),
                                                             face="angry", vis="a"), guard]), cat="grab"))
    add(_seq("throw_up", 8, 60, False, _even([hold, k.crouch(0.12), toss_up, guard]), cat="grab"))
    add(_seq("throw_down", 8, 60, False, _even([hold, toss_up, k.crouch(0.25, lean=36, rh=k.hand(R, 0.8, 0.85), lh=k.hand(Lf, 0.75, 0.85), face="angry"),
                                                guard]), cat="grab"))
    add(_seq("throw", 7, 72, False, out["throw_forward"].keys, cat="grab"))
    grabbed = k.pose(root=(0, 0.04, 0), lean=-6, head=(10, 0), rh=k.hand(R, 0.4, -0.3, 0.3), lh=k.hand(Lf, 0.3, -0.25, 0.35),
                     rf=k.bfoot(R, 0.1, 0.95), lf=k.bfoot(Lf, -0.05, 0.97), face="afraid")
    add(_seq("grabbed", 6, 90, True, _cycle([grabbed, replace(grabbed, lean=-9)]), cat="grab"))
    add(_seq("grabbed_pummel", 4, 55, False, _even([grabbed, replace(grabbed, face=face_channels("pained")), grabbed]), cat="grab"))
    add(_seq("grab_escape", 6, 60, False, _even([grabbed, k.crouch(0.1, lean=-10), guard]), cat="grab"))

    # ---- reactions -------------------------------------------------------------------------
    hit = k.pose(root=(-0.02, -0.02, 0), lean=-18, head=(14, -4), rh=k.hand(R, 0.35, 0.35, 0.45, pole=(0.6, 0.3, -0.4)),
                 lh=k.hand(Lf, 0.0, 0.4, 0.5, pole=(0.6, 0.3, -0.4)), rf=k.foot(R, 0.05), lf=k.foot(Lf, -0.15, 0.03), face="pained")
    add(_seq("hit", 5, 90, False, _even([stand, hit, replace(hit, lean=-12), stand]), cat="reaction"))
    add(_seq("hurt", 5, 90, False, out["hit"].keys, cat="reaction"))
    launch = k.air(lean=-26, head=(22, 0), rh=k.hand(R, 0.2, -0.7, 0.55), lh=k.hand(Lf, -0.2, -0.6, 0.6), rf=k.bfoot(R, 0.3, 0.7),
                   lf=k.bfoot(Lf, -0.25, 0.8), face="pained")
    add(_seq("launch", 6, 70, False, _even([hit, launch, launch]), cat="reaction"))
    add(_seq("meteor", 6, 70, False, _even([hit, k.air(spin=40, face="pained"), k.air(spin=60, face="pained")]), cat="reaction"))
    down_back = k.lying(face_up=True, face="pained")
    add(_seq("knockdown", 8, 80, False, _even([hit, k.pose(root=(-0.05, -0.15, 0), spin=-40, face="pained"), down_back, down_back]), cat="reaction"))
    add(_seq("prone", 6, 120, True, _cycle([k.lying(face_up=True), k.lying(face_up=True, head=(-4, 0))]), cat="reaction"))
    add(_seq("prone_damage", 4, 70, False, _even([down_back, replace(down_back, root=(0.0, -0.03 * k.H, 0.0)), down_back]), cat="reaction"))
    sit_up = k.sitting(root=(-0.06, -0.36, 0.0), lean=-10, rf=k.foot(R, 0.4), lf=k.foot(Lf, 0.3), rh=k.hand(R, -0.1, 0.65, 0.3),
                       lh=k.hand(Lf, -0.15, 0.65, 0.35), ground=True)
    add(_seq("getup", 8, 70, False, _even([down_back, sit_up, k.crouch(0.22), stand]), cat="reaction"))
    add(_seq("getup_attack", 8, 55, False, _even([down_back, sit_up, sweep, k.crouch(0.18), guard]), cat="reaction"))
    add(_seq("getup_roll", 8, 55, False, _even([down_back, replace(ball, spin=-200), replace(ball, spin=-360), k.crouch(0.12)]), cat="reaction"))
    add(_seq("tech", 6, 55, False, _even([launch, k.crouch(0.2, spin=20), k.crouch(0.1)]), cat="reaction"))
    add(_seq("tech_roll", 8, 55, False, roll(1.0), cat="reaction"))
    # Where the blow lands. Each recoil ENDS on its settled pose: the game
    # holds a clip's last frame for the rest of the hitstun.
    # High: the head snaps back, the hips go forward, the hands come up.
    hit_high = k.pose(root=(0.02, -0.02, 0), lean=-24, head=(-26, -6), rh=k.hand(R, 0.35, -0.25, 0.35, pole=(0.6, 0.2, -0.5)),
                      lh=k.hand(Lf, 0.25, -0.15, 0.45, pole=(0.6, 0.2, -0.5)), rf=k.foot(R, 0.08), lf=k.foot(Lf, -0.18, 0.02), face="pained")
    add(_seq("hit_high", 5, 70, False, _even([stand, hit_high, replace(hit_high, lean=-17, head=(-16, -4))]), cat="reaction"))
    # Mid: doubled over the gut, the hips pushed back, the hands at the belly.
    hit_mid = k.pose(root=(-0.04, -0.05, 0), lean=30, head=(14, 0), rh=k.hand(R, 0.3, 0.75, 0.05, pole=(0.6, 0.4, -0.4)),
                     lh=k.hand(Lf, 0.25, 0.78, 0.1, pole=(0.6, 0.4, -0.4)), rf=k.foot(R, 0.1), lf=k.foot(Lf, -0.14), face="pained")
    # Pose.root stores (out, down, forward) centimetres, unlike Kit.pose's
    # (forward, up, out) fractions of body height.
    add(_seq("hit_mid", 5, 70, False, _even([stand, hit_mid, replace(hit_mid, lean=24, root=(0, 0.045 * k.H, -0.03 * k.H))]), cat="reaction"))
    # Low: the legs are struck out; one foot kicked up, the body tips back
    # and to the side, the arms flung out to catch the balance.
    def hit_low(lean: float, kick: float) -> Pose:
        return k.pose(root=(0.0, -0.06, 0), lean=lean, side=9, head=(10, 0), rh=k.hand(R, 0.2, -0.05, 0.7, pole=(0.6, 0.0, -0.4)),
                      lh=k.hand(Lf, -0.05, 0.05, 0.75, pole=(0.6, 0.0, -0.4)), rf=k.foot(R, 1.4 * kick, kick, toe=90 * kick),
                      lf=k.foot(Lf, -0.05), face="afraid")

    add(_seq("hit_low", 5, 70, False, _even([stand, hit_low(-8, 0.22), hit_low(-4, 0.14)]), cat="reaction"))
    # Air: struck off the ground; the trunk folds back, limbs splay.
    hit_air = k.air(lean=-22, spin=-12, head=(-14, 0), rh=k.hand(R, 0.4, -0.45, 0.55, pole=(0.6, 0.2, -0.5)),
                    lh=k.hand(Lf, 0.05, -0.55, 0.6, pole=(0.6, 0.2, -0.5)), rf=k.bfoot(R, 0.4, 0.62), lf=k.bfoot(Lf, -0.25, 0.85), face="pained")
    add(_seq("hit_air", 5, 70, False, _even([k.air(), hit_air, replace(hit_air, lean=-16, spin=-8)]), cat="reaction"))
    # Which way the launch threw the body: up, the body arched and
    # stretched with the limbs trailing down; sideways, laid back flat with
    # the limbs trailing toward the blow; down, pitched head first with the
    # limbs trailing up.
    launch_up = k.air(lean=-32, head=(-30, 0), rh=k.hand(R, -0.25, 0.95, 0.35, pole=(0.4, 0.2, -0.6)),
                      lh=k.hand(Lf, -0.35, 0.9, 0.45, pole=(0.4, 0.2, -0.6)), rf=k.bfoot(R, -0.05, 1.0), lf=k.bfoot(Lf, -0.2, 0.96), face="pained")
    add(_seq("launch_up", 6, 70, False, _even([hit, launch_up, replace(launch_up, lean=-28)]), cat="reaction"))
    launch_side = k.air(spin=-58, lean=-12, head=(22, 0), rh=k.hand(R, 0.75, 0.15, 0.3, pole=(0.6, 0.3, -0.4)),
                        lh=k.hand(Lf, 0.6, 0.3, 0.45, pole=(0.6, 0.3, -0.4)), rf=k.bfoot(R, 0.55, 0.6), lf=k.bfoot(Lf, 0.3, 0.8), face="pained")
    add(_seq("launch_horizontal", 6, 70, False, _even([hit, launch_side, replace(launch_side, spin=-64)]), cat="reaction"))
    launch_down = k.air(spin=62, lean=10, head=(-20, 0), rh=k.hand(R, 0.1, -0.85, 0.4, pole=(0.5, 0.2, -0.6)),
                        lh=k.hand(Lf, -0.15, -0.8, 0.5, pole=(0.5, 0.2, -0.6)), rf=k.bfoot(R, -0.35, 0.55), lf=k.bfoot(Lf, -0.5, 0.7), face="afraid")
    add(_seq("launch_down", 6, 70, False, _even([hit, launch_down, replace(launch_down, spin=70)]), cat="reaction"))
    # Which way up it lies: on the back, arms flung wide; on the belly, the
    # head turned to the side and the hands by the shoulders.
    face_up = k.lying(face_up=True, face="pained", rh=k.hand(R, -0.12, 0.55, 0.7), lh=k.hand(Lf, -0.12, 0.75, 0.6))
    add(_seq("prone_face_up", 6, 120, True, _cycle([face_up, replace(face_up, head=(-4, 0))]), cat="reaction"))
    face_down = k.lying(face_up=False, face="pained", head=(0, 30), rh=k.hand(R, 0.45, 0.8, 0.4), lh=k.hand(Lf, 0.4, 0.8, 0.45))
    add(_seq("prone_face_down", 6, 120, True, _cycle([face_down, replace(face_down, head=(-3, 30))]), cat="reaction"))
    for name in ("impact", "splat", "ground_bounce", "wall_tech", "wall_tech_jump", "ceiling_tech"):
        add(_seq(name, 6, 60, False, _even([hit, launch, hit]), cat="reaction"))

    def dizzy(ph: float) -> Pose:
        s, c = math.sin(ph), math.cos(ph)
        return k.pose(root=(0.0, -0.02, 0.0), lean=4 * s, side=6 * c, head=(8 * c, 10 * s), rh=k.hand(R, 0.25, -0.15, 0.4, pole=(0.6, 0.2, -0.5)),
                      lh=k.hand(Lf, 0.2, -0.1, 0.45, pole=(0.6, 0.2, -0.5)), rf=k.foot(R, 0.04 * s), lf=k.foot(Lf, -0.04 * s),
                      face="pained" if s > 0 else "afraid")

    add(_seq("dizzy", 8, 100, True, _cycle([dizzy(2 * math.pi * i / 8) for i in range(8)]), view="front_3q", cat="status"))
    asleep = k.lying(face_up=True, blink=1.0)
    add(_seq("sleep_start", 6, 110, False, _even([stand, k.sitting(face="sad", blink=0.0), k.sitting(lean=20, head=(30, 0), blink=1.0), asleep]),
              cat="status"))
    add(_seq("sleep", 8, 130, True, _cycle([asleep, replace(asleep, root=(asleep.root[0], asleep.root[1] - 0.004 * k.H, asleep.root[2]))]),
              cat="status"))
    add(_seq("wake", 6, 100, False, _even([asleep, sit_up, k.crouch(0.15), k.stand(face="surprised")]), cat="status"))
    for name in ("bury_start", "buried", "bury_escape"):
        add(_seq(name, 6, 90, name == "buried", _even([k.crouch(0.35, face="afraid"), k.crouch(0.36, face="afraid")]), cat="status"))
    for name in ("shield_break_launch", "shield_break_fall", "shield_break_collapse", "shield_break_recover"):
        add(_seq(name, 6, 80, False, _even([hit, launch if "launch" in name else (k.crouch(0.3, face="pained") if "collapse" in name else stand)]),
                 cat="status"))
    add(_seq("death", 8, 110, False, _even([hit, k.pose(root=(-0.03, -0.12, 0), spin=-35, head=(20, 0), face="pained"), down_back,
                                            k.lying(face_up=True, blink=1.0)]), cat="reaction"))
    # Dead: one still pose, the last of `death`.
    add(_seq("death_idle", 1, 200, True, _cycle([k.lying(face_up=True, blink=1.0)]), cat="reaction"))
    trip = k.lying(face_up=False, face="pained")
    add(_seq("trip_fall", 6, 80, False, _even([hit, trip]), cat="reaction"))
    add(_seq("trip_land", 6, 80, False, _even([trip, replace(trip, root=(trip.root[0], trip.root[1] - 0.004 * k.H, trip.root[2])), trip]), cat="reaction"))
    add(_seq("trip_idle", 6, 120, True, _cycle([trip, k.lying(face_up=False, face="pained", head=(-4, 0))]), cat="reaction"))
    for name in ("trip_getup", "trip_attack", "trip_roll"):
        add(_seq(name, 6, 80, False, _even([trip, sit_up, stand]), cat="reaction"))

    # ---- held items --------------------------------------------------------------------------
    g = _grip_poses(k, grip)
    item_ready = g["ready"]
    add(_seq("item_hold", 6, 110, True, _cycle([item_ready, replace(item_ready, lean=item_ready.lean + 0.6)]), cat="item"))
    add(_seq("item_grip", 4, 70, False, _even([stand, item_ready]), cat="item"))
    add(_seq("item_hold_crouch", 6, 110, True, _cycle([g["crouch"], replace(g["crouch"], lean=g["crouch"].lean + 0.6)]), cat="item"))
    pick_low = k.crouch(0.3, lean=40, head=(-20, 0), rh=k.hand(R, 0.75, 0.95, 0.15), lh=k.hand(Lf, 0.4, 0.8, 0.3))
    add(_seq("item_pickup", 7, 82, False, _even([stand, pick_low, pick_low, item_ready]), cat="item"))
    add(_seq("pickup", 7, 82, False, out["item_pickup"].keys, cat="item"))
    carry = k.pose(root=(0, -0.01, 0), lean=-6, head=(-6, 0), rh=k.hand(R, 0.4, -0.85, 0.2, pole=(0.6, 0.2, -0.6)),
                   lh=k.hand(Lf, 0.35, -0.83, 0.25, pole=(0.6, 0.2, -0.6)), face="pained")
    add(_seq("item_heavy_pickup", 8, 90, False, _even([stand, k.crouch(0.32, lean=30, rh=k.hand(R, 0.6, 0.95, 0.3), lh=k.hand(Lf, 0.55, 0.95, 0.35)),
                                                       k.crouch(0.15, rh=k.hand(R, 0.45, 0.2, 0.3), lh=k.hand(Lf, 0.4, 0.22, 0.35)), carry]), cat="item"))
    add(_seq("item_heavy_carry", 8, 100, True, _cycle([replace(walk_pose(2 * math.pi * i / 8), hands=carry.hands, lean=-6,
                                                              face=face_channels("pained")) for i in range(8)]), cat="item"))
    add(_seq("item_throw", 10, 54, False, [(0.0, item_ready), (0.35, g["throw_wind"]), (0.55, g["throw_release"]), (0.75, g["throw_follow"]),
                                          (1.0, guard)], cat="item"))
    add(_seq("item_drop", 5, 80, False, _even([item_ready, k.pose(rh=k.hand(R, 0.4, 0.75, 0.2, item=-60), face="surprised"), stand]), cat="item"))
    for name, (wind, hit, follow) in g["swings"].items():
        if name in g["brakes"]:
            # Continue through contact before yielding the front-loaded pose.
            # The release still lands in the Batter window; braking occupies
            # recovery instead of retracting the hand at the moment of impact.
            add(_seq(name, 10, 50, False,
                     [(0., item_ready), (0.18, wind), (0.38, hit),
                      (0.56, follow), (0.72, g["brakes"][name]), (1., item_ready)], cat="item"))
        elif grip in ("blade", "two_handed", "staff", "tool", "shield"):
            # The runtime drives an active move by normalized phase. Load
            # before the registered Batter's active window and deliver the
            # strike within it, retaining each row's public frame budget.
            add(_seq(name, 10, 50, False,
                     [(0., item_ready), (0.18, wind), (0.38, hit),
                      (0.56, follow), (1., item_ready)], cat="item"))
        else:
            strike(name, wind, hit, follow, start=item_ready, end=item_ready, cat="item", frames=10, ms=50)
    for variant in g["variants"]:
        add(variant)

    # ---- talk, emotes and social -------------------------------------------------------------
    def talk_keys(face: str) -> List[Tuple[float, Pose]]:
        vs = ("a", "rest", "e", "o", "m", "a")
        poses = []
        for i, v in enumerate(vs):
            g = (0.0, 0.5, 1.0, 0.75, 0.25, 0.0)[i]
            poses.append(k.pose(lean=-1 + g, head=((-1) ** i * 2.0, 0), rh=k.hand(R, 0.12 + 0.4 * g, 0.88 - 0.55 * g, 0.12 + 0.05 * g,
                                                                                 pole=(0.4, 0.4, -0.6)),
                                face=face, vis=v, open_right=g))
        return _cycle(poses)

    add(_seq("talk", 6, 100, True, talk_keys("neutral"), view="front_3q", cat="social"))
    for emo in ("happy", "angry", "sad", "afraid", "surprised", "smug", "pained", "determined"):
        add(_seq(f"talk_{emo}", 6, 100, True, talk_keys(emo), view="front_3q", cat="social"))
    add(_seq("interact", 6, 90, False, _even([stand, k.pose(root=(0.02, -0.02, 0), lean=12, rh=k.hand(R, 0.9, 0.4, 0.1, pole=(0.3, 0.6, -0.4)),
                                                            face="neutral", open_right=1.0), stand]), view="front_3q", cat="social"))

    def tidy_surface(reach: float, raised: float = 0.0) -> Pose:
        return k.pose(
            lean=13, head=(26, 0),
            rh=k.hand(R, reach, 0.20 - raised, -0.18, wrist=-38),
            lh=k.hand(Lf, 0.62, 0.20, 0.24, wrist=-32),
            rf=k.foot(R, 0.08), lf=k.foot(Lf, -0.10),
            open_right=1.0, open_left=0.8,
        )

    add(_seq("tidy_surface", 16, 80, True, [
        (0.0, tidy_surface(0.49)),
        (0.33, tidy_surface(0.87)),
        (0.55, tidy_surface(0.53)),
        (0.79, tidy_surface(0.76, 0.12)),
        (1.0, tidy_surface(0.49)),
    ], view="side", cat="social"))

    def repair_receiver(reach: float, height: float, turn: float) -> Pose:
        return k.pose(
            lean=11, head=(22, 0),
            rh=k.hand(R, reach, height, -0.18, wrist=turn),
            lh=k.hand(Lf, 0.72, 0.25, 0.12, wrist=-30),
            rf=k.foot(R, 0.07), lf=k.foot(Lf, -0.11),
            open_right=0.35, open_left=0.8,
        )

    add(_seq("repair_receiver", 22, 100, True, [
        (0.0, repair_receiver(0.72, 0.15, -14)),
        (0.13, repair_receiver(0.74, 0.15, 17)),
        (0.29, repair_receiver(0.72, 0.15, -9)),
        (0.46, repair_receiver(0.74, 0.16, 18)),
        (0.64, repair_receiver(0.58, 0.26, -18)),
        (0.83, repair_receiver(0.58, 0.26, -18)),
        (1.0, repair_receiver(0.72, 0.15, -14)),
    ], view="side", cat="social"))

    sample = k.crouch(0.19, lean=27, head=(32, 0),
                      rh=k.hand(R, 0.76, 0.74, 0.13), open_right=1.0)
    examine = k.pose(lean=3, head=(20, 0), rh=k.hand(R, 0.48, -0.09, 0.17),
                     lh=k.hand(Lf, 0.26, 0.18, 0.35), open_right=0.3)
    add(_seq("inspect_mineral", 36, 100, True, [
        (0.0, stand), (0.16, sample), (0.28, sample), (0.45, examine),
        (0.76, replace(examine, head=(12, 0))), (0.89, examine), (1.0, stand),
    ], view="side", cat="social"))

    def watch_line(tilt: float, wrist: float) -> Pose:
        return k.pose(lean=5, head=(tilt, 0),
                      rh=k.hand(R, 0.58, 0.24, 0.02, wrist=wrist),
                      lh=k.hand(Lf, 0.35, 0.57, 0.16),
                      rf=k.foot(R, 0.07), lf=k.foot(Lf, -0.10), open_right=0.28)

    add(_seq("tend_fishing_line", 40, 110, True, [
        (0.0, watch_line(9, 2)), (0.32, watch_line(16, 2)),
        (0.53, watch_line(9, -8)), (0.73, watch_line(3, 1)),
        (1.0, watch_line(9, 2)),
    ], view="side", cat="social"))
    hips = dict(rh=k.hand(R, 0.05, 0.42, 0.5, pole=(1.0, 0.0, 0.2)), lh=k.hand(Lf, 0.05, 0.42, 0.5, pole=(1.0, 0.0, 0.2)))
    add(_seq("taunt", 8, 100, False, _even([stand, k.pose(lean=-8, head=(-14, 0), face="happy", vis="a", **hips),
                                            k.pose(lean=-10, head=(-16, 0), face="smug", **hips), stand]), view="front_3q", cat="emote"))
    add(_seq("entrance", 8, 100, False, _even([k.pose(root=(-0.05, 0, 0), rf=k.foot(R, -0.2, 0.1)), walk_pose(0.0),
                                               k.pose(rh=k.hand(R, 0.3, -0.9, 0.35, pole=(0.7, 0, -0.4)), face="happy", vis="a", open_right=1.0)]),
              view="front_3q", cat="emote"))
    cheer = k.pose(root=(0, 0.06, 0), lean=-6, head=(-16, 0), rh=k.hand(R, 0.15, -0.97, 0.35, pole=(0.7, 0, -0.4)),
                   lh=k.hand(Lf, 0.1, -0.97, 0.4, pole=(0.7, 0, -0.4)), rf=k.bfoot(R, 0.05, 0.95, toe=30), lf=k.bfoot(Lf, -0.05, 0.95, toe=30),
                   face="happy", vis="a")
    lift = k.pose(lean=-2, head=(-8, 0), rh=k.hand(R, 0.75, 0.1, 0.3, pole=(0.6, 0.2, -0.6)), lh=k.hand(Lf, 0.7, 0.12, 0.35, pole=(0.6, 0.2, -0.6)),
                  face="happy", vis="e")
    add(_seq("celebrate", 10, 80, False, [(0.0, stand), (0.18, k.crouch(0.1, face="happy")), (0.34, lift), (0.5, cheer), (0.66, cheer), (0.82, lift),
                                          (1.0, stand)], view="front_3q", cat="emote"))
    fist = k.pose(lean=-4, rh=k.hand(R, 0.25, -0.95, 0.15, pole=(0.7, 0, -0.4)), face="happy", vis="e")
    add(_seq("victory", 8, 100, False, _even([stand, k.crouch(0.06, face="determined"), fist, fist]), view="front_3q", cat="emote"))
    add(_seq("victory_hold", 4, 150, True, _cycle([fist, replace(fist, lean=-5)]), view="front_3q", cat="emote"))
    slump = k.pose(root=(0, -0.01, 0), lean=12, head=(28, 0), rh=k.hand(R, 0.05, 0.95, 0.1), lh=k.hand(Lf, 0.05, 0.95, 0.12), face="sad")
    add(_seq("loss", 6, 140, True, _cycle([slump, replace(slump, lean=13)]), view="front_3q", cat="emote"))
    add(_seq("sit_down", 5, 120, False, _even([stand, k.crouch(0.14, lean=20), k.sitting()]), view="front_3q", cat="social"))
    add(_seq("sit_idle", 6, 140, True, _cycle([k.sitting(), k.sitting(lean=5, head=(3, 0))]), view="front_3q", cat="social"))
    add(_seq("sit", 5, 120, True, out["sit_idle"].keys, view="front_3q", cat="social"))
    add(_seq("stand_up", 5, 100, False, _even([k.sitting(), k.crouch(0.14, lean=24), stand]), view="front_3q", cat="social"))

    # Keep the feet on the floor. Move the hips back above the stool.
    chair_feet = dict(rf=k.foot(R, 0.34, 0.0, 0.08), lf=k.foot(Lf, 0.25, 0.0, 0.07))
    chair = k.sitting(root=(-0.12, -0.23, 0.0), **chair_feet)
    lower = k.crouch(0.13, root=(-0.06, -0.13, 0.0), lean=16, **chair_feet)
    listen = k.sitting(root=(-0.12, -0.23, 0.0), lean=8, head=(3, 0), **chair_feet)
    add(_seq("chair_sit_down", 6, 100, False, _even([stand, lower, chair]), view="front_3q", cat="social"))
    add(_seq("chair_sit_idle", 12, 150, True, _cycle([chair, listen, chair]), view="front_3q", cat="social"))
    speech = talk_keys("neutral")
    add(_seq("chair_talk", 6, 100, True, [
        (t, replace(chair, hands={**chair.hands, R: key.hands[R]}, face=key.face,
                    head=key.head, extra=key.extra)) for t, key in speech
    ], view="front_3q", cat="social"))
    # The front view lets the eyes look back over the shoulder.
    glance = k.sitting(root=(-0.12, -0.23, 0.0), side=-8, head=(-4, -12),
                       face="look_right", **chair_feet)
    add(_seq("chair_look_back", 6, 150, True,
             _cycle([glance, replace(glance, head=(-2, -10))]), view="front", cat="social"))
    awake = k.lying(face_up=True, blink=0.0, head=(12, -8))
    add(_seq("lie_awake", 6, 150, True, _cycle([awake, replace(awake, head=(10, -8))]), cat="social"))
    add(_seq("lie_talk", 6, 100, True, [
        (t, replace(awake, face=key.face, head=(12 + key.head[0], -8))) for t, key in speech
    ], cat="social"))
    add(_seq("chair_stand_up", 6, 100, False, _even([chair, lower, stand]), view="front_3q", cat="social"))
    reach = k.sitting(root=(-0.12, -0.23, 0.0), rh=k.hand(R, .86, .43, .25, pole=(.7, .4, -.4)),
                      head=(5, 0), **chair_feet)
    # The mouth of a large cartoon head is lower, near the shoulder.
    to_mouth = (.46, -.13, .02) if k.low_guard else (.33, -.43, .10)
    bite = k.sitting(root=(-0.12, -0.23, 0.0), rh=k.hand(R, *to_mouth, pole=(.75, .38, -.5)),
                     head=(10, 0), vis="a", **chair_feet)
    chew = k.sitting(root=(-0.12, -0.23, 0.0), rh=k.hand(R, .55, .56, .17), head=(4, 0), **chair_feet)
    add(_seq("chair_bite", 18, 100, False, [
        (0.0, chair), (.19, reach), (.41, bite), (.52, bite),
        (.67, chew), (.8, replace(chew, head=(8, 0))), (1.0, chair),
    ], view="front_3q", cat="social"))
    add(_seq("think", 6, 140, True, _cycle([k.pose(head=(8, 6), rh=k.hand(R, 0.38, -0.05, -0.1, pole=(0.5, 0.6, -0.4)),
                                                   lh=k.hand(Lf, 0.35, 0.45, -0.1), face="look_up"),
                                            k.pose(head=(9, 8), rh=k.hand(R, 0.38, -0.06, -0.1, pole=(0.5, 0.6, -0.4)),
                                                   lh=k.hand(Lf, 0.35, 0.45, -0.1), face="look_up")]), view="front_3q", cat="social"))

    # A long neck puts the face where the hand is, so the hand goes out from it.
    aside = max(0.0, min(1.0, (k.fig.spec.body.neck - 1.2) / 1.4))

    def wave(ph: float) -> Pose:
        s = math.sin(ph)
        return k.pose(lean=-2, head=(-4, 0), rh=k.hand(R, 0.3 - 0.45 * aside, -0.75 + 0.15 * aside, 0.45 + 0.30 * aside + 0.12 * s, pole=(0.8, 0.3, -0.3)), face="happy", vis="rest" if s < 0 else "e",
                      open_right=1.0)

    add(_seq("wave", 8, 90, True, _cycle([wave(2 * math.pi * i / 8) for i in range(8)]), view="front_3q", cat="social"))

    # At ease with a thing in the hand. ``item_hold`` is the ready stance, for
    # a foe; these are the idle, the walk, the talk and the wave of a person who
    # holds a thing. The fist stays closed on it and it stays still. The game
    # draws them for a body with an item in its hand (``holding_row`` in
    # ``ambition_sprite_sheet``), and the free hand does what a hand does.
    def eased(pose: Pose, **move) -> Pose:
        fwd, down, out_, pitch = ITEM_AT_EASE[grip]
        held = k.hand(R, fwd + move.get("fwd", 0.0), down + move.get("down", 0.0), out_, pole=(0.45, 0.45, -0.7),
                      item=pitch + pose.lean)
        extra = {n: v for n, v in pose.extra.items() if n != "open_right"}
        return replace(pose, hands={**pose.hands, "right": held}, extra=extra)

    def other_hand(pose: Pose) -> Pose:
        """The gesture of the right hand, made with the left one."""
        rh = pose.hands["right"]
        flip = lambda v: (-v[0], v[1], v[2])
        extra = {("open_left" if n == "open_right" else n): v for n, v in pose.extra.items()}
        return replace(pose, hands={**pose.hands, "left": replace(rh, at=flip(rh.at), pole=flip(rh.pole))}, extra=extra)

    add(_seq("item_idle", 8, 120, True, [(t, eased(p)) for t, p in out["idle"].keys], view="front_3q", cat="item"))
    add(_seq("item_walk", 8, 100, True, [(t, eased(p, fwd=0.05 * math.sin(math.tau * t))) for t, p in out["walk"].keys],
             view=out["walk"].view, cat="item"))
    for name in ("run", "sprint"):
        add(replace(out[name], name=f"item_{name}", category="item",
                    keys=[(t, eased(p, fwd=0.07 * math.sin(math.tau * t))) for t, p in out[name].keys]))
    # Near a foe: the ready stance (``item_hold``), carried forward in short steps.
    ready = item_ready.hands["right"]
    add(replace(out["fight_walk"], name="item_fight_walk", category="item",
                keys=[(t, replace(p, hands={**p.hands, "right": ready})) for t, p in out["fight_walk"].keys]))
    for name in ("talk", "wave"):
        clip = out[name]
        add(replace(clip, name=f"item_{name}", keys=[(t, eased(other_hand(p))) for t, p in clip.keys], category="item"))

    add(_seq("point", 6, 90, False, _even([stand, k.pose(lean=4, rh=k.hand(R, 0.97, -0.15, 0.05, pole=(0.3, 0.8, -0.2), wrist=-3), face="determined",
                                                         vis="a"), k.pose(lean=4, rh=k.hand(R, 0.97, -0.15, 0.05, wrist=-3))]), view="front_3q", cat="social"))
    add(_seq("nod", 6, 90, False, _even([stand, k.pose(head=(16, 0), face="happy"), stand, k.pose(head=(12, 0), face="happy"), stand]),
              view="front_3q", cat="social"))
    shrug = k.pose(head=(-4, 8), rh=k.hand(R, 0.35, 0.35, 0.55, pole=(0.9, 0.4, -0.1)), lh=k.hand(Lf, 0.35, 0.35, 0.55, pole=(0.9, 0.4, -0.1)),
                   face="smug", open_right=1.0, open_left=1.0)
    add(_seq("shrug", 6, 100, False, _even([stand, shrug, shrug, stand]), view="front_3q", cat="social"))
    add(_seq("laugh", 8, 80, True, _cycle([k.pose(lean=-8, head=(-14, 0), face="happy", vis="a", **hips),
                                           k.pose(lean=6, head=(6, 0), face="happy", vis="e", **hips)]), view="front_3q", cat="emote"))
    add(_seq("cry", 8, 110, True, _cycle([k.pose(lean=14, head=(24, 0), rh=k.hand(R, 0.35, -0.12, -0.15, pole=(0.5, 0.6, -0.4)),
                                                 lh=k.hand(Lf, 0.35, -0.1, -0.12, pole=(0.5, 0.6, -0.4)), face="sad", vis="o", open_right=1.0, open_left=1.0),
                                          k.pose(lean=15, head=(26, 0), rh=k.hand(R, 0.35, -0.12, -0.15, pole=(0.5, 0.6, -0.4)),
                                                 lh=k.hand(Lf, 0.35, -0.1, -0.12, pole=(0.5, 0.6, -0.4)), face="sad", open_right=1.0, open_left=1.0)]), view="front_3q", cat="emote"))
    add(_seq("angry", 6, 100, True, _cycle([k.pose(lean=6, head=(-6, 0), face="angry", vis="e", **hips),
                                            k.pose(lean=7, head=(-7, 0), face="angry", vis="a", **hips)]), view="front_3q", cat="emote"))
    add(_seq("scared", 6, 80, True, _cycle([k.crouch(0.08, lean=-10, rh=k.hand(R, 0.5, -0.1, 0.1, pole=(0.5, 0.6, -0.4)),
                                                     lh=k.hand(Lf, 0.45, 0.0, 0.05, pole=(0.5, 0.6, -0.4)), face="afraid", open_right=1.0, open_left=1.0),
                                            k.crouch(0.09, lean=-11, rh=k.hand(R, 0.5, -0.12, 0.1, pole=(0.5, 0.6, -0.4)),
                                                     lh=k.hand(Lf, 0.45, -0.02, 0.05, pole=(0.5, 0.6, -0.4)), face="afraid", open_right=1.0,
                                                     open_left=1.0)]), view="front_3q",
              cat="emote"))
    add(_seq("happy", 6, 100, True, _cycle([k.pose(root=(0, 0.01, 0), face="happy", vis="a"), k.pose(face="happy")]), view="front_3q", cat="emote"))
    pat = k.crouch(0.22, lean=24, rh=k.hand(R, 0.9, 0.75, 0.1), face="happy", open_right=1.0)
    add(_seq("pet", 8, 125, True, _cycle([pat, k.crouch(0.22, lean=24, rh=k.hand(R, 0.8, 0.72, 0.1), face="happy", open_right=1.0)]), view="front_3q",
              cat="social"))
    add(_seq("petted", 6, 120, True, _cycle([k.pose(head=(10, 8), face="happy"), k.pose(head=(12, 10), face="happy", blink=1.0)]), view="front_3q",
              cat="social"))
    add(_seq("bark", 4, 80, False, _even([stand, k.pose(lean=8, head=(-8, 0), face="angry", vis="a"), stand]), view="front_3q", cat="social"))
    if fig.spec.motion_profile == "inventor":
        from .inventor_motion import apply_profile

        apply_profile(k, out)
    if fig.species == "tortoise":
        from .tortoise import elder_posture
        out = elder_posture(fig, out)
    return with_combat_turns(out)


#: The view the sprite sheet draws a row from, when the clip does not say.
DEFAULT_VIEW = "side"


def _frame_times(clip: Clip) -> List[float]:
    n = clip.frames
    return [i / n for i in range(n)] if clip.loop else [i / max(1, n - 1) for i in range(n)]


def pose_at(clip: Clip, t: float, rest: RestFrame) -> Pose:
    """The pose at ``t`` (keys eased in and out)."""
    keys = clip.keys
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            u = u * u * (3 - 2 * u)
            return blend(a, b, u, rest, item_arc=bool(clip.turn))
    return keys[-1][1]


def _default_of(name: str) -> float:

    return 1.0 if name in ("near_hand_vis", "far_hand_vis") else face_channel_default(name)


#: The most a forearm may turn between two frames (degrees): past it a
#: motion pops instead of moving (``pose_audit``'s frame-pop rule).
MAX_TURN_PER_FRAME = 112.0


def with_rest_hands(clip, pose, fig):
    """Apply the same empty-hand art policy in both motion compilers."""
    if fig.spec.body.rest_hand_style != "graceful":
        return pose
    quiet = clip.category in ("idle", "social") or clip.name in ("walk", "crouch")
    return replace(pose, extra={"relaxed_right":float(quiet),
                                "relaxed_left":float(quiet), **pose.extra})


def _solve_frames(clip: Clip, solver: ViewSolver) -> List[dict]:
    solver.reset()
    stage = bool(clip.turn) and solver.view.key in ("side", "front_3q", "back_3q")
    # An axial view hides the forward motion of a standing knee. The fixed
    # screen-space limb lengths convert a small breathing bob into sideways
    # knee flexion. Keep the drawn stance for quiet idle clips with no foot
    # choreography. The head and face still move; locomotion and deliberate
    # crouches keep their normal foot targets.
    axial_idle = (clip.category == "idle" and clip.loop and abs(solver.view.s) < 1e-6
                  and all(not p.feet and not p.spin and not p.root[0] and not p.root[2]
                          for _, p in clip.keys))
    poses = [pose_at(clip, t, solver.rest) for t in _frame_times(clip)]
    if axial_idle:
        poses = [replace(p, root=(0.0, 0.0, 0.0)) for p in poses]
    poses = [with_rest_hands(clip,p,solver.fig) for p in poses]
    if clip.loop:
        # A loop's first frame follows its last. Seed the paint-order
        # hysteresis from one full cycle, not from the rest drawing's order:
        # a near tie at frame 0 otherwise keeps the drawing's order and
        # flips at the seam. Only the depth order carries over.
        for p in poses:
            solver.solve(p, stage=stage, rest_legs=axial_idle, defer_cloth=True)
        solver.reset(depth=False)
    frames = [solver.solve(p, stage=stage, rest_legs=axial_idle, defer_cloth=True) for p in poses]
    # A leg keeps one bend through a clip (its knee does not flip sides as
    # the foot passes under the hip): the side most frames clearly want. An
    # arm's side is read from its drawn elbow, frame by frame.
    for pre, votes in solver.votes.items():
        if not pre.endswith("_foot"):
            continue
        weight = sum(m if b > 0 else -m for b, m in votes)
        side = 1.0 if weight >= 0 else -1.0
        for f in frames:
            if f"{pre}_bend" in f:
                if axial_idle:
                    leg = solver.legs[pre]
                    for key in ("x", "lift", "pitch"):
                        f[f"{pre}_{key}"] = float(leg[f"rest_{key}"])
                    f[f"{pre}_bend"] = float(leg["bend"])
                else:
                    f[f"{pre}_bend"] = side
    for f in frames:
        solver.finish_cloth(f)
    for pre in ("near_hand", "far_hand"):
        key, ikey = f"{pre}_wrist", f"{pre}_item"
        if any(f.get(key) or ikey in f for f in frames):
            rest = solver.rest_world[solver.chains[pre]["end"]].angle
            natural, grip = family_of(solver.fig.spec).wrist, f"{pre.removesuffix('_hand')}_grip"
            if natural is not None:
                for f in frames:
                    f[grip] = 0.0
            for f in frames:
                follow = _world(pre, f, solver)[0]
                if ikey in f:
                    # The hand turns so the item points where the pose says,
                    # as far as a wrist bends.
                    want = rest + f[ikey] + ITEM_REST
                    bend = max(-WRIST_LIMIT, min(WRIST_LIMIT, (want - follow + 180.0) % 360.0 - 180.0))
                    if natural is not None:
                        # The wrist bends as a wrist does, and the item turns
                        # in the fist for the rest of the angle.
                        bent = max(-natural, min(natural, bend))
                        f[grip], bend = bend - bent, bent
                    f[f"{pre}_pitch"] = follow + bend
                else:
                    f[f"{pre}_pitch"] = follow + f.get(key, 0.0)
        for f in frames:
            f.pop(key, None)
    for f in frames:
        if f.get("near_hand_two"):
            _close_other_hand(f, solver)
        for k in ("near_hand_item", "far_hand_item", "near_hand_two", "far_hand_two"):
            f.pop(k, None)
    return frames


#: How far a wrist turns a hand off its forearm's line (degrees). The game
#: holds every item ACROSS the fist (forward and 24 deg up with the arm
#: hanging), so a gun aimed down an outstretched arm needs the fist turned
#: about 110 deg; the limit allows it (inside ``pose_audit``'s 115). An item
#: class held along the forearm (a gun's barrel) would need a per-item rest
#: angle in the runtime instead.
WRIST_LIMIT = 112.0


def _close_other_hand(frame: dict, solver: ViewSolver) -> None:
    """A two-handed grip: the far hand closes on the item ``near_hand_two``
    px along it from the near grip, its fist turned as the near one is."""
    probe = {k: {"const": v} for k, v in frame.items() if not k.endswith(("_item", "_two"))}
    solver._probe.data["clips"]["probe"] = {"loop": False, "frames": 1, "duration_ms": 100, "channels": probe}
    world, _ = solver._probe.solve("probe", 0.0)
    rest = solver.rest_world
    near_end, far_end = solver.chains["near_hand"]["end"], solver.chains["far_hand"]["end"]
    turn = world["near_grip"].angle - rest["near_grip"].angle
    # The held art follows the solved hand, including its wrist limit.
    # Closing on the requested angle would detach the other fist whenever
    # that requested item direction exceeded the near wrist's reach.
    theta = math.radians(turn - ITEM_REST)
    d = (math.cos(theta), math.sin(theta))
    g = world["near_grip"].origin
    chain = solver.chains["far_hand"]
    shoulder = world[chain["upper"]].origin
    reach = 0.97 * (solver.bone_len[chain["upper"]] + solver.bone_len[chain["lower"]])
    # The far hand takes the handle where it comes nearest its shoulder,
    # behind the near hand (toward the pommel) when it can, a hand apart at
    # least and no further than the grip allows.
    span = frame["near_hand_two"]
    s = (shoulder[0] - g[0]) * d[0] + (shoulder[1] - g[1]) * d[1]
    s = max(-span, min(span, s))
    if abs(s) < 0.55 * span:
        s = -0.55 * span if s <= 0.0 else 0.55 * span
    target_grip = (g[0] + s * d[0], g[1] + s * d[1])
    off = (rest["far_grip"].origin[0] - rest[far_end].origin[0], rest["far_grip"].origin[1] - rest[far_end].origin[1])
    r = math.radians(turn)
    off = (off[0] * math.cos(r) - off[1] * math.sin(r), off[0] * math.sin(r) + off[1] * math.cos(r))
    wrist = (target_grip[0] - off[0], target_grip[1] - off[1])
    gap = math.dist(wrist, shoulder)
    if gap > reach:
        wrist = (shoulder[0] + (wrist[0] - shoulder[0]) * reach / gap, shoulder[1] + (wrist[1] - shoulder[1]) * reach / gap)
    cx, gy = float(solver.frame["center_x"]), float(solver.frame["ground_y"])
    frame["far_hand_x"] = wrist[0] - cx
    frame["far_hand_y"] = wrist[1] - gy
    # The far fist turns with the near one, as far as its own wrist allows
    # (its forearm read with the hand where it now is).
    follow = _world("far_hand", frame, solver)[0]
    want = rest[far_end].angle + turn
    bend = max(-WRIST_LIMIT, min(WRIST_LIMIT, (want - follow + 180.0) % 360.0 - 180.0))
    natural = family_of(solver.fig.spec).wrist
    if natural is not None:
        bent = max(-natural, min(natural, bend))
        frame["far_grip"], bend = bend - bent, bent
    frame["far_hand_pitch"] = follow + bend


def _largest_turn(clip: Clip, frames: List[dict], solver: ViewSolver) -> float:
    worst = 0.0
    for pre in ("near_hand", "far_hand"):
        angles = [_world(pre, f, solver)[1] for f in frames]
        pairs = list(zip(angles, angles[1:])) + ([(angles[-1], angles[0])] if clip.loop else [])
        for a, b in pairs:
            worst = max(worst, abs((b - a + 180.0) % 360.0 - 180.0))
    return worst


def solve_clip(clip: Clip, solver: ViewSolver) -> dict:
    """One clip as a ``RigDocument`` clip: a key per frame for every channel.

    A clip whose forearms would turn more than ``MAX_TURN_PER_FRAME`` between
    frames (a spin, a fast swing) is sampled with more frames over the same
    time, so it moves rather than pops."""
    from ..authoring.rig_clip_keys import const, keys as loop_keys, shot

    frames = _solve_frames(clip, solver)
    tries = 0
    worst = _largest_turn(clip, frames, solver)
    while worst > MAX_TURN_PER_FRAME and tries < 3:
        total = clip.frames * clip.ms
        n = clip.frames + max(2, clip.frames // 2)
        finer = replace(clip, frames=n, ms=max(16, int(round(total / n))))
        finer_frames = _solve_frames(finer, solver)
        finer_worst = _largest_turn(finer, finer_frames, solver)
        tries += 1
        if finer_worst < worst:
            clip, frames, worst = finer, finer_frames, finer_worst
    names = sorted(set().union(*frames))
    channels = {}
    for name in names:
        default = _default_of(name) if name.endswith("_vis") else None
        vals = [f.get(name, default) for f in frames]
        known = [v for v in vals if v is not None]
        vals = [v if v is not None else known[0] for v in vals]
        if max(vals) - min(vals) < 1e-6:
            channels[name] = const(vals[0])
        elif is_face_swap_channel(name) or name.startswith("depth_group."):
            # Complete replacement drawings and paint order are discrete, not glows.
            # Use the exact frame clock (not rounded key times): a hold at
            # a rounded-up timestamp would otherwise delay a swap a frame.
            channels[name] = {"keys": [[t, v, "hold"] for t, v in zip(_frame_times(clip), vals)]}
        else:
            ease = "linear" if name.endswith(("_bend", "_vis")) else "smooth"
            channels[name] = (loop_keys(vals, ease=ease) if clip.loop else shot(vals, ease=ease))
    if (solver.fig.spec.body.rest_hand_style == "graceful" or
        (solver.fig.spec.motion_profile == "inventor" and any(
            "relaxed_right" in pose.extra or "relaxed_left" in pose.extra for _, pose in clip.keys))):
        # The social hand drawings replace one another. Keep their exact
        # frame clock, so the hand never cross-fades or swaps a frame late.
        discrete = {f"{side}_{shape}_vis" for side in ("near", "far")
                    for shape in ("hand", "hand_open", "hand_relaxed")}
        discrete.add("inventor_spark_vis")
        for name in discrete:
            track = channels.get(name, {})
            if "keys" in track:
                track["keys"] = [[t, key[1], "hold"]
                                 for t, key in zip(_frame_times(clip), track["keys"])]
    result = {"loop": clip.loop, "frames": clip.frames, "duration_ms": clip.ms, "channels": channels}
    if clip.facing_cycle:
        from .combat_turn import publish_facing_cycle
        result['publish_facing_cycle']=publish_facing_cycle(clip)
    if clip.turn:
        result["publish_turn"] = [list(key) for key in clip.turn]
    if clip.contacts:
        result["contact_cues"] = [cue.to_dict() for cue in clip.contacts]
    return result


def _world(pre: str, frame: dict, solver: ViewSolver) -> Tuple[float, float]:
    """(the world angle of the hand following its forearm, the forearm's
    world angle) in this frame."""
    chain = solver.chains[pre]
    bones = {b["name"]: b for b in solver.doc["bones"]}
    rel = float(bones[chain["end"]]["rest_angle"])
    probe = {k: {"const": v} for k, v in frame.items() if not k.endswith(("_wrist", "_pitch")) or "foot" in k}
    solver._probe.data["clips"]["probe"] = {"loop": False, "frames": 1, "duration_ms": 100, "channels": probe}
    world, _ = solver._probe.solve("probe", 0.0)
    a = world[chain["lower"]].angle
    return a + rel, a


def coat_motion(clips: Mapping[str, dict], view: View, doc: dict) -> None:
    """Animate waist-hung coat panels, not the legs under them.

    Overlay authors use near_coat/far_coat, with an optional child hem.
    Use one secondary-motion policy for Fia and other tailored coats.
    """
    from ..authoring.secondary_motion import lagged_rotation_track

    parents = {b["name"]: b["parent"] for b in doc["bones"]}
    panels = [side for side in ("near", "far")
              if parents.get(f"{side}_coat") == "torso"]
    if not panels:
        return
    strength = .30 + .70 * abs(view.s)
    for name, clip in clips.items():
        travel = 15.0 if name in {"run", "dash", "sprint", "item_run", "item_sprint"} else 6.0 if name in {"walk", "item_walk", "fight_walk"} else 0.0
        settle = name in {"land", "land_light", "land_hard", "land_recovery", "hurt", "walk_stop", "run_stop"}
        for side in panels:
            bone = f"{side}_coat"
            delay = .19 if side == "far" else .16
            clip["channels"][bone] = lagged_rotation_track(
                clip, {"torso": .40, "pelvis": .30, "root_y": 2.3 * strength},
                response_seconds=delay, limit=20.0, bias=travel * strength,
                rest_drivers={"torso": -.65, "pelvis": -.50}, rest_limit=12.0,
                settle_end=settle)
            hem = f"{bone}_hem"
            if parents.get(hem) == bone:
                clip["channels"][hem] = lagged_rotation_track(
                    clip, {bone: .85, "torso": .30, "root_y": 1.4 * strength},
                    response_seconds=delay * 1.35, limit=9.0, bias=travel * .30 * strength,
                    settle_end=settle)


def library_clips(fig: Figure, view: View, doc: dict, names: Optional[Sequence[str]] = None, *, grip: str = "blade",
                  library: Optional[Mapping[str, Clip]] = None) -> Dict[str, dict]:
    """Every clip of the library (or ``names``) solved for one view's rig,
    the item clips posed for ``grip``. ``library`` is ``build_library(fig,
    grip)`` when the caller already built it (one per figure, not one per view)."""
    from .rig import PX_PER_CM

    lib = build_library(fig, grip) if library is None else library
    solver = ViewSolver(fig, view, doc, PX_PER_CM)
    clips = {name: solve_clip(c, solver) for name, c in lib.items() if names is None or name in names}
    coat_motion(clips, view, doc)
    return clips


#: The grounded rows a fighter draws three-quarter on (Jon, 2026-12-14:
#: characters drawn 3/4 read better on screen). Standing, walking, crouching,
#: guarding, landing and the grounded flinches. Sprint, dash, the turnaround
#: (a pivot reads in profile), the attacks (each has its own turn track),
#: aerials, rolls and the ledge stay side-on.
THREE_QUARTER_GROUNDED = frozenset({
    "fight_idle", "idle_side", "walk", "fight_walk", "walk_stop",
    "crouch", "crouch_start", "crouch_end", "crouch_walk",
    "block", "parry", "shield_raise", "shield_hold", "shield_hit", "shield_release", "spot_dodge",
    "land", "land_light", "land_hard", "jump_squat",
    "hit", "hit_high", "hit_mid", "hit_low", "hurt",
    "teeter", "teeter_start", "grab_hold", "pickup",
})


def quarter_stance(pose, airborne: bool = False):
    """``pose`` restaggered for a front-quarter camera (eve_sculpted's rule).

    Seen from the front quarter, a near forward foot projects onto the far rear
    foot and the legs read as crossed. A grounded pose whose right (near) foot
    leads takes the opposite stagger: near foot behind, far foot forward, a
    little narrower. A pose whose feet are not both planted, or not both in
    the air, is returned unchanged."""
    feet = getattr(pose, "feet", None) or {}
    if set(feet) != {"right", "left"}:
        return pose
    right, left = feet["right"], feet["left"]
    if right.body != left.body or right.body != airborne:
        return pose
    if right.at[2] <= left.at[2]:
        return pose
    factor = 1.0 if airborne else 0.80
    width = 1.0 if airborne else 0.70
    return replace(pose, feet={
        "right": replace(right, at=(right.at[0] * width, left.at[1], left.at[2] * factor), toe=left.toe, roll=left.roll),
        "left": replace(left, at=(left.at[0] * width, right.at[1], right.at[2] * factor), toe=right.toe, roll=right.roll),
    })


def three_quarter_grounded(library: Mapping[str, Clip], view: str = "front_3q") -> Dict[str, Clip]:
    """``library`` with its side-on :data:`THREE_QUARTER_GROUNDED` rows drawn
    from ``view`` instead, their planted feet restaggered for it
    (:func:`quarter_stance`). Timings are unchanged."""
    out = dict(library)
    for name, c in library.items():
        if name in THREE_QUARTER_GROUNDED and c.view == "side":
            out[name] = replace(c, view=view, keys=[(t, quarter_stance(p)) for t, p in c.keys])
    return out


def publish_views(fig: Figure, library: Optional[Mapping[str, Clip]] = None) -> Dict[str, str]:
    """The view the sprite sheet draws each clip from. A clip's view does not
    depend on the grip its items are posed for."""
    return {name: c.view for name, c in (build_library(fig) if library is None else library).items()}


__all__ = ["GRIPS", "THREE_QUARTER_GROUNDED", "WEAPON_VARIANT_GRIPS", "Clip", "Kit", "build_library", "library_clips", "pose_at", "publish_views", "quarter_stance", "solve_clip", "three_quarter_grounded"]
