"""Smoke coverage for the cuttable noodle-structure prop batch."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from ambition_sprite2d_renderer.registry import discover_all_targets

TARGETS = [
    'noodle_penne_signpost_arrow',
    'noodle_penne_signpost_crossroads',
    'noodle_hanging_penne_shop_sign',
    'noodle_breadstick_fence_section',
    'noodle_bucatini_stake_bundle',
    'noodle_rigatoni_shrine_marker',
]

@pytest.mark.slow_render
@pytest.mark.parametrize('target_name', TARGETS)
def test_noodle_cuttable_structure_render_smoke(tmp_path: Path, target_name: str):
    target = discover_all_targets().targets[target_name]
    outputs = [Path(path) for path in target.render_sheet(tmp_path / target_name)]
    assert outputs
    pngs = [path for path in outputs if path.suffix == '.png']
    assert pngs
    sample = Image.open(pngs[0]).convert('RGBA')
    assert sample.getchannel('A').getbbox() is not None
    assert any(path.suffix in {'.yaml', '.json', '.ron'} for path in outputs)
