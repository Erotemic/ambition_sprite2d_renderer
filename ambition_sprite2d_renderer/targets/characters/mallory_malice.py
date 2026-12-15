"""Mallory's first chaos form, Malice, on the articulated CharGen body.

The existing Mallory sculpt supplies the face and asymmetric crown. Loose
locks are new model-space geometry, not a recolored ponytail. The Lorenz
field is separately authored behind/in front of the body, not a floor shadow
or a background. This is appearance and motion art, not combat mechanics.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import math

import numpy as np
from PIL import Image, ImageFilter

from ...chargen import extras, face, rig, sheets
from . import _mallory_power_fx as power_fx
from . import _mallory_combat as combat
from . import _mallory_probability_motion as probability
from ...chargen.body import build
from ...chargen.drawkit import Part, SIDES, surface_polyline
from ...chargen.garment import fitted_top, outer_shell
from ...chargen.geometry import add3, lerp, scale3
from ...chargen.limbs import arm_profile, calf_profile
from ...chargen.motion import Kit, Clip, library_clips, three_quarter_grounded
from ...chargen.svgout import El, FINE
from ...experiments.mallory_mesh import mallory, mallory_chargen as base
from ...experiments.mallory_mesh.rig_art import HeadFrame, append_head_parts, facial_layers
from ...experiments.mallory_mesh.poised_motion import social_library

TARGET_NAME = 'mallory_malice'
DISPLAY_NAME = 'Mallory (Malice)'
BLACK = '#282030'
CRIMSON = '#a51d37'
GOLD = '#efbd56'
ROWS = (*sheets.TOWNSFOLK_ROWS, 'run', 'jump', 'fall', 'land', 'talk_happy', 'talk_angry', 'think', 'chaos_invocation', 'transform')
AURA_FEATURE = 'malice:chaos_aura'
# Unique material IDs preserve the boundaries of adjacent, overlapping locks.
LOCK_FIRST = 20


def character_spec():
    spec = base.character_spec()
    return replace(spec, name=DISPLAY_NAME, body=replace(spec.body, height_cm=175),
                   hair=replace(spec.hair,style='long',length=1.,volume=1.),
                   palette=replace(spec.palette, hair='#c72843', eyes='#ff424c'),
                   outfit=replace(spec.outfit, top='shirt', top_color=CRIMSON,
                       neckline='collar', sleeves='rolled', top_fit='fitted',
                       outer='vest', outer_length='waist', outer_color=BLACK,
                       outer_open=True, outer_drape='legged', outer_flare=0.,
                       outer_finish='piped', bottom_color='#332533',
                       shoe_color=BLACK, gloves='full', glove_color=BLACK,
                       accent_color=GOLD, accessories=['belt']))


# Broad, tapered S-curves in Mallory's existing head model space. The mass
# falls behind the shoulders; curls near the outside turn away from the neck.
# Every strand begins inside the crown, not on a detached tail tie.
# (x, y, z, half width, half thickness), y increasing down the body.
_LOCKS = (
    ((-.21,.24,-.19,.095,.073),(-.39,.42,-.25,.115,.090),(-.49,.64,-.32,.113,.09),(-.36,.86,-.42,.10,.082),(-.43,1.10,-.48,.10,.078),(-.65,1.26,-.43,.082,.061),(-.69,1.44,-.38,.058,.050),(-.55,1.49,-.34,.012,.015)),
    ((-.06,.20,-.31,.12,.09),(-.24,.45,-.43,.134,.10),(-.27,.72,-.48,.12,.10),(-.12,.94,-.60,.112,.08),(-.22,1.20,-.64,.111,.083),(-.40,1.45,-.58,.085,.064),(-.33,1.67,-.45,.051,.041),(-.20,1.72,-.43,.009,.010)),
    ((.15,.19,-.26,.12,.085),(.26,.43,-.43,.133,.094),(.13,.69,-.52,.12,.09),(.20,.92,-.61,.13,.093),(.39,1.16,-.65,.115,.075),(.32,1.37,-.61,.096,.076),(.13,1.59,-.54,.063,.049),(.20,1.82,-.45,.012,.012)),
    ((.24,.29,-.15,.087,.075),(.40,.47,-.23,.114,.093),(.50,.65,-.35,.106,.082),(.39,.85,-.46,.111,.083),(.48,1.04,-.48,.10,.074),(.66,1.13,-.41,.081,.062),(.71,1.32,-.32,.056,.048),(.58,1.39,-.30,.009,.012)),
    ((-.24,.34,-.03,.079,.057),(-.42,.48,-.075,.088,.067),(-.61,.61,-.16,.091,.065),(-.64,.78,-.25,.075,.05),(-.52,.88,-.33,.065,.048),(-.39,.84,-.33,.045,.03),(-.43,.74,-.28,.01,.012)),
    ((.23,.32,-.045,.075,.062),(.43,.42,-.09,.104,.066),(.63,.55,-.14,.094,.065),(.72,.69,-.20,.064,.05),(.66,.83,-.21,.052,.042),(.52,.86,-.27,.01,.012)),
    ((-.13,.30,-.34,.093,.082),(-.06,.52,-.53,.117,.093),(.06,.78,-.62,.125,.093),(-.08,1.01,-.70,.11,.092),(-.02,1.24,-.74,.10,.081),(.08,1.49,-.65,.079,.058),(-.02,1.71,-.57,.055,.046),(-.16,1.78,-.48,.009,.012)),
    ((.10,.35,-.35,.09,.08),(.36,.57,-.51,.109,.087),(.52,.79,-.58,.10,.08),(.46,1.05,-.66,.11,.08),(.61,1.27,-.60,.093,.073),(.65,1.50,-.44,.062,.045),(.50,1.62,-.40,.01,.01)),
    ((-.29,.42,-.18,.065,.055),(-.48,.68,-.20,.078,.064),(-.50,.93,-.31,.08,.065),(-.36,1.12,-.40,.074,.056),(-.43,1.35,-.38,.06,.05),(-.60,1.43,-.29,.042,.04),(-.63,1.33,-.24,.009,.009)),
    ((.29,.42,-.17,.065,.05),(.49,.64,-.23,.088,.065),(.55,.91,-.29,.083,.06),(.39,1.09,-.37,.07,.06),(.47,1.28,-.35,.055,.04),(.57,1.36,-.25,.009,.01)),
    ((-.12,.12,-.25,.083,.061),(-.32,.17,-.37,.10,.08),(-.48,.36,-.38,.087,.068),(-.60,.49,-.34,.072,.055),(-.70,.43,-.26,.046,.04),(-.64,.31,-.18,.01,.009)),
    ((.14,.11,-.19,.075,.06),(.38,.18,-.31,.096,.069),(.56,.33,-.29,.085,.061),(.68,.44,-.22,.068,.054),(.76,.37,-.17,.041,.031),(.70,.25,-.13,.009,.009)),
)


def _spline(rows, steps=5):
    p = np.asarray(rows, float)
    out = []
    for i in range(len(p)-1):
        a,b,c,d = p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        for u in np.arange(steps)/steps:
            q=.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)
            q[3:]=np.maximum(q[3:],.006)
            out.append(q)
    out.append(p[-1]);return np.asarray(out)


@lru_cache(maxsize=1)
def _scene():
    meshes = mallory.head_scene(include_tail=False)
    for i, rows in enumerate(_LOCKS):
        q=_spline(rows,steps=7)
        q[:,1]+=.24*np.maximum(q[:,1]-.58,0.)
        # Taper toward an actual swept curl, instead of a blunt capsule.
        mallory.limb(q[:,:3],q[:,3:],LOCK_FIRST+i,meshes,n=16)
    return meshes


PALETTE=np.concatenate((mallory.PAL, np.tile(mallory.PAL[-1:],(LOCK_FIRST-len(mallory.PAL)+len(_LOCKS),1,1))))
for i in range(len(_LOCKS)):
    PALETTE[LOCK_FIRST+i] = (
        [[75,12,31],[154,20,43],[214,39,58]],
        [[88,13,34],[178,23,46],[236,49,66]],
        [[61,12,28],[132,16,40],[191,30,53]],
    )[i%3]
PALETTE[1]=[[88,14,33],[170,22,46],[230,47,65]]
PALETTE[11]=[[96,17,35],[187,26,48],[241,56,72]]
LOCK_MATERIALS=tuple(range(LOCK_FIRST,LOCK_FIRST+len(_LOCKS)))


def _paint_head(colors,world,n,mat,light,dot):
    base.paint_head(colors,world,n,mat,light,dot)
    hair=mat==1
    colors[hair]=PALETTE[1,1]
    colors[hair&(dot<-.14)]=PALETTE[1,0]
    colors[hair&(dot>.45)]=PALETTE[1,2]
    # The original forelock remains a recognizable broad red sweep.
    locks=mat==11
    colors[locks]=PALETTE[11,np.digitize(dot[locks],[-.12,.42])]
    # Saturated glasses frames with a thin red rim, not opaque sunglasses.
    long=np.isin(mat,LOCK_MATERIALS)
    colors[long]=PALETTE[mat[long],np.digitize(dot[long],[.02,.68])]
    # A narrow specular ribbon gives the mass the sheen of flowing locks.
    shine=long&(dot>.88)
    colors[shine]=[249,83,92]
    colors[mat==2]=[61,14,28]
    colors[(mat==2)&(dot>.70)]=[149,28,46]


@lru_cache(maxsize=12)
def head_frame(yaw,pitch):
    frame=HeadFrame(_scene(),PALETTE,mallory.INK,yaw=yaw,pitch=pitch,size=640,
                    scale_fraction=.402,origin_fraction=(.5,.072),
                    hair_materials=(1,11,*LOCK_MATERIALS),outline=.027,paint=_paint_head)
    # In the overlap of two locks, ink the front lock's visible boundary.
    # Unlike independent outlines, this does not draw seams across the face.
    mats=np.full(frame.mask.shape,-1,np.int16);mats[frame.mask]=frame.mat
    hair=np.isin(mats,LOCK_MATERIALS)
    edge=np.zeros_like(hair)
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
        other=np.roll(mats,(dy,dx),axis=(0,1))
        d=np.roll(frame.depth,(dy,dx),axis=(0,1))
        edge|=hair&np.isin(other,LOCK_MATERIALS)&(other!=mats)&(frame.depth>d+.012)
    if edge.any():
        a=np.asarray(frame.base).copy()
        e=np.asarray(Image.fromarray(edge.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(3)))>0
        a[e&hair,:3]=[69,15,32]
        frame.base=Image.fromarray(a)
    return frame


def facial_art(e,region,**kwargs):
    pixels,marks=base.facial_art(e,region,**kwargs)
    if region=='eyes' and not kwargs.get('blink',False):
        a=pixels.copy();opaque=a[:,:,3]>0
        # No pupils: the entire open eye emits a warm-white red core. Keep
        # the lashes and eyebrows, and the same native expression channels.
        halo=np.asarray(Image.fromarray(opaque.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(13)))>0
        a[halo&~opaque]=[240,59,75,255]
        a[opaque,:3]=[255,222,211]
        return a,[(pts,(108,18,35) if w>=.018 else color,w) for pts,color,w in marks]
    return pixels,marks


@lru_cache(maxsize=12)
def head_layers(yaw,pitch,profile):
    frame=head_frame(yaw,pitch)
    layers=facial_layers(frame,yaw,face.expression_palette(profile),facial_art)
    name,z,img,channel,default=layers[0]
    head,rear=frame.split_materials(img,LOCK_MATERIALS)
    layers[0]=(name,z,head,channel,default)
    return layers,rear


def head_parts(ctx,parts,joints):
    v=ctx.view
    yaw=-v.yaw if v.mirrored else v.yaw
    frame=head_frame(yaw,v.pitch)
    ys=frame.mesh.vertices[:,1]
    cm=ctx.fig.hh/(ys.max()-ys.min())
    anchor=ys.max()+(ctx.fig.joints['neck'][1]-ctx.fig.chin)/cm
    layers,rear=head_layers(yaw,v.pitch,ctx.fig.spec.face.expression_profile)
    # Front views: the long rear locks are behind the neck/trunk. Rear views:
    # the same depth-resolved locks overlie the nape and coat, not the face.
    z=51. if v.c < -.15 else 8.
    if rear.getbbox():
        art=frame.svg(rear,ctx,anchor_y=anchor,scale_cm=cm,mirror=v.mirrored,opaque_head=True)
        parts.append(Part('malice_loose_locks','head',z,[art],'Loose crimson curls',depth_layer='fixed'))
    return append_head_parts(ctx,parts,head_frame,lambda y,p,profile:head_layers(y,p,profile)[0])


def _limb_point(ctx,profile,t,angle):
    u,v=profile.frame
    r,d=profile.radii(t)
    c=tuple(lerp(a,b,t) for a,b in zip(profile.a,profile.b))
    a=math.radians(angle)
    return ctx.p(add3(add3(c,scale3(u,r*math.sin(a))),scale3(v,d*math.cos(a))))


def tailoring(ctx,zmap):
    f=ctx.fig;T=f.T;k=f.k
    shell=outer_shell(ctx).shell(.16*k)
    p=ctx.new()
    # Ivory folded cravat and small brooch on the actual front surface.
    if ctx.view.facing(0)>.08:
        _,shirt=fitted_top(ctx)
        shirt=shirt.shell(.50*k)
        y0=f.y_nb+.045*T
        def q(a,y):return ctx.p(shirt.point(a,y,.10*k))
        p.region([[q(-20,y0),q(20,y0),q(13,y0+.087*T),q(23,y0+.17*T),q(0,y0+.205*T),q(-21,y0+.16*T),q(-12,y0+.085*T)]], '#eee4d3',outline=.42)
        p.flat([[q(0,y0+.04*T),q(0,y0+.19*T),q(-17,y0+.155*T)]],'#bca6ad')
        c=q(0,y0+.045*T)
        p.dot(c,.045*T,GOLD);p.dot(c,.024*T,'#a42c3f')
        for j in range(3):
            y=lerp(f.y_chest+.08*T,f.y_belt-.10*T,j/2)
            p.dot(ctx.p(shell.point(0,y,.45*k)),.022*T,GOLD)
    # Small angular gold flanks taper into the waist; no coat tails.
    for s in (-1.,1.):
        surface_polyline(ctx,p,shell,[(s*62,f.y_waist-.045*T),(s*46,f.y_belt+.01*T),(s*30,f.y_belt+.11*T)],GOLD,FINE*1.6)
    out=[Part('malice_tailoring','torso',34.0,p.els,'Cravat, gold piping and fasteners')]
    for depth,side,_ in SIDES:
        forearm=arm_profile(f,side,False)
        if forearm is not None:
            cuff=forearm.shell(.42*k,.52*k);p=ctx.new()
            for a,b,color in ((.78,1.,BLACK),(.78,.83,GOLD),(.94,.98,GOLD)):
                outline=cuff.outline(ctx.view,a,b,round_a=False,round_b=False)
                p.region([outline.polygon],color,ink=(color==BLACK),outline=.37)
            bone=f'{depth}_arm_l'
            out.append(Part(bone+'_malice_cuff',bone,zmap[bone]+2.6,p.els,'Gold-edged gauntlet'))
        calf=calf_profile(f,side)
        if calf is not None:
            boot=calf.shell(1.47*k,1.47*k);p=ctx.new()
            # The V at the mouth of each boot is physically on the shaft.
            for s in (-1.,1.):
                points=[(0.,.62),(s*32,.52),(s*65,.44),(s*98,.46)]
                run=[]
                for (a,t),(b,u) in zip(points,points[1:]):
                    for v in np.linspace(0,1,8):
                        angle=lerp(a,b,v)
                        if ctx.view.facing(angle)>.015:
                            run.append(_limb_point(ctx,boot,lerp(t,u,v),angle))
                        elif run:
                            p.line(run,GOLD,.72*k,fixed=True);run=[]
                if run:p.line(run,GOLD,.72*k,fixed=True)
            bone=f'{depth}_leg_l'
            out.append(Part(bone+'_malice_boot_trim',bone,zmap[bone]+3.1,p.els,'Angular boot gold'))
    return out


@lru_cache(maxsize=1)
def lorenz_path():
    """A deterministic Lorenz trajectory (RK4), not a decorative infinity glyph."""
    def f(q):
        x,y,z=q
        return np.array((10*(y-x),x*(28-z)-y,x*y-8*z/3))
    q=np.array((.13,1.1,12.5));dt=.009;pts=[]
    for i in range(2800):
        a=f(q);b=f(q+dt*a/2);c=f(q+dt*b/2);d=f(q+dt*c)
        q=q+dt*(a+2*b+2*c+d)/6
        if i>1600 and i%3==0:pts.append(q.copy())
    return np.asarray(pts)


def _base_aura_parts(ctx,zmap):
    """One luminous attractor behind her, two orbiting foreground ribbons.

    The field is a distinct part on an auxiliary torso attachment, so the
    ordinary rig owns its anchoring, depth and opacity. It is never a
    background image; a future effect controller can replace this art.
    """
    f=ctx.fig;T=f.T;H=f.H
    q=lorenz_path()
    x,y,z=q.T
    # The x/z projection retains the actual two lobes. The bright crossing
    # sits behind the upper torso; the outer curves flare at the shoulders.
    X=x/19*H*.28
    Y=f.y_sh+.27*T+(24-z)/23*H*.22
    core=[(float(a),float(b)) for a,b in zip(X,Y)]
    rear=[];front=[]
    def filament(dst,pts,*,strength=1.,gold=False):
        if len(pts)<3:return
        d=ctx.cv.smooth_d(pts,closed=False)
        colors=(('#690f31',4.8,.18),('#b71138',2.65,.35),('#ff294b',1.22,.80),('#ff9a87',.48,.88),('#ffe4ba' if gold else '#ffc5bc',.19,.86))
        for col,width,opacity in colors:
            dst.append(El(d,stroke=col,width=ctx.cv.w(width),opacity=opacity*strength))
    filament(rear,core,strength=.94)
    # Elliptical, tilted streams are separately placed by their depth. The
    # opposing tilts make a visible wrap around the body instead of a glyph
    # pasted on her chest. They avoid the face and leave the silhouette clear.
    for j,(cy,rx,tilt) in enumerate(((f.y_belt-.06*T,H*.22,.16),(f.y_belt+.28*T,H*.18,-.16))):
        t=np.linspace(0,2*math.pi,145)
        pts=[(float(rx*math.cos(a)),float(cy+rx*tilt*math.cos(a)+H*.048*math.sin(a))) for a in t]
        filament(front,pts[:73],strength=.71 if j else .86,gold=(j==0))
        filament(rear,pts[72:],strength=.82 if j else .92,gold=False)
    # Small red/gold sparks, held inside the field envelope.
    for j in range(12):
        a=2*math.pi*(j*.61803399%1.)
        px=H*(.21+.037*math.sin(j*2.1))*math.cos(a)
        py=f.y_sh+.45*T+H*.25*math.sin(a)
        r=.38 if j%3 else .63
        p=ctx.new();p.dot((px,py),r,'#ff6673' if j%4 else '#ffd19a')
        rear.extend(p.els)
    pivot=ctx.p((0.,f.y_belt-.22*T,0.))
    return [Part('chaos_field_rear','malice_field_rear',1.,rear,'Lorenz chaos field rear',
                 'malice_rear_glow',1,feature=AURA_FEATURE,attachment=('torso',pivot),depth_layer='fixed'),
            Part('chaos_field_front','malice_field_front',88.,front,'Chaos field foreground',
                 'malice_front_glow',1,feature=AURA_FEATURE,attachment=('torso',pivot),depth_layer='fixed')]


def aura_parts(ctx,zmap):
    return power_fx.add_energy(ctx,_base_aura_parts(ctx,zmap),power_fx.MALICE,lorenz_path())


def using_art():
    return extras.using(tailoring,aura_parts,lambda ctx,z: combat.strike_parts(ctx,z,power_fx.MALICE),head=head_parts)


def motion_library(spec):
    fig=build(spec);lib=social_library(fig);k=Kit(fig)
    # An explicit exhibition/invocation pose, not a damage-producing move.
    def pose(g,blink=0.):
        return k.pose(rh=k.hand('right',.33+.10*g,.62-.39*g,.26+.28*g,pole=(.65,.12,-.85)),
                      lh=k.hand('left',.33+.10*g,.62-.39*g,.26+.28*g,pole=(.65,.12,-.85)),
                      open_right=1.,open_left=1.,head=(-3-8*g,0),lean=-2*g,
                      face='happy',vis='rest',blink=blink)
    lib['chaos_invocation']=Clip('chaos_invocation',16,80,False,[(0.,pose(0)),(.28,pose(.6)),(.63,pose(1)),(1.,pose(1))],view='front_3q',category='social')
    lib['transform']=power_fx.transform_clip(power_fx.MALICE,lib,k)
    # Heart of Gold builds on this library, so both forms stand and walk 3/4.
    return three_quarter_grounded(probability.add_moves(fig,combat.add_moves(fig,lib)))


ROWS = (*combat.rows(motion_library(character_spec()), ROWS), *probability.ROWS)

ACTOR_METADATA=sheets.actor_metadata(character_spec(),character_id='npc_mallory_malice',
    description='Mallory in Malice, her first controlled chaos form: loose crimson curls, luminous red eyes, black and crimson tailored clothing with gold accents and a Lorenz field. Not a Void form.')
ACTOR_METADATA['body']['traits']=['humanoid','story','variant','chaos','generated']
ACTOR_METADATA['tags']=ACTOR_METADATA['body']['traits']+['svg_rigged']
ACTOR_METADATA['brain']['default_preset']='stand_still'
ACTOR_METADATA['actions']['default_preset']='bare_hands'
ACTOR_METADATA['animation_bindings']['interaction.use']={'animation':'interact','events':[]}
ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}


def write(out_dir,*,rows=ROWS,clips_by_view=None):
    spec=character_spec();library=motion_library(spec)
    def clips(fig,view,doc,names=None):
        compiled=library_clips(fig,view,doc,names,library=library)
        for name,clip in compiled.items():
            if clip.get('loop',False):
                clip['channels']['malice_field_rear']={'keys':[[0,-2,'linear'],[.5,2,'linear'],[1,-2,'linear']]}
                clip['channels']['malice_field_front']={'keys':[[0,2,'linear'],[.5,-2,'linear'],[1,2,'linear']]}
                clip['channels']['malice_rear_glow']={'keys':[[0,.8,'linear'],[.5,1.,'linear'],[1,.8,'linear']]}
                clip['channels']['malice_front_glow']={'keys':[[0,1.,'linear'],[.5,.72,'linear'],[1,1.,'linear']]}
            elif name=='chaos_invocation':
                clip['channels']['malice_field_rear']={'keys':[[0,-4,'linear'],[.6,4,'linear'],[1,0,'linear']]}
                clip['channels']['malice_field_front']={'keys':[[0,4,'linear'],[.6,-4,'linear'],[1,0,'linear']]}
                for channel in ('malice_rear_glow','malice_front_glow'):
                    clip['channels'][channel]={'keys':[[0,.45,'linear'],[.6,1.,'linear'],[1,1.,'linear']]}
        return probability.animate(combat.animate(power_fx.animate(compiled,doc,power_fx.MALICE,'chaos_invocation'),doc,power_fx.MALICE),doc,power_fx.MALICE)
    with using_art():
        return rig.write_character(spec,Path(out_dir),rows=rows if clips_by_view is None else None,library=library,clips=clips,mirror_clips=clips,clips_by_view=clips_by_view)


def render(out_dir,**opts):
    del opts
    files=write(out_dir)
    return sheets.publish_sheet(character_spec(),Path(out_dir),files.rigs,target=TARGET_NAME,
                                metadata=ACTOR_METADATA,rows=ROWS,mirrored=files.mirrored_rigs)


def render_canonical(out_dir,**opts):
    del opts
    with using_art():
        return sheets.write_idle_canonical(TARGET_NAME,character_spec(),Path(out_dir))
