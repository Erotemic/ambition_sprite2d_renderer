"""Commodore Thermidor the Thrice-Boiled: a lobster with an anchor."""
from __future__ import annotations

from dataclasses import replace
from functools import partial
import math
from pathlib import Path

from ...chargen import extras, rig
from ...chargen.ability_parts import visible
from ...chargen.body import build
from ...chargen.motion import Clip, Kit, _cycle, build_library
from ...chargen.spec import Body, CharacterSpec, Hair, Outfit, Palette, check
from . import _chargen_study
from . import _thermidor_crew as crew

TARGET_NAME = "rival_captain"
SHELL = crew.Shell("#d9402f", "#f58a52")


PLUM = "#63307c"
#: He is drawn smaller than he is (205 cm, the catalog), so that the anchor has room in the frame.
DRAWN_CM = 158
#: Seconds of each strike: the warning, the strike, the time he is open.
SNAP, CLEAVE, SWEEP, ROCKET = (.52, .14, .66), (.80, .14, .96), (.62, .20, .78), (.86, .46, 1.18)
STRIKES = {"claw_snap": SNAP, "anchor_cleave": CLEAVE, "anchor_sweep": SWEEP, "tail_rocket": ROCKET}
#: His set piece: the claw, the low sweep and the cleave, one after the other. Each has the second at
#: which its own seconds start. The first two are open for a shorter time than when they come alone.
COURSES = (("claw_snap", 0.), ("anchor_sweep", 1.12), ("anchor_cleave", 2.40))
COURSES_S = 2.40 + sum(CLEAVE)
ROWS = ("idle", "notice", "walk", "run", "jump", "fall", "land", "fight_idle", "fight_walk", *STRIKES, "three_courses",
        "hurt", "hit_high", "hit_mid", "hit_low", "hit_air", "launch_up", "launch_horizontal", "launch_down", "tumble",
        "prone_face_up", "prone_face_down", "getup", "grabbed", "death", "death_idle", "talk", "taunt")


def spec():
    return check(CharacterSpec(
        name="Commodore Thermidor", base="heavy_male",
        body=Body(height_cm=DRAWN_CM, head=.155, shoulders=1.22, chest=1.35, waist=1.35, hips=1.15, belly=.85, legs=.92, neck=.8, limbs=1.2, age=.5),
        palette=Palette(skin=SHELL.base, hair="#33294a"), hair=Hair(style="bald"),
        outfit=Outfit(top="shirt", neckline="crew", sleeves="long", top_color=crew.CREAM, outer="coat", outer_length="knee", outer_color=PLUM, trim_color=crew.GOLD, outer_open=True,
                      outer_flare=.8, outer_vent=.6, outer_finish="piped", bottom="trousers", bottom_color="#efe3c8", shoes="boots", shoe_style="chunky", shoe_color="#40303c", accessories=["belt"], accent_color=crew.GOLD)))


def motion_library(fig):
    k, clips = Kit(fig), build_library(fig, "blade")
    R, L = "right", "left"
    wide = lambda p, slung=False: visible(p, claw_open=True, claw_shut=False, haft=not slung, slung=slung)
    shut = lambda p, slung=False: visible(p, claw_open=False, claw_shut=True, haft=not slung, slung=slung)

    def sling(clip):
        """The anchor is on his shoulder for the whole clip."""
        return replace(clip, keys=[(t, visible(p, haft=False, slung=True)) for t, p in clip.keys])
    # The anchor lies back over his shoulder. The claw is his other half.
    over = lambda fwd=.24, down=.20, item=158.: k.hand(R, fwd, down, .20, pole=(.8, .7, -.4), item=item)
    low = lambda fwd=.34, down=.66: k.hand(L, fwd, down, .22, pole=(.8, .5, -.5))
    feet = lambda f=.13, b=-.13: dict(rf=k.foot(R, f, 0., .08), lf=k.foot(L, b, 0., .08))

    def rest(**kw):
        return shut(k.pose(**{**dict(rh=over(), lh=low(), lean=-3., head=(-2., 0.), root=(0., -.02, 0.)), **feet(), **kw}))
    clips["idle"] = replace(clips["idle"], frames=24, ms=90, view="front_3q", keys=[
        (0., rest()), (.16, rest(root=(0., -.028, 0.), lean=-1.)), (.34, rest(lean=-5., head=(-6., 0.))), (.46, rest(lean=-5., head=(-6., 0.), blink=1.)), (.50, rest(lean=-4.)),
        (.56, wide(rest(lh=low(.42, .48)))), (.62, rest(lh=low(.42, .48))), (.68, wide(rest(lh=low(.42, .48)))), (.74, rest(lh=low(.42, .48))), (.86, rest(root=(0., -.026, 0.))), (1., rest())])
    # He is not in a hurry. The coat, the claw and the anchor go with him.
    for name in ("walk", "run", "fight_walk"):
        fast = name == "run"
        clips[name] = replace(clips[name], ms=clips[name].ms + (6 if fast else 22), keys=[(t, shut(replace(
            p, lean=11. if fast else -2., hands={R: over(.24, .22 + (.03 if i % 2 else 0.), 164. if fast else 158.), L: low(.42 if fast else .34 + .05 * math.sin(math.tau * t), .52 if fast else .64)}))) for i, (t, p) in enumerate(clips[name].keys)])
    for name in ("jump", "fall", "land"):
        clips[name] = replace(clips[name], keys=[(t, shut(replace(p, hands={R: over(.20, .10 if name == "fall" else .2, 150.), L: low(.45, .25 if name == "fall" else .5)}))) for t, p in clips[name].keys])
    ready = rest(lean=5., root=(0., -.045, 0.), head=(-4., 0.), lh=low(.58, .30), face="determined", **feet(.2, -.2))
    clips["fight_idle"] = replace(clips["fight_idle"], frames=12, ms=80, keys=_cycle([ready, wide(replace(ready, lean=7.)), replace(ready, lean=3.)]))
    # First sight: he draws himself up, and the claw opens over his head.
    grand = wide(rest(lean=-11., head=(-10., 0.), root=(0., .0, 0.), lh=k.hand(L, .36, -.80, .28, pole=(.8, .2, -.6)), face="angry", vis="a"))
    clips["notice"] = Clip("notice", 9, 60, False, [(0., rest(face="surprised")), (.4, grand), (1., grand)], "side", "misc")
    clips["taunt"] = Clip("taunt", 16, 80, False, [(0., rest()), (.2, grand), (.34, shut(grand)), (.46, grand), (.58, shut(grand)), (.75, grand), (1., rest())], "front_3q", "misc")
    say = lambda up: k.hand(L, .40 + .16 * up, .50 - .60 * up, .24, pole=(.8, .4, -.5))
    clips["talk"] = replace(clips["talk"], frames=18, ms=76, view="front_3q", keys=_cycle([
        rest(vis="m"), wide(rest(lh=say(.6), vis="a", lean=-5., head=(-6., 0.))), rest(lh=say(.9), vis="o", lean=-6.), wide(rest(lh=say(1.), vis="a", head=(-9., 0.), lean=-7.)), rest(lh=say(.6), vis="e"), rest(lh=say(.2), vis="a")]))

    timed = {}

    def strike(name, frames, keys):
        """Keys are in seconds of the move."""
        total = sum(STRIKES[name])
        timed[name] = list(keys)
        keys[0], keys[-1] = ((s, visible(p, haft=False, slung=True)) for s, p in (keys[0], keys[-1]))
        clips[name] = Clip(name, frames, round(1000 * total / frames), False, [(s / total, p) for s, p in keys], "side", "attack")
    base = feet(.24, -.24)
    fight = dict(face="angry", **base)
    # 1. The claw: drawn back beside his ear, open; then it comes out straight and shuts.
    a, b, c = SNAP
    drawn = wide(rest(lean=-13., root=(-.03, -.05, 0.), lh=k.hand(L, -.10, -.26, .34, pole=(.5, -.3, -.9)), **fight))
    out = dict(lean=30., head=(-18., 0.), root=(.13, -.13, 0.), lh=k.hand(L, 1.10, .16, .04, pole=(.5, .6, -.3)), **fight)
    strike("claw_snap", 26, [(0., rest()), (.20, drawn), (a - .06, wide(replace(drawn, lean=-16.))), (a + .02, wide(rest(**out))), (a + .06, shut(rest(**out, vis="a"))), (a + b + .10, shut(rest(**out))),
                             (a + b + .34, shut(rest(**{**out, "lean": 12., "lh": low(.70, .50), "face": "pained"}))), (a + b + c, rest())])
    # 2. The anchor: up over his hat and held there, then down into the deck, where it sticks.
    a, b, c = CLEAVE
    hold = lambda fwd, down, item: dict(rh=k.hand(R, fwd, down, .10, pole=(.7, .5, -.5), item=item), lh=low(.50, .30))
    up = shut(rest(lean=-15., head=(4., 0.), root=(-.03, -.03, 0.), **hold(.04, -.92, 118.), **fight))
    high = shut(rest(lean=-19., head=(8., 0.), root=(-.045, -.045, 0.), **hold(-.02, -.94, 134.), **fight))
    down = shut(rest(lean=30., head=(-16., 0.), root=(.05, -.13, 0.), vis="a", **hold(.86, .34, -28.), **fight))
    stuck = shut(rest(lean=26., head=(-12., 0.), root=(.045, -.12, 0.), **hold(.82, .40, -30.), **{**fight, "face": "pained"}))
    tug = shut(rest(lean=8., head=(-6., 0.), root=(-.03, -.12, 0.), **hold(.90, .46, -26.), **{**fight, "face": "pained"}))
    strike("anchor_cleave", 38, [(0., rest()), (.30, up), (.42, high), (a - .06, high), (a + .02, down), (a + b, stuck), (a + b + .22, stuck), (a + b + .36, tug), (a + b + .48, stuck), (a + b + .60, tug),
                                 (a + b + .74, shut(rest(lean=-6., **hold(.50, .20, 60.), **fight))), (a + b + c, rest())])
    # 3. The low sweep: the anchor drags behind him, then goes round at the height of a boot.
    a, b, c = SWEEP
    behind = shut(rest(lean=16., head=(-14., 0.), root=(-.03, -.13, 0.), **{**hold(-.62, .62, 196.), "lh": k.hand(L, .66, .10, .1)}, **fight))
    along = shut(rest(lean=24., head=(-14., 0.), root=(.05, -.17, 0.), vis="a", **{**hold(.76, .60, -8.), "lh": k.hand(L, -.30, .30, .3)}, **fight))
    past = shut(rest(lean=18., head=(-10., 0.), root=(.06, -.14, 0.), **{**hold(.80, .30, 14.), "lh": k.hand(L, -.36, .36, .3)}, **{**fight, "face": "pained"}))
    strike("anchor_sweep", 32, [(0., rest()), (.24, behind), (a - .05, replace(behind, lean=19.)), (a + .02, along), (a + b, along), (a + b + .16, past), (a + b + .46, past), (a + b + c, rest())])
    # The grand one. A lobster goes backwards when it means it: he sits, coils, and goes off along the deck tail first.
    a, b, c = ROCKET
    coil = wide(rest(lean=34., head=(-26., 0.), root=(-.05, -.27, 0.), rh=over(.36, .30, 170.), lh=k.hand(L, .72, -.10, .1), **{**fight, **feet(.16, -.10)}))
    fly = shut(k.pose(root=(.0, -.02, 0.), spin=-122., lean=26., head=(16., 0.), rh=k.hand(R, .30, -.30, .2, item=150.), lh=k.hand(L, .40, -.50, .3), rf=k.bfoot(R, .62, .50, toe=-10), lf=k.bfoot(L, .50, .60, toe=-10), face="happy", vis="a"))
    # He leans on the anchor until the deck stops going round.
    prop = dict(rh=k.hand(R, .86, .30, .10, pole=(.7, .5, -.5), item=-32.), lh=low(-.10, .80))
    dizzy = lambda lean, nod: shut(rest(lean=lean, head=(nod, 6.), root=(.02, -.10, 0.), **prop, **{**fight, "face": "pained"}))
    strike("tail_rocket", 46, [(0., rest()), (.26, coil), (.44, replace(coil, lean=38.)), (.60, coil), (a - .06, replace(coil, lean=40.)), (a + .04, fly), (a + b, fly), (a + b + .16, dizzy(30., 14.)), (a + b + .38, dizzy(20., -14.)), (a + b + .60, dizzy(27., 12.)), (a + b + .82, dizzy(19., -8.)),
                               (a + b + c, rest())])
    # The three together. A course goes into the next one, so the rests between them are left out.
    keys = [(0., visible(rest(), haft=False, slung=True))]
    for i, (name, start) in enumerate(COURSES):
        end = COURSES[i + 1][1] if i + 1 < len(COURSES) else COURSES_S
        for t, p in timed[name][1:-1]:
            if start + t < end + 1e-6:
                keys.append((start + t, visible(p, haft=False, slung=True) if name == "claw_snap" else p))
    keys.append((COURSES_S, visible(rest(), haft=False, slung=True)))
    clips["three_courses"] = Clip("three_courses", 86, round(1000 * COURSES_S / 86), False, [(t / COURSES_S, p) for t, p in keys], "side", "attack")
    # In a strike the anchor leaves his shoulder with the first key.
    for name in ("idle", "walk", "run", "fight_walk", "fight_idle", "jump", "fall", "land", "notice", "taunt", "talk", "claw_snap"):
        clips[name] = sling(clips[name])
    crew.fall_forward(k, clips, 52., back=-.22)
    return clips


STRIKE_BINDINGS = {name: {"animation": name, "events": [{"t": a / (a + b + c), "event": "hitbox_active_start", "source": f"{TARGET_NAME}.{name}"},
                                                        {"t": (a + b) / (a + b + c), "event": "hitbox_active_end", "source": f"{TARGET_NAME}.{name}"}]} for name, (a, b, c) in STRIKES.items()}
STRIKE_BINDINGS["three_courses"] = {"animation": "three_courses", "events": [
    {"t": (start + at) / COURSES_S, "event": event, "source": f"{TARGET_NAME}.{name}"} for name, start in COURSES
    for at, event in ((STRIKES[name][0], "hitbox_active_start"), (sum(STRIKES[name][:2]), "hitbox_active_end"))]}
ACTOR_METADATA = crew.actor_metadata(
    "npc_rival_captain", "Commodore Thermidor", ["pirate", "lobster", "heavy", "enemy"], "Heavy",
    "A big lobster in a plum coat with gold on it, a bicorne with a pot lid for a badge, and a bib that he wears like a medal. He carries an anchor and has one great claw.",
    "He leads the crew that boards Roo's ship. The claw is quick and close, the anchor comes down or goes round low, and he flies along the deck tail first.",
    {**{f"action.{n}": b for n, b in STRIKE_BINDINGS.items()}, "action.melee.primary": STRIKE_BINDINGS["three_courses"]})


def write(out_dir, rows):
    character = spec()
    with extras.using(partial(crew.shell_tail, SHELL), crew.epaulettes, crew.bib, partial(crew.claws, SHELL, crew.anchor, great=.92), head=partial(crew.lobster_head, SHELL), dress=crew.bare_hands):
        return rig.write_character(character, Path(out_dir), rows=rows, library=motion_library(build(character)), frame_bottom_padding=30)


preview = write


def render(out_dir, **opts):
    del opts
    return _chargen_study.publish(write, spec(), target=TARGET_NAME, metadata=ACTOR_METADATA, rows=ROWS, out_dir=out_dir)


def render_portraits(out_dir, **opts):
    del opts
    return _chargen_study.portraits(write, target=TARGET_NAME, out_dir=out_dir, still="portrait", clips={"default": ("idle", 8, True), "portrait": ("idle", 1, False), "talking": ("talk", 9, True)})


TARGETS = {TARGET_NAME: {"render": render, "render_portraits": render_portraits, "actor_metadata": ACTOR_METADATA}}
