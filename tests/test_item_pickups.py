"""Pickup prop family renders as distinct readable inventory-scale objects."""
from collections import deque
from pathlib import Path
import math

import numpy as np

import pytest
import yaml
from PIL import Image

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import entities as E, item_pickups as P
from ambition_sprite2d_renderer.core.pipeline import CROP_TIGHT, crop_to_content
from ambition_sprite2d_renderer.targets.props._district_props import draw, frame_size


@pytest.mark.parametrize("name", list(P.PIECES))
def test_pickup_piece_renders(name):
    piece = P.PIECES[name]
    im = draw(name, piece, {})
    assert im.size == frame_size(piece)
    box = im.getbbox()
    assert box is not None
    x0, y0, x1, y1 = box
    assert 0 < x0 < x1 < im.width
    assert 0 < y0 < y1 < im.height
    assert (x1 - x0) >= 22 and (y1 - y0) >= 22


@pytest.mark.parametrize("name", list(P.PIECES))
def test_pickup_publication(name, tmp_path: Path):
    P.TARGETS[name]["render"](tmp_path)
    meta = yaml.safe_load((tmp_path / f"{name}_spritesheet.yaml").read_text())
    assert meta["frame_width"] == 64
    assert meta["frame_height"] == 64
    assert [row["animation"] for row in meta["rows"]] == ["idle"]
    png = Image.open(tmp_path / meta["image"]).convert("RGBA")
    assert png.size[0] > 24 and png.size[1] > 24
    assert png.getbbox() is not None


def test_target_discovery():
    targets = load_module_targets("props", "item_pickups")
    assert {t.name for t in targets} == {*P.PIECES, "pickup_textures"}


def test_items_catalog_uses_new_pickup_icons():
    text = (Path(__file__).resolve().parents[3] / "game/ambition_content/assets/data/items.ron").read_text()
    for name in [
        "pickup_health_cell.png",
        "pickup_mana_cell.png",
        "pickup_spare_battery.png",
        "pickup_bronze_ward_key.png",
        "pickup_crown_key.png",
    ]:
        assert name in text


def test_flat_pickup_textures(tmp_path):
    outputs = P.render_pickup_textures(tmp_path)
    assert {p.name for p in outputs} == {f"{name}.png" for name in P.PIECES}
    for name, piece in P.PIECES.items():
        with Image.open(tmp_path / f"{name}.png") as image:
            assert image.size == (64, 64)
            assert image.tobytes() == draw(name, piece, {}).tobytes()


def _component_count(mask):
    """Count 4-connected opaque regions without a scipy dependency."""
    remaining = set(map(tuple, np.argwhere(mask)))
    count = 0
    while remaining:
        count += 1
        pending = deque([remaining.pop()])
        while pending:
            y, x = pending.popleft()
            for point in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if point in remaining:
                    remaining.remove(point)
                    pending.append(point)
    return count


@pytest.mark.parametrize("name", list(P.PIECES))
@pytest.mark.parametrize("size", [32, 64])
def test_physical_pickup_has_one_connected_silhouette(name, size):
    image = P.render_pickup_frame(name, size)
    alpha = np.asarray(image.getchannel("A"))
    assert image.size == (size, size)
    assert not alpha[[0, -1], :].any()
    assert not alpha[:, [0, -1]].any()
    assert _component_count(alpha >= 128) == 1


@pytest.mark.parametrize("entity_name,prop_name", list(P.ENTITY_PICKUPS.items()))
def test_runtime_pickup_uses_shared_art(entity_name, prop_name):
    spec = next(s for s in E.ENTITY_SPECS if s.key == entity_name)
    frame = P.render_pickup_frame(prop_name, max(spec.size))
    expected = crop_to_content(frame, CROP_TIGHT)
    actual = E.render_entity_sprite(spec)
    assert actual.size == expected.size
    assert actual.tobytes() == expected.tobytes()


def test_crown_key_open_bow_and_three_teeth():
    # Sample comfortably inside the local-coordinate aperture, tooth ends,
    # and gaps rather than relying on colors or antialiasing at the contour.
    image = P.render_pickup_frame("pickup_crown_key", 128)
    a = image.getchannel("A")
    angle = math.radians(38)
    def sample(u, v):
        x = 15.5 + u * math.cos(angle) - v * math.sin(angle)
        y = 15.4 + u * math.sin(angle) + v * math.cos(angle)
        return a.getpixel((round(x * 4), round(y * 4)))
    assert sample(-8.4, 0) == 0
    assert all(sample(u, 4.7) >= 128 for u in (5.35, 8.9, 12.7))
    assert all(sample(u, 4.7) == 0 for u in (7.1, 10.85))


@pytest.mark.parametrize('name,hole,solid', [
    ('pickup_oil_can', (5.3,16.8), (4,16.8)),
    ('pickup_service_can', (16,6.4), (7.5,8.3)),
    ('pickup_spare_battery', (16,6.5), (9.8,6.5)),
])
def test_carried_pickup_has_open_handle(name, hole, solid):
    alpha = P.render_pickup_frame(name,128).getchannel('A')
    assert alpha.getpixel(tuple(round(v*4) for v in hole)) == 0
    assert alpha.getpixel(tuple(round(v*4) for v in solid)) >= 128


def test_bronze_key_open_bow_and_ward():
    alpha = P.render_pickup_frame('pickup_bronze_ward_key',128).getchannel('A')
    angle = math.radians(38)
    def sample(u,v):
        return alpha.getpixel((round(4*(15.5+u*math.cos(angle)-v*math.sin(angle))),
                               round(4*(15.4+u*math.sin(angle)+v*math.cos(angle)))))
    assert sample(-9,0) == 0
    assert sample(-9,4) >= 128
    assert sample(9.6,5.5) == 0
    assert sample(7.4,5.5) >= 128
    assert sample(11.8,5.5) >= 128


def test_module_contacts_are_on_a_solid_connector_tongue():
    frame = P.render_pickup_frame('pickup_ability_module',128)
    for x in (10.3,12.6,14.9,17.2,19.5,21.8):
        r,g,b,a = frame.getpixel((round(x*4),108))
        assert a == 255 and r > g > b
    for x in (11.45,13.75,16.05,18.35,20.65):
        r,g,b,a = frame.getpixel((round(x*4),108))
        assert a == 255 and g > r and g > b
