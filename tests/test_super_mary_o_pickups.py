"""Artwork and publication contracts for the Mary-O pickup family."""
import numpy as np
import pytest
from PIL import Image

from ambition_sprite2d_renderer.targets.props import super_mary_o_props as art

PICKUPS = {
    "star_wand": [("idle", 6, 90)],
    "cinder_beacon": [("idle", 4, 115)],
    "coin": [("idle", 6, 85), ("spin", 6, 85)],
    "milk_carton": [("idle", 4, 125)],
    "spark_blossom": [("idle", 4, 125)],
    "gasoline_tank": [("idle", 4, 125)],
}


@pytest.mark.parametrize("key", PICKUPS)
def test_pickup_contract_and_loop(key):
    target = "super_mary_o_" + key
    spec = art.SPECS[target]
    assert spec.rows == PICKUPS[key]
    meta = art.TARGETS[target]["actor_metadata"]
    assert meta["actor"]["character_id"] == "prop_" + target
    assert meta["body"]["body_kind"] == "Pickup"
    assert "pickup" in meta["tags"]
    for row, count, _ in spec.rows:
        frames = [spec.renderer(row, i, count) for i in range(count)]
        for i, frame in enumerate(frames):
            assert frame.size == (96, 96)
            assert frame.mode == "RGBA"
            x0, y0, x1, y1 = frame.getbbox()
            assert 0 < x0 < x1 < 96 and 0 < y0 < y1 < 96
            assert frame.tobytes() == spec.renderer(row, i + count, count).tobytes()
            assert frame.getpixel((48, 55))[3] == 255
        if count > 1:
            assert len({frame.tobytes() for frame in frames}) >= 3


def test_coin_has_solid_edge_and_no_detached_numeral():
    spec = art.SPECS["super_mary_o_coin"]
    idle = spec.renderer("idle", 0, 6)
    spin = [spec.renderer("spin", i, 6) for i in range(6)]
    assert idle.tobytes() == spin[0].tobytes()
    boxes = [im.getbbox() for im in spin]
    widths = [x1-x0 for x0, y0, x1, y1 in boxes]
    assert widths[0] > widths[1] > widths[2] > widths[3]
    assert widths[3] < widths[4] < widths[5] < widths[0]
    assert len({(y0, y1) for _, y0, _, y1 in boxes}) == 1
    edge = spin[3]
    assert edge.getpixel((48, 52))[3] == 255
    assert widths[3] <= 8


@pytest.mark.parametrize("key, point", [("gasoline_tank", (45, 39)), ("cinder_beacon", (48, 32))])
def test_handle_has_open_clearance(key, point):
    spec = art.SPECS["super_mary_o_" + key]
    frame = spec.renderer("idle", 0, spec.rows[0][1])
    assert frame.getpixel(point)[3] == 0


@pytest.mark.parametrize("key", PICKUPS)
def test_pickup_publication(key, tmp_path):
    target = "super_mary_o_" + key
    outputs = art.TARGETS[target]["render"](tmp_path)
    assert len(outputs) == 7
    assert all(p.is_file() and p.stat().st_size for p in outputs)
    assert (tmp_path / f"{target}_spritesheet.ron").is_file()
    assert (tmp_path / f"{target}_actor.ron").is_file()


def test_coin_spin_is_centered_connected_and_preserves_coverage():
    spec = art.SPECS["super_mary_o_coin"]
    for i in range(6):
        idle = spec.renderer("idle", i, 6)
        assert idle.tobytes() == spec.renderer("spin", i, 6).tobytes()
        x0, y0, x1, y1 = idle.getbbox()
        assert x0 + x1 == y0 + y1 == 96
        assert y1 - y0 == 38
        # Check that each occupied scanline is one uninterrupted solid disk
        # or rim, including when rendered at actual gameplay scale.
        for image in (idle, idle.resize((60,60), Image.Resampling.BOX)):
            alpha = np.asarray(image.getchannel("A"))
            for row in alpha:
                xs = np.flatnonzero(row >= 128)
                if xs.size:
                    assert xs[-1] - xs[0] + 1 == xs.size
            assert alpha[image.height//2, image.width//2] == 255
