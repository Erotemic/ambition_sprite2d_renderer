"""The props of the Resonant Reach, the music quarter of the Art dimension.

They are drawn in the cel style of the dimension's cast
(`targets/characters/_art_cast_kit.py`), in the colours of the Reach: night
blue, brass, ivory and ebony, with cyan for sound.

- ``art_chime``: scenery (a `Prop`), and the look of each of the three
  chimes of the Reach (levers). A tall tube of brass that hangs from an
  ebony stand, with a striker that hangs on a hook by it.
- ``art_chord_bar_<syllable>``: a door (the look of a `LockWall` of 32 by
  128 world units, drawn at 3 to 1). A golden organ pipe in a rack of
  ebony. On the pipe is a plaque with its note: the note on a staff, its
  letter (C, E or G) and its syllable (do, mi or sol). The chime of the
  same syllable opens it.
- ``art_grand_piano``: scenery. A grand piano with its lid up on its stick.
- ``art_metronome``: scenery. A tall metronome; its ``idle`` row is the
  tick and the tock of its rod.

Animations: ``idle``. No drop shadows: the game draws them.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

from ..characters import _art_cast_kit as K
from ._district_props import Piece, targets
from ._town_kit import box
from .art_props import _publisher

Point = Tuple[float, float]

#: The colours of the Reach.
NIGHT = (36, 44, 104, 255)
NIGHT_LIGHT = (70, 84, 168, 255)
EBONY = (30, 26, 44, 255)
EBONY_LIGHT = (66, 64, 104, 255)
IVORY = (250, 242, 220, 255)
IVORY_SHADE = (214, 202, 176, 255)
BRASS = K.GOLD
BRASS_LIGHT = (255, 226, 140, 255)
BRASS_DARK = K.GOLD_DARK
SOUND = K.CYAN

STILL: List[Tuple[str, int, int]] = [("idle", 1, 1000)]

# ---------------------------------------------------------------------------
# Letters, as strokes in a box of 1 by 1 (y down).
# ---------------------------------------------------------------------------


def _arc(cx: float, cy: float, rx: float, ry: float, a0: float, a1: float, count: int = 16) -> List[Point]:
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / (count - 1))), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / (count - 1)))) for k in range(count)]


GLYPHS: Dict[str, List[List[Point]]] = {
    "C": [_arc(0.55, 0.5, 0.45, 0.5, -45.0, -315.0, 20)],
    "E": [[(0.85, 0.0), (0.2, 0.0), (0.2, 1.0), (0.85, 1.0)], [(0.2, 0.5), (0.7, 0.5)]],
    "G": [_arc(0.55, 0.5, 0.45, 0.5, -45.0, -340.0, 20) + [(0.98, 0.58)], [(0.98, 0.58), (0.98, 0.95)], [(0.62, 0.58), (0.98, 0.58)]],
    "d": [_arc(0.4, 0.68, 0.32, 0.32, 0.0, 360.0, 18), [(0.72, 0.0), (0.72, 1.0)]],
    "o": [_arc(0.5, 0.68, 0.36, 0.32, 0.0, 360.0, 18)],
    "m": [[(0.05, 1.0), (0.05, 0.36)], _arc(0.27, 0.56, 0.22, 0.2, 180.0, 360.0, 8) + [(0.49, 1.0)], _arc(0.71, 0.56, 0.22, 0.2, 180.0, 360.0, 8) + [(0.93, 1.0)]],
    "i": [[(0.5, 0.4), (0.5, 1.0)]],
    "s": [[(0.85, 0.42), (0.6, 0.36), (0.25, 0.4), (0.18, 0.55), (0.5, 0.67), (0.82, 0.8), (0.75, 0.96), (0.45, 1.0), (0.12, 0.94)]],
    "l": [[(0.5, 0.0), (0.5, 1.0)]],
}
#: Letters with a dot over them: the dot, in the same box.
DOTS = {"i": (0.5, 0.18)}


def _write(f: K.Frame, text: str, x: float, y: float, h: float, width: float, colour, glow=None) -> None:
    """`text` in strokes, its box `h` tall, its left edge at `x`."""
    advance = {"m": 0.95, "i": 0.35, "l": 0.35}
    for ch in text:
        w = h * 0.62
        for stroke in GLYPHS[ch]:
            pts = [(x + px * w, y + py * h) for px, py in stroke]
            if glow:
                f.glow_line(pts, width * 2.2, glow)
            f.ink(pts, width, colour)
        if ch in DOTS:
            dx, dy = DOTS[ch]
            f.dot(x + dx * w, y + dy * h, width * 0.75, colour)
        x += w * advance.get(ch, 0.8) + h * 0.22


def _text_width(text: str, h: float) -> float:
    advance = {"m": 0.95, "i": 0.35, "l": 0.35}
    return sum(h * 0.62 * advance.get(ch, 0.8) + h * 0.22 for ch in text) - h * 0.22


# ---------------------------------------------------------------------------
# The chime.
# ---------------------------------------------------------------------------

CHIME_FRAME = (96, 256)


def _draw_chime():
    w, h = CHIME_FRAME
    f = K.Frame(CHIME_FRAME)
    foot = h - 3.0
    post_x, arm_y = 22.0, 16.0
    tube_x, tube_w, tube_top, tube_foot = 58.0, 19.0, 40.0, 214.0
    # The stand: a heavy foot, a post, and an arm across the top.
    f.poly([(8.0, foot), (88.0, foot), (84.0, foot - 12.0), (12.0, foot - 12.0)], EBONY)
    f.poly([(8.0, foot), (88.0, foot), (87.0, foot - 4.0), (9.0, foot - 4.0)], EBONY_LIGHT, body=False)
    f.ink([(13.0, foot - 11.0), (83.0, foot - 11.0)], 1.0, BRASS)
    f.poly([(post_x - 5.0, foot - 12.0), (post_x + 5.0, foot - 12.0), (post_x + 4.0, arm_y), (post_x - 4.0, arm_y)], EBONY)
    f.ink([(post_x - 2.0, foot - 14.0), (post_x - 1.5, arm_y + 4.0)], 1.0, EBONY_LIGHT)
    f.poly([(post_x - 6.0, arm_y - 6.0), (tube_x + 14.0, arm_y - 6.0), (tube_x + 16.0, arm_y), (tube_x + 14.0, arm_y + 4.0), (post_x - 6.0, arm_y + 4.0)], EBONY)
    f.ellipse(post_x, arm_y - 8.0, 4.0, 4.0, BRASS)
    f.ellipse(tube_x + 16.0, arm_y - 1.0, 3.2, 3.2, BRASS)
    # The cords from the arm to the cap of the tube.
    for dx in (-4.0, 4.0):
        f.ink([(tube_x + dx * 0.5, arm_y + 4.0), (tube_x + dx, tube_top - 2.0)], 1.0, K.shade(IVORY_SHADE, 0.8))
    # The tube of brass, a cap at its top and a ring near its foot.
    f.poly([(tube_x - tube_w / 2.0, tube_top), (tube_x + tube_w / 2.0, tube_top), (tube_x + tube_w / 2.0, tube_foot), (tube_x - tube_w / 2.0, tube_foot)], BRASS)
    f.poly([(tube_x + tube_w * 0.18, tube_top), (tube_x + tube_w / 2.0, tube_top), (tube_x + tube_w / 2.0, tube_foot), (tube_x + tube_w * 0.18, tube_foot)], BRASS_DARK, body=False)
    f.limb([(tube_x - tube_w * 0.28, tube_top + 6.0), (tube_x - tube_w * 0.28, tube_foot - 6.0)], 2.4, BRASS_LIGHT, body=False)
    f.poly([(tube_x - tube_w / 2.0 - 1.5, tube_top - 5.0), (tube_x + tube_w / 2.0 + 1.5, tube_top - 5.0), (tube_x + tube_w / 2.0 + 1.5, tube_top + 4.0), (tube_x - tube_w / 2.0 - 1.5, tube_top + 4.0)], BRASS_DARK)
    f.ellipse(tube_x, tube_foot, tube_w / 2.0, 2.4, K.shade(BRASS_DARK, 0.7))
    f.ink([(tube_x - tube_w / 2.0, tube_foot - 22.0), (tube_x + tube_w / 2.0, tube_foot - 22.0)], 1.2, BRASS_DARK)
    # The striker on its hook: a handle of ebony and a head of leather.
    hook_y = 108.0
    f.limb([(post_x + 4.0, hook_y), (post_x + 9.0, hook_y), (post_x + 9.0, hook_y + 4.0)], 1.6, BRASS)
    f.ink([(post_x + 9.0, hook_y + 4.0), (post_x + 9.0, hook_y + 12.0)], 1.0, K.shade(IVORY_SHADE, 0.8))
    f.limb([(post_x + 9.0, hook_y + 12.0), (post_x + 9.0, hook_y + 42.0)], 3.0, EBONY_LIGHT)
    f.poly([(post_x + 2.0, hook_y + 42.0), (post_x + 16.0, hook_y + 42.0), (post_x + 16.0, hook_y + 54.0), (post_x + 2.0, hook_y + 54.0)], K.WOOD_DARK)
    f.ink([(post_x + 3.0, hook_y + 44.0), (post_x + 15.0, hook_y + 44.0)], 0.8, K.WOOD)
    # A ring of sound that has not quite died away.
    for k, r in enumerate((14.0, 22.0)):
        f.glow_line(_arc(tube_x, 130.0, r, r * 1.8, -40.0, 40.0, 10), 1.2, K.alpha(SOUND, 0.45 - 0.15 * k))
    return f.finish(width=1.6, glow_blur=2.0)


# ---------------------------------------------------------------------------
# The chord bars: the doors of the Concert Hall's stage.
# ---------------------------------------------------------------------------

BAR_FRAME = (96, 384)
#: Each bar: its letter, its step on the staff (0 is the bottom line; C is
#: one ledger line under it), and the colour of its note.
CHORD_NOTES = {
    "do": ("C", -2, K.MAGENTA),
    "mi": ("E", 0, SOUND),
    "sol": ("G", 2, K.YELLOW),
}


def _draw_bar(syllable: str):
    letter, step, colour = CHORD_NOTES[syllable]
    w, h = BAR_FRAME
    f = K.Frame(BAR_FRAME)
    m = 3.0
    left, right = 18.0, w - 18.0
    mouth_y, rack_y = 268.0, 318.0
    # The rack of ebony that holds the foot of the pipe: it fills the foot of
    # the wall.
    f.poly([(m + 2.0, rack_y), (w - m - 2.0, rack_y), (w - m - 2.0, h - m), (m + 2.0, h - m)], EBONY)
    f.poly([(m + 2.0, rack_y), (w - m - 2.0, rack_y), (w - m - 2.0, rack_y + 7.0), (m + 2.0, rack_y + 7.0)], BRASS, body=False)
    for k in range(3):
        y = rack_y + 20.0 + k * 16.0
        f.ink([(m + 8.0, y), (w - m - 8.0, y)], 0.8, EBONY_LIGHT)
    # The foot of the pipe: a cone that narrows into the rack.
    f.poly([(left, mouth_y + 22.0), (right, mouth_y + 22.0), (w / 2.0 + 9.0, rack_y + 2.0), (w / 2.0 - 9.0, rack_y + 2.0)], BRASS)
    f.poly([(w / 2.0 + 8.0, mouth_y + 22.0), (right, mouth_y + 22.0), (w / 2.0 + 9.0, rack_y + 2.0), (w / 2.0 + 3.0, rack_y + 2.0)], BRASS_DARK, body=False)
    # The body of the pipe, from the top of the wall to the mouth.
    f.poly([(left, m + 6.0), (right, m + 6.0), (right, mouth_y + 22.0), (left, mouth_y + 22.0)], BRASS)
    f.poly([(right - 16.0, m + 6.0), (right, m + 6.0), (right, mouth_y + 22.0), (right - 16.0, mouth_y + 22.0)], BRASS_DARK, body=False)
    f.limb([(left + 9.0, m + 16.0), (left + 9.0, mouth_y + 14.0)], 4.0, BRASS_LIGHT, body=False)
    # Its open top: a rim, and the dark inside of the pipe.
    f.poly([(left - 3.0, m), (right + 3.0, m), (right + 3.0, m + 8.0), (left - 3.0, m + 8.0)], BRASS_DARK)
    f.ellipse(w / 2.0, m + 4.0, (right - left) / 2.0 - 2.0, 2.4, EBONY, body=False)
    # The mouth: a flat lip with a dark slot, under a pointed upper lip.
    f.poly([(left + 8.0, mouth_y - 22.0), (w / 2.0, mouth_y - 38.0), (right - 8.0, mouth_y - 22.0), (right - 8.0, mouth_y), (left + 8.0, mouth_y)], K.shade(BRASS, 1.15), body=False)
    f.ink([(left + 8.0, mouth_y - 22.0), (w / 2.0, mouth_y - 38.0), (right - 8.0, mouth_y - 22.0)], 1.2, BRASS_DARK)
    f.poly([(left + 9.0, mouth_y - 2.0), (right - 9.0, mouth_y - 2.0), (right - 11.0, mouth_y + 6.0), (left + 11.0, mouth_y + 6.0)], EBONY, body=False)
    f.glow_poly([(left + 13.0, mouth_y), (right - 13.0, mouth_y), (right - 14.0, mouth_y + 4.0), (left + 14.0, mouth_y + 4.0)], K.alpha(colour, 0.7))
    # Bands of brass round the pipe.
    for y in (34.0, 214.0):
        f.limb([(left, y), (right, y)], 3.0, BRASS_DARK, body=False)
    # The plaque with the note.
    px0, px1, py0, py1 = left + 5.0, right - 5.0, 52.0, 200.0
    f.poly([(px0, py0), (px1, py0), (px1, py1), (px0, py1)], NIGHT, body=False)
    f.poly([(px0, py0), (px1, py0), (px1, py0 + 3.0), (px0, py0 + 3.0)], NIGHT_LIGHT, body=False)
    f.ink([(px0, py0), (px1, py0), (px1, py1), (px0, py1), (px0, py0)], 1.4, BRASS_DARK)
    # The staff: five lines, and the note on its step.
    sx0, sx1, gap, bottom = px0 + 6.0, px1 - 6.0, 5.0, 96.0
    for k in range(5):
        y = bottom - k * gap
        f.ink([(sx0, y), (sx1, y)], 0.8, IVORY)
    nx, ny = (sx0 + sx1) / 2.0 + 2.0, bottom - step * gap / 2.0
    if step <= -2:
        f.ink([(nx - 8.0, bottom + gap), (nx + 8.0, bottom + gap)], 0.9, IVORY)
    head = K.turn(K.ellipse_points(nx, ny, 4.6, 3.4, 16), nx, ny, -20.0)
    f.glow_poly(K.grow(head, 1.5), K.alpha(colour, 0.6))
    f.poly(head, colour, body=False)
    f.ink([(nx + 4.0, ny - 1.0), (nx + 4.0, ny - 24.0)], 1.2, colour)
    # Its letter, large and lit, and its syllable under it.
    lh = 40.0
    _write(f, letter, w / 2.0 - lh * 0.34, 112.0, lh, 3.6, colour, glow=K.alpha(colour, 0.35))
    sh = 18.0
    _write(f, syllable, w / 2.0 - _text_width(syllable, sh) / 2.0, 168.0, sh, 1.8, IVORY)
    return f.finish(width=1.6, glow_blur=2.0)


# ---------------------------------------------------------------------------
# The grand piano.
# ---------------------------------------------------------------------------

PIANO_FRAME = (384, 224)


def _draw_piano():
    f = K.Frame(PIANO_FRAME)
    foot = PIANO_FRAME[1] - 5.0
    lacquer = (34, 30, 46, 255)
    lacquer_dark = (21, 19, 32, 255)
    reflection = (93, 103, 146, 255)
    width, depth = 112.0, 27.0
    # The straight side is the lid hinge. The bent side narrows at the tail.
    plan = [(0.0, 0.0), (235.0, 0.0)]

    def curve(a, b, c, d):
        for i in range(1, 17):
            t = i / 16.0
            u = 1.0 - t
            yield tuple(u**3 * a[j] + 3*u*u*t*b[j] + 3*u*t*t*c[j] + t**3*d[j] for j in range(2))

    plan += list(curve(plan[-1], (286, 0), (302, 14), (300, 39)))
    plan += list(curve(plan[-1], (298, 70), (251, 74), (206, 68)))
    plan += list(curve(plan[-1], (158, 62), (135, width), (78, width)))
    plan += [(0.0, width)]

    def flat(x: float, z: float, up: float = 0.0) -> Point:
        # Shallow elevation, with more width at the keyboard end.
        return (56.0 + x * 0.90 + z * 0.60, 113.0 - x * 0.065 + z * 0.12 - up)

    lift = math.radians(51.0)

    def lid(x: float, z: float, thick: float = 0.0) -> Point:
        return flat(x, z * math.cos(lift), 3.0 + z * math.sin(lift) + thick)

    def edge(points, dy):
        return [(x, y + dy) for x, y in points]

    def leg(x, z, far=False):
        tx, ty = flat(x, z)
        ty += depth - 4.0
        # All three casters stand on one floor line.
        fill = lacquer_dark if far else lacquer
        f.poly([(tx-10, ty), (tx+10, ty), (tx+7, ty+13),
                (tx+4, foot-8), (tx-5, foot-8), (tx-7, ty+14)], fill)
        f.ink([(tx-5, ty+12), (tx-2, foot-11)], 2.0, EBONY_LIGHT)
        f.poly([(tx-5, foot-13), (tx+5, foot-13), (tx+5, foot-5), (tx-5, foot-5)], BRASS_DARK)
        f.ellipse(tx, foot-3.4, 5.1, 3.4, BRASS_DARK)
        f.ellipse(tx-1, foot-4.3, 2.4, 1.8, BRASS_LIGHT, body=False)

    leg(267, 30, True)
    leg(13, 9, True)
    leg(15, width-8)
    # Pedal lyre, braced from the key bed.
    px, py = flat(18.0, width * 0.51)
    py += depth - 4
    f.limb([(px-9, py), (px-5, foot-18), (px+6, foot-17), (px+9, py)], 5.0, lacquer)
    f.ink([(px-7, py+5), (px-3, foot-21)], 1.3, EBONY_LIGHT)
    f.poly([(px-11, foot-21), (px+10, foot-21), (px+10, foot-15), (px-11, foot-15)], EBONY_LIGHT)
    for j in (-1, 0, 1):
        x = px + j * 6
        f.limb([(x, foot-18), (x-5, foot-11), (x-10, foot-11)], 3.5, BRASS_DARK)
        f.ink([(x-9, foot-12), (x-5, foot-12)], 1.4, BRASS_LIGHT)
    # Open lid: the dark underside and the polished rounded edge.
    lip = [lid(x, z) for x, z in plan]
    top_lip = [lid(x, z, 4.0) for x, z in plan]
    f.poly(lip, lacquer_dark)
    f.poly(top_lip, lacquer)
    f.poly(top_lip[1:] + list(reversed(lip[1:])), EBONY_LIGHT)
    f.ink(top_lip[1:], 1.5, reflection)
    inset = [lid(x*0.94+5, z*0.88+3, 0.4) for x, z in plan]
    f.ink(inset + inset[:1], 1.3, (57, 53, 78, 255))
    # The bent rim: a continuous side with a lower moulding and reflections.
    projected = [flat(x, z) for x, z in plan]
    tail = max(range(len(projected)), key=lambda i: projected[i][0])
    near = projected[tail:]
    f.poly(near + list(reversed(edge(near, depth))), lacquer)
    f.poly(edge(near, depth-6) + list(reversed(edge(near, depth))), lacquer_dark, body=False)
    f.poly(edge(near, 3) + list(reversed(edge(near, 9))), EBONY_LIGHT, body=False)
    f.ink(edge(near, 3), 1.1, reflection)
    f.ink(edge(near, depth-5), 1.1, (74, 66, 93, 255))
    # Front panel above the keys.
    front = [flat(0, 0), flat(0, width)]
    f.poly(front + list(reversed(edge(front, depth))), lacquer_dark)
    # Soundboard. The shallow view shows the rim and a narrow band of strings.
    f.poly([flat(x, z) for x, z in plan], lacquer_dark)
    inner = [flat(x*0.95+5, z*0.84+7, -1.0) for x, z in plan]
    f.poly(inner, (158, 110, 53, 255), body=False)
    f.poly([flat(x*0.92+9, z*0.77+9) for x, z in plan], (204, 156, 77, 255), body=False)
    for k in range(22):
        z = 10.0 + k * 4.1
        f.ink([flat(20, z), flat(278-k*3.6, 12+z*0.42)], 0.65, IVORY_SHADE if k%3 else BRASS_DARK)
    for x, z in ((48, 20), (238, 17), (150, 68)):
        xx, yy = flat(x, z)
        f.ellipse(xx, yy, 5, 1.5, BRASS_DARK, body=False)
    f.ink(near, 2.0, lacquer_dark)
    # The prop stick goes from the frame to the underside of the lid.
    sx, sy = flat(130, 81)
    ex, ey = lid(130, 81)
    f.limb([(sx, sy), (ex, ey)], 4.0, lacquer_dark)
    f.ink([(sx-0.7, sy-1), (ex-0.7, ey+1)], 1.1, reflection)
    # A full keyboard, including the visible ivory ends of the white keys.
    za, zb = 6.0, width - 6.0
    ka, kb = -28.0, -1.0
    keybed = [flat(ka-3, 0, -1), flat(kb, 0, -1), flat(kb, width, -1), flat(ka-3, width, -1)]
    f.poly(keybed, lacquer)
    kfront = [flat(ka-3, 0, -1), flat(ka-3, width, -1)]
    f.poly(kfront + list(reversed(edge(kfront, 11))), lacquer)
    f.ink(edge(kfront, 9), 1.0, reflection)
    count = 28
    spacing = (zb-za)/count
    for j in range(count):
        a, b = za+j*spacing+0.17, za+(j+1)*spacing-0.17
        q = [flat(ka, a, 1), flat(kb-4, a, 1), flat(kb-4, b, 1), flat(ka, b, 1)]
        f.poly(q, IVORY, body=False)
        face = [q[0], q[3]]
        f.poly(face + list(reversed(edge(face, 3.5))), IVORY_SHADE, body=False)
        f.ink([q[0], (q[0][0], q[0][1]+3.5)], .55, (104, 98, 112, 255))
        f.ink([q[0], q[1]], .42, IVORY_SHADE)
    for j in range(1, count):
        if j%7 not in (0, 3):
            z = za+j*spacing
            q = [flat(-17, z-1.05, 3.5), flat(-5, z-1.05, 3.5), flat(-5, z+1.05, 3.5), flat(-17, z+1.05, 3.5)]
            f.poly(q, lacquer_dark, body=False)
            f.ink([q[0], q[1]], 0.6, EBONY_LIGHT)
    for z in (0, width-5):
        q = [flat(ka-2, z, 2), flat(kb+5, z, 2), flat(kb+5, z+5, 2), flat(ka-2, z+5, 2)]
        f.poly(q, lacquer)
        f.ink(q[:2], 1.2, EBONY_LIGHT)
    # Fallboard, brass hinge, and a broad music desk with an open score.
    a,b = flat(3, 5, 7), flat(3, width-5, 7)
    f.poly([a,b,(b[0],b[1]+7),(a[0],a[1]+7)], lacquer)
    f.ink([a,b], 1.0, BRASS_DARK)
    a,b = flat(20, 17, 7), flat(20, 94, 7)
    stand = [a,b,(b[0]+4,b[1]-27),(a[0]+4,a[1]-27)]
    f.poly(stand, lacquer)
    f.ink([stand[0],stand[1]], 2.5, EBONY_LIGHT)
    for j in (0,1):
        u0,u1 = 0.06+j*0.45, 0.48+j*0.45
        def page(u,v):
            return (a[0]+(b[0]-a[0])*u+4*v, a[1]+(b[1]-a[1])*u-25*v)
        f.poly([page(u0,.10),page(u1,.10),page(u1,.98),page(u0,.94)], IVORY, body=False)
        for k in range(5):
            v = .28+.115*k
            f.ink([page(u0+.035,v),page(u1-.035,v)], .55, IVORY_SHADE)
        for k in range(3):
            nx,ny = page(u0+.08+k*.095,.30+(k%2)*.15)
            f.ellipse(nx,ny,.9,.6,EBONY,body=False)
            f.ink([(nx+.6,ny),(nx+.6,ny-3)],.55,EBONY)
    # A short reflection and a pair of brass badges on the long side.
    f.ink([flat(42,112, -12),flat(82,112,-12)],1.3,reflection)
    for x,z in ((65,112),(72,112)):
        xx,yy=flat(x,z,-17)
        f.ellipse(xx,yy,1.3,1.3,BRASS_DARK,body=False)
    return f.finish(width=1.6)


# ---------------------------------------------------------------------------
# The metronome.
# ---------------------------------------------------------------------------

METRONOME_FRAME = (128, 256)
METRONOME_ROWS: List[Tuple[str, int, int]] = [("idle", 8, 125)]


def _draw_metronome(i: int, n: int):
    w, h = METRONOME_FRAME
    f = K.Frame(METRONOME_FRAME)
    foot = h - 3.0
    cx = w / 2.0
    base_top, apex = foot - 30.0, 22.0
    # The plinth, and the pyramid of the case on it.
    f.poly([(cx - 52.0, foot), (cx + 52.0, foot), (cx + 48.0, base_top), (cx - 48.0, base_top)], EBONY)
    f.poly([(cx - 52.0, foot), (cx + 52.0, foot), (cx + 51.0, foot - 5.0), (cx - 51.0, foot - 5.0)], EBONY_LIGHT, body=False)
    f.ink([(cx - 47.0, base_top + 3.0), (cx + 47.0, base_top + 3.0)], 1.2, BRASS)
    case = [(cx - 40.0, base_top), (cx + 40.0, base_top), (cx + 12.0, apex), (cx - 12.0, apex)]
    f.poly(case, K.WOOD_DARK)
    f.poly([(cx + 14.0, base_top), (cx + 40.0, base_top), (cx + 12.0, apex), (cx + 5.0, apex)], K.shade(K.WOOD_DARK, 0.75), body=False)
    f.poly([(cx - 16.0, apex - 2.0), (cx + 16.0, apex - 2.0), (cx + 12.0, apex - 10.0), (cx - 12.0, apex - 10.0)], BRASS)
    f.ellipse(cx, apex - 12.0, 5.0, 3.6, BRASS)
    # The front: a window of ivory with the marks of the tempo on it.
    win = [(cx - 14.0, base_top - 18.0), (cx + 14.0, base_top - 18.0), (cx + 8.0, apex + 18.0), (cx - 8.0, apex + 18.0)]
    f.poly(K.grow(win, 2.4), BRASS, body=False)
    f.poly(win, IVORY, body=False)
    for k in range(14):
        y = apex + 24.0 + k * 11.0
        half = 3.0 if k % 3 else 6.0
        f.ink([(cx - half, y), (cx + half, y)], 0.7, K.alpha(EBONY, 0.7))
    # The winding key at its side.
    f.limb([(cx + 34.0, base_top - 30.0), (cx + 44.0, base_top - 30.0)], 2.4, BRASS)
    f.poly([(cx + 44.0, base_top - 38.0), (cx + 50.0, base_top - 38.0), (cx + 50.0, base_top - 22.0), (cx + 44.0, base_top - 22.0)], BRASS)
    # The rod on its pivot, and its weight; it swings, tick and tock.
    pivot = (cx, base_top - 10.0)
    swing = 16.0 * math.sin(math.tau * i / float(n))
    rod = K.turn([pivot, (cx, apex + 8.0)], pivot[0], pivot[1], swing)
    f.limb(rod, 2.4, K.STEEL)
    wy = apex + 74.0
    weight = K.turn([(cx - 8.0, wy - 7.0), (cx + 8.0, wy - 7.0), (cx + 6.0, wy + 7.0), (cx - 6.0, wy + 7.0)], pivot[0], pivot[1], swing)
    f.poly(weight, BRASS)
    f.ink(K.turn([(cx - 7.0, wy - 2.0), (cx + 7.0, wy - 2.0)], pivot[0], pivot[1], swing), 0.8, BRASS_DARK)
    f.ellipse(pivot[0], pivot[1], 4.0, 4.0, BRASS)
    # The tick: a ring of sound at each end of its swing.
    edge = abs(math.sin(math.tau * i / float(n)))
    if edge > 0.9:
        tip = rod[1]
        f.glow_line(_arc(tip[0], tip[1], 8.0, 8.0, 0.0, 360.0, 20), 1.2, K.alpha(SOUND, 0.8))
    return f.finish(width=1.6, glow_blur=2.0)


TUNING_LIFT_FRAME = (256, 80)
TUNING_LIFT_TOP = 20.0


def _draw_tuning_lift():
    f = K.Frame(TUNING_LIFT_FRAME)
    top = TUNING_LIFT_TOP
    f.poly([(16, top), (240, top), (240, 44), (224, 54), (32, 54), (16, 44)], EBONY)
    f.poly([(16, top), (240, top), (240, 28), (16, 28)], BRASS_LIGHT, body=False)
    f.poly([(25, 46), (231, 46), (224, 50), (32, 50)], BRASS_DARK, body=False)
    for x in range(32, 224, 16):
        f.poly([(x, 31), (x + 12, 31), (x + 12, 44), (x, 44)], IVORY, body=False)
    for x in (25, 231):
        f.ellipse(x, 36, 4, 4, SOUND, body=False)
    return f.finish(width=1.6)


def _tuning_lift_rails(c, _kit):
    for x in (2058, 2141):
        c.put(c.mask(box(x, 416, x + 9, 960)), EBONY_LIGHT[:3])
        c.put(c.mask(box(x + 2, 428, x + 4, 952)), BRASS_DARK[:3])
        c.put(c.mask(box(x - 6, 946, x + 15, 960)), EBONY[:3])
        c.put(c.mask(box(x - 6, 946, x + 15, 949)), BRASS[:3])
        c.put(c.mask(box(x - 3, 412, x + 12, 441)), BRASS[:3])
        c.put(c.mask(box(x - 1, 413, x + 3, 438)), BRASS_LIGHT[:3])
    for y in (480, 608, 736, 928):
        c.put(c.mask(box(2052, y - 5, 2156, y + 4)), EBONY_LIGHT[:3])
        for x in (2062, 2145):
            c.put(c.mask(lambda p: p.ellipse(x, y - 1, 3)), SOUND[:3])


def _concert_organ_case(c, _kit):
    case, inset, trim = (48, 41, 67), (27, 31, 55), (153, 109, 64)
    c.put(c.mask(box(1040, 32, 1248, 384)), case)
    c.put(c.mask(box(1050, 49, 1238, 370)), inset)
    for x in (1044, 1243):
        c.put(c.mask(box(x, 42, x + 2, 376)), trim)
    for y in (45, 262, 307, 373):
        c.put(c.mask(box(1042, y, 1246, y + 2)), trim)

    for x, top in ((1080, 71), (1144, 106), (1208, 141)):
        c.put(c.mask(box(x - 25, 56, x + 25, 257)), case)
        c.put(c.mask(box(x - 20, 59, x + 20, 252)), inset)
        c.put(c.mask(lambda p: p.arch(x - 13, top, x + 13, 245)), BRASS_DARK[:3])
        c.put(c.mask(box(x - 9, top + 14, x + 9, 242)), BRASS[:3])
        c.put(c.mask(box(x - 6, top + 16, x - 3, 241)), BRASS_LIGHT[:3])
        c.put(c.mask(box(x - 8, 220, x + 8, 229)), inset)
        c.put(c.mask(box(x - 12, 245, x + 12, 250)), trim)

        for offset in (-9, 0, 9):
            c.put(c.mask(box(x + offset - 2, 317, x + offset + 2, 384)), trim)
        c.put(c.mask(box(x - 18, 363, x + 18, 373)), case)
        c.put(c.mask(box(x - 18, 363, x + 18, 365)), BRASS[:3])


# ---------------------------------------------------------------------------
# Publication.
# ---------------------------------------------------------------------------

SCENERY = ["prop", "scenery", "art", "music"]

TARGETS: Dict[str, dict] = {}
TARGETS["art_chime"] = _publisher("art_chime", "Chime", STILL, CHIME_FRAME, lambda anim, i, n: _draw_chime(), {"foot": (48.0, 256.0)}, "Scenery", SCENERY)
for _syllable in CHORD_NOTES:
    TARGETS[f"art_chord_bar_{_syllable}"] = _publisher(
        f"art_chord_bar_{_syllable}", f"Chord Bar {_syllable.title()}", STILL, BAR_FRAME,
        (lambda s: lambda anim, i, n: _draw_bar(s))(_syllable), {"foot": (48.0, 384.0)}, "Door", ["prop", "door", "lock", "art", "music"], forward=(0.0, -1.0))
TARGETS["art_grand_piano"] = _publisher("art_grand_piano", "Grand Piano", STILL, PIANO_FRAME, lambda anim, i, n: _draw_piano(), {"foot": (192.0, 224.0)}, "Scenery", SCENERY)
TARGETS["art_metronome"] = _publisher("art_metronome", "Metronome", METRONOME_ROWS, METRONOME_FRAME, lambda anim, i, n: _draw_metronome(i, n), {"foot": (64.0, 256.0)}, "Scenery", SCENERY)
TARGETS["art_tuning_lift"] = _publisher(
    "art_tuning_lift", "Tuning Lift", STILL, TUNING_LIFT_FRAME,
    lambda anim, i, n: _draw_tuning_lift(), {"top": (128.0, TUNING_LIFT_TOP)},
    "Scenery", ["prop", "platform", "art", "music"],
)
TARGETS.update(targets(
    {
        "art_tuning_lift_rails": Piece((2044, 404, 2164, 964), _tuning_lift_rails),
        "art_concert_organ_case": Piece((1032, 24, 1256, 388), _concert_organ_case),
    },
    {},
))
