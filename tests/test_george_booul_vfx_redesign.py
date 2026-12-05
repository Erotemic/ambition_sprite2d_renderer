"""Check authored motion, fixed logical anchors, and trimmed atlas output."""
from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.targets.props import george_booul_vfx as g
from ambition_sprite2d_renderer.yaml_io import safe_load

EXPECTED = [
    ('boo_pop', 7, 52), ('true_sigil', 6, 58), ('false_sigil', 6, 58),
    ('binary_toggle', 8, 56), ('not_inversion', 8, 54), ('and_converge', 8, 56),
    ('xor_split', 8, 56), ('ghost_afterimage', 8, 68), ('proof_collapse', 8, 62),
    ('bivalence_weak', 6, 52), ('bivalence_strong', 7, 52),
    ('modus_ponens_dash', 8, 48), ('modus_ponens_impact', 6, 44),
    ('excluded_middle_windup', 4, 45), ('excluded_middle_launch', 6, 42),
    ('excluded_middle_ascent', 7, 64), ('excluded_middle_gate', 8, 56),
    ('excluded_middle_tail', 10, 67), ('reductio_drop', 7, 48),
    ('reductio_impact', 6, 50), ('reductio_bounce', 7, 48),
]


def _premul(im):
    a = np.asarray(im, dtype=np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    return a


def test_catalog_contract():
    assert g.ROWS == EXPECTED
    assert g.LOOPS == {'ghost_afterimage'}
    assert g.FRAME_SIZE == (128, 128)
    assert g.FX == {'cue_family': 'george_booul', 'residency': 'OwnedByCharacter', 'fade': 'OverItsLife'}
    for name, _, _ in EXPECTED:
        if name.startswith('modus_ponens'):
            origin = (24., 64.)
        elif name in {'reductio_impact', 'reductio_bounce'}:
            origin = (64., 94.)
        elif name.startswith('excluded_middle') and name != 'excluded_middle_windup':
            origin = (64., 84.)
        else:
            origin = (64., 64.)
        assert g._origin_for(name) == origin


@pytest.mark.parametrize('name,count,ms', EXPECTED)
def test_frames_are_distinct_deterministic_and_unclipped(name,count,ms):
    frames = [g._draw_frame(name,i,count) for i in range(count)]
    assert len({im.tobytes() for im in frames}) == count
    for im in frames:
        assert im.size == g.FRAME_SIZE and im.mode == 'RGBA'
        a = np.asarray(im.getchannel('A'))
        assert not a[[0,-1],:].any()
        assert not a[:,[0,-1]].any()
    assert max(np.count_nonzero(np.asarray(im.getchannel('A')) >= 128) for im in frames) >= 200
    assert frames[count//2].tobytes() == g._draw_frame(name,count//2,count).tobytes()
    if name not in g.LOOPS:
        assert not frames[-1].getbbox()
    else:
        assert all(im.getbbox() for im in frames)


def test_echo_loop_is_periodic_and_has_no_reset_jump():
    def draw(p):
        c = g.Canvas(g.FRAME_SIZE, g.SUPER)
        g._draw_ghost_afterimage(c, p)
        return c.image.resize(g.FRAME_SIZE, Image.Resampling.LANCZOS)
    assert draw(0.).tobytes() == draw(1.).tobytes()
    frames = [_premul(draw(i/8)) for i in range(8)]
    delta = [np.mean(np.abs(b-a)) for a,b in zip(frames,frames[1:])]
    wrap = np.mean(np.abs(frames[-1]-frames[0]))
    assert wrap <= 1.25 * max(delta)
    assert min(delta) > .005


def test_toggle_tokens_exchange_antipodal_positions():
    start = g._toggle_positions(0.)
    stop = g._toggle_positions(1.)
    assert start[0] == pytest.approx(stop[1])
    assert start[1] == pytest.approx(stop[0])
    for p in np.linspace(0,1,51):
        a,b = g._toggle_positions(float(p))
        assert np.asarray(a)+b == pytest.approx(np.asarray(g.CENTER)*2)
        assert np.linalg.norm(np.asarray(a)-b) == pytest.approx(58.)


def test_strong_bivalence_has_a_larger_visible_span():
    weak = g._draw_frame('bivalence_weak',3,6).getbbox()
    strong = g._draw_frame('bivalence_strong',3,7).getbbox()
    assert strong[2]-strong[0] >= (weak[2]-weak[0])*1.20


def test_atlas_keeps_logical_geometry_and_exact_pixels(tmp_path):
    paths = g.render(tmp_path)
    assert len(paths) == 8 and all(p.is_file() for p in paths)
    meta = safe_load((tmp_path / (g.TARGET_NAME+'_spritesheet.yaml')).read_text())
    assert (meta['frame_width'],meta['frame_height']) == g.FRAME_SIZE
    atlas = Image.open(tmp_path/meta['image']).convert('RGBA')
    for row,(name,n,ms) in zip(meta['rows'],EXPECTED,strict=True):
        assert (row['animation'],len(row['rects']),row['duration_ms']) == (name,n,ms)
        origin = dict(zip(('x','y'),g._origin_for(name)))
        for i,rect in enumerate(row['rects']):
            assert rect['anchors']['origin'] == origin
            if g.EFFECT_SPECS[name]['placement'] == 'contact_point':
                assert rect['anchors']['contact'] == origin
            if g.EFFECT_SPECS[name]['placement'] == 'feature_point':
                assert rect['anchors']['feature'] == origin
            x,y,w,h = (rect[k] for k in ('x','y','w','h'))
            frame = Image.new('RGBA',g.FRAME_SIZE)
            frame.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
            expected = g._draw_frame(name,i,n)
            assert np.array_equal(_premul(frame),_premul(expected)), (name,i)
            assert rect['effect']['clear_frame'] == (name not in g.LOOPS and i==n-1)
