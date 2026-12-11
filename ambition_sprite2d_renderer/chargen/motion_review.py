"""Review native part clips at a common phase and scale.

This tool does not modify rigs or generate runtime animation. It reads the
same solved transforms, visibility channels, and art as the rig compositor.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..authoring.rigdoc import RigDocument, part_channel_opacity, part_visible
from .projection_review import only_parts, skirt_coverage, skeleton_overlay
from .drape import SKIRT_BONE
from .rig import find_rigs

BG = '#f0edf3'
INK = '#252034'


def phase_times(count, loop):
    if count < 2:
        raise ValueError('review needs at least two samples')
    return [i / (count if loop else count-1) for i in range(count)]


def render_visible(doc, clip, phase, *, scale, solved=None, padding=None):
    """Do not rasterize the invisible face/wardrobe alternatives."""
    solved = doc.solve(clip, phase) if solved is None else solved
    _, params = solved
    with only_parts(doc, lambda p: part_visible(p, doc.features) and
                    part_channel_opacity(p, params) > .01):
        return doc.render_at(clip, phase, scale=scale, supersample=1, solved=solved, padding=padding)


def _font(size, bold=False):
    path = Path('/usr/share/fonts/truetype/dejavu') / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def review_clip(docs, clip, *, scale=2, count=None, skeleton=False, coverage=False):
    records = [d.clips[clip] for d in docs.values()]
    loop = bool(records[0]['loop'])
    if any(bool(c['loop']) != loop for c in records):
        raise ValueError(f'{clip}: inconsistent loop flags')
    n = max(int(c['frames']) for c in records) if count is None else count
    times = phase_times(n, loop)
    # Render all samples first. Crop every view and every sample to one
    # common union relative to the root/floor. Never fit each pose to its
    # own bounds: that would turn a jump or crouch into apparent resizing.
    rendered=[];report=[];bounds=[]
    for t in times:
        row=[]
        for view,doc in docs.items():
            solved=doc.solve(clip,t)
            # Overscan before compositing: a hand or effect outside the
            # logical frame must not disappear before we measure its bounds.
            pad_base=max(int(doc.frame['width']),int(doc.frame['height']))//2
            pad_px=pad_base*scale
            img=render_visible(doc,clip,t,scale=scale,solved=solved,padding=pad_base)
            if skeleton:
                img=skeleton_overlay(img,doc,clip,t,scale=scale,offset=(pad_px,pad_px))
            if coverage and SKIRT_BONE in solved[0]:
                leak,area=skirt_coverage(doc,clip,t,scale=scale)
                if skeleton:
                    arr=np.array(img);arr[np.pad(leak,pad_px)]=(255,35,138,255);img=Image.fromarray(arr)
                report.append({'view':view,'phase':t,'exposed_area_base_px2':area})
            anchor=(pad_px+round(float(doc.frame.get('center_x',doc.frame['width']/2))*scale),
                    pad_px+round(float(doc.frame.get('ground_y',doc.frame['height']))*scale))
            box=img.getchannel('A').getbbox()
            if box:
                if box[0]==0 or box[1]==0 or box[2]==img.width or box[3]==img.height:
                    raise ValueError(f'{clip} {view}: review reached overscan boundary')
                bounds.append((box[0]-anchor[0],box[1]-anchor[1],box[2]-anchor[0],box[3]-anchor[1]))
            row.append((img,anchor))
        rendered.append(row)
    if not bounds:raise ValueError(f'{clip}: no visible art')
    margin=max(6,3*scale)
    # Give both sides the SAME radius around the simulation anchor. An
    # asymmetric spell, weapon or gesture may enlarge a cell, but must not
    # shift the actor away from the center or change its scale.
    radius=max(max(-b[0],b[2]) for b in bounds)+margin
    x0,x1=-radius,radius
    y0=min(0,min(b[1] for b in bounds))-margin
    y1=max(0,max(b[3] for b in bounds))+margin
    w,h=x1-x0,y1-y0
    pad=12;title=48
    # Expose the root position in review metadata for reproducible framing.
    font=_font(13,True);heading=_font(16,True)
    frames=[]
    for i,(t,row) in enumerate(zip(times,rendered)):
        sheet=Image.new('RGBA',(2*pad+len(docs)*w,title+h+pad),BG)
        d=ImageDraw.Draw(sheet)
        d.text((pad,6),f'{clip} | {i+1}/{n} | phase {t:.3f}',font=heading,fill=INK)
        for col,(view,(img,anchor)) in enumerate(zip(docs,row)):
            crop=img.crop((anchor[0]+x0,anchor[1]+y0,anchor[0]+x1,anchor[1]+y1))
            sheet.alpha_composite(crop,(pad+col*w,title))
            d.text((pad+col*w+w//2,title-5),view.replace('_',' '),font=font,fill=INK,anchor='mb')
        frames.append(sheet.convert('RGB'))
    duration=int(records[0]['frames'])*int(records[0]['duration_ms'])
    # A non-looping clip includes its terminal pose. The GIF plays once;
    # no synthetic wrap or extra keyframes are added to the source clip.
    delay=max(20,round(duration/n/10)*10)
    return frames, {'clip':clip,'loop':loop,'samples':times,'sample_delay_ms':delay,
                    'view_durations_ms':{v:int(d.clips[clip]['frames'])*int(d.clips[clip]['duration_ms']) for v,d in docs.items()},
                    'anchor_in_cell_px':[-x0,-y0], 'cell_size_px':[w,h],
                    'coverage':report}


def write_review(docs, clips, output, *, scale=2, count=None, skeleton=False, coverage=False):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    reports=[]
    for clip in clips:
        frames,report=review_clip(docs,clip,scale=scale,count=count,skeleton=skeleton,coverage=coverage)
        opts={'loop':0} if report['loop'] else {}
        frames[0].save(output/f'{clip}.gif',save_all=True,append_images=frames[1:],
                       duration=report['sample_delay_ms'],disposal=2,**opts)
        # Four phases as a compact still review; the GIF contains every sample.
        idx=sorted(set(round(i*(len(frames)-1)/3) for i in range(4)))
        w,h=frames[0].size
        sheet=Image.new('RGB',(w*2,h*2),BG)
        for i,j in enumerate(idx):sheet.paste(frames[j],((i%2)*w,(i//2)*h))
        sheet.save(output/f'{clip}.png')
        reports.append(report)
        print(f'{clip}: {len(frames)} phases x {len(docs)} views',flush=True)
    (output/'review.json').write_text(json.dumps(reports,indent=2)+'\n')
    return reports


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rig_dir',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',default=['front','front_3q','side','back'])
    p.add_argument('--clips',nargs='+',default=['idle','talk','walk','run','crouch','jump'])
    p.add_argument('--frames',type=int,help='fixed number of phases; default: largest native frame count')
    p.add_argument('--scale',type=int,default=2)
    p.add_argument('--mirrored',action='store_true');p.add_argument('--skeleton',action='store_true')
    p.add_argument('--coverage',action='store_true')
    a=p.parse_args(argv)
    if a.scale<1 or (a.frames is not None and a.frames<2):p.error('invalid scale or sample count')
    paths=find_rigs(a.rig_dir,mirrored=a.mirrored)
    missing=set(a.views)-set(paths)
    if missing:p.error('missing rig views: '+', '.join(sorted(missing)))
    docs={v:RigDocument.load(paths[v]) for v in a.views}
    for v,d in docs.items():
        missing=set(a.clips)-set(d.clips)
        if missing:p.error(f'{v}: missing clips '+', '.join(sorted(missing)))
    write_review(docs,a.clips,a.output,scale=a.scale,count=a.frames,skeleton=a.skeleton,coverage=a.coverage)


if __name__=='__main__':main()
