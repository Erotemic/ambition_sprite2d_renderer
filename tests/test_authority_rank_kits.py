"""Rank marks follow the shared arm bones, independently of duty."""
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import zmap_for
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._authority_gear import RANKS, rank_kit
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


def test_rank_marks_use_the_arm_bones_and_differ_by_rank():
    spec, _ = townsfolk.load(townsfolk.SPECS / 'authority_soldier.chargen.yaml')
    fig = build(spec)
    for view in VIEWS:
        ctx = make_ctx(fig, view, Canvas(2.5, (160, 580)))
        zmap = zmap_for(view, spec.outfit.tucked)
        signatures = set()
        for rank in RANKS:
            parts = rank_kit(ctx, zmap, rank=rank)
            assert parts
            assert all(p.bone in ('near_arm_u', 'far_arm_u') for p in parts)
            assert all(p.z > zmap[p.bone] for p in parts)
            assert all(p.els for p in parts)
            assert all('nan' not in el.d.lower() and 'inf' not in el.d.lower()
                       for p in parts for el in p.els)
            signatures.add(tuple((el.d, el.fill, el.stroke, el.width)
                                 for p in parts for el in p.els))
        # The side/oblique views should expose all ranks. Front/rear can
        # foreshorten a patch and therefore conceal parts of the mark.
        if abs(view.s) > .5:
            assert len(signatures) == len(RANKS)


def test_rank_and_duty_gear_are_independently_selectable():
    _, line = townsfolk.load(townsfolk.SPECS / 'authority_sergeant.chargen.yaml')
    _, heavy = townsfolk.load(townsfolk.SPECS / 'authority_suppression_sergeant.chargen.yaml')
    assert line['gear'][0] != heavy['gear'][0]
    assert line['gear'][1] == heavy['gear'][1] == 'authority_rank_sergeant'
    # A commissioned technical officer uses the technical kit, not a dress coat.
    _, tech = townsfolk.load(townsfolk.SPECS / 'authority_gate_lieutenant.chargen.yaml')
    assert tech['gear'] == ['authority_ops_kit', 'authority_rank_lieutenant']
    for recipe in (line, heavy, tech):
        assert len(gear_parts(recipe['gear'])) == 2
