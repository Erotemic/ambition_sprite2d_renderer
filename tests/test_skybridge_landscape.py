"""Skybridge scenery contracts: solid depth cards and seamless repetition."""
import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.backgrounds import skybridge_landscape, scenes
from ambition_sprite2d_renderer.backgrounds.artkit import Art


@pytest.mark.parametrize('key', scenes.LAYERS)
def test_determinism_and_solid_surfaces(key):
    art = Art(128, 'skybridge', key)
    a = (skybridge_landscape.foreground(art) if key == scenes.FOREGROUND
         else skybridge_landscape.skybridge(key, art))
    alpha = a[:,:,3]
    assert np.all((alpha == 0) | (alpha == 1))
    if key == 'sky':
        assert alpha.min() == 1
    elif key == 'foreground_atmosphere':
        assert alpha.max() == 0
    else:
        assert alpha.max() == 1
        assert (alpha == 0).mean() > .05
    a = np.asarray(scenes.render('skybridge', key, size=128))
    b = np.asarray(scenes.render('skybridge', key, size=128))
    assert np.array_equal(a, b)


@pytest.mark.parametrize('key', scenes.LAYERS)
@pytest.mark.parametrize('size', [256, 512])
def test_horizontal_wrap(key, size):
    tile = np.asarray(scenes.render('skybridge', key, size=size), dtype=np.float32)
    tile[:,:,:3] *= tile[:,:,3:4]/255.
    diff = np.abs(tile[:,0,:] - tile[:,-1,:])
    assert diff[:,3].max() <= 2
    assert diff.mean() < 2
    assert np.percentile(diff, 99) <= 6
    for strip in (tile[:,:2], tile[:,-2:]):
        assert np.abs(strip[:,1] - strip[:,0]).mean() < 3


def test_foreground_leaves_play_clear():
    w,h=480,270
    panel_scale, fx, fy = scenes.RUNTIME[scenes.FOREGROUND]
    size=int(w*panel_scale)
    fg=scenes.render('skybridge',scenes.FOREGROUND,size=256).resize((size,size),Image.Resampling.BILINEAR)
    for x in (-1,0,1):
        for y in (-1,0,1):
            x0=int((size-w)/2*(1+x*fx)); y0=int((size-h)/2*(1+y*fy))
            a=np.asarray(fg.crop((x0,y0,x0+w,y0+h)))[:,:,3]/255.
            assert a.mean()<.10
            assert a[h//4:3*h//4].mean()<.02


def test_flat_opaque():
    layers={k:scenes.render('skybridge',k,size=128) for k in scenes.LAYERS}
    assert np.asarray(scenes.flat(layers))[:,:,3].min()==255
