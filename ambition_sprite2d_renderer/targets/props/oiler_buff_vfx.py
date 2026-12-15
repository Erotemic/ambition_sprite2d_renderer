"""Detached presentation VFX for Oiler at max power (`npc_oiler_buff`).

At running speed Oiler is a caster and his effects are chalk geometry
(`oiler_vfx`). At max power he is a close-range brawler, and his effects are
the boiler's: brass pistons, gauges in the red, steam under pressure, and
the floor he breaks. Both sheets draw with the same workshop parts
(`_oiler_fx_parts`), so the two forms read as one man.

The rows are named by the moves of `movesets/oiler_buff.ron`. The frame is a
128 px square that is NOT cropped: the game draws the logical frame as a
square of 56 * scale world px centred on the event's `at`
(`draw_effect_clip`), so the centre of the frame is the event point. Each
drawer's notes give the scale it was sized for. A row is drawn for a fighter
that faces right; the game mirrors it for one that faces left.

The frames draw their own start and end (`InItsFrames`): every row that is
not a loop ends on a clear frame.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

from ...authoring.fx_motion import Billow, Effect, sparks
from ...authoring.sheet_build import build_sheet, write_canonical
from ...yaml_io import safe_dump
from . import _oiler_fx_parts as fx
from . import _oiler_combat_finish as finish
from ._oiler_fx_parts import lerp

Point = Tuple[float, float]

TARGET_NAME = "oiler_buff_vfx"
# An effect sheet (`SheetRecord::fx`): its sounds are `vfx.oiler_buff.<row>`;
# it is decoded when a character whose moveset names one of its rows is
# realized; its frames draw their own start and end, so the game draws each
# at full strength.
FX = {"cue_family": "oiler_buff", "residency": "OwnedByCharacter", "fade": "InItsFrames"}
AUTHORING_FILE = f"{TARGET_NAME}_authoring.yaml"
SHEET_FILES = [
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
    AUTHORING_FILE,
]

FRAME_SIZE = (128, 128)
CENTER = (64.0, 64.0)

ROWS: List[Tuple[str, int, int]] = [
    ("piston_knuckle_burst", 7, 34),
    ("piston_drive", 9, 36),
    ("pressure_gauge_charge", 10, 60),
    ("armor_hiss", 8, 40),
    ("clamp_bite", 8, 40),
    ("floor_slam_crack", 9, 45),
    ("steam_jet_trail", 9, 40),
    ("boiler_burst_column", 10, 40),
    ("blowoff_valve", 8, 36),
    ("anvil_meteor_spark", 7, 36),
    ("vent_down", 12, 45),
    ("redline_flex", 12, 60),
    # The diagram of the motion (the second max-power pass).
    ("half_turn_arc", 8, 38),
    ("torque_arc", 7, 36),
    ("torque_arc_low", 7, 36),
    ("rivet_flash", 6, 34),
    ("log_spiral", 10, 35),
    ("polyhedron_burst", 10, 35),
    ("standing_wave", 10, 40),
    ("unit_circle", 12, 38),
    ("protractor_arc", 8, 38),
    ("heel_impulse", 6, 34),
    ("convergence", 9, 34),
    ("cycloid_trail", 8, 38),
    ("impulse_series", 15, 40),
    ("impulse_release", 6, 34),
    ("euler_steps", 12, 38),
    ("rising_vector", 10, 35),
]

LOOPS = {"pressure_gauge_charge"}

ACTOR_METADATA = {
    "actor": {"character_id": f"fx_{TARGET_NAME}", "display_name": "Oiler Max Power Detached VFX"},
    "body": {
        "body_plan": "Effect",
        "body_kind": "Overlay",
        "mass_class": "Light",
        "locomotion_hint": "Stationary",
        "traits": ["fx", "overlay", "presentation", "oiler", "mechanic", "brawler"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": CENTER[0], "y": CENTER[1]}}},
    "tags": ["fx", "overlay", "presentation", "oiler", "mechanic", "brawler"],
}


def _spec(intent: str, moves: str, *, relationship: str = "impact", orientation: str = "positive_x_is_forward",
          loop: bool = False, size: int = 112) -> dict:
    return {
        "family": "oiler_max_power",
        "intent": intent,
        "used_by": moves,
        "placement": "event_at",
        "orientation": orientation,
        "mirror_x": True,
        "loop": loop,
        "effect_relationship": relationship,
        "nominal_span_px": size,
        "sfx_cue_hint": f"vfx.oiler_buff.<row>{'.loop' if loop else ''}",
    }


EFFECT_SPECS: Dict[str, dict] = {
    "piston_knuckle_burst": _spec(
        "A short punch lands: speed lines into a brass flash, four knuckle rivets, a nut-shaped shock ring and steam spurts out of the contact.",
        "jabs, forward tilt, pummel", size=80),
    "piston_drive": _spec(
        "A piston stroke: steam blows back out of a brass cylinder while a thick brass rod drives forward through shock rings; the cylinder end lets go first.",
        "jab 3, forward smash, Pressure Punch", size=124),
    "pressure_gauge_charge": _spec(
        "A held charge: a pressure gauge trembles near the red, brass charge ticks orbit it and steam leaks from the bezel. A seamless loop.",
        "charges (Pressure Punch), taunt", relationship="sustain", loop=True, size=96),
    "armor_hiss": _spec(
        "Armor takes a hit: a riveted brass plate flashes and steam hisses out of its seams.",
        "armor absorbs a hit (no event hook yet)", relationship="reaction", orientation="radial", size=96),
    "clamp_bite": _spec(
        "The hydraulic clamp: two toothed brass jaws snap shut from a steel ram with a spark and a hiss.",
        "Hydraulic Clamp (the squeeze)", size=110),
    "floor_slam_crack": _spec(
        "A body or fists hit the floor: a flat flash, cracks into the floor's face, a shock arc along it, dust rolling out both ways and thrown chips.",
        "down smash, back and down throws, the clamp's slam, down air", orientation="surface_normal", size=124),
    "steam_jet_trail": _spec(
        "A drive jet: steam blasts back from a nozzle at the front of the frame and rolls out behind him.",
        "Steam Shoulder, Boiler Ram", relationship="active", size=124),
    "boiler_burst_column": _spec(
        "A boiler lets go under him: a hot column of steam bursts up from a flat ring on the floor and throws shrapnel.",
        "up special, up smash", orientation="gravity_up", size=124),
    "blowoff_valve": _spec(
        "A safety valve pops: a flat brass ring lifts, a cone of steam streaks shoots up and two vapour rings climb.",
        "up smash, up air", orientation="gravity_up", size=110),
    "anvil_meteor_spark": _spec(
        "The stomp's sweet spot: streaks come down onto an anvil-shaped flash that throws forge sparks down.",
        "down air sweet spot (no event yet)", orientation="gravity_down", size=104),
    "vent_down": _spec(
        "Ease Off: two valve wheels turn shut while steam vents from his shoulders and settles down and out.",
        "Ease Off (down special)", relationship="release", orientation="radial", size=124),
    "redline_flex": _spec(
        "Redline: a gauge over his head swings into the red and trembles there while steam bursts from both sides.",
        "taunt", relationship="active", orientation="radial", size=110),
    "half_turn_arc": _spec(
        "Half Turn: a semicircle drawn about the shoulder from +1 in front over the top to -1 behind, a dot at each end and a blue diameter between them.",
        "up tilt", relationship="active", size=124),
    "torque_arc": _spec(
        "Moment Arm: a pivot at the shoulder, the radius swings from high to level and its tip draws an arc ticked every 10 degrees with an arrowhead.",
        "forward tilt", relationship="active", size=120),
    "torque_arc_low": _spec(
        "Moment Arm (side kick): a pivot at the hip, the leg's radius swings up from forward-down to level and its tip draws a ticked arc with an arrowhead.",
        "forward tilt (side kick)", relationship="active", size=110),
    "rivet_flash": _spec(
        "Rivet Hammer lands: a small rivet head with a ring, four ticks and a short four-point glint.",
        "jab 3", orientation="radial", size=72),
    "log_spiral": _spec(
        "Angular Momentum: a logarithmic spiral winds 1.5 turns into the fist, a sharp radial burst at the fist, then the spiral runs into it.",
        "forward smash", size=124),
    "polyhedron_burst": _spec(
        "Euler's Polyhedron: a turning wireframe icosahedron (brass front edges, blue back edges) glints, then bursts along its edges.",
        "up smash", orientation="radial", size=110),
    "standing_wave": _spec(
        "Standing Wave: on the floor line, one damped hump stands between the fists and damped crests run out both ways, with grit at the fists.",
        "down smash", orientation="surface_normal", size=124),
    "unit_circle": _spec(
        "Flywheel: one turn of a circle about the hips, traced clockwise from the top by a turning radius vector, with quarter ticks; it fades from its tail.",
        "neutral air", relationship="active", orientation="radial", size=124),
    "protractor_arc": _spec(
        "Trip Hammer: an arc from behind and above, over the front to below, with a protractor scale of ticks; its bright head follows the swing.",
        "forward air", relationship="active", size=124),
    "heel_impulse": _spec(
        "Back Piston: a short impulse arrow back from the heel with a small shock ring at its tip.",
        "back air", orientation="negative_x_is_forward", size=84),
    "convergence": _spec(
        "Convergence Clap: nested arcs close in from both sides, each smaller by a constant ratio, to a flash and a ring at the limit point.",
        "up air", orientation="radial", size=110),
    "cycloid_trail": _spec(
        "Brachistochrone: half an arch of a cycloid from upper back to the soles, its rolling circle in blue, a dot at each equal time step.",
        "down air", relationship="active", orientation="gravity_down", size=124),
    "impulse_series": _spec(
        "Pressure Punch charge: arrows of L, L/2, L/4, L/8, L/16 stack head to tail and close on a blue limit tick at 2L; the stack lights up.",
        "Pressure Punch (charge)", relationship="startup", size=124),
    "impulse_release": _spec(
        "Pressure Punch release: one long arrow (the sum, 2L) fires forward from the fist with a piston ring at its tip.",
        "Pressure Punch (release)", relationship="release", size=124),
    "euler_steps": _spec(
        "Euler Step: three straight steps, each turned further down, with a node dot and a blue tangent tick at each node; the oldest goes first.",
        "air side special", relationship="active", size=124),
    "rising_vector": _spec(
        "Boiler Uppercut: a vertical impulse arrow grows up out of a puff of steam, with cross ticks along it.",
        "up special", relationship="active", orientation="gravity_up", size=124),
}


# --- drawers -------------------------------------------------------------------


def _rect(x0: float, y0: float, x1: float, y1: float) -> list[Point]:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _piston_knuckle_burst(c: Effect, p: float) -> None:
    # Pummel at (30, -18) * 0.5; jabs at their fist. Small, so it is bold.
    o = (72.0, 64.0)
    flash = 1.0 - fx.between(0.0, 0.4, p)
    gone = 1.0 - fx.between(0.6, 1.0, p)
    fx.speed_lines(c, (52.0, 60.0, 68.0, 76.0), 6.0, o[0] - 10.0, fx.CREAM, 0.9 * (1.0 - fx.between(0.0, 0.35, p)), width=2.0)
    c.glow(o, 30.0, fx.BRASS_HI, 0.6 * flash)
    up = fx.ease_out(fx.between(0.0, 0.5, p))
    fx.steam(c, fx.jet_billows((o[0] - 4, o[1] - 6), (o[0] - 10, o[1] - 40), up, 0.7 * fx.between(0.3, 1.0, p), r0=4.0, r1=10.0, count=6)
             + fx.jet_billows((o[0] - 4, o[1] + 6), (o[0] - 10, o[1] + 38), up, 0.7 * fx.between(0.3, 1.0, p), r0=4.0, r1=9.0, count=6),
             phase=p * 4, opacity=0.9 * gone)
    r = lerp(10.0, 36.0, fx.ease_out(p))
    fx.hex_ring(c, o, r + 1.6, 1.2, fx.INK, 0.5 * (1.0 - fx.between(0.2, 0.85, p)), angle=math.pi / 6)
    fx.hex_ring(c, o, r, 3.6 * (1.0 - p) + 0.8, fx.BRASS_HI, 1.0 - fx.between(0.2, 0.85, p), angle=math.pi / 6)
    for k, (ang, length) in enumerate(((0.0, 30.0), (-0.55, 22.0), (0.55, 22.0), (-1.2, 16.0), (1.2, 16.0), (-2.2, 12.0), (2.2, 12.0))):
        L = length * (1.0 + 0.35 * p)
        root = fx.polar(o, ang, 4.0 + 10.0 * p)
        c.ribbon([root, fx.polar(o, ang, L * 0.55), fx.polar(o, ang, L)], [3.0, 2.0, 0.1], fx.BRASS, flash, core=fx.WHITE, core_ratio=0.45)
    if p < 0.4:
        fx.rivets(c, [(o[0] - 8.0, o[1] - 10.5 + 7.0 * i) for i in range(4)], 2.6, flash)
    sparks(c, o, p, seed=7, count=8, speed=90.0, angle=0.0, spread=2.4, gravity=30.0,
           colors=(fx.BRASS_HI, fx.CREAM, fx.BRASS), length=10.0)


def _piston_drive(c: Effect, p: float) -> None:
    # Forward smash at (-14, -12) * 0.8, Pressure Punch at (40, -12) * 0.8,
    # jab 3 at (18, -10) * 0.6: a full-width stroke from a cylinder at x 26.
    y = 64.0
    head = fx.ease_out(fx.between(0.0, 0.28, p))
    xh = lerp(34.0, 122.0, head)
    tail = fx.between(0.25, 0.9, p)
    xt = lerp(30.0, 118.0, tail)
    gone = 1.0 - fx.between(0.55, 0.95, p)
    back = fx.ease_out(fx.between(0.0, 0.45, p))
    fx.steam(c, fx.jet_billows((24.0, y), (14.0, y - 8.0), back, 0.8 * fx.between(0.4, 1.0, p), r0=5.0, r1=11.0, count=8, wobble=3.0, phase=p * 5),
             phase=p * 4, opacity=0.95 * gone)
    cyl = 1.0 - fx.between(0.4, 0.8, p)
    fx.rimmed(c, _rect(18.0, y - 13.0, 30.0, y + 13.0), fx.BRASS, cyl, grow=1.2)
    c.poly(_rect(18.0, y - 13.0, 30.0, y - 8.0), fx.BRASS_HI, cyl)
    fx.rivets(c, [(24.0, y - 9.0), (24.0, y + 9.0)], 1.6, cyl)
    if xh > xt:
        n = 12
        pts = [(lerp(xt, xh, i / n), y) for i in range(n + 1)]
        widths = [lerp(2.0, 8.5, (i / n) ** 0.6) * (1.0 - 0.5 * tail) for i in range(n + 1)]
        c.ribbon(pts, [w + 1.3 for w in widths], fx.INK, gone)
        c.ribbon(pts, widths, fx.BRASS, gone, core=fx.CREAM, core_ratio=0.45)
        for x in (58.0, 92.0):
            if xt < x < xh - 6.0:
                a = gone * (1.0 - fx.between(0.15, 0.55, p))
                fx.hex_ring(c, (x, y), 9.0 + 14.0 * p, 1.5, fx.BRASS_HI, a, aspect=1.6)
        fx.speed_lines(c, (y - 18.0, y + 18.0), xt, xh - 6.0, fx.CREAM, 0.8 * (1.0 - tail))
    lead = 1.0 - fx.between(0.2, 0.5, p)
    if lead > 0.0:
        c.glow((xh - 4.0, y), 18.0, fx.CREAM, 0.6 * lead)
        c.poly([(xh - 14.0, y - 13.0), (xh, y), (xh - 14.0, y + 13.0), (xh - 9.0, y)], fx.CREAM, 0.9 * lead)


def _pressure_gauge_charge(c: Effect, p: float) -> None:
    # Pressure Punch's charge at (-16, -10) * 0.7. A loop: `p` wraps.
    o, r = (64.0, 68.0), 34.0
    ph = math.tau * p
    pulse = 0.5 + 0.5 * math.sin(ph)
    for k in range(2):
        u = (p + 0.5 * k) % 1.0
        x = o[0] + (-9.0 if k == 0 else 10.0) - 6.0 * u
        fx.steam(c, [Billow((x, o[1] - r - 2.0 - 24.0 * u), 3.5 + 8.0 * u, 3.0 + 7.0 * u, math.sin(math.pi * u))],
                 phase=ph, opacity=0.85)
    needle = 0.86 + 0.06 * math.sin(2 * ph) + 0.025 * math.sin(5 * ph)
    fx.gauge(c, o, r, needle, 1.0, glow=0.4 + 0.5 * pulse)
    for k in range(3):
        c.arc(o, r + 9.0, ph + k * math.tau / 3, 1.1, 2.8, fx.BRASS_HI, 0.9, core=fx.CREAM)


def _armor_hiss(c: Effect, p: float) -> None:
    # Not wired yet: armor that absorbs a hit has no effect hook.
    o = CENTER
    flash = 1.0 - fx.between(0.0, 0.45, p)
    gone = 1.0 - fx.between(0.7, 1.0, p)
    plate = [fx.polar(o, math.pi / 6 + k * math.tau / 6, 30.0, 0.92) for k in range(6)]
    fx.rimmed(c, plate, fx.BRASS, 0.5 * flash, grow=1.5)
    fx.hex_ring(c, o, 25.0, 2.4, fx.CREAM, flash, angle=math.pi / 6, aspect=0.92)
    fx.rivets(c, [fx.polar(o, math.pi / 6 + k * math.tau / 6, 24.0, 0.92) for k in range(6)], 2.0, flash)
    head = fx.ease_out(fx.between(0.0, 0.4, p))
    tail = fx.between(0.4, 1.0, p)
    jets = []
    for ang in (-0.5, 0.5, math.pi - 0.5, math.pi + 0.5):
        start = fx.polar(o, ang, 26.0, 0.92)
        jets += fx.jet_billows(start, fx.polar(o, ang, 58.0, 0.92), head, 0.8 * tail, r0=3.0, r1=9.0, count=6, phase=ang)
        if p < 0.4:
            c.ribbon([start, fx.polar(o, ang, 26.0 + 30.0 * head, 0.92)], [1.2, 0.1], fx.WHITE, 0.9 * (1.0 - fx.between(0.15, 0.4, p)))
    fx.steam(c, jets, phase=p * 5, opacity=0.9 * gone)


def _jaw(top: bool, gap: float) -> list[Point]:
    s = -1.0 if top else 1.0
    y0 = 64.0 + s * gap
    pts = [(34.0, y0 + s * 9.0), (92.0, y0 + s * 9.0), (102.0, y0 + s * 4.0), (102.0, y0 - s * 3.0), (96.0, y0 - s * 3.0)]
    for k in range(5):
        x = 92.0 - k * 11.0
        pts += [(x, y0), (x - 5.5, y0 - s * 3.5)]
    pts += [(36.0, y0), (34.0, y0)]
    return pts


def _clamp_bite(c: Effect, p: float) -> None:
    # The clamp's squeeze at (36, 0) * 0.6.
    close = fx.ease_out(fx.between(0.0, 0.22, p))
    gap = lerp(26.0, 6.0, close)
    gone = 1.0 - fx.between(0.6, 1.0, p)
    fx.steam(c, fx.jet_billows((16.0, 64.0), (8.0, 56.0), fx.ease_out(fx.between(0.15, 0.5, p)), 0.8 * fx.between(0.45, 1.0, p),
                               r0=3.0, r1=7.0, count=5), phase=p * 4, opacity=0.9 * gone)
    fx.rimmed(c, _rect(14.0, 56.0, 36.0, 72.0), fx.STEEL, gone, grow=1.2)
    c.poly(_rect(14.0, 56.0, 36.0, 60.0), (220, 226, 226), gone)
    for top in (True, False):
        jaw = _jaw(top, gap)
        fx.rimmed(c, jaw, fx.BRASS, gone, grow=1.2)
        s = -1.0 if top else 1.0
        c.line([(38.0, 64.0 + s * (gap + 7.0)), (90.0, 64.0 + s * (gap + 7.0))], fx.BRASS_HI, 1.4, gone)
        c.line([(36.0, 64.0 + s * 4.0), (38.0, 64.0 + s * (gap + 5.0))], fx.INK, 2.4, gone)
    bite = fx.between(0.12, 0.25, p) * (1.0 - fx.between(0.3, 0.6, p))
    if bite > 0.0:
        c.glow((78.0, 64.0), 22.0, fx.CREAM, 0.6 * bite)
        c.glint((96.0, 64.0), 12.0, fx.CREAM, bite, angle=0.3)
    if p > 0.15:
        sparks(c, (90.0, 64.0), (p - 0.15) / 0.85, seed=13, count=8, speed=80.0, angle=0.0, spread=2.6, gravity=40.0,
               colors=(fx.BRASS_HI, fx.CREAM, fx.BRASS), length=9.0)


_CRACKS = (
    ((0, 0), (9, 2), (16, 1), (24, 4), (33, 5), (40, 8)),
    ((0, 0), (-8, 3), (-15, 2), (-22, 6), (-30, 7), (-38, 10)),
    ((12, 1), (17, 6), (20, 11)),
    ((-14, 2), (-17, 8), (-16, 13)),
    ((24, 4), (30, 2), (36, 3)),
)


def _floor_slam_crack(c: Effect, p: float) -> None:
    # Throws and the clamp's slam at y +40 * 1; down smash at (0, 40) * 0.9.
    # The floor is the frame's y 74.
    floor = 74.0
    o = (64.0, floor)
    flash = 1.0 - fx.between(0.0, 0.35, p)
    gone = 1.0 - fx.between(0.65, 1.0, p)
    c.glow((64.0, floor - 4.0), 34.0, fx.CREAM, 0.6 * flash, aspect=0.45)
    grow = fx.ease_out(fx.between(0.0, 0.3, p))
    for crack in _CRACKS:
        pts = [(64.0 + x * (0.4 + 0.6 * grow), floor + 1.0 + y * 0.8 * grow) for x, y in crack]
        c.line(pts, fx.INK, 1.8, gone)
        c.line(pts[:3], fx.RED_HOT, 0.8, gone * (1.0 - fx.between(0.0, 0.25, p)))
    c.arc(o, lerp(8.0, 58.0, fx.ease_out(p)), math.pi + 0.1, math.pi - 0.2, 3.0 * (1.0 - p) + 0.8, (214, 220, 222),
          1.0 - fx.between(0.2, 0.7, p), aspect=0.3, core=fx.WHITE)
    roll = fx.ease_out(p)
    billows = []
    for side in (-1.0, 1.0):
        for k, part in enumerate(fx.particles(43 + int(side > 0), 6)):
            d = (4.0 + 46.0 * roll) * (0.35 + 0.65 * part.tone)
            r = (4.0 + 7.0 * roll) * part.size * (1.0 - 0.3 * part.tone)
            billows.append(Billow((64.0 + side * d, floor - r * 0.6 - 3.0 * roll * part.speed), r, r * 0.8, 0.9))
    fx.steam(c, billows, phase=p * 4, opacity=0.95 * gone, palette=fx.DUST, detail=1.2, ground=floor + 1.0)
    fx.shrapnel(c, (64.0, floor - 3.0), p, seed=41, count=10, speed=130.0, angle=-math.pi / 2, spread=2.4, gravity=170.0,
                size=3.0, alpha=gone, colors=(fx.STEEL, (128, 116, 104), fx.BRASS))


def _steam_jet_trail(c: Effect, p: float) -> None:
    # Boiler Ram at (-10, 10) * 0.8 and Steam Shoulder at (-24, 0) * 0.8:
    # the nozzle is at the frame's front edge (his back) and the jet goes back.
    nozzle = (112.0, 64.0)
    head = fx.ease_out(fx.between(0.0, 0.3, p))
    tail = fx.between(0.3, 1.0, p)
    gone = 1.0 - fx.between(0.75, 1.0, p)
    fx.steam(c, fx.jet_billows(nozzle, (18.0, 56.0), 0.1 + 0.9 * head, 0.9 * tail, r0=5.0, r1=14.0, count=11, wobble=4.0, phase=p * 5),
             phase=p * 4, opacity=0.96 * gone)
    streak = 1.0 - fx.between(0.2, 0.5, p)
    for dy, length in ((-3.0, 0.9), (2.0, 0.7), (5.0, 0.55)):
        end = (lerp(nozzle[0], 16.0, head * length), nozzle[1] + dy - 6.0 * head * length)
        c.ribbon([(nozzle[0] - 2.0, nozzle[1] + dy * 0.3), ((nozzle[0] + end[0]) / 2, (nozzle[1] + end[1]) / 2 + dy * 0.4), end],
                 [1.8, 1.2, 0.1], fx.WHITE, 0.9 * streak)
    valve = 1.0 - fx.between(0.2, 0.5, p)
    c.glow(nozzle, 14.0, fx.CREAM, 0.5 * valve)
    c.arc((nozzle[0] + 2.0, nozzle[1]), 8.0, 0.0, math.tau, 2.4, fx.BRASS_HI, valve, aspect=1.0, core=None)


def _boiler_burst_column(c: Effect, p: float) -> None:
    # Boiler Uppercut at (0, 40) * 1: the burst is under his feet and the
    # column reaches his waist at the frame's top.
    base, top = (64.0, 120.0), (64.0, 30.0)
    head = fx.ease_out(fx.between(0.0, 0.3, p))
    tail = fx.between(0.35, 1.0, p)
    gone = 1.0 - fx.between(0.7, 1.0, p)
    c.arc((64.0, 118.0), lerp(10.0, 58.0, fx.ease_out(p)), math.pi + 0.1, math.pi - 0.2, 4.0 * (1.0 - p) + 1.0, fx.BRASS_HI,
          1.0 - fx.between(0.2, 0.7, p), aspect=0.3, core=fx.CREAM)
    billows = fx.jet_billows(base, top, 0.06 + 0.94 * head, 0.8 * tail, r0=12.0, r1=20.0, count=12, wobble=4.0, phase=p * 5)
    spread = fx.ease_out(p)
    billows += [Billow((64.0 + s * (10.0 + 30.0 * spread), 116.0 - 4.0 * spread), 10.0 + 6.0 * p, 7.0 + 4.0 * p, 0.9) for s in (-1.0, 1.0)]
    fx.steam(c, billows, phase=p * 4, opacity=0.97 * gone, ground=124.0)
    hot = 1.0 - fx.between(0.2, 0.6, p)
    if hot > 0.0:
        y1 = lerp(base[1], top[1], 0.06 + 0.9 * head)
        y0 = lerp(base[1], top[1], 0.8 * tail)
        c.glow((64.0, (y0 + y1) / 2), (y0 - y1) * 0.6 + 4.0, fx.CREAM, 0.45 * hot, aspect=2.2)
        c.ribbon([(64.0, y0), (63.0, (y0 + y1) / 2), (64.0, y1)], [6.0, 5.0, 2.0], fx.CREAM, 0.8 * hot, core=fx.WHITE, core_ratio=0.5)
    fx.shrapnel(c, (64.0, 112.0), p, seed=51, count=9, speed=150.0, angle=-math.pi / 2, spread=1.2, gravity=120.0, size=2.6, alpha=gone)


def _blowoff_valve(c: Effect, p: float) -> None:
    # Up smash at (0, -60) * 0.9 and up air at (4, -50) * 0.5.
    base = (64.0, 102.0)
    head = fx.ease_out(fx.between(0.0, 0.3, p))
    tail = fx.between(0.3, 1.0, p)
    gone = 1.0 - fx.between(0.72, 1.0, p)
    seat = 1.0 - fx.between(0.2, 0.45, p)
    fx.rimmed(c, [fx.polar(base, math.tau * k / 16, 11.0, 0.3) for k in range(16)], fx.BRASS, seat, grow=1.2)
    c.glow(base, 18.0, fx.CREAM, 0.6 * seat)
    c.arc((base[0], base[1] - 22.0 * head), lerp(9.0, 30.0, head), 0.0, math.tau, 3.0, fx.BRASS_HI,
          1.0 - fx.between(0.15, 0.6, p), aspect=0.3)
    billows = fx.jet_billows(base, (64.0, 10.0), head, 0.85 * tail, r0=6.0, r1=20.0, count=10, wobble=3.0, phase=p * 6)
    if head > 0.7:
        billows += [Billow((64.0 + s * 14.0, lerp(base[1], 10.0, head) + 8.0), 12.0, 9.0, 0.9) for s in (-1.0, 1.0)]
    fx.steam(c, billows, phase=p * 4, opacity=0.96 * gone)
    streak = 1.0 - fx.between(0.2, 0.55, p)
    for k in range(7):
        ang = -math.pi / 2 + (k - 3) * 0.14
        length = lerp(10.0, 88.0, head) * (0.8 + 0.2 * (k % 2))
        c.ribbon([fx.polar(base, ang, length * 0.35), fx.polar(base, ang, length * 0.7), fx.polar(base, ang, length)],
                 [0.1, 0.7, 1.2], fx.WHITE, 0.7 * streak)
    for k, delay in enumerate((0.05, 0.2)):
        rise = fx.ease_out(fx.between(delay, delay + 0.55, p))
        if rise > 0.0:
            c.arc((64.0, base[1] - 20.0 - 66.0 * rise), 10.0 + 10.0 * rise, 0.0, math.tau, 2.6, (236, 240, 238),
                  0.9 * (1.0 - fx.between(delay + 0.35, delay + 0.7, p)), aspect=0.3)


def _anvil_meteor_spark(c: Effect, p: float) -> None:
    # Not wired yet: the down air's sweet spot has no event.
    o = (64.0, 56.0)
    flash = 1.0 - fx.between(0.0, 0.4, p)
    down = 1.0 - fx.between(0.0, 0.35, p)
    for x, y0 in ((50.0, 14.0), (57.0, 6.0), (64.0, 2.0), (71.0, 8.0), (78.0, 16.0)):
        c.ribbon([(x, y0), (x, (y0 + o[1]) / 2), (x, o[1] - 10.0)], [0.1, 1.4, 2.4], fx.CREAM, 0.9 * down)
    anvil = [(30.0, 47.0), (44.0, 44.0), (90.0, 44.0), (90.0, 52.0), (76.0, 54.0), (74.0, 62.0), (82.0, 68.0),
             (46.0, 68.0), (54.0, 62.0), (52.0, 54.0), (42.0, 52.0)]
    if flash > 0.0:
        c.glow(o, 34.0, fx.RED_HOT, 0.45 * flash)
        fx.rimmed(c, fx.scaled(anvil, o, 1.0 + 0.25 * p), fx.BRASS_HI, flash, grow=1.4)
        c.poly(fx.scaled([(44.0, 44.0), (90.0, 44.0), (90.0, 47.0), (44.0, 47.0)], o, 1.0 + 0.25 * p), fx.WHITE, flash)
    c.arc((64.0, 62.0), lerp(10.0, 48.0, fx.ease_out(p)), 0.35, math.pi - 0.7, 4.0 * (1.0 - p) + 0.8, fx.RED_HOT,
          1.0 - fx.between(0.25, 0.85, p), aspect=0.5, core=fx.CREAM)
    sparks(c, (64.0, 66.0), p, seed=61, count=14, speed=120.0, angle=math.pi / 2, spread=1.8, gravity=40.0,
           colors=(fx.RED_HOT, fx.BRASS_HI, fx.CREAM), length=14.0)


def _vent_down(c: Effect, p: float) -> None:
    # Ease Off at (0, -20) * 1: the vents are at his shoulders.
    vents = ((40.0, 48.0, (16.0, 70.0)), (88.0, 48.0, (112.0, 70.0)))
    head = fx.ease_out(fx.between(0.0, 0.3, p))
    tail = fx.between(0.3, 1.0, p)
    gone = 1.0 - fx.between(0.65, 1.0, p)
    billows = []
    for x, y, end in vents:
        billows += fx.jet_billows((x, y), end, head, 0.7 * tail, r0=4.0, r1=10.0, count=7, phase=x)
    settle = fx.ease_out(p)
    for s in (-1.0, 1.0):
        for k in range(3):
            billows.append(Billow((64.0 + s * (14.0 + 12.0 * k) * (0.6 + 0.4 * settle), 60.0 + 34.0 * settle + 4.0 * k),
                                  7.0 + 6.0 * settle, 5.0 + 5.0 * settle, 0.8 * fx.between(0.1, 0.4, p)))
    fx.steam(c, billows, phase=p * 3, opacity=0.95 * gone)
    wheel = 1.0 - fx.between(0.5, 0.8, p)
    for x, y, _ in vents:
        fx.cog(c, (x, y), 7.0, -p * math.tau * 0.5 * (1 if x < 64 else -1), wheel, teeth=6)
    fx.shrapnel(c, (64.0, 48.0), p, seed=71, count=6, speed=40.0, angle=math.pi / 2, spread=2.5, gravity=50.0, size=1.8, alpha=gone)


def _redline_flex(c: Effect, p: float) -> None:
    # The taunt at (0, -50) * 0.8: the gauge is over his head.
    o, r = (64.0, 48.0), 26.0
    gone = 1.0 - fx.between(0.82, 1.0, p)
    swing = fx.between(0.0, 0.3, p)
    needle = 0.15 + 0.92 * (1.0 - (1.0 - swing) ** 3) + 0.035 * math.sin(p * 70.0) * fx.between(0.25, 0.35, p)
    red = fx.between(0.25, 0.35, p)
    burst = fx.between(0.25, 0.4, p)
    tail = fx.between(0.45, 1.0, p)
    billows = []
    for start, end in (((46.0, 84.0), (16.0, 72.0)), ((82.0, 84.0), (112.0, 72.0))):
        billows += fx.jet_billows(start, end, fx.ease_out(burst), 0.8 * tail, r0=4.0, r1=10.0, count=7, phase=start[0])
    fx.steam(c, billows, phase=p * 3, opacity=0.95 * gone)
    pulse = red * (0.6 + 0.4 * math.sin(p * 40.0))
    fx.gauge(c, o, r, needle, gone, glow=pulse)
    ring = fx.between(0.28, 0.65, p)
    if 0.0 < ring < 1.0:
        c.pressure_wave(o, r + 4.0 + 22.0 * ring, 3.0, fx.RED, (1.0 - ring) * gone)


# --- the diagram of the motion ---------------------------------------------------
#
# The strong moves draw the diagram of their own motion with construction
# lines (`fx.Diagram`): brass for the motion, steel blue for the marks on it.
# A drawer here works in body-local world units about its event point, so
# its first line states the scale it was drawn for; widths are world px and
# a brass line is at least 2.5 world px across with its edge.

LINE = 1.6
FINE = 1.2
BLUE = fx.BLUE_LINE
LIT = (fx.BRASS_LINE[0], fx.BRASS_HI, fx.WHITE)


def _taper(n: int, lo: float, hi: float = 1.0) -> list[float]:
    """Per-point weights from `lo` at the tail to `hi` at the head."""
    return [lerp(lo, hi, i / max(1, n - 1)) for i in range(n)]


def _half_turn_arc(c: Effect, p: float) -> None:
    # Up tilt at the shoulder (4, -26), scale 1.5: the semicircle from +1 (in
    # front) over the top to -1 (behind), drawn in the first 0.1 s.
    d = fx.Diagram(c, 1.5)
    r = 34.0
    run = fx.ease_out(fx.between(0.0, 0.36, p))
    a = -math.pi * (0.14 + 0.86 * run)
    gone = 1.0 - fx.between(0.5, 1.0, p)
    done = fx.between(0.3, 0.45, p)
    d.stroke([(r, 0.0), (-r, 0.0)], FINE, 0.7 * done * gone, tone=BLUE)
    d.dot((0.0, 0.0), 1.3, 0.8 * done * gone, tone=BLUE)
    pts = d.arc_points((0.0, 0.0), r, 0.0, a)
    if run > 0.5:
        d.tick((0.0, -r), -math.pi / 2, 6.0, FINE, gone, centred=True)
    d.stroke(pts, LINE, gone, weights=_taper(len(pts), 0.75))
    d.dot((r, 0.0), 2.3, gone)
    d.dot(fx.polar((0.0, 0.0), a, r), 2.3 + 0.5 * done, gone, tone=LIT)
    flash = done * (1.0 - fx.between(0.4, 0.7, p))
    d.glint((-r, 0.0), 6.0, flash)


def _torque(c: Effect, p: float, scale: float, r: float, a0_deg: int, a1_deg: int) -> None:
    """A moment arm about the frame centre (the pivot) swings from `a0_deg`
    to `a1_deg`; its tip draws the arc, ticked every 10 degrees, with an
    arrowhead at the end the swing reaches."""
    d = fx.Diagram(c, scale)
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    turn = 1.0 if a1 > a0 else -1.0
    swing = fx.ease_out(fx.between(0.0, 0.5, p))
    a = lerp(a0, a1, 0.12 + 0.88 * swing)
    gone = 1.0 - fx.between(0.5, 1.0, p)
    d.stroke([(0.0, 0.0), fx.polar((0.0, 0.0), a0, r * 0.7)], FINE, 0.55 * gone, tone=BLUE)
    for deg in sorted({a0_deg, a1_deg, *range(10 * math.ceil(min(a0_deg, a1_deg) / 10), max(a0_deg, a1_deg) + 1, 10)}):
        t = math.radians(deg)
        if (t - a) * turn <= 1e-3:
            d.tick(fx.polar((0.0, 0.0), t, r + 2.0), t, 5.0 if deg in (a0_deg, a1_deg) else 3.0, FINE, gone)
    pts = d.arc_points((0.0, 0.0), r, a0, a)
    d.stroke(pts, LINE, gone, weights=_taper(len(pts), 0.6))
    tip = fx.polar((0.0, 0.0), a, r)
    d.stroke([(0.0, 0.0), fx.polar((0.0, 0.0), a, r - 2.0)], LINE, gone)
    ahead = a + turn * math.pi / 2
    d.arrowhead(fx.polar(tip, ahead, 3.0), ahead, 7.0, gone)
    d.dot((0.0, 0.0), 2.2, gone, tone=BLUE)


def _torque_arc(c: Effect, p: float) -> None:
    # Forward tilt (the arm) at the shoulder (4, -26), scale 1.8: the moment
    # arm swings from -50 to 0 degrees at radius 40.
    _torque(c, p, 1.8, 40.0, -50, 0)


def _torque_arc_low(c: Effect, p: float) -> None:
    # Forward tilt (the side kick) at the hip (2, -2), scale 1.55: the leg is
    # the moment arm; it swings UP from 36 degrees below level to level at
    # radius 32.
    _torque(c, p, 1.55, 32.0, 36, 0)


def _rivet_flash(c: Effect, p: float) -> None:
    # Jab 3 at the fist, scale 0.6: a rivet head about 16 px across.
    d = fx.Diagram(c, 0.6)
    flash = 1.0 - fx.between(0.0, 0.55, p)
    gone = 1.0 - fx.between(0.35, 1.0, p)
    d.ring((0.0, 0.0), lerp(5.0, 8.5, fx.ease_out(p)), 1.4, 1.0 - fx.between(0.25, 0.85, p))
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        d.tick(fx.polar((0.0, 0.0), ang, lerp(6.5, 9.5, fx.ease_out(p))), ang, 2.0, 0.9, gone)
    d.dot((0.0, 0.0), 3.2, gone, tone=LIT)
    d.glint((0.0, 0.0), lerp(10.0, 6.0, p), flash, color=fx.WHITE)


_SPIRAL_R, _SPIRAL_B, _SPIRAL_TURN = 45.0, 0.257, 3.0 * math.pi


def _spiral_at(s: float, spin: float = 0.0, loosen: float = 0.0) -> Point:
    """The log spiral r = R e^(-b theta), `s` 0 at the outer end and 1 at
    the inner; it winds clockwise and comes into the fist going forward.
    `loosen` (0..1) lowers b, so the coil opens out from the fist."""
    th = -math.pi / 2 - _SPIRAL_TURN * (1.0 - s) + spin
    return fx.polar((0.0, 0.0), th, _SPIRAL_R * math.exp(-_SPIRAL_B * (1.0 - 0.65 * loosen) * _SPIRAL_TURN * s))


def _log_spiral(c: Effect, p: float) -> None:
    # Forward smash at the fist (~(40, -14)), scale 1.75: a 1.5-turn
    # logarithmic spiral, 45 px out, wound into the fist in 4 frames.
    d = fx.Diagram(c, 1.75)
    head = 0.1 + 0.83 * fx.between(0.0, 0.33, p) ** 0.8
    unwind = fx.ease_out(fx.between(0.38, 1.0, p))
    spin = -0.7 * unwind
    gone = 1.0 - fx.between(0.6, 1.0, p)
    n = 90
    ss = [head * i / n for i in range(n + 1)]
    pts = [_spiral_at(s, spin, unwind) for s in ss]
    d.stroke(pts, LINE, gone, weights=[lerp(0.45, 1.0, s) * (1.0 - 0.5 * unwind * (1.0 - s)) for s in ss])
    # Equiangular: blue ticks cross it at the same angle each quarter turn.
    for j in range(1, 6):
        s = j / 4.0 * (2.0 * math.pi) / _SPIRAL_TURN
        if s < head - 0.02:
            q = _spiral_at(s, spin, unwind)
            if math.hypot(*q) < 14.0:
                continue
            q2 = _spiral_at(s + 0.004, spin, unwind)
            ang = math.atan2(q2[1] - q[1], q2[0] - q[0]) + math.pi / 2
            d.tick(q, ang, 5.0, FINE, gone * (1.0 - unwind), centred=True)
    if head < 0.92:
        d.dot(pts[-1], 2.0, gone, tone=LIT)
    burst = fx.between(0.3, 0.42, p) * (1.0 - fx.between(0.45, 0.85, p))
    if burst > 0.0:
        out = fx.ease_out(fx.between(0.3, 0.7, p))
        for k in range(8):
            ang = k * math.tau / 8 + 0.2
            long = k % 2 == 0
            r0, r1 = 3.0 + 6.0 * out, (8.0 if long else 5.0) + (16.0 if long else 9.0) * out
            d.stroke([fx.polar((0.0, 0.0), ang, r0), fx.polar((0.0, 0.0), ang, r1)], LINE if long else FINE, burst,
                     tone=fx.BRASS_LINE if long else BLUE, weights=[1.0, 0.3])
        d.ring((0.0, 0.0), 4.0 + 12.0 * out, FINE, burst * (1.0 - out))
        d.glint((0.0, 0.0), 11.0 * (1.0 - 0.5 * out), burst, color=fx.WHITE)
    d.dot((0.0, 0.0), 1.8, gone * fx.between(0.25, 0.35, p) * (1.0 - fx.between(0.4, 0.8, p)), tone=LIT)


_PHI = (1.0 + math.sqrt(5.0)) / 2.0
_ICO_V = [(0.0, s1, s2 * _PHI) for s1 in (-1, 1) for s2 in (-1, 1)] + \
         [(s1, s2 * _PHI, 0.0) for s1 in (-1, 1) for s2 in (-1, 1)] + \
         [(s2 * _PHI, 0.0, s1) for s1 in (-1, 1) for s2 in (-1, 1)]
_ICO_E = [(i, j) for i in range(12) for j in range(i + 1, 12)
          if abs(math.dist(_ICO_V[i], _ICO_V[j]) - 2.0) < 1e-6]


def _ico_project(yaw: float, pitch: float, r: float) -> list[tuple[float, float, float]]:
    """Each vertex as (x, y, depth): world px about the centre, depth > 0 is
    toward the viewer."""
    out = []
    unit = r / math.sqrt(1.0 + _PHI * _PHI)
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    for x, y, z in _ICO_V:
        x, z = x * cy + z * sy, -x * sy + z * cy
        y, z = y * cp - z * sp, y * sp + z * cp
        f = 4.2 / (4.2 - z / math.sqrt(1.0 + _PHI * _PHI))
        out.append((x * unit * f, y * unit * f, z))
    return out


def _polyhedron_burst(c: Effect, p: float) -> None:
    # Up smash at (0, -70), scale 1.5: a wireframe icosahedron 22 px in
    # radius turns a little, its vertices glint, then it bursts along its
    # edges.
    d = fx.Diagram(c, 1.5)
    grow = 0.82 + 0.18 * fx.ease_out(fx.between(0.0, 0.15, p))
    verts = _ico_project(0.35 + 0.9 * p, 0.42 + 0.25 * p, 22.0 * grow)
    burst = fx.between(0.36, 1.0, p)
    fly = 16.0 * fx.ease_out(burst)
    gone = 1.0 - fx.between(0.55, 1.0, p)
    hold = 1.0 - fx.between(0.0, 0.12, p)
    c.glow(d.at((0.0, 0.0)), 26.0 * d.k, fx.CREAM, 0.22 * hold)
    edges = sorted(_ICO_E, key=lambda e: verts[e[0]][2] + verts[e[1]][2])
    for i, j in edges:
        (x0, y0, z0), (x1, y1, z1) = verts[i], verts[j]
        front = (z0 + z1) > 0.0
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        m = math.hypot(mx, my) or 1.0
        dx, dy = mx / m * fly, my / m * fly
        shrink = 1.0 - 0.6 * burst
        a = ((x0 - mx) * shrink + mx + dx, (y0 - my) * shrink + my + dy)
        b = ((x1 - mx) * shrink + mx + dx, (y1 - my) * shrink + my + dy)
        w = (LINE * 0.85 if front else FINE * 0.85) * (1.0 - 0.45 * burst)
        d.stroke([a, b], w, gone * (1.0 if front else 0.6), tone=fx.BRASS_LINE if front else BLUE)
    glint = fx.between(0.04, 0.14, p) * (1.0 - fx.between(0.22, 0.4, p))
    for k, (x, y, z) in enumerate(verts):
        if z > -0.2:
            d.dot((x, y), 1.4, (1.0 - fx.between(0.36, 0.48, p)) * gone, tone=LIT)
            if glint > 0.0 and k % 2 == 0:
                d.glint((x, y), 6.0, glint, angle=0.4 * k)


def _grit(d: fx.Diagram, at: Point, p: float, *, seed: int, count: int = 7) -> None:
    """Chips knocked up out of the floor at `at`: each flies up and falls
    back, and is gone before it reaches the floor line again."""
    for i, part in enumerate(fx.particles(seed, count, -math.pi / 2, 1.9)):
        t = max(0.0, p - part.delay * 0.5)
        v = 70.0 * part.speed
        x = at[0] + math.cos(part.angle) * v * t
        y = at[1] + math.sin(part.angle) * v * t + 150.0 * t * t
        if y > at[1] - 1.0 or t <= 0.0:
            continue
        s = 1.3 * part.size * (1.0 - 0.4 * t)
        chip = [fx.polar((x, y), part.spin * t * 3.0 + i + k * math.tau / 4, s * (1.0 if k % 2 == 0 else 0.55)) for k in range(4)]
        fx.rimmed(d.c, [d.at(q) for q in chip], ((128, 112, 96), fx.STEEL, fx.BRASS)[i % 3], fx.fade(t, 0.25, 0.6), grow=0.6)


def _standing_wave(c: Effect, p: float) -> None:
    # Down smash at the floor under him (0, 44), scale 2.7: the fists land at
    # x +-30; between them the floor stands in one damped hump (nodes at the
    # fists), and crests run out from each fist to +-70.
    d = fx.Diagram(c, 2.7)
    gone = 1.0 - fx.between(0.6, 1.0, p)
    front = 30.0 + 42.0 * fx.ease_out(fx.between(0.0, 0.6, p))
    d.stroke([(-front, 0.0), (front, 0.0)], FINE * 1.1, 0.6 * gone, tone=BLUE)
    for side in (-1.0, 1.0):
        d.tick((side * 30.0, 0.0), math.pi / 2, 9.0, FINE * 1.2, gone, centred=True)
    # The standing part: A cos(pi x / 60) cos(w t), drawn where it is up.
    stand = 18.0 * math.cos(p * math.tau * 1.6) * math.exp(-2.2 * p)
    if stand > 0.6:
        xs = [-30.0 + 60.0 * i / 40 for i in range(41)]
        d.stroke([(x, -stand * math.cos(math.pi * x / 60.0)) for x in xs], LINE * 1.3, gone)
    # The travelling part: crests out of each fist, lower as they go.
    lam = 32.0
    shift = 70.0 * p
    for side in (-1.0, 1.0):
        lobe: list[Point] = []
        weights: list[float] = []
        x = 30.0
        while x <= front + 1e-6:
            u = x - 30.0
            amp = 22.0 * math.exp(-u / 36.0) * fx.between(0.0, 4.0, u) * (1.0 - 0.6 * p) * (1.0 - fx.between(front - 12.0, front, x) * 0.7)
            ph = math.cos(math.tau * (u - shift) / lam)
            if ph > 0.0 and u > 0.5:
                lobe.append((side * x, -amp * ph))
                weights.append(1.0 - fx.between(62.0, 72.0, x))
            elif lobe:
                if len(lobe) > 2:
                    d.stroke(lobe, LINE * 1.3, gone, weights=weights)
                lobe, weights = [], []
            x += 0.75
        if len(lobe) > 2:
            d.stroke(lobe, LINE * 1.3, gone, weights=weights)
        _grit(d, (side * 30.0, 0.0), p, seed=81 + int(side > 0))


def _unit_circle(c: Effect, p: float) -> None:
    # Neutral air about his hips (0, -4), scale 1.65: one turn of radius 38,
    # clockwise from the top (rolling forward), with the turning radius.
    d = fx.Diagram(c, 1.65)
    r = 38.0
    head = 0.05 + 0.95 * fx.between(0.0, 0.72, p)
    tail = fx.between(0.32, 1.0, p) ** 1.3
    gone = 1.0 - fx.between(0.78, 1.0, p)
    for k in range(4):
        ang = k * math.pi / 2
        d.tick(fx.polar((0.0, 0.0), ang, r), ang, 6.0, FINE, 0.85 * gone, centred=True)
    th = -math.pi / 2 + math.tau * head
    if head > tail + 0.005:
        pts = d.arc_points((0.0, 0.0), r, -math.pi / 2 + math.tau * tail, th)
        d.stroke(pts, LINE, gone, weights=_taper(len(pts), 0.15))
    tip = fx.polar((0.0, 0.0), th, r)
    spoke = 1.0 - fx.between(0.7, 0.95, p)
    d.arrow((0.0, 0.0), fx.polar((0.0, 0.0), th, r - 1.0), LINE, spoke, head=7.0)
    d.dot((0.0, 0.0), 2.2, gone, tone=BLUE)
    closed = fx.between(0.66, 0.74, p) * (1.0 - fx.between(0.74, 0.92, p))
    d.glint(tip, 6.0, closed)


def _protractor_arc(c: Effect, p: float) -> None:
    # Forward air at the shoulder (4, -26), scale 1.55: the two fists swing
    # from -110 to +60 degrees at radius 36; the arc carries a protractor
    # scale (a tick each 10 degrees, a long one each 30).
    d = fx.Diagram(c, 1.55)
    r = 36.0
    a0, a1 = math.radians(-110.0), math.radians(60.0)
    head = fx.ease_out(fx.between(0.0, 0.45, p))
    tail = fx.between(0.25, 1.0, p) ** 1.2
    gone = 1.0 - fx.between(0.8, 1.0, p)
    ah = lerp(a0, a1, 0.12 + 0.88 * head)
    at_ = lerp(a0, a1, tail)
    if ah <= at_ + 0.01:
        return
    for deg in range(-110, 61, 10):
        t = math.radians(deg)
        if at_ < t < ah:
            w = (t - at_) / (ah - at_)
            long = deg % 30 == 0
            d.tick(fx.polar((0.0, 0.0), t, r - 1.5), t + math.pi, 5.5 if long else 3.0, FINE * (1.0 if long else 0.8),
                   gone * (0.25 + 0.75 * w))
    pts = d.arc_points((0.0, 0.0), r, at_, ah)
    d.stroke(pts, LINE, gone, weights=_taper(len(pts), 0.15))
    swing = 1.0 - fx.between(0.45, 0.7, p)
    tip = fx.polar((0.0, 0.0), ah, r)
    d.dot(tip, 2.6, gone, tone=LIT)
    d.glint(tip, 5.0, swing, angle=ah)


def _heel_impulse(c: Effect, p: float) -> None:
    # Back air at the heel (~(-38, 6)), scale 1.4: a short impulse arrow back.
    d = fx.Diagram(c, 1.4)
    out = fx.ease_out(fx.between(0.0, 0.35, p))
    length = lerp(9.0, 21.0, out)
    tail = -2.0 - 12.0 * fx.between(0.4, 1.0, p)
    gone = 1.0 - fx.between(0.45, 1.0, p)
    d.arrow((tail, 0.0), (-2.0 - length, 0.0), LINE, gone, head=6.5)
    ring = fx.between(0.1, 0.25, p)
    spread = fx.ease_out(fx.between(0.1, 0.9, p))
    d.ring((-2.0 - length - 1.0 - 3.0 * spread, 0.0), lerp(4.0, 9.0, spread), FINE, ring * (1.0 - fx.between(0.35, 0.95, p)),
           aspect=0.34, angle=math.pi / 2)
    d.dot((-2.0, 0.0), 1.6, gone * (1.0 - fx.between(0.2, 0.5, p)), tone=BLUE)


def _convergence(c: Effect, p: float) -> None:
    # Up air at the meeting point (0, -62), scale 1.6: arcs close in from both
    # sides, each 0.6 of the last, at times that also shrink by 0.6, so they
    # reach the point at a finite time (p 0.55): a flash and a ring.
    d = fx.Diagram(c, 1.6)
    q, limit = 0.6, 0.55
    gone = 1.0 - fx.between(0.8, 1.0, p)
    for n in range(7):
        t_n = limit * (1.0 - q ** n)
        if p < t_n - 1e-6:
            break
        rn = 38.0 * q ** n
        local = (p - t_n) / max(0.02, limit * q ** n * (1.0 - q))
        grow = fx.ease_out(min(1.0, local + 0.35))
        age = fx.between(t_n + 0.05, limit + 0.1, p)
        a = (1.0 - 0.55 * age) * gone * (1.0 - fx.between(limit + 0.05, limit + 0.3, p))
        if a <= 0.0 or rn < 2.5:
            continue
        span = math.radians(50.0) * grow
        w = max(0.9, LINE * (1.0 - 0.08 * n)) * (1.0 - 0.3 * age)
        for side in (1.0, -1.0):
            mid = math.radians(18.0) if side > 0 else math.pi - math.radians(18.0)
            pts = d.arc_points((0.0, 0.0), rn, mid - span, mid + span)
            d.stroke(pts, w, a)
    d.tick((0.0, 0.0), 0.0, 5.0, FINE, 0.6 * (1.0 - fx.between(limit - 0.05, limit, p)), centred=True)
    d.tick((0.0, 0.0), math.pi / 2, 5.0, FINE, 0.6 * (1.0 - fx.between(limit - 0.05, limit, p)), centred=True)
    hit = fx.between(limit - 0.02, limit + 0.03, p)
    if hit > 0.0:
        out = fx.ease_out(fx.between(limit, 1.0, p))
        d.ring((0.0, 0.0), 4.0 + 18.0 * out, LINE * (1.0 - 0.5 * out), hit * (1.0 - fx.between(limit + 0.1, 1.0, p)))
        d.glint((0.0, 0.0), 12.0 * (1.0 - 0.6 * out), hit * (1.0 - fx.between(limit + 0.05, limit + 0.35, p)), color=fx.WHITE)
        d.dot((0.0, 0.0), 2.0, hit * gone, tone=LIT)


def _cycloid_at(th: float, r: float) -> Point:
    """The cycloid from its cusp (upper back, th 0) to its low point (the
    frame centre, th pi). Time on a brachistochrone is linear in th."""
    return (r * (th - math.sin(th)) - math.pi * r, -r * (1.0 + math.cos(th)))


def _cycloid_trail(c: Effect, p: float) -> None:
    # Down air at his soles (0, 40), scale 2: half an arch of a cycloid of
    # radius 14 (rolled along the floor line) from 44 px back and 28 up down
    # to the soles, with a dot at each equal time step.
    d = fx.Diagram(c, 2.0)
    r = 14.0
    run = min(1.0, 0.1 + p / 0.5)
    th = math.pi * run
    tail = math.pi * fx.between(0.45, 1.0, p) ** 1.2
    gone = 1.0 - fx.between(0.8, 1.0, p)
    roll = 1.0 - fx.between(0.45, 0.65, p)
    if roll > 0.0:
        centre = (r * th - math.pi * r, -r)
        d.ring(centre, r, FINE * 0.9, 0.45 * roll, tone=BLUE)
        d.stroke([centre, _cycloid_at(th, r)], FINE * 0.9, 0.55 * roll, tone=BLUE)
        d.stroke([(-math.pi * r - 2.0, 0.0), (6.0, 0.0)], FINE * 0.9, 0.4 * roll, tone=BLUE)
    if th > tail + 0.01:
        n = 60
        ts = [lerp(tail, th, i / n) for i in range(n + 1)]
        d.stroke([_cycloid_at(t, r) for t in ts], LINE, gone, weights=_taper(n + 1, 0.2 if tail > 0 else 0.7))
    for j in range(7):
        tj = math.pi * j / 6
        if tail - 0.05 <= tj <= th + 1e-6:
            d.dot(_cycloid_at(tj, r), 1.6, gone, tone=LIT if j == 6 else fx.BRASS_LINE)
    land = fx.between(0.45, 0.5, p)
    if land > 0.0:
        out = fx.ease_out(fx.between(0.48, 1.0, p))
        d.ring((0.0, 0.0), 4.0 + 14.0 * out, FINE, land * (1.0 - out), aspect=0.35)
        d.glint((0.0, 0.0), 9.0 * (1.0 - out), land * (1.0 - fx.between(0.5, 0.75, p)), color=fx.WHITE)


def _impulse_series(c: Effect, p: float) -> None:
    # Pressure Punch's charge at the drawn-back fist (~(-10, -20)), scale
    # 1.75: arrows of L, L/2, L/4 ... (L 22) stack head to tail and close on
    # the limit 2L (a blue tick); there the stack lights up.
    d = fx.Diagram(c, 1.75)
    L = 22.0
    gone = 1.0 - fx.between(0.86, 1.0, p)
    reached = fx.between(0.62, 0.7, p)
    glow = reached * (1.0 - fx.between(0.78, 1.0, p))
    d.dot((0.0, 0.0), 1.8, gone, tone=BLUE)
    d.tick((2.0 * L, 0.0), math.pi / 2, lerp(9.0, 12.0, reached), FINE * (1.0 + 0.3 * reached), lerp(0.6, 1.0, reached) * gone, centred=True)
    if glow > 0.0:
        c.glow(d.at((L, 0.0)), 1.15 * L * d.k, fx.CREAM, 0.35 * glow, aspect=0.22)
    for n in range(5):
        t_n = 0.13 * n
        if p < t_n:
            break
        grow = fx.ease_out(min(1.0, (p - t_n) / 0.1 + 0.3))
        x0 = 2.0 * L * (1.0 - 0.5 ** n)
        length = L * 0.5 ** n
        x1 = x0 + length * grow
        a = (1.0 - 0.13 * n) * gone
        w = LINE * (1.0 - 0.13 * n)
        head = max(1.3, min(7.0, length * 0.45))
        d.arrow((x0 + 0.6, 0.0), (x1, 0.0), w, a, head=head)
        if glow > 0.0:
            d.arrow((x0 + 0.6, 0.0), (x1, 0.0), w, a * glow, head=head, tone=LIT)


def _impulse_release(c: Effect, p: float) -> None:
    # Pressure Punch's release at the fist (36, -12), scale 1.9: the sum,
    # one arrow 2L (44) long, fired forward with a piston ring at its tip.
    d = fx.Diagram(c, 1.9)
    x1 = lerp(14.0, 44.0, fx.ease_out(fx.between(0.0, 0.3, p)))
    x0 = 44.0 * fx.between(0.3, 0.9, p) ** 1.5
    gone = 1.0 - fx.between(0.45, 1.0, p)
    if x1 > x0 + 1.0:
        d.arrow((x0, 0.0), (x1, 0.0), LINE * 1.25, gone, head=8.0)
        d.arrow((x0, 0.0), (x1, 0.0), LINE * 1.25, gone * (1.0 - fx.between(0.0, 0.4, p)), head=8.0, tone=LIT)
    out = fx.ease_out(p)
    d.ring((x1 + 1.0, 0.0), lerp(7.0, 11.0, out), FINE, 1.0 - fx.between(0.25, 0.9, p), aspect=0.32, angle=math.pi / 2)
    d.ring((x1 - 3.0 - 6.0 * out, 0.0), lerp(5.0, 8.0, out), FINE * 0.8, 0.7 * (1.0 - fx.between(0.15, 0.7, p)), tone=BLUE,
           aspect=0.32, angle=math.pi / 2)


def _euler_nodes(h: float = 18.0, turn: float = math.radians(12.0)) -> list[Point]:
    """Euler's method: three straight steps, each turned `turn` further down,
    ending at the frame centre."""
    dirs = [k * turn for k in range(3)]
    x, y = 0.0, 0.0
    nodes = [(x, y)]
    for a in reversed(dirs):
        x, y = x - h * math.cos(a), y - h * math.sin(a)
        nodes.append((x, y))
    return nodes[::-1]


def _euler_true_curve(start: Point, length: float, turn: float, n: int = 24) -> list[Point]:
    """A curve from `start` whose direction turns evenly from 0 to `turn`
    over `length` (the exact path the Euler steps approximate)."""
    pts = [start]
    x, y = start
    ds = length / n
    for i in range(n):
        a = turn * (i + 0.5) / n
        x, y = x + ds * math.cos(a), y + ds * math.sin(a)
        pts.append((x, y))
    return pts


def _euler_steps(c: Effect, p: float) -> None:
    # Air side special behind him at (-20, 0), scale 2.2: three 18 px steps,
    # each 12 degrees steeper, from 52 px back to the frame centre, with a
    # node dot and a blue tangent tick at each node.
    d = fx.Diagram(c, 2.2)
    nodes = _euler_nodes()
    turn = math.radians(12.0)
    # The true curve the steps follow: its slope turns all the way, not in
    # steps, so it runs below them. Faint blue dashes, drawn with the steps.
    true = _euler_true_curve(nodes[0], 54.0, 3.0 * turn)
    drawn = fx.between(0.0, 0.55, p)
    dashes = 1.0 - fx.between(0.55, 0.85, p)
    for j in range(0, len(true) - 1, 2):
        if j / (len(true) - 1) <= drawn:
            d.stroke(true[j:j + 2], FINE * 0.75, 0.55 * dashes, tone=BLUE, edge=0.3)
    for k in range(4):
        born = 0.2 * k
        fade_k = 1.0 - fx.between(0.52 + 0.1 * k, 0.72 + 0.1 * k, p)
        if p < born - 0.08:
            break
        if k < 3:
            grow = fx.ease_out(min(1.0, (p - born) / 0.12 + 0.15))
            a, b = nodes[k], nodes[k + 1]
            tip = (lerp(a[0], b[0], grow), lerp(a[1], b[1], grow))
            if p >= born:
                d.stroke([a, tip], LINE, fade_k, weights=[0.75, 1.0])
        show = fx.between(born - 0.08, born, p) * fade_k
        # The tangent he was on, carried past the node: the next step turns
        # down from it.
        if k == 0:
            d.tick(nodes[0], math.pi, 4.0, FINE, show)
        else:
            d.tick(nodes[k], (k - 1) * turn, 9.0, FINE, show)
        d.dot(nodes[k], 1.7, show, tone=LIT if k == 3 else fx.BRASS_LINE)


def _rising_vector(c: Effect, p: float) -> None:
    # Up special at the launch point (0, 30), scale 2.1: a vertical impulse
    # arrow grows 54 px up out of a puff of steam, ticked across every 9 px.
    d = fx.Diagram(c, 2.1)
    top = lerp(10.0, 54.0, fx.ease_out(fx.between(0.0, 0.4, p)))
    bottom = 54.0 * fx.between(0.45, 0.95, p) ** 1.4
    gone = 1.0 - fx.between(0.6, 1.0, p)
    base = d.at((0.0, 0.0))
    k = d.k
    puff = fx.ease_out(fx.between(0.0, 0.5, p))
    billows = fx.jet_billows(base, (base[0], base[1] - 30.0 * k), 0.2 + 0.8 * puff, 0.6 * fx.between(0.3, 1.0, p),
                             r0=6.0 * k, r1=10.0 * k, count=7, wobble=2.0 * k, phase=p * 5)
    billows += [Billow((base[0] + side * (5.0 + 9.0 * puff) * k, base[1] - 2.0 * k), (6.0 + 3.0 * puff) * k, (5.0 + 2.0 * puff) * k, 0.9)
                for side in (-1.0, 1.0)]
    fx.steam(c, billows, phase=p * 4, opacity=0.95 * (1.0 - fx.between(0.4, 0.8, p)), detail=1.3)
    if top > bottom + 2.0:
        for j in range(1, 6):
            y = 9.0 * j
            if bottom < y < top - 7.0:
                d.tick((0.0, -y), 0.0, 5.5, FINE, gone, centred=True)
        d.arrow((0.0, -bottom), (0.0, -top), LINE * 1.2, gone, head=8.0)


DRAWERS = {
    "piston_knuckle_burst": lambda c,p: finish.knuckle_finish(c,p,_piston_knuckle_burst),
    "piston_drive": lambda c,p: finish.piston_finish(c,p,_piston_drive),
    "pressure_gauge_charge": _pressure_gauge_charge,
    "armor_hiss": _armor_hiss,
    "clamp_bite": _clamp_bite,
    "floor_slam_crack": _floor_slam_crack,
    "steam_jet_trail": _steam_jet_trail,
    "boiler_burst_column": _boiler_burst_column,
    "blowoff_valve": _blowoff_valve,
    "anvil_meteor_spark": _anvil_meteor_spark,
    "vent_down": _vent_down,
    "redline_flex": _redline_flex,
    "half_turn_arc": _half_turn_arc,
    "torque_arc": _torque_arc,
    "torque_arc_low": _torque_arc_low,
    "rivet_flash": _rivet_flash,
    "log_spiral": lambda c,p: finish.spiral_finish(c,p,_log_spiral,_spiral_at),
    "polyhedron_burst": lambda c,p: finish.solid_finish(c,p,_polyhedron_burst,_ico_project,_ICO_E),
    "standing_wave": lambda c,p: finish.standing_finish(c,p,_standing_wave),
    "unit_circle": _unit_circle,
    "protractor_arc": _protractor_arc,
    "heel_impulse": _heel_impulse,
    "convergence": _convergence,
    "cycloid_trail": _cycloid_trail,
    "impulse_series": _impulse_series,
    "impulse_release": lambda c,p: finish.impulse_finish(c,p,_impulse_release),
    "euler_steps": _euler_steps,
    "rising_vector": lambda c,p: finish.rising_finish(c,p,_rising_vector),
}


# --- publication ---------------------------------------------------------------


def _progress(anim: str, frame_idx: int, frames: int) -> float:
    return frame_idx / max(1, frames) if anim in LOOPS else frame_idx / max(1, frames - 1)


def _draw_frame(anim: str, frame_idx: int, frames: int) -> Image.Image:
    if anim not in LOOPS and frame_idx == frames - 1:
        return Image.new("RGBA", FRAME_SIZE, (0, 0, 0, 0))
    canvas = Effect(FRAME_SIZE, scale=3)
    DRAWERS[anim](canvas, _progress(anim, frame_idx, frames))
    return canvas.finish()


def _frame_meta(anim: str, frame_idx: int, frames: int) -> dict:
    p = _progress(anim, frame_idx, frames)
    return {
        "anchors": {"origin": {"x": CENTER[0], "y": CENTER[1]}},
        "effect": {
            "family": EFFECT_SPECS[anim]["family"],
            "progress": round(p, 4),
            "clear_frame": bool(anim not in LOOPS and frame_idx == frames - 1),
        },
    }


def _authoring_document() -> dict:
    animations = {}
    for name, frames, duration in ROWS:
        spec = EFFECT_SPECS[name]
        animations[name] = {
            **spec,
            "frame_count": frames,
            "frame_duration_ms": duration,
            "total_duration_ms": frames * duration,
            "origin_anchor": "origin",
            "completion_hint": "loop_until_cancelled" if spec["loop"] else "despawn_after_clear_frame",
        }
    return {
        "schema": "ambition.sprite_vfx_authoring",
        "schema_version": 1,
        "target": TARGET_NAME,
        "status": "authoring_hints_not_yet_runtime_contract",
        "character_context": {
            "character_id": "npc_oiler_buff",
            "design_notes": "Oiler at max power: a brawler. Brass pistons, gauges in the red, steam under pressure, a broken floor.",
        },
        "animations": animations,
    }


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        fx=FX,
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_draw_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        frame_meta_fn=_frame_meta,
        # The logical frame stays the whole square, so its centre is the
        # event point (see the module doc).
        auto_crop=False,
        actor_metadata=ACTOR_METADATA,
    )
    authoring = out_dir / AUTHORING_FILE
    authoring.write_text(safe_dump(_authoring_document(), sort_keys=False, width=120), encoding="utf8")
    return [outputs["spritesheet"], outputs["yaml"], outputs["ron"], outputs["actor"], authoring, outputs["preview"],
            outputs["canonical"], outputs["canonical_transparent"]]


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    return write_canonical(TARGET_NAME, ROWS, _draw_frame, Path(out_dir), frame_size=FRAME_SIZE, crop_margin=5)
