from pathlib import Path

from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.props import generic_explosions as fx
from ambition_sprite2d_renderer.yaml_io import safe_load


def _alpha_area(img) -> int:
    histogram = img.getchannel("A").histogram()
    return sum(histogram[1:])


def test_generic_explosions_is_discovered_as_a_sprite_target():
    report = discover_all_targets()
    target = report.targets[fx.TARGET_NAME]
    assert target.category == "props"
    assert target.kind == "module"


def test_signature_frames_are_substantial_and_visually_distinct():
    samples = {
        "classic_burst": fx._draw_frame("classic_burst", 3, 7),
        "burst_round": fx._draw_frame("burst_round", 3, 7),
        "shockwave": fx._draw_frame("shockwave", 2, 6),
        "smoke_burst": fx._draw_frame("smoke_burst", 4, 7),
        "starburst": fx._draw_frame("starburst", 2, 6),
    }
    for name, image in samples.items():
        assert _alpha_area(image) > 300, name
    assert len({image.tobytes() for image in samples.values()}) == len(samples)


def test_render_publishes_runtime_anchors(tmp_path: Path):
    fx.render(tmp_path)
    manifest = safe_load((tmp_path / "generic_explosions_spritesheet.yaml").read_text())
    rows = {row["animation"]: row for row in manifest["rows"]}
    origin = rows["classic_burst"]["rects"][0]["anchors"]["origin"]
    core = rows["shockwave"]["rects"][0]["anchors"]["core"]
    assert 0 <= origin["x"] <= manifest["frame_width"]
    assert 0 <= origin["y"] <= manifest["frame_height"]
    assert 0 <= core["x"] <= manifest["frame_width"]
    assert 0 <= core["y"] <= manifest["frame_height"]


def test_full_sprite_regen_roster_publishes_generic_explosions(regen_roster: frozenset[str]):
    assert "generic_explosions" in regen_roster
