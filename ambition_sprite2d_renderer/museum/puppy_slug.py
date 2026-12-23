"""The idle loop from Ambition edc88c9a9b (puppy_slug)."""

from __future__ import annotations
import math
from typing import List, Tuple
from PIL import Image, ImageColor, ImageDraw, ImageFilter

RGBA = Tuple[int, int, int, int]
Point = Tuple[float, float]
FRAME_SIZE = (128, 96)
SUPER = 4
W, H = (FRAME_SIZE[0] * SUPER, FRAME_SIZE[1] * SUPER)
PAL_BODY_DARK = "#3a2a1d"
PAL_BODY_MID = "#7a5a32"
PAL_BODY_LIGHT = "#c79a55"
PAL_BELLY = "#d8b58a"
PAL_PUP_FACE = "#b07845"
PAL_PUP_FACE_LIGHT = "#dca87a"
PAL_PUP_SNOUT = "#3e2218"
PAL_PUP_NOSE = "#1a0e08"
PAL_EYE_WHITE = "#f6efd9"
PAL_EYE_IRIS = "#6a3a14"
PAL_EYE_PUPIL = "#0c0604"
PAL_SLIME = "#a8c46a"
PAL_OUTLINE = "#1a0f08"


def _rgba(color: str, alpha: int = 255) -> RGBA:
    r, g, b = ImageColor.getrgb(color)
    return (r, g, b, alpha)


def _s(v: float) -> int:
    return int(round(v * SUPER))


def _pt(x: float, y: float) -> Tuple[int, int]:
    return (_s(x), _s(y))


def _box(x1: float, y1: float, x2: float, y2: float) -> Tuple[int, int, int, int]:
    return (_s(x1), _s(y1), _s(x2), _s(y2))


def _downsample(img: Image.Image) -> Image.Image:
    return img.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def _body_centerline(
    cx: float,
    cy: float,
    length: float,
    n: int,
    phase: float,
    wave_amp: float,
    wave_freq: float,
    pitch: float = 0.0,
) -> List[Point]:
    points: List[Point] = []
    half = length / 2.0
    cos_p = math.cos(pitch)
    sin_p = math.sin(pitch)
    for i in range(n):
        t = i / (n - 1)
        lx = (t - 0.5) * length
        wave = math.sin(t * wave_freq * math.tau + phase) * wave_amp
        edge_taper = math.sin(t * math.pi)
        ly = wave * (0.35 + 0.65 * edge_taper)
        rx = lx * cos_p - ly * sin_p
        ry = lx * sin_p + ly * cos_p
        points.append((cx + rx, cy + ry))
    _ = half
    return points


def _segment_radius(t: float, base: float) -> float:
    head_lobe = math.exp(-((t - 0.06) ** 2) / 0.012)
    mid_lobe = math.exp(-((t - 0.55) ** 2) / 0.08)
    tail_taper = max(0.05, 1.0 - max(0.0, (t - 0.85) / 0.15) ** 2)
    return base * (0.65 + 0.55 * head_lobe + 0.4 * mid_lobe) * tail_taper


def _draw_slime_trail(
    img: Image.Image, centerline: List[Point], pitch: float, trail_strength: float
) -> None:
    if trail_strength <= 0.01:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    dx = math.sin(pitch)
    dy = math.cos(pitch)
    points = []
    for i, (x, y) in enumerate(centerline):
        t = i / (len(centerline) - 1)
        r = _segment_radius(t, base=9.0)
        bx = x + dx * (r - 1.0)
        by = y + dy * (r - 1.0)
        points.append(_pt(bx, by))
    if len(points) >= 2:
        d.line(points, fill=_rgba(PAL_SLIME, int(150 * trail_strength)), width=_s(2.4))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=_s(0.9)))
    img.alpha_composite(layer)


def _draw_body(
    img: Image.Image,
    centerline: List[Point],
    pitch: float,
    sag: float,
    fur_phase: float,
    death_progress: float = 0.0,
) -> None:
    n = len(centerline)
    base_r = 10.0
    grav_x = math.sin(pitch + math.pi / 2.0)
    grav_y = math.cos(pitch + math.pi / 2.0)
    body_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(body_layer, "RGBA")
    for i, (x, y) in enumerate(centerline):
        t = i / (n - 1)
        r = _segment_radius(t, base_r) * (1.0 - 0.35 * death_progress)
        ox = x + grav_x * sag * 0.45 * math.sin(t * math.pi)
        oy = y + grav_y * sag * 0.45 * math.sin(t * math.pi)
        bd.ellipse(
            _box(ox - r - 0.8, oy - r - 0.8, ox + r + 0.8, oy + r + 0.8),
            fill=_rgba(PAL_OUTLINE),
        )
    for i, (x, y) in enumerate(centerline):
        t = i / (n - 1)
        r = _segment_radius(t, base_r) * (1.0 - 0.35 * death_progress)
        ox = x + grav_x * sag * 0.45 * math.sin(t * math.pi)
        oy = y + grav_y * sag * 0.45 * math.sin(t * math.pi)
        bd.ellipse(_box(ox - r, oy - r, ox + r, oy + r), fill=_rgba(PAL_BODY_MID))
    for i, (x, y) in enumerate(centerline):
        t = i / (n - 1)
        r = _segment_radius(t, base_r) * (1.0 - 0.35 * death_progress)
        hx = x - grav_x * r * 0.45
        hy = y - grav_y * r * 0.45
        rr = r * 0.55
        bd.ellipse(
            _box(hx - rr, hy - rr * 0.7, hx + rr, hy + rr * 0.7),
            fill=_rgba(PAL_BODY_LIGHT),
        )
    for i, (x, y) in enumerate(centerline):
        t = i / (n - 1)
        r = _segment_radius(t, base_r) * (1.0 - 0.35 * death_progress)
        bx = x + grav_x * r * 0.55
        by = y + grav_y * r * 0.55
        rr = r * 0.4
        bd.ellipse(
            _box(bx - rr, by - rr * 0.55, bx + rr, by + rr * 0.55),
            fill=_rgba(PAL_BELLY, 230),
        )
    for i in range(2, n - 2):
        t = i / (n - 1)
        x, y = centerline[i]
        px, py = centerline[i - 1]
        nx2, ny2 = centerline[i + 1]
        tx = nx2 - px
        ty = ny2 - py
        tl = math.hypot(tx, ty) or 1.0
        tx /= tl
        ty /= tl
        ux = -grav_x
        uy = -grav_y
        r = _segment_radius(t, base_r)
        wobble = 0.6 + 0.4 * math.sin(fur_phase + i * 0.9)
        L = r * 0.7 * wobble * (1.0 - death_progress * 0.8)
        ax = x + ux * (r * 0.55) + tx * 1.2
        ay = y + uy * (r * 0.55) + ty * 1.2
        bx = ax + ux * L + tx * 0.6
        by = ay + uy * L + ty * 0.6
        bd.line([_pt(ax, ay), _pt(bx, by)], fill=_rgba(PAL_BODY_DARK), width=_s(1.1))
    img.alpha_composite(body_layer)


def _draw_pup_head(
    img: Image.Image,
    center: Point,
    radius: float,
    facing: float,
    eye_open: float,
    pitch: float,
    melt: float = 0.0,
) -> None:
    if melt >= 0.98:
        return
    cx, cy = center
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    head_w = radius * 2.4 * (1.0 - 0.6 * melt)
    head_h = radius * 2.1 * (1.0 - 0.6 * melt)
    sx = math.cos(facing)
    sy = math.sin(facing)
    px = -sy
    py = sx
    d.ellipse(
        _box(
            cx - head_w / 2 - 0.5,
            cy - head_h / 2 - 0.5,
            cx + head_w / 2 + 0.5,
            cy + head_h / 2 + 0.5,
        ),
        fill=_rgba(PAL_OUTLINE),
    )
    d.ellipse(
        _box(cx - head_w / 2, cy - head_h / 2, cx + head_w / 2, cy + head_h / 2),
        fill=_rgba(PAL_PUP_FACE),
    )
    d.ellipse(
        _box(
            cx - head_w * 0.3, cy - head_h * 0.1, cx + head_w * 0.18, cy + head_h * 0.32
        ),
        fill=_rgba(PAL_PUP_FACE_LIGHT, 200),
    )
    if melt < 0.5:
        up_x = -math.sin(pitch)
        up_y = -math.cos(pitch)
        ear_base_left = (
            cx + (px * 0.55 - up_x * 0.05) * head_w * 0.3,
            cy + (py * 0.55 - up_y * 0.05) * head_h * 0.3,
        )
        ear_tip_left = (
            ear_base_left[0] + up_x * head_h * 0.55 + px * head_w * 0.15,
            ear_base_left[1] + up_y * head_h * 0.55 + py * head_h * 0.15,
        )
        ear_base_right = (
            cx + (-px * 0.55 - up_x * 0.05) * head_w * 0.3,
            cy + (-py * 0.55 - up_y * 0.05) * head_h * 0.3,
        )
        ear_tip_right = (
            ear_base_right[0] + up_x * head_h * 0.55 - px * head_w * 0.15,
            ear_base_right[1] + up_y * head_h * 0.55 - py * head_h * 0.15,
        )
        for base, tip in (
            (ear_base_left, ear_tip_left),
            (ear_base_right, ear_tip_right),
        ):
            tri = [
                (base[0] - px * head_w * 0.08, base[1] - py * head_w * 0.08),
                (base[0] + px * head_w * 0.08, base[1] + py * head_w * 0.08),
                tip,
            ]
            d.polygon(
                [_pt(*p) for p in tri],
                fill=_rgba(PAL_BODY_DARK),
                outline=_rgba(PAL_OUTLINE),
            )
    if melt < 0.7:
        snout_cx = cx + sx * head_w * 0.4
        snout_cy = cy + sy * head_w * 0.4
        snout_r = head_w * 0.32 * (1.0 - melt)
        d.ellipse(
            _box(
                snout_cx - snout_r,
                snout_cy - snout_r * 0.75,
                snout_cx + snout_r,
                snout_cy + snout_r * 0.75,
            ),
            fill=_rgba(PAL_PUP_SNOUT),
            outline=_rgba(PAL_OUTLINE),
        )
        nose_cx = snout_cx + sx * snout_r * 0.55
        nose_cy = snout_cy + sy * snout_r * 0.55
        nr = snout_r * 0.3
        d.ellipse(
            _box(nose_cx - nr, nose_cy - nr * 0.85, nose_cx + nr, nose_cy + nr * 0.85),
            fill=_rgba(PAL_PUP_NOSE),
        )
        m_a = (snout_cx - sx * snout_r * 0.05, snout_cy - sy * snout_r * 0.05)
        m_b = (
            snout_cx + sx * snout_r * 0.55 + px * snout_r * 0.1,
            snout_cy + sy * snout_r * 0.55 + py * snout_r * 0.1,
        )
        d.line([_pt(*m_a), _pt(*m_b)], fill=_rgba(PAL_OUTLINE), width=_s(0.8))
    if melt < 0.4:
        for sign in (-1.0, 1.0):
            ex = cx + sx * head_w * 0.05 + px * sign * head_w * 0.22
            ey = cy + sy * head_w * 0.05 + py * sign * head_w * 0.22
            er = head_w * 0.13
            d.ellipse(
                _box(ex - er, ey - er, ex + er, ey + er), fill=_rgba(PAL_EYE_WHITE)
            )
            ir = er * 0.65 * eye_open
            if ir > 0.01:
                ix = ex + sx * er * 0.2
                iy = ey + sy * er * 0.2
                d.ellipse(
                    _box(ix - ir, iy - ir, ix + ir, iy + ir), fill=_rgba(PAL_EYE_IRIS)
                )
                pr = ir * 0.55
                d.ellipse(
                    _box(ix - pr, iy - pr, ix + pr, iy + pr), fill=_rgba(PAL_EYE_PUPIL)
                )
            else:
                d.line(
                    [_pt(ex - er * 0.8, ey), _pt(ex + er * 0.8, ey)],
                    fill=_rgba(PAL_EYE_PUPIL),
                    width=_s(0.8),
                )
    img.alpha_composite(layer)


def _pup_heads_along(
    centerline: List[Point],
    pitch: float,
    count: int,
    phase: float,
    head_scale: float = 1.0,
) -> List[Tuple[Point, float, float]]:
    n = len(centerline)
    grav_x = math.sin(pitch + math.pi / 2.0)
    grav_y = math.cos(pitch + math.pi / 2.0)
    heads: List[Tuple[Point, float, float]] = []
    fracs = [0.08 + i * (0.72 / max(1, count - 1)) for i in range(count)]
    for j, frac in enumerate(fracs):
        idx = int(frac * (n - 1))
        cx, cy = centerline[idx]
        t = idx / (n - 1)
        r = _segment_radius(t, base=10.0)
        wobble = math.sin(phase * 2.0 + j * 1.2) * 1.2
        bump = r * 0.45 + wobble
        hx = cx - grav_x * bump
        hy = cy - grav_y * bump
        forward = math.atan2(-grav_y, -grav_x) - math.pi / 2.0
        facing = forward + math.sin(phase + j * 0.8) * 0.35
        head_r = (6.5 + 1.0 * math.sin(j * 1.3)) * head_scale
        heads.append(((hx, hy), head_r, facing))
    return heads


def _params_for(anim: str, frame_idx: int, nframes: int):
    t = frame_idx / max(1, nframes)
    tau = math.tau
    cx = FRAME_SIZE[0] / 2.0
    cy = FRAME_SIZE[1] * 0.62
    length = FRAME_SIZE[0] * 0.8
    pitch = 0.0
    wave_amp = 0.7
    wave_freq = 1.6
    phase = t * tau
    fur_phase = t * tau * 0.6
    sag = 0.0
    eye_open = 1.0
    trail_strength = 0.35
    head_count = 2
    head_phase = phase
    head_scale = 1.0
    death_progress = 0.0
    body_translate = 0.0
    wave_amp = 0.6
    wave_freq = 1.2
    phase = math.sin(t * tau) * 0.7
    head_phase = math.sin(t * tau) * 0.5
    trail_strength = 0.25
    eye_open = 1.0
    sag = 0.6 + 0.4 * math.sin(t * tau)
    return {
        "cx": cx + body_translate * math.cos(pitch),
        "cy": cy + body_translate * math.sin(pitch),
        "length": length,
        "pitch": pitch,
        "wave_amp": wave_amp,
        "wave_freq": wave_freq,
        "phase": phase,
        "fur_phase": fur_phase,
        "sag": sag,
        "eye_open": eye_open,
        "trail_strength": trail_strength,
        "head_count": head_count,
        "head_phase": head_phase,
        "head_scale": head_scale,
        "death_progress": death_progress,
    }


def _render_internal(p: dict) -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    centerline = _body_centerline(
        cx=p["cx"],
        cy=p["cy"],
        length=p["length"],
        n=28,
        phase=p["phase"],
        wave_amp=p["wave_amp"],
        wave_freq=p["wave_freq"],
        pitch=p["pitch"],
    )
    _draw_slime_trail(img, centerline, p["pitch"], p["trail_strength"])
    _draw_body(
        img,
        centerline,
        pitch=p["pitch"],
        sag=p["sag"],
        fur_phase=p["fur_phase"],
        death_progress=p["death_progress"],
    )
    heads = _pup_heads_along(
        centerline,
        pitch=p["pitch"],
        count=p["head_count"],
        phase=p["head_phase"],
        head_scale=p["head_scale"],
    )
    for center, radius, facing in heads:
        _draw_pup_head(
            img,
            center=center,
            radius=radius,
            facing=facing,
            eye_open=p["eye_open"],
            pitch=p["pitch"],
            melt=p["death_progress"],
        )
    return _downsample(img)


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    p = _params_for(animation, frame_idx, nframes)
    return _render_internal(p)
