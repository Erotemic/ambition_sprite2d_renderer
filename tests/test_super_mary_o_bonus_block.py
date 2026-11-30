"""The entity and editor bonus blocks share one readable pixel design."""
from PIL import Image

from ambition_sprite2d_renderer.targets import _bonus_block_art as art
from ambition_sprite2d_renderer.targets.props import entities
from ambition_sprite2d_renderer.targets.tiles import super_mary_o_tileset as tiles


def _components(points):
    points = set(points)
    result = []
    while points:
        start = points.pop()
        stack = [start]
        component = {start}
        while stack:
            x, y = stack.pop()
            for pos in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if pos in points:
                    points.remove(pos)
                    component.add(pos)
                    stack.append(pos)
        result.append(component)
    return result


def test_interrobang_survives_both_pixel_grids():
    for size in (16, 32):
        live = art.bonus_block_image(size, spent=False)
        spent = art.bonus_block_image(size, spent=True)
        assert live.size == spent.size == (size, size)
        assert live.getchannel('A').getextrema() == (255, 255)
        assert spent.getchannel('A').getextrema() == (255, 255)
        # The hook and upright stroke must join, and the dot must not.
        pixels = {(x, y) for y in range(size) for x in range(size)
                  if live.getpixel((x, y)) == art.GLYPH}
        mark, dot = sorted(_components(pixels), key=len, reverse=True)
        assert max(y for _, y in mark) + 1 < min(y for _, y in dot)
        assert min(y for _, y in mark) >= 2
        assert max(y for _, y in dot) < size - 2
        assert not any(spent.getpixel((x, y)) == art.GLYPH
                       for y in range(size) for x in range(size))
        # The stem begins above the hook, distinguishing it from a plain '?'.
        top = min(y for _, y in mark)
        top_x = {x for x, y in mark if y == top}
        assert min(x for x, _ in mark) < min(top_x)
        assert max(x for x, _ in mark) > max(top_x)
        assert len(top_x) >= 2


def test_bonus_block_entity_and_editor_contract():
    for name, editor, spent in (('bonus_block_tile', 'block_solid', False),
                                ('spent_block_tile', 'block_spent', True)):
        spec = next(s for s in entities.ENTITY_SPECS if s.key == name)
        assert spec.size == (32, 32) and not spec.tight_crop
        assert spec.filename == f'{name}.png'
        assert spec.filename in entities.SHEET_FILES
        # With supersampling disabled, both pipelines use exactly the same art.
        raw = entities.render_entity_sprite(spec, supersample=1)
        assert raw.tobytes() == art.bonus_block_image(32, spent=spent).tobytes()
        published = entities.render_entity_sprite(spec)
        assert published.size == (32, 32)
        assert published.getchannel('A').getextrema() == (255, 255)
        assert tiles._tile_image(editor).tobytes() == raw.resize(
            (16, 16), Image.Resampling.NEAREST).tobytes()
        assert next(s for s in tiles.TILES if s.key == editor).collision == 'solid'
