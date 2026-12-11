"""Offline diagnostic for projected limb rigs, using their actual raster parts."""
from __future__ import annotations

import math
from contextlib import contextmanager

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .drape import SKIRT_BONE


@contextmanager
def only_parts(doc, predicate):
    original = doc.data['parts']
    doc.data['parts'] = [p for p in original if predicate(p)]
    try:
        yield
    finally:
        doc.data['parts'] = original


def skirt_coverage(doc, clip, t, *, scale=3):
    """Count painted leg pixels outside the skirt within its covered height.

    Compare the actual composited leg and cloth alpha with the same solved
    transforms, not a circle around a joint. The very top (waist/seat) and
    lower 10% (projected hem fringe) are intentionally excluded. A one base
    pixel tolerance avoids flagging antialias fringes. This is a sampled
    diagnostic, not a proof of coverage throughout the animation.
    """
    world, params = doc.solve(clip,t)
    if SKIRT_BONE not in world:
        raise ValueError('no waist-suspended skirt in rig')
    solved = world,params
    with only_parts(doc,lambda p:p['bone']==SKIRT_BONE):
        skirt=doc.render_at(clip,t,scale=scale,supersample=1,solved=solved).getchannel('A')
    with only_parts(doc,lambda p:'_leg_' in p['bone']):
        legs=doc.render_at(clip,t,scale=scale,supersample=1,solved=solved).getchannel('A')
    cloth=np.asarray(skirt)>127
    if not cloth.any():raise ValueError('no visible skirt part')
    bone=world[SKIRT_BONE];rest=next(p for p in doc.parts if p['bone']==SKIRT_BONE)
    a=math.radians(bone.angle-float(rest.get('rest_angle',0.)))
    Y,X=np.indices(cloth.shape,dtype=float)
    local_y=-(X-bone.origin[0]*scale)*math.sin(a)+(Y-bone.origin[1]*scale)*math.cos(a)
    y0,y1=np.min(local_y[cloth]),np.max(local_y[cloth]);span=y1-y0
    covered=(local_y>=y0+.10*span)&(local_y<=y1-.10*span)
    # Dilate the actual skirt silhouette by one base pixel for outline and
    # rounding uncertainty. No assumed anatomical radii enter the metric.
    generous=np.asarray(skirt.filter(ImageFilter.MaxFilter(2*scale+1)))>127
    leak=covered&(np.asarray(legs)>127)&~generous
    return leak, float(leak.sum())/(scale*scale)


def skeleton_overlay(image, doc, clip, t, *, scale, offset=(0,0)):
    """Overlay only the solved arm and leg chains; no guessed joints."""
    out=image.copy().convert('RGBA');d=ImageDraw.Draw(out)
    world,_=doc.solve(clip,t)
    for side,color in (('near','#28aebc'),('far','#f6b84c')):
        for names in (('arm_u','arm_l','arm_hand'),('leg_u','leg_l','leg_foot')):
            pts=[tuple(v*scale+o for v,o in zip(world[side+'_'+n].origin,offset)) for n in names]
            d.line(pts,fill=color,width=max(1,scale))
            r=max(2,scale)
            for x,y in pts:d.ellipse((x-r,y-r,x+r,y+r),fill=color,outline='#242034',width=1)
    return out


def main(argv=None):
    """Review selected frames of a generated rig without changing its art."""
    import argparse
    import json
    from pathlib import Path
    from ..authoring.rigdoc import RigDocument

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rig', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--clips', nargs='+', default=['talk', 'walk', 'run', 'crouch', 'jump'])
    parser.add_argument('--times', nargs='+', type=float, default=[.15, .35, .5, .75])
    parser.add_argument('--scale', type=int, default=3)
    args = parser.parse_args(argv)
    doc = RigDocument.load(args.rig)
    args.output.mkdir(parents=True, exist_ok=True)
    report = []
    for clip in args.clips:
        for t in args.times:
            img = doc.render_at(clip, t, scale=args.scale, supersample=1)
            leak, area = skirt_coverage(doc, clip, t, scale=args.scale)
            overlay = skeleton_overlay(img, doc, clip, t, scale=args.scale)
            pixels = np.array(overlay)
            pixels[leak] = (255, 30, 150, 255)
            path = args.output / f'{clip}-{t:.4f}.png'
            Image.fromarray(pixels).save(path)
            report.append({'clip': clip, 'time': t, 'exposed_area_base_px2': area})
    (args.output / 'coverage.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
