"""Fast standalone art contract tests; no chargen or rendering backend."""
from pathlib import Path
from xml.etree import ElementTree as ET
import importlib.util
import sys

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/draw_fia_head_from_scratch.py'
spec = importlib.util.spec_from_file_location('fia_head_study', SCRIPT)
assert spec is not None and spec.loader is not None
art = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = art
spec.loader.exec_module(art)
NS = {'s': 'http://www.w3.org/2000/svg'}


def test_all_views_and_looks():
    for look in art.LOOKS:
        for view in art.VIEWS:
            text = art.svg_document(art.draw_head(look, view))
            root = ET.fromstring(text)
            assert root.get('viewBox') == '0 0 380 320'
            parts = [g.get('data-part') for g in root.findall('.//s:g', NS)]
            assert {'neck', 'face', 'headband', 'headband-tails', 'hair-crown', 'ponytail'} <= set(parts)
            assert len(root.findall('.//s:image', NS)) == 0
            assert root.find('.//s:g[@data-neck-x="185"]', NS) is not None
            ids = [e.get('id') for e in root.iter() if e.get('id')]
            assert len(ids) == len(set(ids))
            for e in root.iter():
                ref = e.get('clip-path')
                if ref:
                    assert ref[5:-1] in ids
            if view in ('front', 'front_3q', 'front_3q_left', 'side', 'side_left'):
                assert 'eyes' in parts and 'nose-mouth' in parts
            else:
                assert 'eyes' not in parts and 'nose-mouth' not in parts


def test_svg_only_exports(tmp_path):
    svg, png = art.write_outputs(tmp_path)
    assert png is None
    assert len(list(tmp_path.glob('*.svg'))) == 3 + len(art.LOOKS) * len(art.VIEWS)
    assert len(list(tmp_path.glob('*.png'))) == 0
    for path in tmp_path.glob('*.svg'):
        ET.parse(path)
    assert svg.read_text() == art.sheet()


def test_the_forelock_is_seen_from_both_sides():
    assert art.TOUCHED.lock != art.TOUCHED.hair
    assert art.VOID.skin != art.VOID.hair
    assert art.VOID.lock != art.VOID.hair
    assert art.TOUCHED.lock in art.draw_head('touched', 'side')
    assert art.TOUCHED.lock in art.draw_head('touched', 'side_left')
    assert art.TOUCHED.lock in art.draw_head('touched', 'front_3q_left')


def test_review_clip_ids_unique():
    for text in (art.sheet(), art.sheet(art.VIEWS[:5], 5), art.portrait_sheet()):
        root = ET.fromstring(text)
        ids = [e.get('id') for e in root.iter() if e.get('id')]
        assert len(ids) == len(set(ids))


def test_turned_features_stay_inside_face():
    """Turned eyes and mouth stay within the authored facial contour."""
    for look in art.LOOKS:
        for view in ('front_3q', 'front_3q_left', 'side', 'side_left'):
            root = ET.fromstring(art.svg_document(art.draw_head(look, view)))
            for part in ('eyes', 'nose-mouth'):
                layer = root.find(f'.//s:g[@data-part="{part}"]', NS)
                assert layer is not None
                clip = layer.find('s:g', NS)
                assert clip is not None and clip.get('clip-path') == 'url(#fia-face)'
