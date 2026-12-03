"""Contract tests for reusable astronomical geometry and material palettes."""
from dataclasses import replace

import numpy as np
import pytest

from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds.astronomical_landscape import (
    airless_landscape, observation_ports, planet_body, pressure_deck,
    solar_trusses, starfield,
)
from ambition_sprite2d_renderer.backgrounds.space_cards import (
    GAS, MOON, REGOLITH, SPACE, STATION,
)


def test_planet_material_does_not_change_silhouette():
    art = Art(128, 'material')
    p = planet_body(art, GAS, rings=True)
    q = planet_body(art, replace(GAS, body=(220, 80, 90)), rings=True)
    assert np.array_equal(p[..., 3], q[..., 3])
    assert not np.array_equal(p[..., :3], q[..., :3])


def test_rings_have_distinct_opening_and_preserve_disc():
    art = Art(128, 'rings')
    disc = planet_body(art, GAS)
    rings = planet_body(art, GAS, rings=True)
    opened = planet_body(art, GAS, rings=True, opening=.60)
    assert np.all(rings[..., 3] >= disc[..., 3])
    assert rings[..., 3].sum() > disc[..., 3].sum()
    assert opened[..., 3].sum() > rings[..., 3].sum()
    assert np.all(rings[:, [0, -1], 3] == 0)


def test_phase_changes_color_not_disc():
    art = Art(96, 'phase')
    a = planet_body(art, MOON, gas=False, sun=(-.7,-.3,.5))
    b = planet_body(art, MOON, gas=False, sun=(.7,-.3,.5))
    assert np.array_equal(a[..., 3], b[..., 3])
    assert not np.array_equal(a[..., :3], b[..., :3])


def test_star_density_preserves_opaque_sky():
    art = Art(128, 'stars')
    a = starfield(art, SPACE, count=0)
    b = starfield(art, SPACE, count=200)
    assert np.all(a[..., 3] == 1) and np.all(b[..., 3] == 1)
    assert np.count_nonzero(b[..., :3] != a[..., :3]) > 100
    assert np.array_equal(a[:, [0,-1]], b[:, [0,-1]])


def test_surface_palette_and_morphology():
    art = Art(128, 'surface')
    a = airless_landscape(art, REGOLITH, near=True)
    b = airless_landscape(art, replace(REGOLITH, body=(130,80,70)), near=True)
    assert np.array_equal(a[..., 3], b[..., 3])
    assert not np.array_equal(a[..., :3], b[..., :3])
    c = airless_landscape(art, REGOLITH, near=True, icy=True)
    assert not np.array_equal(a[..., :3], c[..., :3])


def test_station_openings_and_ground_are_independent():
    art = Art(128, 'structure')
    a = pressure_deck(art, STATION, grounded=False)
    b = pressure_deck(art, STATION, grounded=True)
    assert b[..., 3].sum() > a[..., 3].sum()
    assert np.array_equal(b[:int(.55*art.n)], a[:int(.55*art.n)])
    ports = observation_ports(art, STATION, bays=4)
    for i in range(4):
        assert ports[art.n//2, round((i+.5)/4*(art.n-1)),3] == 0
    assert ports[art.n//2,0,3] == 1
    a = solar_trusses(art, STATION, groups=2)
    b = solar_trusses(art, STATION, groups=4)
    assert not np.array_equal(a[..., 3], b[..., 3])
