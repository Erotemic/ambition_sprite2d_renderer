"""Each id of Oiler's multiview sources names one element.

`url(#id)` finds the first element with the id. The max-power source keeps
the normal source's head layers and draws a new body beside them; when the
body's generated clip paths took the head's ids, the front and three-quarter
heads were clipped to nothing but their outlines.
"""
import collections
import re
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer/data/characters"


@pytest.mark.parametrize("source", ["oiler/oiler-multiview.svg", "oiler_buff/oiler-buff-multiview.svg"])
def test_every_id_names_one_element(source):
    ids = collections.Counter(re.findall(r'\bid="([^"]+)"', (DATA / source).read_text()))
    shared = sorted(id_ for id_, count in ids.items() if count > 1)
    assert not shared, f"{source}: {len(shared)} ids name more than one element: {shared[:10]}"
