"""The associates who strike for Sybil: one short clip for each attack of `movesets/sybil.ron`.

Each figure is the associate's own drawing (`experiments/sybil_chargen`), so a change to a look
comes here with the next publish. She steps out of gold flakes, does her one job, and goes in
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


def render_frame(row: str, index: int, count: int):
    image = Image.new("RGBA", FRAME_SIZE)
    if index >= count - 1:
        return image
    job = row.removeprefix("sybil_")
    front = Effect(FRAME_SIZE, scale=3)
    last = count - 3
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
            if facing < 0:
                pose = pose.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if job == "air_neutral":
                pose = pose.resize((round(pose.width * 0.72), round(pose.height * 0.72)), Image.LANCZOS)
            if turn:
                pose = pose.rotate(-turn, Image.Resampling.BICUBIC, expand=True)
            image.alpha_composite(pose, (max(0, round(x - pose.width / 2)), max(0, round(y - pose.height / 2))))
        if index < 2:
            _flakes(front, (x, y), 0.15 + 0.4 * index, n)
        elif index >= last - 1:
            _flakes(front, (x, y), (index - last + 1) / 3, n + 3)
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
