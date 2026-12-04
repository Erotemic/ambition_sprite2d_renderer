"""Verify the two prop publication contracts used by Barrow scenery."""
from collections import Counter

import numpy as np
import pytest
import yaml
from PIL import Image

from ambition_sprite2d_renderer.targets.props import barrow_breakables as B


def restore_sheet(out_dir, name):
    meta = yaml.safe_load((out_dir / f'{name}_spritesheet.yaml').read_text())
    size = (meta['frame_width'], meta['frame_height'])
    rows = {}
    with Image.open(out_dir / meta['image']) as atlas:
        for row in meta['rows']:
            frames = []
            for r in row['rects']:
                x, y, w, h = (r[k] for k in ('x', 'y', 'w', 'h'))
                frame = Image.new('RGBA', size)
                frame.paste(atlas.crop((x, y, x+w, y+h)), tuple(r.get('off', (0, 0))))
                frames.append(frame)
            rows[row['animation']] = frames
    return size, rows


def visible(image):
    return np.asarray(image)[..., 3] >= 128


def assert_not_clipped(image):
    mask = visible(image)
    assert mask.any()
    assert not mask[[0, -1], :].any()
    assert not mask[:, [0, -1]].any()


@pytest.mark.parametrize('name', B.PILES)
def test_pile_releases_its_own_bones(name, tmp_path):
    size, pieces = B.PILES[name]
    layers = B.pile_layers(size, pieces)
    B.TARGETS[name]['render'](tmp_path)
    actual_size, rows = restore_sheet(tmp_path, name)
    assert actual_size == size
    assert set(rows) == {'idle', 'fracture'}
    assert len(rows['idle']) == 1
    assert len(rows['fracture']) == len(layers)
    assert np.array_equal(visible(rows['idle'][0]), visible(B.assembled(size, layers)))
    # Each complete bone, including the part that was obscured by its
    # neighbors, keeps its original position in the logical frame.
    assert Counter(visible(im).tobytes() for im in layers) == Counter(
        visible(im).tobytes() for im in rows['fracture'])
    areas = [sum(i*n for i,n in enumerate(im.getchannel('A').histogram()))
             for im in rows['fracture']]
    assert areas == sorted(areas, reverse=True)
    for im in (*layers, *rows['idle'], *rows['fracture']):
        assert_not_clipped(im)


@pytest.mark.parametrize('name', ['barrow_loose_rib', 'barrow_funeral_urn', 'barrow_stone_coffer'])
def test_automatic_props_publish_only_the_intact_sprite(name, tmp_path):
    art = B.AUTOMATIC[name]
    B.TARGETS[name]['render'](tmp_path)
    size, rows = restore_sheet(tmp_path, name)
    assert size == art.size
    assert set(rows) == {'idle'}
    assert len(rows['idle']) == 1
    assert np.array_equal(visible(rows['idle'][0]), visible(art.paint()))
    assert_not_clipped(rows['idle'][0])
