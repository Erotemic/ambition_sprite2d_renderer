"""Chairman Quison on the CharGen skeleton; the production ``quison`` target publishes it.

The maintainer's concept sheet (2026-12-26, design B, "The Kitchen General")
is the reference. The figure places and moves him; ``kitchen`` draws his body
and clothes, and ``cartoon_head`` draws his head.
"""
from __future__ import annotations

import argparse
import math
from dataclasses import replace
from functools import partial
from pathlib import Path

from ...chargen import extras, limb_projection, rig
from ...chargen.ability_parts import grip_part, visible
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Kit, _cycle, build_library
from ...chargen.sheets import TOWNSFOLK_ROWS
from ...chargen.spec import Body, CharacterSpec, Hair, Outfit, Palette, check
from .cartoon_head import INK, curve, head_parts
from .kitchen import dress

#: The rows the game reads: a resident's, and two of his own.
ROWS = (*TOWNSFOLK_ROWS, "front", "front_talk", "celebrate", "taunt")
REVIEW_CLIPS = ("idle", "walk", "talk", "interact", "celebrate", "taunt")
HEIGHT_CM = 201


def character_spec():
    return check(CharacterSpec(
        name="Quison", base="heavy_male", family="crew_giant",
        body=Body(height_cm=HEIGHT_CM, head=.135, shoulders=1.16, chest=1.2, waist=1.12, hips=1.1, belly=.30, legs=.92, neck=.8, limbs=1.3, age=.5),
        palette=Palette(skin="#eba873", hair="#42262a", eyes="#42262a"), hair=Hair(style="bun"),
        outfit=Outfit(top="shirt", neckline="v", sleeves="short", outer="none", bottom="trousers", shoes="boots")))


def motion_library(fig):
    """He stands wide with a fist on his hip and his chin up, and he does
    nothing small: he laughs from the belly and talks with his whole arm."""
    k, clips = Kit(fig), build_library(fig)
    r, l = "right", "left"
    # The fist is on the sash, clear of a trunk that is wider than the figure's.
    fist = k.hand(r, .16, .70, .34, pole=(.95, .12, -.35), wrist=8.)
    hang = k.hand(l, .10, .92, .36, pole=(.8, .1, -.6))

    def pose(*, rh=None, lh=None, head=(-4., 0.), lean=-3., side=0., up=0., **kw):
        return k.pose(rh=rh or fist, lh=lh or hang, rf=k.foot(r, .05, 0., .10), lf=k.foot(l, -.05, 0., .10), root=(0., up - .012, 0.),
                      head=head, lean=lean, side=side, geometric_arm_depth=1., **kw)

    def opened(p):
        return replace(p, extra={**p.extra, "open_left": 1.})
    rest = pose()
    breath = pose(up=.006, lean=-4.)
    # He looks round his kitchen, breathes in, and laughs.
    ha = [pose(face="happy", head=(-13. + 4. * (i % 2), 0.), lean=-7. + 2. * (i % 2), up=.008 * (1 - i % 2)) for i in range(5)]
    idle = [(0., rest), (.14, breath), (.26, rest), (.30, pose(blink=1.)), (.34, rest), (.46, breath), (.54, pose(head=(0., 0.), side=1.)),
            *((.60 + .06 * i, p) for i, p in enumerate(ha)), (.92, pose(face="happy", head=(-6., 0.))), (1., rest)]
    for name in ("idle", "idle_back"):
        clips[name] = replace(clips[name], frames=32, ms=78, keys=idle)
    for name in ("walk", "walk_toward", "walk_away"):
        # He is heavy: he leans back, his arms go wide round his belly.
        clips[name] = replace(clips[name], ms=96, keys=[(t, replace(p, lean=-2., extra={**p.extra, "geometric_arm_depth": 1.}, hands={
            side: replace(h, at=(h.at[0] + (-.20 if side == r else .20) * k.A, h.at[1], h.at[2])) for side, h in p.hands.items()})) for t, p in clips[name].keys])
    present = lambda up: k.hand(l, .30 + .20 * up, .62 - .52 * up, .46 + .16 * up, pole=(.8, .4, -.5), wrist=-10.)
    for name in [n for n in clips if n == "talk" or n.startswith("talk_")]:
        mood = "neutral" if name == "talk" else name.removeprefix("talk_")
        loud = "happy" if name == "talk" else mood
        clips[name] = replace(clips[name], frames=18, ms=68, keys=_cycle([
            pose(vis="m", face=mood), opened(pose(lh=present(.3), vis="e", face=mood)), opened(pose(lh=present(1.), vis="a", face=loud, head=(-10., 0.), lean=-6.)),
            opened(pose(lh=present(.9), vis="o", face=mood, head=(-6., 0.))), opened(pose(lh=present(.6), vis="a", face=mood, side=1.)), opened(pose(lh=present(.2), vis="e", face=mood))]))
    # The judge at work: the bowl in his left hand, the noodles up to his mouth, the verdict.
    bowl = lambda p: visible(p, bowl=True)
    chop = lambda p, long=True: visible(p, bowl=True, chopsticks=True, noodles=long)
    hold = k.hand(l, .56, .52, .14, pole=(.75, .5, -.5), wrist=0.)
    dip = k.hand(r, .60, .30, .06, pole=(.95, .25, -.2), wrist=-10.)
    lift = k.hand(r, .40, -.15, .12, pole=(.95, .30, -.1), wrist=-6.)
    clips["interact"] = replace(clips["interact"], frames=26, ms=84, keys=[
        (0., rest), (.10, bowl(pose(lh=hold, head=(4., 0.)))), (.20, chop(pose(lh=hold, rh=dip, head=(8., 0.), face="look_down"), False)), (.34, chop(pose(lh=hold, rh=lift, head=(-6., 0.), vis="a"))),
        (.50, chop(pose(lh=hold, rh=lift, head=(-9., 0.), vis="o"))), (.58, chop(pose(lh=hold, rh=dip, head=(-3., 0.), face="look_up", vis="m"), False)),
        (.70, bowl(pose(lh=hold, head=(-3., 0.), face="look_up"))), (.78, bowl(pose(lh=hold, face="happy", head=(-14., 0.), lean=-8.))), (.90, bowl(pose(lh=hold, face="happy", head=(-10., 0.), lean=-5.))), (1., rest)])
    # My udon! He holds a fistful of noodles over his head and laughs.
    high = lambda d=0.: k.hand(l, .50, -.62 + d, .26, pole=(.9, .3, -.2), wrist=0.)
    udon = lambda p: visible(p, udon=True)
    clips["celebrate"] = replace(clips["celebrate"], frames=20, ms=80, loop=True, keys=_cycle([
        udon(pose(lh=high(), face="happy", head=(-12., 0.), lean=-7.)), udon(pose(lh=high(-.06), face="happy", head=(-8., 0.), lean=-5., up=.008)),
        udon(pose(lh=high(.03), face="happy", head=(-13., 0.), lean=-8.)), udon(pose(lh=high(-.05), face="happy", head=(-9., 0.), lean=-5., up=.008))]))
    # To the kitchens! He points the way.
    point = opened(pose(lh=k.hand(l, .96, .02, .12, pole=(.7, .5, -.5)), face="determined", vis="a", head=(-2., 0.), lean=5.))
    clips["taunt"] = replace(clips["taunt"], frames=14, ms=76, keys=[(0., rest), (.18, pose(lh=k.hand(l, .1, .2, .5), lean=-8.)), (.34, point), (.74, point), (1., rest)])
    for name, source in (("front", "idle"), ("front_talk", "talk")):
        clips[name] = replace(clips[source], name=name, view="front")
    clips["attack_side"] = replace(clips["attack_side"], turn=())
    return clips


# ---- what he holds -----------------------------------------------------------------------

UDON, UDON_SHADE = (255, 246, 222, 255), (222, 190, 150, 255)
CLAY, CLAY_GOLD = (118, 58, 48, 255), (240, 176, 66, 255)


def strand(k, d, points, wide=1.5):
    k.stroke(d, curve(points), INK, wide + 1.3)
    k.stroke(d, curve(points), UDON, wide)


def _bowl(k):
    def back(d):
        k.oval(d, (0., -4.2), 9.6, 2.6, INK)
        k.oval(d, (0., -4.2), 8.6, 1.9, (206, 142, 84, 255))
        for x, y in ((-5., -5.2), (-1.8, -6.2), (2., -6.), (5.2, -5.)):
            strand(k, d, [(x - 2.4, y + 1.2), (x - 1.2, y - .8), (x + 1.2, y - .8), (x + 2.4, y + 1.2)])

    def gold(d):
        for x in (-5.4, -1.8, 1.8, 5.4):
            k.stroke(d, curve([(x - 1.3, -.4), (x, -1.6), (x + 1.3, -.4), (x, .4)]), CLAY_GOLD, .6)
        k.stroke(d, [(-8.6, -3.2), (0., -2.4), (8.6, -3.2)], CLAY_GOLD, .7)
    side = [(-9.4, -4.)] + curve([(-9.4, -4.), (0., -2.6), (9.4, -4.)]) + curve([(9.4, -4.), (7.4, 1.8), (3.6, 4.4), (-3.6, 4.4), (-7.4, 1.8), (-9.4, -4.)])
    return k.piece(("bowl",), back) + k.solid(("side",), lambda d: k.poly(d, side, (255, 255, 255, 255)), CLAY, gold, outline=1.1, rim=0., shade=.25)


def _chopsticks(k):
    def paint(d):
        for y in (-.7, .8):
            k.stroke(d, [(-4., y * 1.6), (13., y * .5)], INK, 1.9)
            k.stroke(d, [(-4., y * 1.6), (13., y * .5)], (196, 72, 52, 255), .9)
    return k.piece(("chopsticks",), paint)


def _noodles(k):
    """Noodles that hang from the ends of the chopsticks."""
    def paint(d):
        for x, long in ((9.4, 13.), (11., 15.), (12.6, 12.)):
            strand(k, d, [(x + .8, 1.), (x, -1.2), (x - .6, 2.), (x - .2, long * .6), (x - 1., long)], 1.2)
    return k.piece(("noodles",), paint)


def _udon(k):
    """A fistful of fat udon: loops over his fist, long ends under it."""
    def paint(d):
        for loop in ([(-3.6, 5.), (-7.4, -2.), (-3., -4.6), (.4, -1.), (-1.6, 12.)], [(3.4, 7.), (6.4, -1.4), (2.6, -4.4), (-.8, -1.2), (1.2, 16.)],
                     [(-2.4, -1.), (-3.4, 8.), (-2.6, 17.), (-3.8, 21.)], [(2.4, -1.), (3.2, 8.), (4.2, 14.), (3.4, 19.)], [(0., -2.), (-.4, 9.), (.6, 18.), (-.2, 24.)]):
            strand(k, d, loop, 1.9)
    return k.piece(("udon",), paint)


def upright(ctx, zmap, name, paint, side, offset, size=1., angle=0., behind=False):
    """A thing in his hand. ``angle`` makes it hang or stand level in the pose
    that shows it, in the three-quarter view that draws those rows."""
    return grip_part(ctx, zmap, name, paint, side=side, offset=offset, size=size, angle=angle, behind=behind)


def props(ctx, zmap):
    return [upright(ctx, zmap, "bowl", _bowl, "left", (3., -3.), 1.05, -28.), upright(ctx, zmap, "udon", _udon, "left", (0., 0.), 1.1, 84., True),
            upright(ctx, zmap, "noodles", _noodles, "right", (0., 0.), behind=True), upright(ctx, zmap, "chopsticks", _chopsticks, "right", (0., 0.), behind=True)]


def write(out_dir, *, views=VIEWS, clips=REVIEW_CLIPS):
    spec = character_spec()
    library = motion_library(build(spec))
    callback = partial(limb_projection.compile_clips, mode="readable", library=library, authored_clips=tuple(clips))
    with extras.using(head=head_parts, dress=dress, post_head=(props,)):
        # ``mirror_clips``: the towel and the long tassels stay on his right side.
        files = rig.write_character(spec, Path(out_dir), frame_bottom_padding=36, clips=callback, library=library, mirror_clips=callback,
                                    clips_by_view={v.key: tuple(clips) for v in views})
    limb_projection.prepare_art(files.svg_path, files.rigs, mode="readable")
    if files.mirrored_rigs:
        limb_projection.prepare_art(files.svg_path.with_name("quison.mirrored.svg"), files.mirrored_rigs, mode="readable")
    return files


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--clips", nargs="+", default=list(REVIEW_CLIPS))
    args = p.parse_args(argv)
    for path in write(args.output, clips=args.clips).rigs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
