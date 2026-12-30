"""Oiler changes between his two forms. Each form's sheet has its own ``transform`` row, which ends in that form.

To full power: he draws in his arms and swells, his clothes tear down the front, and the big body bursts out of them. The pieces
fly off, and nothing is left on his chest.
Back again: the big body draws in, light covers it, it shrinks, and the thin man straightens his coat.
"""
import math
from dataclasses import replace

from .._alice_v3.parts import Part
from .._cast.drawing import c
from .._cast.figure import drawn
from .._cast.palette import worn
from .._cast.rig import Pose
from .._cast.target import breathe

#: How tall the thin man is on the sheet of the big one: 185 cm and 227 cm in the game, and the two drawings are about as tall.
THIN_TO_BUFF = 185 / 227
LIGHT = (232, 251, 255)
GATHER = Pose(head=8, arms=((62, -62), (118, -118)), hands=("fist", "fist"), stance=((-70, 0, 0), (70, 0, 0)))
ROAR = Pose(head=-6, arms=((-160, -100), (-20, -80)), hands=("fist", "fist"), stance=((-120, 0, 0), (120, 0, 0)))
STRAIN = Pose(head=8, arms=((146, -24), (34, 204)), hands=("fist", "fist"), stance=((-92, 0, 0), (92, 0, 0)))
COLLAR = Pose(arms=((70, -70), (110, -110)), hands=("fist", "fist"))


def ramp(t, a, b):
    k = max(0.0, min(1.0, (t - a) / (b - a))); return k * k * (3 - 2 * k)


def _dressed(other, actor):
    """The other form in the match colours of this one."""
    return replace(other, palette=actor.palette) if actor.palette else other


def _coat_half(p):
    """One front of the coat, with its gold edge down the tear."""
    p.shape([(-46, -96), (8, -108), c(30, -70), c(14, -52), c(38, -28), c(18, -4), c(40, 24), c(20, 52), c(30, 88), (-10, 104), (-52, 84), (-62, 0)], "o_coat")
    p.shape([c(8, -108), c(30, -70), c(14, -52), c(38, -28), c(18, -4), c(40, 24), c(20, 52), c(30, 88), c(12, 96), c(4, 52), c(22, 24), c(2, -4), c(20, -28), c(-2, -52), c(12, -72), c(-8, -104)], "o_gold")


def _sleeve(p):
    """A sleeve that came off at the shoulder, with its gold band."""
    p.shape([c(-30, -64), c(-12, -50), c(2, -72), c(14, -52), c(33, -64), (36, 0), c(31, 68), c(-31, 68), (-37, 4)], "o_coat")
    p.shape([c(-33, 34), c(33, 34), c(32, 54), c(-32, 54)], "o_gold")


def _shirt_rag(p):
    p.shape([(-22, -66), c(4, -56), c(20, -70), (30, -20), c(22, 4), (34, 36), c(18, 48), c(12, 72), c(-4, 50), c(-20, 62), (-14, 20), c(-28, 0), (-30, -36)], "o_shirt")
    p.mark([(-10, -44), (-2, -8), (4, 28)], "o_line", 2.4)


def _frill(p):
    """The frill of his collar."""
    p.shape([(-10, -34), (10, -34), (30, 10), c(24, 34), c(10, 22), c(0, 38), c(-12, 22), c(-26, 32), (-28, 8)], "o_shirt")
    p.disc(0, -32, 10, 10, "o_gold")


def _apron_rag(p):
    p.shape([c(-28, -40), c(4, -30), c(26, -44), (34, 4), c(18, 14), c(22, 40), c(-2, 24), c(-20, 44), (-34, 0)], "o_apron")


#: The pieces: what, where on his chest it was, how far it flies to the side and up, and how much it turns.
PIECES = ((_coat_half, (-58, 130), -330, 90, -150, 1), (_coat_half, (58, 130), 350, 110, 170, -1), (_sleeve, (-130, 90), -400, 210, -260, 1), (_sleeve, (130, 90), 380, 240, 240, 1),
          (_shirt_rag, (-30, 70), -220, 330, 300, 1), (_shirt_rag, (34, 90), 210, 300, -280, 1), (_frill, (0, 30), 60, 420, 200, 1), (_apron_rag, (-40, 240), -260, 40, 190, 1), (_apron_rag, (40, 250), 270, 60, -210, 1))
FALL = 760


def _pieces(look, v, k):
    """The clothes at ``k`` of their flight (0 to 1): fast at first, and then they fall."""
    out = []
    for n, (what, (x, y), side, up, spin, mirror) in enumerate(PIECES):
        far = 1 - (1 - k) ** 2.2; small = 1 if k < .72 else 1 - (k - .72) / .28 * .75
        svg = drawn(look, what)
        point = v.move((v.middle[0] + x + side * far, y - up * far + FALL * k * k * (.55 + .06 * (n % 3))))
        out.append(Part(f"torn_{n}", f'<g transform="scale({small * mirror * 1.15:.2f} {small * 1.15:.2f})">{svg}</g>', point, round(spin * far / 6) * 6, (-150, -150, 300, 300)))
    return out


def _tear(look, v, k):
    """His clothes open down the front: ``k`` from a slit at the collar to a gap as wide as his chest."""
    wide, low = 10 + 62 * k, 60 + 250 * k; edge = []
    for n in range(7):
        y = 22 + (low - 22) * n / 6; edge.append((wide * math.sin(math.pi * (.18 + .82 * (1 - n / 6))) ** .7 * (1.0 if n % 2 else .62), y))
    def gap(p):
        p.shape([*(c(-x, y) for x, y in edge), c(0, low + 26), *(c(x, y) for x, y in reversed(edge))], "o_skin")
    return Part("tear", drawn(look, gap, v.middle), v.move(v.middle), v.pose.lean, (-420, -480, 840, 960))


def to_buff(thin, buff):
    """The row on the sheet of ``buff``. ``thin`` and ``buff`` give the two actors."""
    def frames(actor, t):
        other = _dressed(thin(), actor); small = THIN_TO_BUFF
        if t < .06: return [(*other.posed("idle", 0.0), small, None)]
        if t < .36:
            # He draws in, shakes, and swells, and then his clothes give way.
            pull = ramp(t, .20, .34); look = other.look("determined" if pull < .3 else "pained"); parts, v = other.figure(look, "front", STRAIN if pull > .2 else GATHER)
            if pull > .05:
                # Under his hands, which hold the two edges.
                hands = next((n for n, part in enumerate(parts) if "arm" in part.track or "hand" in part.track), len(parts))
                with worn(actor.palette or {}):
                    parts = [*parts[:hands], _tear(look, v, pull), *parts[hands:]]
            return [(parts, v, small * (1 + .05 * ramp(t, .08, .2) + .10 * pull + (.012 if round(t * 17) % 2 else 0)), None)]
        if t < .86:
            # Out of them all at once, a little too large, and then he settles.
            grow = 1.07 - .19 * (1 - ramp(t, .34, .46)) - .07 * ramp(t, .50, .66); parts, v = actor.figure(actor.look("angry"), "front", ROAR)
            with worn(actor.palette or {}):
                rags = _pieces(other.look("calm"), v, (t - .33) / .50) if t < .83 else []
            return [([*parts, *rags], v, grow, (255, 250, 236, .55) if t < .40 else None)]
        return [(*actor.posed("idle", 0.0), 1.0, None)]
    return frames


def to_thin(thin, buff):
    """The row on the sheet of ``thin``."""
    def frames(actor, t):
        other = _dressed(buff(), actor); big = 1 / THIN_TO_BUFF
        if t < .08: return [(*other.posed("idle", 0.0), big, None)]
        if t < .52:
            light = ramp(t, .20, .36); shrink = ramp(t, .30, .52); body = other.figure(other.look("calm"), "front", GATHER); return [(*body, big * (1 - .2 * shrink), LIGHT + (light,) if light else None)]
        if t < .92:
            light = 1 - ramp(t, .54, .74); return [(*actor.figure(actor.look("calm"), "front", COLLAR), 1.0, LIGHT + (light,) if light else None)]
        return [(*actor.posed("idle", 0.0), 1.0, None)]
    return frames


__all__ = ["breathe", "to_buff", "to_thin"]
