"""Maintained looks use current source data without history access."""
from pathlib import Path
import subprocess

from PIL import Image
import pytest

from ambition_sprite2d_renderer import lineage_variants as variants
from ambition_sprite2d_renderer.products import Digests
from ambition_sprite2d_renderer.publication_store import digest, identity


@pytest.mark.parametrize(('key', 'review_size'), [
    ('alice.toon_placeholder', None),
    ('goblin.beaded_limbs', (78, 83)),
    ('ninja_shadow_duelist.moon_steel', (105, 128)),
    ('ninja_heavy.iron_lotus', (175, 217)),
])
def test_a_normalized_variant_renders_without_git_or_the_archive(tmp_path, monkeypatch, key, review_size):
    if review_size is not None:
        pytest.importorskip('resvg_py')
    original = subprocess.run
    def no_git(command, *args, **kwargs):
        if Path(str(command[0])).name == 'git':
            raise AssertionError('Maintained looks must not run Git')
        return original(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', no_git)
    monkeypatch.setenv('AMBITION_HISTORY_STORE', str(tmp_path / 'no-archive'))
    monkeypatch.setenv('AMBITION_DESIGN_HISTORY_CACHE', str(tmp_path / 'no-history-cache'))
    row = variants.recipes()[key]
    result = variants.render(key, row, tmp_path / 'out')
    assert result['state'] == 'ready', result
    with Image.open(result['image']) as image:
        assert image.mode == 'RGBA' and image.getbbox()
        if review_size is not None:
            assert image.size == review_size
    assert not (tmp_path / 'no-archive').exists() and not (tmp_path / 'no-history-cache').exists()


def test_missing_current_sources_fail_without_falling_back_to_history(tmp_path):
    result = variants.render('missing', {'lineage': 'missing', 'source': {'kind': 'target', 'name': 'unregistered_fixture'}}, tmp_path)
    assert result['state'] == 'failed' and 'not registered' in result['failure']


def test_selection_names_a_lineage_or_a_specific_variant():
    book = {'one.old': {'lineage': 'one'}, 'one.new': {'lineage': 'one'}, 'two.old': {'lineage': 'two'}}
    assert set(variants.select(book, ['one'])) == {'one.old', 'one.new'}
    assert set(variants.select(book, ['one.old'])) == {'one.old'}
    with pytest.raises(ValueError):
        variants.select(book, ['unknown'])


def test_a_named_look_uses_a_distinct_canonical_still(tmp_path):
    from ambition_sprite2d_renderer.authoring.canonical import draw_canonical_of
    from ambition_sprite2d_renderer.registry.discovery import Target

    def render(out, **opts):
        raise AssertionError('A look request must use the single-frame hook')

    def canonical(out, *, look=None):
        name = 'dummy' if look is None else f'dummy.{look}'
        path = out / f'{name}_canonical_transparent.png'
        Image.new('RGBA', (2, 2), 'orange' if look is None else 'navy').save(path)
        return path

    target = Target.from_module(name='dummy', category='characters', module_path='fixture',
                                render=render, sheet_files=(), render_canonical=canonical,
                                canonical_looks=('early',))
    regular = draw_canonical_of(target, tmp_path)
    original = regular.read_bytes()
    early = draw_canonical_of(target, tmp_path, look='early')
    assert regular != early and early.read_bytes() != original
    assert regular.read_bytes() == original
    with pytest.raises(ValueError, match='unknown canonical look'):
        draw_canonical_of(target, tmp_path, look='invalid')


def test_retained_still_checks_inputs_and_preserves_current_reference(tmp_path):
    key = 'one.old'
    config = tmp_path / 'art' / 'look.yaml'
    config.parent.mkdir()
    config.write_text('palette: amber')
    image = tmp_path / key / 'canonical.png'
    image.parent.mkdir()
    Image.new('RGBA', (2, 2), 'orange').save(image)
    files = {'art/look.yaml': config}
    source = {'kind': 'config', 'path': 'art/look.yaml'}
    route, chain = {'config_path': 'art/look.yaml'}, {'python': 'fixture'}
    prior = dict(source=source, reference={'commit': 'original'}, image=str(image),
                 image_sha256=digest(image), recipe={'inputs': {'art/look.yaml': digest(config)},
                 'listings': {'art': identity(['look.yaml'])}, 'absent': ['optional.svg'],
                 'route': route, 'toolchain': chain})
    row = dict(source=source, reference={'commit': 'updated'}, label='New description')

    def inspect(resolved=route):
        return variants._retained_row(key, row, prior, resolved, files, chain, Digests(), tmp_path)

    current = inspect()
    assert current['state'] == 'ready' and current['reference'] == row['reference']
    assert current['label'] == row['label'] and current['image_sha256'] == prior['image_sha256']
    assert inspect({'config_path': 'art/other.yaml'})['state'] == 'stale'
    files['art/added.yaml'] = tmp_path / 'art' / 'added.yaml'
    assert inspect()['state'] == 'stale'
    del files['art/added.yaml']
    files['optional.svg'] = tmp_path / 'optional.svg'
    assert inspect()['state'] == 'stale'
    del files['optional.svg']
    config.write_text('palette: ochre')
    assert inspect()['state'] == 'stale'
    config.write_text('palette: amber')
    image.unlink()
    assert inspect()['state'] == 'stale'
