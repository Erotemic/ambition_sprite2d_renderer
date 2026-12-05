"""Smoke coverage for the ambient structures batch."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from ambition_sprite2d_renderer.registry import discover_all_targets

TARGETS = [
    'incidental_cobweb_corner_large',
    'incidental_cobweb_beam_span',
    'incidental_icicle_cluster_large',
    'incidental_icicle_fringe',
    'fence_wood_picket_section',
    'fence_iron_section',
    'gate_wood_picket',
    'gate_wrought_iron',
]

@pytest.mark.slow_render
@pytest.mark.parametrize('target_name', TARGETS)
def test_ambient_structures_render_smoke(tmp_path: Path, target_name: str):
    target = discover_all_targets().targets[target_name]
    outputs = [Path(path) for path in target.render_sheet(tmp_path / target_name)]
    assert outputs
    pngs = [path for path in outputs if path.suffix == '.png']
    assert pngs
    sample = Image.open(pngs[0]).convert('RGBA')
    assert sample.getchannel('A').getbbox() is not None
    assert any(path.suffix in {'.yaml', '.json', '.ron'} for path in outputs)
