"""The associates who strike for Sybil: one short clip for each attack of `movesets/sybil.ron`.

Each figure is the associate's own drawing (`experiments/sybil_chargen`), so a change to a look
comes here with the next publish. What an associate holds or does with a hand is drawn here,
at the hand (:func:`_hand`). She steps out of gold flakes, does her one job, and goes in
gold flakes again. The picture's middle is the middle of Sybil's body, and it follows her.
"""

from __future__ import annotations

import functools
import math
import tempfile
from pathlib import Path

from PIL import Image

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "sybil_associates_fx"
FRAME_SIZE = (320, 320)
MIDDLE = 160.0
#: Pixels of the picture for one pixel of the world. The move draws it `320 / PX / 56` times the usual size.
PX = 1.6
#: Her height in the world, from feet to hair.
TALL = 74.0
FRAME_MS, COUNT = 45, 10
#: The frame in which the blow lands.
LANDS = 2
GOLD, PALE, AMBER = (246, 190, 62), (255, 240, 184), (190, 116, 30)
PUFF = (150, 206, 104)
INK, CHALK, SKIN = (44, 26, 50), (246, 242, 232), (134, 80, 48)

#: For each attack, its figures: look, clip, place from Sybil's middle, facing, and turn in degrees.
#: Some also move through the clip, by the last pair.
JOBS = {
    "jab": [("sybil_reception", "attack_side", (8, 2), 1, 0, (6, 0))],
    "tilt_forward": [("sybil_client", "attack_side", (12, 2), 1, 0, (8, 0))],
    "tilt_up": [("sybil_green", "attack_side", (10, -8), 1, -26, (0, -4))],
    "tilt_down": [("sybil_rose", "attack_side", (20, 24), 1, -78, (12, 0))],
    "dash": [("sybil_green", "walk", (-8, 2), 1, 0, (44, 0)), ("sybil_red", "walk", (14, 2), 1, 0, (44, 0)), ("sybil_blue", "attack_side", (36, 2), 1, 8, (44, 0))],
    "smash_forward": [("sybil_guard", "attack_side", (14, 2), 1, 0, (10, 0))],
    "smash_up": [("sybil_rose", "attack_side", (-18, -22), 1, -30, (2, -10)), ("sybil_blue", "attack_side", (30, -22), -1, 30, (-2, -10))],
    "smash_down": [("sybil_red", "attack_side", (-26, 4), -1, 0, (-12, 0)), ("sybil_blue", "attack_side", (26, 4), 1, 0, (12, 0))],
    "air_neutral": [(look, "attack_side", (0, 0), 1, 90 * k, (0, 0)) for k, look in enumerate(("sybil_blue", "sybil_red", "sybil_green", "sybil_rose"))],
    "air_forward": [("sybil_director", "attack_side", (15, 0), 1, 10, (10, 4))],
    "air_back": [("sybil_brother", "attack_side", (-15, 0), -1, 0, (-10, 0))],
    "air_up": [("sybil_red", "attack_side", (6, -20), 1, -44, (0, -12))],
    "air_down": [("sybil_tank", "walk", (10, 14), 1, -8, (2, 22))],
    # The foe is 35 pixels ahead of Sybil while she holds it.
    "grab": [("sybil_red", "attack_side", (6, 2), 1, 0, (4, 0)), ("sybil_blue", "attack_side", (68, 2), -1, 0, (-4, 0))],
    "throw_forward": [("sybil_guard", "attack_side", (24, 2), 1, 0, (6, 0)), ("sybil_reception", "attack_side", (58, 2), 1, 0, (8, 0))],
    "throw_back": [("sybil_guard", "attack_side", (-10, 2), -1, 0, (-6, 0)), ("sybil_reception", "attack_side", (-44, 2), -1, 0, (-8, 0))],
    "throw_up": [("sybil_green", "attack_side", (6, 2), 1, -20, (0, 0))],
    "throw_down": [("sybil_mother", "attack_side", (12, -6), 1, 34, (8, 12))],
    # She throws Sybil up from under her feet, and falls (`smash.flight`, one for each throw).
    "thrower": [("sybil_blue", "attack_side", (-3, 44), 1, -30, (0, 0))],
}
ROWS = [(f"sybil_{job}", COUNT, FRAME_MS) for job in JOBS]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_sybil"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_sybil_associates_fx", "display_name": "Sybil's Associates"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": MIDDLE, "y": MIDDLE}}},
    "tags": ["fx", "overlay"],
}


@functools.lru_cache(maxsize=None)
def _poses(look: str, clip: str) -> tuple[Image.Image, ...]:
    """The frames of one look in one clip, on one canvas, at the size of the picture."""
    from ...chargen import sheets
    from ...experiments.sybil_chargen import __main__ as study

    with tempfile.TemporaryDirectory(prefix="sybil-associate-") as scratch:
        files = study.write(Path(scratch), look=look, clips=(clip,))
        sheet = sheets.RiggedCharacter(files.rigs, (clip,))
        ((_, count, _),) = sheet.rows()
        # The reach of the blow is in the middle of the clip: draw back, strike, and stay on it.
        parts = (0.12, 0.25, 0.42, 0.46, 0.5, 0.55, 0.62, 0.7, 0.78, 0.86)
        frames = [sheet.render_frame(clip, round(part * (count - 1)), count).convert("RGBA") for part in parts]
    boxes = [frame.getbbox() for frame in frames]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    scale = TALL * PX / (box[3] - box[1])
    size = (max(1, round((box[2] - box[0]) * scale)), max(1, round((box[3] - box[1]) * scale)))
    return tuple(frame.crop(box).resize(size, Image.LANCZOS) for frame in frames)


def _flakes(c: Effect, at, part: float, seed: int) -> None:
    """Gold flakes that fly off a body: `part` from 0, thick, to 1, gone."""
    for k in range(11):
        angle = seed * 0.7 + k * 2.399
        far = PX * (8 + 30 * part) * (0.55 + 0.45 * math.sin(k * 1.7 + seed) ** 2)
        x, y = at[0] + 0.62 * far * math.cos(angle), at[1] + 1.05 * far * math.sin(angle)
        size = PX * (4.6 - 0.3 * (k % 4)) * (1 - part) ** 0.8
        if size < 0.8:
            continue
        turn = angle + 3 * part
        corner = [(x + size * r * math.cos(turn + q), y + size * r * math.sin(turn + q)) for q, r in ((0, 1.0), (1.5, 0.55), (3.14, 0.9), (4.6, 0.6))]
        c.poly([(x + 1.28 * (px - x), y + 1.28 * (py - y)) for px, py in corner], AMBER, 1.0)
        c.poly(corner, (GOLD, PALE)[k % 3 == 0], 1.0)


def _front(pose: Image.Image, above: float, below: float) -> tuple[float, float]:
    """The farthest ink ahead between two heights (parts of the pose from its top), from the middle of a pose that faces right."""
    start = round(pose.height * above)
    band = pose.getchannel("A").crop((0, start, pose.width, round(pose.height * below))).point(lambda a: 255 * (a > 128))
    right = band.getbbox()[2]
    top, bottom = (band.crop((right - 3, 0, right, band.height)).getbbox()[k] for k in (1, 3))
    return right - pose.width / 2, start + (top + bottom) / 2 - pose.height / 2


def _hand(pose: Image.Image) -> tuple[float, float]:
    """Where the front fist ends."""
    return _front(pose, 0.28, 0.58)


def _inked(c: Effect, points, color, line: float = 1.9) -> None:
    """A flat shape with the bold line of the cartoon."""
    c.poly(points, color, 1.0)
    closed = [*points, points[0], points[1]]
    c.ribbon(closed, [line] * len(closed), INK, 1.0)


def _bell(c: Effect, x, y, index: int) -> None:
    """The bell of the desk, on her palm. It rings two times."""
    dome = [(x + 12 * math.cos(a), y - 6 + 12 * math.sin(a)) for a in (math.pi + k * math.pi / 10 for k in range(11))]
    _inked(c, dome, GOLD)
    _inked(c, [(x - 15, y - 7), (x + 15, y - 7), (x + 15, y - 2), (x - 15, y - 2)], AMBER)
    c.ellipse((x, y - 19.5), 2.8, 2.8, INK, 1.0)
    for start in (2, 5):
        if 0 <= index - start < 2:
            for side in (-1, 1):
                for ring in range(2):
                    far = 23 + 9 * ring + 5 * (index - start)
                    arc = [(x + side * far * math.cos(a), y - 12 - far * math.sin(a)) for a in (0.0, 0.3, 0.6, 0.9)]
                    c.ribbon(arc, [1.0, 3.6, 3.6, 1.0], PALE, 1.0)


def _slate(c: Effect, x, y, index: int) -> None:
    """The Director's slate. The stick is up before the blow, and shut on it."""
    left, right, top = x - 6, x + 38, y - 25
    _inked(c, [(left, top), (right, top), (right, y + 9), (left, y + 9)], (52, 50, 66))
    c.ribbon([(left + 7, y - 12), (right - 8, y - 12)], [2.4, 2.4], CHALK, 1.0)
    c.ribbon([(left + 7, y - 2), (right - 18, y - 2)], [2.4, 2.4], CHALK, 1.0)
    angle = 0.0 if index >= LANDS else -0.75
    def on(u, v):
        return left + u * math.cos(angle) - v * math.sin(angle), top + u * math.sin(angle) + v * math.cos(angle)
    _inked(c, [on(0, -9), on(44, -9), on(44, 0), on(0, 0)], CHALK)
    for k in range(4):
        c.poly([on(4 + 11 * k, -8), on(9 + 11 * k, -8), on(6 + 11 * k, -1), on(1 + 11 * k, -1)], INK, 1.0)


def _palm(c: Effect, x, y, index: int) -> None:
    """The Guard's flat hand, from its side: stop."""
    del index
    _inked(c, [(x - 7, y + 7), (x - 9, y - 1), (x - 3, y - 9), (x - 1, y - 25), (x + 3, y - 27), (x + 6, y - 24), (x + 6, y + 4), (x + 2, y + 9)], SKIN)
    _inked(c, [(x - 8, y), (x - 14, y - 9), (x - 11, y - 12), (x - 3, y - 6)], SKIN)
    c.ribbon([(x + 2.5, y - 23), (x + 2, y - 8)], [1.0, 1.4], INK, 0.8)


#: What an associate holds: drawn before the body, so the fist is over it.
HELD = {"jab": _bell, "air_forward": _slate}
#: What is drawn over the fist.
OPEN_HAND = {"smash_forward": _palm}


def _burst(c: Effect, at, index: int, rays: int, near: float, far: float, half_turn: bool = False) -> None:
    """Short lines that fly off a blow of hands."""
    part = (index - LANDS) / 3
    if not 0 <= part < 1:
        return
    for k in range(rays):
        a = math.pi * (k + 0.5) / rays if half_turn else math.tau * k / rays
        x, y = math.cos(a), -math.sin(a)
        begin, end = near + (far - near) * part, near + (far - near) * min(1.0, part + 0.45)
        c.ribbon([(at[0] + x * begin, at[1] + y * begin), (at[0] + x * end, at[1] + y * end)], [5.0 * (1 - part) + 1.2, 1.0], PALE if k % 2 else GOLD, 1.0)


def _paternoster(c: Effect, index: int, count: int) -> None:
    """One cabin of the lift that never stops: it comes up round the foe and goes on. It is open, so the foe is in view."""
    part = index / (count - 2)
    x, foot = MIDDLE + PX * 35, MIDDLE + PX * (66 - 88 * part)
    wide, tall, wood = PX * 21, PX * 74, (120, 70, 44)
    top = foot - tall
    for left in (x - wide, x + wide - 9):
        _inked(c, [(left, top), (left + 9, top), (left + 9, foot), (left, foot)], wood)
    for y in (top, foot - 9):
        _inked(c, [(x - wide - 4, y), (x + wide + 4, y), (x + wide + 4, y + 9), (x - wide - 4, y + 9)], wood)
    _inked(c, [(x - 9, top - 9), (x + 9, top - 9), (x + 9, top), (x - 9, top)], GOLD)


def _moustache(c: Effect, x, y, index: int) -> None:
    """The Brother's moustache leaves on the blow."""
    flown = max(0, index - LANDS)
    x, y, turn = x + 7 * flown, y + 4 - 9 * flown + 1.5 * flown**2, 0.55 * flown
    for side in (-1, 1):
        shape = [(0, -1.5), (4, -4), (8, -2), (11, -4.5), (9, 1.5), (4, 3), (0, 2)]
        points = [(x + side * u * math.cos(turn) - v * math.sin(turn), y + side * u * math.sin(turn) + v * math.cos(turn)) for u, v in shape]
        c.poly(points, INK, 1.0)


def render_frame(row: str, index: int, count: int):
    image = Image.new("RGBA", FRAME_SIZE)
    if index >= count - 1:
        return image
    job = row.removeprefix("sybil_")
    front = Effect(FRAME_SIZE, scale=3)
    last = count - 3
    if job == "throw_up" and index > 0:
        cabin = Effect(FRAME_SIZE, scale=3)
        _paternoster(cabin, index, count)
        image.alpha_composite(cabin.finish().convert("RGBA"))
    for n, (look, clip, place, facing, turn, moves) in enumerate(JOBS[job]):
        part = index / (count - 2)
        x, y = (MIDDLE + PX * (place[k] + moves[k] * part) for k in (0, 1))
        if job == "air_neutral":
            # Back to back about one middle, and they turn once.
            angle = math.radians(turn + 300 * part)
            x, y = MIDDLE + PX * 27 * math.cos(angle), MIDDLE + PX * 27 * math.sin(angle)
            turn = math.degrees(angle) + 90
        if job == "thrower" and index > 3:
            fallen = (index - 3) / (count - 5)
            y += PX * 15 * fallen**2
            turn += 34 * fallen
        if index <= last:
            pose = _poses(look, clip)[min(index, 9)]
            mouth = _front(pose, 0.13, 0.19)
            hand = _hand(pose) if turn == 0 or job in HELD else None
            if facing < 0:
                pose = pose.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if job == "air_neutral":
                pose = pose.resize((round(pose.width * 0.72), round(pose.height * 0.72)), Image.LANCZOS)
            if turn:
                pose = pose.rotate(-turn, Image.Resampling.BICUBIC, expand=True)
            if job == "tilt_forward" and index >= LANDS:
                # Much too hard: the arm goes up and down, and takes the visitor with it.
                y += PX * (2.6 if index % 2 else -2.6)
            if job in HELD and index >= LANDS - 1:
                held = Effect(FRAME_SIZE, scale=3)
                q = math.radians(turn)
                HELD[job](held, x + hand[0] * math.cos(q) - hand[1] * math.sin(q), y + hand[0] * math.sin(q) + hand[1] * math.cos(q), index)
                image.alpha_composite(held.finish().convert("RGBA"))
            image.alpha_composite(pose, (max(0, round(x - pose.width / 2)), max(0, round(y - pose.height / 2))))
            if job in OPEN_HAND and index >= LANDS - 1:
                OPEN_HAND[job](front, x + hand[0], y + hand[1], index)
            if job in ("tilt_forward", "smash_forward"):
                _burst(front, (x + hand[0] + PX * 4, y + hand[1]), index, 7, PX * 9, PX * 20)
            if job == "air_back":
                _moustache(front, x + facing * (mouth[0] - 5), y + mouth[1], index)
        if index < 2:
            _flakes(front, (x, y), 0.15 + 0.4 * index, n)
        elif index >= last - 1:
            _flakes(front, (x, y), (index - last + 1) / 3, n + 3)
    if job == "smash_up":
        _burst(front, (MIDDLE + PX * 6, MIDDLE - PX * 40), index, 9, PX * 10, PX * 26, half_turn=True)
    if job == "tilt_up" and index >= LANDS:
        part = (index - LANDS) / (count - 2 - LANDS)
        for k in range(3):
            size = PX * (4 + 7 * math.sin(math.pi * min(1.0, 0.25 + 0.75 * part))) * (1 - 0.18 * k)
            at = (MIDDLE + PX * (24 + 9 * (k - 1)), MIDDLE - PX * (50 + 16 * part + 5 * (k % 2)))
            front.ellipse(at, size, size * 0.86, PUFF, 1 - part * 0.6)
    image.alpha_composite(front.finish().convert("RGBA"))
    return image


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": MIDDLE, "y": MIDDLE}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
