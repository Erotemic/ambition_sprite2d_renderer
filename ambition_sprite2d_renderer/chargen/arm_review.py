"""Sample actual projected arm/face silhouettes, independently of 3D IK.

This diagnostic intentionally includes naturally occluded parts. A positive
intersection is not proof of physical collision: a hand can be behind the
head, or deliberately touch glasses. For an authored no-face-overlap clip,
require zero overlap at the chosen sample phases. Unlike joint distances,
these masks include bespoke SVG artwork, wrist pivots, and part scaling.
"""
from __future__ import annotations

import numpy as np

from .motion_review import render_visible
from .projection_review import only_parts


def head_arm_overlap(doc, clip, phase, *, scale=2, threshold=128):
    """Overlapping opaque pixels for each arm and its hand, before occlusion."""
    solved=doc.solve(clip,phase)
    def mask(predicate):
        with only_parts(doc,predicate):
            im=render_visible(doc,clip,phase,scale=scale,solved=solved)
        return np.asarray(im.getchannel('A'))>=threshold
    # The upper neck belongs to the head bone but is not facial artwork.
    head=mask(lambda p:p['bone']=='head' and not p['name'].startswith('neck'))
    result={}
    for side in ('near','far'):
        names=(side+'_arm_u',side+'_arm_l',side+'_arm_hand',side+'_grip')
        arm=mask(lambda p:p['bone'] in names)
        hand=mask(lambda p:p['bone'] in names[2:])
        result[side]={'arm_head_px':int(np.count_nonzero(head & arm)),
                      'hand_head_px':int(np.count_nonzero(head & hand))}
    return result


def audit_clip(docs, clip, *, frames=64, scale=2):
    """Sample the published clip, including between-frame interpolation."""
    from .motion_review import phase_times
    rows=[]
    for view,doc in docs.items():
        for phase in phase_times(frames,bool(doc.clips[clip]['loop'])):
            rows.append({'view':view,'phase':phase,
                         **head_arm_overlap(doc,clip,phase,scale=scale)})
    return rows


def main(argv=None):
    import argparse
    import json
    from pathlib import Path
    from .rig import find_rigs
    from ..authoring.rigdoc import RigDocument
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rig_dir',type=Path)
    p.add_argument('clip')
    p.add_argument('output',type=Path)
    p.add_argument('--frames',type=int,default=64)
    p.add_argument('--scale',type=int,default=2)
    p.add_argument('--require-clear',action='store_true',
                   help='fail if any projected head/arm overlap; only for no-contact clips')
    a=p.parse_args(argv)
    docs={v:RigDocument.load(path) for v,path in find_rigs(a.rig_dir).items()}
    if not docs:p.error('no directional rigs found')
    rows=audit_clip(docs,a.clip,frames=a.frames,scale=a.scale)
    a.output.write_text(json.dumps(rows,indent=2)+'\n')
    failed=sum(any(r[s]['arm_head_px'] for s in ('near','far')) for r in rows)
    print(f'{a.clip}: {failed}/{len(rows)} pose/views have projected arm/head overlap')
    return int(a.require_clear and failed>0)


if __name__=='__main__':
    raise SystemExit(main())
