"""Eve's first real chargen rig, with the mesh sculpt as head art.

Opt-in authoring target. Does not replace or publish the production Eve.
The torso, hands, feet, drape, skeleton and clips are standard chargen.
The head is authored once in 3D, projected to vector parts in each view.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw

from ...chargen import extras, face, mantle, rig
from ...chargen.spec import CharacterSpec, Body, Face, Hair, Outfit, Palette
from ...chargen.drawkit import Part
from ...chargen.geometry import VIEWS
from . import eve
from .rig_art import HeadFrame


# 150 cm versus the taller sister's planned 174 cm. The shared chargen
# centimetre scale takes the place of the experimental body's unit scale.
def character_spec():
    return CharacterSpec(name='Eve Mesh Chargen',base='average_female',family='crew',
        body=Body(height_cm=150,head=.185,shoulders=1.03,chest=1.15,waist=1.23,
                  hips=1.24,belly=.25,bust=.72,bust_profile='natural',legs=.93,
                  arms=.94,neck=.80,limbs=1.02,open_hand_roll="natural"),
        face=Face(jaw='round',eye_shape='round'),hair=Hair(style='curly'),
        palette=Palette(skin='#f6c7ab',hair='#512a2b',eyes='#3087c7'),
        outfit=Outfit(top='shirt',top_color='#773c84',top_fit='fitted',neckline='crew',
                      bottom='long_skirt',bottom_color='#773c84',bottom_drape='hanging',
                      bottom_flare=.54,bottom_hem_band=.065,sleeve_joint_ink='soft',shoes='boots',
                      shoe_color='#4b2c31',accessories=['belt'],accent_color='#c082b8'))


def facial_art(expression, region, *, size=720, blink=False):
    """Eve's authored eye and lip shapes driven by the chargen Expression.

    The geometry of the cranium and the hood is independent of acting.
    All widths below are model-space units; the surface ink painter preserves
    them as view-independent strokes. Visemes use the normal face.with_viseme.
    """
    e=expression
    image=Image.new('RGBA',(size,size)); marks=[]
    def p(x,y):return ((x+.5)*size,y*size)
    def oval(d,x,y,rx,ry,color):d.ellipse([p(x-rx,y-ry),p(x+rx,y+ry)],fill=color)
    d=ImageDraw.Draw(image)
    if region=='fixed':
        oval(d,-.183,.556,.010,.011,(76,42,43,255))
        marks.append(([(-.034,.553),(-.012,.566),(.004,.566)],eve.SKIN_LINE,.016))
    elif region in ('eyes','brows'):
        for s in (-1,1):
            def mirror(points):return [(s*.95*x,y) for x,y in points]
            if region=='brows':
                brow=[(.073,.367),(.121,.344),(.175,.347),(.224,.373)]
                brow=[(x,y-.032*e.brow_raise-.026*(e.brow_inner*(1-i/3)+e.brow_outer*i/3))
                      for i,(x,y) in enumerate(brow)]
                marks.append((mirror(brow),eve.BROW,.024))
                continue
            top=[(.067,.465),(.090,.430),(.134,.409),(.183,.413),(.225,.435),(.245,.468)]
            bot=[(.227,.495),(.192,.517),(.151,.523),(.104,.508),(.077,.487),(.067,.465)]
            # Close/open the lids around fixed corners. The iris moves and
            # is clipped by the changing aperture rather than rescaling it.
            top=[(x,y+(.465-y)*max(-.45,min(.85,e.lid))) for x,y in top]
            bot=[(x,y-(y-.465)*min(.82,max(0.,e.squint))) for x,y in bot]
            if blink:
                marks.append((mirror([(.067,.465),(.109,.479),(.155,.483),(.206,.478),(.245,.468)]),eve.LASH,.022))
                continue
            ap=Image.new('L',image.size);ImageDraw.Draw(ap).polygon([p(*q) for q in mirror(top+bot)],fill=255)
            layer=Image.new('RGBA',image.size,(255,245,228,255));ld=ImageDraw.Draw(layer)
            cx=s*.147+.023*e.gaze[0];cy=.466-.021*e.gaze[1]
            oval(ld,cx,cy,.042,.052,(31,72,130,255))
            oval(ld,cx,cy+.005,.034,.043,(48,135,199,255))
            oval(ld,cx,cy-.004,.024*e.pupil,.036*e.pupil,(25,29,57,255))
            oval(ld,cx-.013,cy-.022,.012,.015,(255,250,237,255))
            oval(ld,cx+.016,cy+.025,.006,.007,(163,222,243,255))
            layer.putalpha(ap);image.alpha_composite(layer)
            marks.extend([(mirror(top),eve.LASH,.023),
                          (mirror([top[-2],top[-1],(.253,top[-1][1]-.020)]),eve.LASH,.020),
                          (mirror(bot[:-1]),(151,93,84),.007)])
    elif region=='mouth':
        half=.061*(1+e.wide-.35*e.round)
        y=.650; smile=.010+.019*e.smile
        left=(-half,y-smile+.007*e.skew);right=(half,y-smile-.007*e.skew)
        top=[left,(-half*.42,y+.002),(half*.42,y+.002),right]
        if e.open>.055:
            drop=.065*e.open
            bottom=[right,(half*.68,y+drop*.78),(0.,y+drop),(-half*.68,y+drop*.78),left]
            shape=top+bottom[1:]
            d.polygon([p(*q) for q in shape],fill=(106,38,49,255))
            if e.teeth>.12:
                teeth=[left,(-half*.42,y+.004),(half*.42,y+.004),right,
                       (half*.72,y+drop*.34),(-half*.72,y+drop*.34)]
                d.polygon([p(*q) for q in teeth],fill=(255,239,217,255))
            marks.append((shape+[shape[0]],eve.LIP,.012))
        else:
            marks.append((top,eve.LIP,.017))
            marks.append(([(-.020,y+.022),(.017,y+.020)],(203,125,112),.008))
    else:raise ValueError(region)
    return np.asarray(image),marks


@lru_cache(maxsize=12)
def head_frame(yaw,pitch):
    return HeadFrame(eve.head_scene(),eve.PAL,eve.INK,yaw=yaw,pitch=pitch,
                     skin=eve.SKIN,hair_materials=(eve.HAIR,eve.LOCK))


@lru_cache(maxsize=12)
def head_layers(yaw,pitch,profile):
    frame=head_frame(yaw,pitch)
    expressions=face.expression_palette(profile)
    neutral=expressions['neutral']
    base=frame.base.copy();base.alpha_composite(frame.layer(*facial_art(neutral,'fixed')))
    result=[('head',50.,base,None,None)]
    if abs(yaw)>100 and abs(yaw)<260:
        return result
    eye_union=np.zeros((frame.size,frame.size),bool)
    for name,e in expressions.items():
        for region,make_name,z in [('eyes',face.eyes_part,54.2),('brows',face.brows_part,54.3)]:
            layer=frame.layer(*facial_art(e,region));part=make_name(name)
            if region=='eyes':eye_union |= np.asarray(layer.getchannel('A'))>0
            result.append((part,z,layer,part+'_vis',int(name=='neutral')))
    for name in face.TALKING:
        for vis in face.VISEMES:
            part=face.mouth_part(name,vis)
            layer=frame.layer(*facial_art(face.with_viseme(expressions[name],vis),'mouth'))
            result.append((part,54.6,layer,part+'_vis',int((name,vis)==('neutral','rest'))))
    # A blink replaces just the visible eye area with the head's existing
    # skin plane, then paints the closed lids. It never masks brows or hair.
    cover=np.asarray(base).copy();cover[:,:,3]=eye_union.astype(np.uint8)*255
    layer=Image.fromarray(cover);layer.alpha_composite(frame.layer(*facial_art(neutral,'eyes',blink=True)))
    result.append(('face_blink',55.9,layer,'face_blink_vis',0))
    return result


def head_parts(ctx,parts,joints):
    view=ctx.view
    yaw=-view.yaw if view.mirrored else view.yaw
    frame=head_frame(yaw,view.pitch)
    # Bare sculpt height, not hood extent. Place the chin at the neck
    # pivot plus the original chargen chin offset. This retains neck overlap.
    ys=frame.mesh.vertices[:,1]; model_height=ys.max()-ys.min()
    scale_cm=ctx.fig.hh/model_height
    anchor_y=ys.max()+(ctx.fig.joints['neck'][1]-ctx.fig.chin)/scale_cm
    for name,z,img,channel,default in head_layers(yaw,view.pitch,ctx.fig.spec.face.expression_profile):
        if img.getbbox() is None:continue
        art=frame.svg(img,ctx,anchor_y=anchor_y,scale_cm=scale_cm,mirror=view.mirrored)
        if art.xml:
            parts.append(Part(name,'head',z,[art],name.replace('_',' '),channel,default))
    return parts


def garment_parts(ctx,zmap):
    return mantle.parts(ctx,zmap,mantle.Mantle())


def using_art():
    return extras.using(garment_parts,head=head_parts)


def write(out_dir,*,rigs=True,clips=('idle','walk','talk','interact','think'),projection='readable',views=VIEWS,include_mirror=True):
    spec=character_spec();out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    from functools import partial
    from ...chargen import limb_projection
    if projection not in limb_projection.MODES:raise ValueError(projection)
    views=tuple(views)
    demand={v.key:tuple(clips) for v in views} if rigs else None
    callback=None if projection=='legacy' else partial(limb_projection.compile_clips,mode=projection)
    with using_art():
        files=rig.write_character(spec,out_dir,rigs=rigs,include_mirror=False,clips_by_view=demand,clips=callback)
        # The beauty mark and swept curls are handed. Do not use one_sided
        # spec heuristics for independently supplied head art.
        if not include_mirror:
            if rigs and callback:limb_projection.prepare_art(files.svg_path,files.rigs,mode=projection)
            return files
        views=rig.mirrored_views(views)
        drawn=rig.draw_views(spec,views)
        svg=out_dir/'eve_mesh_chargen.mirrored.svg'
        svg.write_text(rig.character_svg(spec,views,drawn=drawn),encoding='utf8')
        if rigs:
            files.mirrored_rigs.update(rig.build_rigs(spec,svg,out_dir,views,
                                                       clips_of=files.rigs,drawn=drawn))
    if rigs and callback:
        limb_projection.prepare_art(files.svg_path,files.rigs,mode=projection)
        limb_projection.prepare_art(svg,files.mirrored_rigs,mode=projection)
    return files


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--svg-only',action='store_true')
    parser.add_argument('--clips',nargs='+',default=['idle','walk','talk','interact','think'])
    parser.add_argument('--projection',choices=('legacy','direct','readable'),default='readable')
    parser.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    parser.add_argument('--no-mirror',action='store_true')
    args=parser.parse_args(argv);files=write(args.output,rigs=not args.svg_only,clips=args.clips,projection=args.projection,views=[v for v in VIEWS if v.key in args.views],include_mirror=not args.no_mirror)
    print(files.svg_path)
    for paths in (files.rigs,files.mirrored_rigs):
        for path in paths.values():print(path)


if __name__=='__main__':main()
