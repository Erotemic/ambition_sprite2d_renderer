"""One view of a figure, as rig parts of SVG paint.

``draw_view`` returns the parts of one view in the humanoid rig's vocabulary
(``humanoid_svg_rig``): the body's own parts (skin), then each worn
component (``wear``) and the head's (``headdraw``) as separate parts, each
tagged with the feature that swaps it. Every part is drawn by projecting the
figure's 3D primitives through the view, so all five views agree.

The paint order depends on the view: in the front view both arms are over
the body; from directly behind they emerge from behind the trunk. In the
turned views the far arm and leg are behind the body and the near ones in
front. The near side is always the character's RIGHT (``l < 0``).

A view is drawn in the style of the spec's family (``family.py``,
``svgout.using``).

The hands are held-item ready: the part ``near_hand`` (``far_hand``) rides a
grip bone whose pivot is the middle of the fist, and the fist is drawn so
that, unturned in a side or oblique view, an item through it points forward
and 24 degrees up: the contract of the game's posed hand (``posed_hand.rs``,
``ITEM_REST_ANGLE``). Front and back views retain the foreshortened grip.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Dict, List, Tuple

from .body import Figure
from .drawkit import SIDES, Ctx, Part, hip_opening, make_ctx, shaded_open_loft, shaded_region, thigh_radius, tube3
from .geometry import Point, Vec3, View, add3, capsule_band, cross3, hull, loft_region, norm3, scale3, smoothstep, sub3, wrap180
from .family import face_construction, family_of
from .limbs import arm_profile, calf_profile, has_modeled_arms, thigh_profile
from .svgout import FINE, Canvas, shade, using

#: The angle (degrees above forward) an item takes in an unturned hand.
ITEM_REST_ANGLE = 24.0

#: How far down the neck (a fraction of its length) the head carries the
#: neck's upper part, and the depth that part is drawn at: over the torso and
#: its clothes, under hair hanging behind the head and under the head.
NECK_SLEEVE = 0.4
NECK_UPPER_Z = 34.5
#: The colour of the layer under the clothes at the hips.
UNDERWEAR = "#d8d0c2"


def zmap_for(view: View, tucked: bool) -> Dict[str, float]:
    turned = abs(view.s) > 0.5
    rear_axial = not turned and view.c < 0.0
    z: Dict[str, float] = {}
    for depth, _side, _sgn in SIDES:
        far = depth == "far"
        arm = (2.0 if turned else 40.0) if far else (60.0 if turned else 43.0)
        if rear_axial:
            # The rest arms bend forward, away from a rear observer. Let the
            # trunk, hips, and worn gear occlude their overlapping portions.
            # Above the leg layers, below the pelvis even when untucked.
            arm = 15.0 if far else 17.0
        leg = (6.0 if turned else 10.0) if far else 13.0
        # The upper limb paints over the lower one: its round end is the
        # elbow (the knee), and the lower limb's end hides under it.
        z.update({f"{depth}_arm_u": arm + 0.5, f"{depth}_arm_l": arm, f"{depth}_arm_hand": arm + 1.0,
                  f"{depth}_leg_u": leg + 0.5, f"{depth}_leg_l": leg, f"{depth}_leg_foot": leg + 1.0})
    z.update({"pelvis": 31.0 if tucked else 20.0, "neck": 26.0, "torso": 30.0})
    return z


# ---- the body's own parts ----------------------------------------------------------------------


def _hand_frame(fig: Figure, side: str) -> Tuple[Vec3, Vec3, Vec3, Vec3, float]:
    """The hand's frame at rest: wrist, down the hand, forward (the grip
    axis), the palm's normal; and its length. Human hands follow the
    forearm, then roll about that axis in hand.py to orient the item.
    Animal fallback paws retain their original authored rest angle."""
    j = fig.joints
    W, HT = j[f"{side}_wrist"], j[f"{side}_handtip"]
    sgn = -1.0 if side == "right" else 1.0
    if modeled_hands(fig):
        # Straight, orthonormal wrist frame. A screen-space rotation of a
        # pitched palm around its grip shifts its heel off the forearm.
        u = norm3(sub3(W, j[f"{side}_elbow"]))
        v = norm3((0.0, -u[2], u[1]))
        w = scale3(norm3(cross3(u, v)), -sgn)
        return W, u, v, w, math.dist(W, HT)
    u = norm3(sub3(HT, W))
    w = (-sgn, 0.0, 0.0)
    v = norm3((0.0, -u[2], u[1]))
    th = math.radians(ITEM_REST_ANGLE)
    # Turn about the palm's normal: the grip axis tips up, the fingers forward.
    v2 = norm3(sub3(scale3(v, math.cos(th)), scale3(u, math.sin(th))))
    u2 = norm3(add3(scale3(u, math.cos(th)), scale3(v, math.sin(th))))
    return W, u2, v2, w, math.dist(W, HT)


def grip_point(fig: Figure, side: str) -> Vec3:
    """The middle of the fist: where a held item's grip goes."""
    W, u, v, w, L = _hand_frame(fig, side)
    k = fig.k
    return add3(add3(W, scale3(u, 0.46 * L)), add3(scale3(v, 0.3 * k), scale3(w, 0.5 * k)))


def modeled_hands(fig: Figure) -> bool:
    """Whether the figure's hands are drawn from the hand model
    (``hand.py``). The wrist bridge requires the matching arm profile."""
    return has_modeled_arms(fig)


def draw_hand(ctx: Ctx, side: str, shape: str = "") -> List:
    """The hand of ``side``: at rest a loose fist that holds an item; the
    shape ``open`` is the open hand of a gesture (``hand_parts``)."""
    fig = ctx.fig
    rel = (0.94 if fig.female else 1.0) * (0.9 + 0.1 * fig.spec.body.limbs) * family_of(fig.spec).body.hand
    if fig.species == "walrus":
        from .walrus import flipper_hand
        return flipper_hand(ctx, side)
    if modeled_hands(fig):
        from .hand import REST_SHAPE, draw_hand_model

        if shape in ("open", "relaxed", "point"):
            return draw_hand_model(ctx, side, _hand_frame(fig, side), fig.joints[f"{side}_wrist"], rel, shape, turn_to=None)
        return draw_hand_model(ctx, side, _hand_frame(fig, side), grip_point(fig, side), rel, shape or REST_SHAPE, turn_to=ITEM_REST_ANGLE)
    pt = ctx.new()
    W, u, v, w, L = _hand_frame(fig, side)
    k = fig.k * rel
    pts3: List[Vec3] = []
    # A loose fist: the palm, the knuckles, the fingers curled back under.
    for t, half_v, half_w, curl in ((0.0, 2.6, 1.7, 0.0), (0.25, 4.1, 2.0, 0.0), (0.5, 4.5, 2.1, 0.2), (0.66, 4.2, 1.9, 1.0),
                                    (0.72, 3.4, 1.6, 2.0)):
        c = add3(W, scale3(u, L * t))
        c = add3(c, scale3(w, curl * k))
        for ang in range(0, 360, 45):
            r = math.radians(ang)
            pts3.append(add3(c, add3(scale3(v, half_v * k * math.cos(r)), scale3(w, half_w * k * math.sin(r)))))
    # In the side and oblique views, align the grip axis with the game's
    # screen-space item angle. In an axial view, forward points into or out
    # of the screen. Keep the projected hand instead of rotating that
    # foreshortened axis sideways. The grip point does not move.
    g = grip_point(fig, side)
    gp = ctx.p(g)
    ax = ctx.p(add3(g, v))
    ax = (ax[0] - gp[0], ax[1] - gp[1])
    turn = 0.0
    if abs(ctx.view.s) > 0.5 and math.hypot(*ax) > 0.3:
        turn = -ITEM_REST_ANGLE - math.degrees(math.atan2(ax[1], ax[0]))
        turn = (turn + 180.0) % 360.0 - 180.0
    cs, sn = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def P(q: Vec3) -> Point:
        x, y = ctx.p(q)
        dx, dy = x - gp[0], y - gp[1]
        return (gp[0] + dx * cs - dy * sn, gp[1] + dx * sn + dy * cs)

    poly = hull(P(q) for q in pts3)
    thumb_a = add3(add3(W, scale3(u, L * 0.16)), add3(scale3(v, 2.8 * k), scale3(w, 0.6 * k)))
    thumb_b = add3(add3(W, scale3(u, L * 0.46)), add3(scale3(v, 3.4 * k), scale3(w, 2.0 * k)))
    thumb_front = ctx.view.depth(thumb_b) > ctx.view.depth(add3(W, scale3(u, L * 0.4)))
    from .geometry import tube

    def thumb() -> None:
        pt.region([tube(P(thumb_a), P(thumb_b), 1.3 * k, 1.05 * k)], ctx.skin)

    if not thumb_front:
        thumb()
    pt.region([poly], ctx.skin, smooth=True)
    pt.flat([capsule_band(P(W), P(add3(W, scale3(u, 0.68 * L))), 3.0 * k, 2.6 * k, 1.0 * k)], ctx.skin_sh)
    if thumb_front:
        thumb()
    if fig.species == "alligator":
        # Claws: a short pale point on each curled finger.
        for off in (-2.7, -0.9, 0.9, 2.7):
            a = add3(add3(W, scale3(u, L * 0.74)), add3(scale3(v, off * k), scale3(w, 1.3 * k)))
            tip = add3(a, add3(scale3(u, 0.9 * k), scale3(w, 1.0 * k)))
            side = scale3(v, 0.45 * k)
            pt.region([[P(add3(a, side)), P(sub3(a, side)), P(tip)]], "#e2d8bc", outline=FINE * 0.5)
    if abs(ctx.view.s) > 0.5:
        for off in (-1.5, 0.0, 1.5):
            a = add3(add3(W, scale3(u, L * 0.52)), add3(scale3(v, off * k), scale3(w, 0.4 * k)))
            b = add3(add3(W, scale3(u, L * 0.68)), add3(scale3(v, off * 0.9 * k), scale3(w, 1.2 * k)))
            pt.line([P(a), P(b)], ctx.skin_dk, FINE * 0.8, smooth=False)
    return pt.els


def hand_parts(ctx: Ctx, depth: str, side: str, zmap: Dict[str, float]) -> List[Part]:
    """The hand of one side as rig parts: the fist (``<depth>_hand``), and
    for a modeled hand its open alternate (``<depth>_hand_open``), each
    shown by its opacity channel (``hand_channels``)."""
    z = zmap[f"{depth}_arm_hand"]
    label = f"Hand - {depth.title()}"
    if not modeled_hands(ctx.fig):
        return [Part(f"{depth}_hand", f"{depth}_grip", z, draw_hand(ctx, side), label)]
    graceful = ctx.fig.spec.body.rest_hand_style == "graceful"
    parts = [Part(f"{depth}_hand", f"{depth}_grip", z, draw_hand(ctx, side), label, f"{depth}_hand_vis", int(not graceful)),
             Part(f"{depth}_hand_open", f"{depth}_grip", z, draw_hand(ctx, side, "open"), f"{label} (open)", f"{depth}_hand_open_vis", 0)]
    if ctx.fig.spec.motion_profile == "inventor" or graceful:
        parts.append(Part(f"{depth}_hand_relaxed", f"{depth}_grip", z, draw_hand(ctx, side, "relaxed"),
                          f"{label} (relaxed)", f"{depth}_hand_relaxed_vis", int(graceful)))
        if ctx.fig.spec.motion_profile == "inventor" and depth == "near":
            # A small electrical arc at the end of the open palm. Keep it
            # on the same grip bone as the hand, not on a screen-space FX layer.
            pt = ctx.new()
            W, u, v, w, L = _hand_frame(ctx.fig, side)
            tip = ctx.p(add3(W, scale3(u, L * 0.90)))
            x, y = tip
            k = ctx.fig.k
            arcs = [[(-4, -1), (-2, -5), (0, -2), (3, -7), (4, -1)],
                    [(-3, -3), (-5, -5), (-4, -7)], [(2, -3), (6, -4), (5, -7)]]
            for arc in arcs:
                pts = [(x + dx * k, y + dy * k) for dx, dy in arc]
                pt.line(pts, "#478bc6", 1.15 * k, smooth=False)
                pt.line(pts, "#e6faff", .46 * k, smooth=False)
            parts.append(Part("inventor_spark", "near_grip", z + .2, pt.els,
                              "Electrical demonstration", "inventor_spark_vis", 0))
    return parts


def hand_channels(depth: str, open_: bool) -> Dict[str, float]:
    """The opacity channels that show the hand of ``depth`` open or closed."""
    return {f"{depth}_hand_vis": 0.0 if open_ else 1.0, f"{depth}_hand_open_vis": 1.0 if open_ else 0.0}


def _throat(ctx: Ctx, pt, y0: float, y1: float) -> None:
    """The front of the neck in a second colour: an animal's pale throat
    (``HeadModel.throat``), or face paint, which goes down the neck."""
    from .headdraw import PAINT, coat_colors, painted

    fig = ctx.fig
    paint = painted(ctx)
    if fig.species == "tortoise":
        from .tortoise import neck_detail
        neck_detail(ctx, pt, y0, y1)
        return
    if fig.model.sheen:
        # A pigeon's neck: green all round, over purple lower down.
        from .headdraw import sheen_colors, sheen_patch

        green, purple = sheen_colors(ctx.skin, fig.model.sheen_strength)
        nk = fig.neck
        y_p = nk.top + (nk.bottom - nk.top) * 0.45
        pt.flat(loft_region(ctx.view, nk.shell(0.02), y0, min(y1, y_p + 0.6), sheen_patch(45.0)), green)
        if y1 > y_p:
            pt.flat(loft_region(ctx.view, nk.shell(0.03), y_p, y1, sheen_patch(40.0)), purple)
    if fig.species == "dog" and fig.spec.head.marking == "saddle":
        # The saddle runs on down the back of the neck.
        from .headdraw import marking_color

        pt.flat(loft_region(ctx.view, fig.neck.shell(0.02), y0, y1, lambda a, y: (abs(wrap180(a)) - 105.0) * 0.02), marking_color(ctx))
    if not (paint or fig.model.throat):
        return
    col = PAINT if paint else coat_colors(ctx)[1]
    reach = 80.0 if paint else 55.0
    pt.flat(loft_region(ctx.view, fig.neck.shell(0.02), y0, y1, lambda a, y: (reach - abs(wrap180(a))) * 0.02), col)


def _clavicle_planes(ctx: Ctx, pt) -> None:
    """Quiet skin shading at the base of a smooth human neck.

    Paint two tapered marks on the actual chest loft, under any clothing.
    They reveal a little of the collarbone in a wide neckline but never
    trace the whole shoulder or introduce a second chest silhouette.
    """
    fig = ctx.fig
    if not fig.anatomical_neck or face_construction(fig.spec) != "smooth" or ctx.view.c < -.05:
        return
    k = fig.k
    span = max(k, fig.y_sh-fig.y_nb)

    def plane(a, y):
        al = abs(wrap180(a))
        u = max(0., min(1., (al-9.)/65.))
        center = fig.y_nb + 1.55*k + .58*span*smoothstep(0.,1.,u)
        half = .36*k * math.sin(math.pi*u)**.75
        return min((al-9.)*.05, (74.-al)*.05, half-abs(y-center))

    pts = loft_region(ctx.view,fig.torso,fig.torso.top,fig.y_sh+2*k,plane,step=.18*k)
    pt.flat(pts,shade(ctx.skin,.10),smooth=True)


def body_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    fig = ctx.fig
    out: List[Part] = []
    T = fig.T
    # The trunk is skin from the neck to just below the clothes' waistline;
    # the pelvis (underwear, then legwear) carries on from there, so a top
    # that is not tucked lies over the trousers instead of skin showing
    # under it.
    pt = ctx.new()
    torso_end = fig.y_belt + 0.06*T
    if fig.natural_upper_body or fig.anatomical_neck:
        # The skin is one continuous surface across the neck join. Ink its
        # silhouette, not the transverse edge of a buried torso ring. The
        # neck remains a distinct articulated part.
        shaded_open_loft(ctx, pt, fig.torso, fig.torso.top, torso_end, ctx.skin, shade_cap=2.5)
    else:
        shaded_region(ctx, pt, fig.torso, fig.torso.top, torso_end, ctx.skin, shade_cap=2.5)
    if fig.species == "walrus":
        from .walrus import belly_paint
        belly_paint(ctx, pt, fig.torso, fig.torso.top, torso_end)
    else:
        _clavicle_planes(ctx, pt)
    out.append(Part("torso", "torso", zmap["torso"], pt.els, "Torso"))
    pt = ctx.new()

    # Carry the underwear's silhouette behind the legs and the fill above
    # their caps. The trousers can then cover the underwear without leaving
    # a dark arc across the front of the hips.
    under = fig.torso.shell(0.15)
    underwear = ctx.skin if fig.species == "walrus" and fig.spec.outfit.bottom == "none" else UNDERWEAR
    margin = (None if fig.species == "walrus" and fig.spec.outfit.bottom == "none"
              else hip_opening(fig, overlap=-1.25 * fig.k))
    bare_walrus = fig.species == "walrus" and fig.spec.outfit.bottom == "none"
    back = ctx.new()
    back.region(loft_region(ctx.view, under, fig.y_belt - 0.02*T, fig.y_crotch, margin), underwear)
    if not bare_walrus:
        out.append(Part("pelvis_backing", "pelvis", min(zmap["far_leg_l"], zmap["near_leg_l"])-.2,
                        back.els, "Pelvis silhouette", backing_for="pelvis"))
    if bare_walrus:
        # This is exposed rounded anatomy, not a thin underwear backing.
        # Ink the front-side silhouette so the leg roots cannot punch holes
        # in its outline. The upper join remains open under the shirt.
        shaded_open_loft(ctx, pt, under, fig.y_belt - 0.02*T, fig.y_crotch, underwear)
        from .geometry import ring_runs
        for run in ring_runs(ctx.view, under, fig.y_crotch):
            pt.line([run.left, run.right], width=2*FINE, smooth=False)
    else:
        shaded_region(ctx, pt, under, fig.y_belt - 0.02*T, fig.y_crotch,
                      underwear, margin, ink=False)
    if bare_walrus:
        from .walrus import belly_paint
        belly_paint(ctx, pt, under, fig.y_belt - 0.02*T, fig.y_crotch)
    out.append(Part("pelvis", "pelvis", zmap["pelvis"], pt.els, "Pelvis"))
    if bare_walrus:
        from .walrus import belly_calyx_parts
        out.extend(belly_calyx_parts(ctx, under, zmap["pelvis"] + .1))
    pt = ctx.new()
    nk = fig.neck
    smooth_join = fig.anatomical_neck or fig.species == "goose"
    if smooth_join:
        # The torso is painted over this small overlap. Only the side
        # contours are inked; the lower join is not a collar on bare skin.
        shaded_open_loft(ctx, pt, nk, nk.top, min(nk.bottom, fig.torso.top+.4*fig.k),
                         ctx.skin, shade_frac=.20, shade_cap=2.5)
    else:
        if fig.natural_upper_body:
            shaded_open_loft(ctx, pt, nk, nk.top, fig.torso.top, ctx.skin, shade_frac=0.25)
        else:
            shaded_region(ctx, pt, nk, nk.top, nk.bottom, ctx.skin, shade_frac=0.25)
        pt.flat(loft_region(ctx.view, nk, nk.top, nk.top + (nk.bottom - nk.top) * 0.55), ctx.skin_sh)
    _throat(ctx, pt, nk.top, nk.bottom)
    out.append(Part("neck", "torso", zmap["neck"], pt.els, "Neck"))
    # The neck's upper half again, on the HEAD: when the head turns about the
    # top of the neck it carries this with it over the neck below, so a tilt
    # opens no gap and leaves no step. It is inked down its sides only (its
    # fill runs past its inked end), so the two read as one neck.
    pt = ctx.new()
    sleeve_top = nk.top
    if fig.species == "human" and face_construction(fig.spec) == "smooth":
        # A deeper buried socket must not shorten the visible rotating
        # neck overlap relative to the existing animation rig.
        sleeve_top = fig.fy(.70)
    y_s = sleeve_top + (nk.bottom - sleeve_top) * NECK_SLEEVE
    if smooth_join:
        # Match the lower neck paint, and let the uninked fill overlap the
        # split. At rest there is no dark horizontal band across the neck.
        shaded_open_loft(ctx, pt, nk, nk.top, y_s, ctx.skin,
                         shade_frac=.20, shade_cap=2.5)
        shaded_region(ctx, pt, nk, nk.top, y_s + .9*fig.k, ctx.skin,
                      ink=False, shade_frac=.20, shade_cap=2.5)
    else:
        pt.region(loft_region(ctx.view, nk, nk.top, y_s), ctx.skin)
        shaded_region(ctx, pt, nk, nk.top, y_s + 0.9, ctx.skin, ink=False, shade_frac=0.25)
        pt.flat(loft_region(ctx.view, nk, nk.top, nk.top + (nk.bottom - nk.top) * 0.55), ctx.skin_sh)
    _throat(ctx, pt, nk.top, y_s)
    out.append(Part("neck_upper", "head", NECK_UPPER_Z, pt.els, "Neck - Upper (turns with the head)"))
    j = fig.joints
    rs, re, rw = fig.arm_r
    _, rk, rc, ra = fig.leg_r
    for depth, side, _sgn in SIDES:
        S, E, W = j[f"{side}_shoulder"], j[f"{side}_elbow"], j[f"{side}_wrist"]
        pu = ctx.new()
        profile = arm_profile(fig, side, True)
        backing = ctx.new() if profile is not None and zmap[f"{depth}_arm_u"] > zmap["torso"] else None
        tube3(ctx, pu, S, E, rs * 0.86, re, ctx.skin, joint_b=True, shoulder=True,
              profile=profile, shoulder_backing=backing)
        name = f"{depth}_arm_u"
        out.append(Part(name, name, zmap[name], pu.els, f"Upper Arm - {depth.title()}"))
        if backing is not None and backing.els:
            out.append(Part(name+"_backing", name, zmap["torso"]-.5,
                            backing.els, f"Upper Arm - {depth.title()} silhouette", backing_for=name))
        pl = ctx.new()
        lower_profile = arm_profile(fig, side, False)
        # The modeled hand owns the wrist transition. Leave the skin cap
        # filled but without a transverse ring of ink under the palm.
        tube3(ctx, pl, E, W, re * 0.97, rw, ctx.skin, profile=lower_profile,
              joint_b=lower_profile is not None, crease=0.)
        out.append(Part(f"{depth}_arm_l", f"{depth}_arm_l", zmap[f"{depth}_arm_l"], pl.els, f"Lower Arm - {depth.title()}"))
        out += hand_parts(ctx, depth, side, zmap)
        Hp, K, A = j[f"{side}_hip"], j[f"{side}_knee"], j[f"{side}_ankle"]
        tu = ctx.new()
        tube3(ctx, tu, Hp, K, thigh_radius(ctx), rk * 1.05, ctx.skin, joint_b=True,
              profile=thigh_profile(fig,side), crease=.35)
        out.append(Part(f"{depth}_leg_u", f"{depth}_leg_u", zmap[f"{depth}_leg_u"], tu.els, f"Thigh - {depth.title()}"))
        tl = ctx.new()
        calf = calf_profile(fig, side)
        # Skin needs the same silhouette-only hinge as its trouser shell:
        # its thicker outline can otherwise print an arc through the cloth
        # when the shin is depth-sorted ahead of the thigh. Keep this
        # backing even for bare legs and for changeable wardrobes.
        knee = ctx.new() if calf is not None else None
        tube3(ctx, tl, K, A, rc, ra, ctx.skin, profile=calf, crease=0.,
              soft_joint=knee is not None, joint_backing=knee)
        name = f"{depth}_leg_l"
        out.append(Part(name, name, zmap[name], tl.els, f"Shin - {depth.title()}"))
        if knee is not None and knee.els:
            out.append(Part(name+"_joint_backing",name,
                            min(zmap["far_leg_l"],zmap["near_leg_l"])-.2,
                            knee.els,"Knee silhouette",backing_for=name))
        from .wear import foot_points

        ft = ctx.new()
        if fig.species == "walrus":
            from .walrus import flipper_foot
            flipper_foot(ctx, ft, side)
        else:
            sole, top, collar = foot_points(fig, side, 0.9)
            ft.region([hull(ctx.p(q) for q in sole + top + collar)], ctx.skin, smooth=True)
        out.append(Part(f"{depth}_foot", f"{depth}_leg_foot", zmap[f"{depth}_leg_foot"], ft.els, f"Foot - {depth.title()}"))
    return out


# ---- assembly ------------------------------------------------------------------------------------


def _component_parts(ctx: Ctx, zmap: Dict[str, float], slots) -> List[Part]:
    from . import headdraw, wear

    fig = ctx.fig
    o = fig.spec.outfit
    out: List[Part] = []
    if "legwear" in slots:
        out += wear.legwear_parts(ctx, zmap)
    if "top" in slots:
        out += wear.top_parts(ctx, zmap)
    if "outer" in slots:
        out += wear.outer_parts(ctx, zmap)
    if "footwear" in slots:
        out += wear.footwear_parts(ctx, zmap)
    if "hair" in slots:
        out += headdraw.hair_parts(ctx, fig.spec.hair.style, f"hair:{fig.spec.hair.style}")
    if "hat" in slots and o.hat != "none":
        out += headdraw.hat_parts(ctx, o.hat, o.hat_color, f"hat:{o.hat}")
    if "acc" in slots:
        out += wear.accessory_parts(ctx, zmap) + headdraw.glasses_parts(ctx)
    return out


def draw_view(fig: Figure, view: View, canvas: Canvas) -> List[Part]:
    """The rig parts of one view, in paint order, with the spec's wardrobe
    alternates drawn hidden (``rig`` sets their features off), in the style
    of the spec's family."""
    family = family_of(fig.spec)
    with using(family.style):
        if family.drawing == "toon":
            from . import toon

            return toon.draw_view(fig, view, canvas)
        return _draw_view(fig, view, canvas)


def _draw_view(fig: Figure, view: View, canvas: Canvas) -> List[Part]:
    from . import extras, headdraw, wear
    from .body import build

    authored_head = extras.head_parts()
    ctx = make_ctx(fig, view, canvas)
    zmap = zmap_for(view, ctx.plan["tucked"])
    parts: List[Part] = []
    parts += body_parts(ctx, zmap)
    if fig.species == "tortoise":
        from .tortoise import carapace_parts
        parts += carapace_parts(ctx)
    fam = family_of(fig.spec)
    if authored_head is None:
        with using(replace(fam.style, ink=fam.face.ink) if fam.face.ink else fam.style):
            parts += headdraw.head_parts(ctx)
            parts += headdraw.face_parts(ctx)
        parts += headdraw.facial_hair_parts(ctx)
        parts += headdraw.glasses_parts(ctx)
    parts += wear.accessory_parts(ctx, zmap)
    slots = ("legwear", "top", "outer", "footwear", "hat")
    if authored_head is None:
        slots = ("legwear", "top", "outer", "footwear", "hair", "hat")
    parts += _component_parts(ctx, zmap, slots)
    parts += extras.extra_parts(ctx, zmap)
    # Hand-drawn art over the parts (``spec.overlay``): none unless the spec
    # names one.
    from .overlay import apply as apply_overlay

    joints = view_joints(fig, view)
    parts = apply_overlay(fig, view, canvas, parts, joints,
                          skip_parts=frozenset({"head", "hair", "hair_back"}) if authored_head is not None else frozenset())
    if authored_head is not None:
        parts = authored_head(ctx, parts, joints)
    if extras.dress_parts() is not None:
        parts = extras.dress_parts()(ctx, parts)
    parts += extras.extra_parts(ctx, zmap, post_head=True)
    for item in fig.spec.outfit.wardrobe:
        slot, _, kind = item.partition(":")
        alt_spec = _with_slot(fig.spec, slot, kind)
        alt = make_ctx(build(alt_spec), view, canvas)
        for p in _component_parts(alt, zmap, (slot,)):
            parts.append(replace(p, name=f"{p.name}@{kind}", label=f"{p.label} ({kind})",
                                 backing_for=f"{p.backing_for}@{kind}" if p.backing_for else None))
    parts = [p for p in parts if p.els]
    names = [p.name for p in parts]
    assert len(names) == len(set(names)), sorted(n for n in names if names.count(n) > 1)
    # Resolve depth *after* overlays and optional wardrobe parts have been
    # assembled: a custom hat, glasses, hair or face can exceed the base
    # head's layer. Arm depth is pose-dependent: each segment (and anything
    # attached to its bone, such as sleeves or held props) is sorted in
    # front of or behind the trunk from the solved 3D pose, while keeping
    # its own internal paint order.
    caps = [p for p in parts if p.depth_layer in ("joint", "joint_end") and p.bone in _ARM_FRONT_Z]
    parts = pose_dependent_arm_depth([p for p in parts if p not in caps], fig, view)
    parts += _place_joint_caps(caps, parts)
    parts.sort(key=lambda p: p.z)
    return parts


_ARM_FRONT_Z = {
    "far_arm_u": 40.5, "far_arm_l": 40.0, "far_grip": 41.0,
    "near_arm_u": 43.5, "near_arm_l": 43.0, "near_grip": 44.0,
}
_ARM_BACK_Z = {
    "far_arm_u": 15.5, "far_arm_l": 15.0, "far_grip": 16.0,
    "near_arm_u": 17.5, "near_arm_l": 17.0, "near_grip": 18.0,
}


def _head_bones(parts: List[Part]) -> set[str]:
    head_bones = {"head"}
    # Auxiliary hair/hat parts are head art, regardless of their own pivot.
    for _ in range(len(parts)):
        before = len(head_bones)
        head_bones.update(p.bone for p in parts if p.attachment and p.attachment[0] in head_bones)
        if len(head_bones) == before:
            break
    return head_bones


def _arm_pose_depths(fig: Figure, view: View) -> Dict[str, float]:
    j = fig.joints
    depths: Dict[str, float] = {}
    for depth, side, _sgn in SIDES:
        S, E, W = j[f"{side}_shoulder"], j[f"{side}_elbow"], j[f"{side}_wrist"]
        G = grip_point(fig, side)
        depths[f"{depth}_arm_u"] = 0.5 * (view.depth(S) + view.depth(E))
        depths[f"{depth}_arm_l"] = 0.5 * (view.depth(E) + view.depth(W))
        depths[f"{depth}_grip"] = 0.5 * (view.depth(W) + view.depth(G))
    return depths


def pose_dependent_arm_depth(parts: List[Part], fig: Figure, view: View) -> List[Part]:
    """Sort arm-attached parts from the solved pose rather than the view alone.

    Each arm segment chooses a background or foreground limb plane from its
    actual 3D depth relative to the trunk. In a rear-oblique view a far
    arm that is behind both thighs must also be behind the legs, not in
    the gap between the trousers and trunk. All parts riding that segment's
    bone move together, preserving sleeve/hand/held-item ordering.
    """
    body_depth = sum(view.depth(fig.joints[name]) for name in ("waist", "neck", "right_shoulder", "left_shoulder")) / 4.0
    pose_depth = _arm_pose_depths(fig, view)
    eps = max(0.5, 1.2 * fig.k)
    rear_oblique = abs(view.s) > 0.5 and view.c < -0.5
    # Compare against the upper legs, where a resting arm/hand overlaps the
    # lower body. Keep the older background lane for poses in which an arm
    # really is closer than a thigh, and for axial views.
    thigh_depth = min(0.5 * (view.depth(fig.joints[f"{side}_hip"]) +
                             view.depth(fig.joints[f"{side}_knee"]))
                      for _, side, _ in SIDES)
    rest_z = zmap_for(view, tucked=False)

    def default_front(bone: str) -> bool:
        if abs(view.s) > 0.5:
            return bone.startswith("near_")
        return view.c > 0.0

    out = parts
    front_bones: set[str] = set()
    for bone, depth in pose_depth.items():
        owned = [p for p in out if p.backing_for is None and p.bone == bone]
        if not owned:
            continue
        if depth > body_depth + eps:
            front = True
        elif depth < body_depth - eps:
            front = False
        else:
            front = default_front(bone)
        target_z = (_ARM_FRONT_Z if front else _ARM_BACK_Z)[bone]
        if not front and rear_oblique and bone.startswith("far_") and depth < thigh_depth - eps:
            # zmap_for already places the oblique far arm behind the legs.
            # Do not promote this segment into the axial rear-arm lane.
            rest_bone = bone.replace("_grip", "_arm_hand")
            target_z = rest_z[rest_bone]
        anchor = min(p.z for p in owned)
        delta = target_z - anchor
        if abs(delta) > 1e-9:
            out = [replace(p, z=p.z + delta) if p.backing_for is None and p.bone == bone else p for p in out]
        if front and bone.startswith("near_"):
            front_bones.add(bone)

    head = [p.z for p in out if p.bone in _head_bones(out)]
    front_parts = [p.z for p in out if p.backing_for is None and p.bone in front_bones]
    if head and front_parts:
        offset = max(0.0, max(head) + 1.0 - min(front_parts))
        if offset > 0.0:
            out = [replace(p, z=p.z + offset) if p.backing_for is None and p.bone in front_bones else p for p in out]
    return out


def _place_joint_caps(caps: List[Part], parts: List[Part]) -> List[Part]:
    """Each arm cap just above the two segments that meet at its joint. Caps at
    one joint keep their authored order."""
    from .depth import NEXT_SEGMENT

    out = []
    for parent, child in NEXT_SEGMENT.items():
        here = [p for p in caps if p.bone == (child if p.depth_layer == "joint" else parent)]
        if not here:
            continue
        top = max((p.z for p in parts if p.bone in (parent, child) and p.backing_for is None), default=0.0)
        out += [replace(p, z=top + 0.02 * i) for i, p in enumerate(sorted(here, key=lambda p: p.z), 1)]
    return out


def _with_slot(spec, slot: str, kind: str):
    import copy

    alt = copy.deepcopy(spec)
    o = alt.outfit
    if slot == "hat":
        o.hat = kind
    elif slot == "outer":
        o.outer = kind
        # An alternate is worn at its kind's own length.
        if kind == "robe":
            o.outer_length, o.outer_open = "ankle", False
        elif kind == "coat":
            o.outer_length = "knee"
    elif slot == "top":
        o.top = kind
    elif slot == "legwear":
        o.bottom = kind
    elif slot == "footwear":
        o.shoes = kind
    elif slot == "hair":
        alt.hair.style = kind
    elif slot == "acc":
        # An accessory alternate is drawn alone: it is added, not swapped.
        o.accessories = [kind]
    # A hidden hat must fit the same set of swappable hair parts as the
    # primary hat. _component_parts draws only the requested slot.
    o.wardrobe = [item for item in o.wardrobe if item.startswith("hair:")] if slot == "hat" else []
    return alt


def view_joints(fig: Figure, view: View) -> Dict[str, Point]:
    """The rig joints of one view in screen cm, by the humanoid binder's names
    (and each hand's grip, the pivot of its hand part)."""
    j = fig.joints
    out = {"waist": view.project(j["waist"]), "neck": view.project(j["neck"])}
    for depth, side, _sgn in SIDES:
        for name in ("shoulder", "elbow", "wrist", "handtip", "hip", "knee", "ankle", "toe"):
            out[f"{depth}_{name}"] = view.project(j[f"{side}_{name}"])
        out[f"{depth}_grip"] = view.project(grip_point(fig, side))
    return out


__all__ = ["ITEM_REST_ANGLE", "Part", "draw_view", "grip_point", "view_joints", "zmap_for"]
