"""A bone-colored barbed spine. The point faces positive x."""
from pathlib import Path
from ..characters._magic_character_art import Canvas
from ...authoring.sheet_build import build_sheet

TARGET_NAME = 'manticore_spine'
FRAME_SIZE = (64, 24)
ROWS = [('travel', 1, 100)]
ACTOR_METADATA = {
    'actor': {'character_id': 'prop_manticore_spine', 'display_name': 'Manticore Spine'},
    'tags': ['projectile', 'fantasy', 'manticore'],
}


def render_frame(anim, i, n):
    c = Canvas(FRAME_SIZE, 4)
    ink = '#49312c'
    c.poly([(5,12),(13,8),(19,9),(17,4),(30,8),(43,8),
            (60,12),(43,16),(30,16),(17,20),(19,15),(13,16)], '#ddc18c',ink,1.4)
    c.poly([(13,12),(28,10),(42,10),(60,12),(42,13),(27,13)], '#f5dfae',None)
    c.poly([(12,13),(28,14),(43,15),(60,12),(43,16),(28,16),(17,20),(19,15)], '#b18b59',None)
    c.line([(21,9),(19,12),(21,15)],ink,1.1)
    c.line([(28,9),(26,12),(28,15)],'#876044',1.1)
    return c.finish()


def render(out_dir, **opts):
    del opts
    Path(out_dir).mkdir(parents=True,exist_ok=True)
    out = build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                      out_dir=Path(out_dir),frame_size=FRAME_SIZE,
                      auto_crop=True,crop_margin=2,actor_metadata=ACTOR_METADATA)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]
