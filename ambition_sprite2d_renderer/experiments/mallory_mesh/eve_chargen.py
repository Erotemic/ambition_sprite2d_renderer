"""Eve's first real chargen rig, with the mesh sculpt as head art.

Opt-in authoring target. Does not replace or publish the production Eve.
The torso, hands, feet, drape, skeleton and clips are standard chargen.
The head is authored once in 3D, projected to vector parts in each view.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from ...chargen import extras, face, hood as hood_art, mantle
from ...chargen.spec import CharacterSpec, Body, Face, Hair, Outfit, Palette
from ...chargen.geometry import VIEWS
from . import eve
from .rig_art import HeadFrame, facial_layers, append_head_parts, write_sculpted_character


# 150 cm versus the taller sister's planned 174 cm. The shared chargen
# centimetre scale takes the place of the experimental body's unit scale.
def character_spec(hood='up'):
    return CharacterSpec(name='Eve Mesh Chargen',base='average_female',family='crew',
        body=Body(height_cm=150,head=.185,shoulders=1.03,chest=1.15,waist=1.23,
                  hips=1.24,belly=.25,bust=.72,bust_profile='natural',legs=.93,
                  arms=.94,neck=.94,limbs=1.02,open_hand_roll="natural",rest_hand_style="graceful",rest_arm_splay=5.5),
        face=Face(jaw='round',eye_shape='round',construction='smooth'),hair=Hair(style='curly'),
        palette=Palette(skin='#f6c7ab',hair='#512a2b',eyes='#3087c7'),
        outfit=Outfit(hood=hood,top='shirt',top_color='#773c84',top_fit='fitted',neckline='scoop',
                      bottom='long_skirt',bottom_color='#773c84',bottom_drape='hanging',
                      bottom_flare=.50,bottom_cut="soft_flared",bottom_hem_band=.060,sleeve_joint_ink='continuous',shoes='boots',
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
                brow=[(x,y-.039*e.brow_raise-.038*(e.brow_inner*(1-i/3)+e.brow_outer*i/3)-s*.014*e.brow_skew)
                      for i,(x,y) in enumerate(brow)]
                marks.append((mirror(brow),eve.BROW,.024))
                continue
            top=[(.067,.465),(.090,.430),(.134,.409),(.183,.413),(.225,.435),(.245,.468)]
            bot=[(.227,.495),(.192,.517),(.151,.523),(.104,.508),(.077,.487),(.067,.465)]
            # Close/open the lids around fixed corners. The iris moves and
            # is clipped by the changing aperture rather than rescaling it.
            top=[(x,y+(.465-y)*max(-.5,min(.85,e.lid+s*.16*e.lid_skew))) for x,y in top]
            bot=[(x,y-(y-.465)*min(.82,max(0.,e.squint))) for x,y in bot]
            if blink:
                marks.append((mirror([(.067,.465),(.109,.479),(.155,.483),(.206,.478),(.245,.468)]),eve.LASH,.022))
                continue
            ap=Image.new('L',image.size);ImageDraw.Draw(ap).polygon([p(*q) for q in mirror(top+bot)],fill=255)
            layer=Image.new('RGBA',image.size,(255,245,228,255));ld=ImageDraw.Draw(layer)
            cx=s*.147+.033*e.gaze[0];cy=.466-.028*e.gaze[1]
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
        y=.650; smile=.005+.029*e.smile
        left=(-half,y-smile+.007*e.skew);right=(half,y-smile-.007*e.skew)
        top=[left,(-half*.42,y+.002-.009*e.round),(0.,y+.003-.012*e.round),(half*.42,y+.002-.009*e.round),right]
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
def head_frame(yaw,pitch,hood='up'):
    return HeadFrame(eve.head_scene(hood),eve.PAL,eve.INK,yaw=yaw,pitch=pitch,
                     skin=eve.SKIN,paint=eve.hair_paint, hair_materials=(eve.HAIR,eve.LOCK,eve.REAR_HAIR,eve.REAR_LOCK),
                     scale_fraction=.61 if hood!='up' else .77,
                     origin_fraction=(.5,.07 if hood!='up' else .055))


@lru_cache(maxsize=12)
def head_layers(yaw,pitch,profile,hood='up'):
    frame=head_frame(yaw,pitch,hood)
    layers=facial_layers(frame,yaw,face.expression_palette(profile),facial_art)
    name,z,base,channel,default=layers[0]
    if hood=='up':
        body,raised=frame.split_materials(base,(eve.HOOD,eve.HOOD_DARK,eve.HOOD_LIGHT,eve.CREAM))
        layers[:1]=[(name,z,body,channel,default),('hood_raised',z+.1,raised,None,None)]
    else:
        body,rear=frame.split_materials(base,(eve.REAR_HAIR,eve.REAR_LOCK))
        rear_z=51. if np.cos(np.deg2rad(yaw)) < -.15 else 8.
        layers[:1]=[(name,z,body,channel,default),('rear_locks',rear_z,rear,None,None)]

    return layers


def head_parts(ctx,parts,joints):
    return head_parts_for_state(ctx,parts,ctx.fig.spec.outfit.hood)


def head_parts_for_state(ctx,parts,state):
    from functools import partial
    parts=append_head_parts(ctx,parts,partial(head_frame,hood=state),
                            partial(head_layers,hood=state))
    for part in parts:
        if part.name in ('hood_raised','rear_locks'):
            part.depth_layer='fixed'
    return parts


def mantle_style():
    """One garment design shared by static, action and wardrobe rigs."""
    return mantle.Mantle(neck_opening=.075, clearance=1.37, cut="gathered")


def garment_parts(ctx,zmap):
    style=mantle_style()
    hood_style=hood_art.Hood(color='#773c84',lining=style.lining,trim=style.trim)
    return (mantle.parts(ctx,zmap,style)+hood_art.folded_parts(ctx,zmap,hood_style)
            +hood_art.raised_nape_parts(ctx,zmap,hood_style))


def using_art():
    return extras.using(garment_parts,head=head_parts)


def write(out_dir,*,rigs=True,clips=('idle','walk','talk','interact','think'),projection='readable',views=VIEWS,include_mirror=True,hood='up'):
    return write_sculpted_character(character_spec(hood),using_art,out_dir,rigs=rigs,
                                    clips=clips,projection=projection,views=views,
                                    include_mirror=include_mirror)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--svg-only',action='store_true')
    parser.add_argument('--clips',nargs='+',default=['idle','walk','talk','interact','think'])
    parser.add_argument('--hood',choices=('up','down'),default='up',help='raised or lowered cloth hood')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--transition',action='store_true',help='build native hood_lower and hood_raise demonstration clips')
    mode.add_argument('--wardrobe',action='store_true',help='build both hood states and actions on one shared rig')
    parser.add_argument('--projection',choices=('legacy','direct','readable'),default='readable')
    parser.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    parser.add_argument('--no-mirror',action='store_true')
    args=parser.parse_args(argv)
    views=[v for v in VIEWS if v.key in args.views]
    if args.wardrobe:
        if args.svg_only or args.projection=='legacy':
            parser.error('--wardrobe requires a projected rig')
        from .hood_wardrobe import write_wardrobe
        files=write_wardrobe(args.output,hood=args.hood,clips=args.clips,projection=args.projection,views=views,include_mirror=not args.no_mirror)
    elif args.transition:
        if args.svg_only or args.projection=='legacy':
            parser.error('--transition requires a projected rig')
        from .hood_motion import write_transition
        files=write_transition(args.output,projection=args.projection,views=views,include_mirror=not args.no_mirror)
    else:
        files=write(args.output,rigs=not args.svg_only,clips=args.clips,projection=args.projection,views=views,include_mirror=not args.no_mirror,hood=args.hood)
    print(files.svg_path)
    for paths in (files.rigs,files.mirrored_rigs):
        for path in paths.values():print(path)


if __name__=='__main__':main()
