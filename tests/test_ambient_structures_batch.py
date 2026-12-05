"""Smoke coverage for the ambient structures batch."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import yaml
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


@pytest.mark.slow_render
@pytest.mark.parametrize('target_name', TARGETS[2:4])
def test_icicle_parts_attach_to_cap(tmp_path: Path, target_name: str):
    """Every independently detachable spike visibly meets its shared cap."""
    from ambition_sprite2d_renderer.targets.props import ambient_structures_batch as art
    from ambition_sprite2d_renderer.targets.props._town_kit import Canvas, Kit

    piece = art.PIECES[target_name]
    _, _, w, h = piece.frame
    masks = []
    for index in range(piece.sever_parts):
        canvas = Canvas(target_name, w, h, ppu=piece.px)
        piece.draw(canvas, Kit(canvas, {}), index)
        alpha = np.asarray(canvas.image())[..., 3]
        assert not np.any(alpha[[0, -1], :])
        assert not np.any(alpha[:, [0, -1]])
        masks.append(alpha >= 128)
    for mask in masks[1:]:
        assert np.count_nonzero(masks[0] & mask) >= 3

    art.TARGETS[target_name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{target_name}_spritesheet.yaml').read_text())
    assert [r['animation'] for r in meta['rows']] == ['idle', 'sever_parts']
    rects = meta['rows'][1]['rects']
    assert len(rects) == len(masks)
    for i, rect in enumerate(rects[1:]):
        joint = f'joint:icicle_{i}'
        assert rect['anchors'][joint] == rects[0]['anchors'][joint]
        assert rect['anchors']['root'] == rect['anchors'][joint]
