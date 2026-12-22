"""Props for the haunted floors of Hylbert's Hotel (the Math dimension).
Jon, 2026-10-31: "background and room props so we can actually build a
level. part of the hotel will have a spectral Gap ... even though it looks
like a big hole in the ground, it actually stabilizes the entire space
preventing it from rotating wildly."

Each prop is its own target (``TARGETS``), drawn on its own canvas, feet
(or its hanging point) on the canvas edge it meets:

- ``hylbert_spectral_gap``: the SPECTRAL GAP, a hole in the floor. In it two
  glowing bands, its eigenvalues (lambda-1 near the lip, lambda-2 deep), with
  dark between them (the gap), and over it a ghostly GIMBAL whose rings hold
  dead level while everything else sways: it is what steadies the room.
  ``idle`` 8 frames (the bands breathe, the gimbal's light circles).
- ``hylbert_wallpaper_panel``: a background wall section, plum damask of
  ellipses and their axes over a wainscot, the paper peeling. Panels laid
  side by side meet with no seam.
- ``hylbert_room_door``: a guest room door, its brass plate an infinity
  (there is always one more room), teal light under it; ``idle`` 4 (the light
  flickers).
- ``hylbert_lift_gate``: the service lift's brass scissor gate, shut, chained
  and padlocked, an OUT OF ORDER tag on the chain; ``idle`` 4 (the tag
  swings, light leaks round the lock). The barrier in front of the lift.
- ``hylbert_treasury_seal``: the treasury's iron grille with a ring of
  spectral light locked across it; ``idle`` 8 (the ring pulses and turns).
  The barrier the Gram Reaper's fall takes away.

No drop shadows; the art is the look (shaders only polish it).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ...authoring.sheet_build import build_sheet
from ambition_sprite2d_renderer.core.draw import blending_draw
from ambition_sprite2d_renderer.authoring.common_draw import scale_alpha_down as _a

RGBA = Tuple[int, int, int, int]
SUPER = 4

OUTLINE: RGBA = (22, 14, 30, 255)
PLUM_DARK: RGBA = (46, 22, 52, 255)
WOOD: RGBA = (70, 40, 34, 255)
WOOD_LIGHT: RGBA = (108, 66, 52, 255)
BRASS: RGBA = (204, 156, 72, 255)
BRASS_DARK: RGBA = (134, 96, 44, 255)
VOID: RGBA = (8, 6, 16, 255)
TEAL: RGBA = (92, 238, 214, 255)
TEAL_CORE: RGBA = (214, 255, 246, 255)
MARBLE_A: RGBA = (196, 188, 204, 255)
MARBLE_B: RGBA = (62, 52, 76, 255)
LEATHER: RGBA = (120, 60, 40, 255)
WEB: RGBA = (220, 220, 230, 110)


class _Canvas:
    """A supersampled RGBA canvas in frame pixels."""

    def __init__(self, size: Tuple[int, int]):
        self.size = size
        self.img = Image.new("RGBA", (size[0] * SUPER, size[1] * SUPER), (0, 0, 0, 0))
        self.d = blending_draw(self.img)

    @staticmethod
    def p(*xy: float) -> List[float]:
        return [v * SUPER for v in xy]

    def rect(self, x0, y0, x1, y1, fill, outline=OUTLINE, w=1.2):
        self.d.rectangle(self.p(x0, y0, x1, y1), fill=fill, outline=outline, width=int(w * SUPER) if outline else 0)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=OUTLINE, w=1.2):
        self.d.ellipse(self.p(x0, y0, x1, y1), fill=fill, outline=outline, width=int(w * SUPER) if outline else 0)

    def poly(self, pts, fill, outline=OUTLINE):
        self.d.polygon([(x * SUPER, y * SUPER) for x, y in pts], fill=fill, outline=outline)

    def line(self, pts, fill, w=1.0):
        self.d.line([(x * SUPER, y * SUPER) for x, y in pts], fill=fill, width=max(1, int(w * SUPER)), joint="curve")

    def glow(self, draw_fn: Callable[[ImageDraw.ImageDraw], None], blur: float):
        """Light: drawn on its own layer, softened, laid over."""
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        draw_fn(blending_draw(layer))
        self.img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * SUPER)))
        self.d = blending_draw(self.img)

    def done(self, scale: int = 1) -> Image.Image:
        w, h = self.size
        return self.img.resize((w * scale, h * scale), Image.Resampling.LANCZOS)


# --- the haunt: what makes any prop spooky ----------------------------------------


def _shade_and_grime(c: _Canvas, top: float = 0.55, bottom: float = 0.75, seed: int = 0, wrap_x: bool = False) -> None:
    """SHADING and GRIME over everything drawn so far: darker toward the top
    and the foot (lit from a ghost light at the middle), a mottle of grime,
    and a cold teal cast in the shadows. Alpha is kept.

    ``wrap_x``: the grime wraps round from the right edge to the left, so a
    prop laid end to end (a wall, a floor) shows no seam where two meet."""
    px = np.asarray(c.img, np.float32)
    h, w = px.shape[:2]
    y = np.linspace(0.0, 1.0, h)[:, None]
    light = 1.0 - (1.0 - top) * np.clip(1.0 - y / 0.5, 0, 1) ** 1.5 - (1.0 - bottom) * np.clip((y - 0.5) / 0.5, 0, 1) ** 1.5
    rng = np.random.default_rng(seed)
    cells = (rng.random((max(1, h // 24), max(1, w // 24))) * 255).astype(np.uint8)
    if wrap_x:
        # Three copies side by side, scaled together: the middle one meets
        # its own edges on both sides.
        grime = Image.fromarray(np.tile(cells, (1, 3))).resize((w * 3, h), Image.Resampling.BICUBIC).crop((w, 0, w * 2, h))
    else:
        grime = Image.fromarray(cells).resize((w, h), Image.Resampling.BICUBIC)
    grime = 0.82 + 0.18 * np.asarray(grime, np.float32)[..., None] / 255.0
    rgb = px[..., :3] * light[..., None] * grime
    # The shadows go cold: a teal cast where it is dark.
    dark = np.clip(1.0 - rgb.mean(axis=2, keepdims=True) / 110.0, 0, 1)
    rgb = rgb + dark * np.array([0.0, 14.0, 16.0], np.float32)
    px[..., :3] = np.clip(rgb, 0, 255)
    c.img = Image.fromarray(px.astype(np.uint8), "RGBA")
    c.d = blending_draw(c.img)


def _fog(c: _Canvas, y: float, t: float, strength: float = 0.5, wrap_x: bool = False) -> None:
    """Teal FOG pooling along a floor at ``y``: drifting, soft lobes.

    ``wrap_x``: the lobes repeat with the width (a multiple of 24), so a prop
    laid end to end has one bank of fog."""
    W = c.size[0]
    n = max(1, round(W / 24))

    def lobes(d):
        for k in range(-2 if wrap_x else 0, n + 2):
            phase = k % n if wrap_x else k
            x = k * 24.0 + 10.0 * math.sin(t * math.tau + phase * 1.3)
            r = 14.0 + 5.0 * math.sin(phase * 2.1 + t * math.tau)
            d.ellipse(c.p(x - r * 1.6, y - r * 0.55, x + r * 1.6, y + r * 0.35), fill=_a(TEAL, 0.22 * strength))

    c.glow(lobes, 4.0)


def _motes(c: _Canvas, t: float, n: int = 10, seed: int = 1, rise: float = 30.0) -> None:
    """Spectral MOTES drifting up, each twinkling on its own clock.

    Each mote rises ``rise`` px over one loop of the row, from its own phase,
    and fades in at the foot of its path and out at the top. So the row loops
    with no jump: a mote that goes back to the foot is not drawn there."""
    rng = np.random.default_rng(seed)
    W, H = c.size
    rise = min(rise, H * 0.6)
    # (x, the foot of its path, its phase): the whole path is on the canvas.
    pts = [(rng.random() * W, rise + rng.random() * (H - rise), rng.random()) for _ in range(n)]

    def dots(d):
        for x, foot, ph in pts:
            life = (t + ph) % 1.0
            yy = foot - life * rise
            a = math.sin(life * math.pi) * (0.3 + 0.7 * abs(math.sin((t + ph) * math.tau * 2.0)))
            d.ellipse(c.p(x - 1.4, yy - 1.4, x + 1.4, yy + 1.4), fill=_a(TEAL_CORE, a))

    c.glow(dots, 0.8)
    dots(c.d)


def _ghost_hand(c: _Canvas, x: float, y: float, h: float, lean: float, alpha: float) -> None:
    """A translucent GHOST HAND reaching up out of the dark, fingers spread."""
    def hand(d):
        arm = [(x - h * 0.12, y), (x + lean - h * 0.1, y - h * 0.6), (x + lean + h * 0.1, y - h * 0.6), (x + h * 0.12, y)]
        d.polygon([(px * SUPER, py * SUPER) for px, py in arm], fill=_a(TEAL, 0.55 * alpha))
        palm = (x + lean, y - h * 0.68)
        d.ellipse(c.p(palm[0] - h * 0.13, palm[1] - h * 0.1, palm[0] + h * 0.13, palm[1] + h * 0.12), fill=_a(TEAL, 0.6 * alpha))
        for k, ang in enumerate((-50, -20, 0, 20, 45)):
            a = math.radians(ang - 90 + lean)
            L = h * (0.28 if k in (1, 2, 3) else 0.2)
            d.line(c.p(palm[0], palm[1], palm[0] + math.cos(a) * L, palm[1] + math.sin(a) * L), fill=_a(TEAL_CORE, 0.6 * alpha), width=int(1.6 * SUPER))

    c.glow(hand, 1.2)
    hand(c.d)


def _eyes_in_dark(c: _Canvas, x: float, y: float, t: float, size: float = 2.0) -> None:
    """A pair of EYES watching from the dark, blinking now and then."""
    open_ = 0.15 if (t * 8.0) % 8.0 < 0.6 else 1.0
    for dx in (-size * 1.8, size * 1.8):
        c.glow(lambda d, dx=dx: d.ellipse(c.p(x + dx - size, y - size * open_, x + dx + size, y + size * open_), fill=TEAL_CORE), 1.0)


# --- the spectral gap -------------------------------------------------------------


def spectral_gap(t: float) -> Image.Image:
    """The SPECTRAL GAP: a hole in the floor, its two eigenvalue bands with
    the dark gap between them, and the level GIMBAL that steadies the room."""
    W, H = 256, 224
    c = _Canvas((W, H))
    floor = H / 3
    # The opening starts at the contact surface on each bank.
    c.rect(0, floor, W, H, VOID, outline=None)
    for edge, inside in ((0, 24), (W, W - 24)):
        c.poly([(edge, floor), (inside, floor + 42),
                (inside, H), (edge, H)], (39, 28, 51, 255), outline=None)
        c.line([(edge, floor), (inside, floor + 42), (inside, H)], (84, 60, 83, 255), 1.5)
        for course in range(1, 7):
            y = floor + course * 20
            x = edge + (inside - edge) * min(1.0, (y - floor) / 42)
            c.line([(edge, y), (x, y + 4)], PLUM_DARK, 1.8)
    _shade_and_grime(c, top=.64, bottom=.74, seed=3)
    rng = np.random.default_rng(7)
    for _ in range(35):
        x = rng.uniform(28, W - 28)
        y = rng.uniform(floor + 14, H - 4)
        radius = rng.uniform(.35, .85)
        c.ellipse(x - radius, y - radius, x + radius, y + radius,
                  fill=_a(TEAL_CORE, rng.uniform(.14, .49)), outline=None)
    for k, (hx, hh) in enumerate(((65, 34), (147, 37), (195, 47))):
        _ghost_hand(c, hx, H - 4, hh, 8 * math.sin(t * math.tau + k * 2),
                    .32 + .17 * math.sin(t * math.tau + k))
    # The upper and lower bands mark the distance between the eigenvalues.
    breathe = .5 + .5 * math.sin(t * math.tau)
    for y, width, strength in ((floor + 25, 89, .82), (floor + 96, 74, .60)):
        band = [(W / 2 + x, y + 3 * math.cos(x / width * math.pi))
                for x in np.linspace(-width, width, 32)]
        c.glow(lambda d: d.line([c.p(x, y) for x, y in band], fill=_a(TEAL, strength),
                                width=int((4 + breathe * 2) * SUPER)), 4)
        c.line(band, _a(TEAL_CORE, strength), 1.0)
        for side in (-1, 1):
            x = W / 2 + side * (width - 6)
            c.ellipse(x - 2, y - 5, x + 2, y - 1, fill=_a(TEAL, strength), outline=None)
    gx = W / 2
    c.line([(gx, floor + 31), (gx, floor + 94)], _a(TEAL_CORE, .52), .8)
    for y in (floor + 31, floor + 94):
        c.line([(gx - 6, y), (gx + 6, y)], _a(TEAL_CORE, .72), .9)
    # The gimbal: ghostly rings hanging level over the hole, their light
    # running round them (the rings never tilt: that is the point).
    cx, cy = gx, floor - 30.0
    for rx, ry, a in ((46.0, 12.0, 0.55), (30.0, 22.0, 0.45), (16.0, 16.0, 0.7)):
        c.glow(lambda d, rx=rx, ry=ry, a=a: d.ellipse(c.p(cx - rx, cy - ry, cx + rx, cy + ry), outline=_a(TEAL, a), width=int(2.0 * SUPER)), 1.2)
        c.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, outline=_a(TEAL_CORE, a), w=0.6)
    # The level bubble at its heart, dead centre.
    c.ellipse(cx - 3, cy - 3, cx + 3, cy + 3, fill=TEAL_CORE, outline=None)
    spark = (cx + math.cos(t * math.tau) * 46.0, cy + math.sin(t * math.tau) * 12.0)
    c.glow(lambda d: d.ellipse(c.p(spark[0] - 3, spark[1] - 3, spark[0] + 3, spark[1] + 3), fill=TEAL_CORE), 1.5)
    # A plumb line of light from the gimbal to the deep band.
    c.line([(cx, cy + 16), (cx, floor + 20)], _a(TEAL, 0.5), w=0.6)
    # Mist streaming up out of the gap, and motes.
    def mist(d):
        for k in range(6):
            x = 60 + k * 28 + 6 * math.sin(t * math.tau + k)
            pts = [(x + 5 * math.sin(j * 0.9 + t * math.tau + k), floor + 20 - j * 7) for j in range(8)]
            d.line([(px * SUPER, py * SUPER) for px, py in pts], fill=_a(TEAL, 0.35), width=int(6 * SUPER), joint="curve")
    c.glow(mist, 3.0)
    _motes(c, t, 16, seed=11)
    return c.done()


# --- the wall, the door and the lights --------------------------------------------


def wallpaper_panel(t: float) -> Image.Image:
    """Draw one section of worn fabric and walnut paneling.

    Each quarter must repeat. Wall placements can overlap by part of a tile.
    """
    del t
    w, h = 48, 256
    c = _Canvas((w, h))
    c.rect(0, 0, w, h, (60, 41, 70, 255), outline=None)
    c.rect(6, 12, 42, 181, (67, 45, 75, 255), outline=None)
    for x in (6, 42):
        c.line([(x, 12), (x, 181)], (103, 73, 106, 255), .7)
    for y in range(26, 174, 33):
        for offset in (-4, 4):
            cy = y + offset
            c.ellipse(18, cy - 5, 30, cy + 5, outline=(113, 79, 113, 255), w=.8)
        c.ellipse(23, y - 1, 25, y + 1, fill=(154, 119, 130, 255), outline=None)
    c.rect(0, 0, w, 8, PLUM_DARK, outline=None)
    c.line([(0, 9), (w, 9)], (135, 98, 111, 255), 1.2)
    c.rect(0, 182, w, h, (60, 36, 41, 255), outline=None)
    c.rect(0, 182, w, 188, WOOD_LIGHT, outline=None)
    c.line([(0, 184), (w, 184)], (151, 110, 86, 255), 1.2)
    c.rect(6, 195, 42, 245, PLUM_DARK, outline=None)
    c.rect(8, 198, 40, 242, (76, 47, 47, 255), outline=None)
    c.line([(8, 242), (40, 242)], WOOD_LIGHT, 1.2)
    c.rect(0, 248, w, h, OUTLINE, outline=None)
    # A narrow flap of fabric with exposed backing.
    c.poly([(8, 21), (15, 33), (12, 56), (9, 39)], (114, 88, 107, 255))
    c.line([(11, 54), (15, 83), (14, 99)], (46, 33, 54, 255), .9)
    trim = (97, 75, 108, 255)
    c.ellipse(9, 49, 39, 80, fill=trim, outline=PLUM_DARK)
    c.rect(9, 65, 39, 166, trim, outline=PLUM_DARK)
    c.line([(7, 166), (41, 166)], WOOD_LIGHT, 2.0)
    _shade_and_grime(c, top=.62, bottom=.74, seed=5, wrap_x=True)
    opening = Image.new("L", c.img.size)
    pen = ImageDraw.Draw(opening)
    pen.ellipse(c.p(13, 55, 35, 78), fill=232)
    pen.rectangle(c.p(13, 67, 35, 163), fill=232)
    pen.line(c.p(24, 63, 24, 162), fill=0, width=4)
    pen.line(c.p(13, 105, 35, 105), fill=0, width=4)
    c.img.putalpha(ImageChops.multiply(c.img.getchannel("A"), ImageChops.invert(opening)))
    tile = c.done(scale=2)
    panel = Image.new("RGBA", (tile.width * 4, tile.height))
    for x in range(0, panel.width, tile.width):
        panel.paste(tile, (x, 0))
    return panel


def room_door(t: float) -> Image.Image:
    """A GUEST ROOM DOOR: dark panelled wood in a frame, a brass infinity on
    its plate (there is always one more room), teal light under it."""
    W, H = 96, 168
    c = _Canvas((W, H))
    c.rect(4, 8, W - 4, H, WOOD_LIGHT)
    c.rect(12, 16, W - 12, H, WOOD)
    for y0, y1 in ((26, 80), (90, 150)):
        c.rect(20, y0, W - 20, y1, WOOD, outline=WOOD_LIGHT, w=1.0)
    c.ellipse(W - 26, 96, W - 20, 102, fill=BRASS)
    # The plate and its infinity.
    c.rect(34, 30, W - 34, 44, BRASS, w=0.8)
    for sx in (-1, 1):
        c.ellipse(W / 2 + sx * 6 - 5, 33, W / 2 + sx * 6 + 5, 41, outline=BRASS_DARK, w=1.0)
    flicker = 0.65 + 0.35 * abs(math.sin(t * math.tau * 2.3))
    _shade_and_grime(c, top=0.6, bottom=0.7, seed=9)
    # Light from the other side: under the door, round its edge, through
    # the keyhole; eyes looking out from the crack.
    c.glow(lambda d: d.rectangle(c.p(14, H - 6, W - 14, H), fill=_a(TEAL, flicker)), 3.0)
    c.glow(lambda d: d.line(c.p(W - 12, 18, W - 12, H), fill=_a(TEAL, 0.7 * flicker), width=int(2 * SUPER)), 2.0)
    c.glow(lambda d: d.ellipse(c.p(W - 26, 104, W - 21, 110), fill=_a(TEAL_CORE, flicker)), 1.2)
    _eyes_in_dark(c, W / 2, H - 10, t, 1.6)
    # A ghostly handprint smeared on its upper panel.
    _ghost_hand(c, W / 2 - 4, 76, 30, -4.0, 0.5)
    _fog(c, H - 2, t, 0.9)
    return c.done()


def lift_gate(t: float) -> Image.Image:
    """The SERVICE LIFT'S GATE, drawn shut: a brass scissor gate across the
    lift's doorway, a chain and padlock through it and an OUT OF ORDER tag on
    the chain. The doorway behind shows dark through the lattice. It stands
    where the lift is locked; the breaker takes it away."""
    W, H = 96, 168
    c = _Canvas((W, H))
    # The frame of the gate: a brass track over it and a post each side.
    c.rect(2, 4, W - 2, 14, BRASS_DARK)
    c.rect(2, H - 8, W - 2, H, BRASS_DARK)
    for x0 in (2, W - 12):
        c.rect(x0, 4, x0 + 10, H, BRASS)
    # The lattice: crossed bars between the posts, hinged where they cross.
    cols, rows = 4, 7
    x0, x1, y0, y1 = 12.0, W - 12.0, 14.0, H - 8.0
    dx, dy = (x1 - x0) / cols, (y1 - y0) / rows
    for i in range(cols + 1):
        x = x0 + i * dx
        c.line([(x, y0), (x, y1)], BRASS, w=2.4)
    for j in range(rows):
        for i in range(cols):
            xa, ya = x0 + i * dx, y0 + j * dy
            c.line([(xa, ya), (xa + dx, ya + dy)], BRASS_DARK, w=1.6)
            c.line([(xa + dx, ya), (xa, ya + dy)], BRASS_DARK, w=1.6)
            c.ellipse(xa + dx / 2 - 1.6, ya + dy / 2 - 1.6, xa + dx / 2 + 1.6, ya + dy / 2 + 1.6, fill=BRASS, outline=None)
    # The chain round the middle bars, and its padlock.
    cy = H * 0.52
    for k in range(9):
        x = W / 2 - 22 + k * 5.5
        y = cy + 2.0 * math.sin(k * 0.9)
        c.ellipse(x - 3, y - 2, x + 3, y + 2, outline=(150, 150, 160, 255), w=1.0)
    c.rect(W / 2 - 7, cy + 2, W / 2 + 7, cy + 16, BRASS)
    c.ellipse(W / 2 - 5, cy - 6, W / 2 + 5, cy + 6, outline=BRASS_DARK, w=1.6)
    c.ellipse(W / 2 - 1.5, cy + 7, W / 2 + 1.5, cy + 10, fill=OUTLINE, outline=None)
    # The tag on the chain, swinging a little.
    sway = 2.0 * math.sin(t * math.tau)
    tag = [(W / 2 + 14 + sway, cy + 4), (W / 2 + 34 + sway, cy + 4), (W / 2 + 32 + sway, cy + 22), (W / 2 + 12 + sway, cy + 22)]
    c.line([(W / 2 + 14, cy + 1), (W / 2 + 22 + sway, cy + 4)], (150, 150, 160, 255), w=0.8)
    c.poly(tag, (226, 214, 180, 255))
    for k, y in enumerate((cy + 9, cy + 13, cy + 17)):
        c.line([(W / 2 + 16 + sway, y), (W / 2 + 29 + sway - (k == 2) * 4, y)], (150, 40, 40, 255), w=0.8)
    _shade_and_grime(c, top=0.65, bottom=0.75, seed=21)
    # Teal light leaks round the lock: the lift is dead, not empty.
    flicker = 0.55 + 0.45 * abs(math.sin(t * math.tau * 2.0))
    c.glow(lambda d: d.ellipse(c.p(W / 2 - 4, cy + 6, W / 2 + 4, cy + 12), fill=_a(TEAL, flicker)), 1.5)
    return c.done()


def treasury_seal(t: float) -> Image.Image:
    """The TREASURY SEAL: the vault's iron grille, barred and riveted, with a
    ghostly ring of light locked across it, an infinity (the hotel's mark) in
    its middle. It stands in the treasury's doorway while the Gram Reaper
    stands; the reaper's fall takes it away."""
    W, H = 96, 168
    c = _Canvas((W, H))
    IRON = (54, 50, 62, 255)
    IRON_LIGHT = (96, 92, 108, 255)
    c.rect(0, 0, W, H, (16, 10, 24, 255), outline=None)
    for x in range(8, W, 16):
        c.rect(x - 3, 0, x + 3, H, IRON, outline=OUTLINE, w=0.8)
        c.line([(x - 1, 2), (x - 1, H - 2)], IRON_LIGHT, w=0.6)
    for y in (10, H / 2, H - 12):
        c.rect(0, y - 4, W, y + 4, IRON, outline=OUTLINE, w=0.8)
        for x in range(8, W, 16):
            c.ellipse(x - 1.6, y - 1.6, x + 1.6, y + 1.6, fill=IRON_LIGHT, outline=None)
    _shade_and_grime(c, top=0.6, bottom=0.7, seed=23)
    # The seal: a ring of light with its runes turning, and the infinity.
    cx, cy = W / 2, H / 2
    pulse = 0.65 + 0.35 * math.sin(t * math.tau)
    c.glow(lambda d: d.ellipse(c.p(cx - 30, cy - 30, cx + 30, cy + 30), outline=_a(TEAL, pulse), width=int(4 * SUPER)), 2.5)
    c.ellipse(cx - 30, cy - 30, cx + 30, cy + 30, outline=_a(TEAL_CORE, 0.9), w=1.0)
    for k in range(8):
        a = (k / 8.0 + t / 8.0) * math.tau
        x, y = cx + math.cos(a) * 24, cy + math.sin(a) * 24
        c.ellipse(x - 1.8, y - 1.8, x + 1.8, y + 1.8, fill=_a(TEAL_CORE, 0.6 + 0.4 * pulse), outline=None)
    for sx in (-1, 1):
        c.glow(lambda d, sx=sx: d.ellipse(c.p(cx + sx * 7 - 7, cy - 5, cx + sx * 7 + 7, cy + 5), outline=_a(TEAL, pulse), width=int(2 * SUPER)), 1.2)
        c.ellipse(cx + sx * 7 - 7, cy - 5, cx + sx * 7 + 7, cy + 5, outline=TEAL_CORE, w=0.8)
    _motes(c, t, 8, seed=24)
    return c.done()


#: Each prop: (its drawing, its canvas, its idle frames and frame time).
PROPS: Dict[str, Tuple[Callable[[float], Image.Image], Tuple[int, int], int, int]] = {
    "hylbert_spectral_gap": (spectral_gap, (256, 224), 8, 120),
    "hylbert_wallpaper_panel": (wallpaper_panel, (384, 512), 1, 1000),
    "hylbert_room_door": (room_door, (96, 168), 4, 140),
    "hylbert_lift_gate": (lift_gate, (96, 168), 4, 160),
    "hylbert_treasury_seal": (treasury_seal, (96, 168), 8, 120),
}


def _make_render(name: str):
    draw_fn, size, frames, ms = PROPS[name]
    meta = {
        "actor": {"character_id": name, "display_name": name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Object", "mass_class": "Heavy", "traits": ["scenery", "hylberts_hotel"], "locomotion_hint": "None"},
        "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
        "tags": ["prop", "scenery", "math", "hylberts_hotel"],
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
    }

    def render(out_dir: str | Path, **opts) -> List[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=[("idle", frames, ms)],
            render_fn=lambda _anim, i, n: draw_fn(i / max(1, n)),
            out_dir=out_dir,
            frame_size=size,
            auto_crop=False,
            actor_metadata=meta,
            animation_key_map={"idle": "idle"},
        )
        return [outputs[k] for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")]

    return render, meta


TARGETS = {name: dict(zip(("render", "actor_metadata"), _make_render(name))) for name in PROPS}
