from pathlib import Path
import math

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.targets.projectiles import (
    faerie_mote,
    manticore_spine,
    mine_fault_wave,
    wanda_star,
)

# Keep the pre-existing runtime frame dimensions and animation names. The two
# former stills deliberately gain multiple frames; cadence is authored here.
CONTRACTS = [
    (mine_fault_wave, (128, 64), ('idle', 12, 45)),
    (faerie_mote, (64, 36), ('travel', 8, 55)),
    (manticore_spine, (64, 24), ('travel', 12, 40)),
    (wanda_star, (96, 64), ('travel', 12, 55)),
]


@pytest.mark.parametrize('module,size,row', CONTRACTS)
def test_projectile_polish_batch_renders(tmp_path: Path, module, size, row):
    outputs = module.render(tmp_path / module.TARGET_NAME)
    by_name = {path.name: path for path in outputs}
    prefix = module.TARGET_NAME
    for suffix in ('_preview_labeled.png', '_canonical_transparent.png', '_spritesheet.png'):
        with Image.open(by_name[prefix + suffix]) as img:
            assert img.convert('RGBA').getchannel('A').getbbox() is not None
    manifest = yaml.safe_load(by_name[prefix + '_spritesheet.yaml'].read_text())
    assert (manifest['frame_width'], manifest['frame_height']) == size
    assert [(r['animation'], r['frame_count'], r['duration_ms']) for r in manifest['rows']] == [row]
    rects = manifest['rows'][0]['rects']
    assert len(rects) == row[1]
    frames = []
    with Image.open(by_name[prefix + '_spritesheet.png']) as sheet:
        for rect in rects:
            # The projectile renderer uses these dimensions to compute the
            # world-space size. Do not introduce scale/pivot jitter via trim.
            assert (rect['w'], rect['h']) == size
            x, y = rect['x'], rect['y']
            frame = np.array(sheet.crop((x,y,x+size[0],y+size[1])).convert('RGBA'))
            alpha = frame[...,3]
            assert alpha.max() == 255
            assert not np.any(alpha[[0,-1],:])
            assert not np.any(alpha[:,[0,-1]])
            frames.append(frame)
            if module is mine_fault_wave:
                assert rect['anchors']['foot'] == {'x': 64.0, 'y': 64.0}
                assert rect['forward'] == {'x': 0.0, 'y': -1.0}
    assert len({frame.tobytes() for frame in frames}) == row[1]
    # Compare the final transition with ordinary interior transitions, using
    # premultiplied RGBA so invisible RGB doesn't dominate the measurement.
    def signal(frame):
        a = frame.astype(float)/255
        a[...,:3] *= a[...,3:4]
        return a
    signals = [signal(f) for f in frames]
    steps = [np.mean(np.abs(a-b)) for a,b in zip(signals,signals[1:])]
    assert np.mean(np.abs(signals[-1]-signals[0])) <= 1.5*max(steps)


def test_quill_roll_preserves_flight_axis_but_changes_barb_silhouette():
    angles = [i*math.tau/12 for i in range(12)]
    masks = [np.array(manticore_spine.render_roll(a))[...,3] >= 128 for a in angles]
    bounds = []
    for mask in masks:
        y,x = np.nonzero(mask)
        bounds.append((x.min(), x.max()))
        assert abs(np.mean(y[x >= 48])-11.5) < 1.0
    assert max(a for a,b in bounds)-min(a for a,b in bounds) <= 1
    assert max(b for a,b in bounds)-min(b for a,b in bounds) <= 1
    assert len({mask.tobytes() for mask in masks}) == 12


def test_fault_crest_advances_in_local_positive_x():
    for x in (10.,25.,43.,64.,85.,105.):
        peak_time = x / mine_fault_wave.WAVELENGTH
        assert mine_fault_wave.crest(x,peak_time) == pytest.approx(1.)
        assert mine_fault_wave.crest(x,peak_time+.5) == pytest.approx(0.)
        assert mine_fault_wave.crest(x,peak_time+1) == pytest.approx(1.)
        # A crest seen here now reaches a point one eighth wavelength ahead
        # one eighth of a period later.
        assert mine_fault_wave.crest(x+mine_fault_wave.WAVELENGTH/8,peak_time+.125) == pytest.approx(1.)


def test_fault_contact_stays_on_ground_during_rise_and_settle():
    frames = [np.array(mine_fault_wave.render_phase(i/12))[...,3] for i in range(12)]
    feet = [np.nonzero(a >= 128)[0].max() for a in frames]
    assert max(feet)-min(feet) <= 1
    assert all(not np.any(a[61:]) for a in frames)
    assert any(np.count_nonzero((frames[0] >= 128) != (f >= 128)) > 100 for f in frames[1:])
