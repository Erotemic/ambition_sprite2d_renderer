"""Regression checks for the generic effect flipbooks and their motion."""
from __future__ import annotations

import numpy as np
import pytest

from ambition_sprite2d_renderer.targets.props import (
    generic_action_fx,
    generic_exotic_fx,
    generic_explosions,
)

CATALOGS = (
    (generic_action_fx, {"charge_pulse"}),
    (generic_exotic_fx, generic_exotic_fx.LOOPS),
    (generic_explosions, set()),
)
ROWS = [
    pytest.param(module, name, count, name in loops,
                 id=f"{module.TARGET_NAME}:{name}")
    for module, loops in CATALOGS
    for name, count, _ in module.ROWS
]


def _premultiplied(img):
    pixels = np.asarray(img, dtype=np.float32) / 255
    pixels[..., :3] *= pixels[..., 3:4]
    return pixels


@pytest.mark.parametrize("module, name, count, loop", ROWS)
def test_effect_frames_do_not_clip_and_complete_as_authored(module, name, count, loop):
    frames = [module._draw_frame(name, i, count) for i in range(count)]
    for frame in frames:
        assert frame.mode == "RGBA" and frame.size == module.FRAME_SIZE
        alpha = np.asarray(frame.getchannel("A"))
        assert not (alpha[0].any() or alpha[-1].any() or
                    alpha[:, 0].any() or alpha[:, -1].any()), name
    assert len({im.tobytes() for im in frames}) >= 3
    # Every one-shot has a clear end. A loop has visible art in every frame.
    if loop:
        assert all(im.getchannel("A").getbbox() for im in frames)
    else:
        assert frames[-1].getchannel("A").getbbox() is None
    assert max(np.count_nonzero(np.asarray(im.getchannel("A")) > 32)
               for im in frames) >= 80
    # Renderers have no frame-order dependency or unseeded randomness.
    mid = count // 2
    assert module._draw_frame(name, mid, count).tobytes() == frames[mid].tobytes()


@pytest.mark.parametrize("module, name, count", [
    pytest.param(module, name, count, id=name)
    for module, loops in CATALOGS for name, count, _ in module.ROWS
    if name in loops
])
def test_loop_is_periodic_and_has_no_extra_seam_jump(module, name, count):
    frames = [_premultiplied(module._draw_frame(name, i, count))
              for i in range(count + 1)]
    assert np.mean(np.abs(frames[0] - frames[-1])) < .0005
    steps = [np.mean(np.abs(b-a)) for a, b in zip(frames, frames[1:])]
    assert min(steps) > 0
    assert steps[-1] <= 1.35 * max(steps[:-1])


@pytest.mark.parametrize("module", [module for module, _ in CATALOGS])
def test_catalog_fade_is_owned_by_frames(module):
    assert module.FX["fade"] == "InItsFrames"
