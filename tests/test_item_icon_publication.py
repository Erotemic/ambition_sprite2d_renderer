"""Check the publication contract of the inventory and legacy icon targets."""
from pathlib import Path

import pytest
from PIL import Image

from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.icons import item_icons as icons
from ambition_sprite2d_renderer.targets.icons import _inventory_art as art


@pytest.mark.parametrize('name', ['item_icons', 'item_props'])
def test_icon_publication(tmp_path: Path, name):
    target = discover_all_targets().targets[name]
    outputs = target.render_sheet(tmp_path / name)
    expected = icons.TARGETS[name]['sheet_files']
    assert len(expected) == len(set(expected))
    assert {Path(p).name for p in outputs} == set(expected)
    for p in map(Path, outputs):
        assert p.is_file()
        if p.suffix == '.png':
            with Image.open(p) as image:
                assert image.mode == 'RGBA'
                assert image.getchannel('A').getbbox()
    if name == 'item_props':
        for filename in (*icons.INVENTORY_OBJECT_FILES, *(s.filename for s in icons.INVENTORY_ICON_SPECS)):
            with Image.open(tmp_path / name / filename) as image:
                assert image.size == (64, 64)
        # Runtime grip and muzzle coordinates are in these native sprite spaces.
        assert Image.open(tmp_path / name / 'gauntlet_grapple.png').size == (128, 96)
        assert Image.open(tmp_path / name / 'gauntlet_puppy_slug_gun.png').size == (144, 90)


def test_authored_icons_fit_canvas():
    # SVG glyphs have a transparent margin at their intended output size.
    for key in art.ART:
        image = art.render(key, '#8ed3f2')
        left, top, right, bottom = image.getchannel('A').getbbox()
        assert 0 < left < right < image.width, key
        assert 0 < top < bottom < image.height, key


def test_fit_object_keeps_aspect_and_alpha():
    source = Image.new('RGBA', (100, 20), (100, 180, 240, 255))
    icon = art.fit_object(source, (64, 64))
    assert icon.size == (64, 64)
    l, t, r, b = icon.getchannel('A').getbbox()
    assert (r-l, b-t) == (60, 12)
    assert (l+r, t+b) == (64, 64)
