"""Galwah from Ambition 9047f03cf4. The theorem row uses the timing in 1099ff2cd6."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from PIL import Image, ImageDraw


BG = (0, 0, 0, 0)
OUTLINE = (28, 24, 24, 255)
HAIR = (55, 42, 36, 255)
HAIR_LIGHT = (92, 72, 62, 255)
SKIN = (226, 199, 176, 255)
SKIN_SHADE = (204, 176, 156, 255)
CHEEK = (214, 162, 156, 84)
COAT = (45, 52, 76, 255)
COAT_DARK = (31, 37, 58, 255)
VEST = (72, 72, 94, 255)
TROUSER = (56, 54, 60, 255)
CRAVAT = (238, 238, 238, 255)
SHIRT = (245, 243, 236, 255)
BOOT = (44, 34, 28, 255)
PAPER = (236, 228, 199, 255)
PAPER_LINE = (125, 100, 75, 255)
RED = (156, 60, 58, 255)
SHADOW = (0, 0, 0, 36)
LABEL = (55, 52, 58, 255)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def add(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return (a[0] + b[0], a[1] + b[1])


def sub(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return (a[0] - b[0], a[1] - b[1])


def mul(a: tuple[float, float], k: float) -> tuple[float, float]:
    return (a[0] * k, a[1] * k)


def midpoint(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)


def length(v: tuple[float, float]) -> float:
    return math.hypot(v[0], v[1])


def normalize(v: tuple[float, float]) -> tuple[float, float]:
    n = length(v)
    if n < 1e-6:
        return (0.0, 0.0)
    return (v[0] / n, v[1] / n)


def perp(v: tuple[float, float]) -> tuple[float, float]:
    return (-v[1], v[0])


def rotate(v: tuple[float, float], ang: float) -> tuple[float, float]:
    c = math.cos(ang)
    s = math.sin(ang)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def qcurve(
    a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], n: int = 12
) -> list[tuple[float, float]]:
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        x = mt * mt * a[0] + 2 * mt * t * b[0] + t * t * c[0]
        y = mt * mt * a[1] + 2 * mt * t * b[1] + t * t * c[1]
        pts.append((x, y))
    return pts


def polygon(
    draw: ImageDraw.ImageDraw, pts: Sequence[tuple[float, float]], fill, outline=None, width: int = 1
) -> None:
    draw.polygon([(round(x), round(y)) for x, y in pts], fill=fill, outline=outline)
    if outline is not None and width > 1:
        loop = list(pts) + [pts[0]]
        draw.line([(round(x), round(y)) for x, y in loop], fill=outline, width=width)


def line(draw: ImageDraw.ImageDraw, pts: Sequence[tuple[float, float]], fill, width: int = 1) -> None:
    draw.line([(round(x), round(y)) for x, y in pts], fill=fill, width=width, joint="curve")


def ellipse(
    draw: ImageDraw.ImageDraw,
    center: tuple[float, float],
    rx: float,
    ry: float,
    fill,
    outline=None,
    width: int = 1,
) -> None:
    cx, cy = center
    draw.ellipse(
        (round(cx - rx), round(cy - ry), round(cx + rx), round(cy + ry)),
        fill=fill,
        outline=outline,
        width=width,
    )


def circle(
    draw: ImageDraw.ImageDraw, center: tuple[float, float], r: float, fill, outline=None, width: int = 1
) -> None:
    ellipse(draw, center, r, r, fill, outline, width)


def stroke_polyline(
    draw: ImageDraw.ImageDraw, pts: Sequence[tuple[float, float]], color, width: float
) -> None:
    """Thick line with rounded joints via line + joint circles."""
    w = max(1, round(width))
    line(draw, pts, color, w)
    for p in pts:
        circle(draw, p, max(1.0, width * 0.48), color)


@dataclass
class Pose:
    name: str
    facing: int = 1  # 1=right, -1=left
    yaw: float = 0.0  # 0 front, 1 side
    lean: float = 0.0  # torso lean
    head_tilt: float = 0.0
    blink: bool = False
    mouth: float = 0.0  # -1 frown, +1 open / talk
    step: float = 0.0  # walk cycle phase-ish
    body_y: float = 0.0
    crouch: float = 0.0
    left_hand: tuple[float, float] | None = None
    right_hand: tuple[float, float] | None = None
    left_foot: tuple[float, float] | None = None
    right_foot: tuple[float, float] | None = None
    left_item: str | None = None
    right_item: str | None = None
    coat_swing: float = 0.0
    hair_bounce: float = 0.0
    collapse: float = 0.0  # 0 standing, 1 collapsed


class GalwahRenderer:
    def __init__(self, frame_w: int = 96, frame_h: int = 96, aa: int = 4):
        self.frame_w = frame_w
        self.frame_h = frame_h
        self.aa = aa
        self.W = frame_w * aa
        self.H = frame_h * aa

    def S(self, x: float) -> float:
        return x * self.aa

    def pt(self, x: float, y: float) -> tuple[float, float]:
        return (self.S(x), self.S(y))

    def render_pose(self, pose: Pose) -> Image.Image:
        img = Image.new("RGBA", (self.W, self.H), BG)
        draw = ImageDraw.Draw(img, "RGBA")

        ellipse(
            draw,
            self.pt(48, 88 + pose.body_y * 0.18),
            self.S(18 - 8 * pose.collapse),
            self.S(4 + 2 * pose.collapse),
            SHADOW,
        )

        facing = 1 if pose.facing >= 0 else -1
        yaw = clamp(pose.yaw, 0.0, 1.0)
        1.0 - yaw
        lean = pose.lean
        body_y = pose.body_y
        crouch = pose.crouch

        pelvis = self.pt(48 + lean * 1.8, 58 + body_y + crouch * 3 + pose.collapse * 8)
        chest = self.pt(48 + lean * 4.2, 41 + body_y + crouch * 1.8 + pose.collapse * 2)
        neck = self.pt(48 + lean * 4.8, 33 + body_y + crouch * 1.1)
        head = self.pt(48 + facing * yaw * 3.0 + lean * 4.5, 24 + body_y - pose.collapse * 2)

        shoulder_span = lerp(10.5, 5.5, yaw)
        hip_span = lerp(6.8, 4.2, yaw)
        left_shoulder = self.pt(48 - shoulder_span + lean * 3.6, 42 + body_y + crouch * 1.5)
        right_shoulder = self.pt(48 + shoulder_span + lean * 4.2, 42 + body_y + crouch * 1.5)
        left_hip = self.pt(48 - hip_span + lean * 1.8, 58 + body_y + crouch * 2.8 + pose.collapse * 8)
        right_hip = self.pt(48 + hip_span + lean * 1.8, 58 + body_y + crouch * 2.8 + pose.collapse * 8)

        near_side = "right" if facing > 0 else "left"
        far_side = "left" if near_side == "right" else "right"

        walk = pose.step
        if pose.left_foot is None:
            lf = (-7 - walk * 2.5, 29 - abs(walk) * 1.0 + pose.collapse * 7)
        else:
            lf = pose.left_foot
        if pose.right_foot is None:
            rf = (7 + walk * 2.5, 29 - abs(walk * 0.5) * 0.5 + pose.collapse * 6)
        else:
            rf = pose.right_foot

        if pose.left_hand is None:
            lh = (-15 - walk * 3.5, 7 + abs(walk) * 1.0)
        else:
            lh = pose.left_hand
        if pose.right_hand is None:
            rh = (15 + walk * 3.5, 8 + abs(walk) * 1.0)
        else:
            rh = pose.right_hand

        left_foot = add(pelvis, self.pt(lf[0], lf[1]))
        right_foot = add(pelvis, self.pt(rf[0], rf[1]))
        left_hand = add(chest, self.pt(lh[0], lh[1]))
        right_hand = add(chest, self.pt(rh[0], rh[1]))

        def knee(
            a: tuple[float, float], b: tuple[float, float], side: float, bias: float = 1.0
        ) -> tuple[float, float]:
            mid = midpoint(a, b)
            d = sub(b, a)
            n = normalize(perp(d))
            return add(mid, mul(n, self.S(5.0 * side * bias)))

        def elbow(
            a: tuple[float, float], b: tuple[float, float], side: float, bias: float = 1.0
        ) -> tuple[float, float]:
            mid = midpoint(a, b)
            d = sub(b, a)
            n = normalize(perp(d))
            return add(mid, mul(n, self.S(5.0 * side * bias)))

        left_knee = knee(left_hip, left_foot, -0.8, 1.0 - 0.4 * pose.collapse)
        right_knee = knee(right_hip, right_foot, 0.8, 1.0 - 0.4 * pose.collapse)
        left_elbow = elbow(left_shoulder, left_hand, -0.8 * facing, 1.0)
        right_elbow = elbow(right_shoulder, right_hand, 0.8 * facing, 1.0)

        if pose.collapse > 0.25:
            left_elbow = add(left_elbow, self.pt(-2 * pose.collapse, 2 * pose.collapse))
            right_elbow = add(right_elbow, self.pt(2 * pose.collapse, 3 * pose.collapse))

        self._draw_leg(
            draw,
            left_hip if far_side == "left" else right_hip,
            left_knee if far_side == "left" else right_knee,
            left_foot if far_side == "left" else right_foot,
            far=True,
        )
        self._draw_leg(
            draw,
            right_hip if near_side == "right" else left_hip,
            right_knee if near_side == "right" else left_knee,
            right_foot if near_side == "right" else left_foot,
            far=False,
        )
        self._draw_torso(draw, pelvis, chest, neck, pose, facing, yaw)
        self._draw_arm(
            draw,
            left_shoulder if far_side == "left" else right_shoulder,
            left_elbow if far_side == "left" else right_elbow,
            left_hand if far_side == "left" else right_hand,
            far=True,
        )
        self._draw_head(draw, head, pose, facing, yaw)
        self._draw_arm(
            draw,
            right_shoulder if near_side == "right" else left_shoulder,
            right_elbow if near_side == "right" else left_elbow,
            right_hand if near_side == "right" else left_hand,
            far=False,
        )

        if pose.left_item:
            self._draw_item(draw, left_hand, pose.left_item, facing, pose)
        if pose.right_item:
            self._draw_item(draw, right_hand, pose.right_item, facing, pose)
        return img.resize((self.frame_w, self.frame_h), Image.Resampling.LANCZOS)

    def _draw_leg(self, draw: ImageDraw.ImageDraw, hip, knee, foot, far: bool) -> None:
        trouser = COAT_DARK if far else TROUSER
        stroke_polyline(draw, [hip, knee, foot], trouser, self.S(4.6 if far else 5.6))
        toe = add(foot, self.pt(4.8, 0.6))
        heel = add(foot, self.pt(-2.2, 0.8))
        upper = add(foot, self.pt(0.0, -2.6))
        polygon(
            draw,
            [upper, toe, add(toe, self.pt(0.4, 1.4)), add(heel, self.pt(0.0, 1.8)), heel],
            BOOT,
            OUTLINE,
            max(1, self.aa // 2),
        )

    def _draw_arm(self, draw: ImageDraw.ImageDraw, shoulder, elbow, hand, far: bool) -> None:
        sleeve = (58, 64, 90, 235) if far else COAT
        stroke_polyline(draw, [shoulder, elbow, hand], sleeve, self.S(4.2 if far else 5.0))
        circle(draw, hand, self.S(2.2), SKIN, OUTLINE, max(1, self.aa // 2))

    def _draw_torso(
        self, draw: ImageDraw.ImageDraw, pelvis, chest, neck, pose: Pose, facing: int, yaw: float
    ) -> None:
        cx, cy = chest
        px, py = pelvis
        coat_swing = pose.coat_swing
        shoulder_half = self.S(12.5 - 4.0 * yaw)
        waist_half = self.S(9.5 - 2.5 * yaw)
        hem_half = self.S(13.5 + abs(coat_swing) * 2.0)
        hem_y = py + self.S(16.5 - pose.collapse * 3.0)
        tail_split = self.S(4.0 + abs(coat_swing) * 1.0)

        coat_pts = [
            (cx - shoulder_half, cy - self.S(3.0)),
            (cx + shoulder_half, cy - self.S(3.0)),
            (cx + waist_half, py + self.S(3.0)),
            (cx + hem_half, hem_y),
            (px + tail_split, hem_y - self.S(1.5)),
            (px, py + self.S(9.0)),
            (px - tail_split, hem_y - self.S(1.5)),
            (cx - hem_half, hem_y),
            (cx - waist_half, py + self.S(3.0)),
        ]
        polygon(draw, coat_pts, COAT, OUTLINE, max(1, self.aa // 2))

        left_lapel = [
            (cx - self.S(6.5), cy - self.S(1.5)),
            (cx - self.S(1.0), cy + self.S(7.0)),
            (cx - self.S(4.0), py + self.S(2.0)),
        ]
        right_lapel = [
            (cx + self.S(6.5), cy - self.S(1.5)),
            (cx + self.S(1.0), cy + self.S(7.0)),
            (cx + self.S(4.0), py + self.S(2.0)),
        ]
        polygon(draw, left_lapel, COAT_DARK, OUTLINE)
        polygon(draw, right_lapel, COAT_DARK, OUTLINE)
        vest_pts = [
            (cx - self.S(3.8), cy - self.S(2.0)),
            (cx + self.S(3.8), cy - self.S(2.0)),
            (cx + self.S(4.2), py + self.S(4.5)),
            (cx, py + self.S(7.5)),
            (cx - self.S(4.2), py + self.S(4.5)),
        ]
        polygon(draw, vest_pts, VEST, OUTLINE)
        for i in range(3):
            circle(draw, (cx, cy + self.S(2.0 + i * 4.0)), self.S(0.8), SHIRT)

        shirt_pts = [
            (cx - self.S(3.0), cy - self.S(4.2)),
            (cx + self.S(3.0), cy - self.S(4.2)),
            (cx + self.S(1.4), cy + self.S(1.2)),
            (cx - self.S(1.4), cy + self.S(1.2)),
        ]
        polygon(draw, shirt_pts, SHIRT, OUTLINE)
        cravat_knot = (cx, cy - self.S(1.2))
        polygon(
            draw,
            [
                add(cravat_knot, self.pt(-1.8, -1.2)),
                add(cravat_knot, self.pt(1.8, -1.2)),
                add(cravat_knot, self.pt(2.8, 1.4)),
                add(cravat_knot, self.pt(0.0, 3.6)),
                add(cravat_knot, self.pt(-2.8, 1.4)),
            ],
            CRAVAT,
            OUTLINE,
        )
        polygon(
            draw,
            [
                add(cravat_knot, self.pt(-0.8, 2.8)),
                add(cravat_knot, self.pt(0.3, 8.0)),
                add(cravat_knot, self.pt(-2.0, 8.3)),
            ],
            CRAVAT,
            OUTLINE,
        )
        polygon(
            draw,
            [
                add(cravat_knot, self.pt(0.8, 2.8)),
                add(cravat_knot, self.pt(2.0, 7.6)),
                add(cravat_knot, self.pt(0.0, 8.2)),
            ],
            CRAVAT,
            OUTLINE,
        )

    def _draw_head(self, draw: ImageDraw.ImageDraw, head, pose: Pose, facing: int, yaw: float) -> None:
        cx, cy = head
        side = facing if yaw >= 0.15 else 0
        face_w = self.S(10.0 - 2.3 * yaw)
        face_h = self.S(12.5 - 0.8 * pose.collapse)

        hair_oval_center = (cx - self.S(1.0 * side), cy - self.S(4.8))
        ellipse(draw, hair_oval_center, self.S(11.0 - 1.3 * yaw), self.S(8.4), HAIR)

        polygon(
            draw,
            [
                self.pt(cx / self.aa - 2.2, cy / self.aa + 10.0),
                self.pt(cx / self.aa + 2.2, cy / self.aa + 10.0),
                self.pt(cx / self.aa + 2.6, cy / self.aa + 15.0),
                self.pt(cx / self.aa - 2.6, cy / self.aa + 15.0),
            ],
            SKIN,
            OUTLINE,
        )

        if yaw < 0.18:
            face_pts = [
                (cx - face_w * 0.95, cy - face_h * 0.75),
                (cx + face_w * 0.95, cy - face_h * 0.75),
                (cx + face_w * 1.08, cy + face_h * 0.10),
                (cx + face_w * 0.55, cy + face_h * 0.78),
                (cx, cy + face_h * 1.05),
                (cx - face_w * 0.55, cy + face_h * 0.78),
                (cx - face_w * 1.08, cy + face_h * 0.10),
            ]
            polygon(draw, face_pts, SKIN, OUTLINE)
            fringe = [
                (cx - self.S(8.5), cy - self.S(8.8)),
                (cx - self.S(5.8), cy - self.S(12.6 + pose.hair_bounce)),
                (cx - self.S(1.5), cy - self.S(11.0)),
                (cx + self.S(1.2), cy - self.S(13.8 + pose.hair_bounce * 0.6)),
                (cx + self.S(5.8), cy - self.S(10.9)),
                (cx + self.S(8.8), cy - self.S(7.8)),
                (cx + self.S(7.0), cy - self.S(4.6)),
                (cx - self.S(7.2), cy - self.S(4.9)),
            ]
            polygon(draw, fringe, HAIR, OUTLINE)
            polygon(
                draw,
                [
                    (cx - self.S(10.2), cy - self.S(5.3)),
                    (cx - self.S(6.8), cy + self.S(2.0)),
                    (cx - self.S(8.4), cy + self.S(4.8)),
                    (cx - self.S(11.2), cy - self.S(1.0)),
                ],
                HAIR,
                OUTLINE,
            )
            polygon(
                draw,
                [
                    (cx + self.S(10.0), cy - self.S(4.6)),
                    (cx + self.S(6.4), cy + self.S(1.6)),
                    (cx + self.S(7.6), cy + self.S(4.6)),
                    (cx + self.S(10.8), cy - self.S(0.4)),
                ],
                HAIR,
                OUTLINE,
            )
            self._front_face_features(draw, (cx, cy), pose)
        elif yaw < 0.75:
            fx = cx + self.S(2.2 * facing)
            face_pts = [
                (cx - self.S(8.8 * facing), cy - self.S(8.6)),
                (cx + self.S(6.2 * facing), cy - self.S(10.0)),
                (cx + self.S(10.6 * facing), cy - self.S(4.4)),
                (cx + self.S(11.0 * facing), cy + self.S(1.4)),
                (cx + self.S(6.2 * facing), cy + self.S(8.8)),
                (cx - self.S(1.0 * facing), cy + self.S(12.3)),
                (cx - self.S(8.6 * facing), cy + self.S(6.8)),
                (cx - self.S(10.0 * facing), cy - self.S(0.8)),
            ]
            polygon(draw, face_pts, SKIN, OUTLINE)
            fringe = [
                (cx - self.S(8.2 * facing), cy - self.S(7.8)),
                (cx - self.S(2.2 * facing), cy - self.S(12.8 + pose.hair_bounce)),
                (cx + self.S(3.0 * facing), cy - self.S(11.4)),
                (cx + self.S(8.2 * facing), cy - self.S(7.4)),
                (cx + self.S(6.5 * facing), cy - self.S(3.8)),
                (cx - self.S(7.2 * facing), cy - self.S(4.5)),
            ]
            polygon(draw, fringe, HAIR, OUTLINE)
            polygon(
                draw,
                [
                    (cx - self.S(9.8 * facing), cy - self.S(2.5)),
                    (cx - self.S(6.0 * facing), cy + self.S(5.8)),
                    (cx - self.S(9.0 * facing), cy + self.S(3.8)),
                ],
                HAIR,
                OUTLINE,
            )
            self._three_quarter_features(draw, (fx, cy), pose, facing)
        else:
            face_pts = [
                (cx - self.S(7.8 * facing), cy - self.S(8.8)),
                (cx + self.S(4.0 * facing), cy - self.S(10.8)),
                (cx + self.S(8.6 * facing), cy - self.S(7.2)),
                (cx + self.S(10.8 * facing), cy - self.S(1.8)),
                (cx + self.S(9.4 * facing), cy + self.S(0.8)),
                (cx + self.S(11.0 * facing), cy + self.S(3.0)),
                (cx + self.S(8.0 * facing), cy + self.S(7.2)),
                (cx + self.S(5.4 * facing), cy + self.S(10.8)),
                (cx - self.S(1.0 * facing), cy + self.S(12.2)),
                (cx - self.S(7.6 * facing), cy + self.S(6.2)),
                (cx - self.S(8.8 * facing), cy - self.S(0.8)),
            ]
            polygon(draw, face_pts, SKIN, OUTLINE)
            hair_pts = [
                (cx - self.S(7.8 * facing), cy - self.S(8.8)),
                (cx - self.S(2.6 * facing), cy - self.S(13.2 + pose.hair_bounce)),
                (cx + self.S(5.2 * facing), cy - self.S(12.2)),
                (cx + self.S(8.8 * facing), cy - self.S(8.0)),
                (cx + self.S(6.8 * facing), cy - self.S(3.0)),
                (cx - self.S(4.5 * facing), cy - self.S(3.8)),
                (cx - self.S(8.2 * facing), cy - self.S(1.6)),
            ]
            polygon(draw, hair_pts, HAIR, OUTLINE)
            self._side_features(draw, (cx, cy), pose, facing)

    def _front_face_features(self, draw: ImageDraw.ImageDraw, c: tuple[float, float], pose: Pose) -> None:
        cx, cy = c
        ellipse(draw, (cx - self.S(11.2), cy - self.S(0.8)), self.S(1.3), self.S(2.2), SKIN, OUTLINE)
        ellipse(draw, (cx + self.S(11.2), cy - self.S(0.8)), self.S(1.3), self.S(2.2), SKIN, OUTLINE)
        line(
            draw,
            [
                self.pt(cx / self.aa - 5.4, cy / self.aa - 5.0),
                self.pt(cx / self.aa - 1.6, cy / self.aa - 5.6),
            ],
            OUTLINE,
            max(1, self.aa // 2),
        )
        line(
            draw,
            [
                self.pt(cx / self.aa + 1.6, cy / self.aa - 5.6),
                self.pt(cx / self.aa + 5.6, cy / self.aa - 5.0),
            ],
            OUTLINE,
            max(1, self.aa // 2),
        )
        if pose.blink:
            line(
                draw,
                [
                    self.pt(cx / self.aa - 4.8, cy / self.aa - 1.5),
                    self.pt(cx / self.aa - 1.8, cy / self.aa - 1.0),
                ],
                OUTLINE,
                max(1, self.aa // 2),
            )
            line(
                draw,
                [
                    self.pt(cx / self.aa + 1.8, cy / self.aa - 1.0),
                    self.pt(cx / self.aa + 4.8, cy / self.aa - 1.5),
                ],
                OUTLINE,
                max(1, self.aa // 2),
            )
        else:
            ellipse(
                draw,
                self.pt(cx / self.aa - 3.4, cy / self.aa - 1.0),
                self.S(1.15),
                self.S(1.45),
                SHIRT,
                OUTLINE,
            )
            ellipse(
                draw,
                self.pt(cx / self.aa + 3.4, cy / self.aa - 1.0),
                self.S(1.15),
                self.S(1.45),
                SHIRT,
                OUTLINE,
            )
            circle(draw, self.pt(cx / self.aa - 3.2, cy / self.aa - 0.9), self.S(0.48), OUTLINE)
            circle(draw, self.pt(cx / self.aa + 3.2, cy / self.aa - 0.9), self.S(0.48), OUTLINE)
        line(
            draw,
            [
                self.pt(cx / self.aa + 0.2, cy / self.aa - 1.4),
                self.pt(cx / self.aa - 0.5, cy / self.aa + 2.4),
                self.pt(cx / self.aa + 0.8, cy / self.aa + 3.6),
            ],
            SKIN_SHADE,
            max(1, self.aa // 2),
        )
        mouth_y = cy / self.aa + 7.0
        mouth_curve = pose.mouth * 1.6
        line(
            draw,
            qcurve(
                self.pt(cx / self.aa - 3.8, mouth_y),
                self.pt(cx / self.aa, mouth_y + mouth_curve),
                self.pt(cx / self.aa + 3.8, mouth_y),
            ),
            OUTLINE,
            max(1, self.aa // 2),
        )
        line(
            draw,
            [
                self.pt(cx / self.aa - 5.5, cy / self.aa + 2.2),
                self.pt(cx / self.aa - 6.4, cy / self.aa + 6.0),
            ],
            SKIN_SHADE,
            max(1, self.aa // 2),
        )
        line(
            draw,
            [
                self.pt(cx / self.aa + 5.5, cy / self.aa + 2.2),
                self.pt(cx / self.aa + 6.4, cy / self.aa + 6.0),
            ],
            SKIN_SHADE,
            max(1, self.aa // 2),
        )

    def _three_quarter_features(
        self, draw: ImageDraw.ImageDraw, c: tuple[float, float], pose: Pose, facing: int
    ) -> None:
        cx, cy = c
        ellipse(
            draw,
            self.pt(cx / self.aa - 8.8 * facing, cy / self.aa - 0.8),
            self.S(1.2),
            self.S(2.0),
            SKIN,
            OUTLINE,
        )
        line(
            draw,
            [
                self.pt(cx / self.aa - 4.8 * facing, cy / self.aa - 5.0),
                self.pt(cx / self.aa - 1.4 * facing, cy / self.aa - 5.2),
            ],
            OUTLINE,
            max(1, self.aa // 2),
        )
        line(
            draw,
            [
                self.pt(cx / self.aa + 1.0 * facing, cy / self.aa - 4.8),
                self.pt(cx / self.aa + 4.6 * facing, cy / self.aa - 5.3),
            ],
            OUTLINE,
            max(1, self.aa // 2),
        )
        if pose.blink:
            line(
                draw,
                [
                    self.pt(cx / self.aa - 4.2 * facing, cy / self.aa - 1.0),
                    self.pt(cx / self.aa - 1.8 * facing, cy / self.aa - 0.6),
                ],
                OUTLINE,
                max(1, self.aa // 2),
            )
            line(
                draw,
                [
                    self.pt(cx / self.aa + 1.0 * facing, cy / self.aa - 0.8),
                    self.pt(cx / self.aa + 3.4 * facing, cy / self.aa - 0.8),
                ],
                OUTLINE,
                max(1, self.aa // 2),
            )
        else:
            ellipse(
                draw,
                self.pt(cx / self.aa - 3.2 * facing, cy / self.aa - 0.9),
                self.S(1.05),
                self.S(1.35),
                SHIRT,
                OUTLINE,
            )
            circle(draw, self.pt(cx / self.aa - 3.0 * facing, cy / self.aa - 0.9), self.S(0.44), OUTLINE)
            ellipse(
                draw,
                self.pt(cx / self.aa + 2.2 * facing, cy / self.aa - 0.9),
                self.S(0.85),
                self.S(1.1),
                SHIRT,
                OUTLINE,
            )
            circle(draw, self.pt(cx / self.aa + 2.1 * facing, cy / self.aa - 0.9), self.S(0.34), OUTLINE)
        line(
            draw,
            [
                self.pt(cx / self.aa - 0.8 * facing, cy / self.aa - 1.2),
                self.pt(cx / self.aa + 1.8 * facing, cy / self.aa + 2.7),
                self.pt(cx / self.aa + 3.4 * facing, cy / self.aa + 3.8),
            ],
            SKIN_SHADE,
            max(1, self.aa // 2),
        )
        mouth_y = cy / self.aa + 6.8
        line(
            draw,
            qcurve(
                self.pt(cx / self.aa - 2.8 * facing, mouth_y),
                self.pt(cx / self.aa + 0.3 * facing, mouth_y + pose.mouth * 1.2),
                self.pt(cx / self.aa + 4.2 * facing, mouth_y - 0.5),
            ),
            OUTLINE,
            max(1, self.aa // 2),
        )

    def _side_features(
        self, draw: ImageDraw.ImageDraw, c: tuple[float, float], pose: Pose, facing: int
    ) -> None:
        cx, cy = c
        ellipse(
            draw,
            self.pt(cx / self.aa - 8.0 * facing, cy / self.aa - 1.2),
            self.S(1.1),
            self.S(1.9),
            SKIN,
            OUTLINE,
        )
        line(
            draw,
            [
                self.pt(cx / self.aa - 1.0 * facing, cy / self.aa - 5.0),
                self.pt(cx / self.aa + 3.8 * facing, cy / self.aa - 5.2),
            ],
            OUTLINE,
            max(1, self.aa // 2),
        )
        if pose.blink:
            line(
                draw,
                [
                    self.pt(cx / self.aa + 0.5 * facing, cy / self.aa - 0.8),
                    self.pt(cx / self.aa + 3.4 * facing, cy / self.aa - 0.8),
                ],
                OUTLINE,
                max(1, self.aa // 2),
            )
        else:
            ellipse(
                draw,
                self.pt(cx / self.aa + 2.0 * facing, cy / self.aa - 1.0),
                self.S(0.95),
                self.S(1.25),
                SHIRT,
                OUTLINE,
            )
            circle(draw, self.pt(cx / self.aa + 2.0 * facing, cy / self.aa - 0.95), self.S(0.38), OUTLINE)
        line(
            draw,
            [
                self.pt(cx / self.aa + 2.8 * facing, cy / self.aa - 1.0),
                self.pt(cx / self.aa + 5.3 * facing, cy / self.aa + 1.1),
                self.pt(cx / self.aa + 3.6 * facing, cy / self.aa + 2.2),
            ],
            SKIN_SHADE,
            max(1, self.aa // 2),
        )
        line(
            draw,
            qcurve(
                self.pt(cx / self.aa + 1.8 * facing, cy / self.aa + 6.5),
                self.pt(cx / self.aa + 3.6 * facing, cy / self.aa + 7.1 + pose.mouth * 1.1),
                self.pt(cx / self.aa + 5.3 * facing, cy / self.aa + 6.6),
            ),
            OUTLINE,
            max(1, self.aa // 2),
        )

    def _draw_item(
        self, draw: ImageDraw.ImageDraw, hand: tuple[float, float], item: str, facing: int, pose: Pose
    ) -> None:
        if item == "page":
            self._draw_page(draw, hand, angle=0.12 * facing - pose.lean * 0.2)
        elif item == "book":
            self._draw_book(draw, hand, angle=0.15 * facing)

    def _draw_page(self, draw: ImageDraw.ImageDraw, hand: tuple[float, float], angle: float = 0.0) -> None:
        hw = self.S(4.7)
        hh = self.S(6.2)
        pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        rot = [add(hand, rotate(p, angle)) for p in pts]
        polygon(draw, rot, PAPER, OUTLINE)
        polygon(
            draw, [rot[1], midpoint(rot[1], rot[2]), midpoint(rot[1], rot[0])], (220, 211, 186, 255), OUTLINE
        )
        for dy in (-2.6, -0.5, 1.7):
            a = add(hand, rotate((-hw * 0.65, self.S(dy)), angle))
            b = add(hand, rotate((hw * 0.45, self.S(dy + 0.2)), angle))
            line(draw, [a, b], PAPER_LINE, max(1, self.aa // 2))

    def _draw_book(self, draw: ImageDraw.ImageDraw, hand: tuple[float, float], angle: float = 0.0) -> None:
        hw = self.S(5.0)
        hh = self.S(6.0)
        pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        rot = [add(hand, rotate(p, angle)) for p in pts]
        polygon(draw, rot, RED, OUTLINE)
        line(
            draw,
            [midpoint(rot[0], rot[3]), midpoint(rot[1], rot[2])],
            (220, 210, 190, 255),
            max(1, self.aa // 2),
        )


POSES = (
    Pose(
        "read",
        facing=1,
        yaw=0.25,
        left_hand=(-5, 6),
        right_hand=(7, 7),
        left_item="page",
        right_item="page",
        mouth=-0.12,
    ),
    Pose(
        "point_page", facing=1, yaw=0.25, left_hand=(-6, 8), right_hand=(15, 4), left_item="page", mouth=0.15
    ),
    Pose(
        "wave_page",
        facing=1,
        yaw=0.45,
        left_hand=(-1, -1),
        left_item="page",
        right_hand=(15, 10),
        coat_swing=0.3,
        mouth=0.22,
        hair_bounce=0.35,
    ),
    Pose(
        "clutch_notes",
        facing=1,
        yaw=0.0,
        left_hand=(-5, 12),
        right_hand=(6, 9),
        left_item="page",
        right_item="page",
        mouth=-0.2,
    ),
    Pose("lecture", facing=-1, yaw=0.32, left_hand=(-15, 4), right_hand=(7, 8), right_item="page", mouth=0.3),
    Pose(
        "argument",
        facing=-1,
        yaw=0.55,
        left_hand=(-16, 2),
        right_hand=(3, 9),
        right_item="book",
        mouth=0.05,
        head_tilt=-0.08,
    ),
    Pose(
        "thinking", facing=1, yaw=0.18, left_hand=(-6, 10), right_hand=(5, 2), left_item="page", mouth=-0.18
    ),
    Pose(
        "brandish",
        facing=1,
        yaw=0.45,
        left_hand=(-10, 13),
        right_hand=(13, -1),
        right_item="page",
        coat_swing=0.5,
        mouth=0.4,
    ),
)


def theorem(i, n):
    return GalwahRenderer().render_pose(POSES[i])
