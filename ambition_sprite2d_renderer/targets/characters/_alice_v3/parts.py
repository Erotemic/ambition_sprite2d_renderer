"""Alice as named parts: each is one picture, a pivot, a place and an angle.

The game draws her from these pictures, so the same drawing must come out the same in each frame. Each part is drawn in its
own frame (a limb along +x from its joint), and what bends inside a part (the coat, the ankle) moves in small steps.

The order is ONE rule for all poses: her far arm is behind all of her and her near arm is in front of all of her. The pole is
between them. ``far_hand`` closes round the pole past the front of her coat.
"""
from __future__ import annotations

import io
import math
from dataclasses import dataclass, replace
from functools import lru_cache, partial
from types import SimpleNamespace

import resvg_py
from PIL import Image

from . import body as B
from . import hands
from .head import INK, Pen, c, smooth

ANKLE_STEP = 3          # degrees
LENGTH_STEP = 3         # an arm that points at us is shorter
REACH = {"head": (-75, -125, 150, 160), "pole": (-20, -20, B.POLE + 60, 40), "trunk": (-120, -190, 240, 270)}
AROUND = (-70, -75, 190, 150)


@dataclass(frozen=True)
class Part:
    track: str
    svg: str
    point: tuple            # where the pivot is, in the units of her body
    angle: float
    reach: tuple = AROUND   # what the drawing can cover, from the pivot


def drawn(a, draw, pivot=(0, 0)):
    """The SVG that ``draw(pen)`` makes, with ``pivot`` at the origin. The names in it start from 0, so equal drawings are equal text."""
    before, Pen.count = Pen.count, 0
    p = Pen(a.line, a.fine)
    try:
        draw(p)
    finally:
        Pen.count = before
    body = "".join(p.out)
    return body if pivot == (0, 0) else f'<g transform="translate({-pivot[0]:g} {-pivot[1]:g})">{body}</g>'


def _step(x, size):
    return size * round(x / size)


def figure(a, view, pose, *, coat=True):
    """Her parts, back to front, and where her joints are."""
    v = B.Placed(a, view, pose)
    s, out = v.s, []
    side, front, back = (view == n for n in ("side", "front", "back"))
    names = ("near", "far")

    def add(track, svg, point, angle=0.0, reach=AROUND):
        if svg:
            out.append(Part(track, svg, point, angle, reach))

    def ink(pts):
        return lambda p: p.out.append(f'<path d="{smooth(pts)}" fill="{INK}" stroke="{INK}" stroke-width="{p.line * 2}"/>')

    def fill(pts, colour, *marks):
        def draw(p):
            p.shape(pts, colour, line=False)
            for m in marks:
                p.mark(*m)
        return draw

    def hand(i):
        W, G = v.arms[i]["wrist"], v.arms[i]["finger"]
        g = B.way(W, G)
        roll = _step(v.hand_roll[i], 15)
        shape = v.pose.hands[i]
        add(f"{names[i]}_hand", drawn(a, lambda p: hands.draw(p, (-3, 0), 0, roll, v.hand_side[i], shape, s.hand_size)), W, g)

    def arm(i):
        J = v.arms[i]
        S, E, W = J["shoulder"], J["elbow"], J["wrist"]
        g1, g2 = B.way(S, E), B.way(E, W)
        l1, l2 = (max(6, _step(math.dist(*x), LENGTH_STEP)) for x in ((S, E), (E, W)))
        n = names[i]
        upper = B.bar((0, 0), (l1, 0), s.sleeve, s.elbow, s.sleeve * .94)
        lower = B.bar((0, 0), (max(4, l2 - s.cuff_length * .6), 0), s.elbow, s.elbow * 1.05)
        hand(i)
        add(f"{n}_sleeve_ink", drawn(a, ink(upper)), S, g1)
        add(f"{n}_forearm_ink", drawn(a, ink(lower)), E, g2)
        cloth = "coat" if coat else "knit"
        add(f"{n}_sleeve", drawn(a, fill(upper, cloth)), S, g1)
        add(f"{n}_forearm", drawn(a, fill(lower, cloth)), E, g2)
        if not coat:
            w = s.elbow + 1
            cuff = [c(-s.cuff_length, -w), c(2, -w), c(2, w), c(-s.cuff_length, w)]
            add(f"{n}_cuff", drawn(a, lambda p: p.shape(cuff, "knit")), W, g2)
            return
        fake = SimpleNamespace(s=s, view=view, arms={i: dict(elbow=(-60, 0), wrist=(0, 0))})
        add(f"{n}_cuff", drawn(a, lambda p: B.cuff(p, fake, i)), W, g2)

    def leg(i):
        J, R, n = v.legs[i], v.rest_legs[i], names[i]
        h, k, k0 = J["hip"], J["knee"], J["ankle"]
        far = i == 1 and not (front or back)
        cloth = "trousers_far" if far else "trousers"
        if front or back:
            th, cf = (s.thigh, s.thigh * .8), (s.calf * 1.2, s.calf * .9)
            th, cf = (th, cf) if i == 0 else (th[::-1], cf[::-1])
        else:
            th, cf = (s.thigh * .82, s.thigh * .95), (s.calf * 1.32, s.calf * .84)
        l1, l2 = math.dist(R["hip"], R["knee"]), math.dist(R["knee"], R["ankle"])
        g1, g2 = B.way(h, k), B.way(k, k0)
        thigh = B.bar((0, 0), (l1, 0), s.thigh, s.knee, th, .42)
        shin = B.bar((0, 0), (l2 * .56, 0), s.knee, s.calf * .9, cf, .55)
        add(f"{n}_thigh_ink", drawn(a, ink(thigh)), h, g1)
        add(f"{n}_shin_ink", drawn(a, ink(shin)), k, g2)
        add(f"{n}_thigh", drawn(a, fill(thigh, cloth)), h, g1)
        add(f"{n}_shin", drawn(a, fill(shin, cloth)), k, g2)
        bend = g2 - B.way(R["knee"], R["ankle"])
        pitch = _step((J.get("pitch", 0) - bend + 180) % 360 - 180, ANKLE_STEP)
        fake = SimpleNamespace(s=s, a=a, view=view, legs={i: dict(R, pitch=pitch)}, rest_legs={i: R})
        add(f"{n}_boot", drawn(a, lambda p: B.draw_boot(p, fake, i), R["knee"]), k, bend, (-80, -30, 180, 210))

    def trunk(track, draw):
        pivot, point = v.trunk_point
        add(track, drawn(a, draw, pivot), point, v.pose.lean, REACH["trunk"])

    def clothes(p):
        if back:
            B.draw_neck(p, v); B.draw_coat_back(p, v)
            for i in (0, 1): B.draw_shoulder_back(p, v, i)
            return
        B.draw_coat(p, v); B.draw_bust(p, v); B.draw_neck(p, v); B.draw_shirt(p, v)
        if not side:
            B.draw_shoulder(p, v, 1); B.draw_shoulder(p, v, 0)

    def lapels(p):
        for line in v.shoulder_lines:
            p.mark(line, width=a.line)
        if back:
            B.draw_collar_back(p, v)
            return
        if not side:
            B.draw_lapel(p, v, 1)
        B.draw_lapel(p, v, 0); B.draw_buttons(p, v)

    def head():
        pivot, point = v.head_point
        def draw(p):
            still = SimpleNamespace(a=a, view="front" if pose.look_back else view, head=v.head)
            B.draw_head(p, still)
        add("head", drawn(a, draw, pivot), point, v.pose.head, REACH["head"])

    def pole():
        at, g, tail = v.pole_at
        whole = SimpleNamespace(pole_at=((0, 0), 0, 0))
        add("pole", drawn(a, lambda p: B.draw_pole(p, whole)), B.far_along(at, g, -tail), g, REACH["pole"])

    def letter():
        J = v.arms[1]
        at = B.far_along(J["wrist"], B.way(J["elbow"], J["wrist"]), 34)
        still = SimpleNamespace(arms={1: dict(elbow=(-60, 0), wrist=(-34, 0))})
        add("letter", drawn(a, lambda p: B.draw_letter(p, still)), at)

    def seam():
        shown = drawn(a, lambda p: B.draw_shoulder_seam(p, v))
        if shown:
            still = SimpleNamespace(a=a, s=s, pose=replace(v.pose, lean=0), arms={0: dict(shoulder=(0, 0), elbow=(0, 200), wrist=(0, 300))})
            add("near_shoulder", drawn(a, lambda p: B.draw_shoulder_seam(p, still)), v.arms[0]["shoulder"], v.pose.lean)

    has_pole = v.pole_at is not None
    if has_pole and (pose.stowed or pose.sleeping):
        pole()
        has_pole = False
    two = has_pole and v.pose.far_grip is not None
    if v.arms[1]:
        if v.pose.letter:
            letter()
        arm(1)
    if back:
        arm(0)
    if coat:
        trunk("trunk_behind", lambda p: B.draw_coat_behind(p, v))
    trunk("pelvis_ink", lambda p: B.draw_pelvis(p, v, ink=True))
    leg(1)
    leg(0)
    trunk("pelvis", lambda p: B.draw_pelvis(p, v))
    if coat:
        trunk("trunk", clothes)
        trunk("strap", lambda p: B.draw_strap(p, v))
        trunk("lapels", lapels)
        trunk("satchel", lambda p: B.draw_satchel(p, v))
    else:
        trunk("neck", lambda p: B.draw_neck(p, v))
        trunk("trunk", lambda p: B.draw_knit(p, v))
    if two:
        pole()
        if v.arms[1]:
            hand(1)
            out[-1] = replace(out[-1], track="far_grip")
        head()
    else:
        head()
        if has_pole:
            pole()
    if not back:
        arm(0)
        if coat and not side:
            seam()
    return out, v


#: One pixel of a draft is this many pixels of the picture, and the window has this many draft pixels more on each side.
DRAFT, AROUND_DRAFT = 8, 3


def raster(svg: str, reach: tuple, scale: float, box: tuple | None = None) -> Image.Image:
    """The ``reach`` of a part at ``scale`` pixels for one of her units, or the pixels ``box`` of it.

    The time is that of the pixels, also of the empty ones, and a part covers a small share of its reach. So give the box."""
    x, y, w, h = reach
    left, top, right, bottom = box or (0, 0, math.ceil(w * scale), math.ceil(h * scale))
    W, H = right - left, bottom - top
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x + left / scale!r} {y + top / scale!r} {W / scale!r} {H / scale!r}" width="{W}" height="{H}">'
            f'<g stroke-linejoin="round" stroke-linecap="round">{svg}</g></svg>')
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=text, width=W)))).convert("RGBA")


def _window(svg: str, reach: tuple, scale: float) -> tuple | None:
    """A box of the reach that has all of the part in it, from a small draft."""
    w, h = (math.ceil(side * scale) for side in reach[2:])
    small = tuple(math.ceil(side / DRAFT) * DRAFT / scale for side in (w, h))
    found = raster(svg, (*reach[:2], *small), scale / DRAFT).getchannel("A").getbbox()
    if found is None:
        return None
    left, top, right, bottom = found
    return (max(0, (left - AROUND_DRAFT) * DRAFT), max(0, (top - AROUND_DRAFT) * DRAFT),
            min(w, (right + AROUND_DRAFT) * DRAFT), min(h, (bottom + AROUND_DRAFT) * DRAFT))


def marked(part: Part, scale: float, marks=None, share: float = 1.0):
    """``picture`` of ``part``, and what a recording needs to know of its colours (``recolour.Marks``).

    With ``marks``, the part is drawn with a mark for each colour that a look can change. The picture has the real colours.
    ``share``: how much of the colours stays when a flash of light covers the part."""
    made = picture(marks.real(part.svg) if marks else part.svg, part.reach, scale)
    if made is None or not marks or not marks.in_art(part.svg):
        return made and (*made, {})
    image, pivot = made
    left, top = (round(-part.reach[axis] * scale - pivot[axis]) for axis in (0, 1))
    amounts = partial(marks.amounts, part.svg, partial(raster, reach=part.reach, scale=scale), (left, top, left + image.width, top + image.height), share)
    return image, pivot, dict(family=marks.family(part.svg), paint=amounts)


@lru_cache(maxsize=4096)
def picture(svg: str, reach: tuple, scale: float):
    """The picture of a part, and its pivot in it."""
    x, y, w, h = reach
    window = _window(svg, reach, scale)
    if window is None:
        return None
    im = raster(svg, reach, scale, window)
    box = im.getchannel("A").getbbox()
    if box is None:
        return None
    box = tuple(at + window[axis % 2] for axis, at in enumerate(box))
    if box[0] == 0 or box[1] == 0 or box[2] == math.ceil(w * scale) or box[3] == math.ceil(h * scale):
        raise ValueError(f"a part is larger than its reach {reach}")
    box = (box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1)
    im = im.crop(tuple(at - window[axis % 2] for axis, at in enumerate(box))); im.unchanging = True         # all its users share it
    return im, (-x * scale - box[0], -y * scale - box[1])
