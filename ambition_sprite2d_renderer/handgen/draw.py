"""Drawing a posed hand: the 2D parts painted at the 3D model's joints.

The look that reads as ONE hand, not stitched pieces:

- each digit is one piece of flesh (no line between its own phalanges),
  the palm and the thumb's web one more;
- the INK is a single outline round the whole silhouette;
- where one part passes over another, a soft pale SEAM, never ink;
- joints show only as faint creases (palm side) or wrinkles (back);
- which face of each phalanx shows (pads and creases, or the back and its
  nail) comes from the model, so a curl toward us shows nails, a fist from
  the back tucks its fingers behind a raised knuckle row.

``HandStyle`` holds the colours and the optional extras (glowing bones,
glowing fingertips, tendons, palm lines). ``draw_hand`` returns the layer
(with its ink) at the supersample plus the projected landmarks, for a
caller to composite and to hang things on (a ring, a cuff, a held item).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..core.draw import blending_draw
from .model import FINGER_NAMES, Camera, Digit, HandPose, HandSpec, Point, digits, face_depth, forearm, knuckle_edge, landmarks, local, palm_face, thumb_web

RGBA = Tuple[int, int, int, int]


@dataclass(frozen=True)
class HandStyle:
    flesh: RGBA = (236, 196, 168, 255)
    #: The heel's shade and the light pass's dark side.
    shade: RGBA = (196, 146, 124, 255)
    #: The soft line where one part passes over another, and its width
    #: (frame px at scale 1; wider and darker for a style that inks every
    #: part, narrow and pale for one inked only round its silhouette).
    seam: RGBA = (176, 124, 104, 220)
    seam_width: float = 0.9
    ink: RGBA = (40, 24, 28, 255)
    #: Highlights: the pads, the knuckle bumps.
    highlight: RGBA = (255, 236, 222, 255)
    nail: Optional[RGBA] = (246, 214, 204, 255)
    nail_shine: RGBA = (255, 246, 240, 255)
    #: Glowing bones inside (a spectral hand), or None.
    bone: Optional[RGBA] = None
    #: A glow at each fingertip, or None.
    tip_glow: Optional[RGBA] = None
    #: A rim light along the upper edges, or None.
    rim: Optional[RGBA] = None
    tendons: bool = False
    #: Draw articulated plating, bearings and knuckle actuators instead of
    #: organic joint wrinkles. This is a surface treatment, not a new rig.
    mechanical: bool = False
    palm_lines: bool = True
    #: CLAWS out of the fingertips (a monster's), or None; their length in
    #: hand units (the thumb's is shorter), and the light along each.
    claw: Optional[RGBA] = None
    claw_length: float = 6.0
    claw_tip: RGBA = (214, 206, 186, 255)
    #: The ink's width (frame px).
    ink_width: float = 1.0
    #: Strength of the broad lighting pass; 0 suits flat cel-painted rigs.
    light_strength: float = 1.0


STYLES: Dict[str, HandStyle] = {
    "skin": HandStyle(),
    "spectral": HandStyle(
        flesh=(226, 238, 248, 215), shade=(150, 168, 210, 215), seam=(138, 156, 206, 220), ink=(24, 16, 44, 255), highlight=(250, 252, 255, 255),
        nail=(58, 24, 96, 255), nail_shine=(176, 120, 255, 255), bone=(150, 255, 230, 255), tip_glow=(110, 240, 220, 255), rim=(110, 240, 220, 255),
        tendons=True, mechanical=True,
    ),
    "glove": HandStyle(flesh=(248, 248, 252, 255), shade=(200, 204, 222, 255), seam=(170, 176, 200, 220), ink=(30, 30, 40, 255), highlight=(255, 255, 255, 255), nail=None, palm_lines=False),
}


@dataclass
class HandDrawing:
    """The drawn hand at ``ss`` x the frame, and its landmarks (frame px)."""

    image: Image.Image
    landmarks: Dict[str, Point]
    ss: int

    def frame(self) -> Image.Image:
        """The hand at frame size."""
        w, h = self.image.size
        return self.image.resize((w // self.ss, h // self.ss), Image.Resampling.LANCZOS)


def _a(c: RGBA, a: float) -> RGBA:
    return (c[0], c[1], c[2], int(max(0.0, min(1.0, a)) * c[3]))


class _Painter:
    """Drawing helpers in frame px on a supersampled layer."""

    def __init__(self, layer: Image.Image, ss: int):
        self.layer, self.ss = layer, ss

    def s(self, p: Point) -> Tuple[float, float]:
        return (p[0] * self.ss, p[1] * self.ss)

    def draw(self):
        return blending_draw(self.layer)

    def disk(self, d, p: Point, r: float, fill: RGBA) -> None:
        q = self.s(p)
        d.ellipse((q[0] - r * self.ss, q[1] - r * self.ss, q[0] + r * self.ss, q[1] + r * self.ss), fill=fill)

    def capsule(self, d, a: Point, b: Point, w: float, fill: RGBA) -> None:
        d.line([self.s(a), self.s(b)], fill=fill, width=max(1, int(w * self.ss)))
        for p in (a, b):
            self.disk(d, p, w / 2, fill)

    def taper(self, d, a: Point, b: Point, ra: float, rb: float, fill: RGBA) -> None:
        """A capsule whose radius runs from ``ra`` at ``a`` to ``rb`` at ``b``."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        if ln > 1e-3:
            px, py = -dy / ln, dx / ln
            quad = [(a[0] + px * ra, a[1] + py * ra), (b[0] + px * rb, b[1] + py * rb), (b[0] - px * rb, b[1] - py * rb), (a[0] - px * ra, a[1] - py * ra)]
            d.polygon([self.s(p) for p in quad], fill=fill)
        self.disk(d, a, ra, fill)
        self.disk(d, b, rb, fill)

    def glow(self, fn: Callable, blur: float) -> None:
        g = Image.new("RGBA", self.layer.size, (0, 0, 0, 0))
        fn(blending_draw(g))
        bbox = g.getbbox()
        if bbox is None:
            return
        # Individual bones occupy a tiny fraction of a sprite frame. Blur
        # only the painted region, with enough margin for the Gaussian tail;
        # the old full-frame blur was repeated for every phalanx.
        radius = blur * self.ss
        pad = max(2, math.ceil(4 * radius))
        x0 = max(0, bbox[0] - pad)
        y0 = max(0, bbox[1] - pad)
        x1 = min(self.layer.width, bbox[2] + pad)
        y1 = min(self.layer.height, bbox[3] + pad)
        # Premultiplied blur fades in the glow's colour, not black.
        piece = g.crop((x0, y0, x1, y1)).convert("RGBa")
        piece = piece.filter(ImageFilter.GaussianBlur(radius)).convert("RGBA")
        self.layer.alpha_composite(piece, (x0, y0))


@dataclass
class _DigitView:
    """A digit as the camera sees it: its projected joints, whether each
    phalanx's pad faces us, its widths, how much of it is left (tip_fade),
    and which phalanges are drawn so far."""

    digit: Digit
    pts: List[Point]
    pads: List[bool]
    widths: List[float]
    keep: float
    drawn: set = field(default_factory=set)
    palm_drawn: bool = False

    @classmethod
    def of(cls, cam: Camera, digit: Digit, tip_fade: float) -> "_DigitView":
        n = len(digit.joints) - 1
        return cls(digit, [cam.project(j) for j in digit.joints], [cam.faces_us(p) for p in digit.pads], [w * cam.scale for w in digit.widths], max(0.0, n * (1.0 - tip_fade)))

    def radius(self, j: int) -> float:
        """The digit's radius at joint ``j`` (shared by the phalanges either
        side, so one tapers into the next); the tip a little finer."""
        n = len(self.widths)
        return (self.widths[j] if j < n else self.widths[-1] * 0.88) / 2

    def segment(self, i: int) -> Tuple[Point, Point, float]:
        a, b = self.pts[i], self.pts[i + 1]
        frac = min(1.0, self.keep - i)
        return a, (a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac), frac


#: How far a phalanx's PAD swells out toward its palm side (of its width),
#: and the thumb's first piece (its ball, the thenar mound).
PAD_SWELL = 0.24
THUMB_BALL_SWELL = 0.5


def _pad_swell(cam: Camera, dv: _DigitView, i: int, a: Point, b: Point, ra: float, rb: float) -> Tuple[Point, Point, float, float]:
    """The PAD's swell: a fuller capsule along the middle of the phalanx,
    pushed toward its palm side. Seen face on it hides inside the finger;
    from the side it gives the finger its volume (and in a curled hand from
    the side, fills the space between the fingers and the palm)."""
    joint = dv.digit.joints[i]
    q0, q1 = cam.project(joint), cam.project(joint + dv.digit.pads[i])
    ball = dv.digit.name == "thumb" and i == 0
    k = (THUMB_BALL_SWELL if ball else PAD_SWELL) * dv.widths[i] / cam.scale
    off = ((q1[0] - q0[0]) * k, (q1[1] - q0[1]) * k)
    t0, t1, shrink = (0.1, 0.9, 1.05) if ball else (0.08, 0.92, 0.9)
    lerp = lambda t: (a[0] + (b[0] - a[0]) * t + off[0], a[1] + (b[1] - a[1]) * t + off[1])  # noqa: E731
    return lerp(t0), lerp(t1), (ra + (rb - ra) * t0) * shrink, (ra + (rb - ra) * t1) * shrink


def _draw_phalanx(pt: _Painter, cam: Camera, dv: _DigitView, i: int, style: HandStyle, glow: float, fade: float) -> None:
    """One PHALANX, in its turn by depth: its seam and flesh, then where it
    meets a neighbour already drawn the flesh is patched over the seam (a
    digit is one piece, no line between its own phalanges) and the joint's
    crease or wrinkles go on; then its face's details (pad or nail), its
    bone if the style glows, the fingertip's glow."""
    a, b, frac = dv.segment(i)
    w = dv.widths[i]
    ra, rb = dv.radius(i), dv.radius(i + 1) if frac >= 1.0 else dv.radius(i) + (dv.radius(i + 1) - dv.radius(i)) * frac
    seam = style.seam_width / 2 * cam.scale
    swell = _pad_swell(cam, dv, i, a, b, ra, rb)
    d = pt.draw()
    for colour, grow in ((_a(style.seam, fade), seam), (_a(style.flesh, fade), 0.0)):
        pt.taper(d, a, b, ra + grow, rb + grow, colour)
        pt.taper(d, swell[0], swell[1], swell[2] + grow, swell[3] + grow, colour)
    # The palm is the first phalanx's neighbour at the knuckle.
    for j, joint, r in ((i - 1, a, ra), (i + 1, dv.pts[i + 1], rb)):
        if j in dv.drawn or (j == -1 and dv.palm_drawn):
            pt.disk(d, joint, r + seam, _a(style.flesh, fade))
    dv.drawn.add(i)
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    ux, uy = (dx / ln, dy / ln) if ln > 0.3 else (math.cos(math.radians(cam.palm_deg)), math.sin(math.radians(cam.palm_deg)))
    half = w * 0.42
    pad = dv.pads[i]
    if style.bone is not None:
        k = 0.35 if pad else 1.0
        pt.glow(lambda g: g.line([pt.s(a), pt.s(b)], fill=_a(style.bone, 0.55 * glow * fade * k), width=int(1.8 * cam.scale * pt.ss)), 0.8 * cam.scale)
        pt.draw().line([pt.s(a), pt.s(b)], fill=_a(style.bone, 0.8 * fade * k), width=max(1, int(0.6 * cam.scale * pt.ss)))
    d = pt.draw()
    if pad and ln > 2.0 * cam.scale:
        pt.disk(d, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), half * 0.55, _a(style.highlight, 0.18 * fade))
    n = len(dv.pts) - 1
    if i == n - 1 and frac >= 1.0 and not pad and style.nail is not None:
        # The NAIL, set INSIDE the rounded tip (never past it).
        q = (a[0] + dx * 0.62, a[1] + dy * 0.62)
        rl, rw = max(1.3 * cam.scale, ln * 0.26), w * 0.26
        nail = [(q[0] + ux * rl * math.cos(t) - uy * rw * math.sin(t), q[1] + uy * rl * math.cos(t) + ux * rw * math.sin(t)) for t in np.linspace(0, math.tau, 14)]
        d.polygon([pt.s(p) for p in nail], fill=_a(style.nail, 0.85 * fade))
        d.line([pt.s((q[0] - ux * rl * 0.4 - uy * rw * 0.4, q[1] - uy * rl * 0.4 + ux * rw * 0.4)), pt.s((q[0] + ux * rl * 0.3 - uy * rw * 0.4, q[1] + uy * rl * 0.3 + ux * rw * 0.4))],
               fill=_a(style.nail_shine, 0.9 * fade), width=max(1, int(0.5 * cam.scale * pt.ss)))
    if i == n - 1 and frac >= 1.0 and style.claw is not None:
        _draw_claw(pt, cam, dv, style, fade)
    # A joint's marks go on once both its phalanges are down.
    for j in (i, i + 1):
        if 0 < j < n and {j - 1, j} <= dv.drawn:
            _draw_joint(pt, cam, dv, j, style, fade)
    if i == n - 1 and dv.keep >= n and style.tip_glow is not None:
        tip = dv.pts[-1]
        r = 2.4 * cam.scale
        pt.glow(lambda g: g.ellipse((*pt.s((tip[0] - r, tip[1] - r)), *pt.s((tip[0] + r, tip[1] + r))), fill=_a(style.tip_glow, 0.8 * glow * fade)), 1.0 * cam.scale)
        pt.disk(pt.draw(), tip, dv.widths[-1] * 0.28, _a((200, 255, 245, 255), 0.85 * fade))


def _draw_claw(pt: _Painter, cam: Camera, dv: _DigitView, style: HandStyle, fade: float) -> None:
    """A CLAW out of the fingertip, along the last phalanx in 3D (so it
    foreshortens with it): a curved hook from the tip's flesh to a point,
    a light line along it."""
    j = dv.digit.joints
    d3 = j[-1] - j[-2]
    d3 = d3 / (np.linalg.norm(d3) or 1.0)
    length = style.claw_length * (0.6 if dv.digit.name == "thumb" else 1.0)
    r = dv.radius(len(dv.pts) - 1)
    tip = dv.pts[-1]
    point = cam.project(j[-1] + d3 * (length + r / cam.scale))
    dx, dy = point[0] - tip[0], point[1] - tip[1]
    ln = math.hypot(dx, dy)
    if ln < r * 0.6:
        return  # pointing at us or away: hidden in the tip
    ux, uy = dx / ln, dy / ln
    w = r * 0.62
    # Its curve bows toward the palm side, as a claw hooks.
    pad3 = dv.digit.pads[-1]
    bow = np.array(cam.project(j[-1] + pad3)) - np.array(cam.project(j[-1]))
    bow = bow / (np.linalg.norm(bow) or 1.0) * ln * 0.18
    base_a = (tip[0] - uy * w - ux * r * 0.2, tip[1] + ux * w - uy * r * 0.2)
    base_b = (tip[0] + uy * w - ux * r * 0.2, tip[1] - ux * w - uy * r * 0.2)
    mid = (tip[0] + dx * 0.55 + bow[0], tip[1] + dy * 0.55 + bow[1])
    poly = [base_a, (mid[0] - uy * w * 0.55, mid[1] + ux * w * 0.55), point, (mid[0] + uy * w * 0.55, mid[1] - ux * w * 0.55), base_b]
    d = pt.draw()
    d.polygon([pt.s(p) for p in poly], fill=_a(style.claw, fade))
    d.line([pt.s(((base_a[0] + base_b[0]) / 2 + dx * 0.25, (base_a[1] + base_b[1]) / 2 + dy * 0.25)), pt.s((mid[0] * 0.5 + point[0] * 0.5, mid[1] * 0.5 + point[1] * 0.5))],
           fill=_a(style.claw_tip, fade), width=max(1, int(0.35 * cam.scale * pt.ss)))


def _draw_joint(pt: _Painter, cam: Camera, dv: _DigitView, j: int, style: HandStyle, fade: float) -> None:
    """A JOINT's marks: a faint crease across it (palm side) or wrinkles
    over it (back), on the face of the phalanx beyond it."""
    a, b = dv.pts[j], dv.pts[j + 1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    if ln < 0.3:
        return
    ux, uy = dx / ln, dy / ln
    w = dv.widths[j]
    half = w * 0.42
    lw = max(1, int(0.4 * cam.scale * pt.ss))
    d = pt.draw()
    if style.mechanical:
        # A hinge housing at the actual anatomical PIP / DIP joint. Its
        # transverse axle stays attached when the digit folds in depth.
        px, py = -uy, ux
        length = half * 0.88
        p0 = (a[0] - px * length, a[1] - py * length)
        p1 = (a[0] + px * length, a[1] + py * length)
        d.line([pt.s(p0), pt.s(p1)], fill=_a(style.seam, 0.83 * fade),
               width=max(1, int(1.1 * cam.scale * pt.ss)))
        d.line([pt.s(p0), pt.s(p1)], fill=_a(style.bone or style.highlight, 0.7 * fade),
               width=max(1, int(0.43 * cam.scale * pt.ss)))
        pt.disk(d, a, 0.68 * cam.scale, _a(style.nail or style.seam, 0.85 * fade))
        pt.disk(d, a, 0.29 * cam.scale, _a(style.highlight, 0.94 * fade))
        return
    if dv.pads[j]:
        r = w * 0.3
        for s0, s1 in ((-half, -r), (r, half)):
            d.line([pt.s((a[0] - uy * s0, a[1] + ux * s0)), pt.s((a[0] - uy * s1, a[1] + ux * s1))], fill=_a(style.seam, 0.45 * fade), width=lw)
    else:
        for off in (-0.9 * cam.scale, 0.9 * cam.scale):
            c = (a[0] + ux * off, a[1] + uy * off)
            d.line([pt.s((c[0] - uy * half * 0.5, c[1] + ux * half * 0.5)), pt.s((c[0] + uy * half * 0.5, c[1] - ux * half * 0.5))], fill=_a(style.seam, 0.35 * fade), width=lw)


def _draw_palm(pt: _Painter, spec: HandSpec, pose: HandPose, cam: Camera, style: HandStyle, glow: float, fade: float) -> None:
    """The PALM and the thumb's web, one piece of flesh; shaded toward the
    heel; its pads and lines from the front, its tendons from the back."""
    front = cam.palm_faces_us()
    fn = face_depth(spec, cam)
    P = lambda u, v, n=fn: cam.project(local(spec, u, v, n))  # noqa: E731
    d = pt.draw()
    # The palm is a SLAB: its edge (the hull of both faces) in shade, then
    # the face we see over it, the thumb's web with it; all one flesh.
    near, far = palm_face(spec, front), palm_face(spec, not front)
    hull = _hull([cam.project(p) for p in near + far])
    d.polygon([pt.s(p) for p in hull], fill=_a(style.flesh, fade))
    d.polygon([pt.s(p) for p in hull], fill=_a(style.shade, 0.45 * fade))
    d.polygon([pt.s(cam.project(p)) for p in thumb_web(spec, pose)], fill=_a(style.flesh, fade))
    d.polygon([pt.s(cam.project(p)) for p in near], fill=_a(style.flesh, fade))
    # Its details (shade, pads, lines, tendons, bones) stay ON the face we
    # see and the web: drawn apart, then clipped to them.
    base, pt = pt, _Painter(Image.new("RGBA", pt.layer.size, (0, 0, 0, 0)), pt.ss)
    d = pt.draw()
    h, length = spec.palm_half_width, spec.palm_length
    # The heel's shade, fading up the palm in bands.
    for k in range(14):
        top = length * 0.42 * (1.0 - k / 14.0)
        d.polygon([pt.s(p) for p in (P(-3, -h - 3), P(top, -h - 3), P(top, h + 3), P(-3, h + 3))], fill=_a(style.shade, 0.045 * fade))
    knuckles = [P(length, f.across) for f in spec.fingers]
    lw = max(1, int(0.5 * cam.scale * pt.ss))
    if cam.palm_faces_us():
        # The PADS: the thumb's mound, the mound opposite, one under each knuckle.
        for along, off, rx, ry, a in ((0.35, -0.72, 7.5, 5.5, 0.55), (0.5, 0.67, 6.0, 4.5, 0.43)):
            q = P(length * along, h * off)
            rx, ry = rx * cam.scale, ry * cam.scale
            d.ellipse((*pt.s((q[0] - rx, q[1] - ry)), *pt.s((q[0] + rx, q[1] + ry))), fill=_a(style.highlight, a * fade))
        for f in spec.fingers:
            q = P(length - 3.2, f.across)
            rx, ry = 2.6 * cam.scale, 2.0 * cam.scale
            d.ellipse((*pt.s((q[0] - rx, q[1] - ry)), *pt.s((q[0] + rx, q[1] + ry))), fill=_a(style.highlight, 0.47 * fade))
        if style.palm_lines:
            # Its life line and heart line.
            for t0, t1, off in ((0.25, 0.75, -4.0), (0.45, 0.9, 3.5)):
                line = [P(length * t0, off), P(length * (t0 + t1) / 2, off + 2), P(length * t1, off * 0.5)]
                d.line([pt.s(p) for p in line], fill=_a(style.seam, 0.5 * fade), width=lw, joint="curve")
    else:
        # From the back its knuckle edge passes over the tucked fingers.
        d.line([pt.s(cam.project(p)) for p in knuckle_edge(spec, False)], fill=_a(style.seam, fade), width=max(1, int(style.seam_width * cam.scale * pt.ss)), joint="curve")
        if not style.tendons:
            # The backs of the metacarpals have physical volume even in a
            # natural skin treatment. Broad, faint ridges become more
            # apparent as the knuckles lift into a fist. They follow each
            # finger rather than forming straight, disconnected scratches.
            for f in spec.fingers:
                curl = max(0.0, min(1.0, pose.curl(f.name)))
                trace = [P(length * u, f.across * across)
                         for u, across in ((0.16, 0.27), (0.45, 0.52), (0.7, 0.76), (0.93, 1.0))]
                d.line([pt.s(p) for p in trace],
                       fill=_a(style.highlight, (0.10 + 0.12 * curl) * fade),
                       width=max(1, int((2.0 + 0.8 * curl) * cam.scale * pt.ss)), joint="curve")
                shade = [P(length * u, f.across * across + 0.83)
                         for u, across in ((0.27, 0.4), (0.55, 0.6), (0.88, 0.92))]
                d.line([pt.s(p) for p in shade],
                       fill=_a(style.shade, (0.07 + 0.15 * curl) * fade),
                       width=max(1, int(0.85 * cam.scale * pt.ss)), joint="curve")
        if style.tendons:
            # One TENDON along each metacarpal, wrist to its own knuckle.
            for f, k in zip(spec.fingers, knuckles):
                start = P(3, f.across * 0.45)
                d.line([pt.s(start), pt.s(k)], fill=_a(style.highlight, 0.67 * fade), width=max(1, int(1.4 * cam.scale * pt.ss)))
                d.line([pt.s(P(3, f.across * 0.45 + 0.8)), pt.s(P(length, f.across + 0.8))], fill=_a(style.seam, 0.65 * fade), width=lw)
    if style.bone is not None:
        k = 0.3 if cam.palm_faces_us() else 0.9
        for f, end in zip(spec.fingers, knuckles):
            start = P(length * 0.18, f.across * 0.4)
            pt.glow(lambda g, a=start, b=end: g.line([pt.s(a), pt.s(b)], fill=_a(style.bone, 0.5 * glow * fade * k), width=int(1.6 * cam.scale * pt.ss)), 0.8 * cam.scale)
            pt.draw().line([pt.s(start), pt.s(end)], fill=_a(style.bone, 0.75 * fade * k), width=max(1, int(0.6 * cam.scale * pt.ss)))
    mask = Image.new("L", base.layer.size, 0)
    md = ImageDraw.Draw(mask)
    for part in (near, thumb_web(spec, pose)):
        md.polygon([pt.s(cam.project(p)) for p in part], fill=255)
    detail = np.asarray(pt.layer, np.float32)
    detail[..., 3] *= np.asarray(mask, np.float32) / 255.0
    base.layer.alpha_composite(Image.fromarray(detail.astype(np.uint8), "RGBA"))


#: How much of the wrist stub, from its far end, fades away.
WRIST_FADE = 0.7


def _draw_forearm(pt: _Painter, spec: HandSpec, pose: HandPose, cam: Camera, style: HandStyle, fade: float) -> List[Point]:
    """The WRIST STUB: the hull of its two rings in flesh, shaded along its
    under side. Returns its outline (for the fade)."""
    near, far, near_c, far_c = forearm(spec, pose)
    hull = _hull([cam.project(p) for p in near + far])
    d = pt.draw()
    d.polygon([pt.s(p) for p in hull], fill=_a(style.flesh, fade))
    # Shade along its far side from the light, in soft bands.
    under = [p for p in near + far if cam.depth(p - (near_c if any(p is q for q in near) else far_c)) < 0]
    if len(under) >= 3:
        d.polygon([pt.s(p) for p in _hull([cam.project(p) for p in under])], fill=_a(style.shade, 0.25 * fade))
    return hull


def _fade_wrist(img: Image.Image, spec: HandSpec, pose: HandPose, cam: Camera, ss: int, outline: List[Point]) -> Image.Image:
    """The stub dissolves toward its far end (no hard cut): inside its
    outline, alpha falls off along its axis past the heel."""
    _, _, near_c, far_c = forearm(spec, pose, 4)
    a, b = np.array(cam.project(near_c)) * ss, np.array(cam.project(far_c)) * ss
    ab = b - a
    # Work only in the stub's box (with room for its ink).
    pad = 2 * int(1.5 * cam.scale * ss) + 2
    xs_, ys_ = [p[0] * ss for p in outline], [p[1] * ss for p in outline]
    x0, y0 = max(0, int(min(xs_)) - pad), max(0, int(min(ys_)) - pad)
    x1, y1 = min(img.size[0], int(max(xs_)) + pad), min(img.size[1], int(max(ys_)) + pad)
    if x1 <= x0 or y1 <= y0:
        return img
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    t = ((xs - a[0]) * ab[0] + (ys - a[1]) * ab[1]) / max(1e-6, float(ab @ ab))
    keep = np.clip((1.0 - t) / WRIST_FADE, 0.0, 1.0)
    keep = keep * keep * (3 - 2 * keep)
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).polygon([(p[0] * ss - x0, p[1] * ss - y0) for p in outline], fill=255)
    inside = np.asarray(mask.filter(ImageFilter.MaxFilter(2 * int(1.5 * cam.scale * ss) + 1)), np.float32) / 255.0
    # Only where the stub is past the heel (t > 0).
    factor = 1.0 - inside * (t > 0) * (1.0 - keep)
    px = np.asarray(img, np.float32).copy()
    px[y0:y1, x0:x1, 3] *= factor
    return Image.fromarray(px.astype(np.uint8), "RGBA")


def _knuckle_centre(spec: HandSpec, cam: Camera, name: str, curl: float) -> Point:
    """A raised MCP cap at the distal edge, still attached to its finger."""
    f = spec.finger(name)
    n = -spec.palm_depth / 2 - spec.palm_arch * 0.65
    return cam.project(local(spec, spec.palm_length + 0.15 + curl * 0.22, f.across, n))


def _draw_knuckle(pt: _Painter, spec: HandSpec, pose: HandPose, cam: Camera, name: str, style: HandStyle, fade: float) -> None:
    """The rounded dorsal MCP HEAD, not a featureless circle. In a fist it
    projects beyond the palm edge; its crescent and highlight establish a
    distinct knuckle even when the curled phalanges are behind the palm.
    """
    f = spec.finger(name)
    curl = max(0.0, min(1.0, pose.curl(name)))
    q = _knuckle_centre(spec, cam, name, curl)
    # Local u/v axes projected into the image. They follow camera rotation,
    # so the caps and creases work in both palm directions and at any roll.
    origin = local(spec, spec.palm_length, f.across)
    uq = np.array(cam.project(origin + local(spec, 1, 0, 0)), float) - np.array(cam.project(origin), float)
    vq = np.array(cam.project(origin + local(spec, 0, 1, 0)), float) - np.array(cam.project(origin), float)
    uq /= np.linalg.norm(uq) or 1.0
    vq /= np.linalg.norm(vq) or 1.0
    q = np.array(q)
    ru = cam.scale * (1.75 + 1.25 * curl)
    rv = cam.scale * f.width * (0.38 + 0.08 * curl)

    def oval(center, along, across):
        return [tuple(center + uq * along * math.cos(t) + vq * across * math.sin(t))
                for t in np.linspace(0, math.tau, 25)]

    d = pt.draw()
    # A little shaded rim separates the projecting knuckle from the back
    # of the palm. The outer silhouette is still inked only once by _ink.
    if curl > 0.45:
        d.polygon([pt.s(p) for p in oval(q + uq * 0.3 * cam.scale, ru + 0.2 * cam.scale, rv + 0.05 * cam.scale)],
                  fill=_a(style.shade, (0.12 + 0.18 * curl) * fade))
    d.polygon([pt.s(p) for p in oval(q, ru, rv)], fill=_a(style.flesh, fade))
    light = q - uq * (0.75 * cam.scale) - vq * (0.35 * cam.scale)
    d.polygon([pt.s(p) for p in oval(light, ru * 0.42, rv * 0.49)],
              fill=_a(style.highlight, (0.06 + 0.15 * curl) * fade))
    if curl > 0.58:
        # A faint transverse skin fold BEHIND the MCP head, rather than a
        # dark arc across its distal half (which reads like a fingernail).
        crease = [tuple(q - uq * (ru * 0.62 + 0.12 * ru * (1 - t * t)) + vq * (t * rv * 0.53))
                  for t in np.linspace(-1, 1, 7)]
        d.line([pt.s(p) for p in crease], fill=_a(style.seam, 0.22 * curl * fade),
               width=max(1, int(0.45 * cam.scale * pt.ss)), joint="curve")
    if style.mechanical:
        # One exposed MCP actuator per finger. The plates are local to the
        # actual knuckle, not a single fan of painted stripes on the palm.
        # A fist hides the curled phalanges, but not their four hinges.
        span = cam.scale * (1.3 + 0.9 * curl)
        half = rv * 0.66
        centre = q - uq * (0.1 * cam.scale)
        plate = [tuple(centre + uq * iu * span + vq * iv * half)
                 for iu, iv in ((-1,-1), (0.6,-1), (1, -0.6), (1,0.6), (0.6,1), (-1,1))]
        d.polygon([pt.s(p) for p in plate], fill=_a(style.flesh, 0.94 * fade),
                  outline=_a(style.seam, (0.48 + 0.22 * curl) * fade),
                  width=max(1, int(0.48 * cam.scale * pt.ss)))
        # A longitudinal luminous trace connects to its extensor tendon.
        front = q + uq * (span * 0.55)
        rear = q - uq * (span * 0.7)
        d.line([pt.s(rear), pt.s(front)], fill=_a(style.bone or style.highlight, 0.74 * fade),
               width=max(1, int(0.8 * cam.scale * pt.ss)))
        bearing = centre + uq * (span * 0.55)
        pt.disk(d, tuple(bearing), 0.69 * cam.scale, _a(style.nail or style.seam, 0.8 * fade))
        pt.disk(d, tuple(bearing), 0.28 * cam.scale, _a(style.highlight, 0.9 * fade))


def _draw_knuckle_gaps(pt: _Painter, spec: HandSpec, pose: HandPose, cam: Camera, style: HandStyle, fade: float) -> None:
    """Small valleys *between* the four dorsal heads on a closing hand.
    They follow the actual finger spacing rather than drawing a generic
    fist scribble over the palm.
    """
    d = pt.draw()
    fs = spec.fingers
    for left, right in zip(fs, fs[1:]):
        curl = min(max(0.0, pose.curl(left.name)), max(0.0, pose.curl(right.name)))
        if curl < 0.3:
            continue
        across = (left.across + right.across) / 2
        n = -spec.palm_depth / 2 - spec.palm_arch * 0.5
        pts = [cam.project(local(spec, spec.palm_length + 0.75 - 4.8 * t, across + 0.35 * math.sin(t * math.pi), n))
               for t in np.linspace(0.0, 1.0, 9)]
        d.line([pt.s(p) for p in pts], fill=_a(style.seam, (0.18 + 0.48 * curl) * fade),
               width=max(1, int(0.85 * cam.scale * pt.ss)), joint="curve")
        # An adjacent glint emphasizes the ridge's volume.
        glint = [cam.project(local(spec, spec.palm_length - 0.3 - 2.1 * t, across - 0.85, n))
                 for t in (0.0, 0.5, 1.0)]
        d.line([pt.s(p) for p in glint], fill=_a(style.highlight, 0.16 * curl * fade),
               width=max(1, int(0.45 * cam.scale * pt.ss)))


def _hull(points: List[Point]) -> List[Point]:
    """The convex hull (monotone chain)."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _ink(hand: Image.Image, style: HandStyle, ss: int, scale: float, fade: float) -> Image.Image:
    """One outline round the whole silhouette (its flesh, not its glows),
    under the hand."""
    a = np.asarray(hand, np.float32)[..., 3] / 255.0
    body = np.clip((a - 0.45) / 0.25, 0.0, 1.0)
    grow = 2 * max(1, int(0.7 * style.ink_width * scale * ss)) + 1
    grown = np.asarray(Image.fromarray((body * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(grow)).filter(ImageFilter.GaussianBlur(0.3 * ss)), np.float32) / 255.0
    ring = np.clip(grown - body, 0.0, 1.0) * fade
    ink = np.zeros(a.shape + (4,), np.uint8)
    ink[..., :3] = style.ink[:3]
    ink[..., 3] = (ring * style.ink[3]).astype(np.uint8)
    out = Image.fromarray(ink, "RGBA")
    out.alpha_composite(hand)
    return out


def _light(img: Image.Image, cam: Camera, style: HandStyle, ss: int) -> Image.Image:
    """Lit from the upper left, darker toward the hand's lower side; a rim
    light along its upper edges if the style has one. Alpha is kept."""
    px = np.asarray(img, np.float32)
    h, w = px.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    span = 50.0 * cam.scale
    rel = (ys / ss - (cam.wrist[1] - 30.0 * cam.scale)) / span
    light = np.clip(1.12 - 0.42 * rel - 0.06 * (xs / ss - cam.wrist[0]) / (1.2 * span), 0.6, 1.15)
    if style.light_strength != 1.0:
        light = 1.0 + (light - 1.0) * style.light_strength
    rgb = px[..., :3] * light[..., None]
    if style.rim is not None:
        a = px[..., 3] / 255.0
        above = np.roll(a, max(1, int(1.4 * cam.scale * ss)), axis=0)
        rim = np.clip(a - above, 0, 1) * (a > 0.5)
        rim = np.asarray(Image.fromarray((rim * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6 * ss)), np.float32) / 255.0
        rgb = rgb + rim[..., None] * np.array(style.rim[:3], np.float32) * 0.7
    px[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(px.astype(np.uint8), "RGBA")


def paint_order(spec: HandSpec, pose: HandPose, cam: Camera, tip_fade: float = 0.0, held_at: Optional[Sequence[float]] = None) -> List[Tuple[str, int]]:
    """The DRAW ORDER the model gives, far to near, for any 2D look painted
    over it: ``(digit, phalanx)`` entries, ``("palm", -1)`` for the palm
    (with its web), and ``("held", -1)`` for a held thing at ``held_at``.

    Each phalanx is in FRONT of the palm or BEHIND it by which side of the
    palm's plane it lies on (seen from our side); each group is painted far
    to near by depth. So from the palm a curl folds over it, from the back
    it tucks behind it, and in between the two orders cross over smoothly."""
    side = 1.0 if cam.palm_faces_us() else -1.0
    front, behind = [], []
    for name, dg in digits(spec, pose).items():
        n = len(dg.joints) - 1
        keep = n * (1.0 - tip_fade)
        for i in range(n):
            if i >= keep:
                continue
            mid = (dg.joints[i] + dg.joints[i + 1]) / 2
            (front if mid[2] * side >= -0.25 * spec.palm_depth else behind).append((cam.depth(mid), name, i))
    if held_at is not None:
        h = np.asarray(held_at, float)
        (front if h[2] * side >= -0.25 * spec.palm_depth else behind).append((cam.depth(h), "held", -1))
    return [(name, i) for _d, name, i in sorted(behind)] + [("palm", -1)] + [(name, i) for _d, name, i in sorted(front)]


def draw_hand(spec: HandSpec, pose: HandPose, cam: Camera, canvas: Tuple[int, int], style: HandStyle = STYLES["skin"], ss: int = 4,
              glow: float = 0.7, fade: float = 1.0, tip_fade: float = 0.0, between: Optional[Callable[[Image.Image, Dict[str, Point], int], None]] = None,
              held_at: Optional[Sequence[float]] = None, wrist: str = "fade") -> HandDrawing:
    """The hand posed and seen, on a transparent ``canvas`` (frame px) at
    ``ss`` x. ``fade`` fades it all; ``tip_fade`` eats the digits from their
    tips (0..1); ``glow`` drives the spectral style's bones. ``between`` is
    called (layer, landmarks, ss) where something HELD would draw: over the
    palm, under the fingers that close on it (a die in a cupped hand). Give
    ``held_at`` (the held thing's centre, hand space) and it is painted in
    its turn by depth among the phalanges instead (a rod in a grip: from the
    back it goes behind the hand). ``wrist``: "fade" (a stub of forearm that
    dissolves), "cut" (the stub, ending square), "none" (the hand ends at
    its heel: for a caller that draws its own cuff or arm)."""
    layer = Image.new("RGBA", (canvas[0] * ss, canvas[1] * ss), (0, 0, 0, 0))
    pt = _Painter(layer, ss)
    marks = landmarks(spec, pose, cam)
    views = {name: _DigitView.of(cam, dg, tip_fade) for name, dg in digits(spec, pose).items()}
    # The DRAW ORDER is the model's (``paint_order``).
    back_of_hand = not cam.palm_faces_us()
    order = paint_order(spec, pose, cam, tip_fade, held_at if between else None)
    palm_at = order.index(("palm", -1))
    first_in_front = {name for name, i in order[palm_at:] if i == 0}
    stub = _draw_forearm(pt, spec, pose, cam, style, fade) if wrist != "none" else None
    for name, i in order:
        if name == "held":
            between(layer, marks, ss)
        elif name == "palm":
            _draw_palm(pt, spec, pose, cam, style, glow, fade)
            for f in FINGER_NAMES:
                views[f].palm_drawn = True
            if back_of_hand:
                # The knuckles of fingers folded behind ride the back of the hand.
                for f in FINGER_NAMES:
                    if f not in first_in_front:
                        _draw_knuckle(pt, spec, pose, cam, f, style, fade)
            if back_of_hand:
                _draw_knuckle_gaps(pt, spec, pose, cam, style, fade)
            if between and held_at is None:
                between(layer, marks, ss)
        else:
            _draw_phalanx(pt, cam, views[name], i, style, glow, fade)
            if back_of_hand and i == 0 and name in FINGER_NAMES:
                _draw_knuckle(pt, spec, pose, cam, name, style, fade)
    out = _light(_ink(layer, style, ss, cam.scale, fade), cam, style, ss)
    if stub is not None and wrist == "fade":
        out = _fade_wrist(out, spec, pose, cam, ss, stub)
    return HandDrawing(out, marks, ss)
