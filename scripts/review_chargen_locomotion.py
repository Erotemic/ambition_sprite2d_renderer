#!/usr/bin/env python3
"""Optional review of common platformer clips on the actual articulated rig.

Run with PYTHONPATH=. from the sprite authoring submodule. No game assets
are published. Native resvg is preferred by the normal RigDocument renderer;
CairoSVG is its optional review fallback.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.chargen import motion
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.rig import character_svg, draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.targets.characters.fia import fia_clips, load_spec

GROUPS = {
    'stride': ('run', 'dash', 'dash_startup', 'run_stop'),
    'air': ('jump_squat', 'jump', 'fall', 'land', 'land_light', 'land_hard'),
    'extra': ('double_jump', 'skid', 'wall_jump'),
}


def previous_module(path, name):
    spec = importlib.util.spec_from_file_location('ambition_sprite2d_renderer.chargen.' + name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def character(name):
    if name == 'fia':
        return load_spec('fia')
    base = {'female': 'average_female', 'male': 'average_male', 'crew': 'heavy_male'}[name]
    return generate(base, 13, {
        'family': 'crew' if name == 'crew' else 'cast',
        'body': {'bust_profile': 'natural', 'bust': .55 if name == 'female' else 0.},
        'hair': {'style': 'bun' if name == 'female' else 'short', 'facial': 'none'},
        'outfit': {'top': 'tshirt', 'top_fit': 'fitted', 'neckline': 'crew', 'sleeves': 'short',
                   'outer': 'none', 'bottom': 'trousers', 'shoes': 'boots', 'hat': 'none', 'accessories': [],
                   'top_color': '#839c9f', 'bottom_color': '#69503c'},
    })


def font(size, bold=False):
    try:
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf', size)
    except OSError:
        return ImageFont.load_default()


def sheet(rows, path, title):
    label_w, cw, ch = 150, 200, 300
    n = max(len(images) for _, images in rows)
    img = Image.new('RGB', (label_w+cw*n+12, 64+ch*len(rows)), '#e7e8e9')
    d = ImageDraw.Draw(img)
    d.text((14, 10), title, font=font(24, True), fill='#242830')
    d.text((14, 40), 'Articulated rig frames | common scale | line = idle floor', font=font(15), fill='#505761')
    for j, (label, images) in enumerate(rows):
        y = 64+j*ch
        d.line((12,y,img.width-12,y),fill='#c6c9cc')
        d.multiline_text((14,y+14),label,font=font(16,True),fill='#333a42',spacing=4)
        for i, (source, gy) in enumerate(images):
            x = label_w+i*cw
            ground = y+ch-20
            left = source.width//2-cw//2
            top = int(gy)-(ch-20-4)
            cell = source.crop((left, top, left+cw, top+ch-4))
            d.line((x+4, ground, x+cw-4, ground),fill='#b7bbc0')
            img.paste(cell, (x,y+4),cell)
            d.text((x+6,y+6), str(i+1),font=font(11),fill='#666d75')
    img.save(path)


def review(name, view_key, out, groups, old=None, old_pose=None):
    spec = character(name)
    view = VIEW_BY_KEY[view_key]
    fig, (dv,) = draw_views(spec, [view])
    svg = out/f'{name}_{view_key}.svg'
    svg.write_text(character_svg(spec,[view]),encoding='utf8')
    path = out/f'{name}_{view_key}.rig.json'
    raw = view_document(spec, fig, dv, svg, out)
    names = ['idle', *dict.fromkeys(c for group in groups for c in GROUPS[group])]
    build = fia_clips if name == 'fia' else motion.library_clips
    clips = build(fig, view, raw, names=names)
    if old is not None:
        if old_pose is not None:
            old.blend = old_pose.blend
        with patch.object(motion,'build_library',old.build_library), patch.object(motion,'pose_at',old.pose_at):
            before = build(fig, view, raw, names=names)
        clips.update({'previous_'+k:v for k,v in before.items() if k!='idle'})
    raw['clips'] = clips
    raw['frame'].update(render_scale=2, supersample=1)
    plant = raw['frame'].setdefault('plant', {})
    if old:
        plant.update({'previous_'+k:v for k,v in list(plant.items())})
    doc = RigDocument(raw, source_path=path)
    ground = doc.render_at('idle',0.).getbbox()[3]
    for group in groups:
        rows = []
        for key in GROUPS[group]:
            for prev in ([True, False] if old else [False]):
                clip = ('previous_' if prev else '')+key
                n = int(clips[clip]['frames'])
                inds = [round(i*(n-1)/7) for i in range(8)] if n > 8 else list(range(n))
                times = [doc.frame_time(clip,i,n) for i in range(n)]
                offsets = doc.plant_offsets(clip,times)
                images = [doc.render_planted(clip,times[i],offsets[i]) for i in inds]
                rows.append((key.replace('_',' ')+'\n'+('Previous' if prev else 'Revised'),[(im,ground) for im in images]))
                if not prev and key in ('run','dash','jump','fall','land'):
                    frames = []
                    for i in range(n):
                        im = doc.render_planted(clip,times[i],offsets[i])
                        im = im.crop((im.width//2-100, int(ground)-280, im.width//2+100, int(ground)+18))
                        bg = Image.new('RGBA',im.size,'#e7e8e9')
                        ImageDraw.Draw(bg).line((4,280,bg.width-4,280),fill='#b7bbc0')
                        bg.alpha_composite(im)
                        frames.append(bg.convert('RGB'))
                    frames[0].save(out/f'{name}_{view_key}_{key}.gif',save_all=True,append_images=frames[1:],
                                   duration=int(clips[clip]['duration_ms']),loop=0,disposal=2)
            print(name,view_key,key,flush=True)
        sheet(rows,out/f'{name}_{view_key}_{group}.png',f'{name.title()} / {view_key.replace("_", " ")} / {group}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('outdir',type=Path)
    p.add_argument('--character',choices=('female','male','crew','fia'),action='append')
    p.add_argument('--view',choices=('front','front_3q','side','back_3q','back'),action='append')
    p.add_argument('--group',choices=tuple(GROUPS),action='append')
    p.add_argument('--previous-motion',type=Path)
    p.add_argument('--previous-pose',type=Path)
    a = p.parse_args()
    a.outdir.mkdir(parents=True,exist_ok=True)
    old = previous_module(a.previous_motion,'motion_previous') if a.previous_motion else None
    old_pose = previous_module(a.previous_pose,'pose_previous') if a.previous_pose else None
    for name in a.character or ['female','fia']:
        for view in a.view or ['side']:
            review(name,view,a.outdir,a.group or ['stride','air'],old,old_pose)


if __name__=='__main__':
    main()
