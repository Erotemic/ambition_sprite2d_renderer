"""The paper doll of Peyote Lean: his pieces, read from ``assets/peyote_lean.svg``.

Each named group of the SVG is one piece, in the coordinates of his character
sheet (``assets/concept_art/misc/Peyote Lean, the Coyote Outlaw.png``, 1086 x
1448). The groups at their places in the file make his standing figure, so the
file can be edited as one drawing. ``authoring/trace_sheet.py`` made it from the
sheet, one time. The paths hold straight segments only: a
cloth piece is bent point by point before it is painted, and its ink keeps its
width.

``PIECES`` gives each piece the joint it turns on and the line it hangs along.
A painted piece hangs straight down from its joint: at zero degrees its line
points to +y.
"""

from __future__ import annotations

import io
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple
from xml.etree import ElementTree

import numpy as np
from PIL import Image

from ...authoring.svg_parts import _svg_to_png_bytes

Point = Tuple[float, float]

SHEET = Path(__file__).resolve().parents[3] / "assets" / "peyote_lean.svg"
#: Frame pixels per sheet unit.
K = 0.190


@dataclass(frozen=True)
class Piece:
    """``joint``: what it turns on. ``end``: the other end of its line.
    ``soft``: where along the line it starts to bend (1: rigid).
    ``grow``: its size against the sheet. ``art``: the group it is drawn from.
    ``shade``: how light it is. ``flip``: it is drawn turned over."""

    joint: Point
    end: Point
    soft: float = 1.0
    grow: float = 1.0
    art: str = ""
    shade: float = 1.0
    flip: bool = False

    @property
    def rest(self) -> float:
        """The turn, clockwise from straight down, that its line has on the sheet."""
        return heading(self.joint, self.end)

    @property
    def length(self) -> float:
        return math.dist(self.joint, self.end) * self.grow


def heading(a: Point, b: Point) -> float:
    """The clockwise turn from straight down of the line from ``a`` to ``b``."""
    return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))


def hang(point: Point, degrees: float, length: float) -> Point:
    """The end of a line of ``length`` that hangs from ``point`` at ``degrees``."""
    r = math.radians(degrees)
    return (point[0] - math.sin(r) * length, point[1] + math.cos(r) * length)


@lru_cache(maxsize=1)
def _groups() -> Dict[str, List[Tuple[str, List[np.ndarray]]]]:
    root = ElementTree.parse(SHEET).getroot()
    out = {}
    for group in root.iter("{http://www.w3.org/2000/svg}g"):
        paths = []
        for path in group.findall("{http://www.w3.org/2000/svg}path"):
            rings = [np.array([float(v) for v in re.findall(r"-?\d+\.?\d*", ring)]).reshape(-1, 2)
                     for ring in path.get("d").split("Z") if ring.strip()]
            paths.append((path.get("fill"), rings))
        out[group.get("id")] = paths
    return out


def _dense(ring: np.ndarray, step: float) -> np.ndarray:
    """``ring`` with no segment longer than ``step``, so a bend shows in it."""
    nxt = np.roll(ring, -1, axis=0)
    n = np.maximum(1, np.ceil(np.hypot(*(nxt - ring).T) / step)).astype(int)
    t = np.concatenate([np.arange(k) / k for k in n])
    at = np.repeat(np.arange(len(ring)), n)
    return ring[at] + (nxt[at] - ring[at]) * t[:, None]


def _bent(local: np.ndarray, length: float, soft: float, mid: float, tip: float) -> np.ndarray:
    """Points of a hanging piece (its line on +y) bent below ``soft``: the
    line turns by ``mid`` degrees half way down the soft part and by ``tip``
    at its end."""
    start = soft * length
    span = max(1e-6, length - start)
    samples = np.linspace(0.0, 1.35, 55)
    turn = np.radians(np.interp(samples, [0.0, 0.5, 1.0, 1.35], [0.0, mid, tip, tip + (tip - mid) * 0.5]))
    ds = span * (samples[1] - samples[0])
    mid_turn = (turn[1:] + turn[:-1]) / 2
    cx = np.concatenate([[0.0], np.cumsum(-np.sin(mid_turn) * ds)])
    cy = np.concatenate([[start], start + np.cumsum(np.cos(mid_turn) * ds)])
    x, y = local[:, 0], local[:, 1]
    t = np.clip((y - start) / span, 0.0, 1.35)
    a = np.interp(t, samples, turn)
    below = y > start
    out = local.copy()
    out[below, 0] = (np.interp(t, samples, cx) + np.cos(a) * x)[below]
    out[below, 1] = (np.interp(t, samples, cy) + np.sin(a) * x)[below]
    return out


def _shaded(color: str, k: float) -> str:
    if k == 1.0:
        return color
    return "#" + "".join(f"{min(255, round(int(color[i:i + 2], 16) * k)):02x}" for i in (1, 3, 5))


def _posed(piece: Piece, name: str, bend: Tuple[float, float], spun: float):
    """The paths of ``piece`` about its joint, hanging straight down, in sheet units."""
    r = math.radians(-piece.rest)
    turn = np.array([[math.cos(r), math.sin(r)], [-math.sin(r), math.cos(r)]])
    a = math.radians(spun)
    spin = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    side = (-1.0, 1.0) if piece.flip else (1.0, 1.0)
    for color, rings in _groups()[piece.art or name]:
        moved = []
        for ring in rings:
            local = (ring - piece.joint) @ turn * piece.grow * side
            if any(bend):
                local = _bent(_dense(local, 9.0), piece.length, piece.soft, *bend)
            moved.append(local @ spin if spun else local)
        yield _shaded(color, piece.shade), moved


@lru_cache(maxsize=1024)
def outline(piece: Piece, name: str, bend: Tuple[float, float] = (0.0, 0.0), spun: float = 0.0) -> np.ndarray:
    """Points round ``piece`` as ``raster`` paints it: its ink, the first path."""
    return np.concatenate(next(iter(_posed(piece, name, bend, spun)))[1])


@lru_cache(maxsize=1024)
def raster(piece: Piece, name: str, density: float, bend: Tuple[float, float] = (0.0, 0.0),
           spun: float = 0.0) -> Tuple[Image.Image, Point]:
    """``piece`` painted at ``density`` pixels per frame pixel, hanging
    straight down (or ``spun`` from it), and its joint in the picture."""
    scale = K * density
    paths = [(color, [ring * scale for ring in rings]) for color, rings in _posed(piece, name, bend, spun)]
    every = np.concatenate([ring for _color, rings in paths for ring in rings])
    x0, y0 = np.floor(every.min(0)) - 1
    w, h = (np.ceil(every.max(0)) - (x0, y0) + 1).astype(int)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x0:g} {y0:g} {w} {h}">']
    for color, rings in paths:
        d = "".join("M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in ring) + "Z" for ring in rings)
        out.append(f'<path fill="{color}" fill-rule="evenodd" d="{d}"/>')
    out.append("</svg>")
    image = Image.open(io.BytesIO(_svg_to_png_bytes("".join(out), 96.0))).convert("RGBA")
    return image, (float(-x0), float(-y0))
