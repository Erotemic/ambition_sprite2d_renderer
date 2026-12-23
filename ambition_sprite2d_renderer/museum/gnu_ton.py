"""The rest loop from Ambition 018b65d2d (gnu_ton)."""

from __future__ import annotations
import math
from typing import Optional, Tuple
from PIL import Image, ImageDraw

RGBA = Tuple[int, int, int, int]
FRAME_W = 512
FRAME_H = 384
FRAME_SIZE = (FRAME_W, FRAME_H)
SUPERSAMPLE = 2
C_OUTLINE = (20, 14, 8, 255)
C_BODY_DARK = (48, 34, 20, 255)
C_BODY_MID = (82, 60, 38, 255)
C_BODY_LIGHT = (118, 88, 56, 255)
C_HORN = (212, 188, 142, 255)
C_HORN_TIP = (238, 218, 176, 255)
C_MANE_DARK = (58, 38, 22, 255)
C_MANE_MID = (92, 66, 42, 255)
C_SNOUT = (98, 74, 50, 255)
C_NOSTRIL = (32, 20, 10, 255)
C_EYE_WHITE = (230, 218, 200, 255)
C_EYE_IRIS = (185, 138, 44, 255)
C_PUPIL = (12, 8, 4, 255)
C_HAND_DARK = (52, 36, 22, 255)
C_HAND_MID = (90, 66, 44, 255)
C_HOOF_DARK = (32, 22, 12, 255)
C_KNUCKLE = (148, 112, 72, 255)
C_MAN_ROBE = (55, 78, 148, 255)
C_MAN_ROBE_D = (38, 55, 108, 255)
C_MAN_ROBE_L = (78, 108, 190, 255)
C_MAN_SKIN = (198, 162, 126, 255)
C_MAN_HAIR = (72, 52, 32, 255)
C_MAN_BEARD = (88, 66, 44, 255)
C_SPEECH_BG = (248, 246, 238, 220)
C_SPEECH_EDGE = (180, 170, 148, 255)
C_SPEECH_TXT = (28, 22, 14, 255)
C_BG = (0, 0, 0, 0)


def wave(phase: float, freq: float = 1.0, offset: float = 0.0) -> float:
    return math.sin(math.tau * (phase * freq + offset))


def blink01(phase: float, freq: float = 1.0, offset: float = 0.0) -> float:
    return 0.5 + 0.5 * wave(phase, freq, offset)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class Canvas:
    def __init__(self, w: int, h: int, bg: RGBA = C_BG, scale: int = 1):
        self.scale = scale
        self.sw = w * scale
        self.sh = h * scale
        self.img = Image.new("RGBA", (self.sw, self.sh), bg)
        self.draw = ImageDraw.Draw(self.img)
        self.ox = w // 2 * scale
        self.oy = h // 2 * scale

    def P(self, x: float, y: float) -> Tuple[int, int]:
        return (
            int(round(self.ox + x * self.scale)),
            int(round(self.oy + y * self.scale)),
        )

    def Ps(self, pts):
        return [self.P(x, y) for x, y in pts]

    def polygon(
        self, pts, fill: RGBA, outline: Optional[RGBA] = None, width: float = 1.5
    ):
        px = self.Ps(pts)
        self.draw.polygon(px, fill=fill)
        if outline:
            self.draw.line(
                px + [px[0]],
                fill=outline,
                width=max(1, int(round(width * self.scale))),
                joint="curve",
            )

    def ellipse(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        fill: RGBA,
        outline: Optional[RGBA] = None,
        width: float = 1.5,
    ):
        p0 = self.P(cx - rx, cy - ry)
        p1 = self.P(cx + rx, cy + ry)
        self.draw.ellipse(
            [p0, p1],
            fill=fill,
            outline=outline,
            width=max(1, int(round(width * self.scale))),
        )

    def line(self, pts, fill: RGBA, width: float = 2.0):
        px = self.Ps(pts)
        self.draw.line(
            px, fill=fill, width=max(1, int(round(width * self.scale))), joint="curve"
        )

    def arc_pts(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        start_deg: float,
        end_deg: float,
        n: int = 20,
    ) -> list:
        pts = []
        for i in range(n + 1):
            t = i / n
            a = math.radians(lerp(start_deg, end_deg, t))
            pts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry))
        return pts

    def finish(self) -> Image.Image:
        if self.scale > 1:
            return self.img.resize(
                (self.sw // self.scale, self.sh // self.scale), Image.LANCZOS
            )
        return self.img


def draw_gnu_body(
    c: Canvas,
    body_y: float = 0.0,
    alpha_scale: float = 1.0,
    phase: float = 0.0,
    anim: str = "rest",
) -> None:
    breathe = wave(phase, 0.8) * 2.5 if anim not in ("death",) else 0
    by = body_y + breathe
    hq = [
        (-140, by + 50),
        (-180, by + 30),
        (-200, by + 10),
        (-185, by - 20),
        (-140, by - 32),
        (-90, by - 28),
        (-55, by - 15),
        (-60, by + 40),
    ]
    c.polygon(hq, C_BODY_DARK, C_OUTLINE, 1.5)
    hq_hi = [
        (-150, by + 10),
        (-175, by - 5),
        (-160, by - 22),
        (-115, by - 25),
        (-85, by - 20),
    ]
    c.polygon(hq_hi, C_BODY_MID)
    torso = [
        (-60, by + 50),
        (-55, by - 15),
        (0, by - 38),
        (70, by - 32),
        (100, by - 10),
        (95, by + 45),
        (40, by + 58),
        (-20, by + 58),
    ]
    c.polygon(torso, C_BODY_MID, C_OUTLINE, 1.5)
    hi = [(-10, by - 28), (50, by - 24), (72, by - 8), (60, by + 10), (10, by + 6)]
    c.polygon(hi, C_BODY_LIGHT)
    hump = [
        (-20, by - 38),
        (10, by - 58),
        (40, by - 62),
        (65, by - 50),
        (70, by - 32),
        (20, by - 35),
    ]
    c.polygon(hump, C_BODY_LIGHT, C_OUTLINE, 1.2)
    legs = [
        (-130, by + 50, -145, by + 100, -138, by + 115),
        (-70, by + 52, -80, by + 102, -72, by + 118),
        (20, by + 55, 12, by + 108, 22, by + 122),
        (75, by + 48, 82, by + 100, 74, by + 115),
    ]
    for x0, y0, x1, y1, x2, y2 in legs:
        c.polygon(
            [(x0 - 14, y0), (x0 + 10, y0), (x1 + 8, y1), (x1 - 12, y1)],
            C_BODY_DARK,
            C_OUTLINE,
            1.2,
        )
        c.polygon(
            [(x1 - 10, y1), (x1 + 7, y1), (x2 + 6, y2), (x2 - 9, y2)],
            C_BODY_MID,
            C_OUTLINE,
            1.2,
        )
        c.ellipse(x2 - 2, y2 + 6, 12, 6, C_HOOF_DARK, C_OUTLINE, 1.0)
    for i in range(8):
        mx = lerp(-50, 50, i / 7)
        my = by - 25 + wave(i * 1.3, 1.0) * 5
        c.polygon(
            [(mx - 8, my), (mx, my - 20 - i * 1.5), (mx + 8, my - 2)],
            C_MANE_DARK if i % 2 == 0 else C_MANE_MID,
        )


def draw_gnu_neck(
    c: Canvas,
    head_y_offset: float = 0.0,
    tilt: float = 0.0,
    phase: float = 0.0,
    anim: str = "rest",
) -> None:
    sway = wave(phase, 0.7) * 3.0
    nx = sway + tilt * 15
    ny = head_y_offset
    neck = [
        (-28 + nx * 0.3, ny + 30),
        (-22 + nx, ny - 20),
        (-12 + nx, ny - 60),
        (18 + nx, ny - 60),
        (28 + nx * 0.8, ny - 20),
        (30 + nx * 0.3, ny + 30),
    ]
    c.polygon(neck, C_BODY_MID, C_OUTLINE, 1.8)
    hi = [(-4 + nx, ny + 10), (0 + nx, ny - 40), (14 + nx, ny - 52), (18 + nx, ny + 8)]
    c.polygon(hi, C_BODY_LIGHT)


def draw_gnu_horns(
    c: Canvas,
    hx: float = 0.0,
    hy: float = 0.0,
    scale: float = 1.0,
    phase: float = 0.0,
    anim: str = "rest",
) -> None:
    droop = 0.0
    for side, sx in (("left", -1), ("right", 1)):
        bx = hx + sx * 32 * scale
        by = hy - 18 * scale
        pts = [
            (bx, by),
            (bx + sx * 40 * scale, by - 10 * scale + droop),
            (bx + sx * 80 * scale, by + 20 * scale + droop),
            (bx + sx * 88 * scale, by + 55 * scale + droop),
            (bx + sx * 70 * scale, by + 85 * scale + droop * 0.5),
            (bx + sx * 45 * scale, by + 90 * scale),
        ]
        for i in range(len(pts) - 1):
            t = i / (len(pts) - 1)
            w = lerp(14, 5, t) * scale
            p0, p1 = (pts[i], pts[i + 1])
            dx = p1[0] - p0[0]
            dy = p1[1] - p0[1]
            length = math.hypot(dx, dy) or 1
            nx_v = -dy / length
            ny_v = dx / length
            color = C_HORN if i < len(pts) - 2 else C_HORN_TIP
            seg = [
                (p0[0] + nx_v * w, p0[1] + ny_v * w),
                (p0[0] - nx_v * w, p0[1] - ny_v * w),
                (p1[0] - nx_v * w * 0.7, p1[1] - ny_v * w * 0.7),
                (p1[0] + nx_v * w * 0.7, p1[1] + ny_v * w * 0.7),
            ]
            c.polygon(seg, color, C_OUTLINE, 1.0)
        tip = pts[-1]
        c.ellipse(tip[0], tip[1], 5 * scale, 5 * scale, C_HORN_TIP)


def draw_gnu_head(
    c: Canvas,
    hx: float = 0.0,
    hy: float = 0.0,
    phase: float = 0.0,
    anim: str = "rest",
    enraged: bool = False,
) -> None:
    sway = wave(phase, 0.5) * 4.0
    skull = [
        (hx - 55 + sway, hy - 25),
        (hx - 60 + sway, hy + 5),
        (hx - 45 + sway, hy + 28),
        (hx - 10 + sway, hy + 38),
        (hx + 25 + sway, hy + 32),
        (hx + 50 + sway, hy + 12),
        (hx + 52 + sway, hy - 15),
        (hx + 35 + sway, hy - 30),
        (hx + 5 + sway, hy - 34),
        (hx - 28 + sway, hy - 30),
    ]
    c.polygon(skull, C_BODY_MID, C_OUTLINE, 2.0)
    hi = [
        (hx - 20 + sway, hy - 22),
        (hx + 15 + sway, hy - 26),
        (hx + 32 + sway, hy - 12),
        (hx + 20 + sway, hy + 5),
        (hx - 5 + sway, hy + 2),
        (hx - 22 + sway, hy - 10),
    ]
    c.polygon(hi, C_BODY_LIGHT)
    snout = [
        (hx + 25 + sway, hy + 8),
        (hx + 50 + sway, hy + 12),
        (hx + 78 + sway, hy + 24),
        (hx + 82 + sway, hy + 42),
        (hx + 60 + sway, hy + 52),
        (hx + 28 + sway, hy + 48),
        (hx + 15 + sway, hy + 35),
    ]
    c.polygon(snout, C_SNOUT, C_OUTLINE, 1.8)
    c.ellipse(hx + 55 + sway, hy + 32, 16, 10, C_BODY_LIGHT)
    c.ellipse(hx + 55 + sway, hy + 38, 7, 5, C_NOSTRIL)
    c.ellipse(hx + 72 + sway, hy + 36, 6, 4, C_NOSTRIL)
    ex = hx - 18 + sway
    ey = hy - 4
    c.ellipse(ex, ey, 14, 12, C_EYE_WHITE, C_OUTLINE, 1.5)
    c.ellipse(ex + 3, ey + 1, 9, 9, C_EYE_IRIS)
    c.ellipse(ex + 4, ey + 2, 5, 5, C_PUPIL)
    c.ellipse(ex + 1, ey - 3, 3, 3, (255, 255, 255, 180))
    ex2 = hx + 20 + sway
    ey2 = hy - 8
    c.ellipse(ex2, ey2, 11, 9, C_EYE_WHITE, C_OUTLINE, 1.0)
    c.ellipse(ex2 + 2, ey2 + 1, 7, 7, C_EYE_IRIS)
    c.ellipse(ex2 + 3, ey2 + 1, 4, 4, C_PUPIL)
    if enraged or anim in ("head_down", "hand_slam", "hand_sweep"):
        intensity = 0.7 + 0.3 * blink01(phase, 2.5)
        glow = (int(255 * intensity), int(160 * intensity), 20, 120)
        c.ellipse(ex, ey, 22, 18, glow)
        c.ellipse(ex2, ey2, 18, 14, glow)
    draw_gnu_horns(c, hx + sway, hy, 1.0, phase, anim)


def draw_hand(
    c: Canvas,
    cx: float,
    cy: float,
    side: int = 1,
    phase: float = 0.0,
    anim: str = "rest",
    slam_progress: float = 0.0,
    sweep_progress: float = 0.0,
) -> None:
    56 + abs(math.sin(phase * 0.6)) * 3
    hh = 48 + abs(math.cos(phase * 0.8)) * 2
    tip_x = cx + side * -48
    knuckle_x = cx + side * 20
    pts = [
        (knuckle_x, cy - hh * 0.7),
        (knuckle_x + side * 15, cy - hh * 0.4),
        (knuckle_x + side * 18, cy + hh * 0.2),
        (knuckle_x, cy + hh * 0.7),
        (tip_x, cy + hh * 0.4),
        (tip_x - side * 8, cy),
        (tip_x, cy - hh * 0.5),
    ]
    c.polygon(pts, C_HAND_DARK, C_OUTLINE, 2.0)
    mid_pts = [
        (knuckle_x - side * 5, cy - hh * 0.5),
        (knuckle_x + side * 10, cy - hh * 0.2),
        (knuckle_x + side * 12, cy + hh * 0.1),
        (knuckle_x - side * 5, cy + hh * 0.5),
        (tip_x + side * 8, cy + hh * 0.25),
        (tip_x + side * 8, cy - hh * 0.25),
    ]
    c.polygon(mid_pts, C_HAND_MID)
    for i in range(3):
        ky = cy + (i - 1) * hh * 0.26
        c.ellipse(knuckle_x, ky, 8, 5, C_KNUCKLE, C_OUTLINE, 0.8)
    tip_pts = [(tip_x, cy - hh * 0.4), (tip_x - side * 12, cy), (tip_x, cy + hh * 0.35)]
    c.polygon(tip_pts, C_HOOF_DARK, C_OUTLINE, 1.0)
    if slam_progress > 0.3 and anim == "hand_slam":
        glow_alpha = int(120 * min(1.0, (slam_progress - 0.3) * 4))
        glow = (255, 180, 60, glow_alpha)
        c.ellipse(cx, cy + hh, 40, 16, glow)
    if sweep_progress > 0.4 and anim == "hand_sweep":
        trail_alpha = int(80 * min(1.0, sweep_progress))
        trail = (120, 180, 255, trail_alpha)
        c.polygon(
            [
                (cx + side * 30, cy - 20),
                (cx + side * 80, cy - 10),
                (cx + side * 80, cy + 10),
                (cx + side * 30, cy + 20),
            ],
            trail,
        )


def draw_gnu_ton_man(
    c: Canvas,
    hx: float = 0.0,
    hy: float = 0.0,
    phase: float = 0.0,
    anim: str = "rest",
    show_speech: bool = False,
) -> None:
    c.ellipse(hx, hy - 16, 8, 8, C_MAN_SKIN, C_OUTLINE, 1.0)
    c.polygon(
        [
            (hx - 8, hy - 22),
            (hx - 5, hy - 28),
            (hx + 2, hy - 30),
            (hx + 8, hy - 24),
            (hx + 6, hy - 18),
        ],
        C_MAN_HAIR,
    )
    beard_bob = wave(phase, 1.2) * 1.5
    c.polygon(
        [
            (hx - 4, hy - 10),
            (hx + 4, hy - 10),
            (hx + 3, hy - 4 + beard_bob),
            (hx, hy - 2 + beard_bob),
            (hx - 3, hy - 4 + beard_bob),
        ],
        C_MAN_BEARD,
    )
    wave(phase, 1.4) * 4
    robe = [
        (hx - 10, hy - 10),
        (hx + 10, hy - 10),
        (hx + 14, hy + 18),
        (hx, hy + 22),
        (hx - 14, hy + 18),
    ]
    c.polygon(robe, C_MAN_ROBE, C_OUTLINE, 1.0)
    c.polygon(
        [(hx - 2, hy - 8), (hx + 3, hy - 8), (hx + 4, hy + 12), (hx - 3, hy + 12)],
        C_MAN_ROBE_L,
    )
    arm_phase = wave(phase, 1.8) * 6
    c.line(
        [
            (hx + 10, hy - 2),
            (hx + 22, hy - 8 + arm_phase),
            (hx + 28, hy - 4 + arm_phase),
        ],
        C_MAN_SKIN,
        3.0,
    )
    c.line([(hx - 10, hy - 2), (hx - 16, hy + 6)], C_MAN_ROBE_D, 2.5)
    c.ellipse(hx - 6, hy + 22, 5, 3, C_MAN_HAIR, C_OUTLINE, 0.8)
    c.ellipse(hx + 6, hy + 22, 5, 3, C_MAN_HAIR, C_OUTLINE, 0.8)
    if show_speech:
        bx = hx + 18
        by = hy - 38
        bw, bh = (72, 30)
        c.polygon(
            [
                (bx, by),
                (bx + bw, by),
                (bx + bw, by + bh),
                (bx + 8, by + bh),
                (bx + 4, by + bh + 10),
                (bx + 16, by + bh),
                (bx, by + bh),
            ],
            C_SPEECH_BG,
            C_SPEECH_EDGE,
            1.0,
        )
        lines = [
            (bx + 6, by + 8, bx + 52, by + 8),
            (bx + 6, by + 14, bx + 60, by + 14),
            (bx + 6, by + 20, bx + 40, by + 20),
        ]
        for x0, y0, x1, y1 in lines:
            c.line([(x0, y0), (x1, y1)], C_SPEECH_TXT, 1.5)


def draw_frame(anim: str, frame_idx: int, frame_count: int) -> Image.Image:
    phase = frame_idx / max(1, frame_count)
    c = Canvas(FRAME_W, FRAME_H, C_BG, scale=SUPERSAMPLE)
    _draw_rest(c, phase, frame_idx)
    return c.finish()


REST_HEAD_Y = -70.0
REST_HAND_Y = 30.0
REST_BODY_Y = 70.0


def _draw_rest(c: Canvas, phase: float, frame_idx: int) -> None:
    bob = wave(phase, 0.9) * 3.5
    head_y = REST_HEAD_Y + bob * 0.6
    draw_gnu_body(c, body_y=REST_BODY_Y, phase=phase, anim="rest")
    draw_gnu_neck(c, head_y_offset=head_y + 70, tilt=0.0, phase=phase, anim="rest")
    lhx = wave(phase, 0.6) * 5 - 185
    lhy = REST_HAND_Y + wave(phase, 0.85, 0.1) * 4
    rhx = wave(phase, 0.6, 0.25) * 5 + 185
    rhy = REST_HAND_Y + wave(phase, 0.85, 0.35) * 4
    draw_hand(c, lhx, lhy, side=-1, phase=phase, anim="rest")
    draw_hand(c, rhx, rhy, side=+1, phase=phase, anim="rest")
    draw_gnu_head(c, 0.0, head_y, phase=phase, anim="rest")
    man_y = head_y - 50
    show_speech = frame_idx % 4 == 0
    draw_gnu_ton_man(c, -8, man_y, phase=phase, anim="rest", show_speech=show_speech)
