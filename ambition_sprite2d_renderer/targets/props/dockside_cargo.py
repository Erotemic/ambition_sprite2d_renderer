"""Loose cargo of the pirate coast, each a prop of its own: a room stacks what
it wants (`_cargo` draws them).

- `cargo_barrel`, `cargo_crate`, `cargo_crate_skull` (stencilled),
  `cargo_rope_coil`, `cargo_net_heap`, `cargo_lantern` (hung by its ring).

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

from . import _cargo
from ._district_props import Piece, targets
from .pirate_port_props import PAL


def skull_stencil(c, x, y):
    paint = (62, 40, 34)
    c.put(c.mask(lambda p: (p.ellipse(x, y - 2, 6.4, 5.6), p.rect(x - 3.4, y + 1, x + 3.4, y + 6))), paint, 0.85)
    c.put(c.mask(lambda p: (p.ellipse(x - 2.6, y - 1.6, 1.6, 1.8), p.ellipse(x + 2.6, y - 1.6, 1.6, 1.8), [p.rect(x + u - 0.3, y + 3, x + u + 0.3, y + 6) for u in (-1.6, 0, 1.6)])), _cargo.OAK)


def barrel(c, _k):
    _cargo.barrel(c, 13, 34, 24, 32)


def crate(c, _k):
    _cargo.crate(c, 1, 1, 37, 35)


def crate_skull(c, _k):
    _cargo.crate(c, 1, 1, 43, 39, (138, 92, 58), stencil=lambda x, y: skull_stencil(c, x, y), tag=1)


def rope_coil(c, _k):
    _cargo.coil(c, 14, 15, 11)


def net_heap(c, _k):
    _cargo.net_heap(c, 2, 66, 30, 24)


def lantern(c, _k):
    _cargo.lantern(c, 17, 9, 1.3, hook=8)


PIECES: Dict[str, Piece] = {
    "cargo_barrel": Piece((0, 0, 26, 34), barrel),
    "cargo_crate": Piece((0, 0, 38, 35), crate),
    "cargo_crate_skull": Piece((0, 0, 44, 39), crate_skull),
    "cargo_rope_coil": Piece((0, 0, 36, 16), rope_coil),
    "cargo_net_heap": Piece((0, 0, 68, 30), net_heap),
    "cargo_lantern": Piece((0, 0, 34, 36), lantern),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
