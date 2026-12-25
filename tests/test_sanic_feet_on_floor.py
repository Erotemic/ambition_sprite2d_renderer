"""Sanic's feet are on the floor the game stands him on, in both forms.

The game stands a body on the bottom of its published body box and draws the
frame on that box; a locomotion row is drawn on the idle body. So the drawn
soles of a grounded row must be on the bottom of the idle body (and of the
row's own body), or he floats. Regression: the super glow was measured as
body (10 px of air under his feet), the resampling fringe of every frame was
measured as body (3 px), and the sprint's feet ran round a figure 8 that hung
up to 14 px above the ground.

The publish is the real one (``_render_form``), cut to the grounded rows.
"""
from __future__ import annotations

import pytest
from PIL import Image

from ambition_sprite2d_renderer.published_frames import load_render
from ambition_sprite2d_renderer.registry import Target
from ambition_sprite2d_renderer.targets.characters import sanic

#: Alpha of paint that is part of the figure: the shoe and its ink, not the
#: glow (at most 0.55 opaque) and not the resampling fringe.
SOLID = 192
#: Rows drawn on the idle body while he stands or runs.
LOCOMOTION = ("idle", "walk", "run", "sprint")
#: Rows with a foot on the ground in every frame (their own body is the floor).
GROUNDED = LOCOMOTION + ("skid", "block", "crouch")


def _publish(monkeypatch, tmp_path, target, skin):
    rows = [row for row in sanic.ROWS if row[0] in GROUNDED]
    monkeypatch.setattr(sanic, "ROWS", rows)
    monkeypatch.setattr(sanic, "ANIMATION_KEY_MAP", {name: name for name, _n, _ms in rows})
    meta = sanic.TARGETS[target]["actor_metadata"]
    sanic._render_form(target, skin, meta, tmp_path)
    product = load_render(tmp_path)
    assert not product.parse_errors
    return product.sheets[target]


def _lowest_sole(sheet, row_name):
    """Get the bottom edge of the solid paint of a row in frame pixels."""
    row = next(row for row in sheet.sheet["rows"] if row["animation"] == row_name)
    lowest = 0
    for index in range(row["frame_count"]):
        alpha = sheet.frame_at(row_name, index).getchannel("A")
        box = alpha.point(lambda value: 255 if value >= SOLID else 0).getbbox()
        assert box is not None, (row_name, index)
        lowest = max(lowest, box[3])
    return lowest


def _body_bottom(manifest, row_name):
    box = manifest["body_metrics"]["animations"][row_name]["hurtbox"]["bbox"]
    return box["y"] + box["h"]


@pytest.mark.parametrize("target, skin", [("sanic", sanic.NORMAL), ("super_sanic", sanic.SUPER_SKIN)])
def test_a_grounded_pose_stands_its_soles_on_its_body_bottom(monkeypatch, tmp_path, target, skin):
    sheet = _publish(monkeypatch, tmp_path, target, skin)
    manifest = sheet.sheet
    floor = _body_bottom(manifest, "idle")
    gaps = {}
    for row in GROUNDED:
        sole = _lowest_sole(sheet, row)
        gaps[row] = {"own body": _body_bottom(manifest, row) - sole}
        if row in LOCOMOTION:
            gaps[row]["idle body"] = floor - sole
    off = {row: gap for row, gap in gaps.items() if any(abs(px) > 1 for px in gap.values())}
    assert not off, f"{target}: px from the lowest drawn sole down to the floor: {off}"


FORMS = [("sanic", sanic.NORMAL), ("super_sanic", sanic.SUPER_SKIN),
         ("rindle", sanic.RINDLE), ("storm_rindle", sanic.STORM_RINDLE),
         ("avecicicic", sanic.AVECICICIC), ("charged_avecicicic", sanic.CHARGED_AVECICICIC)]


@pytest.mark.parametrize("target, skin", FORMS)
def test_a_row_without_a_body_of_its_own_stands_on_the_floor(monkeypatch, tmp_path, target, skin):
    """Regression: a row outside the animation key map was first measured while
    its parts were recorded, on a canvas with no paint. It was drawn 400 px
    under the floor, so a struck fighter went out of sight."""
    rows = [row for row in sanic.ROWS if row[0] in ("idle", "hit_high", "prone")]
    monkeypatch.setattr(sanic, "ROWS", rows)
    monkeypatch.setattr(sanic, "ANIMATION_KEY_MAP", {"idle": "idle"})
    sanic._row_poses_of.cache_clear()
    sanic._render_form(target, skin, sanic.TARGETS[target]["actor_metadata"], tmp_path)
    product = load_render(tmp_path)
    assert not product.parse_errors
    sheet = product.sheets[target]
    floor = sanic._floor_line(skin)
    for row in ("hit_high", "prone"):
        assert abs(_lowest_sole(sheet, row) - floor) <= 2, row


@pytest.mark.parametrize("name, skin", [("sanic", sanic.NORMAL), ("super_sanic", sanic.SUPER_SKIN)])
def test_canonical_preview_paints_just_the_selected_frame(monkeypatch, tmp_path, name, skin):
    target = Target.from_module(
        name=name, category="characters", module_path=sanic.__name__,
        render=sanic.TARGETS[name]["render"], sheet_files=(),
    )
    draw = sanic._draw_sanic
    calls = []

    def counted(*args, **kwargs):
        calls.append((args, kwargs))
        return draw(*args, **kwargs)

    monkeypatch.setattr(sanic, "_draw_sanic", counted)
    row, count, _ = sanic.ROWS[0]
    sample = (skin, row, min(1, count - 1), count)
    with Image.open(target.render_canonical(tmp_path)) as still:
        assert still.tobytes() == draw(*sample).tobytes()
    assert calls == [(sample, {})]
