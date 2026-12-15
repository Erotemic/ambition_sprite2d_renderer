#!/usr/bin/env python3
"""Update the combat pose rows without changing SVG art or skeleton geometry.

Run in the sprite renderer checkout inside the game repository. The game move
files provide contact times. Other animation rows and art bindings stay intact.
"""
import json
from build_oiler_rig import _set_face
from oiler_caster_motion import caster_clips
from oiler_buff_brawler import brawler_clips
from ambition_sprite2d_renderer.targets.characters import oiler, oiler_buff


def main():
    for filename in ('oiler_side.rig.json','oiler_side_left.rig.json'):
        path=oiler.RIG_DIR/filename; doc=json.loads(path.read_text())
        clips,plants=caster_clips(doc,{n:(c,ms) for n,c,ms in oiler.BASE_ROWS})
        for row,(clip,face) in clips.items():
            doc['clips'][row]=clip;_set_face(clip['channels'],face)
        doc['frame']['plant'].update(plants)
        path.write_text(json.dumps(doc,indent=1)+'\n');print(path.name, list(clips))
    names=('special','special_air','special_up')
    for filename in ('oiler_side.rig.json','oiler_side_left.rig.json','oiler_three_quarter.rig.json','oiler_three_quarter_left.rig.json'):
        path=oiler_buff.RIG_DIR/filename; doc=json.loads(path.read_text())
        view='three_quarter' if 'three_quarter' in filename else 'side'
        clips,faces,plants=brawler_clips(doc,{n:c for n,c,ms in oiler_buff.BASE_ROWS},{n:ms for n,c,ms in oiler_buff.BASE_ROWS},view=view)
        changed=[]
        for row in names:
            if row not in clips:continue
            doc['clips'][row]=clips[row];_set_face(doc['clips'][row]['channels'],faces[row]);changed.append(row)
            if row in plants:doc['frame'].setdefault('plant',{})[row]=plants[row]
        if changed:path.write_text(json.dumps(doc,indent=1)+'\n');print(path.name,changed)


if __name__=='__main__':main()
