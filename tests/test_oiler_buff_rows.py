"""Contract tests for max-power Oiler's side rows.

A fight row is slaved to its move (the game shows frame ``floor(progress *
frames)``), so each published side row must have one authored pose per
published frame, and a grounded row must keep his feet on his floor."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("resvg_py")

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument

ROOT = Path(__file__).resolve().parent.parent
RIG_DIR = ROOT / "ambition_sprite2d_renderer/targets/characters/rigged/oiler_buff"
SIDES = ("oiler_side.rig.json", "oiler_side_left.rig.json")


def test_every_side_row_has_a_pose_per_published_frame():
    from ambition_sprite2d_renderer.targets.characters import oiler_buff

    for filename in SIDES:
        clips = RigDocument.load(RIG_DIR / filename).clips
        for name, frames, _ms in oiler_buff.BASE_ROWS:
            source, clip = oiler_buff.CLIP_SOURCE.get(name, (None, None))
            if source != "oiler_side.rig.json":
                continue
            assert clips[clip]["frames"] == frames, (filename, name)


def test_planted_brawler_rows_keep_his_feet_on_his_floor_in_both_facings():
    """Each frame's lowest paint is on the floor his rest pose stands on."""
    from ambition_sprite2d_renderer.core.measure import visible_bbox
    from ambition_sprite2d_renderer.targets.characters import oiler_buff

    brawler = set(oiler_buff.BRAWLER_ROWS)
    for filename in SIDES:
        doc = RigDocument.load(RIG_DIR / filename)
        floor = visible_bbox(doc.render_at("no_such_clip", 0.0))[3]
        planted = sorted(name for name, mode in doc.frame["plant"].items() if mode == "each" and name in brawler)
        assert planted, filename
        for clip in planted:
            frames = int(doc.clips[clip]["frames"])
            for i in range(frames):
                box = visible_bbox(doc.render_frame(clip, i, frames))
                assert abs(box[3] - floor) <= 2, (filename, clip, i, box, floor)
