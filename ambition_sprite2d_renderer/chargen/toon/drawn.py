"""Art that was drawn by hand for one person, on the body of this look.

A crown, a printed wrap or the paint on an arm of a person of history was
drawn for that person (``data/overlays``, ``spec.overlay``), in each view, on
the body of the first look. That body and this one have the same joints and
the same garments, so the art goes from the one to the other:

* on the head, by the height from the crown to the chin and by the width at
  the edge of a hat;
* on the trunk and on what hangs from it, by the outlines of the two garments,
  row by row: a border at a hem stays at the hem, and a stripe that goes to
  the edge goes to the edge;
* on a limb, along its bone and across it by its thickness.

Its lines get the widths and the ink of this look. Nothing comes from the
hands: what a person holds is an item of the game (``held``).
"""

from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import replace
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from ...authoring.toon_pen import box
from .. import overlay
from ..drawkit import Part
from ..svgout import El, SvgFragment
from .stage import FINE, IN, INK, OUT, Stage, lerp, rgb

Point = Tuple[float, float]
#: The look that the art was drawn on.
FIRST_LOOK = "crew_tailored"
#: The level of the head where the two heads are measured across.
BAND = .24
#: What is on the head: where each goes. It covers the hair and no feature.
ON_HEAD = {"hair_back": 27.9, "hair": 57.2, "hat_brimmed": 57.2, "hat_headscarf": 57.2, "face_beard": 54.9, "head": 50.3}
#: A headdress that the face looks out of: it is behind the face, and over the
#: head only down to the brow.
HOODS = ("history_ramesses_pretty_good",)
BROW = .27
#: A mass of loose hair that was drawn with the ring that is on the neck.
LOOSE_HAIR = ("history_boudic_car",)
#: Art that has no place on this body: the bustle of Tsuda Umeko stands off a
#: skirt that is wider here, and the ends of the long hair of two ladies of
#: the court are too far from the head to go with it.
LEFT_OUT = {("history_tsuda_umeko", "pelvis__legwear"), ("history_murasaki_shikibu", "hair_back"), ("history_sei_shonagon", "hair_back")}
#: What is on the trunk, or hangs from it: the garments of this look that can
#: carry it. The first that the person wears carries it.
GARMENTS = {
    "torso__top": ("torso",), "torso__outer": ("torso",), "torso__belt": ("torso",), "neck": ("neck_upper", "neck"), "neck_upper": ("neck_upper", "neck"),
    "pelvis__belt": ("coat_front", "coat_tail", "tunic", "skirt", "pelvis"), "pelvis__legwear": ("skirt", "tunic", "pelvis"),
    "skirt__legwear": ("skirt", "coat_front", "coat_lining", "tunic", "pelvis"), "skirt_lower__legwear": ("skirt", "coat_front", "coat_lining", "tunic", "pelvis"),
    "skirt__outer": ("coat_front", "coat_lining", "coat_tail", "skirt"), "skirt_lower__outer": ("coat_front", "coat_lining", "skirt"),
    "skirt__top": ("tunic", "skirt"),
}
#: The parts of the first look that are one garment.
WHOLE = {"skirt__legwear": ("skirt", "legwear"), "skirt_lower__legwear": ("skirt", "legwear"), "skirt__outer": ("skirt", "outer"),
         "skirt_lower__outer": ("skirt", "outer"), "skirt__top": ("skirt", "top")}
#: What is on a limb: its two joints and the part that carries it.
LIMBS = {"arm_u": ("shoulder", "elbow"), "arm_l": ("elbow", "wrist"), "leg_u": ("hip", "knee"), "leg_l": ("knee", "ankle"), "foot": ("ankle", "toe")}


def _first_look(spec):
    return replace(spec, family=FIRST_LOOK, overlay="", outfit=replace(spec.outfit, wardrobe=[]))


class Silhouette:
    """The rows of some parts: from where to where each goes, in cm."""

    STEP = .5

    def __init__(self, parts: Sequence[Part], cv):
        import numpy as np

        from ...authoring.draw_recorder import rasterize_svg

        self.x0, self.y0, wide, high = -90.0, -215.0, 360, 480
        body = "".join(self._xml(el) for p in parts for el in p.els)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{high}" viewBox="{cv.ox + self.x0 * cv.unit} {cv.oy + self.y0 * cv.unit} '
               f'{wide * self.STEP * cv.unit} {high * self.STEP * cv.unit}">{body}</svg>')
        ink = np.asarray(rasterize_svg(svg, (wide, high)))[..., 3] > 110
        self.rows: List[Tuple[float, float, float]] = []
        for y in np.where(ink.any(1))[0]:
            x = np.where(ink[y])[0]
            self.rows.append((self.y0 + (y + .5) * self.STEP, self.x0 + x[0] * self.STEP, self.x0 + (x[-1] + 1) * self.STEP))
        self.levels = [r[0] for r in self.rows]

    @staticmethod
    def _xml(el) -> str:
        if isinstance(el, El):
            line = f'stroke="{el.stroke}" stroke-width="{el.width}"' if el.stroke != "none" else ""
            return f'<path d="{el.d}" fill="{el.fill}" {line} opacity="{el.opacity}"/>'
        return f'<g transform="{el.transform}">{el.xml}</g>'

    def shape(self) -> str:
        """The outline, a little outside: what a pattern can cover."""
        side = lambda i, d: [f"{r[i] + d:.2f},{r[0]:.2f}" for r in self.rows[::3] + self.rows[-1:]]
        return "M " + " L ".join(side(1, -.2) + side(2, .2)[::-1]) + " Z"

    def across(self, y: float) -> Tuple[float, float]:
        # The first and the last rows are the round ends of a garment.
        edge = min(len(self.rows) // 4, 5)
        i = max(edge, min(len(self.rows) - 1 - edge, bisect_right(self.levels, y) - 1))
        return self.rows[i][1:]


class Mapper:
    """From the first look of a person to this one, in one view."""

    _KNOWN: Dict[tuple, "Mapper"] = {}

    @classmethod
    def of(cls, st: Stage) -> "Mapper":
        """The colours of a person change no outline, so they are not in the key."""
        spec, cv, view = st.spec, st.cv, st.view
        key = (spec.base, spec.seed, repr(spec.body), repr(spec.head), repr(spec.hair), repr(spec.outfit), spec.face.jaw, view.key, view.yaw, view.mirrored, cv.ox, cv.oy, cv.unit)
        if key not in cls._KNOWN:
            if len(cls._KNOWN) > 40:
                cls._KNOWN.clear()
            cls._KNOWN[key] = cls(st)
        return cls._KNOWN[key]

    def __init__(self, st: Stage):
        from ..body import build
        from ..draw import _draw_view, view_joints
        from ..svgout import using as in_style
        from ..family import family_of

        spec = _first_look(st.spec)
        self.fig = build(spec)
        # The garments alone: the gear of the person is of this look.
        with _no_gear(), in_style(family_of(spec).style):
            self.parts = _draw_view(self.fig, st.view, st.cv)
        self.joints = view_joints(self.fig, st.view)
        self._rows: dict = {}

    def rows(self, cv, wanted: Callable[[str], bool], key) -> Optional[Silhouette]:
        if key not in self._rows:
            found = Silhouette([p for p in self.parts if wanted(p.name)], cv)
            self._rows[key] = found if found.rows else None
        return self._rows[key]


def _no_gear():
    import contextlib

    from .. import extras

    @contextlib.contextmanager
    def bare():
        # With no head: only the garments are measured, and a face is slow.
        token = extras._ART.set(((), lambda _ctx, parts, _joints: parts, (), None))
        try:
            yield
        finally:
            extras._ART.reset(token)
    return bare()


def _on_head(st: Stage, first: Mapper):
    fig, view, h = first.fig, st.view, st.head
    ring = fig.head.section(fig.fy(BAND))
    wide = math.hypot(ring.rx * view.c, (ring.rzf + ring.rzb) / 2 * view.s)
    mid = view.project((ring.cl, fig.fy(BAND), ring.cz + (ring.rzf - ring.rzb) / 2))[0]
    left, right = (h.at(end[0], BAND)[0] for end in h.rim(BAND))
    grow = (right - left) / 2 / wide
    top, tall = h.at(0, 0)[1], (h.at(0, 1)[1] - h.at(0, 0)[1]) / fig.hh
    crown = view.project((0.0, fig.fy(0), 0.0))[1]
    return lambda q: ((left + right) / 2 + (q[0] - mid) * grow, top + (q[1] - crown) * tall)


def _levels(fig) -> List[float]:
    return [fig.crown, fig.chin, fig.y_nb, fig.y_sh, fig.y_chest, fig.y_under, fig.y_waist, fig.y_belt, fig.y_hipw, fig.y_hip, fig.sole_y]


def _read(xs, ys, x):
    if x <= xs[0]:
        return ys[0] + (x - xs[0])
    for a, b, c, d in zip(xs, xs[1:], ys, ys[1:]):
        if x <= b:
            return lerp(c, d, (x - a) / max(1e-6, b - a))
    return ys[-1] + (x - xs[-1])


def _on_garment(st: Stage, first: Mapper, part: str, carrier: Part):
    slot = part.split("__")[-1]
    if part in ("neck", "neck_upper"):
        old = first.rows(st.cv, lambda n: n.split("__")[0] in ("neck", "neck_upper"), "neck")
    elif part in WHOLE:
        body, slot = WHOLE[part]
        old = first.rows(st.cv, lambda n: body in n and n.endswith("__" + slot), part)
    else:
        old = first.rows(st.cv, lambda n: n.split("__")[0] in ("torso", "neck", "neck_upper", "pelvis"), "trunk")
    new = Silhouette([carrier], st.cv)
    if old is None or not new.rows:
        return None
    if part in WHOLE:
        a, b = (old.levels[0], old.levels[-1]), (new.levels[0], new.levels[-1])
    else:
        a, b = _levels(first.fig), _levels(st.fig)

    # What stands over the shoulders (a basket on a back) is as wide there as
    # at the shoulders: the neck between them is no measure of it.
    least = first.fig.y_sh + 3 * st.k if part.startswith("torso") else -1e9

    def place(q):
        y = _read(a, b, q[1])
        at = max(q[1], least)
        (x0, x1), (u0, u1) = old.across(at), new.across(_read(a, b, at))
        grow = max(.6, min(1.9, (u1 - u0) / max(2.0, x1 - x0)))
        return (u0 + u1) / 2 + (q[0] - (x0 + x1) / 2) * grow, y
    # A line of a pattern stops at the edge of its cloth.
    place.cloth = new.shape()
    return place


def _on_limb(st: Stage, first: Mapper, depth: str, limb: str):
    ends = LIMBS[limb]
    from ..draw import view_joints

    here = view_joints(st.fig, st.view)
    (a, b), (c, d) = ([j[f"{depth}_{n}"] for n in ends] for j in (first.joints, here))
    if limb == "foot":
        k = st.fig.k / first.fig.k * 1.15
        return lambda q: (c[0] + (q[0] - a[0]) * k, min(st.fig.sole_y - .5, st.fig.sole_y + (q[1] - first.fig.sole_y) * k))
    old, new = ((f.arm_r if "arm" in limb else f.leg_r) for f in (first.fig, st.fig))
    i = {"arm_u": 0, "arm_l": 1, "leg_u": 0, "leg_l": 1}[limb]
    la, lb = max(1e-6, math.dist(a, b)), max(1e-6, math.dist(c, d))
    ux, uy, vx, vy = (b[0] - a[0]) / la, (b[1] - a[1]) / la, (d[0] - c[0]) / lb, (d[1] - c[1]) / lb

    def place(q):
        x, y = q[0] - a[0], q[1] - a[1]
        along, off = (x * ux + y * uy) / la, y * ux - x * uy
        t = max(0.0, min(1.0, along))
        off *= lerp(new[i], new[i + 1], t) / max(1e-6, lerp(old[i], old[i + 1], t))
        return c[0] + vx * along * lb - vy * off, c[1] + vy * along * lb + vx * off
    return place


def _line(width: float) -> float:
    return OUT if width >= 2.0 else IN if width >= 1.4 else FINE


def _ink(colour: str) -> str:
    """The ink of the first look becomes the ink of this one."""
    if colour.startswith("#") and len(colour) == 7 and sum(rgb(colour)) < 90:
        return "#%02x%02x%02x" % INK
    return colour


def _spread(segs):
    """The segments with a point at each few cm of a long line: a straight
    line on the first garment is a bent one on the next."""
    out, cur, start = [], (0.0, 0.0), (0.0, 0.0)
    for c, pts in segs:
        if c == "L" or c == "Z" and math.dist(cur, start) > 1e-3:
            end = pts[0] if c == "L" else start
            n = max(1, round(math.dist(cur, end) / 8.0))
            out += [("L", [(lerp(cur[0], end[0], i / n), lerp(cur[1], end[1], i / n))]) for i in range(1, n + 1)]
            if c == "Z":
                out.append((c, pts))
        else:
            out.append((c, pts))
        cur = pts[-1] if pts else start
        if c == "M":
            start = cur
    return out


def _no_hand(st: Stage, first: Mapper, depth: str, group, art) -> None:
    """The invisible hand of Adam Smithy: there is a cuff of lace, and no hand."""
    st.parts[:] = [p for p in st.parts if not p.name.startswith((f"{depth}_hand", f"{depth}_wrist"))]
    arm = next(p for p in st.parts if p.name == f"{depth}_arm_l")
    (ex, ey), (wx, wy) = (st.joint(f"{'left' if depth == 'far' else 'right'}_{n}") for n in ("elbow", "wrist"))
    n = max(1e-6, math.dist((ex, ey), (wx, wy)))
    x, y, k = wx + (wx - ex) / n * 3 * st.k, wy + (wy - ey) / n * 3 * st.k, 1.45 / st.cv.unit
    # The art has its cuff a little over the fist that is not there.
    st.part(f"{depth}_lace", arm.bone, arm.z, lambda p: _paint(p, group, lambda q: (x + q[0] * k, y + (q[1] + 6) * k)))
    st.over[f"{depth}_lace"] = (arm.name, .3)


def _split(group, first: Callable[[int, float], bool]):
    """Two groups: the pieces for which ``first(index, lowest place)`` is so,
    and the others."""
    from copy import copy

    low = [max(q[1] for _c, pts in segs for q in pts) for segs, _paint_, _k in group.els]
    one, two = copy(group), copy(group)
    one.els = [e for i, e in enumerate(group.els) if first(i, low[i])]
    two.els = [e for i, e in enumerate(group.els) if not first(i, low[i])]
    return one, two


def _width(group) -> float:
    xs = [q[0] for segs, _paint_, _k in group.els for _c, pts in segs for q in pts]
    return max(xs) - min(xs) if xs else 0.0


def _paint(p, group, place) -> None:
    for segs, paint, _k in group.els:
        line = f'stroke="{_ink(paint["stroke"])}" stroke-width="{_line(paint["width"]):.2f}" stroke-linejoin="round" stroke-linecap="{paint["cap"]}"' if paint["width"] else ""
        one = lambda: p.out.append(f'<path d="{overlay.to_d(_spread(segs), place)}" fill="{paint["fill"]}" {line} opacity="{paint["opacity"]:.3g}"/>')
        cut = getattr(place, "hide", None) or (getattr(place, "cloth", None) if paint["fill"] == "none" else None)
        if cut:
            p.within(cut, one)
        else:
            one()


def draw(st: Stage) -> None:
    art = overlay.load(st.spec.overlay)
    first = Mapper.of(st)
    cloak = any(g.part == "pelvis__legwear" and g.mode == "replace" for g in art.cells.get(st.view.key, ()))
    for n, group in enumerate(art.cells.get(st.view.key, ())):
        depth, _, part = group.part.partition("_") if group.part.startswith(("near_", "far_")) else ("", "", group.part)
        limb = part.split("__")[0]
        if limb == "hand":
            if group.mode == "replace":
                _no_hand(st, first, depth, group, art)
            continue  # What it holds is an item of the game.
        if (st.spec.overlay, part) in LEFT_OUT:
            continue
        if part == "pelvis__legwear" and group.mode == "replace":
            continue  # It joins the two halves of a cloak. Here they meet at the waist.
        ax, ay = first.joints[group.anchor]
        kx, ky = (overlay.MEASURES[m](first.fig) / art.ref[m] / st.cv.unit for m in group.scale)
        if part == "neck_upper" and st.spec.overlay in LOOSE_HAIR:
            # The hair is behind her, and what is left goes round her neck.
            on_head, off = _on_head(st, first), -.30 * st.head.hh * st.view.s
            back = lambda at: lambda q: (at(q)[0] + off, at(q)[1])
            hair, group = _split(group, lambda i, low: i == 0 or low < 10)
            st.part(f"drawn_{n}_hair_behind", "head", 2.5 if st.front else 59.0,
                    lambda p, hair=hair, ax=ax, ay=ay, kx=kx, ky=ky: _paint(p, hair, back(lambda q: on_head((ax + q[0] * kx, ay + q[1] * ky)))))
        carrier = None
        if part in ON_HEAD:
            place, z = _on_head(st, first), ON_HEAD[part]
            if part == "hair_back":
                # Loose down the back: behind the whole person, or over it.
                z = 2.0 if st.front else 59.0
        elif part in GARMENTS:
            carrier = next((p for name in GARMENTS[part] for p in st.parts if p.name == name), None)
            if part == "neck_upper" and _width(group) * kx > 1.2 * first.fig.hh:
                # A mane, or a great mass of hair: it goes round the head.
                carrier = next(p for p in st.parts if p.name == "torso")
                place = _on_head(st, first)
            else:
                place = carrier and _on_garment(st, first, part, carrier)
            if place and cloak and part in ("torso__top", "skirt__legwear", "skirt_lower__legwear"):
                # A cloak is one hide from the shoulder to the hem.
                place.hide = Silhouette([p for p in st.parts if p.name in ("torso", "skirt", "tunic", "near_shoulder", "far_shoulder")], st.cv).shape()
        elif limb in LIMBS:
            carrier = next((p for p in st.parts if p.name == f"{depth}_{limb}"), None)
            place = carrier and _on_limb(st, first, depth, limb)
        else:
            raise ValueError(f"{st.spec.name}: the cartoon look does not carry the hand-drawn {group.part}")
        if not place:
            continue

        def ink(p, group=group, place=place, ax=ax, ay=ay, kx=kx, ky=ky):
            here = lambda q: place((ax + q[0] * kx, ay + q[1] * ky))
            here.cloth, here.hide = getattr(place, "cloth", None), getattr(place, "hide", None)
            _paint(p, group, here)
        name = f"drawn_{n}_{group.part}"
        if part == "hair" and st.spec.overlay in HOODS:
            y = st.head.at(0, BROW)[1]
            st.part(name + "_behind", "head", 27.0, ink)
            st.part(name, "head", z, lambda p, ink=ink, y=y: p.within(box(-400, y - 400, 400, y), lambda: ink(p)))
            continue
        if carrier is None:
            st.part(name, "head", z, ink)
            continue
        st.part(name, carrier.bone, carrier.z, ink, attachment=carrier.attachment)
        if st.parts[-1].name == name:
            # It is shown when its garment is shown: a skirt has others for a chair.
            st.parts[-1] = replace(st.parts[-1], opacity=carrier.opacity, opacity_default=carrier.opacity_default)
            st.over[name] = (carrier.name, .21 + .001 * n)


__all__ = ["draw"]
