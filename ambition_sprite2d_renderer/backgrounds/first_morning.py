"""The four lab layers from Ambition 8e0efb6e09, parallax_layers.py.

Keep the lab seed, pixel grid and alpha limits together. Each layer
already includes the blur that the original renderer applied.
"""

import hashlib
import math
import random
from typing import Iterable
from PIL import Image, ImageDraw, ImageFilter

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]
SIZE = 768
SKY_TOP = (8, 30, 42)
SKY_MID = (12, 56, 68)
SKY_BOTTOM = (5, 18, 24)
SILHOUETTE = (14, 45, 56)
GLOW = (148, 244, 228)


def _seed(*parts: str) -> int:
    digest = hashlib.blake2b(":".join(parts).encode(), digest_size=8).digest()
    return int.from_bytes(digest, "little")


def _clamp(v: float, lo: int = 0, hi: int = 255) -> int:
    return max(lo, min(hi, int(round(v))))


def _mix(a: RGB, b: RGB, t: float) -> RGB:
    return tuple(_clamp(x + (y - x) * t) for x, y in zip(a, b))  # type: ignore[return-value]


def _rgba(color: RGB, a: int) -> RGBA:
    return (color[0], color[1], color[2], a)


def _scale_alpha(color: RGBA, scale: float) -> RGBA:
    return (color[0], color[1], color[2], _clamp(color[3] * scale))


def _poly(draw: ImageDraw.ImageDraw, pts: Iterable[tuple[float, float]], fill: RGBA) -> None:
    draw.polygon([(int(x), int(y)) for x, y in pts], fill=fill)


def _line(draw: ImageDraw.ImageDraw, pts: Iterable[tuple[float, float]], fill: RGBA, width: int) -> None:
    draw.line([(int(x), int(y)) for x, y in pts], fill=fill, width=width, joint="curve")


def _periodic_band(
    draw: ImageDraw.ImageDraw,
    fill: RGBA,
    base_y: float,
    thickness: float,
    amp1: float,
    amp2: float,
    phase1: float,
    phase2: float,
    steps: int = 32,
) -> None:
    top = []
    bot = []
    for i in range(steps + 1):
        x = SIZE * (i / steps)
        t = x / SIZE
        y = base_y + math.sin(t * math.tau + phase1) * amp1 + math.sin(t * math.tau * 2.0 + phase2) * amp2
        top.append((x, y))
        bot.append((x, y + thickness))
    _poly(draw, top + list(reversed(bot)), fill)


def _new_overlay() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img, "RGBA")


def _blurred_alpha_composite(base: Image.Image, overlay: Image.Image, blur: float) -> None:
    if blur > 0:
        overlay = overlay.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(overlay)


def _draw_stars(draw: ImageDraw.ImageDraw, rng: random.Random, count: int, color: RGBA) -> None:
    for _ in range(count):
        x = rng.randint(12, SIZE - 12)
        y = rng.randint(12, int(SIZE * 0.55))
        r = rng.choice([1, 1, 1, 2])
        a = _clamp(color[3] + rng.randint(-20, 20))
        c = (color[0], color[1], color[2], a)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=c)
        if r == 2 and rng.random() < 0.55:
            draw.line([(x - 4, y), (x + 4, y)], fill=(c[0], c[1], c[2], a // 2), width=1)
            draw.line([(x, y - 4), (x, y + 4)], fill=(c[0], c[1], c[2], a // 2), width=1)


def _draw_sky() -> Image.Image:
    rng = random.Random(_seed("lab", "sky"))
    image = Image.new("RGBA", (SIZE, SIZE), (*SKY_MID, 255))
    px = image.load()
    for y in range(SIZE):
        t = y / (SIZE - 1)
        c = (
            _mix(SKY_TOP, SKY_MID, min(1.0, t / 0.42))
            if t < 0.42
            else _mix(SKY_MID, SKY_BOTTOM, (t - 0.42) / 0.58)
        )
        horizon_strength = max(0.0, 1.0 - abs(t - 0.58) / 0.18)
        c = _mix(c, GLOW, 0.09 * horizon_strength)
        for x in range(SIZE):
            nx = math.sin(x / SIZE * math.tau * 1.4 + 0.4) * 2.8
            ny = math.sin(y / SIZE * math.tau * 0.9 + 1.1) * 2.0
            vignette = -14.0 * max(0.0, abs(x - SIZE / 2) / (SIZE / 2) - 0.35)
            shade = nx + ny + vignette
            px[x, y] = (_clamp(c[0] + shade), _clamp(c[1] + shade), _clamp(c[2] + shade), 255)

    haze, hdraw = _new_overlay()
    _periodic_band(hdraw, _rgba(_mix(SKY_MID, GLOW, 0.4), 30), 420, 44, 12, 18, 0.4, 1.7)
    _periodic_band(hdraw, _rgba(_mix(SKY_MID, GLOW, 0.18), 20), 510, 32, 14, 10, 2.4, 0.8)
    _blurred_alpha_composite(image, haze, 5)

    stars, sdraw = _new_overlay()
    _draw_stars(sdraw, rng, 34, _rgba((248, 248, 255), 110))
    image.alpha_composite(stars)
    horizon, hdraw = _new_overlay()
    deep = _rgba(_mix(SKY_BOTTOM, (0, 0, 0), 0.20), 220)
    mid = _rgba(_mix(SILHOUETTE, SKY_MID, 0.25), 158)
    _periodic_band(hdraw, deep, 468, 80, 12, 18, 0.2, 1.4)
    _periodic_band(hdraw, mid, 514, 98, 16, 12, 1.6, 0.4)
    _periodic_band(hdraw, _rgba(_mix(GLOW, SKY_MID, 0.65), 28), 446, 22, 8, 6, 1.4, 2.2)
    _blurred_alpha_composite(image, horizon, 1.0)
    return image


def _add_reactor_towers(draw: ImageDraw.ImageDraw, color: RGBA, accent: RGBA) -> None:
    towers = [(214, 490, 66, 246), (346, 480, 90, 284), (520, 498, 70, 216)]
    for cx, base_y, w, h in towers:
        draw.rounded_rectangle([cx - w // 2, base_y - h, cx + w // 2, base_y], radius=10, fill=color)
        draw.rounded_rectangle(
            [cx - w // 2 + 12, base_y - h + 26, cx + w // 2 - 12, base_y - h + 44],
            radius=4,
            fill=_scale_alpha(accent, 0.7),
        )
        draw.rectangle([cx - 6, base_y - h - 30, cx + 6, base_y - h + 4], fill=_scale_alpha(accent, 0.8))
    for y in (142, 210, 296):
        _line(draw, [(0, y), (178, y + 22), (328, y + 8)], _scale_alpha(color, 0.8), 7)
        _line(draw, [(430, y + 18), (600, y), (768, y + 12)], _scale_alpha(color, 0.8), 7)


def _add_hanging_cables(
    draw: ImageDraw.ImageDraw, color: RGBA, accent: RGBA, alpha_scale: float = 1.0
) -> None:
    rng = random.Random(4242)
    for x in (58, 112, 656, 716):
        depth = rng.randint(180, 360)
        _line(
            draw,
            [(x, 0), (x + rng.randint(-18, 18), depth * 0.55), (x + rng.randint(-28, 28), depth)],
            _scale_alpha(color, alpha_scale),
            6,
        )
        draw.rounded_rectangle(
            [x - 14, depth - 10, x + 14, depth + 10], radius=4, fill=_scale_alpha(accent, 0.8 * alpha_scale)
        )


def _reactor(draw: ImageDraw.ImageDraw, alpha_scale: float) -> None:
    base = _rgba(SILHOUETTE, _clamp(112 * alpha_scale))
    glow = _rgba(GLOW, _clamp(78 * alpha_scale))
    _add_reactor_towers(draw, base, glow)
    _add_hanging_cables(draw, _scale_alpha(base, 0.9), glow, alpha_scale)


def _draw_far_backplate() -> Image.Image:
    rng = random.Random(_seed("lab", "far_backplate"))
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    mist = _rgba(_mix(GLOW, SKY_MID, 0.65), 34)
    shadow = _rgba(_mix(SILHOUETTE, SKY_BOTTOM, 0.45), 58)
    _periodic_band(draw, mist, 124, 36, 12, 10, 0.4, 1.1)
    _periodic_band(draw, shadow, 408, 48, 16, 12, 1.7, 0.5)
    _periodic_band(draw, _scale_alpha(mist, 0.75), 472, 34, 14, 18, 2.0, 1.4)
    _reactor(draw, 0.55)
    for _ in range(12):
        x = rng.randint(0, SIZE)
        y = rng.randint(60, SIZE - 60)
        r = rng.randint(18, 56)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=_rgba(GLOW, rng.randint(4, 10)))
    return img.filter(ImageFilter.GaussianBlur(6))


def _draw_near_background() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    _reactor(draw, 0.92)
    _periodic_band(draw, _rgba(GLOW, 18), 506, 16, 12, 8, 1.4, 0.2)
    return img.filter(ImageFilter.GaussianBlur(2.2))


def _draw_foreground_atmosphere() -> Image.Image:
    rng = random.Random(_seed("lab", "foreground_atmosphere"))
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    _reactor(draw, 0.72)
    edge = _rgba(SILHOUETTE, 48)
    draw.ellipse([-160, 60, 210, 728], fill=edge)
    draw.ellipse([SIZE - 210, 48, SIZE + 160, 730], fill=edge)
    for _ in range(8):
        y = rng.randint(90, 620)
        _line(
            draw,
            [(0, y), (SIZE * 0.35, y + rng.randint(-34, 34)), (SIZE, y + rng.randint(-22, 22))],
            _rgba(GLOW, rng.randint(10, 22)),
            rng.randint(5, 9),
        )
    for _ in range(18):
        x = rng.randint(0, SIZE)
        y = rng.randint(24, SIZE - 24)
        r = rng.randint(3, 10)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=_rgba(GLOW, rng.randint(6, 14)))
    return img.filter(ImageFilter.GaussianBlur(5.0))


def render(layer: str) -> Image.Image:
    if layer == "sky":
        return _draw_sky()
    image = {
        "far_backplate": _draw_far_backplate,
        "near_background": _draw_near_background,
        "foreground_atmosphere": _draw_foreground_atmosphere,
    }[layer]()
    limit = 116 if layer == "near_background" else 84
    image.putalpha(image.getchannel("A").point(lambda a: min(a, limit)))
    return image
