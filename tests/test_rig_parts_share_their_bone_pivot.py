"""Every part pinned to one bone turns about that bone's one joint.

A part whose pivot is another bone's joint is drawn displaced by the
distance between the two joints (12-11: the attack hound's neck kept the
companion dog's neck joint after it was pinned to ``body``, and the collar
was drawn over the hips)."""
import json
from collections import defaultdict
from pathlib import Path

RIGGED = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "targets" / "characters" / "rigged"
#: Hand-placed pivots may differ by a pixel or so; a borrowed joint is far off.
TOLERANCE = 2.0


def test_parts_on_one_bone_share_its_pivot():
    wrong = []
    for path in sorted(RIGGED.glob("*/*.rig.json")):
        pivots = defaultdict(list)
        for part in json.loads(path.read_text()).get("parts", []):
            if "pivot" in part:
                pivots[part["bone"]].append((part["name"], part["pivot"]))
        for bone, named in pivots.items():
            x0, y0 = named[0][1]
            for name, (x, y) in named[1:]:
                if max(abs(x - x0), abs(y - y0)) > TOLERANCE:
                    wrong.append(f"{path.name}: {name} on {bone} turns about {[x, y]}, {named[0][0]} about {[x0, y0]}")
    assert not wrong, "\n".join(wrong)
