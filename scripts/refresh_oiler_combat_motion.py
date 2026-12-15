#!/usr/bin/env python3
"""Update the combat pose rows without changing SVG art or skeleton geometry.

Run in the sprite renderer checkout inside the game repository. The game move
files provide contact times. Other animation rows and art bindings stay intact.
"""
import json
from build_oiler_rig import _set_face, three_quarter_motion
from oiler_caster_motion import caster_clips
from oiler_buff_brawler import brawler_clips
from ambition_sprite2d_renderer.targets.characters import oiler, oiler_buff


def main():
    counts = {n:(c,ms) for n,c,ms in oiler.BASE_ROWS}
    views = ('side','side_left','three_quarter','three_quarter_left')
    for view in views:
        path = oiler.RIG_DIR / f'oiler_{view}.rig.json'
        doc = json.loads(path.read_text())
        oblique = view.startswith('three_quarter')
        if oblique:
            clips, plants = three_quarter_motion(doc)
            doc['clips'].update(clips)
            doc['frame'].setdefault('plant', {}).update(plants)
        clips, plants = caster_clips(doc, counts)
        for row,(clip,face) in clips.items():
            if not oblique or row in oiler.THREE_QUARTER_ROWS:
                doc['clips'][row] = clip
                _set_face(clip['channels'],face)
        doc['frame'].setdefault('plant', {}).update({r:v for r,v in plants.items() if r in doc['clips']})
        path.write_text(json.dumps(doc,indent=1)+'\n')
        print('Oiler',view, 'clips',len(doc['clips']))
    counts = {n:c for n,c,ms in oiler_buff.BASE_ROWS}
    times = {n:ms for n,c,ms in oiler_buff.BASE_ROWS}
    for view in views:
        path = oiler_buff.RIG_DIR / f'oiler_{view}.rig.json'
        doc = json.loads(path.read_text())
        oblique = view.startswith('three_quarter')
        if oblique:
            clips, plants = three_quarter_motion(doc)
            # Caster-specific rows must never replace the brawler's attacks.
            common = {r:v for r,v in clips.items() if r not in oiler_buff.BRAWLER_ROWS}
            doc['clips'].update(common)
            doc['frame'].setdefault('plant', {}).update({r:v for r,v in plants.items() if r in common})
        clips,faces,plants = brawler_clips(doc,counts,times,view='three_quarter' if oblique else 'side')
        for row,clip in clips.items():
            doc['clips'][row] = clip
            _set_face(clip['channels'],faces[row])
        doc['frame'].setdefault('plant', {}).update(plants)
        path.write_text(json.dumps(doc,indent=1)+'\n')
        print('Buff Oiler',view,'clips',len(doc['clips']))


if __name__=='__main__':main()
