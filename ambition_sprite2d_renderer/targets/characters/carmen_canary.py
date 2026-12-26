"""Cam (Carmen) Canary: a canary, a person, and the camera operator of QED TV.

The CharGen finch gives the head; this module adds the travel hat, the short
scarf, the tail feathers and the shoulder film camera. The camera is one
drawing with two places: it hangs from the right hand by its handle, or it
rests on the right shoulder with the eye at the finder (``film``).
"""
from __future__ import annotations

from dataclasses import replace
from functools import partial
import math
from pathlib import Path

from ...chargen import extras, rig
from ...chargen.ability_parts import ability_part, grip_part, visible
from ...chargen.body import build
from ...chargen.drawkit import Part, shaded_region
from ...chargen.geometry import Loft, RingKey, loft_region
from ...chargen.motion import Kit, _cycle, build_library
from ...chargen.sheets import TOWNSFOLK_ROWS
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Head, Outfit, Palette, check
from ...chargen.svgout import FINE, El, luminance, mix, shade
from . import _chargen_study

TARGET_NAME = "carmen_canary"
YELLOW, YELLOW_D = "#ffd23a", "#e39a1f"
COAT, FELT, CORAL, CREAM = "#36589a", "#c39a62", "#f0603f", "#fff3d2"
BLACK, STEEL, GLASS = (44, 42, 54, 255), (126, 132, 146, 255), (126, 214, 232, 255)
BODY, BODY_L, RED, WHITE, LEATHER = (70, 70, 88, 255), (104, 106, 128, 255), (222, 70, 58, 255), (250, 246, 232, 255), (150, 92, 52, 255)
INK4 = (34, 22, 48, 255)
ROWS = (*TOWNSFOLK_ROWS, "film", "film_walk", "film_up", "film_down")


def spec():
    return check(CharacterSpec(
        name="Carmen Canary", base="slim_female",
        body=Body(height_cm=150, head=.185, shoulders=.92, chest=1.2, waist=1.35, hips=1.22, belly=.7, legs=.90, neck=.8, limbs=1.02, age=.3),
        head=Head(species="finch", muzzle=1.05, beak_depth=1.05, cap=0., face_patch=0., eye_aperture=1.),
        face=Face(eye_size=1.2, iris_scale=.8, brow="soft", eye_shape="round"),
        palette=Palette(skin=YELLOW, hair=YELLOW_D, eyes="#3a2718"), hair=Hair(style="bald"),
        outfit=Outfit(top="shirt", sleeves="long", neckline="crew", top_color="#ffe071", outer="coat", outer_length="hip", outer_color=COAT, outer_open=True, outer_open_angle=18.,
                      outer_flare=.35, outer_finish="stitched", bottom="shorts", bottom_color="#b98f5c", shoes="boots", shoe_style="chunky", shoe_color="#7a4a2c", hat="none",
                      accent_color=CORAL)))


# ---- what Cam wears ---------------------------------------------------------------


def hat(ctx, zmap):
    """A felt travel hat, its brim up at one side, with a ticket in the band."""
    fig = ctx.fig
    hh = fig.hh
    sit = fig.crown + .17 * hh
    b, g = fig.skull.section(sit), .03 * hh
    rx, rf, rb, cl, cz = b.rx + g, b.rzf + g, b.rzb + g, b.cl, b.cz
    top = sit - .40 * hh
    crown = Loft([RingKey(top, rx * .55, rf * .5, rb * .6, cl, cz - .03 * hh, 2.4), RingKey(top + .07 * hh, rx * .84, rf * .8, rb * .86, cl, cz - .02 * hh, 2.3),
                  RingKey(sit - .16 * hh, rx * .96, rf * .96, rb * .97, cl, cz, 2.2), RingKey(sit, rx, rf, rb, cl, cz, 2.2)])
    wide = .30 * hh
    brim = Loft([RingKey(sit - .035 * hh, rx + wide, rf + wide * .95, rb + wide * .8, cl, cz, 2.1), RingKey(sit + .035 * hh, rx + wide * .92, rf + wide, rb + wide * .75, cl, cz, 2.1)])
    pt = ctx.new()
    shaded_region(ctx, pt, brim, brim.top, brim.bottom, FELT, shade_frac=.12)
    shaded_region(ctx, pt, crown, crown.top, crown.bottom, FELT, lit=True)
    pt.region(loft_region(ctx.view, crown.shell(.12), sit - .15 * hh, sit - .02 * hh), CORAL, outline=FINE)
    if ctx.view.facing(58. * -1) > .1:
        x, y, z = crown.point(-58., sit - .14 * hh, .3)
        a = ctx.p((x, y, z))
        s = hh * .1
        pt.region([[(a[0] - s * .8, a[1] + s * .6), (a[0] - s * .4, a[1] - s * 1.7), (a[0] + s * .9, a[1] - s * 1.4), (a[0] + s * .6, a[1] + s * .8)]], CREAM, outline=FINE)
    return [Part("cam_hat", "head", 58., pt.els, "Travel hat")]


def scarf(ctx, zmap):
    fig = ctx.fig
    hh = fig.hh
    y = fig.y_nb - .01 * hh
    n = fig.neck.section(y)
    r = .10 * hh
    ring = Loft([RingKey(y - .13 * hh, n.rx + r * .6, n.rzf + r * .8, n.rzb + r * .5, n.cl, n.cz), RingKey(y - .02 * hh, n.rx + r * 1.7, n.rzf + r * 1.6, n.rzb + r * 1.2, n.cl, n.cz),
                 RingKey(y + .10 * hh, n.rx + r * 1.2, n.rzf + r * 1.3, n.rzb + r, n.cl, n.cz)])
    pt = ctx.new()
    shaded_region(ctx, pt, ring, ring.top, ring.bottom, CORAL, lit=True)
    out = [Part("cam_scarf", "torso", 37., pt.els, "Scarf")]
    if ctx.view.c > -.3:
        tail = ctx.new()
        c = ring.point(16., y + .04 * hh, .3)
        P = lambda dx, dy: ctx.p((c[0] + dx * hh, c[1] + dy * hh, c[2] + .02 * hh))
        tail.region([[P(-.05, 0), P(.09, -.01), P(.16, .36), P(.09, .33), P(.03, .39), P(-.04, .34)]], CORAL, outline=FINE * 1.2)
        tail.line([P(.02, .06), P(.07, .30)], shade(CORAL, .3), FINE)
        out.append(Part("cam_scarf_tail", "torso", 36.9, tail.els, "Scarf end"))
    return out


def tail(ctx, zmap):
    """Three tail feathers out of the vent of the coat."""
    fig = ctx.fig
    sec = fig.torso.section(fig.y_hip)
    H = fig.H
    root = (0., fig.y_hip - .02 * H, sec.cz - sec.rzb - .01 * H)
    pt = ctx.new()
    for x, dy, dz, c in ((-.05, .08, -.21, YELLOW_D), (.05, .08, -.21, YELLOW_D), (0., .045, -.27, YELLOW)):
        tip = (root[0] + x * H, root[1] + dy * H, root[2] + dz * H)
        a, b = ctx.p(root), ctx.p(tip)
        vx, vy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(vx, vy) or 1.
        nx, ny = -vy / n * .025 * H, vx / n * .025 * H
        at = lambda t, s: (a[0] + vx * t + nx * s, a[1] + vy * t + ny * s)
        pt.region([[at(0, -.6), at(.5, -1), at(.92, -.9), at(1.06, 0), at(.92, .9), at(.5, 1), at(0, .6)]], c, smooth=True, outline=FINE * 1.3)
    behind = ctx.view.c > -.2
    return [Part("cam_tail", "pelvis", 1.2 if behind else 39., pt.els, "Tail feathers")]


def orange_beak(ctx, parts):
    """The finch has a grey bill. A canary's is orange."""

    def warm(c):
        if not c.startswith("#"):
            return c
        r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
        grey = max(r, g, b) - min(r, g, b) < 34 and luminance(c) > .24
        return mix("#a8480f", "#ffa938", min(1., luminance(c) * 1.45)) if grey else c
    return [replace(p, els=[replace(e, fill=warm(e.fill)) if isinstance(e, El) else e for e in p.els]) if p.name.startswith("face_mouth") else p for p in parts]


def breast(ctx, zmap):
    """The feathers of the breast, in the open front of the coat, and a tuft at each cuff."""
    fig, pt, out = ctx.fig, ctx.new(), []
    if ctx.view.key in ("front", "front_3q"):
        for row in range(5):
            y = fig.y_sh + (.20 + .15 * row) * fig.T
            for a in ((-8., 8.) if row % 2 else (-16., 0., 16.)):
                if ctx.view.facing(a) > .25:
                    pt.line([ctx.p(fig.torso.point(a + da, y + dy * fig.T, .035 * fig.H)) for da, dy in ((-6., 0.), (0., .045), (6., 0.))], YELLOW_D, FINE * 1.5)
        out.append(Part("cam_breast", "torso", 32.6, pt.els, "Breast feathers"))
    for depth, side in (("near", "right"), ("far", "left")):
        a, b = (ctx.p(fig.joints[f"{side}_{j}"]) for j in ("elbow", "wrist"))
        n = math.dist(a, b) or 1.
        ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        r = fig.arm_r[2] * 1.9
        at = lambda s, w, a=a, b=b, ux=ux, uy=uy: (b[0] + ux * s * r - uy * w * r, b[1] + uy * s * r + ux * w * r)
        cuff = ctx.new()
        cuff.region([[at(-1., -.95), at(.35, -1.25), at(0., -.6), at(.6, -.5), at(.2, 0.), at(.6, .5), at(0., .6), at(.35, 1.25), at(-1., .95)]], YELLOW, outline=FINE * 1.3)
        out.append(Part(f"cam_{depth}_cuff", f"{depth}_arm_l", zmap[f"{depth}_arm_l"] + .45, cuff.els, "Feathers at the cuff"))
    return out


# ---- the camera ------------------------------------------------------------------


def camera(k, handle=True):
    """A shoulder film camera. Its handle is the origin and the lens looks along +x."""
    y0 = 4.5

    def reels(d):
        for x, r in ((-8.5, 7.4), (4.4, 7.4)):
            k.oval(d, (x, y0 - 4.2), r + 1.3, r + 1.3, INK4)
            k.oval(d, (x, y0 - 4.2), r, r, BODY)
            k.oval(d, (x, y0 - 4.2), r * .62, r * .62, BODY_L)
            k.oval(d, (x, y0 - 4.2), r * .24, r * .24, INK4)

    def grip(d):
        k.stroke(d, [(-6.5, y0 - 1), (-5.5, .2), (5., .2), (6., y0 - 1)], INK4, 4.2)
        k.stroke(d, [(-6.5, y0 - 1), (-5.5, .2), (5., .2), (6., y0 - 1)], LEATHER, 2.)
    box = lambda d: k.rrect(d, -15., y0 + 2., 11., y0 + 17., 2.5, (255, 255, 255, 255))

    def marks(d):
        k.poly(d, [(-15, y0 + 11.4), (11, y0 + 11.4), (11, y0 + 14.4), (-15, y0 + 14.4)], RED)
        k.oval(d, (-7.5, y0 + 6.6), 2.6, 2.6, WHITE)
        k.oval(d, (-7.5, y0 + 6.6), 1.2, 1.2, RED)
        k.rrect(d, -1., y0 + 4.6, 7., y0 + 8.4, 1., BLACK)

    def lens(d):
        k.poly(d, [(10, y0 + 4.2), (17.5, y0 + 4.2), (17.5, y0 + 2.2), (24, y0 + .4), (24, y0 + 16.6), (17.5, y0 + 14.8), (17.5, y0 + 13), (10, y0 + 13)], INK4)
        k.poly(d, [(11, y0 + 5.4), (17, y0 + 5.4), (17, y0 + 11.8), (11, y0 + 11.8)], STEEL)
        k.poly(d, [(18.4, y0 + 3.2), (22.8, y0 + 2.), (22.8, y0 + 15.), (18.4, y0 + 13.8)], BODY_L)
        k.oval(d, (23.4, y0 + 8.5), 1.5, 6.4, GLASS)

    def finder(d):
        k.poly(d, [(-22, y0 + 3.4), (-14, y0 + 4.4), (-14, y0 + 9.6), (-22, y0 + 10.6)], INK4)
        k.poly(d, [(-20.6, y0 + 5), (-14.5, y0 + 5.8), (-14.5, y0 + 8.2), (-20.6, y0 + 9)], BODY_L)
    return k.piece(("reels",), reels) + (k.piece(("grip",), grip) if handle else "") + k.piece(("lens",), lens) + k.piece(("finder",), finder) + \
        k.solid(("box",), box, BODY, marks, outline=1.3, rim=.22, shade=.25)


def props(ctx, zmap):
    out = [grip_part(ctx, zmap, "cam_low", camera, side="right", angle=-90., size=.92, behind=True)]
    if ctx.view.key in ("side", "front_3q", "front"):
        out.append(ability_part(ctx, "cam_high", partial(camera, handle=False), anchor="torso", offset=(17., -46.), size=.98, z=66.))
    return out


# ---- how Cam moves ----------------------------------------------------------------


def motion_library(fig):
    k, clips = Kit(fig), build_library(fig)
    R, L = "right", "left"
    low = lambda p: visible(p, cam_low=True)
    high = lambda p: visible(p, cam_high=True)
    carry = k.hand(R, .05, .93, .20, pole=(.5, .2, -.8), item=0.)
    hip = k.hand(L, .06, .62, .28, pole=(.95, .1, -.4))

    def rest(**kw):
        base = dict(rh=carry, lh=hip, lean=-1., side=2.5, head=(-2., 0.), rf=k.foot(R, .07, 0., .03), lf=k.foot(L, -.07, 0., .05), root=(0., -.01, 0.))
        base.update(kw)
        return low(k.pose(**base))
    # A bird looks with the whole head, in short turns.
    peek = rest(head=(-9., 5.), side=1.)
    idle = [(0., rest()), (.2, rest(root=(0., -.015, 0.), lean=0.)), (.34, rest()), (.38, peek), (.52, peek), (.56, rest(head=(4., -6.), face="surprised")),
            (.72, rest(head=(4., -6.))), (.76, rest(blink=1.)), (.80, rest()), (1., rest())]
    for n in ("idle", "idle_back"):
        clips[n] = replace(clips[n], frames=24, ms=100, keys=idle)
    for n in ("walk", "walk_away", "walk_toward"):
        clips[n] = replace(clips[n], keys=[(t, low(replace(p, hands={**p.hands, R: replace(carry, at=(carry.at[0], carry.at[1], p.hands[R].at[2] * .35))}))) for t, p in clips[n].keys])
    free = lambda up: k.hand(L, .32 + .2 * up, .55 - .45 * up, .30, pole=(.8, .4, -.5), wrist=-8.)
    opened = lambda p: replace(p, extra={**p.extra, "open_left": 1.})
    clips["talk"] = replace(clips["talk"], frames=16, ms=74, keys=_cycle([
        rest(vis="m"), opened(rest(lh=free(.4), vis="e", head=(-5., 4.))), opened(rest(lh=free(1.), vis="a", face="happy", head=(-8., 0.), lean=2.)),
        opened(rest(lh=free(.8), vis="o", head=(-3., -4.))), opened(rest(lh=free(.5), vis="a", side=0.)), opened(rest(lh=free(.2), vis="e"))]))
    # The shoot: feet apart, one knee soft, the eye at the finder; a slow pan up and down.
    under = k.hand(R, .50, -.02, .10, pole=(.35, 1., -.2))
    focus = lambda d=0.: k.hand(L, .82, .02 + d, -.02, pole=(.35, 1., -.1))

    def shoot(**kw):
        base = dict(rh=under, lh=focus(), lean=5., head=(3., 0.), rf=k.foot(R, .20, 0., .06), lf=k.foot(L, -.20, 0., .06, toe=-6), root=(.0, -.035, 0.), face="determined", blink=0.)
        base.update(kw)
        return high(k.pose(**base))
    clips["film"] = replace(clips["idle"], name="film", frames=20, ms=100, loop=True, view="side", keys=_cycle([
        shoot(), shoot(lean=3., root=(0., -.03, 0.)), shoot(lean=0., root=(-.004, -.026, 0.), lh=focus(-.02)), shoot(lean=2.), shoot(lean=6., root=(.004, -.042, 0.), lh=focus(.02))]))
    clips["film_walk"] = replace(clips["walk"], name="film_walk", ms=110, view="side", keys=[
        (t, high(replace(p, lean=4., head=(3., 0.), hands={R: under, L: focus()}, extra={x: v for x, v in p.extra.items() if x != "ability_cam_low_vis"}))) for t, p in clips["walk"].keys])
    side = lambda **kw: rest(head=(0., 0.), **kw)
    lift = low(k.pose(rh=k.hand(R, .52, .42, .12, pole=(.6, .6, -.4), item=8.), lh=k.hand(L, .5, .5, .05), lean=8., root=(0., -.05, 0.), head=(8., 0.), rf=k.foot(R, .14), lf=k.foot(L, -.14)))
    up = [(0., side()), (.28, side(lean=6., root=(0., -.06, 0.))), (.58, lift), (.62, shoot(lean=8., root=(0., -.06, 0.))), (1., shoot())]
    clips["film_up"] = replace(clips["idle"], name="film_up", frames=9, ms=60, loop=False, view="side", keys=up)
    clips["film_down"] = replace(clips["film_up"], name="film_down", keys=[(1. - t, p) for t, p in reversed(up)])
    return clips


def write(out_dir, rows):
    character = spec()
    with extras.using(hat, scarf, tail, breast, props, dress=orange_beak):
        return rig.write_character(character, Path(out_dir), rows=rows, library=motion_library(build(character)))


preview = write


_TRAITS = ["story", "bird", "canary", "peaceful"]
ACTOR_METADATA = {
    "actor": {"character_id": "npc_carmen_canary", "display_name": "Cam Canary"},
    "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": "Light", "traits": _TRAITS, "locomotion_hint": "Walk"},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}}, "tags": _TRAITS,
    "capabilities": {"interactions": {"talk": True}}, "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "authoring_description": "A canary, person-sized, in a short blue coat, a tan travel hat with a ticket in its band and a coral scarf. Cam carries a shoulder film camera by its handle, or films with it.",
    "gameplay_description": "The camera operator of QED TV, who works with Charlie Beagle.",
    "animation_bindings": {"default": {"animation": "idle", "events": []}, "locomotion.walk": {"animation": "walk", "events": []}, "interaction.talk": {"animation": "talk", "events": []},
                           "interaction.use": {"animation": "interact", "events": []}, "action.ability.primary": {"animation": "film", "events": []}},
}


def render(out_dir, **opts):
    del opts
    return _chargen_study.publish(write, spec(), target=TARGET_NAME, metadata=ACTOR_METADATA, rows=ROWS, out_dir=out_dir)


def render_portraits(out_dir, **opts):
    del opts
    return _chargen_study.portraits(write, target=TARGET_NAME, out_dir=out_dir, still="portrait", clips={"default": ("idle", 8, True), "portrait": ("idle", 1, False), "talking": ("talk", 8, True), "filming": ("film", 6, True)})


TARGETS = {TARGET_NAME: {"render": render, "render_portraits": render_portraits, "actor_metadata": ACTOR_METADATA}}
