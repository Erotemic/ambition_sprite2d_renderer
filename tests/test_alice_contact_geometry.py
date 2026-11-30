"""Protect the native-geometry/moveset fallback boundary for Alice's beats."""
from copy import deepcopy
from types import SimpleNamespace

from ambition_sprite2d_renderer.authoring.contact_cues import ContactCue
from ambition_sprite2d_renderer.core.equivalence import parse_ron
from ambition_sprite2d_renderer.core.manifest_ron import _ron_animation_box
from ambition_sprite2d_renderer.targets.characters import alice_v2 as alice


class ContactSheet:
    """A small posed-pole fixture with separate authored contact intervals."""
    def __init__(self, cues, effect=0.0):
        self.effect = effect
        self.doc = SimpleNamespace(
            frame={"render_scale": 2},
            clips={"hash_collision": {"loop": False, "contact_cues": [cue.to_dict() for cue in cues]}},
            frame_time=lambda _row, i, n: i / (n - 1),
            solve=self.solve,
        )

    def solve(self, _row, t):
        grip = SimpleNamespace(to_world=lambda point: (80.0 + 25.0 * t + point[0], 70.0 - 30.0 * t + point[1]))
        return {"near_grip": grip}, {"prop.staff": 1.0, "fx.trail": self.effect, "fx.spark": self.effect}

    def rows(self):
        return [("hash_collision", 16, 41)]

    def doc_of(self, _row):
        return self.doc, "test-pole"

    def doc_at(self, _row, _t):
        return self.doc, "test-pole"


def contact_fixture(monkeypatch):
    monkeypatch.setattr(alice, "_pole_local", lambda _path: {"tip": (35.0, 0.0), "mid": (12.0, 0.0)})
    return ContactSheet((ContactCue("pin_front", 0.23, 0.27),
                         ContactCue("pin_back", 0.32, 0.36),
                         ContactCue("launcher", 0.41, 0.54)))


def test_pin_frames_keep_moveset_fallback_without_a_coarse_launcher_hull(monkeypatch):
    sheet = contact_fixture(monkeypatch)
    box = alice.attack_hitboxes(sheet)["hash_collision"]
    assert "poly" not in box and "bbox" not in box and "parts" not in box
    assert len(box["frames"]) == 16
    assert box["frames"][3] == box["frames"][4] == box["frames"][5] == {}
    assert box["frames"][6]["poly"]
    assert box["frames"][6] == box["frames"][7] == box["frames"][8]
    parsed = parse_ron(_ron_animation_box(box))
    assert "poly" not in parsed and "bbox" not in parsed
    assert parsed["frames"][3] == parsed["frames"][5] == {}
    assert parsed["frames"][6]["poly"]


def test_cosmetic_effect_changes_do_not_change_contact_geometry(monkeypatch):
    sheet = contact_fixture(monkeypatch)
    before = deepcopy(alice.attack_hitboxes(sheet))
    sheet.effect = 4.0
    assert alice.attack_hitboxes(sheet) == before


def test_actor_sidecar_retains_all_contact_gaps(monkeypatch):
    sheet = contact_fixture(monkeypatch)
    hits = alice.attack_hitboxes(sheet)
    events = alice._bind("hash_collision", hits)["events"]
    assert [event["t"] for event in events] == [0.23, 0.27, 0.32, 0.36, 0.41, 0.54]
    assert [event["event"] for event in events] == ["hitbox_active_start", "hitbox_active_end"] * 3
    assert len({event["source"] for event in events}) == 3
