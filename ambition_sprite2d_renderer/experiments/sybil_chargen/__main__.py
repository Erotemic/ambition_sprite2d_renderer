"""Sybil on the native CharGen rig; the production `sybil` target publishes it."""
from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Callable

from ...chargen import extras, limb_projection, rig
from ...chargen.ability_parts import grip_part, visible
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Kit, _cycle, build_library
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import Head, head_parts
from .jacket import tailor
from .wetsuit import suit_up

REVIEW_CLIPS = ("idle", "walk", "talk", "interact")
#: The other rows of her sheet: shared motion, opted in by name.
SHARED_CLIPS = ("hit", "death", "attack_side", "fight_idle", "fight_walk", "front", "front_talk", "sleep_start", "sleep", "wake")


OWN = dict(top="shirt", top_fit="fitted", neckline="crew", outer="jacket", outer_length="waist", outer_open=False, outer_finish="tailored",
           bottom="trousers", shoes="shoes", shoe_style="tailored", sleeve_joint_ink="continuous")


def her_top(cloth, trousers, shoes="#f2b43c", accent="#fcc440", **more):
    """The clothes of her own cut, in these colours."""
    return dict(OWN, top_color=accent, outer_color=cloth, accent_color=accent, bottom_color=trousers, shoe_color=shoes, **more)


@dataclass(frozen=True)
class Look:
    """One of her bodies: its clothes and what is on its head."""

    outfit: dict
    head: Head = Head()
    #: Who paints the clothes: her own cut, or none for the generator's garment as it is.
    dress: Callable | None = tailor
    age: float = .35
    #: She floats in water, asleep.
    afloat: bool = False


SILVER = ((150, 142, 160, 255), (184, 178, 194, 255), (232, 228, 238, 255))
GILT, CORAL, WHITE_FRAME = (252, 206, 72, 255), (236, 122, 78, 255), (244, 239, 230, 255)
#: Sybil, and the associates she staffs her firm with. Each is her.
LOOKS = {
    "sybil": Look(her_top("#74349a", "#40305a")),
    # At the desk: a sand jacket and glasses.
    "sybil_reception": Look(dict(top="shirt", top_color="#f6efe2", top_fit="fitted", neckline="collar", outer="jacket", outer_length="hip", outer_color="#c69a6c", outer_open=True,
                                 outer_finish="three_piece", suit_style="open_collar", trim_color="#6a3a78", accent_color="#6a3a78", bottom="trousers", bottom_color="#4a3448",
                                 shoes="shoes", shoe_color="#5e3b26", sleeve_joint_ink="continuous"), Head(glasses=CORAL, size=.92), dress=None),
    # A satisfied client: a wide hat, a scarf and a long coat.
    "sybil_client": Look(dict(top="sweater", top_color="#c98a3c", neckline="crew", outer="coat", outer_length="midcalf", outer_color="#7a4c32", outer_open=True, bottom="trousers",
                              bottom_color="#3f3040", shoes="boots", shoe_color="#4a3123", accessories=["scarf"], accent_color="#a8323e", sleeve_joint_ink="continuous"),
                         Head(hat=((150, 108, 62, 255), (84, 50, 40, 255))), dress=None),
    "sybil_guard": Look(her_top("#2f3a6a", "#262a46", shoes="#2c2434"), Head(cap=((47, 58, 106, 255), GILT))),
    # The director: a frock coat and a cravat.
    "sybil_director": Look(dict(top="shirt", top_color="#fbf7ee", top_fit="fitted", neckline="collar", outer="coat", outer_length="knee", outer_color="#352c66", outer_open=True,
                                outer_finish="frock_coat", trim_color="#e4b040", accent_color="#fbf7ee", bottom="trousers", bottom_color="#2c2444", shoes="boots", shoe_color="#33262e",
                                sleeve_joint_ink="continuous"), dress=None),
    # Somebody's mother, until ten.
    "sybil_mother": Look(her_top("#3f4a7c", "#5c4a6e", shoes="#8a4a3c"), Head(hair=SILVER, glasses=GILT, size=.90), age=.62),
    # Somebody's brother, with a moustache for the evening.
    "sybil_brother": Look(dict(top="shirt", top_color="#f2ead8", top_fit="fitted", neckline="collar", outer="jacket", outer_length="hip", outer_color="#8a5638", outer_open=True,
                               outer_finish="three_piece", suit_style="period", trim_color="#a87048", accent_color="#3f7a5a", bottom="trousers", bottom_color="#6e4430",
                               shoes="shoes", shoe_color="#3c2a26", sleeve_joint_ink="continuous"), Head(size=.72, rings=False, moustache=True), dress=None),
    # A crowd, by the head.
    "sybil_blue": Look(her_top("#4f7fd0", "#4a48b0", shoes="#f4efe6", accent="#f4efe6"), Head(glasses=WHITE_FRAME)),
    "sybil_red": Look(her_top("#a8342e", "#7c2630", shoes="#c98a3c"), Head(size=.94)),
    "sybil_green": Look(her_top("#5c7c34", "#43602c", shoes="#b98a3c"), Head(hat=((112, 124, 62, 255), (70, 64, 40, 255)))),
    # The main one, who rests in the tank.
    "sybil_tank": Look(dict(top="tshirt", top_fit="fitted", neckline="crew", sleeves="long", top_color="#3f2d72", outer="none", outer_color="#a452d6", bottom="none", shoes="none",
                            accent_color="#fcc440", sleeve_joint_ink="continuous"), Head(size=1.12, circlet=True), dress=suit_up, afloat=True),
    "sybil_rose": Look(her_top("#e2649c", "#c84c88", shoes="#8a3a4c", accent="#fbe3c0"), Head(size=1.03)),
}


def character_spec(look="sybil"):
    worn = LOOKS[look]
    return check(CharacterSpec(
        name="Sybil", base="slim_female", family="crew_tailored",
        body=Body(height_cm=170, head=.172, shoulders=.90, chest=.94, waist=.86, hips=.96, bust=.45, legs=1.07, arms=1.02, neck=.92, limbs=.94, age=worn.age,
                  open_hand_roll="natural", rest_hand_style="graceful"),
        face=Face(eye_shape="round", jaw="long", jaw_width=.90, head_width=.94, construction="smooth"),
        hair=Hair(style="afro", volume=.5),
        palette=Palette(skin="#86563e", hair="#261d26", eyes="#b0742e"),
        outfit=Outfit(**worn.outfit)))


def motion_library(fig, afloat=False):
    """She stands with a hand on her hip and talks with the other one."""
    k, clips = Kit(fig), build_library(fig)
    r, l = "right", "left"
    hip = k.hand_on_waist(r, height=.02, azimuth=84., pole=(.80, .62, -.30), wrist=-4.)

    def low(fwd=.04, out=.16):
        return k.hand(l, fwd, .93, out, pole=(.30, .15, -.95))

    def pose(*, rh=None, lh=None, head=(0., 0.), face="neutral", vis="rest", blink=0., lean=-1.5, side=0., **extra):
        return k.pose(rh=rh or hip, lh=lh or low(), lean=lean, side=side, head=head, face=face, vis=vis, blink=blink,
                      relaxed_right=1., relaxed_left=1., geometric_arm_depth=1., **extra)

    def opened(p, *sides):
        return replace(p, extra={**p.extra, **{f"open_{s}": 1. for s in sides}, **{f"relaxed_{s}": 0. for s in sides}})
    rest = pose()
    idle = [(0., rest), (.22, pose(side=1.)), (.34, pose(side=1., head=(-2., 0.), face="look_up")), (.46, pose(side=1., head=(-2., 0.), face="look_up")),
            (.52, pose(blink=1.)), (.58, rest), (.74, pose(side=-.8, head=(1.6, 0.), face="happy")), (.88, pose(side=-.8, head=(1.6, 0.), face="happy")), (1., rest)]
    for name in ("idle", "idle_side", "idle_back"):
        clips[name] = replace(clips[name], frames=24, ms=62, keys=idle)
    for name in ("walk", "walk_toward", "walk_away"):
        clips[name] = replace(clips[name], ms=88, keys=[(t, replace(p, lean=1., extra={**p.extra, "relaxed_right": 1., "relaxed_left": 1., "geometric_arm_depth": 1.}))
                                                        for t, p in clips[name].keys])
    for name in tuple(clips):
        if name != "talk" and not name.startswith("talk_"):
            continue
        mood = "neutral" if name == "talk" else name.removeprefix("talk_")
        offer = lambda up: k.hand(l, .30 + .16 * up, .74 - .22 * up, .26 + .14 * up, pole=(.55, .55, -.65), wrist=-6.)
        keys = [pose(), opened(pose(lh=offer(.4), vis="e", face=mood, head=(-1., 0.)), l), opened(pose(lh=offer(1.), vis="a", face="happy" if name == "talk" else mood, head=(-3., 0.), lean=-3.), l),
                opened(pose(lh=offer(.8), vis="o", face=mood, head=(-2., 0.)), l), opened(pose(lh=offer(.3), vis="m", face=mood, head=(1., 0.)), l), pose(vis="rest", face=mood)]
        clips[name] = replace(clips[name], frames=16, ms=66, keys=_cycle(keys))
    clips["think"] = replace(clips["think"], keys=_cycle([pose(head=(2.5, 0.), face="look_down"), pose(head=(2.5, 0.), face="look_down", blink=1.), pose(head=(-2., 0.), face="look_up"), rest]))
    # She hands over a card.
    give = pose(rh=k.hand(r, .80, .34, .10, pole=(.35, .60, -.55), wrist=-6.), face="happy", vis="e", head=(-3., 0.), lean=5.)
    card = lambda p: visible(replace(p, extra={**p.extra, "relaxed_right": 0.}), card=True)
    clips["interact"] = replace(clips["interact"], frames=14, ms=72, keys=[
        (0., rest), (.18, card(pose(rh=k.hand(r, .22, .62, .14, pole=(.45, .30, -.80))))), (.42, card(give)), (.76, card(give)), (.86, replace(give, extra={**give.extra, "relaxed_right": 0.})), (1., rest)])
    for name, source in (("front", "idle"), ("front_talk", "talk")):
        clips[name] = replace(clips[source], name=name, view="front")
    for name in ("attack_side",):
        clips[name] = replace(clips[name], turn=())
    if afloat:
        clips.update(_afloat(k, clips))
    return clips


def _afloat(k, clips):
    """She hangs upright in water with her eyes shut. Her arms and legs drift
    a little behind her body, and now and then she looks out."""
    def at(t, blink=1., **kw):
        wave = lambda lag: math.sin(math.tau * (t - lag))
        return k.pose(root=(0., .085 + .012 * wave(0.), 0.), lean=-3. + 1.5 * wave(.1), side=1.6 * wave(.30), head=(3. - 2.5 * wave(.18), 0.),
                      rh=k.hand("right", .10 + .03 * wave(.25), .74 + .05 * wave(.2), .46 + .05 * wave(.15), pole=(.75, .25, -.55), wrist=-8.),
                      lh=k.hand("left", .14 + .03 * wave(.35), .70 + .05 * wave(.3), .50 + .05 * wave(.25), pole=(.75, .25, -.55), wrist=-8.),
                      rf=k.bfoot("right", -.16 + .03 * wave(.4), .92 + .01 * wave(.12), .07), lf=k.bfoot("left", .20 + .03 * wave(.5), .84 + .015 * wave(.2), .10 + .015 * wave(.35)),
                      blink=blink, face="happy" if blink else "neutral", relaxed_right=1., relaxed_left=1., geometric_arm_depth=1., **kw)
    asleep = [(i / 12, at(i / 12)) for i in range(13)]
    awake = [(i / 12, at(i / 12, blink=float(i in (0, 1, 11, 12)))) for i in range(13)]
    drift = replace(clips["idle"], frames=32, ms=120, keys=asleep, view="front")
    speak = replace(drift, keys=awake)
    return {**{name: replace(drift, name=name) for name in ("idle", "idle_side", "idle_back", "front", "fight_idle")},
            **{name: replace(speak, name=name) for name in ("talk", "front_talk", "interact")}}


def _card(k):
    """The firm's card: violet, with its gold stone."""
    white, violet, gold, dark = (255, 255, 255, 255), (92, 44, 128, 255), (252, 200, 76, 255), (170, 108, 34, 255)

    def marks(d):
        k.poly(d, [k.at(0., -2.2), k.at(1.8, 0.), k.at(0., 2.4), k.at(-1.8, 0.)], gold)
        for a, b in (((0., -2.2), (0., 2.4)), ((-1.8, 0.), (1.8, 0.)), ((-.8, -1.1), (0., 0.)), ((.8, -1.1), (0., 0.))):
            k.line(d, [k.at(*a), k.at(*b)], dark, .3)
    return k.solid(("card",), lambda d: k.rrect(d, -4.6, -3.2, 4.6, 3.2, .7, white), violet, marks, outline=1.0, rim=.15, shade=.2)


def props(ctx, zmap):
    return [grip_part(ctx, zmap, "card", _card, offset=(5.6, 0.))]


def write(out_dir, *, look="sybil", views=VIEWS, clips=REVIEW_CLIPS):
    worn, spec = LOOKS[look], character_spec(look)
    library = motion_library(build(spec), worn.afloat)
    callback = partial(limb_projection.compile_clips, mode="readable", library=library, authored_clips=SHARED_CLIPS)
    with extras.using(head=partial(head_parts, look=worn.head), dress=worn.dress, post_head=(props,)):
        files = rig.write_character(spec, Path(out_dir), frame_bottom_padding=18 if worn.afloat else 0, clips=callback, library=library, clips_by_view={v.key: tuple(clips) for v in views})
    limb_projection.prepare_art(files.svg_path, files.rigs, mode="readable")
    return files


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--look", choices=sorted(LOOKS), default="sybil")
    p.add_argument("--clips", nargs="+", default=list(REVIEW_CLIPS))
    args = p.parse_args(argv)
    for path in write(args.output, look=args.look, clips=args.clips).rigs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
