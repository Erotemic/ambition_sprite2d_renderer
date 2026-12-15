"""Mallory's Heart of Gold form.

Shares the Malice sculpt, identity, face channels and motion family. The
radiant hair is authored in model coordinates, the split formal coat hangs
from two waist attachments, and the actual heart is a surface-mounted jewel
with independent luminous art. The field is presentation, not collision.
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
from ...chargen.garment import outer_shell
from ...chargen.geometry import lerp, smoothstep
from ...chargen.limbs import calf_profile
from ...chargen.motion import Kit, library_clips
from ...chargen.spec import check
from ...chargen.svgout import El, FINE
from ...experiments.mallory_mesh import mallory
from ...experiments.mallory_mesh.rig_art import HeadFrame, append_head_parts, facial_layers
from . import mallory_malice as malice

TARGET_NAME = 'mallory_heart_of_gold'
DISPLAY_NAME = 'Mallory (Heart of Gold)'
AURA_FEATURE = 'heart_of_gold:aura'
ROWS = tuple('heart_invocation' if r == 'chaos_invocation' else r for r in malice.ROWS)
BLACK = '#271c2d'
PLUM = '#3e2339'
RED = '#a51c3b'
LINING = '#a72b42'
GOLD = '#f3b844'
GOLD_SHADOW = '#b77928'
PALE = '#ffe49b'
CORE = '#fff9d9'


def character_spec():
    s = malice.character_spec()
    return check(replace(s, name=DISPLAY_NAME,
        outfit=replace(s.outfit, outer='vest', outer_length='waist', outer_color=BLACK,
                       outer_finish='plain', top_color=RED, bottom_color='#312333',
                       accent_color=GOLD, shoe_color=BLACK, accessories=[])))


# Long material streaks belong to the head model (not the screen light).
# Preserve the asymmetric original crown and expand Malice's loose locks;
# add four out-swept coils to make the silhouette noticeably more powerful.
_EXTRA_LOCKS = (
    ((-.21,.23,-.23,.084,.063),(-.50,.32,-.30,.098,.069),(-.78,.45,-.36,.086,.063),(-.94,.61,-.38,.074,.058),(-.89,.77,-.46,.060,.046),(-.71,.81,-.50,.050,.039),(-.66,.71,-.43,.025,.025),(-.76,.65,-.40,.009,.010)),
    ((.22,.24,-.24,.084,.068),(.46,.35,-.37,.10,.077),(.72,.46,-.44,.091,.068),(.92,.60,-.46,.082,.064),(.98,.77,-.42,.056,.048),(.84,.86,-.37,.044,.032),(.76,.78,-.32,.020,.020),(.84,.72,-.29,.009,.010)),
    ((-.16,.48,-.33,.073,.057),(-.47,.73,-.53,.09,.072),(-.72,.98,-.57,.092,.071),(-.79,1.22,-.61,.085,.066),(-.99,1.43,-.57,.068,.052),(-1.02,1.65,-.48,.044,.039),(-.88,1.78,-.41,.031,.027),(-.75,1.68,-.36,.009,.010)),
    ((.17,.51,-.33,.079,.063),(.51,.73,-.52,.093,.069),(.80,.98,-.56,.090,.072),(.71,1.23,-.66,.083,.066),(.87,1.47,-.63,.067,.049),(.98,1.63,-.49,.051,.038),(.87,1.79,-.40,.031,.027),(.75,1.73,-.33,.009,.010)),
)
LOCK_FIRST = malice.LOCK_FIRST
LOCKS = (*malice._LOCKS, *_EXTRA_LOCKS)
LOCK_MATERIALS = tuple(range(LOCK_FIRST,LOCK_FIRST+len(LOCKS)))
PALETTE = np.concatenate((malice.PALETTE, np.tile(malice.PALETTE[-3:],(2,1,1))))
for i in range(len(LOCKS)):
    PALETTE[LOCK_FIRST+i] = (
        [[76,13,35],[161,23,49],[232,53,70]],
        [[98,14,34],[195,27,52],[249,68,81]],
        [[65,12,30],[136,17,43],[210,39,62]],
    )[i%3]


@lru_cache(maxsize=1)
def _scene():
    meshes = mallory.head_scene(include_tail=False)
    for i, rows in enumerate(LOCKS):
        q = malice._spline(rows,steps=6)
        if i < len(malice._LOCKS):
            release = np.clip((q[:,1]-.27)/.64,0,1)
            q[:,0] *= 1 + .30*release
            q[:,2] *= 1 + .15*release
            q[:,1] += .33*np.maximum(q[:,1]-.52,0.)
            q[:,3:]*= 1+.05*release[:,None]
        # Long, rounded roots and sharply tapered ends remain geometry.
        mallory.limb(q[:,:3],q[:,3:],LOCK_FIRST+i,meshes,n=16)
    return meshes


def _paint_head(colors,world,n,mat,light,dot):
    malice.base.paint_head(colors,world,n,mat,light,dot)
    for ident in (1,11):
        mask = mat==ident
        colors[mask]=malice.PALETTE[ident,np.digitize(dot[mask],[-.12,.43])]
    crown=(mat==1)|(mat==11)
    colors[crown&(dot>.82)] = [251,92,100]
    # Thin gold arcs on the crown; most of the swept forelock remains red.
    x,y,z=world.T
    band=crown&(y<.31)&(abs(y-(.128+.12*x+.10*x*x))<.009)&(n[:,1]<-.16)
    colors[band]=[255,192,67]
    for i, ident in enumerate(LOCK_MATERIALS):
        mask=mat==ident
        if not mask.any():continue
        colors[mask]=PALETTE[ident,np.digitize(dot[mask],[-.02,.62])]
        # A physical gold stripe wrapping a selected side of each red lock.
        # Fixed object-space vectors make the stripe persist on a turnaround.
        if i in (0,1,2,3,4,5,6,7,10,11,12,13,14,15):
            for rear in (-1,1):
                sign=-1 if i%2==0 else 1
                direction=np.array([sign*.65,-.10,rear*.76]);direction/=np.linalg.norm(direction)
                facing=n@direction
                stripe=mask&(facing>.90)&(y>.31)
                colors[stripe]=[230,137,39]
                colors[stripe&(dot>.0)]=[255,192,67]
                colors[stripe&(facing>.976)]=[255,232,152]
    colors[mat==2]=[65,12,31]
    colors[(mat==2)&(dot>.58)]=[207,43,58]


@lru_cache(maxsize=12)
def head_frame(yaw,pitch):
    frame=HeadFrame(_scene(),PALETTE,mallory.INK,yaw=yaw,pitch=pitch,size=640,
                    scale_fraction=.367,origin_fraction=(.5,.055),
                    hair_materials=(1,11,*LOCK_MATERIALS),outline=.026,paint=_paint_head)
    mats=np.full(frame.mask.shape,-1,np.int16);mats[frame.mask]=frame.mat
    hair=np.isin(mats,LOCK_MATERIALS); edge=np.zeros_like(hair)
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
        other=np.roll(mats,(dy,dx),axis=(0,1)); d=np.roll(frame.depth,(dy,dx),axis=(0,1))
        edge|=hair&np.isin(other,LOCK_MATERIALS)&(other!=mats)&(frame.depth>d+.012)
    if edge.any():
        a=np.asarray(frame.base).copy()
        e=np.asarray(Image.fromarray(edge.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(3)))>0
        a[e&hair,:3]=[66,14,32];frame.base=Image.fromarray(a)
    return frame


def facial_art(e,region,**kwargs):
    # The neutral powered gaze is open and confident, not a closed smile.
    # Preserve the same animation channels and blink action as Malice.
    if region=='eyes' and not kwargs.get('blink',False):
        e=replace(e,lid=min(e.lid,.12),squint=e.squint*.56)
    return malice.facial_art(e,region,**kwargs)


@lru_cache(maxsize=12)
def head_layers(yaw,pitch,profile):
    frame=head_frame(yaw,pitch)
    layers=facial_layers(frame,yaw,face.expression_palette(profile),facial_art)
    name,z,img,channel,default=layers[0]
    head,rear=frame.split_materials(img,LOCK_MATERIALS)
    layers[0]=(name,z,head,channel,default)
    return layers,rear


def head_parts(ctx,parts,joints):
    v=ctx.view;yaw=-v.yaw if v.mirrored else v.yaw
    frame=head_frame(yaw,v.pitch);ys=frame.mesh.vertices[:,1]
    cm=ctx.fig.hh/(ys.max()-ys.min());anchor=ys.max()+(ctx.fig.joints['neck'][1]-ctx.fig.chin)/cm
    layers,rear=head_layers(yaw,v.pitch,ctx.fig.spec.face.expression_profile)
    if rear.getbbox():
        art=frame.svg(rear,ctx,anchor_y=anchor,scale_cm=cm,mirror=v.mirrored,opaque_head=True)
        parts.append(Part('heart_loose_locks','head',51. if v.c<-.15 else 8.,[art],
                          'Radiant flowing crimson locks',depth_layer='fixed'))
    return append_head_parts(ctx,parts,head_frame,lambda y,p,profile:head_layers(y,p,profile)[0])


# ---- Waist-hung segmented ceremonial coat --------------------------------
# The skirt has a real opening (not a solid robe or two leg cylinders).
# Surface points are generated on a flaring 3-D envelope that starts at the
# actual fitted waist. Near and far panel groups ride the shared coat-motion
# bones. Both groups use the same waist attachment as the upper vest.

def coat_panels(ctx,zmap):
    f=ctx.fig;T=f.T;H=f.H;top=f.y_belt-.028*T
    shell=outer_shell(ctx);r=shell.section(top)
    pivot=ctx.p((r.cl,top,r.cz))
    parts=[]
    # The back consists of two long, overlapping pointed panels. Shorter
    # side facings and narrow front tips leave the trousers clearly visible.
    definitions=((-53,35,.86,-18),(53,35,.86,18),
                 (-110,34,.99,-7),(110,34,.99,7),
                 (-160,28,1.00,4),(160,28,1.00,-4))
    for i,(centre,half,length,sweep) in enumerate(definitions):
        # At the waist the panels are contiguous. Away from it they expand,
        # turn, and develop a pointed hem. The front opens toward the sides.
        facing=ctx.view.facing(centre)
        near=facing>=0
        bone='near_coat' if near else 'far_coat'
        def coord(u,t):
            # u in [-1,1] around the panel, t in [0,1] along its length.
            flare=smoothstep(0.,.88,t)
            direction=centre+u*half+sweep*flare
            a=math.radians(direction)
            q=shell.point(direction,top,.10*f.k)
            # More room around the pelvis immediately after the seam.
            rx=(3.8*smoothstep(0.,.25,t)+19.5*flare)*f.k
            rz=(3.0*smoothstep(0.,.30,t)+16.4*flare)*f.k
            return (q[0]+rx*math.sin(a),top+t*length*(H*.433)+.18*flare*T*max(0.,math.cos(a)),q[2]+rz*math.cos(a)-2.0*flare)
        def p(u,t):return ctx.p(coord(u,t))
        # Boundary sampled in cloth-space, including the curved tip and
        # distinct cut edges, so trim follows the physical cloth in all views.
        border=[(u,0.) for u in np.linspace(-1,1,10)]
        border += [(1.,t) for t in np.linspace(0,.69,13)[1:]]
        border += [(u,.69+.31*(1-abs(u))) for u in np.linspace(1,-1,17)[1:]]
        border += [(-1.,t) for t in np.linspace(.69,0,13)[1:]]
        shape=[p(u,t) for u,t in border]
        pt=ctx.new();base=BLACK if near else LINING
        pt.region([shape],base,outline=.65)
        # A broad strip of contrasting lining and a deep purple fold.
        strip=[p(-1,t) for t in np.linspace(.08,.69,13)]+[p(u,.69+.31*(1-abs(u))) for u in np.linspace(-1,-.12,9)]+[p(-.18,t) for t in np.linspace(.82,.08,13)]
        pt.flat([strip],('#82243f' if i<4 else PLUM) if near else '#d4434b')
        inner=[p(.44,t) for t in np.linspace(.13,.66,12)]+[p(.02,.90),p(-.32,.65)]+[p(-.18,t) for t in np.linspace(.62,.13,12)]
        pt.flat([inner],'#4b263e' if near else '#771f36')
        # Rich gold piping, wider at the pointed lower hem than on the seams.
        hem=[p(u,.69+.31*(1-abs(u))) for u in np.linspace(-1,1,25)]
        pt.line(hem,GOLD_SHADOW,2.4*f.k,fixed=True,smooth=False)
        pt.line(hem,GOLD,1.65*f.k,fixed=True,smooth=False)
        pt.line(hem,PALE,.43*f.k,fixed=True,smooth=False)
        for u in (-1.,1.):
            edge=[p(u,t) for t in np.linspace(.018,.69,20)]
            pt.line(edge,GOLD,1.18*f.k,fixed=True,smooth=False)
            pt.line([p(u*.90,t) for t in np.linspace(.16,.65,12)],'#8a4a36',.42*f.k,fixed=True)
        if near:
            # Long gold filigree with an angular spearhead/heart motif near
            # the end of the panel, not floating above it.
            path=[p(-.04,.08),p(.03,.45),p(-.27,.65),p(0,.80),p(.27,.65),p(.03,.45)]
            pt.line(path,GOLD,1.00*f.k,fixed=True,smooth=False)
            pt.line([p(0,.77),p(0,.93)],GOLD,.90*f.k,fixed=True,smooth=False)
            pt.flat([[p(0,.53),p(.13,.61),p(0,.72),p(-.13,.61)]],PALE)
        # Order overlapping cloth by its actual projected depth. Keep the
        # whole far group behind the legs and the near group over them.
        z=(32.2 if near else 1.6)+.40*(facing+1)/2
        parts.append(Part(f'heart_coat_panel_{i}',bone,z,pt.els,'Gold-edged pointed coat panel',
                          attachment=('torso',pivot),depth_layer='fixed'))
    return parts


# ---- Fitted upper costume and the literal Heart --------------------------

def _front_polygon(ctx,shell,coords,out=.4):
    """Clip front-surface trim at the viewing horizon before projecting it."""
    yaw=ctx.view.yaw
    # The front shape uses angles within [-100,100]. Find the visible
    # interval for this yaw, including direct profile; rear is not a decal.
    lo,hi=-90-yaw,90-yaw
    if yaw>180:lo+=360;hi+=360
    pts=list(coords)
    for bound,lower in ((lo,True),(hi,False)):
        result=[]
        if not pts:break
        for a,b in zip(pts[-1:]+pts[:-1],pts):
            ina=a[0]>=bound if lower else a[0]<=bound
            inb=b[0]>=bound if lower else b[0]<=bound
            if ina!=inb:
                u=(bound-a[0])/(b[0]-a[0]);result.append((bound,lerp(a[1],b[1],u)))
            if inb:result.append(b)
        pts=result
    return [ctx.p(shell.point(a,y,out*ctx.fig.k)) for a,y in pts]


def _heart_coords(cy,T,scale=1.):
    # Parametric heart, oriented in local chest azimuth and vertical height.
    pts=[]
    for t in np.linspace(0,2*math.pi,65,endpoint=False):
        x=math.sin(t)**3
        y=(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/17
        pts.append((x*27*scale,cy-y*T*.145*scale))
    return pts


def tailoring(ctx,zmap):
    f=ctx.fig;T=f.T;k=f.k;shell=outer_shell(ctx).shell(.20*k)
    pt=ctx.new();glow=ctx.new()
    cy=f.y_chest-.065*T
    # Surface-mounted armor-like gold facings. Narrow waist, large angular
    # rising collar and tapered chest lines echo the reference silhouette.
    for s in (-1.,1.):
        coords=[(s*12,cy+.07*T),(s*38,f.y_nb+.10*T),(s*62,f.y_sh-.05*T),(s*86,f.y_sh+.11*T),(s*54,cy+.14*T),(s*33,cy+.22*T)]
        wing=_front_polygon(ctx,shell,coords,.55)
        if len(wing)>=3:
            pt.region([wing],GOLD_SHADOW,outline=.45)
            inner=[(lerp(s*41,a,.79),lerp(cy+.02*T,y,.82)) for a,y in coords]
            pp=_front_polygon(ctx,shell,inner,.62)
            pt.flat([pp],GOLD)
            inner2=[(lerp(s*44,a,.62),lerp(cy+.02*T,y,.73)) for a,y in coords]
            pt.flat([_front_polygon(ctx,shell,inner2,.69)],'#5f2336')
        # Raised tips extend physically upward from the shoulder shell.
        shoulder=shell.point(s*77,f.y_sh+.015*T,.33*k)
        tip=(shoulder[0]*1.04,shoulder[1]-.15*T,shoulder[2]-1.2*k)
        bottom=shell.point(s*33,cy+.07*T,.75*k)
        rim=shell.point(s*91,f.y_sh+.11*T,.60*k)
        if ctx.view.facing(s*55)>.08:
            outer=[ctx.p(v) for v in (bottom,tip,shoulder,rim)]
            pt.region([outer],GOLD,outline=.48)
            pt.flat([[ctx.p(bottom),ctx.p(tip),ctx.p(shoulder)]],PALE)
            pt.flat([[ctx.p(bottom),ctx.p(shoulder),ctx.p(rim)]],GOLD_SHADOW)
        # Gold angular seams descend to the waist and release into the coat.
        for points,col,w in (([(s*34,cy+.12*T),(s*58,f.y_waist-.11*T),(s*28,f.y_belt-.075*T),(s*46,f.y_belt+.015*T)],GOLD,.92*k),
                             ([(s*12,cy+.18*T),(s*19,f.y_waist-.07*T),(s*8,f.y_belt-.04*T)],PALE,.49*k)):
            surface_polyline(ctx,pt,shell,points,col,w)
    # Central chest setting: a warm-dark red bevel, luminous gold rim and
    # bright heart-shaped core. It is the actual Heart of Gold, not a brooch.
    bezel=_front_polygon(ctx,shell,_heart_coords(cy,T,1.20),.82)
    if len(bezel)>=3:
        pt.region([bezel],'#71302c',outline=.45)
        pt.flat([_front_polygon(ctx,shell,_heart_coords(cy,T,1.10),.92)],GOLD_SHADOW)
        pt.flat([_front_polygon(ctx,shell,_heart_coords(cy,T,.94),1.0)],GOLD)
        pt.flat([_front_polygon(ctx,shell,_heart_coords(cy,T,.70),1.08)],PALE)
        pt.flat([_front_polygon(ctx,shell,_heart_coords(cy,T,.45),1.13)],CORE)
        for size,col,op in ((1.80,'#f46a23',.12),(1.48,'#fba63a',.17),(1.19,'#ffd36a',.22)):
            pp=_front_polygon(ctx,shell,_heart_coords(cy,T,size),1.18)
            if len(pp)>=3:glow.flat([pp],col,opacity=op)
        pp=_front_polygon(ctx,shell,_heart_coords(cy,T,.61),1.20)
        if len(pp)>=3:glow.flat([pp],CORE,opacity=.84)
    # Diamond-shaped clasps below the core, and a sharply defined waist.
    for j in range(2):
        y=lerp(cy+.25*T,f.y_belt-.12*T,j)
        poly=_front_polygon(ctx,shell,[(-5,y),(0,y-.033*T),(5,y),(0,y+.033*T)],.7)
        pt.region([poly],GOLD,outline=.32)
    # A rear star/heart insignia belongs to the vest, not floating in space.
    if ctx.view.c<-.2:
        for s in (-1,1):
            pts=[(180+s*42,f.y_sh+.12*T),(180+s*13,f.y_waist-.15*T),(180+s*32,f.y_waist+.025*T),(180,f.y_belt-.03*T)]
            surface_polyline(ctx,pt,shell,pts,GOLD,1.1*k)
    out=[Part('heart_gold_tailoring','torso',34.0,pt.els,'Ornate gold facings and Heart of Gold setting')]
    if glow.els:out.append(Part('heart_core_glow','torso',34.2,glow.els,'Pulsating heart core','heart_core_brightness',1))
    # Reuse Malice's articulated cuffs; replace boot motifs with taller
    # gold spear-shaped inlays that follow the real calf geometry.
    out += [p for p in malice.tailoring(ctx,zmap) if p.name.endswith('_malice_cuff')]
    for depth,side,_ in SIDES:
        calf=calf_profile(f,side)
        if calf is None:continue
        boot=calf.shell(1.47*k,1.47*k);p=ctx.new()
        for s in (-1.,1.):
            knots=[(0.,.36),(s*42,.54),(s*17,.70),(0.,.96),(s*42,.54),(s*88,.44)]
            run=[]
            for (a,t),(b,u) in zip(knots,knots[1:]):
                for z in np.linspace(0,1,9):
                    angle=lerp(a,b,z)
                    if ctx.view.facing(angle)>.015:run.append(malice._limb_point(ctx,boot,lerp(t,u,z),angle))
                    elif run:p.line(run,GOLD,.92*k,fixed=True,smooth=False);run=[]
            if run:p.line(run,GOLD,.92*k,fixed=True,smooth=False)
        bone=f'{depth}_leg_l'
        out.append(Part(bone+'_heart_boot_inlay',bone,zmap[bone]+3.1,p.els,'Gold spear inlay'))
    return out


# ---- A stable, high-output gold/red chaos field ---------------------------

def _base_aura_parts(ctx,zmap):
    f=ctx.fig;H=f.H;T=f.T;rear=[];front=[]
    def stroke(dst,pts,col,w,op):
        if len(pts)>2:dst.append(El(ctx.cv.smooth_d(pts,closed=False),stroke=col,width=ctx.cv.w(w),opacity=op))
    def ribbon(dst,pts,*,gold=True,strength=1.,wide=1.):
        # Warm diffuse envelope, a substantial energy ribbon and hot core.
        colors=(('#9c153e',8.0,.16),('#e34330',5.1,.28),('#ff8a36',3.1,.38),
                ('#ffbf43' if gold else '#f04451',1.55,.86),('#ffeaa0' if gold else '#ffb5a0',.73,.94),('#fff9e1',.24,.9))
        for col,w,op in colors:stroke(dst,pts,col,w*wide,op*strength)
    # Actual Lorenz orbit from the shared Malice family. The gold field
    # carries a broader envelope, rising above the head and down the coat.
    x,_,z=malice.lorenz_path().T
    trace=[(float(a/19*H*.285),float(f.y_sh+.11*T+(23-b)/25*H*.27)) for a,b in zip(x,z)]
    ribbon(rear,trace,gold=False,strength=.69,wide=.73)
    # Two strong, coherent, gold heart/attractor lobes from the reference.
    for side in (-1.,1.):
        for j in range(2):
            ts=np.linspace(0,2*math.pi,121)
            pts=[]
            for t in ts:
                # Starts near the waist, rises outside the silhouette and
                # turns across the shoulder in a continuous tilted loop.
                x=side*H*(.14+.145*math.cos(t))*(1-.07*j)
                y=f.y_sh+.12*T+H*(.18*math.sin(t)-.22*math.cos(t))+.033*H*j
                pts.append((x,y))
            ribbon(rear,pts,gold=(j==0),strength=.95 if j==0 else .56,wide=1.05 if j==0 else .62)
    # A broken radiant crown high behind the head: never a solid backdrop.
    cy=f.y_sh-.16*H
    for a,b,radius in ((-2.92,-.20,.25),(.16,2.87,.245)):
        ts=np.linspace(a,b,95)
        pts=[(H*radius*math.cos(t),cy+H*radius*.81*math.sin(t)) for t in ts]
        ribbon(rear,pts,gold=True,strength=.77,wide=.73)
    for j in range(11):
        t=-math.pi+.26+j*(math.pi-.52)/10
        x=H*.252*math.cos(t);y=cy+H*.252*.81*math.sin(t)
        r=H*(.024 if j%2 else .051)
        q=[(x,y),(x+r*math.cos(t),y+r*.82*math.sin(t))]
        # Long narrow ray with a soft rim and luminous point.
        p=ctx.new();p.line(q,'#ff9b3b',1.10,fixed=True,smooth=False);p.line(q,PALE,.39,fixed=True,smooth=False);rear.extend(p.els)
    # Asymmetric, tilted wraps over the lower torso and legs. Their rear
    # halves are depth-separated; foreground arcs do not obscure her face.
    for j,(cy,rx,tilt,phase) in enumerate(((f.y_belt-.12*T,.30,.38,0.),(f.y_belt+.45*T,.28,-.29,.5),(f.y_belt+1.15*T,.26,.38,1.2))):
        t=np.linspace(0,2*math.pi,151)
        pts=[(float(H*rx*math.cos(a+phase)),float(cy+H*rx*tilt*math.cos(a+phase)+H*.052*math.sin(a+phase))) for a in t]
        # Separate at the true sign of the depth parameter.
        last=None;run=[]
        for a,p in zip(t,pts):
            group=math.sin(a+phase)>=0
            if group!=last and run:
                ribbon(front if last else rear,run,gold=j!=1,strength=.90 if j!=1 else .72,wide=1.12 if j==0 else .74);run=[run[-1]]
            run.append(p);last=group
        ribbon(front if last else rear,run,gold=j!=1,strength=.90 if j!=1 else .72,wide=1.12 if j==0 else .74)
    # Deliberately placed starbursts and ember streaks within the field.
    for j in range(29):
        a=2*math.pi*(j*.61803398875%1.)
        x=H*(.20+.082*math.sin(j*2.39)**2)*math.cos(a)
        y=f.y_sh+.29*T+H*.39*math.sin(a)
        if y<-H-1 or y>-4:continue
        if abs(x)<H*.13:continue
        p=ctx.new();r=.5 if j%4 else 1.35
        p.dot((x,y),r*2.0,'#b74d2b');p.dot((x,y),r,'#fff0b5')
        if j%4==0:
            p.line([(x-r*2.2,y),(x+r*2.2,y)],PALE,.40,fixed=True,smooth=False)
            p.line([(x,y-r*2.8),(x,y+r*2.8)],CORE,.42,fixed=True,smooth=False)
        rear.extend(p.els)
    pivot=ctx.p((0.,f.y_belt-.22*T,0.))
    return [Part('heart_field_rear','heart_field_rear',.8,rear,'Golden attractor and radiant crown','heart_rear_glow',1,
                 feature=AURA_FEATURE,attachment=('torso',pivot),depth_layer='fixed'),
            Part('heart_field_front','heart_field_front',88.,front,'Gold-red foreground ribbons','heart_front_glow',1,
                 feature=AURA_FEATURE,attachment=('torso',pivot),depth_layer='fixed')]


def aura_parts(ctx,zmap):
    return power_fx.add_energy(ctx,_base_aura_parts(ctx,zmap),power_fx.HEART,malice.lorenz_path())


def using_art():
    return extras.using(coat_panels,tailoring,aura_parts,lambda ctx,z: combat.strike_parts(ctx,z,power_fx.HEART),head=head_parts)


def motion_library(spec):
    lib=malice.motion_library(spec)
    c=lib.pop('chaos_invocation')
    lib['heart_invocation']=replace(c,name='heart_invocation')
    lib['transform']=power_fx.transform_clip(power_fx.HEART,lib,Kit(build(spec)))
    return lib


ACTOR_METADATA=sheets.actor_metadata(character_spec(),character_id='npc_mallory_heart_of_gold',
    description='Mallory in Heart of Gold, her final controlled chaos form. Crimson hair threaded with radiant gold, pointed black-and-crimson ceremonial panels, a luminous heart and a high-output gold-red attractor field. Not a Void form.')
ACTOR_METADATA['body']['traits']=['humanoid','story','variant','chaos','final_form','generated']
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
                for bone,amp in (('heart_field_rear',1.3),('heart_field_front',-1.6)):
                    clip['channels'][bone]={'keys':[[0,-amp,'linear'],[.5,amp,'linear'],[1,-amp,'linear']]}
                for channel,low in (('heart_rear_glow',.80),('heart_front_glow',.72),('heart_core_brightness',.68)):
                    if channel=='heart_core_brightness' and not any('heart_core_glow'==p.get('name') for p in doc.get('parts',[])):continue
                    clip['channels'][channel]={'keys':[[0,low,'linear'],[.5,1.,'linear'],[1,low,'linear']]}
            elif name=='heart_invocation':
                for bone,amp in (('heart_field_rear',2.6),('heart_field_front',-2.6)):
                    clip['channels'][bone]={'keys':[[0,-amp,'linear'],[.6,amp,'linear'],[1,0,'linear']]}
                for channel in ('heart_rear_glow','heart_front_glow','heart_core_brightness'):
                    if channel=='heart_core_brightness' and not any('heart_core_glow'==p.get('name') for p in doc.get('parts',[])):continue
                    clip['channels'][channel]={'keys':[[0,.48,'linear'],[.60,1.,'linear'],[1,1.,'linear']]}
        return probability.animate(combat.animate(power_fx.animate(compiled,doc,power_fx.HEART,'heart_invocation'),doc,power_fx.HEART),doc,power_fx.HEART)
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
