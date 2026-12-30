"""How a goblin looks: the parts ``goblin_side`` places on its skeleton.

A LOOK is the drawing of one goblin: its head and torso shapes, its outfit,
eyes, weapon style, hats and gear, palette, and its size. The skeleton and
the moves are the goblin's (``goblin_side``, ``_goblin_moves``) and every
look wears them; a look may move the head and shoulders on the body
(``layout``) and scale the whole figure about its feet (``k``) on a canvas
``canvas`` times the goblin's 128-unit frame (its config's ``frame_width``
must be ``128 * canvas``).

Each part is painted once, in its own frame and in design units (the
goblin's 128-unit frame; the head faces +x), as two rasters: its INK, the
silhouette grown by the outline, and its shaded FILL. A limb places both
segments' inks before their fills, so a joint reads as one outline; every
other part is one raster, its fill over its ink.

Looks (Jon, 2026-10-18): ``classic`` is the Smash goblin's default;
``raider`` and ``squat`` are its other two skins; ``brute`` (the Goblin
Brute) and ``bruiser`` are heavies, drawn bigger; ``fretjaw`` is the cantina
chieftain; ``bard`` is a goblin of his band.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Tuple

from PIL import Image, ImageChops, ImageDraw

from ...authoring import shape_rig
from ...authoring.silhouette import grown
from ...core.draw import blending_draw, rgba

Point = Tuple[float, float]
Color = Tuple[int, int, int, int]
H = rgba


def smooth(pts, n: int = 6) -> List[Point]:
    """A closed Catmull-Rom curve through ``pts``; a point with a third
    element ``True`` is a corner."""
    out: List[Point] = []
    m = len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        if len(p1) > 2 and p1[2]:
            p0 = p1
        if len(p2) > 2 and p2[2]:
            p3 = p2
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                       + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    return out


def scaled(pts, k: float, about: Point = (0.0, 0.0)):
    """``pts`` scaled by ``k`` about ``about``, corner flags kept."""
    return [tuple([about[0] + (q[0] - about[0]) * k, about[1] + (q[1] - about[1]) * k] + list(q[2:])) for q in pts]


def taper(length: float, r0: float, r1: float) -> List[tuple]:
    """A limb segment along +x: a round end of radius ``r0`` at the joint and
    ``r1`` at ``length``."""
    pts = []
    for k in range(7):
        t = math.pi / 2 + k * math.pi / 6
        pts.append((r0 * math.cos(t), r0 * math.sin(t)))
    for k in range(7):
        t = -math.pi / 2 + k * math.pi / 6
        pts.append((length + r1 * math.cos(t), r1 * math.sin(t)))
    return pts


def blend(a, b, t):
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))


def anatomy_segment(length, r0, r1, kind):
    """Contour in the bone frame. Both joint caps keep their radii."""
    if kind not in ('upper_arm','forearm','thigh','shin'):
        return taper(length,r0,r1)
    # Proximal muscle and distal tendon. Joint positions do not change.
    peak, muscle = {'upper_arm':(.32,.29),'forearm':(.23,.24),
                    'thigh':(.34,.32),'shin':(.30,.22)}[kind]
    def radius(t):return r0+(r1-r0)*t
    cap0=[(r0*math.cos(math.pi/2+i*math.pi/6),r0*math.sin(math.pi/2+i*math.pi/6)) for i in range(7)]
    cap1=[(length+r1*math.cos(-math.pi/2+i*math.pi/6),r1*math.sin(-math.pi/2+i*math.pi/6)) for i in range(7)]
    a=radius(peak); b=radius(.71)
    return cap0+[(length*peak,-a*(1+muscle)),(length*.71,-b*1.01)]+cap1+[(length*.71,b*1.03),(length*peak,a*(1+muscle*.78))]


class Part:
    """One part's local canvas: ink and fill rasters, shapes in design units
    about ``(0, 0)``, ``half`` units each way."""

    def __init__(self, S: float, half: float):
        self.S, self.half = S, half
        n = int(math.ceil(2 * half * S))
        self.ink = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        self.fill = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        self.di, self.df = blending_draw(self.ink), blending_draw(self.fill)

    def P(self, pts):
        S, h = self.S, self.half
        return [((q[0] + h) * S, (q[1] + h) * S) for q in pts]

    def mask(self, pts) -> Image.Image:
        m = Image.new("L", self.fill.size, 0)
        ImageDraw.Draw(m).polygon(self.P(pts), fill=255)  # raw-draw-ok: an L coverage mask, not content
        return m

    def shape(self, pts, fill, ink, ow, *, shade=None, light=None, d=(2.2, 2.6), corner_n=6) -> None:
        """A smooth shape: its ink, its fill, a ``shade`` band along the edge
        away from the light (up and back) and a ``light`` band toward it."""
        sm = smooth(pts, corner_n)
        P = self.P(sm)
        self.di.polygon(P, fill=ink)
        width = max(1, int(round(2 * ow * self.S)))
        self.di.line(P + [P[0]], fill=ink, width=width, joint="curve")
        # A wide line has nicks at its bends. A dot at each point fills them.
        for x, y in P:
            self.di.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=ink)
        self.df.polygon(P, fill=fill)
        self.tone(sm, shade, d)
        if light is not None:
            self.tone(sm, light, (-d[0] * 0.6, -d[1] * 0.6))

    def tone(self, sm, color, d) -> None:
        """``color`` over the band of ``sm`` that moving by ``d`` leaves."""
        if color is None:
            return
        m = self.mask(sm)
        moved = ImageChops.offset(m, -int(round(d[0] * BAND * self.S)), -int(round(d[1] * BAND * self.S)))
        self.fill.paste(Image.new("RGBA", self.fill.size, color), (0, 0), ImageChops.subtract(m, moved))

    def inner(self, pts, color, clip=None, n=6, corner=False) -> None:
        """A flat shape on the fill alone, clipped to the shape ``clip``."""
        sm = pts if corner else smooth(pts, n)
        if clip is None:
            self.df.polygon(self.P(sm), fill=color)
            return
        m = ImageChops.multiply(self.mask(sm), self.mask(smooth(clip)))
        self.fill.paste(Image.new("RGBA", self.fill.size, color), (0, 0), m)

    def line(self, pts, color, w) -> None:
        self.df.line(self.P(pts), fill=color, width=max(1, int(round(w * MARK * self.S))), joint="curve")

    def ellipse(self, c, r, color, ink=None, ow=0.0) -> None:
        ow *= MARK
        S, h = self.S, self.half
        box = ((c[0] - r[0] + h) * S, (c[1] - r[1] + h) * S, (c[0] + r[0] + h) * S, (c[1] + r[1] + h) * S)
        if ink is not None:
            g = ow * S
            self.di.ellipse((box[0] - g, box[1] - g, box[2] + g, box[3] + g), fill=ink)
        self.df.ellipse(box, fill=color)

    def arc(self, c, r, start, end, color, w) -> None:
        S, h = self.S, self.half
        box = ((c[0] - r + h) * S, (c[1] - r + h) * S, (c[0] + r + h) * S, (c[1] + r + h) * S)
        self.df.arc(box, start, end, fill=color, width=max(1, int(round(w * S))))

    def pivot(self) -> Point:
        return (self.half * self.S, self.half * self.S)

    def split(self):
        """(ink piece, fill piece), for a part whose joint blends."""
        return (self.ink, self.pivot()), (self.fill, self.pivot())

    def merged(self):
        """One piece: the fill over the ink."""
        out = self.ink.copy()
        out.alpha_composite(self.fill)
        return (out, self.pivot())


def piece(key: tuple, half: float, S: float, paint: Callable[[Part], None], split: bool = False):
    """The part ``paint`` paints, cached by ``key`` (which names everything
    ``paint`` reads) and the scale."""
    k = ("goblin_look",) + tuple(key) + (round(S, 4), split)
    cached = shape_rig._PIECES.get(k)
    if cached is None:
        part = Part(S, half)
        paint(part)
        cached = part.split() if split else part.merged()
        shape_rig._PIECES[k] = cached
    return cached


_EDGES: Dict[int, tuple] = {}


def edge(part, S: float):
    """The bold silhouette of a placed part: its shape, larger all round, in ink.

    The figure puts the edges of all its parts behind all its parts, so the
    bold line shows only round the figure and not where two parts overlap."""
    layers = part if isinstance(part[0], tuple) else (part,)
    key = id(layers[0][0])
    if key not in _EDGES:
        image, pivot = layers[0]
        alpha = image.getchannel("A")
        for other, _ in layers[1:]:
            alpha = ImageChops.lighter(alpha, other.getchannel("A"))
        out, pad = grown(alpha, (EDGE - OW) * S)
        ink = Image.new("RGBA", out.size, EDGE_INK)
        ink.putalpha(out)
        # The source stays referenced, so that its id is not used again.
        _EDGES[key] = ((ink, (pivot[0] + pad, pivot[1] + pad)), image)
    return _EDGES[key][0]


#: One ink for the silhouettes of all looks.
EDGE_INK = (24, 28, 20, 255)

# --- palettes ------------------------------------------------------------------------------

#: Every key a look's palette names.
CLASSIC = dict(
    ink=H("#1B2412"), skin=H("#6FAE4E"), skin_lt=H("#9ED36F"), skin_sh=H("#4C8636"), skin_far=H("#4F8A39"),
    skin_far_sh=H("#3B6B2A"), belly=H("#8CC466"), ear_in=H("#C9739A"), cloth=H("#6D2BA0"), cloth_sh=H("#4B1E72"),
    cloth_lt=H("#8B4BC0"), eye=H("#F24DFF"), eye_glow=H("#FFD0FF"), sclera=H("#F6E7B8"), mouth=H("#2A1B18"),
    tooth=H("#F4EBD5"), grip=H("#6A2CC1"), metal=H("#D9DCE4"), metal_sh=H("#9AA0AE"), metal_lt=H("#FFFFFF"),
    leather=H("#5B3A26"), nail=H("#E8E2C8"), belt=H("#3B2A1E"), buckle=H("#C9A646"), wood=H("#8A5A33"),
    wood_sh=H("#5E3B20"), wood_lt=H("#A87445"), bone=H("#EDE3C6"), bone_sh=H("#C9BD9C"), gold=H("#E3B23C"),
    gold_sh=H("#A87A1E"), iron=H("#6F747C"), iron_sh=H("#4A4E55"), iron_lt=H("#9BA1AA"), rust=H("#8A5A33"),
    shirt=H("#EADDBE"), shirt_sh=H("#C9B994"), apron=H("#F0E6CF"), apron_sh=H("#CDBF9E"), wrap=H("#E4D9BE"),
    wrap_sh=H("#B5A989"), rope=H("#B59A63"), ribbon=H("#D8506B"), ribbon_sh=H("#A5354E"), stone=H("#9B9384"), stone_sh=H("#6F685C"), stone_lt=H("#BDB6A6"),
)


def palette(**changes) -> Dict[str, Color]:
    out = dict(CLASSIC)
    out.update({k: H(v) if isinstance(v, str) else v for k, v in changes.items()})
    return out


def _skin(skin, lt, sh, far, far_sh, belly, ink):
    return dict(skin=skin, skin_lt=lt, skin_sh=sh, skin_far=far, skin_far_sh=far_sh, belly=belly, ink=ink)


# --- shapes ----------------------------------------------------------------------------------

HEADS = {
    # Large cranium, short muzzle and full cheek. Long pointed ears keep
    # the classic outline recognizable.
    "round": dict(
        cran=[(-15, 0), (-13, -8.5), (-6, -13.2), (3, -13.4), (10, -10), (13.5, -5), (14, 0), (15, 4), (13, 8.5), (6, 11.8), (-4.5, 11.8), (-12, 7)],
        nose=[(11.5, -3.4), (16.5, -1.6), (19, 1.0, True), (15.6, 4.0), (11.6, 3.2)],
        ear=[(-6, -6), (-17, -12), (-32, -16, True), (-23, -5), (-13, 2), (-8, 3)],
        ear_in=[(-10, -4.6), (-19, -9), (-28, -13, True), (-21, -4), (-12, 0)],
        far_ear=[(-3, -9), (-14, -17), (-27, -22, True), (-17, -10), (-6, -4)],
        eye=(7.0, -3.2), mouth=((6, 6.5), (15, 5.8)), fangs=(2.4, 2.0)),
    # A sharper profile than the classic, but not a long drooping nose or
    # a hollow jaw. A strong cheek meets the projecting lower lip.
    "hook": dict(
        cran=[(-13.8, 0), (-12, -8.3), (-5, -13), (3.8, -12.5), (10.5, -9), (13, -4.8), (13, 0.8), (14.8, 4.5), (13.2, 8.4), (6, 11.4), (-3, 11.4), (-10.5, 7.8)],
        nose=[(10.5, -4.7), (15.2, -2.3), (19.8, 2.2, True), (17.3, 4.8), (13.4, 4.1), (10.7, 1)],
        ear=[(-6, -6.8), (-17, -12.5), (-32, -17, True), (-23, -6), (-13, 2.2), (-8, 3)],
        ear_in=[(-10, -4.8), (-18, -9.5), (-28, -14, True), (-21, -5), (-12, .1)],
        far_ear=[(-2, -9), (-12, -17.5), (-25.5, -23, True), (-16, -11), (-6, -5)],
        eye=(6.5, -3.6), mouth=((5.5, 6.6), (14.5, 6)), fangs=(2.4, 2.0)),
    # Round cheeks, a blunt snout and shorter, wider ears distinguish the
    # squat look. The larger jaw supports its underbite.
    "bulb": dict(
        cran=[(-14.2, -1), (-12, -9), (-5, -13.5), (5, -12.6), (11.6, -8), (14, -2), (17, 3), (17.7, 7.6), (13.8, 12.8), (4, 13.4), (-6, 11.5), (-12, 6)],
        nose=[(12, -3.4), (17, -4.2), (20, -.4), (18, 3.5), (12, 3)],
        ear=[(-6, -5.8), (-18, -8), (-29, -.7, True), (-19, 4.9), (-10, 4.8)],
        ear_in=[(-10, -3.5), (-19, -5.5), (-25.7, -.4, True), (-18, 2.5), (-11, 2)],
        far_ear=[(-3, -8), (-15, -13), (-27, -10, True), (-16, -3.6), (-6, -2)],
        eye=(5.7, -4.3), mouth=((5.5, 7.7), (16.5, 7)), fangs=(2.4, 2.0)),
    # The heavy has a broad skull, prominent brow and thick squared jaw.
    "brute": dict(
        cran=[(-13, 0), (-11, -8.2), (-3, -11.8), (7, -10), (13.5, -5), (14.5, -.2), (18, 3.2), (18.8, 9), (14, 13.5), (3, 14.2), (-7, 12), (-12.7, 6)],
        nose=[(12, -4), (16.8, -3), (19, .8), (16.8, 3.5), (12, 2.8)],
        ear=[(-6, -5), (-15, -8.8), (-24, -11.5, True), (-18, -.2), (-9, 4)],
        ear_in=[(-9.5, -3.5), (-16, -6.5), (-21, -8.8, True), (-16, -.7), (-11, 1)],
        far_ear=[(-3, -8), (-12, -13.5), (-20, -16.6, True), (-13, -6), (-6, -3)],
        eye=(6.0, -3.8), mouth=((6, 8.4), (17.7, 7.8)), fangs=(4.2, 3.6)),
    # Fretjaw: jowls, a big droopy nose, long ears hanging out to the side.
    "host": dict(
        cran=[(-13, 0), (-11, -8), (-3, -12.5), (6, -11.5), (11, -6), (12, -1), (14, 4), (12, 10.5), (4, 12.5), (-6, 11), (-12, 6)],
        nose=[(9.5, -4.5), (15.5, -3), (20, 2), (18.5, 6.5), (13.5, 6.5), (10, 2.5)],
        ear=[(-6, -6), (-18, -8), (-34, -3, True), (-20, 2), (-9, 4)],
        ear_in=[(-10, -4), (-19, -5.5), (-30, -2.5, True), (-19, 0), (-11, 1)],
        far_ear=[(-3, -9), (-15, -13), (-30, -12, True), (-15, -5), (-6, -4)],
        eye=(5.5, -4.0), mouth=((4, 8.5), (13.5, 8.5)), fangs=(0.0, 0.0)),
}

# --- looks -----------------------------------------------------------------------------------

LOOKS: Dict[str, dict] = {}


def look(name: str, **kw) -> None:
    kw.update(name=name)
    for key, value in (("k", 1.0), ("limb", 1.0), ("head_scale", 1.0), ("hats", ()), ("gear", ()),
                       ("canvas", 1.0), ("sleeve", None), ("layout", {}), ("lashes", False), ("hammer", "maul"), ("eye", "beady"),
                       ("eye_inset", .25), ("eye_socket_darkness", 0. if kw["head"] == "host" else .5)):
        kw.setdefault(key, value)
    LOOKS[name] = kw


look("classic", pal=palette(), head="round", torso="round", outfit="loincloth", eye="glow", sword="clean")
# A civilian grower. Normal eyes and a tunic, not the raider costume.
look("gherkin", head="bulb", torso="pot", outfit="tunic", eye="friendly",
     eye_inset=.05, eye_socket_darkness=0., sleeve="cloth", sword="clean",
     pal=palette(skin="#84B66A", skin_lt="#B5D697", skin_sh="#568447",
                 skin_far="#659451", skin_far_sh="#486C3B", belly="#A4C87F",
                 ear_in="#CF9980", cloth="#A77A3D", cloth_sh="#72512D",
                 cloth_lt="#D0A764", eye="#343424", eye_glow="#FFFBEA",
                 sclera="#FFF5D8", belt="#57432F"))

look("raider", head="hook", torso="lean", outfit="tunic", sword="rusty", pal=palette(
    **_skin(H("#8E9F4C"), H("#AEBE66"), H("#6B7A36"), H("#6E7D3A"), H("#56632C"), H("#9FAE5C"), H("#1E1F14")),
    ear_in="#B5786B", cloth="#7B5233", cloth_sh="#5A3A23", cloth_lt="#97693F", eye="#F4D03F", eye_glow="#FFF4B8",
    sclera="#F4D03F", mouth="#2A1A14", tooth="#EFE5C8", grip="#4A3122", metal="#B9B8AD", metal_sh="#7D7C72",
    metal_lt="#E2E1D6", leather="#4A3122", nail="#D9CFAE"))
look("squat", head="bulb", torso="pot", outfit="hide", sword="jagged", pal=palette(
    **_skin(H("#7E9474"), H("#A0B694"), H("#5D7156"), H("#627759"), H("#4C5E45"), H("#9DAE8A"), H("#1A1D17")),
    ear_in="#B87C7C", cloth="#8C6A4A", cloth_sh="#6A4E35", cloth_lt="#A5835F", eye="#E5483A", eye_glow="#FFC0B0",
    sclera="#F2E3B5", mouth="#2A1715", tooth="#F1E6C6", grip="#3E2C20", metal="#C2C4BD", metal_sh="#82857D",
    metal_lt="#ECEDE6", leather="#3E2C20", nail="#DCD3B5", belt="#3E2C20"))
# The heavies: a hunched barrel of a body, a small low head, thick limbs.
HEAVY = dict(head="brute", torso="barrel", outfit="kilt", k=1.32, head_scale=0.92, canvas=1.375,
             layout=dict(head_at=(17.0, -24.0), shoulders={"far": (9.0, -12.0), "near": (-3.0, -11.0)}))
look("brute", **HEAVY, hammer="maul", limb=1.55, hats=("iron_cap",), gear=("pauldron", "harness"),
     pal=palette(**_skin(H("#7B8F3F"), H("#9DB25A"), H("#59692B"), H("#5D6D2E"), H("#475424"), H("#8DA04E"), H("#1C1F12")),
                 ear_in="#A86F5E", cloth="#7A3A2A", cloth_sh="#55271C", cloth_lt="#954C38", eye="#FF7A3D",
                 eye_glow="#FFD9B8", sclera="#F2D9A6", mouth="#28160F", tooth="#F0E3C2", grip="#4B3222",
                 leather="#4B3222", nail="#D7CBA8"))
look("bruiser", **HEAVY, hammer="club", limb=1.6, hats=("nose_ring",), gear=("wraps", "rope"),
     pal=palette(**_skin(H("#7F8C6C"), H("#A0AD8A"), H("#5E6A4E"), H("#636F52"), H("#4D573F"), H("#95A07D"), H("#1C1F12")),
                 ear_in="#A86F5E", cloth="#5A5048", cloth_sh="#3F3832", cloth_lt="#71665C", eye="#F2C14E",
                 eye_glow="#FFF0B8", sclera="#F2D9A6", mouth="#28160F", tooth="#F0E3C2", grip="#4B3222",
                 leather="#4B3222", nail="#D7CBA8"))
# Fretjaw, the cantina chieftain, and a bard of his band.
FRETJAW = dict(**_skin(H("#79A44A"), H("#A3CB68"), H("#567A33"), H("#5B8236"), H("#46662A"), H("#93BC5E"), H("#1D2113")),
               ear_in="#C7806E", cloth="#D0702E", cloth_sh="#9A4C1C", cloth_lt="#E58C48", eye="#FFC233",
               eye_glow="#FFF0B0", mouth="#2B1712")
look("fretjaw", head="host", torso="pot", outfit="host", hammer="gavel", k=1.08, limb=1.1,
     hats=("caps_crown", "earring", "mustache"), canvas=1.125, sleeve="shirt", pal=palette(**FRETJAW))
look("bard", head="host", torso="pot", outfit="bard", hammer="gavel", k=1.08, limb=1.1,
     hats=("plumed_hat", "earring"), gear=("lute",), canvas=1.125,
     pal=palette(**dict(FRETJAW, cloth="#B0352B", cloth_sh="#7E241D", cloth_lt="#C9533F", shirt="#6E5134", shirt_sh="#4F3924")))
# The hall's other goblins: the classic build in their own colours and kit.
look("forest", head="round", torso="round", outfit="loincloth", hats=("hood",), pal=palette(
    **_skin(H("#5C9248"), H("#8CC66B"), H("#345B2A"), H("#447536"), H("#2E5025"), H("#74AA58"), H("#172312")),
    cloth="#6B4F2E", cloth_sh="#4A361E", cloth_lt="#87683F", eye="#EF52FF", eye_glow="#F6BCFF"))
look("cave", head="bulb", torso="round", outfit="loincloth", hats=("bandana",), lashes=True, sword="jagged", pal=palette(
    **_skin(H("#5F6F68"), H("#8EA29A"), H("#35423E"), H("#4A5A53"), H("#36433E"), H("#778A82"), H("#15191A")),
    ear_in="#9B7A86", cloth="#394BA0", cloth_sh="#242C69", cloth_lt="#5266BE", eye="#6BE9FF", eye_glow="#D9FFFF"))
look("desert", head="hook", torso="lean", outfit="loincloth", hats=("headwrap",), pal=palette(
    **_skin(H("#A7A34B"), H("#D4C76B"), H("#67632B"), H("#87843B"), H("#5E5A27"), H("#BDB65D"), H("#221F10")),
    ear_in="#C98B6B", cloth="#B06B2A", cloth_sh="#72451D", cloth_lt="#CC8540", eye="#FF7059", eye_glow="#FFD0C7",
    sclera="#FF7059"))
look("frost", head="round", torso="round", outfit="loincloth", hats=("scarf", "bow"), lashes=True, pal=palette(
    **_skin(H("#6EA0A3"), H("#A8DDE0"), H("#3B686B"), H("#558487"), H("#3B5F61"), H("#85BFC0"), H("#14201F")),
    ear_in="#B98AA4", cloth="#5063B8", cloth_sh="#2B3677", cloth_lt="#6A7ED0", eye="#FFFFFF", eye_glow="#B6FFF5",
    metal="#E2F6FA"))
look("shaman", head="hook", torso="round", outfit="loincloth", hats=("feathers",), pal=palette(
    **_skin(H("#4C8A5B"), H("#78C987"), H("#2E5D37"), H("#3C6F48"), H("#2A5032"), H("#6BAB73"), H("#142116")),
    cloth="#7E4FCC", cloth_sh="#4C2C87", cloth_lt="#9A6EE0", eye="#FFE36E", eye_glow="#FFF6B0", sclera="#FFE36E"))



def she(name: str, of: str, *hats: str) -> None:
    """The look ``of`` for a woman: the same goblin with eyelashes, and with a bow
    when ``hats`` has one (Jon, 2026-12-29)."""
    LOOKS[name] = dict(LOOKS[of], name=name, lashes=True, hats=(*LOOKS[of]["hats"], *hats))


# Caper, the healer of the adventurers' party, is the shaman in all but her lashes.
she("healer", "shaman")

#: Archetype tokens to looks, first match wins (``build_spec``).
ARCHETYPE_LOOKS = [
    ("chieftain", "fretjaw"), ("chief", "fretjaw"), ("brute", "brute"), ("bruiser", "bruiser"), ("raider", "raider"),
    ("gherkin", "gherkin"), ("squat", "squat"), ("healer", "healer"), ("shaman", "shaman"), ("bard", "bard"), ("drummer", "bard"), ("cave", "cave"), ("desert", "desert"),
    ("frost", "frost"), ("scout", "forest"), ("forest", "forest"),
]


def look_for_archetype(archetype: Optional[str]) -> str:
    key = str(archetype or "default").lower()
    for token, name in ARCHETYPE_LOOKS:
        if token in key:
            return name
    return "classic" if key == "default" else "forest"


# --- painting ----------------------------------------------------------------------------------

#: The contour of each part, in design units, and the contour of the whole
#: figure: only the silhouette is bold (Jon, 2026-12-27). A bold line round
#: every part fills a body of small parts with ink.
OW = 1.0
EDGE = 2.1
#: Marks inside a shape and the contour of a small thing: against the widths
#: that the painters write, which were for a contour of 0.95.
MARK = 1.4
#: Hands are larger than life, so that the fingers have room inside the contour.
HAND = 1.28
#: The band of the one hard shade.
BAND = 1.25


def resolve_eye_parameters(look_name: str, eye_inset=None, eye_socket_darkness=None):
    """Get the look defaults or the normalized per-character overrides.

    Inset controls orbital geometry. Darkness controls only its colors.
    Neither parameter changes the expression or the iris palette.
    """
    L = LOOKS[look_name]
    values = []
    for name, value in (("eye_inset", eye_inset), ("eye_socket_darkness", eye_socket_darkness)):
        value = L[name] if value is None else value
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not 0. <= value <= 1.:
            raise ValueError(f"{name} must be a number in [0, 1], got {value!r}")
        values.append(float(value))
    return tuple(values)


def blade_and_guard(item, style):
    """Blade and guard landmarks in the hand frame."""
    if item == "dagger":
        blade = [(5, -1.5), (14, -1.3), (19.5, 0.2, True), (14, 1.5), (5, 1.6)]
        guard = [(3.6, -2.8), (5.4, -2.8), (5.4, 2.8), (3.6, 2.8)]
    elif style == "clean":
        blade = [(5, -1.7), (21, -1.7), (25.5, 0, True), (21, 1.7), (5, 1.7)]
        guard = [(3.6, -4.0), (5.4, -4.0), (5.4, 4.0), (3.6, 4.0)]
    elif style == "rusty":
        blade = [(5, -1.6), (12, -1.8), (12.8, -1.0, True), (13.6, -1.9, True), (19, -2.6), (25, -0.6, True), (24, 1.6), (5, 1.8)]
        guard = [(3.4, -3.4), (5.6, -3.0), (5.6, 3.4), (3.4, 3.0)]
    else:
        blade = [(5, -1.4), (9, -2.2, True), (11, -1.4, True), (14, -2.8, True), (16, -1.8, True), (20, -3.0, True), (25, 0.2, True), (18, 2.2), (5, 1.8)]
        guard = [(3.6, -2.6), (5.6, -2.6), (5.6, 2.6), (3.6, 2.6)]
    return blade, guard


def hammer_head(kind):
    """The striking head. The wooden haft is not a damage surface."""
    n = {"maul": 21., "club": 19., "gavel": 19.}[kind]
    if kind == "maul":
        return [(n-4,-7.5),(n+6,-7.5),(n+6.5,-6.5,True),(n+6.5,7.5),(n-4.5,7.5),(n-4.5,-6.5)]
    if kind == "club":
        return [(n-6,-2.4),(n+1,-5.2),(n+6,-4.6),(n+7.8,0,True),(n+6,4.6),(n+1,5.2),(n-6,2.4)]
    return [(n-3.5,-6.5),(n+4.5,-6.5),(n+5,-6),(n+5,6),(n+4.5,6.5),(n-3.5,6.5),(n-4,6),(n-4,-6)]


SPEAR_HEAD = [(21.5, -1.7), (24.5, -3.1), (29.5, 0, True),
              (24.5, 3.1), (21.5, 1.7)]
SPEAR_BUTT = [(-27, -0.9), (-24, -1), (-24, 1), (-27, 0.9)]
#: Where the haft ends. The two-hand weapons have room for both fists
#: behind the grip point.
HAFT_BUTT = {"maul": -28.0, "club": -28.0, "gavel": -10.5}
SHOULDER_PAD = [(-7, -2), (-1, -6.5), (6, -4.5), (8.5, 1.5, True),
                (4, 3.5), (-2.5, 3), (-6.5, 1)]


def weapon_contact_outline(look, item):
    """Local damage surface before the weapon transform. No trail or handle."""
    if item in ('sword','dagger'):
        return smooth(blade_and_guard(item, look.get('sword','clean'))[0], 2)
    if item == 'hammer':
        return smooth(hammer_head(look['hammer']), 6 if look['hammer']=='club' else 2)
    if item == 'spear':
        return smooth(SPEAR_HEAD, 3)
    return None


def weapon_extent(look, item):
    """The points that bound the drawn weapon, in grip coordinates."""
    outline = weapon_contact_outline(look, item)
    if item == "hammer":
        return [*outline, (HAFT_BUTT[look["hammer"]], 0.)]
    if item == "spear":
        return [*outline, *SPEAR_BUTT]
    if item == "staff":
        return [(-10., 1.1), (-10., -1.1), (27., 3.), (27., -3.), (30., 0.)]
    return [*(outline or ()), (-5., 0.)]


@lru_cache(maxsize=None)
def body_outline(look_name):
    """The outer points of the drawn torso, and of the head with its ears, about
    their own pivots in figure units."""
    from . import _goblin_direction as direction
    painter, scale = Painter(look_name), 2.
    def outline(*parts):
        points = []
        for image, pivot in parts:
            alpha = image.getchannel("A").point(lambda a: 255 * (a > 60))
            for y in range(alpha.height):
                box = alpha.crop((0, y, alpha.width, y + 1)).getbbox()
                if box:
                    points += [((x - pivot[0]) / scale, (y - pivot[1]) / scale) for x in (box[0], box[2])]
        turns = [math.radians(a) for a in range(0, 360, 10)]
        return tuple({max(points, key=lambda q: q[0]*math.cos(a) + q[1]*math.sin(a)) for a in turns})
    return (outline(direction.torso(painter, scale, 0.)),
            outline(painter.head(scale, False, 0., False, 0.), painter.far_ear(scale)))


class Painter:
    """The parts of one look."""

    def __init__(self, look_name: str, *, eye_inset=None, eye_socket_darkness=None):
        self.L = LOOKS[look_name]
        self.pal = self.L["pal"]
        self.eye_inset, self.eye_socket_darkness = resolve_eye_parameters(
            look_name, eye_inset, eye_socket_darkness)

    def key(self, *rest) -> tuple:
        return (self.L["name"],) + rest

    # -- limbs ----------------------------------------------------------------------------
    def segment(self, S, length, r0, r1, fill, shade, wraps=False, kind="plain", *, root_join_radius=0.):
        """Split ink/fill. Optionally omit the buried proximal cap seam.

        root_join_radius is the radius guaranteed to lie inside the parent
        fill, in design units. Only proximal ink inside that disk is softened;
        the outline outside the torso and the pivot remain unchanged.
        """
        pal = self.pal

        def paint(p: Part):
            shape = anatomy_segment(length,r0,r1,kind)
            p.shape(shape, fill, pal["ink"], OW, shade=shade, d=(0.0, 1.1 * self.L["limb"]), corner_n=3)
            if wraps:
                for i in range(4):
                    x = length * (0.35 + 0.15 * i)
                    r = r0 + (r1 - r0) * x / length
                    p.inner([(x - 1.2, -r - 0.2), (x + 1.0, -r - 0.2), (x + 1.8, r + 0.2), (x - 0.4, r + 0.2)], pal["wrap"], corner=True, clip=shape)
                    p.line([(x + 1.0, -r), (x + 1.8, r)], pal["wrap_sh"], 0.35)

            if root_join_radius > 0.:
                # Soften the buried cap in a conservative, torso-contained
                # disk. This keeps exterior ink when the shoulder approaches
                # the silhouette during a turn. The fill is never modified.
                ramp = Image.new("L", (p.ink.width, 1))
                ramp.putdata([round(255*min(1.,max(0.,(x/S-p.half)/.6)))
                              for x in range(p.ink.width)])
                ramp = ramp.resize(p.ink.size, Image.Resampling.NEAREST)
                disk = Image.new("L",p.ink.size,255)
                d = ImageDraw.Draw(disk)  # raw-draw-ok: Write density in an L mask.
                cx,cy=p.pivot()
                for i in range(1,5):
                    radius=max(0.,root_join_radius-.12*i)*S
                    d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),fill=round(255*(4-i)/4))
                keep=ImageChops.lighter(disk,ramp)
                p.ink.putalpha(ImageChops.multiply(p.ink.getchannel("A"),keep))

        return piece(self.key("seg", round(length, 2), round(r0, 3), round(r1, 3), fill, shade, wraps, kind, root_join_radius), length + r0 + 3, S, paint, split=True)

    # -- head -----------------------------------------------------------------------------
    def head(self, S, blink: bool, squint: float, dead: bool, mouth: float, *, opposite=False):
        # Only head pieces depend on the eye parameters. Other parts share
        # their cache entries across variations of the same look.
        opposite = opposite and any(hat in self.L["hats"] for hat in ("earring", "iron_cap", "plumed_hat"))
        return piece(self.key("head", self.eye_inset, self.eye_socket_darkness,
                              blink, squint, dead, mouth, opposite), 44, S,
                     lambda p: self._paint_head(p, blink, squint, dead, mouth, opposite=opposite))

    def _eye_geometry(self, g):
        """Eye center and aperture scale in the side head's design units."""
        hs = self.L["head_scale"]
        delta = self.eye_inset - .25
        ex, ey = g["eye"]
        return ((ex - 1.8*delta)*hs, (ey - .45*delta)*hs,
                1. - .14*delta, 1. - .18*delta)

    def _paint_orbit(self, p, g, ex, ey):
        """Draw the orbital planes behind the eye, clipped to the skull."""
        darkness = self.eye_socket_darkness
        if darkness == 0.:
            return
        pal, hs = self.pal, self.L["head_scale"]
        depth = self.eye_inset
        delta = depth - .25
        color = blend(pal["skin"], pal["skin_sh"], darkness)
        if darkness > .5:
            color = blend(color, pal["ink"], .46*(darkness-.5))
        # The upper rim keeps the approved v4 geometry at depth .25.
        p.inner([(ex-(4.2+.8*delta)*hs, ey-(2.1+.6*delta)*hs),
                 (ex-.6*hs, ey-(3.7+1.1*delta)*hs),
                 (ex+(3.9+.4*delta)*hs, ey-(2.2+.6*delta)*hs),
                 (ex+(3.8+.4*delta)*hs, ey-.9*hs),
                 (ex-.6*hs, ey-1.2*hs),
                 (ex-(3.8+.8*delta)*hs, ey+.1*hs)], color, clip=g["cran"])
        # Deep-set eyes have a recessed lower plane as well as a brow rim.
        # Keep the contour local to the orbit, not across the cheek.
        recess = max(0., delta/.75)
        if recess > 0.:
            lower = blend(pal["skin"], color, .82*recess)
            p.inner([(ex-(3.5+1.0*recess)*hs, ey-.8*hs),
                     (ex+(3.0+.45*recess)*hs, ey-.9*hs),
                     (ex+(3.1+.8*recess)*hs, ey+(2.5+.8*recess)*hs),
                     (ex+.1*hs, ey+(3.0+1.25*recess)*hs),
                     (ex-(2.9+.9*recess)*hs, ey+(2.7+.5*recess)*hs)],
                    lower, clip=g["cran"])

    def _paint_lashes(self, p, ex, ey, eye_w, eye_h, blink, squint) -> None:
        """The upper lid as one dark line, and two lashes that sweep back from its
        outer corner. They go down with the lid when she blinks."""
        ink, w, top = self.pal["ink"], 3.1 * eye_w, 2.3 * eye_h * (1.0 - 0.55 * squint)
        corner = (ex - w, ey + 0.3 if blink else ey - 0.4)
        if not blink:
            p.line([corner, (ex - 0.62 * w, ey - 0.78 * top), (ex - 0.1 * w, ey - top), (ex + 0.85 * w, ey - 0.5 * top)], ink, 0.85)
        fall = -1.0 if blink else 1.0
        inner = (ex - 0.5 * w, ey + 0.3 if blink else ey - 0.86 * top)
        for root, out, up in ((corner, 4.0, 1.5 * fall), (inner, 3.6, 2.9 * fall)):
            tip, mid = (root[0] - out, root[1] - up), (root[0] - 0.55 * out, root[1] - 0.2 * up)
            nx, ny = 0.3 * up * fall, 0.8
            p.inner([(root[0], root[1] - ny), (mid[0] - nx, mid[1] - 0.8 * ny), (tip[0], tip[1], True),
                     (mid[0] + nx, mid[1] + 0.8 * ny), (root[0], root[1] + ny)], ink, n=4)

    def far_ear(self, S, *, opposite=False):
        ring = opposite and "earring" in self.L["hats"]

        def paint(p):
            ear = self._head_geometry()["far_ear"]
            p.shape(ear, self.pal["skin_far"], self.pal["ink"], OW, shade=self.pal["skin_far_sh"])
            if ring:
                self._paint_earring(p, ear)

        return piece(self.key("far_ear", ring), 44, S, paint)

    def _paint_earring(self, p, ear):
        tip, back = ear[2], ear[3]
        c = (tip[0] * 0.55 + back[0] * 0.45, tip[1] * 0.55 + back[1] * 0.45 + 2.0)
        p.ellipse(c, (1.9, 1.9), self.pal["gold"], self.pal["ink"], 0.5)
        p.ellipse(c, (1.0, 1.0), (0, 0, 0, 0))

    def _head_geometry(self):
        hs = self.L["head_scale"]
        return {k: (scaled(v, hs) if isinstance(v, list) else v) for k, v in HEADS[self.L["head"]].items()}

    def _paint_head(self, p: Part, blink, squint, dead, mouth, *, opposite=False) -> None:
        pal, ink, L = self.pal, self.pal["ink"], self.L
        g, hs, kind = self._head_geometry(), L["head_scale"], L["head"]
        if "hood" in L["hats"]:
            self._paint_hat(p, "hood_back", g)
        if opposite:
            for hat in L["hats"]:
                self._paint_hat_marker(p, hat)
        p.shape(g["ear"], pal["skin"], ink, OW, shade=pal["skin_sh"], light=pal["skin_lt"])
        p.inner(g["ear_in"], pal["ear_in"])
        if "earring" in L["hats"] and not opposite:
            self._paint_earring(p, g["ear"])
        p.shape(g["cran"], pal["skin"], ink, OW, shade=pal["skin_sh"], light=pal["skin_lt"], d=(2.6, 3.0))
        p.shape(g["nose"], pal["skin"], ink, OW, shade=pal["skin_sh"], light=pal["skin_lt"] if kind in ("bulb", "host", "brute") else None, d=(1.2, 1.5))
        ex, ey, eye_w, eye_h = self._eye_geometry(g)
        if kind != 'host':
            tip=max(g['nose'],key=lambda pt:pt[0])
            p.ellipse((tip[0]-3.0*hs,tip[1]+.55*hs),(.95*hs,.52*hs),pal['skin_sh'])
        self._paint_orbit(p, g, ex, ey)
        if dead:
            for s in (-1, 1):
                p.line([(ex - 2*eye_w, ey - 2*s*eye_h), (ex + 2*eye_w, ey + 2*s*eye_h)], ink, 0.9)
        elif blink:
            p.line([(ex - 2.6*eye_w, ey + 0.3), (ex + 2.4*eye_w, ey)], ink, 0.9)
        else:
            open_ = max(0.35, 1.0 - 0.55 * squint)*eye_h
            if L["eye"] == "glow":
                p.ellipse((ex, ey), (2.6*eye_w, 3.6 * open_), pal["eye"])
                p.ellipse((ex + 0.6*eye_w, ey - 1.0 * open_), (0.8*eye_w, 1.0 * open_), pal["eye_glow"])
            elif L["eye"] == "friendly":
                p.ellipse((ex, ey), (2.9*eye_w, 3.2*open_), pal["sclera"])
                p.ellipse((ex+.6*eye_w,ey), (1.05*eye_w,1.65*open_), ink)
                p.ellipse((ex+.25*eye_w,ey-.65*open_), (.43,.43), pal["eye_glow"])
            else:
                r = 2.65 if kind == "brute" else 3.1
                w = r*eye_w
                aperture=[(ex-w,ey-.5),(ex-w*.35,ey-r*.72*open_-.35*squint),
                          (ex+w*.9,ey-r*.29*open_+.55*squint), (ex+w*.85,ey+r*.45*open_),
                          (ex,ey+r*.74*open_),(ex-w*.72,ey+r*.4*open_)]
                p.inner(aperture,pal['sclera'],n=3)
                p.ellipse((ex+.85*eye_w,ey),(.95*eye_w,1.35*open_),ink)
                p.ellipse((ex+.52*eye_w,ey-.55*eye_h),(.38,.38),pal['eye_glow'])
        # A heavy brow slanting down to the nose: the scowl.
        bx, by = ex, ey - 3.6*eye_h + (0.8 if squint > 0.3 else 0.0)
        heavy = 1.38 if kind == "brute" else 1.0
        brow_lift = (1.0-squint)*.25 if kind != 'host' else 0.
        # A brow over lashes is higher, so that each has its own place.
        by -= brow_lift + (0.9 if L["lashes"] else 0.)
        p.inner([(bx - 4.2, by + .15), (bx - 1.5, by - .95*heavy),
                 (bx + 1.1, by - .7*heavy), (bx + 4.4, by + .8+.55*squint, True),
                 (bx + 3.7, by + 1.5+.55*squint), (bx - 3.8, by + .85)],
                blend(pal['skin'],pal['skin_sh'],.72))
        if L["eye"] == "friendly" and squint < .35:
            p.line([(bx-3.4,by-.6),(bx-.5,by-1.45),(bx+3.5,by-.65)], ink, .65)
        else:
            p.line([(bx - 3.9, by + .1), (bx - .8, by - .5), (bx + 4.1, by + 1.05+.55*squint)],
                   ink, .78 * heavy)
        if L["lashes"] and not dead:
            self._paint_lashes(p, ex, ey, eye_w, eye_h, blink, squint)
        self._paint_mouth(p, g, hs, kind, mouth)
        if "mustache" in L["hats"]:
            nx, ny = 13.0, 6.8
            for side in (-1, 1):
                pts = [(nx, ny - 0.8), (nx + side * 4.5, ny - 0.2), (nx + side * 7.5, ny - 2.6, True), (nx + side * 6.5, ny + 1.2), (nx + side * 2.0, ny + 1.4)]
                p.shape(pts, H("#3A2A1C"), ink, OW * 0.6, corner_n=4)
        for hat in L["hats"]:
            self._paint_hat(p, hat, g, markers=not opposite)

    def _paint_mouth(self, p: Part, g, hs, kind, mouth) -> None:
        pal, ink = self.pal, self.pal["ink"]
        (ax, ay), (cx, cy) = [(q[0] * hs, q[1] * hs) for q in g["mouth"]]
        if mouth > 0.0:
            drop = 2.5 + 4.0 * mouth
            jaw = [(ax-5.0,ay-2.2),(ax-.5,ay-.8),(cx+1.0,cy-.5),
                   (cx+1.9,cy+drop*.60),(cx-.4,cy+drop+1.3),
                   (ax+.2,ay+drop+1.1),(ax-5.0,ay+drop*.40)]
            p.shape(jaw,pal['skin'],ink,OW*.83,shade=pal['skin_sh'],d=(1.1,1.2),corner_n=4)
            cavity=[(ax-.5,ay-.5),(cx+.1,cy-.6),(cx-.1,cy+drop*.62),
                    (cx-1.3,cy+drop-.35),(ax+1,ay+drop*.68)]
            p.inner(cavity,pal['mouth'],clip=jaw,n=3)
            p.inner([(ax+1,ay+drop*.45),(cx-2,cy+drop*.50),
                     (cx-1.8,cy+drop*.85),(ax+2,ay+drop*.76)],
                    blend(pal['mouth'],pal['ear_in'],.55),clip=cavity)
            for tx in (ax + 2, cx - 3):
                p.inner([(tx - 0.8, ay - 0.2), (tx + 0.8, ay - 0.2), (tx, ay + 2.0)], pal["tooth"], corner=True)
            if kind == "host":
                p.inner([(ax + 4.2, ay - 0.1), (ax + 5.8, ay - 0.1), (ax + 5.0, ay + 2.2)], pal["gold"], corner=True)
            p.inner([(cx - 2.6, cy + drop - 0.2), (cx - 1.0, cy + drop - 0.4), (cx - 1.8, cy + drop - 2.4)], pal["tooth"], corner=True)
            return
        if kind == "host":
            # A showman's grin with a gold tooth.
            mid = ((ax + cx) / 2, (ay + cy) / 2 + 2.0)
            p.shape([(ax, ay - 0.6), (cx + 0.8, cy - 1.6, True), mid], pal["mouth"], ink, OW * 0.6, corner_n=4)
            p.inner([(ax + 2.5, ay - 0.3), (cx - 0.5, cy - 1.2), (cx - 1.5, cy + 0.2), (ax + 3.0, ay + 0.6)], pal["tooth"], corner=True)
            p.inner([(ax + 5.5, ay - 0.1), (ax + 7.0, ay - 0.3), (ax + 7.0, ay + 0.8), (ax + 5.5, ay + 0.9)], pal["gold"], corner=True)
            return
        mid = ((ax + cx) / 2, (ay + cy) / 2 + 0.9)
        p.line([(ax, ay), mid, (cx, cy - (1.4 if self.L["eye"] == "friendly" else 0.))], ink, 1.0)
        # Underbite fangs over the lip.
        for tx, h in ((ax + 2.2, g["fangs"][0]), (cx - 2.0, g["fangs"][1])):
            ty = ay + (cy - ay) * ((tx - ax) / (cx - ax)) + 0.6
            w = 0.9 if h < 3 else 1.4
            pts = [(tx - w, ty + 0.4), (tx + w, ty + 0.4), (tx + 0.3, ty - h)]
            p.inner(pts, pal["tooth"], corner=True)
            p.line(pts + [pts[0]], ink, 0.45)
        if "nose_ring" in self.L["hats"]:
            p.arc((16.0 * hs, 2.8 * hs), 2.0, 300, 200, pal["gold"], 0.9)

    def _paint_hat_marker(self, p: Part, hat: str) -> None:
        pal, ink = self.pal, self.pal["ink"]
        if hat == "iron_cap":
            p.shape([(-3, -12), (-6, -17), (-10, -19.5, True), (-7.5, -14.5), (-6.5, -11.5)], pal["bone"], ink, OW, shade=pal["bone_sh"], d=(0.8, 0.8))
        elif hat == "plumed_hat":
            p.shape([(-4, -16), (-12, -22), (-22, -24, True), (-15, -19), (-6, -13.5)], H("#F2E7C9"), ink, OW * 0.8, shade=H("#CDBF9A"), d=(0.8, 0.8))

    def _paint_hat(self, p: Part, hat: str, g, *, markers=True) -> None:
        pal, ink = self.pal, self.pal["ink"]
        if hat == "iron_cap":
            cap = [(-11.5, -4), (-10, -10), (-2, -12.8), (7, -11), (11.5, -6), (12, -3.5), (0, -5.5)]
            p.shape(cap, pal["iron"], ink, OW, shade=pal["iron_sh"], light=pal["iron_lt"], d=(1.4, 1.6))
            p.inner([(-9,-8),(-3,-11.5),(2,-11.8),(3,-7.7),(-2,-6.5),(-8,-7)],
                    blend(pal['iron'],pal['iron_lt'],.66),clip=cap)
            p.line([(-11, -4.4), (0, -5.6), (12, -3.8)], pal["iron_sh"], 0.8)
            p.line([(-9.5,-5.3),(0,-6.6),(9.5,-5.5)],pal['iron_lt'],.5)
            for x in (-7.5, -1.5, 5):
                p.ellipse((x, -6.4 + (0.3 if x > 0 else 0)), (0.7, 0.7), pal["iron_lt"])
        elif hat == "caps_crown":
            # Hammered bottle caps on a brass band.
            band = [(-10.5, -9.5), (-3, -12.5), (6, -12), (9.5, -9.5), (9.0, -7.0), (-2.5, -9.6), (-10.2, -6.8)]
            p.shape(band, pal["gold"], ink, OW, shade=pal["gold_sh"], d=(0.8, 1.0))
            for x, y in ((-8, -11.5), (-2.5, -13.8), (3.5, -13.5), (8, -11.2)):
                p.shape([(x - 2.2, y + 1.6), (x - 1.6, y - 1.5), (x, y - 2.6, True), (x + 1.6, y - 1.5), (x + 2.2, y + 1.6)], pal["gold"], ink, OW * 0.8, shade=pal["gold_sh"], d=(0.6, 0.8), corner_n=3)
                p.ellipse((x, y - 0.4), (0.8, 0.8), H("#C0392B"))
        elif hat == "plumed_hat":
            p.shape([(-8, -9), (-6, -16), (2, -18.5), (8, -15), (9, -9)], pal["cloth"], ink, OW, shade=pal["cloth_sh"], light=pal["cloth_lt"], d=(1.4, 1.4))
            p.inner([(-7.8, -11.5), (8.8, -11.2), (8.9, -9.3), (-7.9, -9.4)], pal["gold"], corner=True)
            p.shape([(-15, -6.5), (-4, -10.5), (11, -9.5), (17, -6.0, True), (8, -7.0), (-5, -7.0), (-14, -4.5)], pal["cloth"], ink, OW, shade=pal["cloth_sh"], d=(0.6, 1.0))
        elif hat == "hood_back":
            p.shape([(-15, 4), (-16, -6), (-10, -13), (-1, -15), (8, -13), (12, -8), (4, -6), (-6, -2), (-8, 8)], pal["cloth"], ink, OW, shade=pal["cloth_sh"], d=(1.6, 1.8))
        elif hat == "hood":
            p.shape([(-12.5, -3), (-10.5, -10.5), (-2, -14.5), (7, -13), (12.5, -7.5), (11, -5.5), (4, -9), (-4, -8.5), (-8, -1)], pal["cloth"], ink, OW, shade=pal["cloth_sh"], light=pal["cloth_lt"], d=(1.2, 1.4))
        elif hat == "bandana":
            p.shape([(-12.5, -5), (-9.5, -11), (-1, -13.5), (8, -11.5), (11.5, -7.5), (10.5, -5.5), (0, -7.5), (-11, -2.5)], pal["cloth"], ink, OW, shade=pal["cloth_sh"], d=(0.9, 1.1))
            p.shape([(-12, -4), (-17, -1), (-19.5, 3, True), (-15, 1), (-11.5, -1.5)], pal["cloth"], ink, OW * 0.8, shade=pal["cloth_sh"], d=(0.6, 0.8))
            for c in ((-4, -10), (3, -10.5), (7.5, -8.5)):
                p.ellipse(c, (0.7, 0.7), pal["cloth_lt"])
        elif hat == "headwrap":
            wrap = [(-12.5, -3), (-11.5, -10), (-3, -14.5), (7, -13.5), (12, -8), (11.5, -5), (2, -7), (-8, -4)]
            p.shape(wrap, pal["cloth"], ink, OW, shade=pal["cloth_sh"], light=pal["cloth_lt"], d=(1.2, 1.4))
            p.line([(-10, -6), (0, -11), (10, -8)], pal["cloth_sh"], 0.6)
            p.line([(-11, -9), (-1, -13), (8, -12)], pal["cloth_sh"], 0.6)
            p.shape([(-11, -4), (-17, 3), (-15, 8, True), (-12.5, 2), (-9, -2)], pal["cloth"], ink, OW * 0.8, shade=pal["cloth_sh"], d=(0.6, 0.8))
        elif hat == "bow":
            # Behind the crown, where the ear does not cover it.
            x, y = -3.0, -12.5
            for side in (-1, 1):
                p.shape([(x, y), (x + side * 4.0, y - 4.2), (x + side * 7.6, y - 4.0), (x + side * 7.2, y + 2.6), (x + side * 3.8, y + 2.4)],
                        pal["ribbon"], ink, OW * 0.8, shade=pal["ribbon_sh"], d=(0.8, 1.0))
            p.ellipse((x, y - 0.4), (1.9, 2.1), pal["ribbon"], ink, OW * 0.8)
        elif hat == "scarf":
            p.shape([(-7, 7), (3, 9.5), (12, 8), (11, 12.5), (2, 14), (-7, 11.5)], pal["cloth"], ink, OW, shade=pal["cloth_sh"], light=pal["cloth_lt"], d=(0.8, 1.0))
            p.shape([(-6, 10), (-11, 17), (-8.5, 19, True), (-3.5, 12)], pal["cloth"], ink, OW * 0.8, shade=pal["cloth_sh"], d=(0.6, 0.8))
            for x in (-2, 3, 8):
                p.line([(x, 9.2), (x - 0.6, 13.2)], pal["cloth_lt"], 0.5)
        elif hat == "feathers":
            p.shape([(-10.5, -6), (-2, -11.8), (8, -10), (8.5, -8), (-1.5, -9.5), (-10, -4)], pal["bone"], ink, OW * 0.7, shade=pal["bone_sh"], d=(0.4, 0.6))
            for base, tip, col in (((-4, -11), (-9, -24), pal["cloth"]), ((-1, -11.6), (1, -25), pal["eye"]), ((2, -11.2), (9, -22), pal["cloth_lt"])):
                mx, my = (base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2
                nx, ny = -(tip[1] - base[1]) * 0.12, (tip[0] - base[0]) * 0.12
                p.shape([base, (mx + nx, my + ny), (tip[0], tip[1], True), (mx - nx, my - ny)], col, ink, OW * 0.6, corner_n=4)
            for c in ((-6.5, -8.0), (-2.5, -10.2), (2.0, -10.0), (5.8, -9.0)):
                p.ellipse(c, (0.9, 0.9), pal["eye"], ink, 0.3)
        if markers:
            self._paint_hat_marker(p, hat)

    # -- torso ----------------------------------------------------------------------------
    def torso(self, S, twist=0., *, yaw=None, opposite=False):
        """The shared anatomical projection; explicit yaw or authored twist."""
        from . import _goblin_direction as direction
        return direction.torso(self, S, direction.chest_yaw(twist) if yaw is None else yaw, opposite=opposite)

    def pauldron(self, S):
        """Iron over the near shoulder, about the shoulder joint."""
        pal, ink = self.pal, self.pal["ink"]

        def paint(p: Part):
            p.shape(SHOULDER_PAD, pal["iron"], ink, OW, shade=pal["iron_sh"],
                    light=pal["iron_lt"], d=(1.2, 1.4))
            p.inner([(-6,-1),(-1,-5.6),(3,-4.7),(2,-1),(0,1),(-5,1)],
                    blend(pal['iron'],pal['iron_lt'],.55),clip=SHOULDER_PAD)
            p.inner([(-6,1),(-1,1.7),(4,.8),(7.7,1.4),(4,3),(-2,2.7)],
                    pal['iron_sh'],clip=SHOULDER_PAD)
            p.line([(-5, -1), (0, -4.5), (6.5, -2.8)], pal["iron_sh"], 0.7)
            for c in ((-3.0, 0.0), (2.5, -1.8), (6.3, 0.8)):
                p.ellipse(c, (0.7, 0.7), pal["iron_lt"])
            for c in ((0.5, -6.6), (5.0, -5.4)):
                p.shape([(c[0] - 1.4, c[1] + 0.8), (c[0], c[1] - 2.6, True), (c[0] + 1.4, c[1] + 0.8)], pal["iron_lt"], ink, OW * 0.6, corner_n=1)

        return piece(self.key("pauldron"), 14, S, paint)

    # -- hands and feet ------------------------------------------------------------------------
    def hand(self, S, near: bool):
        pal = self.pal
        fill, sh = (pal["skin"], pal["skin_sh"]) if near else (pal["skin_far"], pal["skin_far_sh"])
        k = HAND * (1.0 + 0.45 * (self.L["limb"] - 1.0))

        def paint(p: Part):
            fist=scaled([(-3,-1.8),(-1.9,-2.5),(.1,-2.5),(1.1,-3.2),
                         (2.6,-2.8),(3.5,-2.1),(4.2,-.6),(4.2,1.5),
                         (2.7,3),(.5,3.1),(-2.1,2.5),(-3.2,.4)],k)
            p.shape(fist,fill,pal['ink'],OW,shade=sh,d=(.9,1.0))
            # Knuckles and a folded thumb over the palm.
            p.line(scaled([(1.1,-2.7),(1.8,-.8)],k),sh,.53*k)
            p.line(scaled([(2.9,-2.3),(3.4,-.65)],k),sh,.53*k)
            p.line(scaled([(-1.5,.3),(.4,-.2),(1.65,.7),(1.0,1.8)],k),sh,.55*k)
            p.inner(scaled([(3.4,-1.3),(4.45,-.85),(3.8,-.2)],k),pal['nail'],clip=fist)

        return piece(self.key("hand", near), 14, S, paint)

    def grip_hand(self, S, near: bool):
        """A fist closed on a haft that runs along +x, thumb to the head side.

        The near hand shows its back: the knuckles, then the first finger
        bones as they go over the haft. The far hand shows the fingertips that
        come round the haft, and its thumb."""
        pal = self.pal
        fill, sh = (pal["skin"], pal["skin_sh"]) if near else (pal["skin_far"], pal["skin_far_sh"])
        lit = blend(fill, pal['skin_lt'], .5 if near else .2)
        k = HAND * (1.0 + 0.45 * (self.L["limb"] - 1.0))

        def paint(p: Part):
            def finger(x, top, bottom, w=1.12):
                outline = scaled([(x-w,top+.5),(x-w*.5,top-.35),(x+w*.5,top-.35),(x+w,top+.5),
                                  (x+w,bottom-.7),(x+w*.5,bottom+.1),(x-w*.5,bottom+.1),(x-w,bottom-.7)],k)
                p.shape(outline, fill, pal['ink'], OW*.62, shade=sh, d=(.35,.5))
                p.line(scaled([(x-w*.35,top+.7),(x-w*.35,top+1.8)],k), lit, .5*k)
            if near:
                thumb = scaled([(2.6,-2.6),(4.4,-2.5),(5.5,-1.5),(5.2,-.4),(3.2,-.3)],k)
                p.shape(thumb, fill, pal['ink'], OW*.8, shade=sh, d=(.4,.5))
                for i in range(4):
                    finger(-3.05+2.05*i, -.3, 3.3-.35*abs(i-1.6))
                back = scaled([(-4.3,-2.2),(-3.1,-3.7),(.3,-4.1),(3.2,-3.4),(4.2,-1.6),(4.1,.5),
                               (3.0,1.0),(2.05,.55),(1.0,1.05),(0,.6),(-1.05,1.05),(-2.05,.6),(-3.1,1.0),(-4.2,.4)],k)
                p.shape(back, fill, pal['ink'], OW, shade=sh, d=(.8,.9))
                p.inner(scaled([(-3.3,-2.2),(-.3,-3.3),(2.4,-2.7),(2.4,-1.3),(-3.1,-.9)],k), lit, clip=back)
                for x in (-1.05, 1.0, 3.0):
                    p.line(scaled([(x,.8),(x-.1,-.4)],k), sh, .5*k)
            else:
                palm = scaled([(-4.2,-1.4),(-3.2,-3.2),(.2,-3.7),(3.2,-3.1),(4.2,-1.2),(4.1,1.6),
                               (2.6,3.1),(-2.6,3.1),(-4.1,1.6)],k)
                p.shape(palm, fill, pal['ink'], OW, shade=sh, d=(.8,.9))
                for i in range(4):
                    finger(-3.05+2.05*i, -1.5+.25*abs(i-1.6), 2.9)
                    p.inner(scaled([(-3.6+2.05*i,-1.3),(-2.6+2.05*i,-1.3),(-2.8+2.05*i,-.5),(-3.4+2.05*i,-.5)],k), pal['nail'])

        return piece(self.key("grip_hand", near), 16, S, paint)

    def foot(self, S, near: bool):
        """A long clawed foot; its pivot is the ankle, its sole 3.6 below."""
        pal = self.pal
        fill, sh = (pal["skin"], pal["skin_sh"]) if near else (pal["skin_far"], pal["skin_far_sh"])
        k = 1.0 + 0.3 * (self.L["limb"] - 1.0)
        sole = (0.0, 3.6)

        def paint(p: Part):
            foot = scaled([(-3.5, -2.0), (1.5, -3.2), (7, -2.4), (13.5, 0.2), (16.5, 2.2, True), (12.5, 3.6), (-3.0, 3.6), (-4.6, 1.2)], k, sole)
            p.shape(foot, fill, pal["ink"], OW, shade=sh, light=pal["skin_lt"] if near else None, d=(1.1, 1.3))
            for tx,ty in ((10.0,.6),(12.8,1.0)):
                p.line(scaled([(tx,ty),(tx+.7,ty+1.2),(tx+1.,3.4)],k,sole),sh,.55*k)
                p.inner(scaled([(tx+.8,2.3),(tx+1.7,2.7),(tx+1.1,3.4)],k,sole),pal['nail'],clip=foot)
            p.inner(scaled([(16.0, 1.5), (18.0, 2.9), (15.6, 3.3)], k, sole), pal["nail"], corner=True)

        return piece(self.key("foot", near), 24, S, paint)

    # -- the held item ----------------------------------------------------------------------
    def weapon(self, S, item: str):
        """The held item pointing along +x from the fist (``goblin_side.WEAPON_REACH``)."""
        if item == "bow":
            return self.bow(S, (-1.5, 0.0), False)
        return piece(self.key("weapon", item), 36, S, lambda p: self._paint_weapon(p, item))

    def bow(self, S, nock, arrow_nocked: bool):
        """Draw the string through the draw hand in grip coordinates."""
        x, y = (round(q * 4.0) / 4.0 for q in nock)
        return piece(self.key("bow", x, y, arrow_nocked), 42, S,
                     lambda p: self._paint_bow(p, (x, y), arrow_nocked))

    def _paint_bow(self, p: Part, nock, arrow_nocked: bool) -> None:
        pal, ink = self.pal, self.pal["ink"]
        x, y = nock
        flex = min(4.0, max(0.0, (-x - 1.5) * 0.18))
        tip = 1.0 - flex
        string = [(tip, -16.5), nock, (tip, 16.5)]
        p.line(string, ink, 1.5)
        p.line(string, pal["metal_lt"], 0.65)
        for side in (-1, 1):
            limb = [(-1.6, side), (1.8, 8.0 * side), (tip - 1.0, 16.5 * side),
                    (tip + 1.1, 16.8 * side, True), (4.5, 9.0 * side), (1.0, side)]
            p.shape(limb, pal["wood"], ink, OW * 0.7, corner_n=3)
            p.line([(1.2, 3.0 * side), (3.0, 8.5 * side), (tip, 15.2 * side)],
                   pal["wood_lt"], 0.75)
        p.shape([(-2.5, -2.5), (1.7, -2.5), (1.7, 2.5), (-2.5, 2.5)],
                pal["leather"], ink, OW * 0.6, corner_n=1)
        if arrow_nocked:
            end = x + 34.0
            p.line([(x, y), (end - 3.0, y)], ink, 1.8)
            p.line([(x, y), (end - 3.0, y)], pal["wood_lt"], 0.65)
            p.shape([(end - 4.0, y - 1.8), (end, y, True), (end - 4.0, y + 1.8)],
                    pal["metal_lt"], ink, OW * 0.5, corner_n=1)
            p.line([(x + 1.2, y - 1.3), (x + 4.0, y)], pal["cloth_lt"], 1.3)

    def _paint_weapon(self, p: Part, item: str) -> None:
        pal, ink = self.pal, self.pal["ink"]
        if item in ("sword", "dagger"):
            style = self.L.get("sword", "clean")
            p.shape([(-6.0, -1.2), (7.4, -1.2), (7.4, 1.2), (-6.0, 1.2)], pal["grip"], ink, OW * 0.8, corner_n=1)
            for x in (-2.0, 0.0, 2.0):
                p.line([(x, -1.0), (x + 0.8, 1.0)], pal["leather"] if style != "clean" else pal["metal_sh"], 0.4)
            p.ellipse((-5.8, 0), (1.5, 1.5), pal["metal_sh"], ink, OW * 0.45)
            blade, guard = blade_and_guard(item, style)
            # The guard is in front of the fist, and wide enough to see.
            guard = [((x - 3.6) * 1.15 + 7.4, y * 1.35) for x, y in guard]
            p.shape(blade, pal["metal"], ink, OW * 0.85, shade=pal["metal_sh"], d=(0.0, 1.2), corner_n=2)
            tip=max(blade,key=lambda q:q[0]); tx,ty=tip[:2]
            p.inner([(5,-.1),(tx-3,-.1),(tx,ty),(tx-4,1.6),(5,1.45)],
                    blend(pal['metal'],pal['metal_sh'],.64),clip=blade,corner=True)
            p.line([(6,-.8),(tx-5,-.9),(tx-1,ty)],pal['metal_lt'],.54)
            p.shape(guard, pal["leather"] if style != "clean" else pal["grip"], ink, OW * 0.8, corner_n=1)
            if style == "rusty" and item == "sword":
                for c, r in (((9, 0.6), 0.9), ((17, -0.6), 0.7), ((22, 0.4), 0.6)):
                    p.ellipse(c, (r * 1.3, r), pal["rust"])
        elif item == "spear":
            haft = [SPEAR_BUTT[0], (23, -1.25), (23, 1.25), SPEAR_BUTT[-1]]
            p.shape(haft, pal["wood"], ink, OW * 0.8, shade=pal["wood_sh"], d=(0, 0.8), corner_n=1)
            p.line([(-25, -0.55), (19, -0.6)], pal["wood_lt"], 0.75)
            for x in (-17, -15.5, -2.5, -1, 18.5, 20):
                p.line([(x, -1.1), (x + 1.25, 1.1)], pal["leather"], 0.85)
            p.line([(-26, -1.0), (-26, 1.0)], pal["metal_sh"], 1.4)
            p.shape(SPEAR_HEAD, pal["metal"], ink, OW * 0.8, shade=pal["metal_sh"], d=(0, 1.0), corner_n=3)
            p.line([(22, 0), (24.5, -0.45), (28.5, 0)], pal["metal_lt"], 0.7)
        elif item == "staff":
            p.shape([(-10, -1.1), (22, -1.3), (24, -2.4, True), (25, 1.4), (-10, 1.1)], pal["wood"], ink, OW * 0.8, shade=pal["wood_sh"], d=(0, 0.8), corner_n=2)
            p.ellipse((27.0, 0.0), (3.0, 3.0), pal["eye"], ink, OW * 0.8)
            p.ellipse((26.2, -0.9), (1.0, 1.0), pal["eye_glow"])
            for x in (-4, 6, 16):
                p.line([(x, -1.2), (x + 1.2, 1.2)], pal["wood_sh"], 0.5)
        else:  # hammer: a maul, a club or a tavern gavel on a haft
            kind = self.L["hammer"]
            n = {"maul": 21.0, "club": 19.0, "gavel": 19.0}[kind]
            butt = HAFT_BUTT[kind]
            wrap = 6 if kind == "gavel" else 12
            p.shape([(butt, -1.5), (n, -1.7), (n, 1.7), (butt, 1.5)], pal["wood"], ink, OW * 0.8, shade=pal["wood_sh"], d=(0, 1.0), corner_n=1)
            for x in (butt + 1.5 + 2.0 * i for i in range(wrap)):
                p.line([(x, -1.4), (x + 0.9, 1.4)], pal["leather"], 0.5)
            if kind == "maul":
                head = hammer_head(kind)
                p.shape(head, pal["iron"], ink, OW, shade=pal["iron_sh"], light=pal["iron_lt"], d=(1.4, 1.6), corner_n=2)
                p.inner([(n-3.8,-6.9),(n+4.4,-6.9),(n+5.7,-5.3),(n-3.7,-4.8)],pal['iron_lt'],clip=head,corner=True)
                p.inner([(n+3.6,-5.2),(n+6.3,-6.1),(n+6.3,7.1),(n+3.5,5.5)],pal['iron_sh'],clip=head,corner=True)
                p.inner([(n-3.4,4.9),(n+3.6,5.5),(n+6,7.1),(n-4,7.1)],blend(pal['iron'],pal['iron_sh'],.65),clip=head,corner=True)
                for y in (-4.5, 0, 4.5):
                    p.ellipse((n+.8,y),(.82,.82),pal['iron_sh'])
                    p.ellipse((n+.6,y-.25),(.49,.49),pal['iron_lt'])
                p.line([(n+4.4,-1.9),(n+2.5,-.4),(n+3.2,.3)],pal['iron_lt'],.55)
                p.line([(n - 4.0, -7.2), (n - 4.0, 7.2)], pal["iron_sh"], 0.7)
            elif kind == "club":
                head = hammer_head(kind)
                p.shape(head, pal["stone"], ink, OW, shade=pal["stone_sh"], light=pal["stone_lt"], d=(1.4, 1.6))
                for c in ((n + 2, -2.4), (n + 4.5, 2.0), (n - 1.5, 1.5)):
                    p.ellipse(c, (1.0, 0.8), pal["stone_sh"])
            else:
                head = hammer_head(kind)
                p.shape(head, pal["wood"], ink, OW, shade=pal["wood_sh"], light=pal["wood_lt"], d=(1.4, 1.4), corner_n=2)
                for y in (-4.2, 4.2):
                    p.inner([(n - 4, y - 1.0), (n + 5, y - 1.0), (n + 5, y + 1.0), (n - 4, y + 1.0)], pal["gold"], corner=True)
                    p.line([(n - 4, y + 1.0), (n + 5, y + 1.0)], pal["gold_sh"], 0.4)
