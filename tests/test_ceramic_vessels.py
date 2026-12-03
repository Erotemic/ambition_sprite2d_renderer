"""Check ceramic artwork and its independently published fragments."""
from collections import deque
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
import yaml

from ambition_sprite2d_renderer.authoring.fracture_art import partition_fragments
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import ceramic_vessels as C


def connected(mask):
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return False
    pending = deque([(int(ys[0]), int(xs[0]))])
    seen = set(pending)
    h, w = mask.shape
    while pending:
        y, x = pending.popleft()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                a, b = y+dy, x+dx
                if 0 <= a < h and 0 <= b < w and mask[a,b] and (a,b) not in seen:
                    seen.add((a,b))
                    pending.append((a,b))
    return len(seen) == len(xs)


@pytest.mark.parametrize('name', list(C.SOURCES))
def test_fragments(name):
    size, paint, edge = C.SOURCES[name]
    count = C.FRAGMENT_COUNTS[name]
    seed = 701 + list(C.SOURCES).index(name)
    source = paint()
    assert source.size == size
    a = np.asarray(source)[...,3]
    # The visible silhouette is not clipped at any edge.
    assert not np.any(a[[0,-1],:] >= 128)
    assert not np.any(a[:,[0,-1]] >= 128)
    pieces = partition_fragments(source, edge, seed=seed, count=count)
    assert len(pieces) == count
    alphas = np.stack([np.asarray(p)[...,3] for p in pieces])
    assert np.array_equal(alphas.sum(axis=0), a)
    assert np.max((alphas > 0).sum(axis=0)) == 1
    areas = [int(p.sum()) for p in alphas]
    assert areas == sorted(areas, reverse=True)
    assert all(connected(p >= 128) for p in alphas)
    assert min(areas) >= 255 * 12
    again = partition_fragments(source, edge, seed=seed, count=count)
    assert all(a.tobytes() == b.tobytes() for a,b in zip(pieces, again))


@pytest.mark.parametrize('name', list(C.SOURCES))
def test_publication(name, tmp_path):
    C.TARGETS[name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
    size = (meta['frame_width'], meta['frame_height'])
    assert size == C.SOURCES[name][0]
    assert [r['animation'] for r in meta['rows']] == ['idle', 'fracture']
    idle, fracture = meta['rows']
    assert len(idle['rects']) == 1
    assert len(fracture['rects']) == C.FRAGMENT_COUNTS[name]
    atlas = Image.open(tmp_path / meta['image']).convert('RGBA')
    def restore(rect):
        x,y,w,h = (rect[k] for k in ('x','y','w','h'))
        image = Image.new('RGBA', size)
        image.paste(atlas.crop((x,y,x+w,y+h)), tuple(rect.get('off',(0,0))))
        return np.asarray(image)[...,3]
    full = restore(idle['rects'][0])
    shards = np.stack([restore(r) for r in fracture['rects']])
    # The packed sheet must preserve fragment origins and visible coverage.
    assert np.array_equal(full >= 128, np.any(shards >= 128,axis=0))
    assert np.max((shards >= 128).sum(axis=0)) == 1
    assert all(connected(p >= 128) for p in shards)


def test_target_discovery():
    targets = load_module_targets('props', 'ceramic_vessels')
    assert {t.name for t in targets} == set(C.SOURCES)
