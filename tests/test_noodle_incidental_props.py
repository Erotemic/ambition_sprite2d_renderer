"""Check source-local fracture art and publication for the noodle props."""
import numpy as np
from PIL import Image
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_incidental_props as props


def restore(atlas, size, rect):
    x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
    im = Image.new('RGBA', size)
    im.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get('off', (0, 0))))
    return np.asarray(im)


def check_source(im, size):
    assert im.size == size
    alpha = np.asarray(im)[..., 3]
    assert np.any(alpha >= 128)
    assert not np.any(alpha[[0, -1], :] >= 128)
    assert not np.any(alpha[:, [0, -1]] >= 128)


def test_noodle_props_publication(tmp_path):
    assert {t.name for t in load_module_targets('props', 'noodle_incidental_props')} == set(props.TARGETS)
    for name, target in props.TARGETS.items():
        if name in props.ART:
            spec = props.ART[name]
            size = spec.size
            layers = spec.layers()
            for layer in layers:
                check_source(layer, size)
            source = spec.assemble(layers)
            expected = len(layers)
        else:
            size = props.BOTTLES[name][0]
            source = props.codd_bottle(*props.BOTTLES[name])
            expected = 7
        check_source(source, size)
        target['render'](tmp_path)
        meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
        assert (meta['frame_width'], meta['frame_height']) == size
        assert [r['animation'] for r in meta['rows']] == ['idle', 'fracture']
        assert len(meta['rows'][1]['rects']) == expected
        with Image.open(tmp_path / meta['image']) as im:
            atlas = im.convert('RGBA')
        idle = restore(atlas, size, meta['rows'][0]['rects'][0])
        original = np.asarray(source)
        mask = original[..., 3] >= 128
        assert np.array_equal(idle[..., 3] >= 128, mask), name
        assert np.array_equal(original[mask], idle[mask]), name
        for rect in meta['rows'][1]['rects']:
            assert np.any(restore(atlas, size, rect)[..., 3] >= 128), name
