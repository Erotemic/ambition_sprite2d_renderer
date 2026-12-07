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


DRAWERS = {
    "piston_knuckle_burst": _piston_knuckle_burst,
    "piston_drive": _piston_drive,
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
