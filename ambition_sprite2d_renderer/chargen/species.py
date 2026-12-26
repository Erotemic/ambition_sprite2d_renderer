"""Heads: the human head and anthropomorphic animal heads on the same body.

Jon, 2026-10-23: "characters can have different species heads for a bojack
horseman style flavor to the world ... A horse head seems like a good first
test", and: "every humanoid head needs the fresh anthropomorphic design."
Every head here is drawn fresh, from the same primitives as the rest of the
generator (a loft of rings, relief bumps, 3D points); none reuses, traces or
adapts an existing animal's art (the companion dog, the gnu, the birds).

A head is a :class:`HeadModel`: its loft (with the face's relief), its skull
(the loft without relief: what hair and hats sit on), and a face *layout*:
where the eyes, brows, nose and mouth are, as angles round the head and
fractions of its height. The expression system (``face``) draws on any
layout, so every species has the same brows, lids, gaze and visemes.

Fractions ``f`` run from the crown (0) to the chin (1); angles ``alpha`` from
the front (0) toward the character's left (+90).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .family import face_construction, family_of
from .nasal import CartoonNose, NasalForm, tip_roundness
from .geometry import Loft, RingKey, gauss, lerp, interp_knots, smoothstep, wrap180
from .spec import SPECIES

#: A species' head height against a human's of the same build.
HEAD_SCALE = {"human": 1.0, "horse": 1.16, "dog": 1.05, "cat": 0.98, "bird": 1.0, "pigeon": 0.94, "sea_lion": 1.02, "alligator": 0.64, "finch": 0.94,
              "rabbit": 1.0, "bear": 1.12, "ram": 1.08, "owl": 1.05, "nautilus": 1.16, "elephant": 1.18, "cephalopod": 1.25, "tortoise": .96, "walrus": 1.12, "goose": .96}
#: Coats: fur and feathers, by species.
COATS: Dict[str, Tuple[str, ...]] = {
    "horse": ("#7a4a2c", "#5c3a24", "#a8672f", "#2e2622", "#8d8a86", "#c9a26a", "#e6dfd2", "#4a3528"),
    "dog": ("#c08a4e", "#8a5a34", "#e4cfa6", "#3a3230", "#a9a39b", "#d7a45c", "#6e4a33", "#f0e8da"),
    "cat": ("#d68c4a", "#8b8580", "#3a3436", "#e8dcc8", "#b97a46", "#c9b9a4", "#5e5550", "#f2ece2"),
    "bird": ("#3f6f9e", "#c9473a", "#e3c24a", "#5b8f4f", "#ece6da", "#2e2c34", "#8a6a9e", "#d98a3e"),
    # Blue-bar grey, ash red, white, brown, black: the town pigeon's morphs.
    "pigeon": ("#8b94a3", "#7a8292", "#9aa2ae", "#5d6370", "#a77a68", "#e9e6e0", "#6b5a50", "#3c3d44"),
    "goose": ("#f1ede3", "#c3bdb0", "#a99d8c", "#77736f"),
    "sea_lion": ("#c9a876", "#b8946a", "#d4b384", "#a9804f", "#4e3628", "#5c4232", "#3e3029", "#6b4a32"),
    # Dark olive to near black hides.
    "alligator": ("#3d4a2e", "#2f3a26", "#4a5434", "#2a2f24", "#424a30", "#55603a", "#33392a", "#262a20", "#efece3"),
    # A house finch's streaky brown, a goldfinch's yellow, a greenfinch's
    # olive, a zebra finch's grey, a bullfinch's rose, a chaffinch's chestnut.
    "finch": ("#8a6a50", "#e2bb32", "#7c8048", "#8c8c8e", "#c46a5a", "#9a5a3a", "#b8955e", "#6e6258"),
    # Wild agouti, white, grey, black, fawn, cream, chocolate.
    "rabbit": ("#b8916a", "#ece7de", "#8e8984", "#3a3432", "#c9a27a", "#dcc09a", "#6e5544", "#a08a74"),
    # Brown, dark, black, cinnamon, honey, polar white.
    "bear": ("#6a4a32", "#4a3628", "#2c2624", "#80583a", "#a47a50", "#eee8dc", "#5a4232", "#3a2e28"),
    # Wool white, cream, a black face, a brown goat, tan, grey.
    "ram": ("#ece4d2", "#ddd0b6", "#3a3230", "#8a6e52", "#b49a78", "#9a928a", "#c9bda8", "#6e6258"),
    # Tawny, a barn owl's buff, grey, snowy white, dark brown.
    "walrus": ("#8a7265", "#a68d7a", "#6b554b", "#b39584"),
    "tortoise": ("#8e8960", "#9f906c", "#777c55", "#a69b70", "#7b7762"),
    "cephalopod": ("#858eaa", "#9c879d", "#748e99", "#aa8186", "#747587"),
    "elephant": ("#89858a", "#8e817c", "#9c9290", "#777d85", "#777274"),
    "nautilus": ("#bd8870", "#ae795e", "#c39574", "#a46e58", "#b99079", "#d2ab87"),
    "owl": ("#8a6a4a", "#c9a06a", "#9a9690", "#ece6da", "#6e5440", "#b88a56", "#7a7068", "#a88460"),
}
#: The alligator's albino coat: white to pale cream (its eyes are pink-red).
ALBINO = "#efece3"
#: Coats where the sexes differ: a sea lion cow is blonde to tan, a bull dark brown.
COATS_BY_SEX: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "sea_lion": {"female": ("#c9a876", "#b8946a", "#d4b384", "#a9804f", "#c2a27a", "#9a7a56"),
                 "male": ("#4e3628", "#5c4232", "#3e3029", "#6b4a32", "#584538", "#47382f")},
}


@dataclass
class HeadModel:
    species: str
    keys: List[RingKey]
    bumps: list
    #: Where the face's parts sit (see the module doc). ``eye_open``: the
    #: height of an animal's eye for its width; such an eye has a full contour,
    #: and ``iris`` is the part of it that the iris fills.
    layout: Dict[str, float] = field(default_factory=dict)
    #: The ear: ``human``, ``horse``, ``dog_floppy``, ``dog_pointed``, ``cat``,
    #: ``flap`` (a small rolled ear flap), ``none``.
    ears: str = "human"
    #: What the head's hair is: ``human`` (the spec's style), ``mane``,
    #: ``tuft``, ``crest``, ``none`` (a sleek coat).
    hair: str = "human"
    #: Below this ``f`` and in front, the muzzle (a second colour), or None.
    muzzle_f: float = 0.0
    #: How far round from the front the muzzle's colour reaches (degrees).
    muzzle_alpha: float = 75.0
    #: The neck's front (the throat) is in the muzzle's colour too.
    throat: bool = False
    #: The neck is iridescent (a pigeon's): green over purple at its sides
    #: and front, from this ``f`` of the head down; 0 for none.
    sheen: float = 0.0
    #: How strong the sheen's green and purple are on the coat.
    sheen_strength: float = 1.0
    #: Where the neck enters the head (a fraction ``f``): the neck's top ring
    #: is fitted inside the head's ring there, and the head turns about its
    #: centre. ``None``: the human neck, which meets the head under the jaw.
    neck_f: float | None = None
    #: The skull that hair and hats sit on and the neck goes under, when it
    #: is not the whole head (a long snout runs forward of it).
    skull_keys: List[RingKey] | None = None
    #: Whether the loft should use shape-preserving interpolation between keys.
    shape_preserving: bool = False
    #: Anterior displacements, separate from radial face relief.
    forward_bumps: list = field(default_factory=list)


def _rows(fy, hh: float, rows) -> List[RingKey]:
    return [RingKey(fy(f), rx * hh, rzf * hh, rzb * hh, 0.0, cz * hh, sq) for f, rx, rzf, rzb, cz, sq in rows]


# ---- human ---------------------------------------------------------------------------------


def _midface_height(f: float, length: float) -> float:
    """Redistribute the midface within a fixed crown and chin.

    A longer midface lifts the eyes and brow farther from the mouth. Move
    both the ring geometry and landmarks through the same monotone map.
    Endpoints and the lower jaw remain fixed, as does the rig's head pivot.
    """
    return f - (length - 1.) * .50 * smoothstep(.08, .36, f) * (1. - smoothstep(.43, .87, f))


def _face_height(f, face):
    # The upper cranium grows upward while physical landmarks from brow
    # to chin preserve their base height. Both rings and features share
    # the same monotone remapping. Chin stays at base height.
    f = _midface_height(f, face.facial_length)
    e = face.forehead_height
    l = face.lower_face_height
    # Preserve the central face and distribute lower growth between the
    # nasal base and chin. The mouth descends by only part of that growth.
    return (f + e * smoothstep(0., .32, f) + l * smoothstep(.60, 1., f)) / (1. + e + l)


def _human(fig) -> HeadModel:
    s = fig.spec
    hh = fig.hh
    jaw = s.face.jaw
    jw = s.face.jaw_width
    construction = face_construction(s)
    anatomical = construction in ("anatomical", "smooth")
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.04, 2.0),
        (0.13, 0.355, 0.38, 0.44, -0.04, 2.0),
        (0.24, 0.395, 0.425, 0.48, -0.035, 2.0),
        (0.38, 0.405, 0.44, 0.47, -0.02, 2.0),
        (0.50, 0.395, 0.43, 0.42, 0.0, 2.0),
        (0.62, 0.375, 0.415, 0.33, 0.0, 2.0),
        (0.74, 0.35, 0.39, 0.3, 0.01, 2.0),
        (0.86, 0.3, 0.36, 0.27, 0.02, 2.0),
        (0.95, 0.22, 0.32, 0.25, 0.03, 2.0),
        (1.00, 0.1, 0.28, 0.22, 0.04, 2.0),
    ]
    smooth = construction == "smooth"
    if smooth:
        # A denser, smoother skull profile so bald heads read as a continuous
        # volume rather than a stack of planes. The cranium is fuller through
        # the temple and crown, and the jaw tapers with more intermediate keys.
        rows = [
            (0.00, 0.0, 0.0, 0.0, -0.043, 2.0),
            (0.008, 0.078, 0.084, 0.090, -0.043, 2.0),
            (0.030, 0.149, 0.165, 0.177, -0.043, 2.0),
            (0.07, 0.222, 0.245, 0.257, -0.043, 2.0),
            (0.15, 0.312, 0.345, 0.356, -0.040, 2.0),
            (0.24, 0.361, 0.397, 0.405, -0.031, 2.0),
            (0.34, 0.386, 0.423, 0.423, -0.022, 2.0),
            (0.44, 0.391, 0.430, 0.419, -0.014, 2.0),
            (0.54, 0.384, 0.426, 0.392, -0.006, 2.0),
            (0.64, 0.360, 0.399, 0.340, 0.007, 2.0),
            (0.74, 0.326, 0.355, 0.277, 0.031, 2.04),
            (0.84, 0.280, 0.275, 0.214, 0.067, 2.04),
            (0.91, 0.229, 0.218, 0.151, 0.103, 2.04),
            (0.96, 0.169, 0.142, 0.086, 0.143, 2.0),
            (0.985, 0.111, 0.077, 0.046, 0.170, 2.0),
            (1.00, 0.036, 0.026, 0.017, 0.192, 2.0),
        ]
    out = []
    for f, rx, rzf, rzb, cz, sq in rows:
        if f >= 0.6:
            t = smoothstep(0.6, 0.86, f)
            if jaw == "square":
                if smooth:
                    rx += interp_knots(f, ((.60, 0.), (.74, .012), (.84, .020), (.96, .014), (1., .004)))
                else:
                    rx += {0.62: 0.0, 0.74: 0.01, 0.86: 0.03, 0.95: 0.05, 1.0: 0.06}.get(f, 0.0)
            elif jaw == "pointed":
                if smooth:
                    rx -= interp_knots(f, ((.60, 0.), (.74, .018), (.84, .032), (.96, .025), (1., .004)))
                else:
                    rx -= {0.74: 0.02, 0.86: 0.05, 0.95: 0.06, 1.0: 0.05}.get(f, 0.0)
            elif jaw == "wide":
                rx += 0.026 * t * (1.-smoothstep(.90,1.,f)) if smooth else 0.03 * t
            if not smooth:
                rx *= 1.0 + (jw - 1.0) * (0.4 + 0.6 * t)
        if smooth:
            # Blend into the jaw before the cheek ends. A step at the first
            # jaw ring pinches the lower cheek on narrow-jawed characters.
            jaw_blend = .4 * smoothstep(.44, .70, f) + .6 * smoothstep(.60, .86, f)
            rx *= 1.0 + (jw - 1.0) * jaw_blend
        rounding = s.face.jaw_roundness * smoothstep(0.74, 1.0, f)
        if rounding:
            rx *= 1.0 - (0.17 if smooth else 0.20) * rounding
            cz += (0.006 if smooth else 0.17) * rounding
            rzf *= 1.0 - (0.10 if smooth else 0.68) * rounding
            rzb *= 1.0 - (0.16 if smooth else 0.82) * rounding
        if jaw == "long":
            rx *= 0.965 if smooth else 0.95
        if not fig.female and 0.3 < f < 0.95:
            rx *= 1.018 if smooth else 1.02
        if smooth:
            # Keep the head width separate from the jaw-width knob. A broad
            # zygomatic arch and a hollow below it are not a fatter head.
            rx *= s.face.head_width
            rx *= 1. + (s.face.midface_width-1.)*gauss(f,.62,.13)
            # Shape the jaw's cross-section without a projecting chin spike.
            box = s.face.jaw_boxiness * gauss(f,.845,.103)
            # Boxiness controls sectional shape independently of width.
            rx *= 1. + .15*box*(1.-s.face.jaw_taper)
            sq += .75*box
            # Preserve the facial plane while varying occipital volume.
            rzb *= 1. + (s.face.cranium_back-1.)*gauss(f,.35,.29)
            # Strong adult jaw angle, distinct from a globally wider skull.
            j = s.face.jaw_structure
            rx *= 1. + .13*j*gauss(f,.81,.115)
            rzf *= 1. + .035*j*gauss(f,.82,.13)
            rzb *= 1. + .19*j*gauss(f,.79,.115)
            sq += .31*j*gauss(f,.81,.12)
            rx *= 1. + (s.face.chin_width-1.)*smoothstep(.82,.95,f)*(1.-.65*smoothstep(.95,1.,f))
            # Keep only a broad and restrained malar contribution to skull
            # width. The actual cheek pad and hollow are anterior relief.
            rx *= 1. + s.face.cheekbones * (.006 * gauss(f, .535, .15)
                                            - .004 * gauss(f, .755, .15))
            # The frontal bone moves, rather than rotating the whole skull.
            # Spread the forehead slope over the frontal bone. A narrow
            # depression above the brow created a second, artificial bulge
            # at the nasal root on receding foreheads.
            rzf *= 1. - .085 * s.face.forehead_slope * gauss(f, .235, .21) * (1. - smoothstep(.36, .65, f))
            # Chin projection is handled by mandibular_malar_relief, not
            # translation of the whole jaw cross-section.
        out.append((f, rx, rzf, rzb, cz, sq))
    if smooth and s.face.jaw_taper:
        # A continuous lower-face width envelope referenced to the temples.
        # No local widening below a narrower midface. Blend, not clamp.
        temple = max(row[1] for row in out if .34 <= row[0] <= .54)
        ratios = ((.44,1.),(.54,.99),(.64,.95),(.74,.89),(.84,.81),(.91,.69),(.96,.54),(.985,.34),(1.,.09))
        corrected=[]
        for f,rx,rzf,rzb,cz,sq in out:
            w=s.face.jaw_taper*smoothstep(.40,.54,f)
            target=temple*interp_knots(f,ratios)
            rx=lerp(rx,target,w)
            cz -= .040*s.face.jaw_taper*gauss(f,.88,.11)
            corrected.append((f,rx,rzf,rzb,cz,sq))
        out=corrected
    nose = s.face.nose
    F = family_of(s).face
    layout = {
        "eye_f": 0.475, "brow_f": 0.395, "eye_alpha": 23.5 * s.face.eye_spacing, "eye_w": 0.142 * s.face.eye_size * F.eye,
        "iris": 0.56 * F.iris * s.face.iris_scale,
        "nose_tip_f": {"long": 0.655, "button": 0.6, "upturned": 0.605}.get(nose, 0.63), "mouth_f": 0.77,
        "mouth_alpha": 16.5 * s.face.mouth_width * (0.95 if fig.female else 1.0) * F.mouth, "nose": "human", "pupil": "round",
    }
    if anatomical:
        # Eyes and brows sit more on the facial plane and less around the side.
        layout["eye_alpha"] = 20.0 * s.face.eye_spacing
        layout["eye_w"] *= .88
        layout["iris"] *= .84
        layout["brow_f"] += .008
        layout["mouth_f"] += .006
        layout["mouth_alpha"] *= 1.12
    if smooth:
        # Faces must read when the entire actor is about a hundred pixels.
        # Expand the openings, not the skull or bone geometry.
        layout['eye_f'] = .455
        layout['brow_f'] = .378
        layout['eye_w'] *= 1.60
        layout['eye_alpha'] *= 1.18
        layout['iris'] *= 1.15
        layout['mouth_alpha'] *= 1.26
        layout['nose_tip_f'] = {"button": .612, "upturned": .61, "long": .66,
                                "hooked": .65, "broad": .635}.get(nose, .637)
        # All vertical landmarks share the same anatomical coordinate warp.
        # Keep neutral hair, ear and jaw landmarks linked to the skull too.
        layout['ear_f'] = _face_height(.525, s.face)
        for key in ('eye_f', 'brow_f', 'nose_tip_f', 'mouth_f'):
            layout[key] = _face_height(layout[key], s.face)
        layout['mouth_f'] = min(.88, max(layout['nose_tip_f']+.103, layout['mouth_f']+s.face.mouth_height_offset))
        # Length is the distance below the neutral eye line. Reserve room
        # for the alar base and philtrum even in short-midface recipes.
        eye_f=layout['eye_f']
        layout['nose_tip_f']=min(layout['mouth_f']-.103,
            eye_f+(layout['nose_tip_f']-eye_f)*s.face.nose_length_scale)
    height = (lambda f: _face_height(f, s.face)) if smooth else (lambda f: f)
    skull = _rows(fig.fy, hh, [(height(f), *rest) for f, *rest in out])
    if anatomical:
        face_rows = []
        for f, rx, rzf, rzb, cz, sq in out:
            if smooth:
                # Broad facial plane, not a second sunken ring at eye
                # height. The skull's front contour remains continuous.
                w = gauss(f, .52, .24) * smoothstep(.10, .34, f)
                face_rows.append((f, rx * (1-.035*w), rzf * (1-.018*w),
                                  rzb * (1-.032*w), cz, sq + .22*w))
            else:
                w = gauss(f, .48, .17) * smoothstep(.23, .38, f)
                face_rows.append((f, rx * (1-.085*w), rzf * (1-.095*w),
                                  rzb * (1-.085*w), cz, 2.0 + 1.35*w))
        model = HeadModel("human", _rows(fig.fy, hh, [(height(f), *rest) for f, *rest in face_rows]), [], layout,
                          skull_keys=skull, shape_preserving=smooth)
    else:
        model = HeadModel("human", skull, [], layout)
    model.bumps, model.forward_bumps = _human_bumps(fig, layout)
    return model


def _human_bumps(fig, a: Dict[str, float]) -> tuple[list, list]:
    """Return radial face relief and anterior nasal relief separately."""
    s = fig.spec
    hh = fig.hh
    male = not fig.female
    nose = s.face.nose
    size = s.face.nose_size
    tip_f = a["nose_tip_f"]
    base_f = tip_f + 0.045
    bridge_f = a["brow_f"] + 0.035
    F = family_of(s).face
    length = {"straight": 0.105, "button": 0.08, "long": 0.13, "hooked": 0.12, "broad": 0.1, "upturned": 0.09}[nose] * size * F.nose
    curve = {"straight": 0.0, "button": -0.5, "long": 0.1, "hooked": 1.0, "broad": 0.0, "upturned": -0.7}[nose]
    width = {"broad": 1.35, "button": 1.1}.get(nose, 1.0) * (0.9 + 0.2 * size) * F.nose_width
    brow = (0.010 + (0.012 if male else 0.0)) * (0.8 + 0.4 * s.face.brow_weight)
    a["nose_width"] = width
    sculpt = s.face.relief
    smooth = face_construction(s) == "smooth"
    anatomical = face_construction(s) in ("anatomical", "smooth")
    # Strengthen forward projection without expanding the hair-bearing skull.
    length *= 1.0 + 0.42 * sculpt

    extent = length * {"straight": .87, "long": .91, "hooked": .98,
                       "button": .78, "upturned": .80, "broad": .84}[nose]
    nasal = NasalForm(nose, a['brow_f'], tip_f, width, extent)
    if smooth:
        # The legacy family multipliers were designed for flat caricatures.
        # Compounding them with skull relief and size created a long spike,
        # and the wide bridge invaded the eye sockets. Compress just the
        # family contribution in the anatomical model; size and projection
        # remain independent controls. Preserve distinctive profile kinds.
        family_projection = 1. + .32*(F.nose-1.)
        family_width = 1. + .18*(F.nose_width-1.)
        extent = (extent / F.nose * family_projection / (1.+.42*sculpt)
                  * (1.+.15*sculpt) * s.face.nose_projection_scale)
        extent = min(.185, extent)
        width = min(1.75, (1.+.55*(width / F.nose_width-1.))*family_width*s.face.nose_width_scale)
        a['nose_width'] = width
        nasal = NasalForm(nose, a['brow_f'], tip_f, width, extent, tip_roundness(s.face))
        a['nose_projection'] = extent

    # A caricature family that does not model the face gets a cartoon nose.
    cartoon = CartoonNose(nose, a['brow_f'], tip_f, .5 + .5 * width, .74 * length) if F.cartoon and not anatomical else None
    if cartoon is not None:
        a['nose_projection'] = cartoon.projection

    def f_of(y: float) -> float:
        return (y - fig.crown) / hh

    def nose_bump(alpha: float, y: float) -> float:
        f = f_of(y)
        al = wrap180(alpha)
        # A continuous nasal root instead of a ridge starting abruptly
        # between the eyes. The tip and wings still share the head surface.
        if F.nose_style == "bulb":
            # Root of the nose; the rounded tip is a partially embedded
            # volume drawn by the head renderer. Do not draw a duplicate
            # triangular profile or squeeze the eye apertures.
            gate = 1.0 - smoothstep(28., 45., abs(al))
            return hh * gate * .047 * gauss(f, tip_f-.072, .075) * gauss(al, 0., 7.5)
        if smooth:
            return hh * nasal.relief(al, f)
        if cartoon is not None:
            return hh * cartoon.relief(al, f)
        if anatomical:
            start = bridge_f - .045
            if abs(al) > 40 or not start < f < base_f + .018:
                return 0.0
            if f <= tip_f:
                t = (f - start) / (tip_f - start)
                prof = length * smoothstep(0.0, 1.0, t)
                sig = 5.5 + (9.0 * width - 5.5) * t
            else:
                t = (f - tip_f) / (base_f + .018 - tip_f)
                prof = length * (1.0 - smoothstep(0.0, 1.0, t))
                sig = 9.0 * width
            wings = .024 * width * gauss(f, tip_f+.018, .024) * (gauss(al, 11*width, 5) + gauss(al, -11*width, 5))
            wings *= smoothstep(start, tip_f, f) * (1-smoothstep(base_f, base_f+.018, f))
            return hh * (prof * gauss(al, 0, sig) + wings)
        if abs(al) > 40.0 or f < bridge_f - 0.02 or f > base_f + 0.01:
            return 0.0
        if f <= tip_f:
            t = max(0.0, (f - bridge_f) / (tip_f - bridge_f))
            prof = length * (0.22 + 0.78 * t ** 1.25) + curve * 0.018 * math.sin(math.pi * t)
            if sculpt:
                rounded = length * (0.22 + 0.78 * math.sin(math.pi * t / 2.0) ** 1.5)
                prof = (1.0 - sculpt) * prof + sculpt * rounded
            if nose == "upturned":
                prof -= 0.012 * smoothstep(0.75, 1.0, t)
            sig = 6.5 + 4.0 * width * t
        else:
            t = (f - tip_f) / (base_f - tip_f)
            prof = length * (1.0 - 0.82 * smoothstep(0.0, 1.0, t))
            sig = 10.5 * width
        fade = smoothstep(bridge_f - 0.02, bridge_f + 0.02, f)
        wings = 0.035 * width * gauss(f, tip_f + 0.015, 0.03) * (gauss(al, 13.0 * width, 6.0) + gauss(al, -13.0 * width, 6.0))
        if sculpt:
            # Keep a rounded tip with a broader lower bridge and a smooth
            # transition into the philtrum. All views use this same relief.
            sig *= 1.0 + 0.13 * sculpt
            fade *= 1.0 - smoothstep(base_f - 0.005, base_f + 0.01, f)
        return hh * (fade * prof * gauss(al, 0.0, sig) + wings)

    def relief(alpha: float, y: float) -> float:
        f = f_of(y)
        al = wrap180(alpha)
        # In the legacy modes the raised radial ridge is part of their
        # established look. Smooth faces use only the shallow, lateral
        # orbital relief below, never a stacked forehead/brow protrusion.
        v = 0.0 if smooth else brow * gauss(f, a["brow_f"] + 0.005, 0.045) * gauss(al, 0.0, 42.0)
        mf = a["mouth_f"]
        lips = 0.6 + 0.6 * s.face.lips
        v += (0.010 if smooth else 0.016) * lips * gauss(f, mf - 0.022, 0.018) * gauss(al, 0.0, 17.0)
        v += (0.012 if smooth else 0.019) * lips * gauss(f, mf + 0.028, 0.02) * gauss(al, 0.0, 15.0)
        if not smooth:
            v += .026 * s.face.chin * gauss(f, 0.925, 0.045) * gauss(al, 0.0, 22.0)
        if not smooth:
            v += .010 * gauss(f, .55, .06) * (gauss(al, 48., 18.) + gauss(al, -48., 18.))
        if smooth:
            # Model the brow ridge, orbit and cheekbone as one continuous
            # facial mass. Avoid an isolated brow lump followed by a divot
            # at the eye; the brow should read as a gentle shelf and the
            # orbit as a broad hollow supported by lid and cheek fullness.
            eye_a = a['eye_alpha']
            lateral = smoothstep(5., 17., abs(al)) * (1.-smoothstep(51., 77., abs(al)))
            orbit = (gauss(al, eye_a, 18.) + gauss(al, -eye_a, 18.)) * lateral
            temple = gauss(al, 64., 18.) + gauss(al, -64., 18.)
            midline = gauss(al, 0., 20.)
            strength = .68 + .22 * sculpt
            v += strength * (
                (.005+.014*s.face.brow_ridge) * gauss(f, a['brow_f']-.009, .081) * orbit
                + .004 * gauss(f, a['brow_f']+.004, .055) * midline
                - (.007 + .007*s.face.orbit_depth+.008*s.face.brow_ridge) * gauss(f, a['eye_f']+.006, .078) * orbit
                + .0045 * gauss(f, a['eye_f']+.034, .034) * orbit
                - .006 * gauss(f, a['brow_f']+.032, .150) * temple
            )
            # A soft malar plane is enough for a cartoon head. Broad, low
            # relief supports the lower lid without a sculpted cheek ridge
            # or a sunken lower cheek. Keep the nose and brow independent.
            angle = abs(al)
            lateral = smoothstep(12., 24., angle) * (1.-smoothstep(62., 86., angle))
            # Only lower-lid support remains radial; the malar plane is anterior.
            support = .003 * gauss(f, a['eye_f']+.074, .058) * gauss(angle, eye_a, 14.)
            v += lateral * support
        elif sculpt:
            # A shallow orbit and cheekbone are relief on the same head
            # surface used for eyes, freckles and the profile silhouette.
            eye_a = a["eye_alpha"]
            orbit = gauss(al, eye_a, 17.0) + gauss(al, -eye_a, 17.0)
            cheek = gauss(al, 46.0, 20.0) + gauss(al, -46.0, 20.0)
            v += sculpt * (
                -0.019 * gauss(f, a["eye_f"], 0.048) * orbit
                + 0.021 * gauss(f, 0.575, 0.075) * cheek
                + 0.012 * gauss(f, 0.91, 0.055) * gauss(al, 0.0, 26.0)
            )
        return hh * v

    def mandibular_malar_relief(alpha: float, y: float) -> float:
        """Local mental pad and malar planes, with no lateral displacement.

        Jaw width belongs to the ring envelope. Chin projection belongs to
        its anterior surface; it must not also advance the sides and back.
        """
        f, al = f_of(y), wrap180(alpha)
        angle = abs(al)
        chin = (.010*(s.face.chin-1.)+.035*s.face.chin_projection)
        chin *= gauss(f,.90,.075)*gauss(al,0.,26.)*(1.-smoothstep(.95,1.,f))
        sweep = smoothstep(22.,65.,angle)
        ridge_f = _face_height(lerp(.585,.545,sweep),s.face)
        hollow_f = _face_height(lerp(.735,.675,sweep),s.face)
        gate = smoothstep(12.,24.,angle)*(1.-smoothstep(55.,78.,angle))
        pad = (.009+.004*s.face.cheekbones+.011*s.face.cheek_relief+.014*s.face.cheek_plane)*gauss(f,ridge_f,.117)*gauss(angle,38.,25.)
        hollow = (.003+.002*s.face.cheekbones+.005*s.face.cheek_relief+.018*s.face.cheek_plane)*gauss(f,hollow_f,.117)*gauss(angle,43.,25.)
        return hh*(chin+gate*(pad-hollow))

    if smooth:
        if F.nose_style != "bulb":
            return [relief], [nose_bump, mandibular_malar_relief]
        return [nose_bump, relief], [mandibular_malar_relief]
    return [nose_bump, relief], []


# ---- horse ----------------------------------------------------------------------------------


def _horse(fig) -> HeadModel:
    """A long head carried upright, the face running forward and down into
    a broad muzzle; eyes set wide on the sides; tall ears; a mane."""
    hh = fig.hh
    m = fig.spec.head.muzzle
    # In profile: a flat forehead running forward and down to a broad muzzle,
    # and behind it a deep round jowl that the neck goes into; the throat
    # line runs from the jowl forward to the chin.
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.08, 2.0),
        (0.10, 0.24, 0.27, 0.30, -0.08, 2.0),
        (0.24, 0.30, 0.33, 0.38, -0.06, 2.1),
        (0.38, 0.31, 0.38 + 0.03 * m, 0.42, -0.02, 2.2),
        (0.52, 0.30, 0.42 + 0.05 * m, 0.44, 0.02 * m, 2.3),
        (0.64, 0.27, 0.43 + 0.07 * m, 0.36, 0.08 * m, 2.4),
        (0.76, 0.24, 0.43 + 0.08 * m, 0.22, 0.15 * m, 2.4),
        (0.88, 0.235, 0.40 + 0.07 * m, 0.18, 0.21 * m, 2.3),
        (0.96, 0.23, 0.35 + 0.06 * m, 0.16, 0.24 * m, 2.2),
        (1.00, 0.17, 0.28 + 0.05 * m, 0.11, 0.25 * m, 2.1),
    ]
    layout = {
        "eye_f": 0.36, "brow_f": 0.26, "eye_alpha": 44.0, "eye_w": 0.19, "eye_open": 0.6, "iris": 0.72, "nose_tip_f": 0.9, "mouth_f": 0.975,
        "mouth_alpha": 34.0, "nose": "horse", "pupil": "round",
    }
    muzzle_f = 0.78
    length = fig.spec.head.face_length
    if length != 1.0:
        # Every height on the head moves as f ** length: the crown and the
        # chin stay, and the brow, the eyes and the muzzle's start climb (a
        # longer face) or drop (a shorter one).
        rows = [(f ** length, *rest) for f, *rest in rows]
        for key in ("eye_f", "brow_f", "nose_tip_f", "mouth_f"):
            layout[key] = layout[key] ** length
        muzzle_f = muzzle_f ** length

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        if length != 1.0 and f > 0.0:
            f = f ** (1.0 / length)  # back to the height the bumps were placed at
        al = wrap180(alpha)
        v = 0.02 * gauss(f, 0.3, 0.05) * (gauss(al, 40.0, 16.0) + gauss(al, -40.0, 16.0))
        v += 0.03 * gauss(f, 0.92, 0.05) * (gauss(al, 18.0, 12.0) + gauss(al, -18.0, 12.0))
        v += 0.02 * gauss(f, 0.6, 0.12) * (gauss(al, 70.0, 22.0) + gauss(al, -70.0, 22.0))
        return hh * v

    return HeadModel("horse", _rows(fig.fy, hh, rows), [relief], layout, ears="horse", hair="mane", muzzle_f=muzzle_f, neck_f=0.56)


# ---- dog ------------------------------------------------------------------------------------


def _dog(fig) -> HeadModel:
    """A broad round skull with a clear STOP at the eyes: the muzzle steps
    forward from under the brow and runs out level, a boxy block with a big
    dark nose on its tip; the lower jaw is shorter and sits under it, and the
    upper lip hangs over it at the sides. The ears as the spec says (floppy
    flaps that hang past the cheeks, or pointed and upright). No hair: a
    human haircut on a dog reads as a toupee."""
    hh = fig.hh
    h = fig.spec.head
    m = h.muzzle
    mz = 0.36 * m
    # The stop: below 1 the forehead fills forward toward the muzzle's top,
    # above 1 the forehead domes and the step under the brow deepens.
    shallow = max(0.0, 1.0 - h.stop)
    deep = max(0.0, h.stop - 1.0)
    fill = 0.46 + mz - 0.5
    # The flews: the upper lip hangs down over the set-back jaw, filling the
    # step under the lip line and widening the muzzle's lower sides.
    fl = h.flews
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.06, 2.0),
        (0.08, 0.3, 0.3 + 0.04 * deep, 0.34, -0.06, 2.0),
        (0.18, 0.4, 0.39 + 0.1 * deep + 0.03 * shallow, 0.43, -0.05, 2.0),
        (0.3, 0.44, 0.43 + 0.14 * deep + 0.15 * shallow * fill, 0.46, -0.04, 2.1),
        (0.4, 0.43, 0.46 + 0.1 * deep + 0.45 * shallow * fill, 0.45, -0.03, 2.1),
        # The stop: the muzzle steps out from under the brow.
        (0.45, 0.39, 0.5 - 0.06 * deep + 0.75 * shallow * fill, 0.43, -0.03, 2.2),
        (0.5, 0.34, 0.46 + mz, 0.41, -0.02, 2.6),
        (0.6, 0.33, 0.48 + mz, 0.38, -0.02, 2.7),
        (0.69, 0.33 + 0.02 * fl, 0.48 + mz, 0.35, -0.02, 2.7),
        # Under the lip line the lower jaw is set back.
        (0.74, 0.29 + 0.06 * fl, 0.4 + 0.8 * mz + fl * (0.06 + 0.18 * mz), 0.32, -0.02, 2.6 + 0.1 * fl),
        (0.86, 0.25 + 0.06 * fl, 0.32 + 0.6 * mz + fl * (0.08 + 0.3 * mz), 0.28, -0.02, 2.3 + 0.2 * fl),
        (0.95, 0.2, 0.26 + 0.3 * mz, 0.24, -0.02, 2.1),
        (1.00, 0.1, 0.18, 0.18, -0.02, 2.0),
    ]
    # The skull's breadth: all of it across the cranium, less down the
    # muzzle, little at the jaw (where the neck goes in).
    sk = h.skull - 1.0
    rows = [(f, rx * (1.0 + sk * (1.0 - 0.75 * smoothstep(0.42, 0.74, f))), rzf, rzb * (1.0 + 0.4 * sk * (1.0 - smoothstep(0.4, 0.7, f))),
             cz, sq) for f, rx, rzf, rzb, cz, sq in rows]
    layout = {
        "eye_f": 0.385, "brow_f": 0.265, "eye_alpha": 31.0, "eye_w": 0.175, "eye_open": 0.82, "iris": 0.76, "nose_tip_f": 0.535, "mouth_f": 0.705,
        "mouth_alpha": 62.0, "nose": "dog", "pupil": "round",
    }

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        al = wrap180(alpha)
        # The brows over the stop, and the furrow between them.
        v = 0.03 * (1.0 + 1.2 * deep - 0.6 * shallow) * gauss(f, 0.36, 0.035) * (gauss(al, 24.0, 12.0) + gauss(al, -24.0, 12.0))
        # Full cheeks behind the muzzle, and the upper lip (the flews) hanging at its sides.
        v += 0.03 * gauss(f, 0.62, 0.08) * (gauss(al, 62.0, 16.0) + gauss(al, -62.0, 16.0))
        v += (0.02 + 0.03 * fl) * gauss(f, 0.69 + 0.04 * fl, 0.025 + 0.025 * fl) * (gauss(al, 50.0, 18.0) + gauss(al, -50.0, 18.0))
        return hh * v

    ears = "dog_floppy" if fig.spec.head.ears in ("default", "floppy") else "dog_pointed"
    return HeadModel("dog", _rows(fig.fy, hh, rows), [relief], layout, ears=ears, hair="none", muzzle_f=0.48, muzzle_alpha=70.0,
                     neck_f=0.72)


# ---- cat ------------------------------------------------------------------------------------


def _cat(fig) -> HeadModel:
    """A round head, wider than it is deep, with full cheeks that end in tufts
    of fur; a short muzzle of two pale pads under a small nose; large
    triangular ears; large slanted eyes with slit pupils. No hair, as on a
    dog: the hair colour is in its stripes and its ears."""
    hh = fig.hh
    m = fig.spec.head.muzzle
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.04, 2.0),
        (0.05, 0.22, 0.22, 0.25, -0.04, 2.0),
        (0.14, 0.36, 0.36, 0.40, -0.04, 2.0),
        (0.3, 0.46, 0.42, 0.46, -0.02, 2.0),
        (0.48, 0.50, 0.43 + 0.03 * m, 0.45, 0.0, 2.0),
        (0.64, 0.49, 0.44 + 0.07 * m, 0.39, 0.02, 2.0),
        (0.78, 0.42, 0.41 + 0.07 * m, 0.32, 0.03, 2.0),
        (0.9, 0.30, 0.34 + 0.03 * m, 0.26, 0.03, 2.0),
        (1.00, 0.13, 0.22, 0.18, 0.03, 2.0),
    ]
    layout = {
        "eye_f": 0.46, "brow_f": 0.31, "eye_alpha": 27.0, "eye_w": 0.235, "eye_open": 0.68, "iris": 1.0, "nose_tip_f": 0.62, "mouth_f": 0.73,
        "mouth_alpha": 15.0, "nose": "cat", "pupil": "slit",
    }

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        al = wrap180(alpha)
        v = 0.03 * m * gauss(f, 0.64, 0.06) * (gauss(al, 12.0, 12.0) + gauss(al, -12.0, 12.0))
        v += 0.03 * gauss(f, 0.66, 0.08) * (gauss(al, 62.0, 18.0) + gauss(al, -62.0, 18.0))
        # Cheek fluff: the fur stands out below and behind the eyes.
        fluff = fig.spec.head.cheek_fluff
        if fluff:
            v += 0.06 * fluff * gauss(f, 0.72, 0.09) * (gauss(al, 78.0, 20.0) + gauss(al, -78.0, 20.0))
        return hh * v

    return HeadModel("cat", _rows(fig.fy, hh, rows), [relief], layout, ears="cat", hair="none", muzzle_f=0.6, neck_f=0.72)


# ---- bird -----------------------------------------------------------------------------------


def _bird(fig) -> HeadModel:
    """A round head on which the beak is a separate cone, eyes set wide, a
    crest of feathers for hair, no ears."""
    hh = fig.hh
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.04, 2.0),
        (0.15, 0.36, 0.38, 0.42, -0.04, 2.0),
        (0.32, 0.41, 0.43, 0.45, -0.02, 2.0),
        (0.5, 0.41, 0.44, 0.42, 0.0, 2.0),
        (0.68, 0.36, 0.4, 0.34, 0.0, 2.0),
        (0.84, 0.27, 0.32, 0.27, 0.0, 2.0),
        (1.00, 0.12, 0.2, 0.18, 0.0, 2.0),
    ]
    layout = {
        "eye_f": 0.45, "brow_f": 0.37, "eye_alpha": 44.0, "eye_w": 0.12, "iris": 0.7, "nose_tip_f": 0.55, "mouth_f": 0.6,
        "mouth_alpha": 0.0, "nose": "bird", "pupil": "round", "beak": 0.34 * fig.spec.head.muzzle,
    }
    return HeadModel("bird", _rows(fig.fy, hh, rows), [], layout, ears="none", hair="crest", neck_f=0.72)


# ---- pigeon ---------------------------------------------------------------------------------


def _pigeon(fig) -> HeadModel:
    """A town pigeon: a small round head that flows into a thick neck (no
    chin), the forehead sloping down into a short slim dark beak with the
    white cere puffed over its base; round orange eyes set on the sides; no
    crest, no ears; the neck iridescent green over purple."""
    hh = fig.hh
    h = fig.spec.head
    rows = [
        (0.00, 0.0, 0.0, 0.0, 0.0, 2.0),
        (0.04, 0.20, 0.21, 0.23, 0.0, 2.0),
        (0.11, 0.31, 0.33, 0.34, 0.0, 2.0),
        (0.22, 0.40, 0.43, 0.42, 0.0, 2.0),
        (0.38, 0.44, 0.48, 0.45, 0.02, 2.0),
        (0.54, 0.42, 0.46, 0.42, 0.02, 2.0),
        (0.68, 0.34, 0.37, 0.36, 0.0, 2.0),
        # The ball of the head narrows into the thick iridescent neck.
        (0.8, 0.28, 0.29, 0.32, -0.02, 2.0),
        (1.00, 0.27, 0.27, 0.32, -0.03, 2.0),
    ]
    layout = {
        "eye_f": 0.35, "brow_f": 0.21, "eye_alpha": 46.0, "eye_w": 0.17, "eye_open": 0.98, "iris": 0.96, "hat_flat": 0.0, "nose_tip_f": 0.46, "mouth_f": 0.49,
        "mouth_alpha": 0.0, "nose": "pigeon", "pupil": "round", "beak": 0.27 * h.muzzle, "beak_w": 0.78, "beak_h": 0.95,
        "beak_col": "#3e3a3e", "cere": h.cere, "beak_droop": 0.035 * h.beak_curve, "eye_ring": h.eye_ring,
    }
    return HeadModel("pigeon", _rows(fig.fy, hh, rows), [], layout, ears="none", hair="none", neck_f=0.7, sheen=0.6 if h.sheen > 0.0 else 0.0,
                     sheen_strength=h.sheen)


def _goose(fig) -> HeadModel:
    """Round cheeks taper into a long neck. The forehead slopes into the bill."""
    rows = [
        (0.00, 0.00, 0.00, 0.00, -0.06, 2.0),
        (0.12, 0.24, 0.24, 0.29, -0.04, 2.0),
        (0.27, 0.34, 0.32, 0.37, -0.03, 2.0),
        (0.43, 0.37, 0.37, 0.38, 0.00, 2.0),
        (0.59, 0.35, 0.36, 0.35, 0.00, 2.0),
        (0.75, 0.28, 0.25, 0.32, -0.02, 2.0),
        (1.00, 0.22, 0.23, 0.26, -0.09, 2.0),
    ]
    layout = {
        "eye_f": 0.38, "brow_f": 0.24, "eye_alpha": 50.0, "eye_w": 0.145,
        "eye_open": 0.95, "iris": 0.95, "nose_tip_f": 0.59, "mouth_f": 0.64, "mouth_alpha": 0.0,
        "nose": "goose", "pupil": "round", "beak": 0.58 * fig.spec.head.muzzle,
        "beak_w": 1.0, "beak_h": 1.0, "beak_col": "#d18036",
        # Distance from the root, half width, upper and lower depth, seam height.
        "bill_sections": (
            (0.00, 0.214, 0.193, 0.073, -0.025),
            (0.12, 0.197, 0.178, 0.075, -0.009),
            (0.25, 0.174, 0.145, 0.071, 0.006),
            (0.42, 0.148, 0.110, 0.063, 0.023),
            (0.62, 0.126, 0.080, 0.052, 0.038),
            (0.80, 0.112, 0.061, 0.041, 0.052),
            (0.91, 0.095, 0.052, 0.033, 0.064),
            (0.98, 0.057, 0.028, 0.020, 0.070),
            (1.00, 0.000, 0.000, 0.000, 0.074),
        ),
    }
    return HeadModel("goose", _rows(fig.fy, fig.hh, rows), [], layout,
                     ears="none", hair="none", neck_f=0.65, shape_preserving=True)


# ---- finch ----------------------------------------------------------------------------------


def _finch(fig) -> HeadModel:
    """A finch: a round, full-cheeked head that sits on the shoulders with
    hardly a neck, the brow running straight into a short, deep, conical
    beak (a seed-cracker's: broad and deep at the base, coming to a point),
    dark round eyes set on the sides, no crest, no ears. Its plumage may have
    a dark cap and a red face (``head.cap``, ``head.face_patch``)."""
    hh = fig.hh
    h = fig.spec.head
    # A compact avian cranium: the forehead slopes into the bill, the
    # nape and auricular cheeks carry the volume, and there is no human jaw.
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.045, 2.0),
        (0.09, 0.29, 0.28, 0.34, -0.045, 2.0),
        (0.22, 0.43, 0.41, 0.48, -0.04, 2.0),
        (0.36, 0.48, 0.47, 0.52, -0.02, 2.0),
        (0.51, 0.49, 0.46, 0.52, -0.015, 2.0),
        (0.65, 0.47, 0.39, 0.48, -0.015, 2.0),
        (0.80, 0.41, 0.34, 0.40, -0.025, 2.0),
        (0.92, 0.34, 0.29, 0.34, -0.035, 2.0),
        (1.00, 0.28, 0.26, 0.29, -0.04, 2.0),
    ]
    # Narrow the lower cheeks and throat independently of the eye sockets.
    # The shared neck fitting follows the changed envelope.
    if h.cheek_taper > 0.:
        rows = [(f, rx * (1. - .24*h.cheek_taper*smoothstep(.42,.84,f)),
                 rf * (1. - .10*h.cheek_taper*smoothstep(.55,.91,f)),
                 rb * (1. - .12*h.cheek_taper*smoothstep(.52,.90,f)), cz, sq)
                for f,rx,rf,rb,cz,sq in rows]
    # The optional swept crown changes the actual upper skull envelope,
    # not the eye or beak attachment levels. A slight posterior lift makes
    # the crest read as continuous plumage in front, profile and rear view.
    if h.crown_sweep > 0.:
        k = h.crown_sweep
        for i,(rise,back,volume) in enumerate(((.055,.080,0.),(.030,.055,.035))):
            f,rx,rf,rb,cz,sq = rows[i]
            rows[i] = (f-rise*k,rx+volume*k,rf,rb+volume*k,cz-back*k,sq)
    # A hooded lid brings the feather brow down toward the eye, rather
    # than leaving an isolated floating brow high on the forehead.
    layout = {
        "eye_f": 0.405, "brow_f": 0.246 + .14*(1.-h.eye_aperture),
        "eye_alpha": max(34., min(51., 42. * fig.spec.face.eye_spacing)),
        "eye_w": 0.252 * fig.spec.face.eye_size, "iris": 0.95, "nose_tip_f": 0.49, "mouth_f": 0.545,
        "mouth_alpha": 0.0, "nose": "finch", "pupil": "round",
        "beak": 0.23 * h.muzzle, "beak_w": 0.78 + 0.22 * h.beak_depth,
        "beak_h": 0.68 + 0.32 * h.beak_depth,
        "beak_col": "#93877f", "cap": h.cap, "face_patch": h.face_patch,
    }
    return HeadModel("finch", _rows(fig.fy, hh, rows), [], layout,
                     ears="none", hair="none", neck_f=0.77, shape_preserving=True)



# ---- sea lion -------------------------------------------------------------------------------


def _sea_lion(fig) -> HeadModel:
    """A sleek round head on a thick neck, a tapered muzzle with full
    whisker pads and a small nose pad at its tip, big dark eyes, small ear
    flaps low behind the eyes, no hair. A male (a bull) has the sagittal
    crest: a tall narrow dome over the brow, above the skull's crown."""
    hh = fig.hh
    m = fig.spec.head.muzzle
    if fig.female:
        # The forehead slopes smoothly down into the muzzle.
        top = [
            (0.00, 0.0, 0.0, 0.0, -0.06, 2.0),
            (0.12, 0.3, 0.33, 0.36, -0.05, 2.0),
            (0.26, 0.35, 0.41, 0.42, -0.03, 2.0),
        ]
    else:
        # The crest rises steeply over the eyes, its top forward of the
        # skull's centre, and slopes down behind to the thick nape. It is
        # narrow across (a ridge), so from the front it is a raised dome.
        top = [
            (-0.17, 0.0, 0.0, 0.0, 0.08, 2.0),
            (-0.16, 0.13, 0.13, 0.14, 0.08, 2.0),
            (-0.13, 0.19, 0.2, 0.21, 0.075, 2.0),
            (-0.07, 0.24, 0.28, 0.29, 0.06, 2.0),
            (0.02, 0.28, 0.36, 0.35, 0.04, 2.0),
            (0.12, 0.31, 0.42, 0.4, 0.01, 2.0),
            (0.24, 0.34, 0.46, 0.43, -0.02, 2.0),
        ]
    # The back of the head stays deep down to the jaw: the head runs into
    # the neck with no step.
    rows = top + [
        (0.4, 0.36, 0.48 + 0.04 * m, 0.43, 0.01 * m, 2.1),
        (0.52, 0.35, 0.54 + 0.08 * m, 0.42, 0.04 * m, 2.2),
        (0.63, 0.33, 0.57 + 0.11 * m, 0.41, 0.07 * m, 2.3),
        (0.73, 0.31, 0.54 + 0.11 * m, 0.41, 0.08 * m, 2.3),
        (0.83, 0.29, 0.45 + 0.08 * m, 0.41, 0.07 * m, 2.1),
        (0.93, 0.25, 0.36 + 0.04 * m, 0.39, 0.04 * m, 2.0),
        (1.00, 0.19, 0.28, 0.35, 0.03, 2.0),
    ]
    layout = {
        "eye_f": 0.38, "brow_f": 0.3, "eye_alpha": 42.0, "eye_w": 0.185, "iris": 0.95, "nose_tip_f": 0.6, "mouth_f": 0.84,
        "mouth_alpha": 26.0, "nose": "sea_lion", "pupil": "round",
    }
    pads = fig.spec.head.whisker_pads

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        al = wrap180(alpha)
        return hh * 0.035 * pads * gauss(f, 0.72, 0.06) * (gauss(al, 16.0, 11.0) + gauss(al, -16.0, 11.0))

    return HeadModel("sea_lion", _rows(fig.fy, hh, rows), [relief], layout, ears="flap", hair="none", muzzle_f=0.56, neck_f=0.58)


# ---- alligator ------------------------------------------------------------------------------


def _alligator(fig) -> HeadModel:
    """A LOW, FLAT head (not a dinosaur's tall skull on a thin neck): the
    snout is most of its length, long, flat and broad, ending in a round,
    bulbous U (not a crocodile's narrow V). The top is almost a flat line
    from the tip back to the thick neck; only the eye bumps (drawn by
    ``headdraw``) rise above it, with the eyes high at the back looking
    forward over the snout. A nostril knob sits on the tip. The jaw line runs
    back along each side and curls up behind the eye (the smile), with the
    upper teeth showing when it is shut. The lower jaw and the throat are
    pale. A male's head is broader.

    The rings stay centred on the skull (``cz`` 0), so the neck goes in
    under the back of the head. Hair and hats sit on ``skull_keys``: the
    back part of the head, not the snout."""
    hh = fig.hh
    m = fig.spec.head.muzzle
    w = 0.94 if fig.female else 1.06
    # The snout's breadth widens the head's rings, not the skull's (hats and
    # hair fit the skull).
    sw = w * fig.spec.head.snout_width
    tip = 1.55 + 0.5 * m
    # (f, rx, rzf, rzb, cz, sq); the snout's rows are boxy (sq) for the U.
    rows = [
        (0.00, 0.0, 0.0, 0.0, 0.0, 2.0),
        # The back of the head slopes down into the thick neck.
        (0.07, 0.36 * sw, 0.5, 0.3, 0.0, 2.4),
        (0.15, 0.4 * sw, 0.66 * tip, 0.4, 0.0, 2.7),
        (0.24, 0.42 * sw, 0.83 * tip, 0.47, 0.0, 2.9),
        (0.33, 0.43 * sw, 0.96 * tip, 0.52, 0.0, 3.0),
        (0.44, 0.44 * sw, tip, 0.56, 0.0, 3.0),
        (0.58, 0.44 * sw, tip, 0.59, 0.0, 3.0),
        # The lower jaw is deep at the back and thin at the tip: its
        # underside rises toward the tip.
        (0.7, 0.43 * sw, tip - 0.1, 0.6, 0.0, 2.9),
        (0.8, 0.41 * sw, tip - 0.32, 0.6, 0.0, 2.8),
        (0.9, 0.37 * sw, tip - 0.68, 0.58, 0.0, 2.6),
        (1.00, 0.27 * sw, tip - 1.1, 0.5, 0.0, 2.3),
    ]
    # The skull that hair and hats sit on is behind the eye bumps (their
    # back edge is about 0.2 hh in front of the centre), so a wig or a hat
    # never covers the eyes.
    skull = [
        (0.00, 0.0, 0.0, 0.0, -0.17, 2.0),
        (0.07, 0.34 * w, 0.3, 0.42, -0.17, 2.2),
        (0.3, 0.4 * w, 0.34, 0.44, -0.15, 2.3),
        (0.6, 0.42 * w, 0.36, 0.44, -0.12, 2.3),
        (1.00, 0.24 * w, 0.26, 0.32, -0.06, 2.2),
    ]
    layout = {
        "eye_f": 0.13, "brow_f": 0.085, "eye_alpha": 50.0, "eye_w": 0.2, "iris": 0.9, "nose_tip_f": 0.38, "mouth_f": 0.6,
        "mouth_alpha": 104.0, "nose": "alligator", "pupil": "slit", "mouth_wave": 0.04, "tip": tip,
        # Hats fit the skull above this (the snout is not under them).
        "crown_f": 0.7, "hat_flat": 0.0,
    }
    tf = layout["nose_tip_f"]

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        al = wrap180(alpha)
        # The bulbous end of the snout, a little wider than behind it.
        return hh * 0.06 * gauss(f, tf + 0.15, 0.16) * (gauss(al, 36.0, 14.0) + gauss(al, -36.0, 14.0))

    return HeadModel("alligator", _rows(fig.fy, hh, rows), [relief], layout, ears="none", hair="none", muzzle_f=0.68, muzzle_alpha=124.0,
                     throat=True, neck_f=0.62, skull_keys=_rows(fig.fy, hh, skull))


# ---- rabbit ---------------------------------------------------------------------------------


def _rabbit(fig) -> HeadModel:
    """A rounded head, a little taller than wide, with full cheeks and a
    short soft muzzle: whisker pads either side of a small nose and a split
    lip, buck teeth under it. Big dark eyes set out on the sides. Long ears
    upright from the crown, or lopped down beside the face
    (``head.ear_lop``)."""
    hh = fig.hh
    m = fig.spec.head.muzzle
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.04, 2.0),
        (0.05, 0.20, 0.21, 0.24, -0.04, 2.0),
        (0.14, 0.32, 0.34, 0.39, -0.04, 2.0),
        (0.30, 0.40, 0.42, 0.45, -0.03, 2.0),
        (0.48, 0.44, 0.46 + 0.04 * m, 0.44, -0.01, 2.0),
        (0.64, 0.46, 0.49 + 0.08 * m, 0.39, 0.0, 2.0),
        (0.78, 0.40, 0.46 + 0.08 * m, 0.32, 0.01, 2.0),
        (0.90, 0.28, 0.37 + 0.03 * m, 0.25, 0.01, 2.0),
        (1.00, 0.12, 0.24, 0.17, 0.01, 2.0),
    ]
    layout = {
        "eye_f": 0.43, "brow_f": 0.27, "eye_alpha": 38.0, "eye_w": 0.19, "eye_open": 0.98, "iris": 0.92, "nose_tip_f": 0.6, "mouth_f": 0.72,
        "mouth_alpha": 11.0, "nose": "rabbit", "pupil": "round",
    }

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        al = wrap180(alpha)
        # The whisker pads, and the full cheeks behind them.
        v = 0.035 * m * gauss(f, 0.66, 0.05) * (gauss(al, 13.0, 10.0) + gauss(al, -13.0, 10.0))
        v += 0.03 * gauss(f, 0.64, 0.09) * (gauss(al, 64.0, 18.0) + gauss(al, -64.0, 18.0))
        return hh * v

    ears = "rabbit_lop" if fig.spec.head.ear_lop >= 0.5 else "rabbit"
    return HeadModel("rabbit", _rows(fig.fy, hh, rows), [relief], layout, ears=ears, hair="none", muzzle_f=0.58, muzzle_alpha=58.0,
                     neck_f=0.72)


# ---- bear -----------------------------------------------------------------------------------


def _bear(fig) -> HeadModel:
    """A big, broad, round skull with small round ears high at its corners;
    under a shallow stop a short deep muzzle in a lighter colour, a big dark
    nose on its tip. Small eyes set close to the muzzle. Heavy cheeks."""
    hh = fig.hh
    m = fig.spec.head.muzzle
    mz = 0.24 * m
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.05, 2.0),
        (0.10, 0.34, 0.32, 0.38, -0.05, 2.0),
        (0.22, 0.46, 0.42, 0.47, -0.04, 2.0),
        (0.36, 0.50, 0.47, 0.48, -0.03, 2.1),
        (0.46, 0.49, 0.50, 0.46, -0.02, 2.1),
        # The muzzle steps out under the brow.
        (0.52, 0.36, 0.50 + mz, 0.43, -0.02, 2.5),
        (0.62, 0.34, 0.52 + mz, 0.39, -0.02, 2.6),
        (0.70, 0.33, 0.50 + mz, 0.35, -0.02, 2.5),
        (0.80, 0.29, 0.40 + 0.6 * mz, 0.31, -0.02, 2.3),
        (0.90, 0.23, 0.32 + 0.3 * mz, 0.27, -0.02, 2.1),
        (1.00, 0.11, 0.20, 0.20, -0.02, 2.0),
    ]
    layout = {
        "eye_f": 0.4, "brow_f": 0.32, "eye_alpha": 30.0, "eye_w": 0.11, "iris": 0.92, "nose_tip_f": 0.55, "mouth_f": 0.71,
        "mouth_alpha": 48.0, "nose": "dog", "pupil": "round",
    }

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        al = wrap180(alpha)
        v = 0.025 * gauss(f, 0.36, 0.04) * (gauss(al, 24.0, 13.0) + gauss(al, -24.0, 13.0))
        # Heavy cheeks: the fur stands out at the sides of the jaw.
        v += 0.05 * gauss(f, 0.62, 0.1) * (gauss(al, 74.0, 20.0) + gauss(al, -74.0, 20.0))
        return hh * v

    return HeadModel("bear", _rows(fig.fy, hh, rows), [relief], layout, ears="round", hair="tuft", muzzle_f=0.5, muzzle_alpha=62.0,
                     neck_f=0.72)


# ---- ram ------------------------------------------------------------------------------------


def _ram(fig) -> HeadModel:
    """A ram's (or a goat's) head: long and narrow, the face running down
    from a flat poll over a gently Roman nose to a narrow muzzle; the eyes
    set on the sides with horizontal pupils; ears held out sideways; horns
    (``head.horns``, ``head.horn_style``) and a goat's beard (``head.beard``)
    are drawn by ``headdraw``."""
    hh = fig.hh
    m = fig.spec.head.muzzle
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.06, 2.0),
        (0.10, 0.27, 0.30, 0.32, -0.06, 2.0),
        (0.24, 0.33, 0.36, 0.40, -0.05, 2.1),
        (0.38, 0.33, 0.40 + 0.03 * m, 0.40, -0.01, 2.2),
        (0.52, 0.30, 0.43 + 0.05 * m, 0.36, 0.03 * m, 2.3),
        (0.66, 0.26, 0.45 + 0.07 * m, 0.28, 0.08 * m, 2.3),
        (0.78, 0.23, 0.44 + 0.07 * m, 0.20, 0.13 * m, 2.3),
        (0.90, 0.21, 0.38 + 0.06 * m, 0.17, 0.17 * m, 2.2),
        (1.00, 0.15, 0.30 + 0.05 * m, 0.12, 0.18 * m, 2.1),
    ]
    layout = {
        "eye_f": 0.38, "brow_f": 0.28, "eye_alpha": 46.0, "eye_w": 0.18, "eye_open": 0.62, "iris": 0.95, "nose_tip_f": 0.86, "mouth_f": 0.95,
        "mouth_alpha": 24.0, "nose": "ram", "pupil": "bar",
    }

    def relief(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        al = wrap180(alpha)
        # The Roman nose: a ridge down the face.
        v = 0.03 * m * gauss(f, 0.6, 0.12) * gauss(al, 0.0, 14.0)
        v += 0.02 * gauss(f, 0.34, 0.05) * (gauss(al, 42.0, 14.0) + gauss(al, -42.0, 14.0))
        return hh * v

    return HeadModel("ram", _rows(fig.fy, hh, rows), [relief], layout, ears="ram", hair="tuft", muzzle_f=0.8, muzzle_alpha=40.0,
                     neck_f=0.56)


# ---- owl ------------------------------------------------------------------------------------


def _owl(fig) -> HeadModel:
    """A broad round head with a FLAT face: the facial disc (two rounded
    dishes of pale feathers, rimmed dark, ``head.disc``) round big eyes that
    look forward; a small hooked beak low between them; feather tufts over
    the eyes (``head.ear_tufts``). No neck to speak of: the head sits on the
    shoulders."""
    hh = fig.hh
    h = fig.spec.head
    rows = [
        (0.00, 0.0, 0.0, 0.0, -0.02, 2.0),
        (0.05, 0.24, 0.20, 0.26, -0.03, 2.0),
        (0.13, 0.38, 0.29, 0.41, -0.04, 2.0),
        (0.28, 0.48, 0.34, 0.48, -0.05, 2.1),
        (0.45, 0.49, 0.36, 0.48, -0.05, 2.3),
        (0.62, 0.47, 0.35, 0.45, -0.05, 2.3),
        (0.78, 0.40, 0.33, 0.40, -0.04, 2.2),
        (0.90, 0.33, 0.29, 0.35, -0.03, 2.0),
        (1.00, 0.29, 0.27, 0.33, -0.03, 2.0),
    ]
    layout = {
        "eye_f": 0.43, "brow_f": 0.24, "eye_alpha": 27.0, "eye_w": 0.29, "eye_open": 0.98, "iris": 0.94, "nose_tip_f": 0.56, "mouth_f": 0.62,
        "mouth_alpha": 0.0, "nose": "owl", "pupil": "round", "beak": 0.15 * h.muzzle, "beak_w": 0.72, "beak_h": 1.35,
        "beak_col": "#d6c49a", "beak_droop": 0.06, "disc": h.disc,
    }
    ears = "tufts" if h.ear_tufts > 0.0 else "none"
    return HeadModel("owl", _rows(fig.fy, hh, rows), [], layout, ears=ears, hair="none", neck_f=0.74)



def _nautilus(fig) -> HeadModel:
    """A planispiral shell surrounding a separate protruding soft head.

    The skull loft represents the coiled shell and is used for hat fit and
    the neck socket. The face loft represents the animal in the aperture;
    the shell's concave anterior edge and the face are not the same surface.
    """
    # f, transverse radius, forward radius, rear radius, sagittal centre.
    # The broad lower body whorl curves up into the aperture at the front.
    # A circular involute body whorl in the sagittal plane, narrowed across
    # its axis. The anterior indentation is the aperture's upper return;
    # the lower whorl then curves forward around the animal. Sample the
    # continuous contour densely so the shell is round at all sprite scales.
    shell = []
    for i in range(41):
        f = -.09 + 1.18*i/40
        r = math.sqrt(max(0., 1.-((f-.50)/.59)**2))
        back = -.35-.64*r
        front = -.35+.63*r-.44*gauss(f,.435,.105)+.13*gauss(f,.755,.17)
        cz = -.35+.28*smoothstep(.79,.99,f)
        if i in (0,40):
            shell.append((f,0.,0.,0.,-.35,2.))
        else:
            # Keep the neck socket central while preserving the actual
            # front and rear contours of the last whorl.
            cz = min(front-.001,max(back+.001,cz))
            shell.append((f,.52*r,front-cz,cz-back,cz,2.))
    # Soft head is tucked into the recess, not a humanoid face painted on
    # the shell. The lower portion is the muscular oral crown and funnel.
    rows = [
        (.24, 0., 0., 0., .015, 2.),
        (.32, .15, .16, .20, .08, 2.),
        (.42, .25, .28, .26, .13, 2.),
        (.53, .31, .38, .29, .21, 2.),
        (.63, .34, .39, .25, .23, 2.),
        (.73, .30, .39, .26, .20, 2.),
        (.83, .25, .30, .27, .15, 2.),
        (.94, .17, .21, .22, .06, 2.),
        (1.0, .11, .15, .14, .015, 2.),
    ]
    layout = {"eye_f": .655, "brow_f": .57, "eye_alpha": 52.,
              "eye_w": .18 * fig.spec.face.eye_size, "iris": .70,
              "nose_tip_f": .70, "mouth_f": .82, "mouth_alpha": 14.,
              "nose": "nautilus", "pupil": "round"}
    return HeadModel("nautilus", _rows(fig.fy, fig.hh, rows), [], layout,
                     ears="none", hair="none", neck_f=.94,
                     skull_keys=_rows(fig.fy, fig.hh, shell))


def _elephant(fig) -> HeadModel:
    """Broad domed cranium and cheek/jaw volume; the trunk, pinnae and
    tusks are separate projected anatomy, not bumps on a human face."""
    rows = [
        (0., 0., 0., 0., -.06, 2.),
        (.065,.26,.28,.29,-.06,2.),
        (.17,.42,.38,.41,-.055,2.),
        (.33,.49,.47,.47,-.035,2.),
        (.47,.50,.49,.45,-.025,2.),
        (.62,.46,.46,.39,-.015,2.),
        (.77,.39,.39,.33,.0,2.),
        (.90,.32,.32,.26,.015,2.),
        (1.,.22,.24,.21,.015,2.),
    ]
    layout = {"eye_f": .44, "brow_f": .35, "eye_alpha": 50.,
              "eye_w": .172 * fig.spec.face.eye_size, "iris": .70,
              "nose_tip_f": .54, "mouth_f": .86, "mouth_alpha": 27.,
              "nose": "elephant", "pupil": "round"}
    return HeadModel("elephant", _rows(fig.fy, fig.hh, rows), [], layout,
                     ears="none", hair="none", neck_f=.89, shape_preserving=True)


def _cephalopod(fig) -> HeadModel:
    """A bulbous, backward-swept mantle narrowing into a soft oral crown."""
    rows = [
        (-.16,0.,0.,0.,-.36,2.),
        (-.10,.23,.26,.34,-.34,2.),
        (.02,.38,.40,.51,-.31,2.),
        (.16,.49,.47,.65,-.27,2.),
        (.32,.53,.49,.67,-.22,2.),
        (.46,.52,.49,.60,-.13,2.),
        (.58,.47,.45,.48,-.05,2.),
        (.71,.39,.37,.34,.01,2.),
        (.84,.31,.29,.25,.035,2.),
        (.94,.22,.21,.20,.025,2.),
        (1.,.15,.17,.15,.015,2.),
    ]
    layout = {"eye_f": .49, "brow_f": .36, "eye_alpha": 35.,
              "eye_w": .23 * fig.spec.face.eye_size, "iris": .75,
              "nose_tip_f": .66, "mouth_f": .86, "mouth_alpha": 14.,
              "nose": "cephalopod", "pupil": "round"}
    # Orbital hoods are actual relief in the shared head loft.
    def orbital_ridge(a, y):
        f=(y-fig.crown)/fig.hh
        alpha=abs(wrap180(a))
        return fig.hh*(.045*gauss(alpha,35.,19.)*gauss(f,.37,.085)
                       +.025*gauss(alpha,54.,21.)*gauss(f,.59,.085))
    return HeadModel("cephalopod", _rows(fig.fy, fig.hh, rows), [orbital_ridge], layout,
                     ears="none", hair="none", neck_f=.94, shape_preserving=True)


def _tortoise(fig) -> HeadModel:
    """Low giant-tortoise skull with blunt snout and substantial jaw.

    The muzzle extends forward at nostril height, not just at the mouth.
    Rounded-square rings give the cheeks and lower jaw their volume.
    """
    m = .78 + .22 * fig.spec.head.muzzle
    age = fig.spec.body.age
    reach = .13 + .11 * age
    rows = [
        (0., .025, .12, .16, -.10, 2.),
        (.055, .37, .49*m, .40, -.015, 2.2),
        (.15, .49, .67*m, .51, .005, 2.4),
        (.29, .56, .78*m, .57, .025, 2.35),
        (.43, .59, .80*m, .59, .025, 2.35),
        (.56, .55, .82*m, .58, .025, 2.40),
        (.67, .51, .81*m, .55, .02, 2.35),
        (.72, .50, .75*m, .55, .015, 2.25),
        (.83, .47, .65*m, .52, -.005, 2.25),
        (.92, .39, .48*m, .39, -.035, 2.25),
        (1., .25, .28*m, .26, -.08, 2.),
    ]
    rows = [(f, rx, rf, rb, cz+reach, sq) for f,rx,rf,rb,cz,sq in rows]
    layout = {"eye_f": .40, "brow_f": .27, "eye_alpha": 55.,
              "eye_w": .18 * fig.spec.face.eye_size, "iris": .90,
              "nose_tip_f": .40, "mouth_f": .69, "mouth_alpha": 80.,
              "nose": "tortoise", "pupil": "round"}
    def relief(a, y):
        f = (y-fig.crown)/fig.hh
        u = abs(wrap180(a))
        return fig.hh*(.065*gauss(u,55.,24.)*gauss(f,.28,.085)
                       -.027*gauss(u,55.,15.)*gauss(f,.40,.063)
                       +.066*gauss(u,94.,30.)*gauss(f,.76,.14)
                       +.025*gauss(u,0.,32.)*gauss(f,.40,.18))
    return HeadModel("tortoise", _rows(fig.fy, fig.hh, rows), [relief], layout,
                     ears="none", hair="none", neck_f=.86, shape_preserving=True)


def _walrus(fig) -> HeadModel:
    """Earless rounded pinniped skull; the paired muzzle pads and tusks
    are drawn from spatial geometry in walrus.py."""
    m = fig.spec.head.muzzle
    rows = [(0.,0.,0.,0.,-.05,2.),
            (.10,.29,.28,.32,-.05,2.),(.24,.43,.39,.43,-.03,2.),
            (.40,.49,.46,.48,0.,2.),(.55,.51,.55*m,.50,.015,2.),
            (.68,.49,.60*m,.49,.025,2.),(.83,.44,.53*m,.45,.025,2.),
            (.95,.35,.37,.39,.005,2.),(1.,.23,.25,.30,-.02,2.)]
    layout = {"eye_f": .37, "brow_f": .25, "eye_alpha": 29.,
              "eye_w": .25*fig.spec.face.eye_size, "iris": .53,
              "nose_tip_f": .54, "mouth_f": .81, "mouth_alpha": 43.,
              "nose": "walrus", "pupil": "round"}
    return HeadModel("walrus", _rows(fig.fy, fig.hh, rows), [], layout,
                     ears="none", hair="none", neck_f=.57 if fig.spec.family == "pinniped" else .76,
                     muzzle_f=.66, muzzle_alpha=85., shape_preserving=True)


_BUILDERS = {"human": _human, "horse": _horse, "dog": _dog, "cat": _cat, "bird": _bird, "pigeon": _pigeon, "goose": _goose, "sea_lion": _sea_lion, "alligator": _alligator,
             "finch": _finch, "rabbit": _rabbit, "bear": _bear, "ram": _ram, "owl": _owl, "nautilus": _nautilus, "elephant": _elephant, "cephalopod": _cephalopod, "tortoise": _tortoise, "walrus": _walrus}


def head_model(fig) -> HeadModel:
    """The head of ``fig``'s species, made as wide and as deep as its family
    says (``Proportions.head_width``, ``head_depth``)."""
    from dataclasses import replace

    model = _BUILDERS[fig.spec.head.species](fig)
    P = family_of(fig.spec).body
    if P.head_width != 1.0 or P.head_depth != 1.0:
        model.keys = [replace(r, rx=r.rx * P.head_width, rzf=r.rzf * P.head_depth, rzb=r.rzb * P.head_depth, cz=r.cz * P.head_depth)
                      for r in model.keys]
        if model.skull_keys:
            model.skull_keys = [replace(r, rx=r.rx * P.head_width, rzf=r.rzf * P.head_depth, rzb=r.rzb * P.head_depth,
                                        cz=r.cz * P.head_depth) for r in model.skull_keys]
    return model


def skull_loft(model: HeadModel) -> Loft:
    return Loft(list(model.skull_keys or model.keys), shape_preserving=model.shape_preserving)


def head_loft(model: HeadModel) -> Loft:
    return Loft(list(model.keys), list(model.bumps), shape_preserving=model.shape_preserving,
                forward_bumps=list(model.forward_bumps))


__all__ = ["ALBINO", "COATS", "COATS_BY_SEX", "HEAD_SCALE", "HeadModel", "SPECIES", "head_loft", "head_model", "skull_loft"]
