"""The portraits of the redrawn cast: the head fills the picture, and each character has the picture of a face for a match panel."""
import re
from collections import defaultdict
from pathlib import Path

import pytest

from ambition_sprite2d_renderer.targets import characters
from ambition_sprite2d_renderer.targets.characters import earl_v2, eve_v2, fia_v4, galwah_v2, mallory_heart_of_gold_v2, mallory_malice_v2, mallory_v2, oiler_buff_v2, oiler_v2, sybil_v2

ACTORS = {**{n: (lambda n=n: eve_v2.actor(n)) for n in eve_v2.LOOKS}, **{n: (lambda n=n: fia_v4.actor(n)) for n in fia_v4.LOOKS},
          **{m.TARGET_NAME: m.actor for m in (earl_v2, galwah_v2, mallory_v2, mallory_malice_v2, mallory_heart_of_gold_v2, oiler_v2, oiler_buff_v2, sybil_v2)}}


@pytest.mark.parametrize("name", ACTORS)
def test_the_head_fills_the_portrait_and_the_face(name):
    a = ACTORS[name](); row, view, face, moment, _ = a.portraits["portrait"]; f = a.framing(view); im = a.draw([(*a.posed(row, moment or 0.0, view, face), 1.0, None)], supersample=2, scale=4)
    for picture, room in ((f.portrait(im, a.face_box[2] / a.scale * 1.35), .09), (f.face(im), .07)):
        middle = picture.getchannel("A").crop((picture.width // 4, 0, picture.width * 3 // 4, picture.height)).point(lambda n: 255 if n > 100 else 0).getbbox()
        assert middle and middle[1] <= picture.height * room, (name, middle, picture.size)


def test_one_colour_name_is_one_colour():
    """The cast shares one table of colours, so two characters that use one name would paint each other."""
    seen = defaultdict(set)
    for path in Path(characters.__path__[0]).glob("_*_v[0-9]/*.py"):
        for table in re.findall(r"\b(?:C\.update|register)\((.*?)\)\n", path.read_text(encoding="utf8"), re.S):
            for name, colour in re.findall(r"""(\w+)=['"](#[0-9a-fA-F]+)['"]""", table): seen[name].add(colour)
    assert len(seen) > 100 and not {n: c for n, c in seen.items() if len(c) > 1}
