"""The Director's guitar solo, his down special (`director_guitar_solo`).

He plays five notes on the toy guitar and holds the last. The guitar is a held
item of the game (`toy_guitar`), which draws it across him with its neck in his
far hand; these keys only put his hands where it is and his pen away.
The notes are at the seconds of the move in the game's
`movesets/director.ron`; change both together.

    uv run python -m ambition_sprite2d_renderer.devtools.director_solo_keys
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import List

from .pose_core import Body, Key

CLIP = "guitar_solo"
DURATION_S = 1.70
NOTES_S = (0.36, 0.557, 0.755, 1.15, 1.347)
#: The pen is away between these seconds.
OUT_S = (0.0, 1.70)
FRAMES = 34
WIDE = {"near": (12.0, 0.0, -4.0), "far": (-13.0, 0.0, 6.0)}


def keys(b: Body) -> List[Key]:
    def ready(at_s: float, neck: float, back: float, ease: str = "smooth") -> Key:
        """The hand is above the strings, for the next stroke."""
        return Key(at=at_s / DURATION_S, torso=-8.0 - back, head=-8.0 - back, lunge=-3.0, drop=8.0,
                   near=(118.0, 2.0, -18.0), far=(58.0 - neck, -22.0 - neck, -34.0 - neck), feet=WIDE, ease=ease)

    def struck(at_s: float, neck: float, back: float) -> Key:
        """The hand has gone through them, and the head comes down."""
        return Key(at=at_s / DURATION_S, torso=-3.0 - back, head=15.0 - back, lunge=-3.0, drop=12.0,
                   near=(108.0, 40.0, 52.0), far=(58.0 - neck, -22.0 - neck, -34.0 - neck), feet=WIDE, ease="out")

    out = [
        b.rest_key(0.0),
        Key(at=0.10 / DURATION_S, torso=12.0, head=4.0, lunge=-2.0, drop=6.0, near=(120.0, 70.0, 60.0), far=(80.0, 40.0, 20.0),
            feet=WIDE, ease="gather"),
    ]
    for index, at_s in enumerate(NOTES_S[:-1]):
        neck = (0.0, 6.0, 12.0, 3.0)[index]
        out += [ready(at_s - 0.07, neck, 2.0 * index), struck(at_s + 0.02, neck, 2.0 * index)]
    last = NOTES_S[-1]
    out += [
        # The windmill: the arm goes all the way up for the last note.
        Key(at=(last - 0.12) / DURATION_S, torso=-18.0, head=-24.0, lunge=-5.0, drop=5.0, near=(-58.0, -78.0, -84.0),
            far=(42.0, -40.0, -52.0), feet=WIDE, ease="gather"),
        Key(at=(last + 0.02) / DURATION_S, torso=4.0, head=22.0, lunge=2.0, drop=17.0, near=(100.0, 58.0, 70.0),
            far=(42.0, -40.0, -52.0), feet={"near": (17.0, 0.0, 0.0), "far": (-15.0, 0.0, 10.0)}, ease="out"),
        Key(at=(last + 0.18) / DURATION_S, torso=-20.0, head=-26.0, lunge=-4.0, drop=9.0, near=(116.0, 78.0, 84.0),
            far=(30.0, -52.0, -62.0), feet=WIDE),
        b.rest_key(1.0),
    ]
    return out


def apply() -> str:
    from ..targets.characters import director

    body = Body(SimpleNamespace(_prepared=director._prepared, _doc=director._doc))
    body.write_clip(CLIP, keys(body), FRAMES, round(1000 * DURATION_S / FRAMES), generator=__spec__.name, template="revise")
    path = body.clip_path(CLIP)
    doc = json.loads(path.read_text())
    for key in doc["pose_keys"]:
        shown = float(OUT_S[0] <= key["at_s"] <= OUT_S[1])
        key["interpolation"] = "linear"
        key["state"]["parameters"] = {"prop.pen": 1.0 - shown}
    path.write_text(json.dumps(doc, indent=2) + "\n")
    return CLIP


if __name__ == "__main__":
    print(apply())
