"""Maintained looks use current source data without history access."""
from pathlib import Path
import subprocess

from PIL import Image
import pytest

from ambition_sprite2d_renderer import lineage_variants as variants
from ambition_sprite2d_renderer.products import Digests
from ambition_sprite2d_renderer.publication_store import digest, identity


def test_a_normalized_variant_renders_without_git_or_the_archive(tmp_path, monkeypatch):
    original = subprocess.run
    def no_git(command, *args, **kwargs):
        if Path(str(command[0])).name == 'git':
            raise AssertionError('Maintained looks must not run Git')
        return original(command, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', no_git)
    monkeypatch.setenv('AMBITION_HISTORY_STORE', str(tmp_path / 'no-archive'))
    monkeypatch.setenv('AMBITION_DESIGN_HISTORY_CACHE', str(tmp_path / 'no-history-cache'))
    row = variants.recipes()['alice.toon_placeholder']
    result = variants.render('alice.toon_placeholder', row, tmp_path / 'out')
    assert result['state'] == 'ready', result
    with Image.open(result['image']) as image:
        assert image.mode == 'RGBA' and image.getbbox()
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
