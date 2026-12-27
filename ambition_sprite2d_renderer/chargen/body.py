"""A spec's body in 3D: its joints at rest, its lofts and its face anchors.

Everything is in centimetres in the body frame of ``geometry`` (``l`` is the
character's left, ``y`` is down from the ground, ``z`` is forward). The rest
pose stands straight with the arms hanging a little away from the body, the
elbows a little bent and the knees a little forward, so that every view's IK
branch (which way an elbow or a knee bends) is read from the drawing.

Proportions are adult (about 7.5 heads tall). Two rulings are structural here
(Jon, 2026-10-12/13): no big eyes on a human, and a man's chest never reads as
a bust; a man's chest is as wide as the shoulders and tapers to the waist, and
only a woman's torso carries the (modest) ``bust`` bump.

The spec's family (``family.py``) gives the proportions the body numbers
multiply (``Proportions``): the standard family's are the constants of this
module.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Dict, Optional, Tuple

from .family import face_construction, family_of
from .bust import BustVolume
from .neck import neck_and_girdle
from .geometry import Loft, RingKey, Vec3, add3, gauss, norm3, scale3, wrap180
from .spec import CharacterSpec
from .species import HEAD_SCALE, HeadModel, head_loft, head_model, skull_loft

#: The reference height every width is scaled from.
REF_H = 172.0


@dataclass
class Figure:
    """The resolved body of one spec, at rest."""

    spec: CharacterSpec
    H: float
    hh: float
    k: float
    female: bool
    crown: float
    chin: float
    y_nb: float
    y_sh: float
    y_chest: float
    y_under: float
    y_waist: float
    #: Where clothes are worn at the waist (``Proportions.belt``).
    y_belt: float
    y_hipw: float
    y_hip: float
    y_crotch: float
    #: The joints at rest. Sides are the character's ``right`` and ``left``.
    joints: Dict[str, Vec3] = field(default_factory=dict)
    torso: Loft = None  # type: ignore[assignment]
    neck: Loft = None  # type: ignore[assignment]
    #: The neck's top ring (where the head's turn is pivoted for a species).
    neck_top: Optional[RingKey] = None
    head: Loft = None  # type: ignore[assignment]
    #: The head without the face's bumps: what hair and hats sit on.
    skull: Loft = None  # type: ignore[assignment]
    #: Radii: shoulder, elbow, wrist; thigh top, knee, calf, ankle.
    arm_r: Tuple[float, float, float] = (4.0, 3.2, 2.5)
    leg_r: Tuple[float, float, float, float] = (7.0, 4.8, 5.0, 3.3)
    #: Sagittal half-depth of the upper thigh root, in cm.
    thigh_depth: float = 7.0
    #: Face anchors, as heights on the head (``fy``) and angles: the head
    #: model's layout.
    face: Dict[str, float] = field(default_factory=dict)
    species: str = "human"
    model: Optional[HeadModel] = None
    #: The height of the soles of the feet: 0 on the ground; geta raise the
    #: figure, so its soles are ``geta_height`` above it (negative ``y``).
    sole_y: float = 0.0

    def fy(self, f: float) -> float:
        """The height of fraction ``f`` of the head (0 the crown, 1 the chin)."""
        return self.crown + f * self.hh

    @property
    def T(self) -> float:
        return self.y_hip - self.y_sh

    @property
    def natural_upper_body(self) -> bool:
        """Opt-in anatomical torso and shoulder construction, even at bust zero."""
        return self.female and self.species == "human" and self.spec.body.bust_profile == "natural"


    @property
    def anatomical_neck(self) -> bool:
        """Shared human cervical/shoulder shape, independent of bust profile."""
        return self.species == "human" and self.spec.body.neck_profile == "anatomical"


#: The body numbers that say what build a person has, and their average.
_BUILD = {"shoulders": 1.0, "chest": 1.0, "waist": 1.0, "hips": 1.0, "limbs": 1.0, "belly": 0.0}


def exaggerated(body, gain: float):
    """``body`` with its build ``gain`` times as far from the average."""
    if gain == 1.0:
        return body
    return replace(body, **{name: max(.62, min(1.55, mean + (getattr(body, name) - mean) * gain)) if mean else min(1.5, getattr(body, name) * (1 + gain) / 2)
                            for name, mean in _BUILD.items()})


def build(spec: CharacterSpec) -> Figure:
    if family_of(spec).drawing == "toon" and spec.head.species != "human":
        # The cartoon look puts the head of an animal on the body of a person
        # (``toon.beast``), so the neck and the shoulders are a person's.
        fig = build(replace(spec, head=replace(spec.head, species="human")))
        fig.spec = spec
        return fig
    P = family_of(spec).body
    b = exaggerated(spec.body, P.exaggerate)
    female = spec.sex == "female"
    H = b.height_cm
    species = spec.head.species
    hh = b.head * H * (1.05 if spec.face.jaw == "long" and species == "human" else 1.0) * HEAD_SCALE[species] * P.head
    k = H / REF_H
    # Geta raise the whole body: every height is measured from the soles.
    sole = -spec.outfit.geta_height if spec.outfit.shoes == "geta" else 0.0
    crown = sole - H
    if b.hold_trunk and spec.face.jaw == "long" and species == "human":
        crown -= hh - hh / 1.05
    # Extend the crown and lower face independently. The smooth-head
    # landmark map distributes their lengths; neck dimensions still scale
    # with the total head height.
    if species == "human" and face_construction(spec) == "smooth":
        extension = hh * spec.face.forehead_height
        lower_extension = hh * spec.face.lower_face_height
        crown -= extension
        hh += extension + lower_extension
    chin = crown + hh
    y_nb = chin + P.neck_base * hh * b.neck
    y_sh = chin + P.shoulder_drop * hh * b.neck
    if species == "goose":
        y_nb += 0.52 * hh
        y_sh += 0.52 * hh
    if species == "tortoise":
        # Let the curved neck emerge from the front of the shell. The head
        # geometry already carries the sagittal extension in its ring centres.
        extension = hh * (.10 + .065 * b.age)
        y_nb += extension
        y_sh += extension
    hip_h = P.hip * H * b.legs
    y_hip = sole - hip_h
    T = y_hip - y_sh
    fig = Figure(
        spec=spec, H=H, hh=hh, k=k, female=female, crown=crown, chin=chin, y_nb=y_nb, y_sh=y_sh,
        y_chest=y_sh + 0.23 * T, y_under=y_sh + 0.42 * T, y_waist=y_sh + 0.62 * T, y_belt=y_sh + P.belt * T, y_hipw=y_sh + 0.9 * T, y_hip=y_hip,
        y_crotch=y_hip + 0.036 * H,
    )
    fig.species = species
    fig.sole_y = sole
    fig.model = head_model(fig)
    fig.face = fig.model.layout

    # ---- torso --------------------------------------------------------------------------
    sx = 0.9 if female else 1.0
    limbs = b.limbs
    sh_hw = 17.2 * k * b.shoulders * sx * P.shoulders
    neck_r = (0.215 if female else 0.245) * b.head * H * (0.85 + 0.15 * limbs) * (1.0 + 0.25 * b.belly) * {"horse": 1.25, "dog": 1.1, "pigeon": 1.3, "finch": 1.2, "sea_lion": 1.55,
                                                                                                         "alligator": 1.5, "bear": 1.35, "ram": 1.15, "owl": 1.3,
                                                                                                         "rabbit": 1.05, "elephant": 1.25, "tortoise": 1.16, "walrus": 1.22}.get(species, 1.0) * P.neck_r
    chest_rx = 15.2 * k * b.chest * (0.91 if female else 1.0) * P.torso
    chest_rx = min(chest_rx, sh_hw + 1.0 * k)
    # The male chest is a shallow, broad plane, not a forward peak.
    # The female rib cage also has a shallow profile; the bust is separate.
    chest_rzf = (9.35 if female else 9.45) * k * b.chest
    chest_rzb = 9.6 * k * b.chest
    # Belly is soft abdominal volume, not a bump placed on the front of
    # an otherwise unchanged torso. Put the fullness into the actual rings:
    # it spreads around the flanks and lower back, with a broader lower
    # abdomen and a gradual transition from the ribs into the pelvis.
    # All dimensions are in reference-body cm; at belly=0 the old ring
    # dimensions and articulation are unchanged.
    fullness = k * b.belly
    waist_rx = (13.2 * k * b.waist * (0.86 if female else 1.0) + 5.2 * fullness) * P.torso
    waist_rzf = 8.8 * k * b.waist + 6.6 * fullness
    waist_rzb = 8.6 * k + 4.2 * fullness
    hip_rx = (15.6 * k * b.hips * (1.08 if female else 1.0) + 2.4 * fullness) * P.torso
    hip_rzf = 9.4 * k * b.hips + 5.3 * fullness
    hip_rzb = 10.4 * k * b.hips * (1.07 if female else 1.0) + 2.4 * fullness
    # The upper thigh has an oval rather than circular cross-section.
    # Match its sagittal depth to the lower pelvis, within the proportions
    # of the leg. Preserve the joint positions and the knee dimensions.
    rt = 7.4 * k * limbs * (1.04 if female else 1.0) * P.leg_r[0]
    hip_l = 8.4 * k * b.hips * (1.05 if female else 1.0) * P.hip_spread
    fig.thigh_depth = min(1.35 * rt, max(0.85 * rt, 0.88 * P.torso_depth * (hip_rzf + hip_rzb) / 2.0))
    # The seat transitions into the two thigh roots. Keep the authored
    # maximum hip width; taper the lower seat toward the leg geometry.
    seat_rx = min(hip_rx, max(0.82 * hip_rx, hip_l + 0.80 * rt))
    seat_rzf = min(hip_rzf, max(0.72 * hip_rzf, 0.87 * fig.thigh_depth / P.torso_depth + 0.3 * k))
    seat_rzb = min(hip_rzb, max(0.72 * hip_rzb, 0.87 * fig.thigh_depth / P.torso_depth - 0.3 * k))
    shoulder_cap = sh_hw + 2.2 * k * limbs
    # Use the actual chest width for the taper through the lower ribs.
    # The natural upper-body profile refines the shoulder rings below.
    chest_rx = max(chest_rx, shoulder_cap - 2.8 * k)
    chest_sq = 2.45 if female else 2.85
    natural_bust = female and b.bust_profile == "natural" and b.bust > 0.0
    # The rib cage is the support, not the bust itself. A small reduction in
    # lower-rib depth lets the front volume return smoothly to the torso.
    # Distribute the gain up over the lower ribs and down over the hips.
    # Do not leave a thin sternum immediately above a sharp abdominal peak.
    under_depth = 0.56 * chest_rzf + 0.44 * waist_rzf + 1.4 * fullness
    # A fuller abdomen has a rounded transverse section rather than a
    # square waist with a separate protruding nose of soft tissue.
    waist_sq = 2.3 - .20 * b.belly
    hip_sq = 2.4 - .20 * b.belly
    torso_keys = [
        RingKey(y_nb - 0.5, neck_r + 1.2, neck_r + 0.4, neck_r + 1.2, 0.0, -1.0 * k, 2.0),
        RingKey(y_sh - 2.2 * k, sh_hw * 0.74, 7.4 * k, 7.9 * k, 0.0, -1.0 * k, 2.3),
        RingKey(y_sh + 0.6 * k, sh_hw * 0.98, 8.8 * k * b.chest, 8.6 * k * b.chest, 0.0, -0.7 * k, 2.8),
        RingKey(y_sh + 3.2 * k, shoulder_cap, 9.4 * k * b.chest, 9.0 * k * b.chest, 0.0, -0.5 * k, 2.8),
        RingKey(fig.y_chest, chest_rx, chest_rzf + 1.4 * fullness, chest_rzb + 1.1 * fullness, 0.0, -0.15 * k, chest_sq),
        RingKey(fig.y_under, 0.58 * chest_rx + 0.42 * waist_rx, under_depth, (chest_rzb + waist_rzb) / 2, 0.0, 0.0, 0.5 * (chest_sq + waist_sq)),
        RingKey(fig.y_waist, waist_rx, waist_rzf, waist_rzb, 0.0, 0.0, waist_sq),
        RingKey(fig.y_hipw, hip_rx, hip_rzf, hip_rzb, 0.0, 0.0, hip_sq),
        RingKey(fig.y_crotch, seat_rx, seat_rzf, seat_rzb, 0.0, 0.0, 2.0),
    ]
    if species == "walrus":
        from .walrus import round_trunk
        torso_keys = round_trunk(fig, torso_keys)
    if P.torso_depth != 1.0:
        torso_keys = [RingKey(r.y, r.rx, r.rzf * P.torso_depth, r.rzb * P.torso_depth,
                              r.cl, r.cz, r.sq) for r in torso_keys]
        chest_rzf *= P.torso_depth
        chest_rzb *= P.torso_depth
    bumps = []
    forward_bumps = []
    if female and b.bust > 0.0:
        if natural_bust:
            forward_bumps.append(BustVolume(fig.y_sh, T, k, b.bust, b.bust_height, b.bust_width, b.bust_lift))
        else:
            # The earlier shallow profile is retained for existing content.
            def bust(alpha: float, y: float, _b=b.bust, _k=k, _y=fig.y_chest + 0.025 * T, _T=T) -> float:
                al = wrap180(alpha)
                fall = gauss(y, _y, (0.17 if y < _y else 0.115) * _T)
                return 3.0 * _k * _b * fall * (gauss(al, 28.0, 26.0) + gauss(al, -28.0, 26.0))
            bumps.append(bust)

    # ---- neck and head -----------------------------------------------------------------
    fig.skull = skull_loft(fig.model)
    fig.head = head_loft(fig.model)
    base = RingKey(y_nb + 1.5 * k, neck_r * 1.04, neck_r, neck_r * 1.2, 0.0, -0.05 * hh, 2.0)
    if fig.model.neck_f is None:
        top = RingKey(chin - 0.3 * hh, neck_r * 0.92, neck_r * 0.85, neck_r * 1.2, 0.0, -0.05 * hh, 2.0)
        if species == "human" and face_construction(spec) == "smooth":
            # The neck is an embedded socket, not a tube starting on the
            # narrowing jaw. In particular a heavy neck's rear rim must
            # not stick out of the occiput in profile. Keep the original
            # head pivot (below), independent of this art-only overlap.
            y = fig.fy(.60)
            r = fig.head.section(y)
            back = max(top.cz-top.rzb, r.cz-r.rzb+.035*hh)
            front = min(top.cz+top.rzf, r.cz+r.rzf-.045*hh)
            center = (front+back)/2
            top = RingKey(y, min(top.rx, .74*r.rx), front-center, center-back,
                          0., center, 2.)
    else:
        # The neck goes INTO the head: its top ring sits inside the head's
        # ring where it enters, so from every side the head covers its end.
        y_t = fig.fy(fig.model.neck_f)
        hr = fig.skull.section(y_t)
        top = RingKey(y_t, min(neck_r * 0.95, 0.82 * hr.rx), min(neck_r * 0.9, 0.75 * hr.rzf), min(neck_r * 1.25, 0.85 * hr.rzb), 0.0,
                      hr.cz - 0.1 * hr.rzb, 2.0)
    mid = RingKey((top.y + base.y) / 2, (top.rx + base.rx) / 2 * 1.02, (top.rzf + base.rzf) / 2, (top.rzb + base.rzb) / 2, 0.0,
                  (top.cz + base.cz) / 2, 2.0)
    if species == "goose":
        mid = RingKey(mid.y, 0.86 * mid.rx, 0.87 * mid.rzf, mid.rzb,
                      mid.cl, mid.cz - 0.14 * hh, 2.0)
    if species == "tortoise":
        # A muscular tapered reptilian neck, not a straight human cylinder.
        top = RingKey(top.y, top.rx*.94, top.rzf*.96, top.rzb*.95,
                      top.cl, top.cz, 2.)
        mid = RingKey(mid.y, .88*mid.rx, .86*mid.rzf, 1.10*mid.rzb,
                      mid.cl, base.cz + .68*(top.cz-base.cz), 2.)
    fig.neck = Loft([top, mid, base], shape_preserving=species in ("tortoise", "goose"))
    fig.neck_top = top
    if species == "goose":
        fig.head = Loft([*fig.head.keys[:-1], fig.neck.section(chin)], shape_preserving=True)

    if species == "walrus":
        # The round trunk is deep but the collar still joins the actual
        # neck. Never multiply the cervical ring by the trunk depth.
        from .walrus import neck_join
        torso_keys = neck_join(fig, torso_keys)

    if fig.natural_upper_body:
        # Clavicles span the upper chest, but do not create a second chest
        # apex. Progress gradually from the neck to the anterior rib cage.
        # The deltoids supply the rounded outer shoulders, so the trunk
        # itself need not carry a boxy, shoulder-width ring at that height.
        # This changes the support surface, independently of bust size.
        neck_ring = fig.neck.section(torso_keys[0].y)
        torso_keys[0] = neck_ring
        # The neck and torso share the same cross-section at their join.
        front0 = neck_ring.rzf
        target_front = chest_rzf
        for i, (dy, fraction, width, square) in enumerate((
                (-2.9, .15, .75, 1.98), (.10, .33, .95, 2.03), (4.1, .53, 1.00, 2.12)), 1):
            r = torso_keys[i]
            y = max(neck_ring.y + (i * .42*k), y_sh+dy*k)
            torso_keys[i] = RingKey(y, max(neck_ring.rx, sh_hw * width),
                                   front0 + fraction * (target_front-front0),
                                   neck_ring.rzb + fraction*(chest_rzb-neck_ring.rzb),
                                   r.cl, neck_ring.cz + fraction*(-.15*k-neck_ring.cz), square)
        r = torso_keys[4]
        torso_keys[4] = RingKey(r.y, r.rx, r.rzf, r.rzb, r.cl, r.cz, 2.28)
    if fig.anatomical_neck:
        fig.neck, fig.torso = neck_and_girdle(fig, top, base, torso_keys, sh_hw,
                                              neck_r, bumps, forward_bumps)
    else:
        fig.torso = Loft(torso_keys, bumps, shape_preserving=True, forward_bumps=forward_bumps)

    # ---- limbs --------------------------------------------------------------------------
    ma = 1.0 if female else 1.07
    ar, lr = P.arm_r, P.leg_r
    arm, leg = (max(limbs, least) for least in P.least_limbs)
    fig.arm_r = (4.5 * k * arm * ma * ar[0], 3.5 * k * arm * ma * ar[1], 2.5 * k * arm * ma * ar[2])
    fig.leg_r = (rt, 4.8 * k * leg * lr[1], 5.1 * k * leg * lr[2], 3.3 * k * leg * lr[3])
    ua = 0.172 * H * b.arms * P.arms
    fa = 0.150 * H * b.arms * P.arms
    hand = 0.104 * H * P.hand_length
    ankle_h = 0.045 * H
    foot = 0.15 * H * P.foot[0]
    j: Dict[str, Vec3] = {
        "waist": (0.0, fig.y_waist, 0.0),
        # The head turns about where it meets the neck: under the jaw for a
        # human, the centre of the neck's top for a head the neck goes into.
        "neck": (0.0, chin - 0.06 * hh, -0.12 * hh) if fig.model.neck_f is None else (0.0, fig.neck_top.y, fig.neck_top.cz),
        "neck_base": (0.0, y_nb, -1.0 * k),
    }
    for side, sgn in (("right", -1.0), ("left", 1.0)):
        # The glenohumeral joint lies below and slightly behind the
        # clavicle. A forward shoulder creates a false upper-chest peak
        # when the far deltoid is seen in three-quarter view.
        S = ((sgn * sh_hw * .95, y_sh + 1.85*k, -1.55*k) if fig.natural_upper_body
             else (sgn * sh_hw, y_sh + 2.6 * k, -0.6 * k))
        # The rest arm is bent a little in EVERY view: back and then forward
        # (seen from the side), out and then in (seen from the front). A
        # straight arm leaves the IK no elbow to bend.
        splay = math.radians(P.arm_splay + 9.0 * b.belly + 3.0 * max(0.0, b.hips - 1.0) + b.rest_arm_splay)
        du = norm3((sgn * math.sin(splay), 1.0, -0.09))
        E = add3(S, scale3(du, ua))
        df = norm3((sgn * math.sin(math.radians(-4.0 + 4.0 * b.belly + b.rest_arm_splay)), 1.0, 0.42))
        W = add3(E, scale3(df, fa))
        dh = norm3((sgn * -0.04, 1.0, 0.34))
        if spec.family == "pinniped" and species == "walrus":
            # Human shoulder width is not an attachment point on a round
            # trunk. Fit the rest chain to the actual shoulder/flank loft.
            from .walrus import flipper_rest_chain
            S, E, W, dh = flipper_rest_chain(fig, sgn, ua, fa, hand)
        Hp = (sgn * hip_l, y_hip, 0.3 * k)
        A = (sgn * (hip_l + 0.8 * k), sole - ankle_h, -0.6 * k)
        knee_y = sole - (ankle_h + 0.53 * (hip_h - ankle_h))
        K = ((Hp[0] + A[0]) / 2.0, knee_y, 1.6 * k)
        j.update({
            f"{side}_shoulder": S, f"{side}_elbow": E, f"{side}_wrist": W, f"{side}_handtip": add3(W, scale3(dh, hand)),
            f"{side}_hip": Hp, f"{side}_knee": K, f"{side}_ankle": A, f"{side}_toe": (A[0], sole, A[2] + foot * 0.7),
        })
    fig.joints = j
    if species == "human" and face_construction(spec) == "smooth" and spec.face.surface_model == "calibrated_v2":
        from .calibrated_face import CalibratedLoft
        fig.head = CalibratedLoft(fig)
    return fig


__all__ = ["Figure", "build"]
