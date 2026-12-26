"""The deckhands of Commodore Thermidor: three prawns with carving forks.

One body and one set of moves; the shell, the shirt and the thing on the head
differ, so that three together are three people.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial
import math
from pathlib import Path

from ...chargen import extras, rig
from ...chargen.body import build
from ...chargen.motion import Clip, Kit, _cycle, build_library
from ...chargen.spec import Body, CharacterSpec, Hair, Outfit, Palette, check
from . import _chargen_study
from . import _thermidor_crew as crew


@dataclass(frozen=True)
class Hand:
    character_id: str
    name: str
    shell: crew.Shell
    hat: str
    shirt: str
    breeches: str
    body: dict
    art: str


HANDS = {
    "rival_deckhand": Hand("npc_rival_deckhand", "Potluck Percy", crew.Shell("#f2703f", "#ffc08a"), "saucepan", "#efe3c8", "#4a3a66", dict(belly=.35, chest=1.0, waist=1.1, limbs=.95),
                           "A coral prawn with a copper saucepan on its head."),
    "rival_deckhand_blue": Hand("npc_rival_deckhand_blue", "Skillet Sue", crew.Shell("#3f7fc4", "#a9dcf2"), "frying_pan", "#f2c14e", "#5b3550", dict(belly=.05, chest=.92, waist=.92, limbs=.86, legs=1.06),
                                "A tall blue prawn with an iron frying pan on its head."),
    "rival_deckhand_tiger": Hand("npc_rival_deckhand_tiger", "Colander Cole", crew.Shell("#e9b27a", "#fff0cf", "#6d3a4a"), "colander", "#4f8f6a", "#3b3348", dict(belly=.75, chest=1.15, waist=1.3, limbs=1.08, legs=.9),
                                 "A short round tiger prawn with a steel colander on its head."),
}
#: Seconds of the thrust: the warning, the strike, the time it is open.
THRUST = (.50, .12, .56)
#: And of the same thrust at a run.
CHARGE = (.36, .24, .62)
STRIKES = {"fork_thrust": THRUST, "fork_charge": CHARGE}
ROWS = ("idle", "notice", "walk", "run", "jump", "fall", "land", "fight_idle", "fight_walk", *STRIKES,
        "hurt", "hit_high", "hit_mid", "hit_low", "hit_air", "launch_up", "launch_horizontal", "launch_down", "tumble",
        "prone_face_up", "prone_face_down", "getup", "grabbed", "death", "death_idle", "talk")


def spec(target="rival_deckhand"):
    h = HANDS[target]
    return check(CharacterSpec(
        name=h.name, base="slim_male",
        body=Body(**{**dict(height_cm=150, head=.17, shoulders=.95, hips=1., neck=.85, age=.3), **h.body}),
        palette=Palette(skin=h.shell.base, hair="#33294a"), hair=Hair(style="bald"),
        outfit=Outfit(top="tshirt", neckline="crew", sleeves="short", top_color=h.shirt, outer="none", bottom="shorts", bottom_color=h.breeches, shoes="none", accessories=["belt"], accent_color="#5a3a2c")))


def motion_library(fig):
    k, clips = Kit(fig), build_library(fig, "blade")
    R, L = "right", "left"
    feet = lambda f=.12, b=-.12, out=.06: dict(rf=k.foot(R, f, 0., out), lf=k.foot(L, b, 0., out))
    # The fork stands on its haft beside a prawn that has nothing to do.
    upright = lambda fwd=.66, down=.36, item=84.: k.hand(R, fwd, down, .18, pole=(.8, .7, -.4), item=item)
    level = lambda fwd=.40, down=.46, item=14., two=16.: k.hand(R, fwd, down, .12, pole=(.7, .7, -.4), item=item, two_hand=two)

    def point(fwd, down, lean, item=0.):
        """The fork held level at a place in the world: a hand is placed in the frame of a trunk that leans."""
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        return level(fwd * c + down * s, down * c - fwd * s, item + lean)
    hang = k.hand(L, .16, .72, .24, pole=(.9, .2, -.5))

    def rest(**kw):
        return k.pose(**{**dict(rh=upright(), lh=hang, lean=6., head=(-4., 0.), root=(0., -.03, 0.)), **feet(), **kw})
    clips["idle"] = replace(clips["idle"], frames=24, ms=85, view="front_3q", keys=[
        (0., rest()), (.18, rest(root=(0., -.045, 0.), lean=8.)), (.34, rest(lean=5., head=(-8., 5.))), (.44, rest(lean=5., head=(-8., 5.), blink=1.)), (.48, rest(lean=5., head=(-8., 5.))),
        (.60, rest(root=(0., -.045, 0.), head=(4., -6.))), (.80, rest(head=(4., -6.), lean=8.)), (1., rest())])
    for name in ("walk", "run", "fight_walk"):
        fast = name != "walk"
        clips[name] = replace(clips[name], keys=[(t, replace(p, lean=16. if name == "run" else 9., hands={
            **p.hands, R: level(.46, .40, 16. + 5. * math.sin(math.tau * t), 0.) if fast else upright(.62, .40, 80. + 5. * math.sin(math.tau * t))})) for t, p in clips[name].keys])
    for name in ("jump", "fall", "land"):
        clips[name] = replace(clips[name], keys=[(t, replace(p, hands={**p.hands, R: level(.42, .30, 34., 0.)})) for t, p in clips[name].keys])
    ready = rest(rh=level(), lean=14., head=(-12., 0.), root=(0., -.06, 0.), face="determined", **feet(.22, -.22))
    clips["fight_idle"] = replace(clips["fight_idle"], frames=10, ms=70, keys=_cycle([ready, replace(ready, lean=17., root=(0., .07 * k.H, 0.)), replace(ready, lean=12.)]))
    # First sight: both feelers up, a hop, and the fork shaken at the sky.
    hop = k.pose(root=(0., .07, 0.), lean=-10., head=(-12., 0.), rh=k.hand(R, .30, -.60, .22, item=86.), lh=k.hand(L, .20, -.70, .3), rf=k.bfoot(R, .22, .78), lf=k.bfoot(L, -.10, .84), face="surprised", vis="a")
    shout = rest(lean=-6., head=(-8., 0.), rh=k.hand(R, .34, -.44, .22, item=80.), lh=k.hand(L, .10, .30, .4), face="angry", vis="a", **feet(.2, -.2))
    clips["notice"] = Clip("notice", 9, 45, False, [(0., rest(face="surprised")), (.3, hop), (.55, shout), (.75, replace(shout, lean=-2.)), (1., shout)], "side", "misc")
    say = lambda up: k.hand(L, .34 + .2 * up, .60 - .5 * up, .26, pole=(.8, .4, -.5))
    clips["talk"] = replace(clips["talk"], frames=14, ms=74, view="front_3q", keys=_cycle([rest(vis="m"), rest(lh=say(.7), vis="a", head=(-6., 4.)), rest(lh=say(1.), vis="o", lean=3.), rest(lh=say(.6), vis="a", head=(0., -4.)), rest(lh=say(.2), vis="e")]))

    def strike(name, frames, keys):
        total = sum(STRIKES[name])
        clips[name] = Clip(name, frames, round(1000 * total / frames), False, [(s / total, p) for s, p in keys], "side", "attack")
    fight = dict(face="angry", **feet(.30, -.28))
    # The points go back past the ear and stay there. Then the whole prawn follows them out.
    a, b, c = THRUST
    back = rest(rh=point(-.42, .26, -8., 4.), lean=-8., head=(2., 0.), root=(-.07, -.09, 0.), **fight)
    out = rest(rh=point(.90, .26, 30.), lean=30., head=(-20., 0.), root=(.07, -.12, 0.), vis="a", **fight)
    tired = rest(rh=point(.62, .62, 26., -26.), lean=26., head=(-6., 0.), root=(.05, -.11, 0.), **{**fight, "face": "pained"})
    strike("fork_thrust", 24, [(0., ready), (.18, back), (a - .05, replace(back, lean=-11.)), (a + .02, out), (a + b, out), (a + b + .16, tired), (a + b + .36, replace(tired, lean=22.)), (a + b + c, ready)])
    a, b, c = CHARGE
    low = rest(rh=point(-.10, .50, 30., 3.), lean=30., head=(-24., 0.), root=(0., -.13, 0.), **{**fight, **feet(.34, -.34)})
    ram = k.pose(root=(.05, -.10, 0.), lean=42., head=(-34., 0.), rh=point(.84, .42, 42.), lh=hang, rf=k.foot(R, .46, .02, .05), lf=k.foot(L, -.50, .08, .05, toe=30), face="angry", vis="a")
    strike("fork_charge", 24, [(0., rest(rh=level(), lean=18.)), (.14, low), (a - .04, replace(low, lean=33.)), (a + .04, ram), (a + b, ram), (a + b + .18, tired), (a + b + .44, tired), (a + b + c, ready)])
    crew.fall_forward(k, clips, 2.)
    return clips


def write(out_dir, rows, target="rival_deckhand"):
    character, hand = spec(target), HANDS[target]
    with extras.using(partial(crew.shell_tail, hand.shell, size=.92), crew.neckerchief, partial(crew.claws, hand.shell, crew.fork),
                      head=partial(crew.prawn_head, hand.shell, hand.hat), dress=crew.bare_hands):
        return rig.write_character(character, Path(out_dir), rows=rows, library=motion_library(build(character)), frame_bottom_padding=16)


preview = write


def _bindings(target):
    out = {f"action.{n}": {"animation": n, "events": [{"t": a / (a + b + c), "event": "hitbox_active_start", "source": f"{target}.{n}"},
                                                      {"t": (a + b) / (a + b + c), "event": "hitbox_active_end", "source": f"{target}.{n}"}]} for n, (a, b, c) in STRIKES.items()}
    return {**out, "action.melee.primary": out["action.fork_thrust"]}


def _metadata(target):
    h = HANDS[target]
    return crew.actor_metadata(h.character_id, h.name, ["pirate", "prawn", "enemy"], "Light", h.art + " It wears the red and white check of its crew and carries a carving fork.",
                               "It boards with its crew. It draws the fork back, and then it thrusts.", _bindings(target))


def _render(target, out_dir, **opts):
    del opts
    return _chargen_study.publish(partial(write, target=target), spec(target), target=target, metadata=_metadata(target), rows=ROWS, out_dir=out_dir)


def _portraits(target, out_dir, **opts):
    del opts
    return _chargen_study.portraits(partial(write, target=target), target=target, out_dir=out_dir, still="portrait", clips={"default": ("idle", 8, True), "portrait": ("idle", 1, False), "talking": ("talk", 7, True)})


TARGETS = {t: {"render": partial(_render, t), "render_portraits": partial(_portraits, t), "actor_metadata": _metadata(t)} for t in HANDS}
