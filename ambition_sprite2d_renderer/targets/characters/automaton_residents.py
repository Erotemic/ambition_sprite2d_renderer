"""The Head, a resident of the Automaton dimension (gate address CELLS,
`docs/planning/game/automaton-dimension.md`).

**The Head**, of the Tape Room: the read/write head of the Busy Beaver's
machine. Its lens reads the cell and its stamp writes it. Five lamps on
the top of the carriage show the current state. Violet enamel and lime
indicators match the Busy Beaver's colours.

Rows: ``idle``, ``talk``, ``hit`` and ``death``. The Head reads and stamps tape
while it talks. Its indicator lights go out when it stops.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

from . import _art_cast_kit as K
from . import _picture_palace_kit as M

ROWS: List[Tuple[str, int, int]] = [("idle", 8, 150), ("talk", 6, 110), ("hit", 3, 90), ("death", 8, 160)]
LOOPS = {"idle", "talk"}

# The Head.
BODY = (111, 67, 153, 255)
BODY_LIGHT = (176, 126, 209, 255)
BODY_DARK = (61, 37, 99, 255)
TRIM = (219, 164, 96, 255)
ENAMEL = (240, 224, 178, 255)
LIME = (197, 247, 96, 255)
LIME_OFF = (69, 86, 66, 255)
LENS = (137, 232, 215, 255)
STEEL = (101, 103, 134, 255)
INK = (30, 21, 45, 255)


# ---------------------------------------------------------------------------
# The Head
# ---------------------------------------------------------------------------

HEAD_FRAME = (160, 126)
HEAD_GROUND = 116.0
STATE_LETTERS = (
    ("010", "101", "111", "101"),
    ("110", "101", "110", "111"),
    ("011", "100", "100", "011"),
    ("110", "101", "101", "110"),
    ("111", "110", "100", "111"),
)


def _block_letter(f, turn, x, y, pixels, colour, unit):
    for row, line in enumerate(pixels):
        for column, pixel in enumerate(line):
            if pixel == "1":
                a, b = x + column*unit, y + row*unit
                f.poly(turn([(a,b), (a+unit,b), (a+unit,b+unit), (a,b+unit)]), colour, body=False)


def _head(anim: str, i: int, n: int):
    t = K.phase(i, n, anim in LOOPS)
    cyc = math.tau * t
    f = K.Frame(HEAD_FRAME)
    bob, tilt, lights, stamp, state = 0.0, 0.0, 1.0, 0.0, 2
    look = 2.8 * math.sin(cyc)
    if anim == "idle":
        bob = 0.65 * math.sin(cyc)
    elif anim == "talk":
        stamp = max(0.0, math.sin(cyc - .7))**2
        look = -2.6*stamp
        state = 3 if i >= n//2 else 2
    elif anim == "hit":
        tilt = -9.0 * math.sin(math.pi * (i+1)/(n+1))
        lights = .18 if i == 1 else .75
        look = -3.8
    elif anim == "death":
        tilt = 7.0 * min(1.0, t * 2.0)
        bob = 3.0*t
        lights = max(0.0, 1.0 - t * 1.6)
        state = 4

    def turn(pts):
        return K.turn([(x, y+bob) for x, y in pts], 80.0, 97.0, tilt)

    def panel(pts, colour, body=True):
        f.poly(turn(pts), colour, body=body)

    def rim(x, y, rx, ry, colour, body=True):
        f.poly(turn(K.ellipse_points(x,y,rx,ry)), colour, body=body)

    def seam(pts, w, colour):
        f.ink(turn(pts), w, colour)

    # Flanged wheels share the axle. Only the sprung chassis rocks.
    for x, inset, r in [(56,11,7), (106,11,7), (43,8,8), (100,8,8)]:
        y = HEAD_GROUND-inset
        f.ellipse(x,y,r+2,r,INK)
        f.ellipse(x,y,r-1,r-2,STEEL,body=False)
        f.ellipse(x,y,r-4,r-4,TRIM,body=False)
        f.ink([(x-2,y),(x+2,y)],1.3,INK)
    panel([(31,89),(112,88),(126,93),(123,102),(37,104),(30,100)], BODY_DARK)
    panel([(34,97),(109,96),(105,101),(39,102)],TRIM,False)

    # Separate the enamel shell, side plate, and forward lens carriage.
    panel([(29,54),(44,43),(100,43),(115,51),(119,82),(105,96),(35,96),(26,87)], BODY)
    panel([(29,54),(44,43),(100,43),(115,51),(108,61),(35,62),(26,68)], ENAMEL,False)
    panel([(43,45),(100,45),(109,51),(35,55)], (255,242,202,255),False)
    panel([(26,77),(35,86),(109,86),(113,92),(106,97),(35,97),(26,87)],BODY_DARK,False)
    panel([(32,63),(40,61),(92,61),(101,66),(98,86),(40,86),(32,78)],BODY_DARK,False)
    seam([(35,63),(92,63),(98,67)],1.4,TRIM)

    # Behind the glass, the punched tape advances one cell.
    panel([(39,66),(85,66),(90,70),(88,80),(39,80)],INK,False)
    phase_shift = 2.0 * stamp
    for k in range(5):
        x = 42 + 9*k - phase_shift
        if k == 2:
            panel([(x-1,68),(x+7,68),(x+7,78),(x-1,78)],LIME_OFF,False)
        number = ((k + state) % 2) if k != 2 else int(stamp > .48 or state == 3)
        pattern = ("010", "110", "010", "111") if number else ("111", "101", "101", "111")
        _block_letter(f, turn, x, 69, pattern, K.shade(LIME if k == 2 else ENAMEL, .38+.62*lights), 1.8)
    for x, y in [(37,60),(38,87),(92,62),(96,85)]:
        rim(x,y,1.5,1.5,TRIM,False)
        seam([(x-.8,y),(x+.8,y)],.65,INK)

    # Five labelled cells. One recess glows to show the current state.
    panel([(36,46),(44,33),(99,33),(106,44),(101,53),(43,53)],BODY_DARK)
    panel([(39,45),(46,35),(98,35),(103,43),(99,49),(43,49)],STEEL,False)
    for k in range(5):
        x = 45 + k*10.5
        on = lights if k == state else 0.0
        panel([(x,38),(x+8,38),(x+8,47),(x,47)],K.shade(LIME, .28+.72*on),False)
        _block_letter(f, turn, x+1.7, 39.6, STATE_LETTERS[k], INK if on>.55 else ENAMEL, 1.55)
        if on:
            f.glow(*turn([(x+4,42)])[0],8.5,K.alpha(LIME,.44*on))

    # The right-hand lens swivels in a bronze gimbal above the stamp.
    height = 68.0 + .45*look
    panel([(100,53),(117,49),(128,53),(129,83),(119,92),(104,85)],BODY_DARK)
    rim(119, height, 19, 20, INK)
    rim(121, height, 16, 17, TRIM,False)
    rim(122, height, 12.8, 14, INK,False)
    rim(123, height, 11, 12, K.shade(LENS,.28+.45*lights),False)
    rim(124+look, height+1.8*stamp, 6.2, 8.8, K.shade(LENS,.22+.78*lights),False)
    if lights:
        rim(126+look,height+2*stamp,2.8,5,INK,False)
        rim(124+look,height-4,2.4,2.1,ENAMEL,False)
        f.glow(*turn([(124+look,height)])[0],13,K.alpha(LENS,.5*lights))
    seam([(105,57),(109,53),(115,50)],1.8,ENAMEL)

    drop=8*stamp
    panel([(117,84),(131,84),(134,92),(132,96),(118,96),(115,91)],STEEL)
    panel([(120,93),(128,93),(130,101+drop),(120,101+drop)],ENAMEL)
    seam([(123,94),(124,101+drop)],2.0,INK)
    panel([(116,101+drop),(132,101+drop),(134,105+drop),(117,106+drop)],BODY_DARK)
    seam([(118,104+drop),(131,104+drop)],1.5,K.shade(LIME,.28+.72*lights))
    if stamp>.6:
        f.glow(*turn([(125,104+drop)])[0],6,K.alpha(LIME,.55*stamp))
    return f.finish(outline=INK, width=1.55, glow_blur=2.2)


# ---------------------------------------------------------------------------
# Targets
# ---------------------------------------------------------------------------


def _target(name: str, character_id: str, display_name: str, frame_size, frame, body_plan: str, traits, description: str) -> dict:
    metadata = M.machine_metadata(character_id, display_name, body_plan, "Small", traits, description, walks=False)
    metadata["tags"] = ["townsfolk", "automaton", "peaceful", "machine"]

    def render(out_dir: str | Path, **opts) -> List[Path]:
        return K.render_target(name, ROWS, frame, frame_size, metadata, out_dir, **opts)

    return {"render": render, "actor_metadata": metadata}


TARGETS = {
    "automaton_head": _target(
        "automaton_head", "npc_automaton_head", "The Head", HEAD_FRAME, _head, "Wheeled",
        ["automaton", "turing_machine", "tape"],
        "The read/write head of the Busy Beaver's machine. Its lens scans the tape. Its piston lowers the stamp, and "
        "the tape cell and state lamp change after it writes.",
    ),
}
