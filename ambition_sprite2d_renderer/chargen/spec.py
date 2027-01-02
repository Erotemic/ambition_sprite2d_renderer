"""The character record: what a generated character IS, as plain data.

A :class:`CharacterSpec` is small and serializable (JSON or YAML). The same
spec always draws the same character; :func:`generate` makes one from a base
and a seed, and :func:`crowd` makes many. A spec is also edited by hand: an
author changes a field and draws it again.

Generation draws EVERY field, in a fixed order, from the seed, and then
applies the fields an author gave (``overrides``). So an override changes only
the field it names: the rest of the character stays the same.

Bases: a body type (slim, average, broad, heavy) in each sex. A base gives the
range each body number is drawn from and the odds of each style; it never
limits what a hand-edited spec may say, only :data:`BOUNDS` does.

Families (``family.py``): the look a spec is drawn in (``standard``, the
default, or ``crew``). A family does not change what the seed draws: it
changes how the body numbers become a drawing. A standard spec does not
write its family, so its record (and its SVG) stays as it was.

Overlays (``overlay.py``): ``overlay`` names hand-drawn art that draws over
or replaces parts of the generated drawing, in every view. The figure
places it and the art draws it. A spec without one does not write the field.
"""

from __future__ import annotations

import copy
import json
import random
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

SCHEMA = "ambition-chargen-v1"

# ---- vocabulary -------------------------------------------------------------------

SEXES = ("female", "male")
BUILDS = ("slim", "average", "broad", "heavy")

EYE_SHAPES = ("almond", "round", "narrow", "hooded", "downturned", "upturned")
BROWS = ("straight", "arched", "angled", "soft", "heavy")
NOSES = ("straight", "button", "long", "hooked", "broad", "upturned")
MOUTHS = ("neutral", "smile", "frown", "smirk")
JAWS = ("round", "square", "pointed", "long", "wide")
#: ``nihongami`` is the geisha's wig-like up-do (a shimada): it is a worn
#: thing, so it sits on any head, an animal's too. ``center_part`` is flat
#: hair parted in the middle and combed back; generation does not pick it.
# Explicit authored choices; keep the seeded random distributions unchanged.
HAIR_STYLE_VARIANTS = ("pompadour", "flame", "tufts", "undercut", "slicked_back", "bangs", "twin_braids", "swept_waves")
HAIR_STYLES = ("bald", "balding", "buzz", "short", "side_part", "curly", "afro", "bob", "pixie", "long", "ponytail", "bun", "braid",
               "nihongami", "center_part") + HAIR_STYLE_VARIANTS
# Explicit authored choices; the seeded facial-hair distribution is unchanged.
FACIAL_HAIR_VARIANTS = ("chevron", "pencil", "handlebar", "horseshoe", "boxed_beard", "van_dyke", "braided_beard", "fan_beard")
#: ``circles`` is the moustache of Sir Cumference, in the toon family only.
FACIAL_HAIR = ("none", "stubble", "mustache", "goatee", "full_beard", "chops") + FACIAL_HAIR_VARIANTS + ("circles",)

TOPS = ("tshirt", "shirt", "tunic", "blouse", "sweater")
SLEEVES = ("short", "long", "rolled")
NECKLINES = ("crew", "v", "collar", "scoop")
#: A ``kimono`` is ankle long, wrapped left over right, with wide hanging
#: sleeves; ``outer_length`` does not apply to it.
OUTERS = ("none", "vest", "jacket", "coat", "robe", "apron", "cardigan", "field_jacket", "kimono")
OUTER_LENGTHS = ("hip", "knee", "ankle", "midcalf", "waist")
BOTTOMS = ("trousers", "shorts", "skirt", "long_skirt", "none")
#: ``geta``: tabi socks on raised wooden sandals (two teeth, a thong strap),
#: ``outfit.geta_height`` tall. Geta raise the whole figure.
SHOES = ("shoes", "boots", "geta", "hooves", "none")
#: How shoes and boots are built: ``chunky`` is a heavy work boot (a thick
#: sole, a broad toe, a wide shaft with a turned cuff). ``tailored`` is a
#: moderately broad leather shoe with a welt, heel and laced vamp.
SHOE_STYLES = ("regular", "chunky", "tailored")
#: How trousers fit: ``baggy`` is wide work trousers gathered at the boot.
FITS = ("regular", "baggy")
#: How a top fits (``garment.top_profile``): ``auto`` takes the top's own
#: (a sweater relaxed, a shirt regular).
TOP_FITS = ("auto", "fitted", "regular", "relaxed", "baggy")
#: Gloves: ``fingerless`` leaves the last joints of the fingers bare.
GLOVES = ("none", "full", "fingerless")
#: Rigid helmets for authored occupational and faction outfits, not random
#: civilian hats. The great helm intentionally covers the face.
HELMET_VARIANTS = ("sallet", "hard_hat", "kettle_helm", "great_helm", "authority_helmet",
                   "authority_patrol_helmet", "authority_enforcement_helmet",
                   "authority_ops_helmet", "authority_suppression_helmet")
#: ``helmet`` retains the generic military steel shell.
OLD_HATS = ("none", "cap", "flat_cap", "brimmed", "beanie", "headscarf", "top_hat", "bowler", "helmet", "beret", "garrison_cap", "peaked_cap",
        "campaign", "authority_command_cap", "toque") + HELMET_VARIANTS
HATS = OLD_HATS + ("tricorne", "burnt_tricorne", "palm_tricorne", "bicorne")
#: ``obi``: the wide sash of a kimono, knotted at the back (``outfit.obi_knot``).
# The eyewear styles have their own wardrobe feature keys. Only one may be
# worn in the default outfit; additional pairs can be hidden alternates.
EYEWEAR_VARIANTS = ("round_glasses", "rectangular_glasses", "aviators", "sunglasses")
EYEWEAR = ("glasses",) + EYEWEAR_VARIANTS
ACCESSORIES = ("glasses", "scarf", "belt", "necklace", "suspenders", "webbing", "dog_tags", "obi", "bow_tie", "neck_goggles") + EYEWEAR_VARIANTS
SPECIES = ("human", "horse", "dog", "cat", "pigeon", "alligator", "finch", "rabbit", "bear", "ram", "owl", "elephant", "cephalopod", "tortoise", "walrus", "goose")
#: The heads that the old drawing (every family but ``toon``) has.
OLD_HEADS = ("human", "horse", "dog", "pigeon", "finch", "elephant", "cephalopod", "tortoise", "walrus")
EAR_STYLES = ("default", "floppy", "pointed")
#: A dog's coat marking, in its second colour (the hair colour): a dark
#: ``mask`` over the muzzle and round the eyes, a white ``blaze`` up the middle
#: of the face, a ``saddle`` over the crown and down the back of the neck.
#: Each is the same on both sides, so a left view may be a mirror.
MARKINGS = ("none", "mask", "blaze", "saddle")
#: A horse's white face marking: a star on the forehead, a narrow strip down
#: the face, a broad blaze from the forehead to the nose, or a snip between
#: the nostrils.
FACE_MARKS = ("none", "star", "strip", "blaze", "snip")
#: A bird's crest: three short feathers raked back (a tuft), a long point
#: swept back off the crown, an upright fan, or a smooth crown.
CRESTS = ("tuft", "swept", "fan", "none")
#: An alligator's scutes down the back of the head and neck: the two rows
#: beside the spine, four rows, or none.
SCUTE_ROWS = ("two", "four", "none")
#: A ram's horns: a ram's ``curl`` (back, down and forward round the ear), or a
#: goat's ``swept`` (up and back in a scimitar arc).
HORN_STYLES = ("curl", "swept")
#: Face paint: ``geisha`` is white face paint (oshiroi) with red lips; on an
#: animal, a pale painted face and red on the jaw line.
MAKEUPS = ("none", "geisha", "mime")
#: A drawn motif on a kimono, near its hem and on its sleeves.
MOTIFS = ("none", "blossom", "dot")
OBI_KNOTS = ("taiko", "bow")
#: The slots a wardrobe item swaps in, and the kinds each slot takes.
SLOTS = {"hat": HATS, "outer": OUTERS, "top": TOPS, "legwear": BOTTOMS, "footwear": SHOES, "hair": HAIR_STYLES, "acc": ACCESSORIES}

# ---- palettes ----------------------------------------------------------------------

#: Skin tones, light to deep. The last three (2026-10-25) carry the range to
#: the deepest human skin; deep skin is drawn with a sheen (``drawkit.sheen``).
SKIN_TONES = ("#f6d9c6", "#efc6a8", "#e6b592", "#d9a17b", "#c68b63", "#ae7451", "#94603f", "#7b4e32", "#643d26", "#4f2f1e",
              "#432819", "#382114", "#2d1a10")
HAIR_COLORS = {
    "black": "#26201c", "dark_brown": "#3f2b1f", "brown": "#5f4029", "chestnut": "#7b4a2b", "auburn": "#8d3f23",
    "ginger": "#b4612d", "dark_blonde": "#9f7b47", "blonde": "#cfa964", "platinum": "#e2d2a6", "grey": "#9b9690", "white": "#dddad5",
}
EYE_COLORS = {"brown": "#5b3a22", "dark": "#2f2520", "hazel": "#7a6a33", "green": "#4e7a4a", "blue": "#4f7fae", "grey": "#7b8995"}
#: Cloth: earthy, workaday colours for townsfolk, and a few strong ones.
CLOTH = (
    "#7a4b2e", "#a4683a", "#5b6b3a", "#3f5a6e", "#6e3b3b", "#c9b28a", "#e6dec9", "#2f3440", "#4a3f5c", "#8a8f4a",
    "#b0453a", "#2e5e5a", "#c99a3c", "#5a5f66", "#24304a", "#9a7b5a", "#7d8f9e", "#8e5a78", "#3d4a2c", "#d8cfb8",
)
LEATHER = ("#4a3123", "#5e3b26", "#3a2a22", "#2c2522", "#6b4a33", "#7a5a3a")
#: Uniform cloth and metal of the Faction of Steel. ``webbing`` is the
#: canvas of a duty belt and its straps; ``brass`` is buttons and badges.
UNIFORM = {"olive_drab": "#5b6136", "khaki": "#b7a77a", "dark_olive": "#3d4a2c", "field_grey": "#6b6e60", "webbing": "#958b5c",
           "brass": "#b8913e"}

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

# ---- the record --------------------------------------------------------------------


@dataclass
class Body:
    height_cm: float = 172.0
    #: Head height (crown to chin) as a part of the height: 0.155 is 6.5
    #: heads, the cast's adult proportion (a cartoon head, not a child's).
    head: float = 0.155
    shoulders: float = 1.0
    chest: float = 1.0
    waist: float = 1.0
    hips: float = 1.0
    #: Abdominal fullness (0..1): expands the waist, flanks, lower back
    #: and upper pelvis; independent of skeletal shoulder and hip width.
    belly: float = 0.0
    #: Mythic walrus: size of a blueberry blossom calyx on the exposed belly.
    berry_calyx: float = 0.0
    #: Keep the neck and the trunk where a head of the ordinary length puts
    #: them. A long jaw then makes the figure taller, not the trunk shorter,
    #: and characters on one body keep one skeleton.
    hold_trunk: bool = False
    bust: float = 0.0
    #: Optional lower, fuller chest geometry; classic keeps older art stable.
    bust_profile: str = "classic"
    #: Apex measured down from the shoulder to the hip, natural profile only.
    bust_height: float = 0.29
    #: Width of the supported anterior volume, independent of the rib cage.
    bust_width: float = 1.0
    #: Vertical support: negative settles lower, positive lifts higher.
    bust_lift: float = 0.0
    legs: float = 1.0
    arms: float = 1.0
    neck: float = 1.0
    #: Human neck/shoulder transition. Classic retains previous artwork.
    neck_profile: str = "anatomical"
    #: Relative trapezius fullness, independent of neck length and shoulder width.
    trapezius: float = 1.0
    limbs: float = 1.0
    #: Contour definition of human arms and calves, separate from limb size.
    limb_definition: float = 1.0
    #: Open-hand artwork: retain the natural wrist roll rather than always showing the palm.
    open_hand_roll: str = "palm_forward"
    #: Optional relaxed empty-hand shape; never changes item grasps.
    rest_hand_style: str = "standard"
    #: Additional outward angle of each resting arm segment (degrees).
    #: A posture parameter, not a change to shoulder width or bone lengths.
    rest_arm_splay: float = 0.0
    #: Resting head pitch in degrees; negative raises the chin. Motion adds to it.
    rest_head_pitch: float = 0.0
    #: 0 young adult .. 1 old: grey hair, a receding line, lines on the face.
    age: float = 0.3


@dataclass
class Face:
    eye_shape: str = "almond"
    eye_size: float = 1.0
    eye_spacing: float = 1.0
    #: Iris size independent of aperture dimensions.
    iris_scale: float = 1.0
    #: Eye aperture height independently of eye width.
    eye_opening: float = 1.0
    #: Weight of the lash line, on top of the outline weight of the family.
    eye_ink_weight: float = 1.0
    #: Fullness of the medial eyebrow, independent of overall weight.
    brow_inner_mass: float = 0.0
    #: Minimum medial brow separation as a fraction of head height.
    brow_gap: float = 0.0
    #: Round the medial eyebrow tip.
    brow_root_taper: float = 0.0
    #: Exaggeration of the angular eyebrow arch.
    brow_arch: float = 0.0
    #: Broad, squared-off dental smile, driven by expression.
    grin_square: float = 0.0
    #: Round an open laugh independently of a clenched smile.
    laugh_roundness: float = 0.0
    #: Expression-linked cheek and glabellar ink accents.
    expression_folds: float = 0.0
    #: Strength of coordinated lower lid and cheek acting.
    cheek_acting: float = 0.0
    #: Opt-in mandible rotation and malar surface deformation.
    jaw_acting: float = 0.0
    #: Sculpt a recessed oral cavity and project separate dental ribbons.
    mouth_depth: float = 0.0
    #: Anatomically anchored crown heights and dental arcs.
    dental_rigidity: float = 0.0
    cheek_deformation: float = 0.0
    brow: str = "straight"
    brow_weight: float = 1.0
    #: Raise the neutral brow, in head-height fractions.
    brow_height: float = 0.0
    #: Cartoon expressivity, applied to jaw opening and smile curvature.
    mouth_acting: float = 1.0
    #: Amount of visible lower teeth and tooth separation in clenched smiles.
    grin_definition: float = 0.0
    #: Expression brow travel, separate from neutral brow placement.
    brow_acting: float = 1.0
    #: Brow width along the forehead, and one-sided neutral lift.
    brow_span: float = 1.0
    brow_asymmetry: float = 0.0
    #: Strength of cheek and forehead contour accents.
    contour_detail: float = 0.0
    #: Additional width and angularity of the mandibular angle.
    jaw_structure: float = 0.0
    #: Independent lower chin width; leaves the mandibular angle unchanged.
    chin_width: float = 1.0
    #: Strength of malar volume and cheek hollow beyond the standard face.
    cheek_relief: float = 0.0
    #: Frontal bone shelf above the sockets, independent of eyebrow hair.
    brow_ridge: float = 0.0
    nose: str = "straight"
    nose_size: float = 1.0
    #: Independent anterior projection of the smooth human nose.
    nose_projection_scale: float = 1.0
    #: Smooth nasal width and vertical length are separate from projection.
    nose_width_scale: float = 1.0
    nose_length_scale: float = 1.0
    #: Fullness of the nose tip, independently of its length.
    nose_tip_roundness: float = 0.0
    #: Strength of the projected relief contour; 0 disables nose ink.
    nose_contour: float = 0.8
    #: Independent weight of the dark nasal contour.
    nose_ink_weight: float = 1.0
    #: How far up the bridge the nose line goes: 0 stops at the tip, 1 is the brow.
    nose_bridge_ink: float = 0.55
    #: Weight and contrast of the animated mouth seam.
    mouth_ink_weight: float = 1.0
    #: Rear cranial depth, independent of facial projection.
    cranium_back: float = 1.0
    #: Optional calibrated surface; the ordinary smooth loft stays the default.
    surface_model: str = "loft"
    #: Warm pigmentation of the nose tip and cheeks.
    nose_blush: float = 0.0
    #: Cartoon family: how red the round of each cheek is. Few people have it: a
    #: record asks for it (0.34 is a clear round).
    cheek_color: float = 0.0
    mouth: str = "neutral"
    mouth_width: float = 1.0
    lips: float = 1.0
    jaw: str = "round"
    jaw_width: float = 1.0
    chin: float = 1.0
    ears: float = 1.0
    ear_angle: float = 0.3
    #: Face paint (``MAKEUPS``).
    makeup: str = "none"
    #: Optional named expression overrides, shared across character looks.
    expression_profile: str = ""
    #: Human facial relief: 0 preserves the classic look; 1 adds a more
    #: sculpted bridge, orbital sockets, cheeks and restrained cel planes.
    relief: float = 0.0
    #: Density of small cheek freckles.
    freckles: float = 0.0
    #: Round the underside of the jaw toward the chin in three dimensions.
    #: Zero retains the original loft; one gives a fully tapered chin.
    jaw_roundness: float = 0.0
    #: Auto selects the family default. Smooth uses the rounded skull and
    #: integrated ears. Anatomical and classic retain their earlier geometry.
    construction: str = "auto"
    #: Transverse width of the head, independently of its height and body.
    head_width: float = 1.0
    #: Length of the midface, redistributing the vertical facial landmarks
    #: within a fixed crown-to-chin height (smooth human construction).
    facial_length: float = 1.0
    #: Negative = upright/full forehead; positive = swept-back forehead.
    forehead_slope: float = 0.0
    #: Extra cranial height as a fraction of the base head height; chin fixed.
    forehead_height: float = 0.0
    #: Extra height distributed below the nose; chin descends farther than lips.
    lower_face_height: float = 0.0
    #: Additional mouth landmark offset as a fraction of head height.
    mouth_height_offset: float = 0.0
    #: Smooth lateral taper between temples, cheek and mandible.
    jaw_taper: float = 0.0
    #: Transverse midface fullness, independent of temples and jaw.
    midface_width: float = 1.0
    #: Squared mandibular cross-section and lower silhouette.
    jaw_boxiness: float = 0.0
    #: Defined malar plane and submalar hollow.
    cheek_plane: float = 0.0
    #: Negative = smooth/full cheek; positive = defined cheekbone and hollow.
    cheekbones: float = 0.0
    #: Orbital depth relative to the surrounding brow and cheekbone.
    orbit_depth: float = 1.0
    #: Negative = receding chin; positive = prominent chin, in profile.
    chin_projection: float = 0.0


@dataclass
class Hair:
    style: str = "short"
    facial: str = "none"
    #: Hair volume: 0 flat .. 1 full.
    volume: float = 0.5
    #: Raise the front hairline on sculpted human cuts, in head-height fractions.
    #: Does not alter the temple or nape, or recolor the hair.
    hairline_recession: float = 0.0
    #: Multiplier of the age-driven hairline recession.
    age_recession: float = 1.0
    #: Fill and secondary sweep around a parted frontal crown.
    part_fill: float = 0.0
    #: Raise frontal locks away from the brows without changing temple coverage.
    fringe_lift: float = 0.0
    #: Coverage and overlapping swept locks at the lower rear crown.
    nape_fill: float = 0.0
    #: Definition of independent overlapping sculpted hair locks.
    lock_definition: float = 0.65
    #: Curl and outward sweep of the sculpted locks.
    lock_curl: float = 0.55
    #: Cross-sectional thickness of the sculpted locks, independent of volume.
    lock_width: float = 1.0
    #: Earlier taper toward the tip, with a fuller root transition.
    lock_taper: float = 0.0
    #: Additional lifted and side-swept secondary curls on swept waves.
    lock_feather: float = 0.0
    #: Turn the free ends outward and upward in skull-relative space.
    lock_tip_curl: float = 0.0
    #: Volume of the supporting scalp shell, independent of free locks.
    scalp_bulk: float = 1.0
    #: Blend swept waves toward compact, staggered, interleaved lock paths.
    lock_interweave: float = 0.0
    #: Reduce the pigment contrast of the leading crown lock independently.
    gray_crown: float = 1.0
    #: Raise crown arches above the supporting scalp without moving roots.
    crown_lift: float = 0.0
    #: Vary crown directions and add short, springy accent curls.
    crown_chaos: float = 0.0
    #: Rooted short supporting waves at the forehead and temples.
    crown_root_fill: float = 0.0
    #: Replace a dominant crown sweep with shorter connected waves.
    crown_lock_split: float = 0.0
    #: Scalp-following posterior waves and fitted nape coverage.
    rear_lock_fill: float = 0.0
    #: Continuous overlapping scalp-following under-locks beneath free curls.
    scalp_lock_coverage: float = 0.0
    #: Opt into locally depth-tested elliptical swept lock surfaces.
    lock_volume: float = 0.0
    #: Width of contrasting pigment within a swept lock.
    streak_width: float = 0.72
    #: Muted, mixed graying on sculpted locks; independent of magic streaks.
    gray_amount: float = 0.0
    gray_temples: float = 0.0
    #: Concentrate gray pigment into selected locks rather than wash all hair.
    gray_contrast: float = 0.0
    #: Lighten gray pigment without changing magic streaks.
    gray_lightness: float = 0.0
    #: How long ``long`` / ``braid`` / ``ponytail`` / ``twin_braids`` hang: 0 shoulder .. 1 mid-back.
    length: float = 0.5
    #: Hair ornaments (kanzashi) in a ``nihongami``: how many (0 .. 6), and
    #: their colour ("": the outfit's accent colour).
    ornaments: int = 0
    ornament_color: str = ""
    #: Optional contrasting locks on gathered cuts or greying temple locks
    #: on sculpted short cuts. Empty preserves the existing material.
    streak_color: str = ""
    #: Extra fullness at the scalp in gathered cuts, separate from the bun.
    crown_volume: float = 0.0
    #: Bun only: lift and round curl-clump relief of the gathered puff.
    bun_puff: float = 0.0

    #: Extra length of a full, fan or braided beard, from 0 (short) to 1 (long).
    beard_length: float = 0.0
    #: Width of the hanging fan or braided beard, relative to the fitted jaw.
    beard_width: float = 1.0


@dataclass
class Head:
    #: The head on the humanoid body: a person, or an anthropomorphic animal.
    species: str = "human"
    #: How far an animal's muzzle (or beak) reaches.
    muzzle: float = 1.0
    #: A dog's ears: floppy or pointed (``default`` is the species' own).
    ears: str = "default"
    # The species' own knobs (``SPECIES_KNOBS``). Each default draws the
    # head as it was before the knob existed.
    #: Dog: the step from the brow down to the muzzle, 1 as drawn; less runs
    #: the forehead into the muzzle (a hound), more domes it (a boxer).
    stop: float = 1.0
    #: Dog: the breadth of the skull.
    skull: float = 1.0
    #: Dog: how far the upper lip (the flews) hangs over the jaw, 0 tight.
    flews: float = 0.0
    #: Dog: the ear's length.
    ear_length: float = 1.0
    #: Dog: a floppy ear folded forward (a button ear), a pointed ear's tip
    #: tipped over; 0 is the plain ear.
    ear_fold: float = 0.0
    #: Dog: where the ears are set, 0 high on the crown .. 1 low at the sides.
    ear_set: float = 0.5
    #: Dog: the coat marking (``MARKINGS``).
    marking: str = "none"
    #: Pigeon: how far the beak's tip turns down, 1 as drawn.
    beak_curve: float = 1.0
    #: Pigeon: the size of the white cere over the beak's base; 0 for none.
    cere: float = 1.0
    #: Pigeon: the strength of the neck's green and purple; 0 for none.
    sheen: float = 1.0
    #: Pigeon: the ring of bare skin round each eye; 0 for none.
    eye_ring: float = 0.0
    #: Cat: the ears' size, 1 as drawn.
    ear_size: float = 1.0
    #: Cat: the fur standing out from the cheeks; 0 for none.
    cheek_fluff: float = 0.0
    #: Cat: a tabby's stripes (the M on the brow, bars on the cheeks), their
    #: strength; 0 for none. The same on both sides, so a mirrored view keeps them.
    stripes: float = 0.0
    #: Horse: the face's length below the brow, 1 as drawn; more sets the
    #: eyes higher on the head and the face runs longer to the muzzle.
    face_length: float = 1.0
    #: Horse: the white face marking (``FACE_MARKS``).
    face_mark: str = "none"
    #: The own head of a main character, or none (``toon.portraits``).
    portrait: str = ""
    #: Bird: the crest's shape (``CRESTS``).
    crest: str = "tuft"
    #: Bird: the crest's feathers' length, 1 as drawn.
    crest_size: float = 1.0
    #: Sea lion: how full the whisker pads stand out, 1 as drawn, 0 flat.
    whisker_pads: float = 1.0
    #: Sea lion: the whiskers' length, 1 as drawn.
    whiskers: float = 1.0
    #: Walrus: length of the paired upper canines relative to the head.
    tusk_length: float = 1.0
    #: Mythic walrus: optional blueberry-style persistent floral calyx.
    berry_calyx: float = 0.0
    #: Alligator: the snout's breadth, 1 as drawn (its length is ``muzzle``).
    snout_width: float = 1.0
    #: Alligator: the scute rows on the back of the head (``SCUTE_ROWS``).
    scute_rows: str = "two"
    #: Finch: how deep and broad the seed-cracking beak is at its base, 1 as
    #: drawn (Darwin's finches differ most in this).
    beak_depth: float = 1.0
    #: Finch: a dark cap over the crown (a goldfinch's), its strength; 0 for none.
    cap: float = 0.0
    #: Finch: a red patch round the beak and over the face (a goldfinch's, a
    #: house finch's), its strength; 0 for none.
    face_patch: float = 0.0
    #: Finch: swept-back contour feathers on the crown and upper nape.
    #: Zero retains the smooth wild-type head. An optional crown pigment
    #: replaces the usual dark-cap tint, not the coat's base color.
    crown_sweep: float = 0.0
    crown_color: str = ""
    #: Finch: move the frontal edge of the crown pigment back, retaining
    #: the nape and temporal plumage. Zero preserves the natural cap.
    crown_recession: float = 0.0
    #: Finch: taper the lower auricular cheeks without moving the bill or eyes.
    cheek_taper: float = 0.0
    #: Finch: neutral lid opening relative to the full round avian globe.
    #: Lower values hood the upper lid; the underlying iris stays round.
    eye_aperture: float = 1.0
    #: Finch: contrast of small overlapping covert marks (0 = solid planes).
    feather_detail: float = 1.0
    #: Rabbit: the ears lopped, 0 upright .. 1 hanging down beside the face.
    ear_lop: float = 0.0
    #: Ram: the horns' size, 1 as drawn; 0 for none (a polled head).
    horns: float = 1.0
    #: Ram: the horns' shape (``HORN_STYLES``).
    horn_style: str = "curl"
    #: Ram: a goat's beard under the chin, its length; 0 for none.
    beard: float = 0.0
    #: Owl: the feather tufts over the eyes (the "ears"), their length; 0 for none.
    ear_tufts: float = 1.0
    #: Owl: how strongly the facial disc's dark rim is drawn, 1 as drawn.
    disc: float = 1.0


@dataclass
class Palette:
    skin: str = SKIN_TONES[3]
    hair: str = HAIR_COLORS["brown"]
    eyes: str = EYE_COLORS["brown"]


@dataclass
class Outfit:
    top: str = "shirt"
    sleeves: str = "long"
    neckline: str = "collar"
    top_color: str = CLOTH[6]
    #: Fitted high-collared buttoned service shirt, independent of outerwear.
    top_finish: str = "plain"
    top_trim_color: str = ""
    #: Contrasting folded shirt collar showing above a collared sweater.
    shirt_collar_color: str = ""
    tucked: bool = True
    outer: str = "none"
    outer_length: str = "hip"
    outer_color: str = CLOTH[0]
    outer_open: bool = True
    #: Additional open-front clearance, in azimuth degrees, for a long coat.
    outer_open_angle: float = 0.0
    bottom: str = "trousers"
    bottom_color: str = CLOTH[7]
    #: Waist-suspended cloth instead of leg-bound skirt halves.
    bottom_drape: str = "legged"
    bottom_flare: float = 0.0
    #: Continuous, body-clearing cut for waist-suspended skirts.
    bottom_cut: str = "classic"
    #: Accent band width as a fraction of the skirt length.
    bottom_hem_band: float = 0.0
    #: A robe's border at the hem in the accent colour, as a part of the skirt
    #: length; 0 for none.
    outer_hem_band: float = 0.0
    #: How strongly a robe's skirt shows its hanging folds; 0 for plain cloth.
    outer_folds: float = 0.0
    #: How much of the arm a robe's sleeve covers. A shorter sleeve shows the
    #: cuff of the garment below it.
    robe_sleeve_reach: float = 0.97
    #: Reduce ink inside joined cloth sleeves; continuous also softens the
    #: underlying skin elbow so it cannot print a ring through the cloth.
    sleeve_joint_ink: str = "standard"
    shoes: str = "shoes"
    shoe_color: str = LEATHER[0]
    hat: str = "none"
    #: Hood state for opt-in authored hood garments. None keeps existing art.
    hood: str = "none"
    hat_color: str = CLOTH[2]
    #: Optional explicit band color for hats with ribbons.
    hat_band_color: str = ""
    #: Crown height multiplier for brimmed hats, preserving default art.
    hat_crown_scale: float = 1.0
    accessories: List[str] = field(default_factory=list)
    accent_color: str = CLOTH[10]
    #: Optional spectacle frame material and thickness multiplier.
    eyewear_color: str = ""
    eyewear_weight: float = 1.0
    #: Lens footprint dimensions, independent of frame weight.
    eyewear_width: float = 1.0
    eyewear_height: float = 1.0
    #: Optional transparent lens tint; opacity is independent of frame colour.
    eyewear_lens_color: str = ""
    eyewear_lens_opacity: float = 0.30
    #: Rounded lens shape stretch toward oval rather than circle.
    eyewear_oval: float = 0.0
    #: Vertical fit relative to the neutral canthus line (head-height units).
    eyewear_y_offset: float = 0.0
    #: Scale the service tunic button diameter independently of trim.
    uniform_button_scale: float = 1.0
    #: Optional stain pigment on the lower coat panels. Empty = clean.
    outer_stain_color: str = ""
    outer_stain_amount: float = 0.0
    #: Optional vial tint for laboratory pockets.
    lab_vial_color: str = ""
    #: Alternates drawn into the rig but hidden: ``"slot:kind"`` items
    #: (``"hat:bowler"``, ``"outer:coat"``) a clip or a game can swap in.
    wardrobe: List[str] = field(default_factory=list)
    #: The outer garment's second colour: a kimono's collar, lining and hem
    #: ("": a light tone of ``outer_color``).
    trim_color: str = ""
    #: A kimono's drawn motif (``MOTIFS``), in the trim colour.
    motif: str = "none"
    #: The obi's colour ("": the accent colour) and its knot at the back.
    obi_color: str = ""
    obi_knot: str = "taiko"
    #: How tall geta are, in cm (sole of the foot to the ground).
    geta_height: float = 9.0
    #: The shoes' build (``SHOE_STYLES``) and the trousers' fit (``FITS``).
    shoe_style: str = "regular"
    fit: str = "regular"
    #: Gloves (``GLOVES``) and their colour ("": the shoes' leather).
    gloves: str = "none"
    glove_color: str = ""
    #: How much a long coat's skirt flares out at its hem (0 as cut, 1 a
    #: full swing).
    outer_flare: float = 0.0
    #: Front and rear coat vents: fraction of the hanging length opened
    #: from the hem upward. Zero retains the original uninterrupted skirt.
    outer_vent: float = 0.0
    #: Hanging: broad waist-suspended front/rear panels on a closed long coat.
    outer_drape: str = "legged"
    #: Workwear: structured canvas, a wider opening and sewn construction.
    outer_cut: str = "classic"
    #: Optional decorative finish on ordinary aprons, vests and coats.
    #: Utility adds reinforced patch pockets and workshop tools to a workcoat.
    outer_finish: str = "plain"
    #: Visible contents of open laboratory patch pockets.
    pocket_contents: str = "none"
    #: Optional sewn sleeve band, on an anatomical side (not screen side).
    sleeve_band_side: str = "none"
    sleeve_band_color: str = ""
    #: Existing faction emblem projected onto the fabric.
    sleeve_band_mark: str = "none"
    #: The top's fit (``TOP_FITS``) and how much looser than that it hangs
    #: (0 as fitted, 1 the loosest): body and sleeves more than the collar.
    top_fit: str = "auto"
    #: Tunic skirt extension below the crotch as a fraction of trunk length.
    tunic_extension: float = 0.32
    top_bagginess: float = 0.0
    #: Three-piece suit cut and neckwear: lounge, period or open collar.
    suit_style: str = "lounge"
    #: Optional surface-projected motif on a three-piece waistcoat.
    waistcoat_motif: str = "none"


@dataclass
class CharacterSpec:
    name: str = "Townsperson"
    base: str = "average_female"
    seed: int = 0
    body: Body = field(default_factory=Body)
    face: Face = field(default_factory=Face)
    hair: Hair = field(default_factory=Hair)
    palette: Palette = field(default_factory=Palette)
    outfit: Outfit = field(default_factory=Outfit)
    head: Head = field(default_factory=Head)
    #: The family the spec is drawn in (``family.FAMILIES``).
    family: str = "standard"
    #: Hand-drawn art over its parts (``overlay.py``: the name of a file in
    #: ``data/overlays``), or "" for none. The seed does not draw it.
    overlay: str = ""
    # Optional social motion style. Combat uses the common library.
    motion_profile: str = "standard"
    #: View used for horizontal walking, independent of travel direction.
    walk_view: str = "side"
    #: The run and its stop use one view. A sprint stays in profile.
    run_view: str = "side"

    @property
    def sex(self) -> str:
        return BASES[self.base].sex

    def to_dict(self) -> Dict[str, Any]:
        d = {"schema": SCHEMA, **asdict(self)}
        if d["family"] == "standard":
            # The default is not written: a standard record stays as it was.
            del d["family"]
        if not d["overlay"]:
            del d["overlay"]
        if d["motion_profile"] == "standard":
            del d["motion_profile"]
        for view in ("walk_view", "run_view"):
            if d[view] == "side":
                del d[view]
        for (section, name), default in OPTIONAL_DEFAULTS.items():
            if d[section][name] == default:
                del d[section][name]
        owned = SPECIES_KNOBS.get(self.head.species, ())
        for name, default in HEAD_KNOB_DEFAULTS.items():
            if name not in owned and d["head"][name] == default:
                del d["head"][name]
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=False) + "\n"

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CharacterSpec":
        data = dict(data)
        schema = data.pop("schema", SCHEMA)
        if schema != SCHEMA:
            raise ValueError(f"not a {SCHEMA} record: schema={schema!r}")
        unknown = set(data) - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f"unknown spec fields: {sorted(unknown)}")
        kw: Dict[str, Any] = {}
        for f in fields(cls):
            if f.name not in data:
                continue
            value = data[f.name]
            sub = _SECTIONS.get(f.name)
            if sub is not None:
                kw[f.name] = _section_from_dict(sub, value, f.name)
            else:
                kw[f.name] = value
        return cls(**kw)

    @classmethod
    def from_json(cls, text: str) -> "CharacterSpec":
        return cls.from_dict(json.loads(text))

    @classmethod
    def load(cls, path: Path | str) -> "CharacterSpec":
        """Read a JSON or YAML spec. A partial file (some fields left out) is
        completed from its ``base`` and ``seed`` by :func:`generate`."""
        text = Path(path).read_text(encoding="utf8")
        if str(path).endswith((".yaml", ".yml")):
            import yaml

            data = yaml.safe_load(text)
        else:
            data = json.loads(text)
        return complete(data)

    def save(self, path: Path | str) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if str(path).endswith((".yaml", ".yml")):
            import yaml

            path.write_text(yaml.safe_dump(self.to_dict(), sort_keys=False), encoding="utf8")
        else:
            path.write_text(self.to_json(), encoding="utf8")
        return path


_SECTIONS = {"body": Body, "face": Face, "hair": Hair, "palette": Palette, "outfit": Outfit, "head": Head}
#: The head fields each species draws. On another head such a field keeps its
#: default (generation resets it) and a record does not write it, so the
#: records and SVGs of every other species stay as they were. A species' own
#: knobs are always written, so a value an author sets is never redrawn.
SPECIES_KNOBS: Dict[str, Tuple[str, ...]] = {
    "dog": ("stop", "skull", "flews", "ear_length", "ear_fold", "ear_set", "marking"),
    "pigeon": ("beak_curve", "cere", "sheen", "eye_ring"),
    "cat": ("ear_size", "cheek_fluff", "stripes"),
    "horse": ("face_length", "face_mark"),
    "walrus": ("whisker_pads", "whiskers", "tusk_length", "berry_calyx"),
    "alligator": ("snout_width", "scute_rows"),
    "finch": ("beak_depth", "cap", "face_patch", "crown_sweep", "crown_color",
              "crown_recession", "cheek_taper", "eye_aperture", "feather_detail"),
    "rabbit": ("ear_length", "ear_lop"),
    "bear": ("ear_size",),
    "ram": ("horns", "horn_style", "beard"),
    "owl": ("ear_tufts", "disc"),
}
HEAD_KNOB_DEFAULTS: Dict[str, Any] = {f.name: f.default for f in fields(Head) if f.name not in ("species", "muzzle", "ears", "portrait")}
#: Fields added after the first records: a record writes one only when it is
#: not at its default, so an older record (and its SVG) stays as it was.
OPTIONAL_DEFAULTS: Dict[Tuple[str, str], Any] = {
    ("body", "hold_trunk"): False,
    ("body", "bust_profile"): "classic",
    ("body", "bust_height"): 0.29,
    ("body", "bust_width"): 1.0,
    ("body", "bust_lift"): 0.0,
    ("body", "limb_definition"): 1.0,
    ("body", "open_hand_roll"): "palm_forward",
    ("body", "rest_hand_style"): "standard",
    ("body", "rest_arm_splay"): 0.0,
    ("body", "rest_head_pitch"): 0.0,
    ("body", "neck_profile"): "anatomical",
    ("body", "trapezius"): 1.0,
    ("outfit", "hood"): "none",
    ("outfit", "outer_cut"): "classic",
    ("outfit", "outer_open_angle"): 0.0,
    ("outfit", "outer_finish"): "plain",
    ("outfit", "top_finish"): "plain",
    ("outfit", "top_trim_color"): "",
    ("outfit", "pocket_contents"): "none",
    ("outfit", "sleeve_band_side"): "none",
    ("outfit", "sleeve_band_color"): "",
    ("outfit", "sleeve_band_mark"): "none",
    ("outfit", "suit_style"): "lounge",
    ("outfit", "waistcoat_motif"): "none",
    ("outfit", "shirt_collar_color"): "",
    ("outfit", "eyewear_color"): "",
    ("outfit", "eyewear_weight"): 1.0,
    ("outfit", "eyewear_width"): 1.0,
    ("outfit", "eyewear_height"): 1.0,
    ("outfit", "eyewear_lens_color"): "",
    ("outfit", "eyewear_lens_opacity"): 0.30,
    ("outfit", "eyewear_oval"): 0.0,
    ("outfit", "eyewear_y_offset"): 0.0,
    ("outfit", "uniform_button_scale"): 1.0,
    ("outfit", "outer_stain_color"): "",
    ("outfit", "outer_stain_amount"): 0.0,
    ("outfit", "lab_vial_color"): "",
    ("face", "iris_scale"): 1.0,
    ("face", "eye_opening"): 1.0,
    ("face", "eye_ink_weight"): 1.0,
    ("face", "brow_inner_mass"): 0.0,
    ("face", "brow_gap"): 0.0,
    ("face", "brow_root_taper"): 0.0,
    ("face", "dental_rigidity"): 0.0,
    ("face", "laugh_roundness"): 0.0,
    ("face", "brow_arch"): 0.0,
    ("face", "grin_square"): 0.0,
    ("face", "expression_folds"): 0.0,
    ("face", "cheek_acting"): 0.0,
    ("face", "jaw_acting"): 0.0,
    ("face", "mouth_depth"): 0.0,
    ("face", "cheek_deformation"): 0.0,
    ("face", "brow_height"): 0.0,
    ("face", "mouth_acting"): 1.0,
    ("face", "grin_definition"): 0.0,
    ("face", "brow_acting"): 1.0,
    ("face", "brow_span"): 1.0,
    ("face", "brow_asymmetry"): 0.0,
    ("face", "contour_detail"): 0.0,
    ("face", "jaw_structure"): 0.0,
    ("face", "chin_width"): 1.0,
    ("face", "cheek_relief"): 0.0,
    ("face", "brow_ridge"): 0.0,
    ("face", "nose_projection_scale"): 1.0,
    ("face", "nose_width_scale"): 1.0,
    ("face", "nose_length_scale"): 1.0,
    ("face", "nose_tip_roundness"): 0.0,
    ("face", "nose_contour"): 0.8,
    ("face", "nose_ink_weight"): 1.0,
    ("face", "nose_bridge_ink"): 0.55,
    ("face", "mouth_ink_weight"): 1.0,
    ("face", "cranium_back"): 1.0,
    ("face", "forehead_height"): 0.0,
    ("face", "lower_face_height"): 0.0,
    ("face", "mouth_height_offset"): 0.0,
    ("face", "jaw_taper"): 0.0,
    ("face", "midface_width"): 1.0,
    ("face", "jaw_boxiness"): 0.0,
    ("face", "cheek_plane"): 0.0,
    ("face", "surface_model"): "loft",
    ("face", "nose_blush"): 0.0,
    ("face", "cheek_color"): 0.0,
    ("hair", "beard_width"): 1.0,
    ("face", "makeup"): "none",
    ("face", "expression_profile"): "",
    ("face", "relief"): 0.0,
    ("face", "jaw_roundness"): 0.0,
    ("face", "construction"): "auto",
    ("hair", "ornaments"): 0,
    ("hair", "ornament_color"): "",
    ("hair", "streak_color"): "",
    ("hair", "hairline_recession"): 0.0,
    ("hair", "age_recession"): 1.0,
    ("hair", "part_fill"): 0.0,
    ("hair", "fringe_lift"): 0.0,
    ("hair", "nape_fill"): 0.0,
    ("hair", "crown_volume"): 0.0,
    ("hair", "lock_definition"): 0.65,
    ("hair", "streak_width"): 0.72,
    ("hair", "gray_amount"): 0.0,
    ("hair", "gray_temples"): 0.0,
    ("hair", "gray_contrast"): 0.0,
    ("hair", "gray_lightness"): 0.0,
    ("hair", "lock_curl"): 0.55,
    ("hair", "lock_width"): 1.0,
    ("hair", "lock_taper"): 0.0,
    ("hair", "lock_feather"): 0.0,
    ("hair", "lock_tip_curl"): 0.0,
    ("hair", "scalp_bulk"): 1.0,
    ("hair", "lock_interweave"): 0.0,
    ("hair", "gray_crown"): 1.0,
    ("hair", "crown_lift"): 0.0,
    ("hair", "crown_chaos"): 0.0,
    ("hair", "crown_root_fill"): 0.0,
    ("hair", "crown_lock_split"): 0.0,
    ("hair", "rear_lock_fill"): 0.0,
    ("hair", "scalp_lock_coverage"): 0.0,
    ("hair", "lock_volume"): 0.0,
    ("hair", "bun_puff"): 0.0,
    ("head", "portrait"): "",
    ("outfit", "trim_color"): "",
    ("outfit", "motif"): "none",
    ("outfit", "obi_color"): "",
    ("outfit", "obi_knot"): "taiko",
    ("outfit", "geta_height"): 9.0,
    ("outfit", "shoe_style"): "regular",
    ("outfit", "fit"): "regular",
    ("outfit", "gloves"): "none",
    ("outfit", "glove_color"): "",
    ("outfit", "outer_flare"): 0.0,
    ("outfit", "outer_vent"): 0.0,
    ("outfit", "outer_drape"): "legged",
    ("outfit", "bottom_drape"): "legged",
    ("outfit", "bottom_flare"): 0.0,
    ("outfit", "bottom_cut"): "classic",
    ("outfit", "bottom_hem_band"): 0.0,
    ("outfit", "outer_hem_band"): 0.0,
    ("outfit", "outer_folds"): 0.0,
    ("outfit", "robe_sleeve_reach"): 0.97,
    ("outfit", "sleeve_joint_ink"): "standard",
    ("outfit", "top_fit"): "auto",
    ("outfit", "top_bagginess"): 0.0,
}


def _section_from_dict(kind, value: Mapping[str, Any], where: str):
    if not isinstance(value, Mapping):
        raise ValueError(f"{where} must be a mapping")
    value = dict(value)
    if where == "body" and "bust_sag" in value and "bust_lift" not in value:
        # Backwards compatibility: positive sag settled the apex lower.
        value["bust_lift"] = -float(value.pop("bust_sag"))
    unknown = set(value) - {f.name for f in fields(kind)}
    if unknown:
        raise ValueError(f"unknown {where} fields: {sorted(unknown)}")
    return kind(**dict(value))


# ---- bounds ---------------------------------------------------------------------------

#: The hard limits a spec, generated or hand-edited, must keep (inclusive).
BOUNDS: Dict[str, Tuple[float, float]] = {
    "outfit.hat_crown_scale": (0.6, 1.4),
    "body.height_cm": (80.0, 230.0),
    "body.head": (0.115, 0.36),
    "body.shoulders": (0.8, 1.25),
    "body.chest": (0.8, 1.35),
    "body.waist": (0.8, 1.6),
    "body.hips": (0.85, 1.4),
    "body.belly": (0.0, 1.0),
    "body.berry_calyx": (0.0, 1.0),
    "body.bust": (0.0, 1.0),
    "body.bust_height": (0.25, 0.39),
    "body.bust_width": (0.8, 1.2),
    "body.bust_lift": (-1.0, 1.0),
    "body.legs": (0.8, 1.3),
    "body.arms": (0.9, 1.1),
    "body.neck": (0.8, 2.6),
    "body.trapezius": (0.0, 1.5),
    "body.limbs": (0.8, 1.4),
    "body.limb_definition": (0.0, 1.5),
    "body.rest_arm_splay": (-12.0, 12.0),
    "body.rest_head_pitch": (-12.0, 12.0),
    "body.age": (0.0, 1.0),
    "face.eye_size": (0.75, 1.2),
    "face.freckles": (0.0, 1.0),
    "face.eye_spacing": (0.85, 1.15),
    "face.iris_scale": (0.5, 1.4),
    "face.eye_opening": (0.7, 1.4),
    "face.eye_ink_weight": (0.4, 2.0),
    "face.brow_inner_mass": (0.0, 1.0),
    "face.brow_gap": (0.0, 0.14),
    "face.brow_root_taper": (0.0, 1.0),
    "face.dental_rigidity": (0.0, 1.0),
    "face.laugh_roundness": (0.0, 1.0),
    "face.brow_arch": (0.0, 1.0),
    "face.grin_square": (0.0, 1.0),
    "face.expression_folds": (0.0, 1.0),
    "face.cheek_acting": (0.0, 1.0),
    "face.jaw_acting": (0.0, 1.0),
    "face.mouth_depth": (0.0, 1.0),
    "face.cheek_deformation": (0.0, 1.0),
    "face.brow_weight": (0.5, 2.2),
    "face.brow_span": (0.75, 1.4),
    "face.brow_asymmetry": (-1.0, 1.0),
    "face.contour_detail": (0.0, 1.0),
    "face.brow_height": (-0.05, 0.10),
    "face.mouth_acting": (0.7, 2.2),
    "face.grin_definition": (0.0, 1.0),
    "face.brow_acting": (0.6, 1.8),
    "face.jaw_structure": (0.0, 1.0),
    "face.chin_width": (0.65, 1.4),
    "face.cheek_relief": (0.0, 1.0),
    "face.brow_ridge": (0.0, 1.0),
    "face.nose_size": (0.75, 1.3),
    "face.nose_projection_scale": (0.5, 2.0),
    "face.nose_width_scale": (0.75, 1.35),
    "face.nose_length_scale": (0.85, 1.15),
    "face.nose_tip_roundness": (0.0, 1.0),
    "face.nose_contour": (0.0, 1.0),
    "face.nose_ink_weight": (0.5, 2.5),
    "face.nose_bridge_ink": (0.0, 1.0),
    "face.mouth_ink_weight": (0.5, 2.5),
    "face.cranium_back": (0.8, 1.2),
    "face.nose_blush": (0.0, 1.0),
    "face.cheek_color": (0.0, 1.0),
    "face.relief": (0.0, 1.0),
    "face.jaw_roundness": (0.0, 1.0),
    "face.mouth_width": (0.8, 1.2),
    "face.lips": (0.5, 1.4),
    "face.jaw_width": (0.85, 1.18),
    "face.chin": (0.5, 1.5),
    "face.ears": (0.8, 1.2),
    "face.ear_angle": (0.0, 1.0),
    "face.head_width": (0.86, 1.14),
    "face.facial_length": (0.88, 1.12),
    "face.forehead_slope": (-1.0, 1.0),
    "face.forehead_height": (0.0, 0.16),
    "face.lower_face_height": (0.0, 0.14),
    "face.mouth_height_offset": (-0.035, 0.035),
    "face.jaw_taper": (0.0, 1.0),
    "face.midface_width": (0.78, 1.15),
    "face.jaw_boxiness": (0.0, 1.0),
    "face.cheek_plane": (0.0, 1.0),
    "face.cheekbones": (-1.0, 1.0),
    "face.orbit_depth": (0.5, 1.5),
    "face.chin_projection": (-1.0, 1.0),
    "hair.volume": (0.0, 1.0),
    "hair.lock_definition": (0.0, 1.0),
    "hair.streak_width": (0.1, 1.0),
    "hair.gray_amount": (0.0, 1.0),
    "hair.gray_temples": (0.0, 1.0),
    "hair.gray_contrast": (0.0, 1.0),
    "hair.gray_lightness": (0.0, 1.0),
    "hair.lock_curl": (0.0, 1.0),
    "hair.lock_width": (0.35, 1.4),
    "hair.lock_taper": (0.0, 1.0),
    "hair.lock_feather": (0.0, 1.0),
    "hair.lock_tip_curl": (0.0, 1.0),
    "hair.scalp_bulk": (0.55, 1.25),
    "hair.lock_interweave": (0.0, 1.0),
    "hair.gray_crown": (0.0, 1.0),
    "hair.crown_lift": (0.0, 1.0),
    "hair.crown_chaos": (0.0, 1.0),
    "hair.crown_root_fill": (0.0, 1.0),
    "hair.crown_lock_split": (0.0, 1.0),
    "hair.rear_lock_fill": (0.0, 1.0),
    "hair.scalp_lock_coverage": (0.0, 1.0),
    "hair.lock_volume": (0.0, 1.0),
    "hair.hairline_recession": (0.0, 0.14),
    "hair.age_recession": (0.0, 1.0),
    "hair.part_fill": (0.0, 1.0),
    "hair.fringe_lift": (0.0, 1.0),
    "hair.nape_fill": (0.0, 1.0),
    "hair.crown_volume": (0.0, 1.0),
    "hair.bun_puff": (0.0, 1.0),
    "hair.length": (0.0, 1.0),
    "hair.beard_length": (0.0, 1.0),
    "hair.beard_width": (0.75, 1.35),
    "outfit.tunic_extension": (0.0, 0.6),
    "head.muzzle": (0.6, 1.4),
    "head.stop": (0.3, 1.6),
    "head.skull": (0.85, 1.2),
    "head.flews": (0.0, 1.0),
    "head.ear_length": (0.7, 1.35),
    "head.ear_fold": (0.0, 1.0),
    "head.ear_set": (0.0, 1.0),
    "head.beak_curve": (0.0, 3.0),
    "head.cere": (0.0, 2.0),
    "head.sheen": (0.0, 2.0),
    "head.eye_ring": (0.0, 1.0),
    "head.ear_size": (0.75, 1.35),
    "head.cheek_fluff": (0.0, 1.0),
    "head.stripes": (0.0, 1.0),
    "head.face_length": (0.7, 1.5),
    "head.crest_size": (0.6, 1.6),
    "head.whisker_pads": (0.0, 2.5),
    "head.whiskers": (0.5, 1.6),
    "head.tusk_length": (0.4, 1.5),
    "head.berry_calyx": (0.0, 1.0),
    "head.snout_width": (0.8, 1.25),
    "head.beak_depth": (0.6, 1.6),
    "head.cap": (0.0, 1.0),
    "head.face_patch": (0.0, 1.0),
    "head.crown_sweep": (0.0, 1.0),
    "head.crown_recession": (0.0, 1.0),
    "head.cheek_taper": (0.0, 1.0),
    "head.eye_aperture": (0.45, 1.0),
    "head.feather_detail": (0.0, 1.0),
    "head.ear_lop": (0.0, 1.0),
    "head.horns": (0.0, 1.5),
    "head.beard": (0.0, 1.5),
    "head.ear_tufts": (0.0, 1.6),
    "head.disc": (0.0, 1.5),
    "outfit.geta_height": (3.0, 16.0),
    "outfit.outer_flare": (0.0, 1.0),
    "outfit.bottom_flare": (0.0, 1.0),
    "outfit.bottom_hem_band": (0.0, 0.15),
    "outfit.outer_hem_band": (0.0, 0.15),
    "outfit.outer_folds": (0.0, 1.5),
    "outfit.robe_sleeve_reach": (0.75, 1.0),
    "outfit.outer_vent": (0.0, 1.0),
    "outfit.top_bagginess": (0.0, 1.0),
    "outfit.outer_open_angle": (0.0, 18.0),
    "outfit.eyewear_weight": (0.6, 2.4),
    "outfit.eyewear_width": (0.65, 1.20),
    "outfit.eyewear_height": (0.65, 1.20),
    "outfit.eyewear_lens_opacity": (0.0, 1.0),
    "outfit.eyewear_oval": (0.0, 1.0),
    "outfit.eyewear_y_offset": (-0.04, 0.04),
    "outfit.uniform_button_scale": (0.7, 2.5),
    "outfit.outer_stain_amount": (0.0, 1.0),
}

CHOICES: Dict[str, Sequence[str]] = {
    "body.bust_profile": ("classic", "natural"),
    "body.open_hand_roll": ("palm_forward", "natural"),
    "body.rest_hand_style": ("standard", "graceful"),
    "outfit.hood": ("none", "up", "down"),
    "outfit.bottom_drape": ("legged", "hanging"),
    "outfit.bottom_cut": ("classic", "soft_flared"),
    "outfit.sleeve_joint_ink": ("standard", "soft", "continuous"),
    "body.neck_profile": ("classic", "anatomical"),
    "outfit.outer_cut": ("classic", "workwear", "howie"),
    "outfit.outer_drape": ("legged", "hanging", "open_hanging"),
    "outfit.outer_finish": ("plain", "stitched", "embroidered", "utility", "ceremonial_arch", "ceremonial_delta", "tailored", "woven_delta", "mantled_delta", "piped", "formal_piped", "three_piece", "frock_coat", "lab_coat"),
    "outfit.top_finish": ("plain", "service_uniform"),
    "outfit.pocket_contents": ("none", "lab_tools"),
    "outfit.sleeve_band_side": ("none", "left", "right", "both"),
    "outfit.sleeve_band_mark": ("none", "castle_godwin"),
    "face.eye_shape": EYE_SHAPES,
    "face.brow": BROWS,
    "face.nose": NOSES,
    "face.mouth": MOUTHS,
    "face.jaw": JAWS,
    "hair.style": HAIR_STYLES,
    "hair.facial": FACIAL_HAIR,
    "outfit.top": TOPS,
    "outfit.sleeves": SLEEVES,
    "outfit.neckline": NECKLINES,
    "outfit.outer": OUTERS,
    "outfit.outer_length": OUTER_LENGTHS,
    "outfit.suit_style": ("lounge", "period", "open_collar"),
    "outfit.waistcoat_motif": ("none", "celestial"),
    "outfit.bottom": BOTTOMS,
    "outfit.shoes": SHOES,
    "outfit.hat": HATS,
    "head.species": SPECIES,
    "head.ears": EAR_STYLES,
    "head.marking": MARKINGS,
    "head.face_mark": FACE_MARKS,
    "head.crest": CRESTS,
    "head.scute_rows": SCUTE_ROWS,
    "head.horn_style": HORN_STYLES,
    "face.makeup": MAKEUPS,
    "face.construction": ("auto", "smooth", "classic", "anatomical"),
    "face.surface_model": ("loft", "calibrated_v2"),
    "outfit.motif": MOTIFS,
    "outfit.obi_knot": OBI_KNOTS,
    "outfit.shoe_style": SHOE_STYLES,
    "outfit.fit": FITS,
    "outfit.top_fit": TOP_FITS,
    "outfit.gloves": GLOVES,
}
#: Colours that may be "" (derived from another colour).
OPTIONAL_COLORS = ("head.crown_color", "hair.ornament_color", "hair.streak_color", "outfit.trim_color", "outfit.obi_color", "outfit.glove_color", "outfit.eyewear_color", "outfit.eyewear_lens_color", "outfit.shirt_collar_color", "outfit.hat_band_color", "outfit.top_trim_color", "outfit.sleeve_band_color", "outfit.outer_stain_color", "outfit.lab_vial_color")
COLORS = ("palette.skin", "palette.hair", "palette.eyes", "outfit.top_color", "outfit.outer_color", "outfit.bottom_color",
          "outfit.shoe_color", "outfit.hat_color", "outfit.accent_color")


def _get(spec: CharacterSpec, dotted: str):
    section, name = dotted.split(".")
    return getattr(getattr(spec, section), name)


def validate(spec: CharacterSpec) -> List[str]:
    """Every way ``spec`` breaks the schema; an empty list is a valid spec."""
    errors: List[str] = []
    if spec.base not in BASES:
        errors.append(f"base {spec.base!r} is not one of {sorted(BASES)}")
    from .family import FAMILIES

    if spec.family not in FAMILIES:
        errors.append(f"family {spec.family!r} is not one of {sorted(FAMILIES)}")
    elif spec.head.species not in OLD_HEADS and FAMILIES[spec.family].drawing != "toon":
        errors.append(f"head.species={spec.head.species}: only the toon family draws it, not {spec.family!r}")
    if spec.family in FAMILIES and FAMILIES[spec.family].drawing != "toon":
        if spec.outfit.hat in HATS and spec.outfit.hat not in OLD_HATS:
            errors.append(f"outfit.hat={spec.outfit.hat}: only the toon family draws it")
    if spec.motion_profile not in ("standard", "inventor"):
        errors.append(f"unknown motion_profile {spec.motion_profile!r}")
    for field in ("walk_view", "run_view"):
        view = getattr(spec, field)
        if view not in ("side", "front_3q"):
            errors.append(f"unknown {field} {view!r}")
    if spec.overlay:
        from .overlay import available, path_of as overlay_path

        if not overlay_path(spec.overlay).exists():
            errors.append(f"overlay {spec.overlay!r} is not one of {available()}")
    if spec.face.expression_profile:
        from .face import expression_palette

        try:
            expression_palette(spec.face.expression_profile)
        except (ValueError, OSError) as ex:
            errors.append(f"face.expression_profile: {ex}")
    for key, (lo, hi) in BOUNDS.items():
        v = _get(spec, key)
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            errors.append(f"{key} must be a number, not {v!r}")
        elif not lo <= float(v) <= hi:
            errors.append(f"{key}={v} is outside [{lo}, {hi}]")
    for key, allowed in CHOICES.items():
        v = _get(spec, key)
        if v not in allowed:
            errors.append(f"{key}={v!r} is not one of {list(allowed)}")
    if spec.face.surface_model == "calibrated_v2":
        from .family import face_construction
        if spec.head.species != "human" or face_construction(spec) != "smooth":
            errors.append("face.surface_model: calibrated_v2 requires smooth human construction")
    for key in COLORS:
        v = _get(spec, key)
        if not isinstance(v, str) or not _HEX.match(v):
            errors.append(f"{key}={v!r} is not a #rrggbb colour")
    for acc in spec.outfit.accessories:
        if acc not in ACCESSORIES:
            errors.append(f"outfit.accessories: {acc!r} is not one of {list(ACCESSORIES)}")
    if len(set(spec.outfit.accessories)) != len(spec.outfit.accessories):
        errors.append("outfit.accessories repeats an item")
    if len(set(spec.outfit.accessories) & set(EYEWEAR)) > 1:
        errors.append("outfit.accessories: choose only one eyewear style (use wardrobe for alternates)")
    for item in spec.outfit.wardrobe:
        slot, _, kind = item.partition(":")
        if slot not in SLOTS or kind not in SLOTS[slot]:
            errors.append(f"outfit.wardrobe: {item!r} is not slot:kind with a slot of {sorted(SLOTS)}")
    for key in ("outfit.tucked", "outfit.outer_open"):
        if not isinstance(_get(spec, key), bool):
            errors.append(f"{key} must be true or false")
    for key in OPTIONAL_COLORS:
        v = _get(spec, key)
        if v != "" and (not isinstance(v, str) or not _HEX.match(v)):
            errors.append(f"{key}={v!r} is not a #rrggbb colour or empty")
    n = spec.hair.ornaments
    if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= 6:
        errors.append(f"hair.ornaments={n!r} is not a whole number in [0, 6]")
    if spec.outfit.shirt_collar_color and (spec.outfit.top != "sweater" or spec.outfit.neckline != "collar"):
        errors.append("outfit.shirt_collar_color: requires a collared sweater")
    if spec.outfit.bottom_drape == "hanging" and spec.outfit.bottom not in ("skirt", "long_skirt"):
        errors.append("outfit.bottom_drape: hanging requires a skirt")
    if spec.outfit.bottom_cut == "soft_flared" and spec.outfit.bottom_drape != "hanging":
        errors.append("outfit.bottom_cut: soft_flared requires a hanging skirt")
    if spec.outfit.outer_drape in ("hanging", "open_hanging"):
        from .drape import hanging_enabled

        if not hanging_enabled(spec.outfit):
            errors.append("outfit.outer_drape: hanging requires a closed knee/ankle coat or robe without vents; open_hanging requires an open long coat without vents")
    # Geta raise the whole figure, so the rig's bones differ from a figure in
    # shoes: geta and other footwear cannot be swapped in one rig.
    shoes = {spec.outfit.shoes} | {i.partition(":")[2] for i in spec.outfit.wardrobe if i.startswith("footwear:")}
    for what, name in (("head.portrait", spec.head.portrait), ("outfit.shoes", "hooves" if "hooves" in shoes else ""), ("face.makeup", "mime" if spec.face.makeup == "mime" else "")):
        if name and spec.family != "toon":
            errors.append(f"{what}={name}: only the toon family draws it")
    if "geta" in shoes and len(shoes) > 1:
        errors.append("outfit.wardrobe: geta and other footwear cannot be alternates of each other (geta raise the figure)")
    return errors


def check(spec: CharacterSpec) -> CharacterSpec:
    errors = validate(spec)
    if errors:
        raise ValueError("invalid character spec:\n  " + "\n  ".join(errors))
    return spec


# ---- bases ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Base:
    """A body type in one sex: the range of each body number, and style odds."""

    key: str
    sex: str
    build: str
    ranges: Mapping[str, Tuple[float, float]]
    hair_odds: Mapping[str, float]
    facial_odds: Mapping[str, float]

    @property
    def display_name(self) -> str:
        return f"{self.build.title()} ({self.sex.title()})"


def _ranges(sex: str, build: str) -> Dict[str, Tuple[float, float]]:
    female = sex == "female"
    r: Dict[str, Tuple[float, float]] = {
        "height_cm": (152.0, 178.0) if female else (160.0, 194.0),
        "head": (0.148, 0.166),
        "legs": (0.95, 1.05),
        "arms": (0.96, 1.04),
        "neck": (0.9, 1.1) if female else (0.88, 1.06),
        "age": (0.0, 1.0),
        "bust": (0.55, 0.95) if female else (0.0, 0.0),
        "belly": (0.0, 0.12),
    }
    r.update({
        "slim": {"shoulders": (0.88, 0.97), "chest": (0.86, 0.95), "waist": (0.84, 0.93), "hips": (0.9, 0.98), "limbs": (0.84, 0.94)},
        "average": {"shoulders": (0.95, 1.04), "chest": (0.96, 1.04), "waist": (0.95, 1.05), "hips": (0.97, 1.05), "limbs": (0.95, 1.05),
                    "belly": (0.0, 0.25)},
        "broad": {"shoulders": (1.07, 1.18), "chest": (1.06, 1.16), "waist": (0.98, 1.08), "hips": (0.98, 1.06), "limbs": (1.08, 1.2),
                  "belly": (0.0, 0.2), "height_cm": (162.0, 180.0) if female else (172.0, 196.0)},
        "heavy": {"shoulders": (1.0, 1.1), "chest": (1.12, 1.26), "waist": (1.22, 1.48), "hips": (1.12, 1.3), "limbs": (1.14, 1.3),
                  "belly": (0.5, 1.0), "neck": (0.86, 0.98)},
    }[build])
    return r


_HAIR_FEMALE = {"bob": 3, "long": 4, "ponytail": 3, "bun": 3, "short": 1, "curly": 2, "afro": 1, "pixie": 2, "braid": 2, "side_part": 1}
_HAIR_MALE = {"short": 4, "side_part": 3, "buzz": 2, "bald": 1, "balding": 1, "curly": 2, "afro": 1, "long": 1, "ponytail": 1}
_FACIAL_MALE = {"none": 5, "stubble": 2, "mustache": 2, "goatee": 1, "full_beard": 2, "chops": 1}

BASES: Dict[str, Base] = {
    f"{build}_{sex}": Base(
        key=f"{build}_{sex}",
        sex=sex,
        build=build,
        ranges=_ranges(sex, build),
        hair_odds=_HAIR_FEMALE if sex == "female" else _HAIR_MALE,
        facial_odds={"none": 1} if sex == "female" else _FACIAL_MALE,
    )
    for build in BUILDS
    for sex in SEXES
}


# ---- generation ---------------------------------------------------------------------------


def _pick(rng: random.Random, odds: Mapping[str, float]) -> str:
    names = sorted(odds)
    total = sum(odds[n] for n in names)
    x = rng.random() * total
    for n in names:
        x -= odds[n]
        if x <= 0.0:
            return n
    return names[-1]


def _uniform(rng: random.Random, lo: float, hi: float, nd: int = 3) -> float:
    return round(lo + (hi - lo) * rng.random(), nd)


def _draw(base: Base, seed: int) -> CharacterSpec:
    """Every field of a character of ``base``, drawn from ``seed`` in a fixed
    order (an added field goes at the END, so old seeds keep their looks)."""
    rng = random.Random(f"{SCHEMA}:{base.key}:{seed}")
    female = base.sex == "female"
    body = Body(**{k: _uniform(rng, *base.ranges[k], nd=1 if k == "height_cm" else 3) for k in (
        "height_cm", "head", "shoulders", "chest", "waist", "hips", "belly", "bust", "legs", "arms", "neck", "limbs", "age")})
    face = Face(
        eye_shape=_pick(rng, {s: 1 for s in EYE_SHAPES}),
        eye_size=_uniform(rng, 0.85, 1.1),
        eye_spacing=_uniform(rng, 0.92, 1.08),
        brow=_pick(rng, {"straight": 3, "arched": 3 if female else 1, "angled": 2, "soft": 2, "heavy": 0.5 if female else 2}),
        brow_weight=_uniform(rng, 0.7, 1.05) if female else _uniform(rng, 0.95, 1.45),
        nose=_pick(rng, {n: 1 for n in NOSES}),
        nose_size=_uniform(rng, 0.85, 1.05) if female else _uniform(rng, 0.92, 1.22),
        mouth=_pick(rng, {"neutral": 4, "smile": 3, "frown": 1, "smirk": 1}),
        mouth_width=_uniform(rng, 0.88, 1.12),
        lips=_uniform(rng, 0.85, 1.3) if female else _uniform(rng, 0.6, 1.05),
        jaw=_pick(rng, {"round": 3, "pointed": 2 if female else 1, "square": 1 if female else 3, "long": 1, "wide": 1 if female else 2}),
        jaw_width=_uniform(rng, 0.88, 1.02) if female else _uniform(rng, 0.96, 1.14),
        chin=_uniform(rng, 0.7, 1.3),
        ears=_uniform(rng, 0.85, 1.15),
        ear_angle=_uniform(rng, 0.0, 0.8),
    )
    style = _pick(rng, base.hair_odds)
    facial = _pick(rng, base.facial_odds)
    hair = Hair(style=style, facial=facial, volume=_uniform(rng, 0.2, 0.9), length=_uniform(rng, 0.0, 1.0))
    old = body.age > 0.72
    hair_name = _pick(rng, {"black": 3, "dark_brown": 4, "brown": 4, "chestnut": 2, "auburn": 1, "ginger": 1, "dark_blonde": 2,
                            "blonde": 2, "platinum": 0.5, "grey": 0.3, "white": 0.2})
    aged_name = _pick(rng, {"grey": 3, "white": 2, hair_name: 1})
    if old:
        hair_name = aged_name
    palette = Palette(
        skin=SKIN_TONES[rng.randrange(len(SKIN_TONES))],
        hair=HAIR_COLORS[hair_name],
        eyes=EYE_COLORS[_pick(rng, {"brown": 4, "dark": 3, "hazel": 2, "green": 1, "blue": 2, "grey": 1})],
    )
    recede = rng.random()
    if old and style not in ("bald", "balding") and not female and recede < 0.35:
        hair.style = "balding"
    top = _pick(rng, {"tshirt": 2, "shirt": 4, "tunic": 2, "blouse": 3 if female else 0, "sweater": 2})
    outer = _pick(rng, {"none": 5, "vest": 2, "jacket": 2, "coat": 2, "robe": 0.4, "apron": 1.2, "cardigan": 1.2 if female else 0.5})
    bottom = _pick(rng, {"trousers": 4, "shorts": 0.6, "skirt": 2.5, "long_skirt": 2.5} if female else {"trousers": 8, "shorts": 1})
    cloth = list(CLOTH)
    colors = rng.sample(cloth, 4)
    outfit = Outfit(
        top=top,
        sleeves=_pick(rng, {"long": 4, "short": 2, "rolled": 2}),
        neckline=_pick(rng, {"crew": 3, "v": 2, "collar": 3 if top in ("shirt", "blouse") else 0.5, "scoop": 1.5 if female else 0.2}),
        top_color=colors[0],
        tucked=rng.random() < (0.7 if top in ("shirt", "blouse") else 0.25),
        outer=outer,
        outer_length=_pick(rng, {"hip": 3, "knee": 2, "ankle": 1}),
        outer_color=colors[1],
        outer_open=rng.random() < 0.7,
        bottom=bottom,
        bottom_color=colors[2],
        shoes=_pick(rng, {"shoes": 3, "boots": 2}),
        shoe_color=LEATHER[rng.randrange(len(LEATHER))],
        hat=_pick(rng, {"none": 9, "cap": 1, "flat_cap": 1.2, "brimmed": 1, "beanie": 0.8, "headscarf": 0.8 if female else 0.1,
                        "top_hat": 0.3, "bowler": 0.5}),
        hat_color=colors[3],
        accessories=sorted(a for a, p in (("glasses", 0.22), ("scarf", 0.12), ("belt", 0.35), ("necklace", 0.15 if female else 0.03),
                                          ("suspenders", 0.0 if female else 0.1)) if rng.random() < p),
        accent_color=cloth[rng.randrange(len(cloth))],
    )
    coat_pick = rng.random()
    muzzle = _uniform(rng, 0.85, 1.2)
    ears = _pick(rng, {"floppy": 1, "pointed": 1})
    # The species knobs, drawn after every older field (so an older seed keeps
    # them) and for every head (the species is an override, applied later).
    head = Head("human", muzzle, ears)
    head.stop = _uniform(rng, 0.35, 1.5)
    head.skull = _uniform(rng, 0.9, 1.15)
    head.flews = round(max(0.0, _uniform(rng, -0.4, 1.0)), 3)
    head.ear_length = _uniform(rng, 0.8, 1.3)
    folded = rng.random() < 0.6
    fold = _uniform(rng, 0.3, 1.0)
    head.ear_fold = fold if folded else 0.0
    head.ear_set = _uniform(rng, 0.1, 0.9)
    head.marking = _pick(rng, {"none": 3, "mask": 2, "blaze": 2, "saddle": 2})
    head.beak_curve = _uniform(rng, 0.3, 2.2)
    head.cere = _uniform(rng, 0.4, 1.6)
    head.sheen = _uniform(rng, 0.5, 1.7)
    ringed = rng.random() < 0.5
    ring = _uniform(rng, 0.35, 1.0)
    head.eye_ring = ring if ringed else 0.0
    head.ear_size = _uniform(rng, 0.85, 1.25)
    head.cheek_fluff = round(max(0.0, _uniform(rng, -0.3, 1.0)), 3)
    striped = rng.random() < 0.5
    strength = _uniform(rng, 0.4, 1.0)
    head.stripes = strength if striped else 0.0
    head.face_length = _uniform(rng, 0.8, 1.3)
    head.face_mark = _pick(rng, {"none": 3, "star": 2, "strip": 2, "blaze": 2, "snip": 1})
    head.crest = _pick(rng, {"tuft": 3, "swept": 2, "fan": 2, "none": 1})
    head.crest_size = _uniform(rng, 0.75, 1.4)
    head.whisker_pads = _uniform(rng, 0.5, 2.0)
    head.whiskers = _uniform(rng, 0.7, 1.4)
    head.snout_width = _uniform(rng, 0.85, 1.2)
    head.scute_rows = _pick(rng, {"two": 3, "four": 2, "none": 1})
    head.beak_depth = _uniform(rng, 0.7, 1.45)
    capped = rng.random() < 0.45
    cap = _uniform(rng, 0.6, 1.0)
    head.cap = cap if capped else 0.0
    patched = rng.random() < 0.4
    patch = _uniform(rng, 0.5, 1.0)
    head.face_patch = patch if patched else 0.0
    # The rabbit, bear, ram and owl knobs (2026-11-21), after all the above.
    lopped = rng.random() < 0.25
    lop = _uniform(rng, 0.75, 1.0)
    head.ear_lop = lop if lopped else 0.0
    polled = rng.random() < 0.15
    horns = _uniform(rng, 0.75, 1.3)
    head.horns = 0.0 if polled else horns
    head.horn_style = _pick(rng, {"curl": 3, "swept": 2})
    bearded = rng.random() < 0.35
    beard = _uniform(rng, 0.5, 1.2)
    head.beard = beard if bearded else 0.0
    tufted = rng.random() < 0.65
    tufts = _uniform(rng, 0.7, 1.4)
    head.ear_tufts = tufts if tufted else 0.0
    head.disc = _uniform(rng, 0.6, 1.3)
    if outfit.outer == "robe":
        outfit.outer_length = "ankle"
        outfit.outer_open = False
    if outfit.outer == "apron":
        outfit.outer_length = "knee" if outfit.outer_length == "hip" else outfit.outer_length
    # Added after every legacy draw. These shape controls are independent of
    # clothes, palette, family and species. Serialize even the neutral values:
    # loading an authored neutral face must not redraw its identity from seed.
    face.head_width = _uniform(rng, .92, 1.08)
    face.facial_length = _uniform(rng, .92, 1.08)
    face.forehead_slope = _uniform(rng, -.65, .65)
    face.cheekbones = _uniform(rng, -.65, .65)
    face.orbit_depth = _uniform(rng, .72, 1.28)
    face.chin_projection = _uniform(rng, -.65, .65)
    spec = CharacterSpec(name=f"{base.display_name} #{seed}", base=base.key, seed=int(seed), body=body, face=face, hair=hair,
                         palette=palette, outfit=outfit, head=head)
    spec._coat_pick = coat_pick  # type: ignore[attr-defined]
    return spec


def _merge(dst: Dict[str, Any], src: Mapping[str, Any]) -> Dict[str, Any]:
    for k, v in src.items():
        if isinstance(v, Mapping) and isinstance(dst.get(k), dict):
            _merge(dst[k], v)
        else:
            dst[k] = copy.deepcopy(v)
    return dst


def generate(base: Optional[str] = None, seed: int = 0, overrides: Optional[Mapping[str, Any]] = None) -> CharacterSpec:
    """A character of ``base`` (one of :data:`BASES`; drawn from the seed when
    ``None``) for ``seed``, with ``overrides`` (a partial spec mapping) applied
    on top. The same arguments always give the same spec. The family
    (``overrides["family"]``) does not change what the seed draws."""
    if base is None:
        base = sorted(BASES)[random.Random(f"{SCHEMA}:base:{seed}").randrange(len(BASES))]
    if base not in BASES:
        raise ValueError(f"unknown base {base!r}; one of {sorted(BASES)}")
    first = _draw(BASES[base], seed)
    drawn = first.to_dict()
    over: Dict[str, Any] = {}
    if overrides:
        over = dict(overrides)
        over.pop("schema", None)
        over.pop("base", None)
        over.pop("seed", None)
        _merge(drawn, over)
    species = drawn["head"]["species"]
    if species not in OLD_HEADS and "family" not in over:
        drawn["family"] = "toon"
    owned = SPECIES_KNOBS.get(species, ())
    for name, default in HEAD_KNOB_DEFAULTS.items():
        if name not in owned:
            drawn["head"][name] = default
    if species != "human" and "skin" not in over.get("palette", {}):
        # An animal's skin is its coat, drawn from the species' coats.
        from .species import COATS

        coats = COATS[species]
        drawn["palette"]["skin"] = coats[int(first._coat_pick * len(coats)) % len(coats)]  # type: ignore[attr-defined]
    return check(CharacterSpec.from_dict(drawn))


def complete(data: Mapping[str, Any]) -> CharacterSpec:
    """A spec from a mapping that may leave fields out: they are drawn from
    its ``base`` and ``seed``."""
    data = dict(data)
    return generate(data.get("base"), int(data.get("seed", 0)), data)


def crowd(count: int, seed: int = 0, bases: Optional[Sequence[str]] = None, species: Optional[str] = None,
          family: Optional[str] = None) -> List[CharacterSpec]:
    """``count`` characters, one per seed ``seed*1000 + i``, cycling through
    ``bases`` (every base by default) so a crowd has every body type; all of
    ``species`` when it is given, all in ``family`` when it is given."""
    keys = list(bases) if bases else sorted(BASES, key=lambda k: (BASES[k].build != "average", k))
    out = []
    for i in range(count):
        s = int(seed) * 1000 + i
        over: Dict[str, Any] = {}
        if species:
            over["head"] = {"species": species}
        if family:
            over["family"] = family
        spec = generate(keys[i % len(keys)], s, over or None)
        spec.name = f"Townsfolk {i + 1:02d}"
        out.append(spec)
    return out


def spec_vector(spec: CharacterSpec) -> List[float]:
    """Every field as a number in [0, 1] (choices as one-hot), for measuring
    how far apart two characters are."""
    vec: List[float] = []
    for key, (lo, hi) in sorted(BOUNDS.items()):
        vec.append((float(_get(spec, key)) - lo) / (hi - lo))
    for key, allowed in sorted(CHOICES.items()):
        v = _get(spec, key)
        vec.extend(1.0 if v == a else 0.0 for a in allowed)
    for key in COLORS:
        h = _get(spec, key)
        vec.extend(int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    vec.extend(1.0 if a in spec.outfit.accessories else 0.0 for a in ACCESSORIES)
    vec.append(1.0 if spec.sex == "female" else 0.0)
    return vec


def spec_distance(a: CharacterSpec, b: CharacterSpec) -> float:
    va, vb = spec_vector(a), spec_vector(b)
    return sum((x - y) ** 2 for x, y in zip(va, vb)) ** 0.5


__all__ = [
    "BASES", "BOUNDS", "Base", "CRESTS", "FACE_MARKS", "SCUTE_ROWS", "Body", "CHOICES", "CharacterSpec", "Face", "HEAD_KNOB_DEFAULTS", "Hair", "Outfit", "Palette", "SCHEMA",
    "SPECIES_KNOBS", "TOP_FITS", "check", "complete", "crowd", "generate", "spec_distance", "spec_vector", "validate",
]
