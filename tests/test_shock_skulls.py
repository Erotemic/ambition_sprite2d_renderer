"""Every chargen head species has a shock skull (``_shock_skulls.SKULLS``).

``shock_bones`` publishes one skull cell per species, and the game refuses a
shock sheet without one. A species registered without a skull used to surface
only as a KeyError deep in a sprite publication.
"""

from ambition_sprite2d_renderer.authoring.common_draw import Canvas
from ambition_sprite2d_renderer.chargen import spec, species
from ambition_sprite2d_renderer.targets.props import _shock_skulls


def test_every_registered_species_has_a_shock_skull():
    registered = set(spec.SPECIES) | set(species.SPECIES)
    assert not registered - _shock_skulls.SKULLS.keys()


def test_each_skull_paints_inside_its_cell():
    for name in _shock_skulls.SKULLS:
        cell = Canvas((64, 64))
        _shock_skulls.paint(cell, name, (32, 32))
        alpha = cell.finish().getchannel("A")
        box = alpha.getbbox()
        assert box is not None, name
        assert box[0] > 0 and box[1] > 0 and box[2] < 64 and box[3] < 64, (name, box)
