"""Mallory's sculpted head and formal GA coat on the native chargen rig.

The meshes supply only head art; native anatomy, sleeves, gloves, footwear,
cloth bones and animations remain editable parts. This is an opt-in study,
not a replacement for the published crypto_crew target.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw

from ...chargen import extras, face
from ...chargen.spec import CharacterSpec, Body, Face, Hair, Outfit, Palette
from ...chargen.drawkit import Part, SIDES, surface_polyline
from ...chargen.draw import draw_hand
from ...chargen.garment import outer_shell, fitted_top
from ...chargen.geometry import VIEWS, Loft, RingKey, loft_region, wrap180
from ...chargen.wear import outer_sleeve_profile
from ...chargen.svgout import FINE, shade
from ...targets._authority_insignia import CONTOURS
from . import mallory, head
from .rig_art import HeadFrame, facial_layers, append_head_parts, write_sculpted_character

NAVY = '#303f72'
GOLD = '#e3b95e'
IVORY = '#f4e6cf'
DARK = '#292137'


def character_spec():
    return CharacterSpec(name='Mallory Mesh Chargen',base='slim_female',family='crew_tailored',
        body=Body(height_cm=174,head=.169,shoulders=.99,chest=1.03,waist=.89,
                  hips=.98,bust=.32,bust_profile='natural',legs=1.10,arms=1.07,
                  neck=.88,limbs=.91,open_hand_roll='natural'),
        face=Face(jaw='pointed',eye_shape='narrow',expression_profile='mallory_mesh'),
        hair=Hair(style='ponytail'),palette=Palette(skin='#eed0ba',hair='#a42c32',eyes='#579d9b'),
        outfit=Outfit(top='shirt',top_color='#59384b',top_fit='fitted',neckline='crew',
                      outer='coat',outer_length='midcalf',outer_color=NAVY,outer_open=True,
                      outer_flare=.32,outer_drape='open_hanging',outer_finish='formal_piped',
                      sleeve_joint_ink='soft',bottom='trousers',bottom_color='#3b3044',
                      shoes='boots',shoe_color='#292137',gloves='full',glove_color=DARK,
                      accent_color=GOLD))


def facial_art(e,region,*,size=720,blink=False):
    """Bold eyelids and restrained asymmetric lips, driven by native channels.

    Author in the original mesh prototype's head coordinates and transform
    both color and ink through its lower-face squash exactly once.
    """
    image=Image.new('RGBA',(size,size)); marks=[]
    def p(x,y):return ((x+.5)*size,y*size)
    def oval(d,x,y,rx,ry,c):d.ellipse([p(x-rx,y-ry),p(x+rx,y+ry)],fill=c)
    d=ImageDraw.Draw(image)
    if region=='fixed':
        marks.append(([(-.036,.629),(-.025,.639),(-.010,.639)],mallory.NOSE,.021))
    elif region in ('eyes','brows'):
        for s in (-1,1):
            sh=-.003 if s<0 else .004
            def mirror(pts):return [(s*x,y+sh) for x,y in pts]
            if region=='brows':
                b=[(.065,.383),(.124,.351),(.178,.346),(.238,.365)]
                b=[(x,y-.035*e.brow_raise-.025*(e.brow_inner*(1-i/3)+e.brow_outer*i/3)
                    -(.008 if s<0 else 0.)) for i,(x,y) in enumerate(b)]
                marks.append((mirror(b),mallory.BROW,.029));continue
            top=[(.066,.451),(.110,.437),(.154,.426),(.204,.429),(.239,.444)]
            bot=[(.216,.474),(.177,.488),(.130,.483),(.093,.466),(.066,.451)]
            top=[(x,y+(.456-y)*max(-.75,min(.93,e.lid))) for x,y in top]
            bot=[(x,y-(y-.456)*min(.85,max(0.,e.squint))) for x,y in bot]
            if blink:
                marks.append((mirror([(.066,.451),(.110,.465),(.159,.468),(.203,.461),(.239,.444)]),mallory.LASH,.023));continue
            ap=Image.new('L',image.size);ImageDraw.Draw(ap).polygon([p(*q) for q in mirror(top+bot)],fill=255)
            layer=Image.new('RGBA',image.size,(252,241,225,255));ld=ImageDraw.Draw(layer)
            cx=s*.145+.023*e.gaze[0];cy=.454+sh-.018*e.gaze[1]
            oval(ld,cx,cy,.037,.040,(48,108,109,255));oval(ld,cx,cy,.029,.033,(87,157,155,255))
            oval(ld,cx-.003,cy-.002,.022*e.pupil,.026*e.pupil,(*mallory.LASH,255))
            oval(ld,cx-.011,cy-.016,.009,.010,(255,250,240,255))
            layer.putalpha(ap);image.alpha_composite(layer)
            marks.extend([(mirror(top),mallory.LASH,.024),
                          (mirror([top[-2],top[-1],(.250,top[-1][1]-.016)]),mallory.LASH,.019),
                          (mirror(bot[:-1]),(159,111,99),.006)])
    elif region=='mouth':
        h=.085*(1+e.wide-.35*e.round); y=.720
        sm=.009+.027*e.smile
        left=(-h,y-sm+.013*e.skew);right=(h,y-sm-.013*e.skew)
        top=[left,(-h*.45,y+.003),(h*.12,y+.005),right]
        if e.open>.055:
            drop=.074*e.open
            bottom=[right,(h*.70,y+drop*.62),(h*.08,y+drop),(-h*.70,y+drop*.65),left]
            shape=top+bottom[1:];d.polygon([p(*q) for q in shape],fill=(92,29,44,255))
            if e.teeth>.12:
                teeth=top+[(h*.68,y+drop*.30),(-h*.65,y+drop*.30)]
                d.polygon([p(*q) for q in teeth],fill=(250,239,220,255))
            marks.append((shape+[shape[0]],mallory.LIP,.015))
        else:
            marks.append((top,mallory.LIP,.022))
            marks.append(([(-.027,y+.025),(.010,y+.025),(.035,y+.018)],(190,125,115),.008))
    else:raise ValueError(region)
    # Inverse-map finished pixels to the original texture's rows.
    yy=np.arange(size)/size
    raw=np.where(yy>.48,.48+(yy-.48)/head.SQUASH,yy)
    pixels=np.asarray(image)[np.clip((raw*size).astype(int),0,size-1)]
    return pixels, [([(x,float(head.yfinal(y))) for x,y in pts],c,w) for pts,c,w in marks]


def paint_head(colors,world,n,mat,light,dot):
    """Retain the mesh study's broad facial planes and red swept locks."""
    colors[mat==2] = [36,27,45]
    x,y,z=world.T
    skin=mat==0; ll=light.copy();ll[1]=0;ll/=np.linalg.norm(ll)
    score=x*ll[0]+z*ll[2]
    bend=np.interp(y,[.22,.38,.48,.64,.8,.91],[0.,-.005,.02,-.012,-.004,-.022])
    colors[skin]=mallory.PAL[0,1]
    colors[skin&(score<.08+bend)]=mallory.PAL[0,0]
    colors[skin&(score>.236+bend)]=mallory.PAL[0,2]
    h=mat==1
    colors[h]=[165,41,52]
    colors[h&((dot<-.20)|((y>.34+.21*np.abs(x))&(z<-.035)))]=[112,27,44]
    colors[h&(y<.225+.14*x)&(dot>.38)]=[195,55,60]


@lru_cache(maxsize=12)
def head_frame(yaw,pitch):
    return HeadFrame(mallory.head_scene(include_tail=False),mallory.PAL,mallory.INK,yaw=yaw,pitch=pitch,
                     hair_materials=(1,11),outline=.033,paint=paint_head)


@lru_cache(maxsize=12)
def head_layers(yaw,pitch,profile):
    return facial_layers(head_frame(yaw,pitch),yaw,face.expression_palette(profile),facial_art)


@lru_cache(maxsize=12)
def tail_art(yaw,pitch):
    # Same camera, palette and model-space scale as the opaque head, but
    # genuinely separate paint. The tail can now pass BEHIND the neck.
    frame = head_frame(yaw,pitch)
    mask,n,world,mat,right,cam,scale = mallory.geo.raster(
        mallory.ponytail_scene(),yaw,size=frame.size,ss=1,pitch=pitch)
    light=right*.45-np.array([0,.45,0])+cam*.78
    light/=np.linalg.norm(light)
    dot=n@light
    colors=mallory.PAL[mat,np.digitize(dot,[-.09,.43])].copy()
    # A broad curled lock highlight, not a succession of thin stripes.
    hair=mat==1
    colors[hair & (dot>.52)]=[195,55,60]
    rgba=np.zeros((frame.size,frame.size,4),np.uint8)
    rgba[mask,:3]=colors;rgba[mask,3]=255
    return mallory.geo.joined_outline(Image.fromarray(rgba),max(1,round(.032*scale)),mallory.INK)


def head_parts(ctx,parts,joints):
    parts=append_head_parts(ctx,parts,head_frame,head_layers)
    view=ctx.view
    yaw=-view.yaw if view.mirrored else view.yaw
    frame=head_frame(yaw,view.pitch)
    ys=frame.mesh.vertices[:,1]
    scale_cm=ctx.fig.hh/(ys.max()-ys.min())
    anchor_y=ys.max()+(ctx.fig.joints['neck'][1]-ctx.fig.chin)/scale_cm
    art=frame.svg(tail_art(yaw,view.pitch),ctx,anchor_y=anchor_y,
                  scale_cm=scale_cm,mirror=view.mirrored,opaque_head=True)
    root=np.asarray(mallory.TAIL_ROOT)
    x=float(root@frame.right)*(-1 if view.mirrored else 1)
    y=float(root[1]+(root@frame.cam)*math.sin(math.radians(view.pitch)))-anchor_y
    neck=ctx.p(ctx.fig.joints['neck'])
    pivot=(neck[0]+x*scale_cm,neck[1]+y*scale_cm)
    # Front and side: behind the entire neck, collar and trunk. Rear:
    # the hair is in front of the nape/crown but behind the facial layers.
    z=51. if view.c < -.15 else 8.
    parts.append(Part('ponytail','ponytail',z,[art],'Rear hair and tie',
                      attachment=('head',pivot),depth_layer='fixed'))
    return parts


def uniform_parts(ctx,zmap):
    """The GA details sit on native garment and sleeve surfaces, not the skin.

    The original seal is rendered in a small object-space plane. Gold cuffs
    and shoulder bands are attached to the corresponding arm bones, so they
    follow the same projected shortening as the sleeve.
    """
    fig=ctx.fig;T=fig.T;k=fig.k
    shell=outer_shell(ctx).shell(.18*k)
    pt=ctx.new()
    # A standing collar is a real open neck shell, not a rectangle drawn
    # above the shoulder. Its rear and sides wrap the native neck.
    collar_top=fig.y_nb-.095*T
    collar_base=fig.y_nb+.034*T
    rings=[]
    for i,y in enumerate((collar_top,fig.y_nb-.043*T,fig.y_nb,collar_base)):
        r=fig.neck.section(y) if y<fig.y_nb else shell.section(y)
        ease=(1.15,1.35,.25,.10)[i]*k
        rings.append(RingKey(y,r.rx+ease,r.rzf+ease,r.rzb+ease,r.cl,r.cz,r.sq))
    collar=Loft(rings)
    def collar_gap(a,y):
        u=(y-collar_top)/(collar_base-collar_top)
        return (abs(wrap180(a))-(37.+10.*u))*.2
    pt.region(loft_region(ctx.view,collar,collar_top,collar_base,collar_gap),shade(NAVY,.24),outline=FINE*.8)
    for side in (-1.,1.):
        surface_polyline(ctx,pt,collar,[(side*(37.+10.*i/18),collar_top+(collar_base-collar_top)*i/18) for i in range(19)],GOLD,FINE*1.10)
        surface_polyline(ctx,pt,collar,[(side*a,collar_top+.13*k) for a in range(39,181,4)],GOLD,FINE*.9)
    # White cravat in the actual opening, with folded tails tucked beneath
    # the medallion. The centre lies in front of the shirt, not the lapels.
    if ctx.view.facing(0)>.08:
        _, shirt=fitted_top(ctx)
        shirt=shirt.shell(.35*k)
        y0=fig.y_nb+.12*k; y1=fig.y_chest+.115*T
        for side in (-1.,1.):
            def fold(a,y):
                u=(y-y0)/(y1-y0)
                width=11.+10.*math.sin(math.pi*u)-4.*u
                tail=y1-(.04*T if side<0 else 0.)-.07*T*abs(a)/20.
                return min((width-abs(a))*.28,(side*a+.5)*.28,y-y0,tail-y)
            pt.flat(loft_region(ctx.view,shirt,y0,y1,fold),IVORY if side>0 else shade(IVORY,.19))
        # A small central crease distinguishes folded ivory cloth from the
        # light shirt underneath without putting an extra outline round it.
        surface_polyline(ctx,pt,shirt,[(a,y) for a,y in ((-2.,fig.y_sh+.06*T),(-4.,fig.y_chest),(-2.,y1-.04*T))],shade(IVORY,.25),FINE*.50)
        c=shirt.point(0,fig.y_sh+.075*T, .50*k)
        r=.057*T
        def disk(radius,z):
            return [ctx.p((c[0]+radius*math.cos(t),c[1]+radius*math.sin(t),c[2]+z))
                    for t in (i*math.tau/40 for i in range(40))]
        pt.region([disk(r,0.)],GOLD,outline=FINE*.70)
        pt.flat([disk(r*.75,.04*k)],DARK)
        for poly in CONTOURS:
            pt.flat([[ctx.p((c[0]+x*r*.65,c[1]+y*r*.65,c[2]+.08*k)) for x,y in poly]],GOLD)
        for i in range(3):
            y=y1+.035*T+(fig.y_belt-.045*T-y1-.035*T)*i/2
            if ctx.view.facing(0)>.22:
                q=ctx.p(shirt.point(0.,y,.27*k))
                pt.dot(q,.024*T,shade(GOLD,.28))
                pt.dot((q[0]-.23*k,q[1]-.24*k),.014*T,GOLD)
    # Rear waist tab: clipped to the same fitted coat surface.
    y0=fig.y_belt-.060*T;y1=fig.y_belt+.006*T
    if ctx.view.facing(180)>.08:
        pt.flat(loft_region(ctx.view,shell,y0,y1,lambda a,y:min(39.-abs((a-180+180)%360-180),y-y0,y1-y)),shade(NAVY,.26))
        surface_polyline(ctx,pt,shell,[(a,y1-.008*T) for a in range(142,219,4)],GOLD,FINE*.95)
        for a in (151.,209.):
            if ctx.view.facing(a)>.15:
                pt.dot(ctx.p(shell.point(a,(y0+y1)/2,.14*k)),.023*T,GOLD)
    parts=[Part('ga_formal_torso','torso',33.5,pt.els,'GA formal collar, clasp and tailoring')]
    # The ordinary hand alternates are available independently of the
    # inventor motion profile. No item or electrical effect is added.
    for depth,side,_ in SIDES:
        parts.append(Part(f'{depth}_hand_relaxed', f'{depth}_grip',
                          zmap[f'{depth}_arm_hand'], draw_hand(ctx,side,'relaxed'),
                          'Relaxed gloved hand', f'{depth}_hand_relaxed_vis',0))
        for upper in (True,False):
            profile=outer_sleeve_profile(ctx,side,upper)
            if profile is None:continue
            p=ctx.new()
            # Shallow sleeve bands follow the actual coat shell. Distinct
            # darker shoulder boards retain a small edge of gold braid.
            trim=profile.shell(.12*k,.12*k)
            for a,b,col in (((.035,.19,shade(NAVY,.18)),(.045,.070,GOLD),(.145,.170,GOLD)) if upper else
                            ((.78,.97,shade(NAVY,.22)),(.79,.83,GOLD),(.91,.95,GOLD))):
                outline=trim.outline(ctx.view,a,b,round_a=False,round_b=False)
                p.flat([outline.polygon],col)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(bone+'_ga_braid',bone,zmap[bone]+.58,p.els,'GA sleeve braid'))
    return parts


def using_art():
    return extras.using(uniform_parts,head=head_parts)


def write(out_dir,*,rigs=True,clips=('idle','walk','talk','interact','think'),projection='readable',views=VIEWS,include_mirror=True):
    from .poised_motion import social_library
    return write_sculpted_character(character_spec(),using_art,out_dir,rigs=rigs,
                                    clips=clips,projection=projection,views=views,
                                    include_mirror=include_mirror,library_factory=social_library)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--svg-only',action='store_true')
    parser.add_argument('--clips',nargs='+',default=['idle','walk','talk','interact','think'])
    parser.add_argument('--projection',choices=('legacy','direct','readable'),default='readable')
    parser.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    parser.add_argument('--no-mirror',action='store_true')
    args=parser.parse_args(argv)
    files=write(args.output,rigs=not args.svg_only,clips=args.clips,projection=args.projection,
                views=[v for v in VIEWS if v.key in args.views],include_mirror=not args.no_mirror)
    print(files.svg_path)
    for paths in (files.rigs,files.mirrored_rigs):
        for path in paths.values():print(path)

if __name__=='__main__':main()
