"""Export the experimental wardrobe rows as one standard runtime part table.

This is not canonical publication/registration. It writes the normal RON
part table and atlas pages plus an authoring row-selection record. No new
runtime part or animation format is introduced.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ...authoring.part_flipbook import build_rig_flipbook, LOCOMOTION_LOOPS, TWEEN_SMOOTH_POSE
from ...authoring.rigdoc import RigDocument, part_channel_opacity, part_visible
from ...chargen.projection_review import only_parts
from ...chargen.rig import find_rigs
from ...chargen.sheets import RiggedCharacter
from . import hood_wardrobe as hw


def export(rig_dir, output, *, selected=None, mirrored=True):
    paths=find_rigs(Path(rig_dir));opposite=find_rigs(Path(rig_dir),mirrored=True) if mirrored else {}
    if not paths:
        raise ValueError('no wardrobe rigs')
    sample=RigDocument.load(next(iter(paths.values())))
    record=sample.data['chargen']['wardrobe_motion']
    layout=hw.layout(tuple(record['rows']['up']),initial=record['default'])
    if record!=layout.record():raise ValueError('unexpected wardrobe row graph')
    motion_by_row={row:motion for bank in record['rows'].values() for motion,row in bank.items()}
    all_rows=[*motion_by_row,*record['actions']]
    selected=list(all_rows if selected is None else selected)
    if not set(selected)<=set(all_rows):raise ValueError('unknown wardrobe rows')
    if mirrored and set(opposite)!=set(paths):raise ValueError('missing opposite-facing rig(s)')
    rc=RiggedCharacter(paths,selected,mirrored=opposite or None)
    for doc in (*rc.docs.values(),*rc.mirrored_docs.values()):
        if doc.data['chargen'].get('wardrobe_motion')!=record:
            raise ValueError('inconsistent wardrobe rigs')
    rows=rc.rows();twins=rc.mirror_of()
    # A wardrobe alias is the same locomotion, not a new timing policy.
    # Hood transitions step their art: never interpolate different cloth
    # stages or crossfade endpoint banks in the published part frames.
    tweens={row:TWEEN_SMOOTH_POSE for row,_,_ in rows
            if motion_by_row.get(twins.get(row,row)) in LOCOMOTION_LOOPS}
    fr=sample.frame;scale=int(fr.get('render_scale',1))
    feet=(float(fr['center_x'])*scale,float(fr['ground_y'])*scale)
    def render(row,index,count):
        # Standard row resolution, plant offsets, mirror handling, and
        # compositor seams. Avoid preparing invisible alternate rasters.
        canonical=twins.get(row,row)
        docs=rc.mirrored_docs if row in twins else rc.docs
        doc=docs[rc.views[canonical]]
        t=doc.frame_time(canonical,index,count)
        _,params=doc.solve(canonical,t)
        with only_parts(doc,lambda p:part_visible(p,doc.features) and part_channel_opacity(p,params)>.01):
            return rc.render_frame(row,index,count)
    fb=build_rig_flipbook('eve_mesh_wardrobe',rows,render,None,feet,rc.frame_size(),
                          tween_rows=tweens,paint=False,
                          geometry_tracks=('head','near_hand','far_hand','near_foot','far_foot'),
                          pose_tracks=('near_foot','far_foot'))
    fb.row_looping={row:bool(rc.docs[rc.views[twins.get(row,row)]].clips[twins.get(row,row)]['loop'])
                    for row,_,_ in rows}
    output=Path(output);written=fb.write(output)
    # An export of selected rows is for smoke testing only, not a complete
    # wardrobe. Keep this explicit instead of promising missing rows.
    manifest={**record,'complete':set(selected)==set(all_rows),
              'published_rows':[name for name,_,_ in rows], 'mirror_of':twins}
    (output/'wardrobe_rows.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'{len(fb.parts)} shared parts, {len(fb.clips)} rows; {written["ron"]}')
    return written


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rig_dir',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--rows',nargs='+',help='optional subset for a non-canonical smoke export')
    p.add_argument('--no-mirror',action='store_true')
    a=p.parse_args(argv);export(a.rig_dir,a.output,selected=a.rows,mirrored=not a.no_mirror)


if __name__=='__main__':main()
