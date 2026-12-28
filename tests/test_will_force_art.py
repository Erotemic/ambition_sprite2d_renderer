"""Check the Will Force artwork bindings and articulated coat panels."""
from dataclasses import replace

from ambition_sprite2d_renderer.chargen import face, overlay
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views
from ambition_sprite2d_renderer.targets.characters.townsfolk import SPECS, load

#: The look before the cartoon look. Its art is kept, and can still draw.
OLD = SPECS.parent / 'lineage_variants' / 'eureka_will_force_overlay.chargen.yaml'


def test_art_preserves_joints_and_expression_bindings():
    spec, _ = load(OLD)
    views = [*VIEWS, *(replace(v, mirrored=True) for v in VIEWS)]
    _, plain = draw_views(replace(spec, overlay=''), views)
    _, dressed = draw_views(spec, views)
    for source, art in zip(plain, dressed):
        assert source.joints == art.joints
        src = {p.name: p for p in source.parts}
        dst = {p.name: p for p in art.parts}
        for name, part in dst.items():
            parent = src[name.removesuffix('__overlay')]
            assert part.bone == parent.bone, (art.view.key, name)
            assert part.opacity == parent.opacity, (art.view.key, name)
        if art.view.key in ('front', 'front_3q', 'side'):
            for name in face.FACES:
                assert face.eyes_part(name) in dst
                assert face.brows_part(name) in dst
            for name in face.TALKING:
                for viseme in face.VISEMES:
                    assert face.mouth_part(name, viseme) in dst


def test_both_profile_coat_panels_have_full_silhouettes():
    art = overlay.load('will_force')
    for cell in ('side', 'side~mirrored'):
        groups = {g.part: g for g in art.cells[cell]}
        for side in ('near', 'far'):
            group = groups[f'{side}_skirt__outer']
            assert group.mode == 'replace'
            # Both profile panels are cloth silhouettes, not thin visible strips.
            polygons = [[p for _, points in segs for p in points]
                        for segs, paint, _ in group.els if paint['fill'] == '#7a1f2e']
            assert polygons
            assert max(max(x for x, _ in p) - min(x for x, _ in p)
                       for p in polygons if p) > 35.0


def test_red_coat_palette_matches_recipe():
    spec, _ = load(OLD)
    assert spec.outfit.outer_color == '#7a1f2e'
    art = overlay.load('will_force')
    for cell, groups in art.cells.items():
        torso = next(g for g in groups if g.part == 'torso__outer')
        fills = {paint['fill'] for _, paint, _ in torso.els}
        assert spec.outfit.outer_color in fills, cell
        assert '#366995' not in fills, cell
