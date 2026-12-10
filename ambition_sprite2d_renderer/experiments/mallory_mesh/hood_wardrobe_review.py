"""Review a wardrobe session, retaining state between native animation rows.

Every direction is loaded once. Changing motion or hood state does not load
another document, change a spec, or substitute a flattened character image.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

from ...authoring.rigdoc import RigDocument, part_channel_opacity
from ...chargen import wardrobe_motion as wm
from ...chargen.motion_review import BG, INK, _font, phase_times, render_visible
from ...chargen.rig import find_rigs
from . import hood_motion, hood_wardrobe as hw


def session(layout):
    """A reproducible preview session using the authored state/row graph."""
    player=wm.ReviewState(layout)
    # Always demonstrate the opposite state and then return to the initial one.
    other=next(s for s in layout.states if s!=player.state)
    def motion(name,count):
        return (name,player.row(name),player.state,count,None)
    def action(target):
        row=player.request(target)
        step=('transition',row,player.state,16,target)
        player.finish(row)
        return step
    steps=[motion('idle',6),action(other),motion('idle',6)]
    for name in ('walk','talk','run','crouch','jump'):
        if name in layout.motions:
            steps.append(motion(name,8))
    steps.extend([action(layout.default),motion('idle',6)])
    if 'talk' in layout.motions:steps.append(motion('talk',8))
    return steps


def verify_sample(doc,row,t):
    """Check actual part visibility, including the native facial alternatives."""
    w,p=doc.solve(row,t)
    visible=[part['name'] for part in doc.parts if part_channel_opacity(part,p)>.01]
    bases=[]
    for s in hw.STATES:
        prefix=wm.bank_prefix(hw.SLOT,s)
        if prefix+'head' in visible:bases.append(s)
        # No facial overlays from an inactive bank, even during a transition.
        elif any(n.startswith(prefix) for n in visible):
            raise AssertionError(f'{row}@{t}: inactive {s} head art visible')
    for i in range(1,hood_motion.STAGES-1):
        if f'hood_stage_{i}_head' in visible:bases.append(i)
    if len(bases)!=1:
        raise AssertionError(f'{row}@{t}: expected one head, got {bases}')
    if ('hood_folded' in visible)!=(bases==['down']):
        raise AssertionError(f'{row}@{t}: folded hood disagrees with the selected head')
    if ('hood_nape' in visible)==(bases==['down']):
        raise AssertionError(f'{row}@{t}: raised nape disagrees with the selected head')
    return (w,p),bases[0]


def review(rig_dir,output,views,*,scale=3,mirrored=False):
    paths=find_rigs(Path(rig_dir),mirrored=mirrored)
    docs={v:RigDocument.load(paths[v]) for v in views}
    record=next(iter(docs.values())).data['chargen']['wardrobe_motion']
    layout=hw.layout(tuple(record['rows']['up']),initial=record['default'])
    if record!=layout.record() or any(d.data['chargen']['wardrobe_motion']!=record for d in docs.values()):
        raise ValueError('inconsistent wardrobe graph across directional rigs')
    steps=session(layout)
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    timeline=[];bounds=[]
    for name,row,state,count,target in steps:
        start=len(timeline)
        clip=next(iter(docs.values())).clips[row]
        phases=phase_times(count,clip['loop'])
        delay=max(20,round(clip['frames']*clip['duration_ms']/count/10)*10)
        for phase in phases:
            images=[];stage=[]
            for view,d in docs.items():
                solved,selected=verify_sample(d,row,phase)
                stage.append(selected)
                # Mirrored rig geometry is authored in the same right-facing
                # cell; flip the actual draw for opposite-facing review.
                img=render_visible(d,row,phase,scale=scale,solved=solved)
                if mirrored:img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                ax=round(d.frame['center_x']*scale);ay=round(d.frame['ground_y']*scale)
                if mirrored:ax=img.width-ax
                box=img.getbbox()
                if box:bounds.append((box[0]-ax,box[1]-ay,box[2]-ax,box[3]-ay))
                images.append((img,ax,ay))
            if len(set(stage))!=1:
                raise AssertionError(f'{row}: directional wardrobe stages differ at phase {phase}')
            timeline.append((images,{'motion':name,'row':row,'source_state':state,'target_state':target,
                                     'phase':phase,'selected_head':stage[0],'delay_ms':delay}))
        print(f'{row}: {len(timeline)-start} phases x {len(docs)} directions',flush=True)
    margin=4*scale
    x0=min(b[0] for b in bounds)-margin;x1=max(b[2] for b in bounds)+margin
    y0=min(b[1] for b in bounds)-margin;y1=max(b[3] for b in bounds)+margin
    w,h=x1-x0,y1-y0;pad=12;title=52
    frames=[];report=[];labels=[]
    for images,item in timeline:
        canvas=Image.new('RGBA',(len(views)*w+2*pad,h+title+pad),BG)
        d=ImageDraw.Draw(canvas)
        state=item['selected_head']
        label=f"{item['row']}  |  hood {state if isinstance(state,str) else f'fold {state}'}"
        d.text((pad,6),label,fill=INK,font=_font(16,True))
        for i,(view,(img,ax,ay)) in enumerate(zip(views,images)):
            canvas.alpha_composite(img.crop((ax+x0,ay+y0,ax+x1,ay+y1)),(pad+i*w,title))
            d.text((pad+i*w+w//2,title-7),view.replace('_',' '),fill=INK,font=_font(13),anchor='mb')
        frames.append(canvas.convert('RGB'));report.append(item)
        labels.append(item['row'])
    frames[0].save(output/'wardrobe_session.gif',save_all=True,append_images=frames[1:],
                   duration=[x['delay_ms'] for x in report],loop=0,disposal=2)
    # One representative phase per clip occurrence, including the first idle
    # after each transition. Preserve the exact same crop in every row.
    groups=[]
    for i,label in enumerate(labels):
        if not groups or label!=labels[groups[-1][0]]:groups.append([])
        groups[-1].append(i)
    picks=[g[len(g)//2] for g in groups]
    fw,fh=frames[0].size
    sheet=Image.new('RGB',(fw,fh*len(picks)),BG)
    for i,j in enumerate(picks):sheet.paste(frames[j],(0,i*fh))
    sheet.save(output/'wardrobe_session.png')
    (output/'wardrobe_session.json').write_text(json.dumps({'wardrobe':record,'views':list(views),'samples':report},indent=2)+'\n')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rig_dir',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',default=['front','front_3q','side','back'])
    p.add_argument('--scale',type=int,default=3);p.add_argument('--mirrored',action='store_true')
    a=p.parse_args(argv)
    if a.scale<1:p.error('invalid scale')
    review(a.rig_dir,a.output,a.views,scale=a.scale,mirrored=a.mirrored)


if __name__=='__main__':main()
