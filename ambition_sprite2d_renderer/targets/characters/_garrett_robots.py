"""What the robots that Garrett built have in common: the same black visor and
lights, dark limbs, rust-coloured fittings and a lit objective in the chest.

A robot gives its parts as a list of (name, piece, place, degrees, key) in
paint order. Its units are small: the floor is y = 0 and up is negative. ``K``
is the pixels of a unit. ``Robot`` makes the sheet and the portraits of it.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

from ...authoring.part_scene import PartScene
from ...authoring.portrait import PortraitClip, write_portrait_sheet
from ...authoring.surface_gait import Gait
from ...authoring.toon_pen import Toon, oval
from ._precious_metals import publish

K, W = 2.5, 2.6
INK, COOL, WARM = (34, 26, 40), (70, 50, 100), (255, 248, 226)
LIMB, RUST = (72, 72, 94), (226, 104, 62)
GLASS, LIGHT, GLINT = (16, 14, 24), (40, 236, 250), (92, 92, 122)
MODULE, MODULE_L = (255, 190, 70), (255, 240, 180)


@dataclass(frozen=True)
class Piece:
    box: tuple[float, float, float, float]
    draw: Callable[[Toon], None]


def capsule(length, w, colour=LIMB):
    def draw(p):
        d = f'M 0,0 L {length},0'
        p.line(d, w+2*W*.8, INK)
        p.line(d, w, colour)
    return draw


def module(p, x, y):
    """The objective: a lit part in its socket."""
    p.fill(oval(x, y, 6), INK)
    p.fill(oval(x, y, 4.2), MODULE)
    p.fill(oval(x-1.2, y-1.3, 1.5), MODULE_L)


def turn(x, y, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return x*c-y*s, x*s+y*c


def two_bones(a, b, one, two, side):
    """The middle joint and the end of a limb that reaches from `a` toward `b`."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    d = max(1e-6, math.hypot(dx, dy))
    r = min(max(d, abs(one-two)+.6), one+two-.15)
    ux, uy = dx/d, dy/d
    along = (one*one-two*two+r*r)/(2*r)
    off = side*math.sqrt(max(0., one*one-along*along))
    return (a[0]+ux*along-uy*off, a[1]+uy*along+ux*off), (a[0]+ux*r, a[1]+uy*r)


def heading(a, b):
    return math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))


def mirrored(parts):
    def flip(piece):
        def draw(p):
            p.out.append('<g transform="scale(-1,1)">')
            piece.draw(p)
            p.out.append('</g>')
        x0, y0, x1, y1 = piece.box
        return Piece((-x1, y0, -x0, y1), draw)
    return [(name, flip(piece), (-x, y), -deg, ('flip', key)) for name, piece, (x, y), deg, key in parts]


#: A turn: the head goes first. Each frame gives the body and then the head,
#: -1 for the side drawing to the left, 0 for the front and 1 for the right.
TURN = ((-1, -1), (-1, 0), (0, 0), (0, 0), (0, 1), (1, 1), (1, 1))


def turned(i, side, front, heads):
    """Frame `i` of the turn. ``heads`` names the parts that go with the head."""
    views = {1: side, -1: mirrored(side), 0: front}
    body, face = (views[k] for k in TURN[i])
    # The head is over the body, but under the near arm, as in the still drawings.
    split = next(k for k, part in enumerate(body) if part[0] in heads)
    parts = [q for q in body[:split] if q[0] not in heads]+[q for q in face if q[0] in heads]+[q for q in body[split:] if q[0] not in heads]
    # The views change from frame to frame, so no part here moves with another.
    return [('turn_'+name, *rest) for name, *rest in parts]


class Scene(PartScene):
    local_size = (300, 300)
    center = (150, 150)


def group(members, window, size):
    """One picture of some robots: (robot, row, frame, how far to the right)."""
    pen = Toon(INK, COOL, WARM)
    for robot, row, i, across in members:
        n = next(n for name, n, _ in robot.rows if name == row)
        for name, piece, (x, y), degrees, _ in robot.parts_of(row, i, n):
            inner = Toon(INK, COOL, WARM, name=robot.target+name)
            piece.draw(inner)
            pen.out += [f'<g transform="translate({x+across},{y}) rotate({degrees})">', *inner.out, '</g>']
    return pen.image(*window, size)


@dataclass(frozen=True)
class Robot:
    target: str
    rows: list
    frame_size: tuple[int, int]
    #: The pixel of the frame at the middle of the floor.
    origin: tuple[float, float]
    box: tuple[int, int, int, int]
    parents: dict
    parts_of: Callable
    metadata: dict
    #: Each portrait: the row, and its frames.
    portraits: dict
    stroll: Gait
    #: What a portrait shows: x, y, width, height.
    window: tuple[float, float, float, float]

    def frame(self, row, i, n):
        c = Scene(SimpleNamespace(TARGET_NAME=self.target, FRAME_SIZE=self.frame_size), subpixel=True)
        for name, piece, (x, y), degrees, key in self.parts_of(row, i, n):
            with c.part(name, at=(self.origin[0]+K*x, self.origin[1]+K*y), degrees=degrees, key=(name, key), parent=self.parents.get(name)):
                if not c.cached:
                    x0, y0, x1, y1 = piece.box
                    pen = Toon(INK, COOL, WARM)
                    piece.draw(pen)
                    size = round((x1-x0)*K*c.s), round((y1-y0)*K*c.s)
                    c.local.image.alpha_composite(pen.image(x0, y0, x1-x0, y1-y0, size), (round((c.center[0]+x0*K)*c.s), round((c.center[1]+y0*K)*c.s)))
        return c.finish()

    def render(self, out_dir, **opts):
        figure = SimpleNamespace(target=self.target, parents=self.parents, box=self.box)
        gait = Gait(stride=self.stroll.stride*K, stance=self.stroll.stance, lift=self.stroll.lift*K)
        return publish(figure, self.rows, self.frame, out_dir, self.metadata, frame_size=self.frame_size, gaits={'walk': gait})

    def portrait(self, row, i):
        """The head and the shoulders, drawn at the size of a portrait."""
        return group([(self, row, i, 0.)], self.window, (self.window[2]*5, self.window[3]*5))

    def render_portraits(self, out_dir, **opts):
        clips = {name: PortraitClip(tuple(self.portrait(row, i) for i in frames), duration_ms=130 if name in ('speaking', 'glad') else 700) if len(frames) > 1 else PortraitClip.still(self.portrait(row, frames[0]))
                 for name, (row, frames) in self.portraits.items()}
        clips['still'] = PortraitClip.still(self.portrait('idle', 0))
        return write_portrait_sheet(self.target, clips, Path(out_dir), still_clip='still')

    def targets(self):
        return {self.target: {'render': self.render, 'render_portraits': self.render_portraits, 'actor_metadata': self.metadata}}
